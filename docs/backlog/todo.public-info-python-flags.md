# Run the public-info scripts as `python3 -E -s`
**Deps**: —

## Goal
YouAI tells a Twin to run the public-info scripts as `python3 -E -s …` (sqrDAO/YouAI#498), but `SKILL.md` still shows `python3 …`, so the agent reads two different commands. Make `SKILL.md` match, because a `PYTHON*` variable set on the command is not shown in the approval prompt.

## Files
- `public-info/SKILL.md` (edited) — `-E -s` in all four commands, one line on why, version 1.0.1
- `tests/test_public_info.py` (edited) — the command check requires the flags
- `docs/backlog/PRIORITY.md` (edited) — queue entry

## Acceptance
- [ ] All four commands in `SKILL.md` start with `python3 -E -s /twin-data/workspace/skills/public-info/scripts/`
- [ ] `SKILL.md` says why the flags must stay
- [ ] NOT: any change to the scripts or to the 4000-character limit (sqrDAO/YouAI#516 decides that)

## Verify
- `python3 scripts/validate_skills.py` → no errors
- `python3 -m unittest discover -s tests` → no failures
- `python3 -E -s public-info/scripts/set_public_info.py` → the usage error as JSON, exit 1
