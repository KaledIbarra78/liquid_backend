import uuid

import pytest

from app.application.customer_service import CustomerService
from app.domain.customer import CustomerStatus
from app.domain.exceptions import CustomerNotFoundError, EmailAlreadyExistsError
from app.infrastructure.repositories.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)


@pytest.fixture
def service() -> CustomerService:
    return CustomerService(InMemoryCustomerRepository())


def test_create_customer(service: CustomerService) -> None:
    customer = service.create_customer(name="Juan Pérez", email="Juan@Example.com")

    assert customer.status is CustomerStatus.PENDING
    assert customer.email == "juan@example.com"
    assert service.get_customer(customer.id) == customer


def test_create_customer_rejects_duplicate_email(service: CustomerService) -> None:
    service.create_customer(name="Juan", email="juan@example.com")

    with pytest.raises(EmailAlreadyExistsError):
        service.create_customer(name="Other", email="  JUAN@example.com ")


def test_get_missing_customer_raises(service: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        service.get_customer(uuid.uuid4())


def test_list_filters_by_status(service: CustomerService) -> None:
    first = service.create_customer(name="A", email="a@example.com")
    service.create_customer(name="B", email="b@example.com")
    service.update_status(first.id, CustomerStatus.ACTIVE)

    active = service.list_customers(status=CustomerStatus.ACTIVE)
    pending = service.list_customers(status=CustomerStatus.PENDING)

    assert [c.id for c in active.items] == [first.id]
    assert active.total == 1
    assert pending.total == 1


def test_list_paginates(service: CustomerService) -> None:
    created = [service.create_customer(name=f"C{i}", email=f"c{i}@example.com") for i in range(5)]

    page = service.list_customers(limit=2, offset=1)

    assert [c.id for c in page.items] == [c.id for c in created[1:3]]
    assert page.total == 5
    assert (page.limit, page.offset) == (2, 1)


def test_update_status(service: CustomerService) -> None:
    customer = service.create_customer(name="Juan", email="juan@example.com")

    updated = service.update_status(customer.id, CustomerStatus.BLOCKED)

    assert updated.status is CustomerStatus.BLOCKED
    assert service.get_customer(customer.id).status is CustomerStatus.BLOCKED


def test_update_status_to_same_value_is_noop(service: CustomerService) -> None:
    customer = service.create_customer(name="Juan", email="juan@example.com")

    updated = service.update_status(customer.id, CustomerStatus.PENDING)

    assert updated == customer


def test_update_status_of_missing_customer_raises(service: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        service.update_status(uuid.uuid4(), CustomerStatus.ACTIVE)
