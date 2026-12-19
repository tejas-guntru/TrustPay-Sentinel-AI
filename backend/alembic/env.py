from alembic import context
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.database import models
from app.database.base import Base, UTCDateTime
from app.database.session import make_engine

config = context.config


def render_item(kind, obj, autogen_context):
    if kind == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime(timezone=True)"
    return False


def run(connection):
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        dialect_name="postgresql", target_metadata=Base.metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
elif "connection" in config.attributes:
    run(config.attributes["connection"])
else:
    engine = None
    try:
        engine = make_engine(Settings(database_echo=False))
        with engine.connect() as connection:
            run(connection)
    except (SQLAlchemyError, ValueError):
        raise RuntimeError(
            "Migration failed. Check database configuration and schema."
        ) from None
    finally:
        if engine is not None:
            engine.dispose()
