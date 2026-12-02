from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_customer_repository
from app.domain.repositories import CustomerRepository
from app.infrastructure.db.models import Base
from app.infrastructure.db.session import create_db_engine, create_session_factory
from app.infrastructure.repositories.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from app.infrastructure.repositories.sqlalchemy_customer_repository import (
    SqlAlchemyCustomerRepository,
)
from app.main import create_app

BACKENDS = ["memory", "sqlalchemy"]


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite file per test.

    Tables are built with `create_all` for speed; the Alembic migration itself is
    covered by a dedicated test.
    """
    engine = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield create_session_factory(engine)
    engine.dispose()


@pytest.fixture(params=BACKENDS)
def repository_provider(
    request: pytest.FixtureRequest,
) -> Iterator[Callable[[], Iterator[CustomerRepository]]]:
    """Yields a dependency that provides a repository for the selected backend."""
    if request.param == "memory":
        repository = InMemoryCustomerRepository()

        def memory_provider() -> Iterator[CustomerRepository]:
            yield repository

        yield memory_provider
        return

    factory: sessionmaker[Session] = request.getfixturevalue("session_factory")

    def sqlalchemy_provider() -> Iterator[CustomerRepository]:
        with factory() as session:
            yield SqlAlchemyCustomerRepository(session)

    yield sqlalchemy_provider


@pytest.fixture
def repository(
    repository_provider: Callable[[], Iterator[CustomerRepository]],
) -> Iterator[CustomerRepository]:
    yield from repository_provider()


@pytest.fixture
def client(
    repository_provider: Callable[[], Iterator[CustomerRepository]],
) -> TestClient:
    """API client; every test runs once per persistence backend."""
    app = create_app()
    app.dependency_overrides[get_customer_repository] = repository_provider
    # No context manager: the app lifespan (table creation on the default DB) is not needed.
    return TestClient(app)
