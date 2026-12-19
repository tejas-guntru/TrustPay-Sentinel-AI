import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp


class ModelResult(Base):
    __tablename__ = "model_results"
    analysis_session_id = reference("analysis_sessions")
    model_name = mapped_column(sa.String(255), nullable=False)
    model_version = mapped_column(sa.String(255), nullable=False)
    execution_status = choice(
        "execution_status", "completed failed skipped insufficient_evidence"
    )
    risk_score = mapped_column(sa.Float, nullable=True)
    confidence = mapped_column(sa.Float, nullable=True)
    risk_level = choice(
        "risk_level", "low medium high critical unknown", default="unknown"
    )
    reason_codes = mapped_column(sa.JSON(none_as_null=True), nullable=True)
    evidence_references = mapped_column(sa.JSON(none_as_null=True), nullable=True)
    execution_time_ms = mapped_column(sa.Integer, nullable=True)
    error_code = mapped_column(sa.String(255), nullable=True)
    created_at = timestamp()
    __table_args__ = (
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
        sa.CheckConstraint("risk_score BETWEEN 0 AND 100", name="score"),
        sa.CheckConstraint("execution_time_ms >= 0", name="duration"),
        sa.CheckConstraint(
            "execution_status = 'completed' OR (risk_score IS NULL AND risk_level = 'unknown')",
            name="unavailable",
        ),
    )
