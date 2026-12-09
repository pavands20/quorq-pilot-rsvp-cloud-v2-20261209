"""SQLAlchemy models: one class per entity in the approved data model."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)


class AuthSession(Base):
    """A signed-in organiser's session (US-002): an opaque token, who it belongs to,
    and when it stops being valid. Named `AuthSession` (table `sessions`), not
    `Session`, so it never collides with sqlalchemy.orm.Session imported everywhere
    as the database session type.
    """

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    # Only the hash of the opaque token is stored, like a password (NFR-004's spirit):
    # a leaked database row cannot be replayed as a session.
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Event(Base):
    """An organiser's event (US-004): its key details plus the unique, hard-to-guess
    public token that is the only thing protecting its public page (NFR-007).

    date, time and timezone are kept as the organiser submitted them (not combined into
    one UTC timestamp) so the event page can keep showing the organiser's own local time
    verbatim; the future-start check (AC-009, AC-011) combines them with `zoneinfo` only
    to compare against "now".
    """

    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    organiser_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    date: Mapped[str] = mapped_column(String(10), nullable=False)
    time: Mapped[str] = mapped_column(String(5), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Long, random and unrelated to the event's id or creation order (AC-009, NFR-007,
    # TC-032): generated with secrets.token_urlsafe, never derived from anything above.
    public_token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    # Whether the event currently accepts RSVPs (US-012): the organiser toggles this
    # manually with PATCH /events/{id}/rsvp-status; new events start open.
    is_rsvp_open: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Deleting an event permanently removes every RSVP and its guest personal data
    # (US-006, AC-015): cascade="all, delete-orphan" has SQLAlchemy delete the rows
    # itself, so it holds on SQLite too, which does not enforce the ondelete="CASCADE"
    # on the column below unless foreign keys are turned on.
    rsvps: Mapped[list["Rsvp"]] = relationship(back_populates="event", cascade="all, delete-orphan")


class Rsvp(Base):
    """A guest's response to an event's public invite (US-006's sibling guest-list
    stories): removed in full, along with the guest's name and email, the moment its
    event is deleted (AC-015).
    """

    __tablename__ = "rsvps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    response: Mapped[str] = mapped_column(String(5), nullable=False)
    extra_guests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # When the guest's answer was recorded (AC-023): set on every submit and
    # upsert-by-email update, so an organiser can see how recent an answer is.
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    event: Mapped["Event"] = relationship(back_populates="rsvps")
