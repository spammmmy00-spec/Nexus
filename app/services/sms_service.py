"""
SMS Engine service.

Orchestrates: validate -> call provider -> persist Message + ProviderLog ->
return normalized response. This is the only place that should touch both
the provider layer and the database for outbound SMS, keeping the API
layer thin and the provider layer ignorant of persistence.
"""
import json
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models.enums import MessageStatus
from app.models.message import Message
from app.models.provider_log import ProviderLog
from app.providers.base import ProviderSendResult
from app.providers.registry import DEFAULT_SMS_PROVIDER, get_sms_provider

logger = logging.getLogger(__name__)


def _safe_json(data: Optional[dict]) -> Optional[str]:
    if data is None:
        return None
    try:
        return json.dumps(data)
    except (TypeError, ValueError):
        return str(data)


class SMSService:
    def __init__(self, db: Session, provider_name: str = DEFAULT_SMS_PROVIDER):
        self.db = db
        self.provider_name = provider_name
        self.provider = get_sms_provider(provider_name)

    async def send_sms(self, recipient: str, message: str, sender_id: Optional[str] = None) -> Message:
        """Sends an SMS and stores the full history + provider audit log.
        Never raises for provider-side failures — those are recorded on the
        Message row with status=FAILED so callers always get a Message back."""

        # 1. Create the history row up-front as PENDING so a request is
        #    recorded even if the process crashes mid-call.
        msg = Message(
            provider=self.provider_name,
            sender_id=sender_id,
            recipient=recipient,
            body=message,
            status=MessageStatus.PENDING,
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)

        # 2. Call the provider.
        result: ProviderSendResult = await self.provider.send_sms(recipient, message, sender_id)

        # 3. Update the message row from the normalized provider result.
        msg.status = MessageStatus.SENT if result.success else MessageStatus.FAILED
        msg.provider_message_id = result.provider_message_id
        msg.provider_status_raw = result.raw_status
        msg.error_message = result.error_message

        # 4. Persist the full request/response audit trail separately.
        log_entry = ProviderLog(
            message_id=msg.id,
            provider=self.provider_name,
            endpoint=result.endpoint or "unknown",
            http_method=result.http_method,
            request_payload=_safe_json(result.raw_request),
            response_payload=_safe_json(result.raw_response),
            http_status_code=result.http_status_code,
            success=result.success,
            error_message=result.error_message,
            duration_ms=result.duration_ms,
        )
        self.db.add(log_entry)
        self.db.commit()
        self.db.refresh(msg)

        if not result.success:
            logger.warning("SMS to %s failed via %s: %s", recipient, self.provider_name, result.error_message)
        else:
            logger.info("SMS to %s sent via %s (provider_id=%s)", recipient, self.provider_name, result.provider_message_id)

        return msg

    def get_message(self, message_id: str) -> Optional[Message]:
        return self.db.get(Message, message_id)

    def list_messages(self, limit: int = 50, offset: int = 0) -> list[Message]:
        return (
            self.db.query(Message)
            .order_by(Message.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
