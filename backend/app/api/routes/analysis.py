"""Validation only. No user identity, model invocation or database session."""
import json
from decimal import Decimal, InvalidOperation
from time import perf_counter_ns

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.contracts.inputs import InputEnvelope
from app.contracts.responses import AnalysisResponse
from app.contracts.errors import ApiError, FieldError
from app.schemas.analysis import AnalysisRequest, Unavailable
from app.services.contract_adapter import adapt

router = APIRouter()
LIMIT = 8192


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs) or len(result) > 32:
        raise ValueError("Invalid object")
    return result


def reject_constant(_):
    raise ValueError("Non-finite number")


def bounded(node, depth=0):
    if depth > 8:
        raise ValueError("Too deeply nested")
    if isinstance(node, list):
        if len(node) > 64:
            raise ValueError("Array too large")
        for value in node:
            bounded(value, depth+1)
    if isinstance(node, dict):
        for value in node.values():
            bounded(value, depth+1)


def inline(model):
    schema = model.model_json_schema()
    definitions = schema.pop("$defs", {})

    def resolve(node):
        if isinstance(node, dict):
            if "$ref" in node:
                return resolve(definitions[node["$ref"].split("/")[-1]])
            return {k:resolve(v) for k,v in node.items()}
        return [resolve(v) for v in node] if isinstance(node,list) else node

    return resolve(schema)


@router.post(
    "/api/analyze", status_code=501, response_model=AnalysisResponse | Unavailable,
    description="Validates manual payments only. No detection or persistence. Versions 0.1 and 1.0.",
    openapi_extra={"requestBody":{"required":True,"content":{"application/json":{
        "schema":{"oneOf":[inline(AnalysisRequest),inline(InputEnvelope)]}
    }}}},
    responses={code:{"model":ApiError} for code in (400,413,415,422)},
)
async def analyze(request: Request):
    started = perf_counter_ns()
    rid = request.state.request_id
    legacy = False

    def error(status, code, message, field="request", issue="INVALID"):
        if legacy:
            return JSONResponse({"detail":"Check input fields and remove sensitive information",
                                 "request_id":rid},status_code=status)
        result = ApiError(request_id=rid,error_code=code,message=message,retryable=False,
                          field_errors=[FieldError(field=field,code=issue)])
        return JSONResponse(result.model_dump(mode="json"),status_code=status)

    if request.headers.get("content-type","").split(";")[0].strip().lower() != "application/json":
        return error(415,"UNSUPPORTED_MEDIA","Expected JSON")
    body = bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>LIMIT:
            return error(413,"REQUEST_TOO_LARGE","Request too large")
        body.extend(chunk)
    try:
        data = json.loads(body.decode("utf-8"), parse_float=Decimal, object_pairs_hook=unique_keys,
                          parse_constant=reject_constant)
        bounded(data)
    except (ValueError, RecursionError, InvalidOperation):
        return error(400,"INVALID_JSON","Invalid JSON")
    if not isinstance(data,dict):
        return error(422,"INVALID_INPUT","Check input fields")
    version = data.get("schema_version")
    legacy = version == "0.1" or (version != "1.0" and "upi_id" in data and "payload" not in data)
    if version not in ("0.1","1.0"):
        return error(422,"UNSUPPORTED_VERSION","Unsupported schema version","schema_version","UNSUPPORTED")
    if version == "1.0" and isinstance(data.get("input_type"),str) and data["input_type"] != "manual_payment":
        return error(422,"UNSUPPORTED_INPUT","Only manual payments are available","input_type","UNSUPPORTED")
    try:
        envelope = adapt(data)
    except (ValueError, InvalidOperation):
        payload = data.get("payload")
        if isinstance(payload,dict):
            amount = payload.get("amount_minor_units")
            if type(amount) is not int or not 1 <= amount <= 100_000_000:
                return error(422,"INVALID_AMOUNT","Enter a valid payment amount.",
                             "payload.amount_minor_units","OUT_OF_RANGE")
        return error(422,"INVALID_INPUT","Check input fields and remove sensitive information")
    if legacy:
        return Unavailable(request_id=rid)
    return AnalysisResponse(schema_version="1.0",request_id=rid,
        client_request_id=envelope.client_request_id,status="analysis_unavailable",
        analysis_source="backend",assessment=None,model_outputs=[],interventions=[],
        warnings=["MODEL_UNAVAILABLE"],message="Request validated. Backend fraud detection is not yet available.",
        processing_time_ms=(perf_counter_ns()-started)//1_000_000)
