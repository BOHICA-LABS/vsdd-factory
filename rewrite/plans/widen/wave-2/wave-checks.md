# Unit plan: `wave-checks` (wave 2)

Package G6a, with `gate-wave`. Brief: `rewrite/spec/packages/G6a.md`. Spec (`SP` = `rewrite/spec`):
`SP/commands/gate-wave.md`, `SP/topics/gates.md`, `SP/topics/convergence.md`,
`SP/records/baseline.md`, `SP/config/mutation.md`, `SP/artifacts/module-map.md`; the shipped
schemas `finding`, `story-unit`, `wave-gate-data`.

Base: trunk `f8db295b`. The stack's top, `widen/seam-1` (`49c010cb`), holds every file cited here as
the trunk does; `V/config.py` as built at `4ee27b22` differs in the `spikes` rows only. Planned
against the commit. After `gate-wave`: section 3.3 of its plan is the row form (P2 of `RG`,
`RESOLUTIONS-gates.md` beside this plan), planned against as written and corrected for what it
built. Paths as `../ORDER.md`; `K` = `G/checks`; `TJ` = `vsdd.gates.treejob`.

## 1. Scope

**1.1 Built by this unit.** The package `K/`: the wave gate's three measured checks beyond suite,
lint and build (`mutation`, `fidelity` for clone fidelity, `ui`), each a `TJ.Check` joined to the
check table by one row line, and what they share: a "check that is one configured command", the
readers of the module map and of a mutation report. No command, record, schema or event; one
hunk in `G/gate_wave.py`.

**1.2 Already there.** At the trunk commit nothing of G6a; on the stack when this unit is cut,
`gate-wave`'s job, check table and test builder. Section 4 lists what is used.

**1.3 Left out, and to whom.**

| What | Whose | Meanwhile |
|---|---|---|
| `vsdd gate wave`: the job, the lanes, a check's own tree, the finding builder, fix units | `gate-wave` (2), on the stack | Used as built (T26) |
| The baseline's `mutation` part | `gate-release` (3): a row of `baseline.PARTS` over `scores` | No baseline is read (D3) |
| The key `commands.fidelity` (`P3COV-04`) | `config-set` (2) | `Config.command("fidelity")` is `""`: a wave with a service-clone story fails `fidelity` with 3.5's text (T7) |
| `[[component]]` commands (no gate reads them at the base) | WC-3, for G2 and S1 | A component that sets one of the three keys fails that check (T7) |
| Hub and `--repo`; the `flags` check; release `ui`; the sweep's clone fidelity | `hub-state`, `flags-jobs` (4); `gate-release`, `gate-sweep` (3) | The unit reads `scope.config` alone; the last two reuse `ui.CHECK`, `fidelity.CHECK` |
| `P/methods/{mutation,clone-fidelity}.md` | `agents-builders` (2) | WC-1 |

**1.4 Ordinary use.** The entry point is `vsdd gate wave`. Each row is tested through
`TJ.run_checks` with real git, a real integration worktree and a real `JobContext`; U1, U2, R2, U3
and R1 also through `bin/vsdd gate wave` (T26).

| # | Row (the shipped file that leads to it) | Must | Test |
|---|---|---|---|
| U1 | The default configuration (`mutation = ""`, `ui_check = ""`), no `ui` story, no facade story | three not due, no command run | T5, T8, T12 |
| U2 | A story with `ui: true` (the story row of `artifacts.toml`); `commands.ui_check` exits 0 | `ui` passed, run in the measured tree | T5, T10 |
| U3 | `commands.mutation = "<tool> {report}"`, a module map, a touched module at or over its rate | passed, with `metrics.modules` | T11 |
| U4 | U3 with a space and a non-ASCII letter in the project's path and in a source file | passed | T16 |
| U5 | U3 where the range changed no module's file and no source file | not due | T12 |
| U6 | A facade story (`P/methods/service-clone.md`); the fidelity command exits 0 | passed | T8, `x2` |
| U7 | A report whose file keys are absolute under the tree the command ran in | read | T21 |
| R1 | A touched module under its kill rate | failed; finding for `test-writer` | T11 |
| R2 | `ui_check` or the fidelity command exits non-zero | failed; finding | T5, T6 |
| R3 | A `ui` story and no `ui_check`; a facade story and no fidelity command | failed, 3.5's text | T7 |
| R4 | `commands.mutation` without `{report}` | failed, 3.5's text | T13 |
| R5 | The command writes no report, or an old one lies at the path | failed; no old one is read | T14 |
| R6 | A changed source file in no module | failed; finding for `architect` | T15 |

