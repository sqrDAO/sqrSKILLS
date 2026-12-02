# Record Article 33a's 15 crypto AML indicators from the official text
**Deps**: refresh-2026-11-30-followups

## Goal
The radar baseline said Law 23/2026/QH16 added an Article 33a with 15 crypto
suspicious-transaction indicators, but listed none of them and said the Tier-1 text
had not been read. The National Assembly Office's consolidated AML law (Văn bản hợp
nhất 159/2026/VBHN-LQ-VPQH, 28 Sep 2026) carries Article 33a in full and ties it to
khoản 9 Điều 2 of the law. Record the 15 indicators in the law's order from that text,
cite it as the Tier-1 anchor, and retire the "not read" caveats.

## Files
- `vietnam-crypto-radar/references/baseline.md` (edited) — targeted-correction note,
  Law 23 table row, new Article 33a section, In-motion bullet, new anchor
- `vietnam-crypto-radar/SKILL.md` (edited) — PATCH bump 0.6.12 → 0.6.13
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [x] Article 33a's 15 indicators appear in the law's 1–15 order, with no grouping
      presented as the law's own
- [x] The Law 23 row cites khoản 9 Điều 2 and the consolidated text as Tier 1, and
      no longer says the Tier-1 text has not been read
- [x] The consolidated PDF is listed under Verified source anchors with its date
- [x] NOT: bumping `LAST VERIFIED` — this is a targeted correction, not a sweep
- [x] NOT: describing the consolidated text as the gazetted law

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK
- `python3 scripts/check_unanchored.py --since origin/main` → no new unanchored instrument
- `python3 scripts/check_anchors.py --targets baseline` → 0 dead; the new PDF anchor `ok`
