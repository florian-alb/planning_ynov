from sqlalchemy import UUID, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin
from server.models.employee_model import Employee


class Team(TimestampMixin, Base):
    __tablename__ = "teams"

    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    employees: Mapped[list["Employee"]] = relationship(
        "Employee", back_populates="team", cascade="all, delete-orphan"
    )
