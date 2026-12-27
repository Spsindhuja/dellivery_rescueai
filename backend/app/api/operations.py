"""Operations API for Dellivery RescueAI.

Handles operations dashboard data, shipment timelines,
human takeover, STOP requests and TMS operations.
"""

import json
import logging
import re
from datetime import datetime
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel, Field

from sqlalchemy.orm import Session

from app.db import get_db
from app.models.domain import (
    NDREventModel,
    ConversationModel,
    KMIMetricsModel,
)

from app.schemas.conversation import (
    ConversationState,
    ConversationOutcome,
    IntentType,
    Language,
)

from app.api.tms import SandboxTMSClient
from app.services.actions import pincode_serviceable, write_and_verify
from app.services.conversation_service import _opt_out
from app.utils.pii import mask_pii


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/operations",
    tags=["Operations"]
)


# ============================================================
# Request and Response Models
# ============================================================

class KPIMetrics(BaseModel):
    total_ndr_shipments: int = 0
    contacted_customers: int = 0
    resolved_conversations: int = 0
    avg_minutes_to_resolve: float = 0
    rescued_shipments: int = 0
    rto_confirmed: int = 0
    rescue_percentage: float = 0.0
    average_resolution_time: float = 0.0


class ShipmentSummary(BaseModel):
    awb: str
    customer_identifier: str
    ndr_reason: str
    status: str
    language: str
    last_activity: str
    action: str


class FilterParams(BaseModel):
    ndr_reason: Optional[str] = None
    status: Optional[str] = None
    language: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    search_awb: Optional[str] = None


class TakeoverRequest(BaseModel):
    manual_message: str


class ConfirmRTORequest(BaseModel):
    tms_api_key: str = ""


class UpdateAddressRequest(BaseModel):
    line1: str
    landmark: str
    city: str
    pincode: str
    tms_api_key: str = ""


# ============================================================
# KPI Metrics
# ============================================================

@router.get("/kpi-metrics", response_model=KPIMetrics)
async def get_kpi_metrics(
    db: Session = Depends(get_db),
):
    """Return dashboard metrics calculated from database records."""

    total = db.query(NDREventModel).count()

    contacted = db.query(NDREventModel).filter(
        NDREventModel.customer_contacted_at.isnot(None)
    ).count()

    resolved = db.query(NDREventModel).filter(
        NDREventModel.final_outcome.isnot(None)
    ).count()

    rescued = db.query(NDREventModel).filter(
        NDREventModel.final_outcome.in_([
            "reattempt_scheduled",
            "address_updated",
            "prepaid_pending",
        ])
    ).count()

    rto = db.query(NDREventModel).filter(
        NDREventModel.final_outcome == "rto_confirmed"
    ).count()

    percentage = (rescued / total * 100) if total else 0.0

    times = [(r.final_outcome_at - r.customer_contacted_at).total_seconds() / 60
             for r in db.query(NDREventModel).all()
             if r.final_outcome_at and r.customer_contacted_at]
    return KPIMetrics(
        avg_minutes_to_resolve=round(sum(times) / len(times), 1) if times else 0,
        total_ndr_shipments=total,
        contacted_customers=contacted,
        resolved_conversations=resolved,
        rescued_shipments=rescued,
        rto_confirmed=rto,
        rescue_percentage=round(percentage, 2),
    )


# ============================================================
# Shipment Listing
# ============================================================

