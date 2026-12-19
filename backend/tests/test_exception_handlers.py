import pytest
from fastapi import Depends, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from app.main import create_app
from app.contracts.errors import ApiError
from app.core.error_codes import POLICY
from app.core.exceptions import TrustPayException, DuplicateRequestException


@pytest.mark.parametrize("code", list(POLICY))
def test_registry(settings, code):
    app=create_app(settings)

    @app.get("/fixture")
    def fail():
        raise TrustPayException(code)

    with TestClient(app) as client:
        r=client.get("/fixture")
    body=ApiError.model_validate(r.json())
    assert (r.status_code,body.message,body.retryable)==POLICY[code]
    assert body.error_code==code and body.request_id==r.headers["X-Request-ID"]


@pytest.mark.parametrize("site",["middleware","dependency","route","pydantic","timeout","db"])
def test_sanitized(settings,site,capsys):
    app=create_app(settings)

    @app.middleware("http")
    async def middle(request,call_next):
        if site=="middleware":
            raise DuplicateRequestException()
        return await call_next(request)

    def dependency():
        if site=="dependency":
            raise RuntimeError("private-marker")

    @app.get("/fixture")
    async def route(value=Depends(dependency)):
        if site=="pydantic":
            ApiError.model_validate({"password":"private-marker"})
        if site=="timeout":
            raise TimeoutError("private-marker")
        if site=="db":
            raise OperationalError("private-marker",{},Exception("private-marker"))
        raise RuntimeError("private-marker")

    with TestClient(app) as client:
        r=client.get("/fixture?note=private-marker")
    assert r.status_code=={"middleware":409,"pydantic":422,"timeout":504,"db":503}.get(site,500)
    assert ApiError.model_validate(r.json()).request_id==r.headers["X-Request-ID"]
    assert "private-marker" not in r.text+capsys.readouterr().err


def test_http_headers(settings):
    app=create_app(settings)

    @app.get("/fixture")
    def limit():
        raise HTTPException(429,"private-marker",{"Retry-After":"5","X-Private":"private-marker"})

    @app.get("/validate")
    def validate(n:int):
        return n

    with TestClient(app) as client:
        r=client.get("/fixture")
        assert r.status_code==429 and r.headers["Retry-After"]=="5"
        assert "X-Private" not in r.headers and "private-marker" not in r.text
        r=client.post("/api/health")
        assert r.status_code==405 and "GET" in r.headers["Allow"]
        r=client.get("/validate?n=private-marker")
        assert r.status_code==422 and "private-marker" not in r.text
        assert r.json()["error_code"]=="VALIDATION_FAILED"
