from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from app.core.exceptions import TrustPayException
from app.database.session import transaction
from app.services.session_manager import SessionManager, TrustedOwner
from app.services.session_lifecycle import State
from .test_session_lifecycle import context
from .test_session_manager import configure, payment


def simultaneous(call, items):
    barrier = Barrier(len(items))
    def invoke(item):
        barrier.wait(timeout=10)
        try:
            return call(item)
        except TrustPayException as error:
            return error.code
    with ThreadPoolExecutor(max_workers=len(items)) as pool:
        return list(pool.map(invoke,items))


@pytest.mark.parametrize("other",["cancelled","expired","failed","completed"])
def test_publication_race(other):
    ctx=context(State.PROCESSING)
    results=simultaneous(ctx.transition,["completed",other])
    assert results.count(True)==1 and ctx.completed_at
    assert ctx.state in {"completed",other}


def test_concurrent_idempotency(migrated,settings,ids):
    owner=TrustedOwner(ids[0])
    configure(settings)
    def submit(note):
        with transaction(migrated) as db:
            return SessionManager(db,owner,settings).create(payment(note)).id
    results=simultaneous(submit,[None,None,None])
    assert len(set(results))==1
    assert simultaneous(submit,["other",None]).count("DUPLICATE_REQUEST")==1
    sid=results[0]
    with transaction(migrated) as db:
        mgr=SessionManager(db,owner,settings)
        mgr.transition(sid,"created","validating")
        mgr.transition(sid,"validating","processing")

    def race(target):
        with transaction(migrated) as db:
            return SessionManager(db,owner,settings).transition(sid,"processing",target).execution_state
    states=simultaneous(race,["cancelled","completed"])
    assert states.count("INVALID_SESSION_TRANSITION")==1
    with transaction(migrated) as db:
        assert SessionManager(db,owner,settings).get(sid).execution_state in states
