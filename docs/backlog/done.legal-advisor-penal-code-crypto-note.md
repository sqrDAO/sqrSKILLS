# Point vietnam-legal-advisor at the 2026 Penal Code crypto offence
**Deps**: crypto-radar-penal-code-and-cases

## Goal
From 1 Mar 2027 the revised Penal Code reportedly makes unlicensed crypto services,
unlawful issuance, insider trading and manipulation a crime (Dieu 190). The legal
advisor drafts domestic documents with crypto counterparties but had no criminal-law
note, so a review would still treat a counterparty's missing licence as a fine.
Add a short, confidence-labelled note and route the issue to counsel.

## Files
- `vietnam-legal-advisor/references/legal-updates-2025-2026.md` (edited) — section 7
- `vietnam-legal-advisor/SKILL.md` (edited) — scope pointer, index line, PATCH 0.2.0 → 0.2.1
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [x] Passage and 1 Mar 2027 effect are stated as Tier 1; Dieu 190's content,
      penalties and number are labelled REPORTED
- [x] The note forbids citing Dieu 190 in a "Can cu" chain until the text is read
- [x] The note routes crypto-counterparty licence questions to a licensed lawyer
- [x] NOT: claiming Dieu 190 reaches investors trading on unlicensed platforms
- [x] NOT: em-dashes in the added text (the skill's output convention)

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK (bar the sandbox-DNS test)
