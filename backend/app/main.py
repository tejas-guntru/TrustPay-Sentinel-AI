from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.analysis import router as analysis_router
from app.api.routes.health import Health, Root, router
from app.core.config import Settings
from app.database.session import make_engine
from app.core.logging import configure_logging


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            app.state.engine.dispose()

    api = FastAPI(lifespan=lifespan, title=Root().application, version=Health().version)
    logger = configure_logging(settings.log_level)
    api.state.engine = make_engine(settings)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        expose_headers=["X-Request-ID"],
    )

    @api.middleware("http")
    async def track_request(request: Request, call_next):
        request_id = str(uuid4())
        request.state.request_id = request_id
        try:
            response = await call_next(request)
        except Exception:
            # Exception messages may contain user input.
            response = JSONResponse(
                {"detail": "Internal server error"}, status_code=500
            )

        response.headers["X-Request-ID"] = request_id
        log = logger.error if response.status_code >= 500 else logger.info
        log(
            "request_completed",
            extra={
                "request_id": request_id,
                "status": response.status_code,
                "environment": settings.environment,
            },
        )
        return response

    api.include_router(router)
    api.include_router(analysis_router)
    return api


app = create_app(Settings())
