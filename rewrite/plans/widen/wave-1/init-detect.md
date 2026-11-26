# Unit plan: `init-detect` (wave 1, package S1)

Brief `rewrite/spec/packages/S1.md`; spec (`rewrite/spec/`) `commands/init.md`,
`topics/{state-directory,project-configuration,importer,long-commands,gates}.md`,
`tables/config-keys.toml`, `skills/setup.md`. Base `6d2ae47e`; nothing of the checkout's uncommitted
work was planned against. One promise is a plan's: `rewrite/plans/step-6/first-run.md` 3.1, whose
loader calls the real `init`. Builds on `rewrite/plans/step-3/state-core.md`. Paths as
`../ORDER.md`; `RS` is `RESOLUTIONS-state.md` here, the wave's promises.
`F` is `factory-artifacts`, `RC` `factory-artifacts-rc`. Tests: `i`, `m` are `U/test_init.py`,
`U/test_mount.py`; `f`, `t`, `c`, `l` are `U/test_init_detect_{fresh,trials,checks,cli}.py`; `t:x` is
`test_x` there.

## 1. Scope

**1.1 Built by this unit.** `vsdd init --fresh`; detection of the five `[commands]` keys the key table
marks "detected", each candidate run once; four checks on every path of `init` (the JUnit report,
the port of `commands.run`, tracked files in no path class, what the trials left); the identity
check where a commit is made; a refusal of a second, unrelated state branch.

**1.2 Already there.** `S/cmd_init.py`, `S/detection.py` (it detects no command), `S/mount.py`,
`U/_repo.py` and the tests in `i` and `m`, as `step-3/state-core.md` 3.3 and 3.6 describe them.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| `init --hub` | `hub-state` (4) | Unknown option: exit 2, nothing written. `l:hub` |
| State on a remote not named `origin`; `--remote`, `--label`, T-JOIN (`D33-12`, `D33-14`) | `team-core` (2) | Plain `init` refuses to create (R2, D8). `i:other_remote` |
| Detection of `[release]` | Nobody named: D10 | The loader's defaults, as today |

**1.4 Ordinary use.**

| Must work | Led to by | Test |
|---|---|---|
| `vsdd init --auto-allow <scope>` on a new project | spec `skills/setup.md` step 2 | `l:launcher` |
| The same on an initialised project: nothing written, checks reported | steps 2, 3 there | `c:ready` |
| `vsdd init` on a fresh clone mounts `origin`'s branch | the same | `i:init_origin_mount` (exists), `c:mounted` |
| Pre-1.0 state: `legacy`, exit 1 | spec `commands/init.md` | `i:init_legacy_converts_nothing` (exists), `l:keys` |
| A person's `vsdd init --fresh` on a mounted pre-1.0 project | spec `topics/importer.md` | `f:legacy` |
| The story loader: `run_init` on the sample, then a clean checkout | `step-6/first-run.md` 3.1 | `i:sample_clean` |
| `make_project` (33 test modules): the same file text | `U/_repo.py` | `t:no_marker` |

Must be refused, exit 2, nothing changed: `init --fresh` from a tool call (a caller marker, or no
terminal), also as `--fre` (`f:person`); over uncommitted files in the mount (`f:uncommitted`); while
`RC` exists (`f:rc_exists`); creating with no git identity (`i:create_no_identity`); creating while
another remote holds the state (`i:other_remote`).

**The corpus.** None: no shell text is read.

## 2. Files

