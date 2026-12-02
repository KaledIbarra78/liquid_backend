import uuid
from dataclasses import dataclass

from app.domain.customer import Customer, CustomerStatus, normalize_email
from app.domain.exceptions import CustomerNotFoundError, EmailAlreadyExistsError
from app.domain.repositories import CustomerRepository


@dataclass(frozen=True, slots=True)
class CustomerPage:
    items: list[Customer]
    total: int
    limit: int
    offset: int


class CustomerService:
    """Customer use cases. Depends only on the repository port, never on a concrete database."""

    def __init__(self, repository: CustomerRepository) -> None:
        self._repository = repository

    def create_customer(self, name: str, email: str) -> Customer:
        # Fast, friendly check. The repository still enforces uniqueness to cover
        # concurrent requests that pass this check at the same time.
        if self._repository.get_by_email(normalize_email(email)) is not None:
            raise EmailAlreadyExistsError(normalize_email(email))
        return self._repository.add(Customer.create(name=name, email=email))

    def get_customer(self, customer_id: uuid.UUID) -> Customer:
        customer = self._repository.get_by_id(customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        return customer

    def list_customers(
        self,
        status: CustomerStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> CustomerPage:
        items = self._repository.list(status=status, limit=limit, offset=offset)
        total = self._repository.count(status=status)
        return CustomerPage(items=items, total=total, limit=limit, offset=offset)

    def update_status(self, customer_id: uuid.UUID, new_status: CustomerStatus) -> Customer:
        customer = self.get_customer(customer_id)
        if customer.status == new_status:
            return customer  # Idempotent: nothing to persist.
        customer.change_status(new_status)
        return self._repository.update(customer)
