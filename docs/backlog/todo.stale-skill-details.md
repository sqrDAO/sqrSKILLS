# Make the Telegram skills find chats on current OpenClaw, and fix stale details
**Deps**: —

## Goal
OpenClaw moved its sessions from `sessions.json` to SQLite, so `telegram-send` and
`list-telegram-chats` find no chats, or return the contents of a leftover old file. Read the
database instead, and correct the other stale details in #112.

## Files
- `telegram-send/scripts/list_groups.py`, `list-telegram-chats/scripts/list_chats.py` (edited) — read the `conversations` table
- `telegram-send/SKILL.md`, `list-telegram-chats/SKILL.md` (edited) — sources and default folder
- `nearby-places-search/SKILL.md` (edited) — the key file also works
- `vietnam-visa-check/SKILL.md`, `evals/vietnam-visa-check/wiki/skill-impact.md` (edited) — no fixed date in the description; logged
- `tests/test_remaining_skills.py` (edited)
- `docs/backlog/PRIORITY.md` (edited)

## Acceptance
- [ ] With an OpenClaw 2026.10 database, both scripts list its Telegram chats, one entry per chat even with forum topics
- [ ] A leftover `sessions.json` is ignored once the database holds the chats, and still read when it does not
- [ ] An unreadable database gives a warning on stderr, not old data
- [ ] The scripts open the database read-only and create no files
- [ ] Without `OPENCLAW_STATE_DIR`, a standard install (`~/.openclaw`) is found
- [ ] NOT: read other agents than `main`, message contents, or change `send.py`

## Verify
- `python3 scripts/validate_skills.py` → valid
- `python3 -m unittest discover -s tests` → OK
- Import a sample `sessions.json` with `openclaw doctor --session-sqlite import --session-sqlite-all-agents` (2026.10.2), then run both scripts with `--no-names` → the sample chats

## Notes
- The scripts stay self-contained: each skill installs alone, so the reader is in both files
