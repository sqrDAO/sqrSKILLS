# luma-calendar: current API key endpoint, `id`, and Markdown descriptions
**Deps**: —

## Goal
Issue #97. `get-self` calls `GET /v1/users/get-self`, which Luma marks
"Deprecated for API keys: returns the user who created the key, who isn't
necessarily the one acting" and replaces with `GET /v1/api-keys/get-self`
(https://docs.luma.com/reference/get_v1-users-get-self,
https://docs.luma.com/reference/get_v1-api-keys-get-self). The skill uses only
API keys, so it always hits the deprecated case and can report the wrong
identity. SKILL.md also tells agents to read `api_id` (current event schemas
carry `id`; `api_id` survives only as deprecated "Use `id` instead" fields),
calls `--description` "plain text or HTML" though the create body takes only
`description_md` (Markdown), documents one of three `geo_address_json` shapes,
and says keys are scoped to a single calendar though organization keys exist and
team or organization keys create events with no host
(https://docs.luma.com/reference/post_v1-events-create).

## Files
- `luma-calendar/scripts/luma_calendar.py` (edited) — `get-self` calls
  `/v1/api-keys/get-self`; `event_id()` reads `id`, falling back to `api_id`
  (also under a nested `event`); `list-events`, `get-event` and `create-event`
  output always carries `id`; help text for `--description`, `--geo-address-json`
  and `--url` matches the API.
- `luma-calendar/SKILL.md` (edited) — version 0.2.0; `get-self` output, `id` over
  `api_id`, Markdown descriptions, the three venue shapes, slug length, key
  scopes and the no-host caveat.
- `tests/test_remaining_skills.py` (edited) — mocked HTTP tests for the endpoint,
  ID fallback, and the create-event body.

## Acceptance
- [ ] `get-self` requests `https://public-api.luma.com/v1/api-keys/get-self`.
- [ ] Event objects printed by `list-events`, `get-event` and `create-event` have
      `id`, copied from `api_id` when the response carries only `api_id`; an
      existing `id` is never overwritten.
- [ ] SKILL.md no longer says `api_id`, "plain text or HTML", or "single calendar".
- [ ] MINOR bump: `get-self` now prints the key, not a user profile.
- [ ] NOT: no argument, subcommand or env var is renamed or removed.
- [ ] NOT: no live Luma API call in tests.

## Verify
- `python3 -m unittest tests.test_remaining_skills -k Luma` → all pass
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → all pass
- `python3 scripts/check_unanchored.py --since origin/main` → passes
- `git diff --check` → no output

## Notes
`/v1/users/get-self` still works for OAuth tokens; this skill has none.
