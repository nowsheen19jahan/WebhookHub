from datetime import datetime
from typing import Any

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.base import Base


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "idempotency_key",
            name="uq_event_tenant_idempotency",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    tenant_id: Mapped[int] = mapped_column(
        ForeignKey("tenants.id"),
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False
    )

    idempotency_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    tenant: Mapped["Tenant"] = relationship(
        back_populates="events"
    )
