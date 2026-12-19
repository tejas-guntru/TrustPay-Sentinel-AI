from contextvars import ContextVar
from time import monotonic
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.requests import Request

from app.core.exception_handlers import handle
from app.core.error_codes import ErrorCode

request_id = ContextVar("request_id", default=None)


class RequestContext:
    def __init__(self, app, logger, environment):
        self.app, self.logger, self.environment = app, logger, environment

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = monotonic()
        rid = str(uuid4())
        token = request_id.set(rid)
        request = Request(scope, receive)
        request.state.request_id = rid
        status = None

        async def correlated(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = rid
            await send(message)

        try:
            await self.app(scope, receive, correlated)
        except Exception as exc:
            if status is not None:
                # A streaming response cannot be replaced after headers are sent.
                request.state.error_code = ErrorCode.INTERNAL_ERROR
                raise
            response = await handle(request, exc)
            await response(scope, receive, correlated)
        finally:
            request_id.reset(token)
            ctx = getattr(request.state, "execution", None)
            code = getattr(request.state, "error_code", None)
            method = scope["method"]
            log = self.logger.error if status and status >= 500 and status != 501 else self.logger.info
            log("request_completed", extra={
                "request_id":rid, "status":status, "environment":self.environment,
                "duration_ms":int((monotonic()-start)*1000),
                "route":getattr(scope.get("route"),"path","unmatched"),
                "method":method if method in {"GET","POST","PATCH","DELETE","PUT","HEAD","OPTIONS"} else "OTHER",
                "state":ctx.state.value if ctx else None,
                "feature_count":getattr(request.state,"feature_count",None),
                "missing_count":getattr(request.state,"missing_count",None),
                "error_code":code.value if isinstance(code,ErrorCode) else None,
                "component":getattr(request.state,"component","http"),
            })
