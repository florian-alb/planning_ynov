import uuid
from datetime import datetime, timedelta
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.models.base_model import (
    Base,
    UUIDPrimaryKeyMixin,
    str_enum,
    utc_now,
)

if TYPE_CHECKING:
    from server.models.employee_model import Employee
    from server.models.organisation_model import Organisation

INVITATION_TTL = timedelta(days=7)


def default_expires_at() -> datetime:
    return utc_now() + INVITATION_TTL


class InvitationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"


class Invitation(UUIDPrimaryKeyMixin, Base):
    """A super-admin invites someone to become an admin of an existing organisation.

    Accepting it creates the employee with role=admin in that organisation. Cancelling = deleting.
    """

    __tablename__ = "invitations"

    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    # Pending invitations are deleted with their organisation.
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Only the hash of the emailed token is stored, never the token itself.
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    status: Mapped[InvitationStatus] = mapped_column(
        str_enum(InvitationStatus, "invitation_status"),
        default=InvitationStatus.PENDING,
        nullable=False,
    )
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=default_expires_at, nullable=False
    )
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    invited_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    # Account created on acceptance.
    employee_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )

    organisation: Mapped["Organisation"] = relationship()
    invited_by: Mapped["Employee | None"] = relationship(foreign_keys=[invited_by_id])
    employee: Mapped["Employee | None"] = relationship(foreign_keys=[employee_id])

    @property
    def effective_status(self) -> InvitationStatus:
        """Status exposed by the API: pending but past expires_at means expired."""
        if self.status is InvitationStatus.PENDING and self.expires_at <= utc_now():
            return InvitationStatus.EXPIRED
        return self.status
