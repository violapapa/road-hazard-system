"""FastAPI application composition root."""

from fastapi import FastAPI

from app.core.config import get_settings
from app.presentation.api.debug import router as debug_router
from app.presentation.api.health import router as health_router
from app.presentation.api.v1.routers.admin import router as admin_router
from app.presentation.api.v1.routers.auth import router as auth_router
from app.presentation.api.v1.routers.media import router as media_router
from app.presentation.api.v1.routers.notifications import router as notifications_router
from app.presentation.api.v1.routers.tickets import router as tickets_router
from app.presentation.api.v1.routers.hazards import router as hazards_router
from app.presentation.api.v1.routers.reports import router as reports_router
from app.presentation.api.v1.routers.users import router as users_router
from app.presentation.middleware.exception_handlers import register_exception_handlers


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""

    application = FastAPI(
        title="Road Hazard Detection API",
        description=(
            "API for detecting road hazards and assessing their severity from "
            "dashcam footage."
        ),
        version="0.3.0",
    )
    application.include_router(health_router)
    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(users_router, prefix="/api/v1")
    application.include_router(admin_router, prefix="/api/v1")
    application.include_router(media_router, prefix="/api/v1")
    application.include_router(notifications_router, prefix="/api/v1")
    application.include_router(tickets_router, prefix="/api/v1")
    application.include_router(hazards_router, prefix="/api/v1")
    application.include_router(reports_router, prefix="/api/v1")
    if get_settings().enable_debug_endpoints:
        application.include_router(debug_router)
    register_exception_handlers(application)
    return application


app = create_app()
