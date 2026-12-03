from __future__ import annotations

import hmac

from fastapi import Header, Query, WebSocket

from stt.core.config import Settings
from stt.core.exceptions import AuthenticationError


def verify_api_key(settings: Settings, supplied: str | None) -> None:
    if settings.api_key_enabled and (
        supplied is None
        or settings.api_key is None
        or not hmac.compare_digest(supplied, settings.api_key)
    ):
        raise AuthenticationError("A valid API key is required")


async def rest_api_key(
    settings: Settings,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    verify_api_key(settings, x_api_key)


def websocket_api_key(
    websocket: WebSocket,
    settings: Settings,
    query_key: str | None = Query(default=None, alias="api_key"),
) -> None:
    verify_api_key(settings, websocket.headers.get("x-api-key") or query_key)
