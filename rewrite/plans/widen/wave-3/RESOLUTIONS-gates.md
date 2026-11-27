# Resolutions: wave 3, gates group

What was decided on `REVIEW-gates.md` and written into the four plans (`gate-release`, `gate-sweep`,
`delivery-governed`, `team-harness`). The plans cite this file as `RG3`: section 2 for the promises
between units (Q1 to Q14), section 3 for the cross tests and for what crosses to other groups,
section 4 for what the planning close must write. A builder reads the Q items its plan names with
the plan: where a plan had no room, the full text of a late addition is here, as wave 2 did
(`../wave-2/RESOLUTIONS-gates.md`). Only the four plans and this file could be written:
`ORDER.md`, `../ORDER.md`, `paths.txt`, the plans of other groups and the ledger are the close's.
Every plan is under 28,000 bytes, in its eight sections. Paths are abbreviated as in `../ORDER.md`;
`SP` = `rewrite/spec`; `GR`, `GS`, `SW`, `K` = `G/gate_release.py`, `G/gate_sweep.py`, `G/sweeps`,
`G/checks`; `C` is a cycle id, `H` a measured commit.

"Fixed" means the four plans and this file now say it. Where another group's plan or the close
must also write something, the line says "carried:" and section 4 holds the text.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG3-gates-1 | fixed | Q1. `gate-release` 3.5 provides `GR.review_rounds(project, subject)` in P7's shape with `proven`, read from round entries in the cycle's `verify` closure, which the command writes when it answers a measured or served call. The subject is the verify unit's, `""`: what `survey-build` already passes and what `verdicts-rest` passes to `ROUND_SOURCES["release"]`. `needs`, `batches` and `holdout` follow the route (Q3) so that R7 asks for no review the route does not run. `gate-release` writes the seam test through the real `verdicts.verdict(root, "", workflow="verify")` and is cut After `verdicts-rest`. Carried: one observation about the `trivial` route (4.5) |
| WG3-gates-2 | fixed here; carried: `survey-build` | Q7. `delivery-governed` 3.2 and N7 state the exact call, with `digest=delivery.patch_id` and `dependencies=delivery.dependencies`, and its cross test runs approve-then-merge and a second wait through both units. The change itself is in `survey-build`'s plan (State group): its checkpoint reads `patch_id` and passes the digest; `mg::merge` asserts it |
| WG3-gates-3 | fixed here; carried: `survey-build` | Q8. One closer, `governed.close_pull`, with the proofs of `delivery-governed` 5.3. `survey-build`'s descope calls it and drops its own `host.find`/`host.close` calls and proofs |
| WG3-gates-4 | fixed | Q9. `delivery-governed` takes the hunk in `S/runs.py` itself: `run_set(..., cycle=None)`, default today's behaviour, with `nf::run_cycle`. N8 is no longer a need of `survey-build`. Carried: `survey-build`'s maintain checkpoint reads the run's cycle |
| WG3-gates-5 | fixed (default); needs-a-person for the other answer | Q12. One owner: a person pushes `hotfix/<version>` once (D38). `delivery-governed` D7 and 1.3 say so. Carried: `survey-build`'s 1.3 row and its hotfix opening show G-T's remedy. `delivery-governed`'s open question 1 (may the tool push it) stays with the user |
| WG3-gates-6 | fixed | Q2. `gate-release` and `standing` take the head from `GR._target`, which calls `survey-build`'s `worktrees.target_of(root, config, cycle)`; `X/test_survey_build__gate_release.py` is written by `gate-release` |
| WG3-gates-7 | fixed | Q5. One grammar for `commands.bench`: it names `{report}`. The sweep's row is `command_row("bench", "bench", due, shell=reports.shell("bench", "bench", "json"))`, judged by exit status; `perf.CHECK` is not reused. `gate-sweep` is cut After `gate-release`; sentence 3 of its spec section says it; GS-7 is gone |
| WG3-gates-8 | fixed here; carried: `survey-build` | Q6. `gate-sweep` provides `sweep_data` and a new `drop_run`, and Q6 states what the maintain checkpoint does with them. `survey-build`'s plan has no such row: the State group adds it, or the close names a later unit (4.2) |
| WG3-gates-9 | fixed | Q10. The kind follows the finding's owner through the `[[story-kind]]` rows, read, not retyped; a `holdout` finding is `fix`; an owner who builds no kind is not served, with a line, and the verdict stays blocked. `nf::kind_table` replaces `nf::docs_kind` |
| WG3-gates-10 | fixed | Q10. `delivery-governed` takes both hunks in `G/fixstories.py`: `kind=`, and a criterion from the finding's `expected`, else `title`, when it names no command; the regression-test criterion only for a kind with a red gate. G4B-5 is built here |
| WG3-gates-11 | fixed | Q14. `tests/team` stays out of `testpaths`; `next/pyproject.toml` and the `unit` job's line are not touched; the job `team` runs `pytest -q tests/team`; finding (c) is withdrawn; `tl:job` asserts it |
| WG3-gates-12 | fixed | Q13. `team-harness` is cut After `team-sync`. `make_team` never turns team use on by default; `team=True` writes A's record by `team-core`'s `clone_new`, sets `team.enabled` and runs the real `vsdd sync`; no test starts a run with team use on; `td:delivery` runs with team use off |
| WG3-gates-13 | fixed | `gate-release` D13 and 5.1 i: a reference run that fails or is killed fails `perf` with a finding (the base's last output line) and keeps nothing; only a name absent from a reference that ran is new and not judged. `perf::no_reference` asserts the failure |
| WG3-gates-14 | fixed | Q11. Decided now: `BL.PartRow.story_gate` (default true); the `mutation` part row sets it false; the release `mutation` row judges against the part. BL-1 is `fixed` |
| WG3-gates-15 | fixed here; carried: `survey-build` | Q3. `GR.required(route)` is the one home of the gate's part of what a route requires, and `GR.reviews(route)` of the review part the rounds use. `survey-build` reads them or is tied to them by `gate-release`'s cross test; its `baseline_parts` go (`--only` selects a check, never a row) |
| WG3-gates-16 | fixed | Q4, one form for both gates: an `--only <check>` call answers and records under `<subject>.<check>`; a call without `--only` under the subject, and for `gate release` that record's `passed` is `complete`. Each plan has the test that relays the forged pass through the real `step-results` and sees it blocked |
| WG3-gates-17 | fixed | Q4: `--only` on a check that is not due passes, names the reason and writes a record, in both gates. `gate-sweep`'s path N is gone. The sentence for `SP/topics/gates.md` is `gate-release`'s finding GR-8 |
| WG3-gates-18 | fixed | `delivery-governed`: no `deliver.record` is assumed (a wrapper found in `D/pr.py` at the cut hands `extra` on); `StoreCorrupt` is among `newfix`'s catches; the batch `merge` decision of `maintain` is struck from 3.2 and D1 and handed on as G4B-7 |
| WG3-gates-19 | fixed (default kept); needs-a-person for the other answer | The sweep still passes when `commands.audit` is unset, and Q6 makes the maintain report say `the dependency audit was not measured`. `gate-sweep`'s open question 2 asks the user whether an unset audit should fail the sweep |
| WG3-gates-20 | fixed | Q13. `harness.marker` builds the real `vsdd.hooks.model.Ctx`; `tr:who` checks the marker against its schema. Carried to the Rules group: the same defect in `U/state_fixtures.py::caller_marker` (4.5) |
| WG3-gates-21 | fixed | Q14: unwritability is provoked by a path whose parent is a regular file; no harness test reads the checkout's history; a clone's `PATH` holds the directory of `sys.executable`; P-TEAM-CI checks the three |
| WG3-gates-22 | fixed here; carried: the close | Q14: the two hunks of `ci.yml` in order, `team-sync`'s `git-floor` first; the remark about M1's facts is struck. Whether the close folds the two jobs into one is its call |
| WG3-gates-23 | fixed | `P3COV-04` part 7 goes to `close-out`, as a row of `gate_sweep.CHECKS`: `gate-release` 1.3 and 6 (the outcome text), `gate-sweep` 6 |
| WG3-gates-24 | fixed | `gate-release` D13: the reference is `<base12>.<16 hex of the command's SHA-256>.bench`, pruned with the base reports; `perf::worked_examples` runs a second reference after the command changes |
| WG3-gates-25 | fixed here; carried: the close | Each plan states its needs, its After and the paths it asks for; section 4 has them for `ORDER.md` section 6, `../ORDER.md` section 4 and `paths.txt` |

## 2. Promises between units

Each is coded against by the consumer; a promise of a unit built at the same time is imported
inside the function that calls it and stood in by a fixture in the consumer's own tests.

### Q1. The measured rounds of the `release` perimeter

`gate-release` to `verdicts-rest` (its `ROUND_SOURCES["release"]`, shipped in wave 2), `survey-build`
and `wf-verify`.

**A round** is one head measured by one run, as `gate-wave` 3.5 has it. The command (never the
worker: the worker's record is already merged, and the command can be stood in) writes it, by one
function `GR.record_round`, whenever it answers a measured or served call (paths E, F, G) and one
of two things holds at `H`: a required check is failed, or `GR.standing(root, C, head=H)` is
`complete`. While a required check is merely due (the baseline passed and the measured call has not
run) no entry is written: a round with `passed` false and no finding would count as a clean pass.

One `closure_update(root, C, "verify", "", ...)` sets `stages["gate-r<k>"] = {state: "done" |
"failed", sha, at, run, round, failed, needs, batches, findings, proven}`:

- An entry of this `run` with this `sha` is replaced under its number; else `k` is one more than
  the closure's entries and `round` one more than the run's; another run's entry is never
  rewritten (`gate-wave` 3.5).
- `state` is `done` when `complete`, else `failed`; `failed` lists the failed checks.
- `findings`: a failed round's first 8, each cut to `key`, `severity`, `category`, `scope`, `owner`,
  `location.path` and 80 characters of `title`, its other required strings `""`; when the record
  would pass its cap the oldest entries' findings are emptied first (`../wave-2/RESOLUTIONS-gates.md`
  P7).
- `proven`: `standing`'s ids when `done`, else `[]`.
- `needs`, `batches`: the rule below.

**`GR.review_rounds(project, subject) -> list[dict]`.** The entries of
`cycles.closure_find(project, "verify", subject)` by number, each `{run: str, round: int, sha: str,
passed: bool, findings: [finding], needs: {security: bool, ui: bool}, batches: int, holdout: {seed:
str, contracts: {<HS id>: [str]}}, proven: [str]}`; `passed` is `state == "done"`; `holdout` is
computed for the entry's `sha` by the rule below. `[]` when there is no closure. Only what
`closure_find` raises leaves it (`DecisionRefused("ambiguous_unit")` when two open cycles hold a
`verify` closure; a store error): `verdicts-rest` reads that as "no measured rounds".

**The subject** is the verify unit's, `""` in a single-repository project: `verdicts.verdict(project,
"", workflow="verify")` passes it, `survey-build` calls `gate_release.review_rounds(project, "")`,
and the command writes under the run's cycle `C` with subject `""`.

**`needs`, `batches`, `holdout`.** With `rev = GR.reviews(route)` (Q3) and `stories` the cycle's
delivered stories:

- `needs.security`: `"security" in rev` and, on route `bugfix`, `gate-wave` 3.2's rule holds (a
  story is `critical`, `high` or `security: true`).
- `needs.ui`: `"ui" in rev` and the `ui` row of `gate-release` 3.6 is due (`project.ui`, or a
  delivered story has `ui`).
- The sample is `gate-wave`'s rotation (its D9: the seed, must-pass scenarios never rotated out,
  `holdout.rotation`, batches of `holdout.batch`, its rule for a sample already scored), called
  through `gate-wave`'s own function with the subject `C` and the head, over the `active`
  scenarios whose contracts the delivered stories implement. Its signature is read at the cut; if
  it cannot be called without a wave id, that is a need returned for `gate-wave`'s file, never a
  second rotation. `batches` is the number of batches, 0 when `"scenarios" not in rev`; `holdout`
  is `{seed, contracts}` as `gate-wave` gives them, `contracts` `{}` with no batch.

A measured or served result carries, in `metrics`: `needs`, `holdout_batches` (the batches as lists
of scenario ids; `[]` on path G) and `holdout`, as `gate-wave`'s path E names them
(`SP/topics/holdout-findings.md`: the output of `vsdd gate release` carries `holdout`).

**When it cannot be written** (the rotation raises; a story or scenario file does not load;
`closure_update` is refused): path H, `the round could not be recorded: <cause>`. The evidence
record stands; the next call at that head is served and writes the round.

**Worked examples**, each a case of `rounds::examples` (route `standard` unless said):

| Case | `review_rounds` |
|---|---|
| `--only baseline` passes; `formal` is due | `[]` |
| Then the measured call passes | One entry: `round` 1, `passed` true, `proven` D12's ids |
| The same call again, served | Still one entry |
| The suite fails under `--only baseline` | One entry: `passed` false, `failed` `["baseline"]`, its findings |
| A fix story moves the head; both calls pass | A second entry, `round` 2 |
| Another run at that head | Its own entry, `round` 1; the first run's untouched |
| A failed round with 9 findings | 8 kept, each cut |
| `trivial`; `hotfix` with a `critical` story | `needs` both false, `batches` 0 |
| `bugfix` with a `high` story; with `medium` stories only | `security` true, `ui` false; both false |
| `standard`, `project.ui` true; no UI | Both true; `security` alone |
| 13 scenarios sampled, `holdout.batch` 12; route `hotfix` | `batches` 2; 0 |

**Tests** (`U/test_gate_release_rounds.py`). `rounds::examples`: break, write an entry while a
required check is still due; append always; `needs` without the route. `rounds::verdict`, the seam
test with `verdicts-rest`, through its real code: after a real failed round and a real passed one,
`verdicts.verdict(root, "", workflow="verify")` names no `no measured rounds` problem, the failed
round's findings are in its pass, and the same call with `review_rounds` returning `[]` has the
problem (break: return `[]`). `rounds::cannot_measure`: each case of "cannot be written", first
shown written with the cause absent.

### Q2. The delivery target of a cycle

`survey-build` 3.5 to `gate-release` (N6). `vsdd.state.worktrees.target_of(root, config, cycle:
dict) -> tuple[str, str]`: the branch a cycle's stories are delivered to, and its head: for a
hotfix cycle `hotfix/<version>`, made at the tag when absent; for any other cycle `target_head(root,
config)`'s answer; `WorktreeError` as `target_head` raises it.

`gate-release` reads the head in one place, `GR._target(root, config, cycle_read(root, C))`, used
by `measure` and by `standing(head="")`: `worktrees.target_of` when the module has it; when it has
not (the unit landed before `survey-build`), `target_head` for a cycle whose route and kind are not
`hotfix`, and for a hotfix cycle path B, `worktrees.target_of is not built` (`standing`: `ok`
false). It never measures the integration branch for a hotfix cycle.

Tests. `cli::hotfix_target`, with `target_of` stood in by a fixture that answers a local
`hotfix/1.0.1`: `sha` is that branch's head though the integration branch has moved on; with the
name absent and a hotfix cycle, path B; with it absent and a `standard` cycle, measured (break:
read `target_head` always). The cross test `X/test_survey_build__gate_release.py`, written by
`gate-release`: a hotfix cycle opened by the real `survey feature --severity critical`, a story
delivered to `hotfix/<v>`, then `gate release --only baseline`: `sha` is the hotfix branch's head
and the base an ancestor of it.

### Q3. What a route requires

One sentence of `SP/workflows/verify.md` ("Required checks by the cycle's route") has two halves.

- The gate's half is `gate-release`'s: `GR.ROUTES` and `GR.required(route) -> tuple[str, ...]`
  (its 3.3). `--only` selects a check, never a row, so a list of baseline rows a route keeps
  (`survey-build`'s `baseline_parts`) has no reader and goes.
- The review half, as far as the rounds need it: `GR.reviews(route) -> frozenset[str]`, a subset of
  `{"security", "ui", "scenarios"}`: `trivial` and `hotfix`, none; `bugfix`, `security` and
  `scenarios`; any other route, all three. It is a cell `reviews` of each `GR.ROUTES` row, with the
  default for a route that has no row.
- `survey-build`'s `surveys.verify.required_checks(route, kind, first_release).checks` (its 3.7,
  D4) names the steps a verify run launches. It reads `GR.required(route)` for `baseline` and
  `measured` and either reads `GR.reviews(route)` or keeps its own review steps; `gate-release`
  calls it nowhere. The cross test `X/test_survey_build__gate_release.py` ties the two: for each
  route of `SP/tables/routes.toml`, `security`, `ui-review` and `scenarios` are in `checks` exactly
  when `security`, `ui` and `scenarios` are in `GR.reviews(route)`.

### Q4. `--only`: its own subject, and a check that is not due

One rule for `vsdd gate release` and `vsdd gate sweep`; `S` is the gate's subject (`C`; `sweep`).

1. A call without `--only` answers and records under `S`. For `gate release` that record is the
   merged one and its `passed` is `standing`'s `complete` (every required check stands), not "no
   recorded check failed".
2. An `--only <check>` call answers under `S.<check>` (the result's `subject`; `evidence` names
   that record) and records `{gate, subject: "S.<check>", sha, passed, ...}` there, `passed` the
   selected check's outcome. `gate release` first merges the check into `C`'s record, which
   `standing` and a later full call read, then writes `{gate, subject, sha, passed, patch_id, base,
   route, flaky, checks: {<check>: ...}}` under `C.<check>`; path F writes that record when it is
   missing. `gate sweep` writes only the `sweep.<check>` record: the full sweep's record at that
   head is untouched. The scope's subject, and so every finding's key, stays `S`. A subject for
   which `S.<check>` is no safe path segment is refused, path B, with the store's line.
3. `--only` on a check with no due row passes: exit 0, `passed` true, the reason in
   `metrics.skipped`, and the record of 2.

Why: `step-results` accepts a relayed pass when the record at (subject, gate, commit) has `passed`
true (`R/step_results.py::_gate_blocks`) and wants a record for every relayed pass. Under 2 the
record of one check never matches a relayed pass of the whole gate.

Tests, through the real `step-results`. `gate-release`, `cli::relayed`: after `--only baseline`
alone on `standard`, a relayed `{gate: "release", subject: C, sha: H, passed: true}` is blocked
`gate_result_mismatch` and the same entry with subject `C.baseline` passes; after the measured call
both pass (break: record `--only` under `C`). `gate-sweep`, `cli::relayed_only`: a full sweep fails
at `H` (the audit exits 1), `--only spec` passes there; a relayed pass of `sweep` is blocked, of
`sweep.spec` passes. `cli::only_not_due`: `--only audit` with the command set measures; unset, exit
0, `skipped.audit`, a record under `sweep.audit` (break: no record).

For `SP/topics/gates.md`, which neither unit owns (`gate-release`'s GR-8): "`--only <check>` answers
and records under `<subject>.<check>`, so the record of one check never stands for the whole gate.
`--only` on a check that is not due passes, names the reason in `metrics.skipped` and writes that
record."

### Q5. A command that names `{report}`, and `commands.bench`

`gate-release` to `gate-sweep`, which is cut After it. `commands.bench` has one grammar: it names
`{report}`, unquoted; the gate puts the quoted path of a file of its own there. `gate release`
reads the file (its D13); `gate sweep` does not.

In `K/reports.py` (`gate-release`):

- `placed(scope, row, key, ext) -> Placed(shell, path, problem)`: `path` is
  `<root>/.factory/local/tmp/<job key>.<row>.<ext>`, the key through `safe_segment`; `shell` is
  `commands.<key>` with each `mutation.PLACEHOLDER` replaced by `shlex.quote(path)`; an old regular
  file at `path` is unlinked; `problem` is `""`, or the line below when the command does not name
  the placeholder, and then `shell` is `""`.
- `shell(row, key, ext) -> Callable[[Scope], str]`, for `command_row(shell=)`: it returns
  `placed(scope, row, key, ext).shell` and raises `ValueError(problem)` when there is one.
- The line, `wave-checks`' text: `<row>: commands.<key> does not name {report}: put {report},
  unquoted, where the command takes the path of its report`. Its remedy is run in `gate-release`'s
  `rows::cannot_measure` and `gate-sweep`'s `rows::bench_grammar`.

In `K/__init__.py` (`wave-checks`'; the hunk is `gate-release`'s): `command_row(check, key, due, *,
category="integration", owner="implementer", shell=None) -> TJ.Check`. With the defaults it is as
built. The failing-command finding takes `category` and `owner`. With `shell`, the command text is
`shell(scope)` instead of `commands.<key>` (`fuzz`: `{seconds}` becomes `limits.fuzz_seconds`), and
a `ValueError` it raises fails the row: one failure and one finding with the error's text, nothing
run. `K/ui.py` and `K/fidelity.py` are unchanged; no test of `wave-checks` changes.

`gate-sweep`: `SW/commands.py::BENCH = checks.command_row("bench", "bench", due,
shell=reports.shell("bench", "bench", "json"))`, due when `commands.bench` is set, judged by exit
status. Never `perf.CHECK`: a sweep's scope has `base == head`, so it would compare a run with
itself. Cases of `rows::bench_grammar`: `cp <a file the test wrote> {report}` passes, the file is at
the placed path and `bench.read` reads it; `true` fails with the line above, nothing ran, and no
file named `{report}` is in the integration worktree; unset, skipped. Break: hand `sh` the
configured text unchanged.

### Q6. Sweep data, and the `maintain` checkpoint

`gate-sweep` 3.3 to `delivery-governed` (N9) and to `survey-build`'s maintain checkpoint. `ED` is
`.factory/local/evidence/sweep`.

- `vsdd.gates.gate_sweep.sweep_data(project, run: str) -> list[dict]`: for each check the run's
  latest sweep measured, in table order, `{sweep: <check>, findings, fixable, run, sha, truncated}`,
  valid against `sweep-data`, read from `ED/data/<run>/<check>.json`; `[]` when there is none. A
  check that was skipped or that crashed has no entry. It raises `StoreRefused("unsafe_id")` for an
  unsafe run id and `StoreCorrupt` for a file that does not parse or fails the schema; nothing
  else. (`data::paths`.)
- `vsdd.gates.gate_sweep.drop_run(project, run: str) -> None`: removes the run's data: each regular
  file `<name>.json` in `ED/data/<run>/` whose name is one of `DESIGN_CHECKS`, then the directory
  by `rmdir`. The proof first: the path is built from `safe_segment(run)` (else
  `StoreRefused("unsafe_id")`); the directory is a real directory, no symbolic link, directly under
  `ED/data`. Anything else found in it stays, and then the directory stays. Absent: nothing. The
  records, logs and outputs beside them (`sweep.<sha12>.*`, also under `sweep.<check>`) stay: the
  next sweep of that head replaces them (GS-6). `data::drop_proof`: a symbolic link at the place, a
  stray file, another run's directory: all stay (break: `shutil.rmtree`).
- What the checkpoint does (GS-1), as one row of `survey-build`'s checkpoint table that serves
  `maintain`: (1) the report, `closure(c, "maintain")["report"]`, takes the findings and `fixable`
  of `sweep_data(root, run)` beside the step records', and says `the dependency audit was not
  measured` when no entry is `audit`; (2) a finding of the triage step's record (`security-review`,
  on the audit output) of severity `critical` whose key is in no `fixable` list opens a `finding`
  decision (`SP/workflows/maintain.md`, "Fix stories, cycle, ends"); (3) after the report is
  written, `drop_run(root, run)`. `story new-fix --maintain` runs before the checkpoint.
- A question for the user (`gate-sweep`'s open question 2): with `commands.audit` unset the sweep
  passes with no audit and the triage step never runs. Built: it passes, and the report says so.
  Should an unset audit fail the sweep?

### Q7. The `merge` decision and its digest

`delivery-governed` 3.2 and `survey-build`'s checkpoint. A wait leaves in the story closure's
`delivery`, by one `closure_update`: `state` `awaiting_merge`, `needs_person`, `detail`, `run`, `at`,
`head`, `patch_id`, `dependencies`, `pr`. When the last `delivery.state` is `awaiting_merge` and no
`merge.<story>` was approved after `delivery.at`, the checkpoint opens, through
`FR.packet.open_unit_decision(..., digest=, dependencies=)`:

`decisions.decision_open(root, cycle=<cycle>, kind="merge", subject=<story>, packet=<text>,
digest=delivery["patch_id"], dependencies=tuple(delivery["dependencies"]))`

Delivery answers a bound need (`configured`, `protected_path`, a dependency change it cannot list)
only by `merge.<story>@<cycle>` stored `approved` whose `digest` is the story's patch id now. An
empty stored digest answers nothing (`merge.<story> was approved for another patch`): opened
without the digest, a person is asked without end. `survey-build`'s `mg::merge` asserts the stored
digest. `X/test_survey_build__delivery_governed.py` (`delivery-governed`'s): a wait, the real
checkpoint, `decide merge.<s> approve`, the next `story deliver` answers `merged`; with one more
commit before it, the delivery waits again and the checkpoint opens the decision with the new
digest; a `reject`, the real survey, `close_pull` (Q8).

No delivery state `refused` carries `needs_person` any more (`delivery-governed` 3.7).

### Q8. Closing a descoped story's pull request

`delivery-governed` 3.3 to `survey-build`. `vsdd.delivery.governed.close_pull(root, cycle, story) ->
dict`: `{ok, state, pr, error}`, one builder, never raising. `ok` true: `closed`; `none` (no pull
request; local mode); `already` (found closed). `ok` false: `kept` (found merged, or a proof
fails); `failed` (`HostError`, `GitError`, the remote not `.ok`). It closes only when the closure
has no `merged_sha`; a decision `<kind>.<story>` of the cycle is stored `rejected` (`reject` and
`descope` both store that status); the pull request is open, its head `branch_name(config, story)`,
its base `delivery.branch`, its body holding the story's trailer line.

`survey-build`'s descope calls it as its first write and keeps no host call or proof of its own;
`kept` or `failed` leaves the story as it was, with `error` in the survey's notes.
`X/test_delivery_governed__survey_build.py` is `survey-build`'s.

### Q9. `run_set(cycle=)`

`S/runs.py`, one hunk, `delivery-governed`'s (no unit of the wave owns the file): `run_set(project,
run_id, *, agents=None, amendment=None, request=None, cycle=None) -> dict`. With `cycle=None`
nothing changes. With a string, under the same `flush.lock` and after `run_require`: the record's
`cycle` must be `""` or `_standing`, or already this value, and the value must pass `safe_segment`;
else `StoreRefused("run_cycle", ...)` (`unsafe_id` for the segment) and nothing is written. Whether
the cycle is open is the caller's to know: `newfix` has just opened or joined it. A keyword whose
default is today's behaviour: the story-path rule allows it, and `U/test_state_runs.py` holds the
function, unedited.

`nf::run_cycle`: `""` to a maintenance cycle; `_standing` to it; the same value again, unchanged;
a run of another cycle, refused, the record as it was; `../x`, `unsafe_id`. Break: set the cycle
without reading the current one.

Inside the wave: `survey-build`'s `maintain` checkpoint reads the cycle from the run record
(`runs.run_read(root, run)["cycle"]`), not the one its survey picked.

### Q10. A fix story's kind and criterion

`G/fixstories.py` (`gate-wave`'s, closed in wave 2), two hunks, `delivery-governed`'s:

1. `fix_units(root, *, cycle, run, origin, groups, criticality, kind="fix")`: `kind` goes to the
   story's frontmatter where the literal `fix` stood. `newfix` calls it once a kind, in the order
   of the `[[story-kind]]` rows.
2. The criterion of a finding (`gate-wave` D8 writes "`<command>` passes on the integration head"
   and writes the story only when `check_text` returns nothing): as built for a finding that names
   a command; else the finding's `expected`, else its `title`, on one line. The last criterion,
   the regression test, is written only for a kind whose row has `red_gate` true.

With the defaults `gate-wave`'s own stories are byte for byte as before: its `fix::*` tests hold
them, unedited.

The kind (`newfix.kind_of(finding) -> str | None`), from the `[[story-kind]]` rows of
`policy.load("artifacts")`, never retyped: `fix` for a finding of category `holdout`
(`SP/topics/holdout-findings.md`: answered by a fix story, not routed on `owner`) and for an owner
the `fix` row names (`tests_agent` or `implement_agent`); else the one row whose `implement_agent`
is the owner; else `None`. A finding with no kind is not served: the line `finding <key>: owner <o>
builds no story kind: a person decides`, and it stays blocking in the verdict; when nothing is
served the command answers `ok` false (`delivery-governed` 3.5).

`nf::kind_table`, over the shipped table and every owner of `finding.schema.json`:

| Owner | Kind |
|---|---|
| `implementer`, `test-writer` | `fix` |
| `technical-writer` | `docs` |
| `devops` | `chore` |
| `verifier` | `harness` |
| `product-owner`, `architect`, `ux-designer`, `story-writer`, `codebase-analyzer`, `demo-recorder` | not served |
| `product-owner`, category `holdout` | `fix` |

`feature`, `port` and `facade` are never written. The test loads the table, so a row added for a
new agent changes the answer with no code. Break: `docs` for `technical-writer`, else `fix`.

`nf::criteria`: `expected` "the proof of VP-012 passes" gives that text; `expected` `""` gives the
`title`; a `harness` story has no regression-test criterion and a `fix` story has one; each
written story passes `check_text`. Break: an empty command in the criterion.

`SP/commands/story-new-fix.md` (`delivery-governed`'s own file) gains the rule; the sentence of
`SP/workflows/verify.md`, "a `harness` story that the verifier builds", then holds.

### Q11. The baseline's `mutation` part

`G/baseline.py` (`baseline`'s, wave 2), two hunks, `gate-release`'s (BL-1):

1. `PartRow(name, command, report, measure, story_gate: bool = True)`. Where the green gate lists
   the parts it takes at a story's base (`baseline` D3: every part that can rise under today's
   configuration; in `BL` or in `GL._baseline_prepare`, read at the cut), a row whose `story_gate`
   is false is left out. If that place is in `G/gatelib.py`, it is one changed condition of
   story-path code, held by `baseline`'s `grn::takes_at_base` and `grn::no_baseline_unchanged`,
   unedited.
2. One row at the end of `PARTS`: `baseline_part.ROW` (`K/baseline_part.py`), a `PartRow` named
   `mutation` with `story_gate=False`, so that only `gate ingest` and `survey-build`'s
   `baseline_take` (its D6) take it. It runs `mutation.CHECK.commands(scope)` in the tree `BL.take`
   gives and reads `mutation.scores`. Mode `ids`, one identity `<module> <detected>/<valid>` for
   each module under its kill rate; `exit` on `mutation.Unmeasured`; `none` when
   `commands.mutation` is empty.

The release table's `mutation` row is `release_rows.MUTATION`: `mutation.CHECK`'s `due` and
`commands`, its `judge` wrapped. With a baseline (`BL.load`) whose `mutation` part is in `ids`, a
failing module whose identity the part holds is inherited: `judge_findings(part, ...)` leaves only
the new ones failing. With the part in `exit` or `none`, with no baseline, and on `BaselineError`,
`wave-checks`' judgment stands.

Why now: `baseline`'s D3 already takes every part that can rise in the green gate, so without the
field the builder could add no row, and the release baseline would block a brownfield project on
inherited kill rates, against `SP/commands/gate-release.md` ("only what is new blocks").

Tests (`U/test_gate_release_part.py`). `part::mutation_part`, through a real `gate ingest`: `ids`
with the identities of the modules under their rate; `exit` when the tool fails; `none` with no
command. `part::never_in_green`: after that ingest a green gate at a story's base runs no mutation
command and leaves the part as it was (break: `story_gate=True`). `part::inherited`: the part holds
`core 3/10`; release measures `core 3/10`, passes; `core 2/10`, fails as new; `util 1/4`, not in
the part, fails; with no baseline both fail (break: skip the part).

### Q12. Who puts `hotfix/<version>` on the remote

A person, once (D38: the tool pushes no target branch; T-NEVER). `survey-build`'s `target_of` makes
the branch locally at the tag. In `pr` mode `delivery-governed`'s `governed.remote_target(root,
remote, target)` refuses a delivery while the remote lacks the branch, with G-T: `<target> is not on
<remote>: a person pushes it once (git push <remote> <target>), then run the story again`
(`gp::hotfix_remote` runs that command and delivers). `survey-build`'s hotfix opening shows the same
remedy in `pr` mode, so the person pushes before the first delivery; its 1.3 row that hands
"publishing `hotfix/<v>`" to `delivery-governed` becomes "a person (D38)". A "yes" to
`delivery-governed`'s open question 1 moves one plain push into `remote_target` and changes D38.

### Q13. The harness beside `team-sync`, `team-core` and `origin-verdict`

`team-harness` is cut After `team-sync`. With team use on, `team-sync` makes `commits.flush` fail
before staging in a clone with no record (M-NOREC) and lets no survey start a run until claims
exist (M-CLAIMS, its D5).

- `make_team(team=False)`, the default, never sets `team.enabled`: A flushes and pushes as one
  clone, B is a plain clone mounted by `vsdd init --label`. `Team.require_records()` raises
  `HarnessError("no_record")`, naming the clone and `make_team(team=True)`.
- `make_team(team=True)`, after A's first flush and push and before B is cloned: (1) A's record by
  `team-core`'s public writer, `clone.clone_new(a.root, how="switched", label="clone-a",
  remote_head=<the pushed head of the state branch>)`; T-SWITCH's own rows and refusals stay
  `team-claims`'. (2) `team.enabled = true` by `set_keys`. (3) The real `vsdd sync` as a person in
  A, which flushes with the clone's trailers and pushes: its answer must be `ok` with state
  `synced`, else `HarnessError("sync_failed")` carrying the answer. Then B's `vsdd init --label
  clone-b` joins through the preflight, with its record, and `require_records()` passes.
- No harness test starts a run with team use on; `td:delivery`, a real `story deliver` from A,
  runs with `team=False`.
- `tc:joined` proves the order: with `team=True`, A commits a state file, `commits.flush` does not
  answer `failed`, and `vsdd sync` ends `synced`; in a team built with step 1 left out, the same
  flush fails with M-NOREC. Break: set `team.enabled` before the record.
- `harness.marker(clone, *, session, agent_type)` builds the real `vsdd.hooks.model.Ctx(payload,
  env, mode, root)`, as `H/main.py` does, from a payload with `session_id`, `agent_id`,
  `agent_type` and `cwd`, and gives it to `caller.write_marker`. When `origin-verdict` lands,
  `Ctx.__init__` sets `origin = None` and `write_marker` reads `ctx.origin`; a context object with
  four attributes would raise `AttributeError`. `tr:who` checks the marker against
  `caller-marker.schema.json`.

### Q14. `tests/team`, the job `team`, and its Linux leg

- `tests/team` is not added to `testpaths` (`next/pyproject.toml` is seam 1's alone,
  `../SHARED-FILES.md`, row "Cross tests"), so no other unit's whole-suite run
  (`../ORCHESTRATION.md` 3, a bare `pytest`) meets an sshd, a loopback bind, a push race or the
  long history. It is run by `pytest -q tests/team`: the builder's own run, and the job `team`.
  `team-sync` does the same for `tests/gitfloor`; `ci`'s T7 allows a job that runs a directory
  outside `testpaths`. The `unit` job's line is not edited. `tl:job`: `tests/team` is no entry of
  `testpaths` and exactly one job names it (break: add it to `testpaths`).
- `next/.github/workflows/ci.yml`, below the marker, two hunks of this wave in landing order:
  `team-sync`'s job `git-floor` (`ubuntu:22.04`, `tests/gitfloor`), then `team-harness`'s job
  `team` (its 3.6). M1's fact tests run in `git-floor`, not in `team`.
- The Linux leg of `team` runs as root in `ubuntu:22.04`, and `actions/checkout` runs before git is
  installed. Three rules follow for every test under `tests/team`: (1) none provokes a failure by a
  file mode, which root ignores: an unwritable place is a path whose parent is a regular file
  (`tg:cannot_record`, `flush_failed`); (2) none reads the checkout's own git history: the tree
  has no `.git`, and every repository is made under `tmp_path`; (3) a clone's closed `PATH` holds
  the directory of `sys.executable`, so a product command a clone starts finds the Python the
  suite runs on (`tr:env`).
- P-TEAM-CI, the first run of the job on GitHub, made by the orchestrating session, shows what was
  read and not run: an empty `container` runs a leg on the runner; `actions/checkout` works in a
  container without git; sshd starts as root with `/run/sshd`; and rules 1 to 3 hold.

## 3. Cross tests, and what crosses to other groups

| File | Written by | Holds |
|---|---|---|
| `X/test_survey_build__gate_release.py` | `gate-release` | Q2, Q3 |
| `X/test_gate_release__survey_build.py` | `survey-build` | Q1: `review_rounds(project, "")`, `proven` |
| `X/test_survey_build__delivery_governed.py` | `delivery-governed` | Q7, Q8 |
| `X/test_delivery_governed__survey_build.py` | `survey-build` | Q8; the closure keys of Q7 |
| `X/test_gate_sweep__delivery_governed.py` | `delivery-governed` | Q6: `sweep_data` |
| `X/test_gate_sweep__survey_build.py` | `survey-build` | Q6: `sweep_data`, `drop_run` |

Inside the group nothing needs a cross test: `gate-sweep` comes After `gate-release` (Q5), and
`gate-release`'s seam with `verdicts-rest` (wave 2) is its own `rounds::verdict`.

**Provided to other groups.**

- `gate-release`: `GR.review_rounds(project, subject) -> list[dict]` and `GR.standing(project,
  cycle, *, head="") -> dict` (its 3.5), `GR.required(route)`, `GR.reviews(route)` to
  `survey-build`, `verdicts-rest`, `release`, `wf-verify`; `findings` with owners to
  `delivery-governed`; the row table (its 3.3) to `flags-jobs`.
- `gate-sweep`: Q6 to `survey-build`; its row table (3.4) and result (3.2) to `flags-jobs`,
  `wf-maintain`.
- `delivery-governed`: the closure keys and the decision of Q7, `close_pull` (Q8), `run_set(cycle=)`
  (Q9) to `survey-build` and `story-rest`; `vsdd story new-fix` to the `wf-*` units of wave 4;
  `governed.measure` to `release`.
- `team-harness`: `tests.team.harness` and `tests.team.remote` to `proof-team` and the team units
  of waves 4 to 6.

**Needed of other groups.**

- Of `survey-build`: `worktrees.target_of(root, config, cycle) -> tuple[str, str]` (Q2);
  `surveys.verify.required_checks(route, kind, first_release).checks` in step with `GR.reviews`
  (Q3); the `merge` decision opened with its digest (Q7); `close_pull` called by the descope (Q8);
  the maintain checkpoint row of Q6; the hotfix remedy of Q12.
- Of `team-sync`: `vsdd sync`, and the flush as its 3.2 gives it (Q13); its `git-floor` hunk first
  in `ci.yml` (Q14).
- Of `team-core`: `clone.clone_new(project, *, how, label, remote_head)` (Q13).
- Of `origin-verdict`: `Ctx.origin` set in `Ctx.__init__` (Q13).

## 4. For the planning close

### 4.1 `ORDER.md` of this wave, section 6: needs inside the wave

| Consumer | Needs, of whom | How |
|---|---|---|
| `gate-release` | `worktrees.target_of` (Q2); the tie of Q3: of `survey-build` | Promise; `X/test_survey_build__gate_release.py` |
| `survey-build` | `review_rounds`, `standing`, `GR.required`, `GR.reviews` (Q1, Q3): of `gate-release` | Promise; `X/test_gate_release__survey_build.py` |
| `gate-sweep` | `reports.shell`, `command_row(shell=)` (Q5): of `gate-release` | After |
| `delivery-governed` | `sweep_data` (Q6): of `gate-sweep` | Promise; `X/test_gate_sweep__delivery_governed.py` |
| `survey-build` | `sweep_data`, `drop_run` (Q6): of `gate-sweep` | Promise; `X/test_gate_sweep__survey_build.py` |
| `delivery-governed` | The `merge` decision with its digest (Q7): of `survey-build` | Promise; `X/test_survey_build__delivery_governed.py` |
| `survey-build` | The closure keys of Q7, `close_pull` (Q8), the run's cycle (Q9): of `delivery-governed` | Promise; `X/test_delivery_governed__survey_build.py` |
| `team-harness` | `vsdd sync`, the flush of a team clone (Q13): of `team-sync` | After |

### 4.2 Carried to the State group (`survey-build`)

Each is a change in `survey-build`'s plan that this group could not make:

1. The checkpoint reads `delivery.patch_id` and opens `merge.<s>` with `digest=` and
   `dependencies=` (Q7); `mg::merge` asserts the digest. A blocker until it is written.
2. The descope calls `governed.close_pull` and drops its own closer and proofs (Q8).
3. A maintain checkpoint row does Q6's three things. If the close keeps it out of wave 3, GS-1
   goes to `wf-maintain` (4) and the maintain report says that the measured sweeps are not read.
4. `required_checks` reads `GR.required(route)` and agrees with `GR.reviews(route)`;
   `baseline_parts` leaves `config.frame` (Q3).
5. The hotfix opening shows G-T's remedy in `pr` mode, and the 1.3 row "publishing `hotfix/<v>`"
   names a person (Q12).
6. The maintain checkpoint reads the run's cycle from the run record (Q9).
7. A cycle's close drops the evidence subjects `C` and `C.<check>` for each of
   `GR.DESIGN_CHECKS` (Q4).

### 4.3 `../ORDER.md` section 4: After

- `gate-release`: gains `config-set`, `verdicts-rest`.
- `gate-sweep`: gains `gate-plan`, `wave-checks`, `config-set`, `gate-release`.
- `delivery-governed`: gains `gate-wave`, `verdicts-rest`, `cycles`, `team-core`, `schemas`.
- `team-harness`: gains `ci`, `config-set`, `team-sync`.

Inside the group the one order is `gate-release` before `gate-sweep`. `delivery-governed` may be
cut in two (governed delivery; `story new-fix`), which share only `D/__init__.py`. It changes
story-path code and is run through the real story run from its worktree before it lands.

### 4.4 `paths.txt`

| Unit | Owns | Hunks in files of other units |
|---|---|---|
| `gate-release` | `G/gate_release.py`, `G/cmd_gate_release.py`, `G/checks/{reports,traceability,scan,properties,formal,bench,perf,release_rows,baseline_part}.py`, `U/release_project.py`, `U/test_gate_release_*.py`, `X/test_survey_build__gate_release.py`, `SP/commands/gate-release.md` | `G/checks/__init__.py`: `command_row`'s three keywords (Q5). `G/baseline.py`: the field `PartRow.story_gate` with its reader; the row `mutation` at the end of `PARTS` (Q11). `G/gatelib.py`: one condition, only if the reader is there (Q11). `TH/cases/ordinary-commands.toml`: `gate-release-1`, `gate-release-2` |
| `gate-sweep` | `G/gate_sweep.py`, `G/cmd_gate_sweep.py`, `G/sweeps/*.py`, `U/sweep_project.py`, `U/test_gate_sweep_*.py`, `SP/commands/gate-sweep.md` | `TH/cases/ordinary-commands.toml`: `gate-sweep-1`, `gate-sweep-2` |
| `delivery-governed` | `D/` (new: `governed.py`, `dependencies.py`, `newfix.py`, `cmd_story_new_fix.py`; changed: `deliver.py`, `checks.py`, `pr.py`, `__init__.py`), `U/delivery_governed_{fixtures,oracle}.py`, `U/test_delivery_governed_*.py`, `X/test_survey_build__delivery_governed.py`, `X/test_gate_sweep__delivery_governed.py`, `SP/topics/governed-delivery.md`, `SP/commands/story-new-fix.md` | `G/fixstories.py`: the keyword `kind`; the criterion and the regression-test rule (Q10). `S/runs.py`: `run_set`'s keyword `cycle` (Q9). `U/test_delivery_checks.py`: `test_needs_person_three_kinds_refuse` becomes `..._wait`. `delivery-pr`'s `tf::refusals`: the case "a person needed" goes |
| `team-harness` | `next/tests/team/*`, `next/tests/lint/test_team_harness_*.py` | `next/.github/workflows/ci.yml`: the job `team`, after `team-sync`'s `git-floor` (Q14). `SP/packaging/proof-team.md`: five sentences. Not `next/pyproject.toml` |

The story-path statements this group changes, for section 1 of `ORDER.md`: `delivery-governed`'s
in `D/deliver.py` and `D/checks.py` (its section 2, with the tests that hold them);
`S/runs.py::run_set`, a keyword with today's default, held by `U/test_state_runs.py` (Q9); the one
condition of Q11 if it lies in `G/gatelib.py`.

### 4.5 Carried elsewhere, and questions

- **To the State group and `verdicts-rest`'s owner.** Route `trivial` requires the baseline only,
  so a verify run launches no review, while R7 of `verdicts-rest` 3.3 asks a record of the
  perimeter's first method (`review-system`) on every passed round. As planned a `trivial` cycle's
  release verdict cannot converge. Q1 does not settle it: it concerns what a route launches, not
  the rounds.
- **To the Rules group (`origin-verdict`).** `U/state_fixtures.py::caller_marker` at the trunk
  builds a context object with four attributes and calls `write_marker`; many builders use it.
  `write_marker` reading `ctx.origin` breaks it as it would have broken `harness.marker`. Either
  `write_marker` reads `getattr(ctx, "origin", None)`, or `origin-verdict` names the fixture's hunk.
- **Spec sentences for packages outside the group.** `SP/topics/gates.md`: Q4's two sentences
  (GR-8). `SP/workflows/maintain.md`: "(when service clones exist)" becomes "(when
  `commands.fidelity` is set)" (GS-1). `SP/packaging/ci.md` and `tests-python.md`: `team-harness`'s
  findings (a) and (d). `SP/tables/decision-kinds.toml`: the batch `merge` decision of `maintain`
  has no builder (G4B-7).
- **For the user.** (1) `delivery-governed`, open question 1: in `pr` mode, may the tool put
  `hotfix/<version>` on the remote? Default built: no, a person pushes it once (Q12). (2)
  `gate-sweep`, open question 2: should a sweep with `commands.audit` unset fail? Default built: it
  passes and the maintain report says no audit was measured (Q6). The plans' other open questions
  are unchanged: `gate-release` 1 and 2 (a budget file; coverage floors), `gate-sweep` 1 (an audit
  report format), `delivery-governed` 2 (version ranges).
- **Probes.** P-TEAM-CI (Q14); `delivery-governed`'s open question 3 (`gh pr close`), with
  `delivery-pr`'s P-GH.
