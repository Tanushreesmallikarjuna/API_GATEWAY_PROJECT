"""
API Key Authentication.

Requirement covered: "Implement one authentication mechanism: API Key Authentication."

Clients must send a valid key in the `X-API-Key` header on every request.
"""

from fastapi import Header, HTTPException, status
from typing import Optional

from gateway.config import VALID_API_KEYS, API_KEY_HEADER


async def verify_api_key(x_api_key: Optional[str] = Header(default=None, alias=API_KEY_HEADER)) -> str:
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Missing API key. Provide it in the '{API_KEY_HEADER}' header.",
        )
    if x_api_key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )
    return x_api_key
