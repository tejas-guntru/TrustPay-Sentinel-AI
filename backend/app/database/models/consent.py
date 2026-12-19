import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, UTCDateTime, timestamp


class Consent(Base):
    __tablename__ = "user_consents"
    user_id = reference("users")
    consent_type = choice(
        "consent_type",
        "payment_history message_analysis screenshot_analysis voice_analysis trusted_contact evidence_storage",
    )
    consent_status = choice("consent_status", "granted denied revoked")
    policy_version = mapped_column(sa.String(255), nullable=False)
    granted_at = mapped_column(UTCDateTime, nullable=True)
    revoked_at = mapped_column(UTCDateTime, nullable=True)
    created_at = timestamp()
    __table_args__ = (
        sa.CheckConstraint(
            "(consent_status='granted' AND granted_at IS NOT NULL AND revoked_at IS NULL) OR (consent_status='denied' AND granted_at IS NULL AND revoked_at IS NULL) OR (consent_status='revoked' AND granted_at IS NOT NULL AND revoked_at IS NOT NULL AND revoked_at >= granted_at)",
            name="history",
        ),
        sa.Index("ix_consent_history", "user_id", "consent_type", "created_at"),
    )
