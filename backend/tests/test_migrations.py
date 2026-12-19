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
            assert revision == "0001_foundation"
            assert len(tables) == 16 and tables == set(Base.metadata.tables)
            migrate(engine, command.check)
