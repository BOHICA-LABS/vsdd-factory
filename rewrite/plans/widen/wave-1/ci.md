# Unit plan: `ci` (wave 1, package B7)

Brief: `rewrite/spec/packages/B7.md`. Implements `rewrite/spec/packaging/ci.md`; read with it
`packaging/{check-command,tests-python,tests-workflows,tests-lint,cutover-steps}.md`. Base
commit `6d2ae47e`; no slice plan built any of B7. Planned against the trunk commit: the
uncommitted checkout differs in nothing this plan uses. Paths: `N` = `next`;
`CI` = `N/.github/workflows/ci.yml`; `L` = `N/tests/lint`; `P` = `N/plugins/vsdd-factory`.
Commands run from `N/`, the repository root after cutover; `CI` is inert until then.

## 1. Scope

**1.1 Built by this unit.** `CI` with the jobs `static`, `unit`, `workflows`, `validate`; three
lint files that hold `CI` to the tree, compare the validator's report with the roster, and fail
on a fixture git ignores and does not track (`ORCH-9`); the edits of `packaging/ci.md`.

**1.2 Already there.** Nothing of B7: `N/.github/workflows/` holds `.gitkeep`. What the jobs run
exists: `tools/check.py`, `tests/{unit,hooks,lint,conformance}`,
`tests/workflows/universal.test.mjs` and `tests/conformance/conformance.test.mjs`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The `e2e-smoke` job; `e2e.yml`, `release.yml`, `semgrep.yml` | `e2e-smoke` (4); `e2e-story`, `release-tools`, `cutover` | Nothing to refuse; T3 holds that the four jobs read no secret |
| `check.py static` as the spec gives it (ruff, the lint suite) | `lint` (B6, B0), finding CI-F1 | `static` also runs `pytest tests/lint`; T7 fails if no job does. No ruff step: 49 errors at the base |
| The other half of the roster comparison | `lint-close` (6) adds `--complete` to the step | Built and tested (T13), not switched on |
| A root `next.yml`; a live run of `CI` | The orchestrating session (CI-F4) | Section 7 only |

**1.4 Ordinary use.** No shipped file names CI yet; a person meets it by a push or a pull request.

| # | Must work | Test |
|---|---|---|
| U1 | A push to `main` or `develop`, or any pull request, starts the four jobs under the eight check names of 3.1 | T1, T2 |
| U2 | `static`: its three commands pass on the tree | T6, T7; step 5 of section 8 |
| U3 | `unit`, four legs: the launcher step passes; pytest runs every test directory but lint | T4, T7, T8, T10 |
| U4 | `workflows`: Node from `.nvmrc`; every `*.test.mjs` of the two directories runs | T5, T6, T9 |
| U5 | `validate`, two legs: strict validation passes; what is provided is in the roster; the profile cannot fail the job | T11, T13, T14 |
| U6 | A later unit adds a job below the marker and edits no test of this unit (but `lint`: 3.2) | T3 |
| U7 | A new test file in a `testpaths` directory, or a new `*.test.mjs`, needs no edit of `CI` | T7, T9 |

| # | Must be refused | Test |
|---|---|---|
| R1 | A file under `tests/` that git ignores and does not track | T19 |
| R2 | A `testpaths` directory that no job runs, or two run | T7 |
| R3 | A `workflows` glob that matches nothing | T9 |
| R4 | A report naming what the roster lacks (exit 1), or unreadable (exit 2) | T13, T14, T16 |
| R5 | A `unit` leg whose launcher would run another Python | T10 |
| R6 | A job with no fresh checkout first, an unpinned action, a hidden failure; a secret in the four | T3, T12 |

**The corpus.** None: the unit reads no shell text that agents write.

## 2. Files

**New.**

- `CI`: the text below, exactly.
- `L/test_ci_workflow.py`: T1 to T12; pure functions `load_ci`, `check_names`,
  `general_problems`, `pytest_calls`, `coverage_problems`, `render`, `run_step`.
- `L/test_ci_validate.py`: the comparison (3.3), runnable as a script, and T13 to T17. Standard
  library only at import.
- `L/test_ci_fixtures_tracked.py`: `ignored_untracked`, `CACHES`, T18 to T21.

