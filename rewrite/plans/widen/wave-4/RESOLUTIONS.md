# Resolutions: wave 4, the planning close

Written on 2026-11-30 by the close's integrator. Read: the four group returns
(`rewrite/findings/results/plan-wave4-{state,gates,workflows,e2e}.json`, `result.integrated`),
the four group records, `REVIEW-cross-groups.md`, the twelve plans, and the 23 notes of
`../launch/plan-wave4-close.json`, each taken as decided. Written or corrected here: the twelve
plans, the new plan `hub-gates.md`, `ORDER.md`, `paths.txt`, a paragraph at the head of each of
`RESOLUTIONS-{state,gates,workflows,e2e}.md` with the edits it names, this file, and
`../ORDER.md`. Nothing under `next/`, `rewrite/spec/`, `rewrite/history/` or `rewrite/tools/`
was touched; the ledger and the generated files are the orchestrating session's. Every plan is
under 28,000 bytes and keeps its eight sections; text that no longer fit a plan was moved,
unchanged, into `ORDER.md` 8 and 9.9, which the plans cite.

"Fixed" means the plans and the wave's record now say it. Where the orchestrating session must
still act, the line says "carried:" and section 3 lists the act.

## 1. The cross review, one line a finding

| Id | Outcome | What was done |
|---|---|---|
| WC4-1 | fixed | `hub-gates` is cut from `hub-state` as a unit of its own. By the After rule of `../ORDER.md` 6 it is no unit of wave 4: `hub-run` needs it, so it stands on chain 3, and four of its After units are of this wave; it is the first unit of wave 5 (`ORDER.md` 9.1). `../ORDER.md`: its row in section 4; `hub-run`'s After row gains it; chain 3 reads "`hub-state`, `hub-gates` then `hub-run`" with both exceptions stated, as chain 6 states its pair; rows for waves 4 and 5 in section 6. The plan was split: `hub-state.md` keeps all but the gates, `hub-gates.md` is stage 2, with no new design. `hub-state` is replaced by `hub-gates` as the second unit in `BL`, `G/env.py`, `GW`, `GR`, `GS` and the three test files, in `flags-jobs` (2, N1), `release` (2), `RS` P1 and P9 and `RG4`'s head paragraph. The five tests are `X/test_{gate_release,gate_sweep,flags_plan,wf_ingest,flags_jobs}__hub_gates.py`, direct and never skipped. `wf-verify` 4 says the joined answer is `hub-gates`', a later wave's; v9's stubs hold M11 meanwhile |
| WC4-2 | fixed | By the review's first way, so that either landing order passes (`ORDER.md` 9.2). `wf-maintain`'s `frame_row` reads `getattr(ctx, "site", None)`: with a site whose `name` is not empty it takes the site's view and `unit_tree(root, "maintain", "", repo=site.name)`; else the root. `hub-state` states the promise in the same words (its 3.6) and defines `unit_tree` with `repo`. `mr::hub` holds that reading on a hand-made `ctx`; `X/test_hub_state__wf_maintain.py`, `wf-maintain`'s, runs `survey maintain --repo api` at a hub and expects the member's tree and sweeps. The row "`MR` at a hub: `hub-run`" is gone from `wf-maintain` 1.3 |
| WC4-3 | fixed; carried: `survey-build`'s correction | One promise, `ORDER.md` 9.3, asked of `survey-build` beside P10: what a `merge` decision that names no story is to each merge reader. No reader takes its unit for a story id; the frame that opened it reads `needs_human` while it is open and lists it once; the route counts it as an open decision, the row "only open decisions remain" tried before "`release@<c>` approved" (REL-7). `rl::merge_back` and `mb::no_story` run over that list through the real survey, checkpoint and route; a clause the base does not meet is reported and held by a strict `xfail`. Recorded in `ORDER.md` 6.4 as a promise of `survey-build` to both units |
| WC4-4 | fixed | `ORDER.md` 9.4 gives the lines one home and an order. `release` is cut After `gate-sweep` (`../ORDER.md` 4) and `RD.land` enters `gatelib`'s context manager; if the manager as built cannot serve a landing, the builder keeps `deliver._under_lock`'s lines for that one merge and names them for `fix-gate-release`. That round comes before `hub-gates`, which adds one keyword, `repo`, to the home (a hunk of `G/gatelib.py`, additions only) and names `GR._review_patch` among the callers it changes. H1's `_review_patch` returns `""` for a `WorktreeError` too |
| WC4-5 | needs-a-person | `gate-sweep`'s plan sets the tree only when a row outside `NO_TREE` is due, so WM-4 cannot be closed on it. It is widened to the stale case (a tree no job reset is read as current, in `maintain` and after a served release answer in `verify`) and listed in section 7 with three candidates. Until one lands: `wf-maintain` (1.3, section 2, 6) and `wf-verify` (1.3, D5, section 2 (d)) name the limit and write it into `SP/workflows/maintain.md` and `verify.md`. Not taken: "`scenario-freshness` reports the head it measured". No step of a script measures a head: the evaluator's method returns `head` empty, and the scripts read no state (`ORDER.md` 9.5) |
| WC4-6 | fixed | Rule 4 in `ORDER.md` 1.2 and `RS` P5: once `origin-refusals` is on a unit's base, a test that sends a step identity through the hook runner adds `OS.SHIPPED_ROW` to its entries and `**OS.session(...)` to its payload; a test written before that is brought to those forms when its unit is replayed above `origin-refusals`. Named in `wf-verify` 7 (s5), `wf-feature` 4 (N1) and 3.6 (`IT`), and in `origin-refusals` 3.5 |
| WC4-7 | fixed | Each script's unit writes `X/test_hub_state__wf_<name>.py` (`ORDER.md` 6.1 row 6, 9.7): it skips until `U/hub_project.py` is on the tree, runs the real survey with `--repo` in a single project and at a hub, and gives each refused answer to the script through its scenario module: `ok` false with the M-text, the run `blocked`. `wf-wave`, `wf-verify` and `wf-feature` gain the optional `<file>` of `dump`; `wf-maintain`'s test is WC4-2's. `hub-state` states the refusal's form (exit 2; `ok` false; the M-text in `error`) |
| WC4-8 | fixed; carried: the triage of wave 5 | `hub-state` records `P3REQ-05` as `left-for-builder` with the parts it builds (3, 6, the survey halves of 1, 4, 5, 7, 8 for `routes.toml`) and names the remainder for `hub-gates`, which claims it in `hub-gates.md` 6 and is in the close's `next_triage`. `D33-26` (`survey-upkeep`; `team-claims` builds its part) is in the list of `ORDER.md` 1 |
| WC4-9 | fixed | `RS` P9, `RG4` Q1, `flags-jobs` N1 and `hub-gates.md` 4 say in the same words: the row tests `getattr(scope, "repo", "")` before it loads the root's file, and `scope.root` stays the hub's root in a member's run. `r::hub` gains the case of a scope with `repo` set and no file at its root |
| WC4-10 | fixed; carried: `survey-build`'s correction | The half of P10 about where `admit_units` runs is a promise of `survey-build` to `team-claims` too (`ORDER.md` 6.4), in `team-claims` 4 in the same words; `sv:wave` runs through the real `survey wave` before the unit is sealed, and a base that admits in the frame's own `begin` is reported |
| WC4-11 | fixed | With stage 2 cut out, `hub-state` edits no file of `release` or `flags-jobs` (checked against the three plans' file lists): it waits for neither, and the wait on `G/baseline.py` and `G/env.py::_launch_locked` falls on `hub-gates` alone. Written into `ORDER.md` 6.3 and `../ORDER.md` 6. This reads the orchestrating session's note ("`hub-state` and `hub-gates` come after both") by the reason it gives, which names files only `hub-gates` now changes; if the note is meant of `hub-state` too, one After row restores it and no plan changes |

## 2. Findings the group integrators left open, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG4-state-11 | fixed | The fence is opened to `origin-refusals` in three grants, as the orchestrating session ruled: rows of `paths.txt` with the class of forms last, and `ORDER.md` 1.2. Q1 as planned. Q2 as a class by form (F1, F3, F4 only; the builder returns the files, each sanctioned at the report). Q3 on its condition: the plan gained `lk::store_calls`, which reads the plugin's source and holds that every product call of `store_step` passes `origin=`. P5's rules, with rule 4, are `ORDER.md` 1.2 |
| WG4-gates-1 | fixed | `hub-gates.md` 4 states the hub unit's half in `flags-jobs`' words (`ORDER.md` 6.1, row 5): `treejob.Scope.repo`, set on each member's run; no `flags` row per member; the direct test `X/test_flags_jobs__hub_gates.py`. The taker of FJ-7 is `hub-run` (5), by the wave table: G7's hub part, After `hub-gates`; `flags-lifecycle` reads `TC`'s readers and is not the taker (`ORDER.md` 9.8) |
| WG4-gates-2 | needs-a-person | Question 1 of section 5; built at its default |
| WG4-gates-3 | fixed; carried: the launch notes of `flags-story` and `flags-plan` | The five names are recorded in `ORDER.md` 6.4 as promises of those two units to `flags-jobs`, in `RG4` Q3's words. No file of `../wave-3/` was edited |
| WG4-gates-4 | fixed | The After rows are `ORDER.md` 6.3 (`hub-gates` After `release` for `BL` and After `flags-jobs` for `G/env.py`, the three test files and the test of row 5); the statements with their holding tests are `ORDER.md` 1.1; `hub-gates.md` 2 names `flags-jobs` as first and leaves `load`'s new statement. `release` and `flags-jobs` can be built at the same time |
| WG4-gates-5 | fixed | `paths.txt`: each unit's hunk in the three test files both edit is named by function, `flags-jobs` first, `hub-gates` second |
| WG4-gates-9 | fixed | The limit stands as planned: a `pr`-mode release under the default `release.github_release` is refused with M-HOST. REL-5 (`host.release` in `D/host.py`) goes to `team-delivery` (6) and rests on a probe of the next round (`ORDER.md` 9.8; section 6) |
| WG4-gates-12 | fixed; carried: the landing | `ORDER.md` 8, "On landing": whichever of `release`, `flags-jobs` and `origin-refusals` lands later runs its measured set again on the stack. No plan text is needed |
| WG4-gates-16 | fixed; carried: two cells of `../ORDER.md` 4 | `paths.txt` gives `release` its four modules, two test supports and four test files, with its hunks in `BL`, the corpus and two spec files. The cells "Owns" of `release` and `team-delivery` in `../ORDER.md` 4 are not a move or a wait, so they were left: section 3, item 6 |
| WG4-workflows-18 | fixed | `paths.txt`: H1 is a hunk of `wf-verify` in `G/gate_release.py`, additions only; `FR/row_maintain.py` with its test support and tests is `wf-maintain`'s own. `wf-feature` is After `survey-build` in `../ORDER.md` 4. The bytes are in `ORDER.md` 4 |
| WG4-workflows-8 | fixed | (a) `hub-state` 6 and `hub-gates.md` 6 record part 7 of `P3REQ-05` as the gate's alone: `verify.js` ends `blocked` with M11 on a joined answer until `GH.joined` gives what WV-7 lists (`hub-run`). (b) Settled by WC4-2. (c) `hub-state` 3.6 states `RX` P8 in the words the four scripts hold; `team-claims` 3.3 states P7, with the shape of `elsewhere` |
| WG4-e2e-2 | needs-a-person | Question 6 of section 5; the flag `--strict-mcp-config` stays until the answer |
| WG4-e2e-11 | needs-a-person | Question 7 of section 5. No plan, builder, test or session holds the secret's value, and no step prints it: both plans say so |
| WG4-e2e-12 | fixed | The conformance job of `e2e.yml` is built by `origin-proof` (5), as a job below the file's marker line: recorded in `../ORDER.md` 4 and in `e2e-story` 1.3 |

**Group resolutions the close changed,** because a ruling came after the group closed.
WG4-workflows-6: by its first way now (WW-1 and WV-1 are built first: `ORDER.md` 9.6); `RX` P5 (a)
is reworded, and `gl::holdout_cap`, v13 and the dumps are tests of the rule. WG4-workflows-21 (2):
`MR` at a hub is built (WC4-2), no longer left to `hub-run`. WG4-workflows-17: WW-1 and WV-1 are
ORCH-39 and ORCH-38 in the ledger, WW-4 is ORCH-40. WG4-state-10 and -19: the hub unit of P9 and
P11 is `hub-gates`. WG4-e2e-1 and RE 2, item 1: written into `../ORDER.md` 4, 6 and 8.

## 3. For the orchestrating session

1. **`survey-build`'s correction** carries: ORCH-40 (was WW-4); P10's two questions, for
   `wf-maintain` and `team-claims`; `ORDER.md` 9.3, the reading of a `merge` decision that names
   no story (with REL-7); `config.frame.first_release` as a boolean, met as built.
2. **The launch notes of `flags-story` and `flags-plan`** carry the five names of `ORDER.md` 6.4
   before either is cut; **`team-sync`'s** carry N1 and N2 of `team-claims`.
3. **The rounds to cut** (`ORDER.md` 8): `fix-measured-verdicts` before `wf-wave` and `wf-verify`;
   `fix-gate-release` after `gate-release` and `gate-sweep` have landed and before `hub-gates`;
   WW-2 once `wf-wave` and `story-rest` are closed; WW-3 once `wf-wave` and `wf-verify` are closed.
4. **The fence.** At `origin-refusals`' report: read each file of Q2's class and add its line to
   `paths.txt`; a change of another form is refused.
5. **The triage.** `rewrite/findings/triage/widen-wave5.json` from the close's `next_triage`;
   `hub-gates` takes `P3REQ-05`'s remainder there. Section 7's entries have no owner.
6. **`../ORDER.md` 4, two "Owns" cells** (WG4-gates-16; not edited here, since neither is a move or
   a wait): `release` owns `G/{release,release_files,release_land,cmd_release}.py`;
   `team-delivery` names `G/release{,_land}.py` and takes REL-5. **`../PACKAGES.md`:** the hub
   parts of G1 and G2 are `hub-gates` (5), not `hub-state` (4); the unit count is 98.
7. **Wave 5's planning.** `hub-gates.md` is in this directory and its lines are in this wave's
   `paths.txt`. Its planners read it with `hub-run`'s plan, decide which of the two builds FJ-7 and
   WV-7's keys, and correct it for what wave 4 built.
8. **On landing** (WG4-gates-12; `ORDER.md` 8): the later of `release`, `flags-jobs` and
   `origin-refusals` reruns its measured set; a unit replayed above `origin-refusals` is brought
   to rule 4's forms. At the landing of `team-sync` and `flags-plan` their status keys are read
   against `RS` P7's convention.
9. **The held list of `rewrite/STATE.md`:** WR-gate-release-C1-3 leaves it when `release` lands;
   WW-5 joins the close-out list.
10. **The size cap** (`ORCH-20`) is assumed by no plan; each states its bytes (`ORDER.md` 4).

## 4. The spec round

The orchestrating session's; it edits `rewrite/spec/`, which the close did not. Each text is in
the plan or record named; "before" names the unit that waits for it.

| Text | Where it is written | Before |
|---|---|---|
| OR-1: the event type `"origin.refused"` in the event types table | `origin-refusals` 6 | `origin-refusals` is cut (`U/test_observe_event_types.py` fails without it) |
| OR-4 (O-OPEN, O-RUN, O-STORE; the codes table: D7, `lead`, the empty `<tested>`); OR-5 (a heading `origin/<code>` in `docs/troubleshooting.md` for each of `RF.ALL_CODES`: D2, wave 7) | `origin-refusals` 6 | Nothing waits; after `origin-refusals` lands |
| ORP-2 (H9, `rules/session-briefing.md`), ORP-3 (T1, `commands/doctor.md`: the ids `origin.report.{refused,unread,launches}`), ORP-4 (B5, `packaging/tests-workflows.md`), ORP-5 (B4a: `workflow-result`'s cap of 600 against O-SCRIPT's words), ORP-6 (S2c; one read of the two event files) | `origin-report` 6 | Nothing waits; after `origin-report` lands |
| HS-3 (W12, `topics/multi-repo*.md`), HS-4 (S6, the quick spike), HS-5 (H5, H6, H1), HS-6 (G4a), HS-7 (T1, `commands/doctor.md`: the ids `delivery.hub.<name>[.<role>]`) | `hub-state` 6 | Nothing waits; after `hub-state` lands |
| HS-1 (G7, `records/baseline.md`, `commands/gate-ingest.md`), HS-2 (W9, `workflows/ingest.md`) | `hub-gates.md` 6 | Nothing waits; after `hub-gates` lands |
| TC-1 (M3), TC-2 (M4), TC-3 (S2c: `render` prints a section's lines after the core's), TC-4 (M1) | `team-claims` 6 | Nothing waits; TC-1 with `team-records` |
| GR-1, SB-F8: `SP/workflows/verify.md`, "`trivial`, baseline only" becomes the suite and traceability (D40, answer 3) | `ORDER.md` 3; `wf-verify` 2 (f) | Nothing waits: `wf-verify` writes the rest of the paragraph and leaves `trivial` |
| `RW` P3's list (`../wave-3/RESOLUTIONS-workflows.md`) gains `verify.js` and words `wave.js`'s case as its one loop | `RX` section 4, item 5 | Nothing waits |
| REL-6 (W7, S2a: `workflows/release.md` names `awaiting_merge`; `records/closure.md`, the keys of `release` 3.4) | `RG4` section 4 | `wf-release` (5) |
| FJ-1 (`flag-story-checks.toml`), FJ-2 (`flag-checks.toml`), FJ-3 (`records/job.md`), FJ-4 (`topics/state-layout.md`), FJ-5 (the three gates' command pages), FJ-6 (`topics/flag-lifecycle.md`) | `RG4` section 4 | FJ-6 before `flags-lifecycle` (5); the others wait for nothing |
| E2S-3 and ES-5 (B7, `packaging/ci.md`: the jobs `story (<leg>)` and `smoke-macos`, the secret's name); E2S-4 (B8, `platform.md`, item 22); ES-2 (`repo-layout.md`), ES-3 (`tests-python.md`) | `RE` 4.6; `e2e-smoke` 6 | Nothing waits |
| WM-1 (S2a, `records/decision.md`: `accepted` for `merge.maintain`) | `wf-maintain` 6 | Nothing waits |

These are not open findings: each is a sentence with an owner, written when its unit has landed.

## 5. Questions for the user

Each is planned and built at its default; the plans stay as they are. needs-a-person.

| # | Question | Default the plans build | What a different answer changes |
|---|---|---|---|
| 1 | A release baseline for each release line (WG4-gates-2) | One standing record, of the highest release. A hotfix on an older line than the newest release compares strictly until it closes | One record a line: more standing records and a rule for which one a cycle reads: `BL.SOURCES` and `load`, the `baseline` part of `release`, `rl::hotfix_line` |
| 2 | The version rule of a release (`CL-R4`) | `standard` raises the second number; every other route and a maintenance cycle the last; never a major; none named by a person | `RL.version_of` alone, with its worked examples |
| 3 | What `approve` and `reject` of a failed merge back mean | `approve`: try again (after a hand merge); `reject`: the part ends | The `merge_back` part's reading of `merge.back@<c>` (`release` D7) and M-CONFLICT |
| 4 | F-CHOICE in the sweep, advisory or failing | Failing: a finding of the sweep's `spec` check, never fixable | "Fails nothing": one function in `V/flags/tree_checks.py` and one statement in the sweep's `spec` check (`SW/spec.py` of `flags-jobs`' plan) |
| 5 | A flag definition entry that no code reads | It fails every wave gate (F-DEFINITION), with M3 | "Debt, a sweep finding": the row becomes a count |
| 6 | Do the headless tiers drop `--strict-mcp-config` and run with the plugin's MCP servers live (WG4-e2e-2; `PR9-agents-2`)? | The flag stays | Yes: a fix round on `e2e-story` after two probes (`RE` 3.3). No: `PR9-agents-2` is rejected for the tiers |
| 7 | The repository secret `ANTHROPIC_API_KEY` (WG4-e2e-11), needed by the job `e2e-smoke` of `ci.yml` and the jobs `story` and `smoke-macos` of `e2e.yml` | The jobs are built to read it; without it they fail in this repository, and a pull request from a fork is skipped with a notice. The user sets it in their own terminal, as `CLAUDE.md` records for the other secret; its value never goes into a plan, a builder, a test, a session, a file or a log | No secret: the three jobs cannot run in CI; `ci_gate.decide`'s `fail_secret` and the failing step of `e2e.yml` become a skip, and the tiers stay a person's run. The note in `CLAUDE.md` is the orchestrating session's to correct after the answer |
| 8 | Does the story tier carry a story that must ask for a spike? | No: the leg `plain` measures `spikes_served` only when a step asks | Yes: one more fixture story and leg in `e2e-story` |
| 9 | `wf-maintain`: scenario freshness | Every active hidden scenario is re-run in each `maintain` run, one evaluator step a batch | A rotation sample: one more configuration key, read by `MR`'s `batches` |
| 10 | `wf-feature`, WF-4: what a feature review accounts for | The whole specification, as the tool's item source has it | The delta's files: `gate_spec.items`, nothing in `feature.js` |
| 11 | `wf-verify`: the review in full scope | One whole-tree review; the limit is written into `verify.md` | One adversary a subsystem: `config.frame.subsystems` (S3) and a pass that counts each record of a method (G3): WV-4 |
| 12 | `wf-verify`: the argument `only` | It measures and reports through the gate's `--only` and records no review | A review under `only` would need the tool to count a review outside a measured round |

## 6. Probes owed to the next probe round

No plan builds on an answer. Each line: what a yes and a no change.

| Probe | Yes | No |
|---|---|---|
| The host's release-page call (`release`, question 3; with P-GH of `delivery-pr`) | `team-delivery` builds REL-5's part (`host.release`), which ends M-HOST | M-HOST stays: a `pr`-mode release needs `release.github_release = false` |
| Does a merge by `merge` succeed where only squash is allowed? | `RD`'s `pr` lines stand (`release` D11) | The double and `RD`'s `pr` lines change |
| Is a second pull request of one head accepted? | A pull request each for `RB`, `IB` and `T` from the one `W`, as planned | The double and `RD`'s `pr` lines change |
| Is the head branch deleted on merge, and what becomes of its open pull requests? | `release` 3.6's second push of `W` is needed, as planned; the answer for the open pull requests may change `RD`'s `pr` lines and the double | The second push never fires; nothing changes |
| Does the plugin's `SessionEnd` rule release the run lock when SIGTERM ends a headless session (`e2e-story`, question 1)? | The kill legs restart | Each kill leg fails at `restarted`; the user chooses between waiting out the stale time (20 minutes) and a short `state.lock_stale_minutes` in the fixture |
| `e2e-smoke` 1: with no tool list at `extended`, does a quick spike's `Write` of its finding file raise a prompt? | `prompts_spike` fails until ES-4 is settled in H6 or W1, or probe 7 says "recorded" | The probe stands |
| `e2e-smoke` 2: does a bare `Agent` in the tool list admit a main-session dispatch? | Probe 4's list stands | Probe 4's list changes |
| `e2e-smoke` 3: does the main transcript hold a hook's text for a blocked main-session call? | The text legs of probes 2 and 9 stand | They go |
| `PR3-4` part 2: the wall probe of the shell route to a local server | The method's sentence stands | A walled agent has no route to a local fixture: the method and the researcher's page change |
| A standing probe of `budget.total` (item 101: null in a script today) | The prelude's token floor can fire: `SL1-22`'s sentence changes | It never fires, as recorded |
| Does a clerk's relay return `config.frame`, which `survey.schema.json` does not name (shared with wave 3's scripts)? | The four scripts read it as planned | `survey.schema.json` must name `frame` (C1, `prelude`), or no script can read a frame's configuration |
| If the user answers yes to question 6: the two probes of `RE` 3.3 | | |

## 7. Without an owner

For the orchestrating session to triage; the close invents none.

- **WM-4, widened** (written by `wf-maintain`; no ledger entry yet; major). Nothing makes
  `.worktrees/_integration` for a `maintain` run, and a tree that no gate job reset is read as
  current: `gate sweep` sets the tree only when a row outside `NO_TREE` is due, a fully served
  release answer runs no job, and `env start` compares the tree's head with nothing. So
  `scenario-freshness`, `accessibility` and `design-drift`, and `verify`'s UI reviewer and
  evaluators after a served answer, can measure an older commit with no failure. Candidates:
  `gate-sweep`'s next round (set the tree whenever a product sweep is due, the due list passed by
  the frame); `survey-build`; G1 (`env start` for a subject that is no story's takes the run's
  measured head and refuses another). `ORDER.md` 9.5.
- **`widen-spec-round-2-C2-2`** (ledger; `left-for-builder`, minor; no packages). The tools cell
  of `[rules.read-walls]` in `rewrite/spec/tables/rules.toml` lacks `SubagentStop`, on which three
  other sources and the registry run the rule for the final-message check.
- **`widen-spec-round-2-C1-6`** (ledger; `left-for-builder`, minor; no packages).
  `rewrite/spec/commands/checkpoint.md` states the notify channel contract a second time (D12) and
  still says a configured channel "is logged as `notify.failed` ... until the channels are built",
  which the built command channel makes false.

**Left out of wave 5's triage though a package of wave 5 is among theirs,** because the remainder
is another package's or the holder has not closed: `P3OPS-11` (remainder S1), `P3OPS-12` (G5,
S2a), `P3REQ-04` (`survey-upkeep` holds it; remainder S3), `WB-survey-plan-1` (`importer` holds
it), `D33-27` (`release` holds it; remainder M4, wave 6), `CL-R4` and `PR7-2` (closed inside wave
4), `D33-4` (`team-sync` holds it until it closes; `team-claims` builds the part about `claim
release` and `claim take`).

**Findings the plans write that have no ledger id yet,** with the taker the close names, for the
orchestrating session to enter when the units land: FJ-7 and WV-7 (`hub-run`, 5, unless wave 5's
planning gives them to `hub-gates`); HS-6 (`hub-run`); FJ-6 (`flags-lifecycle`); REL-6
(`wf-release`); TC-1 (`team-records`); REL-5, TC-2 (`team-delivery`, 6); ES-1 (`lint-close`);
WW-5, WF-1, ORP-6, ES-2, ES-3, REL-3, REL-4, WM-6 (`close-out`); REL-1, REL-2, WM-2, WM-3, WF-2,
WF-3, WF-5, WV-4 (S3: `survey-build`'s rounds or `close-out`); WV-3 (G6b), WV-6 (B6), WM-5 (A3),
WF-4 (question 10), E2S-3, ES-5 (B7), E2S-4 (B8), ES-4 (H6 or W1, on a probe).

## 8. Units moved, and what waits for what

Changes of `../ORDER.md`; no unit of wave 4 changed its wave.

- **`hub-gates`** is a new unit, the ninety-eighth, cut from `hub-state`'s second stage and placed
  in wave 5 as its first unit: its row in section 4; wave 5 has seven units (section 3); the
  header and the estimate say 98.
- **`hub-run`** (5): After gains `hub-gates` (inside the wave).
- **`hub-state`** (4): its packages are S1, S2a, S3 (the hub parts of G1 and G2 go with
  `hub-gates`); After gains `survey-upkeep`, `team-sync`, `rules-bash`, `spike-walled` and, inside
  the wave, `origin-refusals` and `team-claims`.
- **`release`** (4): After gains `gate-sweep`.
- **`wf-wave`, `wf-verify`** (4): After gain the round `fix-measured-verdicts`.
- **`wf-feature`** (4): After gains `survey-build`.
- **`e2e-smoke`** (4): After gains `e2e-story` (inside the wave), and with it `story-rest` and
  `delivery-pr`.
- **`origin-proof`** (5): builds the conformance job of `e2e.yml`, below that file's marker line.
- **Section 6:** the rows of wave 4 (the E2E pair, `hub-state`, `release` with the two scripts and
  `wf-feature`, and the pointer to `wave-4/ORDER.md` 6) and two rows of wave 5 (`hub-gates`,
  `hub-run`). **Section 8:** chain 3 reads "`hub-state`, `hub-gates` then `hub-run`" with its two
  exceptions to the After rule; chain 5 states `e2e-smoke`'s wait on `e2e-story`.
