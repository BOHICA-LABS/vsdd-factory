# Unit plan: `gate-release` (wave 3; package G6b)

Brief `SP/packages/G6b.md`. Spec (`SP` = `rewrite/spec`): `SP/commands/gate-release.md`, G6b's one file;
`SP/workflows/verify.md`, `SP/topics/{gates,long-commands}.md`, `SP/records/{evidence,baseline}.md`,
D40 (answers 3, 5, 15). Base: trunk `8e1bbf81`, which holds none of the units this one comes after:
**planned against promises**, `gate-wave` 3.3, 3.5, 3.6, `wave-checks` 3.1 to 3.6, `baseline` 3.2,
3.3, `config-set` D8, `verdicts-rest` 3.3 (`RG` = `../wave-2/RESOLUTIONS-gates.md`: P2, P3, P7), and
this wave's (`RG3` = `RESOLUTIONS-gates.md` section 2, read with this plan: Q1 to Q5, Q11).

Paths as `../ORDER.md`; `K` = `G/checks`; `GR` = `G/gate_release.py`; `GL` = `G/gatelib.py`; `TJ` =
`vsdd.gates.treejob`; `BL` = `vsdd.gates.baseline`; `<x>::<n>` = `test_<n>` in
`U/test_gate_release_<x>.py`. `C`: the cycle id; `H`: the measured commit; `IT`: `.worktrees/_integration`.

## 1. Scope

**1.1 Built.** `vsdd gate release [--only <check>] --run <id>`: one job over a table of rows in the
checks `baseline`, `formal`, `perf`, `ui`; the rows the wave gate lacks; one evidence record a
commit, merged check by check; `standing`, which says what is out of date; the `release`
perimeter's measured rounds (`review_rounds`); BL-1.

**1.2 Already there.** Nothing of G6b. At the base `GATES` holds `release`, the clerk's row grants
every gate, `step-results` checks a relayed pass by `evidence_read(subject, gate, sha)`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The `flags` check, F-RUNBOOK | `flags-jobs` (4): rows of 3.3 | `skipped.flags`: `not built yet` (`rows::table`) |
| `--repo`, a hub; `hand_commits` | `hub-state` (4); `hand-commits` (6) | Exit 2 (`cli::usage`); not read |
| A release tag as baseline | `release` (4): a row of `BL.SOURCES` | `BaselineError`: strict (`trace::examples`) |
| Coverage floors; a service's behaviour recorded again (`P3COV-04` parts 3, 7) | `close-out` (6) | D10 (`rows::coverage_refused`); not built |
| The verify survey and checkpoint, `verify.json`, the closure's `proven`; fix stories | `survey-build`, `delivery-governed` (3) | The record, `standing`, `review_rounds`, `findings` with owners |

**1.4 Ordinary use.** Through `dispatch.main` (O1 also `bin/vsdd`) and a real job.

| # | Row (the file that leads to it) | Result | Test |
|---|---|---|---|
| O1 | `gate release --only baseline --run R --wait 540` passes (`verify.md`, `baseline-r<k>`); `--wait 0`, twice (`long-commands.md`) | exit 0, the record under `C.baseline`; pending, then the result | `cli::pass_only_baseline`, `::pending_then_result` |
| O2 | Then `gate release --run R` (`measured-r<k>`): properties, a benchmark, a UI story; either again at that head; after a fix story moved it | the baseline not run again, the others measured; served, no command runs; every due check measured again | `cli::measured_after_baseline`, `::served`, `::fix_round_new_head` |
| O3 | Route `trivial`; a hotfix cycle | `suite`, `traceability` only; `H` is `hotfix/<v>`'s head | `cli::trivial_route`, `::hotfix_target` |
| O4 | `--only perf`, no `commands.bench` | exit 0, the reason in `metrics.skipped`, a record | `cli::nothing_due` |
| R1 | A failing suite, proof, `ui_check` or `docs_check`; a new severe scan result; an uncovered contract; a property with no harness; a regression | exit 1, a failure and a finding each | `job::baseline_first`; section 7's examples |
| R2 | `--repo x`; a hub; `--only nosuch`; no `--run`; a run unknown or ended | exit 2, the gate shape; exit 1, `ok` false | `cli::usage`, `::run_refusals` |

