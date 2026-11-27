# Unit plan: `survey-build` (wave 3)

Package S3 (`SP/packages/S3.md`), its first part: the planning close cut the unit in two
(`ORDER.md` 2), and `survey-upkeep.md`, cut After this unit, holds the rest. Base: trunk
`8e1bbf81`; read there as code: the slice, `records-locks`, `catalogue`, `registers-spikes`.
Everything else is planned against a promise (section 4) and corrected at the cut; `SV`, `SS`,
`VR` are `survey-plan.md`, `survey-story.md`, `verdicts-rest.md` of `../wave-2`. Paths as
`../ORDER.md`; `FR` = `S/surveys`; `WT` = `S/worktrees.py`; `SP` = `rewrite/spec`; `GR`, `GS` =
`vsdd.gates.{gate_release,gate_sweep}`; `RS` = `RESOLUTIONS-state.md` here; `ORDER.md` is this
wave's; a test `x::n` is `test_<n>` of the file `x` stands for (section 2).

## 1. Scope

**1.1 Built by this unit.** The story as a frame of `SV`'s tables; the frames `wave`, `verify`,
`release`, `maintain`; story units under a parent run, admitted again in each new run; the tool's
verdict in every close, and 3.8's stages in every frame; holdout evaluations; `merge` decisions,
descoping; a hotfix cycle's branch and delivery target; route rows 5, 17 to 19.

**1.2 Already there.** The `story` survey, checkpoint and route rows.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A hub, `--repo`, `multi`, row 3 | `hub-state` (4) | Exit 2, as `SV` (`fr::refused`) |
| The hotfix opening; adoption and the `conflict` unit's writer; `create_spike`, spike retention; the baseline's late measurements; status `proven`; the repairs; the stages of a scan and of `spike`; the ingest packet rows | `survey-upkeep` (3), After this unit | `SV`'s M5; `admit` as built; the base's worktree remedy; nothing taken; a worktree a killed descope left stays (`mg::descope_killed`); `partial` |
| `vsdd release`, the version, the merge back | `release` (4) | M8 (`fr::unpublished`) |
| Writing `awaiting_merge`; `story new-fix`; closing a pull request | `delivery-governed` (3), `RS` P3 | No record: nothing opens (`mg::no_record`) |
| `hotfix/<v>` on the remote; `maintain`'s batched `merge`; `spike_findings` | A person (`RS` P3 e); `wf-maintain` (4); `close-out` (`ORDER.md` 9) | G-T's refusal; a `merge.<s>` each (`mg::each`); none |
| `review show` reading evaluation files | `close-out` (SB-F5, G3) | `VR` M2 |

**1.4 Ordinary use.** No shell text is read: no corpus. Every row through `bin/vsdd`, as
`SP/workflows/` leads to it. The numbers are those of the uncut plan; 9 to 11, 13 and 14 are
`survey-upkeep`'s.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `survey story`, `checkpoint story`, the story-ready project (team use off, no `[flags]`) | the base's keys with their values | `st::same_as_base` |
| 2 | `survey wave`; a passed round, a converged verdict; `checkpoint wave` | its units; the wave closed | `fr::wave` |
| 3 | The same survey in a new session after a kill mid-child | each admitted, undelivered story in the new run | `un::readmit` |
| 4 | `survey verify`, `checkpoint verify`; on route `trivial` too | `config.frame`; `release` opened | `fr::verify`, `vd::close` |
| 5 | `decide release approve`, `survey release`, `checkpoint release` | the cycle closed | `fr::release` |
| 6 | `survey maintain` beside an open product cycle; with none | no lock; a lock | `fr::maintain` |
| 7 | A delivery ended `awaiting_merge`; `decide merge.S approve`, or `reject` | `merge.S`; runs again; descoped | `mg::merge` |
| 8 | `decide finding.S descope`, `survey wave` | the story closed, in no unit list | `mg::descope` |
| 12 | `route.next_step` in each state of 3.6 | the row | `rt::rows` |
| 15 | Refused: `survey wave --subject W-99`; `verify`, a wave open; `release` not approved; a descoped story; `--cycle` of no open cycle | exit 1 or 2, no lock, no write | `fr::refused` |
| 16 | `spec`, `plan`, `ingest` with no step named `review`, `checks` or `schedule` | 3.8 | `vd::stages` |

## 2. Files

