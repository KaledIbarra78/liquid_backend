"""Repository port. Infrastructure adapters implement this interface."""

import builtins
import uuid
from abc import ABC, abstractmethod

from app.domain.customer import Customer, CustomerStatus


class CustomerRepository(ABC):
    @abstractmethod
    def add(self, customer: Customer) -> Customer:
        """Persist a new customer.

        Raises EmailAlreadyExistsError if the email is already stored.
        """

    @abstractmethod
    def get_by_id(self, customer_id: uuid.UUID) -> Customer | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> Customer | None:
        """Look up by the normalized email."""

    @abstractmethod
    def list(
        self,
        status: CustomerStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> builtins.list[Customer]:
        """Return customers ordered by creation date (oldest first).

        `builtins.list` is used because this method name shadows `list` in the class scope.
        """

    @abstractmethod
    def count(self, status: CustomerStatus | None = None) -> int: ...

    @abstractmethod
    def update(self, customer: Customer) -> Customer:
        """Persist changes to an existing customer."""
