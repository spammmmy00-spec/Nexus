"""
Provider abstraction layer.

This is the contract that decouples the SMS Engine (and later Voice, MMS,
WhatsApp, etc.) from any specific vendor. MediaTel is the first
implementation; adding a second SMS provider later means writing a new
class here and registering it — no changes to services, models, or the API.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ProviderSendResult:
    """Normalized result shape returned by every provider, regardless of
    how that provider's own API is structured. This is what lets the SMS
    Engine treat MediaTel, and any future provider, identically."""

    success: bool
    provider_message_id: Optional[str] = None
    raw_status: Optional[str] = None
    error_message: Optional[str] = None
    http_status_code: Optional[int] = None
    raw_request: Optional[dict[str, Any]] = None
    raw_response: Optional[dict[str, Any]] = None
    duration_ms: Optional[int] = None
    endpoint: Optional[str] = None
    http_method: str = "POST"


class SMSProvider(ABC):
    """Every SMS provider module (MediaTel, and future providers) implements
    this interface. Nothing outside the provider layer should ever depend
    on a provider-specific method or payload shape."""

    #: Short machine-readable name, stored on Message.provider (e.g. "mediatel")
    name: str = "base"

    @abstractmethod
    async def send_sms(self, recipient: str, message: str, sender_id: Optional[str] = None) -> ProviderSendResult:
        """Send a single SMS. Must never raise for expected failure modes
        (bad number, insufficient balance, etc.) — those come back as
        ProviderSendResult(success=False, ...). Only raise for truly
        unexpected conditions (e.g. programmer error)."""
        raise NotImplementedError

    @abstractmethod
    async def check_connection(self) -> tuple[bool, Optional[str]]:
        """Lightweight reachability/auth check used by the health endpoint.
        Returns (is_healthy, detail_message)."""
        raise NotImplementedError
