from enum import StrEnum

from sqlalchemy import UUID, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin
from server.models.event_model import EventEntry
from server.src.server.models.team_model import Team


class EmployeeType(StrEnum):
    INTERNAL = "internal"
    EXTERNAL = "external"


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"

    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    type: Mapped[EmployeeType] = mapped_column(
        Enum(
            EmployeeType,
            name="employee_type",
            native_enum=False,
            length=8,
            values_callable=lambda obj: [e.value for e in obj],
            create_constraint=True,
        ),
        nullable=False,
    )
    is_manager: Mapped[bool] = mapped_column(bool, default=False, nullable=False)
    active: Mapped[bool] = mapped_column(bool, default=True, nullable=False)
    event_entries: Mapped[list[EventEntry]] = relationship(
        "EventEntry", back_populates="employee", cascade="all, delete-orphan"
    )
    team: Mapped["Team"] = relationship("Team", back_populates="employees", uselist=False)
