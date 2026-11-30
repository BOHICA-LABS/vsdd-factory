# Wave 4: review across the planning groups

Written on 2026-11-30 for the planning close of wave 4. Read: the four group returns
(`rewrite/findings/results/plan-wave4-{state,gates,workflows,e2e}.json`, `result.integrated` and
`result.review`); the 23 notes of `rewrite/plans/widen/launch/plan-wave4-close.json`;
`RESOLUTIONS-state.md` 2 and 4, `RESOLUTIONS-gates.md` 2, 3 and 7, `RESOLUTIONS-e2e.md` 1 to 3,
`RESOLUTIONS-workflows.md` 1 to 4; `../ORDER.md` (3, 4, 6, 8), `../SHARED-FILES.md`, `wave-4/ORDER.md`.
`wave-4/paths.txt` does not exist yet. In the plans, the sections that carry a crossing interface:
`hub-state.md` 1 to 4, `team-claims.md` 2, 3.3 and 5, `origin-report.md` 3.5, `origin-refusals.md` 2,
`flags-jobs.md` 4, `release.md` 1.3, 3.6 and 5, `wf-verify.md` 3, 4 and 7, `wf-wave.md` 3.2 and 7,
`wf-maintain.md` 1, 3.4, 3.5, 4 and 7, `wf-feature.md` 4 and 7, `e2e-smoke.md` 3.3, `e2e-story.md` 3.8. Also
read, from wave 3: `origin-verdict.md` 3.2 and D4, `gate-sweep.md` 3.1 and 5.3, `survey-build.md` 3.3,
`LAUNCH-NOTES.md` on `gate-sweep`. Code checked at the stack's top, `gate-release` `1cd90256`. The
notes are taken as decided and none of them is listed here as open. Paths as in `../ORDER.md`; `GR`,
`GS`, `GW`, `BL` = `G/gate_{release,sweep,wave}.py`, `G/baseline.py`; `FR` = `S/surveys`; `RS`, `RG4`,
`RX`, `RE` = the four resolutions files.

**Verdict.** The main promises that cross the groups agree word for word, and nothing here is a
blocker. These are u14 and u15 against the four scripts, `team-claims`' batch against `runStories`,
`--repo` and its refusals, the `flags` check at a hub, the caller markers, `D36-18`, and H1's keys.
Six majors need the close. (1) The Hub chain and the place of `hub-gates`: `hub-run`'s After row
lacks it. (2) `maintain` at a hub, where `wf-maintain` holds a refusal that `hub-state` removes, and
its frame row then reads the hub root. (3) Two new `merge` decisions that name no story, given
opposite rules in the same readers. (4) The integration worktree under the delivery lock: `release`
writes a fourth copy, and `hub-gates`, `fix-gate-release` and H1 change the same calls in no stated
order. (5) A silent stale integration tree for `maintain`'s product sweeps: `WM-4` is not closed by
`gate-sweep.md`. (6) The step-results stand-in that `RS` P5 does not make a rule for units built
above `origin-refusals`. Five minors follow.

## 1. Seams checked and found to agree

