# Unit plan: `team-harness` (wave 3, package M5)

Brief `SP/packages/M5.md`; spec `SP/packaging/proof-team.md` (`PT`), with
`SP/topics/team-git-facts.md` (`F<n>` is fact n); `SP` = `rewrite/spec`. Base: trunk `8e1bbf81`.
Planned against promises, their units not being on the trunk: `wave-2/team-core.md` 3.1 to 3.6
(`TC`), `wave-2/delivery-pr.md` 3.4 to 3.6 (`DP`),
`wave-1/ci.md` 2 and 3.2 (`C1`), `team-sync.md` 3.2, 3.3 (`TS`), and `RG3` = `RESOLUTIONS-gates.md`
section 2, read with this plan (Q13, Q14). Paths: `TT` = `next/tests/team`; `U`, `L` =
`next/tests/{unit,lint}`; `DD` = `next/tests/doubles/gh`; `P` = `next/plugins/vsdd-factory`; `CI` =
`next/.github/workflows/ci.yml`; `F` = the state branch. Tests: `tc`, `tr`, `tk`, `tm`, `to`, `tg`,
`td`, `th`, `ts` = `TT/test_team_harness_{clones,run,clock,remote,outsider,gitlog,double,history,
sshd}.py`; `tl` = `L/test_team_harness_ci.py`; `tc:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** Test support, nothing shipped. `make_team` turns a project made by any
one-clone builder into a bare repository with clone A (remote `shared`), clone B (`upstream`) and a
plain working copy C. Around it: the real `vsdd` run in a clone as a person, an agent's tool call
or neither, alone or at once, under that clone's identity and clock; the remote's faults (a push
held, declined or outlasted; a fetch held; a clone cut off); a record of each git call; the
delivery double's store, shared; a long-history builder; a local sshd; the CI job at git's floor.

**1.2 Already there.** Nothing of M5: the builders of `U/` make one clone, and `_repo`'s remote
is `origin`. Promised: `TC`'s `U/_team_repo.py` (a second clone, no faults), `DP`'s `DD`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| Scenarios 1 to 44, the two-session run, the `setup` passage | `proof-team` (7); the team units of waves 4 to 6 | Nothing shipped reads the harness |
| T-SWITCH's own rows; a run on a team | `team-claims` (4) | `team=True` is Q13's steps; no test starts a run with team use on (M-CLAIMS) |
| The origin a run command's marker carries (D36) | `origin-refusals` (4) | `harness.marker` alone writes markers |
| Reading git calls; a mirror (scenarios 18, 23, 40) | `proof-team` | `git_calls()` gives argv, unread |
| The root `next.yml` | The orchestrating session | Finding (b) |

**1.4 Ordinary use.** No shipped file leads here; `PT` leads a test author to each row.

| # | Must work | `PT` | Test |
|---|---|---|---|
| 1 | `with make_team(tmp_path) as t`: A `shared`, B `upstream`, no `origin`; two identities; both branches on the remote; B mounted by the real `vsdd init`; C without `.factory`; team use off | "The harness" | `tc:built` |
| 2 | `team=True`: A switched and synced, B joined through the preflight; both records | 17 | `tc:joined` |
| 3 | `t.b.vsdd(...)` as `person`, `agent`, `none`; two commands at once | 1, 24, 28 | `tr:*` |
| 4 | B three hours behind in `store.now`, a job worker, git's dates; A not | "B's clock" | `tk:*` |
| 5 | C commits and pushes on `F`, the integration and a story branch; rewinds, deletes `F` | 2, 7 to 10 | `to:*` |
| 6 | Twenty rounds of two connected pushes, one winner each; a push declined, lost, held while C pushes; a held fetch; a clone cut off | 1 to 5, 14, 25 | `tm:*` |
| 7 | Every git call of a clone listed; a stand-in git | 3, 20, 40 | `tg:*` |
| 8 | Both clones' pull requests in one store; a real `pr` delivery from A seen by B | 32 | `td:*` |
| 9 | A history of n commits; a fetch over ssh to an unknown host key | 15, 16 | `th:build`, `ts:*` |
| 10 | A directory `tëam dir [x]`; another builder; `address=`; `depth=` | 19 | `tc:odd_names`, `tc:variants` |
| 11 | `pytest tests/team` collects it, a bare `pytest` does not; the job `team` runs it at git 2.34 | "The suite" | `tl:*` |

Refused, each first accepted without the cause: the rows of 5.1, and a rule armed while a push
waits (`tm:rearm`).

**The corpus.** None: no shell text is read.

## 2. Files

- **New.** `TT/__init__.py`; `TT/harness.py` (3.1); `TT/remote.py` (3.2); `TT/gitlog.py` (`Call`,
  `read_calls`); `TT/history.py`, `TT/sshd.py` (3.5); `TT/clockpath/sitecustomize.py` (3.4);
  `TT/bin/{git,ssh,gh,receive-hook,upload-pack}` (POSIX sh, `#!/bin/sh`, mode 755; 3.2, 3.3); the
  nine `TT` test files; `tl`.
