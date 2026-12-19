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
            if settings.environment == 'development':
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
    return api


app = create_app(Settings())