@router.get("/shipments", response_model=List[ShipmentSummary])
async def list_shipments(
    filters: FilterParams = Depends(),
    db: Session = Depends(get_db),
):
    """List NDR shipments with optional filters."""

    query = db.query(NDREventModel)

    if filters.ndr_reason:
        query = query.filter(
            NDREventModel.ndr_reason.ilike(
                f"%{filters.ndr_reason}%"
            )
        )

    if filters.status:
        query = query.filter(
            NDREventModel.state == filters.status
        )

    if filters.language:
        query = query.filter(
            NDREventModel.language == filters.language
        )

    if filters.search_awb:
        query = query.filter(
            NDREventModel.awb.ilike(
                f"%{filters.search_awb}%"
            )
        )

    if filters.date_from:
        query = query.filter(
            NDREventModel.timestamp >= filters.date_from
        )

    if filters.date_to:
        query = query.filter(
            NDREventModel.timestamp <= filters.date_to
        )

    records = query.order_by(
        NDREventModel.timestamp.desc()
    ).all()

    results = []

    for record in records:
        results.append(
            ShipmentSummary(
                awb=record.awb,
                customer_identifier=mask_pii(
                    record.customer_phone or ""
                ),
                ndr_reason=record.ndr_reason,
                status=record.state,
                language=record.language,
                last_activity=str(
                    record.final_outcome_at
                    or record.customer_response_at
                    or record.customer_contacted_at
                    or record.timestamp
                ),
                action=(
                    "view"
                    if record.conversation_id
                    else "start_conversation"
                ),
            )
        )

    return results


# ============================================================
# Shipment Details
# ============================================================

@router.get("/shipments/{awb}")
async def get_shipment_detail(
    awb: str,
    db: Session = Depends(get_db),
):
    """Get shipment and conversation details."""

    shipment = db.query(NDREventModel).filter(
        NDREventModel.awb == awb
    ).first()

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found",
        )

    conversation = None

    if shipment.conversation_id:
        conversation = db.query(ConversationModel).filter(
            ConversationModel.conversation_id
            == shipment.conversation_id
        ).first()

    return {
        "awb": shipment.awb,
        "ndr_reason": shipment.ndr_reason,
        "status": shipment.state,
        "language": shipment.language,
        "final_outcome": shipment.final_outcome,
        "customer_name": shipment.customer_name,
        "phone": mask_pii(shipment.customer_phone),
        "order_value": shipment.order_value,
        "pincode": shipment.pincode,
        "takeover": bool(conversation and conversation.is_human_takeover),
        "stopped": bool(conversation and conversation.is_stopped),
        "conversation_id": shipment.conversation_id,
        "conversation": (
            json.loads(conversation.messages) if conversation else []
        ),
        "created_at": str(shipment.timestamp),
        "updated_at": str(shipment.final_outcome_at),
    }


# ============================================================
# Human Takeover
# ============================================================

