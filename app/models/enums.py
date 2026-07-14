import enum


class MessageStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    DELIVERED = "delivered"
    UNDELIVERED = "undelivered"
    UNKNOWN = "unknown"


class ChannelType(str, enum.Enum):
    """Future-proofing: SMS is the only implemented channel today, but the
    schema already models MMS/Voice/WhatsApp/Email so those modules can
    plug in without a migration that changes this column's meaning."""
    SMS = "sms"
    MMS = "mms"
    VOICE = "voice"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    PUSH = "push"
