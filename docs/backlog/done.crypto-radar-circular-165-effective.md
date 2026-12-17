# Mark Circular 165/2026/TT-BTC effective from 18 Dec 2026
**Deps**: —

## Goal
Circular 165/2026/TT-BTC (reporting and disclosure on the pilot crypto-asset market)
takes effect on 18 Dec 2026, the date already anchored on two independent Tier-2
sources. The table row and the In-motion bullet still read only "ENACTED / CONFIRMED".
Cointelegraph (16 Dec 2026) reported the monthly-report duty starting that day, which
raised the question. State the effective status with its date, so the row stays true
on and after 18 Dec without another edit.

## Files
- `vietnam-crypto-radar/references/baseline.md` (edited) — Circular 165 table row status
  and In-motion bullet
- `vietnam-crypto-radar/SKILL.md` (edited) — PATCH bump 0.6.15 → 0.6.16
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [x] The Circular 165 row's status says EFFECTIVE from 18 Dec 2026, and keeps the
      "Tier-1 text not found" caveat
- [x] The In-motion bullet says the same, and names Cointelegraph as Tier 3,
      corroboration only
- [x] NOT: bumping `LAST VERIFIED` — this is a targeted correction, not a sweep
- [x] NOT: treating the Tier-3 report as an anchor, or adding duties it describes

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK
- `python3 scripts/check_unanchored.py --since origin/main` → no new unanchored instrument