- **Extended** (a hunk asked for; the file is not this unit's). `CI` (`C1` 3.2): the job `team`
  (3.6) goes below the marker, after `team-sync`'s `git-floor` (Q14). Nothing else: `tests/team`
  stays out of `testpaths` (D6). No test of `ci` changes.
- **Generated.** None.
- **Spec files.** `PT`, in "The harness":
  - For "The real commands run in process ... which both clones share.": "The real commands run
    in a Python process of each clone's own, started by the harness on the plugin's `py/cli.py`
    with that clone's environment; the launcher, which clears the variable that carries the
    clock, is left out. Pull requests go through the delivery double, which both clones share:
    its store is a directory beside the bare repository."
  - After "in every scenario.": "The clock is shifted in every Python process a clone starts and
    in the dates git stamps there, not in file times, a shell's `date` or the double; only a clock
    that runs behind is built."
  - After "not by luck.": "It can also hold a clone's fetch open and cut one clone off from the
    remote. A hold waits for a signal from the test, and one that nobody releases fails its
    scenario after 120 seconds. C's pushes pass the hooks unless the scenario says otherwise."
  - For "The suite lives ... at the floor.": "The suite lives in `tests/team/`, a directory of the
    Python test layer ([[packaging:tests-python]]) that a bare `pytest` does not collect. CI runs
    it in the job `team` ([[packaging:ci]]): on Linux with git 2.34, the floor, and on macOS, on
    both Pythons of the `unit` job."
  - Scenario 17 ends (`d33-fix-2-C2-3` part 4): "A record that fails its check is on the remote
    when B joins at its push: B's sync reports it through T-INCOMING."
- **Not touched.** The builders of `U/` and `DD` (called, never edited); `P/`; `tools/`; `E/`;
  `SP/packaging/{ci,tests-python}.md` (findings). **Story-path statements changed: none.**

Lines asked of `paths.txt`: `RG3` section 4.

**Test support.** The default A is `story_ready.make_project(d, product=gate_project.SAMPLE)`;
tests of mechanics pass the cheaper `_repo.make_project`; `td:delivery`
`delivery_fixtures.deliverable`. Stand-ins: `_fresh_repo.tool`. `git check-ignore` matched no new
path.

## 3. Interfaces this unit provides

**3.1 `tests.team.harness`.**

```python
ADDRESS = "https://github.com/acme/tally.git"; B_SKEW = -10800; ADA, GRACE, HAND  # Person: A, B, C
class HarnessError(Exception): code: str    # the harness raises nothing else
Person(name, email); Call(cwd, argv); Result(code, out, err, data, timed_out)
def make_team(directory, *, project=None, team=False, address=ADDRESS, path=()) -> Team
def marker(clone, *, session, agent_type) -> str    # caller.write_marker; the key
class Team:     # a context manager: a, b, c, remote, store
    def clone(self, name, remote_name, *, person, skew=0, depth=None, label="", init=True) -> Clone
    def sshd(self) -> Sshd; def require_records(self); def close(self)
class Clone:    # root, name, remote_name, person, skew
    def env(self, *, extra=None) -> dict
    def run(self, argv, *, who="none", session="", agent_type="", extra=None, timeout=120.0) -> Result
    def start(self, argv, **same) -> Running    # .finish(timeout=120.0) -> Result
    def vsdd(self, *args, who="agent", **same) -> Result; def start_vsdd(self, *args, **same) -> Running
    def git(self, *args, check=True, extra=None) -> str    # git_failed
    def git_calls(self) -> list[Call]; def record(self) -> dict | None    # clone.clone_read
    def offline(self); def online(self); def hold_fetches(self, *, seconds=None) -> Hold
class Outsider: # C
    def git(self, *args, check=True, bypass=True) -> str
    def commit(self, branch, changes: Mapping[str, str | None], message) -> str
    def push(self, branch, commit="", *, force=False, delete=False, bypass=True) -> Result
```

`make_team`, in order, all under `directory`: `project(directory / "a")` gives A's root;
`remote/bare.git` (its head A's integration branch), `remote/ctl`, the two hook stubs, the link
`remote/a.git`; in A the remote `shared` at `address` with `url.<link>.insteadOf`, Ada's identity,
`delivery.mode = "pr"`, `delivery.ci = "required"`, `state.push = true` (`set_keys`),
`commits.flush`, both branches pushed with `-u`; with `team=True`, Q13's steps for A (its record,
`team.enabled`, a real sync); the double's store `remote/gh`; `clone("b", "upstream",
person=GRACE, skew=B_SKEW, label="clone-b")`: a plain clone (`depth`: from `file://`), rewritten
through `remote/b.git`, then `vsdd init --label` as a person; C at `c/work`, cloned from the bare
path. A clone's `HOME` is `<directory>/<name>`, its root `<name>/proj`. Refused, nothing created:
`inside_work_tree`, `exists` (`remote/` or `<name>/`), `has_remote`, `no_git`, `bad_skew` (above
0). Failed, with stderr: `flush_failed`, `sync_failed`, `init_failed`, `git_failed`.
`require_records()` and `marker`: Q13.

