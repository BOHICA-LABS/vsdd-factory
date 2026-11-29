# Unit plan: gate-wave (wave 2; package G6a, built with `wave-checks`)

Brief: `rewrite/spec/packages/G6a.md`. Spec (`SP` = `rewrite/spec`): `SP/commands/gate-wave.md`
(G6a's one file); `SP/topics/{gates,long-commands,waves,worktrees,convergence,holdout-findings,
wave-script}.md`, `SP/workflows/wave.md`, `SP/records/{evidence,closure,baseline}.md`. Base: trunk
`f8db295b` with seam 1 (`49c010cb`), not the checkout's uncommitted files. Builds on
`rewrite/plans/step-4/gates.md`, `step-3/jobs.md`. After `catalogue` (its 3.2); above seam 2 (P1).
P<n>: a promise, in section 2 of `RG` (`RESOLUTIONS-gates.md`, beside this plan).

`P` = `next/plugins/vsdd-factory`; `G`, `S`, `D` = `P/py/vsdd/{gates,state,delivery}`; `U`, `X` =
`next/tests/{unit,cross}`; `<x>::<n>` = `test_<n>` in `U/test_gate_wave_<x>.py`. `W` is the wave id, `H`
the integration head, `IT` `.worktrees/_integration`.

## 1. Scope

**1.1 Built.** `vsdd gate wave --wave <id> [--settle] --run <id>` as one job. The command refuses,
settles, lists `pending`, serves a passing record and adds stories, `needs`, the rotation sample and
fix units. The worker sets `IT` to `H` under the delivery lock, measures a check table (`build`,
`suite`, `lint`; other units add rows), trees side by side, and writes evidence, the diff patch and the
wave closure's gate round.

**1.2 Already there.** Nothing of G6a. Read at the base: the schema `wave-gate-data`, 23 keys, all
required; `measure = ["gate"]` in `walls.toml` (the clerk); nothing writes a wave closure.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| Mutation, clone fidelity, UI; the `flags` check | `wave-checks` (2, After this unit), `flags-jobs` (4): rows by 3.3 | `metrics.skipped`: `not built yet` (3.2) |
| `--repo`, a hub | `hub-state` (4) | Exit 2 (`cli::hub_refused`) |
| Hand commits, a story another clone holds; `evidence.wave_demo` | `hand-commits`, `team-delivery` (6); `wf-wave` (4) | Not read |
| The baseline comparison, the flaky rerun | `baseline` (2), N2 | Every failure counts; the result says so (`job::baseline_not_built`) |
| Moving stories; a wave's scenarios | `gate-plan` (2), N1 | Not attempted (`settle::schedule_missing`, `rot::schedule_missing`) |
| The wave's survey and checkpoint (which closes it), descoping, route row 17 | `survey-build` (3) | The closure stays `open`; a story with a `rejected` decision stays `pending` (`settle::rejected_pending`) |
| `story new-fix`; holdout findings, the evaluation file | `delivery-governed` (3), by 3.4; `verdicts-rest` (2) | The gate gives ids, seed, contracts |

**1.4 Ordinary use.** Through `dispatch.main`, N1 stood in where a row settles or passes.

| # | Row (the file that leads to it) | Result | Test |
|---|---|---|---|
| 1 | `gate wave --wave W --run R --settle --wait 540 --json`, all delivered, checks pass (`wave-script.md`) | exit 0, `passed`, every key | `cli::pass` |
| 2 | The same with `--wait 0`, then again (`long-commands.md`) | pending, then the result | `cli::pending_then_result` |
| 3 | Again on the same head (a resumed run) | the record's result; one suite run | `cli::cached` |
| 4 | Round 2, no `--settle`, after a fix moved the head | a second round entry | `job::rounds` |
| 5 | A failing suite | exit 1, findings `judge()` blocks, admitted `fix_units` | `fix::failed_gate_units` |
| 6 | A story not delivered | `pending` names it; nothing measured | `settle::pending_blocks` |
| 7 | `--settle`, a story waiting on a decision | moved; the wave measured without it | `settle::moves_waiting` |
| 8 | The route once the last story is delivered, the gate passed, the lock released | `wave` | `cli::route_after_gate` |
| 9 | Refused: `--repo x`; a hub; `--only x` | exit 2, the gate shape | `cli::hub_refused`, `::no_only` |
| 10 | Refused: a wave unknown, closed or not open; a run unknown or ended | exit 1, `ok` false | `cli::wave_refusals`, `::run_refusals` |

No corpus: the unit reads no shell text.

## 2. Files

**New.** `G/gate_wave.py`, `G/cmd_gate_wave.py`, `G/treejob.py`, `G/treejob_lanes.py` (a script with
no `vsdd` import), `G/fixstories.py`. `U/wave_project.py`, `U/test_gate_wave_{cli,settle,rot,job,tree,fix}.py`,
`X/test_gate_plan__gate_wave.py`, `X/test_baseline__gate_wave.py`.

**Extended.** None, and no existing test. **Generated.** None: no schema is edited.

**Spec file.** `SP/commands/gate-wave.md` gains D2 to D12 as sentences, and that nothing is measured
while a story is pending. Stale elsewhere, each a finding with its replacement: `SP/topics/gates.md`,
"the checks in parallel inside the tool" (D3); `SP/records/closure.md`, "its stories and its gate
rounds" ("its gate rounds, `stages.gate-r<k>`, each with its stories").

**Not touched.** Every other file of `G/`, `S/`, `D/`; the schemas; `U/story_ready.py`,
`U/gate_project.py`. `G/checks/` is `wave-checks`'.

**Test support.** `U/wave_project.py`, on `gate_project.make_project`: `make(tmp_path, stories,
wave="W-01", deps=None)` sets `waves` by `closure_update`, writes the story files (`id`, `title`
quoted; flat lines) and admits them; `deliver(ns, story, files)` merges the story branch into the
integration branch and sets `delivery.merged_sha` by `closure_update`; `scenarios`; `schedule_stub`,
`baseline_stub` (`sys.modules`); `job_context`. No record JSON by hand; fixtures are tracked.

## 3. Interfaces this unit provides

**3.1 The command and `measure`.** `Command(words=("gate","wave"), needs="mounted",
output="wave-gate-data", failure={"gate": "wave"})`; `--wave`, `--run` required, `--settle` a flag.
`gate_wave.measure(project, subject, run, *, wait=None, retry="", settle=False, session_id=None) -> dict`,
registered by `register_gate("wave", measure)`, raises for nothing a caller causes. In order, a refusal
being path B: (1) the configuration loads, no hub; (2) `run_require`; the cycle is the run's; (3) `W`
is a key of the plan closure's `waves`, not `closed`, and `admission.open_wave`; (4) `commands.test`
and a `junit:` `test_report`; (5) with `settle`, D10; (6) `pending`: path C; (7) `H` by
`worktrees.target_head`, the base by 3.5; (8) a passing record at `H` whose `table` is the names of
`CHECKS`: path F, the round written first if the run has none at `H`; (9) `jobs.attach(JobSpec(
command="gate wave", subject=W, commit=H, work="vsdd.gates.gate_wave:work", args={wave, cycle, run,
head, base, branch}, error_shape={"gate": "wave"}))`; (10) a pass gains stories, `needs`, the
rotation; a failure stories and fix units. The command validates the result (`Refuse` otherwise);
exit 0 on D, E, F.

**3.2 The path table.** One function, `gate_wave.result(...)`, builds A to C and E to H from
`dispatch.empty_of("wave-gate-data")`: 23 keys on each, empty where a path names nothing.

| Path | `ok`, exit | What it holds |
|---|---|---|
| A usage: `--repo`, a hub, `--only`, a missing option | false, 2 | The dispatcher's object: `gate`, `error` |
| B not attempted (5.1 a to f) | false, 1 | `subject`; `sha` when `H` is known; `failures == [error]` |
| C stories pending | true, 1 | `passed` false; `pending`; `failures`, `error`; `metrics.moved` |
| D the job runs | true, 0 | `{ok, state: "pending", retry}` alone |
| E measured, passed | true, 0 | `sha`, `evidence`, `diff_patch`, `test_output`, `worktree`, `base`, `flaky`, `stories`, `needs`, `holdout_batches`, `holdout: {seed, contracts}`; `metrics`: `checks` (`{name: {passed, seconds, exit}}` with the row's `Outcome.metrics`), `skipped` (`{name: reason}`; `not built yet` for a name of `DESIGN_CHECKS` with no row), `round`, `seconds`, `baseline` (`""`, `applied`, `not applied`), `moved` |
| F a passing record at `H` | true, 0 | As E, from the record; `metrics.cached` true |
| G measured, failed | true, 1 | As E, `holdout_batches` `[]`; `failures`, `error`, `findings`, `fix_units` |
| H could not measure (5.1 g to i) | false, 1 | As B, with `sha` |

`stories`: `story_unit.build` of the wave's delivered members. `needs.security`: one is `critical`,
`high` or `security: true`; `needs.ui`: one is `ui: true`.

**3.3 The tree job** (`G/treejob.py`): the row form `wave-checks` builds to.

- `Cmd(name, shell, tree=SHARED)`: `name` is `^[a-z][a-z0-9_.-]*$`, unique in a job; `tree` is `SHARED`
  (the measured tree) or `OWN` (`.worktrees/_tmp-<check>-<job key>`, detached at the head, one a
  check).
- `Ran(code, seconds, output, cwd)`: `code` -1 when the command did not run; `output` is
  `.factory/local/tmp/<job key>.<name>.out`.
- `Scope(root, gate, subject, cycle, base, head, tree, config, stories, key, run)`: `stories` are the
  delivered members; `run(cmd) -> Ran` runs one more command in the shared tree after the lanes.
- `Check(name, due, commands, judge, fix_group="")`: `due(scope) -> str`, `""` or why the check is not
  due (`metrics.skipped`); `commands(scope) -> Sequence[Cmd]`; `judge(scope, ran: Mapping[str, Ran]) ->
  Outcome(failures=[], findings=[], flaky=[], metrics={})`, passed when `failures` is empty. A due
  check that cannot measure returns a failure.
- `load(rows) -> tuple[Check, ...]`: a row is `("<name>", "<module>:<ATTR>")`. `gate_wave.CHECKS` holds
  them between `# >>> wave checks` and `# <<< wave checks`, a line a row, in report order. Built:
  `build`, `lint`, due when `commands.<key>` is set; `suite`, always due, whose `commands` deletes the
  old report; all `fix_group="integration"`. `wave-checks` adds `("mutation",
  "vsdd.gates.checks.mutation:CHECK"),` and the same for `fidelity` and `ui`, a sanctioned hunk.
  `gate_wave.DESIGN_CHECKS = ("suite", "lint", "build", "mutation", "fidelity", "ui", "flags")`.