The corpus: none. The unit has no rule and reads no shell text.

## 2. Files

**New** (the unit's lines of `paths.txt`: `K/**`, `U/test_wave_checks_*.py`,
`U/wave_checks_project.py`, one cross test, one section of `SP/commands/gate-wave.md`):

- `K/__init__.py`: `NAMES`, `ROWS`, `command_row`.
- `K/modules.py`, `K/report.py`: the two readers (3.6).
- `K/mutation.py`: `CHECK` (the due rule, the command for a tree of its own, the verdict per
  module), `scores`.
- `K/fidelity.py`, `K/ui.py`: `CHECK`, a due rule each over `command_row`.
- `U/wave_checks_project.py`; `U/test_wave_checks_{rows,mutation,report,modules,commands,gate}.py`.
- `X/test_config_set__wave_checks.py` (`x2`).

**Extended:** `G/gate_wave.py`, `gate-wave`'s, a sanctioned hunk: the three lines of `ROWS`, each
with its comma, between `# >>> wave checks` and `# <<< wave checks`, after `lint`. **Generated:**
none.

**Spec files.** `SP/commands/gate-wave.md` gains one section, "## Mutation, clone fidelity and the
UI check", after "## What it does"; `gate-wave` owns every other sentence. Its sentences:

1. Mutation is due when `commands.mutation` is set and the wave's range changed a file of a module
   of the module map. The command must name `{report}`: the gate puts there the path at which the
   command writes a report in the mutation-testing-elements JSON form. It runs at the root of a
   worktree of its own at the measured commit, because mutation tools rewrite source.
2. A module's kill rate is its detected mutants (`Killed`, `Timeout`) over its valid ones (those and
   `Survived`, `NoCoverage`), over every file of the module in the report. Each module the range
   touched must reach `mutation.kill_rate` for its criticality; one with no valid mutant, or with
   a mutant not run, fails. An untouched module is not judged, and the baseline is not read. A
   changed source file in no module fails the check.
3. Clone fidelity is due when `commands.fidelity` is set, or the wave holds a `facade` story or a
   harness story of method `clone-fidelity`. The tool cannot tell which files are a clone's, so once
   the command is set it runs at every wave gate. It passes on exit 0.
4. The UI check is due when a story of the wave has `ui`. It runs `commands.ui_check` and passes on
   exit 0; the gate does not start the product for it.
5. A due check that cannot measure fails with a finding. A `[[component]]` that sets one of the
   three commands fails that check until component commands are built.

**Not touched:** `G/gatelib.py`, `G/jobs.py`, `S/worktrees.py`, `S/verdicts.py`, `V/config.py`,
`G/treejob.py`, the rest of `G/gate_wave.py`, `P/schemas/`, `tools/`, `U/{_repo,wave_project}.py`.

**Test support.** `U/wave_checks_project.py`, on `gate-wave`'s `U/wave_project.py` (`make`,
`deliver`, `job_context`). `project(tmp_path, *, commands={}, modules=None, changes={},
stories=())` delivers `changes` as the wave's stories, writes the module map, sets `[commands]`
with `_repo.set_keys` and returns the project with a real `TJ.Scope` on the integration tree;
`run(ns, rows=ROWS)` is `TJ.run_checks` over `TJ.load(rows)` with a real `JobContext`. The fake
mutation tool is `cp <a report the test wrote> {report}`. No fixture file.

## 3. Interfaces this unit provides

**3.1 Rows.** `checks.NAMES = ("mutation", "fidelity", "ui")`. `checks.ROWS`: the three row lines
of P2, `("<name>", "vsdd.gates.checks.<name>:CHECK")`, in that order. Each `CHECK` is a
`TJ.Check(name, due, commands, judge, fix_group="integration")`; no row type is defined here.

**3.2 `due(scope) -> str`.** `""` when due, else one line saying why not, which the frame puts in
`metrics.skipped`. It runs no command and never raises for what a project file holds: where it
cannot tell, it answers `""`, and `judge` fails.

