"""Database models for Dellivery RescueAI."""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Boolean,
    Text,
    Index,
)
from sqlalchemy.sql import func

from app.config import settings
from app.db import Base


# ============================================================
# Shipment NDR Event Model
# ============================================================

class NDREventModel(Base):
    """Model for NDR events received from TMS."""

    __tablename__ = "ndr_events"

    id = Column(Integer, primary_key=True, index=True)
    awb = Column(String(50), unique=True, nullable=False, index=True)
    customer_name = Column(String(200), nullable=False)
    customer_phone = Column(String(20), nullable=False)
    ndr_reason_code = Column(String(50), nullable=False)
    ndr_reason = Column(Text, nullable=False)
    order_value = Column(Float, nullable=False)
    delivery_address = Column(Text, nullable=False)
    pincode = Column(String(10), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    shipment_id = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Conversation state
    conversation_id = Column(String(50), nullable=True, index=True)
    state = Column(String(20), nullable=False, default="initial")
    final_outcome = Column(String(50), nullable=True)
    language = Column(String(20), nullable=False, default="english")

    # Collected customer information
    preferred_delivery_date = Column(String(10), nullable=True)
    preferred_delivery_slot = Column(String(20), nullable=True)
    corrected_address = Column(Text, nullable=True)
    pincode_verified = Column(String(10), nullable=True)
    landmark = Column(String(200), nullable=True)
    prepaid_preference = Column(Boolean, nullable=True)

    # TMS write-back tracking
    tms_write_back_id = Column(String(50), nullable=True)
    tms_write_back_status = Column(String(20), nullable=True, default="pending")
    tms_write_back_timestamp = Column(DateTime(timezone=True), nullable=True)
    tms_operation = Column(String(50), nullable=True)
    write_back_result = Column(Text, nullable=True)  # JSON string

    # Timeline tracking
    ndr_received_at = Column(DateTime(timezone=True), nullable=True)
    customer_contacted_at = Column(DateTime(timezone=True), nullable=True)
    customer_response_at = Column(DateTime(timezone=True), nullable=True)
    intent_detected_at = Column(DateTime(timezone=True), nullable=True)
    information_collected_at = Column(DateTime(timezone=True), nullable=True)
    validation_result_at = Column(DateTime(timezone=True), nullable=True)
    final_outcome_at = Column(DateTime(timezone=True), nullable=True)


# ============================================================
# Conversation Model
# ============================================================

class ConversationModel(Base):
    """Model for conversation state."""

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String(50), unique=True, nullable=False, index=True)
    awb = Column(String(50), nullable=False, index=True)
    customer_phone = Column(String(20), nullable=False)

    # State
    state = Column(String(20), nullable=False, default="initial")
    current_step = Column(String(50), nullable=False, default="greeting")

    # Messages (stored as JSON)
    messages = Column(Text, nullable=False, default="[]")  # JSON list of message objects

    # Outcome
    final_outcome = Column(String(50), nullable=True)
    language = Column(String(20), nullable=False, default="english")

    # Collected information
    preferred_delivery_date = Column(String(10), nullable=True)
    preferred_delivery_slot = Column(String(20), nullable=True)
    corrected_address = Column(Text, nullable=True)
    pincode = Column(String(10), nullable=True)
    landmark = Column(String(200), nullable=True)
    prepaid_preference = Column(Boolean, nullable=True)

    # TMS write-back
    tms_operation = Column(String(50), nullable=True)
    tms_write_back_result = Column(Text, nullable=True)  # JSON string
    tms_write_back_status = Column(String(20), nullable=True, default="pending")

    # STOP handling
    is_stopped = Column(Boolean, nullable=False, default=False)
    stop_timestamp = Column(DateTime(timezone=True), nullable=True)

    # Human takeover state
    is_human_takeover = Column(Boolean, nullable=False, default=False)
    human_operator_id = Column(String(50), nullable=True)
    takeover_timestamp = Column(DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


# ============================================================
# KPI Metrics Model
# ============================================================

class KMIMetricsModel(Base):
    """Model for KPI metrics snapshots."""

    __tablename__ = "kpi_metrics"

    id = Column(Integer, primary_key=True, index=True)
    snapshot_time = Column(DateTime(timezone=True), server_default=func.now())

    total_ndr_shipments = Column(Integer, nullable=False, default=0)
    contacted_customers = Column(Integer, nullable=False, default=0)
    resolved_conversations = Column(Integer, nullable=False, default=0)
    rescued_shipments = Column(Integer, nullable=False, default=0)
    rto_confirmed = Column(Integer, nullable=False, default=0)
    rescue_percentage = Column(Float, nullable=False, default=0.0)
    average_resolution_time = Column(Float, nullable=True, default=0.0)

    # Per-language breakdown
    language_english = Column(Integer, nullable=False, default=0)
    language_hindi = Column(Integer, nullable=False, default=0)
    language_hinglish = Column(Integer, nullable=False, default=0)
    language_tamil = Column(Integer, nullable=False, default=0)


# ============================================================
# Indexes and Constraints
# ============================================================

# Composite index for common queries
Index("ix_ndr_events_awb_state", NDREventModel.awb, NDREventModel.state)

# Index for conversation lookups
Index("ix_conversations_awb_state", ConversationModel.awb, ConversationModel.state)

# Index for timeline queries
Index("ix_ndr_events_timestamp", NDREventModel.timestamp.desc())


# ============================================================
# Helper Functions
# ============================================================

def init_models():
    """Initialize database models (create tables)."""
    from app.db import engine
    Base.metadata.create_all(bind=engine)


def get_table_names():
    """Get all table names."""
    from app.db import engine
    return Base.metadata.tables.keys()