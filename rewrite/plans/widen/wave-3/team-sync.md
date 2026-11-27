# Unit plan: `team-sync` (wave 3; packages M1, M6)

Briefs `SP/packages/{M1,M6}.md` (`SP` = `rewrite/spec`) and the spec files they list. Base:
trunk `8e1bbf81`, **planned against its code** where section 4 says "at the base". **Against
promises,** not on the trunk, corrected at the cut (`W2` = `../wave-2`): `W2/team-core.md` 3.2 to 3.5, hunk H (`TC`);
`W2/status.md` 3.3, 3.4 (`ST`); `W2/survey-plan.md` 3.2, 3.4 (`SV`); `W2/doctor.md` 3.2 (`DR`);
`W2/jobs-rest.md` 3.4; `W2/ORDER.md` 6, 9; `../wave-1/{gate-guard,ci}.md` 3. Paths as
`../ORDER.md`; `FR` = `S/surveys`; `F` the state branch, `L` the mount's head, `Fh` the fetched
head, `R0` = `sync.remote_head`. Tests: `n`, `fl`, `o`, `c`, `r`, `j`, `m`, `sv`, `rp` =
`U/test_team_sync_{net,flush,outcomes,combine,record,job,cmd,survey,report}.py`; `g` =
`T/gitfloor/test_git_facts.py`; `h` = `TH/test_team_sync_callers.py`; `n:x` is `test_x`; `RS` =
`RESOLUTIONS-state.md` here.

## 1. Scope

**1.1 Built by this unit.** `vsdd.state.sync.sync` and `vsdd sync`; the flush's path filter
and team part; the network form of the git helper; the checks of `sync-checks` and T-LOCAL; the
clone records `switched`, `joined` (T-SOLO), `remade`, and their update;
`JobSpec.self_collect`; the sync in every survey and checkpoint; `sync` in the group `author`;
the team lines of `status` and `doctor`; each git fact as a test, with a CI job.

**1.2 Already there** (base). `gitrun.git`, one form; `commits.flush`; `commits.push`, T-SOLO's
push with a lease; `commits.remote_head`, M1's exact-name lookup.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| T-CLAIM, T-PUBLISH, T-RELEASE, T-HOLD; T-SWITCH's claims and its refusals but `state.push`; `lost`, `work_claims`, `elsewhere`, the claim lines | `team-claims` (4): rows of `sync.ROWS`, a survey row after `begin` | On a team no survey starts a run: M-CLAIMS (`sv:claims`); `lost` is `[]` |
| T-SETTLE, T-MINT, T-HANDOFF, T-WHO's record fields; the settle job's caller, `unpublished`'s writer; a `sync` key in the checkpoint's result | `team-records` (5) | Two settlements of one decision: the remote's stands, ours is set aside (`c:table`); `request` is `""`; the checkpoint's `error` carries the outcome (`sv:checkpoint`) |
**1.4 Ordinary use.** Through `P/bin/vsdd`, on two clones of one bare repository. No shell
text is read: no corpus.

| # | Must work | Test |
|---|---|---|
| 1 | `vsdd sync`, `--json`, twice, by the main session and a person; with `--wait 0`, then again; a call after the job ended starts a new sync | `m:plain`, `h:main`, `j:later_call` |
| 2 | A pushes a record, B's `vsdd sync` takes it; both change different files: combined on both; a project at `pro j é/` | `m:two_clones` |
| 3 | `[team] enabled = true`, then `vsdd status --fix` (`SP/config/team.md`): `switched` | `r:switch` |
| 4 | A clone mounted before the team formed joins at its next checkpoint or `vsdd sync` | `r:solo_join` |
| 5 | A survey on a team reads a teammate's approval, fetched first; a checkpoint publishes | `sv:fresh`, `sv:checkpoint` |
| 6 | `vsdd sync --label "ada laptop"`; `vsdd status`, the briefing, `vsdd doctor` on a team | `m:label`, `rp:*` |
| 7 | Team use off: the built state push. A sync beside an agent's uncommitted file | `m:team_off`, `c:uncommitted` |
| 8 | Refused, first accepted without the cause: each row of 3.3; `vsdd sync` by an implementer; a survey not `synced`; a lost record | `o:paths`, `h:agent`, `sv:fresh`, `r:remade` |

