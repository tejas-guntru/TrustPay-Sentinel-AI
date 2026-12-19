import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp, composite


class RecipientInteraction(Base):
    __tablename__ = "recipient_interactions"
    analysis_session_id = mapped_column(sa.Uuid, nullable=False)
    user_id = reference("users")
    recipient_id = reference("recipients")
    interaction_type = choice(
        "interaction_type",
        "payment_request payment_attempt confirmed_payment cancelled_payment verification_request reported_interaction",
    )
    amount_minor_units = mapped_column(sa.BigInteger, nullable=True)
    currency = mapped_column(sa.String(255), nullable=False, default="INR")
    interaction_status = choice(
        "interaction_status",
        "requested pending attempted cancelled reported confirmed failed verified",
    )
    interaction_source = choice(
        "interaction_source", "user_reported authorized_provider"
    )
    occurred_at = timestamp()
    created_at = timestamp()
    __table_args__ = (
        sa.CheckConstraint(
            "amount_minor_units BETWEEN 0 AND 9223372036854775807 AND amount_minor_units = CAST(amount_minor_units AS BIGINT)",
            name="amount",
        ),
        sa.CheckConstraint("length(currency)=3", name="currency"),
        sa.CheckConstraint(
            "(interaction_type <> 'confirmed_payment' AND interaction_status NOT IN ('confirmed','verified')) OR interaction_source = 'authorized_provider'",
            name="confirmation",
        ),
        composite("analysis_session_id user_id", "analysis_sessions", "id user_id"),
        sa.Index("ix_interaction_history", "user_id", "recipient_id", "occurred_at"),
    )
