import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.models.enums import MessageStatus

# E.164-ish validation: + optionally, then 8-15 digits. Deliberately not overly
# strict about country-specific formats since NCE is provider/region agnostic.
_PHONE_RE = re.compile(r"^\+?[1-9]\d{7,14}$")


class SMSSendRequest(BaseModel):
    recipient: str = Field(..., description="Destination phone number, e.g. +2348012345678")
    message: str = Field(..., min_length=1, max_length=1600, description="SMS body text")
    sender_id: Optional[str] = Field(
        default=None, description="Alphanumeric sender ID; falls back to configured default if omitted"
    )

    @field_validator("recipient")
    @classmethod
    def validate_recipient(cls, v: str) -> str:
        cleaned = v.strip().replace(" ", "")
        if not _PHONE_RE.match(cleaned):
            raise ValueError(
                "recipient must be a valid phone number in international format, e.g. +2348012345678"
            )
        return cleaned

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be empty or whitespace-only")
        return v


class SMSSendResponse(BaseModel):
    message_id: str
    status: MessageStatus
    provider: str
    provider_message_id: Optional[str] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class MessageLogEntry(BaseModel):
    id: str
    channel: str
    provider: str
    sender_id: Optional[str]
    recipient: str
    body: str
    status: MessageStatus
    provider_message_id: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
