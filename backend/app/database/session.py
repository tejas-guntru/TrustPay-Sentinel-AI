from contextlib import contextmanager
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool, StaticPool

ROOT = Path(__file__).resolve().parents[2]


def make_engine(settings):
    try:
        url = make_url(settings.database_url.get_secret_value())
    except (ValueError, sa.exc.ArgumentError):
        raise ValueError("Invalid database configuration") from None
    options = dict(
        hide_parameters=True,
        echo=settings.database_echo and settings.environment != "production",
    )
    if url.get_backend_name() == "sqlite":
        if url.database and url.database != ":memory:":
            url = url.set(database=str((ROOT / url.database).resolve()))
            options.update(poolclass=NullPool)
        else:
            options.update(poolclass=StaticPool)
        options.update(connect_args={"check_same_thread": False, "autocommit": False})
    elif url.get_backend_name() == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
        options.update(pool_pre_ping=True, connect_args={"connect_timeout": 5})
    else:
        raise ValueError("Unsupported database driver")
    engine = sa.create_engine(url, **options)
    if engine.dialect.name == "sqlite":

        @sa.event.listens_for(engine, "connect")
        def enable_keys(connection, _):
            connection.autocommit = True
            connection.execute("PRAGMA foreign_keys=ON")
            connection.autocommit = False

    return engine


@contextmanager
def transaction(engine):
    with Session(engine, expire_on_commit=False, close_resets_only=False) as session:
        with session.begin():
            yield session
