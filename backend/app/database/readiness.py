from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app.database import models
from app.database.base import Base
from app.database.session import ROOT


def current(connection):
    connection.execute(select(1))
    expected = ScriptDirectory.from_config(
        Config(str(ROOT / "alembic.ini"))
    ).get_current_head()
    actual = MigrationContext.configure(connection).get_current_heads()
    return bool(
        expected
        and actual == (expected,)
        and set(Base.metadata.tables).issubset(inspect(connection).get_table_names())
    )
