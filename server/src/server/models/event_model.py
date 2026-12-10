from enum import StrEnum

from sqlalchemy import UUID, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin
from server.models.employee_model import Employee


class EventPeriod(StrEnum):
    MORNING = "morning"
    AFTERNOON = "afternoon"


class EventBase(TimestampMixin, Base):
    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(7), nullable=False)


class Event(EventBase):
    __tablename__ = "events"
    count_as_worked: Mapped[bool] = mapped_column(Boolean, default=True)
    count_as_telework: Mapped[bool] = mapped_column(Boolean, default=True)
    decount_from_quota: Mapped[bool] = mapped_column(Boolean, default=True)
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class SpecialEvent(EventBase):
    __tablename__ = "special_events"


class EventEntry(TimestampMixin, Base):
    __tablename__ = "event_entries"

    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    employee: Mapped["Employee"] = relationship("Employee", back_populates="event_entries")
    event: Mapped["Event"] = relationship("Event", back_populates="event_entries")