No shell text is read. Two corpus entries are appended, `gate-release-1` (O1's command) and
`gate-release-2` (O2's), at the root, as the clerk; one the base blocks is reported, not added.

## 2. Files

**New.** `GR`; `G/cmd_gate_release.py`; `K/{reports,traceability,scan,properties,formal,bench,perf,release_rows,
baseline_part}.py`; `U/release_project.py`; `U/test_gate_release_{cli,serve,job,rows,rounds,trace,scan,
formal,perf,cmds,part}.py`; `X/test_survey_build__gate_release.py`.

**Extended.** `K/__init__.py` (`wave-checks`'): `command_row` gains 3.7's keywords, defaults today's
behaviour; none of its tests changes. `G/baseline.py`: Q11's two hunks. `TH/cases/ordinary-commands.toml`:
1.4's two entries. **Story-path statements changed:** none but Q11's one condition, if it lies in
`G/gatelib.py` (`flags-story` is cut After this unit for that file). **Generated.** None.

**Spec file.** `SP/commands/gate-release.md` gains D1 to D13, Q1 and Q4 as sentences; "`trivial`, baseline
only" becomes "`trivial`, the suite and traceability (decision D40, answer 3)". Stale elsewhere:
GR-1 to GR-4, GR-8.

**Not touched.** The rest of `G/`, `K/`; `S/`, `D/`, `V/config.py`, `P/schemas/`, `U/`'s builders,
`tools/`: a need there is reported.

**Test support.** `U/release_project.py`, on `U/wave_project.py` and `U/wave_checks_project.py`:
`make(tmp_path, *, route, stories, commands, modules, properties, baseline)` delivers the stories,
writes property files by `catalogue.stamp`, sets the route, opens a `verify` run. Fake tools: `cp
<a file the test wrote> {report}`, `true`, `exit 3`. No fixture.

## 3. Interfaces this unit provides

**3.1 The command and `measure`.** `Command(words=("gate","release"), needs="mounted",
output="gate-result", failure={"gate": "release"})`; `--run` required. `GR.measure(project, subject, run,
*, wait=None, retry="", only="", session_id=None) -> dict`, by `register_gate("release", measure)`,
ignores the subject given and raises for nothing a caller causes. In order: (1) no hub, no `--repo`;
`only` is `""` or a check of `ROWS`; (2) `run_require`: `C` is the run's cycle, the route its
`cycle.json`'s; (3) `commands.test` and a `junit:` report path, as `gate_wave.measure` checks them;
(4) `H` by `GR._target` (N6), the base (D7), the delivered stories by `story_unit.build`; (5) the
rows, their `due`, the stamps, the record at `H`; (6) D8's merge; (7) every selected check stands:
path F, a missing Q4 record or round written first; (8) `jobs.attach(JobSpec(command="gate
release[ --only <check>]", subject=C, commit=H, work="vsdd.gates.gate_release:work", args={cycle,
run, head, base, only}, error_shape={"gate": "release", "subject": C}))`. The command validates
the result; exit 0 on D, E, F.

**3.2 The path table.** One function, `GR.result(...)`, builds B to H. On each: `ok`, `gate`, `subject`
(`""` before the run is read; then Q4's), `passed`, `sha`, `evidence`, `test_output` (the record's
`.log`, or `""`), `failures` (`GL.capped_failures`), `error` (`""` or `failures[0]`), `flaky`,
`findings`, `metrics`.

| Path | `ok`, exit | What it holds |
|---|---|---|
| A usage | false, 2 | The dispatcher's object: `gate`, `error` |
| B not attempted (5.1 a to d, f) | false, 1 | `sha` when `H` is known; `failures == [error]`; `metrics` `{}` |
| D the job runs | true, 0 | `{ok, state: "pending", retry}` alone |
| E measured, every selected check stands | true, 0 | `metrics`: `only`, `route`, `required`, `measured`, `out_of_date` (required checks not standing after the call), `checks` (`{check: "passed" \| "failed" \| "not measured"}`), `rows` (the frame's), `skipped` (`{name: reason}`), `proven` (a count), `findings_total`, `seconds`, `cached`, and Q1's `needs`, `holdout_batches`, `holdout` |
| F served from the record | true, 0 | As E; `measured` `[]`, `rows` `{}`, `cached` true |
| G measured, a check failed | true, 1 | As E; `failures`, `error`, at most 12 findings |
| H could not measure (5.1 d to f, i) | false, 1 | As B, with `sha` |

**3.3 The table.** `GR.ROWS`, a line a row, `("<check>", "<row>", "<module>:<ATTR>"),` between
`# >>> release checks` and `# <<< release checks`, in run order. `baseline`: `build`, `suite`, `lint` (the
targets `dict(gate_wave.CHECKS)` gives, never retyped), `traceability`, `mutation` (3.8),
`coverage`, `scan`, `docs`; `formal`: `harness`, `proofs`, `fuzz`; `perf`: `perf`; `ui`: `ui`.
`release_rows` holds `COVERAGE`, `DOCS`, `UI`, `MUTATION`; `formal` its three. Each target is a `TJ.Check`.
`GR.DESIGN_CHECKS = ("baseline", "formal", "perf", "ui", "flags")`. `GR.ROUTES = {"trivial": {"rows":
("suite", "traceability")}, "hotfix": {"checks": ("baseline",)}, "bugfix": {"checks": ("baseline",
"formal")}}`; any other route, every row.
`GR.required(route) -> tuple[str, ...]`: the checks with a row left. `GR.reviews(route)`: Q3.

**3.4 The record**, by `evidence_write` under subject `C`: `{gate: "release", subject, sha, passed,
patch_id, base, route, flaky, checks: {<check>: {passed, stamp, run, rows: {<row>: "passed" | "failed" |
"<why not due>"}}}}`, the log and the JUnit report beside it. `passed` is 3.5's `complete`. A merge
replaces one check's entry and keeps the others. An `--only` call answers and, after the merge,
also records under `C.<check>` (Q4); `standing` reads `C`'s record alone.

**3.5 `GR.standing(project, cycle, *, head="") -> dict`**, the one reader for a grant; it runs no
project command and never raises: `{ok, error, cycle, sha, base, route, required, checks: {check:
"passed" | "failed" | "due" | "not due"}, out_of_date, complete, proven: [ids],
flaky}`. `head=""` reads `_target`. `passed` means "stands" (D4); `complete`: no required check is
`due` or `failed`; `proven`: D12's set when `formal` stands. Could not read: `ok` false, `complete`
false.

**Rounds** (Q1). The command writes the run's round at `H` into the cycle's `verify` closure when
it answers E, F or G; `GR.review_rounds(project, subject) -> list[dict]` returns them in P7's
shape, each with `proven: list[str]`. The subject is the verify unit's, `""`.

**3.6 The rows.** Findings by `TJ.finding`, level `integration` unless said; `F` is
`.factory/factory.toml`. A due row that cannot measure fails with a finding.

| Row | Due when | Passes | Finding: category, owner; path |
|---|---|---|---|
| `traceability` | always | D9 | `traceability`, `story-writer`, level `spec`; the first contract's file |
| `coverage` | `coverage.min` is not empty | never (D10) | `coverage`, `architect`, level `spec`; `F` |
| `scan` | `commands.scan` set | D11 | `security`, `implementer`; the result's file if in the tree, else `F` |
| `docs` | `commands.docs_check` set | exit 0 | `docs`, `technical-writer`; `F` |
| `harness` | D12's set is not empty | D12 | `formal`, `verifier`; the property file |
| `proofs`; `fuzz` | the set holds a `proof` or `model-check` property; a `fuzz` one | exit 0 | `formal`, `implementer`; `F` |
| `perf` | `commands.bench` set | D13 | `performance`, `implementer`; `F` |
| `ui` | `project.ui`, or a delivered story of the cycle has `ui` | exit 0 | `command_row`'s |

Readers, each raising only its own `ValueError` subclass: `bench.read(path) -> dict[str, Fraction]`;
`scan.severe(path) -> frozenset[tuple[str, str]]`; `properties.due(scope) -> Due(props, manual, suite,
problems)`; `properties.harnessed(tree, config, ids) -> set[str]`. `reports.placed` and
`reports.shell`, for a command that names `{report}`: Q5. `GR.work` calls `perf.reference(ctx,
scope)` before the lanes.

**3.7 Changed promise** (Q5). `checks.command_row` gains `category=`, `owner=` and `shell=`
(`fuzz`: `{seconds}` becomes `limits.fuzz_seconds`); `K/ui.py` and `K/fidelity.py`, its callers,
are unchanged.

**3.8 The baseline's `mutation` part** (BL-1): Q11, which gives the part row
(`baseline_part.ROW`), the field `PartRow.story_gate` and the judgment of `release_rows.MUTATION`.

**3.9 Messages with a remedy** (with D10's and Q5's), each run in its test: `harness: property <id>
has no harness: a tracked file under paths.harness must name <id>`;
`scan: the report <path> is tracked: untrack it (git rm --cached <path>) and run the gate again`;
`perf: benchmark <name> ran at the base and not at the head: keep it, or a person waives the finding`.

## 4. Interfaces this unit needs

**In the base** (each opened). `S/`: `gate_evidence.{evidence_read, evidence_write, evidence_dir,
patch_id, register_gate}`, `runs.run_require`, `cycles.{cycle_read, closures_list}`,
`worktrees.{target_head, set_integration, detached, is_ancestor}`, `story_unit.build`,
`verdicts.changed_files`, `catalogue.coverage(root, include_walled=False)` (`uncovered`,
`unreadable`) and `.entries(root, kind)`, `store.{locked, safe_segment}`. `GL`: `not_attempted`,
`normalize`, `capped_failures`, `record_path`, `report_relative`, `tracked_of_class`.
`jobs.{JobSpec, attach, JobContext.run}`; `D/local.py::LOCK`; `Config.{command, get}`.

**Seams, earlier units**: promises now, real code in section 7's seam tests after the cut.

- **N1 `gate-wave`.** `TJ` as `RG` P2 gives it; `gate_wave.CHECKS`, `LOCK_WAIT`, `integration_is_ours`
  (no signature in its plan: planned as `(root) -> str`, `""` when ours); for Q1, its `needs` rule
  and rotation. A `TJ.Scope` is built as `gate_wave.work` builds it, with `gate="release"`,
  `subject=C`, the cycle's base and stories. A wave row that reads the wave's closure by
  `scope.subject` is a departure.
- **N2 `wave-checks`.** `command_row`; `mutation.{CHECK, scores, Unmeasured, PLACEHOLDER}`;
  `modules.{read, module_of, ModuleMapError}`; `report.MAX_BYTES`.
- **N3 `baseline`** (P3). `load(project, cycle) -> Baseline | None`, `Baseline.contracts`, `.parts`,
  `judge_findings`, `read_sarif`, `sarif_relative`, `BaselineError`, `PARTS`.
- **N4 `config-set`** (After). `commands.{fuzz,scan_report}`, `limits.fuzz_seconds`,
  `coverage.min` (`{}`), `perf.regression_pct` (10).
- **N5 `verdicts-rest`** (After). Its `ROUND_SOURCES["release"]`: Q1's seam test.

**Same wave, `survey-build`** (Q2, Q3). **N6** `worktrees.target_of(root, config, cycle) ->
tuple[str, str]`, called by `GR._target` alone. **N7** `surveys.verify.required_checks`, tied to
`GR.reviews` and called nowhere. Cross test, written here: `X/test_survey_build__gate_release.py`
(its hotfix cycle and its environment: `ORDER.md` 6.1, 6.4).
Takers of what this unit provides: `RG3` section 3.

**One home.** Read, never retyped: the wave rows, the module map, the placeholder, the failure caps,
the SARIF identities, `LOCK`. New shared names: those of 3.3 to 3.8. `scan::tie` holds `severe`'s
pairs to `read_sarif`'s over `baseline`'s fixtures.

**Facts about tools** (`mktemp -d`, Python 3.11.7). `json.loads(text, parse_float=Fraction,
parse_constant=<raise>)` gave `Fraction(1500, 1)` for `1.5e3` and refused `NaN`. Base `0.1`, head
`0.115`, 15 percent: `head > base * 1.15` is true in floats, false exactly (285 such of 1,600).
`(?<![A-Za-z0-9-])VP-012(?![0-9])` over bytes found `// VP-012: p` and `VP-012.`, not `xVP-012`,
`VP-0123`, `A-VP-012`. SARIF 2.1.0, 3.27.10: a result with no `level` takes its rule's
`defaultConfiguration.level`, else `warning`.

## 5. Design decisions

- **D1.** The subject is the run's cycle, as in `feature route`; `H` is the delivery target's head.
  The worker measures in `IT`, set to `H` under `LOCK` (waited `min(ctx.remaining(), LOCK_WAIT)`) with
  `gate-wave`'s proof: the finding schema places a release finding there.
- **D2.** `--only` names a check, never a row. Routes: D40 answer 3 for `trivial`; `verify.md` for
  `bugfix` and `hotfix`.
- **D3. The baseline first, alone.** A call measuring the baseline and others runs the baseline's
  rows, records them, and runs the rest only if they passed (`metrics.skipped`: `the baseline
  failed`). The rows run in `IT` in table order: no benchmark runs beside another command.
- **D4.** A check *stands* at `H` when the record there holds it passed with today's stamp: 16 hex
  digits of the SHA-256 of the lines `<row>\t<due answer>` of its rows and, for `formal`, `<id>\t<method>`
  of D12's set. A pass is served while the commit and what is due are unchanged; a failure never.
  A result's `passed`: every selected check stands.
- **D5.** Evidence is per commit: after a fix round every due check runs again; no pass is carried.
- **D6.** One finding a failing row, but one a severe result and a property (at most 8 a row). A
  result's findings are cut to 12, the rest counted, under item 82's 48,500 bytes
  (`job::findings_cap`: 40 failing properties give 12, `findings_total` 40).
- **D7. The cycle's range.** The base is the `delivery.base`, among the cycle's story closures with a
  `merged_sha`, that is an ancestor of all the others; with none, `H`. Thresholds and "whose module
  changed" are judged from it to `H`.
- **D8.** A selected check with no due row is recorded as passed with its reasons, by the command
  (Q4).
- **D9.** A traceability link is missing when a contract in scope is in `coverage()`'s `uncovered`, or
  `unreadable` is not empty. In scope: every listed contract; with a baseline (`BL.load`), those not in
  its `contracts`. `BaselineError` is strict.
- **D10.** No gate measures coverage. A floor in `coverage.min` (empty by default: D40 answer 5) fails
  the baseline: `coverage: coverage.min is set and coverage is not measured yet: remove the floor`.
- **D11.** With `commands.scan_report`, a result is critical or high when its SARIF `level` is `error`;
  a `(tool, rule)` pair with such a result is severe. The severe identities go to
  `judge_findings(parts["scan"], ...)`; with no baseline each fails. With no key, or no readable report,
  the exit code decides, and a baseline in mode `ids` fails.
- **D12.** The set: properties neither `withdrawn` nor `retired`, of method `proof`, `model-check` or
  `fuzz`, whose `module` has a changed file or cannot be told (no map, no such module, changes
  unknown). One has a harness when a tracked `harness`-class file at `H` holds its id as a whole token.
  `commands.proofs` runs for `proof` and `model-check`, `commands.fuzz` for `fuzz`. `proven` is the set,
  when its three rows pass; `unit`, `property` and `manual` properties are listed, never `proven`. The
  `harness` key is not read: a locked file cannot follow a harness story.
- **D13.** `commands.bench` names `{report}` and writes a JSON array of objects with `name` (unique) and
  `value` (a number, 0 or more); lower is better. The reference is the same command at the base, in
  `.worktrees/_tmp-bench-<job key>`, kept in `evidence_dir(root, "_base")` as `<base12>.<16 hex of
  the command's SHA-256>.bench` and pruned with the base reports. A benchmark fails when `head *
  100 > base * (100 + perf.regression_pct)`, exactly; a name the reference lacks is new, recorded
  and not judged; one in the reference alone fails. A reference run that fails or is killed fails
  `perf` (the base's last output line) and keeps nothing.

**5.1 When it cannot measure, and unexpected input.** A test's rows are its cases.

| | Case | Result | Test |
|---|---|---|---|
| a | `factory.toml` invalid; no `commands.test` or report path | Exit 2; B, the green gate's line | `cli::bad_config` |
| b | The cycle record or a story file does not load | B naming it | `cli::run_refusals` |
| c | No target head; two bases diverged; `H` no descendant of the base | B, the library's line | `rows::base_examples` |
| d | The record at `H` corrupt, or refused at a merge | B or H `the evidence record was refused: <code>` | `serve::corrupt_record` |
| e | `LOCK` busy; `IT` not the tool's; the sandbox | H, `gate-wave`'s lines | `job::cannot_measure` |
| f | `attach` refuses the spec; a row does not load; the limit; a row's function raises (the frame's broad `except`) | B; H; H; G `check <row> crashed: ...` | the same |
| g | No report, an old one, one outside its grammar; no `{report}`; a due row's command unset | The row fails (3.9); no old report is read | `rows::cannot_measure` |
| h | The module map unreadable; changes unknown; a property file unreadable or of an unknown method | Every active property is due; `harness` fails naming the file | `formal::due_examples` |
| i | The reference run fails or is killed; a Q1 to Q3 case | `perf` fails (D13); as the Q says | `perf::no_reference`; the Q's |
| j | A cycle named `spec`; a file `s p/mó.py`; 600 properties; no contract, property or story | Measured; the record fits; base `H` | `rows::odd_names` |

**5.2 Kill points and shared state.** The worker writes, in order: `IT`; outputs in `local/tmp`; the
baseline's merge; the reference; the others' merge; Q4's record; the job result; each file by
rename. The command then writes the round. Killed before a merge: `LOCK` goes with the process,
`attach` starts again, `IT` is forced (`job::kill_mid_measure`). Between the merges: the baseline
stands, the rest is measured (`job::kill_between_phases`). In the reference run: `detached`
removes `_tmp-bench-<key>` first; nothing was kept (`perf::kill_in_reference`). After a merge: served if every selected check
stands (path F writes what is missing), else measured again (`job::kill_before_result`). The
record is read, merged and written under `locked(root, "gate-release.lock")` by worker and command
alike (`serve::two_writers`: two merges at once keep both entries); order `LOCK`, it, `flush.lock`.
An entry is passed or failed; "stands" is computed.

**5.3 Destructive actions** (`job::ownership`, a case each). `set_integration`: `gate-wave`'s proof;
a branch there with an untracked file stays. An old report: its path is built from
`safe_segment(scope.key)`, a regular file. The scan report: unlinked only when `git ls-files
--error-unmatch` fails for it. `_tmp-bench-<key>`: the name holds this job's key; `_tmp-other` stays.

**5.4 Text the unit reads but does not control.** Three grants, all closed; each has `<x>::grammar` and
`<x>::differential` (a second reader from the D sentence, over 300 texts).

- **Bench** (`perf`): UTF-8 JSON of at most `MAX_BYTES`, D13's array and nothing else. Else `BenchError`.
- **SARIF levels** (`scan`): `runs[].tool.driver.name`, `results[].ruleId`, `level` one of the four
  strings, else the rule's default, else `warning`. Else every result is severe.
- **The id token** (`formal`): section 4's pattern over the bytes of each `harness` file.

Exit codes and placeholders are `wave-checks`' G-E and G-P. Outside the grammars, one ledger entry:
benchmarks where higher is better, other report forms; SARIF `security-severity`; D5's carry.

## 6. Findings

**`P3COV-04`** (major). 1 `commands.fidelity`: `wave-checks`. 2 fuzz with `{seconds}`:
`formal::commands`. 3 coverage by criticality: `close-out`, open question 2; D10 meanwhile. 4
`[perf] regression_pct`: D13, `perf::worked_examples`; the budget file: open question 1. 5
`commands.integration`: `hub-run`. 6 the key rows: `config-set`. 7 the recorded service behaviour:
`close-out`. Outcome `left-for-builder`: "Built here: 2, 4 but the budget
file; remainder for `close-out`: 3, 7 (a row of `gate_sweep.CHECKS`); for G7's hub units: 5; for
S1: a budget file, if the user wants one".

**BL-1** (`baseline`'s): Q11; `fixed`. **N4 of `agents-builders`** (how `formal` learns that a
property has a harness): D12; `fixed`.

Written here. **GR-1** (W7) `verify.md`: section 2's `trivial` sentence. **GR-2** (A4)
`P/methods/fuzzing.md` names `commands.proofs`: "`commands.fuzz` runs the target, in a gate"; it and
`proofs.md` gain "Name each property id in its harness file." **GR-3** (S1) `config-keys.toml`:
`commands.bench` "must name {report}", with D13's form. **GR-4** (C2) the `harness` key has no reader;
"proven" excludes `unit`, `property`, `manual`. **GR-5** (G6a) one context manager for `IT` under
`LOCK`; `mutation`'s placeholder code on `reports.placed`. **GR-6** (C1) the evidence schema does not
describe a release record. **GR-7** (G6b) 5.4's open list. **GR-8** (`SP/topics/gates.md`) Q4's
sentences.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `cli::paths`, `::registered` | 3.2 on A to H against the schema; `registered_gate("release")` | B without `findings` |
| `cli::relayed` | The real `step-results` passes a relayed O1 and O4; blocks a pass with no record and Q4's forged pass | Skip D8's merge; record `--only` under `C` |
| `rounds::*`, `part::*`, `cli::hotfix_target`, the cross test | Q1 to Q3 and Q11, each with the tests and breaks it names; N5 | As named there |
| `serve::stamp_examples` | D4: nothing stored; passed at `H`; at another head; failed at `H`; a command set since; a property added since: only the second stands | Ignore the stamp |
| `serve::standing_examples` | 3.4's and 3.5's keys; baseline alone: `complete` false, `out_of_date` `[formal]`, no `proven`; all standing: the ids; a corrupt record: `ok` false | `complete` from `passed` |
| `rows::table`, `::route_examples` | 3.3: the lines load; `trivial` 2 rows, `hotfix` 8, `bugfix` 11, `standard`, `""`, `weird` 13; a wave row gets the cycle's `gate`, `subject`, `base` | `trivial` as `hotfix` |
| `rows::base_examples` | D7: no story, `H`; one; a chain of three, the earliest; two diverged, refused | The first story's base |
| `job::baseline_first`, `::through_real_rows` | D3: a failing suite runs no proof; no bench overlaps a command; the wave rows and `mutation` through their real code | All rows at once |
| `trace::examples` | D9: an uncovered contract fails; a retired one, a dropped story's criterion: not counted; listed by the baseline: passes; a new one beside it fails; `BaselineError`: all count | Skip the baseline filter |
| `scan::level_examples`, `::baseline_new_only` | D11: `error` counts; `warning`, `note` not; absent: the rule's default, else not; unknown: all severe. Inherited passes, new fails; no key: exit 3 fails | Count `warning` |
| `formal::due_examples`, `::token_examples`, `::commands` | D12: draft and changed, due; withdrawn; unchanged; no `module`, due; `manual`, `unit` listed; `proven` needs the three rows. Section 4's five tokens. A failing proof; `{seconds}` is 300 | A substring match; drop `shell` |
| `perf::worked_examples`, `::no_reference` | D13: 100 to 110 at 10 passes; 110.01 fails; 0.1 to 0.115 at 15 passes; base 0: head 0 passes, 1 fails; new: not judged; gone: fails; one base run for two heads, another once `commands.bench` changes; a reference run exiting 3 fails `perf` | Floats; `>=`; key by the base alone; pass with no reference |
| `cmds::ui_due_table`, `::command_row_defaults` | `ui`: neither, `project.ui`, a `ui` story; `docs`' owner; 3.7 leaves `wave-checks`' findings unchanged | `ui` by stories alone |
| Every other test of 1.3, 1.4, 5.1 to 5.4 | As named there, a refusal first accepted with its cause absent | The check or line it names, dropped |

Environment: the template's and `ORDER.md` 6.4. A job is awaited with `--wait 120`; `kill_mid_measure` holds 60 s under
eight suites; `rows::odd_names` has a space and a non-ASCII letter. Own runs:
`tests/unit/test_{gate_release,wave_checks,gate_wave,baseline}_*.py`,
`tests/hooks/test_ordinary_commands.py`; the whole suite once, less `tests/cross/`.

## 8. Order of work, and what the builder returns

**Before the builder starts:** N1 to N5's units on the trunk; this plan corrected for them.
**Steps**, each with its test file: the test builder; 3.7; the rows of `K/`; `GR`'s table, record
and `standing`; `work`; the rounds; the command; 3.8; the corpus entries; the cross test; the spec
file; `tools/check.py static`, `tools/build.py --check`. **Must not touch:** section 2's list; an
existing test.

**The return:** the template's seven items. Item 3 names what the earlier units built otherwise
than N1 to N5; item 4 also searches `SP/` for `baseline only`; item 6: `P3COV-04` in seven parts,
BL-1, N4, GR-1 to GR-8; item 7: the cross test, not run, and N6, N7.

**Open questions** (the user). 1. `perf` runs "when budgets are configured"; the one key is
`perf.regression_pct`. Built: that percent against the same benchmarks at the cycle's base; a file of
absolute budgets would be a new artifact kind. 2. Coverage floors: not asked again. D40, answer
5, leaves `coverage.min` empty, so D10 stands and `P3COV-04` parts 3 and 7 go to `close-out`. No
probe: the wave gate rests on the same platform facts.