- `run_checks(ctx, scope, checks, *, only="") -> Measured(passed, failures, findings, flaky, metrics,
  log, groups)`: the lanes, then each `judge` in table order; `groups` maps a fix group to its finding
  keys. `TreeJobError` (of `Exception`; its text is the failure line): a row does not load, `only`
  names no row. `JobTimeout` passes; nothing else leaves it.
- `finding(scope, check, *, title, observed, repro, path="", clause="", category="integration",
  level="integration", owner="implementer", expected="", suggestion="") -> dict`, the one builder
  of a check's finding, by `finding.schema.json`: key `<category>:<path>:<subject>/<check>`, then
  `.<clause>` if given (over 200 characters: 183 of them, `~`, 16 hex of its SHA-256), `high`,
  `level` the schema's `scope`, texts cut to the schema's lengths; `path` defaults to
  `.factory/factory.toml`; an empty `repro` is a `ValueError`.
- The lanes: one `ctx.run` of `<sys.executable> -I -B treejob_lanes.py <plan.json>`; the plan is
  `{"lanes": [[{name, shell, cwd, output}]], "result": <path>}`, lane one every `SHARED` command. The
  script runs a lane's commands in turn by `/bin/sh -c`, the lanes at once, in its own process group,
  and writes `{name: {code, seconds, start, end}}` by rename.

