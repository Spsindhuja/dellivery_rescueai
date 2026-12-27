import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.tms import SandboxTMSClient
from app.db import Base, get_db
from app.main import app


@pytest.fixture
def client(monkeypatch):
    # In-memory database and a fake TMS: no network, no real data
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)

    def test_db():
        with Session(engine) as session:
            yield session

    async def fake_get(self, awb):
        if awb != "TEST1":
            return None
        return {
            "awb": "TEST1", "reason_code": "ADDRESS_ISSUE", "cod_amount": 499,
            "customer": {"name": "Test Person", "phone": "9000000000"},
            "address": {"line1": "1 Test Street", "city": "Bengaluru",
                        "pincode": "560001"},
        }

    monkeypatch.setattr(SandboxTMSClient, "get_ndr_event", fake_get)
    app.dependency_overrides[get_db] = test_db
    yield TestClient(app)
    app.dependency_overrides.clear()


START = "/api/eval/conversations"


def test_exact_contract(client):
    start = client.post(START, json={"awb": "TEST1", "tms_api_key": "fake"})
    assert start.status_code == 200
    body = start.json()
    assert set(body) == {"conversation_id", "messages"}
    assert set(body["messages"][0]) == {"text"}

    reply = client.post(f"{START}/{body['conversation_id']}/messages",
                        json={"text": "hello"})
    assert reply.status_code == 200
    assert set(reply.json()) == {"messages"}
    assert set(reply.json()["messages"][0]) == {"text"}


def test_errors_have_correct_status(client):
    assert client.post(START, json={"awb": "NOPE", "tms_api_key": "fake"}).status_code == 404
    assert client.post(f"{START}/nope/messages", json={"text": "hi"}).status_code == 404
