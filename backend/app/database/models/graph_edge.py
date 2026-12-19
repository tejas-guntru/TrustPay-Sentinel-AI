import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp, composite


class GraphEdge(Base):
    __tablename__ = "graph_edges"
    user_id = reference("users")
    source_event_id = mapped_column(sa.Uuid, nullable=False)
    target_event_id = mapped_column(sa.Uuid, nullable=False)
    relationship_type = choice(
        "relationship_type",
        "same_recipient same_payment_purpose repeated_request amount_escalation identity_contradiction temporal_relationship shared_indicator",
    )
    relationship_strength = mapped_column(sa.Float, nullable=False)
    evidence_reference = mapped_column(sa.String(255), nullable=True)
    created_at = timestamp()
    __table_args__ = (
        sa.CheckConstraint("relationship_strength BETWEEN 0 AND 1", name="strength"),
        sa.CheckConstraint(
            "source_event_id <> target_event_id", name="distinct_events"
        ),
        sa.CheckConstraint(
            "relationship_type NOT IN ('same_recipient','same_payment_purpose','shared_indicator','identity_contradiction') OR source_event_id < target_event_id",
            name="canonical",
        ),
        composite("source_event_id user_id", "scam_events", "id user_id"),
        composite("target_event_id user_id", "scam_events", "id user_id"),
        sa.UniqueConstraint("source_event_id", "target_event_id", "relationship_type"),
        sa.Index("ix_edge_target", "target_event_id"),
    )
