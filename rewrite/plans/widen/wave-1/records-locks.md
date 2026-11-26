# Unit plan: records-locks (wave 1; packages S2a, S2b)

Briefs: `rewrite/spec/packages/{S2a,S2b}.md`. Spec: `topics/{digests,run-lock,state-commits,spec-lock,
state-api,hotfix-cycle}.md`, `records/{run,lock,decision,closure}.md`, `commands/{lock-release,sync}.md`,
`rules/artifacts.md`, `tables/{sync-checks,team-checks}.toml` (T-SOLO, T-PUSH, T-REMOTE). Base
`6d2ae47e` alone; builds on `rewrite/plans/step-3/records.md`. `RS` is
`wave-1/RESOLUTIONS-state.md`: the wave's promises.

`S` = `next/plugins/vsdd-factory/py/vsdd/state`; `U` = `next/tests/unit`; `X` = `next/tests/cross`;
`<x>::<name>` = `test_<name>` in `U/test_records_locks_<x>.py`, and so for a named file; `B` = the
state branch (`mount.STATE_BRANCH`); the mount = `.factory/`.

## 1. Scope

**1.1 Built by this unit.** The three lock predicates of `topics/state-api.md` with the computed
facts under them; the `release` digest and its staleness; a child run under its parent's lock
entry; the lock scope of a hotfix branch; the state push for one clone (T-SOLO).

**1.2 Already there** (read at the base). Nothing reads `run.parent`; `lock_scope` knows the
integration branch only; `decision_open` has no `accepted`; a `release` record never reads stale
(`_stale` judges it by `files`); `commits` has no push.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| Notes, the driver flag, the push in `vsdd status` | `status` (2) | Not met here |
| Walled findings in `store_step` | `verdicts-rest` (2) | `walled_not_built`; `U/test_state_steps.py::store_step` |
| The request files; their call from `settle_decision` | `cycles` (1); `survey-plan` (2), a named hunk here calling `cycles`' `settlement_wants` and `settlement_sync`, the one interface | `not_built` (`U/test_state_decisions.py::settle`) |
| Run retention; the store's leftover temporary files | `status` (2), by `cycles.run_removable`, the one proof | Nothing prunes |
| The checkpoint calling the push; a story admitted to a child run | `survey-plan` (2): `commits.push(root)` replaces `checkpoint._push_gap(root)`; `admit` asks `locks.lock_holder` | S3's "not built yet"; `not_holder` (`U/test_admission.py::admit_requires_live_run_holding_lock`) |
| A run taking a second scope (the hotfix merge back) | `release` (4), a hunk in `locks.py` | Nothing calls it |
| Team use: the sync, trailers, T-SOLO's clause for a team formed meanwhile, T-REMOTE's recorded upstream | `team-core` (2), `team-sync` (3) | `[team]` does not load: push is `failed` (`push::push_paths`) |
**1.4 Ordinary use.** Rows 1 to 5 go through `dispatch.main` or the hook runner; 6 to 8 are calls
the cited spec file leads to, which no shipped file makes yet.

| # | Row | Result | Test |
|---|---|---|---|
| 1 | `vsdd lock release` by the session holding the integration and a hotfix scope | Both released, both runs ended, exit 0 | `cmds::release_two_scopes` |
| 2 | The same with a live child run under the entry | The child is ended too | `cmds::release_ends_child` |
| 3 | `vsdd lock release` while another session's live hotfix entry stands | Exit 1; `holder` is that entry | `cmds::release_keeps_other_scope` |
| 4 | `vsdd decide release@<cycle> approve` in a terminal | Exit 0 while the ref names the digest; exit 1 `stale` after a commit | `cmds::decide_release` |
| 5 | A subagent's Bash call `vsdd ... --run <child>`, through the hook runner | The parent entry's `seen` moves | `child::hook_refresh` |
| 6 | `run_begin(scope=lock_scope(root, branch="hotfix/1.2.1"))` beside a live integration run (`topics/hotfix-cycle.md`) | Both live | `scope::hotfix_beside` |
| 7 | The three predicates (`rules/artifacts.md`) | The examples of 7 | `pred::*_examples` |
| 8 | The checkpoint's push (`topics/state-commits.md`): first, later, nothing new | `synced` | `push::first_and_later` |
| 9 | Refused: a push while the remote holds commits this clone lacks, or none it shares (after `init --fresh`) | `refused`; nothing changed | `push::solo_refused`, `::no_common_history` |
| 10 | Refused: a child whose parent does not hold the scope | `parent_not_holder` | `child::child_refusals` |

