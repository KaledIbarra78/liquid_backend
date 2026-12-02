from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_customer_repository
from app.infrastructure.repositories.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from app.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """API client backed by a fresh repository for every test."""
    app = create_app()
    repository = InMemoryCustomerRepository()
    app.dependency_overrides[get_customer_repository] = lambda: repository
    with TestClient(app) as test_client:
        yield test_client