- **New.** `U/_fresh_repo.py`; the test files `f`, `t`, `c`, `l`.
- **Extended.** `S/detection.py`: all of 3.2; `render_config` gains the keyword `values`; `_toml_value`
  gets `ensure_ascii=False` (5.1 row 9). `S/mount.py`: adds 3.3. `S/cmd_init.py`, five edits and no
  other: (e1) `_configure` adds `--fresh` (`store_true`); (e2) `_fields` gains `*, report=None` and the
  keys of 3.1 (by default empty, the checks `check_fields(root, problem=...)`), and the partial, ready
  and final returns pass `report=`; (e3) the early identity check is deleted and stands at the top of
  the `tip is None` branch, after the `unmounted` refusal and the R2 check; (e4) the `render_config`
  line becomes a call of `detect_and_render`; (e5) after the two `.git` checks,
  `if args.fresh: return _run_fresh(inv, args, root)`. New there: `_measure` (loads the mounted file,
  calls `check_fields`), `_FRESH_STEPS`, and `_run_fresh`, in this order: `require_person`; R3; R5,
  R4; R1; `detect_and_render`; the loop of 5.2. `mount_state`, `ensure_excludes`, `_create_branch`
  stay module attributes: tests patch them. `i`, `m`: tests added, none changed. `U/_repo.py`: nothing.
- **Generated.** None.
- **Spec files** (asked of the planning close for `paths.txt`). `commands/init.md`: "Detection" gains
  D1, D2, D3, "left modified, or untracked and not ignored" (D5) and the port check's limit (5.4 S2);
  "Writes" gains D6; "Exit behaviour" gains: the identity is needed only to create; R2 "until team
  use is built"; the result's keys are the code's. `topics/state-directory.md`: `AU-P2-16`.
- **Not touched.** `S/gitrun.py`, `S/artifacts.py`, `V/config.py`, `V/policy/`, `G/`, `C/dispatch.py`,
  `P/schemas/`, `tools/`: a need there is reported.

**Test support.** `U/_fresh_repo.py` (`make_project` runs `init`, so it does not fit). It has
`repo` (one commit, no `init`); `state_branch(root, files, *, mount)` (plumbing as
`_create_branch`; `worktree add --orphan` needs git 2.42); `bare_remote`; `tool(bin_dir, name,
script)` (a `sh` stand-in); `cli(root, *args, tty=True, caller=None)` (in process); `launcher`
(`P/bin/vsdd`). No fixture file.

## 3. Interfaces this unit provides

### 3.1 `vsdd init [--fresh] [--auto-allow off|core|extended]`

Every path that prints an object has these keys, built by `_fields` alone: `state`, `root`, `config`,
`renamed` str; `created`, `mounted` bool; `detected` dict; `undetected`, `next`, `remote_branches` list
of str; `trials` list of `{key, command, tail: str, started, cut: bool, exit: int | null}`; `checks`,
four `{id, status, message}` in the order below; `unclassed`, `leftovers` list of str, sorted, 50 at
most; `unclassed_count`, `leftovers_count` int, the totals.