No corpus: the unit reads no shell text.

## 2. Files

**New.** `U/test_records_locks_{pred,release,child,scope,push,cmds}.py`;
`X/test_init_detect__records_locks.py`.

**Extended**, in `S/` by additions and added branches only.

- `S/decisions.py`, `S/digests.py`, `S/runs.py`, `S/locks.py`, `S/commits.py`: the names of section
  3, with `PROVEN_KEY` and `FROZEN_KINDS`; `__all__` of `decisions` gains the three state-API names.
  Added branches: `_stale`, a first one for `release`; `run_begin`, one for a `parent`, first inside
  the file lock; `_belongs`, the child; `_take_over` and `lock_release` end the run's children before
  their built `run_end`, in the same `try`, reading the budget again after; `_live_lock_run`, a
  first one: more than one live run gives `""`.
- `U/state_fixtures.py`: `make_project` gains `remote=False`; adds `git_env()`, `caller_marker`
  (by `hooks.caller.write_marker`), `approve_spec`, `second_clone`, and `open_release(root, cycle)`:
  a `release` decision with the integration branch's `ref` and its digest.
- `U/test_state_cmds.py` (a hunk: the three `test_cmd_decide*`) and `U/test_state_commits.py` (line
  264): the tests that open a `release` decision open it through `open_release`; nothing else in
  them changes. `U/test_state_store.py::package_names`: three rows.

**Generated.** None.

**Spec files**, edited with the code:

- `topics/digests.md`: "For `release`, the digest is the commit" gains: the full id of the commit
  the record's `ref` names; stale when it names another commit or cannot be read.
- `records/decision.md`: `ref` joins the fields; "it does not run git" gains "but one `git rev-parse`
  for a `release` decision". `records/run.md`: a child run (D5).
- `topics/run-lock.md`, `records/lock.md`, `commands/lock-release.md`: the scope names the hotfix
  branch; a call naming a child of the lock's run belongs to it; a release or takeover ends the run's
  children; the open offer cites blueprint 11.2.
- `topics/state-commits.md`, "Push": rewritten to D7.

**Not touched.** Any other file of `S/`, `P/schemas/`, `H/liveness.py`, `U/{_repo,story_ready}.py`:
what the fenced ones need is in 1.3 and 6.

Test support: `U/state_fixtures.py` over `U/_repo.make_project(tmp_path, remote=True)`;
`tests/hooks/runner_helpers.py` for row 5, read only. Artifact files the tests
write follow `RS`, "Test files": the stack runs them under `catalogue`'s registry.

## 3. Interfaces this unit provides

Errors are the store's: `StoreRefused(code)`, `StoreBusy`, `StoreCorrupt` (it names the path).

**3.1 The lock predicates** (`S/decisions.py`).

- `spec_locked(project) -> bool`: the stored status of `latest_decision(project, "spec")` is
  `approved` and `amendment_live(project)` is false.
- `guidance_locked(project) -> bool`: `spec_locked(project)` and `cycles_open(project)` is not empty.
- `artifact_locked(project, path) -> bool`, `path` absolute or project-relative: kind `adr` with its
  stem in `accepted_records`; `verification-property` with its stem in `proven_properties`; `story`
  with `story_done`.
- `amendment_live(project) -> bool`: a run record has `amendment` true, no `ended`, and a lock
  entry (`lock_holder`) that is not stale (D8).
  `accepted_records(project) -> frozenset[str]`: the `accepted` of each `spec` decision stored as
  `approved`, in any cycle. `proven_properties(project) -> frozenset[str]`: the list `PROVEN_KEY`
  (`"proven"`) of each cycle's `verify` closure and of `_standing`'s `import` closure.
  `story_done(project, story) -> bool`: a `story` closure in any cycle holds `delivery.merged_sha`.

