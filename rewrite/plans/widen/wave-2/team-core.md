# Unit plan: `team-core` (wave 2, package M6)

Brief `rewrite/spec/packages/M6.md`; spec (`SP` = `rewrite/spec`) `config/team.md`,
`records/clone.md`, `schemas/clone.schema.json`, `tables/{team-checks,team-config-keys,sync-checks}.toml`,
`commands/{init,sync}.md`, `topics/{team-sync,team-git-facts}.md`. Base: trunk `f8db295b` under
seam 1 (`49c010cb`); nothing uncommitted was planned against. Promises planned against:
`wave-1/init-detect.md` 2, 3 (`ID`); `wave-1/records-locks.md` 3.4 (`RL`); `wave-1/ORDER.md` 9;
`../ORDER.md` 6; `RS` = `RESOLUTIONS-state.md`. Paths as `../ORDER.md`; `F` = `factory-artifacts`.
Tests: `c`, `k`, `r`, `p`, `j` = `U/test_team_core_{config,clone,remotes,preflight,join}.py`;
`i` = `U/test_init.py`; `c:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** The `[team]` keys in the loader; the clone record's schema and first
writer; the one reading of where a branch is fetched and pushed (T-REMOTE's choice); `detect` and
`init` finding the state branch under any remote; T-JOIN in `vsdd init`; the preflight, one
function of seven lines and one listing.

**1.2 Already there** (base). Nothing of M6. `mount.detect`, `mount_state` and
`cmd_init._branch_tip` name `origin`; `worktrees._remote_head` holds T-REMOTE's choice, private.
Promised only: `ID`'s `mount.state_remotes`, R2, `_fresh_repo.py`; `RL`'s `commits.push`,
`remote_head`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The sync; the records of T-SWITCH, T-SOLO, `remade`; `sync --label`; trailers | `team-sync` (3) | With team use on `commits.push` pushes nothing and answers `team` (hunk H): `c:push_team` |
| Updating a clone record, its cap rule, pruning | `team-sync` (3): a function added to `S/clone.py`, under `flush.lock` | `clone_new` writes over no file: `k:refusals` |
| The preflight's rows in `status`, `doctor`, the sync; T-SWITCH; the `setup` passage | `team-sync` (3), `team-claims` (4), `skills-control` (3) | Not met; 3.6 is `setup`'s contract |

**1.4 Ordinary use.** Through `dispatch.main` (`_fresh_repo.cli`), as an agent: a caller marker,
no terminal. Row 2 also through `P/bin/vsdd`.

| # | Must work | Led to by | Test |
|---|---|---|---|
| 1 | `vsdd init --auto-allow off` on a fresh clone whose one remote, `shared`, holds the state; team use off | `SP/skills/setup.md` step 2, "Team use" | `j:notice` |
| 2 | The same, team use on: joined, labelled by the host name or by `--label "ada laptop"` | the same | `j:join` |
| 3 | Two remotes hold the state: exit 1 naming both; then `vsdd init --remote shared` | `setup` asks which | `j:two_remotes` |
| 4 | `init` on a new project, a clone of `origin`, a ready project: as before, three more keys | `setup`; `U/_repo.py`; the story loader | `i`, `j:keys` |
| 5 | `[team]` with `enabled = true`, `min_plugin = "1.0.0"` loads; `vsdd config --json` prints it | `SP/config/team.md` | `c:rows` |

Refused, exit 2, nothing mounted, no local `F`, no record, each first accepted without the cause:
a join with team use on and one line of the preflight not `ok`, line by line (`j:refusals`);
`--remote` naming no holder, or with a local `F` or `--fresh`; a `--label` of 41 characters
(`j:options`); `[team]` with an unknown key (`c:closed`).

**The corpus.** None: no shell text is read.

## 2. Files

- **New.** `S/clone.py`, `S/remotes.py`, `S/preflight.py` (`__all__ = []` in each);
  `P/schemas/clone.schema.json` (the spec file as corrected below); `U/_team_repo.py`; the
  five test files; `X/test_config_set__team_core.py`,
  `X/test_hook_core__team_core.py`.
- **Extended.**
  - `V/config.py`: one row, last in `SPECS`: `"team": _sec(enabled=(False, BOOL), min_plugin=("", STR)),`.
  - `S/mount.py`: adds `remote_holders`, `track_remote` (3.4); in `detect`, `branch_present` gains
    `or bool(remote_holders(root))`.
  - `S/cmd_init.py`: the insertions t1 to t8 of 3.6, around lines that stay; `ID`'s R2 check
    goes (with a holder `tip` is never `None`), and its `i:other_remote` now mounts.
  - `S/commits.py`, hunk H (`RS` P5): in `push`, the configuration loaded and no git call made
    yet, `team.enabled` true returns `_push_result` with `ok` true, `pushed` false,
    `state="team"`, `error=""`. `RL`'s case of a `[team]` file
    (`U/test_records_locks_push.py::push_paths`) expects the ordinary answer, not `failed`.
- **Generated.** None (`clone` is no prelude literal).
- **Spec files** (M6's).
  - `records/clone.md`: the sentences on `remote_head` become "`remote_head` is the last head of
    the remote's state branch that this clone took into its mount; when it is written, and what a
    new record starts with, is T-HISTORY's to say ([[table:sync-checks]])." Added: "`sync.state`
    is `never` in a record `vsdd init` wrote, until the first sync ends." The schema, spec and
    shipped: `never`; that description.
  - `tables/team-checks.toml`. The preflight: "It measures and writes nothing; it does not read
    `team.enabled`, its callers do; with the network off (`vsdd status`) it leaves the listing
    out." T-JOIN: "A `factory.toml` there that does not load is mounted as with team use off, and
    the notice says so. Without a listing that shows the state branch there is no join."
    T-VERSION: "A version is three numbers and an optional pre-release, ordered as semantic
    versions; a `min_plugin` that is not one is a floor not met."
  - `tables/team-config-keys.toml`: the header loses "until it does, the loader rejects ...".
    `config/team.md`: "`vsdd init` writes the section with both defaults; no code writes another."
- **Not touched.** `_branch_tip`, `_fields`, `mount_state`; `S/{gitrun,worktrees,store}.py`;
  `C/dispatch.py`; the hook core; `tools/`; S1's and M1's spec files: a need there is a finding.

**Granted** (`paths.txt`): these hunks, `D33-12` part 5's two files; `records-locks` is After.
`status`, above this unit, has the rest of `_push` and its tests (`ORDER.md` 9).

**Test support.** `U/_team_repo.py`, on `_repo.make_project(remote=True)` and `ID`'s
`_fresh_repo.{cli,tool,launcher}`, which build no second clone: `team(tmp_path, *, enabled,
min_plugin="", remote="shared")` sets the keys (`_repo.set_keys`), commits in the mount, pushes
`F`, clones with `-o <remote>`; its fixture clears `GIT_AUTHOR_*`, `GIT_COMMITTER_*`, `EMAIL`.

## 3. Interfaces this unit provides

**3.1 `[team]`.** `config.loads` accepts `enabled` (boolean, `False`) and `min_plugin` (string,
`""`); `Config.data["team"]` holds both on every load; anything else there is a `ConfigError`.
`render_config` so writes the section with its defaults.

**3.2 `vsdd.state.clone`,** the record `.factory/local/clone.json`.

```python
CLONE_CAP = 8000; HOWS = ("switched", "joined", "remade"); SYNC_NEVER = "never"
def clean_label(text: str) -> str  # stripped; StoreRefused("bad_label")
def default_label() -> str         # os.uname().nodename, cleaned and cut to 40; else "clone"
def clone_read(project) -> dict | None
def clone_new(project, *, how: str, label: str, remote_head: str) -> dict
```

| Call | Ends | Result |
|---|---|---|
| `clone_read` | Absent; valid; unreadable, failing schema `clone`, or `id` not `^[0-9a-f]{16}$` | `None`; the record; `StoreCorrupt` naming the path |
| `clone_new` | Written, under `flush.lock`, by `store.write_record` | `schema` 1, `id` `secrets.token_hex(8)`, `label`, `created`, `how`, `sync` `{state: "never", at, remote_head, ahead: 0, unpublished: [], unknown: [], error: ""}`, `aside` and `settled` `[]` |
| | A file at the path; `how`, label or `remote_head` (40 or 64 hex digits) bad; no lock in 5 s | `StoreRefused` `clone_exists`, `bad_how`, `bad_label`, `bad_head`; `StoreBusy` |

A label is, stripped, 1 to 40 characters, none a control character or a line separator.

**3.3 `vsdd.state.remotes`,** the home of T-REMOTE's choice.

```python
@dataclass(frozen=True)
class Choice: branch: str; status: str; remote: str; message: str  # .ok: "upstream" or "single"
def branch_remote(root, branch: str) -> Choice  # writes nothing
```

It raises `GitError` when git itself fails, nothing else. By `branch.<b>.remote`, `.merge` and
the remotes: a listed name with `.merge` unset or `refs/heads/<b>` is `upstream`; with another
ref, `other_ref`; `.` or a name not listed, `no_remote`; unset with one remote, `single`; with
several, `ambiguous`; with none, `none`. `remote` is the name for the first two and `single`.
A message that is not `.ok` ends with its remedy: for `other_ref`, `run git config
branch.<b>.merge refs/heads/<b>`; else `run git config branch.<b>.remote <name>`, for `none`
after `git remote add <name> <address>`.

**3.4 `vsdd.state.mount`.** `remote_holders(root) -> list[str]`: file reads only, never raises: the
names in the headers `[remote "<name>"]` of the common git directory's `config` for which
`_ref_exists(root, "refs/remotes/<name>/F")`. `track_remote(root, remote) -> None`: `git branch
--track F <remote>/F`; raises `GitError`.

**3.5 `vsdd.state.preflight`.**

```python
GIT_FLOOR = (2, 34); LISTING_SECONDS = 30
LINE_IDS = ("git-floor", "plugin-floor", "shallow", "identity", "upstream-state", "upstream-target", "remote")
def version_key(text: str) -> tuple | None   # "1.2.0", "1.2.0-rc.1"; semantic-version order
def plugin_version(plugin_root=None) -> str  # the manifest's version; "" when unreadable
def run(root, config, *, remote=None, network=True, plugin_root=None) -> dict
```

`run` never raises and writes nothing. `_result` builds every answer: `ok` bool, true when every
line is `ok` or `not_asked`; `lines`, seven `{id, status, message}` in `LINE_IDS` order; `remote`
and `listed` str, the state branch's remote and its listed head, or `""`. `remote=` names that
remote while `F` is not local.

| Line | `ok` | `refused` | `unmeasured` |
|---|---|---|---|
| `git-floor` | `git --version` 2.34 or newer | Older | Unreadable |
| `plugin-floor` | `min_plugin` `""`, or the plugin not older | Older; `min_plugin` no version (P1) | The plugin's version unread, a floor set |
| `shallow` | `rev-parse --is-shallow-repository` `false` | `true` (P2) | Else |
| `identity` | The two `git var` calls of T5 exit 0; the message is `Name <email>` | Else (P3) | Git absent |
| `upstream-state`, `-target` | `branch_remote` of `F`, of `branches.integration`: `.ok`; or `remote=`, for the first | Its message | `GitError` |
| `remote` | `commits.remote_head(root, remote, F, timeout=LISTING_SECONDS)`: a head | `None`: no `F` there | `GitError` (P4); no remote. `network=False`: `not_asked` |

The messages end: P1 `correct team.min_plugin in factory.toml`; P2 `run git fetch --unshallow
<remote>`; P3 `run git config user.name "<name>" and git config user.email <email>`; P4 git's
line and `restore the network or the credential and run it again`.

**3.6 `vsdd init [--fresh] [--auto-allow <scope>] [--remote <name>] [--label <text>]`.**
Insertions in `cmd_init.py`, in the order of `_run`:

- t1. `_configure`: the two options. t2. `COMMANDS` registers `_run_team`: it sets `args.team =
  _Team()`, calls `_run`, lays `team.fields()` over `reply.data`.
- t3. Before `ID`'s `--fresh` branch, `_check_options(root, args)`: M1 to M3.
- t4. After the `.factory` directory check, `remote = _choose_remote(root, args)`: `None` when `F`
  is local; else, of `mount.state_remotes(root)`: none, `None`; `--remote` or the only one, it;
  several, the reply `unmounted`.
- t5. After `tip = _branch_tip(root)`: `if remote is not None: tip = f"{remote}/{STATE_BRANCH}"`.
- t6. After the two tree checks of the `else` branch, `_join_read`: `git show
  refs/remotes/<remote>/F:factory.toml` through `config.loads` gives `use`: `off`; `unmeasured`
  when it does not load; `on`, and then `preflight.run(root, cfg, remote=remote,
  plugin_root=inv.plugin_root)`, M4 unless `ok`.
- t7. Before `mount_state(root)`: `if remote is not None: track_remote(root, remote)`.
- t8. After the second `ensure_excludes(root)`, `_join_record`: `on` writes `clone_new(root,
  how="joined", label=<--label or default_label()>, remote_head=<git -C .factory rev-parse
  HEAD>)`; `off` sets N1, `unmeasured` N2.

Every reply gains, through `_Team.fields()` alone: `notice` str; `remotes` list of str; `team`
`{use: "" | "on" | "off" | "unmeasured", joined: bool, remote, label, clone: str}`.

| Path | `ok`, exit | The three keys |
|---|---|---|
| The paths of `ID` 3.1 | As there | `""`, `[]`, `use` `""`, `joined` false, the rest `""` |
| Mounted from a remote, team use off or unmeasured | true, 0 | `use`, `remote`; N1 or N2 |
| Joined | true, 0 | `use` `on`, `joined` true, `remote`, `label`, `clone` (16 hex digits) |
| Several holders | false, 1 | `state` `unmounted`; `remotes`; `next`, a quoted `vsdd init --remote <name>` each |
| Refused; git failed | 2 | The dispatcher's error object |

- M1: `--remote <x>: <x> holds no state branch; the remotes that do: <names, or none>`.
- M2 (a local `F`, or `--fresh`): `--remote chooses nothing here: run it again without --remote`.
- M3: `--label: a label is 1 to 40 characters with no control character`.
- M4: `team use is on in the state on <remote> and this clone cannot join: <each line not ok>.
  Nothing was mounted.`
- N1: `This state was written on another clone. If both will run the factory, first turn team
  use on there: set enabled = true under [team] in its .factory/factory.toml (vsdd config set
  team.enabled true, in your own terminal there).`
- N2: `factory.toml on <remote> does not load (<problem>): team use is not measured and this
  clone has no record.`

**3.7 Changed promises** (callers by `git grep` at the base). `init`'s object gains three keys
(`_repo.run_init` reads the exit code, the story loader `state`); two holders exit 1 where the
base mounted `origin`'s. `detect` is `unmounted` for any holder (only `cmd_init` reads that).

## 4. Interfaces this unit needs

**In the base** (each opened). `dispatch.{Command, Reply, Refuse}`, `Invocation.plugin_root`;
`gitrun.git`, `GitError.returncode`; `store.{read_record, write_record, locked, now}` and its
errors; `config.{SPECS, loads}`; `mount.{STATE_BRANCH, _ref_exists, _git_dirs}`;
`TH/runner_helpers.run_hook`.

**Seams.**
- `init-detect` (After; `ID` 3.3, 3.1): `mount.state_remotes(root) -> list[str]`, raising
  `GitError`; its refusal `cannot list the remotes: <stderr>`; `_run` after its edits e1 to e5.
- `records-locks` (`RL` 3.4; asked as After): `commits.remote_head(repo, remote, branch, *,
  timeout) -> str | None`, `None` for no such branch, else `GitError`; `commits.push`,
  `_push_result`. Through its real code: `p:listing`, `c:push_team`.
- Seam 2: `clone` among the schema names (`NON_PRELUDE_SCHEMAS`).
- `config-set`, same wave, `RS` P7: the schema's `team` node (`enabled` boolean, `min_plugin`
  string, closed); `vsdd config set team.enabled true` once the row is in `SPECS`. Cross test
  `X/test_config_set__team_core.py`.
- `hook-core`, same wave, row (`../ORDER.md` 6): `[team]` is fingerprinted from the start; the
  case `D33-2` asks for is `X/test_hook_core__team_core.py`.

**One home.** Read, not retyped: `mount.STATE_BRANCH`, `config.SPECS`, the schema, the listing.
New shared names: those of 3.2 to 3.5, each in its module, and `init`'s keys `notice`,
`remotes`, `team`. Tied by `r:holders`: `remote_holders` (files) and `state_remotes` (git).

**Facts about tools** (git 2.50.1, macOS, `mktemp -d`, no user configuration).
- T1. A branch `x/F` on `shared` is `refs/remotes/shared/x/F`, as a remote `shared/x` would have
  it. `git remote` lists a section with only `pushurl`, and `[Remote "Caps"]`; not one with no
  key. `git remote add` writes `we"ird` as `we\"ird`.