## 2. Files

**New.** `S/{sync,sync_combine,sync_push,cmd_sync,status_team}.py`, `FR/row_team_sync.py`,
`V/doctor/checks_team.py`; the nine `U/` test files, `U/_team_sync.py`,
and `U/test_team_sync_facts.py`, which imports `g`'s tests so that every suite runs them;
`T/gitfloor/{__init__,test_git_facts}.py`; `h`; `X/test_survey_build__team_sync.py`.

**Extended.** Five story-path statements change, each held by a test that passes at the base
and is not edited (`UC` = `U/test_state_commits.py`, `UP` = `U/test_records_locks_push.py`):

1. `gitrun.git`, the `subprocess.run(...)` call: `text=True` becomes `encoding="utf-8",
   errors="surrogateescape"`. `UC::test_flush`.
2. `commits.flush`, `return _flush_locked(root, reason, run=run)`: also passes `paths=paths`.
   `UC::test_flush`.
3. `commits._push`, the last `refused` return: its `error` ends as M-SOLO.
   `UP::test_solo_refused`.
4. `commits.push`, `TC`'s hunk H: the `team` answer becomes the sync's outcome in
   `_push_result`'s keys, `ok` for `synced` only. `UP`, whole.
5. `store._encoded` (`S/store.py`; `ORDER.md` 9, WC3-3): both `.encode("utf-8")` become
   `.encode("utf-8", "backslashreplace")`. `U/test_state_store.py`.