```yaml
# Continuous integration (package B7). Every job starts from a fresh checkout.
name: ci

on:
  push:
    branches: [main, develop]   # develop goes at cutover step X6
  pull_request:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

defaults:
  run:
    shell: bash

jobs:
  static:
    name: static
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v6
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d  # v10.4.0
      - name: Install the locked environment
        run: uv sync --frozen
      - name: Static checks
        run: uv run --no-sync python tools/check.py static
      - name: Lint suite
        run: uv run --no-sync pytest -q tests/lint

  unit:
    name: unit (${{ matrix.os }}, py${{ matrix.python }})
    runs-on: ${{ matrix.os }}
    timeout-minutes: 45
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest]
        python: ["3.11", "3.15"]   # the roster's floor; the newest stable CPython
    steps:
      - uses: actions/checkout@v6
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d  # v10.4.0
      - uses: actions/setup-node@v7
        with:
          node-version-file: .nvmrc
      - name: Install this leg's Python
        run: uv python install "${{ matrix.python }}"
      - name: The launcher's flags select this leg's Python
        run: |
          found="$(cd "$RUNNER_TEMP" && uv run --quiet --no-config --offline --no-python-downloads --python '>=3.11' python -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
          if [ "$found" != "${{ matrix.python }}" ]; then
            echo "The launcher would run Python $found on this leg, not ${{ matrix.python }}."
            exit 1
          fi
      - name: Python tests
        run: uv run --frozen --python "${{ matrix.python }}" pytest -q --ignore-glob='tests/lint/*'

  workflows:
    name: workflows
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v7
        with:
          node-version-file: .nvmrc
      - name: Workflow and conformance tests
        run: |
          shopt -s failglob
          node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs

  validate:
    name: validate (claude ${{ matrix.claude }})
    runs-on: ubuntu-latest
    timeout-minutes: 15
    strategy:
      fail-fast: false
      matrix:
        claude: ["2.1.331", latest]   # the roster's floor; the newest release
    env:
      DISABLE_AUTOUPDATER: "1"
    steps:
      - uses: actions/checkout@v6
      - name: Install Claude Code
        run: |
          curl -fsSL https://claude.ai/install.sh | bash -s "${{ matrix.claude }}"
          echo "$HOME/.local/bin" >> "$GITHUB_PATH"
          mkdir -p "$RUNNER_TEMP/claude-config"
          echo "CLAUDE_CONFIG_DIR=$RUNNER_TEMP/claude-config" >> "$GITHUB_ENV"
      - name: The installed Claude Code is this leg's
        run: |
          have="$(claude --version)"
          echo "$have"
          if [ "${{ matrix.claude }}" != latest ] && [ "${have%% *}" != "${{ matrix.claude }}" ]; then
            echo "Claude Code ${have%% *} is installed, not ${{ matrix.claude }}."
            exit 1
          fi
      - name: Validate the plugin
        run: claude plugin validate --strict plugins/vsdd-factory
      - name: What the plugin provides is in the roster
        run: |
          claude plugin validate --strict --json plugins/vsdd-factory > "$RUNNER_TEMP/validate.json"
          python3 -B tests/lint/test_ci_validate.py "$RUNNER_TEMP/validate.json"
      - name: Plugin directory profile (report, non-blocking)
        continue-on-error: true
        run: claude plugin validate --strict --profile directory plugins/vsdd-factory

# Jobs added by later units go below this line, one job each.
```

**Extended.** None. **Generated.** None.

**Spec files.** `rewrite/spec/packaging/ci.md`, edited with the code:

- "pushes to the integration branch": add "(`main`, and `develop` until cutover step X6)".
- Row `static`: its three commands.
- Row `unit`: the command of `CI`; "every directory of `testpaths` but the lint suite, so the
conformance and cross tests run here. A step before it fails the leg unless the launcher's
own flags select the leg's Python." Time "3 to 10 min". The newest stable CPython is written
in the matrix and moved by hand.
- Row `workflows`: the command of `CI`, "under `failglob`: Node 24 fails on a directory
argument and passes a pattern that matches nothing."
- Row `validate`: "the comparison is `tests/lint/test_ci_validate.py <report>`: nothing the
plugin provides is missing from the roster; `--complete` adds the other half when every
package is built. The floor is installed by version and checked."
- The cutover paragraph: the required list is the eight check names of 3.1, not four.
- New: "Every job starts from a fresh checkout, so a file git does not track fails the job that
reads it; `tests/lint/test_ci_fixtures_tracked.py` fails the same way before the push. A later
unit adds its job below the marker line, under the rules of `tests/lint/test_ci_workflow.py`."

