# Bring stale README facts in line with the repository

**Deps**: —

## Goal
A README audit on 2026-12-05 found facts that no longer match `main`:

1. Three skill entries quote baseline dates from August–September 2026. The weekly
   refresh has moved them since (visa data 2026-10-19, radar baseline 30 Nov 2026,
   web3 roster 2026-12-01), and will keep moving them. Replace the dates with where
   the current date lives, so the README stops going stale each week.
2. The Requirements table lists `YOUAI_API_URL`, `YOUAI_TWIN_ID` and
   `OPENCLAW_GATEWAY_TOKEN` as required for `telegram-send`. Its `SKILL.md` lists them
   as an optional YouAI backend fallback.
3. The README says MIT, but there is no `LICENSE` file. Add the standard MIT text.
4. The Contributing step lists two of the CI checks; `test.yml` runs five. Two skill
   entries hand-count their reference files ("eight", "six").

## Files
- `README.md` (edited) — the three skill entries, the telegram-send row, the reference
  counts, the Contributing checks and the License line
- `LICENSE` (new) — MIT, Copyright (c) 2026 sqrDAO
- `docs/backlog/PRIORITY.md` (edited) — queue entry

## Acceptance
- [ ] No hardcoded baseline date remains in the visa, radar or web3 entries
- [ ] telegram-send requires only `TELEGRAM_BOT_TOKEN`; the YouAI variables are optional
- [ ] `LICENSE` exists with the MIT text, and the README License section links to it
- [ ] Contributing step 5 lists every check in `.github/workflows/test.yml`
- [ ] NOT: change any skill, data file, script, test or workflow

## Verify
- `python3 scripts/validate_skills.py` → no errors
- `python3 -m unittest discover -s tests -v` → passes (sandbox DNS errors aside)
- `grep -nE "17 August|31 August|11 September" README.md` → no match
