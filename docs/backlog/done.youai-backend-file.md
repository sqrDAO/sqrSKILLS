# YouAI scripts take the backend address from a read-only file, not the environment
**Deps**: —

## Goal
`list_groups.py`, `list_chats.py` and both public-info scripts send `OPENCLAW_GATEWAY_TOKEN` to `YOUAI_API_URL`. A YouAI agent's exec call can override that variable and the approval prompt does not show it, so a normal-looking command could send the token to another host (sqrDAO/YouAI#501). Read the address from a file YouAI writes in the read-only skills folder.

## Files
- `telegram-send/scripts/list_groups.py`, `list-telegram-chats/scripts/list_chats.py`, `public-info/scripts/get_public_info.py`, `public-info/scripts/set_public_info.py` (edited) — address and Twin ID from `.youai-backend.json`, found from the script's own path
- `telegram-send/SKILL.md`, `list-telegram-chats/SKILL.md`, `public-info/SKILL.md` (edited) — requirements; version 1.0.0 (environment variables removed)
- `README.md`, `AGENTS.md`, `.gitignore` (edited) — environment tables, local runs
- `tests/test_public_info.py`, `tests/test_remaining_skills.py` (edited)

## Acceptance
- [ ] `YOUAI_API_URL` and `YOUAI_TWIN_ID` in the environment have no effect, with or without the file
- [ ] A link to a script from another folder still uses the file beside the real script
- [ ] No file: public-info fails and sends nothing; the Telegram scripts skip the backend as before
- [ ] NOT: a change to what `send.py` does, or to any other skill

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → no failures

## Notes
- **Merge only after the YouAI change that writes the file is deployed.** Twins install this repository's `main` at every restart; without the file, public info stops working and Telegram group lookup loses its backend fallback.
- **Revert:** revert this before reverting the YouAI change. YouAI still sets the old variables, so the old scripts work, with the old weakness.
- Not covered: a command that names its script through a variable (`$SKILL_DIR`) can be pointed at another file. YouAI's rules use literal paths; tracked in sqrDAO/YouAI#508.
