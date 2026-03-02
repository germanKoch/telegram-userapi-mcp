from __future__ import annotations

import json
import os
from datetime import timezone

from mcp.server.fastmcp import FastMCP

from .blocklist import load_blocklist
from .client import TelegramUserClient

mcp = FastMCP("telegram-userapi")

_user_client: TelegramUserClient | None = None
_blocklist = load_blocklist(os.environ.get("TELEGRAM_BLOCKED_CHATS_FILE"))


def _get_client() -> TelegramUserClient:
    global _user_client
    if _user_client is None:
        _user_client = TelegramUserClient()
    return _user_client


def _chat_type(dialog) -> str:
    from telethon.tl.types import Channel, Chat, User

    entity = dialog.entity
    if isinstance(entity, User):
        return "user"
    if isinstance(entity, Chat):
        return "group"
    if isinstance(entity, Channel):
        return "channel" if entity.broadcast else "supergroup"
    return "unknown"


async def _resolve_chat(client, chat: str):
    """Resolve chat by numeric ID, @username, or exact title."""
    # Try numeric ID
    try:
        chat_id = int(chat)
        return await client.get_entity(chat_id)
    except (ValueError, TypeError):
        pass

    # Try @username
    if chat.startswith("@") or not chat.startswith("-"):
        try:
            return await client.get_entity(chat)
        except Exception:
            pass

    # Try exact title match via dialogs
    async for dialog in client.iter_dialogs():
        if dialog.name == chat:
            return dialog.entity

    raise ValueError(f"Chat not found: {chat}")


@mcp.tool()
async def list_chats(limit: int = 50) -> str:
    """List Telegram dialogs (chats, groups, channels).

    Returns JSON array with ID, name, type, username, and unread count.
    Blocked chats are excluded from the result.
    """
    client = await _get_client().get_client()
    dialogs = await client.get_dialogs()
    result = []
    for dialog in dialogs:
        entity = dialog.entity
        username = getattr(entity, "username", None)
        title = dialog.name

        if _blocklist.is_blocked(
            chat_id=dialog.id, username=username, title=title
        ):
            continue

        result.append(
            {
                "id": dialog.id,
                "name": title,
                "type": _chat_type(dialog),
                "username": username,
                "unread_count": dialog.unread_count,
            }
        )
        if len(result) >= limit:
            break

    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
async def read_messages(chat: str, limit: int = 20) -> str:
    """Read recent messages from a chat.

    Args:
        chat: Chat identifier — numeric ID, @username, or exact chat title.
        limit: Number of messages to return (max 100).
    """
    limit = min(limit, 100)
    client = await _get_client().get_client()
    entity = await _resolve_chat(client, chat)

    username = getattr(entity, "username", None)
    title = getattr(entity, "title", None) or getattr(entity, "first_name", None)
    chat_id = entity.id

    if _blocklist.is_blocked(chat_id=chat_id, username=username, title=title):
        return json.dumps({"error": f"Chat '{chat}' is in the blocklist. Reading is not allowed."})

    messages = []
    async for msg in client.iter_messages(entity, limit=limit):
        sender_name = None
        if msg.sender:
            sender_name = getattr(msg.sender, "first_name", None) or getattr(
                msg.sender, "title", None
            )

        media_type = None
        if msg.media:
            media_type = type(msg.media).__name__

        text = msg.text or ""
        if len(text) > 2000:
            text = text[:2000] + "..."

        messages.append(
            {
                "id": msg.id,
                "sender": sender_name,
                "date": msg.date.astimezone(timezone.utc).isoformat(),
                "text": text,
                "reply_to": msg.reply_to_msg_id if msg.reply_to else None,
                "media_type": media_type,
            }
        )

    return json.dumps(messages, ensure_ascii=False)


@mcp.tool()
async def send_message(chat: str, message: str, reply_to: int = 0) -> dict:
    """Send a message from your personal Telegram account.

    Args:
        chat: Chat identifier — numeric ID, @username, or exact chat title.
        message: Text of the message to send.
        reply_to: Message ID to reply to (0 = no reply).
    """
    client = await _get_client().get_client()
    entity = await _resolve_chat(client, chat)
    sent = await client.send_message(
        entity, message, reply_to=reply_to if reply_to else None
    )
    return {"ok": True, "message_id": sent.id, "chat_id": entity.id}