`run` and `finish` end three ways, `_result` building each: exited (`code` the status, `data`
stdout's one JSON object, else `{}`); the limit passed and the child's group killed (`code`
`None`, `timed_out` true, `data` `{}`); refused (`bad_who`, `bad_argv`). `who`: `person` is a
pseudo-terminal as standard input, its master held until the child ends; `agent` closed input
and `VSDD_CALLER` naming a marker of `session` (default `team-<name>`) and `agent_type`; `none`
closed input, no marker. `vsdd` runs `[sys.executable, "-B", P/py/cli.py, "-C", root, *args]`,
each child in its own session.

`env()` is closed (`tr:env` pins the keys): `PATH` (`TT/bin`, `DD`, `path`, the directories of the
real git and of `sys.executable`, `/usr/bin`, `/bin`); `HOME`; `LC_ALL=C`; `GIT_CONFIG_GLOBAL=/dev/null`;
`GIT_CONFIG_NOSYSTEM=1`; `PYTHONPATH` (`TT/clockpath`); `PYTHONDONTWRITEBYTECODE=1`; the `TEAM_*`
variables of 3.2 and 3.3 (`TEAM_CLOCK_SKEW` unless 0, `TEAM_SSH_PIDS` once there is an sshd);
`GH_DOUBLE_STATE`, `GH_DOUBLE_PYTHON`; then `extra`. C's: no `TT/bin`, no clock, `TEAM_BYPASS=1`.

**3.2 `tests.team.remote`.**

```python
class Remote:   # bare, ctl
    def head(self, branch) -> str | None    # read in the bare repository
    def decline(self, ref="*", *, message="declined by the remote")
    def hold(self, ref="*", *, barrier=None, seconds=None) -> Hold
    def outlast(self, ref="*", *, seconds=None) -> Hold
    def clear(self)    # releases, then removes the rules
class Hold:
    def waiting(self) -> int    # markers whose process is alive
    def wait_for(self, count=1, *, bound=60.0)    # not_reached
    def release(self); def tripped(self) -> bool; def overran(self) -> bool
```

`ref` is `*` or `refs/heads/<b>` (`bad_ref`). One rule a phase: `pre` (`decline`, `hold`), `post`
(`outlast`), `fetch` for each clone; a rule is a directory `ctl/<phase>/` of one-line files,
renamed into place. The stubs `hooks/pre-receive` and `post-receive` run `TT/bin/receive-hook
<phase> <ctl>`; `hold_fetches` sets `remote.<name>.uploadpack` to `TT/bin/upload-pack`
(`TEAM_FETCH_CTL`). Both are one loop over 5.2's table; their lines begin `team-harness:`.

**3.3 The wrappers** exit 97 with one line, the program not run, when a variable is unset or the
record cannot be written. `TT/bin/git`: with `TEAM_GIT_LOG` set, writes `<count>`, `$PWD` and each
argument, NUL-ended, to a new `mktemp` file there; with `TEAM_CLOCK_SKEW` set, exports author and
committer dates `@<now + skew> +0000` unless given; execs `TEAM_REAL_GIT`. `read_calls(log_dir) ->
list[Call]`, oldest first; `bad_call_record` for a damaged file. `TT/bin/ssh`: touches
`$TEAM_SSH_PIDS/$$` when set; execs `TEAM_REAL_SSH -F /dev/null -o
UserKnownHostsFile=$TEAM_SSH_KNOWN -o GlobalKnownHostsFile=/dev/null "$@"`. `TT/bin/gh`: unsets
`TEAM_CLOCK_SKEW` and `PYTHONPATH`; execs `TEAM_GH`.

**3.4 The clock.** `TT/clockpath/sitecustomize.py`: with `TEAM_CLOCK_SKEW` an integer below 0 it
shifts, before any other import: `time.time`, `time_ns`; `gmtime`, `localtime`, `ctime`, `asctime`
and `strftime` called without a time; `datetime.now`, `utcnow`, `today` (a subclass put in the
`datetime` module); `date.today` follows `time.time`. Unset or `0`: nothing. Else: exit 97.

**3.5** `long_history(repo, ref, count, *, file=..., person=HAND, base="") -> str`
(`TT/history.py`): `count` commits on `ref` by one `git fast-import`, each changing the path
`file(i) -> (path, text)` gives; the head; `bad_count` below 1. `Sshd` (`TT/sshd.py`, from
`Team.sshd()`): `port`; `address(repo)` (`ssh://<user>@127.0.0.1:<port><path>`); `clients() ->
list[int]`, the live ones of the recorded ssh pids; `stop()`. It listens on 127.0.0.1 with a new
host key and no way to log in (`PasswordAuthentication no`, no `AuthorizedKeysFile`). `no_sshd`
names the missing program and "install the OpenSSH server (apt-get install openssh-server)";
`sshd_not_started`, after 30 s, carries the daemon's output and, for a refused bind, "run the
suite outside the sandbox".

**3.6 The job `team`**, below the marker of `CI`: `name: team (${{ matrix.leg }}, py${{
matrix.python }})`, `runs-on: ${{ matrix.os }}`, `container: ${{ matrix.image }}`,
`timeout-minutes: 30`, `fail-fast: false`; matrix `leg: [linux-git-floor, macos]`, `python:` the
`unit` job's list, `include`: `linux-git-floor` gets `os: ubuntu-latest`, `image: "ubuntu:22.04"`;
`macos` gets `os: macos-latest`, `image: ""`. Steps: `actions/checkout@v6`; on the Linux leg (`if
[ "${{ matrix.leg }}" = linux-git-floor ]`) `apt-get update -q`, `apt-get install -y -q
--no-install-recommends git openssh-server ca-certificates curl`, `mkdir -p /run/sshd`; the step
below; then, as in `unit`, setup-uv, the leg's Python and `uv run --frozen --python "${{
matrix.python }}" pytest -q tests/team`.

