# Unit plan: `gate-sweep` (wave 3; package G7)

Brief: `rewrite/spec/packages/G7.md`. Spec (`SP` = `rewrite/spec`): `SP/commands/gate-sweep.md`, the
unit's one file of G7's seven; `SP/topics/{gates,long-commands}.md`, `SP/workflows/maintain.md`,
`SP/commands/{report-debt,discover-collect,gate-spec}.md`. Base: trunk `8e1bbf81`. Planned against
the trunk's code, else a promise: N1 to N5 of section 4 (four units of wave 2 and `gate-release`),
corrected for them before the unit is cut. `RG3` = `RESOLUTIONS-gates.md` section 2, read with this
plan: Q4, Q5, Q6.

Paths as `../ORDER.md`. `GS` = `G/gate_sweep.py`; `SW` = `G/sweeps`; `TJ` = `vsdd.gates.treejob`; `ED` =
`.factory/local/evidence/sweep`; `IT` = `.worktrees/_integration`; `H` the integration head; `R` the run
id; `<x>::<n>` = `test_<n>` in `U/test_gate_sweep_<x>.py`.

## 1. Scope

**1.1 Built.** `vsdd gate sweep [--only <check>] --run <id>` as one job over a table of six checks,
each a `TJ.Check`: `audit`, `bench`, `fidelity` (a configured command in IT at `H`), `spec` (`gate spec
--full`), `debt` (the figure of `report debt`), `collect` (`discover collect`). The worker keeps each
check's sweep data and each command's output beside the evidence record; `GS.sweep_data` reads them.

**1.2 Already there.** Nothing of the sweep. On the trunk: `"sweep"` in `gate_evidence.GATES`;
`measure = ["gate"]` for the clerk alone in `walls.toml`; `registers.debt_report` and `collect`;
`commands.audit` and `commands.bench` in `V/config.py`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| The `flags` check | `flags-jobs` (4), GS-4 | `skipped.flags`: `not built yet`; `--only flags`: exit 1 (`cli::only`) |
| A hub, `--repo` | `hub-state`, `hub-run` | Exit 2 (`cli::hub_refused`) |
| The `maintain` checkpoint: report, `finding` decision, removing the run's data | `survey-build` (3), Q6 | No decision is opened (`job::failing_reported`) |
| `story new-fix --maintain`; `maintain.js`, `maintain.sweeps` | `delivery-governed` (3), GS-2; `wf-maintain` (4), GS-3 | They read 3.2, 3.3; the key is not read |
| A regression check; the files of a dead run | `gate-release`'s `perf`; S2c, GS-6 | `bench`: exit status only; not removed |

**1.4 Ordinary use.** Through `dispatch.main` with a clerk's caller marker; rows 1, 2 also through
`bin/vsdd`. `SP/workflows/maintain.md` leads here: `vsdd -C <dir> gate sweep --run <id> --wait 540
--json`.

| # | Row | Result | Test |
|---|---|---|---|
| 1 | The default configuration, a valid specification set | exit 0, `passed`; `spec`, `debt` measured, the rest skipped; a record; IT not created | `cli::default_project` |
| 2 | The same with `--wait 0`, then again | pending, then the result | `cli::pending_then_result` |
| 3 | `commands.audit`, and `commands.bench` naming `{report}`, exit 0 | `passed`; both ran in IT at `H` | `job::commands_pass` |
| 4 | The audit exits 1 | exit 1; one failure and finding; the others reported; its output kept | `job::failing_reported` |
| 5 | `--only audit`, set and unset; a `[[discover.source]]` | that check alone, under `sweep.audit`; passed as not due, a record (Q4); its file under `research/inputs/` | `cli::only`, `::only_not_due`, `rows::collect_states` |
| 6 | Again in the run, the result collected; another run at `H` | measured again; a job of its own | `cli::measures_again`, `::another_run` |
| 7 | The two corpus entries, as the clerk, through the hook runner | no block | `TH/test_ordinary_commands.py` |
| 8 | Refused: no `--run`; `--repo x`; `--only nosuch`; a hub | exit 2, the gate shape | `cli::usage`, `::only`, `::hub_refused` |
| 9 | Refused: a run unknown or ended | exit 1 | `cli::run_refusals` |

The corpus: no shell text is read; two entries are added (section 2).

## 2. Files