Paths: measured, `True` or `False`; nothing there (no `.factory`, decision or closure; a path outside
the project or of another kind; an unsafe stem), `False`; a record it must read does not parse or
validate, `StoreCorrupt`, and nothing else leaves them. They write nothing, start no process and read
no specification file. `spec_locked`, `accepted_records` and `story_done` are promised to `catalogue`
as written: the one home of those facts (`RS`).

**3.2 The `release` digest.**

- `digests.release_digest(project, ref) -> str`: the 40 or 64 hex digits of the commit `ref` names.
  `bad_ref` unless `ref` matches `^refs/[A-Za-z0-9][A-Za-z0-9._/-]*$` with no `..`;
  `digest_missing_ref` when it does not resolve, git fails or 2 s pass.
- `decision_open(..., accepted=(), ref="")`: `accepted` is stored when not empty. Kind `release` needs
  `ref` and a `digest` of 40 or 64 hex digits, else `bad_digest` and nothing written.
- A `release` record reads `stale` (`decision_status`; `settle_decision` refuses it) when
  `release_digest(project, record["ref"])` is not its `digest`, or raises, or it has no `ref`. The
  stored `status` stays `approved` when the ref moves on. All of 3.2 is promised to `cycles` (`RS`).

**3.3 Runs and the lock.** `run_begin(project, *, scope, workflow, subject, session, cycle, now=None,
**run_fields) -> dict`:

| Path | Result |
|---|---|
| As built: free, stale, re-entered, taken over; held by another live run | `{ok: True, run, entered, ended}`; `{ok: False, holder, stale_at}` |
| `parent` given: the scope's entry names it, is not stale and has this `session`, and the parent is live | `{ok: True, run, entered: "child", ended: ""}`; `run.parent` set; `lock.json` untouched |
| `parent` given, otherwise | `StoreRefused("parent_not_holder")`; nothing written |
| No file lock in time; `lock.json` corrupt; no workflow or session | `StoreBusy`; `StoreCorrupt`; `bad_identity` |

- `lock_holder(project, run) -> dict | None`: the entry naming `run`, or the parent of a live child.
- `lock_seen`, signature unchanged: a call also belongs to an entry when its `run` is a live run
  whose `parent` is the entry's run.
- `lock_release`, and a takeover in `run_begin`: end the entry's run and each live child of it.
  `lock_release(run=<child>)` matches no entry and gives `[]`.
- `lock_scope(project, repository="", *, branch="") -> str`: with `branch`, `<repository>:<branch>`;
  `bad_scope` unless it matches `^[A-Za-z0-9][A-Za-z0-9._/-]*$` with no `..` and no final `/`.
- `runs.run_children(project, parent, *, live=True) -> list[str]`: sorted ids of the runs whose
  `parent` is `parent`; a run record that does not parse is skipped.