**Not touched.** `N/.github/workflows/.gitkeep`; `tools/check.py`, `N/pyproject.toml`,
`L/roster.toml`; the repository's own `.github/`; `packaging/sample-project.md` and
`check-command.md` (findings CI-F5, CI-F1).

**Test support.** No project builder fits: the tests need a bare git repository with a nested
ignore file, a two-file Node tree and a two-directory pytest tree, built under `tmp_path`. No
fixture file: the sample report is a literal.

## 3. Interfaces this unit provides

**3.1 The workflow.** Triggers: `push` to `main` or `develop`; `pull_request`, any target. Check
names: `static`; `unit (<os>, py<v>)` for `ubuntu-latest`, `macos-latest` and `3.11`, `3.15`;
`workflows`; `validate (claude 2.1.331)`, `validate (claude latest)`. A job fails when a step exits non-zero
or its time limit passes: pytest collecting nothing (exit 5) fails a `unit` leg, a glob with no
match fails `workflows`, and the profile step cannot fail `validate`.

**3.2 How a later unit adds a job.** One job appended below the marker line. In
the existing jobs it may change one thing (`lint` a second, below): add `--ignore-glob='<dir>/*'`
to the `unit` pytest line when its own job runs `pytest <dir>`.
`general_problems(doc) -> list[str]` holds for every job: (G1) `runs-on`, and an integer
`timeout-minutes` of at most 60; (G2) the first step is `actions/checkout@v<n>` with no `with`
key but `fetch-depth`; (G3) every `uses` is `actions/<name>@v<n>` or `<owner>/<name>@<40 hex>`;
(G4) `continue-on-error` only on a step whose name ends `(report, non-blocking)`; (G5) no
`runner.` expression outside `steps`; (G6) in `run` text the only expressions are
`${{ matrix.<key> }}` of the job's matrix; (G7) each step has exactly one of `uses` and `run`.
For the four B7 jobs also: (G8) no `actions/cache` or `actions/download-artifact`; (G9) no
`secrets.` and no `ANTHROPIC_API_KEY`. The runners bring git, sh, bash, dash and a Node; `CI`
adds uv (`static`, `unit`), the leg's Python (`unit`), Node from `.nvmrc` (`unit`, `workflows`)
and Claude Code (`validate`). A test that needs another
tool brings a double or its own job. `static` sets up no Node: no lint test starts it. The
Ubuntu image also has `docker` in
`/usr/bin`, which `/bin` links to, and `node`, `npm`, `npx` in `/usr/local/bin`: a test that needs
a program absent keeps these directories off its `PATH`. When CI-F1 lands, `lint`'s hunk
deletes the `Lint suite` step and makes T7 count `tools/check.py static` as the run of
`tests/lint` (`L/test_ci_workflow.py`, in wave 2's `paths.txt`).

**3.3 The comparison.** `python3 -B tests/lint/test_ci_validate.py <report.json> [--complete]`
from `N/`. `compare(report: object, roster: dict, plugin: str, *, complete: bool = False) -> list[str]`
returns problems and raises `ReportError(ValueError)`, attribute `reason: str`, for a report
outside the grammar of 5.4. `main(argv: list[str], version_info=sys.version_info) -> int` prints
what `evaluate(report_path: str, complete: bool) -> tuple[int, list[str]]` returns, the one
builder of every result. Roster: `L/roster.toml`; plugin name: `name` in the manifest. Lines go
to standard output.

| Path | Exit | Lines |
|---|---|---|
| Every provided name is in the roster, `success` true | 0 | `ok: <a> agents, <s> skills, <w> workflows provided, all in the roster` |
| A provided name the roster lacks | 1 | each: `not in tests/lint/roster.toml: <kind>: <plugin>:<name>` |
| `--complete`, a roster name not provided | 1 | each: `in the roster, not provided: <kind>: <name>` |
| `success` false | 1 | `the validator reported failure` |
| Report, roster or manifest absent, unparsable or outside its grammar | 2 | `cannot measure: <reason>` |
| No argument, a second one, an unknown flag | 2 | `usage: test_ci_validate.py <report.json> [--complete]` |
| Python below 3.11 | 2 | `cannot measure: Python 3.11 or newer is needed` |

`main` never raises (T16). Caught: `OSError`, `UnicodeDecodeError`, `json.JSONDecodeError`,
`tomllib.TOMLDecodeError`, `ReportError`.

**3.4 Messages that say what to do.** T18, per file: `<path>: git ignores this file and does not
track it, so a fresh clone and every CI job lack it. If a test reads it: git add -f -- '<path>'
(from <N>). If it is output, delete it: tests build under tmp_path.` T19 runs the command and
sees the check pass.

**Changed promises.** None: every file is new.

## 4. Interfaces this unit needs

**In the code at the base commit.** `L/roster.toml`: `[platform]
min_claude_code = "2.1.331"`, `python_floor = "3.11"`; `[agents]`, `[skills]`, `[workflows]`.
`N/pyproject.toml`: `testpaths = ["tests/unit", "tests/hooks", "tests/lint", "tests/conformance"]`;
PyYAML is a development dependency. `N/.nvmrc`: `24`. `P/.claude-plugin/plugin.json`: `"name":
"vsdd-factory"`. `P/py/launch.sh`, lines 154 and 175: `"$uv" run`, the five flags of the `unit`
step, `--script …`. `tools/check.py`: `main()` runs `REGISTRY`, ignoring `sys.argv`; `SPEC_DIR =
NEXT.parent / "rewrite" / "spec"`.

**Seams.** Through real code of the base: T10 reads `launch.sh` and runs `uv` (B2); T4 and T17
read the real roster (B6); T6 matches the globs in the real tree (B5, G3). With units built at
the same time: none needed, and no edit of `CI`: `observe`, `export` and `preview` test under
`tests/unit`, `preview`'s Node-driven tests too. Seam 1 adds `tests/cross` to
`testpaths`, and `unit` then runs it with no edit (example E2), so no cross test.

**One home for each fact.** Read, not retyped: the floors (roster), the Python test directories
(`testpaths`), the Node version (`.nvmrc`), the launcher's flags (`launch.sh`), the plugin name
(manifest). `CI` repeats `3.11` and `2.1.331` because a matrix cannot read a file; T4 compares.
New shared names: the eight check names (home `CI`); `general_problems` and `CI_LIVE_VALIDATE`
(`L/test_ci_workflow.py`); the comparison's command line (`L/test_ci_validate.py`); `CACHES`
(`L/test_ci_fixtures_tracked.py`).

**Facts about tools.** Run on 2026-11-25 in a scratch export of the base commit.

- **Node 24.21.0.** `node --test tests/workflows/`: exit 1. With the two globs: 53 pass.
`node --test "tests/nomatch/**/*.test.mjs"`: 0 tests, exit 0. Under `shopt -s failglob` bash
prints `no match: …` and exits 1.
- **pytest 8.4.2.** `--ignore=tests/lint` still collected all 115 lint tests, the directory
being in `testpaths`; `--ignore-glob='tests/lint/*'` none. No tests: exit 5; a missing
directory: exit 4.
- **PyYAML 6.0.4.** `yaml.safe_load("on:\n  push:\n")` has the key `True`, not `"on"`.
- **git 2.50.1.** `git ls-files --others --ignored --exclude-standard -z -- tests` listed a
file ignored by a nested ignore file and a `.pyc`, not an untracked file no rule matches;
the first was gone after `git add -f`; outside a repository exit 128.
- **Claude Code 2.1.332.** Under `env -i`, a scratch `HOME`, an empty `CLAUDE_CONFIG_DIR`:
`claude plugin validate --strict plugins/vsdd-factory` exit 0; `--json` gives `success` and
`provides.{agents,skills,workflows}` as lists of `vsdd-factory:<name>`; with `--profile
directory` exit 1 (`PRIVACY_URL_MISSING`). The steps of `CI` ran as written.
- **uv 0.12.23.** `uv run --frozen --python 3.12 …` built `.venv` on 3.12, `.venv/bin` first on
`PATH`; the launcher's flags then chose it, also under a scratch `HOME`; with neither, the
newest uv-managed Python. The launcher step of `CI`: exit 0 for the right version, exit 1
for `9.99`. The suite was not run whole on 3.11.
- **GitHub, read and not run.** `runner` is not available in `jobs.<id>.env`; `shell: bash` is
`bash --noprofile --norc -eo pipefail {0}`; setup-uv `v10.4.0` is commit `1db35dd8…`;
setup-node's README uses `@v7`; this repository's workflows use `actions/checkout@v6`;
`install.sh | bash -s <version>`; ubuntu-24.04 has ShellCheck, macos-15 has not.

## 5. Design decisions

- **D1.** `static` runs the lint suite itself: `check.py static` runs no pytest at the base.
- **D2.** `unit` runs every `testpaths` directory but lint, not the spec's two, or no job would
run `tests/conformance` and `tests/cross`; by `--ignore-glob`, as `--ignore` does nothing.
- **D3.** `workflows` names files by glob under `failglob` and includes the Node side of the
conformance fixtures; the spec's command fails on Node 24.
- **D4.** Each `unit` leg first proves the launcher's flags find the leg's Python, or the tests
through the launcher could measure another version and pass.
- **D5.** Matrix legs have explicit names, so the required checks are eight, not the four of
risk 13.
- **D6.** Triggers name `main` and `develop`: step X4 merges before X6 collapses the branches.
- **D7.** The newest stable CPython is the literal `"3.15"`, moved by hand.
- **D8.** Claude Code comes from the native installer by version; a step checks the floor leg.
- **D9.** The comparison lives in `L/test_ci_validate.py`: `tools/` is fenced and the unit's
lines give `test_ci_*.py` only. Standard library, so `validate` needs no uv. One-sided, as
L-ROSTER is while packages are built.
- **D10.** The `ORCH-9` check covers all of `tests/` and reports files both ignored and
untracked; a new file no rule matches is left to the commit. Exempt, the closed `CACHES`:
segments `__pycache__`, `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, `.venv`,
`node_modules`; the name `.DS_Store`; suffixes `.pyc`, `.pyo`.
- **D11.** T11 is opt-in (`CI_LIVE_VALIDATE=1`; `gate-guard` blocks setting a `VSDD_` name): a
local suite must not turn red in every worktree when Claude Code updates itself.
- **D12.** `actions/*` pinned by major tag, as the repository's workflows do; others by commit.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| `CI` absent, not YAML, not a mapping, without `jobs` | Failure `ci.yml: <reason>`; nothing skips | T1 |
| Roster without `[platform]`; no `.nvmrc`; `launch.sh` without the flags | The tie test fails naming the file | T4, T5, T10 |
| No `testpaths`; a pytest line outside the grammar | `pyproject.toml has no testpaths: cannot measure`; `unreadable pytest line: <line>` | T7 E6, E7 |
| `bash`, `node` or `uv` not on `PATH` | Failure naming the tool, not a skip | T9, T10 |
| `CI_LIVE_VALIDATE` unset; set, and no `claude` on `PATH` | T11 skips: `set CI_LIVE_VALIDATE=1 to run the validator steps`; failure | T11 |
| Report, roster or manifest malformed; a name not a string, empty, or without `<plugin>:` | Exit 2, `cannot measure: <reason>` | T16 |
| Not a git checkout (a reviewer's scratch copy); git fails otherwise | T18, T21 skip: `not a git checkout: tracking cannot be told`; failure with git's error | T18, T19 |
| A fixture name with a space, a non-ASCII letter or a newline | Read with `-z`, reported whole | T19 |

No broad `except` anywhere.

**5.2 Kill points and shared state.** None: no code of the unit writes a file, a ref or a record.

**5.3 Destructive actions.** None. The remedy of 3.4 is a command a person runs.

**5.4 Text the unit reads but does not control.**

1. *The validator's report* (a grant: it passes the job). Grammar: a JSON object, `success` a
boolean, `provides` an object whose `agents`, `skills` and `workflows` are lists of strings
`<plugin>:<name>`, `<name>` matching `[a-z0-9][a-z0-9-]*`; other keys ignored. Anything else
is `ReportError`, exit 2. Tests: T13, T16, and T15, a second checker written as set
arithmetic from the spec's sentence, compared over 300 generated reports.
2. *The `run` lines of `CI`*, which later units extend (a lint verdict; the job measures). A
pytest call is a line with the word `pytest`: before it only `uv run` and its options, after
it only `-q`, `--ignore-glob='<dir>/*'` and directories `tests/<dir>`; another word is a
problem. A path word starts `tests/`, `tools/` or `plugins/`.
3. *git's list*: NUL-separated paths of `ls-files -z`.

All three are closed.

## 6. Findings

**`ORCH-9`**. Outcome `fixed`: "The check and the fresh checkout are built.
`ci.yml` is inert until promotion; until then a unit's check runs in a worktree cut from a
commit, which is a fresh checkout."

| Part | Disposition |
|---|---|
| 1. The sample's `factory.toml` force-added | Already built: it is in the tree of `6d2ae47e`. T21 |
| 2. A check that every file the tests read under the sample is tracked | `L/test_ci_fixtures_tracked.py`, over all of `tests/`: T18 to T20 |
| 3. The unit job run from a fresh checkout | `CI`, rules G2 and G8: T12 |

**Findings the builder writes** (`rewrite/findings/sources/extra-widen-ci.json`):

- **CI-F1** (major; B0, B6: `lint`). `tools/check.py` ignores its argument: `static` is the
registry only; `ruff check .` finds 49 errors. Resolution: `main(argv)` with the subcommands
of `check-command.md`; ruff clean; then the hunk 3.2 names.
- **CI-F2** (major; B0: `lint` or `release-tools`). After step X3 `SPEC_DIR` is
`<root>/../rewrite/spec`: `policy_tables_are_consistent` raises, so X3's check and `static`
fail; after X8 there is no spec. So do the tests that read `rewrite/spec`:
`tests/unit/test_{policy,state_decisions,cmd_env,state_facade}.py`,
`tests/lint/test_roster_lint.py`, `observe`'s `test_observe_{event_types,stack_files}.py` and the
rules units' `tests/hooks/test_{gate_guard_subcommands,session_rules_core,auto_allow_inputs}.py`;
seam 2's `tests/lint/test_agent_files.py` and `tests/lint/test_seam_2_schema_names.py` (their
`_spec_dir` helpers; finding `seam-2-C1-3`); any other test that reads `rewrite/spec` joins them.
One resolution: before X3 the tables they read get a home under `next/`, looked for first;
nothing is skipped. Test: `check.py` and those tests in a copy laid out as after X3.
- **CI-F3** (done by the orchestrating session). `--ignore=tests/cross` leaves nothing
out once `tests/cross` is in `testpaths`: its commands use `--ignore-glob='tests/cross/*'`.
- **CI-F4** (minor; B0). `rewrite-layout.md` promises a root `next.yml` once the branch is
pushed; it is pushed and the file does not exist.
- **CI-F5** (minor; E1). `sample-project.md` should say that the sample's `factory.toml` is
tracked by a forced add, its own `.gitignore` ignoring `.factory/`.

## 7. Tests

In the files of section 2. A refusal test first sees the same input accepted.

| Test | Proves | Break |
|---|---|---|
| T1 `test_triggers` | U1; `permissions`; the shell; 5.1 row 1 on a copy | `develop` renamed |
| T2 `test_check_names` | The eight names of 3.1, from the matrices and the roster | A `name:` removed |
| T3 `test_general_rules` | U6, R6: the real file; a case per rule G1 to G9; a well-formed extra job | Each rule removed in turn |
| T4 `test_floors_are_the_rosters` | Both floors are strings equal to the roster's; the other Python is greater, the other Claude `latest` | `"3.11"` to `"3.12"` |
| T5 `test_node_from_nvmrc` | Each setup-node step has `node-version-file: .nvmrc` only | `node-version: 22` |
| T6 `test_paths_exist` | Every path word exists; every glob matches a file | `tests/workflow/*.test.mjs` |
| T7 `test_testpaths_coverage`, `test_coverage_examples` | R2, U7, E1 to E7 | The `--ignore-glob` or the `Lint suite` step deleted |
| T8 `test_unit_options` | The `unit` line's options, in a scratch project with two `testpaths`, collect nothing of `tests/lint` | `--ignore=tests/lint` |
| T9 `test_workflows_step` | The step's text in scratch trees: two passing files, `pass 2`, exit 0; no conformance file, `no match`; a failing test, non-zero | `shopt -s failglob` deleted |
| T10 `test_launcher_step` | Its flags equal both `launch.sh` lines; this interpreter's version, exit 0; `9.99`, exit 1 and the message | `exit 1` deleted; a flag dropped |
| T11 `test_validate_steps_live` | U5 under `CI_LIVE_VALIDATE=1`: both blocking steps exit 0, the report passes, the profile step exits 0 or 1 | `--strict` misspelt |
| T12 `test_fresh_checkout_first` | `ORCH-9` part 3: G2, G8 | A step before the checkout; `clean: false` |
| T13 `test_compare_examples` | C1 to C7 | The set difference reversed |
| T14 `test_script_paths` | Each row of 3.3 through `python -B <file>`: exit code, first line | Exit 1 for an unreadable report |
| T15 `test_second_checker` | 5.4 item 1 | A kind left out of `compare` |
| T16 `test_cannot_measure` | The report rows of 5.1; `main` never raises | `provides` defaulted to `{}` |
| T17 `test_sample_report` | The base's report (nothing provided) exits 0 on the real roster | The roster path mistyped |
| T18 `test_tests_tree_is_tracked` | The real tree is clean | An ignored file added in a scratch clone |
| T19 `test_ignored_fixture_and_remedy` | R1, 3.4, with `sample pröject/.factory/factory.toml` | `--ignored` dropped |
| T20 `test_caches_exempt` | `__pycache__/a.pyc` exempt; an ignored `build/junit.xml` reported | `build` added to `CACHES` |
| T21 `test_sample_config_tracked` | `ORCH-9` part 1: `git ls-files --error-unmatch` | The file untracked in a scratch clone |

**Worked examples, coverage** (`ci.md`, row `unit`; each `testpaths` directory in one job).
E1: the four directories, `CI` as written: no problem. E2: `tests/cross` added: none. E3: the
`Lint suite` step removed: `tests/lint is run by no job`. E4: the `--ignore-glob` removed:
`tests/lint is run by 2 jobs: static, unit`. E5: `unit` ignores `tests/team/*`:
`unit ignores tests/team, which is not in testpaths`. E6: no `testpaths`: cannot measure. E7:
`pytest -q -k smoke`: unreadable.

**Worked examples, comparison** (`ci.md`, row `validate`; L-ROSTER: only "none extra" while
packages are built). C1: nothing provided: 0. C2: agent `clerk`: 0. C3: `clerk` and `ghost`: 1,
names `ghost`. C4: workflow `toy-build`: 1. C5: all 20, 13 and 12: 0, also with `--complete`.
C6: 19 agents: 0; with `--complete` 1, names the twentieth. C7: nothing, `--complete`: 1, 45
lines.

**The environment.** The template's. Children get `stdin=DEVNULL`, a 120-second limit, `HOME`
under `tmp_path`, the identity by `git -c`, and a `PATH` of the directories of the tools the test
names (`shutil.which`; in T10 and T11 `sys.executable`'s first) and `/usr/bin:/bin`. T9 to T11
run the rendered text from a file with `bash --noprofile --norc -eo pipefail`; `render` refuses
any expression but `${{ matrix.<key> }}`.

## 8. Order of work, and what the builder returns

Before the builder starts: the base passes every check; nothing else.

1. The pure functions with their example tables (T3, T7, T13), then `CI` as in section 2.
2. The other tests. While working, the unit's own files:
   `uv run --no-sync python -m pytest -q -p no:cacheprovider tests/lint/test_ci_*.py`.
3. The same once with `CI_LIVE_VALIDATE=1`; copy what T11 printed.
4. The edits of `rewrite/spec/packaging/ci.md`.
5. Once, the checks of `ORCHESTRATION.md` section 3 (they are rows U2 to U4), its pytest line
   with `--ignore-glob='tests/cross/*'` (CI-F3).
6. The breaks, in a scratch copy with `rewrite/spec` beside it; T18 and T21 in a scratch clone.

Not to touch: the files under "Not touched"; anything outside the unit's lines of `paths.txt`.

Return the template's seven items; in (4) also a search of `rewrite/spec/` for
`node --test tests/workflows/` and `pytest tests/unit tests/hooks`.
