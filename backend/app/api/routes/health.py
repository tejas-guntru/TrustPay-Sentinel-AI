from typing import Literal

from fastapi import APIRouter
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