**3.4 Fix stories** (`G/fixstories.py`; `story new-fix` reuses it). `fix_units(root, *, cycle, run, origin, groups, criticality) ->
tuple[list[dict], list[str]]`: for each `(group, findings)` one story of kind `fix` in `E-0` whose
`source` is the first finding's key, written (D8) and admitted by `admission.admit(...,
admitted_by=run)`; an undelivered story of the cycle with that `source` is admitted again, not written
twice. Returns the units, `fixes` the group's keys, and a line per group not served (an
`AdmissionError`, `WorktreeError`, `ArtifactError` or `StoreError`); nothing leaves it.

**3.5 Records.** Evidence: `{gate: "wave", subject, sha, passed, patch_id, flaky, diff_patch, base,
table, checks, failed, skipped}` (`skipped` maps a check that was not due to the reason `due()` gave; as
built, and declared in the evidence schema by the round `fix-schemas`), the log and the JUnit report beside it. The wave closure, one `closure_update`
a measurement: `stages["gate-r<k>"] = {state: "done" | "failed", sha, at, run, round, stories, failed,
needs, findings}`. An entry of this `run` with this `sha` is replaced under its number; else `k` is
one more and `round` one more than the run's entries; another run's entry is never rewritten.
`findings` are a failed round's first `ROUND_FINDINGS = 8`, cut as P7 says. `flaky` is the union;
`delivery.base`, `delivery.branch` are set once; `state` is not touched. `review_rounds(project,
subject) -> list[dict]`, for `verdicts-rest`: P7. The base: the stored one; else
the `delivery.base` of the wave's stories that is an ancestor of all the others; with no story, `H`.
For `status`, `survey-build`: a wave's gate status is its last `gate-r` entry; `gating` is a live
`gate wave` job (`jobs.list_jobs`).

**3.6 Messages with a remedy**, each run in its test: `a delivery holds .worktrees/_integration; run
the same command again`; `.worktrees/_integration is not the tool's worktree (<what it is>); a person
removes it (git worktree remove --force .worktrees/_integration) and runs the gate again`. **Changed
promises.** None.

## 4. Interfaces this unit needs

**In the base**, as built: `S/{worktrees,admission,story_unit,cycles,runs,gate_evidence,steps,artifacts,
store,callers,verdicts}.py`, `G/{jobs,gatelib,junit,diffpatch}.py`, `D/local.py::LOCK`,
`cli/dispatch.py`, `project.path_class`. Seam tests through real code: `cli::pending_then_result`
(jobs), `job::after_real_delivery` (`story deliver`), `fix::failed_gate_units` (`admit`),
`cli::route_after_gate`.

**Seams with units built at the same time**, each imported inside the one function that calls it.

- **N1, of `gate-plan`** (P4): `vsdd.gates.schedule.move_stories` and `wave_scenarios`.
  `X/test_gate_plan__gate_wave.py`.
- **N2, of `baseline`** (P3, with the terms of a wave): its record and two rules, called by
  `gate_wave._baseline` alone, when the cycle names a baseline. `X/test_baseline__gate_wave.py`.
- **N3, of seam 2** (P1): `gate_evidence.GATES` holds `wave`.
- **N4, wave 1** (`catalogue` 3.2): `artifacts.next_id(tree, kind, group="")`; `load_artifact(root,
  "<HS id>")`, `contracts` a list, `must_pass` a boolean.

**One home.** New shared names: those of 3.3 in `treejob`; `gate_wave.{CHECKS, DESIGN_CHECKS, measure,
work, result, sample, review_rounds, integration_is_ours, LOCK_WAIT}`; `fixstories.fix_units`. Read, never retyped: the criticality
order, `[story.frontmatter].criticality` of `V/policy/artifacts.toml` (`tree::table_ties` holds
`critical` and `high` to it); the lock's name.

**Facts about tools.** Run in a `mktemp -d` repository, git 2.50.1. F1: `git worktree list --porcelain`
prints `detached` for `IT`, `branch refs/heads/<name>` for a worktree on a branch. F2: `git clean -fd`
kept `build/junit.xml` under an ignored `build/`: an old report survives `set_integration`. F3: two
`sh` children of a Python child of an `sh -c` started with `start_new_session=True` were in its
group; none lived after `os.killpg` on it. Read, F4: `JobContext.run` holds one group
(`self._guard["pgid"]`); `attach` kills only a lost worker's recorded `command_pgid`.

## 5. Design decisions

- **D1** The command settles, refuses, serves and admits; the worker measures and records.
  A worker that outlives its run admits nothing, and a test can stand N1 in.
- **D2 The key is `("gate wave", W, H)`**, without `--settle` or `--run`. A failing result is served by
  the job layer's rule; a passing record while its `table` is today's.
- **D3** "In parallel inside the tool": checks in different trees run at once; one tree's
  commands run in table order, as two toolchain commands in one working tree are not safe at once
  (the green gate runs them in order). The lanes are children of one `ctx.run`, so the job layer's
  one group covers them (F3, F4).
- **D4** The worker holds `D/local.py::LOCK`, waited for `min(ctx.remaining(), LOCK_WAIT)`, `LOCK_WAIT
  = 120`, from before `set_integration` to its last write: `IT` is local delivery's too.
- **D5** A round is one head measured by one run (3.5). **D6** Only the open wave is measured; one emptied by
  `--settle` is measured with base `H`.
- **D7** One finding per failing check, at a location that exists: for the suite the first failing
  test's file when the report names one in the tree. `judge()` blocks only a placed finding, and a
  failed gate with none would converge.
- **D8** One fix story per fix group of a failed measurement. Frontmatter: `id` by
  `next_id(root, "story", "0")`, `title`, `status: draft`, `cycle`, `kind: fix`, `priority: P0`, the
  wave's highest criticality, `contracts: []`, `source`. Body: `## Acceptance criteria`, one `###
  AC-<n>` a failing check ("`<command>` passes on the integration head") and a last one for a
  regression test. Written only when `check_text` returns nothing.
- **D9 Rotation.** Seed: the first 16 hex digits of SHA-256 of `W`, a newline, `H`. Must-pass scenarios
  are never rotated out: one not scored yields no finding. Of the `N` others, `n = (round(rotation *
  1000) * N + 999) // 1000`, the first `n` by SHA-256 of seed, newline, id. Batches: the sample sorted
  by id, in runs of `holdout.batch`; `[]` only when an earlier `done` round at a head `Q` other than
  `H` has a stored score (`ran` true, in a `done` step record of method `holdout-eval` for `W` whose
  `head` is `Q`) for every scenario of the sample at `Q`, and `changed_files(root, Q, H)` is a list
  with no path of class `source`.