All else is added. `S/gitrun.py`: 3.1. `S/commits.py`: 3.2; before statement 3 a branch,
T-SOLO's join: `sync.sync(root, "join")` where `factory.toml` at the fetched head has team use
on; the public names `contains`, `merge_base`, `sandbox_cause`, `is_commit` over the privates
the sync reads. `S/survey.py`: no hunk (`RS` P1). `G/jobs.py`: 3.5. `S/clone.py` (`TC`'s):
`clone_update`. `ST`'s `SR.SECTIONS`: one row. `DR`'s `CHECKS`: four rows; `team.pending`
goes. `V/policy/walls.toml`: `"sync"` joins `[callers].author`, and `expected["author"]` of
`U/test_policy.py`. `P/schemas/`: optional `newer_plugin` in `clone`; `status`, open, is
not edited. `next/.github/workflows/ci.yml`: one job below the marker (D6), and T7's clause in
`T/lint/test_ci_workflow.py` (`ORDER.md` 6.5). Other units' tests that change: `TC`'s
`c:push_team`, `SV`'s T19, `X/test_team_core__survey_plan.py` (no `team` answer); `DR`'s
`tp:team`; `U/test_init_detect_checks.py::test_non_utf8_tracked_path_unmeasures_never_crashes`
(`path-classes` is measured: `unclassed`; exit 0 still).

**Generated.** None.

**Spec files.** `tables/sync-checks.toml`. T-FRESH's form: "A step of `vsdd survey`: the opening
sync, after the two rows that read only the caller marker and before every other precondition".
T-HISTORY gains, and T-PUSH changes, the sentences of `ORDER.md` 9 ("`team-sync`"), word for
word. `commands/sync.md`: D1 to D4; the states of team use off; `failed`.
`records/clone.md`, the schema: `newer_plugin`. `tables/team-checks.toml`, T-LOCAL: "It runs
while team use is on." `topics/team-git-facts.md`: D6.

**Not touched.** `S/{survey,worktrees,mount,preflight,remotes,locks}.py`;
`C/dispatch.py`; the hook core; `E/`; `next/pyproject.toml`; `T/team/`.

**Test support.** `U/_team_sync.py`, on `U/_repo.py::make_project(remote=True)` and `TC`'s
`U/_team_repo.py`: `pair(tmp_path)`, clone A (`switched` by the real sync) and B (`joined` by
the real `vsdd init`), remotes `shared` and `upstream`, two identities; `hook(bare, name,
body)`, a `pre-receive` or `post-receive` script.

## 3. Interfaces this unit provides

**3.1 `gitrun.git`,** signature unchanged. `NETWORK_COMMANDS = ("ls-remote", "fetch", "push")`;
`subcommand(args) -> str`, the first argument that is no option and no value of `-c` or `-C`.
Such a call takes the network form: `-c core.askPass= -c credential.interactive=false` first;
`GIT_ASKPASS=""`, `SSH_ASKPASS_REQUIRE=never`; standard input `/dev/null`; its own session; at
`timeout` the process group is killed and `GitError(..., 124, ...)` raised as today.

**3.2 `commits.flush(root, reason, *, run="", paths=None)`.** `paths`: state-relative, one
ending `/` a subtree; `None` is today's flush; `()` commits nothing (`clean`). With team use on,
two added branches read `sync.stamp(root, cfg)`: before staging, `failed` with M-WHO or M-NOREC,
and a changed path under `.factory/local/` is `rejected` as `local_path`; then the message is
built again with `Code-Head:` the remote-tracking head of the integration branch (`-` when
unread) and the trailers `Clone: <id>`, `Plugin: <version>`.

**3.3 `sync.sync(root, reason, paths=(), *, run="", budget=60.0, call_seconds=30) -> dict`.**
Never raises. `REASONS = ("survey", "checkpoint", "fix", "sync", "join", "settle", "claim",
"mint", "open", "deliver", "decide")`: full for the first four when no lock entry that is not
stale names a run other than `run`; else partial, the flush limited to `paths`. `budget` bounds
the wait for `sync.lock` and all network calls (`None`: the job's 600 s each). `_result` builds
every answer: `ok` bool; `state`, `remote`, `head`, `error` str; `pulled`, `pushed` int;
`aside`, `settled`, the record's entries; `lost`, `[]`; `hand_edits`, `{path, kind, commit,
author, detail}`, `kind` `fails_check`, `outside_factory`, `local_path` or `newer_plugin`. The
first seven rows are written to the clone record.

| `state` | `ok` | When |
|---|---|---|
| `synced` | true | The remote's head is the mount's; also with no fetch (D3) |
| `unpushed` | false | T-PUSH `unknown`: the commit joins `sync.unknown` |
| `unreachable` | false | The listing or a fetch failed or passed its limit; the budget is spent |
| `missing`; `rewritten` | false | T-HISTORY: nothing combined or pushed |
| `diverged`; `blocked` | false | T-COMBINE; the fast-forward would overwrite an uncommitted file |
| `refused` | false | A preflight line not `ok`; a flush `failed` or `partial`; a `switch` row; no record (D1); the fetched `factory.toml` does not load or sets a floor not met; T-LOCAL's key; a push not taken, the remote unmoved |
| `busy` | false | A lock not had in time; five lost races |
| `off`, `no_remote`; `partial` | true; false | Team use off: `commits.push`'s answer in these keys |
| `failed` | false | The push's word, where the spec names no state: `factory.toml` does not load; the sandbox refused a write; a surprise, its `repr` |

**3.4 Beside it.**
- `sync.hold(root, *, wait)`: `local/sync.lock` (`store.locked`, re-entrant in a process);
  `StoreBusy`. `sync.remedy(result) -> str`.
- `sync.opening(root) -> str`: `""` with team use off; else a survey's full sync: M-FRESH unless
  `synced`, then M-CLAIMS unless `claims_built()` (`vsdd.state.claims` is found).
- `sync.ROWS`, additive, between `# >>> sync rows` and `# <<< sync rows`: `Row(kind,
  "module:function")`: `early(root, full) -> bool` (work is left: no early `synced`);
  `switch(root, cfg) -> str` (a refusal); `local(root, plan)` (the combine has decided, no tree
  is built); `carried(path) -> bool`. Shipped: `Row("switch", "vsdd.state.sync:push_on")`.
- `sync_combine.changed_between(repo, old, new) -> list[tuple[str, str]]`
  (`git diff-tree -r --no-renames --name-status -z`); beside it `incoming`, `decide` (a `Plan`:
  `take`, `aside`, `conflicts`) and `build`. `sync_push.push_commit(root, commit, *, built_on,
  remote, timeout) -> dict`: `verdict` (`accepted`, `missing`, `rewritten`, `refused`,
  `lost_race`, `unknown`), `remote_head`, `error`.
- `clone.clone_update(project, mutate, *, now=None) -> dict`, under `flush.lock`: reads, calls
  `mutate(record)`, drops `aside` and `settled` entries past `state.retain_runs_days`, oldest
  first, while over `CLONE_CAP`, writes; `StoreRefused` `no_record`, `over_cap`.

**3.5 `JobSpec.self_collect: bool = False`,** the last field; three added branches:
`_spawn_worker` puts it in the payload; `worker_main` then sets `collected` true in the done
record, at its end and in the alarm handler. No new record key: `job-record` is unchanged.

**3.6 `vsdd sync [--label <text>] [--json] [--wait <seconds>]`** (`needs="mounted"`). Team use
on: `jobs.attach` of `sync.job_spec(root, session=, label=, settle="")`: command `sync`, subject
`F`, no commit, work `vsdd.state.sync:work`, error shape `_result` with `failed`,
`self_collect`; `settle=<id>` gives the subject `settle:<id>`, the reason `settle`, the one
path that decision's record. Team use off: `sync.sync(root, "sync")` in process. Exit 0 for
`ok` and for pending (`{ok: true, state: "pending", retry}`), else 1; 2 (`Refuse`) for a bad
option or label, and for `--label` with team use off. Text: `sync: <state>`, `error`, `remedy`.

Messages; `m:remedies` runs each remedy as the refused caller. With `P` = `git -C .factory -c
core.hooksPath=/dev/null push <remote>`:
- `remedy`: `unpushed`, `busy`, `unreachable`: `vsdd sync`. `missing`: `P
  refs/heads/F:refs/heads/F`. `rewritten`: both heads, the vanished commits' authors; `P
  <R0>:refs/heads/F`, or `git -C .factory reset --hard refs/remotes/<remote>/F`; then `vsdd
  sync`. `diverged`: the path, both authors, `git -C .factory merge refs/remotes/<remote>/F`,
  then `vsdd sync`. `blocked`: the file to move. `refused`: its cause's line.
- M-FRESH: "no run starts: the opening sync ended <state>: <error>. <remedy>". M-CLAIMS: "team
  use is on and work claims are not built yet: no run starts on a team".
- M-WHO: "git has no identity for this clone: git config user.name "<name>" and git config
  user.email <email>". M-NOREC: "team use is on and this clone has no record: run
  /vsdd-factory:status --fix".
- M-SOLO: the built text up to the merge command, then "then vsdd sync. If a second clone runs
  the factory: vsdd config set team.enabled true in your own terminal, then
  /vsdd-factory:status --fix".

**3.7 The reports.** `Section("team", "vsdd.state.status_team")`. `collect`: `sync`, `null`
without a record, else `{clone, label, how, state, at, ahead, error, newer_plugin}` with
`unpublished`, `unknown`, `aside`, `settled`, each cut to five beside a `<name>_more` count.
`SYNC_BYTES = 1500` bounds the key's compact JSON (`RS` P8): `error` is cut at 200
characters, then the longest list.
`problems` and `brief` (slot `problems`): `sync_<state>` with `remedy`, not for `synced`, and
one for each list, and `newer_plugin`, when not empty. `report`: a `Sync:` line. `checks`:
`preflight.run(root, config, network=False)`, a problem for a line not `ok`. `REPAIRS`:
`team_sync` (`sync(root, "fix")`), `team_aside` (5.3). Doctor rows, `skipped` with team use
off: `team.preflight` (a line an id, the listing on; it alone can `fail`); `team.addresses`,
as `scheme://[user[:password]@]host...` or `[user@]host:path` without the user part, any other
form "not shown"; `team.state-length`; `team.rules`, with "whether this clone may push is not
measured".

