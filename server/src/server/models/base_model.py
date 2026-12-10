import datetime

from click import DateTime
from pydantic import DeclarativeBase
from sqlalchemy import Column


def utc_now() -> datetime:
    return datetime.utcnow(timezone=datetime.UTC)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
