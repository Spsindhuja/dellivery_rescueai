"""Evaluation endpoints. The assessment fixes these request/response shapes."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.tms import SandboxTMSClient
from app.db import get_db
from app.services.conversation_service import ConversationService, remember_api_key


class EvalStartConversation(BaseModel):
    awb: str = Field(..., description="Air Waybill number")
    tms_api_key: str = Field(..., description="TMS API key for reading NDR")


class EvalMessage(BaseModel):
    text: str = Field(..., description="Customer message text")


class EvalText(BaseModel):
    text: str


class EvalStartResponse(BaseModel):
    conversation_id: str
    messages: List[EvalText]


class EvalMessageResponse(BaseModel):
    messages: List[EvalText]


router = APIRouter(prefix="/eval", tags=["Evaluation"])


@router.post("/conversations", response_model=EvalStartResponse)
async def eval_start_conversation(
    request: EvalStartConversation,
    db: Session = Depends(get_db),
):
    """Start a conversation for automated evaluation."""
    client = SandboxTMSClient(api_key=request.tms_api_key)
    try:
        ndr_data = await client.get_ndr_event(request.awb)
    except HTTPException as error:
        # Pass on useful status codes, but not the raw TMS response
        code = error.status_code if error.status_code in (401, 403, 404, 429) else 502
        raise HTTPException(status_code=code, detail="Could not read the NDR from TMS")
    finally:
        await client.close()

    if not ndr_data:
        raise HTTPException(status_code=404, detail="NDR not found")

    try:
        result = ConversationService.start_conversation(db, request.awb, ndr_data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    remember_api_key(result["conversation_id"], request.tms_api_key)

    return EvalStartResponse(
        conversation_id=result["conversation_id"],
        messages=[EvalText(text=m["text"]) for m in result["messages"]],
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=EvalMessageResponse,
)
async def eval_process_message(
    conversation_id: str,
    request: EvalMessage,
    db: Session = Depends(get_db),
):
    """Process a customer message in an evaluation conversation."""
    result = await ConversationService.process_message(db, conversation_id, request.text)

    if "error" in result:
        raise HTTPException(status_code=result["status_code"], detail=result["error"])

    return EvalMessageResponse(
        messages=[
            EvalText(text=m["text"])
            for m in result.get("messages", [])
            if m.get("role") == "agent"
        ]
    )
