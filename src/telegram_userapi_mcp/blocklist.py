from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BlockRule:
    id: int | None = None
    username: str | None = None
    title: str | None = None


class Blocklist:
    def __init__(self, rules: list[BlockRule]) -> None:
        self._rules = rules
        self._blocked_ids: set[int] = {r.id for r in rules if r.id is not None}
        self._blocked_usernames: set[str] = {
            r.username.lower() for r in rules if r.username is not None
        }
        self._blocked_titles: set[str] = {
            r.title for r in rules if r.title is not None
        }

    def is_blocked(
        self,
        *,
        chat_id: int | None = None,
        username: str | None = None,
        title: str | None = None,
    ) -> bool:
        if chat_id is not None and chat_id in self._blocked_ids:
            return True
        if username is not None and username.lower() in self._blocked_usernames:
            return True
        if title is not None and title in self._blocked_titles:
            return True
        return False


def load_blocklist(path: str | None) -> Blocklist:
    if not path:
        return Blocklist([])

    p = Path(path)
    if not p.exists():
        print(
            f"[telegram-userapi-mcp] WARNING: blocklist file not found: {p}",
            file=sys.stderr,
        )
        return Blocklist([])

    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(
            f"[telegram-userapi-mcp] WARNING: failed to read blocklist: {exc}",
            file=sys.stderr,
        )
        return Blocklist([])

    rules: list[BlockRule] = []
    for entry in data.get("blocked_chats", []):
        rules.append(
            BlockRule(
                id=entry.get("id"),
                username=entry.get("username"),
                title=entry.get("title"),
            )
        )
    return Blocklist(rules)
