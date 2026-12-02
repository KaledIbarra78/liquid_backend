"""Dependency wiring: the only API module that knows about concrete adapters."""

from typing import Annotated

from fastapi import Depends

from app.application.customer_service import CustomerService
from app.domain.repositories import CustomerRepository
from app.infrastructure.repositories.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)

_in_memory_repository = InMemoryCustomerRepository()


def get_customer_repository() -> CustomerRepository:
    return _in_memory_repository


def get_customer_service(
    repository: Annotated[CustomerRepository, Depends(get_customer_repository)],
) -> CustomerService:
    return CustomerService(repository)


CustomerServiceDep = Annotated[CustomerService, Depends(get_customer_service)]
