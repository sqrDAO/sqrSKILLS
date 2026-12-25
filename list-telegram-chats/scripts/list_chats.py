#!/usr/bin/env python3
"""
List Telegram chats (groups and private) that have interacted with this agent.

Sources (in priority order):
  1. Nanobot sessions: ~/.nanobot/workspace/sessions/telegram_*.jsonl
  2. OpenClaw's session database (sessions.json before OpenClaw moved to SQLite)
  3. YouAI backend API (address from the .youai-backend.json that YouAI puts in the
     skills folder, authenticated with OPENCLAW_GATEWAY_TOKEN)

Usage:
    python3 list_chats.py [--no-names]

Output:
    JSON object with "groups" (chat_id < 0) and "private_chats" (chat_id > 0):
    {"groups": [{"chat_id": -100123, "name": "My Group", "type": "supergroup"}],
     "private_chats": [...]}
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
    config_path = os.path.expanduser(
        os.environ.get("NANOBOT_CONFIG", "~/.nanobot/config.json")
    )
    try:
        with open(config_path) as f:
            config = json.load(f)
        return config.get("channels", {}).get("telegram", {}).get("token", "")
    except Exception:
        return ""


def _chats_from_nanobot_sessions() -> dict:
    """Read chat IDs from nanobot session files (telegram_<chat_id>.jsonl)."""
    sessions_dir = os.environ.get("NANOBOT_SESSIONS_DIR") or os.path.join(
        os.environ.get("NANOBOT_WORKSPACE", os.path.expanduser("~/.nanobot/workspace")),
        "sessions",
    )
    if not os.path.isdir(sessions_dir):
        return {"groups": [], "private_chats": []}

    seen: set = set()
    groups = []
    private_chats = []

    try:
        entries = os.listdir(sessions_dir)
    except Exception as e:
        print(f"Warning: could not list nanobot sessions: {e}", file=sys.stderr)
        return {"groups": [], "private_chats": []}

    for filename in entries:
        if not (filename.startswith("telegram_") and filename.endswith(".jsonl")):
            continue
        stem = filename[len("telegram_"):-len(".jsonl")]
        try:
            chat_id = int(stem)
        except ValueError:
            continue
        if chat_id in seen:
            continue
        seen.add(chat_id)

        last_updated = None
        try:
            with open(os.path.join(sessions_dir, filename)) as f:
                first_line = f.readline()
            if first_line:
                meta = json.loads(first_line)
                last_updated = meta.get("updated_at") or meta.get("last_updated") or meta.get("timestamp")
        except Exception:
            pass

        entry: dict = {"chat_id": chat_id}
        if last_updated is not None:
            entry["last_updated"] = last_updated

        if chat_id < 0:
            groups.append(entry)
        else:
            private_chats.append(entry)

    return {
        "groups": sorted(groups, key=lambda e: e["chat_id"]),
        "private_chats": sorted(private_chats, key=lambda e: e["chat_id"]),
    }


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
            chats.append((to.split(":")[1], session.get("chatType", "unknown")))
    return chats


def _chats_from_openclaw_sessions() -> dict:
    """Chat IDs known to a local OpenClaw."""
    seen: set = set()
    groups = []
    private_chats = []
    for raw_id, chat_type in _openclaw_telegram_chats():
        try:
            chat_id = int(raw_id)
        except ValueError:
            continue
        if chat_id in seen:
            continue
        seen.add(chat_id)
        entry = {"chat_id": chat_id, "type": chat_type}
        (groups if chat_id < 0 else private_chats).append(entry)

    return {
        "groups": sorted(groups, key=lambda e: e["chat_id"]),
        "private_chats": sorted(private_chats, key=lambda e: e["chat_id"]),
    }


class BackendConfigError(RuntimeError):
    """The YouAI backend configuration or response is unsafe to use."""


class _NoBackendRedirects(urllib.request.HTTPRedirectHandler):
    """Never forward a gateway credential beyond the configured endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _chats_from_backend() -> dict:
    """Fallback: query the YouAI backend API.

    Authenticates with the twin's secret gateway token. The twin ID is public and is
    never accepted as a credential.
    """
    try:
        backend = json.loads(BACKEND_FILE.read_text(encoding="utf-8"))
        api_url, twin_id = backend["api_url"].strip().rstrip("/"), backend["twin_id"].strip()
    except FileNotFoundError:
        return {"groups": [], "private_chats": []}  # not a YouAI runtime
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise BackendConfigError(f"{BACKEND_FILE.name} is unreadable or malformed") from None
    if not api_url or not twin_id:
        return {"groups": [], "private_chats": []}
    token = os.environ.get("OPENCLAW_GATEWAY_TOKEN", "").strip()
    if not token:
        raise BackendConfigError(
            "OPENCLAW_GATEWAY_TOKEN is not set; it is required to query the YouAI "
            "backend for Telegram chats"
        )

    url = f"{api_url}/api/twins/{urllib.parse.quote(twin_id)}/telegram/chats"
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {token}"}, method="GET"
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
        return {"groups": [], "private_chats": []}
    except Exception as e:
        print(f"Warning: could not reach backend: {e}", file=sys.stderr)
        return {"groups": [], "private_chats": []}

    chats = data.get("chats", [])
    groups = [c for c in chats if c.get("chat_id", 0) < 0]
    private_chats = [c for c in chats if c.get("chat_id", 0) > 0]
    return {
        "groups": sorted(groups, key=lambda e: e["chat_id"]),
        "private_chats": sorted(private_chats, key=lambda e: e["chat_id"]),
    }


