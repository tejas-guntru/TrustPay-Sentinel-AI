import sqlalchemy as sa
from sqlalchemy.orm import mapped_column, relationship
from app.database.base import Base, reference, choice, timestamp, UTCDateTime, utcnow


class AnalysisSession(Base):
    analyst_id = mapped_column(sa.Uuid)
    __tablename__ = "analysis_sessions"
    user_id = reference("users")
    request_id = mapped_column(sa.Uuid, nullable=False)
    session_type = mapped_column(sa.String(255), nullable=False)
    status = choice(
        "status", "pending processing completed failed cancelled", default="pending"
    )
    execution_state = mapped_column(sa.String(24))
    client_request_id = mapped_column(sa.String(64))
    request_digest = mapped_column(sa.String(64))
    schema_version = mapped_column(sa.String(8))
    attempt = mapped_column(sa.Integer)
    parent_id = mapped_column(sa.Uuid)
    expires_at = mapped_column(UTCDateTime)
    processing_at = mapped_column(UTCDateTime)
    failure_code = mapped_column(sa.String(48))
    started_at = timestamp()
    completed_at = mapped_column(UTCDateTime, nullable=True)
    created_at = timestamp()
    updated_at = timestamp(onupdate=utcnow)
    input_records = relationship("InputRecord", passive_deletes="all")
    model_results = relationship("ModelResult", passive_deletes="all")
    scam_events = relationship(
        "ScamEvent", passive_deletes="all", foreign_keys="ScamEvent.analysis_session_id"
    )
    risk_assessments = relationship("RiskAssessment", passive_deletes="all")
    interventions = relationship("Intervention", passive_deletes="all")
    user_decisions = relationship(
        "UserDecision",
        passive_deletes="all",
        foreign_keys="UserDecision.analysis_session_id",
    )
    evidence_records = relationship("Evidence", passive_deletes="all")
    fraud_reports = relationship(
        "FraudReport",
        passive_deletes="all",
        foreign_keys="FraudReport.analysis_session_id",
    )
    recipient_interactions = relationship(
        "RecipientInteraction",
        passive_deletes="all",
        foreign_keys="RecipientInteraction.analysis_session_id",
    )
    __table_args__ = (
        sa.CheckConstraint("completed_at >= started_at", name="chronology"),
        sa.UniqueConstraint("id", "user_id"),
        sa.UniqueConstraint("request_id"),
        sa.Index("uq_execution_attempt","user_id","client_request_id","attempt",unique=True),
        sa.Index("ix_execution_expiry","user_id","expires_at"),
        sa.Index("ix_owner_history", "user_id", "started_at"),
    )