**New.** `FR/{story,wave,verify,release,maintain}.py`; `FR/units.py`;
`FR/row_{units,packets,stages}.py` (the rows of 3.2 and 3.8; the packet rows `merge`, `report`);
`U/survey_build_project.py`; `U/test_survey_build_{story,frames,units,verdict,merge,routes}.py`,
cited as `st`, `fr`, `un`, `vd`, `mg`, `rt`;
`X/test_{delivery_governed,gate_release,gate_sweep}__survey_build.py`.

**Extended, off the story path.** `FR/__init__.py`: `Frame.steps`, `pick_cycle`, a hotfix's scope,
`Ctx.hold`. `FR/routes.py`: `tail_rows`, `second_cycle`. `FR/packet.py`: `open_unit_decision` gains
`dependencies=()`, `ref=""`; its `review` section prints the verdict. `S/cmd_survey.py`:
`--report-only`. `S/verdicts.py`: the public name `items` (3.8), only if `VR` built none.

**Story-path statements that change** (`ORDER.md` 1); beyond them only additions. Each is held by
its module's `U/test_<module>*.py`, with `U/test_story_ready.py`, `SS`'s tests and
`TH/test_step_results.py`: passing at the base, unedited but for the four named below.

| File: statement | Change |
|---|---|
| `S/survey.py::run_survey` | All below `SV`'s `FRAMES` branch goes (`story` is a frame), with `_BUILT_WORKFLOW`, `_decision_refusal`, `_success` |
| `S/checkpoint.py::run_checkpoint` | Likewise; `_apply_assessment` stays, also named `apply_assessment`; `_status` gains the `needs_human` branch |
| `S/preconditions.py::check` | The `story` rows come from `ROWS`, unchanged |
| `S/route.py::next_step` | `len(cycles) != 1` and `SS`'s kind test: `routes.second_cycle`; the last `return _guard()`: `routes.tail_rows(...)`; a wave's own open decision answers before row 16 |
| `S/admission.py::admit` | `worktrees.target_head(root, config)`: `worktrees.target_of(root, config, cycle_read(root, cycle))` |
| `S/story_unit.py` | `UNIT_DECISION_KINDS` gains `"merge"`; `build`'s literal: `deferred` is the verdict's, `open_pr` the closure's `delivery.pr`, `blocked` the conflict's (D8). This unit is first in the file: `flags-story`, cut After it, adds its own statement after the literal (`ORDER.md` 8) |
| `S/unit_outcome.py::_decision` | The inline `mapped` table: the constant `VERDICT_ROWS`; a `merge` branch added; `verdict_closes` (3.8) beside it |
| `WT.unit_tree`; `WT.remove_story` | `missing` only for a workflow of no frame; `--force` only with the new keyword `force=True` |

Edited, one case each: `test_survey_unbuilt_is_exit_2_with_whole_object` (`U/test_survey.py`),
`test_survey_refuses_descoped` (`U/test_survey_decisions.py`), `test_unit_tree_story_and_unbuilt`
(`U/test_worktrees.py`), `test_unbuilt_state_is_loud` (`U/test_route.py`). The statement each of
them holds stays held, unchanged, by `U/test_story_ready.py` and `TH/test_step_results.py`.

**Generated.** None; no schema edit: new keys go under `config.frame` and at the top of the open
closure schema.

**Spec files.** `SP/commands/survey.md`: 3.1, D1, D2, the order of the checks once (AU-S2-07).
`commands/checkpoint.md`: 3.2, 3.8, D4, D8. `tables/{preconditions,routes}.toml`: 3.1's rows, 3.6.
`records/holdout-evaluation.md`: its writer. `topics/worktrees.md`: `unit_tree`, `target_of`.
`survey-upkeep` edits the first, the second and the last after this unit.

**Not touched.** `S/survey.py::_empty` (`prelude`'s hunk); `FR/push_rows.py` (unused: SB-F7,
`close-out`); `FR/feature.py`, `S/{remeasure,catalogue,status_report}.py` (`survey-upkeep`'s
hunks); every module of `S/` not named here; `G/`, `D/`, `WF/`, `TW/`, `E/`; the builders of `U/`.

**Test support.** `U/survey_build_project.py`, on `survey_plan_project`, `story_ready`,
`state_fixtures` and `wave_project`; one path with a space and `é`.

## 3. Interfaces this unit provides

