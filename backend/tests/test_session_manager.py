import secrets
from datetime import timedelta

import pytest
from pydantic import SecretStr

from app.contracts.inputs import InputEnvelope
from app.core.exceptions import (DuplicateRequestException, InvalidStateTransitionException,
                                 ResourceNotFoundException, OwnershipViolationException)
from app.database.base import utcnow
from app.database.session import transaction
from app.services.session_manager import SessionManager, TrustedOwner
from .contract_data import sample


def payment(note=None):
    data = sample("request")
    if note:
        data["payload"]["note"]=note
    return InputEnvelope.model_validate(data)


def configure(settings):
    settings.analysis_idempotency_key = SecretStr(secrets.token_hex(32))
    return settings


def test_owner_and_attempts(migrated, settings, ids):
    a,b,_,_=ids
    with transaction(migrated) as db:
        with pytest.raises(OwnershipViolationException):
            SessionManager(db,a,settings)
        mgr=SessionManager(db,TrustedOwner(a),configure(settings))
        other=SessionManager(db,TrustedOwner(b),settings)
        row=mgr.create(payment())
        assert row.id == mgr.create(payment()).id
        assert row.id != other.create(payment()).id
        assert row.request_digest and "Refund" not in row.request_digest
        with pytest.raises(DuplicateRequestException):
            mgr.create(payment("Different fixture"))
        with pytest.raises(ResourceNotFoundException):
            other.cancel(row.id)
        with pytest.raises(ResourceNotFoundException):
            other.get(row.id)
        with pytest.raises(InvalidStateTransitionException):
            mgr.transition(row.id,"created","completed")
        mgr.transition(row.id,"created","validating")
        mgr.transition(row.id,"validating","processing")
        mgr.transition(row.id,"processing","failed","INTERNAL_ERROR")
        assert row.failure_code=="INTERNAL_ERROR"
        assert row.created_at<=row.processing_at<=row.completed_at
        retry=mgr.create(payment(),parent_id=row.id)
        assert retry.parent_id==row.id and retry.attempt==2
        assert mgr.create(payment(),parent_id=row.id).id==retry.id
        with pytest.raises(DuplicateRequestException):
            mgr.create(payment("Different fixture"), parent_id=row.id)
        assert mgr.cancel(retry.id).execution_state=="cancelled"
        assert mgr.cancel(retry.id).execution_state=="cancelled"
        with pytest.raises(InvalidStateTransitionException):
            mgr.transition(retry.id,"processing","completed")
        with pytest.raises(InvalidStateTransitionException):
            mgr.repo.update_status(a,retry.id,"completed")


def test_late_publication(migrated, settings, ids):
    with transaction(migrated) as db:
        mgr=SessionManager(db,TrustedOwner(ids[0]),configure(settings))
        row=mgr.create(payment())
        mgr.transition(row.id,"created","validating")
        mgr.transition(row.id,"validating","processing")
        row.expires_at=utcnow()-timedelta(seconds=1)
        db.flush()
        assert mgr.overdue()==[row]
        assert mgr.transition(row.id,"processing","completed").execution_state=="expired"
        assert row.failure_code=="EXECUTION_TIMEOUT" and row.status=="failed"
        assert not mgr.overdue()


def test_key_required(migrated,ids,settings):
    settings.analysis_idempotency_key=None
    with transaction(migrated) as db, pytest.raises(ValueError):
        SessionManager(db,TrustedOwner(ids[0]),settings).create(payment())
