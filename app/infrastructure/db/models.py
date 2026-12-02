"""SQLAlchemy ORM models. Only the infrastructure layer knows about them."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, MetaData, String, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.domain.customer import CustomerStatus

# Deterministic constraint names keep Alembic migrations stable across databases.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CustomerModel(Base):
    __tablename__ = "customers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    # 320 chars is the maximum length of an email address (RFC 3696).
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    status: Mapped[CustomerStatus] = mapped_column(
        # Stored as VARCHAR + CHECK constraint so it works the same on SQLite and PostgreSQL.
        Enum(
            CustomerStatus,
            name="customer_status",
            native_enum=False,
            create_constraint=True,
            length=16,
        ),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
