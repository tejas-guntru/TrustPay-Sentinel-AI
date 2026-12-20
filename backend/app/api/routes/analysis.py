"""Development review is opt-in. No final assessment or persistence."""
import json
from decimal import Decimal, InvalidOperation
from uuid import UUID
from anyio import fail_after, get_cancelled_exc_class
from pydantic import ValidationError

from app.services.execution_context import ExecutionContext
from app.services.session_lifecycle import State, PUBLIC_STATUS, NEXT
from app.core.exceptions import ValidationException, ExecutionTimeoutException
from app.core.error_codes import ErrorCode as Code

from fastapi import APIRouter, Request


from app.contracts.inputs import InputEnvelope, PAYLOADS
from app.processing.pipeline import process
from app.contracts.responses import AnalysisResponse
from app.contracts.errors import ApiError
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
    description="Normalizes reviewed inputs and prepares features. Development headers X-TrustPay-Review 3 and 4 select signals and provisional assessment respectively. No persistence. Versions 0.1 and 1.0.",
    openapi_extra={"requestBody":{"required":True,"content":{"application/json":{
        "schema":{"oneOf":[inline(AnalysisRequest),inline(InputEnvelope)]}
    }}}},
    responses={200: {"description":"Provisional assessment or model review"},
               **{code:{"model":ApiError} for code in (400,409,413,415,422,429,500,503,504)}},
)
async def analyze(request: Request):
    ctx = ExecutionContext(UUID(request.state.request_id), request.app.state.analysis_timeout)
    request.state.execution = ctx
    ctx.transition(State.VALIDATING)
    try:
        with fail_after(ctx.timeout):
            return await execute(request, ctx)
    except get_cancelled_exc_class():
        # Preserve task cancellation. Do not convert it to an HTTP success or error.
        if ctx.state in NEXT:
            try:
                ctx.cancel()
            except ExecutionTimeoutException:
                pass
        raise


async def execute(request, ctx):
    if request.headers.get("content-type","").split(";")[0].strip().lower() != "application/json":
        raise ValidationException(Code.UNSUPPORTED_MEDIA)
    body = bytearray()
    async for chunk in request.stream():
        ctx.checkpoint()
        if len(body)+len(chunk)>LIMIT:
            raise ValidationException(Code.REQUEST_TOO_LARGE)
        body.extend(chunk)
    try:
        data = json.loads(body.decode("utf-8"), parse_float=lambda v: Decimal(v) if "e" not in v.lower() else reject_constant(v), object_pairs_hook=unique_keys,
                          parse_constant=reject_constant)
        bounded(data)
    except (ValueError, RecursionError, InvalidOperation):
        raise ValidationException(Code.INVALID_JSON) from None
    if not isinstance(data,dict):
        raise ValidationException()
    version = data.get("schema_version")
    request.state.legacy = version == "0.1" or (
        version != "1.0" and "upi_id" in data and "payload" not in data)
    if version not in ("0.1","1.0"):
        raise ValidationException(Code.UNSUPPORTED_VERSION, field="schema_version", issue="UNSUPPORTED")
    if version == "1.0" and isinstance(data.get("input_type"),str) and data["input_type"] not in PAYLOADS:
        raise ValidationException(Code.UNSUPPORTED_INPUT, field="input_type", issue="UNSUPPORTED")
    try:
        envelope = adapt(data)
    except (ValueError, InvalidOperation) as exc:
        fields = {e["loc"][-1] for e in exc.errors(include_input=False) if e["loc"]} if isinstance(exc, ValidationError) else set()
        if data.get("input_type") != "manual_payment" and isinstance(data.get("payload"), dict) and "upi_id" in data["payload"]:
            raise ValidationException(Code.UNSUPPORTED_INPUT, field="input_type") from None
        if "client_request_id" in fields:
            raise ValidationException(Code.INVALID_REQUEST_ID, field="client_request_id") from None
        if "amount_minor_units" in fields:
            raise ValidationException(Code.INVALID_AMOUNT, field="payload.amount_minor_units", issue="OUT_OF_RANGE") from None
        if {"upi_id", "identifier"} & fields:
            raise ValidationException(Code.INVALID_UPI_ID, field="payload.identifier" if "identifier" in fields else "payload.upi_id") from None
        raise ValidationException(field="payload") from None
    ctx.bind(envelope, version)
    ctx.transition(State.PROCESSING)
    if await request.is_disconnected():
        ctx.cancel()
    ctx.checkpoint()
    try:
        prepared = process(envelope, str(ctx.session_id))
        request.state.feature_count = len(prepared.extracted_features.features)
        request.state.missing_count = len(prepared.extracted_features.missing_features)
    except ValueError:
        raise ValidationException(field="payload") from None
    ctx.checkpoint()
    protocol = request.headers.get("X-TrustPay-Review")
    development = request.app.state.environment == "development"
    assess = (request.app.state.prototype_assessment and protocol in (None, "4")) or (
        development and protocol == "4")
    if version=="1.0" and (assess or (development and protocol=="3")):
        from anyio import to_thread
        from starlette.responses import JSONResponse
        from app.detection_models.runner import Review, run
        outputs=await to_thread.run_sync(lambda:run(prepared,checkpoint=ctx.checkpoint),abandon_on_cancel=True)
        if await request.is_disconnected():
            ctx.cancel()
        ctx.checkpoint()
        response=Review(request_id=str(ctx.request_id),client_request_id=ctx.client_request_id,
                        model_outputs=outputs,processing_time_ms=ctx.duration_ms)
        ctx.transition(State.PARTIAL)
        data = response.model_dump(mode="json")
        if assess:
            risk = next(m for m in outputs if m.model_id == "risk")
            data.update(schema_version="4-review", warnings=["SYNTHETIC_BASELINES"])
            if risk.risk_score is not None:
                data["assessment"] = dict(score=risk.risk_score, level=risk.classification,
                    provisional=True, action="pause_and_verify" if risk.risk_score>50 else "verify_independently")
            else:
                data["warnings"].append("INSUFFICIENT_EVIDENCE")
            # Return only protocol fields rendered by the client, never raw observations.
            data["model_outputs"] = [{k:m[k] for k in (
                "model_id","execution_status","classification","risk_score","reason_codes")}
                for m in data["model_outputs"]]
        return JSONResponse(data, headers={"Cache-Control":"no-store"})
    ctx.transition(State.ANALYSIS_UNAVAILABLE)
    request.state.error_code = ctx.failure_code
    request.state.component = "analysis"
    rid = str(ctx.request_id)
    if version == "0.1":
        return Unavailable(request_id=rid)
    return AnalysisResponse(schema_version="1.0",request_id=rid,
        client_request_id=ctx.client_request_id,status=PUBLIC_STATUS[ctx.state],
        analysis_source="backend",assessment=None,model_outputs=[],interventions=[],
        warnings=["MODEL_UNAVAILABLE"],message="Request validated. Backend fraud detection is not yet available.",
        processing_time_ms=ctx.duration_ms)
