import asyncio
import json
from uuid import UUID

import httpx
from fastapi.testclient import TestClient

from app.core.request_context import request_id
from app.main import create_app
from .contract_data import sample


def test_isolation(settings):
    app=create_app(settings)

    @app.get("/fixture")
    async def echo():
        before=request_id.get()
        await asyncio.sleep(0)
        return [before,request_id.get()]

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
            responses=await asyncio.gather(*(client.get("/fixture",headers={"X-Request-ID":"untrusted"}) for _ in range(20)))
            ids=set()
            for r in responses:
                rid=r.headers["X-Request-ID"]
                assert UUID(rid).version==4 and r.json()==[rid,rid]
                ids.add(rid)
            assert len(ids)==20
            await client.get("/missing")
            assert request_id.get() is None
    asyncio.run(run())


def test_analysis_logs(settings,capsys):
    with TestClient(create_app(settings)) as client:
        data=sample("request")
        r=client.post("/api/analyze?note=private-marker",json=data)
        assert r.status_code==501
        assert r.json()["client_request_id"]==data["client_request_id"]
        bad=client.post("/api/analyze",json=dict(data,client_request_id="bad\r\nprivate-marker"))
        assert bad.status_code==422 and bad.json()["error_code"]=="INVALID_REQUEST_ID"
        assert bad.json()["request_id"]==bad.headers["X-Request-ID"]
        legacy=client.post("/api/analyze",json=dict(sample("legacy"),amount_minor_units=-1))
        assert legacy.status_code==422 and "detail" in legacy.json()
    logs=capsys.readouterr().err
    for secret in ("private-marker","demo@example","Refund verification","synthetic-request-001"):
        assert secret not in logs
    records=[json.loads(line) for line in logs.splitlines()]
    assert records[0]["state"]=="analysis_unavailable" and records[0]["duration_ms"]>=0
    assert records[0]["request_id"]==r.json()["request_id"]
    assert records[1]["state"]=="failed" and records[1]["error_code"]=="INVALID_REQUEST_ID"
