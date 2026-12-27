"""Fetch one real NDR, start a conversation, then read it back from the database."""
import asyncio

from app.api.tms import NDROperationsClient
from app.db import SessionLocal
from app.models.domain import NDREventModel
from app.services.conversation_service import ConversationService

AWB = "DLV829A100000"


async def main():
    client = NDROperationsClient()  # reads the key from .env
    try:
        data = await client.get_ndr_event(AWB)
    finally:
        await client.close()
    if not data:
        raise SystemExit("NDR not found")

    with SessionLocal() as db:
        result = ConversationService.start_conversation(db, AWB, data)

    with SessionLocal() as db:
        row = db.query(NDREventModel).filter_by(awb=AWB).one()
        print("Conversation:", result["conversation_id"])
        print("Reason code:", row.ndr_reason_code, "| matches TMS:", row.ndr_reason_code == data["reason_code"])
        print("COD amount matches TMS:", row.order_value == data["cod_amount"])
        print("Phone matches TMS:", row.customer_phone == data["customer"]["phone"])
        print("Pincode matches TMS:", row.pincode == str(data["address"]["pincode"]))
        print("TMS language:", data["customer"].get("preferred_language"), "| stored:", row.language)


asyncio.run(main())
