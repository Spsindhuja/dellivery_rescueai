import pytest

from app.api.tms import SandboxTMSClient
from app.services.actions import OPT_OUT, parse_address
from tests.test_writeback import chat, tms  # noqa: F401  (shared fixtures)

ADDRESS = "Flat 302, Shanti Apartments, near SBI ATM, pincode 560038"


@pytest.fixture
def actions(monkeypatch, tms):
    """Fake writes that change nothing, so tests control the read-back."""
    state = {"writes": 0, "works": True, "serviceable": True}

    async def prepaid(self, awb, mode="prepaid", idempotency_key=None):
        state["writes"] += 1
        if state["works"]:
            tms["shipment"]["payment_mode"] = "PREPAID_PENDING"

    async def rto(self, awb, reason="", idempotency_key=None):
        state["writes"] += 1
        if state["works"]:
            tms["shipment"]["status"] = "RTO_CONFIRMED"

    async def pincode(self, pin):
        return {"serviceable": state["serviceable"]}

    monkeypatch.setattr(SandboxTMSClient, "set_payment_mode", prepaid)
    monkeypatch.setattr(SandboxTMSClient, "confirm_rto", rto)
    monkeypatch.setattr(SandboxTMSClient, "check_pincode", pincode)
    return state


@pytest.mark.asyncio
@pytest.mark.parametrize("text,done", [("can I pay online?", "payment link"),
                                       ("cancel it", "will be returned")])
async def test_write_needs_yes(chat, actions, text, done):
    assert "Shall I" in await chat(text)
    assert actions["writes"] == 0
    assert done in await chat("yes")
    assert actions["writes"] == 1


@pytest.mark.asyncio
async def test_no_success_claim_without_read_back(chat, actions):
    actions["works"] = False
    await chat("cancel it")
    assert "could not confirm" in await chat("yes")


@pytest.mark.asyncio
async def test_unserviceable_pincode_is_not_written(chat, actions):
    actions["serviceable"] = False
    assert "cannot deliver" in await chat("Address is wrong. " + ADDRESS)


def test_address_parsing():
    assert parse_address("The address is wrong. It is " + ADDRESS) == {
        "line1": "Flat 302, Shanti Apartments", "landmark": "SBI ATM",
        "pincode": "560038"}


@pytest.mark.parametrize("text,stops", [
    ("STOP", True), ("stop bhejna band karo", True),
    ("stop wasting my time", False), ("bus stop ke paas", False)])
def test_opt_out_wording(text, stops):
    assert bool(OPT_OUT.search(text)) is stops