**Changed promises.** `flush`'s callers (`grep`: `survey`, `checkpoint`, `deliver`,
`compaction`) print its `error` when a team clone has no identity or record. `commits.push`:
statement 4 of section 2.

## 4. Interfaces this unit needs

**At the base** (each opened): `store.{locked, write_via_tmp}`; `commits.{remote_head,
record_kinds}`; `artifacts.{check_text, changed_paths}`; `paths.classes_of` as
`S/registers.py` calls it, with `policy.tables().classes[<n>]["write"]`;
`locks.{lock_entries, lock_is_stale}`; `config.loads`; `mount.mounted`; `jobs.attach`.

**Promises, real code at the cut.** `TC`: `clone.{clone_read, clone_new, clean_label,
CLONE_CAP}`, `remotes.branch_remote`, `preflight.{run, plugin_version}`, hunk H. `ST`:
`Section`, `Repair`, the verbs of its 3.3; `notes.NOTES_KEEP`. `SV`: `FR.Row`, `FR.Stop`,
`FR.Ctx`; path E ends a survey with no marker at the step `marker` (if the built step defers
that, the row reads the marker under the name `SV` built). `DR`: `Check`, `Line`, `Env`.
`gate-guard`: `not_granted`.

**Same wave** (`RS` 2, 3). `survey-build` (P1): the story is a frame like its four, so
`FR.Row("survey", "marker", "team_sync", fn)` precedes the preconditions of all five;
`fn(ctx)` raises `FR.Stop` with `sync.opening`'s text when it is not empty.
`X/test_survey_build__team_sync.py` holds the `story` leg of `sv:*`; until `survey-build`
lands, `survey story` starts with no fetch. `flags-plan` (P8) writes the test of both status
keys. Second, in other statements: `flags-plan` in `S/gitrun.py`,
`flags-story` in `G/jobs.py`.

