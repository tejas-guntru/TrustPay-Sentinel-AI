"""Add execution metadata without rebuilding the referenced foundation table."""
from alembic import op
import sqlalchemy as sa

revision = "0002_execution"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None

TABLE = "analysis_sessions"


def upgrade():
    # NULL metadata identifies pre-existing sessions without an idempotency key.
    for name, kind in (
        ("execution_state", sa.String(24)), ("client_request_id", sa.String(64)),
        ("request_digest", sa.String(64)), ("schema_version", sa.String(8)),
        ("attempt", sa.Integer()), ("parent_id", sa.Uuid()),
        ("expires_at", sa.DateTime(timezone=True)),
        ("processing_at", sa.DateTime(timezone=True)), ("failure_code", sa.String(48)),
    ):
        op.add_column(TABLE, sa.Column(name, kind, nullable=True))
    op.create_index("uq_execution_attempt", TABLE, ["user_id","client_request_id","attempt"], unique=True)
    op.create_index("ix_execution_expiry", TABLE, ["user_id","expires_at"])


def downgrade():
    op.drop_index("ix_execution_expiry", table_name=TABLE)
    op.drop_index("uq_execution_attempt", table_name=TABLE)
    for name in ("failure_code","processing_at","expires_at","parent_id","attempt",
                 "schema_version","request_digest","client_request_id","execution_state"):
        op.drop_column(TABLE, name)
