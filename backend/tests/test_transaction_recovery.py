from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.database.dependencies import get_db
from app.database.models import User
from app.database.session import transaction
from app.main import create_app
from app.services.session_manager import SessionManager, TrustedOwner
from .test_session_manager import payment, configure


def test_atomic_failure(settings,migrated,capsys):
    app=create_app(settings)
    @app.post("/fixture")
    def broken(db=Depends(get_db,scope="function")):
        db.add(User(external_auth_id="private-marker"))
        db.flush()
        db.add(User(external_auth_id="private-marker"))
        return {"status":"should never publish"}

    with TestClient(app) as client:
        result=client.post("/fixture")
    assert result.status_code==500 and result.json()["error_code"]=="DATABASE_TRANSACTION_FAILED"
    assert result.json()["request_id"]==result.headers["X-Request-ID"]
    assert "private-marker" not in result.text+capsys.readouterr().err
    with transaction(migrated) as db:
        assert db.scalar(select(User)) is None
        db.add(User())
    with transaction(migrated) as db:
        assert db.scalar(select(User)) is not None


def test_lifecycle_rollback(settings,migrated,ids):
    configure(settings)
    owner=TrustedOwner(ids[0])
    with transaction(migrated) as db:
        sid=SessionManager(db,owner,settings).create(payment()).id
    import pytest
    with pytest.raises(RuntimeError):
        with transaction(migrated) as db:
            mgr=SessionManager(db,owner,settings)
            mgr.transition(sid,"created","validating")
            mgr.transition(sid,"validating","processing")
            raise RuntimeError()
    with transaction(migrated) as db:
        assert SessionManager(db,owner,settings).get(sid).execution_state=="created"