**New.** `GS` (it calls `register_gate("sweep", measure)`; its top imports are `gatelib`, `jobs`,
`gate_evidence`, every other module inside the function that calls it). `G/cmd_gate_sweep.py`.
`SW/__init__.py` (`unmeasured`), `SW/commands.py` (`AUDIT`, `BENCH`), `SW/spec.py`, `SW/debt.py`
(with `figure`), `SW/collect.py`: a `CHECK` each. `U/sweep_project.py`;
`U/test_gate_sweep_{cli,job,rows,data}.py`.

**Extended.** `TH/cases/ordinary-commands.toml` (additive): two entries appended, `where = "root"`,
caller `vsdd-factory:clerk`: `gate-sweep-1`, `vsdd gate sweep --run r-1 --wait 540 --json`;
`gate-sweep-2`, the same with `--only audit`. One the base blocks is reported with the rule's tag,
not added. No existing test changes.

**Story-path code.** No statement changes: the unit adds files. **Generated.** None.

**Spec file.** `SP/commands/gate-sweep.md` gains "## How it measures" after "## What it does"; the
quoted design text and the flags section stay (D33 and D36 give the command none).

1. The checks are `audit`, `bench`, `fidelity`, `spec`, `debt`, `collect` and, once built, `flags`;
   `--only` takes one. A check that is not due is named with its reason in `metrics.skipped`;
   `--only` on one passes with that reason and writes a record.
