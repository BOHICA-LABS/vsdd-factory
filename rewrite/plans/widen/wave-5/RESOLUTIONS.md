# Resolutions: wave 5, the planning close

Written on 2026-12-02 by the close's integrator. Read: the three group returns
(`rewrite/findings/results/plan-wave5-{proof,records,hub}.json`, `result.integrated`), the three
group records and reviews, `REVIEW-cross-groups.md`, the six plans the groups wrote and
`../wave-4/hub-gates.md`, the 31 notes of `../launch/plan-wave5-close.json`, each taken as decided,
and, for the unit planned here, the code of the five minting sites at `df1669a3`. Written or
corrected here: the plans `team-records.md`, `hub-run.md`, `flags-lifecycle.md`, `wf-release.md`,
`release-tools.md`; the new plans `team-handoff.md`, `team-mint.md`, `hub-deliver.md`,
`flags-approve.md`; `ORDER.md`, `paths.txt`, `LAUNCH-NOTES.md`; a paragraph at the head of each of
`RESOLUTIONS-{proof,records,hub}.md` with the sentences it names; this file; and `../ORDER.md`.
`origin-proof.md` needed no edit. Nothing under `next/`, `rewrite/spec/`, `rewrite/history/` or
`rewrite/tools/` was touched; the ledger and the generated files are the orchestrating session's.
Every plan is under 28,000 bytes and keeps its eight sections.

"Fixed" means the plans and the wave's record now say it. Where the orchestrating session must
still act, the line says "carried:" and section 3 lists the act.

## 1. The cross review, one line a finding

