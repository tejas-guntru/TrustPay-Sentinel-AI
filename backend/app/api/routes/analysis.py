"""Validation only. No user identity, model invocation or database session."""
import json
from decimal import Decimal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.schemas.analysis import AnalysisRequest, Unavailable

router = APIRouter()
LIMIT = 8192


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


schema = AnalysisRequest.model_json_schema()
schema["properties"]["context"] = schema.pop("$defs")["Context"]


@router.post(
    "/api/analyze", status_code=501, response_model=Unavailable,
    openapi_extra={"requestBody": {"required": True, "content": {
        "application/json": {"schema": schema}
    }}},
    responses={400: {"description": "Malformed JSON"}, 413: {"description": "Body too large"},
               415: {"description": "Expected JSON"}, 422: {"description": "Invalid fields"}},
)
async def analyze(request: Request):
    def error(code, detail):
        return JSONResponse({"detail": detail, "request_id": request.state.request_id}, status_code=code)

    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        return error(415, "Expected JSON")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > LIMIT:
            return error(413, "Request too large")
        body.extend(chunk)
    try:
        data = json.loads(body.decode("utf-8"), parse_float=Decimal, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError):
        return error(400, "Invalid JSON")
    try:
        AnalysisRequest.model_validate(data)
    except ValueError:
        return error(422, "Check input fields and remove sensitive information")
    return Unavailable(request_id=request.state.request_id)
