import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import InvalidRequestError, IntegrityError
from app.database.models import User
from app.database.session import transaction
from app.main import create_app


def test_transaction(migrated):
    with pytest.raises(IntegrityError):
        with transaction(migrated) as db:
            assert db.connection().exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
            db.add_all(
                [User(external_auth_id="duplicate"), User(external_auth_id="duplicate")]
            )
            db.flush()
    with pytest.raises(InvalidRequestError):
        db.scalar(select(User))
    with transaction(migrated) as other:
        assert other.scalar(select(User)) is None


def test_ready(settings, migrated):
    response = TestClient(create_app(settings)).get("/api/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
        "schema": "current",
    }
    print(response.json())


def test_unmigrated(settings):
    response = TestClient(create_app(settings)).get("/api/ready")
    assert response.status_code == 503 and response.json()["schema"] == "outdated"


def test_unavailable(settings, tmp_path, capsys):
    from pydantic import SecretStr

    settings.database_url = SecretStr(
        "sqlite:///" + str(tmp_path / "private-marker" / "test.db")
    )
    response = TestClient(create_app(settings)).get("/api/ready")
    assert response.status_code == 503 and response.json()["database"] == "unavailable"
    assert "private-marker" not in response.text + capsys.readouterr().err


def test_stale_revision(settings, migrated):
    from alembic import command
    from .conftest import migrate

    migrate(migrated, command.stamp, "base")
    response = TestClient(create_app(settings)).get("/api/ready")
    assert response.status_code == 503 and response.json()["schema"] == "outdated"


def test_credentials(settings, capsys):
    from pydantic import SecretStr

    settings.database_url = SecretStr(
        "postgresql://fixture:private-marker@127.0.0.1:1/unavailable"
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/ready")
        assert response.status_code == 503
        assert client.get("/api/health").status_code == 200
    assert "private-marker" not in response.text + capsys.readouterr().err + repr(
        settings
    )


def test_dependency(migrated, settings):
    from fastapi import Depends
    from app.database.dependencies import get_db

    app = create_app(settings)
    captured = []

    @app.get("/test-dependency")
    def fail(db=Depends(get_db)):
        captured.append(db)
        db.add(User())
        db.flush()
        raise RuntimeError("rollback")

    with TestClient(app) as client:
        assert client.get("/test-dependency").status_code == 500
    with pytest.raises(InvalidRequestError):
        captured[0].scalar(select(User))
    with transaction(migrated) as other:
        assert other.scalar(select(User)) is None
