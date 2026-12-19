from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError, OperationalError, TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException
from starlette.requests import ClientDisconnect
from starlette.responses import JSONResponse

from app.contracts.errors import ApiError
from app.services.session_lifecycle import NEXT, State
from .error_codes import ErrorCode as Code
from .exceptions import (
    TrustPayException, DatabaseUnavailableException, DatabaseTransactionException,
    ExecutionTimeoutException, ExecutionCancelledException, InternalApplicationException,
    ValidationException,
)

HTTP_CODES = {
    400: Code.INVALID_REQUEST, 401: Code.AUTHENTICATION_REQUIRED, 403: Code.ACCESS_DENIED,
    404: Code.RESOURCE_NOT_FOUND, 405: Code.METHOD_NOT_ALLOWED, 409: Code.INVALID_SESSION_TRANSITION,
    413: Code.REQUEST_TOO_LARGE, 415: Code.UNSUPPORTED_MEDIA, 422: Code.VALIDATION_FAILED,
    429: Code.REQUEST_LIMIT_EXCEEDED, 500: Code.INTERNAL_ERROR, 501: Code.ANALYSIS_UNAVAILABLE,
    502: Code.INVALID_DEPENDENCY_RESPONSE, 503: Code.EXTERNAL_SERVICE_UNAVAILABLE,
    504: Code.EXECUTION_TIMEOUT,
}


def classify(exc):
    if isinstance(exc, TrustPayException):
        return exc
    if isinstance(exc, HTTPException):
        return TrustPayException(HTTP_CODES.get(exc.status_code, Code.INTERNAL_ERROR))
    if isinstance(exc, (RequestValidationError, ValidationError)):
        return ValidationException(Code.VALIDATION_FAILED, field="request")
    if isinstance(exc, (OperationalError, PoolTimeout)):
        return DatabaseUnavailableException()
    if isinstance(exc, SQLAlchemyError):
        return DatabaseTransactionException()
    if isinstance(exc, TimeoutError):
        return ExecutionTimeoutException()
    if isinstance(exc, ClientDisconnect):
        return ExecutionCancelledException()
    return InternalApplicationException()


async def handle(request, exc):
    error = classify(exc)
    ctx = getattr(request.state, "execution", None)
    if ctx and ctx.state in NEXT:
        try:
            if error.code == Code.EXECUTION_TIMEOUT:
                ctx.transition(State.EXPIRED)
            elif error.code == Code.EXECUTION_CANCELLED:
                ctx.cancel()
            else:
                ctx.transition(State.FAILED, error.code)
        except (ExecutionTimeoutException, ExecutionCancelledException) as terminal:
            error = terminal
    request.state.error_code = error.code
    request.state.component = error.component
    headers = {}
    if isinstance(exc, HTTPException):
        headers = {k:v for k,v in (exc.headers or {}).items()
                   if k.lower() in {"allow","retry-after","www-authenticate"}
                   and v.isascii() and v.isprintable()}
    rid = request.state.request_id
    if getattr(request.state, "legacy", False):
        message = "Check input fields and remove sensitive information" if error.status == 422 else error.message
        data = {"detail":message, "request_id":rid}
    else:
        data = ApiError(request_id=rid, error_code=error.code, message=error.message,
                        field_errors=error.fields, retryable=error.retryable).model_dump(mode="json")
    return JSONResponse(data, status_code=error.status, headers=headers)


def install_handlers(app):
    # Unexpected errors and user middleware failures are caught at the ASGI boundary.
    for kind in (TrustPayException, HTTPException, RequestValidationError, ValidationError,
                 SQLAlchemyError, TimeoutError, ClientDisconnect):
        app.add_exception_handler(kind, handle)
