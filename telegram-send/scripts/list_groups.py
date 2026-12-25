#!/usr/bin/env python3
"""
List Telegram group chats this agent is known to be a member of.

Sources (in priority order):
  1. Nanobot sessions: ~/.nanobot/workspace/sessions/telegram_*.jsonl
  2. OpenClaw's session database (sessions.json before OpenClaw moved to SQLite)
  3. YouAI backend API (address from the .youai-backend.json that YouAI puts in the
     skills folder, authenticated with OPENCLAW_GATEWAY_TOKEN)

Group names are resolved via the Telegram Bot API (getChat).

Usage:
    python list_groups.py [--no-names]

Output:
    JSON array on stdout, e.g.:
    [{"chat_id": -1001234567890, "name": "My Group", "type": "supergroup"}]

    Returns [] if no groups are known.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Written by YouAI into the skills folder, which it mounts read-only. Found from this
# file's own path, never from the environment: a caller can override a variable without
# the approval prompt showing it, and the token would go to that address.
BACKEND_FILE = Path(__file__).resolve().parents[2] / ".youai-backend.json"


def _telegram_bot_token() -> str:
    """Read the bot token from env or nanobot config.json."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if token:
        return token
    config_path = os.environ.get(
        "NANOBOT_CONFIG",
        os.path.expanduser("~/.nanobot/config.json"),
    )
    try:
        with open(config_path) as f:
            config = json.load(f)
        return config.get("channels", {}).get("telegram", {}).get("token", "")
    except Exception:
        return ""


def _groups_from_nanobot_sessions() -> list:
    """Read group chat IDs from nanobot session files (telegram_<chat_id>.jsonl, negative IDs only)."""
    sessions_dir = os.environ.get("NANOBOT_SESSIONS_DIR") or os.path.join(
        os.environ.get("NANOBOT_WORKSPACE", os.path.expanduser("~/.nanobot/workspace")),
        "sessions",
    )
    if not os.path.isdir(sessions_dir):
        return []

    seen: set = set()
    groups = []

    try:
        entries = os.listdir(sessions_dir)
    except Exception as e:
        print(f"Warning: could not list nanobot sessions: {e}", file=sys.stderr)
        return []

    for filename in entries:
        if not (filename.startswith("telegram_") and filename.endswith(".jsonl")):
            continue
        stem = filename[len("telegram_"):-len(".jsonl")]
        try:
            chat_id = int(stem)
        except ValueError:
            continue
        if chat_id >= 0 or chat_id in seen:
            continue
        seen.add(chat_id)
        groups.append({"chat_id": chat_id})

    return groups


def _openclaw_state_dir() -> str:
    """OPENCLAW_STATE_DIR, else the first default that exists (YouAI, then OpenClaw)."""
    configured = os.environ.get("OPENCLAW_STATE_DIR", "").strip()
    if configured:
        return os.path.expanduser(configured)
    for default in ("/twin-data/state", os.path.expanduser("~/.openclaw")):
        if os.path.isdir(default):
            return default
    return ""


def _openclaw_telegram_chats() -> list:
    """(chat_id, type) pairs from the main agent's local OpenClaw state.

    Current OpenClaw keeps them in SQLite. Once that database holds them, a leftover
    sessions.json is stale and is not read.
    """
    state_dir = _openclaw_state_dir()
    if not state_dir:
        return []
    agent_dir = os.path.join(state_dir, "agents", "main")
    db_path = os.path.join(agent_dir, "agent", "openclaw-agent.sqlite")
    if os.path.exists(db_path):
        try:
            import sqlite3  # some minimal Python builds leave it out

            # mode=ro: never create, migrate or lock out the live gateway's database.
            conn = sqlite3.connect(f"file:{urllib.parse.quote(db_path)}?mode=ro", uri=True, timeout=5)
            try:
                if conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'conversations'"
                ).fetchone():
                    rows = conn.execute(
                        "SELECT peer_id, kind FROM conversations WHERE channel = 'telegram' "
                        "ORDER BY updated_at DESC"
                    ).fetchall()
                    # A forum topic's peer_id is "<chat id>:topic:<n>".
                    return [(peer.split(":")[0], "private" if kind == "direct" else kind)
                            for peer, kind in rows]
            finally:
                conn.close()
        except Exception as e:
            print(f"Warning: could not read OpenClaw's session database: {e}", file=sys.stderr)
            return []

    sessions_path = os.path.join(agent_dir, "sessions", "sessions.json")
    if not os.path.exists(sessions_path):
        return []
    try:
        with open(sessions_path) as f:
            data = json.load(f)
    except Exception as e:
        print(f"Warning: could not read sessions.json: {e}", file=sys.stderr)
        return []
    chats = []
    for session in data.values():
        to = session.get("lastTo") or session.get("deliveryContext", {}).get("to", "")
        if isinstance(to, str) and to.startswith("telegram:"):
            chats.append((to.split(":")[1], session.get("chatType", "group")))
    return chats