| Seam | Provider; consumer | What was checked |
|---|---|---|
| A refused survey (u15) and `workflow(` (u14) | `origin-report` 3.5, `RS` P4; the four `wf-*` | Every script returns `blocked`, a summary of the survey's `error` cut at 600 (it holds the first 560), and `next` as given, and asks again only when the answer names no `workflow`. The 600 that the Workflows return gives and the 560 of `RS` P4 do not conflict. The stamped `runStories` calls `workflow('vsdd-factory:story', ...)` with a literal (prelude 4117). |
| The first batch | `team-claims` 3.3; `RX` P7, the four scripts | The same sentence, word for word. `starts` is the same predicate in Python and JS. `batch()` subtracts `limits.attempts` (2), where `runStories` subtracts `RUN.agents`. The survey lowers `stories_per_run` to N, and the script's fit is at least N while `RUN.agents <= 2` at the first call (one survey, asked at most twice), so both start N. Tied by `X/test_team_claims__wf_*.py` over `batch.json`. |
| `--repo` | `hub-state` 3.6; `RX` P8 | M1 in a single project; M3 for `wave` and `maintain`; M9 for `verify` and `feature`. `story.js` at the stack's top already reads `repo` and passes `--repo` to `survey story` (`parseArgs(args, 'story', ['repo'])`), so `wave.js`'s `{repo}` to its children is used. |
| The `flags` check at a hub | `RS` P9; `flags-jobs` N1 | Both read "in a hub" from the root's own file or `getattr(scope, "repo", "")`, never from `scope.config`. The failure reads "cannot measure: in a hub". See WC4-9 for one gap. |
| The order in `BL` and `G/env.py::_launch_locked` | `RS` P1; `RG4` Q1, Q4 | `release` is first in `BL` and `flags-jobs` first in `_launch_locked`; the hub unit is second in both. |
| Markers and run commands | `origin-refusals` Q1 (F1); `release`, `flags-jobs` (`RG4` Q7), `hub-state`, `team-claims` (`survey_plan_project.caller_key` goes through `story_ready.write_caller`), the `wf-*` | `vsdd release --run` is a run command (it carries `--run`, `origin-verdict` D4), and `release` is already in `[callers].pipeline`, so `LR::groups` holds. `U/e2e_scripted.py`, `U/test_e2e_fixture.py` and `U/delivery_fixtures.py` take their markers through `story_ready` or `gate_project`, so F1 reaches them without a hunk in a file of `e2e-story`. |
| `D36-18` | `e2e-smoke` 3.3; `origin-refusals` | The same four clauses. No file under `next/` spells `--no-session-persistence` at the stack's top, so `e2e-story`'s C1 changes nothing there; `sd::plain` guards it. |
| H1 | `wf-verify`; `GR` | `gate-result.schema.json` already declares `diff_patch`, and `metrics` is an open object. No landed test of `gate-release` pins the metrics of an `ok` answer (`test_gate_release_cli.py:425` pins `{}` on a broken one). H1 writes through `diffpatch.write_patch`, the one home. |
| `flags` in the gates' results | `flags-jobs`; `wf-verify`, `wf-maintain`, `wf-wave` | `wf-verify` v8 takes `flags` in `metrics.required`. `maintain.js` reads only the checks it names, and a `flags` finding reaches `story new-fix` through the tool. No `wf-*` test pins `"flags": "not built yet"`. |
| Schemas | each one editor | `job-record` (`flags-jobs`), `status` (`origin-report`), `survey` and `checkpoint-result` (`team-claims`), `work-claim` (new). `status` and `survey` set no `additionalProperties`, so `hub-state`'s `hub` key and `wf-maintain`'s `config.frame` keys need no edit. |
| `store_step`'s product callers | `origin-refusals` Q3's condition | One, `R/step_results.py::_store`, at the stack's top and on the branches of the wave-3 units being built. No plan of this wave adds one. |
| Commands, policy rows, corpus | all | Two new commands, `release` and `claim take`. `walls.toml [callers]` and `HUMAN_ONLY` are written by `team-claims` alone. The corpus ids `release-1`, `flags-jobs-1`/`-2`, `hub-state-1` to `-3` and `wf-<x>-<n>` are all distinct. |
| Findings | `triage/widen-wave4.json` | Every entry is in its unit's `findings_claimed`, and no unit lacks one. The double claims are disjoint parts: `D36-8`, `D36-10`, `D36-18`, `D33-18`, `CL-R1`, `CL-R4`, `P3OPS-07`, `AU-S2-01`. Every claim beyond the file is held by a wave-3 unit as `triage/widen-wave3.json` assigns it, or has no ledger entry (`OV-6`, `SB-F3`, `G4B-7`, `GS-3`, `GS-4`, `FC-2`, `WC3-15`, `WB-agents-reviewers-1`, `E2S-1`, `WR-gate-release-C1-3`). See WC4-8 for `P3REQ-05`. |

**Files that units of two groups change** (for `paths.txt`; each has one owner and a stated order
but where a finding below says otherwise):
- `BL`: `release`, then the hub unit.
- `G/env.py` and `G/cmd_env.py`: `flags-jobs` (its statement in `_launch_locked`), then the hub unit.
- `GW` and `GS`: `flags-jobs`' row line, then the hub unit's refusals; `fix-measured-verdicts` changes
  `GW`'s cut.
- `GR`: `flags-jobs`' two row lines; `wf-verify`'s H1; the hub unit's refusal and `standing(head=)`;
  `fix-measured-verdicts`' `_cut_findings`. The note sets no order among these four, and they are
  other statements.
