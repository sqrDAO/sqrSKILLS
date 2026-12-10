# Re-check web3 entries whose dates have passed, and fix the ones that did
**Deps**: —

## Goal
Fixes #96. `web3-opportunities` showed Alliance DAO, HUST BK-Fintech Hackday and
Draper University as `open` after their deadlines had passed. The weekly
refresh's web3 leg re-checks at most 15 entries, chosen by the oldest
`last_verified`. A deadline that passes between refreshes never makes an entry
old enough to be picked, so an entry verified recently can go stale and stay
stale for weeks.

Two parts:
1. **Data.** Re-check every open/rolling/cohort-based entry whose notes name a
   date before 2026-12-10 against the program's own live page. Correct status,
   dates and notes. Raise `last_verified` only on entries opened today.
2. **Selection.** A deterministic pre-pass (`scripts/refresh_queue.py`) picks
   the leg's entries. It first picks every open, rolling or cohort-based entry
   whose notes or cadence name a date after its `last_verified` and before
   today (a date that was upcoming when last checked and has since passed). It
   then fills up to the cap with the oldest `last_verified`, non-closed first,
   ties broken on id. The workflow passes the list into the leg's prompt, so
   the selection no longer depends on the model reading prose dates.

## Files
- `scripts/refresh_queue.py` (new) — the selection, JSON to stdout, optional `--github-output`
- `.github/workflows/weekly-skill-refresh.yml` (edited) — run the pre-pass before the web3 leg and name its picks in the prompt
- `tests/test_refresh_queue.py` (new) — date parsing, selection order, the cap, and the workflow wiring
- `web3-opportunities/data/web3_opportunities.json` (edited) — re-checked entries
- `tests/test_web3_opportunities.py` (edited) — the Alliance DAO deadline fact moves to ALL20
- `evals/scripts/build_web3_cases.py` (edited) — the open-accelerator name lists follow the roster
- `evals/web3-opportunities/cases.jsonl`, `cases-v2.jsonl` (regenerated)
- `evals/web3-opportunities/wiki/logs.md` (edited) — harness realignment entry, not a skill edit
- `web3-opportunities/SKILL.md` (edited) — PATCH version bump only
- `docs/backlog/PRIORITY.md` (edited) — queue entry
- `AGENTS.md` (edited) — one paragraph on how the web3 leg picks entries

## Acceptance
- [ ] No open/rolling/cohort-based entry in the roster names a deadline or event
      before 2026-12-10 as upcoming or open
- [ ] Each raised `last_verified` is 2026-12-10, on an entry whose content changed
      after a live check today; entries that could not be loaded keep their date
- [ ] `refresh_queue.py` lists a lapsed entry ahead of older entries, even when its
      `last_verified` is the newest in the roster
- [ ] A date already past when the entry was last verified, or a "Checked <date>"
      stamp, does not count as lapsed
- [ ] The web3 leg's prompt names the queue's picks, and the step that computes
      them runs before the leg
- [ ] `build_web3_cases.py --check` passes on the regenerated splits
- [ ] NOT: no change to `web3-opportunities/SKILL.md` beyond `version:`
- [ ] NOT: no wiki content copied into the skill directory

## Verify
- `python3 scripts/validate_skills.py` → `"ok": true`
- `python3 -m unittest discover -s tests` → OK
- `python3 scripts/check_unanchored.py --since origin/main` → passes
- `python3 scripts/check_anchors.py --targets web3` → no dead anchors
- `python3 evals/scripts/build_web3_cases.py --check` → up to date
- `python3 scripts/refresh_queue.py web3-opportunities/data/web3_opportunities.json --today 2026-12-10`
  → `lapsed` is empty

## Notes
Only full or abbreviated month names with a day are parsed ("Nov 18, 2026",
"19 November", ISO dates). A yearless date takes the year that puts it nearest
the entry's `last_verified`. "Month YYYY" with no day is too vague to call lapsed
and is ignored. The cap stays 15: lapsed entries come first and count toward it.
