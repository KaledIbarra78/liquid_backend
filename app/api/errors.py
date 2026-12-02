"""Single place where exceptions are translated into HTTP responses."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.schemas import ErrorResponse
from app.domain.exceptions import CustomerNotFoundError, DomainError, EmailAlreadyExistsError

logger = logging.getLogger(__name__)

DOMAIN_ERROR_STATUS: dict[type[DomainError], int] = {
    CustomerNotFoundError: status.HTTP_404_NOT_FOUND,
    EmailAlreadyExistsError: status.HTTP_409_CONFLICT,
}


def _error_response(status_code: int, body: ErrorResponse) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(body.model_dump(exclude_none=True)),
    )


async def domain_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    status_code = DOMAIN_ERROR_STATUS.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return _error_response(status_code, ErrorResponse(detail=exc.message, code=exc.code))


async def validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    # Keep only serializable, client-relevant fields (ctx may contain exception objects).
    errors = [
        {"loc": list(err["loc"]), "msg": err["msg"], "type": err["type"]} for err in exc.errors()
    ]
    return _error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        ErrorResponse(detail="Request validation failed.", code="VALIDATION_ERROR", errors=errors),
    )


async def http_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Framework errors (unknown route, wrong method, ...) use the same body shape."""
    assert isinstance(exc, StarletteHTTPException)
    response = _error_response(
        exc.status_code,
        ErrorResponse(detail=str(exc.detail), code=f"HTTP_{exc.status_code}"),
    )
    if exc.headers:
        response.headers.update(exc.headers)
    return response


async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
    # Log the details server-side; never leak internals to the client.
    logger.exception("Unhandled error", exc_info=exc)
    return _error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorResponse(detail="Internal server error.", code="INTERNAL_ERROR"),
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
