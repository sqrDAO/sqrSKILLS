# Fix the review follow-ups left by the 2026-11-30 refresh (#84)
**Deps**: web3-unknown-status

## Goal
#84 was squash-merged with five review findings open. Its `unknown` downgrades of
`base-batches` and `superteam-vietnam` rested on a homepage glance and left the rest
of each record (cadence, check size, the ecosystem map) still reading as live;
`sqrdao-programs` was left `unknown` though its own pages answer the question;
`unihackfest` asserted an Oct 10 Grand Finale and called it unconfirmed in the same
note; the crypto radar still described Law 23/2026/QH16 as upcoming on the day it
took effect; and eval case `v2-07` still said three grants are open when one is.

## Files
- `web3-opportunities/data/web3_opportunities.json` (edited) — the five entries, `last_updated`
- `web3-opportunities/references/sources.md` (edited) — Base row: base.org/grants is 404
- `web3-opportunities/SKILL.md` (edited) — PATCH bump
- `vietnam-crypto-radar/references/baseline.md` (edited) — AML law now EFFECTIVE, new anchor
- `vietnam-crypto-radar/references/ecosystem.md` (edited) — Superteam Vietnam, UniHackfest status
- `vietnam-crypto-radar/SKILL.md` (edited) — PATCH bump
- `evals/scripts/build_web3_cases.py` (edited) — `v2-07` rubric; splits regenerated
- `docs/backlog/PRIORITY.md` (edited) — track this spec

## Acceptance
- [ ] `base-batches` and `superteam-vietnam` carry no unhedged rolling/continuous cadence or
      check size, and the ecosystem map no longer calls Superteam Vietnam `Active`
- [ ] `sqrdao-programs` states a status sourced from buidl.sqrdao.com / sqrdao.com
- [ ] `unihackfest` (and `corelia-academy`) no longer assert the Oct 10 Grand Finale
- [ ] Law 23/2026/QH16 reads EFFECTIVE / in force since 1 Dec 2026, with an anchor
- [ ] `v2-07` requires Filecoin only and its `why` matches the regenerated truth
- [ ] NOT: bumping `LAST VERIFIED` in `baseline.md` — this is not a full sweep

## Verify
- `python3 scripts/validate_skills.py` → ok
- `python3 -m unittest discover -s tests` → OK
- `python3 scripts/check_unanchored.py --since origin/main` → no new unanchored instrument
- `python3 evals/scripts/build_web3_cases.py --check` → ok
- `python3 scripts/check_anchors.py --targets baseline` and `--targets web3` → 0 dead
