from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.tms import SandboxTMSClient
from app.db import Base
from app.models.domain import NDREventModel
from app.schemas.conversation import IST
from app.services.conversation_service import ConversationService as Service


def next_day():
    day = datetime.now(IST).date() + timedelta(days=1)
    if day.weekday() == 6:
        day += timedelta(days=1)
    return day.isoformat()


@pytest.fixture
def tms(monkeypatch):
    """A fake TMS. Set tms["works"] = False to make writes do nothing."""
    state = {"works": True, "writes": [], "shipment": {"status": "NDR", "opted_out": False}}

    async def reattempt(self, awb, date, slot, note="", idempotency_key=None):
        state["writes"].append((date, slot))
        if state["works"]:
            state["shipment"].update(status="REATTEMPT_SCHEDULED",
                                     next_attempt={"date": date, "slot": slot})
        return {"write_back_succeeded": True}

    async def opt_out(self, awb, idempotency_key=None):
        state["shipment"]["opted_out"] = True

    async def shipment(self, awb):
        return state["shipment"]

    monkeypatch.setattr(SandboxTMSClient, "schedule_reattempt", reattempt)
    monkeypatch.setattr(SandboxTMSClient, "opt_out_customer", opt_out)
    monkeypatch.setattr(SandboxTMSClient, "get_shipment", shipment)
    return state


@pytest.fixture
def chat():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        cid = Service.start_conversation(db, "TEST1", {
            "awb": "TEST1", "reason_code": "CUSTOMER_NOT_REACHABLE", "cod_amount": 1,
            "customer": {"name": "Test", "phone": "9000000000"},
            "address": {"line1": "1 Test", "city": "Test", "pincode": "560001"},
        })["conversation_id"]

        async def say(text):
            result = await Service.process_message(db, cid, text, "fake")
            return " ".join(m["text"] for m in result["messages"])

        say.db = db
        yield say


@pytest.mark.asyncio
async def test_writes_only_after_yes_and_verifies(chat, tms):
    day = next_day()
    assert "Which day" in await chat("yes")
    assert "Which time" in await chat(day)
    assert "Shall I" in await chat("evening")
    assert tms["writes"] == []
    assert "is scheduled" in await chat("yes")
    assert tms["writes"] == [(day, "evening")]
    assert chat.db.query(NDREventModel).one().final_outcome == "reattempt_scheduled"
    await chat("yes")
    assert len(tms["writes"]) == 1


@pytest.mark.asyncio
async def test_never_claims_success_if_read_back_differs(chat, tms):
    tms["works"] = False
    await chat(f"{next_day()} morning")
    assert "not scheduled" in await chat("yes")
    assert chat.db.query(NDREventModel).one().final_outcome is None


@pytest.mark.asyncio
async def test_no_and_changes_do_not_write(chat, tms):
    await chat(f"{next_day()} morning")
    assert "Shall I" in await chat("no, make it evening")
    assert "Which day" in await chat("no")
    assert tms["writes"] == []


@pytest.mark.asyncio
async def test_hindi_replies_and_bad_date(chat, tms):
    assert "3 दिन" in await chat("2020-01-01 को भेजो")
    assert tms["writes"] == []


@pytest.mark.asyncio
async def test_stop(chat, tms):
    assert "opt-out is recorded" in await chat("STOP")
    assert await chat("hello") == ""
