import builtins
import uuid

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.customer import Customer, CustomerStatus
from app.domain.exceptions import CustomerNotFoundError, EmailAlreadyExistsError
from app.domain.repositories import CustomerRepository
from app.infrastructure.db.mappers import apply_changes, to_domain, to_model
from app.infrastructure.db.models import CustomerModel


class SqlAlchemyCustomerRepository(CustomerRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, customer: Customer) -> Customer:
        model = to_model(customer)
        self._session.add(model)
        self._commit(customer.email)
        return to_domain(model)

    def get_by_id(self, customer_id: uuid.UUID) -> Customer | None:
        model = self._session.get(CustomerModel, customer_id)
        return to_domain(model) if model else None

    def get_by_email(self, email: str) -> Customer | None:
        model = self._session.scalars(
            select(CustomerModel).where(CustomerModel.email == email)
        ).one_or_none()
        return to_domain(model) if model else None

    def list(
        self,
        status: CustomerStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> builtins.list[Customer]:
        # `id` is a tie-breaker so pagination is deterministic for equal timestamps.
        query = (
            select(CustomerModel)
            .where(*self._conditions(status))
            .order_by(CustomerModel.created_at, CustomerModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [to_domain(model) for model in self._session.scalars(query)]

    def count(self, status: CustomerStatus | None = None) -> int:
        query = (
            select(func.count()).select_from(CustomerModel).where(*self._conditions(status))
        )
        return self._session.scalar(query) or 0

    def update(self, customer: Customer) -> Customer:
        model = self._session.get(CustomerModel, customer.id)
        if model is None:
            raise CustomerNotFoundError(customer.id)
        apply_changes(model, customer)
        self._commit(customer.email)
        return to_domain(model)

    @staticmethod
    def _conditions(status: CustomerStatus | None) -> builtins.list[ColumnElement[bool]]:
        return [CustomerModel.status == status] if status is not None else []

    def _commit(self, email: str) -> None:
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            # The unique constraint is the source of truth for email uniqueness:
            # it also catches concurrent inserts that passed the service-level check.
            if "email" in str(exc.orig).lower():
                raise EmailAlreadyExistsError(email) from exc
            raise