| Path | `ok`, exit | Values |
|---|---|---|
| Created, also by `--fresh` | true, 0 | `created`, `mounted` true; `detected`, `undetected`, `trials` measured; `run-port` `unset`. `--fresh` adds `renamed` (`RC`'s name or `""`), `remote_branches` (`state_remotes`), a `next` line a remote |
| Mounted an existing branch; lost the create race | true, 0 | `created` false; checks from the mounted file; `detected`, `trials` empty, or this run's after a lost race |
| Nothing to do | true, 0 | `created`, `mounted` false; checks from the mounted file |
| Legacy; partial | false, 1 | `next` as today; four checks `unmeasured`; lists empty, counts 0 |
| Refused; git failed; usage | exit 2 | The dispatcher's `{"ok": false, "error": ...}`; no other key |

Pending, cached: none. `checks` never change `ok` or the exit code (missing commands are a state) and
are measured on every path with a file that loads. `test-report`: `ok` (the trial wrote a new report
holding a test), `unmeasured` (the trial was cut, or the key is set and no trial ran), `absent` (the
pair was dropped), `unset`. `run-port`: `ok`, `missing`, `unset`; `unmeasured` when the mounted file
does not load. `path-classes`: `ok`, `unclassed`, `unmeasured`. `trial-leftovers`: `ok`, `left`,
`unset` (no trial ran), `unmeasured`.

**Errors.** A `GitError` in a step of `--fresh` becomes the `Refuse` R6, one in `state_remotes`
`cannot list the remotes: <stderr>`; `mount_state`'s on the plain path stays an internal error.

**Messages**; a K13 test runs each remedy. R1 is as built.

- R2: `the state branch is on the remote <names>, not on origin: run git remote rename <name> origin,
  or vsdd init --fresh to start clean`.
- R3: `RC exists: run vsdd init to finish an interrupted clean start, or git branch -m RC
  <other-name> to start clean again`.
- R4: `<root>/.factory holds <n> uncommitted file(s): <the first 10>; commit, move or delete them
  and run vsdd init --fresh again`.
- R5: `<root>/.factory is not this repository's state mount; move it aside and run again`.
- R6: `git refused to <step>: <stderr>; run vsdd init --fresh again`.
- `run-port` `missing`: `commands.run names neither {port} nor $VSDD_PORT: write PORT=$VSDD_PORT
  <command> or <command> --port {port}`.
- `next`, for a remote `r`: `shlex.join(mount.rc_push_command(r))` (3.3).

### 3.2 `vsdd.state.detection` (for `importer`, `doctor`, `status`)

```python
TRIAL_KEYS = ("build", "test", "lint", "format_check"); TRIAL_SECONDS = 12; LIST_CAP = 50
@dataclass(frozen=True)
class Detection:  # text, detected, undetected: as render_config returns them
    text: str; detected: dict; undetected: list[str]; trials: list[dict]
    report: dict  # test-report's {"status", "message"}
    leftovers: list[str] | None  # None: not measured
def candidates(root) -> dict[str, str]  # "commands.<key>" -> text, before any trial
def run_trials(root, found, *, seconds=TRIAL_SECONDS) -> list[dict]
def detect_and_render(root, auto_allow=None) -> Detection
def run_port_check(command: str) -> str  # "unset" | "ok" | "missing"
def unclassed_files(root, config) -> list[str]  # `git ls-files -z` paths whose path_class is None; raises GitError
def check_fields(root, *, config=None, problem="", detection=None) -> dict  # 3.1's five check keys
def render_config(root, auto_allow=None, *, values=None)  # values: (detected, undetected)
```

**The rendered file** (step 6's `set_key` and `cycles`, which fills unset keys, rely on it): every key
of every fixed section once, as one line `key = <value>` under its `[section]`; unset is `key = ""`.

### 3.3 `vsdd.state.mount` (for `team-core`, `status`)

`RC_BRANCH`. `state_remotes(root) -> list[str]`: the names `git remote` prints whose
`refs/remotes/<name>/F` exists, sorted; raises `GitError`: who holds the branch, not where to push
(`commits.push_remote`). `rc_push_command(remote: str) -> list[str]`: `["git", "-c",
"core.hooksPath=/dev/null", "push", remote, "refs/remotes/<remote>/F:refs/heads/RC",
":refs/heads/F"]`, the one home of that command, promised to `records-locks` (`RS`).
`is_state_mount(root) -> bool`, never raising: `<root>/.factory/.git` is a regular file whose
gitdir is directly under `<root>/.git/worktrees/`, with a `gitdir` file pointing back and
`commondir` `<root>/.git`. `__all__` stays `["detect"]`.

### 3.4 Changed promises (callers by `git grep` at the base)

`init`'s object gains eight keys, loses none (`_repo.run_init` reads the exit code, step 6 `state`).
Four paths ask for no identity. Plain `init` may refuse (R2) or detect commands: the sample and
`make_project` have `origin` or no remote, and no toolchain marker.

## 4. Interfaces this unit needs

**In the code at the base** (each opened). `C/dispatch.py`: `Refuse`, `Reply`,
`Invocation.require_person(what)`; its parser accepts a unique prefix of an option. `S/gitrun.py`:
`git`, `GitError`. `V/config.py`: `loads`, `load`, `ConfigError`, `Config.command(name)`.
`V/project.py`: `path_class(path, *, root, config)`. `G/jobs.py` (state code may import it):
`JobContext(root, key, args, config, log, deadline, guard, limit_seconds=None, on_command=None)`;
`.run(command, *, cwd, env=None, output=None) -> CommandResult(returncode, seconds, output)` runs
`/bin/sh -c` in its own session, standard input closed, calls `on_command(pid)`, and at the deadline
kills the group (TERM, five seconds, KILL) and raises `JobTimeout`; `command_env(root, config)`;
`DEFAULT_WAIT = 100`. `G/gatelib.py`: `dirty_files(tree, config)`, the clean-worktree rule
(`config=None` excepts no report). `G/junit.py`: `read_report(path)`, `JUnitError`.

**Seams.** Nothing is needed of a unit built at the same time. Provided (`RS`): `rc_push_command` to
`records-locks`, which writes the cross test. Through the real code of base units: `t:cut`, `t:env_cwd` (G1); `t:leftovers` (`dirty_files`); `t:pair` (`read_report`).

**One home.** Existing homes: those above, `mount.STATE_BRANCH`, `config.SPECS`. New shared names:
those of 3.2 and 3.3, and the table `_TOOLCHAINS` in `S/detection.py`. `is_state_mount` states again
the four facts `_is_interrupted_mount` checks, which may not be rewritten; `m:is_state_mount` holds
them equal.

**Facts about tools** (run in `mktemp -d` directories; git 2.50.1, macOS, no user configuration).
- F1. `/bin/sh -c nosuchcmd` exits 127; a file that is not executable, 126.
- F2. `git branch -m F RC` with `F` checked out in a linked worktree exits 0 and the worktree
  follows; with `RC` existing it exits 128.
- F3. `git worktree remove .factory` exits 0 and deletes an ignored file inside; with an untracked
  file inside it exits 128.
- F4. `git status --porcelain -z --untracked-files=all --ignored` prints `!!` entries for ignored
  files, `??` for untracked ones, nothing in a clean tree.
- F5. `git show-ref --verify --quiet <ref>` exits 0 for a ref that exists, 1 otherwise. `git remote`
  prints a name a line; `a$b`, `a;b`, `team/up` are accepted names, `a b` is not.
- F6. `tomllib` rejects what `json.dumps("a😀b")` writes ("not a Unicode scalar value") and reads the
  `ensure_ascii=False` form back.
- F7 (run at the planning close; `RS`, section 4). The line of 3.3 deleted the remote's `F`, made
  `RC` there and removed the tracking ref of `F`; without `core.hooksPath` a failing `pre-push`
  stopped it.

## 5. Design decisions

- **D1. A trial is one `JobContext.run`** in the project root, with `command_env`, a configuration of
  defaults (`loads("schema = 1\n")`) and output to a `tempfile.TemporaryDirectory`: one runner, one
  kill rule (K8). A command has started when its exit is neither 126 nor 127, or when it is cut still
  running after `TRIAL_SECONDS`. Four trials of 12 seconds, each with the five of the kill, fit the
  default wait of 100 (`jobs.DEFAULT_WAIT`; spec `topics/long-commands.md`).
- **D2. A candidate that does not start stays empty,** in `undetected`: code never rewrites a set key.
  Whether a detected `paths` value is "unset" for an approved toolchain is `cycles`' one question.
- **D3. `test` and `test_report` are written together or not at all:** a `test` alone would stay when
  the approved toolchain fills `test_report`. A trial that ended must have left a new report (absent
  before, or its size or mtime changed) holding a test. A cut trial writes the pair as `unmeasured`:
  the red gate measures it (`gatelib._require_report`).
- **D4. The toolchain table.** For each key the first row with a candidate wins. `<pm>` is `pnpm`
  with `pnpm-lock.yaml`, `yarn` with `yarn.lock`, else `npm`; `<py>` is `uv run ` with `uv.lock`,
  `poetry run ` with `poetry.lock`, else `python3 -m `.

  | Row, when | build | lint | format_check | test; test_report |
  |---|---|---|---|---|
  | `Makefile` (`<t>` is `make`), then `justfile` or `Justfile` (`just`), has the target | `<t> build` | `<t> lint` | `<t> format-check`, else `<t> fmt-check` | none |
  | `Cargo.toml` | `cargo build --workspace` | `cargo clippy --workspace --all-targets -- -D warnings` | `cargo fmt --check --all` | `.config/nextest.toml` has a string `profile.ci.junit.path`: `cargo nextest run --workspace --profile ci`; `junit:target/nextest/ci/<path>` |
  | `pyproject.toml` | none | `[tool.ruff]`, `ruff.toml` or `.ruff.toml`: `<py>ruff check .` | the same: `<py>ruff format --check .` | `[tool.pytest]`, `pytest.ini` or `conftest.py`: `<py>pytest --junitxml=build/junit.xml`; `junit:build/junit.xml` |
  | `package.json` | script `build`: `<pm> run build` | script `lint`: `<pm> run lint` | script `format:check`: `<pm> run format:check` | script `test`, `jest-junit` a dependency: `<pm> test`; `junit:junit.xml` |
  | `go.mod` | `go build ./...` | `go vet ./...` | `test -z "$(gofmt -l .)"` | `go-junit-report` on the trial's `PATH`: `go test -v ./... 2>&1 \| go-junit-report -set-exit-code > junit.xml`; `junit:junit.xml` |

- **D5. Leftovers are what `dirty_files` lists after the trials and not before** (after, with the
  written configuration: a kept report does not count), modified files included. `init` removes none.
- **D6. `--fresh` deletes nothing uncommitted and touches no remote.** It unmounts only a state mount
  whose status (F4) is empty (R4); a `.factory` that is neither one, nor absent, empty or an
  interrupted mount, is R5. It renames with `-m` and lists the remotes still holding `F`. With no
  local `F` it creates, which also finishes an interrupted run. It detects before its first write.
- **D7. Identity is checked where a commit is made** (`S3B-state-core-4`), before the trials: three
  lines move in story-path code, nothing else in `_run`.
- **D8. Until `team-core` reads every remote, plain `init` refuses to create** when a remote other
  than `origin` holds `F`: two state histories could never be joined. A branch `init` creates gets
  no upstream: with several remotes T-REMOTE refuses the first push, naming `git config`
  (`records-locks` M2); `commands/init.md` says so.
- **D9.** Lists stop at 50 with the total beside them; a trial's `tail` at 400 characters.
- **D10. `[release]` is not detected: an open question.** The spec says `init` detects it and names
  no unit or detected value (`conflicts/records-repair.md` part 2); a detected version file becomes
  a protected path. Who builds it, for which keys?

**5.1 When it cannot measure, and input it does not expect.**

| # | Case | Result | Test |
|---|---|---|---|
| 1 | A build file is unreadable, over 1 MB, not UTF-8, invalid TOML or JSON, or has a table for a string; the nextest `path` is absolute or holds `..` | No candidate; `candidates` catches `(OSError, ValueError)` | `t:bad_files` |
| 2 | A trial exits 126 or 127, or `JobContext.run` raises `OSError` | `started` false, `tail` the error; the key stays empty | `t:started` |
| 3 | A trial runs past 12 seconds | Group killed; `cut` true, `exit` null; the key is written | `t:cut` |
| 4 | The report is absent, unchanged, unparsable or holds no test | Pair dropped; `absent` with the reason | `t:pair` |
| 5 | `git status` fails around the trials; `git ls-files` fails | That check `unmeasured`, its list empty | `t:leftovers_blind`, `c:unclassed_blind` |
| 6 | The mounted file is absent or invalid | Three checks `unmeasured`, with the loader's message; `state` stays `ready` | `c:bad_config` |
| 7 | No tracked file; no candidate | `path-classes` `ok`; `trials` `[]`, `trial-leftovers` `unset` | `c:unclassed`, `i:sample_clean` |
| 8 | Over 50 unclassed files or leftovers; long or non-UTF-8 output; a remote named `a$b`, `a;b`, `team/up` | D9, decoded with replacement; the `next` line quoted | `c:cap`, `t:tail`, `f:quoted`, `m:state_remotes` |
| 9 | A space, a non-ASCII letter, a character outside the BMP in a directory name, a file name, a command | The file loads and gives the value back (F6) | `t:names` |
| 10 | `git remote` or `show-ref` fails in the create branch; `--fresh` cannot read the mount's status | `Refuse`, nothing written; never "no remote" or "clean" | `i:remotes_blind`, `f:blind` |
Broad handlers in the new code: row 1, and one `except BaseException` in `run_trials` that kills the
trial's group and raises again.

**5.2 Kill points and shared state.** Plain `init`: trials, then the writes as built and tested. A
kill in the trials leaves nothing of the tool's: a `KeyboardInterrupt` kills the trial's group
first; a SIGKILL of `init` leaves the project's own command running to its end. `--fresh` is one
loop over `_FRESH_STEPS`, rows `(name, needed(root), do)`, each run when `needed`: `unmount`
(`is_state_mount`), `rename` (a local `F`), `create` (no local `F`), `mount` (not `mounted`); R3 is
checked before the loop.

| A kill leaves | `F` | `RC` | `.factory` | `init --fresh` then | Plain `init` then |
|---|---|---|---|---|---|
| After `unmount` | old | no | absent | rename, create, mount | mounts the old branch, or reports `legacy` |
| After `rename` | no | yes | absent | create, mount | creates; with a copy on `origin`, mounts that |
| After `create`, or inside `worktree add` | new | yes | absent, or a pointer | refuses R3, which names `vsdd init` | mounts: ready |

The old commit stays reachable from `RC` or `F`. No record has two writers.

**5.3 Destructive actions,** each with its proof, checked first, and the test in which it fails.
`git worktree remove <root>/.factory`, never `--force`: `is_state_mount(root)`
and an empty status (F4); `f:uncommitted`, `f:no_mount`. `git branch -m F RC`, never `-M`: no
`refs/heads/RC` (git refuses too, F2); `f:rc_exists`. `killpg` of a trial: the pid `on_command` gave
for the child this call started and has not reaped; `t:interrupt`.

*Amended 2026-11-26 by the orchestrating session (findings `WR-init-detect-15`, `-C2-2`).* A trial cut
at its deadline is a second `killpg`: `_one_trial` calls `_kill_group` on the `JobTimeout` path, before
it marks the trial cut. `JobContext.run` has reaped the leader by then and sends KILL only while the
leader still lives, so a member that ignores TERM outlives a leader that dies of it. The proof: a
process-group id is not reused while any member of the group lives, so the signal reaches only what
this trial started; when no member is left the call answers `ESRCH`, which is caught. What is left
outside the proof, and said in the code's comment: once no member lives, the id is free, and a new
process that took it and made itself a group leader in the moment between the runner's reap and this
call would be signalled. `_kill_group` holds no `killpg(pid, 0)` probe: it adds nothing to the catch
of `ESRCH`. The test: `t:cut` runs a trial whose member ignores TERM while its leader dies of it, and
asserts nothing of it is left within 15 seconds. The runner's own gap (KILL sent to the group before
the leader is reaped, for gate commands too) is `jobs-rest`'s (G1, wave 2; ledger entry `ORCH-12`).

**5.4 Text the unit reads but does not control.**

- **S1. Build files.** Rests on it: a candidate, which the trial and the red gate measure. Grammar: a
  target is a line matching `^(build|lint|format-check|fmt-check)([ \t][^:=\n]*)?:(?!=)`; a script is
  a string under `scripts`; the keys D4 names. Everything else: no candidate. `t:bad_files`, `t:rows`.
  *Amended 2026-11-26 (finding `WR-init-detect-C2-3`):* a line that sets a target-specific variable is
  not a target, in any of make's spellings (`build:: X = 1`, `build: export X = 1`, `override`,
  `private`, `unexport`, `:=`, `::=`, `:::=`, `+=`, `?=`, `!=`). Three review passes each found
  another spelling, so the cases are no longer chosen by hand: `t:rows` and `t:bad_files` run one
  corpus through `_target_of` and through `make -n -f <file> <target>` (skipped where `make` is not
  installed) and assert a target exactly when make does not answer "No rule to make target".