**One home.** Read, not retyped: `commits.remote_head`; `branch_remote`; the preflight; a
class's write mode (`classes.toml`); `record_kinds()`; `NOTES_KEEP`; `retain_runs_days`. New
shared names: those of 3.1 to 3.7. Ties: `c:incoming_tie` (`incoming` and the flush agree on
twelve fixture files); `o:local_keys` (`LOCAL_PATH_KEYS` is the rows of
`SP/tables/config-keys.toml` typed as paths or globs; it reads `rewrite/spec`: reported).

**Facts about tools.** In `mktemp -d`, git 2.50.1, macOS:
- T1. A commit built on `Fh` with a temporary index and `commit-tree -p Fh -p L`: `git merge
  --ff-only` exits 0 and keeps an untracked file; `git push
  --force-with-lease=refs/heads/F:<Fh>` of it prints `Done`. Over an untracked file of the
  target's name the fast-forward exits 1, the head unchanged. With 3.1's two `-c` settings
  `ls-remote` exits 0.
- T2. A transport that waits (`core.sshCommand`), cut at 2 s: git alone killed, it still ran;
  the group killed, it was gone. One that reads `/dev/tty`, in its own session: git exits 128
  after 0.1 s.
- Facts 1 to 21 of `SP/topics/team-git-facts.md` (2.34.1): `g`. `git merge-file` exits with its
  count of conflicts, 255 on an error.

## 5. Design decisions

- **D1. A team clone with no record.** The sync fetches and reads `factory.toml` at `Fh`. Team
  use off there: it is switching: the `switch` rows, then `clone_new(how="switched")`. On
  there: `joined` for the reason `join`, `remade` for `fix`, M-NOREC (`refused`) for any other.
  `remote_head` starts as the merge base. No state branch on the remote: `refused`, with
  `missing`'s push.