```sh
have="$(git --version)"
case "${{ matrix.leg }}:$have" in
  macos:* | linux-git-floor:"git version 2.34."*) echo "$have" ;;
  *) echo "This leg must run git 2.34, the floor of team use; it has: $have"; exit 1 ;;
esac
```

Q14: what the Linux leg (root; a checkout without `.git`) rules out.

**Changed promises.** None: a bare `pytest` does not collect `tests/team`.

## 4. Interfaces this unit needs

**In the base** (each opened). The builders of section 2's test support; `commits.flush(root,
reason) -> dict` (`state`); `mount.STATE_BRANCH`; `caller.write_marker(ctx, key, root)`, reading
`ctx.{session_id, agent_id, agent_type, cwd}`; `P/py/cli.py`, a script;
`dispatch.main` (`VSDD_CALLER`, `HOME`, `sys.stdin.isatty()`); `find_project_root` stops below
`HOME`; `gitrun.git` runs `git` by name with `os.environ`; `jobs._spawn_worker` passes no `env`;
`launch.sh` `clean_env` unsets `PYTHONPATH`.

**Seams.** After, so through real code: `TC` (`vsdd init [--remote] [--label]`, N1, the join,
`clone.clone_read`, `preflight.GIT_FLOOR`) in `tc:built`, `tc:joined`, `tk:product`, `tl:floor`;
`DP` (`DD/gh` on `PATH`, `GH_DOUBLE_STATE`, `GH_DOUBLE_PYTHON`, `control.{calls, set_checks}`,
`host.serves`, its D2) in `td:*`. `DP` 3.6 says what the store holds, not what makes it: the
builder calls the public maker `delivery_pr_fixtures` uses, and reports if there is none. `C1`
(the marker, `load_ci`, `general_problems`, `render`, `run_step`) in `tl`. `config-set` (`config
set` is person-only: its T18) in `tr:who`. `TS` (Q13: `vsdd sync`, M-NOREC, M-CLAIMS) in
`tc:joined`. Same wave: no need, no cross test; `origin-verdict`'s `ctx.origin` is Q13's;
`delivery-governed` reads `DD` too. Of M1 and M4: git and ssh stay started by name (finding (e)).

**One home.** Read, not retyped: `mount.STATE_BRANCH`; A's integration branch; `SAMPLE`; the git
floor (`preflight.GIT_FLOOR`, tied by `tl:floor`); the two Pythons (the `unit` job). New shared
names: 3.1 to 3.5; the `TEAM_*` variables; the job `team`.

**Facts about tools.** Run in `mktemp -d` (git 2.50.1, macOS, OpenSSH 10.2, Python 3.14).
- T1. A `pre-receive` exiting 1: push exit 1, head unmoved. The hook saw the pusher's
  `TEAM_BYPASS=1`.
- T2. A `pre-receive` waiting for two markers, two clones pushing: 20 rounds, A won 13, B 7, never
  both or neither. A `post-receive` that waits, the client killed at 2 s: the remote held the
  pushed commit and the hook lived on.
- T3. The link removed: `ls-remote` and `fetch` exit 128; put back, 0. With `url.<link>.insteadOf`
  in `tëam dir [x]`, `config --get remote.shared.url` gave `ADDRESS` and the push reached the
  link. Through `remote.shared.uploadpack`, a quoted script path, `fetch` and `ls-remote` waited.
- T4. `GIT_COMMITTER_DATE="@<epoch> +0000"` gave that `%ct`; the wrapper recorded an argument with
  a line break, a quote and `ü` whole. `sitecustomize.py` on `PYTHONPATH`, skew -10800: the clock
  three hours behind in a child and its child; with `-I` not.
- T5. On a `pty.openpty()` slave `sys.stdin.isatty()` is true. `/usr/sbin/sshd -D -e -f <file>` as
  the user listens; `git ls-remote ssh://...` with input from `/dev/null` in its own session:
  exit 128 in 0.1 s, "Host key verification failed.", no client left.