- T2. `git branch --track F shared/F`: 0, `branch.F.remote` `shared`, `.merge` `refs/heads/F`;
  again: `fatal: a branch named 'F' already exists`, 128.
- T3. `git config --get branch.B.remote`: unset, 1, also for `B` with a blank, `*` or a line
  break; with `.remote` alone set `.merge` is 1; a branch tracking a local one has `.`.
- T4. In a `--depth 1 --no-single-branch` clone `git fetch --unshallow shared` exits 0, and
  `git rev-parse --is-shallow-repository` then prints `false`.
- T5. `git -c user.useConfigOnly=true var GIT_AUTHOR_IDENT` exits 0 with the author only in the
  environment; the same for `GIT_COMMITTER_IDENT` then exits 128.
- Item 41 of `SP/platform.md`; facts 4, 8, 9, 11, 19 of `SP/topics/team-git-facts.md` (2.34.1).

## 5. Design decisions

- **D1. Two questions, two homes.** Who holds the state branch: `mount.state_remotes` and its
  file twin. Where a branch is fetched and pushed: `branch_remote`, the reading `wave-1/ORDER.md`
  9 hands on, for `commits.push_remote` and `worktrees._remote_head` (finding b). It reads the
  two keys (T3).
- **D2.** The preflight, not the loader, checks `min_plugin`'s form: the loader takes rows
  only (`../SHARED-FILES.md`), and a bad floor then stops joins and syncs alone.
