"""
Provider registry.

Single lookup point that decouples the service layer from concrete
provider classes. Adding a second SMS provider (or a Voice/WhatsApp
provider later) means registering it here — callers keep asking the
registry for "the SMS provider" without knowing which vendor answers.
"""
from functools import lru_cache

from app.providers.base import SMSProvider
from app.providers.mediatel import MediaTelProvider

# Maps a provider name to its class. Extend this dict as new providers land,
# e.g. "twilio": TwilioProvider, "termii": TermiiProvider.
_SMS_PROVIDERS: dict[str, type[SMSProvider]] = {
    "mediatel": MediaTelProvider,
}

#: Which registered provider is used when no provider is explicitly requested.
#: A future "Multi-provider Routing" module can replace this with real
#: routing logic (cost, region, failover) without touching call sites.
DEFAULT_SMS_PROVIDER = "mediatel"


@lru_cache
def get_sms_provider(name: str = DEFAULT_SMS_PROVIDER) -> SMSProvider:
    try:
        provider_cls = _SMS_PROVIDERS[name]
    except KeyError as exc:
        raise ValueError(
            f"Unknown SMS provider '{name}'. Registered providers: {list(_SMS_PROVIDERS)}"
        ) from exc
    return provider_cls()


def list_sms_providers() -> list[str]:
    return list(_SMS_PROVIDERS.keys())