- `U/test_gate_{wave,release,sweep}_cli.py`: `flags-jobs`, then the hub unit, by function.
- `TH/cases/ordinary-commands.toml`: additive.
- The products of `tools/build.py`: regenerated, never merged.

## 2. Findings

**WC4-1 (major). The Hub chain, `hub-gates`, and `hub-run`'s After row.**
Plans: `hub-state`, `flags-jobs`, `release`, `wf-verify`.
- The After rule. `../ORDER.md` 6 allows an After inside a wave only for a consumer that "is on no
  chain of section 8". `hub-state` is on chain 3 and is After `origin-refusals` and `team-claims` in
  this wave. Stage 2 is After `hub-state`, `team-claims`, `release` and `flags-jobs` as well. No
  exception is recorded for chain 3, as one is now ruled for chain 5 (`e2e-smoke`). Chain 6 already
  holds such a pair, "`origin-refusals` then `origin-report`".
- The rule taken literally. It sends `hub-gates` to wave 5, where `hub-run` would then need an After
  inside wave 5. `hub-run` needs stage 2 in either place: the per-member `gate wave`, `release` and
  `sweep`; `Scope.repo`; `GH.sites` and `GH.joined`; and FJ-7's per-repository flags form. Yet its
  row in `../ORDER.md` 4 reads "After hub-state, release, wf-wave". So `hub-run` could be cut from a
  stack that holds stage 1 alone.
- The names. Several plans still name `hub-state` as the second unit or the writer:
  - `flags-jobs` N1 and `RS` P9 name it as the writer of `Scope.repo` and of
    `X/test_flags_jobs__hub_state.py`.
  - `release` and `flags-jobs` name it second in `BL`, `G/env.py` and the three test files.
  - `wf-verify` 4 reads `hub-state` 3.8 (`metrics.repos`) as "same wave".

  Each of these is now `hub-gates`', which may not be in this wave.

Resolution:
- Whichever wave `hub-gates` takes, write chain 3 as "`survey-build`, `hub-state` then `hub-gates`,
  `hub-run`" with the exception stated, as chain 6 states its pair.
- Add `hub-gates` to `hub-run`'s After row.
- Replace `hub-state` by `hub-gates` in the second-unit rows of `BL`, `G/env.py`, `GW`, `GR`, `GS`
  and the three test files, in `RS` P9 and in `flags-jobs` N1.
- Since `hub-gates` is After all five providers, give its five tests their names as direct tests
  (`RS` P11: "its cross tests are direct ones").
- If `hub-gates` goes to wave 5, say in `wf-verify` 4 that the 3.8 answer is a later wave's. M11 is
  held by v9's stubs until then.

