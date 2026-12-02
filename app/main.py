from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routers import customers, health
from app.core.config import RepositoryBackend, get_settings
from app.infrastructure.db.models import Base
from app.infrastructure.db.session import get_engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Temporary: tables are created on startup until migrations are in place.
    if get_settings().REPOSITORY_BACKEND is RepositoryBackend.SQLALCHEMY:
        Base.metadata.create_all(get_engine())
    yield


def create_app() -> FastAPI:
    """Application factory: builds and wires the FastAPI instance."""
    settings = get_settings()
    app = FastAPI(title=settings.APP_NAME, version="0.1.0", lifespan=lifespan)
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(customers.router)
    return app


app = create_app()
