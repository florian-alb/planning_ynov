import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from server.models.employee_model import Employee
    from server.models.organisation_model import Organisation
    from server.models.project_model import Project
    from server.models.rule_model import Rule


class Team(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Team created by an admin in their organisation. Without projects, it is its own project."""

    __tablename__ = "teams"
    __table_args__ = (
        UniqueConstraint("organisation_id", "name", name="uq_teams_organisation_name"),
        # Target of the composite foreign key employees(team_id, organisation_id).
        UniqueConstraint("id", "organisation_id", name="uq_teams_id_organisation"),
    )

    name: Mapped[str] = mapped_column(String(50), nullable=False)
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organisations.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    organisation: Mapped["Organisation"] = relationship(back_populates="teams")
    # No cascade: a team that still has employees cannot be deleted (409 team-not-empty).
    # passive_deletes="all": the ORM does not set team_id to NULL, so the RESTRICT FK blocks.
    employees: Mapped[list["Employee"]] = relationship(
        back_populates="team",
        primaryjoin="Team.id == Employee.team_id",
        foreign_keys="Employee.team_id",
        passive_deletes="all",
    )
    projects: Mapped[list["Project"]] = relationship(
        back_populates="team", cascade="all, delete-orphan"
    )
    rules: Mapped[list["Rule"]] = relationship(back_populates="team", cascade="all, delete-orphan")