**3.3 `commands(scope)` and `judge(scope, ran) -> TJ.Outcome`.** `commands` gives the check's
`TJ.Cmd`s, `[]` when a due check cannot run. `judge` builds the outcome on every path: `failures`
(each at most `gatelib.FAILURE_LENGTH`, each beginning `<check>: `), `findings`, `flaky` `[]`,
`metrics`, folded into `metrics.checks.<name>` (`{}`; `mutation`: `modules`, name to `{criticality,
threshold, detected, valid, score, verdict}`, `verdict` one of `passed`, `under`, `unscored`, and
`unmapped`, at most 20 paths).

| Path | Result |
|---|---|
| Not due | `due` gives its line; no command runs and `judge` is not called |
| Measured, passed | No failure, no finding |
| Measured, failed; could not measure (5.1); the command did not run (`code` -1, or no entry in `ran`) | At least one failure and one finding |
| A dependency failed | `jobs.JobTimeout`, `WorktreeError` leave the frame; `StoreRefused("unsafe_id")` (`scope.key`) |
| A stored record; pending | None: the unit stores nothing; both are the job's |

A failure exists exactly when a finding does. `ok`, `passed` and the exit code are the gate's.

**3.4 `checks.command_row(check: str, key: str, due) -> TJ.Check`.** Its `commands` is one
`Cmd(check, commands.<key>)` in the shared tree; its `judge` passes on exit 0 and fails on any
other code, on an empty command, and on a component that sets the key. `ui.CHECK` and
`fidelity.CHECK` are a due rule and this; `gate-release` reuses them.

**3.5 Findings and messages.** Every finding is built by `TJ.finding(scope, check, clause=...,
category=..., level=..., owner=..., path=..., ...)`, the one builder: severe and placed, so that
`judge()` (`workflow-lib/prelude.js`) holds it blocking or a spec gap. `repro` is `cd <tree> &&
<command>`, or `vsdd -C <root> config --json` for an unset key. `F` is `.factory/factory.toml`.
The lines that name a remedy are exact; T7 and T13 run the remedy.

| Case | category, level, owner; path | Failure line |
|---|---|---|
| Under its rate | `test`, `integration`, `test-writer`; the module's file with the most undetected mutants | `mutation: module <m> (<criticality>) kill rate <score> is under <threshold>: <d> of <v> mutants detected` |
| Unscored; no report; unreadable report | `test`, `integration`, `verifier`; `F` | `mutation: module <m> was touched and has no kill rate: <v> valid mutants, <p> not run`; `mutation: the command wrote no report (exit <n>)`; `mutation: the report cannot be read: <why>; it is kept at <path>` |
| No `{report}` | `spec`, `spec`, `architect`; `F` | `mutation: commands.mutation does not name {report}: put {report}, unquoted, where the command takes the path of its report` |
| Map unreadable; file in no module | `traceability`, `spec`, `architect`; the map, or `F` when it is absent | `mutation: the module map <path> cannot be read: <why>`; `mutation: <n> changed source files are in no module: <files>` |
| Command failed | `integration`, `integration`, `implementer`; `F` | `<check>: commands.<key> failed (exit <n>)` |
| Due and unset; component | `spec`, `spec`, `architect`; `F` | `<check>: commands.<key> is not configured, and the check is due: set it in .factory/factory.toml`; `<check>: a [[component]] sets commands.<key>: component commands are not built` |

**3.6 Readers.** `modules.read(root) -> tuple[Module, ...]` (`Module(name, paths, criticality)`,
frozen); `modules.module_of(mods, rel) -> Module | None`; `modules.ModuleMapError(ValueError)`.
`report.read(path, tree) -> dict[str, Counts]` (`Counts(detected, undetected, pending)` by
tree-relative file); `report.ReportError(ValueError)`; `report.MAX_BYTES = 32 * 2**20`.
`mutation.PLACEHOLDER = "{report}"`. `mutation.scores(scope, ran) -> dict[str, tuple[int, int]]`:
module name to `(detected, valid)` for every module of the map, from the report the command
wrote; raises `mutation.Unmeasured(Exception)` (`clause: str`, `lines: tuple[str, ...]`) for rows
2, 3, 6, 7 of 5.1. `judge` is `scores` plus the verdict. `modules.read` and `module_of` are also
`gate-plan`'s reader of the map (P13).

