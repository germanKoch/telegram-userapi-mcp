from __future__ import annotations

import os

from telethon import TelegramClient
from telethon.errors import AuthKeyUnregisteredError
from telethon.sessions import StringSession


class TelegramUserClient:
    """Lazy-connecting Telethon client using StringSession."""

    def __init__(self) -> None:
        api_id = os.environ.get("TELEGRAM_API_ID", "")
        api_hash = os.environ.get("TELEGRAM_API_HASH", "")
        session_string = os.environ.get("TELEGRAM_SESSION_STRING", "")

        if not api_id or not api_hash or not session_string:
            raise RuntimeError(
                "Missing required env vars: "
                "TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_SESSION_STRING"
            )

        self._client = TelegramClient(
            StringSession(session_string),
            int(api_id),
            api_hash,
            receive_updates=False,
        )
        self._connected = False

    async def get_client(self) -> TelegramClient:
        if not self._connected:
            try:
                await self._client.connect()
                if not await self._client.is_user_authorized():
                    raise RuntimeError(
                        "Session is not authorized. "
                        "Re-generate TELEGRAM_SESSION_STRING with: "
                        "uv run --with telethon scripts/generate-telegram-session.py"
                    )
                self._connected = True
            except AuthKeyUnregisteredError:
                raise RuntimeError(
                    "Telegram session expired or revoked. "
                    "Re-generate TELEGRAM_SESSION_STRING with: "
                    "uv run --with telethon scripts/generate-telegram-session.py"
                )
        return self._client