- T6. `git fast-import` of 50,000 commits: 8.3 s. Platform item 80: a sandboxed Bash cannot bind
  a loopback port. Not run: Linux and git 2.34.1 (F1, F3, F16 cover T1, T2); GitHub.

## 5. Design decisions

- **D1. Any one-clone builder makes A** (`project` maps a directory to a root); the harness adds
  the remote and the clones, never a story. The default is the sample, as `PT` asks, built on
  `_repo.make_project`, as `D33-24` asks.
- **D2. A process of the clone's own.** Two clones run at once, each with its clock, so `PT`'s
  "in process" is a Python child on `cli.py`; the launcher clears `PYTHONPATH` (spec: `PT`).
- **D3. The clock is the environment's.** No seam in product code, which reads the clock at 13
  places this unit does not own. Only a clock behind: file times stay real, and a clock ahead
  would see the clone's own files as old.
- **D4. `ADDRESS`, rewritten to a link of the clone's own**: `host.serves` sees a host it
  serves, and a clone is cut off by taking its link away.
- **D5. A hold waits for a signal**: the sleeping hook of F1 and F16 is luck under this machine's
  load. The double keeps the real clock: the host is one machine.
- **D6. `tests/team` stays out of `testpaths` and has its own job** (Q14): `unit`'s runners lack
  git's floor, and no other unit's whole-suite run meets an sshd, a loopback bind or a push race.
  No sshd is a failure (decision D12).

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| No git; a project with a remote; a directory in a work tree | 3.1's refusals | `tc:refusals` |
| The record unwritable (its directory's parent a regular file); `TEAM_REAL_GIT` unset; a damaged record | Exit 97, git not run; `bad_call_record` | `tg:cannot_record` |
| A rule file missing; a hook line not `<old> <new> refs/...` | The push refused, `team-harness: unreadable ...` | `tm:unreadable` |
| A hold not released in 120 s; `wait_for` not reached | 5.2's last row, `hold_overran`; `not_reached` | `tm:bound`, `tm:wait_for` |
| No sshd, or not listening in 30 s; a skew no integer or above 0 | 3.5's two errors; exit 97, `bad_skew` | `ts:absent`, `tk:refused` |
| A directory with a space, `ë`, `[`, a quote; a remote `team/up` | Works | `tc:odd_names`, `tc:variants` |

No broad `except` anywhere.

**5.2 Kill points and shared state.** `make_team` writes only under `directory` and never resumes:
a half-built tree is refused by `exists`. The control directory needs no lock: every file has one
writer and is only created (the test: a rule, renamed in whole, and `release`; a hook: its
marker, `tripped`, `overran`). The double's store has `DP`'s lock (`td:shared`); the git log is a
file a call. A push or a fetch at a phase:

| State | Event | Then |
|---|---|---|
| start | No rule; `TEAM_BYPASS` set; no line names the rule's ref | Exit 0 (`fetch`: exec `git upload-pack`) |
| start | Unreadable (5.1); `decline` | Exit 1 with its line |
| start | `hold`, `outlast` | Marker `waiting/<pid>`; waiting |
| waiting | `release` is there, or `seconds` passed | Marker removed; exit 0 |
| waiting | `barrier` live markers | Writes `tripped` and `release` |
| waiting | 120 s passed | Marker removed, `overran` written; `pre`, `fetch`: exit 1, `team-harness: hold not released in 120 s`; `post`: exit 0 |

`close()` releases every hold, puts every link back, stops the sshd, then raises `hold_overran`
if one overran; twice is harmless (`tc:close`).

**5.3 Destructive actions**, each with its proof first. `offline()` unlinks only a symbolic link
to the team's bare repository (`tm:offline_proof`). Arming removes the old rule directory only
when `ctl/.team-harness` holds the team's token and no live marker waits unreleased
(`hold_in_use`; `tm:rearm`). The limit kills the group of the harness's own `Popen`, not yet
reaped (`tr:limit`); `stop()` ends its own `Popen`, never a pid from a file (`ts:stop`). C forces
or deletes only while its `origin` is the team's bare path (`to:force_proof`). ssh never touches
a person's `~/.ssh`: the three options stand first (`ts:own_files`).

**5.4 Text the unit reads but does not control.** (1) Git's lines to a receive hook: three fields,
the third `refs/...`; else the push is refused. (2) `git --version` in the job, a grant (the leg
counts as the floor): `git version 2.34.` then anything, else the step fails (`tl:git_step`).
Both closed. A command's stdout and git's argv are passed on unread.

## 6. Findings

- **`D33-24`**, in parts: (1) on a one-clone builder, two clones of a bare repository, remotes
  `shared` and `upstream`: `tc:built`; (2) two identities, a clock each: `tc:built`, `tk:*`; (3)
  a plain third copy: `to:*`; (4) the double's store beside the bare repository: `td:shared`; (5)
  a hook that delays, declines, outlasts: `tm:delay`, `tm:decline`, `tm:lost_answer`; (6) a long
  history: `th:build`; (7) an sshd: `ts:*`; (8) the one-clone fixtures stay: no file of `U/`
  changes. Outcome `fixed`.
- **`D33-30`** is `skills-control`'s, its M5 half `proof-team`'s. **`d33-fix-2-C2-3`** is
  `team-sync`'s; its part 4, a sentence of `PT`, is added: "Built here: part 4".
- **Written by this unit.** (a) B7: `SP/packaging/ci.md` gains the row "`team` | Ubuntu with git
  2.34 in a container, and macOS, on both Pythons | `pytest tests/team` | 2 to 6 min"; the cutover
  list gains four names. (b) The orchestrating session: `next.yml` gains the job. (c) Withdrawn.
  (d) B0: `SP/packaging/tests-python.md` gains
  "`tests/team/` - the two-clone harness and the team proof's scenarios
  ([[packaging:proof-team]]); outside `testpaths`, run by the job `team`." (e) M1, M4: a runner
  that names git or ssh by path escapes the wrappers.

## 7. Tests

The template's environment; every wait is bounded (a child and a hold 120 s, `wait_for` 60 s,
the sshd 30 s), also under eight suites.

