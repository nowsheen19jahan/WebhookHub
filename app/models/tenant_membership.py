from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column,relationship
from sqlalchemy import UniqueConstraint

from app.db.base import Base

class TenantMembership(Base):
    __tablename__ = "tenant_memberships"

    __table_args__=(
            UniqueConstraint(
                "user_id",
                "tenant_id",
                name = "uq_user_tenant_membership"
            ),
        )

    
    id:Mapped[int] = mapped_column(primary_key = True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable = False
    )

    tenant_id: Mapped[int] = mapped_column(
        ForeignKey("tenants.id"),
        nullable = False
    )

    user : Mapped["User"] = relationship(
        back_populates = "memberships"
    )

    tenant: Mapped["Tenant"] = relationship(
        back_populates = "memberships"
    )

    