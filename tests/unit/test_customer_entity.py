import uuid
from datetime import UTC

from app.domain.customer import Customer, CustomerStatus


def test_create_sets_defaults() -> None:
    customer = Customer.create(name="Juan Pérez", email="juan@example.com")

    assert customer.status is CustomerStatus.PENDING
    assert isinstance(customer.id, uuid.UUID)
    assert customer.id.version == 4
    assert customer.created_at.tzinfo is UTC


def test_create_normalizes_email_and_name() -> None:
    customer = Customer.create(name="  Juan Pérez ", email="  Juan@Example.COM ")

    assert customer.email == "juan@example.com"
    assert customer.name == "Juan Pérez"


def test_create_generates_unique_ids() -> None:
    first = Customer.create(name="A", email="a@example.com")
    second = Customer.create(name="B", email="b@example.com")

    assert first.id != second.id


def test_change_status() -> None:
    customer = Customer.create(name="Juan", email="juan@example.com")

    customer.change_status(CustomerStatus.ACTIVE)
    assert customer.status is CustomerStatus.ACTIVE

    customer.change_status(CustomerStatus.ACTIVE)
    assert customer.status is CustomerStatus.ACTIVE
