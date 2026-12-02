from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class CustomerStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PENDING = "PENDING"
    BLOCKED = "BLOCKED"


def normalize_email(email: str) -> str:
    """Canonical form used for storage and uniqueness checks."""
    return email.strip().lower()


@dataclass(slots=True)
class Customer:
    name: str
    email: str
    status: CustomerStatus = CustomerStatus.PENDING
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create(cls, name: str, email: str) -> Customer:
        """Build a new customer. New customers always start as PENDING."""
        return cls(
            name=name.strip(),
            email=normalize_email(email),
            status=CustomerStatus.PENDING,
        )

    def change_status(self, new_status: CustomerStatus) -> None:
        # Any valid status may transition to any other one (including itself).
        self.status = new_status
