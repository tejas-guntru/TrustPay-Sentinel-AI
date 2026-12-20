from contextlib import asynccontextmanager
from starlette.middleware import Middleware

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.request_context import RequestContext
from app.core.exception_handlers import install_handlers

from app.api.routes.analysis import router as analysis_router
from app.api.routes.health import Health, Root, router
from app.core.config import Settings
from app.database.session import make_engine
from app.core.logging import configure_logging


class TrustPayAPI(FastAPI):
    def build_middleware_stack(self):
        # Keep correlation outside all application middleware, including later additions.
        if not any(m.cls is RequestContext for m in self.user_middleware):
            self.user_middleware.insert(0, Middleware(
                RequestContext, logger=self.state.logger, environment=self.state.environment
            ))
        return super().build_middleware_stack()


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        try:
            if settings.environment == 'development' or settings.prototype_assessment:
                from app.detection_models.training import models
                models()
            yield
        finally:
            app.state.engine.dispose()

    api = TrustPayAPI(lifespan=lifespan, title=Root().application, version=Health().version)
    api.state.logger = configure_logging(settings.log_level)
    api.state.environment = settings.environment
    api.state.analysis_timeout = settings.analysis_execution_timeout_seconds
    install_handlers(api)
    api.state.engine = make_engine(settings)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        expose_headers=["X-Request-ID"],
    )

    api.include_router(router)
    api.include_router(analysis_router)
    import os
    if settings.environment=="development" and os.getenv("TRUSTPAY_LAB")=="1":
        from app.api.routes.lab import router as lab
        from app.security.demo import keys
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        api.state.demo_issuer=Ed25519PrivateKey.generate()
        api.state.settings=settings
        api.state.sign,api.state.seal=keys(settings)
        api.include_router(lab)
        # SQLite read-to-write upgrades deadlock across concurrent lab transactions.
        # Queue writes before authentication opens a transaction (single-worker lab).
        from asyncio import Lock
        sqlite_writer = Lock() if api.state.engine.dialect.name == "sqlite" else None

        @api.middleware("http")
        async def limits(request,call_next):
            if request.url.path.startswith("/api/lab/"):
                from starlette.responses import JSONResponse
                if request.client.host not in ("127.0.0.1","::1","testclient") and request.url.scheme!="https":
                    return JSONResponse({},403)
                if request.method=="POST":
                    size=request.headers.get("content-length","")
                    if not size.isdigit() or int(size)>65536 or "transfer-encoding" in request.headers:
                        return JSONResponse({},413)
            if sqlite_writer and request.method == "POST" and request.url.path.startswith("/api/lab/"):
                async with sqlite_writer:
                    result = await call_next(request)
            else:
                result = await call_next(request)
            result.headers["Cache-Control"]="no-store"
            return result
    from app.core.throttle import Throttle
    api.state.prototype_assessment = settings.prototype_assessment
    api.add_middleware(Throttle, settings=settings)
    return api


app = create_app(Settings())