| Test | Proves | Break |
|---|---|---|
| `tc:built`, `tc:joined` | Rows 1, 2; A's `F` tracks `shared`; N1 in B's reply; Q13's cases | Clone B `-o origin`; turn team use on before A's record |
| `tc:refusals`, `tc:close` | 3.1's refusals, nothing created; 5.2's `close()`, twice | Drop a check; leave a rule |
| `tc:odd_names`, `tc:variants` | Row 10: a push and a fetch held in the odd directory; `host.serves` `None`; a shallow clone | An unquoted path; ignore `depth` |
| `tr:paths`, `tr:env` | 3.1's three ends; the key set, none of the test's own | No `data` on the limit; start from `os.environ` |
| `tr:who` | A probe sees the three callers; `vsdd config set team.enabled true` works as `person`, exits 2 otherwise; the marker fits its schema (Q13) | No pseudo-terminal |
| `tr:at_once`, `tr:limit` | Two children overlap; at the limit the child and its child are gone | `start` waits; kill the leader only |
| `tk:covered` (K16) | Each read of 3.4 within 90 s of real time less the skew, for 0, -10800, -172800; `monotonic`, `gmtime(0)` untouched | Drop the `gmtime` wrapper |
| `tk:worker`, `tk:git` | A child started as `_spawn_worker` starts one is behind, with `-I` not; both commit dates behind, a given one kept | Install only in `cli.py`; no export |
| `tk:product`, `tk:refused` | `created` in B's record is three hours behind; skew 60 refused, 0 and -60 not | No `PYTHONPATH` |
| `tm:decline`, `tm:delay` | Accepted; then exit 1, the head unmoved; another ref passes; `seconds=1` passes unreleased | Exit 0; ignore `seconds` |
| `tm:barrier` (K16) | F2: 20 rounds, one push accepted and `tripped()` in each | Release at once |
| `tm:hold_release`, `tm:lost_answer` | B's push waits, C's lands, release: B's refused. F3: after `wait_for(1)`, `run(push, timeout=2)` is `timed_out`; `head` is that commit | Hold C too; install as `pre` |
| `tm:bound`, `tm:wait_for`, `tm:unreadable` | 5.1, a rule's bound set to 2 s | Exit 0 at the bound; return quietly; pass |
| `tm:rearm`, `tm:offline_proof`, `to:force_proof` | 5.3: nothing removed or pushed | Act unasked |
| `tm:offline`, `tm:fetch_hold` | B's `ls-remote` 128 while A's is 0, then 0; B's fetch and listing wait, A's not | A no-op; exec at once |
| `to:commit_push`, `to:rewind_delete`, `to:bypass` | Row 5, a file `tëst ä.txt`; A's fetch shows HAND; C in no log; `bypass=False` declined | A clone's `env`; drop `--force` |
| `tg:records` (K16) | 0, 1, 3 calls give 0, 1, 3 records; argv exact with a line break, a quote, `ä`, `""` | Record `"$*"` |
| `tg:cannot_record`, `tg:stand_in` | 5.1; a stand-in `TEAM_REAL_GIT` answers `git --version` | `\|\| true`; exec `git` by name |
| `td:shared`, `td:host_clock` | Row 8: A and B `gh pr create` at once: two numbers, each lists both; D5 | A store a clone; no unset |
| `td:delivery` | Seam, `DP`'s code, team use off: A's `story deliver` merges; B's fetch shows the trailer | Drop `DD` from `PATH` |
| `th:build` (K16) | 1 and 2,000 commits, alone and on a base: the count, one parent each; 0 refused | Forget `from` |
| `ts:unknown_key` | Row 9, T5: exit 128 inside 20 s, no client; from a terminal `clients()` holds the asker | Record no pid |
| `ts:own_files`, `ts:no_login`, `ts:absent`, `ts:stop` | 5.3 by a stand-in's argv; a login refused; 5.1's messages; the port closed | Drop `-F`; add a key; return `None`; forget it |
| `tl:job`, `tl:floor` | Row 11: not in `testpaths`, run by `team` alone; `general_problems` empty; `2.34` is `GIT_FLOOR`; `unit`'s Pythons | Add it to `testpaths`; `2.35` |
| `tl:git_step` (K16) | On a stand-in git: 2.33.8 fails, 2.34.0, 2.34.1 pass, 2.35.0, 2.340.1 fail; macOS passes any | Drop the dot |

## 8. Order of work, and what the builder returns

Before: `team-core`, `delivery-pr`, `ci`, `config-set` and `team-sync` on the trunk (After); the
plan corrected for what they built. Steps: the wrappers and `tg`; `harness.py`,
`tc`, `tr`; the clock, `tk`; `remote.py`, its two programs, `tm`; C, `to`; `td`; `th`, `ts`; the
hunk, `tl`; `PT`, then `python3 -B rewrite/tools/spec_lint.py`. While working: `uv run --no-sync
python -m pytest -q -p no:cacheprovider tests/team tests/lint/test_team_harness_ci.py
tests/lint/test_ci_workflow.py`; once, all of `../ORCHESTRATION.md` section 3 and `ruff check`.
Not to touch: section 2's list. The return is the template's seven items; in (5) also the time of
`tm:barrier` and of `tests/team` whole, and the double's maker used; in (7) "no cross test".

**Open question**, a probe: P-TEAM-CI, the first run of the job `team` on GitHub; Q14 lists what
it shows, read and not run here. Yes: nothing changes. No: the job's text changes (the Linux leg
under `docker run`, or not as root), not the harness. A harness test failing at git 2.34.1 is this
unit's fix round.
