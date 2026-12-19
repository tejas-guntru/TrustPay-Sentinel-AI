import asyncio
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from app.core.config import Settings
from app.core.exceptions import ExecutionTimeoutException
from app.services.execution_context import ExecutionContext
from app.main import create_app
from .contract_data import sample


@pytest.mark.parametrize("value",[0,-1,17,float("inf"),float("nan")])
def test_invalid_timeout(value):
    with pytest.raises(ValidationError):
        Settings(analysis_execution_timeout_seconds=value)


def test_monotonic():
    time=[10.]
    ctx=ExecutionContext(uuid4(),5,clock=lambda: time[0])
    ctx.transition("validating")
    ctx.transition("processing")
    time[0]=15.
    with pytest.raises(ExecutionTimeoutException):
        ctx.transition("completed")
    time[0]=99.
    assert ctx.state=="expired" and ctx.duration_ms==5000


def test_controlled_timeout(settings,monkeypatch):
    from app.api.routes import analysis
    seen=[]
    async def wait(request,ctx):
        seen.append(ctx)
        await asyncio.Event().wait()
    monkeypatch.setattr(analysis,"execute",wait)
    settings.analysis_execution_timeout_seconds=0.02
    with TestClient(create_app(settings)) as client:
        result=client.post("/api/analyze",json=sample("request"))
    assert result.status_code==504 and result.json()["error_code"]=="EXECUTION_TIMEOUT"
    assert result.json()["retryable"] and seen[0].state=="expired"
    assert str(seen[0].request_id)==result.headers["X-Request-ID"]
    with pytest.raises(ExecutionTimeoutException):
        seen[0].transition("completed")
