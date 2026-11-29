# Bring two stale refresh-prompt instructions in line with the data

**Deps**: web3-unknown-status

## Goal
The weekly refresh prompt briefs its agents with two facts that are no longer true.

1. The crypto leg is told Nghị quyết 20/2026/NQ-HĐND "rests on ONE Tier-2 anchor and is
   labelled REPORTED / SINGLE-SOURCE". Since 12 Oct 2026 the baseline confirms its
   existence on two independent Tier-2 anchors (VnEconomy, LuatVietnam); only its
   effective date and relation to 55/2024 are NEEDS_PRIMARY_SOURCE. The 23 Nov 2026
   run flagged the mismatch and changed nothing, but each run starts from a wrong fact.
2. The web3 leg is never told `unknown` is a status. The 16 Nov 2026 refresh learned it
   was off-limits from a test (since fixed in #80) and left two unconfirmed entries
   `open` with a fresh `last_verified`. Tell it when to use `unknown`, and keep the
   existing rule that an unloadable source means "not checked, leave it".

## Files
- `.github/workflows/weekly-skill-refresh.yml` (edited) — both prompt passages
- `docs/backlog/PRIORITY.md` (edited) — queue entry

## Acceptance
- [ ] The crypto prompt no longer calls 20/2026 single-source, and still forbids
      promoting its effective date or 55/2024 relation without a source read this run
- [ ] The crypto prompt keeps "Do NOT restore Nghị quyết 20/2026/NQ-HĐND" and the
      issuing-council warning
- [ ] The web3 prompt names `unknown`, says when to use it, and separates a source
      that loaded but did not confirm from one that could not be loaded
- [ ] NOT: change any data file, script, test or SKILL.md

## Verify
- `python3 -m unittest discover -s tests -v` → only the known sandbox DNS error
- `python3 scripts/validate_skills.py` → no errors
- `grep -n "ONE Tier-2" .github/workflows/weekly-skill-refresh.yml` → no match
- `grep -n "unknown" .github/workflows/weekly-skill-refresh.yml` → the new web3 bullet
