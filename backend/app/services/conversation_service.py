"""Conversation Service for Dellivery RescueAI."""

import json
import logging
import re
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.api.tms import SandboxTMSClient
from app.config import settings
from app.models.domain import ConversationModel, NDREventModel
from app.services.replies import reply
from app.services.actions import (
    ABUSE, DEMAND, NUMBER, OPT_OUT, is_address_message, parse_address,
    pincode_serviceable, write_and_verify,
)

from app.schemas.conversation import (
    ConversationMessage,
    ConversationOutcome,
    IntentExtractor,
    LanguageDetector,
    BusinessRules,
    IntentType,
    Language,
    ConversationState,
    IST,
)

from app.utils.pii import mask_pii

logger = logging.getLogger(__name__)

# TMS language codes -> our languages
TMS_LANGUAGES = {
    "en": Language.ENGLISH,
    "hi": Language.HINDI,
    "ta": Language.TAMIL,
}


def map_ndr_record(awb: str, ndr_data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a TMS NDR record into NDREventModel fields.

    Raises ValueError if required data is missing. Nothing is invented.
    """
    customer = ndr_data.get("customer") or {}
    address = ndr_data.get("address") or {}

    required = {
        "customer.name": customer.get("name"),
        "customer.phone": customer.get("phone"),
        "reason_code": ndr_data.get("reason_code"),
        "cod_amount": ndr_data.get("cod_amount"),
        "address.line1": address.get("line1"),
        "address.city": address.get("city"),
        "address.pincode": address.get("pincode"),
    }
    missing = [name for name, value in required.items() if value in (None, "")]
    if missing:
        raise ValueError(f"NDR {awb} is missing: {', '.join(missing)}")

    if ndr_data.get("awb") != awb:
        raise ValueError(f"TMS returned a different AWB for {awb}")

    # preferred_language is often empty in this dataset: fall back to English
    language = TMS_LANGUAGES.get(customer.get("preferred_language"), Language.ENGLISH)

    return {
        "awb": awb,
        "customer_name": customer["name"],
        "customer_phone": customer["phone"],
        "ndr_reason_code": ndr_data["reason_code"],
        "ndr_reason": ndr_data.get("courier_remark") or ndr_data["reason_code"],
        "order_value": ndr_data["cod_amount"],
        "delivery_address": f"{address['line1']}, {address['city']}",
        "pincode": str(address["pincode"]),
        "language": language.value,
    }


class ConversationService:
    @staticmethod
    def start_conversation(db: Session, awb: str, ndr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize a new conversation."""
        # Store NDR event if not exists
        ndr_model = db.query(NDREventModel).filter(NDREventModel.awb == awb).first()
        if not ndr_model:
            ndr_model = NDREventModel(
                **map_ndr_record(awb, ndr_data),
                ndr_received_at=datetime.utcnow()
            )
            db.add(ndr_model)
            db.commit()
            db.refresh(ndr_model)

        # Language comes from the TMS preference, never from the name
        detected_language = Language(ndr_model.language)

        opted_out = db.query(ConversationModel).filter(
            ConversationModel.customer_phone == ndr_model.customer_phone,
            ConversationModel.is_stopped.is_(True),
        ).first() is not None

        # Generate conversation ID
        conversation_id = f"conv_{uuid.uuid4().hex[:12]}"

        # Create initial agent message
        initial_text = LanguageDetector.get_conversation_greeting(detected_language)
        initial_message = ConversationMessage(
            role="agent",
            text=initial_text,
            language=detected_language,
            intent=IntentType.GREETING,
            timestamp=datetime.utcnow()
        )

        # Create conversation in DB
        conv_model = ConversationModel(
            conversation_id=conversation_id,
            awb=awb,
            customer_phone=ndr_model.customer_phone,
            state=ConversationState.INITIAL,
            language=detected_language,
            is_stopped=opted_out,
            messages=json.dumps(
                [] if opted_out else [initial_message.model_dump()], default=str)
        )
        db.add(conv_model)

        # Update NDR model linkage
        ndr_model.conversation_id = conversation_id
        if not opted_out:
            ndr_model.customer_contacted_at = datetime.utcnow()

        db.commit()

        return {
            "conversation_id": conversation_id,
            "messages": [] if opted_out else [initial_message.model_dump()],
            "detected_language": detected_language
        }

    @staticmethod
    def send_reminders(db: Session, now: Optional[datetime] = None) -> Dict[str, int]:
        """One reminder to silent customers, then hand them to the ops team."""
        now = now or datetime.utcnow()
        wait = timedelta(hours=settings.REMINDER_INTERVAL_HOURS)
        conversations = db.query(ConversationModel).all()
        stopped_phones = {c.customer_phone for c in conversations if c.is_stopped}
        counts = {"reminded": 0, "handed_to_ops": 0}

        for conv in conversations:
            if (conv.customer_phone in stopped_phones or conv.is_human_takeover
                    or conv.current_step != "greeting"):
                continue
            history = json.loads(conv.messages)
            if not history or any(m["role"] == "customer" for m in history):
                continue
            if now - datetime.fromisoformat(history[-1]["timestamp"]) < wait:
                continue
            if any(m.get("kind") == "reminder" for m in history):
                conv.current_step = "human"
                counts["handed_to_ops"] += 1
            else:
                history.append({"role": "agent", "kind": "reminder",
                                "text": reply("reminder", Language(conv.language)),
                                "timestamp": now.isoformat()})
                conv.messages = json.dumps(history)
                counts["reminded"] += 1

        db.commit()
        return counts

    @staticmethod
    async def process_message(
        db: Session,
        conversation_id: str,
        text: str,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process one customer message and return only the agent's replies."""
        conv = db.query(ConversationModel).filter(
            ConversationModel.conversation_id == conversation_id
        ).first()
        if not conv:
            return {"error": "Not found", "status_code": 404}

        if conv.is_stopped:
            return {"conversation_id": conversation_id, "messages": [], "status": "stopped"}
        wants_stop = bool(OPT_OUT.search(text))
        if conv.is_human_takeover and not wants_stop:
            return {"conversation_id": conversation_id, "messages": [], "status": "human_takeover"}

        key = api_key or _api_keys.get(conversation_id, "")
        language = _reply_language(Language(conv.language), text)
        conv.language = language.value

        if wants_stop:
            answer = await _opt_out(conv, key, language)
        else:
            answer = await _answer(db, conv, key, language, text)

        history = json.loads(conv.messages)
        now = datetime.utcnow().isoformat()
        history.append({"role": "customer", "text": text, "timestamp": now})
        history.append({"role": "agent", "text": mask_pii(answer), "timestamp": now})
        conv.messages = json.dumps(history)
        db.commit()

        return {"conversation_id": conversation_id, "messages": [history[-1]]}


# TMS keys given at conversation start. Kept in memory only, never saved to disk.
# After a restart the client falls back to the key in .env.
_api_keys: Dict[str, str] = {}


def remember_api_key(conversation_id: str, api_key: str) -> None:
    _api_keys[conversation_id] = api_key


YES = {"yes", "y", "yeah", "ok", "okay", "confirm", "sure", "haan", "han", "ha",
       "ji", "theek", "हाँ", "हां", "जी", "ठीक", "ஆம்", "ஆமா", "சரி"}
NO = {"no", "nope", "not", "dont", "don't", "nahi", "nahin", "mat",
      "नहीं", "मत", "இல்லை", "வேண்டாம்"}
DAY_AFTER = ("day after tomorrow", "parso", "परसों", "நாளை மறுநாள்")


def _words(text: str) -> set:
    return set(re.split(r"[\s,.!?।]+", text.lower())) - {""}


def _reply_language(current: Language, text: str) -> Language:
    detected = LanguageDetector.detect(text)
    if detected != Language.ENGLISH:
        return detected
    # A short "ok" or "yes" should not switch a Hindi or Tamil chat to English
    return Language.ENGLISH if len(text.split()) >= 3 else current


async def _opt_out(conv: ConversationModel, key: str, language: Language) -> str:
    # Stop messaging first, whatever the TMS does
    conv.is_stopped = True
    conv.stop_timestamp = datetime.utcnow()
    conv.state = ConversationState.OPTED_OUT.value

    client = SandboxTMSClient(api_key=key)
    verified = False
    try:
        try:
            await client.opt_out_customer(conv.awb)
        except Exception:
            logger.warning("Opt-out write raised an error; reading back")
        shipment = await client.get_shipment(conv.awb)
        verified = shipment.get("opted_out") is True
    except Exception:
        logger.warning("Opt-out could not be verified")
    finally:
        await client.close()

    conv.tms_operation = "opt_out"
    conv.tms_write_back_status = "verified" if verified else "failed"
    return reply("opted_out" if verified else "stop_local", language)


async def _schedule(db: Session, conv: ConversationModel, key: str, language: Language) -> str:
    day, slot = conv.preferred_delivery_date, conv.preferred_delivery_slot

    # The date may have expired while we waited for "yes"
    if not BusinessRules.validate_delivery_date(day):
        conv.preferred_delivery_date = None
        conv.current_step = "collect"
        return reply("bad_date", language)

    client = SandboxTMSClient(api_key=key)
    verified = False
    try:
        try:
            await client.schedule_reattempt(
                conv.awb, day, slot, "Requested by customer",
                idempotency_key=f"reattempt-{conv.conversation_id}-{day}-{slot}",
            )
        except Exception:
            # The write may still have happened, so the read-back decides
            logger.warning("Reattempt write raised an error; reading back")
        shipment = await client.get_shipment(conv.awb)
        attempt = shipment.get("next_attempt") or {}
        verified = (
            shipment.get("status") == "REATTEMPT_SCHEDULED"
            and attempt.get("date") == day
            and attempt.get("slot") == slot
        )
    except Exception:
        logger.warning("Reattempt could not be verified")
    finally:
        await client.close()

    conv.tms_operation = "reattempt"
    conv.tms_write_back_status = "verified" if verified else "failed"
    conv.current_step = "done" if verified else "human"
    conv.state = (ConversationState.COMPLETED if verified else ConversationState.FAILED).value

    ndr = db.query(NDREventModel).filter(NDREventModel.awb == conv.awb).first()
    if ndr:
        ndr.tms_operation = "reattempt"
        ndr.tms_write_back_status = conv.tms_write_back_status
        ndr.tms_write_back_timestamp = datetime.utcnow()
        if verified:
            ndr.preferred_delivery_date = day
            ndr.preferred_delivery_slot = slot
            ndr.final_outcome = "reattempt_scheduled"
            ndr.final_outcome_at = datetime.utcnow()
            ndr.state = 'completed'
    if verified:
        conv.final_outcome = "reattempt_scheduled"
        return reply("scheduled", language, day, slot)
    return reply("failed", language)


def _record(db: Session, conv: ConversationModel, operation: str,
            verified: bool, outcome: str) -> None:
    conv.tms_operation = operation
    conv.tms_write_back_status = "verified" if verified else "failed"
    conv.current_step = "done" if verified else "human"
    conv.state = (ConversationState.COMPLETED if verified else ConversationState.FAILED).value
    if verified:
        conv.final_outcome = outcome
    ndr = db.query(NDREventModel).filter(NDREventModel.awb == conv.awb).first()
    if ndr:
        ndr.tms_operation = operation
        ndr.tms_write_back_status = conv.tms_write_back_status
        ndr.tms_write_back_timestamp = datetime.utcnow()
        if verified:
            ndr.final_outcome = outcome
            ndr.final_outcome_at = datetime.utcnow()
            ndr.state = 'completed'


OUTCOMES = {"prepaid": "prepaid_pending", "rto": "rto_confirmed",
            "address": "address_updated"}
DONE_REPLY = {v: k + "_done" for k, v in OUTCOMES.items()}


async def _run_action(db: Session, conv: ConversationModel, key: str,
                      language: Language, action: str) -> str:
    data = {}
    if action == "rto":
        data["reason"] = "customer_refused_or_did_not_order"
    if action == "address":
        ndr = db.query(NDREventModel).filter(NDREventModel.awb == conv.awb).first()
        data = {"line1": conv.corrected_address, "landmark": conv.landmark,
                "pincode": conv.pincode,
                "city": ndr.delivery_address.rsplit(", ", 1)[-1]}
    idem = f"{action}-{conv.conversation_id}-{conv.pincode or ''}"
    verified = await write_and_verify(action, conv.awb, key, idem, data)
    _record(db, conv, action, verified, OUTCOMES[action])
    if verified and action == "address":
        conv.current_step = "collect"
        conv.state = ConversationState.INFORMATION_COLLECTION.value
        return f"{reply('address_done', language)} {reply('ask_date', language)}"
    return reply(action + "_done" if verified else "action_failed", language)


def _address_text(conv: ConversationModel) -> str:
    return f"{conv.corrected_address}, {conv.landmark}, {conv.pincode}"


async def _collect_address(conv: ConversationModel, key: str,
                           language: Language, text: str) -> str:
    conv.current_step = "address"
    conv.state = ConversationState.INFORMATION_COLLECTION.value
    found = parse_address(text)
    if "line1" in found:
        conv.corrected_address = found["line1"]
    if "landmark" in found:
        conv.landmark = found["landmark"]
    pincode = found.get("pincode")
    if pincode:
        serviceable = False
        if len(pincode) == 6:
            serviceable = await pincode_serviceable(key, pincode)
        if serviceable is None:
            conv.current_step = "human"
            return reply("action_failed", language)
        conv.pincode = pincode if serviceable else None
        if not serviceable:
            return reply("bad_pincode", language)
    if not (conv.corrected_address and conv.landmark and conv.pincode):
        return reply("ask_address", language)
    conv.current_step = "confirm_address"
    conv.state = ConversationState.CONFIRMATION.value
    return reply("confirm_address", language, address=_address_text(conv))


async def _answer(db: Session, conv: ConversationModel, key: str,
                  language: Language, text: str) -> str:
    if conv.current_step == "done":
        if conv.final_outcome in DONE_REPLY:
            return reply(DONE_REPLY[conv.final_outcome], language)
        return reply("scheduled", language, conv.preferred_delivery_date,
                     conv.preferred_delivery_slot)
    if conv.current_step == "human":
        return reply("handoff", language)

    intent = IntentExtractor.detect_intent(text, language)
    entities = IntentExtractor.extract_entities(text, language)
    day = entities.get("preferred_date")
    slot = entities.get("preferred_slot")
    if any(phrase in text.lower() for phrase in DAY_AFTER):
        day = (datetime.now(IST).date() + timedelta(days=2)).isoformat()
    words = _words(text)

    if DEMAND.search(text):
        return reply("no_offer", language)

    refusing = intent in (IntentType.CUSTOMER_REFUSES, IntentType.CUSTOMER_DID_NOT_ORDER)
    prepaid = intent == IntentType.PREPARED_PREFERENCE

    if ABUSE.search(text) and not (refusing or prepaid or day or slot):
        conv.current_step = "human"
        return reply("close", language)

    if (conv.current_step == "collect" and conv.final_outcome == "address_updated"
            and words & NO and not (day or slot)):
        conv.current_step = "done"
        return reply("address_done", language)

    if conv.current_step in ("confirm_prepaid", "confirm_rto", "confirm_address"):
        pending = conv.current_step[len("confirm_"):]
        if pending == "address" and NUMBER.search(text):
            return await _collect_address(conv, key, language, text)
        if words & YES and not words & NO and len(words) <= 4:
            return await _run_action(db, conv, key, language, pending)
        if words & NO and len(words) <= 3:
            conv.current_step = "greeting"
            return reply("help", language)
        if not (refusing or prepaid or day or slot):
            return reply(conv.current_step, language,
                         address=_address_text(conv) if pending == "address" else "")

    if refusing or prepaid:
        conv.current_step = "confirm_rto" if refusing else "confirm_prepaid"
        conv.state = ConversationState.CONFIRMATION.value
        return reply(conv.current_step, language)

    if (intent == IntentType.ADDRESS_CORRECTION or is_address_message(text)
            or conv.current_step == "address"):
        return await _collect_address(conv, key, language, text)

    changed = (day and day != conv.preferred_delivery_date) or (
        slot and slot != conv.preferred_delivery_slot)

    if conv.current_step == "confirm" and not changed:
        if words & NO:
            conv.preferred_delivery_date = None
            conv.preferred_delivery_slot = None
            conv.current_step = "collect"
            return reply("ask_date", language)
        if words & YES and len(words) <= 4:
            return await _schedule(db, conv, key, language)
        return reply("confirm", language, conv.preferred_delivery_date,
                     conv.preferred_delivery_slot)

    if conv.current_step == "greeting" and not (day or slot):
        if words & NO:
            conv.current_step = "human"
            return reply("handoff", language)
        if not (words & YES or intent == IntentType.REATTEMPT_REQUEST):
            return reply("help", language)

    conv.current_step = "collect"
    conv.state = ConversationState.INFORMATION_COLLECTION.value
    if slot:
        conv.preferred_delivery_slot = slot
    if day:
        if not BusinessRules.validate_delivery_date(day):
            conv.preferred_delivery_date = None
            return reply("bad_date", language)
        conv.preferred_delivery_date = day
    if not conv.preferred_delivery_date:
        return reply("ask_date", language)
    if not conv.preferred_delivery_slot:
        return reply("ask_slot", language)

    conv.current_step = "confirm"
    conv.state = ConversationState.CONFIRMATION.value
    return reply("confirm", language, conv.preferred_delivery_date,
                 conv.preferred_delivery_slot)
