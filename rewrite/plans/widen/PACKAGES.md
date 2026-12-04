# The widening: the 91 packages

One row per package of the registry (74 in `rewrite/spec/registry.toml`, six in each of
`registry.d/d31.toml` and `d33.toml`, five in `registry.d/d36.toml`, added here on 2026-11-25): what exists today, what is left, what it depends on, and the
units of `ORDER.md` section 4 that build it. Moved out of `ORDER.md` on 2026-11-25 to keep that file
under its size; the two are kept in step. Counts of findings are those of
`rewrite/findings/by-package/` at 13:54 on 2026-11-25.

Today: W built whole; S built to slice depth; S* the same once the slice unit named has reported; a
dash, nothing built. A package built in parts names each part's unit, the last finishes it, and
`ORDER.md` section 4 says exactly which part each unit builds. The paths are abbreviated as in
`ORDER.md`.

| ID | Today, and what is left | Depends on | Unit (wave) |
|---|---|---|---|
| B0, B1, B2 | W; 12 findings | none; B0; B1 | lint (2) |
| B3, B4b | W; nothing | B2; B4a, H1 | none |
| B4a, B5 | W; 13 findings | B0, C1, B6; B4a | prelude (3) |
| B6 | S; ten lint checks, the second halves | B1 | lint (2), lint-first, lint-close (6) |
| B7 | - | B2, B5, B6 | ci (1) |
| R0 | - | none | install-check (1, run from the main checkout) |
| B8 | Rounds 1 to 6 run; the open items; items 7, 21, 22 with E3 | B2 | probes-7 (1, a probe round) |
| C1 | S, 30 of 51 schemas; the other 21, each with its unit, are listed in `SHARED-FILES.md`; 4 findings | B3 | schemas (2), and the units named there |
| C2 | W; 4 findings | B3, C1 | catalogue, walls-read (1), spike-bounds (2), spike-walled (3) |
| S1 | S; the catalogue commands, `--fresh`, detection, `config set`, the hub | B3, C2 | catalogue, init-detect (1), config-set, artifacts-rule (2), hub-state (4) |
| S2a | S; locks, digest, child run; change requests; notes; hub names | S1 | records-locks, cycles (1), status (2), hub-state (4) |
| S2b | S; hotfix scope, state push; the driver flag | S2a | records-locks (1), status (2) |
| S2c | - | S3 | status (2) |
| S3 | S; cycles, eleven surveys and checkpoints, the other routes, the hub; 26 findings | S2a, S2b, C1, G2, G3 | cycles (1), survey-plan, survey-story (2), survey-build, survey-upkeep (3), hub-state (4) |
| S4 | S; the plan fixture, the open-spike request | S2a | cycles (1), survey-plan, survey-story (2) |
| S5 | - | S1, S2a | importer (2), wf-feature (4) |
| S6 | - | S2a, S2b | registers-spikes, registers-ideas (1), spike-walled (3) |
| G1 | S; the `env start` loop, readiness, log cap; the hub | B3 | jobs-rest (2), hub-gates (5) |
| G2 | S; baseline comparison, flaky rerun, red at a commit; the hub | S2a, G1 | baseline (2), hub-gates (5) |
| G3 | S; `review show`, `prepare`, four perimeters, holdout, walled findings | S2a, B5 | verdicts-rest (2) |
| G4a | S* (`delivery`); `pr` mode, the `gh` double, rebase | G2, G3, S3 | delivery-pr (2) |
| G4b, G6b | - | G4a; G6a | delivery-governed, gate-release (3) |
| G5, G6a | - | S3, G1; G2, G5 | gate-plan; gate-wave, wave-checks (2) |
| G7 | - | G4b, G6b | baseline (2), gate-sweep (3), release (4), hub-run, hub-deliver (5) |
| H1 | S; fingerprint, lifecycle records, 15 findings | B3 | session-rules (1), hook-core (2) |
| H2 | - | H1 | rules-secrets (2), rules-bash (3) |
| H3, H6 | - | H1, C2 | walls-read, walls-write; gate-guard, auto-allow (1) |
| H4, H8 | - | H1, S1, S2a; H1, S6 | artifacts-rule, spike-bounds (2); for H8 also spike-walled (3) |
| H5 | S; 17 findings, hotfix branches, grants | H1, S2a | rules-order (2) |
| H7 | S; the `decisions` rule, walled findings | H1, S2a, S4 | rules-order (2) |
| H9 | - | H1, S2c | session-rules (1), status (2) |
| A1 | S* (`agents`); the frame's findings | B6, B8, B4a | agents-support (2) |
| A2a, A3 | - | A1, S1; A1 | agents-product, agents-analysis (2) |
| A2b | S* (`agents`); all but `arbitrate` | A1, S1 | agents-architect (2) |
| A4, A5 | S* (`agents`); the methods the story does not use | A1 | agents-builders, agents-support (2) |
| A6a | S* (`agents`); code-reviewer, the adversary's other methods | A1, C1 | agents-reviewers (2) |
| A6b | - | A1, C1 | agents-reviewers (2) |
| W1, W10 | - | B5, S3, A3, S6, H8; A2a, A2b, A6a | wf-spike-discover (3) |
| W2 | S* (`story-workflow`); `pr` states, re-freeze after a repair, spikes | B5, S3, A4, A5, A6a, A2b, G2, G3, G4a | story-rest (3) |
| W3, W6, W11 | - | W2, G4b, G6a, A6b, A2b; W2, W4, G5; W2, G7, S6, A3, A6b | wf-wave, wf-feature, wf-maintain (4) |
| W4, W5 | - | B5, A2a, A2b, A6a, A6b, G5 | wf-spec, wf-plan (3) |
| W7 | - | W2, G6b, G7, A3, A2b, A6b | wf-verify (4), wf-release (5) |
| W9 | - | A2a, A2b, A3, A6a, G7 | wf-ingest (3) |
| W12 | - | W2, G7, A2a, A2b, A6b | hub-run (5) |
| K1, K2 | - | S2c, S4, S5, H6, H7, T1; A2a, A2b, A5, A6a, S6, G3, T5 | skills-control, skills-authoring (3) |
| K3a | - | B3 | preview (1) |
| K3b | - | A3, T3, T5 | skills-tools (3) |
| T1 | - | B3, H9 | doctor (2) |
| T3, T5 | - | H1; B3 | observe, export (1) |
| E1 | S* (`first-run`); probe runner, smoke probes, overlays | H1 to H9, S3, W1, A4, A6b, G2 | e2e-smoke (4) |
| E2 | S* (`first-run`); kills, the long gate, the `pr` run, budgets | W2, G4a, E1 | e2e-story (4) |
| E3, E4 | - | W1 to W7, K1, K2; W9, W12, S5 (see below) | proof-drivers (6); proof-green, proof-brown (7) |
| D2 | - | The A, K, W, H, T packages, M5 (see below) | docs-user-1, docs-user-2, docs-user-3 (7) |
| D3 | - | B7, R1 | docs-contrib (6) |
| R1, CO1 | - | B7, E2; S1, S5 | release-tools (5) |
| CO2 | - | E3, E4, M5 | cutover (end) |
| F1 | - | S1, C1, C2, S2c, S3, H4 | flags-core (2), flags-plan (3) |
| F5, F2 | - | F1, G5; F1, G1, G2, G3, H2 | flags-plan, flags-story (3) |
| F6 | - | F1, F2, F5, G6a, G6b, G7 | flags-jobs (4) |
| F3 | - | F1, F2, F5, F6, S4, S6, G4a, G4b, G7 | flags-lifecycle, flags-approve (5) |
| F4 | - | F1 to F6, the A packages, B5, B6, K2, W2, W5, W6, W11, E1, E2 | flags-duties-a, flags-duties-b, flags-duties (6) |
| M6 | - | S1, S2a, S2c, H1, C1 | team-core (2), team-sync (3) |
| M1 | - | M6, S2a, S2b, S3, G1 | team-sync (3) |
| M2 | - | M1, S3, S4, G5, G4b, C1, C2, H6, B4a | team-claims (4) |
| M3 | - | M1, M2, S4, S6, G2, G3, H7, K1 | team-records, team-handoff, team-mint (5) |
| M4 | - | M2, M3, G2 to G7, A6a, B5, W2, W3, W7 | team-delivery-a, team-delivery, hand-commits-1, hand-commits (6) |
| M5 | - | M1 to M4, M6, B5, K1, E1, E2 | team-harness (3), proof-team-1, proof-team-2, proof-team-3 (7) |
| P1 | - | B3, B4a, B4b | origin-manifest (2) |
| P4 | - | P1, H1, H6, H9, B3, C1, S2b | origin-verdict (3) |
| P2 | - | P4, S1, S2a, S3, H6, H7 | origin-refusals (4) |
| P5 | - | P2, P4, S2c, H9, B5 | origin-report (4, after origin-refusals) |
| P3 | - | P1, P4, P2, P5, W1, W2, E1, E2 | origin-proof (5) |

