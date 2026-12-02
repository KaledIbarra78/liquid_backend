from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routers import customers, health
from app.core.config import get_settings


def create_app() -> FastAPI:
    """Application factory: builds and wires the FastAPI instance.

    The database schema is managed by Alembic (`alembic upgrade head`), not at startup.
    """
    settings = get_settings()
    app = FastAPI(title=settings.APP_NAME, version="0.1.0")
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(customers.router)
    return app


app = create_app()