- **D3.** No listing, no join: "cannot measure is a failure" (`team-checks.toml`).
- **D4. The join mounts the tracking ref as it stands and fetches nothing** (T-JOIN names no
  fetch; `d33-fix-2-C2-3` names the mounted head). No sync has run, so `sync.state` is `never`,
  a tenth value; the first survey's sync catches up.
- **D5. A remote `factory.toml` that does not load** is mounted as before D33, with N2 and no
  record: refusing would change what one clone does (`D33-14`); nothing passes on such a file.
- **D6. `init` does not finish a join killed after the mount.** A ready clone with team use on
  and no record is the sync's (`records/clone.md`, "When it is lost"); `init` cannot tell it
  from the clone that is switching, whose record is T-SWITCH's.

**5.1 When it cannot measure, and input it does not expect.**

| # | Case | Result | Test |
|---|---|---|---|
| 1 | `[team]` no table, an unknown key, a wrong type | `ConfigError` | `c:closed` |
| 2 | The record corrupt. A label or host name empty, too long, with a control character; with a space or `ä` | `StoreCorrupt`. `bad_label`, or cut, or `clone`; kept | `k:paths`, `k:label` |
| 3 | Git failing in `remotes`; a branch name with a blank, `*` or a line break | `GitError`, never `none`; a literal key (T3) | `r:choice` |
| 4 | The git `config` absent, unreadable, not UTF-8 | `remote_holders` `[]`, `detect` `none`, as built; `init` asks git (row 6) | `r:holders` |
| 5 | A measurement of the preflight raises (one `except Exception` a line); a version unreadable | That line `unmeasured` with the `repr`, or `refused`; `ok` false | `p:never_raises`, `p:floors` |
| 6 | `git remote` or `show-ref` fails in `init` | `Refuse`, nothing written | `j:blind` |
| 7 | The remote's `factory.toml` unreadable, invalid, of an unknown `schema` | D5 | `j:unreadable` |
| 8 | The listing times out or is refused; the remote has no `F` | `unmeasured`; `refused` | `p:listing` |
| 9 | A remote `team/up` or `we"ird`; a path with a space and `é` | Works | `r:holders`, `j:odd_names` |