- **D2. The preflight's listing is the sync's first.** Its `remote` line `refused` is `missing`,
  `unmeasured` `unreachable`; another line not `ok`, `refused`. The floor is judged again on
  `factory.toml` at `Fh` before the mount moves.
- **D3. Early `synced`:** the listed head is `R0`, `L` is `R0`, `sync.unknown` is empty, no
  `early` row has work. `rewritten`: only when `R0` is not in `Fh` and is in `L`.
- **D4.** T-COMBINE's commit has the parents `Fh` and `L`: the lease on `Fh` and the
  fast-forward from `L` both hold (T1). T-INCOMING reports and stops nothing; it reads blobs at
  `Fh` and writes no file, so nothing walled is copied.
- **D5.** Until claims exist no run starts on a team (M-CLAIMS): one refusal for all M2 has not
  built; its module then makes `claims_built()` true.
- **D6.** The facts live in `T/gitfloor/`, outside `testpaths`. The job `git-floor` runs
  `uv run pytest -q tests/gitfloor` in `container: ubuntu:22.04` (git 2.34.1, OpenSSH 8.9) with
  `VSDD_GIT_FLOOR=1`, under which a skip or another git version fails. Fact 10's sshd leg runs
  only there; T2's stand-in holds the form elsewhere.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| `factory.toml` invalid; the record corrupt | `failed`; `refused`: "remove <file>, then /vsdd-factory:status --fix" | `o:blind` |
| Git absent; a listing or fetch fails or passes 30 s; the budget spent | `refused` (preflight); `unreachable` | `o:paths`, `n:limit` |
| The sandbox refuses a write under `.git`; an ancestry read exits other than 0 or 1; no merge base | `failed`, `commits.sandbox_cause`'s text; `failed`; `refused`, the built fresh-init text | `o:blind` |
| A class table unreadable; `merge-file` 255; an object write fails. `notes.json` unparsable on a side | `failed`, nothing moved. The `code` rule | `c:blind`, `c:table` |
| The record over its cap after pruning | `refused`, nothing moved: "delete what you have dealt with under .factory/local/aside/, then vsdd status --fix" | `r:cap` |
| A path with a space, `é`, `*`; a name that is not UTF-8 | Whole, by `-z` and literal pathspecs; in the clone record as `\xNN` (TS-5) | `c:odd_names`, `n:decode` |
| Nothing changed; `paths=()`. A row of `ROWS` raises | `synced`, one listing; no flush. `failed` naming the row | `o:early`, `o:rows` |

A broad `except Exception` stands in `sync.sync` alone: `failed`.

**5.2 Kill points and shared state.** One loop over six steps, five rounds at most; a step goes
on, ends with a state, or answers `again`:

