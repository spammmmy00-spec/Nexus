"""
MediaTel provider module.

IMPORTANT — read before wiring up real credentials:
I could not find public MediaTel API documentation to confirm exact
endpoint paths, auth scheme, or payload/response field names. This
implementation follows the most common pattern for this category of SMS
gateway (Bearer token auth, POST JSON to a /sms/send-style endpoint,
JSON response with a message id + status string) so the rest of the
system (models, service layer, API, health checks) is fully wired and
testable today.

To finish the real integration:
  1. Get MediaTel's actual API docs / Postman collection from your account rep.
  2. Update MEDIATEL_SEND_PATH, MEDIATEL_BALANCE_PATH (or equivalent) below.
  3. Update `_build_send_payload` and `_parse_send_response` to match their
     actual request/response schema.
Everything else (retries, logging, DB persistence, error normalization)
will keep working unchanged.

Until then, set MEDIATEL_MOCK_MODE=true (the default) and this provider
returns realistic simulated responses so you can build and test the full
pipeline end-to-end.
"""
import logging
import time
import uuid
from typing import Any, Optional

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.base import ProviderSendResult, SMSProvider

logger = logging.getLogger(__name__)

# NOTE: best-guess paths — confirm against real MediaTel docs.
MEDIATEL_SEND_PATH = "/api/v1/sms/send"
MEDIATEL_BALANCE_PATH = "/api/v1/account/balance"


class MediaTelProvider(SMSProvider):
    name = "mediatel"

    def __init__(self) -> None:
        self.base_url = settings.MEDIATEL_BASE_URL.rstrip("/")
        self.api_key = settings.MEDIATEL_API_KEY
        self.default_sender_id = settings.MEDIATEL_SENDER_ID
        self.timeout = settings.MEDIATEL_TIMEOUT_SECONDS
        self.mock_mode = settings.MEDIATEL_MOCK_MODE

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _build_send_payload(self, recipient: str, message: str, sender_id: Optional[str]) -> dict[str, Any]:
        return {
            "to": recipient,
            "message": message,
            "sender_id": sender_id or self.default_sender_id,
        }

    def _parse_send_response(self, data: dict[str, Any]) -> tuple[bool, Optional[str], Optional[str]]:
        """Returns (success, provider_message_id, raw_status). Adjust field
        names here once real MediaTel response schema is confirmed."""
        status = str(data.get("status", "")).lower()
        success = status in {"success", "ok", "sent", "queued"}
        provider_message_id = data.get("message_id") or data.get("id")
        return success, provider_message_id, status or None

    async def _mock_send(self, recipient: str, message: str, sender_id: Optional[str]) -> ProviderSendResult:
        """Deterministic-ish fake response so the pipeline is fully testable
        without live MediaTel credentials. Simulates one common failure mode
        (invalid-looking number) so error handling paths are exercised too."""
        start = time.perf_counter()
        payload = self._build_send_payload(recipient, message, sender_id)
        fake_id = f"mt-mock-{uuid.uuid4().hex[:12]}"

        # Simulate a provider-side validation failure for obviously-fake numbers
        if recipient.strip("+").startswith("0000"):
            response = {"status": "failed", "error": "invalid_recipient"}
            duration_ms = int((time.perf_counter() - start) * 1000)
            return ProviderSendResult(
                success=False,
                provider_message_id=None,
                raw_status="failed",
                error_message="MediaTel rejected recipient (mock): invalid_recipient",
                http_status_code=400,
                raw_request=payload,
                raw_response=response,
                duration_ms=duration_ms,
                endpoint=f"{self.base_url}{MEDIATEL_SEND_PATH}",
            )

        response = {"status": "success", "message_id": fake_id}
        duration_ms = int((time.perf_counter() - start) * 1000)
        return ProviderSendResult(
            success=True,
            provider_message_id=fake_id,
            raw_status="success",
            error_message=None,
            http_status_code=200,
            raw_request=payload,
            raw_response=response,
            duration_ms=duration_ms,
            endpoint=f"{self.base_url}{MEDIATEL_SEND_PATH}",
        )

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        retry=retry_if_exception_type((httpx.ConnectError, httpx.ReadTimeout)),
    )
    async def _do_send_request(self, url: str, payload: dict[str, Any]) -> httpx.Response:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            return await client.post(url, json=payload, headers=self._headers())

    async def send_sms(self, recipient: str, message: str, sender_id: Optional[str] = None) -> ProviderSendResult:
        if self.mock_mode:
            logger.info("MediaTel MOCK MODE active — simulating send to %s", recipient)
            return await self._mock_send(recipient, message, sender_id)

        url = f"{self.base_url}{MEDIATEL_SEND_PATH}"
        payload = self._build_send_payload(recipient, message, sender_id)
        start = time.perf_counter()

        try:
            resp = await self._do_send_request(url, payload)
            duration_ms = int((time.perf_counter() - start) * 1000)
            data: dict[str, Any] = {}
            try:
                data = resp.json()
            except ValueError:
                data = {"raw_text": resp.text}

            if resp.status_code >= 400:
                logger.warning("MediaTel send failed: %s %s", resp.status_code, data)
                return ProviderSendResult(
                    success=False,
                    error_message=f"MediaTel HTTP {resp.status_code}: {data}",
                    http_status_code=resp.status_code,
                    raw_request=payload,
                    raw_response=data,
                    duration_ms=duration_ms,
                    endpoint=url,
                )

            success, provider_message_id, raw_status = self._parse_send_response(data)
            return ProviderSendResult(
                success=success,
                provider_message_id=provider_message_id,
                raw_status=raw_status,
                error_message=None if success else f"MediaTel reported non-success status: {raw_status}",
                http_status_code=resp.status_code,
                raw_request=payload,
                raw_response=data,
                duration_ms=duration_ms,
                endpoint=url,
            )

        except (httpx.ConnectError, httpx.ReadTimeout) as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            logger.error("MediaTel unreachable after retries: %s", exc)
            return ProviderSendResult(
                success=False,
                error_message=f"MediaTel unreachable: {exc}",
                raw_request=payload,
                duration_ms=duration_ms,
                endpoint=url,
            )
        except httpx.HTTPError as exc:  # pragma: no cover - defensive catch-all
            duration_ms = int((time.perf_counter() - start) * 1000)
            logger.exception("Unexpected MediaTel HTTP error")
            return ProviderSendResult(
                success=False,
                error_message=f"Unexpected MediaTel error: {exc}",
                raw_request=payload,
                duration_ms=duration_ms,
                endpoint=url,
            )

    async def check_connection(self) -> tuple[bool, Optional[str]]:
        if self.mock_mode:
            return True, "mock mode active — not contacting a real endpoint"

        url = f"{self.base_url}{MEDIATEL_BALANCE_PATH}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(url, headers=self._headers())
            if resp.status_code == 200:
                return True, "reachable"
            return False, f"HTTP {resp.status_code}"
        except httpx.HTTPError as exc:
            return False, str(exc)
