"""Dependency wiring: the only API module that knows about concrete adapters.

Routers and the service only see the `CustomerRepository` port. Switching the
persistence technology means changing this module (or the REPOSITORY_BACKEND
setting), never the business logic.
"""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.application.customer_service import CustomerService
from app.core.config import RepositoryBackend, Settings, get_settings
from app.domain.repositories import CustomerRepository
from app.infrastructure.db.session import get_session_factory
from app.infrastructure.repositories.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from app.infrastructure.repositories.sqlalchemy_customer_repository import (
    SqlAlchemyCustomerRepository,
)


@lru_cache
def get_in_memory_repository() -> InMemoryCustomerRepository:
    """Process-wide singleton so data lives as long as the server runs."""
    return InMemoryCustomerRepository()


def get_customer_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> Iterator[CustomerRepository]:
    if settings.REPOSITORY_BACKEND is RepositoryBackend.MEMORY:
        yield get_in_memory_repository()
        return
    with get_session_factory()() as session:
        yield SqlAlchemyCustomerRepository(session)


def get_customer_service(
    repository: Annotated[CustomerRepository, Depends(get_customer_repository)],
) -> CustomerService:
    return CustomerService(repository)


CustomerServiceDep = Annotated[CustomerService, Depends(get_customer_service)]
