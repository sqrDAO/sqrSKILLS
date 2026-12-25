---
name: telegram-send
version: 1.0.1
description: |
  Send a message to a Telegram group or channel this agent's Telegram bot can access. Use this skill whenever the user asks to send, post, or broadcast a message to a Telegram group or channel. Trigger phrases: "send a message to [group]", "post to Telegram", "broadcast to [channel]", "message the [group name] Telegram group". Requires TELEGRAM_BOT_TOKEN.
allowed-tools:
  - Bash(python3 *)
metadata:
  nanobot:
    always: true
---

# telegram-send

Send messages to Telegram groups and channels that the agent's Telegram bot can access.

## Overview

This skill lets the user instruct the agent to broadcast a message to any Telegram group or channel the bot has previously interacted with.

## Required Environment Variables

- `TELEGRAM_BOT_TOKEN` — Telegram bot token. Auto-discovered from `channels.telegram.token` in `~/.nanobot/config.json` (override path with `NANOBOT_CONFIG`) if not set in the environment.

`$SKILL_DIR` in the commands below means this skill's installed directory. If your agent does not set it automatically, replace it with the path to this `telegram-send` directory before running the command.

## Optional (OpenClaw)

- `OPENCLAW_STATE_DIR` — where OpenClaw keeps its state. Default: `/twin-data/state` (YouAI) if it exists, else `~/.openclaw`. Groups come from the `main` agent's session database there (`agents/main/agent/openclaw-agent.sqlite`), or from `agents/main/sessions/sessions.json` on versions without it.

## Optional (YouAI runtime)

- `.youai-backend.json` in the skills folder — written by YouAI: the backend address and Twin ID (fallback group discovery when no local sessions exist). `list_groups.py` ignores any address in an environment variable.
- `OPENCLAW_GATEWAY_TOKEN` — the twin's secret token, sent as the backend bearer credential. Used only when local sessions are empty; if it is missing or rejected, `list_groups.py` prints `{"error": ...}` and exits 1. `send.py --keyword` matches local-session groups only and never calls the backend.

## Commands

### List known groups

```bash
python3 "$SKILL_DIR/scripts/list_groups.py"
```

Returns a JSON array of group chats the bot has interacted with:

```json
[
  {"chat_id": -1001234567890, "name": "Team Chat", "type": "supergroup"},
  {"chat_id": -987654321, "name": "Marketing", "type": "group"}
]
```

Returns `[]` if no groups are known yet or the backend is unreachable.

### Send a message to a specific chat

```bash
python3 "$SKILL_DIR/scripts/send.py" <chat_id> "<message>"
```

Example:

```bash
python3 "$SKILL_DIR/scripts/send.py" -1001234567890 "Meeting at 3pm today!"
```

Prints one JSON result on stdout and exits 0 on success, 1 on failure (diagnostics go to stderr).

### Send to all groups matching a keyword

```bash
python3 "$SKILL_DIR/scripts/send.py" --keyword <substr> "<message>"
```

Fetches groups known from local sessions (never the YouAI backend), filters by name (case-insensitive substring match), and sends to every match.

Example:

```bash
python3 "$SKILL_DIR/scripts/send.py" --keyword crypto "Market update: BTC up 5%!"
```

Prints one JSON result containing per-group success/error records. Exits 0 if all sends succeeded, 1 if any failed.

## Usage Instructions

1. When the user asks to send a message to a specific group, first run `list_groups.py`
   to discover available groups and resolve the target group name to a `chat_id`.
2. If the requested group is not in the list, inform the user that the bot has not
   received any messages from that group yet (the bot must be added and have received
   at least one message for it to appear).
3. Run `send.py` with the resolved `chat_id` and the message text.
4. Never guess or fabricate a `chat_id`.
5. When the user asks to send to multiple groups matching a keyword (e.g. "send to all
   crypto groups"), use `send.py --keyword <substr> "<message>"` — it handles the lookup
   and fan-out internally.

## Notes

- Only groups that have sent at least one message to this bot/agent are discoverable.
- `name` is resolved via the Telegram Bot API (`getChat`) using `TELEGRAM_BOT_TOKEN`. If the bot has been removed from a group, `name` will be `null` — the `chat_id` is still valid for sending if the bot is re-added.
- The bot must still be a member of the group for the send to succeed.
- Messages support standard Markdown formatting: `**bold**`, `*italic*`, `_italic_`, `` `code` ``, ` ```code blocks``` `, `~~strikethrough~~`. Code spans are preserved literally while prose is converted to Telegram HTML.

## Related Skills

- [list-telegram-chats](../list-telegram-chats/SKILL.md) — list all known chats before deciding where to send

Backend redirects are refused with a JSON error and exit status 1 to protect the
gateway token. The backend address in
`.youai-backend.json` must be the final endpoint.