| Id | Outcome | What was done |
|---|---|---|
| WC5-1 | fixed | `hub-deliver` owns every reading of flags by repository (`ORDER.md` 9.3; `hub-deliver.md` 3.5): a named hunk of `LC` and `RW` with one private reader, `LC._members`, over which `items`, `due`, `open_removals`, `packet_release`, `pull_sections`, `debt` and `cleanup` loop, passing `repo=<member>` to each `TC`, `SCK` and `ST.value` call; the two checkpoint rows pass `ctx.site`; `packet_release` reads `WT.integration_path(root, repo=)` a member; no hub as such is "not measured". Tests in its own file: `f::rows_hub`, `::packet_members`, `::pr_member`, `::unmeasured_member`. Lines in `paths.txt`; bullets for `hub-deliver` and `flags-lifecycle`; `RESOLUTIONS-hub.md` P10 corrected. Not taken: making `hub-deliver` wait for `flags-approve`. `flags-lifecycle`'s plan now makes D7's writer one function, `_write_cleanup`, whose first statement is `flags-approve`'s only hunk of `LC`, and `hub-deliver` changes no line of it: promise 4 of `ORDER.md` 6.1, met at a sync |
| WC5-2 | fixed | `hub-deliver.md` 2 and 3.1: in `D/newfix.py::_serve` both calls, `fixstories.fix_units` and `_other_writer`, gain `repo=_repo_of(root, record, finding)`, and a `None` is not served (M11); `d::cleanup_repo` holds the line `repo: web` in a cleanup story at a hub. `RESOLUTIONS-hub.md` P8 and `RESOLUTIONS-records.md` P5 corrected; in the bullet for `hub-deliver` |
| WC5-3 | fixed | `hub-run`'s hunk of `G/fixstories.py` adds `HubError`, imported inside, to `_one`'s `except`, with `c::member_missing` (`gate contracts` and `gate wave --repo` with a member not cloned: the refusal line, no traceback; first accepted). `hub-deliver` adds it to `LC.cleanup`'s tuple, with `d::member_missing`. `RESOLUTIONS-records.md` P5's meanwhile sentence is corrected: before `hub-deliver` no sweep at a hub measures flags, so no `remove-due` finding exists there and `cleanup` is not reached (`ORDER.md` 9.2) |
| WC5-4 | fixed | Note 18 is kept: `hub-run` is first in `G/fixstories.py` and waits for no unit of M3. `team-handoff` is second, and is cut from `team-records`' built tree against `hub-run`'s plan, not from a join with `hub-run`, which would have tied the Team chain to the Hub chain. Each writes its hunk on the file as its tree holds it; three lines are owed at the meeting, by the unit synced second (the `_minted(...)` call, `_minted`'s signature and its `_frontmatter` call gain `repo`); `m:same_text` holds them by a tie over the two signatures and a leg that skips until `_write_story` takes `repo`. Written in `ORDER.md` 1.1, 6.1 row 3, 8 and 9.2, in both plans and in both launch notes |
| WC5-5 | fixed | Stage 2 is the unit `flags-approve`: After `team-records` (the table, the two cells) and After `team-handoff` (`MT`), cut from a join of the built trees of `flags-lifecycle` and `team-handoff` (`ORDER.md` 8, 9.4; `../ORDER.md` 4). `LC.cleanup` holds no `flush.lock` when it calls `_write_cleanup` (bullet for `flags-lifecycle`) |
| WC5-6 | fixed | By the first way: `cycles_open`'s branch moves with `S/stuck.py` into `team-handoff` (`c:cycles`), which records `D33-7`, part 4; `team-records` records the id `left-for-builder` until then. Each unit has its own callers test file (`g:typed` in `TH/test_team_records_callers.py`, `g:release` in `TH/test_team_handoff_callers.py`) and its own table of breaks. `team-records` ships `FR/row_team_records.py` with `ROWS = ()` between its markers and `team-handoff` adds the three rows. The probe's bullet is under `team-records` |
| WC5-7 | fixed | `team-handoff.md` 6: `D33-16`'s row reads "Built here: 1 to 4; the five other sites: `team-mint`"; TR-3 is not written and `m:unwired` is dropped; 1.3 says no test of the unit pins a site as unwired. `team-mint` holds the id and records `fixed`. `RESOLUTIONS-records.md` P3's last bullet and its head paragraph say so |
| WC5-8 | fixed | `team-mint.md` is planned, in eight sections, against the code of the five sites at `df1669a3`. (a) The settlement's request is minted outside the hook: on a team clone `settlement_sync` returns `None` where a request is owed, and `requests_reconcile` mints after its own `flush.lock` block (`REQ._mint_owed`); the lock order is `sync.lock`, then `flush.lock`, and `MT.mint` refuses a caller that holds `flush.lock` (`store.holds`, added by `team-handoff`). (b) Its hunk of `S/registers.py` is `register_ideas` and the new `_register_minted`: no line of H6, so no wait on `flags-lifecycle` (promise 5). (c) It is After `team-records` and `team-handoff`; it changes no statement of `DEC`, which gets no fourth writer. One more constraint was found in the code: `review prepare` writes no file, so its path is minted with the kind's skeleton, which the reviewer replaces (its D4) |
| WC5-9 | fixed | `RESOLUTIONS-hub.md` P9's sentence is `RESOLUTIONS-records.md` P5's; `flags-lifecycle.md` 3.5 says `changelog` calls no reader of `TC`; `hub-deliver.md` 3.2 states what the caller passes |
| WC5-10 | fixed | `ORDER.md` 1.1's row of `TC` names both by function: `flags-lifecycle` (FL-6 in `removal`, conditional) first, then `hub-deliver`. The line of `paths.txt` for FL-6 is commented until `rm::one_answer` has run at that unit's cut |
| WC5-11 | fixed | `ORDER.md` 1.1, "With a close-out batch", names the five: `co-spec-delivery-team`, `co-spec-state`, `co-e2e`, `co-state`, `co-skills-control-tests`. In `paths.txt` the comment above the unit's line names the batch, which lands first, and the unit's statement or heading; a batch has no line of its own there (its files are in its launch arguments). The trees of `ORDER.md` 8 carry each batch; `origin-proof` reads `RESOLUTIONS-proof.md` 3.2's anchors again |
| WC5-12 | fixed | `ORDER.md` 1.1, "With a unit of wave 4 that is not closed": the six files of the finding and `S/spikes.py` (`hub-state` against `team-mint`), each by function, test or heading, with the comments of `paths.txt`. In `closure.md` the order is `wf-release`, then `team-handoff`, which holds that sentence after the cut of M3 |
| WC5-13 | fixed; carried: the triage file | `ORDER.md` 5 gives each key its ids and the parts it records for another unit's id. `D33-16` moves to `team-mint`, `D31-4` to `flags-approve`; `D33-10`, `D33-11`, `D33-15` and `S4R-verdicts-15` to `team-handoff`; `hub-deliver` holds none. `PR7-2` and `D36-20` are parts in the claims of `origin-proof` and `release-tools`; `D33-25`'s part is "Built here" in `team-handoff`'s outcome file |
| WC5-14 | fixed | `release_hub` is a hunk line of `hub-deliver` in `U/hub_run_project.py`. Each new unit has its own table of breaks and test files named for its key. `wf-release`'s cross test is `X/test_hub_deliver__wf_release.py` and its skip names `hub-deliver` (its plan, `RESOLUTIONS-hub.md` P11). The first unit of each cut keeps the old key |
| WC5-15 | fixed | `hub-run.md` 3.5 and 7 name u14 and u15 over `multi.js`; its bullet says they run once `origin-report` is on its tree and that the refused-survey path ends `blocked` |
| WC5-16 | fixed | The sixth bullet of "Every unit" in `LAUNCH-NOTES.md`; promise 6 of `ORDER.md` 6.1; the additive line of `paths.txt` for `T/design/MANIFEST.toml` |
| WC5-17 | fixed | `ORDER.md`'s head and the launch notes spell the records' names; `hub-deliver.md`, which reads both groups' records, calls the Records group's `RREC` and says what `RR` means in `RESOLUTIONS-hub.md` |

## 2. Findings the group integrators left open, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG5-proof-3 | needs-a-person | The orchestrating session's, and the user's only if (a) is wanted. Built by both plans, complete with no sanction: (b), the release's run installs the newest Claude Code; `C tested`'s exit 1 prints a remedy that works; `prepare`, run again, rewrites the line alone (`RESOLUTIONS-proof.md` 2.3). No line of `paths.txt` is given for the install step above `e2e.yml`'s marker. Section 3, item 7 |
| WG5-proof-9 | fixed | The lines of `RESOLUTIONS-proof.md` 3.1 stand in `paths.txt`, `origin-proof`'s hunks word for word as its 3.2; `ORDER.md` 1.1 and 6.2 name two jobs below `e2e.yml`'s marker. `release-tools`' two closed hunks are given (note 30): the fallbacks and RT-F1, RT-F6 are not built (`ORDER.md` 9.6) |
| WG5-hub-11 | fixed | `flags-lifecycle`'s `changelog(root, cycle, *, repo="")` takes the keyword (its 3.5); `RF`'s caller passes it at a hub (`hub-deliver.md` 3.2); WC5-9 aligned the words |
| WG5-hub-16 | fixed | WC5-1: the flag rows at a hub are `hub-deliver`'s hunk |

**Group resolutions the close changed,** because a ruling or the cross review came after the group
closed. WG5-records-3: the two stages are two units. WG5-records-4: the five other sites are
`team-mint`'s; TR-3 is not written. WG5-records-5 and WG5-hub-12: the order in `G/fixstories.py`
is `hub-run`, then `team-handoff`. WG5-records-6: `HubError` joins `cleanup`'s list in
`hub-deliver`. WG5-records-9: the probe's bullet is under `team-records`. WG5-hub-18, -19 and
WG5-records-13: every hunk is a line of `paths.txt`. WG5-proof-16: nothing changes under D1.

## 3. For the orchestrating session

1. **The cuts.** `ORDER.md` 8 gives each key its cut, its tree and what is owed at a meeting;
   `LAUNCH-NOTES.md`, "For the orchestrating session at a cut", what to read first. `wf-release`
   and `release-tools` are cut at once.
2. **`../wave-4/paths.txt`:** remove the block "wave 5: hub-gates" (its lines stand in `paths.txt`
   here, word for word; the close writes only in this directory). **`../additive-files.txt`:**
   add `next/tests/design/MANIFEST.toml` (note 30).
3. **The triage,** `rewrite/findings/triage/widen-wave5.json`, re-keyed by `ORDER.md` 5: `D33-10`,
   `D33-11`, `D33-15`, `S4R-verdicts-15` to `team-handoff`; `D33-16` to `team-mint`; `D31-4` to
   `flags-approve`; every other entry keeps its key. `fix-size-cap-C1-1` joins it for
   `release-tools` at the landing of the stack; `WB-skills-control-3` stays `hub-state`'s.
4. **The probe TR-5** (note 23), before `team-records` lands: a `UserPromptExpansion` hook starts
   the job layer's worker and returns. Section 6 says what a yes and a no change.
5. **The real runs.** The real story run for every unit of `ORDER.md` 1.2; a real
   `/vsdd-factory:release` and `/vsdd-factory:multi`; the nine legs and the facts of
   `origin-proof` on this machine, then the light round `fix-tested-through`
   (`RESOLUTIONS-proof.md` 5.3).
6. **Before the cutover** (note 30): one whole `tools/check.py` in the layout as after X3 and as
   after X8 (`python -B tests/unit/release_tools_layout.py <dir>` lays it out; RT-F5 lists what
   fails there). The probe of `release.yml` at X5 is the user's step.
7. **WG5-proof-3.** (b) is built. If (a) is wanted (each job installs the version `prepare`
   wrote when `release.yml` calls), it is the user's to decide, one line of `paths.txt` for
   `origin-proof` (the install step of `story`, above `e2e.yml`'s marker) and the step of
   `RESOLUTIONS-proof.md` 2.3.
8. **Wave 6's planning** reads `ORDER.md` 6, 8 and 9 and the four new plans. The keys that
   changed under it: `team-delivery` builds on `team-handoff` (the hand-off, `MT`) as well as
   `team-records`; `proof-drivers` on `hub-deliver` (delivery and release at a hub) as well as
   `hub-run`; `flags-duties` on `flags-approve` as well as `flags-lifecycle`. `../ORDER.md` 4 says
   so in their After cells.
9. **`../PACKAGES.md`:** M3 is built by `team-records`, `team-handoff`, `team-mint`; F3 by
   `flags-lifecycle`, `flags-approve`; G7 at a hub by `hub-run` and `hub-deliver`; the unit count
   is 102. Not edited here.
10. **The spec round and the close-out list** take the labels of `ORDER.md` 9.7's last three rows
    when their units land; section 7 lists those with no unit to come.
11. **The size cap** (D42): each plan states its bytes (`ORDER.md` 4); two new scripts each carry
    a stamped prelude of 124,798 bytes.

## 4. For make_unit_args_w5.py

What the launch of a unit of this wave needs that `rewrite/tools/make_unit_args_w4.py` does not
write. The readers of `make_unit_args_w3.py` (`section`, `table_rows`, `after_units`, `notes_for`,
`cut_items`) and of `make_unit_args_w2.py` (`bullets`, `pytest_set`) read this wave's three files
unchanged: that was run at the close (eleven rows of each table; every key's bullets and items).

**Fields.**
- `plan`: `rewrite/plans/widen/wave-5/<key>.md` for every key but `hub-gates`, whose plan is
  `rewrite/plans/widen/wave-4/hub-gates.md`. The check "no plan" reads that path.
- The units table: the section of `wave-5/ORDER.md` whose heading begins `4. The units`, as in
  wave 4; no row uses "The same, and ...", and no key cell holds "(wave".
- The cuts table: the section whose heading begins `8. The order of the cuts`, one row a key, six
  cells: `Key`, `Cut when these builders are done`, `From which tree`, `Coded against a plan`,
  `Tests that skip until`, `Owed at the meeting`. In the second cell the backticked names are the
  units whose mark `built` the cut waits for ("None: at once" for two keys). In the third, the
  backticked names before the words "with the batch" are the units whose built trees make the
  base, in join order; those after are close-out batches that must be on it ("The stack's top"
  for two keys). In the fourth, the backticked names are the units the builder is told are plans.
- The notes file: `rewrite/plans/widen/wave-5/LAUNCH-NOTES.md`; the path file the shared text
  names: `rewrite/plans/widen/wave-5/paths.txt`.
- The After cells name units of four order files: `../wave-2/ORDER.md` and `../wave-3/ORDER.md`
  (section `2. The units`), `../wave-4/ORDER.md` (section `4. The units`; its row of `hub-gates`
  is no key there) and this wave's. Two names are in none: `ci`, a unit of wave 1, and the round
  `fix-gate-release`; both are in `LANDED` or on the stack.

**Checks that differ.**
- A unit is not cut when its After units have landed, but when every unit of the second cell of
  its cuts row is `built`; the units of its After cell that are in neither that cell nor on the
  stack are plans, and the tool must not stop on them. The w4 check against `LANDED` holds only
  for the names of the After cell's first half that are neither in the cuts row nor in a row of
  this wave.
- The base is not `refs/widen/<key>/onto` of a worktree cut from the trunk: it is the commit of
  the built tree, or of the join, that the third cell names.

**The sentence that replaces "Your worktree is cut from the trunk commit ..."**, by kind of base;
`<plans>` is the fourth cell's names.
- The stack's top: "Your worktree is cut from the commit <base>, the top of the stack of closed
  units above the trunk: it holds what has landed of the widening (<LANDED>) and every closed
  level of the stack. No unit of your row of rewrite/plans/widen/wave-5/ORDER.md section 4 that is
  not closed is in it: <plans> are plans to you, as your row of section 8 says; a test of yours
  that needs one of them skips, naming it, and your unit is synced onto each when it closes."
- One unit's built tree: "Your worktree is cut from the commit <base>, the built tree of <unit>:
  its builder is done and its review is not, and below it stand the units it was cut from and the
  stack. Read that unit's code as your tree holds it; a name its review changes reaches you when
  your unit is synced onto it at its close. <plans> are plans to you, as your row of
  rewrite/plans/widen/wave-5/ORDER.md section 8 says."
- A join: "Your worktree is cut from the commit <base>, a join of the built trees of <units, in
  order> (with the close-out batch <batch> on it): each of those units' builders is done and its
  review is not. Read their code as your tree holds it; a name a review changes reaches you when
  your unit is synced onto that unit at its close. <plans> are plans to you, as your row of
  rewrite/plans/widen/wave-5/ORDER.md section 8 says."

**Each unit's own tests,** for the builder's line and the reviewer's and the confirmers' sets.
`pytest_set(key)` gives the test files of the unit's lines of `paths.txt` and the spine. Beside
it, the held files a plan names and does not edit:

| Key | Added to its set |
|---|---|
| `wf-release` | `node --test` on `tests/workflows/release.test.mjs` and `universal.test.mjs` |
| `release-tools` | `node --test` on `tests/workflows/ingest.test.mjs` and `universal.test.mjs` |
| `origin-proof` | `tests/unit/test_e2e_story_driver.py`, `tests/unit/test_e2e_story_legs.py`, `tests/unit/test_e2e_probe.py`, `tests/unit/test_e2e_smoke_*.py` |
| `hub-gates` | Its five direct tests, `tests/cross/test_*__hub_gates.py`, which never skip; `tests/unit/test_gate_red.py`, `test_gate_green.py`, `test_baseline_green.py`, `test_baseline_record.py`, `test_baseline_compare.py`, `test_env.py`, `test_cmd_env.py` |
| `hub-run` | The landed test files of `fixstories` and of `gate_wave.py` (`tests/unit/test_gate_wave_*.py`); `node --test` on `tests/workflows/multi.test.mjs` and `universal.test.mjs` |
| `hub-deliver` | `tests/unit/test_hub_run_*.py`, `tests/unit/test_flags_lifecycle_*.py`, `tests/unit/test_state_decisions.py`, the landed test files of `delivery/` (`tests/unit/test_delivery_*.py`) and of `state/worktrees.py` |
| `team-records` | `tests/unit/test_state_decisions.py`, `test_records_locks_pred.py`, `test_route.py`, `test_survey_plan_routes.py`, `test_survey_plan_frame.py`, `test_survey_plan_close.py`, `tests/hooks/test_rules_order_decisions.py`, and the files that walk the status sections (below) |
| `team-handoff` | `tests/unit/test_state_runs.py`, `tests/unit/test_verdicts.py`, `tests/unit/test_team_records_*.py`, `tests/unit/test_team_claims_*.py` |
| `team-mint` | `tests/unit/test_cycles_settlement.py`, `tests/unit/test_team_handoff_mint.py`, and the landed test files of `spike_open`, `register_ideas`, `request_new` and `catalogue.stamp` (found by `grep -l` for each name under `tests/unit` on its tree) |
| `flags-lifecycle` | `tests/unit/test_delivery_pr_cmd.py`, `test_delivery_pr_flow.py`, `test_delivery_pr_host.py`, `test_delivery_governed_newfix.py` |
| `flags-approve` | `tests/unit/test_flags_lifecycle_*.py`, `tests/unit/test_state_decisions.py`, `test_cycles_settlement.py`, `test_delivery_governed_need.py`, `tests/hooks/test_rules_order_decisions.py`, `tests/unit/test_no_abbrev_cli.py` |

A cross test of a unit that is cut without its provider is not in its set and first runs at the
meeting; `hub-gates`' five are in its set, because every provider is on its base.

**The files that walk what a unit registers.**
- A command (`hub-run`: `gate contracts`, `gate integration`, `repos split`, `repos scan`;
  `team-handoff`: `claim release`): every file `grep -rl 'dispatch.commands()' next/tests` names
  on the unit's tree. At `df1669a3`: `tests/unit/test_index_wall_markers.py`,
  `test_no_abbrev_cli.py`, `test_count_pins_standin.py`, `test_cmd_env.py`,
  `test_export_engine.py`, `test_gate_release_cli.py`, `test_gate_sweep_cli.py`,
  `test_gate_wave_cli.py`, `tests/hooks/test_agents_architect_walls.py`,
  `tests/lint/test_origin_verdict_run_commands.py`, `tests/cross/test_verdicts_rest__gate_plan.py`.
- A value key of a raw command (`flags-approve`: `flags=`, `until=` of `decide`):
  `tests/unit/test_no_abbrev_cli.py`.
- A status section (`team-records`): `tests/unit/test_status_report.py`, `test_status_cmd.py`,
  `test_doctor_table.py`, `test_team_sync_report.py`.
- A row of the survey, checkpoint or packet tables (`wf-release`, `hub-run`, `team-handoff`,
  `flags-lifecycle`): the spine's `tests/unit/test_story_ready.py`, and
  `tests/unit/test_survey_plan_*.py` and `tests/unit/test_survey_build_*.py` as the unit's tree
  holds them.
- No unit of the wave adds a hook rule or edits a schema.

**Each unit's table of breaks,** run with `rewrite/tools/run_breaks.py <key> <table>`:
`next/tests/unit/<key with underscores>_breaks.json` for each of `wf_release`, `hub_run`,
`hub_deliver`, `team_records`, `team_handoff`, `team_mint`, `flags_lifecycle`, `flags_approve`,
`release_tools`, `origin_proof`, and `hub_gates`: that unit's plan, written for wave 4, names no
table; its line of `paths.txt` is added here, and its entries are the last column of its plan's
section 7. A unit with a hunk in a file of a unit below it also runs
that unit's table (`team-handoff`: `team_records`, `team_claims`, `team_sync`; `team-mint`:
`team_handoff`; `flags-approve`: `flags_lifecycle`, `team_records`; `hub-deliver`: `hub_run`,
`flags_lifecycle`).

**What else a builder of this wave must be told.**
- The first six bullets of "Every unit" are this wave's and replace wave 4's first four.
- The owed column of its cuts row, word for word, as "what is owed when you meet <unit>".
- For `hub-run`, `hub-deliver` and `wf-release`, which ship or relay a job: a job is awaited
  with `--wait 120` in tests and `--wait 540` in a script, as their plans say.
- For `hub-gates`: its plan was written for wave 4 and cites `wave-4/ORDER.md`; its six bullets
  hold over it.

## 5. Questions for the user

Each is planned and built at its default; the plans stay as they are. needs-a-person; none blocks
a cut.

| # | Question | Default the plans build | What a different answer changes |
|---|---|---|---|
| 1 | A flag whose key gives no safe decision id (a space, `%` or `..` in an inherited key), under `flags.removal = "human"` (`flags-lifecycle` D4) | It is never asked about: a change request removes it, or it is made permanent; its deferred item names both ways | "Ask anyway": one id rule, a digest of the key, shared with `TC`'s reader |
| 2 | A member repository made by `repos split` has no remote (`hub-run` D4) | The tool makes none and writes the member's path as its `url`; M5 tells the person to give it a remote | A remote made by the tool: a host call in `G/repos.py` and a credential |
| 3 | At a hub, the cycle's top-level `version` and `tag` (`hub-deliver` D3) | The members' versions joined as words, `<name>-<version>` in release order | A version of the hub's own: one more version rule; the grammar of `RESOLUTIONS-hub.md` P3 (words that pass `safe()`) holds either way |
| 4 | Does 1.0's `release.yml` keep the job that pins the marketplace catalogue? | Kept, reading `CLAUDE_MP_PAT` under that name and skipping with a warning when it is empty | No: the job `marketplace` and its test `wf::pin` go; the pin is moved by hand |
| 5 | When do the Linux leg of `D36-16` and the conformance job run, with the secret `ANTHROPIC_API_KEY`? | Built as jobs of `e2e.yml` that a dispatch or the weekly schedule starts, never a push; nothing runs until the user has the secret set and starts one. Until then `ASCII_ONLY` rests on macOS alone | A date: the orchestrating session starts the run then and records what it found |
| 6 | The second clause of the D36 backstop (`D36R-F-1`) | Assumed by no plan | Whatever it asks becomes a unit or a round |
| 7 | A scratch tag or a push to try the release tooling | None is made: the tooling's proof is a scratch tag in a scratch clone under `tmp_path`; `tools/cutover.py plan`, which changes nothing, is the only tool run on this machine | The user's word starts a real try at X5 |

## 6. Probes owed

No plan builds on an answer. Each line: what a yes and a no change.

| Probe | Yes | No |
|---|---|---|
| TR-5, before `team-records` lands: a `UserPromptExpansion` hook starts the job layer's worker (`jobs.attach(..., wait=0)`) and returns | As built: a typed settlement is published by its job; `D33-20` and `PR7-5` are `fixed` | A light round takes the job's start out of the decisions rule and its note becomes the fallback's: the next sync publishes, `vsdd sync` at once |
| `origin-proof`, legs 7, 9 and `reload`: `--bg --resume <sid>` with the driver's flags and a `--plugin-dir` plugin; the trust keys and the ready text | The legs measure | The leg is "not measurable" until its data (the rows of `SCREENS`, the flags) change in a light round |
| The permission mode `default`, which 2.1.333's help does not list | Nothing changes | A round on `E/probe.py::_command` (E2) first; every tier stops until then |
| The first run of `e2e.yml` on GitHub's runners (after X3, or the first release): a runner's first screens, the ten `origin` jobs inside `--within 50`, the caller's download of a called workflow's artifacts, `github.workflow_ref` naming the caller, `claude plugin tag` with the bot's identity, the tags with `fetch-depth: 0` | A release reaches `tag` | Each is data or one step: a row of `SCREENS`; an output of `e2e.yml`; `conformance` runs in a dispatched release as before. Until it has passed a release reaches `tag` only with `skip_e2e` |

## 7. Without an owner

For the orchestrating session to triage; the close invents none.

- **`widen-spec-round-2-C2-2`** (ledger; `left-for-builder`, minor; no packages). The tools cell
  of `[rules.read-walls]` in `rewrite/spec/tables/rules.toml` lacks `SubagentStop`.
- **`widen-spec-round-2-C1-6`** (ledger; `left-for-builder`, minor; no packages).
  `rewrite/spec/commands/checkpoint.md` states the notify channel contract a second time.

**Findings the plans write whose package has no unit to come,** each a sentence or a small change
with its text in the plan or record named; for the spec round or a close-out batch when the unit
that writes it lands: REL-1 (S3: a kill between `published` and the close costs a new verify),
WREL-1's sentence and WREL-2 (S3; `wf-release.md` 6); HR-5 and HR-8 (S3), HR-7 (S1), HR-1 (W7),
HR-4 (G4a, G4b) (`RESOLUTIONS-hub.md` T7); FL-1 (S4), FL-2 (F5), FL-3 (S6), FL-4 (F6), FL-5 (S3)
(`flags-lifecycle.md` 6); OP-1 (P5), OP-2 (E2), OP-5 (E2, E1, B7), OP-6 and OP-7 (E1, E2)
(`RESOLUTIONS-proof.md` 4); TM-1 (S6, S5, S1) and TR-4 (M2) (`team-mint.md`, `team-handoff.md`);
RT-F4 (B0). OP-3 (the conformance tier's harness rows and alias record) is for the backlog.

**With a unit to come:** `ORDER.md` 9.7.

## 8. Units moved, and what waits for what

Changes of `../ORDER.md`; no unit changed its wave.

- **Four new units,** the ninety-ninth to the hundred-and-second, each a row of section 4, all in
  wave 5: **`team-handoff`** (M3; After `team-claims`, `team-records`, `hub-run`),
  **`team-mint`** (M3; After `team-handoff`, `team-records`, `flags-lifecycle`), **`hub-deliver`**
  (G7; After `hub-run`, `hub-gates`, `hub-state`, `release`, `flags-jobs`, `team-records`,
  `flags-lifecycle`, `flags-approve`), **`flags-approve`** (F3; After `flags-lifecycle`,
  `team-records`, `team-handoff`). Wave 5 has eleven units; the header and the estimate say 102.
- **`team-records`** (5): its row is the first of M3's three units; it no longer owns
  `S/claims.py`. **`hub-run`** (5): its row is stage 1; hub delivery is `hub-deliver`'s.
  **`flags-lifecycle`** (5): its row is stage 1; its After cell names `team-records` and
  `team-handoff` through `flags-approve`, which holds the wait.
- **`wf-release`** (5): After gains `survey-build`.
- **Wave 6:** `team-delivery` After gains `team-handoff`; `proof-drivers` After gains
  `hub-deliver`; `flags-duties` After gains `flags-approve`.
- **Section 6:** four rows of wave 5. **Section 8:** chain 1 reads "`team-records`,
  `team-handoff`"; chain 3 "`hub-gates`, `hub-run`, then `hub-deliver`"; chain 4
  "`flags-lifecycle`, `flags-approve`".
