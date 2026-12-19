import sqlalchemy as sa
from sqlalchemy.orm import mapped_column, relationship
from app.database.base import Base, reference, choice, timestamp


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    analysis_session_id = reference("analysis_sessions")
    assessment_version = mapped_column(sa.Integer, nullable=False)
    final_risk_score = mapped_column(sa.Float, nullable=True)
    confidence = mapped_column(sa.Float, nullable=True)
    risk_level = choice("risk_level", "low medium high critical unknown")
    evidence_sufficiency = mapped_column(sa.String(255), nullable=False)
    reason_codes = mapped_column(sa.JSON(none_as_null=True), nullable=False)
    explanation = mapped_column(sa.Text, nullable=False)
    recommended_action = choice(
        "recommended_action",
        "proceed_with_caution verify_recipient verify_payment_purpose contact_trusted_person recommend_cancellation report_suspicious_activity insufficient_information",
    )
    fusion_engine_version = mapped_column(sa.String(255), nullable=False)
    created_at = timestamp()
    interventions = relationship(
        "Intervention",
        passive_deletes="all",
        foreign_keys="[Intervention.risk_assessment_id]",
    )
    __table_args__ = (
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
        sa.CheckConstraint("final_risk_score BETWEEN 0 AND 100", name="score"),
        sa.CheckConstraint("assessment_version > 0", name="version"),
        sa.UniqueConstraint("id", "analysis_session_id"),
        sa.UniqueConstraint("analysis_session_id", "assessment_version"),
    )
