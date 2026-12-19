import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp, utcnow, composite


class FraudReport(Base):
    document = mapped_column(sa.LargeBinary)
    __tablename__ = "fraud_reports"
    analysis_session_id = mapped_column(sa.Uuid, nullable=False)
    user_id = reference("users")
    report_type = mapped_column(sa.String(255), nullable=False)
    report_status = choice(
        "report_status",
        "draft ready_for_review user_confirmed externally_submitted",
        default="draft",
    )
    sanitized_summary = mapped_column(sa.Text, nullable=False)
    evidence_references = mapped_column(sa.JSON(none_as_null=True), nullable=True)
    external_reference = mapped_column(sa.String(255), nullable=True)
    submission_source = mapped_column(sa.String(255), nullable=True)
    created_at = timestamp()
    updated_at = timestamp(onupdate=utcnow)
    __table_args__ = (
        sa.CheckConstraint(
            "(report_status <> 'externally_submitted' AND submission_source IS NULL) OR (report_status = 'externally_submitted' AND submission_source IS NOT NULL AND submission_source IN ('user_reported','authorized_integration'))",
            name="provenance",
        ),
        composite("analysis_session_id user_id", "analysis_sessions", "id user_id"),
        sa.Index("ix_report_session", "analysis_session_id"),
    )
