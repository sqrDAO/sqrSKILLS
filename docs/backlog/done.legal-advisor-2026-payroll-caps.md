# Bring vietnam-legal-advisor's payroll figures up to 1 Jul 2026 and 1 Jan 2027
**Deps**: —

## Goal
Issue #95. The base salary (muc luong co so) rose from VND 2,340,000 to 2,530,000 on
1 Jul 2026 (Decree 161/2026/ND-CP), so the SI/HI contribution cap is VND 50,600,000,
not 46,800,000. The employee union-dues line is wrong twice: Decision 61/QD-TLD cut
the rate from 1% to 0.5% from 1 Jul 2025, and the cap is 10% of the base salary
(VND 253,000 now), not VND 180,000. Decree 399/2026/ND-CP replaces Decree
293/2025/ND-CP with new regional minimum wages from 1 Jan 2027. The staleness
checklist could not catch any of it. Re-verify each figure against a primary or
official source before writing it, and anchor every new instrument with a URL.

## Files
- `vietnam-legal-advisor/references/legal-updates-2025-2026.md` (edited) — section 3
  figures, anchors, and a staleness-checklist line
- `vietnam-legal-advisor/references/labor-hr.md` (edited) — sections 4 and 6
- `vietnam-legal-advisor/SKILL.md` (edited) — PATCH 0.2.1 → 0.2.2
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [ ] SI/HI cap reads VND 50,600,000 from 1 Jul 2026, stated as 20x the reference
      level (the base salary while it exists) in force at the time of contribution
- [ ] Union dues read 0.5% of the SI salary, capped at 10% of the base salary
      (VND 253,000 from 1 Jul 2026), citing Decision 61/QD-TLD
- [ ] Decree 399/2026/ND-CP monthly and hourly figures for Regions I-IV appear with
      the 1 Jan 2027 date beside the Decree 293 figures, which stay until then
- [ ] Decrees 161/2026 and 399/2026 and Decision 61/QD-TLD each carry a cited URL
- [ ] Staleness checklist flags a cap built on a base salary other than the one in force
- [ ] No file in `vietnam-legal-advisor/` states 180,000, or 46,800,000 other than
      as the cap for months before July 2026
- [ ] NOT: dropping the Decree 293 figures before 1 Jan 2027
- [ ] NOT: a figure confirmed only by press or blogs presented without an UNVERIFIED label
- [ ] NOT: em-dashes in the added skill text (the skill's output convention)

## Verify
- `grep -rnE "46,800,000|180,000" vietnam-legal-advisor/` → only the two
  "before July 2026" mentions
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK
- `python3 scripts/check_unanchored.py --since origin/main` → ok
- `git diff --check` → no output
- the added URLs through `check_anchors.py`'s `classify` → none `dead`

## Notes
`check_unanchored.py` and `check_anchors.py` scan only the crypto-radar, visa and
web3 datasets, so the anchors here are checked by calling `classify` directly.
