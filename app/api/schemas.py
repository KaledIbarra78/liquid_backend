"""Pydantic schemas that define the HTTP contract of the API."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.domain.customer import CustomerStatus

CustomerName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class CustomerCreate(BaseModel):
    # Unknown fields (e.g. a client trying to set "status") are rejected.
    model_config = ConfigDict(extra="forbid")

    name: CustomerName = Field(examples=["Juan Pérez"])
    email: EmailStr = Field(examples=["juan@example.com"])


class CustomerStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: CustomerStatus = Field(examples=[CustomerStatus.ACTIVE])


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    status: CustomerStatus
    created_at: datetime


class CustomerListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[CustomerResponse]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    """Body shared by every error response."""

    detail: str
    code: str
    errors: list[dict[str, Any]] | None = None
