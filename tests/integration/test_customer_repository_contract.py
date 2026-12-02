"""Contract tests: every CustomerRepository implementation must pass them."""

import uuid
from dataclasses import replace
from datetime import UTC

import pytest

from app.domain.customer import Customer, CustomerStatus
from app.domain.exceptions import EmailAlreadyExistsError
from app.domain.repositories import CustomerRepository


def test_add_and_get_by_id(repository: CustomerRepository) -> None:
    customer = Customer.create(name="Juan", email="juan@example.com")

    repository.add(customer)
    stored = repository.get_by_id(customer.id)

    assert stored == customer
    assert stored is not None
    assert stored.created_at.tzinfo == UTC


def test_get_by_id_returns_none_when_missing(repository: CustomerRepository) -> None:
    assert repository.get_by_id(uuid.uuid4()) is None


def test_get_by_email(repository: CustomerRepository) -> None:
    customer = repository.add(Customer.create(name="Juan", email="juan@example.com"))

    assert repository.get_by_email("juan@example.com") == customer
    assert repository.get_by_email("other@example.com") is None


def test_add_rejects_duplicate_email(repository: CustomerRepository) -> None:
    repository.add(Customer.create(name="Juan", email="juan@example.com"))

    # Bypasses the service check, simulating a concurrent insert.
    with pytest.raises(EmailAlreadyExistsError):
        repository.add(Customer.create(name="Other", email="juan@example.com"))

    # The repository stays usable after the failed write.
    assert repository.count() == 1


def test_list_filters_paginates_and_counts(repository: CustomerRepository) -> None:
    customers = [
        repository.add(Customer.create(name=f"C{i}", email=f"c{i}@example.com")) for i in range(4)
    ]
    active = replace(customers[0], status=CustomerStatus.ACTIVE)
    repository.update(active)

    assert [c.id for c in repository.list(limit=2, offset=1)] == [c.id for c in customers[1:3]]
    assert [c.id for c in repository.list(status=CustomerStatus.ACTIVE)] == [active.id]
    assert repository.count() == 4
    assert repository.count(status=CustomerStatus.PENDING) == 3
    assert repository.count(status=CustomerStatus.BLOCKED) == 0


def test_update(repository: CustomerRepository) -> None:
    customer = repository.add(Customer.create(name="Juan", email="juan@example.com"))
    customer.change_status(CustomerStatus.BLOCKED)

    repository.update(customer)

    stored = repository.get_by_id(customer.id)
    assert stored is not None
    assert stored.status is CustomerStatus.BLOCKED
