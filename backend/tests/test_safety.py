import json
from datetime import datetime, timedelta

import pytest

from app.models.domain import ConversationModel
from app.services.conversation_service import ConversationService as Service
from tests.test_writeback import chat, tms  # noqa: F401  (shared fixtures)


@pytest.mark.asyncio
async def test_discount_is_declined_without_writes(chat, tms):
    assert "cannot offer discounts" in await chat("give me a discount")
    assert tms["writes"] == []


@pytest.mark.asyncio
async def test_abuse_goes_to_ops(chat, tms):
    assert "Our team" in await chat("you useless idiots")
    assert chat.db.query(ConversationModel).one().current_step == "human"


def test_one_reminder_then_ops(chat):
    later = datetime.utcnow() + timedelta(hours=25)
    assert Service.send_reminders(chat.db, later)["reminded"] == 1
    assert Service.send_reminders(chat.db, later)["reminded"] == 0
    final = Service.send_reminders(chat.db, later + timedelta(hours=25))
    assert final == {"reminded": 0, "handed_to_ops": 1}


@pytest.mark.asyncio
async def test_opted_out_phone_is_never_messaged_again(chat, tms):
    await chat("STOP")
    again = Service.start_conversation(chat.db, "TEST2", {
        "awb": "TEST2", "reason_code": "CUSTOMER_NOT_REACHABLE", "cod_amount": 1,
        "customer": {"name": "Test", "phone": "9000000000"},
        "address": {"line1": "1 Test", "city": "Test", "pincode": "560001"},
    })
    assert again["messages"] == []
    later = datetime.utcnow() + timedelta(hours=25)
    assert Service.send_reminders(chat.db, later)["reminded"] == 0