| Step (lock) | Does | Ends with |
|---|---|---|
| `preflight` (`sync.lock`, kept to the end) | D2, D1 | `refused`, `unreachable`, `missing`, `busy` |
| `flush` (`flush.lock`) | Full or partial | `refused`, `busy` |
| `fetch` | Lists (round 1: the preflight's), D3, fetches, T-HISTORY, the floor | `synced`, `unreachable`, `missing`, `rewritten`, `refused` |
| `local` (`flush.lock`) | `incoming`; `unknown` settled; `decide`; `local` rows; 5.3's check; aside files, then their entries; `build`; the fast-forward; then `R0 = Fh` | `diverged`, `blocked` |
| `push` | T-LOCAL's keys; `push_commit` of `L`, built on `R0` | `accepted`: `R0 = L`. `lost_race`: `again` from `fetch`, `busy` after five. `unknown`: `unpushed`. The other verdicts |
| `outcome` (`flush.lock`) | `again` unless the mount's head is the pushed commit; the record | |

A kill leaves, after the flush, a commit the next sync pushes; after the aside files (in a
folder named by `L` and `Fh`: a second run writes the same) or their entries (found by `kept`,
never doubled), an entry one sync early; after `build`, loose objects and an index under
`local/tmp/`; after the fast-forward, a mount ahead of `R0`, checked again from `R0`; after an
accepted push, a remote that holds `L`. The record's one lock is `flush.lock`, held across no
network call; whole syncs take `sync.lock`.

**5.3 Destructive actions,** each with its proof. The fast-forward: `mount.mounted`,
`--ff-only`, no changed or untracked path of the mount in `changed_between(L, C)`
(`c:blocked`). The push: `contains(R0, commit)`, the lease naming `R0` (`o:rewound`).
`team_aside` deleting a file past retention: its entry's `kept`, resolved, is a regular file
under `.factory/local/aside/` (`rp:aside`). Writing `branch.F.remote` and `.merge`:
`branch_remote` answers `single` (T-REMOTE; `r:upstream`).

**5.4 Text the unit reads but does not control.** All closed; none is a grant. (1) Trailers of
arriving commits, read by git's own parser (`%(trailers:key=...)`), for a report: a commit with
none of `Run`, `Clone`, `Plugin` that changes a path of a `code` class is `outside_factory`
(`c:incoming`). (2) A remote's address, shown only, in 3.7's two forms (`rp:address`). (3) The
tool's own arguments in `subcommand` (`n:forms`). (4) Git's `-z` records and exit codes.

## 6. Findings

`LFB` is `left-for-builder`: "Built here: <parts>; remainder for <package>: <rest>".

| Id | Built here | Outcome |
|---|---|---|
| `D33-3` | a to d: `fl:*`. e: `c:*`. f: `o:locks`, `o:rewound`, `o:race_checked`, `o:listing` | `fixed` |
| `D33-29` | The network form of every listing, fetch and push: `n:*`, `g:fact_10` | `fixed` |
| `D33-31` | 1 the field: `j:later_call`. 2 the settle job's key and path: `j:settle` | `LFB`, M3: 3, its caller |
| `D33-4` | `sync` in `author`, the pin, both cases: `h:*` | `LFB`, M2, M3: `claim take`, `claim release` |
| `D33-6` | 1 the survey's sync; 3 the checkpoint's, the run ended whatever its outcome; 4 team use off: `sv:*` | `LFB`, M2, M3: 2, the claim, T-RELEASE, T-HANDOFF |
| `P3OPS-13` | The fetch half: `sv:fresh` | `LFB`, M2: claims |
| `D33-19` | The clone record's lines, `sync` in the object: `rp:status` | `LFB`, M2, M3: claim lines; a settled, unpublished decision |
| `D33-22` | 2 the preflight's callers; 3 the doctor's lines: `rp:doctor` | `fixed` |
| `D36-17` | 1 the sync's place, 2 T-FRESH's cell, 3 for the marker, against a bare remote: `sv:no_marker` | `LFB`, P2: its row before `team_sync`, its case |
| `d33-fix-2-C2-3` | 1, 3 the words of section 2; the starting value: `r:start_head` | `LFB`, M5: 4, scenario 17 |
| `WR-init-detect-F1-1` (M1's) | One decoding mode; call sites work on escaped names: `n:decode`. The store's write side, statement 5: `n:store` | `fixed` |

Written here: TS-1 (S2c) the briefing's push line, read from the newest run record, outlives
a later `vsdd sync`: print it while no clone record is newer. TS-2 (S2a) `StoreCorrupt`
names the path, not the commit and author T-INCOMING asks for. TS-3 (M3) the checkpoint
result's `sync` key. TS-4 (S2b) `topics/state-commits.md`, "Push": M-SOLO. TS-5 (H1, `close-out`)
`events._encode` is strict: an event that held an escaped name would raise; none here does.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `n:forms`, `n:limit`, `n:asks`, `n:decode`, `n:store` | 5.4 item 3, 14 argument lists. Under a pty a waiting transport is gone at the limit, and one reading `/dev/tty` fails at once, first shown waiting in the plain form (T2). An index entry `caf\xe9.txt` reads back as its bytes; a closure listing it is written and read back equal (`RS` 5) | Read `args[0]`; kill git alone; no new session; `strict`; a strict `encode` |
| `fl:paths`, `fl:team` | `None`, `()`, a file, a subtree, a deletion. M-WHO, first with an identity, its remedy run; M-NOREC; four trailers; `local_path` | Ignore `paths`; skip the identity read |
| `o:paths` | 3.3: keys and types on every row, each cause first absent; the record written or not | Drop `settled` on one path |
| `o:history`, `o:early` | By hand: `R0` in `Fh`; not in `Fh`, in `L`; in neither; no branch; each conjunct of D3 false in turn | Test `Fh` alone; drop a conjunct |
| `o:push` | T-PUSH's five answers, with `hook`; `unknown`, then `settled`; four lost races then taken, five: `busy` | Read git's text; allow six |
| `o:rewound`, `o:race_checked`, `o:listing` | Rewound between fetch and push: `rewritten`, nothing put back. The winner's failing record is in `hand_edits` before the mount moves. A branch whose name ends in `F`: `missing` | A plain push; `R0` moved by the judging fetch |
| `o:locks`, `o:blind`, `o:rows`, `o:local_keys` | A settlement and a closure write succeed while a fetch hangs; a second sync is `busy` in its budget. 5.1. The tie | `flush.lock` across the fetch |
| `c:table`, `c:*` | T-COMBINE by hand: one side; both, `code`; notes (2 and 3; 3 and 3, five kept); text in two places; in one line; removed and changed; added twice, equal and not. Row 7; 5.3; 5.4 item 1; the tie; 5.1 | Take ours for a `code` path; check the tree out; skip 5.3's check |
| `r:*` | D1 each way, also killed after the record; `push_on`; the merge base; 5.3; 7,900 and 8,100 bytes | `how` from the caller; write over a record |
| `j:later_call`, `j:settle` | `D33-31`'s two tests; the starter and an attached call get the result; a gate's job is served as before | Drop the worker's branch |
| `m:*` | Rows 1, 2, 6, 7; each remedy of 3.6 | A remedy naming `vsdd nosuch` |
| `sv:*` | Row 5 for `spec` (`story`: the cross test), each state's refusal; no marker: the remote's refs and the state directory unchanged but the event log; M-CLAIMS, then `claims_built` true; exit 1, the lock released, when not `synced` | Sync after the preconditions |
| `rp:*` | 3.7 by key and line; `never`; team use off: nothing, `skipped`; 12 addresses, no password shown; 5.3; the key at its maxima under `SYNC_BYTES` | Print git's address; no cut |
| `h:main`, `h:agent` | `run_hook` with `gate-guard`'s row: the main session passes, an implementer is `not_granted` | Drop the word |
| `g:fact_1` to `g:fact_21`; the cross test | Each fact, on the git at hand; section 4 | Fact 16: a plain push; not run here |

The environment: the template's and `ORDER.md` 6.4's (the cross test, `h`); waits end at 20 s.

## 8. Order of work, and what the builder returns

**Before the start,** on the trunk: `team-core`, `status`, `survey-plan`, `jobs-rest`, `doctor`,
`gate-guard`. Order: section 7's test files from the top, each with its code; then the schemas
and `tools/build.py --check`; the spec files and `python3 -B rewrite/tools/spec_lint.py`; the
CI job. While working: `uv run --no-sync pytest -q tests/unit/test_team_sync_*.py
tests/hooks/test_team_sync_callers.py
tests/unit/test_{records_locks_push,state_commits,state_store,init_detect_checks,jobs,policy}.py`; the whole suite and
`tools/check.py static` once. Not to touch: section 2's list. Story-path code changes: the real
story run is made from the worktree before it lands. The return: the template's seven items.

**Open question:** probe P10-11 of `RESOLUTIONS.md` (CI's first push with the job).