**WC4-2 (major). `maintain` at a hub, between `wf-maintain` and `hub-state`.**
Plans: `wf-maintain`, `hub-state`.
- The test that breaks. `wf-maintain` 1.3 and `mr::hub` hold "the base's survey refuses a hub first;
  `frame_row` not reached". Stage 1 of `hub-state` removes that refusal: `survey maintain --repo
  <r>` is accepted at a hub (3.6, 1.4 row 9). The two units have no order, no hunk in each other's
  files and no cross test. Whichever lands second meets a red `mr::hub`, or a hunk nobody sanctioned.
- The silent part. Once `hub-state` is on the tree, `MR.frame_row` reads `ctx.root`, and
  `str(worktrees.unit_tree(root, "maintain", ""))` returns the hub level ("of a hub-level unit the
  root", `hub-state` 2). So `config.frame.tree` and the due `sweeps` are the hub root's, not the
  member's, while `project_dir` is the member's. Sweeps are chosen and run against the wrong tree,
  with no refusal. This is `RX` 4 item 1(b), which the note carries into `hub-state`'s plan, but
  without the test and order half.

Resolution: give `maintain` at a hub one home, built so that either landing order passes.
- `frame_row` reads `getattr(ctx, "site", None)`, as `flags-jobs` reads `Scope.repo`. With a site it
  uses the site's view, and `unit_tree(..., repo=site.name)` once that keyword exists; without one,
  `ctx.root`.
- `mr::hub` holds that reading, with a hand-made `ctx`, instead of the base's refusal.
- `X/test_hub_state__wf_maintain.py`, `wf-maintain`'s, skips until both units are on one tree and
  then runs `survey maintain --repo api` at a hub: the member's tree, and the member's due sweeps.
- If the close keeps `hub-run` as the taker instead, `frame_row` must refuse at a hub itself, loudly,
  reading the root's own `factory.toml`. `hub-state`'s 1.4 row 9 then names that refusal for
  `maintain`.

**WC4-3 (major). Two `merge` decisions that name no story, and opposite rules in the same readers.**
Plans: `release`, `wf-maintain`.
- `release` D7 opens `merge.back@<C>` (kind `merge`, `unit="back"`). REL-7 (`RG4` Q5) asks S3 that
  the `release` checkpoint read `needs_human` while it is open, and that route row 19 come before row
  18.
- `wf-maintain` opens `merge.maintain` (kind `merge`, no story). `RX` P10 asks that every merge
  reader "read it as no story's": the checkpoint's `needs_human` for a story's merge, route row 19,
  `unit_outcome`'s merge branch, the restart of `failed_runs`, `delivery-governed`'s check 11b.
  `mb::no_story` holds that list.
- So route row 19 is to act on one of these decisions and pass the other by. `release` tests no
  reader but `vsdd status` (`rl::merge_back`). A reader that parses `merge.<S>@<cycle>` reads `back`
  or `maintain` as a story id.

Resolution: one promise asked of `survey-build` at its correction, beside P10. It says what a `merge`
decision that names no story is to each reader in P10's list, with the `release` frame's
`needs_human` as REL-7 words it. Then `rl::merge_back` and `mb::no_story` each run over that same
list, through the real survey and checkpoint. Record it in `wave-4/ORDER.md` as a promise of
`survey-build` to both units.

**WC4-4 (major). The integration worktree under the delivery lock: one home, four writers, no
order.** Plans: `release`, `hub-state` (stage 2), `wf-verify`.
- The home. `gate-sweep` adds it to `G/gatelib.py`, a context manager, by its launch note. The
  stack-change note (e) asks that a plan adding a gate job "names that home where it would write the
  same lines".
- `release`: `RD.land` in local mode writes the same lines again, "a merge in the integration
  worktree, set as `deliver._under_lock` sets it (`integration_is_ours`, `set_integration`)" under
  `local.LOCK` (3.6), and names no home. `release` is not After `gate-sweep` (`../ORDER.md` 4), so
  it could not import the home.
- The hub unit: its per-member runs of `GW`, `GR` and `GS` must give `repo=` to `set_integration`
  and `integration_path`, which stage 1 changes. Its plan names neither those calls nor
  `gatelib`'s home.
- `fix-gate-release`: it later moves `GW` and `GR` onto that home ("after the landings"). The same
  statements are thus changed by two units in no stated order.
- H1: it adds one more caller, `worktrees.integration_path(root)` with no `repo`, which stage 1 makes
  raise `WorktreeError("hub")` at a hub. H1's guard catches only "git or the store refuses".

Resolution:
- Put `release` After `gate-sweep`, and have `RD.land` enter `gatelib`'s context manager. Otherwise
  record `release`'s copy as a hunk of `fix-gate-release`.
- Order `fix-gate-release` before `hub-gates`. `hub-gates` then threads `repo` through that one home,
  with a named hunk in `gatelib` that is additions only.
- H1 catches `WorktreeError` as well, or passes the scope's `repo`. Name that caller in `hub-gates`'
  list of `WT` callers to change (its 3.4 "changed promises").

**WC4-5 (major). A stale integration tree is read as current, with no signal.**
Plans: `wf-maintain`, `wf-verify`.
- The assumption. `RX` P9 and `wf-maintain` 3.4 say the product sweeps (`scenario-freshness`,
  `accessibility`, `design-drift`) "run the product in the tree the gate's job makes and resets",
  and that the relay "also gives them the tree on a first run".
- What `gate-sweep.md` says. 3.1 (4) takes the lock and calls `set_integration` only when a row
  outside `NO_TREE = {spec, debt, collect}` is due. Otherwise "it takes neither". In a project with
  no `commands.audit`, `bench` or `fidelity` (and `[flags]` off), no sweep job ever resets the tree.
- What `env start` does. `G/env.py::_worktree_dir` runs every non-story subject in
  `.worktrees/_integration` and compares its head with nothing (F5: it refuses only when the tree is
  absent).
- The result. The evaluator and the two UI sweeps measure whatever head the last wave or release gate
  left, often older than the integration branch, with no failure anywhere.
- The same holds in `verify` for a fully served release answer (path F): `GR._served` runs no job and
  touches no tree.
- `WM-4` therefore cannot be closed on `gate-sweep.md`'s sentence.

Resolution: list `WM-4` under `needs_owner`, widened to the stale case. Candidates:
- `gate-sweep`'s next round: the job sets the tree whenever a product sweep is due, with the due list
  passed by the survey's frame.
- `survey-build`.
- `G1`: `env start` for a non-story subject takes the head the run measured and refuses another.
- Until one lands, `wf-maintain` states the limit in `SP/workflows/maintain.md`, and
  `scenario-freshness` reports the head it measured beside the gate's `sha`.

**WC4-6 (major). The step-results stand-in is no rule for units built above `origin-refusals`.**
Plans: `origin-refusals`, `wf-verify`, `wf-feature`.
- What changes. After `origin-refusals`, `step-results` refuses `not_shipped_run` unless `ctx.origin`
  is admitted. A hook-runner test that sends a step identity therefore stores nothing unless its
  entries hold `TH/origin_steps.SHIPPED_ROW` (form F3) and its payload the session keys (F4).
- The gap. `RS` P5 states three rules for every unit above `origin-refusals` (rule 1: no
  module-level `vsdd.rules`; rule 2: an option does nothing when parsed; rule 3: `store_step`'s
  default). F3 and F4 are not among them; they are granted only as Q2's class, for tests already on
  the tree at `origin-refusals`' first full run.
- Who meets it. `wf-verify` s5 ("a located finding of `review-adversary-l1-p1` through `run_hook` is
  stored") and `wf-feature`'s `U/test_wf_feature_close.py` ("a located `review-specs` finding through
  `run_hook`") are such tests. Both units are likely cut above `origin-refusals` (`wf-verify` waits
  for `fix-measured-verdicts`), and both plans cite P5 for markers alone. Their builders meet a
  refusal the plan does not name.

Resolution: add a rule 4 to `RS` P5 and to `wave-4/ORDER.md` 1. A test that sends a step identity
through the hook runner adds `OS.SHIPPED_ROW` to its entries and `**OS.session(...)` to its payload,
once `origin-refusals` is on its base; before that, the forms are Q2's. Name it in `wf-verify` 7 (s5)
and `wf-feature` 7.

**WC4-7 (minor). The scripts' needs of `hub-state` have no cross test.**
Plans: `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature`, `hub-state`.
- The four scripts relay `hub-state` 3.6's refusals as the run's: M1, M3 and M9, exit 2, through the
  dispatcher's `Refuse` with `--json`, read as `ok` false with `error` and `next`.
- They are built beside `hub-state`, with stubs alone (`hd::refused`, v3, `open::survey`,
  `args::forms`). No `X/test_hub_state__wf_<name>.py` is planned, against the Promise form of
  `../ORDER.md` 6.

Resolution: one cross test per script, the consumer's. It skips until `hub-state` is on the tree,
then runs the real `survey <frame> --repo <r>`, at a single project and at a hub, through the clerk's
relay. It holds that the answer the script reads is `ok` false with the M-text and that the run ends
`blocked`. `wf-maintain`'s test can be the one of WC4-2.

**WC4-8 (minor). Accounting for the split of `P3REQ-05`, and one held finding left unlisted.**
Plans: `hub-state`, `team-claims`.
- The triage file gives `P3REQ-05` to `hub-state`, whose claim reads "built 1 to 7 and 8 for
  `routes.toml`". Several of those parts are stage 2: `gate ingest` over every member, the per-member
  baseline the gates read, and `verify` once at the hub through `gate release` with `every`. If
  stage 2 is cut as `hub-gates`, `hub-state` cannot record them.
- `wave-4/ORDER.md` 1 lists the findings that wave-3 units hold and that this wave builds a part of,
  but leaves out `D33-26` (`survey-upkeep`). `team-claims` claims its part, consistently with
  `triage/widen-wave3.json`.

Resolution: `hub-state` records `P3REQ-05` as `left-for-builder`, with stage 2's parts named for
`hub-gates`. Add `hub-gates` to the triage file of its wave for that remainder, and add `D33-26` to
the list in `wave-4/ORDER.md` 1.

**WC4-9 (minor). "The root's own file" in a member's gate run is not fixed.**
Plans: `flags-jobs`, `hub-state`.
- `flags-jobs` N1 reads `config.load(<scope.root>/.factory/factory.toml)` or `scope.repo`. Neither
  `RS` P9 nor `hub-state` 3.8 says what `scope.root` is in a per-member run: the hub root, or
  `site.git`.
- If it is the member's directory, that file is usually absent. Unless `scope.repo` is read first,
  the row then fails with a load fault instead of "cannot measure: in a hub", and the cross test
  fails.

Resolution: state in `RS` P9, and in both plans in the same words, that the row tests
`getattr(scope, "repo", "")` before it loads the root's file, and that `scope.root` stays the hub
root in a member's run.

**WC4-10 (minor). `team-claims` also rests on `survey-build`'s answer to P10.**
Plans: `team-claims`, `wf-maintain`.
- `team-claims` takes its claim in a row after `begin` and needs it to precede admission (D2), with
  `admit_units` reading the claim's state. That holds while a frame admits in `answer`, as the
  stack's frames do (`FR/steps.py::survey_answer` calls the frame's `units(ctx)`, which admits).
- The note records P10 ("where `admit_units` runs") as a promise of `survey-build` to the four
  Workflows units only.

Resolution: record that half of P10 as a promise to `team-claims` too, in the same words.
`team-claims`' `sv:wave` must run through the real `survey wave` of `survey-build`'s frame before the
unit is sealed.

**WC4-11 (minor). The second-stage order needs one line in `wave-4/ORDER.md`.**
Plans: `hub-state`, `flags-jobs`, `release`.
- The note sets the stack order of the State group and puts `hub-state` and `hub-gates` after both
  Gates units. `RS` P1's table, however, makes only stage 2 wait for `release` and `flags-jobs`.
- If the close cuts `hub-gates`, `hub-state` (stage 1) can be built beside `release` and
  `flags-jobs`: it touches neither `BL` nor `G/env.py`.
- If the close keeps `hub-state` whole, `hub-state` waits for both.

Resolution: write whichever holds into `wave-4/ORDER.md` 6, so the window does not hold
`hub-state` for `release` and `flags-jobs` without need.

## 3. Building order across the wave

**Must be built in order** (an arrow is After):
- `origin-refusals` → `origin-report`.
- `origin-refusals` → `hub-state`; `team-claims` → `hub-state`.
- `hub-state`, `team-claims`, `release`, `flags-jobs` → `hub-gates`. With it, wave 3's `gate-release`,
  `gate-sweep`, `flags-plan` and `wf-ingest`. Proposed (WC4-4): `fix-gate-release` → `hub-gates`.
- If `hub-state` is not split: `release`, `flags-jobs` → `hub-state`.
- `e2e-story` → `e2e-smoke`.
- `fix-measured-verdicts` → `wf-wave`; `fix-measured-verdicts` → `wf-verify`.
- Proposed (WC4-4): `gate-sweep` → `release`.
- Proposed (WC4-1): `hub-gates` → `hub-run` (wave 5).
- Rounds the notes place: `WW-2` after `wf-wave` and `story-rest`; `WW-3` after `wf-wave` and
  `wf-verify`.
- On landing (WG4-gates-12): whichever of `release`, `flags-jobs` and `origin-refusals` lands later
  runs its measured set again.

**Can be built at the same time** (each once its own After units of wave 3 are on the stack):
- `release` and `flags-jobs`; they share only the additive corpus.
- `origin-refusals`, `team-claims`, `release`, `flags-jobs`, `e2e-story`, `wf-maintain`,
  `wf-feature`.
- `origin-report` beside `team-claims`, `hub-state`, the Gates units, the `wf-*` units and the E2E
  units.
- `hub-state` (stage 1) beside `release`, `flags-jobs`, `origin-report`, the four `wf-*` and both E2E
  units. Beside `wf-maintain` only once WC4-2 is settled as proposed; otherwise one of the two must
  be ordered.
- `wf-wave` and `wf-verify` with each other, and beside every unit but the round they wait for.
- `e2e-smoke` beside everything but `e2e-story`.
- `hub-gates` beside the `wf-*` and the E2E units.
