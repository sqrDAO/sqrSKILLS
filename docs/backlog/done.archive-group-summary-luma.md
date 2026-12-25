# Archive telegram-group-summary and luma-calendar
**Deps**: sqrDAO/YouAI `retire-group-summary-luma-skills`, merged **and deployed** first: YouAI installs from the head of this repo.

## Goal
Both skills have been overtaken (#112): `telegram-group-summary` finds no messages on a live OpenClaw bot and YouAI has built-in daily summaries; Luma has an official MCP server. Stop offering them without deleting anything, and give the repo a way to archive a skill.

## Files
- `archive/telegram-group-summary/`, `archive/luma-calendar/` (moved), with `SKILL.md` renamed to `SKILL.archived.md`
- `archive/README.md` (new): one line per skill with the reason and the replacement
- `README.md`, `AGENTS.md`, `evals/README.md` (edited): inventory, env tables, counts, "Archiving a Skill"
- `scripts/validate_skills.py`, `tests/test_validate_skills.py`, `tests/test_remaining_skills.py` (edited)

## Acceptance
- [ ] `npx skills add sqrdao/sqrSKILLS --list` offers 13 skills, with and without `--full-depth`
- [ ] The archived files are unchanged apart from their path
- [ ] The validator fails when an archived skill has a `SKILL.md`, has no reason, or is still in the README lists
- [ ] The archived scripts' tests still run
- [ ] NOT: changes to `docs/reviews/` or `done.*` specs, which record the old paths as history

## Verify
- `python3 scripts/validate_skills.py` → `ok: true`, 13 skills, 2 archived
- `python3 -m unittest discover -s tests` → pass
- `npx skills add . --list` and `npx skills add . --list --full-depth` → 13 skills each

## Notes
- Links between skills inside the archived files are left as they were, so they point at the old layout.
- **Revert:** revert the commit; nothing else depends on it once YouAI no longer installs the two skills.
