import sqlalchemy as sa
from sqlalchemy.orm import mapped_column, relationship
from app.database.base import Base, choice, timestamp, utcnow


class User(Base):
    password_hash = mapped_column(sa.String(255))
    session_key = mapped_column(sa.String(64))
    __tablename__ = "users"
    external_auth_id = mapped_column(sa.String(255), nullable=True)
    display_name = mapped_column(sa.String(255), nullable=True)
    preferred_language = choice(
        "preferred_language", "English Telugu Hindi", default="English"
    )
    role = choice("role", "user analyst admin", default="user")
    accessibility_enabled = mapped_column(sa.Boolean, nullable=False, default=False)
    is_active = mapped_column(sa.Boolean, nullable=False, default=True)
    created_at = timestamp()
    updated_at = timestamp(onupdate=utcnow)
    analysis_sessions = relationship("AnalysisSession", passive_deletes="all")
    recipient_interactions = relationship("RecipientInteraction", passive_deletes="all")
    user_consents = relationship("Consent", passive_deletes="all")
    audit_logs = relationship("AuditLog", passive_deletes="all")
    __table_args__ = (sa.UniqueConstraint("external_auth_id"),)
