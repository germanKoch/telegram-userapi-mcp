import json
import tempfile
from pathlib import Path

from telegram_userapi_mcp.blocklist import Blocklist, BlockRule, load_blocklist


def test_block_by_id():
    bl = Blocklist([BlockRule(id=123)])
    assert bl.is_blocked(chat_id=123)
    assert not bl.is_blocked(chat_id=456)


def test_block_by_username_case_insensitive():
    bl = Blocklist([BlockRule(username="Secret_Channel")])
    assert bl.is_blocked(username="secret_channel")
    assert bl.is_blocked(username="SECRET_CHANNEL")
    assert not bl.is_blocked(username="other_channel")


def test_block_by_title_case_sensitive():
    bl = Blocklist([BlockRule(title="Private Group")])
    assert bl.is_blocked(title="Private Group")
    assert not bl.is_blocked(title="private group")


def test_no_match_returns_false():
    bl = Blocklist([BlockRule(id=1), BlockRule(username="x")])
    assert not bl.is_blocked(chat_id=999, username="y", title="z")


def test_empty_blocklist():
    bl = Blocklist([])
    assert not bl.is_blocked(chat_id=1, username="a", title="b")


def test_load_blocklist_from_file():
    data = {
        "blocked_chats": [
            {"id": 111, "comment": "Family chat"},
            {"username": "work_channel", "comment": "Work"},
            {"title": "Secret Group"},
        ]
    }
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        f.flush()
        bl = load_blocklist(f.name)

    assert bl.is_blocked(chat_id=111)
    assert bl.is_blocked(username="Work_Channel")
    assert bl.is_blocked(title="Secret Group")
    assert not bl.is_blocked(chat_id=222)
    Path(f.name).unlink()


def test_load_blocklist_missing_file(capsys):
    bl = load_blocklist("/nonexistent/path.json")
    assert not bl.is_blocked(chat_id=1)
    captured = capsys.readouterr()
    assert "WARNING" in captured.err


def test_load_blocklist_none():
    bl = load_blocklist(None)
    assert not bl.is_blocked(chat_id=1)


def test_load_blocklist_empty_string():
    bl = load_blocklist("")
    assert not bl.is_blocked(chat_id=1)


def test_load_blocklist_invalid_json(capsys, tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("not json at all")
    bl = load_blocklist(str(bad_file))
    assert not bl.is_blocked(chat_id=1)
    captured = capsys.readouterr()
    assert "WARNING" in captured.err


def test_multiple_rules_any_match():
    bl = Blocklist([
        BlockRule(id=10),
        BlockRule(username="chan"),
        BlockRule(title="Grp"),
    ])
    assert bl.is_blocked(chat_id=10)
    assert bl.is_blocked(username="chan")
    assert bl.is_blocked(title="Grp")
    assert not bl.is_blocked(chat_id=20, username="other", title="Other")