`close-out` (wave 6) has no package of its own: it takes what is left for packages whose last unit
has landed. The packages decision D36 adds are placed here when
`rewrite/spec/registry.d/d36.toml` exists, with a unit in the first wave whose plans are not yet
written.

The flag packages are finished in the order F1, F5, F2, F6, F3, F4 and the team packages in the
order M6, M1, M2, M3, M4, M5, as the build plan gives them. M5's harness alone is built ahead of
that order, in wave 3, so that the tests of M2 to M4 run on two real clones.

## Where this departs from the briefs

The orchestrating session writes these back into the registry, so that a brief does not mislead a
cold reader (`ORDER.md` section 9.1):

- **E4 does not wait for E3.** The build plan's cell gives E3, W9, W12, S5 (the brief is now
  generated with the departure, from `rewrite/tools/gen_packages.py`). The two proofs run
  at the same time: `proof-drivers` builds E4's fixtures and drivers with E3's driver, and E4 uses
  nothing E3's run produces. A defect E3 finds is fixed in the owning package, after which the part
  of E4 that touches the changed files is run again.
- **D2 has dependencies.** The build plan's cell reads "A, K, W, H, T packages", which names no
  package id (the brief is now generated with every such package and M5). D2 is written when those are built, and its team page after M5 has passed.
- **H7 waits for S3.** The build plan's cell gives H1, S2a, S4 (the brief is now generated with
  the departure). The rule `step-results` grounds a finding's location in the reviewed tree, which
  it gets from `unit_tree` of the worktree library that S3 delivers (finding `P3BLD-24`; added on
  2026-12-04, after the code had long followed it).
- **S5's fixtures are synthetic.** The build plan's Delivers cell says the importer's fixtures are
  taken from the eight real layouts themselves (the brief is now generated with the departure:
  `DELIVERS_DEPARTURES` of `rewrite/tools/gen_packages.py`). What is built is D40's: synthetic
  fixtures in the shapes of the eight real layouts, directory and key names only, nothing real
  committed (finding `co-spec-packaging-r2-C1-2`; added on 2026-12-04).
- **A package built in parts** is started before all its dependencies are built wherever a part
  needs only some of them. Each such part is named in `ORDER.md` section 4; the needs a part has of
  a unit built at the same time are in `ORDER.md` section 6.
