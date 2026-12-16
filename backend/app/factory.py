"""FastAPI application factory assembling middleware, DB bootstrap, routers, and static assets."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.middleware import add_security_headers
from app.db.database import init_db
from app.routers import admin, health, policies, privacy, receipts, reports, scan, seo, stores
from app.routers.error_handlers import register_error_handlers


def _register_middleware(app: FastAPI) -> None:
    current_settings = get_settings()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(current_settings.allowed_origins),
        allow_methods=["*"],
        allow_headers=["Content-Type", "X-Client-Id", "X-Admin-Token"],
    )
    app.middleware("http")(add_security_headers)


def _register_routers(app: FastAPI) -> None:
    for module in (health, scan, receipts, policies, reports, privacy, admin, stores, seo):
        app.include_router(module.router)


def _mount_static_frontend(app: FastAPI) -> None:
    """Serve the built frontend bundle from the same origin; must be mounted last."""
    static_dir = get_settings().static_dir
    if static_dir.is_dir():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="web")


def create_app(*, initialize_db: bool = True) -> FastAPI:
    """Create and wire a configured DoReturn FastAPI application instance."""
    get_settings().require_gemini_api_key()
    if initialize_db:
        init_db()

    app = FastAPI(title="DoReturn", docs_url=None, redoc_url=None, openapi_url=None)
    register_error_handlers(app)
    _register_middleware(app)
    _register_routers(app)
    _mount_static_frontend(app)
    return app
