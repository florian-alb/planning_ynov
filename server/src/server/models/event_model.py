import datetime as dt
import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import (
    Base,
    TimestampMixin,
    UTCDateTime,
    UUIDPrimaryKeyMixin,
    str_enum,
    utc_now,
)

if TYPE_CHECKING:
    from server.models.employee_model import Employee


class EventPeriod(StrEnum):
    MORNING = "morning"
    AFTERNOON = "afternoon"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"


class ValidationDecision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"


class EventBase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __abstract__ = True

    code: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(7), nullable=False)


class Event(EventBase):
    __tablename__ = "events"
    __table_args__ = (
        # Portable check (SQLite/PostgreSQL); the hexadecimal format is validated by Pydantic.
        CheckConstraint(
            "length(color) = 7 AND substr(color, 1, 1) = '#'", name="ck_events_color_format"
        ),
    )

    count_as_worked: Mapped[bool] = mapped_column(default=True, nullable=False)
    count_as_telework: Mapped[bool] = mapped_column(default=True, nullable=False)
    decount_from_quota: Mapped[bool] = mapped_column(default=True, nullable=False)
    requires_approval: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    event_entries: Mapped[list["EventEntry"]] = relationship(back_populates="event")


class SpecialEvent(EventBase):
    """Whole-day status outside the main events: on-call, info, and possibly others.

    Recorded per day through SpecialEventEntry, independently of the half-day EventEntry.
    """

    __tablename__ = "special_events"

    entries: Mapped[list["SpecialEventEntry"]] = relationship(back_populates="special_event")


class EventEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "event_entries"
    __table_args__ = (
        # An employee can have only one entry per half-day.
        UniqueConstraint("employee_id", "date", "period", name="uq_event_entries_slot"),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # RESTRICT: a deactivated event stays referenced by past entries.
    event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("events.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # dt.date rather than date: the "date" field would shadow the type in the class body.
    date: Mapped[dt.date] = mapped_column(Date, nullable=False, index=True)
    period: Mapped[EventPeriod] = mapped_column(
        str_enum(EventPeriod, "event_period"), nullable=False
    )
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        str_enum(ApprovalStatus, "approval_status"),
        default=ApprovalStatus.APPROVED,
        nullable=False,
    )

    employee: Mapped["Employee"] = relationship(back_populates="event_entries")
    event: Mapped["Event"] = relationship(back_populates="event_entries")
    validation: Mapped["Validation | None"] = relationship(
        back_populates="event_entry", cascade="all, delete-orphan", uselist=False
    )


class Validation(UUIDPrimaryKeyMixin, Base):
    """An admin's answer to an entry that requires approval. A rejection deletes the entry."""

    __tablename__ = "validations"

    event_entry_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("event_entries.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    decided_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    decision: Mapped[ValidationDecision] = mapped_column(
        str_enum(ValidationDecision, "validation_decision"), nullable=False
    )
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    decided_at: Mapped[dt.datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    event_entry: Mapped["EventEntry"] = relationship(back_populates="validation")
    decided_by: Mapped["Employee | None"] = relationship()


class SpecialEventEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Special event declared by an employee for a whole day.

    Cumulative and independent of the half-day EventEntry: the same day can have a main event
    each half-day plus any number of different special events.
    """

    __tablename__ = "special_event_entries"
    __table_args__ = (
        # The same special event only once per employee and per day.
        UniqueConstraint(
            "employee_id", "special_event_id", "date", name="uq_special_event_entries_day"
        ),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # RESTRICT: a special event used by entries cannot be deleted.
    special_event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("special_events.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    date: Mapped[dt.date] = mapped_column(Date, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    employee: Mapped["Employee"] = relationship(back_populates="special_event_entries")
    special_event: Mapped["SpecialEvent"] = relationship(back_populates="entries")
