from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(primary_key = True)

    name: Mapped[str] = mapped_column(
        String(150),
        nullable = False
    )

    memberships: Mapped[list["TenantMembership"]]= relationship(
        back_populates = "tenant"
    )

    api_keys: Mapped[list["APIKey"]] = relationship(
        back_populates = "tenant"
    )

    events: Mapped[list["Event"]] = relationship(
        back_populates="tenant"
    )

    webhook_endpoints: Mapped[list["WebhookEndpoint"]] = relationship(
        back_populates="tenant"
    )   

    is_suspended: Mapped[bool] = mapped_column(
        default=False,
        server_default=text("false"),
        nullable=False,
    )