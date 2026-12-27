import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models.domain import NDREventModel
from app.services.conversation_service import ConversationService


def sample(language="ta"):
    # Made-up test data, used only inside an in-memory database
    return {
        "awb": "TEST1", "reason_code": "CUSTOMER_NOT_REACHABLE",
        "courier_remark": "Phone not answered", "cod_amount": 499,
        "customer": {"name": "Test Person", "phone": "9000000000",
                     "preferred_language": language},
        "address": {"line1": "1 Test Street", "city": "Bengaluru", "pincode": "560001"},
    }


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.mark.parametrize("code,expected", [
    ("en", "english"), ("hi", "hindi"), ("ta", "tamil"), (None, "english"),
])
def test_mapping_and_language(db, code, expected):
    ConversationService.start_conversation(db, "TEST1", sample(code))
    db.expire_all()
    row = db.query(NDREventModel).one()
    assert row.ndr_reason_code == "CUSTOMER_NOT_REACHABLE"
    assert row.customer_name == "Test Person"
    assert row.order_value == 499
    assert row.pincode == "560001"
    assert row.language == expected


def test_missing_phone_is_rejected(db):
    data = sample()
    del data["customer"]["phone"]
    with pytest.raises(ValueError, match="customer.phone"):
        ConversationService.start_conversation(db, "TEST1", data)
    assert db.query(NDREventModel).count() == 0
