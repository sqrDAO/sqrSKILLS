# telegram-group-summary: token is optional
**Deps**: —

## Goal
Issue #105: the skill's description, its environment section and the README
inventory say `TELEGRAM_BOT_TOKEN` is required, but `fetch_messages.py` reads
`OPENCLAW_STATE_DIR` exports first and skips the Bot API fallback with a warning
when no token is set. Agents may refuse to run or ask for a token they don't need.

## Files
- `telegram-group-summary/SKILL.md` (edited) — description and environment section; version 0.1.3 → 0.1.4.
- `README.md` (edited) — inventory line.
- `docs/backlog/PRIORITY.md` (edited) — queue entry.

## Acceptance
- [ ] No text in the skill or README calls `TELEGRAM_BOT_TOKEN` required for this skill.
- [ ] The skill says what happens without a token (warning, fallback skipped).
- [ ] NOT: script changes.

## Verify
- `grep -n "Requires TELEGRAM_BOT_TOKEN\|Requires \`TELEGRAM_BOT_TOKEN\`" telegram-group-summary/SKILL.md README.md` → no telegram-group-summary hits.
- `python3 scripts/validate_skills.py` → ok.
- `python3 -m unittest discover -s tests` → all pass.
- `git diff --check` → clean.

## Notes
- Code basis: `fetch_messages.py:82` (exports first), `:120-123` (no-token warning).
