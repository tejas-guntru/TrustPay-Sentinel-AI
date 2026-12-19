import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp, UTCDateTime, composite


class Intervention(Base):
    __tablename__ = "interventions"
    analysis_session_id = reference("analysis_sessions")
    risk_assessment_id = mapped_column(sa.Uuid, nullable=False)
    intervention_type = choice(
        "intervention_type",
        "contextual_warning recipient_verification purpose_verification trusted_contact_assistance cooling_off_recommendation dead_mans_switch trustpay_deal",
    )
    intervention_status = choice(
        "intervention_status",
        "pending displayed acknowledged resolved expired cancelled",
        default="pending",
    )
    warning_message = mapped_column(sa.Text, nullable=False)
    verification_questions = mapped_column(sa.JSON(none_as_null=True), nullable=True)
    triggered_at = timestamp()
    resolved_at = mapped_column(UTCDateTime, nullable=True)
    __table_args__ = (
        sa.CheckConstraint("resolved_at >= triggered_at", name="chronology"),
        composite(
            "risk_assessment_id analysis_session_id",
            "risk_assessments",
            "id analysis_session_id",
        ),
        sa.UniqueConstraint("id", "analysis_session_id"),
        sa.Index("ix_warning_assessment", "risk_assessment_id"),
    )
