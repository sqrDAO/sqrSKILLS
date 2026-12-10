# Add the Singapore company operations skill
**Deps**: —

## Goal
Import the user-supplied `singapore-company-ops.skill` archive as an installable,
portable repository skill for running a Singapore private limited company's
filings, handovers, reconciliations and transaction evidence.

## Files
- `singapore-company-ops/SKILL.md` (new) — prompt, version, advisory tools, runtime note.
- `singapore-company-ops/references/filing-checklists.md` (new) — annual close, officer and provider changes, GST.
- `singapore-company-ops/references/ops-reference.md` (new) — director balances, transaction matching, KYC.
- `README.md` (edited) — summary, direct installation, inventory, requirements.
- `AGENTS.md` (edited) — environment requirements for the new skill.
- `docs/backlog/PRIORITY.md` (edited) — record the addition.

## Acceptance
- [ ] All three archive files are imported; changes from the archive are listed below.
- [ ] Skill has SemVer and advisory tools, and resolves references from its installed directory.
- [ ] README documents installation and web access for current ACRA/IRAS checks; no API keys.
- [ ] Repository checks pass and both linked references exist.
- [ ] NOT: helper scripts, bundled statutory deadlines or client data.

## Verify
- `python3 scripts/validate_skills.py` → no errors, includes the new skill.
- `python3 -m unittest discover -s tests -v` → all tests pass.
- `python3 scripts/check_unanchored.py --since origin/main` → no new unanchored instruments.
- `git diff --check` → no whitespace errors.

## Notes
- Source: user-supplied `singapore-company-ops.skill` archive (2026-12-10).
- Changes from the archive: added `version: 0.1.0`, `allowed-tools` and a
  "Runtime and resources" section; "instalment" → "installment" and "acknowledgement" → "acknowledgment" (American English). Review on #94 added ECI and XBRL milestones, a director-owes-company escalation, trigger phrases, and clarified refund FX and invoice/receipt wording.
- The skill states no deadlines or thresholds itself; it routes every current
  obligation to ACRA/IRAS guidance with the date checked recorded.