**Errors.** Only 3.3's exceptions leave a row; T23 and T24 hold "never raises for a corrupt
input". **Changed promises:** none.

## 4. Interfaces this unit needs

**In the code at the base** (each opened): `Config.command(name) -> str`, `""` for an unset or
unknown name (`V/config.py:709`); `Config.get("mutation", "kill_rate")`, always four keys;
`Config.get("component")`. `S/verdicts.py::changed_files(project, since, head) -> list[str] | None`
(`-z`, `--no-renames`). `S/worktrees.py::WorktreeError(code, message)`. `S/store.py::safe_segment`,
`StoreRefused`. `V/globs.py::glob_regex`. `V/project.py::path_class(path, *, root, config)`.
`vsdd.policy.load("artifacts")["module-map"]`. `G/gatelib.py::FAILURE_LENGTH`.
`G/jobs.py::JobContext`, `JobTimeout` (tests).

**Seams.**

- **`gate-wave`** (After; P2): `TJ.Check`, `Cmd`, `OWN`, `Ran(code, seconds, output, cwd)`, `Scope`,
  `Outcome`, `finding`, `load`, `run_checks`, as its plan's 3.3 gives them. Read of `scope`, by
  attribute: `root`, `tree` (the integration worktree, detached at `head`, clean), `config`,
  `subject` (the wave id), `base`, `head` (full commit ids), `stories` (story units; read: `id`,
  `kind`, `ui`, `impl_method`), `key` (the job key). The frame adds and removes the `OWN` tree
  `.worktrees/_tmp-mutation-<key>`, runs the commands in its lanes, and folds the outcome into
  the wave gate data. T26 goes through its real command; a name it built otherwise is a
  departure.
- **`config-set`, `commands.fidelity`** (`RG` 4): a string, default empty. Stood in by a config
  object in T8; cross test `x2`.
- **`gate-plan`** (P13) reads the map through `modules`; `X/test_wave_checks__gate_plan.py` is its.
- **`baseline`.** This unit reads no baseline (D3); `gate-release` adds the baseline's `mutation`
  part over `scores`.
- **Agents group:** WC-1.