- **D10** A story waits on a person when `unit_decisions(...)["blocking"]` is `open`. It moves,
  with the undelivered stories of the wave that depend on it (`depends_on`, transitively), unless a
  delivered story of the wave depends on it: then all stay. `pending` is every member left whose
  `position()` is not `delivered`.
- **D11** No `--only` on `gate wave`: its syntax gives none; `run_checks` takes `only` for `gate
  release`. **D12** `IT` is the tool's when it is absent, or a
  registered worktree of this repository on a detached head (F1).

**5.1 When it cannot measure, and unexpected input.**

| | Case | Result (path) | Test |
|---|---|---|---|
| a | `factory.toml` invalid; no `commands.test`, no `junit:` report path | Exit 2 naming the key (from `measure`, B); B, the green gate's line | `cli::bad_config`, `::no_test_command` |
| b | The plan or wave closure absent, corrupt or without `W`; `--wave ../x`, `"W 1"`, `W-é` | B naming the record; such an id is no key of `waves` and never a path | `cli::wave_refusals`, `::corrupt_closure`, `::unsafe_wave` |
| c | A story or scenario file does not load; a scenario without a `contracts` list | B naming it; nothing moved, never a smaller sample | `settle::unreadable_story`, `rot::unreadable_scenario` |
| d | N1 cannot be imported, or raises | B `the schedule is not built: ...`, where a move or a sample needs it | `settle::schedule_missing`, `rot::schedule_missing` |
| e | The target head cannot be read; no base an ancestor of the others; `H` no descendant of the base | B: the library's line; both commits named | `cli::no_target`, `::base_refusals` |
| f | `attach` refuses the spec (`ValueError`) | B `the gate job cannot start: ...` | `job::spec_refused` |
| g | `LOCK` busy; `IT` not the tool's; git refused under the sandbox | H: 3.6; the library's line, with `sandbox` | `job::lock_busy`, `::integration_not_ours`, `::sandbox` |
| h | A row does not load; `evidence_write` or `closure_update` refuses | H `check <name> cannot be loaded: ...`; `the evidence record was refused: <code>`, no round | `tree::bad_row`, `job::evidence_refused` |
| i | The limit, a crash, a worker lost twice | H, the job layer's line in the gate shape | `job::limit_shape` |
| j | The lanes leave no result; a row's function raises (the one broad `except`) | G: `<name> did not run`; `check <name> crashed: <type>: <text>`, traceback in the log, the others judged | `tree::no_result`, `::row_crash` |
| k | No report, or one that does not parse; an exit that is not 0 | G, in the green gate's two lines | `job::no_report`, `::failing_checks` |
| l | The cycle names a baseline, N2 absent | As measured, plus the green gate's line for it; `baseline: "not applied"` | `job::baseline_not_built` |
| m | `check_text` or `admit` refuses a fix story | G: `fix_units` holds the admitted ones; a line names the rest | `fix::admit_refused` |
| n | No scenario; no story left; a changed file `tally/naïve file.py` | E, no batch; measured with base `H`; the rotation sees a `source` change | `rot::none`, `settle::emptied_wave`, `rot::odd_names` |