**3.4 The push** (`S/commits.py`). `push(root, *, budget=PUSH_BUDGET) -> dict`, `PUSH_BUDGET = 60.0`
seconds for all its network calls. `_push_result` builds every answer, with every key: `ok`,
`pushed` bool; `state`, `remote`, `branch`, `head` (the mount's commit), `remote_head`, `error`
(empty when `ok`) str; `authors` list of str. It never raises.

| `state` | `ok` | When |
|---|---|---|
| `off`, `no_remote` | true | `state.push` is false; the repository has no remote |
| `synced` | true | The remote's head is the mount's: already (`pushed` false) or after the push |
| `refused` | false | The remote holds commits this clone lacks (`authors`; M1), or shares no commit with it (M4); several remotes, none chosen (M2); the remote did not take the push and nobody moved it (git's line) |
| `missing` | false | The remote has no `B`, though this clone holds a tracking ref for it (M3) |
| `rewritten` | false | The remote's head does not contain the head this clone last saw there |
| `unreachable` | false | A listing, fetch or push did not reach the remote, or the budget is spent |
| `partial`, `failed` | false | The mount is not on `B`; the configuration does not load, a git fault (the sandbox named as `flush` does), a surprise |

- `push_remote(root) -> str`: `branch.B.remote` when set, else the one remote, `""` for none;
  `StoreRefused("remote_ambiguous")` for several. `remote_head(repo, remote, branch, *, timeout) ->
  str | None`: the listed head; `None` when the remote has no such branch; `GitError` otherwise.
- The messages that name a command; its test runs each as written. M1: "the state branch on <remote>
  holds <n> commits this clone lacks, by <authors>; nothing was pushed. If you moved between
  machines, run: git -C .factory merge refs/remotes/<remote>/factory-artifacts — the next checkpoint
  pushes." M2: "the state branch has no remote chosen among <n>; run: git -C .factory config
  branch.factory-artifacts.remote <name>". M3: "<remote> has no state branch, though this clone saw
  one there. To put it back: git -C .factory -c core.hooksPath=/dev/null push <remote>
  refs/heads/factory-artifacts:refs/heads/factory-artifacts". M4: "the state branch on <remote>
  shares no history with this clone's; nothing was pushed. After vsdd init --fresh, run:
  <command>", `<command>` being `shlex.join(mount.rc_push_command(remote))`.

**Changed promises.** `decision_open(kind="release")` refuses without `ref` and a whole commit id,
and a `release` record with no `ref` reads `stale`: the four tests of section 2 meet it at the
base, and `cycles` codes to 3.2. Nothing at the base meets the rest: children ended by a release
or takeover; `Run: -` from `flush` with two live runs and no `run=`.

## 4. Interfaces this unit needs

**At the base.** `cycles.{cycles_open,closure_read}`; `artifacts.kind_of(rel)`, giving `adr`,
`verification-property`, `story`; `policy.load("artifacts")`;
`mount.{mounted,STATE_BRANCH}`; `gitrun.git(cwd, *args, check=True, timeout=60, env=None)` and
`GitError.returncode`; `config.load(path).data["state"]["push"]`; `dispatch.main(argv, stdout=,
stderr=, stdin_tty=, environ=)`; `hooks.caller.write_marker(ctx, key, root)`.

**Seams.** Base code through its real entry: the hook runner (row 5), the dispatcher with `cmd_lock`
and `cmd_decide` (rows 1 to 4), `flush` (`scope::trailer_two_live_runs`). Same wave, by the
promises of `RS`. Provided: 3.2 to `cycles`; `spec_locked`, `accepted_records`, `story_done` to
`catalogue`; they write those cross tests. Needed, of `init-detect`: `mount.rc_push_command(remote:
str) -> list[str]`, the command that sets the remote's old state branch aside; `push` reads it by
`getattr`, and the unit tests stand it in. The cross test `X/test_init_detect__records_locks.py`
(section 7) is written here and first run on a stack over seam 1 and `init-detect`.

**One home.** Read, not retyped: `latest_decision`, `cycles_open`, `artifacts.kind_of`
(`pred::frozen_kinds_tie`), `mount.STATE_BRANCH`, `commits._cause` (the sandbox text). New
shared names: the functions and constants of section 3, each in the module named there; the decision
field `ref`; the closure key `proven`; the value `entered: "child"`. `commits.push_remote` (where to
push) is not `mount.state_remotes` (who holds `B`); `team-core` replaces both. Findings, not
imports: the remote of a branch (`worktrees._remote_head`); "a story is delivered" (five S3 modules
read `delivery.merged_sha`; `story_done` is their home at close-out).

**Facts about tools.** Git 2.50.1 in `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`, from a linked
worktree: the command, then what it printed.

- `git config --get branch.B.remote`, unset: nothing, exit 1; with only that key set,
  `%(upstream:remotename)` is empty. `git branch --set-upstream-to=r/B B`, no tracking ref: `fatal`,
  128, so M2 names `git config`.
- `git ls-remote --exit-code r refs/heads/B`: no branch, nothing, exit 2; with `keep/refs/heads/B`
  there too, both lines, exit 0.
- `git push r --force-with-lease=refs/heads/B: <sha>:refs/heads/B`: no branch, `* [new branch]`, 0,
  tracking ref written; branch there, `(stale info)`, 1. A remote moved back to an ancestor, the
  lease on the head last seen: `(stale info)`, 1; a plain push is taken.
- `git merge-base --is-ancestor`: 0, 1, or 128 for no such commit. `git rev-parse --verify --quiet
  'refs/heads/x^{commit}'`, no ref: 1. An orphan `B` beside the remote's old one: `git merge-base
  <L> <H>` prints nothing, exit 1; `git merge` of H is `fatal: refusing to merge unrelated
  histories`; M4's command deletes the remote's `B` and its tracking ref.
- `git push` from the mount runs the product's `pre-push` hook; not with `-c
  core.hooksPath=/dev/null`. `git fetch r +refs/heads/B:refs/remotes/r/B` moves the tracking ref,
  not the mount's `HEAD`; a sandboxed Bash call cannot make it (platform item 41).

## 5. Design decisions

- D1. `spec_locked` reads the stored status, not `spec_approved`: the set "stays locked until a run
  holds an amendment" (`topics/digests.md`), so an edit behind the hook does not open it. No path
  argument (`topics/state-api.md`).
- D2. `guidance_locked` is `spec_locked` and an open cycle (the blueprint); `topics/state-api.md`
  leaves the approval out.
- D3. Frozen is for good: the three facts read every cycle, closed ones too. "Its delivery closure
  exists" is `delivery.merged_sha`, as S3 reads it; "the properties proven" is `proven`, a list of
  ids at the closure's top level (the spec names no key).
- D4. The `release` digest is the whole commit id; the record carries the ref the checkpoint
  measured (in `pr` mode the remote-tracking ref), so staleness is one `git rev-parse`, 2 s at most.
- D5. A child run has no entry: it is live while its parent's entry stands and ends with it. Its
  refusals raise.
- D6. The caller passes the hotfix branch (`delivery.branch`); an open hotfix cycle stores no
  version to derive it from.
- D7. The push follows D33: no rebase, so no run lock, and `flush.lock` across no network call. It
  pushes the commit id it read, with a lease on the listed head and `core.hooksPath=/dev/null`, and
  judges by commits, never by git's text. Its states are those of `commands/sync.md`.
- D8. An amendment run counts only while its lock entry, or its parent's, is not stale: a killed run
  must not leave the set unlocked (K4), and a takeover already reads a stale entry as nobody
  running.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| Predicates: a decision, run or closure record, or `lock.json`, corrupt | `StoreCorrupt` with the path | `pred::cannot_measure_raises` |
| `artifact_locked`: `..` in the path, a symlinked root; a path outside, a stem with a space or `*` | The plain path's answer; `False` | `pred::path_forms` |
| Release: ref gone, git absent or slow, no `ref` in the record; an unsafe `ref` | `stale`; `bad_ref` | `release::staleness_examples`, `::release_digest` |
| Child: parent unknown, ended, a child, of another session, its entry stale | `parent_not_holder` | `child::child_refusals` |
| `run_children`: a run record does not parse | Skipped: it cannot be ended; the release goes on | `child::corrupt_run_skipped` |
| Push: configuration invalid or `HEAD` unborn; a listing line not `<hex><TAB><ref>` or budget 0; any exception (`except Exception`) | `failed`; `unreachable`; `failed` with its `repr` | `push::push_paths`, `::budget`, `::never_raises` |

`lock_seen` and `flush` keep their built `except Exception` (`False`; `failed`).

**5.2 Kill points and shared state.** Lock entries are read, judged and written under `lock.flock`,
and a child is opened under it, so a release sees every child. Run records are written under
`flush.lock`, taken second (records D1). An entry's states against `run_begin` are 3.3's table:
with `parent=P`, none or stale refuses, and live makes a child when P is its run and the session
is the entry's.

- A release or takeover writes each child's `ended`, the run's `ended`, then the entry. A kill or a
  busy flush between leaves them partly ended; the next release ends the rest
  (`child::kill_between_ends`). A child begin writes the run record only; a kill after it leaves a
  live child that ends with the parent's entry.
- The push is one loop, twice at most, over T (the tracking ref before), H (the listed head) and L
  (the mount's head). H absent: push with the lease "absent" when there is no T, else `missing`.
  H is L: `synced`. Otherwise fetch; T there and not in H: `rewritten`; H in L: push with the lease
  H; no merge base of L and H: `refused`, M4; else `refused`, M1. A push git did not report done:
  list again; L in the new head is `synced`, the head unchanged `refused`, a moved head goes round
  once more. The mount is never written; a kill between the remote's update and the tracking ref
  is `synced` at the next push, which fetches.

**5.3 Destructive actions.** The push moves the remote's `B` only with a lease naming the head just
listed, which is in L and contains T: `push::rewound_remote`, `::solo_refused`. A child run is ended
only when its record's `parent` is the entry's run, read under the lock: `child::others_stay_live`.

**5.4 Text the unit reads but does not control.** Three surfaces, all closed.

1. Git's listing: the push rests on it, and the remote's lease measures again. Grammar: the whole
   line `<40 or 64 hex><TAB>refs/heads/B`; another line is not the branch.
2. The path given to `artifact_locked`: an early block, measured by `vsdd validate`'s lock check
   (`artifacts-rule`). Grammar: the path relative to the resolved root, then `kind_of`; else `False`.
   `False` is "not locked", never "writable": `artifacts-rule` classifies first and refuses what it
   cannot place.
3. A ref name and a branch name: the patterns of 3.2 and 3.3; anything else refuses.

## 6. Findings

- **P3SEAM-24.** 1, the store refreshes by run, story and session: built
  (`child::other_session`). 2, the runner passes the story of a target path: built
  (`Ctx.where`). 3, a Read or Grep in the run's story worktree from a second session with an agent
  id refreshes: it needs `Read` wired and a test under `tests/hooks`, so `walls-read` takes it (T32).
  Outcome `left-for-builder`: "Built here: parts 1, 2; remainder for H3: part 3".
- **AU-P2-11, AU-S2-15.** 1, `topics/run-lock.md` cites blueprint 11.2 item 1 in its offer section and
  its `sources`: here. 2, `retired.toml` stops retiring 11.2; 3, items 2 and 3 are recorded once in
  `decisions.md`: files no package implements. Outcome `left-for-builder`: "Built here: part 1;
  remainder for the spec pass: parts 2, 3".
- Written by this unit, each with replacement text: `topics/spec-lock.md` opens with
  `spec_locked(project, path)` (D1) and lacks D8; `topics/state-api.md` on `guidance_locked` (D2),
  due before wave 2 plans `artifacts-rule`; the schemas lack `proven` and `ref` (C1); for S3, the
  calls of 1.3 and the two findings of 4; for `team-core`, the two remote readings.
- `S4B-delivery-1` (`gate_evidence.py`, fenced): proposed for `verdicts-rest` (2).

## 7. Tests

The environment is the template's, set by `git_env()`; remotes are bare repositories under
`tmp_path`. A refusal test first sees the same call accepted. `release_busy` waits 10 s. Examples
are worked from `topics/{state-api,spec-lock,digests}.md` and T-SOLO.

| Test | Proves | Break |
|---|---|---|
| `pred::spec_locked_examples` | No decision F; approved T; approved, a live run with no amendment T; with one F; its lock entry stale T, seen again F; that run ended T; an older approved, the latest open F; approved, a covered file edited T; revise F | Return `spec_approved(...)[0]`; drop the amendment clause; count every run with no `ended` |
| `::guidance_locked_examples` | Locked, a cycle open T; locked, none open F; a cycle open, no decision F; a cycle open, amendment live F | Drop either operand |
| `::artifact_locked_examples` | ADR in an approved decision's `accepted` T, in an open one's F, in none F, in an approved one of a closed cycle while the latest is open T; property in a `verify` closure T, in `import` T, in none F; story with `merged_sha` in a closed cycle T, without F, no closure F; a contract F; the same under a live amendment | Search open cycles only; take any status |
| `::reads_no_spec_file`, `::cannot_measure_raises`, `::path_forms`, `::frozen_kinds_tie` | The answer with `digests.digest` patched to raise; 5.1; each table row with a `lock` other than `spec` is a key, each key a row | Call `spec_approved`; return False on `StoreCorrupt`; drop the normalising; rename a key |
| `release::release_digest`, `::open_needs_ref_and_commit` | 3.2; nothing written on `bad_digest` | Take any string; drop the check |
| `::staleness_examples` | Ref at the digest `open`, then `approved`; one commit on, ref deleted, or no `ref`: `stale`, the stored status still `approved`; a `spec` settle starts no process | Remove the `release` branch |
| `child::child_begin`, `::child_refusals`, `::begin_shapes` | 3.3: `lock.json` bytes unchanged; no run directory after a refusal; the key sets of every path | Add an entry; skip the holder test; add a key |
| `::child_liveness`, `::other_session`, `::hook_refresh` | A child's run id refreshes its parent's entry and no other; row 5 (`entries=()`: the refresh is the core's) | Remove the child branch of `_belongs` |
| `::ends_children`, `::others_stay_live`, `::lock_holder` | Each selector and a stale takeover end the child; another parent's run stays live; `lock_release(run=child)` is `[]` | Drop the loop; end every run that has a `parent` |
| `::release_busy`, `::kill_between_ends`, `::corrupt_run_skipped` | `StoreBusy` with `kept`, inside `wait`; the next release finishes | End children outside the `try`; use `runs_list` |
| `scope::lock_scope_branch`, `::hotfix_beside`, `::trailer_two_live_runs` | `acme:hotfix/1.2.1`; `bad_scope` for a space, a colon, `..`; row 6; `Run: -` | Ignore `branch`; remove the new branch |
| `push::push_paths` | The key set and types in every state of 3.4 | Leave `authors` off one path |
| `::first_and_later`, `::solo_refused` | Row 8. Row 9, in a folder `my proj é`: remote, mount and `HEAD` unchanged, author `José Ångström`, then M1 as written gives `synced`; also with the clone only behind | Push with `--force` and no ancestor test |
| `::rewound_remote`, `::remote_branch_deleted`, `::remote_choice`, `::listing_is_exact` | `rewritten`, the remote still at the ancestor; `missing`, M3 run; the key wins, M2 run; a decoy branch is not `B` | Drop the test on T; recreate silently; take the first remote; take the first line |
| `::budget`, `::never_raises`, `::no_lock_over_network`, `::skips_product_hooks` | Budget 0 starts no git; an error inside is `failed`; a subprocess takes `flush.lock` during a network call; a failing `pre-push` does not run | Ignore the budget; remove the handler; wrap the push in `locked`; drop `core.hooksPath` |
| `::no_common_history` | An orphan `B` beside the remote's old one: `refused`, M4 with the stood-in command, nothing changed; with shared history, M1 | Drop the merge-base test |
| `cmds::*`, the four of 1.4 | Rows 1 to 4, through `dispatch.main` | Those of the functions reached |
| `X::fresh_then_push`, `::two_remotes` | Not run here. The real `init --fresh` over a remote copy: `refused` with M4, its command run, `synced`. A project the real `init` created with remotes `origin` and `fork`: `refused` with M2 (T-REMOTE; `init` records no remote), its command, `synced` | Print M1 after `--fresh`; take `origin` unasked |

## 8. Order of work, and what the builder returns

Steps, each ending with the unit's own files (`uv run --no-sync
python -m pytest -q tests/unit/test_records_locks_*.py tests/unit/test_state_*.py
tests/hooks/test_liveness.py`): (1) `state_fixtures.py`; (2) the predicates; (3) the `release` digest;
(4) child runs, the scope, the trailer; (5) the push; (6) the cross test; (7) the spec files; (8)
every check of `ORCHESTRATION.md` section 3. Not to touch: "Not touched", and any built line.

The return is the template's seven items: the read-back covers the seven spec files and a search of
`rewrite/spec/` for "rebases"; item 6 is the three findings in parts and those the unit wrote; item
7 the cross test, not run.

Open question. No shipped file or spec names a caller of a child run: child stories share the
parent's run id (`topics/prelude-run-stories.md`). Is D5 wanted in 1.0? Built as D5 until answered.
