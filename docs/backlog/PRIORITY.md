# Backlog Priority

Ranked queue for open `todo.*` specs in this directory. The order records the
latest agreed priority; it is not the completion source of truth. A spec is
complete only when a user explicitly approves completion and the file is renamed
from `todo.<slug>.md` to `done.<slug>.md`.

## Open queue

1. `confidence-promotion-anchoring` — `check_unanchored.py` judges instrument
   numbers new to the file, so the 2026-09-07 refresh walked past it twice: it
   promoted a caveat to CONFIRMED by hanging it on an instrument the file already
   knew, and added `212-QĐ/TW`, which the matcher cannot see because Politburo
   numbering is `NNN-QĐ/TW` rather than `NNN/QĐ-XX`. Judge what a change
   *promotes*, not only what it introduces. Ranked here as an extension of its
   dependency, not on agreed priority.

2. `rubric-lexical-proximity` — `excused_by` discharges a whole check from a
   phrase anywhere in the answer. The negation half of this was fixed on #46;
   this half was deferred because sentence-scoping the excuse costs web3 v1
   iter1 its 1.0 and makes `v2-22` a stable failure. The unit is a section, and
   it differs per check.

## Recently shipped

- `stale-skill-details` — the Telegram skills read chats from OpenClaw's SQLite database,
  because current versions no longer keep `sessions.json`; stale details in two other
  skills corrected (#112, #114). User approved completion.
- `readme-refresh` — README no longer quotes baseline dates the weekly refresh moves, and
  lists telegram-send's YouAI variables as optional; MIT `LICENSE` added (#91).
- `archive-group-summary-luma` — `telegram-group-summary` and `luma-calendar` moved to
  `archive/`, after YouAI stopped installing them (sqrDAO/YouAI#532, #113). User approved
  completion.
- `public-info-python-flags` — `public-info/SKILL.md` shows its commands as
  `python3 -E -s …`, the same as YouAI's rule (sqrDAO/YouAI#498, #111). User approved
  completion.
- `youai-backend-file` — the scripts that send the YouAI gateway token read its
  destination from a read-only file, not an overridable environment variable
  (sqrDAO/YouAI#501, #110). User approved completion.
- `crypto-radar-circular-165-effective` — Circular 165/2026/TT-BTC marked
  EFFECTIVE from 18 Dec 2026 in the radar baseline (targeted correction, no sweep).
- `telegram-group-summary-token` — the skill and README said `TELEGRAM_BOT_TOKEN` is
  required; the script only needs it for the Bot API fallback (#105, #106). User
  approved completion.
- `web3-lapsed-deadlines-refresh` — #96: Alliance DAO, HUST Hackday and Draper read
  `open` after their deadlines because the weekly refresh re-checks only the oldest
  `last_verified`. Re-checked entries fixed; `scripts/refresh_queue.py` now puts
  entries whose stated dates have passed first in the web3 leg's queue (#104). User
  approved completion.
- `singapore-company-ops` — new prompt-only skill imported from the user-supplied
  archive: Singapore filing readiness, handovers, director balance reconciliation
  and transaction evidence, with ACRA/IRAS checks routed to current guidance (#94).
  User approved completion.
- `env-tables` — the README and AGENTS.md per-skill environment tables disagreed
  with each other and with the scripts: tokens marked required that the scripts
  treat as optional, variables the scripts read left out, and no AGENTS.md row for
  `web3-opportunities` (#99). Docs only (#101). User approved completion.
- `luma-calendar-api-refresh` — `get-self` called `/v1/users/get-self`, which Luma
  deprecated for API keys; moved to `/v1/api-keys/get-self`, made `id` (falling back
  to `api_id`) the event ID, and corrected the Markdown, venue and key-scope docs
  (#97, #100). User approved completion.
- `legal-advisor-2026-payroll-caps` — `vietnam-legal-advisor` quoted the SI/HI cap
  and union-dues cap from before the 1 Jul 2026 base-salary rise, union dues at 1%
  instead of 0.5%, and had no 1 Jan 2027 minimum wages. Re-verified and anchored;
  Decree 399/2026 figures added beside Decree 293's (#95, #103). User approved
  completion.
- `web3-legal-mica-clarity` — `web3-legal-agreements` 0.1.2: MiCA's CASP
  transitional periods ended 1 Jul 2026 (ESMA), and the CLARITY record now
  carries the May 2026 Banking markup and the failed 15 Sep 2026 cloture vote
  (#98, #102). User approved completion.
- `public-info-skill` — new `public-info` skill: a YouAI agent reads and replaces its
  public info on the owner's request, through YouAI's gateway-token endpoints
  (sqrDAO/YouAI#422). Two scripts, so the write always asks for approval (#92).
  Staging verification waits for the YouAI catalog entry (sqrDAO/YouAI#425). User
  approved completion.
- `crypto-radar-full-text-rule` — `vietnam-crypto-radar` carries the full-text rule,
  Resolution 05's load-bearing provisions (Điều 7 khoản 2, Điều 8 khoản 3 điểm a with
  no nationality condition, Điều 11), `CONFLICTING`, and separate Issued/Effective
  columns (#53). User approved completion.
- `superseded-refresh-pr-hazard` — corrections go on `automation/weekly-skill-refresh`
  itself, `AGENTS.md` states why, and the weekly workflow refuses to run while a
  refresh PR is open instead of force-pushing over it. User approved completion.
- `legal-advisor-penal-code-crypto-note` — `vietnam-legal-advisor` 0.2.1 flags the 2026
  Penal Code's reported crypto offence (Dieu 190, from 1 Mar 2027) for documents with
  crypto counterparties, bars citing it until the text is read, and routes to counsel.
  User approved completion.
- `crypto-radar-penal-code-and-cases` — the radar baseline now carries the 2026 Penal
  Code (passed 20 Nov 2026, effective 1 Mar 2027, Tier 1) with its reported crypto
  offence at Điều 190 labelled REPORTED, and a criminal-enforcement and case-law section.
  User approved completion.
- `crypto-radar-aml-article-33a` — the radar baseline now lists Article 33a's 15
  crypto AML suspicious-transaction indicators in the law's order, from the National
  Assembly Office's consolidated AML law (159/2026/VBHN-LQ-VPQH, Tier 1), which ties
  them to khoản 9 Điều 2 of Law 23/2026/QH16. User approved completion.
- `team1-unihack-closed-and-v2-08` — Team1 Vietnam UniHack (2-30 Nov 2026) now
  `closed` with team1vn.xyz as source and an `Ended` row in the ecosystem map;
  eval `v2-08` moved from Sui Foundation to Filecoin, the one `open` grant (#86).
- `refresh-2026-11-30-followups` — the five #84 review findings: `base-batches`
  and `superteam-vietnam` downgrades applied everywhere, `sqrdao-programs` and
  `unihackfest` now `closed`, AML Law 23/2026/QH16 marked in force from 1 Dec 2026,
  and eval `v2-07` names Filecoin as the only open grant (#85).
- `refresh-prompt-staleness` — the refresh prompt no longer calls Nghị quyết
  20/2026/NQ-HĐND single-source (two Tier-2 anchors since 12 Oct 2026; effective
  date still NEEDS_PRIMARY_SOURCE), and the web3 leg is told when to use `unknown`.
  User approved completion and merge in #83.

- `backend-gateway-token-auth` — use the gateway token for Telegram backend
  discovery, reject redirects, and keep keyword sends local-only. User approved
  completion and merge in #81; closes #82.

- `web3-unknown-status` — the status test now matches the roster enum, so a refresh
  can mark an unconfirmed entry `unknown` instead of leaving it `open`;
  `polkadot-hackathons` and `optimism-retro-funding` set to `unknown`. Corrected on
  the 2026-11-16 refresh branch; user approved the fix and merge of #80.

- `vietnam-legal-advisor-danang-tax-exemption` — Da Nang tax-exemption
  confirmation reference (Nghi quyet 24/2026/NQ-HĐND): eligibility, conditions,
  dossiers, channels, council, deadlines and signing authority, labelled
  REPORTED / SINGLE-SOURCE until the signed text is checked. Skill bumped to
  0.2.0. CodeRabbit's Form I-02 finding fixed. User approved completion and
  merge in #61.

- `refresh-isolation-and-recovery` — restored the reviewed baselines after PR 60,
  isolated research from packaging, and fixed five confirmed Opus 5 findings.
  Malformed legs preserve healthy work; PR statuses expose research failures;
  evaluation cases regenerate from audited data; publication rechecks the guard.
  User approved completion and merge in #60; 221 tests pass with four skips.

- `remaining-skills-review` and `remaining-skills-fixes` — audited six skills,
  fixed confirmed runtime defects and Opus review findings, and verified all
  207 tests with openpyxl. User approved completion and merge in #59.

- `web3-ivan-opportunities` — YZi terms/deadline refresh, three verified founder
  programs, Forma caveats, restored alias lookup, and a data-derived India count
  rubric. Reviewed with Opus 5 and completed in #58.

- `skill-evolution` — imported audit and gating workflow with optional toolkit
  guidance, isolated author records, and Opus-reviewed project-rule precedence.
  Approved for completion and merge in #57.

- `vietnam-legal-advisor` — domestic legal drafting and review, portable entity
  placeholders, dated source checks, corrected withholding/economics guidance,
  and preservation of signed originals. Approved for merge in #56.

- `web3-legal-agreements` — approved addition of the supplied agreement-structuring
  skill, six references, two templates, portable metadata and companion-skill
  fallbacks, installation docs, and review corrections. Shipped in #55.

- `refresh-cost-controls` — the weekly refresh ran one Gemini session over all
  three skills, so every turn of every skill paid the whole ~178 KB corpus; one
  run spent 41.9 min to produce a 66-insertion diff. Now one invocation per
  skill loading only its own corpus, with `maxSessionTurns`, a job timeout, and
  the token stats uploaded instead of computed and discarded — and a failed leg
  no longer discards the other two. Shipped in #52. The `baseline.md` growth
  that drove the cost is not addressed by this spec.

- `unanchored-instrument-check` — a new instrument number could appear in
  `baseline.md` citing nothing and no gate noticed: `validate_skills.py` does not
  read prose, and `check_anchors.py` only tests URLs that exist, so a claim citing
  nothing is invisible to it by construction. `check_unanchored.py` closes that,
  judging only what a change introduces and exempting text that labels itself
  unconfirmed. It caught `262/NQ-CP` on the 2026-09-07 refresh, which is also
  where its two remaining blind spots surfaced — see
  `confidence-promotion-anchoring` (#49).

- `vietnam-crypto-radar-danang-blockchain-scheme` — Da Nang's signed blockchain
  scheme to 2030 (Quyết định 2728/QĐ-UBND) named the resolution its controlled
  trials actually sit under, 55/2024/NQ-HĐND, correcting a framing the baseline
  carried on one Tier-2 anchor and which the 2025 approvals predate. It also
  exposed the missing IFC layer — one centre at HCMC and Da Nang — and the split
  routing crypto→fiat to the city sandbox and RWA issuance to the IFC. Review
  caught seven defects in the change itself, including a refresh prompt that
  would have restored the old framing within a week and three tests that asserted
  the presence of prose rather than the claim inside it (#50).

- `weekly-skill-refresh-2026-08-31-verification` — held the weekly refresh to what
  it sourced. #47 deleted four caveats earlier passes had added, flipped two
  `status` values its summary never mentioned, pointed an entry at a dead url, left
  the eval answer key stale, and stated a wrong claim about Article 9 enforcement
  competence plus an unsupported six-month grace period. Corrected on top of the
  refresh so the week's real findings still shipped (#48).

- `web3-opportunities-eval-split` — the gated skill-evolution loop, end to end on
  a second skill. v1 baseline 22/24, one edit applied and gated to 24/24 with the
  gain honestly attributed to a single case; v1 retired on saturation and
  replaced by v2 (web-disabled, multi-turn, repeats). v2 baseline ran at two
  repeats: **23/24 and 24/24, call 1.0, no stable failure**. E2 withheld — the
  call score left nothing to gate it against. Standing tally across the whole
  spec: **eleven harness corrections against one skill edit**, which is the
  result worth remembering (#46).
- `llm-wiki-ordering-and-lookup-invariant` — a sort with ties was really a sort
  by filesystem: `search.py --top 2` returned a disjoint pair of pages depending
  only on `os.listdir` order, so two users with identical wikis got different
  answers. Every sort now ends on a filename tiebreak, pinned by tests that run
  each script under opposite enumeration orders — six of which fail against the
  previous scripts. Also recorded the lookup invariant that `vietnam-visa-check`,
  `web3-opportunities` and `llm-wiki` each found separately, and which the web3
  split paid a 24-agent run to rediscover (#45).
- `visa-country-name-resolution` — indexed `_COUNTRY_NAMES` so a country's own
  name resolves wherever its demonym does: 26 of 81 display names went from
  unresolvable to resolvable, and 17 self-echoing suggestions ("Argentina not
  recognised — did you mean Argentina?") to none. Found by the eval split's
  first run, inside a trace that passed (#38).
- `refresh-direction-and-da-nang-coverage` — only a raised `last_verified` has
  to earn its keep; a lowered one is always kept, since it claims less. The
  weekly prompt now sweeps Da Nang's controlled trials, states the count is a
  floor, and refuses to promote the single-source resolution alone (#36).

- `vietnam-crypto-radar-da-nang-trials` — recorded Da Nang's municipal
  controlled-trial regime: the enabling resolution, the four 22 August 2026
  approvals, the two earlier trials still running, and the applications filed
  but not decided. Supersedes #32 (#35).
- `weekly-skill-refresh-2026-08-24-verification` — corrected the 13 data
  defects merged in #31: `status` values contradicting their own notes,
  deleted deadlines and warnings, and dates bumped onto unchecked claims.
  Added the roster's first regression tests, including cross-field
  invariants that catch the class rather than the instance (#33).
- `refresh-harness-verification` — gave the weekly refresh real pre-merge
  checks, an anchor resolution check, and a `last_verified` audit that rolls
  back dates the refresh did not earn (#29).
- `weekly-skill-refresh-2026-08-17-verification` — corrected the dead anchors,
  misdated Decision 21, restored arrival-rollout claim, and silently deleted
  caveats in the 2026-08-17 automated refresh (#28).
- `weekly-skill-refresh-2026-08-10` — reconciled PR #26 with current `main`,
  retaining its Web3 refresh without regressing the visa corrections in #27.
- `vietnam-visa-policy-verification-corrections` — corrected blanket health and
  arrival-declaration claims, the Timor-Leste signing date, and their source registry.
- `vietnam-visa-nationality-resolution` — resolved demonyms, qualified forms, and
  short aliases in `vietnam-visa-check`; fixed the silent wrong answer for `UK`,
  added the `NOT_REQUIRED` pathway for `VN`, and moved unrecognised input to an
  exit-0 structured error (#20).
- `vietnam-crypto-radar-regulatory-refresh` — refreshed the dated regulatory
  baseline with Decree 284 enforcement rules and the omitted accounting, tax, and
  electronic-invoice instruments (#16).
- `repository-harness` — added the portable skill validator, regression tests,
  required `Skill Harness` CI, YouAI-style spec processing, contributor docs, and
  audited/enforced protection for `main`.
