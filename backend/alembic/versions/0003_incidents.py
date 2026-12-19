"""Add nullable protection fields without changing existing records."""
import sqlalchemy as sa
from alembic import op

revision = "0003_incidents"
down_revision = "0002_execution"
columns = [
    ("users", "password_hash", sa.String(255)),
    ("users", "session_key", sa.String(64)),
    ("analysis_sessions", "analyst_id", sa.Uuid()),
    ("evidence_records", "sealed", sa.LargeBinary()),
    ("fraud_reports", "document", sa.LargeBinary()),
]


def upgrade():
    for table, name, kind in columns:
        op.add_column(table, sa.Column(name, kind))


def downgrade():
    for table, name, _ in reversed(columns):
        op.drop_column(table, name)