- **S2. `commands.run`.** Rests on it: a reported status, no grant and no block; the port is measured
  when the product starts (`G/env.py`). Grammar: the text holds `{port}`, or `$VSDD_PORT` or
  `${VSDD_PORT` with no name character after. Everything else: `missing`, with the remedy. Known
  forms outside, for the spec's limit and one ledger entry: a quoted `'$VSDD_PORT'` reads `ok`; a
  product that reads the variable itself reads `missing`. `c:port`.
- **S3. git's output:** `git remote` and the exit of `show-ref` (F5), the `-z` lists of `dirty_files`
  and `ls-files`; a remote is never taken from a ref name.

All three are closed. The option's spelling is not read: `require_person` is asked for the parsed
flag, so a prefix is refused.

## 6. Findings

**`S3B-state-core-4`.** `fixed` when all hold: no identity is
asked for (1) on the ready path, (2) to report legacy or partial, (3) to mount; (4) creating refuses
before anything is written; (5) the sentence of section 2 stands in spec `commands/init.md`. Tests:
the four `i:*_no_identity`.

**`AU-P2-16`** (spec text only, `topics/state-directory.md`). The paragraph from "the branch was never
what cost the effort" to "written at mount." becomes that first sentence and the two-column table of
`rewrite/history/design-v1/state.md` lines 237 to 246, copied, with these changes only: "(2.11)" is
`([[topic:run-lock]])`; each link the paragraph has today goes to the end of its row; row 4 reads
"`vsdd checkpoint` pushes ([[topic:state-commits]])". Parts: (1) to (4) the four lost facts the
finding names, each back in its row; (5) the column stands as a table. `fixed`.

