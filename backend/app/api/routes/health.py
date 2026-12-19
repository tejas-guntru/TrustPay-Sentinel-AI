from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from app.database.readiness import current
from pydantic import BaseModel

router = APIRouter()


class Root(BaseModel):
    application: Literal["TrustPay Sentinel AI"] = "TrustPay Sentinel AI"
    status: Literal["running"] = "running"


class Health(BaseModel):
    status: Literal["healthy"] = "healthy"
    service: Literal["trustpay-backend"] = "trustpay-backend"
    version: Literal["0.1.0"] = "0.1.0"


@router.get("/")
async def root() -> Root:
    return Root()


@router.get("/api/health")
async def health() -> Health:
    return Health()


@router.get(
    "/api/ready", responses={503: {"description": "Database or migration unavailable"}}
)
def ready(request: Request):
    try:
        with request.app.state.engine.connect() as connection:
            if current(connection):
                return {"status": "ready", "database": "connected", "schema": "current"}
        result = {"status": "not_ready", "database": "connected", "schema": "outdated"}
    except Exception:
        result = {"status": "not_ready", "database": "unavailable", "schema": "unknown"}
    return JSONResponse(result, status_code=503)
