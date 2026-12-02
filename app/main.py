from fastapi import FastAPI

from app.api.routers import health
from app.core.config import get_settings


def create_app() -> FastAPI:
    """Application factory: builds and wires the FastAPI instance."""
    settings = get_settings()
    app = FastAPI(title=settings.APP_NAME, version="0.1.0")
    app.include_router(health.router)
    return app


app = create_app()
