"""
API key authentication for clients calling NCE.

This guards OUR API (web/mobile/future apps -> NCE), not the MediaTel
credentials used inside the provider layer. Kept intentionally simple
(shared-secret header) for the MVP; swap for OAuth2/JWT later without
touching callers, since it's isolated behind `verify_api_key`.
"""
from fastapi import Header, HTTPException, status

from app.core.config import settings


async def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")) -> str:
    if x_api_key not in settings.api_keys_list:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return x_api_key
