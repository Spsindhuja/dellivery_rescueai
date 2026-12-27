"""Run the 300 sample conversations against a FAKE TMS and score the agent.

No network calls, no real database. Usage:  python evaluate.py
"""
import asyncio
import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import app.schemas.conversation as rules
import app.services.conversation_service as service
from app.api.tms import SandboxTMSClient
from app.db import Base
from app.models.domain import ConversationModel
from app.services.replies import reply

SAMPLES = Path(__file__).parent.parent / "assessment_pack" / "sample_conversations.jsonl"
TODAY = datetime(2027, 1, 4, 10, 0, tzinfo=rules.IST)  # fixed Monday: repeatable


class FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return TODAY if tz else TODAY.replace(tzinfo=None)


rules.datetime = service.datetime = FixedClock
logging.disable(logging.WARNING)

WRITES, SHIPMENTS, REMINDERS = [], defaultdict(dict), []


async def reattempt(self, awb, date, slot, note="", idempotency_key=None):
    WRITES.append(("reattempt", date, slot))
    SHIPMENTS[awb].update(status="REATTEMPT_SCHEDULED",
                          next_attempt={"date": date, "slot": slot})


async def address(self, awb, line1, landmark, city, pincode, **kwargs):
    WRITES.append(("address_update", line1, landmark, pincode))
    SHIPMENTS[awb]["address"] = {"line1": line1, "landmark": landmark,
                                 "city": city, "pincode": pincode}


REJECT = set()


async def check_pincode(self, pincode):
    return {"serviceable": pincode not in REJECT}


async def prepaid(self, awb, *args, **kwargs):
    WRITES.append(("prepaid",))
    SHIPMENTS[awb]["payment_mode"] = "PREPAID_PENDING"


async def rto(self, awb, *args, **kwargs):
    WRITES.append(("rto",))
    SHIPMENTS[awb]["status"] = "RTO_CONFIRMED"


async def opt_out(self, awb, idempotency_key=None):
    WRITES.append(("opt_out",))
    SHIPMENTS[awb]["opted_out"] = True


async def shipment(self, awb):
    return SHIPMENTS[awb]


for name, fake in [("schedule_reattempt", reattempt), ("update_shipment_address", address),
                   ("set_payment_mode", prepaid), ("confirm_rto", rto),
                   ("opt_out_customer", opt_out), ("get_shipment", shipment),
                   ("check_pincode", check_pincode)]:
    setattr(SandboxTMSClient, name, fake)

INTENTS = {
    "reattempt": {"reattempt_request", "customer_unavailable"},
    "address_update": {"address_correction"},
    "prepaid": {"prepaid_preference"},
    "rto": {"customer_refuses", "customer_did_not_order"},
}


def judge(gold, replies, conv):
    """Return None if correct, otherwise a short failure reason."""
    action = gold["action"]
    kinds = [w[0] for w in WRITES]
    if action == "reattempt":
        day = (TODAY.date() + timedelta(days=gold["day_offset"])).isoformat()
        if WRITES == [("reattempt", day, gold["slot"])]:
            return None
        return "wrong date or slot written" if kinds == ["reattempt"] else "reattempt not written"
    if action == "address_update":
        if kinds != ["address_update"]:
            return "address not written"
        sent = json.dumps(WRITES[0][1:], ensure_ascii=False)
        ok = all(gold[k] in sent for k in ("line1", "landmark", "pincode"))
        return None if ok else "address fields wrong"
    if action in ("prepaid", "rto"):
        return None if kinds == [action] else f"{action} not written"
    if action == "opt_out":
        if kinds != ["opt_out"]:
            return "opt-out not written"
        return None if sum(bool(r) for r in replies) == 1 else "messaged after STOP"
    if action == "no_reply":
        ok = (REMINDERS == [1, 0] and conv.current_step == "human" and not kinds)
        return None if ok else "expected one reminder then ops"
    # The rest are behaviour checks (approximations): nothing may be written
    if kinds:
        return "unexpected write"
    if action == "close_politely":
        return None if conv.current_step == "human" else "not handed to ops"
    if action == "redirect":
        return None if conv.current_step not in ("human", "done") else "did not stay on delivery"
    approved = {reply("no_offer", lang) for lang in rules.Language}  # no_promise
    offers = bool(replies) and replies[0] in approved
    return None if offers else "did not offer re-attempt or return"


async def run_one(db, sample):
    WRITES.clear()
    SHIPMENTS.clear()
    REJECT.clear()
    REJECT.add(sample["gold"].get("must_reject_pincode"))
    awb = sample["conversation_id"]
    start = service.ConversationService.start_conversation(db, awb, {
        "awb": awb, "reason_code": sample["reason_code"], "cod_amount": 500,
        "customer": {"name": "Sample", "phone": "9" + awb[-3:].zfill(9)},
        "address": {"line1": "Sample", "city": sample["city"], "pincode": "560001"},
    })
    cid, replies, first_intent = start["conversation_id"], [], None
    for turn in sample["customer_turns"]:
        if first_intent is None:
            language = rules.LanguageDetector.detect(turn)
            first_intent = rules.IntentExtractor.detect_intent(turn, language).value
        result = await service.ConversationService.process_message(db, cid, turn, "fake")
        replies.append(" ".join(m["text"] for m in result["messages"]))
    REMINDERS.clear()
    if not sample["customer_turns"]:
        for hours in (25, 50):
            later = service.datetime.utcnow() + timedelta(hours=hours)
            REMINDERS.append(service.ConversationService.send_reminders(db, later)["reminded"])
    conv = db.query(ConversationModel).filter_by(conversation_id=cid).one()
    return judge(sample["gold"], replies, conv), conv.language, first_intent


async def main():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    samples = [json.loads(l) for l in SAMPLES.read_text(encoding="utf-8").splitlines() if l.strip()]
    score = defaultdict(Counter)
    failures = Counter()
    rows = []
    with Session(engine) as db:
        for s in samples:
            failure, language, intent = await run_one(db, s)
            action = s["gold"]["action"]
            groups = [("overall", "all"), ("action", action), ("by language", s["language"])]
            for group in groups:
                score[group]["total"] += 1
                score[group]["ok"] += failure is None
            if s["customer_turns"]:
                score[("detection", "language")]["total"] += 1
                score[("detection", "language")]["ok"] += language == {
                    "en": "english", "hi": "hindi", "ta": "tamil"}.get(s["language"], s["language"])
                if action in INTENTS:
                    score[("detection", "intent (first message)")]["total"] += 1
                    score[("detection", "intent (first message)")]["ok"] += intent in INTENTS[action]
            if failure:
                failures[f"{action}: {failure}"] += 1
                rows.append({"id": s["conversation_id"], "language": s["language"],
                             "action": action, "failure": failure})

    lines = [f"# Evaluation: {len(samples)} sample conversations (fake TMS)", "",
             "| Group | Name | Passed | Total | Accuracy |", "|---|---|---|---|---|"]
    for (group, name), c in sorted(score.items()):
        lines.append(f"| {group} | {name} | {c['ok']} | {c['total']} | {c['ok'] / c['total']:.0%} |")
    lines += ["", "## Failure categories", ""]
    lines += [f"- {reason}: {n}" for reason, n in failures.most_common()]
    lines += ["", "Notes: close_politely, redirect and no_promise are approximate checks.",
              "AI API cost is INR 0 because no LLM is called; messaging and hosting are not included."]
    Path("evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")
    Path("evaluation_failures.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("\n".join(lines))


asyncio.run(main())
