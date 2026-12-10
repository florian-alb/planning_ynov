from sqlalchemy import UUID, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin
from server.src.server.models.employee_model import Employee
from server.src.server.models.team_model import Team


class Organisation(TimestampMixin, Base):
    __tablename__ = "organisations"

    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    teams: Mapped[list["Team"]] = relationship(
        "Team", back_populates="organisation", cascade="all, delete-orphan"
    )
    adminitrators: Mapped[list["Employee"]] = relationship(
        "Employee", back_populates="organisation"
    )
