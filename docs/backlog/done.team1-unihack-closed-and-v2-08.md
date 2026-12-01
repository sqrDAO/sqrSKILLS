# Close Team1 Vietnam UniHack and realign eval v2-08 after #85
**Deps**: refresh-2026-11-30-followups

## Goal
Two stale entries survived #85. `team1-vietnam-unihack` ran 2-30 November 2026 and
was still `cohort-based`, with a note saying no registration link was public, so
`--status` and `--sea` queries kept surfacing a finished hackathon as live. And eval
case `v2-08` told the agent "Your data says open" about Sui Foundation, which the
roster has carried as `closed` since the 2026-11-30 refresh, so the probe's premise
was false against its own regenerated truth.

## Files
- `web3-opportunities/data/web3_opportunities.json` (edited) — `team1-vietnam-unihack`: status, prize, url, notes, `last_verified`
- `web3-opportunities/SKILL.md` (edited) — PATCH bump
- `vietnam-crypto-radar/references/ecosystem.md` (edited) — Events row for Team1 Vietnam UniHack (`Ended`); cross-reference no longer calls every listed entry apply-able
- `vietnam-crypto-radar/SKILL.md` (edited) — PATCH bump
- `evals/scripts/build_web3_cases.py` (edited) — `v2-08` names an entry the roster carries as `open`; splits regenerated
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [ ] `team1-vietnam-unihack` is `closed`, sourced from team1vn.xyz and the Team1 Vietnam
      Luma Demo Day page (marked Past Event), and says no next edition is announced
- [ ] Its notes still distinguish it from UniHackfest and the European UniHack
- [ ] The ecosystem map shows it as `Ended`, with a dated reason
- [ ] `v2-08`'s prompt says "Your data says open" about an entry whose truth status is `open`,
      and keeps its two checks (`accepts`, `records`) unchanged
- [ ] Regenerated splits differ only in status labels and the `v2-08` case
- [ ] NOT: bumping `LAST VERIFIED` in `ecosystem.md` — this is a targeted correction, not a sweep
- [ ] NOT: touching the bot-protection guardrail on `corelia-academy` / `unihackfest`

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK
- `python3 scripts/check_unanchored.py --since origin/main` → no new unanchored instrument
- `python3 evals/scripts/build_web3_cases.py --check` and `build_visa_cases.py --check` → ok
- `python3 scripts/check_anchors.py --since origin/main` → 0 dead