**3.1 `vsdd survey <workflow>`**: `SV` 3.1's options, paths A to J and builder, for five more
frames. `Frame.steps` (default `{}`) maps `(table, step)` to the frame's own `fn(ctx)`, run in place
of the table's; rows after it still run. `FR.pick_cycle(root, args) -> str`: `--cycle` (an open
cycle, else exit 2), else the open cycle that is no hotfix, else the open hotfix, else `""`, for
which `cycle_open` is unmet. A hotfix cycle's lock scope is `lock_scope(root,
branch=WT.hotfix_branch(id))`.

| Frame | Lock | Subject | Rows beyond `COMMON` | `config.frame` |
|---|---|---|---|---|
| `story` | yes | the story | the four built | `{}` |
| `wave` | yes | `--subject`, else `admission.open_wave` | `spec_approved`, `plan_ready`, `baseline_check`, `earlier_waves_closed`, `commands_configured` | `{wave}` |
| `verify` | yes | `""` | `cycle_open`, `verify_ready` | `{route, first_release, required}` |
| `release` | yes | `""` | `cycle_open`, `release_approved` | `{ref, commit}` |
| `maintain` | unless report-only | `""` | - | `{report_only}`: asked, or a cycle of another kind is open |

The cycle is the picked one (`maintain`: an open `maintenance` cycle, else standing), and a
checkpoint reads it from the run record; `units` are 3.3's, `[]` for `release`. `story` replaces
`waits` (M1; `FR.settle.hold`; M6), `settle` (`remeasure.settle`) and `done` (the closure's done
entries). `earlier_waves_closed`: the subject is a key of `waves`, not closed, each key sorting
before it closed. `verify_ready`: row 17's first clause. `release_approved`: M10. Path A also
prints `rounds_used`, `waived`, `spikes_used`. A story whose closure holds `adoption.kind`
`conflict` (the key `survey-upkeep` writes; absent or `{}`: none) is a unit `blocked = {kind:
"conflict", decision: "", open: true}`, in a `story` run path H (`un::conflict_key`).

**3.2 `vsdd checkpoint <workflow> --run <id>`**: `SV` 3.2's paths; `status` is `needs_human` also
while a story of the run has an open `merge`. Rows, a no-op in a frame they do not serve:
`child_stories` (after `run`; not `story`: `checkpoint.apply_assessment` for each of `run.stories`);
`review_verdict` (after `assess`: 3.8; it holds a close by `ctx.hold`, `RS` P15);
`evaluation` (read by the path `evaluation_write` returns) and `retire` (after `closure`).

| Frame | Closes when | Writes |
|---|---|---|
| `story` | as built | as built; and decision `merge.<s>`, its `digest` the closure's `delivery.patch_id` (`RS` P3), by 5.2's states |
| `wave` | each listed story delivered or descoped; the last of `gate_wave.review_rounds(root, W)` `passed` at the integration head; the verdict `converged` there | `state`, `closed`, `verdict`; the evidence dropped |
| `verify` | a counted verdict at the commit of `ref`. On a route whose `VERIFY_REQUIRED` is empty (`trivial`: no review is launched, so no verdict can count; `ORDER.md` 9): `GR.standing(root, c, head=<that commit>)` alone, `ok` and `complete` true and `out_of_date` empty | decision `release` (`ref`, the commit as digest); `proven` (D4), `state`, and `verdict` where one was read |
| `release` | `closure(c, "release")` holds `version` and `tag`: the contract for `release` (4) | `cycles.cycle_close(root, c, version=)`; the evidence of `c` and each `c.<check>` dropped (`RS` P2) |
| `maintain` | a done record valid as `sweep-data`, or a sweep of `GS.sweep_data` | `closure(c, "maintain")["report"]`; `finding.maintain`; `GS.drop_run` (`RS` P9) |

**3.3 `FR/units.py`.** `cycle_units(root, cycle, workflow, subject) -> list[str]`: the cycle's
story closures with `admitted_by`, no `delivery.merged_sha`, no `descoped`; for `wave` also the
stories listed under `subject`, and of those `plan` admitted only the listed. `admit_units(root,
cycle, stories, run, *, wait, retry) -> dict` (`units`, `notes`, `pending`): per story the descope
when its blocking decision is `rejected`, then `admit(..., admitted_by=<stored, else "plan">)` and
`remeasure.settle`; before `admit` stands the one place where `survey-upkeep` adds its adoption
call. `descope(root, cycle, story, decision, *, config) -> dict` (`state`: `descoped`, `kept`),
`close_pull` first (`RS` P3). `spikes_used(root, cycle, workflow, subject) -> int`: the unit's
ledger entries (`spikes.unit_of(asker)`) opened in the cycle.

**3.4** is `survey-upkeep`'s (`S/adoption.py`).

**3.5 `WT`.** `hotfix_branch(cycle_id) -> str`. `target_of(root, config, cycle) -> tuple[str,
str]`: a `hotfix` cycle's branch and head, made at `refs/tags/<baseline>^{commit}` when absent;
else `target_head`. `unit_tree`: `wave`, `verify`, `release`: `integration_path(root)`; another
frame but `story`: the root. `create_spike` is `survey-upkeep`'s.

**3.6 The route.** With a hotfix beside another open cycle the rows run for the hotfix first; a
`workflow` answer goes back with `args.cycle` (row 5).

| Row | Holds when | `next` |
|---|---|---|
| 17 | `verify_ready`: a standard `product` or `feature` cycle, its plan and every wave closed; or route `trivial`, `bugfix`, `hotfix` or kind `maintenance`, a story admitted, each admitted one delivered or descoped. And `release@<c>` is absent, `stale` or `revise` | `verify` |
| 18 | `release@<c>` reads `approved` | `release` |
| 19 | a decision of the cycle is open | `human`, `args.decisions` |

**3.7 Other names.** `FR.verify.required_checks(route, kind, first_release) -> Required(checks)`
(D4); an unknown route: `ValueError`. `VERIFY_REQUIRED` (`RS` P2).

**3.8 Stages the tool judges** (`RS` P9), in every frame, `SV`'s included, by
`FR/row_stages.py` and `review_verdict`: a gated stage by its gate, measured now; `review` by
`unit_outcome.verdict_closes(verdict, perimeter) -> bool`, never by a step's name; what an
`intake` record's `data.covers` names. `config.frame` gains `items` and, for `spec`, `ui` and
`scenario_rounds_used`. The stages of a `discover` scan and of `spike` are `survey-upkeep`'s rows.

**Messages** (`fr::remedies` runs each remedy). M6 "story <s> was descoped by decision <id>". M8
"cycle <c> is not released: run /vsdd-factory:release again". M10 "decision release@<c> is
<status>: vsdd decide release@<c> approve"; for `stale`, "/vsdd-factory:verify". M7 and M9 are
`survey-upkeep`'s.

**Changed promises** (callers by `grep` at the base). `unit_tree` answers for a wave or verify step
(`R/step_results.py`, twice); a `merge` settlement restarts the count of
`unit_outcome.failed_runs`.

## 4. Interfaces this unit needs

**In the code at the base** (each opened): what section 2's table names; `runs.{run_admit,
runs_list, run_end}`; `cycles.{closure_read, closure_update, cycles_open}`;
`decisions.{decision_open, decision_status, story_done, proven_properties}`;
`digests.release_digest`; `registers.retire(project, path, *, config)`; `spikes.{spikes_list,
unit_of}`; `locks.lock_scope(project, repository="", *, branch="")`.

**Seams.** Earlier waves and `prelude`, real code at the cut (the After cell): `SV` 3.4 to 3.6;
`SS` 3.1; `VR` 3.3, 3.4 (`verdicts.verdict(..., workflow=)`, `summary`, `rounds_used`,
`evaluation_write`); `cycles` 3.1 (`cycle_close`, `cycle_open(..., id=, baseline=)`); `gate-wave`
P20; `prelude` H6 (`_empty` prints `_empty_config()`, kept). Same wave (`ORDER.md` 6.1; this unit
writes `X/test_<provider>__survey_build.py`): `delivery-governed` (`RS` P3), `gate-release` (`RS`
P2), `gate-sweep` (`RS` P9 c). Provided, with the consumer's cross test: `RS` P1, P3, P9, P15;
`target_of` and `required_checks` to `gate-release`; to `survey-upkeep`, After: `admit_units`'
place, `FR.Row`, `Ctx.hold`, `Frame.steps`.

**One home for each fact.** Read, never retyped: `story_unit.STAGES`, `decisions.KINDS`,
`verdicts.PERIMETERS`; `fr::prefix_tie` holds `hotfix_branch` to `merge_guard.HOTFIX_PREFIX`. New
shared names: those of section 3 and of section 2's table.

**Facts about tools** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`). `git branch
hotfix/1.2.1 v1.2.0`, an annotated tag: the branch is at `v1.2.0^{commit}`, `%(upstream)` empty.
The sandbox: item 41.

