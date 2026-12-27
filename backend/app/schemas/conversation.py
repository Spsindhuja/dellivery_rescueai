"""Shared conversation models and business logic."""

import re
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Dict, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field


IST = ZoneInfo("Asia/Kolkata")


class ConversationState(str, Enum):
    INITIAL = "initial"
    LANGUAGE_DETECTION = "language_detection"
    INTENT_EXTRACTION = "intent_extraction"
    INFORMATION_COLLECTION = "information_collection"
    BUSINESS_VALIDATION = "business_validation"
    TMS_OPERATION = "tms_operation"
    CONFIRMATION = "confirmation"
    COMPLETED = "completed"
    FAILED = "failed"
    OPTED_OUT = "opted_out"


class IntentType(str, Enum):
    REATTEMPT_REQUEST = "reattempt_request"
    ADDRESS_CORRECTION = "address_correction"
    CUSTOMER_UNAVAILABLE = "customer_unavailable"
    CUSTOMER_REFUSES = "customer_refuses"
    CUSTOMER_DID_NOT_ORDER = "customer_did_not_order"
    PREPARED_PREFERENCE = "prepaid_preference"
    GREETING = "greeting"
    UNKNOWN = "unknown"


class Language(str, Enum):
    ENGLISH = "english"
    HINDI = "hindi"
    HINGLISH = "hinglish"
    TAMIL = "tamil"


class ConversationMessage(BaseModel):
    role: str
    text: str
    intent: Optional[IntentType] = None
    language: Optional[Language] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConversationOutcome(BaseModel):
    preferred_delivery_date: Optional[str] = None
    preferred_delivery_slot: Optional[str] = None
    corrected_address: Optional[str] = None
    pincode: Optional[str] = None
    landmark: Optional[str] = None
    prepaid_preference: Optional[bool] = None
    final_outcome: str
    ndr_reason: str
    language: Language
    conversation_id: str


class BusinessRules:

    @staticmethod
    def validate_delivery_date(date_str: str) -> bool:
        """Allow delivery today through three days ahead in IST, excluding Sundays."""

        try:
            requested = date.fromisoformat(date_str)
            today = datetime.now(IST).date()
            latest_allowed = today + timedelta(days=3)

            return (
                today <= requested <= latest_allowed
                and requested.weekday() != 6
            )

        except (ValueError, TypeError):
            return False

    @staticmethod
    def validate_delivery_slot(slot: str) -> bool:
        return slot.strip().lower() in {
            "morning",
            "afternoon",
            "evening",
        }

    @staticmethod
    def normalize_delivery_slot(text: str) -> Optional[str]:
        value = text.lower()

        if any(word in value for word in [
            "morning", "subah", "सुबह", "காலை"
        ]):
            return "morning"

        if any(word in value for word in [
            "afternoon", "dopahar", "dopahr", "दोपहर",
            "பிற்பகல்", "மதியம்"
        ]):
            return "afternoon"

        if any(word in value for word in [
            "evening", "shaam", "शाम", "மாலை"
        ]):
            return "evening"

        return None


class LanguageDetector:

    @classmethod
    def detect(cls, text: str) -> Language:
        if not text:
            return Language.ENGLISH

        # Tamil Unicode block.
        if re.search(r"[\u0B80-\u0BFF]", text):
            return Language.TAMIL

        # Devanagari Unicode block.
        if re.search(r"[\u0900-\u097F]", text):
            return Language.HINDI

        lower = text.lower()

        hinglish_words = {
            "kal", "haan", "nahi", "nahin", "mera",
            "meri", "ghar", "pata", "bhejo", "chahiye",
            "aaj", "subah", "shaam", "karna", "hai",
            "dopahar", "paas", "galat", "tum", "kyun",
        }

        words = set(re.findall(r"[a-z]+", lower))

        if words.intersection(hinglish_words):
            return Language.HINGLISH

        return Language.ENGLISH

    @classmethod
    def get_conversation_greeting(cls, language: Language) -> str:

        greetings = {
            Language.ENGLISH:
                "Hello! We noticed an issue with your delivery. "
                "Would you like us to arrange another delivery attempt?",

            Language.HINDI:
                "नमस्ते! आपकी डिलीवरी में समस्या आई है। "
                "क्या हम दोबारा डिलीवरी की व्यवस्था करें?",

            Language.HINGLISH:
                "Namaste! Aapki delivery mein issue aaya hai. "
                "Kya hum dobara delivery arrange karein?",

            Language.TAMIL:
                "வணக்கம்! உங்கள் டெலிவரியில் சிக்கல் ஏற்பட்டுள்ளது. "
                "மீண்டும் டெலிவரி செய்ய ஏற்பாடு செய்யலாமா?",
        }

        return greetings.get(
            language,
            greetings[Language.ENGLISH]
        )


