import asyncio
from uuid import uuid4
import pytest
from starlette.requests import Request
from app.api.routes import analysis
from app.core.exceptions import ExecutionCancelledException
from .test_session_lifecycle import context
from app.services.session_lifecycle import State


def test_cancel():
    ctx=context(State.PROCESSING)
    assert ctx.cancel() and not ctx.cancel()
    with pytest.raises(ExecutionCancelledException):
        ctx.checkpoint()
    assert ctx.cancelled


def test_framework_cancellation(monkeypatch):
    async def cancelled(request,ctx):
        raise asyncio.CancelledError
    monkeypatch.setattr(analysis,"execute",cancelled)
    from app.main import app
    request=Request({"type":"http","app":app,"state":{"request_id":str(uuid4())}})
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(analysis.analyze(request))
    assert request.state.execution.cancelled


def test_disconnected_before_publication():
    from pathlib import Path
    from app.main import app

    body = (Path(__file__).resolve().parents[1] / "contracts/examples/request.json").read_bytes()
    events = iter([{"type": "http.request", "body": body}, {"type": "http.disconnect"}])

    async def receive():
        return next(events)

    request = Request({"type": "http", "app": app, "state": {"request_id": str(uuid4())},
                       "headers": [(b"content-type", b"application/json")]}, receive)
    with pytest.raises(ExecutionCancelledException):
        asyncio.run(analysis.analyze(request))
    assert request.state.execution.cancelled
