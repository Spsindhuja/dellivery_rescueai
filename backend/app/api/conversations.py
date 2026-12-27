"""Conversation Agent API for Dellivery RescueAI."""

from typing import Dict, Any

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_db
from app.api.tms import SandboxTMSClient
from app.services.conversation_service import ConversationService, remember_api_key

from app.schemas.conversation import (
    ConversationState,
    IntentType,
    Language,
    ConversationMessage,
    ConversationOutcome,
    BusinessRules,
    IntentExtractor,
    LanguageDetector,
)


class StartConversationRequest(BaseModel):
    awb: str = Field(..., description="Air Waybill number")
    tms_api_key: str = ""


class ProcessMessageRequest(BaseModel):
    text: str = Field(..., description="Customer message text")
    tms_api_key: str = ""


router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post("/start", response_model=Dict[str, Any])
async def start_conversation(
    request: StartConversationRequest,
    db: Session = Depends(get_db),
):
    """Start a new conversation for an NDR shipment."""

    tms_client = SandboxTMSClient(api_key=request.tms_api_key)

    try:
        ndr_data = await tms_client.get_ndr_event(request.awb)
    finally:
        await tms_client.close()

    if not ndr_data:
        raise HTTPException(status_code=404, detail="NDR not found")

    try:
        result = ConversationService.start_conversation(db, request.awb, ndr_data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    remember_api_key(result["conversation_id"], request.tms_api_key)
    return result


@router.post("/{conversation_id}/message", response_model=Dict[str, Any])
async def process_customer_message(
    conversation_id: str,
    request: ProcessMessageRequest,
    db: Session = Depends(get_db),
):
    """Process customer message."""

    result = await ConversationService.process_message(
        db,
        conversation_id,
        request.text,
        request.tms_api_key
    )

    if "error" in result:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    return result