**Assigned elsewhere.** `D33-12`, `D33-14` (`team-core`): it replaces the R2 check and takes `origin`
out of `detect`, `mount_state` and `_branch_tip` with `state_remotes`.

**Written by this unit,** for S1. (a) The three built handlers that answer defaults when git fails
inside `detect_values` (unreachable from `init`, which ran git before): let `GitError` pass and
`init` refuse, tested; for `close-out` (story-path code). (b) `_toml_value` wrote a file
the loader rejects for a character outside the BMP: fixed here. (c) S2's open list. (d) D10.

## 7. Tests

K13: the test runs a message's remedy. K16: examples worked from the spec's sentence. "First": the
same input first accepted.

| Test | Proves | Break |
|---|---|---|
| `l:keys` | 3.1: key set, types and exit code on each path | Drop `report` from the legacy return |
| `l:launcher` | Through `P/bin/vsdd`, a stand-in `cargo`: commands written, the file loads | Render outside `[commands]` |
| `l:hub` | 1.3: exit 2, nothing written | Accept `--hub` |
| `i:ready_no_identity`, `i:report_no_identity`, `i:mount_no_identity` | Finding parts 1 to 3 | Put the early check back |
| `i:create_no_identity` K13 | Part 4: R1, no branch; after `git config` it creates | Drop the new check |
| `i:other_remote` K13 | R2, no branch; first with the remote named `origin`; after the rename it mounts; `--fresh` creates | Drop R2 |
| `i:remotes_blind`, `f:blind` | 5.1 row 10 | Answer `[]`; answer clean |
| `i:sample_clean` | The loader's promise: `trials == []`, the checkout clean | Log under the root |
| `m:state_remotes` | None, `origin`, two, `team/up`; a branch `x/factory-artifacts` is no remote | Parse ref names |
| `m:is_state_mount` | True for a mount; false for a plain directory, a nested repository, a foreign worktree; as `_is_interrupted_mount` on a pointer-only tree | True for any `.git` file |
| `t:started` K16 | Exit 0, 1, 3: written; 126, 127, an `OSError`: not; cut: written | Count 127 |
| `t:pair` K16 | A new report with a test: both, `ok`. None, no test, unparsable, unchanged: neither, `absent`. Cut: both, `unmeasured`. 127: neither | Write `test` alone |
| `t:cut`, `t:interrupt` | With `seconds=1` a `sleep 60` is gone in 15 s; a `KeyboardInterrupt` leaves no process and is raised | A far deadline; drop the handler |
| `t:tail`, `c:cap` | Row 8: 50 files give 50; 51 give 50 and the count 51 | Drop a cut |
| `t:env_cwd` | The stand-in sees no `VSDD_*` name and the root as its directory | Pass `os.environ` |
| `t:rows`, `t:bad_files` | Each cell of D4 with stand-ins, `Makefile` first, the lock-file rules; row 1, first with a valid file | Change a cell; let the error leave |
| `t:leftovers` K16 | None; one untracked; one modified; an ignored file not listed; a kept report not, a dropped one listed; a file there before not | No "before" |
| `t:leftovers_blind`, `c:unclassed_blind`, `c:bad_config` | Rows 5, 6; first sound | Answer `ok` |
| `t:no_marker`, `t:names` | No marker: the text equals `render_config(root)[0]`, a key a line. Row 9: `naïve 😀 dir`, `docs dir/é.txt` in `unclassed`, a command with `"` and `\` | Reorder; `ensure_ascii=True` |
| `c:port` K16 K13 | `""` unset; `serve --port {port}`, `PORT=$VSDD_PORT make run`, `${VSDD_PORT}`, `${VSDD_PORT:-80}` ok; `make run`, `$VSDD_PORTAL`, `{PORT}` missing | Match a prefix |
| `c:unclassed` K16 | No tracked file; all classed; one in none; one in two classes not listed | Skip the class test |
| `c:ready`, `c:mounted` | The checks follow `set_keys`; nothing is written | Answer the create values |
| `f:legacy` | Ready; `renamed`; the old commit at `RC`; `F` an orphan with `factory.toml`; the checkout untouched | Skip the rename |
| `f:person` | Refused with a marker, with no terminal, as `--fre`; first from a terminal | Drop `require_person` |
| `f:uncommitted` K13, `f:no_mount` | R4 for a modified, an untracked, an ignored file, each kept; moved out, it works. R5 for a plain directory and a nested repository, untouched | Drop `--ignored`; skip `is_state_mount` |
| `f:rc_exists` K13 | R3, nothing changed; first without `RC`; after `git branch -m RC old` it works | `-M` |
| `f:kills` K13 | Each row of 5.2: a step raises, then both forms run; R3's `vsdd init` finishes | `create` only when no `RC` |
| `f:no_branch`, `f:lost_race` | With no `F` it creates; a `GitError` in a step is R6 | Refuse; let it leave |
| `f:remote_copy` K13, `f:quoted` | The `next` line, run with a failing `pre-push` in place, leaves `RC` and no `F` on the remote (F7); row 8 | `" ".join`; drop `core.hooksPath` |

The environment is the template's, set by an autouse fixture of `_fresh_repo.py`, with a `PATH` of
the stand-ins and the system's; 15 seconds bound the kill tests.

## 8. Order of work, and what the builder returns

The base passes every check first.

1. `S/mount.py`, `S/detection.py`, `U/_fresh_repo.py`; the tests in `m`, `t`, `c`.
2. `S/cmd_init.py` (e1 to e5, `_run_fresh`); the tests in `i`, `f`, `l`.
3. The two spec files; `python3 -B rewrite/tools/spec_lint.py`.
4. While working: `uv run --no-sync python -m pytest -q tests/unit/test_init.py tests/unit/test_mount.py
   tests/unit/test_init_detect_*.py`; once before reporting, all of `../ORCHESTRATION.md` section 3.

Not to touch: an existing line of `U/_repo.py`, `S/mount.py`, `detect_values` or `_paths`; a line of
`cmd_init.py` beyond e1 to e5; the files of "Not touched".

*Amended 2026-11-26 (findings `WR-init-detect-C1-5`, `-C2-1`):* the freeze on `S/mount.py` is lifted
for `_read` and for `ensure_excludes`. `ensure_excludes` reads and writes bytes: a
`.git/info/exclude` that is not UTF-8 keeps every byte the person wrote, and the two lines are
appended once. It never treats an unreadable or undecodable file as empty.

The return: the template's seven items. In them: (4) the two spec files, and a
search of `rewrite/spec/` for `--fresh` and the keys of 3.1; (6) both findings in parts and the four
the unit writes; (7) no cross test of its own, and any need this plan did not list.
