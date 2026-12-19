import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp, composite


class UserDecision(Base):
    __tablename__ = "user_decisions"
    analysis_session_id = mapped_column(sa.Uuid, nullable=False)
    user_id = reference("users")
    intervention_id = mapped_column(sa.Uuid, nullable=False)
    decision_type = choice(
        "decision_type",
        "continue cancel verify request_assistance report dismiss_warning",
    )
    sanitized_reason = mapped_column(sa.Text, nullable=True)
    decided_at = timestamp()
    __table_args__ = (
        composite("analysis_session_id user_id", "analysis_sessions", "id user_id"),
        composite(
            "intervention_id analysis_session_id",
            "interventions",
            "id analysis_session_id",
        ),
        sa.Index("ix_decision_session", "analysis_session_id"),
    )
