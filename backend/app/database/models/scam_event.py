import sqlalchemy as sa
from sqlalchemy.orm import mapped_column, relationship
from app.database.base import Base, reference, choice, timestamp, composite


class ScamEvent(Base):
    __tablename__ = "scam_events"
    analysis_session_id = mapped_column(sa.Uuid, nullable=False)
    user_id = reference("users")
    recipient_id = mapped_column(
        sa.Uuid, sa.ForeignKey("recipients.id", ondelete="RESTRICT"), index=True
    )
    event_type = choice(
        "event_type",
        "message_received payment_requested qr_received recipient_changed amount_increased verification_requested suspicious_link_detected user_warned payment_cancelled payment_reported",
    )
    channel = choice(
        "channel", "manual sms messaging_app phone_call qr payment_app email"
    )
    event_data = mapped_column(sa.JSON(none_as_null=True), nullable=False)
    occurred_at = timestamp()
    created_at = timestamp()
    outgoing_edges = relationship(
        "GraphEdge", passive_deletes="all", foreign_keys="[GraphEdge.source_event_id]"
    )
    incoming_edges = relationship(
        "GraphEdge", passive_deletes="all", foreign_keys="[GraphEdge.target_event_id]"
    )
    __table_args__ = (
        composite("analysis_session_id user_id", "analysis_sessions", "id user_id"),
        sa.UniqueConstraint("id", "user_id"),
        sa.Index("ix_event_history", "user_id", "occurred_at"),
    )
