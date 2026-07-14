import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import ChannelType, MessageStatus


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Message(Base):
    """
    Canonical record of every communication sent through NCE, regardless of
    channel or provider. This is the "Message Logs" table required by the
    MVP spec: every request + response is stored here, plus delivery status
    where the provider supports it.
    """
    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_recipient", "recipient"),
        Index("ix_messages_status", "status"),
        Index("ix_messages_provider_message_id", "provider_message_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)

    channel: Mapped[ChannelType] = mapped_column(
        Enum(ChannelType, native_enum=False, length=20), default=ChannelType.SMS, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="mediatel")

    sender_id: Mapped[str] = mapped_column(String(50), nullable=True)
    recipient: Mapped[str] = mapped_column(String(20), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[MessageStatus] = mapped_column(
        Enum(MessageStatus, native_enum=False, length=20),
        default=MessageStatus.PENDING,
        nullable=False,
    )

    # Provider-side identifiers, useful for reconciling delivery webhooks later
    provider_message_id: Mapped[str] = mapped_column(String(100), nullable=True)
    provider_status_raw: Mapped[str] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Message id={self.id} to={self.recipient} status={self.status}>"