Broad handlers in the new code: row 5 only.

**5.2 Kill points and shared state.** The preflight comes before every write of the join.

| A kill after | Leaves | `vsdd init` then |
|---|---|---|
| The exclusions | Two lines in `.git/info/exclude` | The same join |
| `track_remote`, or inside `worktree add` | A local `F` with its upstream; no mount, or a pointer | Mounts the local `F` as built; no join (D6) |
| The mount, or inside `clone_new` | Ready; no record, or a file under `local/tmp/` | Ready, nothing written (D6) |

The clone record's one lock is `flush.lock`; `clone_new` reads, judges and writes under it.

**5.3 Destructive actions.** None. `clone_new` writes over no file (`k:refusals`);
`track_remote` makes a branch only where none is (T2, `j:kills`).

**5.4 Text the unit reads but does not control.**

- **S1. The git directory's `config`.** Rests on it: `detect`'s `unmounted`, a report, which
  `status`'s launcher follows; `init` decides with git. Grammar, as built by the round `fix-team-core`
  (2026-11-28): git's own config reader, ported as one character reader in `mount.remote_holders`
  and stated in `rewrite/spec/topics/state-directory.md` ("The file grammar the twin follows is git's
  own config reader"): continuations in any section, every escape of a quoted subsection, a second
  header on a line, CRLF; a bad line is no holder. It is held to git by a generated differential
  (`r:holders`), no longer by the three forms this line first gave. Still open, for `team-sync`: the
  ref-name step and `init`'s loop where the twin names a holder git refuses (`WR-team-core-C1-1`,
  `fix-team-core-C2-2`).
