import builtins
import uuid
from dataclasses import replace
from threading import Lock

from app.domain.customer import Customer, CustomerStatus
from app.domain.exceptions import EmailAlreadyExistsError
from app.domain.repositories import CustomerRepository


class InMemoryCustomerRepository(CustomerRepository):
    """Dict-based adapter. Useful for tests and for running without a database.

    Entities are copied on the way in and out so callers can't mutate stored state
    without calling `update`, which mirrors how a real database behaves.
    """

    def __init__(self) -> None:
        self._customers: dict[uuid.UUID, Customer] = {}
        self._lock = Lock()

    def add(self, customer: Customer) -> Customer:
        with self._lock:
            if self._email_taken(customer.email, exclude_id=customer.id):
                raise EmailAlreadyExistsError(customer.email)
            self._customers[customer.id] = replace(customer)
        return replace(customer)

    def get_by_id(self, customer_id: uuid.UUID) -> Customer | None:
        customer = self._customers.get(customer_id)
        return replace(customer) if customer else None

    def get_by_email(self, email: str) -> Customer | None:
        for customer in self._customers.values():
            if customer.email == email:
                return replace(customer)
        return None

    def list(
        self,
        status: CustomerStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> builtins.list[Customer]:
        matches = sorted(self._filter(status), key=lambda c: c.created_at)
        return [replace(c) for c in matches[offset : offset + limit]]

    def count(self, status: CustomerStatus | None = None) -> int:
        return len(self._filter(status))

    def update(self, customer: Customer) -> Customer:
        with self._lock:
            if self._email_taken(customer.email, exclude_id=customer.id):
                raise EmailAlreadyExistsError(customer.email)
            self._customers[customer.id] = replace(customer)
        return replace(customer)

    def _filter(self, status: CustomerStatus | None) -> builtins.list[Customer]:
        return [c for c in self._customers.values() if status is None or c.status == status]

    def _email_taken(self, email: str, exclude_id: uuid.UUID) -> bool:
        return any(c.email == email and c.id != exclude_id for c in self._customers.values())