## 5. Design decisions

- **D1.** The story is a frame with its own `waits`, `settle` and `done`: every unit's row reaches
  it with no hunk in `S/survey.py`.
- **D2.** Parents descope, under their lock; `survey story` only refuses (M6). The closure gets
  `state: closed`, `closed`, `descoped: <decision>`; the branch stays.
- **D3.** A hotfix cycle's id is `hotfix-<version>`, its branch `hotfix/<version>`
  (`hotfix_branch`). Which version, and the opening: `survey-upkeep` D3. Until it lands a test
  opens such a cycle with `cycles.cycle_open(root, ..., id="hotfix-<v>", baseline=<tag>)`.
- **D4.** Required checks: `RS` P2 (decision D40, item 3; `workflows/verify.md`, whose "baseline
  only" is SB-F8, W7). The gate's part is `GR`'s; `VERIFY_REQUIRED` holds the workflow steps
  only, in step with `GR.reviews`; `GR.standing` at the commit of `ref` gives `proven` and the
  packet's lines. Where `VERIFY_REQUIRED[route]` is empty the close reads no verdict (3.2):
  `verdicts-rest`'s R7 asks a `review-system` record of every passed round, which a route that
  launches no review can never give.
- **D5.** `baseline_check` holds when the plan closure has `waves`: `plan schedule` measures the
  baseline in the job that writes them and stores nothing else (SB-F1).
- **D8.** `retire` runs `registers.retire` for each path of a done record's `data.superseded`. A
  `conflict` is the closure key `adoption` (`RS` P4), never a delivery state: `build` and the
  packet read it; `survey-upkeep` writes it and adds the packet row.

D6 and D7 are `survey-upkeep`'s.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A record file corrupt; `factory.toml` invalid | exit 1 naming it, or path H; checkpoint `ok` false, lock released; route: a `human` line | `fr::corrupt` |
| The verdict raises, or is `no_result` with `problems` | the unit stays open; `ok` false | `vd::unmeasured` |
| No round; the last failed, or at another commit | `partial`; the wave open | `fr::wave_close` |
| `GR.standing` not `ok`; an id of no property; on `trivial`, `complete` false or `out_of_date` not empty | `proven` not written, the packet says so; dropped; `verify` stays open, `ok` false, the checks named | `fr::no_proven`, `vd::close` |
| No release closure; `cycle_close` refuses | M8; `ok` false with its code | `fr::unpublished` |
| A hotfix cycle whose tag is gone; `adoption` no object | `WorktreeError("git")`; read as no conflict, a line in `notes` | `fr::target`, `un::conflict_key` |
| `evaluation_write` or `retire` refuses; `data.superseded` no list, `../x` | `ok` false with the code; the close stands | `un::faults` |
| A wave with no story; none admitted. `--subject` `../x`, `W 1`, `W-é`, `*` | closes on round and verdict; `verify_ready` unmet. Exit 2 | `rt::examples`, `fr::refused` |

**5.2 Kill points and shared state.** Closures only through `closure_update`, the lock only through
`run_begin`. `admit_units` writes as `admit` does, which completes any prefix.

| Operation | Writes, in order | A kill after n | The next run |
|---|---|---|---|
| Descope | 1 `close_pull`, 2 closure, 3 worktree | 1: still rejected. 2: a worktree | 1: repeats. 2: the worktree stays until `survey-upkeep`'s repair `descoped_worktrees`; the story is in no unit list (`mg::descope_killed`) |
| A close | 1 decision, 2 evaluation, 3 closure, 4 evidence drop or `cycle_close` | `SV` 5.2. 3: closed | step 4 alone |

A story's closure against its `merge` decision (`mg::states`): `awaiting_merge` and none:
opened; open: waits; approved: runs; rejected: descoped; `descoped`: nothing.

**5.3 Destructive actions.** `mg::proofs` fails each proof in turn and sees nothing touched.
Closing a pull request is `close_pull`'s. A descoped story's worktree: the closure holds
`descoped`; `project.main_checkout(path)` is the root; `read_branch(path)` is the story's branch;
no `--force`.

**5.4 Text the unit reads but does not control.** All closed; nothing is granted: `data.superseded`
(`registers.retire` judges); `standing`'s `proven` (an existing entry); a wave id (a key of
`waves`); a hotfix cycle's id (`hotfix-` and a version of digits and dots, else `ValueError`).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3OPS-07` | 1 the surveys return and record each admitted, undelivered story (`un::readmit`); 2 re-admission: built; 3 `feature` passes them on: W6; 4 scenarios: the state half (`mg::merge`), the harness W3 | `left-for-builder`: "Built here: 1, 2, half of 4; remainder for W6: 3; W3: 4" |
| `P3REQ-07` | 1, 6 as above; 2 `gate plan --story` again (`un::gate_plan_again`); 3, 5: W6; 4 `survey.md`; `records/run.md` is S2a's (SB-F9) | `left-for-builder`, remainder W6, S2a |
| `AU-S2-07` | S3's pair: the command files state it once; `workflow-shape.md`: SB-F4 | `left-for-builder`, remainder: SB-F4, four other pairs |

