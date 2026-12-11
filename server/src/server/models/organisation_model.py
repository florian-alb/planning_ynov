from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from server.models.employee_model import Employee
    from server.models.team_model import Team


class Organisation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Created by a super-admin. Its admins then create the teams (0..n)."""

    __tablename__ = "organisations"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    teams: Mapped[list["Team"]] = relationship(back_populates="organisation", passive_deletes="all")
    employees: Mapped[list["Employee"]] = relationship(
        back_populates="organisation",
        foreign_keys="Employee.organisation_id",
        passive_deletes="all",
    )
    administrators: Mapped[list["Employee"]] = relationship(
        primaryjoin="and_(Organisation.id == Employee.organisation_id, Employee.role == 'admin')",
        viewonly=True,
    )