def _merge(a: dict, b: dict) -> dict:
    """Merge two {groups, private_chats} dicts, deduplicating by chat_id (a takes priority)."""
    seen: set = set()
    groups = []
    private_chats = []
    for entry in a["groups"] + b["groups"]:
        if entry["chat_id"] not in seen:
            seen.add(entry["chat_id"])
            groups.append(entry)
    for entry in a["private_chats"] + b["private_chats"]:
        if entry["chat_id"] not in seen:
            seen.add(entry["chat_id"])
            private_chats.append(entry)
    return {
        "groups": sorted(groups, key=lambda e: e["chat_id"]),
        "private_chats": sorted(private_chats, key=lambda e: e["chat_id"]),
    }


def _resolve_names(chats: list) -> list:
    """Enrich each chat entry with its name from the Telegram Bot API (getChat)."""
    bot_token = _telegram_bot_token()
    if not bot_token:
        return chats

    enriched = []
    for c in chats:
        chat_id = c["chat_id"]
        try:
            url = (
                f"https://api.telegram.org/bot{bot_token}/getChat"
                f"?chat_id={urllib.parse.quote(str(chat_id))}"
            )
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read())
            if data.get("ok"):
                result = data["result"]
                first = result.get("first_name", "")
                last = result.get("last_name", "")
                full_name = (first + (" " + last if last else "")).strip()
                name = result.get("title") or full_name or result.get("username")
                chat_type = result.get("type", c.get("type", "unknown"))
                enriched.append({**c, "name": name, "type": chat_type})
            else:
                enriched.append({**c, "name": None})
        except Exception as e:
            print(f"Warning: could not resolve name for chat {chat_id}: {e}", file=sys.stderr)
            enriched.append({**c, "name": None})

    return enriched


def list_chats(resolve_names: bool = True) -> dict:
    nanobot = _chats_from_nanobot_sessions()
    openclaw = _chats_from_openclaw_sessions()
    result = _merge(nanobot, openclaw)
    if not (result["groups"] or result["private_chats"]):
        result = _chats_from_backend()
    if resolve_names:
        return {
            "groups": _resolve_names(result["groups"]),
            "private_chats": _resolve_names(result["private_chats"]),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-names", action="store_true", help="Skip name resolution via Telegram API")
    args = parser.parse_args()
    try:
        result = list_chats(resolve_names=not args.no_names)
    except BackendConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        print(json.dumps({"error": str(e)}, indent=2))
        sys.exit(1)
    print(json.dumps(result, indent=2))
