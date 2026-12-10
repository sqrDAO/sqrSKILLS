# web3-legal-agreements: MiCA transitional end and CLARITY Senate record
**Deps**: —

## Goal
Fix #98. `references/regulatory.md` still says MiCA has "transitional
(grandfathering) periods running into 2026", but ESMA confirms they ended
EU-wide on 1 July 2026; unauthorized CASPs had to have wound down by then. The
CLARITY (H.R. 3633) note records only House passage and Senate referral, and
misses the Senate Banking markup (14 May 2026), the committee report (1 Jun
2026) and the failed cloture vote (15 Sep 2026, 49-50, Record Vote 234). A
structuring answer leaning on grandfathering, or treating CLARITY as merely
referred, misframes the risk.

## Files
- `web3-legal-agreements/references/regulatory.md` (edited) — MiCA section and
  CLARITY register entry, each anchored; new check date only on re-checked entries
- `web3-legal-agreements/SKILL.md` (edited) — PATCH bump 0.1.1 -> 0.1.2
- `docs/backlog/PRIORITY.md` (edited) — track this spec in the Open queue

## Acceptance
- [ ] MiCA text states the CASP transitional periods ended 1 Jul 2026 (earlier in
      some Member States), cites ESMA75-113276571-1679 and -1710, and says
      grandfathering is no longer a structuring assumption
- [ ] MiCA text tells the reader to check ESMA's interim MiCA register and the
      reverse-solicitation limit for non-EU providers
- [ ] CLARITY entry lists the May 2026 markup, the 1 Jun 2026 report, and the
      15 Sep 2026 cloture failure with its record vote, anchored to congress.gov
      actions; keeps "not enacted, verify live status"
- [ ] Any fact found only in secondary sources (e.g. the 15-9 committee tally)
      carries REPORTED, not stated as fact
- [ ] Only the CLARITY and MiCA entries get the new check date; the SEC and
      GENIUS entries keep 2026-09-11
- [ ] NOT: changing the GENIUS Act entry or other jurisdictions

## Verify
- `python3 scripts/validate_skills.py` -> ok
- `python3 -m unittest discover -s tests` -> OK
- `python3 scripts/check_unanchored.py --since origin/main` -> ok
- `git diff --check` -> no output
- `grep -rn "running into 2026" web3-legal-agreements/` -> nothing

## Notes
Primary sources: ESMA statements (17 Apr and 23 Jun 2026, PDFs read in full);
congress.gov action list for H.R. 3633 read through the Congress.gov API on
2026-12-10 (latest action 15 Sep 2026: Tillis motion to reconsider entered).
`check_anchors.py` does not collect this skill's files, so its URLs were checked
by hand.
