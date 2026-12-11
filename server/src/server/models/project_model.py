import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from server.models.employee_model import Employee
    from server.models.team_model import Team


class Project(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Optional subdivision of a team (0..n per team, e.g. backend, frontend)."""

    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("team_id", "name", name="uq_projects_team_name"),)

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)

    team: Mapped["Team"] = relationship(back_populates="projects")
    participations: Mapped[list["Participation"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Participation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Link between a member and a project of their team."""

    __tablename__ = "participations"
    __table_args__ = (
        UniqueConstraint("project_id", "employee_id", name="uq_participations_project_employee"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    since: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="participations")
    employee: Mapped["Employee"] = relationship(back_populates="participations")