**One home for each fact.** Read, not retyped: the module map's path (the registry cell `glob`),
the criticalities (`kill_rate`'s keys), the failure cap, glob matching, the changed files, path
classes. New shared names: those of 3.1, 3.4 and 3.6, each in the module named there;
`K/modules.py` is the one reader of the module map. The one finding builder is `TJ.finding`.

**Facts about tools.**

- `mutation-testing-report-schema.json` of `stryker-mutator/mutation-testing-elements` (read
  2026-11-26): `files` maps a path to `{language, source, mutants}`; a mutant's `status` is one of
  `Killed`, `Survived`, `NoCoverage`, `CompileError`, `RuntimeError`, `Timeout`, `Ignored`,
  `Pending`. Its documentation: detected = killed + timeout; valid = detected + survived + no
  coverage; score = detected / valid.
- Run in a `mktemp -d` directory, Python 3.11.7. `printf '{}' > {report}` with `{report}` replaced
  by `shlex.quote` of a path holding a space, `é` and `'`: the file was written, exit 0; inside the
  user's own double quotes `/bin/sh` exited 2: row 6. `json.loads("[" * 200000 + "]" * 200000)`
  raised `RecursionError`. Over two-decimal thresholds and up to 400 mutants, `k >= t * n` was wrong
  59 times (7 of 50 at 0.14); `Fraction(k, n) >= Fraction(repr(t))` is exact.
- A job adds a detached worktree beside trees that run commands: `gatelib._base_cases`.

## 5. Design decisions

- **D1.** The row form is `gate-wave`'s: it fits the job layer's one command group, and the
  frame owns the trees and the one finding builder.
- **D2.** Names: `ui` is `SP/topics/gates.md`'s; `fidelity` is `P3COV-04`'s key.
- **D3.** Sentence 2 judges the modules the range touched. `SP/records/baseline.md`: the gates
  "apply mutation and coverage thresholds to the modules the cycle touched"; a cycle's waves touch
  what it touches, and release judges the cycle. Thresholds, not differences: the baseline's
  scores are not compared (open question 1).
- **D4.** `commands.mutation` has no report key. The gate gives the path through `{report}`, as
  `commands.run` takes `{port}`, and reads the interchange form mutation tools share, as tests use
  JUnit. No `VSDD_*` variable: `gate-guard` blocks an agent that sets one. The exit code is not
  read: tools exit non-zero when mutants survive.
- **D5.** The command is one `Cmd(tree=OWN)`: suite, lint and build run in the integration tree
  at the same time.
- **D6.** Rates are compared as exact fractions; `CompileError`, `RuntimeError`, `Ignored` count
  nowhere.
- **D7.** No valid mutant, or a `Pending` one, is no rate, and no rate is not a pass.
- **D8.** A changed `source` file in no module has no criticality; none is assumed. It fails as a
  missing traceability link, the release check's word.
- **D9.** Sentence 3 measures too often, never too seldom. Exit code only: no report is specified.
  Sentence 4 is what the green gate does for a `ui` story.
- **D10.** Every failure carries a finding: a failed gate with none reads as a clean pass in
  `converge()`. An empty `commands.mutation` is the project's choice: not due, reported.

**5.1 When it cannot measure, and input it does not expect.**

| # | Case | Result | Test |
|---|---|---|---|
| 1 | `commands.mutation` empty | not due: `commands.mutation is not configured` | T12 |
| 2 | It lacks `{report}` | failed (3.5) | T13 |
| 3 | The module map is absent, unreadable, not TOML, outside G-M | `due` is `""`; failed (3.5) | T12, T24 |
| 4 | git cannot list `base..head`; the time limit | `WorktreeError("git", ...)`, `JobTimeout` leave; the frame removes the tree | T19 |
| 5 | The range changed no module's file and no source file | not due: `the range changed no file of a module` | T12 |
| 6 | No report, whatever the exit (with a readable report the report decides) | failed (3.5) | T14, T11 |
| 7 | The report is over `MAX_BYTES`, not UTF-8, not JSON, too deep, outside G-R | failed (3.5); the file is kept | T21, T23 |
| 8 | A touched module with no valid mutant, or a `Pending` one | failed, `unscored` | T11 |
| 9 | A changed source file in no module | failed | T15 |
| 10 | A space, a non-ASCII letter, `[` or `*` in a path or a module name | read as text | T16, T3 |
| 11 | `scope.key` is no safe segment | `StoreRefused("unsafe_id")`; nothing touched | T4 |
| 12 | A component sets the key; a due check with its command unset | failed (3.5) | T7 |
| 13 | Exit 126, 127, or death by a signal; the command did not run | failed, `(exit <n>)`; `<check>: the command did not run` | T6 |
| 14 | No stories | `ui` not due; `fidelity` by the command alone | T8 |

No broad `except`: `report.read` catches `(OSError, ValueError, RecursionError)`, `modules.read`
`(OSError, ValueError)`, and each raises its own error with the cause.

**5.2 Kill points and shared state.** Only `mutation` writes: (a) `commands` unlinks the old
report, (b) the frame adds the tree, (c) the command writes the report, (d) `judge` reads it and
(e) unlinks it, (f) the frame removes the tree. A kill after (b) leaves `_tmp-mutation-<key>`: the
frame removes it first on the next run of the job (T18); after another head it stays (WC-4).
After (c), step (a) of the next run removes the report: no old or partial one is read (T14). No
record, no lock (the names carry the job key), no state table.

**5.3 Destructive actions.** One: unlinking `<root>/.factory/local/tmp/<key>.mutation.json`. The
path is built here from `safe_segment(scope.key)`, never from text; only a regular file is
unlinked. T4: with key `../x` nothing is touched. The tree's removal is the frame's.

**5.4 Text the unit reads but does not control.** Each is a grant: a gate passes on it.

| Surface | Grammar | Else | Tests |
|---|---|---|---|
| G-R, the report | UTF-8 JSON of at most `MAX_BYTES`; an object whose `files` is an object; each key a relative POSIX path with no empty, `.` or `..` segment, or an absolute path under the resolved tree the command ran in (`ran["mutation"].cwd`); each value an object whose `mutants` is an array of objects with a `status` of the eight. Nothing else is read | `ReportError` | T21, T23; T22: a second checker written from sentence 2, compared over 300 generated reports |
| G-M, the module map | TOML; `module` an array of tables (absent: none); each with `name` (non-empty, unique), `paths` (non-empty; relative globs with no `..` segment), `criticality` (a key of `kill_rate`). Other keys are not read | `ModuleMapError` | T24 |
| G-F, file to module | `glob_regex(glob).fullmatch(rel)`; the first module in file order | row 9 | T25, T15 |
| G-P, `commands.mutation` | holds `{report}`; each occurrence becomes `shlex.quote(path)` | row 2 | T13, T16 |
| G-E, an exit code | `0` | failed | T6 |

All closed: no open surface. Outside the grammar, one ledger entry (WC-5): reports in another form
(cargo-mutants, mutmut, PIT), keys with backslashes, keys absolute elsewhere.

## 6. Findings

None is assigned: the triage file has no entry for the unit, and G6a's one, `S3B-survey-1`, is
`gate-wave`'s. `P3COV-04` is `config-set`'s; handed over: this unit reads `commands.fidelity`. The
builder writes:

- **WC-1** (S1, A4). In `SP/tables/config-keys.toml`, `commands.mutation` gains `meaning = "The
  mutation run. It must name {report}: the path at which it writes a mutation-testing-elements JSON
  report."`. The methods `mutation` and `clone-fidelity` say the harness is that command, and that
  the fidelity command exits non-zero on a mismatch.
- **WC-2** (S1, part of `P3COV-04`). `commands.fidelity`; "(when service clones exist)" in
  `SP/commands/gate-sweep.md` becomes "when it is set".
- **WC-3** (G2, S1). No gate reads `[[component]]` commands.
- **WC-4** (S2c, G1). Nothing removes a `.worktrees/_tmp-*` whose job is gone, or prunes
  `.factory/local/tmp/<key>.*`.
- **WC-5** (G6a, the open list). 5.4's forms outside the grammar.

## 7. Tests

`rows`, `mut`, `rep`, `mod`, `cmd`, `gate` are the six test files of section 2.

| Test | Proves | Break |
|---|---|---|
| T1 `rows::test_path_table` | Every check on every path of 3.3 and 5.1: the outcome's keys and types; failures and findings together; each finding valid against `store.schema_of("finding")`, severe, placed, anchored | a failure with no finding |
| T2 `rows::test_rows` | `ROWS` names are `NAMES` in order and load through `TJ.load`; the three lines stand between the markers of `gate_wave.CHECKS` | drop a row |
| T3 `rows::test_finding_table` | 3.5: each case's category, level, owner, path and exact line | swap two owners |
| T4 `rows::test_unsafe_key_touches_nothing` | 5.3; with a safe key the old report goes | drop `safe_segment` |
| T5 `cmd::test_ui_states` | U1, U2, R2 | pass on `code <= 1` |
| T6 `cmd::test_exit_codes` | G-E: 0, 1, 2, 126, 127, 255, a signal, -1 (not run) | `code in (0, 1)`; pass on -1 |
| T7 `cmd::test_due_and_unset` | R3: passes with the key, fails without, passes after the remedy; a component that sets the key fails | answer not due; drop the component test |
| T8 `cmd::test_fidelity_due_table` | Sentence 3 by hand: facade and command, due; harness `clone-fidelity` and command, due; command alone, due; neither, not due; facade alone, failed; no stories | need a facade story to be due |
| T10 `cmd::test_where_commands_run` | `ui` runs at the resolved `scope.tree`; a mutation command that rewrites source leaves it unchanged | `tree=SHARED` for mutation |
| T11 `mut::test_worked_examples` | The table below | `>` for `>=`; `Timeout` undetected; `round(score, 1)`; `k >= t * n` |
| T12 `mut::test_due_rule` | Rows 1, 3, 5; U5 | not due when the map is unreadable |
| T13 `mut::test_placeholder` | R4 and its remedy | run without `{report}` |
| T14 `mut::test_no_report_and_old_report` | R5: `true` as the command, a passing report planted | drop step (a) |
| T15 `mut::test_source_file_in_no_module` | R6; passes once the file is in a module | ignore unmapped files |
| T16 `mut::test_space_and_non_ascii` | U4, row 10 | plain replacement for `shlex.quote` |
| T18 `mut::test_leftovers` | 5.2: after a real leftover tree and a partial report the run passes; no report and no `_tmp-mutation-*` is left | keep the report after `judge` |
| T19 `mut::test_dependencies_leave` | Row 4 | catch `Exception` in `judge` |
| T20 `mut::test_scores` | 3.6: every module's pair; `Unmeasured` with no report | keep touched modules only |
| T21 `rep::test_grammar` | G-R: each accepted form (U7), each refusal | an unknown status is undetected; match a key by base name |
| T22 `rep::test_differential` | The second checker agrees on every count and verdict | `Timeout` undetected |
| T23 `rep::test_hostile_input` | Too deep, over the cap, not UTF-8, a list at the top: `ReportError` | drop `RecursionError` |
| T24 `mod::test_grammar` | G-M: each accepted form, each refusal | default `low` for a missing criticality |
| T25 `mod::test_first_match_and_ties` | G-F; the path is the registry cell, with no wildcard | a second literal path |
| T26 `gate::test_through_the_command` | U1, U2, R2, U3, R1 through `bin/vsdd gate wave`: `metrics.checks.mutation`, `metrics.skipped`, the findings and one fix unit; no check `not built yet` but `flags` | remove a row line |
| `x2` (cross, not run) | `[commands] fidelity` loads; U6, R2 with the real `Config` | none here |

**Worked examples for T11** (sentence 2; the default rates; one touched module unless said):

| Module, mutants | By hand | Verdict |
|---|---|---|
| medium: 8 Killed, 2 Survived | 8/10 = 0.80 | passed (at the limit) |
| medium: 7 Killed, 3 Survived | 0.70 < 0.80 | under |
| high: 179 Killed, 21 Survived | 0.895 < 0.90 | under (rounding would pass it) |
| rate 0.14: 7 Killed, 43 Survived | 7/50 = 0.14 | passed (the float trap) |
| low: 6 Killed, 1 Timeout, 3 Survived | 7/10 | passed |
| critical: 19 Killed, 1 NoCoverage | 0.95 | passed |
| medium: 8 Killed, 2 Survived, 5 CompileError, 3 Ignored | 8/10 | passed |
| touched, no file of it in the report | no valid mutant | unscored: failed |
| touched: 9 Killed, 1 Pending | one not run | unscored: failed |
| untouched: 10 Survived | not judged | passed |
| two touched, one under | | failed: one line, one finding |
| exit 2 and a report of 10 Killed | the report decides | passed, `exit` 2 |

**Environment.** The template's. Git in the support file gets the explicit environment; commands
run through `JobContext.run`; T16 is the project with a space and a non-ASCII letter; no test
waits on a clock or a port. The unit's run: `cd next && uv run --no-sync python -m pytest -q -p
no:cacheprovider tests/unit/test_wave_checks_*.py`; the full run adds
`--ignore-glob='tests/cross/*'`.

## 8. Order of work, and what the builder returns

**Before the builder starts:** `gate-wave` on the stack; this plan corrected for what it built
(its 3.3, `U/wave_project.py`) and for `config-set`'s key.

**Steps.** (1) `U/wave_checks_project.py`. (2) `K/modules.py`; T24, T25. (3) `K/report.py`; T21 to
T23. (4) `K/mutation.py`; T4, T11 to T20. (5) `command_row`, `K/ui.py`, `K/fidelity.py`, `ROWS`, the
hunk in `G/gate_wave.py`; T1 to T3, T5 to T10, T26. (6) `x2`. (7) The spec section. (8) `uv run
--no-sync python tools/check.py`, `tools/build.py --check`, the unit's run, `gate-wave`'s tests,
the full run. **Must not touch:** section 2's "Not touched", anything else under `rewrite/`, any
existing test: one of `gate-wave`'s that the three rows break is a finding for it.

**The return:** the seven items of the template's section 8. Item 4 reads the new spec section
back sentence by sentence; item 6 is WC-1 to WC-5 with their ids; item 7 is `x2` and any need of
`gate-wave`, `config-set` or `baseline` not listed here.

**Open questions.** 1 (the user). By D3, one changed line in an inherited module under its rate
fails a brownfield wave gate until the whole module reaches it. If such a module should fail only
when it is also under its baseline score, one comparison changes and the unit needs that score of
`baseline`. No probe: nothing here rests on platform behaviour the red gate does not use.