def _groups_from_openclaw_sessions() -> list:
    """Group chat IDs known to a local OpenClaw."""
    seen: set = set()
    groups = []
    for raw_id, chat_type in _openclaw_telegram_chats():
        try:
            chat_id = int(raw_id)
        except ValueError:
            continue
        if chat_id < 0 and chat_id not in seen:
            seen.add(chat_id)
            groups.append({"chat_id": chat_id, "type": chat_type})
    return groups


class BackendConfigError(RuntimeError):
    """The YouAI backend configuration or response is unsafe to use."""


class _NoBackendRedirects(urllib.request.HTTPRedirectHandler):
    """Never forward a gateway credential beyond the configured endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _groups_from_backend() -> list:
    """Fallback: query the YouAI backend API for known group chats.

    Authenticates with the twin's secret gateway token. The twin ID is public and is
    never accepted as a credential.
    """
    try:
        backend = json.loads(BACKEND_FILE.read_text(encoding="utf-8"))
        api_url, twin_id = backend["api_url"].strip().rstrip("/"), backend["twin_id"].strip()
    except FileNotFoundError:
        return []  # not a YouAI runtime
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise BackendConfigError(f"{BACKEND_FILE.name} is unreadable or malformed") from None

    if not api_url or not twin_id:
        return []
    token = os.environ.get("OPENCLAW_GATEWAY_TOKEN", "").strip()
    if not token:
        raise BackendConfigError(
            "OPENCLAW_GATEWAY_TOKEN is not set; it is required to query the YouAI "
            "backend for Telegram groups"
        )

    url = f"{api_url}/api/twins/{urllib.parse.quote(twin_id)}/telegram/chats"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    try:
        # No proxy from the environment either: the token goes to api_url and nowhere else.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoBackendRedirects())
        with opener.open(req, timeout=10) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        e.close()
        if 300 <= e.code < 400:
            raise BackendConfigError(
                f"YouAI backend redirect refused (HTTP {e.code}); "
                "the configured address is not the final endpoint"
            ) from None
        if e.code in (401, 403):
            raise BackendConfigError(
                f"YouAI backend rejected OPENCLAW_GATEWAY_TOKEN (HTTP {e.code})"
            ) from None
        print(f"Warning: backend returned HTTP {e.code} for chat list", file=sys.stderr)
        return []
    except Exception as e:
        print(f"Warning: could not reach backend: {e}", file=sys.stderr)
        return []

    chats = data.get("chats", [])
    return [c for c in chats if c.get("chat_id", 0) < 0]


def _resolve_names(groups: list) -> list:
    """Enrich each group entry with its name from the Telegram Bot API (getChat)."""
    bot_token = _telegram_bot_token()
    if not bot_token:
        return groups

    enriched = []
    for g in groups:
        chat_id = g["chat_id"]
        try:
            url = (
                f"https://api.telegram.org/bot{bot_token}/getChat"
                f"?chat_id={urllib.parse.quote(str(chat_id))}"
            )
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read())
            if data.get("ok"):
                result = data["result"]
                name = (
                    result.get("title")
                    or result.get("first_name")
                    or result.get("username")
                )
                chat_type = result.get("type", g.get("type", "group"))
                enriched.append({"chat_id": chat_id, "name": name, "type": chat_type})
            else:
                enriched.append({**g, "name": None})
        except Exception as e:
            print(f"Warning: could not resolve name for chat {chat_id}: {e}", file=sys.stderr)
            enriched.append({**g, "name": None})

    return enriched


def list_groups(resolve_names: bool = True, use_backend: bool = True) -> list:
    """Known groups from local sessions; the YouAI backend only when they are empty
    and use_backend is set (it sends OPENCLAW_GATEWAY_TOKEN there)."""
    nanobot = _groups_from_nanobot_sessions()
    openclaw = _groups_from_openclaw_sessions()
    seen: set = set()
    groups = []
    for g in nanobot + openclaw:
        if g["chat_id"] not in seen:
            seen.add(g["chat_id"])
            groups.append(g)
    if not groups and use_backend:
        groups = _groups_from_backend()
    groups = sorted(groups, key=lambda g: g["chat_id"])
    if resolve_names:
        return _resolve_names(groups)
    return groups


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-names", action="store_true", help="Skip name resolution via Telegram API")
    args = parser.parse_args()
    try:
        groups = list_groups(resolve_names=not args.no_names)
    except BackendConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        sys.exit(1)
    print(json.dumps(groups, ensure_ascii=False))


if __name__ == "__main__":
    main()
