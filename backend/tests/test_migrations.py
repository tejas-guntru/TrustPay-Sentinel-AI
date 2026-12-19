from alembic import command
from alembic.migration import MigrationContext
from sqlalchemy import inspect
from app.database.base import Base
from .conftest import migrate


def test_round_trip(engine):
    assert not inspect(engine).get_table_names()
    for step in ("head", "head", "base", "head"):
        migrate(engine, command.downgrade if step == "base" else command.upgrade, step)
        tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
        with engine.connect() as conn:
            revision = MigrationContext.configure(conn).get_current_revision()
        if step == "base":
            assert not tables and revision is None
        else:
            assert revision == "0003_incidents"
            assert len(tables) == 16 and tables == set(Base.metadata.tables)
            migrate(engine, command.check)


def test_existing_session_survives_execution_migration(engine):
    from uuid import uuid4
    from sqlalchemy import insert, text
    from app.database.models import AnalysisSession, User
    from app.database.session import transaction

    migrate(engine, command.upgrade, "0001_foundation")
    with transaction(engine) as db:
        user = User(id=uuid4())
        db.execute(insert(User.__table__).values(id=user.id))
        db.execute(insert(AnalysisSession.__table__).values(
            user_id=user.id, request_id=uuid4(), session_type="legacy", status="pending"))
    for operation, revision in [(command.upgrade, "head"), (command.downgrade, "0001_foundation")]:
        migrate(engine, operation, revision)
        with engine.connect() as conn:
            assert conn.execute(text("SELECT session_type, status FROM analysis_sessions")).one() == (
                "legacy", "pending")