`P3REQ-12`, `P3REQ-04`, `S4B-survey-2-1` and `D33-26` are `survey-upkeep`'s. Written here: SB-F1
(G5: D5); SB-F3 (W3: `wave-script.md` filters `!u.deferred`, false for every unit); SB-F4
(`close-out`: items 1 and 3 of `workflow-shape.md` become links); SB-F5, SB-F7 to SB-F9, as
cited.

## 7. Tests

A refusal test first shows the input accepted.

| Test | Proves | Break |
|---|---|---|
| `st::same_as_base`, `::rows_reach` | Row 1 at every step, the base's keys and values typed in the test (`RS` P14); a row module added to `FR/` runs for `story` | Apply the toolchain in `settle` |
| `fr::paths` | 3.1, 3.2: keys, types, exit on each path, against the schemas | Drop `units` on path B |
| `fr::wave`, `::wave_close` | Row 2. By hand: no round; failed; passed at another commit; at the head; verdict open; a story undelivered; descoped; no story | Close without the verdict |
| `fr::verify`, `::no_proven`, `::release`, `::unpublished`, `::maintain`, `::sweeps`, `::refused`, `::corrupt`, `::remedies` | Rows 4 to 6, 15; 5.1; M6, M8, M10; `RS` P9's `maintain` close | Close with no version; lock before the rows |
| `fr::target`, `::prefix_tie` | 3.5 by hand, the cycle opened as D3 says: the branch made at the tag; made again, the same; a `standard` cycle: `target_head`; the tag gone | Cut from the integration head |
| `un::readmit`, `::gate_plan_again`, `::examples`, `::evaluation`, `::faults`, `::retire`, `::conflict_key` | Row 3. `cycle_units` by hand: none; one; delivered; descoped; a `plan` story of a later wave; a fix story. `spikes_used`: 0, 1, another unit's. A wave's and a child story's evaluation, once; 5.1; D8: the key absent, `{}`, a conflict | Only this run's stories; swallow the refusal; read `delivery` for a conflict |
| `vd::close`, `::unmeasured`, `::blocked`, `::stages`, `::hold` | The verdict in each close of 3.2; a `trivial` cycle: `standing` complete closes `verify` and opens `release` with no review record, a failed check holds it; `VERDICT_ROWS`; `RS` P9's table by hand; `ctx.hold` | Close `spec` on the step record; close a plan at the cap; read the verdict on `trivial`; ignore `hold` |
| `mg::merge`, `::descope`, `::descope_killed`, `::states`, `::no_record`, `::proofs`, `::each` | Rows 7 (the digest), 8; 5.2's table; 5.3; in `maintain`, a `merge` each | Open `merge` again after `approve`; no digest |
| `rt::rows`, `::examples` | 3.6, the fixtures of `routes.toml`. Row 17 by hand: none admitted; one undelivered; all delivered; one descoped; a wave open; `release` absent, open, `stale`, `revise`, approved; a `trivial` cycle. D4: each route's tuple, `RS` P2's tie | `verify` while `release` is open |

The environment is the template's; the three cross tests give `bin/vsdd` and the hook runner what
`ORDER.md` 6.4 names.

## 8. Order of work, and what the builder returns

Before the start: on the trunk and passing, every unit of the After cell (`survey-plan`,
`survey-story`, `verdicts-rest`, `gate-wave`, `prelude`), with seam 3; this plan corrected for
what they built. Order, each step with its tests: (1) `st`, the story as a frame; (2) `un`, `vd`,
`mg`; (3) `fr`, `rt`; (4) the cross tests, the spec files, `python3 -B
rewrite/tools/spec_lint.py`. While working: `tests/unit/test_survey_build_*.py` and the test
files section 2 names; once, the whole suite (`--ignore-glob='tests/cross/*'`), waited for, and
`tools/check.py static`. Story-path code changes: the real story run is made from the worktree
before the unit lands. Return: the template's seven items; each existing test edited; section
2's hunks.

**Open questions.** None of this unit: the two for the user went with `survey-upkeep`.