**5.2 Kill points and shared state.** The worker writes, in order: `IT`; the own trees; outputs in
`local/tmp`; the patch; the evidence record; the round; the job result. Each file by rename.

| Killed | Leaves | The next call |
|---|---|---|
| Before the evidence record | The lock freed with the process; one command group | `attach` kills the group and starts again; `IT` is forced, the key's `_tmp-*` trees removed first (`job::kill_mid_measure`: two lanes running; bound 60 s) |
| Between record and round (`gate_wave._point("recorded")`, a no-op the test replaces) | A record at `H`, no round | A pass: F writes the round from the record. A failure: measured again (`job::kill_before_round`) |
| Between round and result | A round, no result | Measured again; the entry at `H` is replaced (`job::rounds`) |
| Between a fix story's file and its admission | A draft with the `source` | Found by `source`, admitted (`fix::kill_before_admit`) |

A move is one `closure_update`; a second call finds nothing to move. The plan and wave closures are
read, decided and written inside `closure_update`; a fix story's id and file under one
`locked(root)`; `IT` under `LOCK`. No mechanism here has more than two states.

**5.3 Destructive actions**, each with its proof and the test where it fails.
`set_integration` (a forced checkout, `clean -fd`): D12; `job::integration_not_ours`, a branch there
with an untracked file, which stays. Removing `_tmp-<check>-<key>`: the name holds this job's key;
`tree::own_tree_removed`, `_tmp-other` stays. Deleting the JUnit report (F2): `report_relative`, in
the tree, no `..`; `job::stale_report`. Writing a fix story: the minted path does not exist, under the
lock; `fix::no_overwrite`. Moving a story: a member, not delivered; `settle::delivered_never_moved`.

