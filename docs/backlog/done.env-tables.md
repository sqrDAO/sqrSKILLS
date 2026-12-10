# Reconcile the per-skill environment tables
**Deps**: —

## Goal
`README.md` ("Requirements") and `AGENTS.md` ("Per-Skill Environment Variables")
disagree with each other and with what the scripts read (#99). Make both tables
list every skill directory and agree with the code: a variable is required only
when the script fails without it, and every variable a script reads is listed.
Docs only.

## Files
- `README.md` (edited) — Requirements rows for `telegram-send`,
  `list-telegram-chats`, `nearby-places-search`, `vietnam-crypto-radar`,
  `telegram-group-summary`
- `AGENTS.md` (edited) — rows for `nearby-places-search`, `list-telegram-chats`,
  `telegram-group-summary`; new `web3-opportunities` row
- `docs/backlog/PRIORITY.md` (edited) — open-queue entry

## Acceptance
- [ ] `list-telegram-chats`: `TELEGRAM_BOT_TOKEN` is optional in both tables
      (`list_chats.py` only uses it for names; `SKILL.md`: "Without a token,
      `name` is omitted"); both list `NANOBOT_CONFIG`, `NANOBOT_SESSIONS_DIR`,
      `NANOBOT_WORKSPACE`
- [ ] `telegram-group-summary`: `TELEGRAM_BOT_TOKEN` is optional in both tables
      (`fetch_messages.py` warns and skips the Bot API fallback without it)
- [ ] `telegram-send`: README lists `NANOBOT_SESSIONS_DIR`, `NANOBOT_WORKSPACE`,
      `OPENCLAW_STATE_DIR` (`list_groups.py` lines 50-51, 84)
- [ ] `nearby-places-search`: both tables list `OPENCLAW_WORKSPACE_DIR` and
      `NANOBOT_WORKSPACE`, and the `.google-places.env` key-file fallback
- [ ] `vietnam-crypto-radar`: README requires web search/fetch, as AGENTS.md does
- [ ] AGENTS.md has a `web3-opportunities` row
- [ ] Every skill directory has a row in both tables
- [ ] NOT: changes to any `SKILL.md`, script, or version
- [ ] NOT: `singapore-company-ops` rows (PR #94) or rows that are already right

## Verify
- `python3 scripts/validate_skills.py` → exit 0
- `python3 -m unittest discover -s tests` → OK
- `git diff --check` → no output
- For each skill, `grep -rn 'os.environ' <skill>/scripts` → every variable is
  in both rows

## Notes
`telegram-group-summary/SKILL.md` still calls `TELEGRAM_BOT_TOKEN` required, and
the README inventory line repeats it. Changing the skill is out of scope here.
