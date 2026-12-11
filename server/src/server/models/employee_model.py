import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum

if TYPE_CHECKING:
    from server.models.event_model import EventEntry, SpecialEventEntry
    from server.models.organisation_model import Organisation
    from server.models.project_model import Participation
    from server.models.team_model import Team


class EmployeeType(StrEnum):
    INTERNAL = "internal"
    EXTERNAL = "external"


class EmployeeRole(StrEnum):
    SUPER_ADMIN = "super_admin"  # creates organisations and adds their admins
    ADMIN = "admin"  # creates the teams of their organisation and adds members
    MEMBER = "member"  # collaborator of a team


class Employee(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "employees"
    __table_args__ = (
        # The role decides what must be filled:
        # super-admin outside any organisation, admin in an organisation (team optional),
        # member in an organisation and a team.
        CheckConstraint(
            "(role = 'super_admin' AND organisation_id IS NULL AND team_id IS NULL)"
            " OR (role = 'admin' AND organisation_id IS NOT NULL)"
            " OR (role = 'member' AND organisation_id IS NOT NULL AND team_id IS NOT NULL)",
            name="ck_employees_role_scope",
        ),
        # The team of an employee always belongs to their organisation.
        # Composite key: (team_id, organisation_id) must exist in teams. Not checked when
        # team_id is NULL (admin without a team).
        ForeignKeyConstraint(
            ["team_id", "organisation_id"],
            ["teams.id", "teams.organisation_id"],
            name="fk_employees_team_in_organisation",
            ondelete="RESTRICT",
        ),
    )

    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    type: Mapped[EmployeeType] = mapped_column(
        str_enum(EmployeeType, "employee_type"), nullable=False
    )
    role: Mapped[EmployeeRole] = mapped_column(
        str_enum(EmployeeRole, "employee_role"), default=EmployeeRole.MEMBER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    # RESTRICT: an organisation that still has employees (admins included) cannot be deleted.
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organisations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    # Checked by fk_employees_team_in_organisation above.
    team_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True, index=True)

    organisation: Mapped["Organisation | None"] = relationship(
        back_populates="employees", foreign_keys=[organisation_id]
    )
    team: Mapped["Team | None"] = relationship(
        back_populates="employees",
        primaryjoin="Employee.team_id == Team.id",
        foreign_keys=[team_id],
    )
    event_entries: Mapped[list["EventEntry"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
    special_event_entries: Mapped[list["SpecialEventEntry"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
    participations: Mapped[list["Participation"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
