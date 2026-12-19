import sqlalchemy as sa
from sqlalchemy.orm import mapped_column, relationship
from app.database.base import Base, choice, timestamp, utcnow


class Recipient(Base):
    __tablename__ = "recipients"
    recipient_identifier_hash = mapped_column(sa.String(255), nullable=False)
    masked_identifier = mapped_column(sa.String(255), nullable=False)
    identifier_type = choice(
        "identifier_type", "upi_id merchant_id phone_reference organization_reference"
    )
    display_name = mapped_column(sa.String(255), nullable=True)
    reputation_status = choice(
        "reputation_status",
        "unknown reported under_review verified_by_authorized_source",
        default="unknown",
    )
    created_at = timestamp()
    updated_at = timestamp(onupdate=utcnow)
    recipient_interactions = relationship("RecipientInteraction", passive_deletes="all")
    scam_events = relationship("ScamEvent", passive_deletes="all")
    __table_args__ = (
        sa.CheckConstraint("length(recipient_identifier_hash) = 64", name="digest"),
        sa.UniqueConstraint("recipient_identifier_hash"),
    )