- **S2. Versions:** `git --version`, the manifest, `min_plugin`. Rests on it: a grant, the join
  and later the push. Grammar: `git version N.N`, a third number optional; `N.N.N`, optionally
  `-` and dotted identifiers; anything else is `unmeasured` or `refused`. A second comparer,
  written in the test from T-VERSION's sentence: `p:differential`.
- **S3.** The remote's `factory.toml`: the loader (row 7). `--label`, the host name: the label
  rule. `--remote`: a holder's exact name. Git: exit codes and whole lines.

All are closed.

## 6. Findings

- **`D33-1`.** (1) Two rows in `SPECS`: `c:rows`. (2) The rows in `SP/tables/config-keys.toml`,
  (3) the example in `SP/topics/project-configuration.md`, (4) `state.push` reworded ("With team
  use off, state is pushed by `vsdd checkpoint`; with it on, by the sync"): S1's, `config-set`.
  `left-for-builder`: "Built here: 1; remainder for S1: 2 to 4".
- **`D33-2`.** (1) `[team]` in the fingerprint and in `SP/records/config-fingerprint.md`:
  `hook-core`. (2) The case: the cross test. `left-for-builder`: "Built here: the row, the case;
  remainder for H1: 1".
- **`D33-12`.** (1) `detect` under every remote, by file reads: `r:detect`. (2) `init` too, (3)
  several holders, (4) the upstream: `j:two_remotes`, `j:join`. (5) S1's files:
  `commands/init.md`, Syntax, gains `[--remote <name>] [--label <text>]` and loses `ID`'s R2
  sentence; `topics/state-directory.md`, the last condition, gains "or
  `refs/remotes/<remote>/factory-artifacts` for a remote the repository's configuration names".
  `fixed`: the close granted those edits.
- **`D33-14`.** (1) `team.enabled` read unmounted, (2) on: preflight, mount, record, `--label`,
  (4) no person-only flag: `j:join`, `j:refusals`. (3) Else today's mount and the notice:
  `j:notice`. (5) The Syntax line. Outcome as `D33-12`.
- **`D33-22`**, the function half. (1) One function, a line a check: `p:*`. (2) Callers: `init`
  here; the sync, `status`, `doctor`: `team-sync`. (3) Doctor's own lines: `team-sync` too.
  `left-for-builder`: "Built here: 1, `init`'s call; remainder for M1: 2, 3".
- **`d33-fix-2-C2-3`.** (1) T-HISTORY names what a new record starts with, (3) T-PUSH links to it:
  `SP/tables/sync-checks.toml`, M1's, in the finding's words. (2) `records/clone.md` and the
  schema cut to one line, (5) the join writes the mounted head: `j:join`. (4) Proof scenario 17:
  M5's. `left-for-builder`: "Built here: 2, 5; remainder for M1: 1, 3; for M5: 4".
- **Not this unit's.** `D33-19`: `team-sync`; handed on: `clone_read`, the state `never`.
- **Written by this unit.** (a) M1: a network call through `gitrun.git` inherits standard input
  and has no session of its own (`SP/topics/team-sync.md`). (b) M1, S3:
  `commits.push` and `worktrees._remote_head` call `branch_remote`; the latter's remedy, `git
  branch --set-upstream-to`, fails with no tracking ref. (c) S1: the `origin` lines of `detect`,
  `mount_state`, `_branch_tip` are dead. (d) S1's open form. (e) B0: three readers of the
  plugin's version.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `c:rows` K13, `c:closed` | Row 5, also by `config --json`; a created file holds both defaults; N1's edit in a file `init` wrote loads with `enabled` true. 5.1 row 1 | Drop the row; `STR` for `enabled` |
| `c:push_team` | Hunk H: `ok`, `team`, `pushed` false, the remote unmoved; first `synced` | Drop the hunk |
| `k:paths` | 3.2: keys and types on every path, by the shipped schema; corrupt: no JSON, a list, a key missing, an `id` of 15 digits or in capitals | Drop `settled`; skip the `id` rule |
| `k:refusals` | `clone_exists` over a valid, a corrupt, an empty file, bytes unchanged; `bad_how`; `bad_head`; the lock held 6 s | Write over |
| `k:label` K16 | `""`, `" "`, 41 characters, `a\nb`, `a\x07b` refused; `a`, 40 characters, `ada laptop`, `ädä` kept; `" x "` is `x`. Host: 60 characters cut to 40; `\x00` is `clone` | Allow 41 |
| `r:choice` K16 K13 | Each case of 3.3, with `story/S-1.02`, `a b`, `x*y`, `team/up`; each remedy, run, gives `upstream`; no git: `GitError` | Read `%(upstream:remotename)`; answer `none` |
| `r:holders`, `r:detect` | None; `shared`; two; `team/up`; `we"ird`; `[Remote "Caps"]`; packed and loose; `x/F` on `shared` is no remote; equal to `state_remotes` each time; 5.1 row 4. `detect`: `unmounted` for a holder, with an empty `PATH`; `none` without | Scan ref names; let `OSError` leave; drop the operand |
| `p:paths` | 3.5: keys, order, statuses when healthy, with `network=False`, on each refusal | Leave a line out |
| `p:floors` K16 | A stand-in git printing 2.34.0, `2.50.1 (Apple Git-155)`: ok; 2.33.8, 2.9.5: refused; `x`: unmeasured. Plugin, floor: any, `""` ok; 1.0.0, 1.0.0 ok; 1.0.0, 1.0.1 refused; 1.10.0, 1.2.0 ok; 1.1.0-rc.1, 1.1.0 refused; 1.1.0-rc.2, 1.1.0-rc.10 refused; 1.0.0, `v1` refused; unread, 1.0.0 unmeasured | Compare text |
| `p:differential` | S2: both comparers agree over the pairs of 14 versions and 6 other texts | Drop the pre-release rule |
| `p:remedies` K13 | T4, T5: `shallow`, `identity` refused, then ok after the message's commands; the author only in the environment: refused | Read `git config user.name` |
| `p:upstream`, `p:listing` | The two lines follow `branch_remote`; `remote=` changes the first only. The real `remote_head`: a head; no `F`; a silent remote; `network=False` starts no git naming the remote | One reading for both; `ok` on `None` |
| `p:never_raises` | 5.1 row 5; `.git/config`, the refs and `.factory` unchanged by `run` | Remove the handler; record the upstream |
| `j:keys` | 3.6: keys, types, exit code on every path | Lay the keys on the join only |
| `j:notice` K13 | Row 1: ready, `off`, N1, no record, upstream `shared` | An empty notice |
| `j:join` | Row 2, also through `P/bin/vsdd`: the record valid, `joined`, `never`, `remote_head` the mount's head, upstream `shared`, each label | Write `synced`; `require_person`; `--no-track` |
| `j:two_remotes` K13 | Row 3: no `.factory`, no local `F`; the first `next` line, run: ready. One remote `team/up`: mounted | Take the first; drop t5 |
| `j:refusals`, `j:options` K13 | Each cause of 1.4, first without it; each remedy run, then it works | Mount before the preflight; drop a check |
| `j:unreadable`, `j:blind` | 5.1 rows 7, 6 | Read it as `off`; answer `[]` |
| `j:kills` | 5.2: a raise after `track_remote`, in `mount_state`, in `clone_new`; the next run: ready, no record, one `F` | Write the record first |
| `j:odd_names`, `i:other_remote` (changed) | 5.1 row 9, with the label `ädä's läptop`. The clone mounts from the other remote | An ASCII rule; put R2 back |
| `X/test_config_set__team_core.py` | As `RS` 3 gives it: the parity helper on `team`; six files valid for both or neither; N1's command on a file `init` wrote | Not run here |
| `X/test_hook_core__team_core.py` | `run_hook` of `SessionStart/startup`, `entries=()`, three times, `[team]` changed before the second: only the second output names `team` | Not run here |

The environment is the template's.

## 8. Order of work, and what the builder returns

Below on the stack: seam 1, `init-detect`, `records-locks`, seam 2. Not to touch: section 2.

1. The schema; `tools/build.py`, then `--check` and `tools/check.py`.
2. The `SPECS` row; `S/clone.py`; `S/remotes.py`, `S/mount.py`; `S/preflight.py`; with their tests.
3. `U/_team_repo.py`, `S/cmd_init.py`, `j`, `i:other_remote`; hunk H; the two cross tests.
4. The spec files; `python3 -B rewrite/tools/spec_lint.py`.
5. While working: `uv run --no-sync python -m pytest -q tests/unit/test_team_core_*.py
   tests/unit/test_init*.py tests/unit/test_mount.py tests/unit/test_config*.py`, with `RL`'s
   push tests; before reporting, all of `../ORCHESTRATION.md` section 3.

The return: the template's seven items; in (7) the two cross tests, not run.
