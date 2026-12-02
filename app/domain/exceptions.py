"""Business errors. The API layer maps them to HTTP responses."""

import uuid


class DomainError(Exception):
    """Base class for all business rule violations."""

    code: str = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class CustomerNotFoundError(DomainError):
    code = "CUSTOMER_NOT_FOUND"

    def __init__(self, customer_id: uuid.UUID) -> None:
        super().__init__(f"Customer '{customer_id}' was not found.")
        self.customer_id = customer_id


class EmailAlreadyExistsError(DomainError):
    code = "EMAIL_ALREADY_EXISTS"

    def __init__(self, email: str) -> None:
        super().__init__(f"A customer with email '{email}' already exists.")
        self.email = email
