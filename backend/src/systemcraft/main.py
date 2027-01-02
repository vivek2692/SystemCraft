from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from systemcraft.api import (
    architectures,
    auth,
    catalog,
    health,
    members,
    projects,
    workspaces,
)
from systemcraft.config import get_settings
from systemcraft.errors import register_error_handlers
from systemcraft.logging import configure_logging
from systemcraft.middleware import RequestIdMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title=settings.app_name, version=settings.app_version)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)

    app.include_router(health.router, prefix="/api/v1")
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(workspaces.router, prefix="/api/v1")
    app.include_router(projects.router, prefix="/api/v1")
    app.include_router(members.router, prefix="/api/v1")
    app.include_router(catalog.router, prefix="/api/v1")
    app.include_router(architectures.router, prefix="/api/v1")
    app.include_router(architectures.validate_router, prefix="/api/v1")

    return app


app = create_app()