2. `audit`, `bench`, `fidelity` are due when `commands.audit`, `commands.bench`, `commands.fidelity`
   is set (the tool cannot tell which files are a service clone's); `spec` when the project has
   specification files; `debt` always; `collect` when a `[[discover.source]]` is configured.
3. With a command check due the sweep runs in the integration worktree at the integration head,
   under the delivery lock; otherwise it takes neither. A command check passes on exit 0. The tool
   reads no audit report: the triage step says which vulnerability is critical or fixable, and the
   `maintain` checkpoint, not the gate, opens the `finding` decision. `commands.bench` names
   `{report}`, as the release gate asks, and the sweep fills it; the report is not read, and
   `bench` is not compared with `perf.regression_pct`: the release gate's `perf` is.
4. `spec` is `vsdd gate spec --full`, as a caller that may not read the holdout class; its findings
   keep their owners and none is fixable, the set being locked. `debt` puts the counts of `vsdd
   report debt` in `metrics.checks.debt` (`units_read`; `waivers`, `advisories`: the sums of their
   rows' counts; `flaky`: distinct tests; `baselines`: records) and never fails on debt. `collect`
   is `vsdd discover collect` with its default budget; a failed source fails it.
5. The job is keyed by the command with `--only`, the run and the integration head. A sweep answers
   for a moment, not for a commit (advisories, feedback and records change under one head), so no
   stored record is served: the run that asked gets its result, any other call measures again. A
   full sweep answers and records under the subject `sweep`
   (`local/evidence/sweep/sweep.<sha12>.json`), an `--only` call under `sweep.<check>`: one
   check's pass never stands for the sweep.
6. The result holds the checks' findings in table order, cut from the end to stay within 48,000
   bytes (`metrics.findings_total` counts all; then the last one's failure lines:
   `WR-gate-sweep-C2-2`), and `metrics.fixable`, the keys a check called
   mechanically fixable; a finding with no failure line fails nothing. Each measured check's sweep
   data ([[schema:sweep-data]], with `run`, `sha`, `truncated`) is kept as
   `local/evidence/sweep/data/<run>/<check>.json`, for `vsdd story new-fix --maintain` and the
   checkpoint, and a command's output beside the record as `sweep.<sha12>.<check>.out`
   (`metrics.checks.<check>.output`).
7. `maintain.sweeps` names the workflow's sweeps and is not read here. A hub is refused until built.

Stale elsewhere, each a finding with its replacement: GS-1, GS-2, GS-5.

**Test support.** `U/sweep_project.py`, on `story_ready.make_project(tmp_path,
product=gate_project.SAMPLE)` and `_repo.set_keys`: `project(tmp_path, *, commands={}, sources=(),
spec=True)` gives `root` (a space and `é` in its path), `run` (`runs.run_open(root,
workflow="maintain", cycle="", session=story_ready.SESSION)`), `head`; specification files by
`state_fixtures.spec_file`; the marker by `gate_project.write_caller`. `sweep(ns, *words)` runs the
dispatcher; `in_process(ns, rows=None, only="")` calls `GS.work` with `wave_project.job_context`.
No record JSON by hand; no fixture file. **Not touched:** every file of another unit.

## 3. Interfaces this unit provides

**3.1 The command, `measure`, `work`.** `Command(words=("gate","sweep"), needs="mounted",
output="gate-result", failure={"gate": "sweep", "subject": "sweep"})`; `--run` required, `--only` a
string. `GS.measure(project, subject, run, *, wait=None, retry="", only="", session_id=None) -> dict`,
registered as `sweep`, ignores the subject and raises for nothing a caller causes. In order, a
refusal being path B: (1) in the command (A): the configuration loads, no hub, `only` is `""` or a
name of `DESIGN_CHECKS`; (2) `only` has a row; (3) `runs.run_require`; (4) `H =
worktrees.target_head(root, config)[1]`; (5) `jobs.attach(JobSpec(command="gate sweep[ --only
<check>]", subject=R, commit=H, work="vsdd.gates.gate_sweep:work", args={run, head, only},
error_shape=<the command's failure>, session_id=), wait=, retry=)`; (6) a pending answer as it
stands, any other through `result`, validated against `gate-result`. Exit 0 on D and E, else 1.

`GS.work(ctx) -> dict`: (1) `TJ.load(CHECKS)`, the one row when `only`, each wrapped (3.4); (2) the
scope: `gate`, `subject` `"sweep"`; `cycle` `""`; `base`, `head` `H`; `tree` IT; `stories` `()`; `key`
`ctx.key`; (3) the run's data files of those rows are unlinked; (4) when a row outside `NO_TREE =
frozenset({"spec", "debt", "collect"})` is due: `locked(root, local.LOCK,
wait=min(ctx.remaining(), gate_wave.LOCK_WAIT))`, held to step 6, then
`gate_wave.integration_is_ours` and `worktrees.set_integration(root, H)`; (5) `TJ.run_checks(ctx,
scope, rows)`; (6) the data files, then the record `{gate, subject, sha: H, passed, run, table,
failed}` (its subject: Q4) and the log; (7) `result`.

**3.2 The path table.** `GS.result(*, ok=True, passed=False, sha="", failures=(), findings=(),
metrics=None, evidence="") -> dict` builds every answer but A and D, ten keys on each: `ok`, `gate`,
`subject` (`sweep`, or Q4's `sweep.<check>`), `passed`, `sha`, `evidence`, `failures`
(`gatelib.capped_failures`), `error` (`""` or `failures[0]`), `findings`, `metrics`. None comes
from a stored record (D2).

| Path | `ok`, exit | What it holds |
|---|---|---|
| A usage (1.4 row 8); `factory.toml` invalid | false, 2 | The dispatcher's object: `gate`, `subject`, `error`; no `findings`, `metrics` |
| B not attempted (5.1 b, c; `--only flags`) | false, 1 | `sha` `H` when known; `failures == [error]`; `metrics` `{}` |
| D the job runs | true, 0 | `{ok, state: "pending", retry}` alone |
| E every due check passed; `--only` a check not due (Q4) | true, 0 | `sha`, `evidence`; `findings` (those with no failure line); `metrics`: `checks` (`{name: {passed, seconds, exit}}` and the row's own: `output`; `findings_total`, `walled`; the debt figure; `state`, `files`, `sources`), `skipped` (`{name: reason}`; `not built yet` for a design name with no row, unless `--only`), `fixable`, `findings_total`, `only`, `run`, `seconds` |
| G a due check failed | true, 1 | As E, with `failures`, `error` |
| H could not measure (5.1 d, e) | false, 1 | As B, with `sha` |

**3.3 `GS.sweep_data(project, run: str) -> list[dict]`** and **`GS.drop_run(project, run) ->
None`**: Q6. `work` writes each
`ED/data/<run>/<check>.json` by `store.write_record(..., schema="sweep-data")`, findings cut from
the end to `DATA_MAX = 256_000` bytes (`truncated` counts them; `fixable` keeps keys of findings
kept), and the log and outputs of sentence 6, each the last `gate_evidence.LOG_CUT` bytes.

**3.4 Rows, for `flags-jobs`.** A row is the line `("<name>", "<module>:<ATTR>"),` between `# >>> sweep
checks` and `# <<< sweep checks` in `GS.CHECKS`, its attribute a `TJ.Check` with `fix_group=""`.
`GS.DESIGN_CHECKS = ("audit", "bench", "fidelity", "spec", "debt", "collect", "flags")`. `work`
wraps each `judge`: it validates `{sweep, findings, fixable}` against `sweep-data` (on a failure
the outcome becomes `SW.unmeasured`); reads `Outcome.metrics["fixable"]`, a list of keys, dropping
one that is no finding's; copies the output of the command named like the check into `ED` as
`metrics["output"]`. `SW.unmeasured(scope, check, line, *, repro) -> TJ.Outcome`: one failure
`<check>: <line>`, one finding by `TJ.finding` (category `integration`, level `system`, owner
`devops`).

**3.5 Messages with a remedy**, each run in its test: `unknown check <x>; the checks of gate sweep
are <names>`; the reason of a check not due, `commands.<key> is not configured` (set it and the
check measures); `check flags is not built yet`; `gate sweep is not built for a hub`; Q5's line
for `bench`; the lock and worktree lines are `gate-wave`'s (its 3.6). **Errors.** No class of its
own; `JobTimeout` passes `work`. **Changed promises.** None.

## 4. Interfaces this unit needs

**In the code at the base.** Every name of sections 3 and 5 was opened at `8e1bbf81`, in
`cli/dispatch.py`, `G/{jobs,gatelib}.py`, `S/{gate_evidence,runs,worktrees,store,registers,digests,
callers}.py`, `D/local.py`, `vsdd/{schema,config}.py`; also `callers.caller`,
`gate_evidence.{evidence_dir, evidence_write}`, `schema.validate`, `registers.debt_report()` and
`collect(project, *, config, environ, budget)`, `Config.command`. An exit 2 prints
`empty_of(output)` with the command's `failure`.

**Promises, as written; real code when the unit is cut.**
- **N1 `gate-wave`** (its 3.3; `../wave-2/RESOLUTIONS-gates.md` P2): `TJ.{Cmd, Ran, Scope, Check,
  Outcome, load, run_checks, finding, TreeJobError}`, the scope built as `gate_wave.work` builds
  its own; `run_checks(...).metrics` holds `checks` and `skipped`; the frame's one broad `except`
  makes a row's exception `check <name> crashed: ...` and judges the others;
  `gate_wave.integration_is_ours`, `LOCK_WAIT`; `wave_project.job_context`.
- **N2 `wave-checks`** (its 3.1, 3.4): `checks.command_row(check, key, due) -> TJ.Check`;
  `checks.fidelity.CHECK`, due on `commands.fidelity` alone when `scope.stories` is empty.
- **N3 `gate-plan`** (its 3.2): `gate_spec.measure(project, subject="", run="", *, full=False,
  holdout=False, ...) -> dict` with `ok`, `passed`, `failures`, `findings`, `metrics`, raising
  nothing a project file causes. Needed: an answer with no cycle open, and with several.
- **N4 `schemas`** (its 3.1; P26): `sweep-data` shipped, three required keys, the object open.
- **N5 `gate-release`** (Q5): `SW.commands.BENCH = command_row("bench", "bench", due,
  shell=reports.shell("bench", "bench", "json"))`, judged by exit status; never `perf.CHECK`.

After also: `gate-plan`, `wave-checks`, `config-set`, `gate-release`. Through
real code: `rows` (N2, N3, N5, `registers`), `job::commands_pass` (N1), `data::paths` (N4),
`cli::pending_then_result` (jobs).

**Seams, same wave.** No need, no cross test. Provided (Q6): `sweep_data` to `delivery-governed`;
`sweep_data` and `drop_run` to `survey-build`'s maintain checkpoint; each consumer writes
`X/test_gate_sweep__<consumer>.py`. To `flags-jobs`, `wf-maintain` (4): 3.4 and 3.2.

**One home.** Read, never retyped: the delivery lock and its wait; the proof of IT; the command
rows with their component rule; the finding builder; `DEBT_ROWS`; the collect budget; the failure
caps; the log cut; N5. New shared names: `GS.{CHECKS, DESIGN_CHECKS,
NO_TREE, measure, work, result, sweep_data, drop_run, RESULT_MAX, DATA_MAX}`, `SW.unmeasured`,
`SW.debt.figure`, the row metrics key `fixable`, the paths of sentence 6.

**Facts about tools**, read at the base. F1: `jobs.attach` serves a finished result once (`_serves`),
then starts a new job for the key. F2: `_next_seq` and `_evidence_records` read every `*.json`
directly in a subject's evidence directory, so the data files lie one directory down. F3:
`registers.collect` kills a source's group at its budget; killed itself, it leaves the source
running. F4: `store.locked` is a `flock`: it dies with the worker. F5: platform items 82, 95:
48,500 bytes reached a script byte for byte.

## 5. Design decisions

- **D1** `audit` is the design's name, `fidelity` `wave-checks`'; the rest are new, in the order of
  `SP/topics/gates.md`. `spec` is due by `digests.spec_file_set`; `debt` always: a sweep without
  `--only` is never empty.
- **D2 The job's subject is the run; no record is served** (sentence 5; F1): a second maintain run
  is not handed the first one's unread answer. The scope's subject stays `sweep`: a finding's key
  is the same in every run.
- **D3 The tree is IT**, as the design's row writes (`state.md` 2.16); a finding's `repro` then
  names a tree that exists. A new row gets the tree unless `NO_TREE` names it. A long benchmark holds
  deliveries (they wait up to 900 s) and a wave gate (`LOCK_WAIT`).
- **D4 Exit status only** (N2's rule), as lint has no report at the base: no `finding` decision
  and no regression check here.
- **D5** `spec` calls `gate_spec.measure(root, full=True, holdout=False)`; its record under `spec` is
  a true measurement. `collect` runs in process with `COLLECT_BUDGET` and `jobs.command_env`: a
  `judge` cannot see the job's deadline.
- **D6** Sweep data is whole files per run and check: nothing is read, changed and written back. No
  row of the six names a fixable finding: `fixable` is for `flags-jobs`. `RESULT_MAX = 48_000`.

**5.1 When it cannot measure, and input it does not expect.**

| | Case | Result (path) | Test |
|---|---|---|---|
| a | `factory.toml` invalid | Exit 2 naming the key (A) | `cli::usage` |
| b | A run unknown, ended, `../x`, `"r 1"`, `r-é` | B, the store's line; never a path | `cli::run_refusals` |
| c | `H` unreadable; `attach` refuses the spec | B: the library's line; `the gate job cannot start: ...` | `cli::no_head`, `job::spec_refused` |
| d | The lock busy; IT not the tool's; git refuses (the sandbox); a row does not load | H: `gate-wave`'s lines; `check <name> cannot be loaded: ...` | `job::lock_busy`, `::not_ours`, `::tree_refused`, `::bad_row` |
| e | The record or a data file cannot be written; the limit, a crash, a worker lost twice | H: `the sweep could not be recorded: ...`, never the measured answer; the job layer's line | `job::record_refused`, `::limit_shape` |
| f | A row raises (the frame's `except`); a finding fails its schema | G: `check <name> crashed`, the others judged, no data file; `<check>: returned an invalid finding` | `job::row_crash`, `::invalid_finding` |
| g | A command exits non-zero, 127, by a signal, did not run; a `[[component]]` sets the key; `bench` lacks `{report}` | G, N2's lines; Q5's | `rows::command_rows`, `::bench_grammar` |
| h | `gate spec` answers `ok` false; a closure does not parse or fails its schema; a source fails, times out, has an unsafe name | G: `spec: could not measure: <error>`; `debt: <message>`; `collect`'s `error` | `rows::spec_states`, `::debt_examples`, `::collect_states` |
| i | No specification file; no source | Skipped, with the reason | the same |
| j | A result over `RESULT_MAX`; data over `DATA_MAX`; output not UTF-8 | Findings cut from the end, `findings_total`, `truncated`; kept as bytes | `job::size_caps` |

No broad `except` in the unit: `SW/debt.py` catches `(StoreRefused, StoreCorrupt)`; `work`
`(StoreBusy, WorktreeError, TJ.TreeJobError)` and, round its writes, `(StoreError, OSError)`.

**5.2 Kill points and shared state.** The worker writes in order: W0 the unlinks; W1 IT, under the
lock; W2 command outputs (the frame); W3 research inputs (`collect`); W4 the kept outputs; W5 the
data files; W6 the record and log; W7 the job result. Each file by rename. A kill before W6
(`GS._point("data")`, a no-op the test replaces) leaves the lock freed (F4), IT anywhere, some data
files, perhaps a source running on (F3): the next call's `attach` kills the command group and
starts again, IT is forced, W0 and W5 leave whole files, a record follows
(`job::kill_before_record`). One between W6 and W7 (`_point("recorded")`) leaves a record and no
result: measured again, the record replaced (`job::kill_after_record`). IT is written under
`local.LOCK`, the record under `flush.lock`, a data file whole by either of two jobs of a run. No
mechanism has more than two states.

**5.3 Destructive actions.** `set_integration` (a forced checkout, `clean -fd`): `gate-wave`'s proof
first; `job::not_ours`, a branch checked out there with an untracked file, which stays. Unlinking
`ED/data/<run>/<check>.json`: the path is built from `safe_segment(run)` and a row's name, and only
a file is unlinked; `data::unlink_proof`: another run's files and a directory at the place stay.
`drop_run`: Q6's proof; `data::drop_proof`.

**5.4 Text the unit reads but does not control.** All closed; each is a grant. (1) The exit codes
of the three commands: N2's grammar, `0` passes; second checker and differential:
`job::differential`, a function written from sentences 1 to 3, over set or unset and exit 0, 1,
2, 127 for `audit` and `bench`, with and without `--only`. (2) Other units' answers: `gate spec`
passes only when `ok` and `passed` are `True`, `collect` only when `ok` is; a finding must pass
the schema; the debt rows as sentence 4 counts them, any other row as one. (3) `--only`: a name
of `DESIGN_CHECKS`. Outside the grammar, one ledger entry (GS-6): an audit tool that exits 0 while
it reports passes.

## 6. Findings

None is assigned; G7's open list is `baseline`'s (five), `release`'s (`D33-27`) and the hub
units' (`P3REQ-05`). `P3COV-04` is `gate-release`'s (its part 7:
`close-out`, a row of 3.4): the sweep runs `commands.fidelity` whenever it is set. WC-2 of
`wave-checks`, its sentence of `gate-sweep.md`: sentence 2. The builder writes:

- **GS-1** (S3; W11): Q6, what the `maintain` checkpoint does with `sweep_data` and `drop_run`. In
  `SP/workflows/maintain.md`, "(when service clones exist)" becomes "(when `commands.fidelity` is
  set)".
- **GS-2** (G4b): `story-new-fix.md` says that `--maintain` reads the fixable findings of the
  measured sweeps from `gate_sweep.sweep_data`.
- **GS-3** (W11, C1): the script reads `findings`, `metrics.fixable` and `metrics.checks.audit`
  (`passed` false is "the audit reported something"), which `gate-result` does not require.
- **GS-4** (F6): 3.4; an advisory finding has no failure line. F-CHOICE reaches the sweep through
  `gate spec --full` when `flags-plan` lands; `flags-jobs` builds the `flags` check.
- **GS-5** (S2a): `SP/records/evidence.md` gains "The sweep keeps each command check's output beside
  its record, and each check's sweep data under `data/<run>/`."
- **GS-6** (G7's open list; S2c): 5.4's entry; nothing removes a dead run's files or old records.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `cli::paths` | 3.2 on every path: keys, types, exit; all but A, D valid against `gate-result` | B by `gatelib.not_attempted` |
| `cli::default_project`, `::registers` | Row 1, the delivery lock held elsewhere; the record matches the result; `registered_gate("sweep")` in a fresh interpreter | Lock always; no `register_gate` |
| `cli::pending_then_result` | Row 2, through `bin/vsdd` | Measure in the caller |
| `cli::only`, `::only_not_due`, `::relayed_only` | Row 5; 3.5, each remedy run; Q4's cases | Ignore `only`; no record; record `--only` under `sweep` |
| `cli::measures_again`, `::another_run` | Row 6, by a counter file the audit appends to | Serve a record; `subject="sweep"` in the `JobSpec` |
| `cli::usage`, `::hub_refused`, `::run_refusals`, `::no_head` | Rows 8, 9; 5.1 a to c, each first accepted with its cause absent | The check dropped |
| `job::commands_pass`, `::failing_reported` | Rows 3, 4: the kept output holds IT resolved (`pwd -P`) and `H`; no decision record | `cwd` the root; stop at the first failure |
| `job::worked_examples`, `::differential` | The examples below; 5.4 (1) | Drop a skipped name; pass on exit 1 |
| `job::lock_busy`, `::not_ours`, `::tree_refused`, `::bad_row`, `::record_refused`, `::spec_refused`, `::limit_shape` | 5.1 c to e; 5.3 | The check, proof or handler dropped |
| `job::row_crash`, `::invalid_finding`, `::fixable_row`, `::size_caps` | 5.1 f, j; a fixture row with findings `k1`, `k2`, `fixable` `[k1, ghost]` gives `[k1]` and passes; 45 findings of 2,000 bytes: cut, `findings_total` 45 | Catch in the wrapper; no validation; copy `fixable`; no cut |
| `job::kill_before_record`, `::kill_after_record` | 5.2, the next call made; 60 s under eight suites | The record before the data; serve the record |
| `rows::table` | `CHECKS` is `DESIGN_CHECKS` less `flags`, in order, between the markers, loaded by `TJ.load` | Drop a row |
| `rows::command_rows`, `::bench_grammar`, `::spec_states`, `::collect_states`, `::unmeasured` | 5.1 g to i; Q5's cases; `gate spec`'s finding keeps its owner; a source sees no `VSDD_*` | Due when unset; a literal `{report}` to `sh`; pass on `ok` false or on `failed` |
| `rows::debt_examples` | The figures below, and `vsdd report debt` on the same project; 5.1 h | Count rows for `flaky`; zero on `StoreCorrupt` |
| `data::paths`, `::only_replaces_one`, `::stale_removed`, `::other_run_kept`, `::unlink_proof`, `::drop_proof` | Q6's paths; `--only audit` after a full sweep changes one file and leaves the `sweep` record; a check that then crashes has no file; 5.3 | Skip an unparsable file; wipe the directory; no W0 |

**Worked examples** (sentences 1, 2; "a failing check is reported with the others"; `a`, `b` the
audit and bench commands; specification files present unless said). Default: `spec`, `debt`
measured, five skipped, `flags` as `not built yet`; passed. No specification file: `debt` alone;
passed. `a = false`, `b = true`: four measured, one failure, `checks.bench.passed` true. `a =
false`, `b = "exit 2"`: two failures. `--only audit` with `a = true`: `audit` alone; passed. At
the default: nothing measured, passed, `skipped.audit`, a record under `sweep.audit`.

**The debt figure** (sentence 4): no closure: `units_read` 0, every count 0. One closure with
`verdict` `{waived: 2, advisory: 1}`: 2 and 1. Two with `waived` 1 and 3: 4. Two with `flaky` `[a,
b]` and `[b, c]`: 3. An `ingest` closure with a `baseline` object: `baselines` 1.

**Environment.** The template's and `ORDER.md` 6.4. A job is awaited with `--wait 120`; no test starts a session or
reads `rewrite/spec`. Own runs: `tests/unit/test_gate_sweep_*.py`; before reporting also
`gate-wave`'s and `wave-checks`' tests, `test_gate_registry.py`,
`tests/hooks/test_ordinary_commands.py` and the whole suite, less `tests/cross/`.

## 8. Order of work, and what the builder returns

**Before the builder starts:** the five units of N1 to N5 and `config-set` on the trunk; this plan
corrected for what they built.

**Steps.** (1) Read `G/treejob.py`, `gate_wave.work`, `G/checks/{__init__,reports}.py`,
`gate_spec.measure` and the shipped `sweep-data` schema; report what differs from section 4 before
writing code. (2) `U/sweep_project.py`. (3) `SW/` with `rows`. (4) `GS.work`, `result`,
`sweep_data`, `drop_run` with `job`, `data`. (5) `measure`, the command, `cli`. (6) The corpus
entries; the spec section. (7) `tools/check.py static`, `tools/build.py --check`, `ruff check
--no-cache` over the unit's files, the runs above. **Must not touch:** any existing test; anything
under `rewrite/` but the spec file.

**The return:** the template's seven items; item 6 is GS-1 to GS-6 and WC-2's part; item 7 is "no
cross test written" and any need of N1 to N5 not listed here.

**Open questions, for the user.** (1) The audit has no report format, so the gate cannot say which
vulnerability is critical or fixable; the `finding` decision waits for the triage step and the
checkpoint (D4). If the gate must open it, `commands.audit_report` (SARIF, as `scan_report`) is a
new key and one more judge. (2) Q6's: should an unset audit fail the sweep? No probe (F5).
