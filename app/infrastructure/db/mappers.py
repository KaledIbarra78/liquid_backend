"""Translation between ORM models and domain entities."""

from datetime import UTC, datetime

from app.domain.customer import Customer
from app.infrastructure.db.models import CustomerModel


def _ensure_utc(value: datetime) -> datetime:
    # SQLite has no timezone-aware type and returns naive datetimes.
    # Every value is written in UTC, so it is safe to re-attach the timezone.
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def to_domain(model: CustomerModel) -> Customer:
    return Customer(
        id=model.id,
        name=model.name,
        email=model.email,
        status=model.status,
        created_at=_ensure_utc(model.created_at),
    )


def to_model(customer: Customer) -> CustomerModel:
    return CustomerModel(
        id=customer.id,
        name=customer.name,
        email=customer.email,
        status=customer.status,
        created_at=customer.created_at,
    )


def apply_changes(model: CustomerModel, customer: Customer) -> None:
    """Copy mutable fields from the entity to an already-loaded model."""
    model.name = customer.name
    model.email = customer.email
    model.status = customer.status