@router.post("/shipments/{awb}/takeover")
async def human_takeover(
    awb: str,
    request: TakeoverRequest,
    db: Session = Depends(get_db),
):
    """Pause automated processing and record operator message."""

    shipment = db.query(NDREventModel).filter(
        NDREventModel.awb == awb
    ).first()

    if not shipment or not shipment.conversation_id:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    conversation = db.query(ConversationModel).filter(
        ConversationModel.conversation_id
        == shipment.conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    import json
    from datetime import datetime

    conversation.is_human_takeover = True
    conversation.takeover_timestamp = datetime.utcnow()

    messages = json.loads(conversation.messages or "[]")

    messages.append({
        "role": "operator",
        "text": mask_pii(request.manual_message),
        "timestamp": datetime.utcnow().isoformat(),
    })

    conversation.messages = json.dumps(messages)

    db.commit()

    return {
        "awb": awb,
        "takeover": True,
        "paused": True,
        "status": "human_takeover",
    }


# ============================================================
# Resume AI
# ============================================================

@router.post("/shipments/{awb}/resume-ai")
async def resume_ai(
    awb: str,
    db: Session = Depends(get_db),
):
    """Resume AI processing after human takeover."""

    shipment = db.query(NDREventModel).filter(
        NDREventModel.awb == awb
    ).first()

    if not shipment or not shipment.conversation_id:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    conversation = db.query(ConversationModel).filter(
        ConversationModel.conversation_id
        == shipment.conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    conversation.is_human_takeover = False
    db.commit()

    return {
        "awb": awb,
        "ai_resumed": True,
        "paused": False,
        "status": "ai_resumed",
    }


# ============================================================
# STOP Customer
# ============================================================

@router.post("/shipments/{awb}/stop")
async def stop_conversation(
    awb: str,
    db: Session = Depends(get_db),
):
    """Opt the customer out of automated communication."""

    from datetime import datetime

    shipment = db.query(NDREventModel).filter(
        NDREventModel.awb == awb
    ).first()

    if not shipment or not shipment.conversation_id:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    conversation = db.query(ConversationModel).filter(
        ConversationModel.conversation_id
        == shipment.conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    await _opt_out(conversation, "", Language(conversation.language))

    db.commit()

    return {
        "awb": awb,
        "stopped": True,
        "status": "stopped",
        "tms": conversation.tms_write_back_status,
        "further_messages": False,
    }


# ============================================================
# Confirm RTO
# ============================================================

@router.post("/shipments/{awb}/rto-confirm")
async def confirm_rto(
    awb: str,
    request: ConfirmRTORequest,
    db: Session = Depends(get_db),
):
    """Confirm RTO through the TMS sandbox."""

    ok = await write_and_verify("rto", awb, request.tms_api_key, f"ops-rto-{awb}",
                                {"reason": "confirmed_by_operator"})
    return _finish(db, awb, ok, "rto_confirmed")


@router.post("/shipments/{awb}/update-address")
async def update_corrected_address(awb: str, request: UpdateAddressRequest,
                                   db: Session = Depends(get_db)):
    data = {k: getattr(request, k).strip() for k in ("line1", "landmark", "city", "pincode")}
    if not all(data.values()) or not re.fullmatch(r"\d{6}", data["pincode"]):
        raise HTTPException(400, "All fields are required; pincode must be 6 digits")
    serviceable = await pincode_serviceable(request.tms_api_key, data["pincode"])
    if serviceable is not True:
        raise HTTPException(422 if serviceable is False else 502, "Pincode not serviceable or not checkable")
    ok = await write_and_verify("address", awb, request.tms_api_key,
                                f"ops-address-{awb}-{data['pincode']}", data)
    return _finish(db, awb, ok, "address_updated")


def _finish(db, awb, ok, outcome):
    if not ok:
        raise HTTPException(502, "TMS did not confirm the change")
    row = db.query(NDREventModel).filter(NDREventModel.awb == awb).first()
    if row:
        row.final_outcome, row.state = outcome, "completed"
        row.final_outcome_at = datetime.utcnow()
        db.commit()
    return {"awb": awb, "verified": True, "outcome": outcome}


@router.get("/tms-ndrs")
async def tms_ndrs(page: int = 1):
    """Open NDRs read live from the TMS."""
    client = SandboxTMSClient()
    try:
        return (await client.list_ndr_events(skip=(max(page, 1) - 1) * 50))["data"]
    finally:
        await client.close()


@router.get("/shipments/{awb}/timeline")
async def timeline(awb: str, db: Session = Depends(get_db)):
    ndr = db.query(NDREventModel).filter(NDREventModel.awb == awb).first()
    if not ndr:
        raise HTTPException(404, "Shipment not found")
    events = [(ndr.ndr_received_at, "NDR received: " + ndr.ndr_reason),
              (ndr.customer_contacted_at, "Customer contacted")]
    conv = db.query(ConversationModel).filter(ConversationModel.awb == awb).first()
    for m in json.loads(conv.messages) if conv else []:
        when = m.get("timestamp")
        events.append((datetime.fromisoformat(when) if when else None,
                       f"{m.get('kind') or m['role']}: {mask_pii(m['text'])}"))
    events.append((ndr.tms_write_back_timestamp,
                   f"TMS {ndr.tms_operation}: {ndr.tms_write_back_status}"))
    events.append((ndr.final_outcome_at, f"Outcome: {ndr.final_outcome}"))
    dated = sorted((t.replace(tzinfo=None), e) for t, e in events if t)
    return [{"at": t.isoformat() + "Z", "event": e} for t, e in dated]
