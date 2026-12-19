import secrets

import pytest
from alembic import command
from alembic.config import Config

from app.core.config import Settings
from app.database.session import ROOT, make_engine, transaction
from app.database.models import User
from app.database.repositories.analysis_repository import AnalysisRepository


@pytest.fixture
def settings(tmp_path):
    return Settings(
        database_url="sqlite:///" + str(tmp_path / "test.db"),
        recipient_hmac_key=secrets.token_hex(32),
        database_echo=False,
    )


@pytest.fixture
def engine(settings):
    engine = make_engine(settings)
    try:
        yield engine
    finally:
        engine.dispose()


def migrate(engine, operation=command.upgrade, *args):
    with engine.begin() as conn:
        cfg = Config(str(ROOT / "alembic.ini"))
        cfg.attributes["connection"] = conn
        operation(cfg, *args)


@pytest.fixture
def migrated(engine):
    migrate(engine, command.upgrade, "head")
    return engine


@pytest.fixture
def ids(migrated):
    with transaction(migrated) as db:
        a, b = User(), User()
        db.add_all([a, b])
        db.flush()
        repo = AnalysisRepository(db)
        return (
            a.id,
            b.id,
            repo.create(a.id, "refund").id,
            repo.create(b.id, "refund").id,
        )
