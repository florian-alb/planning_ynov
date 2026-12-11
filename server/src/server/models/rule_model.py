import uuid
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from server.models.employee_model import EmployeeType

if TYPE_CHECKING:
    from server.models.project_model import Project
    from server.models.team_model import Team


class RuleCounts(StrEnum):
    """What the rule counts, among entries whose event has decount_from_quota."""

    REMOTE_DAYS = "remote_days"  # Event.count_as_telework
    WORKED_DAYS = "worked_days"  # Event.count_as_worked


class RulePeriod(StrEnum):
    MONTH = "month"
    YEAR = "year"


class RuleTarget(StrEnum):
    TEAM = "team"
    PROJECT = "project"
    EMPLOYEE_TYPE = "employee_type"


class Rule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Configurable limit; exceeding it only raises a warning, it never blocks an entry."""

    __tablename__ = "rules"
    __table_args__ = (
        CheckConstraint("quota_limit > 0", name="ck_rules_limit_positive"),
        # Each target carries exactly the data it needs.
        CheckConstraint(
            "(target = 'team' AND project_id IS NULL AND employee_type IS NULL)"
            " OR (target = 'project' AND project_id IS NOT NULL AND employee_type IS NULL)"
            " OR (target = 'employee_type' AND employee_type IS NOT NULL AND project_id IS NULL)",
            name="ck_rules_target_consistency",
        ),
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    counts: Mapped[RuleCounts] = mapped_column(str_enum(RuleCounts, "rule_counts"), nullable=False)
    period: Mapped[RulePeriod] = mapped_column(str_enum(RulePeriod, "rule_period"), nullable=False)
    # In days, half-days included (e.g. 8.5); "limit" is a reserved SQL word.
    quota_limit: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    target: Mapped[RuleTarget] = mapped_column(str_enum(RuleTarget, "rule_target"), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True
    )
    employee_type: Mapped[EmployeeType | None] = mapped_column(
        str_enum(EmployeeType, "rule_employee_type"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    team: Mapped["Team"] = relationship(back_populates="rules")
    project: Mapped["Project | None"] = relationship()