**5.4 Text the unit reads but does not control.** All closed.

1. Exit codes and the JUnit report: the gate's pass, a grant. Grammar: what `junit.read_report` reads
   (the one reader, `baseline`'s); a check passes when each of its commands exits 0 and, for the suite,
   the report parses with no failed or errored case, N2 apart. Anything else fails. Second checker and
   differential: `tree::differential`, over three exit codes and five report states.
2. `depends_on`, `contracts`, `must_pass`, through `load_artifact`: what does not load refuses (5.1 c).
   A command string is not read: `/bin/sh -c` runs it.

Outside the grammar, one ledger entry: a report without `file` attributes puts the suite's finding at
`.factory/factory.toml`.

## 6. Findings

**`S3B-survey-1`** (minor, `left-for-builder`). Part 1, the scenario "last story of a wave delivered,
then survey" once the wave closure is written: `cli::route_after_gate`: the closure is `open` and
`route.next_step` answers `wave`; with `state: closed`, the guard. Part 2, remove the builder's note
from row 16 of `tables/routes.toml` if it no longer holds: the row has no note at the base; the
sentence in `route._wave_state` still holds. Outcome `fixed`.

Written by this unit: for S3, `unit_tree` answers `integration_path(root)` for `wave` (until then a
relayed wave finding with a path is `step-results/tree_unknown`); for G1, a product of a subject that
is no story runs in `IT`, which gate rounds and local delivery re-set under it; for G4a, `deliver.py`
resets `IT` without D12's proof; for S2c, `_tmp-*` trees and `local/tmp` files of a dead job key; for
C1, the evidence schema names four gates; those of sections 2 and 5.4.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `cli::paths` | 3.2 on A to H against the schema: keys, types, exit; D is the pending object alone | B in `gatelib.not_attempted`'s shape |
| `cli::registers` | The command row; `registered_gate("wave")` in a fresh interpreter | Drop `register_gate` |
| `cli::cached`, `::cached_table_changed` | Row 3; a record of another table is measured again | Measure always; ignore `table` |
| `cli::route_after_gate` | `S3B-survey-1` | Write `state: closed` in the round |
| `settle::examples` | D10 by hand (`d` delivered, `w` waiting, `u` neither; moved, then pending): `{Ad, Bd}` none, none; `{Ad, Bw}` B, none; `{Ad, Bw, Cu→B}` B and C, none; `{Ad→B, Bw}` none, B; `{Bw, Cu}` B, C; `{Bw, Cu→B, Dd→C}` none, B and C; no flag, `{Ad, Bw}`: none, B | Move without the delivered test |
| `rot::sample_examples` | D9 at 0.8: `N` 0, 1, 5, 12 gives 0, 1, 4, 10; at 1.0, 12; two must-pass among five ids: both, and 3 of 3; batches of 12 for 0, 12, 13 ids: 0, 1, 2 | `math.ceil(rotation * N)`; sample the must-pass |
| `rot::seed_stable`, `::contracts_map`, `::later_round` | One seed and sample per `(W, H)`; `holdout.contracts`; D9: no score, scores and no source change, a source change, changes unknown | Seed from the clock; skip when `changed_files` is `None` |
| `job::baseline_stand_in` | `work` in process with N2's stand-in: an inherited failure passes, a new one fails, `flaky` is the result's; `BaselineError` is strict | Ignore the verdict |
| `job::rounds`, `::review_rounds` | 3.5: a head measured twice is one entry, a new head the next, another run at that head its own, round 1; `flaky` the union; the base with no story, one base, an ancestor of two, two diverged, a stored one. P7's keys and types; 9 findings stored as 8, cut; `batches` and `holdout` the command's | Append always; count `round` per wave |
| `job::after_real_delivery`, `::needs_examples` | The seam with `story deliver`; `needs` for no story, `high`, `security`, `ui` | `needs` from the first story |
| `tree::lanes_overlap`, `::shared_in_order`, `::only`, `::skipped_reason`, `::design_checks` | An `OWN` and a `SHARED` command's `start` and `end` overlap; `build`, `suite`, `lint` do not; 3.3; `DESIGN_CHECKS` is the list of `SP/topics/gates.md` with `flags`, a name with no row `not built yet` | The lanes in turn; a tree's commands at once; drop a name |
| `tree::differential`, `::finding_schema`, `::table_ties` | 5.4; `finding` against the schema and `judge()` at `wave`; section 4's tie | Pass a report that does not parse; an empty `path` |
| `fix::group_one_story`, `::story_valid`, `::reuse_by_source`, `::delivered_source_new` | A failed build and suite give one story; `check_text` clean, `id`, `title` quoted; 3.4 | A story a finding; mint on every call |
| Every other test of 1.3, 1.4, 5.1, 5.2, 5.3 | As named there, a refusal first accepted with its cause absent; 3.6's remedies run, the lock held from another thread | The check, proof, repair or line it names, dropped |
| `X/test_gate_plan__gate_wave.py`, `X/test_baseline__gate_wave.py` | N1 (a move, a wave's scenarios), N2 (an inherited failure passes), through both units' commands | Not run here |

Environment: the template's section 7. No test assumes that `CHECKS` holds only the three rows
built here. A job is awaited with `--wait 120`;
`kill_mid_measure` holds its 60 s under eight suites.

## 8. Order of work, and what the builder returns

Before the builder starts: the unit is cut above `catalogue` and seam 2 (N3, N4). Steps, each with
its test file: the lanes and `treejob.py`; `gate_wave.work`; `measure`, settle, the rotation;
`fixstories.py`; the command; then the cross tests and the spec file. Own runs:
`tests/unit/test_gate_wave_*.py` and `test_gate_{cli,registry}.py`, then the checks with
`--ignore-glob='tests/cross/*'`.

Returned: the template's seven items; item 6 is `S3B-survey-1` in its two parts with section 6's
findings, item 7 the two cross tests and any need beyond N1 to N3.

**Open question, a probe.** A wave result over 48,500 bytes (about thirty stories) is beyond item 82. A
yes changes nothing; a no makes `stories` carry ids only, a change of C1's schema.
