from uuid import uuid4

import pytest
from app.core.exceptions import TrustPayException
from app.services.execution_context import ExecutionContext
from app.services.session_lifecycle import State, NEXT, DB_STATUS, PUBLIC_STATUS
from app.contracts.enums import AnalysisStatus


def context(state, clock=lambda: 0):
    ctx = ExecutionContext(uuid4(), 15, clock=clock)
    if state != State.CREATED:
        ctx.transition(State.VALIDATING)
        if state != State.VALIDATING:
            ctx.transition(State.PROCESSING)
            if state != State.PROCESSING:
                ctx.transition(state)
    return ctx


@pytest.mark.parametrize("source", list(State))
@pytest.mark.parametrize("target", list(State))
def test_transition_matrix(source, target):
    ctx = context(source)
    previous = ctx.updated_at
    allowed = {
        "created":{"validating","cancelled","expired"},
        "validating":{"processing","failed","cancelled","expired"},
        "processing":{"completed","partial","failed","expired","cancelled","analysis_unavailable"},
    }
    if target in allowed.get(source,set()):
        assert ctx.transition(target)
        assert ctx.state == target and ctx.updated_at >= previous
        assert (ctx.completed_at is None) == (target in NEXT)
    elif source == target == State.CANCELLED:
        assert not ctx.cancel()
    else:
        with pytest.raises(TrustPayException):
            ctx.transition(target)
        assert ctx.state == source and ctx.updated_at == previous
    assert ctx.created_at.utcoffset().total_seconds() == 0
    assert PUBLIC_STATUS[source] in set(AnalysisStatus)
    assert DB_STATUS[source] in {"pending","processing","failed","completed","cancelled"}


def test_retry():
    ctx=context(State.FAILED)
    child=ctx.retry()
    assert child.parent_id == ctx.session_id and child.attempt == 2
    assert child.request_id != ctx.request_id and child.session_id != ctx.session_id
    with pytest.raises(TrustPayException):
        context(State.COMPLETED).retry()