class IntentExtractor:

    @classmethod
    def detect_intent(
        cls,
        text: str,
        language: Language
    ) -> IntentType:

        value = text.lower().strip()

        # Opt-out is handled separately by the conversation service.
        if value == "stop":
            return IntentType.UNKNOWN

        not_ordered_words = [
            "never ordered", "did not order",
            "didn't order", "not my order",
            "maine order nahi", "मैंने ऑर्डर नहीं",
            "நான் ஆர்டர் செய்யவில்லை",
            "order hi nahi", "ऑर्डर नहीं किया",
            "ஆர்டர் செய்யவில்லை",
        ]

        if any(word in value for word in not_ordered_words):
            return IntentType.CUSTOMER_DID_NOT_ORDER

        refusal_words = [
            "don't want", "do not want", "cancel",
            "no delivery", "return it", "refuse",
            "mat bhejo", "nahi chahiye",
            "नहीं चाहिए", "मत भेजो",
            "வேண்டாம்", "wapas le", "वापस ले",
            "ரத்து", "रद्द",
        ]

        if any(word in value for word in refusal_words):
            return IntentType.CUSTOMER_REFUSES

        prepaid_words = [
            "prepaid", "pay online", "online payment",
            "upi", "prepay", "online pay",
            "ऑनलाइन", "ஆன்லைன",
        ]

        if any(word in value for word in prepaid_words):
            return IntentType.PREPARED_PREFERENCE

        address_words = [
            "address", "address change", "correct address",
            "pata", "address galat", "पता",
            "முகவரி",
        ]

        if any(word in value for word in address_words):
            return IntentType.ADDRESS_CORRECTION

        reattempt_words = [
            "tomorrow", "today", "delivery again",
            "redeliver", "another attempt", "reschedule",
            "kal", "aaj", "dobara", "phir se",
            "कल", "आज", "फिर से",
            "நாளை", "இன்று",
        ]

        if any(word in value for word in reattempt_words):
            return IntentType.REATTEMPT_REQUEST

        unavailable_words = [
            "not available", "not at home",
            "busy", "at work", "ghar pe nahi",
            "घर पर नहीं", "வீட்டில் இல்லை",
        ]

        if any(word in value for word in unavailable_words):
            return IntentType.CUSTOMER_UNAVAILABLE

        greeting_words = [
            "hello", "hi", "hey", "namaste",
            "नमस्ते", "வணக்கம்",
        ]

        if any(word in value for word in greeting_words):
            return IntentType.GREETING

        return IntentType.UNKNOWN

    @classmethod
    def extract_entities(
        cls,
        text: str,
        language: Language
    ) -> Dict[str, str]:

        entities: Dict[str, str] = {}

        # ISO date: YYYY-MM-DD.
        date_match = re.search(
            r"\b(\d{4}-\d{2}-\d{2})\b",
            text
        )

        if date_match:
            try:
                date.fromisoformat(date_match.group(1))
                entities["preferred_date"] = date_match.group(1)
            except ValueError:
                pass

        # Relative dates are interpreted using IST.
        lower = text.lower()
        today = datetime.now(IST).date()

        tomorrow_words = [
            "tomorrow", "kal", "कल", "நாளை"
        ]

        today_words = [
            "today", "aaj", "आज", "இன்று"
        ]

        if "preferred_date" not in entities:

            if any(word in lower for word in tomorrow_words):
                entities["preferred_date"] = (
                    today + timedelta(days=1)
                ).isoformat()

            elif any(word in lower for word in today_words):
                entities["preferred_date"] = today.isoformat()

        slot = BusinessRules.normalize_delivery_slot(text)

        if slot:
            entities["preferred_slot"] = slot

        return entities
