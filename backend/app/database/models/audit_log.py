import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, timestamp


class AuditLog(Base):
    __tablename__ = "audit_logs"
    actor_user_id = reference("users")
    request_id = mapped_column(sa.Uuid, nullable=False)
    action = mapped_column(sa.String(255), nullable=False)
    entity_type = mapped_column(sa.String(255), nullable=False)
    entity_id = mapped_column(sa.Uuid, nullable=False)
    sanitized_metadata = mapped_column(sa.JSON(none_as_null=True), nullable=False)
    previous_hash = mapped_column(sa.String(255), nullable=True)
    entry_hash = mapped_column(sa.String(255), nullable=True)
    occurred_at = timestamp()
    __table_args__ = (sa.Index("ix_audit_request", "request_id"),)
