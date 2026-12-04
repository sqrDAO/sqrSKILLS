# Add the 2026 Penal Code crypto offence and crypto case law to the radar
**Deps**: crypto-radar-aml-article-33a

## Goal
The radar had no criminal-law layer: no Penal Code, no prosecutions, no court
positions on what crypto is. The National Assembly passed a revised Penal Code on
20 Nov 2026 (effective 1 Mar 2027) that reportedly creates a crypto-asset offence at
Điều 190, the step up from Decree 284's 200-million-VND fines. Record it with each claim
at its true confidence, and add a short criminal-enforcement and case-law section.

## Files
- `vietnam-crypto-radar/references/baseline.md` (edited) — update note, state of play,
  Penal Code table row, new criminal-enforcement section, open question, anchors
- `vietnam-crypto-radar/SKILL.md` (edited) — PATCH bump 0.6.13 → 0.6.14
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [x] Passage (20 Nov 2026), size and 1 Mar 2027 effect carry a Tier-1 anchor
- [x] Điều 190's content, penalties and the number 36/2026/QH16 are labelled
      REPORTED / SINGLE-SOURCE, and the number is never cited without "Bộ luật"
- [x] Every case is labelled REPORTED; the absence of an official án lệ is NOT FOUND,
      not asserted as fact
- [x] Mr Pips is marked as not a crypto case
- [x] NOT: bumping `LAST VERIFIED` — targeted update, not a sweep
- [x] NOT: stating Điều 190 reaches investors on unlicensed platforms

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK (bar the sandbox-DNS test)
- `python3 scripts/check_unanchored.py --since origin/main` → no new unanchored instrument

## Notes
The signed text was not found: vanban.chinhphu.vn renders listings with JavaScript and
quochoi.vn sits behind a bot challenge that was not bypassed. Re-check after the
President's promulgation order is published.
