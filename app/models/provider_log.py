import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ProviderLog(Base):
    """
    Raw audit trail of every request sent to, and response received from, a
    provider (MediaTel today, others later). Kept separate from `Message`
    so the message table stays clean/queryable while this stores the full
    wire-level detail for debugging and compliance.
    """
    __tablename__ = "provider_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), nullable=True)

    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    http_method: Mapped[str] = mapped_column(String(10), nullable=False, default="POST")

    request_payload: Mapped[str] = mapped_column(Text, nullable=True)
    response_payload: Mapped[str] = mapped_column(Text, nullable=True)
    http_status_code: Mapped[int] = mapped_column(Integer, nullable=True)

    success: Mapped[bool] = mapped_column(default=False, nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ProviderLog provider={self.provider} success={self.success}>"
