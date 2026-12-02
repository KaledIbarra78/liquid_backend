import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Query, Request, Response, status

from app.api.dependencies import CustomerServiceDep
from app.api.schemas import (
    CustomerCreate,
    CustomerListResponse,
    CustomerResponse,
    CustomerStatusUpdate,
    ErrorResponse,
)
from app.domain.customer import CustomerStatus

router = APIRouter(prefix="/customers", tags=["customers"])

NOT_FOUND: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Customer not found"}
}
VALIDATION: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": ErrorResponse,
        "description": "Validation error",
    }
}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer",
    responses={
        status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Email already exists"},
        **VALIDATION,
    },
)
def create_customer(
    payload: CustomerCreate,
    service: CustomerServiceDep,
    request: Request,
    response: Response,
) -> CustomerResponse:
    customer = service.create_customer(name=payload.name, email=str(payload.email))
    response.headers["Location"] = str(request.url_for("get_customer", customer_id=customer.id))
    return CustomerResponse.model_validate(customer)


@router.get("", summary="List customers", responses=VALIDATION)
def list_customers(
    service: CustomerServiceDep,
    status_filter: Annotated[
        CustomerStatus | None, Query(alias="status", description="Filter by status")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CustomerListResponse:
    page = service.list_customers(status=status_filter, limit=limit, offset=offset)
    return CustomerListResponse.model_validate(page)


@router.get(
    "/{customer_id}",
    name="get_customer",
    summary="Get a customer",
    responses={**NOT_FOUND, **VALIDATION},
)
def get_customer(customer_id: uuid.UUID, service: CustomerServiceDep) -> CustomerResponse:
    return CustomerResponse.model_validate(service.get_customer(customer_id))


@router.patch(
    "/{customer_id}/status",
    summary="Update a customer's status",
    responses={**NOT_FOUND, **VALIDATION},
)
def update_customer_status(
    customer_id: uuid.UUID,
    payload: CustomerStatusUpdate,
    service: CustomerServiceDep,
) -> CustomerResponse:
    customer = service.update_status(customer_id, payload.status)
    return CustomerResponse.model_validate(customer)
