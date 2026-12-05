# public-info: read and replace a YouAI agent's public info from chat
**Deps**: — (backend half: YouAI `owner-chat-public-info`, sqrDAO/YouAI#422)

## Goal
A YouAI agent's public info (what its public web chat / Messenger version tells anyone)
can only be edited in the dashboard, so facts the owner tells the agent in chat never
reach it. Add the `public-info` skill: the agent reads the stored text and replaces it
on the owner's request, through YouAI's gateway-token `GET`/`PUT
/api/twins/{id}/public-info`.

## Files
- `public-info/SKILL.md` (new) — rules (owner only, read first, nothing private, full
  text shown and confirmed, every write asks for approval), commands, errors
- `public-info/scripts/get_public_info.py` (new) — one GET, no arguments
- `public-info/scripts/set_public_info.py` (new) — one PUT; the full new text is the
  single argv value, or `--clear`
- `tests/test_public_info.py` (new) — both scripts run as subprocesses against a local
  fake backend, plus static checks
- `README.md`, `AGENTS.md` (edited) — inventory, install line, environment variables

## Acceptance
- [ ] `get_public_info.py` sends `GET {YOUAI_API_URL}/api/twins/{YOUAI_TWIN_ID}/public-info`
      with `Authorization: Bearer <OPENCLAW_GATEWAY_TOKEN>` and prints `public_info`,
      `length`, `max_length`, `updated_by`, `updated_at`.
- [ ] `set_public_info.py '<text>'` sends `PUT` with the body `{"public_info": <text>}`
      and nothing else, and prints the stored text and `queued`.
- [ ] Text over 4000 characters (after trimming, as the backend trims) is refused with
      the actual length before any request. Empty text is refused; `--clear` clears.
- [ ] Anything but exactly one text argument (`--` allowed before it) is a usage error
      with no request: no file, stdin, URL or field options exist.
- [ ] 401/403, 404, 422, 429 (with `Retry-After`), other statuses, redirects, a
      non-JSON answer and an unreachable backend each give `{"error": ...}`, exit 1.
- [ ] Redirects are refused: no second request, to any host.
- [ ] SKILL.md names `get_public_info.py` as mandatory before a change and refuses the
      opt-out (the lookup invariant), and matches YouAI's `public-info` rule for `main`.
- [ ] NOT: the token is printed, logged, or sent to any host but `YOUAI_API_URL`.
- [ ] NOT: either script runs a program, loads code, reads stdin, or reads or writes a
      file; imports are `json`, `os`, `re`, `sys`, `urllib.*` only.
- [ ] NOT: the read script can write (its only method is `GET`, it takes no arguments).
- [ ] NOT: any other Twin field can be changed.

## Verify
- `python3 scripts/validate_skills.py` → passes
- `python3 -m unittest discover -s tests -v` → passes
- `python3 scripts/check_unanchored.py --since origin/main` → passes
- YouAI staging Twin (after sqrDAO/YouAI#422 and its catalog entry): owner asks on
  Telegram to add a line → agent shows the full text → approval prompt shows the whole
  command → approve → web chat answers with the new line

## Notes
- Two scripts, not one with subcommands. YouAI's no-prompt exec allowlist
  (`AUDITED_SKILL_SCRIPTS`) matches a script path, not its arguments, so a `get`/`set`
  subcommand script could only be allowed or prompted as a whole. The write must always
  prompt: the prompt is the owner check, and it is why the text is an argv value.
- The read script is not safe to allowlist today either: it sends the gateway token to
  `YOUAI_API_URL`, which OpenClaw's exec `env` parameter can redirect (the reason
  `list_groups.py` and `list_chats.py` prompt). The split keeps that a YouAI decision.
- Each script is self-contained (no shared module), so the unit a reviewer audits is
  one file. The duplicated request code is the price.
- YouAI installs sqrSKILLS from `HEAD`. Until its catalog lists `public-info`, no Twin
  installs this skill, so merging here changes nothing in production.
