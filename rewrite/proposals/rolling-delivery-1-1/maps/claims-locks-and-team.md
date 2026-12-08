# Map: claims, locks and team use — what 1.0 does, what rolling delivery (1.1) must keep, where it would cut

Area: `claims-locks-and-team`. Written for the designer of rolling delivery, the first release after 1.0
(1.1). This file describes 1.0 as it stands and proposes nothing for 1.0: every change named here is a
change of 1.1.

## 0. How to read this file, and what it rests on

- The tree read: the 1.0 repository's working tree at commit `d66579128a91` (2026-12-07), `next/` clean
  against that commit; the last commit that touched `state/claims.py`, `state/locks.py` or
  `state/admission.py` is `a463f70e484f`.
- Paths are relative to the repository root. Two short forms:
  `P/` = `next/plugins/vsdd-factory/py/vsdd/`, `SPEC/` = `rewrite/spec/`.
- A claim about the code names the file and the function, with the line where it helps. Where I infer
  rather than read, the sentence says "inferred".
- Nothing was run: no test, no command of the product. Every statement is from reading.
- The owner's words read whole before the code: the row of the request (rolling, not wave by wave; batches
  of at most sixteen agents; atomic claim at the start of a story; the integration check after each batch
  of landings) and the relayed answer (way (a): a full fast follow, documented and specified in full, 1.1
  the moment 1.0 ships).

Read whole (every line): `P/state/claims.py`, `claims_sync.py`, `locks.py`, `runs.py`, `admission.py`,
`store.py`, `commits.py`, `sync_push.py`, `clone.py`, `minting.py`, `handoff.py`, `hub.py` (state),
`checkpoint.py`, `preconditions.py`, `P/state/surveys/__init__.py`, `wave.py`, `story.py`, `units.py`,
`row_team_claims.py`, `row_team_sync.py`, `row_team_blocks.py`, `P/state/cmd_lock.py`,
`P/hooks/liveness.py`, `P/gates/fixstories.py`, `P/gates/hubgate.py`, `P/delivery/team.py`,
`P/state/callers.py`; and the pages `SPEC/topics/run-lock.md`, `team-claims.md`, `state-commits.md`,
`story-admission.md`, `SPEC/tables/work-claim-checks.toml`, `work-claim-scopes.toml`,
`team-delivery-more-checks.toml`, `SPEC/records/work-claim.md`, `lock.md`, `run.md`.
Read in the parts named in section 4: `P/state/sync.py`, `mount.py`, `cycles.py`, `worktrees.py`,
`route.py`, `P/state/surveys/steps.py`, `row_hub.py`, `row_leftovers.py`, `P/gates/jobs.py`, `env.py`,
`gatelib.py`, `P/delivery/local.py`, `deliver.py`, `pr.py`, `checks.py`, `P/hub.py`, `P/state/cmd_claim.py`,
`next/plugins/vsdd-factory/workflows/wave.js` (the stamped `runStories` and the script's calls of the
survey, the gate and the checkpoint), `SPEC/topics/team-git-facts.md` (facts 1 to 9).

---

## 1. What 1.0 does

### 1.1 The file locks of one clone (the whole list)

All are `flock` locks on files under `.factory/local/`, taken through `P/state/store.py::locked(project,
name, wait)` (re-entrant inside one thread of one process through the table `_held_locks`; `StoreBusy`
when not had within `wait`), except the job locks of `P/gates/jobs.py`, which use `take_lock` and
`_acquire` (also `flock`). Nothing in `.factory/local/` is tracked or leaves the clone.

| Lock file | Taken by | Around what | Wait |
|---|---|---|---|
| `lock.flock` | `locks.run_begin`, `lock_join`, `_lock_seen`, `lock_release` | the read, the check and the write of the run lock table `lock.json` | 3.0 s default (`LOCK_WAIT_DEFAULT`); 1.0 s in the hook's refresh; the caller's `wait` in a release (0.5 s at session end) |
| `flush.lock` | `commits.flush`; every tracked read-modify-write: `cycles.closure_update`, `cycle_write`, `cycle_open`; `runs.run_admit`, `run_set`, `run_end`; `clone.clone_new`, `clone_update`; `claims._unlink_claim`; `claims_sync.release_run`, `write_flush_row`; `handoff.release` (the unlink); `sync._local` (step 4 of a sync); registers, requests, spikes, decisions, notes, catalogue, evidence, evaluations; `fixstories._write_story` | one writer of tracked state and of state commits at a time | 3.0 s default; 5.0 s for a flush (`FLUSH_WAIT`) and the clone record |
| `sync.lock` | `sync.hold`: the whole of `sync._sync_under_lock`, `claims.take`, `claims._opening`, `minting.mint`, `handoff.release` | one sync, take, mint or release of a clone at a time; held across network calls | the sync's remaining budget (60 s default); 30 s in a take; 60 s in a mint and a release |
| `deliver.lock` (`P/delivery/local.py::LOCK`) | `delivery/deliver.py::_under_lock`, `delivery/pr.py` (line 570), `gates/gatelib.py::integration_under_lock` (the wave gate, the sweep, `env start --head`) | the merge, the move of the target branch, the merge-in; and every forcing of `.worktrees/_integration` to a head | delivery: what the job has left, at most 900 s (`local.lock_wait`); wave gate 120 s (`gate_wave.LOCK_WAIT`); integration gate 30 s (`gate_integration.LOCK_WAIT`) |
| `gate-<story>.lock` | `gates/gatelib.py` lines 368 and 580 | one red or green measure of one story at a time | what the job has left |
| `baseline.lock` | `gates/baseline.py` lines 367, 688 | the baseline's take | what the job has left |
| `gate-release.lock`, `flags-checks.lock`, `spikes.lock`, `fingerprint.lock` | their own modules | not read further; outside this area | — |
| `jobs/<key>.lock`, `<key>.cmd.lock`, `<key>.settle.lock`, `jobs/slots/<n>.lock`, `jobs/ports.lock` | `P/gates/jobs.py::attach`, `_take_cmd_lock`, `_take_slot`; `P/gates/env.py::start` | liveness of one job or product; the semaphore of `limits.parallel_gates` (default 4); the choice of a product port | see 1.16 |

Lock order as the code holds it: `sync.lock` then `flush.lock` (`minting.mint` refuses a caller that
already holds `flush.lock`, `store.holds`); `lock.flock` then `flush.lock` (`lock_release` ends runs under
`flush.lock` inside `lock.flock`); `deliver.lock` then `flush.lock` (a delivery writes closures inside
it). Nothing in `locks.py` takes `sync.lock` while it holds `lock.flock`: `run_begin` returns before the
claim row runs. Of the locks above, the ones I saw held across a network call are `sync.lock` and, in
`pr` mode, `deliver.lock` (the host is read under it, `pr.py` line 575); `flush.lock` is not
(`SPEC/topics/state-commits.md`: the sync "holds `flush.lock` for its local steps only and never across
the network").

### 1.2 The run lock (`P/state/locks.py`; `SPEC/topics/run-lock.md`; `SPEC/records/lock.md`)

- The record is `.factory/local/lock.json`: `{"locks": [{scope, run, workflow, subject, session, taken,
  seen}]}`. One entry per scope: every function finds "the" holder by `entry["scope"] == scope`.
- The scope is `<repository | project.name | root folder name>:<branch>` (`lock_scope`): the integration
  branch (`branches.integration`, default `develop`) for the usual run, the hotfix branch for a run of a
  hotfix cycle (`surveys/steps.py::_lock_scope`, `_pick_scopes`, `_cycle_hotfix_branch`). The page says
  why: "Every run that can merge into the integration branch takes the same scope, so a standalone `story`
  run and its wave exclude each other".
- `run_begin(project, scope, workflow, subject, session, cycle, **run_fields)` is the survey's one call
  (`surveys/steps.py::survey_begin`, for a frame with `lock=True`). Under `lock.flock`:
  - no entry on the scope: a new run record (`runs.run_open`) and a new entry; `entered: "new"`;
  - a stale entry (`lock_is_stale`: `seen`, else `taken`, older than `state.lock_stale_minutes`, default
    20): the held run and its live children are ended (`_take_over`), a new run is opened, the entry
    rewritten; `entered: "took_over"`;
  - an entry of the same session, workflow and subject: the same run comes back when it is live and has
    no step record (`"reentered"`); otherwise that run is ended and a new one takes the entry
    (`"took_over"`);
  - any other entry: `{ok: False, holder, stale_at}`, nothing written. The survey turns it into the stop
    "the lock is held by a live run: …" (`survey_begin`).
- Frames with `lock=True`: `story`, `wave`, `feature`, `verify`, `maintain`, `multi`, `plan`, `spec`,
  `ingest`, `release`. Frames with `lock=False`: `spike`, `discover` (`P/state/surveys/*.py`, each
  `FRAME`). A report-only `maintain` takes no lock (the page; `surveys/row_maintain.py` reads
  `lock_holder`; I did not read how the frame skips the take).
- `lock_join(project, run, scopes)` takes further scopes for a run that already holds one: every scope
  is judged before any is written — free or ended (taken), this run's (kept), stale (taken over), a live
  holder of another run (refused, nothing written). It raises `not_holder` when `run` holds no entry at
  all. Its one caller is `surveys/row_hub.py::hub_join` (a hub-level run).
- Child runs exist in the store and nothing shipped calls them (`SPEC/records/run.md`, "Child runs":
  "Nothing shipped calls one in 1.0 (child stories share the parent's run id); the store builds it for
  the workflows that will"). `run_begin(..., parent=<run>)` goes to `_begin_child`: a run record with
  `parent`, no lock entry; refused `parent_not_holder` unless the scope's entry names that parent, is
  live, is not stale and carries this session. `lock_holder(project, run)` walks from a live child to
  its parent's entry. A release or a takeover ends the live children first.
- Liveness (`lock_seen`, called by `P/hooks/liveness.py::refresh` on every guarded `PreToolUse`): a call
  refreshes `seen` of each entry it belongs to — its `--run` is the entry's run or a live child of it,
  its story (the worktree the call works in) is in the entry's run's `stories`, or its session is the
  entry's session. A call of the main session (empty `agent_id`) never refreshes. At most one write a
  minute per entry (`SEEN_WRITE_INTERVAL`). It never raises and never blocks.
- Release: `lock_release(project, run= | session= | stale= | force=)` removes each matching entry and
  ends its run, its live children first (`runs.run_end` under `flush.lock`, inside `lock.flock`); an
  entry whose run cannot be ended in time stays and the call raises `StoreBusy` carrying `released` and
  `kept`. Callers: the checkpoint (`surveys/steps.py::checkpoint_release`, "The lock is released
  whatever happened"), a stopped survey (`release_quietly`), the hook at `SessionEnd`
  (`liveness.release`, by session, wait 0.5 s; reason `clear` stored as `ended_by`), `vsdd lock release`
  (`cmd_lock.py`: this session's and stale entries; `--force` is person only), `vsdd status --fix`
  (stale entries).
- Who reads "this run holds a lock entry" as a permission, by the run id read straight from
  `lock_entries` (not through `lock_holder`, so a child run would not pass): `admission.admit` (line 113,
  `not_holder`), `surveys/row_team_claims.py::_lock_named`, `surveys/row_flags_fill.py::step`,
  `flags/lifecycle.py::_run_is_locked`, `checkpoint._release_path`. Through `lock_holder`:
  `surveys/row_maintain.py` (line 544), `decisions.py` (line 1266).
- Who reads "is any other run live": `sync._no_live_run_but` (whether a sync is full),
  `commits._live_lock_run` (the `Run:` trailer; more than one live run gives `-`),
  `surveys/row_leftovers.py::_contested` (the set-aside of unrecorded files stands down while another
  live run holds the lock), `route._live_lock_answer` (the route answers a person's "wait" line while
  any live entry stands, naming the first live entry), `status_report.py` (line 683, the `running` row),
  `handcommits.py` (lines 418, 629), `cmd_cycle.py` (line 177), `status_survey_build.py` (line 88).

### 1.3 The run record (`P/state/runs.py`; `SPEC/records/run.md`)

- `.factory/local/runs/<run-id>/run.json`, not tracked, cap 2,000 bytes (`RUN_CAP`). Fields: workflow,
  subject, repository, cycle, session, start, agents, parent, `stories`, request, amendment, `ended`
  (empty while live), and after a team survey `rounds_given`.
- `run_open` creates the run's directory with `mkdir(exist_ok=False)` in a loop — an exclusive create,
  so two runs never share an id. With a clone record the id carries the clone id's first eight
  characters.
- `run_require(project, run, story=None)` is "the one membership check": `run_unknown`, `run_ended`,
  `story_not_in_run`. It also binds the run for the claim guard (`_bind_claims` → `claims.bind`). Grep
  finds 24 lines in 20 modules of `P/` that call it — the gates (`gate_plan`, `gate_wave`,
  `gate_integration`, `gate_sweep`, `gate_release`, `gate_contracts`, `gate_ingest`), `hubgate.sites`,
  the release, the schedule command, `feature_route`, `delivery/newfix.py`, `flags/lifecycle.py`,
  `spikes.py`, `surveys/multi.py` — and the delivery goes through it too (`delivery/checks.py` row 2;
  `admission.require_story`).
- `run_admit(project, run, story)` appends the story to `stories` under `flush.lock`; admitting twice
  changes nothing. `run_set` and `run_end` are read-modify-writes under `flush.lock`.
- In a wave, the child story workflows share the parent's run: `workflows/wave.js`, the stamped
  `runStories` (generated from `next/workflow-lib/prelude.js`) starts each child with
  `workflow('vsdd-factory:story', {story, position, run_id: RUN.id, …})`, and `workflows/story.js` as a
  child "runs no survey and no checkpoint" and sets `RUN.id = a.run_id`. Every child's gate and
  delivery command therefore carries the wave run's id, and `run_require(run, story=…)` holds because
  the wave survey admitted the story into that run.

### 1.4 Admission (`P/state/admission.py`; `SPEC/topics/story-admission.md`)

`admit(root, cycle, story, run, admitted_by)`, in order:

1. `_check_story_file`: the story file exists, its id matches, `status: draft`, a known kind, a valid
   criticality.
2. `run_require(root, run)`: the run is live.
3. The run holds a lock entry (`lock_entries`, line 113); else `AdmissionError("not_holder")`.
4. `claims.admit_claim(root, cycle, story, run)`: with team use on and the story's claim not here, a
   `claims.take` of `story.<id>` (1.10); `claim_held` when another clone holds it, `claim_not_taken`
   for every other not-ok answer. With team use off it returns at once.
5. The story's site (`hub.unit_site`): the member's at a hub.
6. A delivered story (`delivery.merged_sha`) only joins the run (`run_admit`) and nothing is created.
7. Otherwise, when the closure is absent, has no base, no target branch, or its branch is missing: the
   target head is read at that moment (`worktrees.target_of`); when the closure is absent or has no
   `admitted_by`, one `closure_update` writes `position: "ready"`, `admitted_by`, `delivery.run`,
   `delivery.at`; `record_base` writes `delivery.branch` and `delivery.base` (the one writer of both).
8. `worktrees.create_story(root, story, branch, base, repo)`: `git branch <name> <base>` when the ref is
   absent, then `git worktree add`; each skipped when already there; refusals `occupied`,
   `branch_mismatch`, `not_descendant`.
9. `run_admit(root, run, story)`; the story unit is built and returned.

What is and is not atomic in it:

- Each record write is atomic by itself (temporary file and `os.replace` in `store.write_via_tmp`) and
  each read-modify-write is serialised by `flush.lock` (`closure_update`, `run_admit`).
- The decision "is this a first admission" (`closure is None or not closure.get("admitted_by")`, line
  143) is read outside `flush.lock`, before the `closure_update` that acts on it.
- `admit` holds no test that the story is not already admitted to another live run. Its own text says
  so: "Run again it changes nothing, except that it adds the story to a new run". `create_story` is
  idempotent by design ("Whatever a killed call left, the next one completes"), so a second caller is
  given the same branch and the same worktree.
- `admit` does not compare the story's site or cycle with the run's scope or cycle; the callers hand it
  only their own run's stories (inferred from the callers below).

Callers of `admit`: `surveys/story.py::survey_begin` (the standalone story, `admitted_by="plan"`),
`surveys/units.py::admit_units` (the parent frames: wave, and the others that run child stories),
`surveys/feature.py` (line 745), `gates/fixstories.py::_one` (a fix story, `admitted_by=run`),
`flags/lifecycle.py` (line 726, a flag's cleanup story).

`admissible(root, cycle, story)` is the "story is admitted" predicate: in the open wave (the first wave,
in id order, of the plan closure's `waves` that is not closed) or carrying `admitted_by`.
`require_story(root, run, story)` is the check every gate and the delivery repeat: the story is in the
live run, and its worktree is on its branch and descends from the recorded base
(`worktrees.verify_story`).

### 1.5 From the wave survey to the batch

- The survey's steps are `usage, marker, request, preconditions, waits, flush, begin, settle, done,
  answer` (`surveys/__init__.py::SURVEY_STEPS`); rows of other modules run after a named step. With
  team use on: the opening sync after `marker` (`row_team_sync`), the claim row after `begin`
  (`row_team_claims.survey_claim`), the branch bring-in after `begin` (`row_team_delivery`), the blocks
  and the limit after `answer` (`row_team_blocks`, `row_team_claims.survey_answer`).
- `surveys/wave.py::units` calls `admit_units(root, cycle, cycle_units(root, cycle, "wave", subject,
  repo), run, …)`. `cycle_units` for a wave lists the plan's stories of that wave that are neither
  delivered nor descoped, then every open closure admitted by something other than the plan (a fix
  story). `admit_units`, per story: the claim's state first — with team use on, `elsewhere` leaves the
  story out and `free` lists the unit without admitting it; with team use off the state is `none` and
  the story goes on; then the descope of a rejected story; the adoption call; then `admit` with the
  stored `admitted_by` (`plan` by default); the hand-commit note; the re-measure (`remeasure.settle`),
  which may answer pending.
- The script starts the batch: `runStories(units)` takes `units.slice(0, min(fit,
  limits.stories_per_run))` with `fit = floor((limits.agents − agents used − CLOSE_RESERVE) /
  limits.story_agents)` and starts them in parallel. The defaults the tool hands the script
  (`config.py::prelude_limits`; `CLOSE_RESERVE = 30`): `agents` 900 (`limits.agents_per_run`),
  `story_agents` 40 (`limits.agents_per_story`), `stories_per_run` 24 (`limits.stories_per_wave_run`).
- The same arithmetic is written a second time in the tool, for the claim: `row_team_claims.batch` (the
  smaller of `stories_per_run` and `(agents − attempts − CLOSE_RESERVE) // story_agents`) and
  `the_batch` (the first N built units, in `cycle_units`' order, that are not held elsewhere and
  `starts`). `survey_answer` then sets `limits.stories_per_run` to the length of the batch's prefix
  this clone holds, "so the script starts nothing unclaimed". The scopes table says a test holds the
  two together (`SPEC/tables/work-claim-scopes.toml`, the `story.<id>` row's `when`).

### 1.6 Flush (`P/state/commits.py::flush`, `_flush_locked`; `SPEC/topics/state-commits.md`)

- "The one writer of state commits". Under `flush.lock` (a second flush waits 5 s, then answers `busy`
  and "leaves the work to the holder"): the mount is checked; the changed, deleted and already-staged
  state paths are listed; every changed file is validated (artifacts by `check_paths`, records by
  schema and cap through `record_kinds`, `factory.toml` by the loader; a tracked file under `cycles/`
  or `notes.json` that no validator claims is refused); the valid ones are staged and committed with
  `git commit --only`, hooks path emptied, signing off. It never raises; states `committed`, `clean`,
  `partial`, `busy`, `failed`.
- A whole flush (`paths=None`) commits every valid changed tracked state file of the clone, whoever
  wrote it, except the leftovers row's candidates (unrecorded attempt files of create-only classes,
  `surveys/row_leftovers.py`). A partial flush (`paths=(…)`) commits the named paths or subtrees only;
  `paths=()` commits nothing.
- Whole flushes are called by: the survey's opening flush (`surveys/steps.py::survey_flush`, no run
  given), the checkpoint (`checkpoint_flush`, with the run), the brief's checkpoint, `cycle close`,
  `status --fix`, the compaction rule, `story deliver` (`delivery/deliver.py` line 823), a settlement
  with team use off (`cmd_decide.py` line 106, `rules/decisions.py` line 86; the page's table of
  callers does not list this one), and a full sync's step 2.
- The message is `factory: <reason>` with the trailers `Run:` (the run given, else the one live lock's
  run, else `-`: `_live_lock_run`) and `Code-Head:`; with team use on also `Clone:` and `Plugin:`, and
  `Code-Head:` is the remote-tracking head of the integration branch.
- With team use on the flush first asks `sync.stamp` (git has an identity, the clone has a record) and
  refuses every tracked path under `.factory/local/` (T-LOCAL).

### 1.7 The state push with team use off (`commits.push`, `_push`)

One loop, twice at most, no file lock, never a rebase: the remote's head is listed; equal to the mount's
head is `synced`; otherwise the branch is fetched and judged by commits (`rewritten`, `refused` with the
authors, `missing`); the push carries `--force-with-lease=refs/heads/factory-artifacts:<the listed
head>` and an emptied hooks path (`_run_push`). With team use on, `push` is the sync (reason
`checkpoint`). A second machine that pushed state is refused (T-SOLO), nothing combined.

### 1.8 The state branch and its mount (`P/state/mount.py`)

State lives on the branch `factory-artifacts` (`STATE_BRANCH`), mounted as a git worktree at
`<root>/.factory` (`mount_state`, `mounted`, `detect`). One clone has one mount, one index and one
`flush.lock`: every run of a clone writes the same tree. The mount moves only by a flush's commit or by
a sync's fast-forward (`git merge --ff-only` in `sync._local`), which is refused (`blocked`) over an
uncommitted file it would overwrite.

### 1.9 Team use: the clone record, the sync, the leased push

- Team use is on when `factory.toml` has `team.enabled = true` (`sync.team_on`; `claims.team_on` reads
  the file). It is refused at a hub: `claims._hub_refusal` (every `take`), `claims_sync.switch_refusal`
  (turning it on), both with M-SWITCH. Turning it on is also refused while `state.push` is false,
  `delivery.mode` is not `pr`, `delivery.ci` is not `required`, or the delivery host does not serve the
  integration branch's remote (`switch_refusal`).
- The clone record `.factory/local/clone.json` (`P/state/clone.py`): `id` (16 hex), `label`, `created`,
  `how` (`switched`, `joined`, `remade`), `sync.{state, at, remote_head, ahead, unpublished, unknown,
  error}`, `aside`, `settled`; cap 8,000 bytes; written under `flush.lock`; made once (`clone_new`).
- `sync.sync(root, reason, paths, run, budget)` (`_sync`, `_sync_under_lock`), under `sync.lock` for
  its whole length, never raising: (1) the preflight, whose one network call lists the remote's state
  head; (2) a flush — whole when the reason is one of `survey`, `checkpoint`, `fix`, `sync` and no
  other run is live (`_no_live_run_but`), else only the caller's `paths`; (3) the fast path `synced`
  when the listed head, the record's `remote_head` and the mount's head are one commit and nothing is
  owed, else a fetch and the history check (`rewritten`); (4) the local step under `flush.lock`
  (`_local`): what arrived is judged, the combine is decided (`sync_combine.decide`), the claims rows
  run (`claims_sync.local`), files are set aside, one commit is built without touching the mount, the
  mount fast-forwards; (5) the push through `sync_push.push_commit`, leased to the head the local step
  measured, five rounds at most on lost races (`MAX_ROUNDS`); (6) the outcome, written to the clone
  record (`_finished`).
- Reasons (`REASONS`): `survey, checkpoint, fix, sync, join, settle, claim, mint, open, deliver,
  decide`. The first four may be full; the others are always partial.
- Every survey on a team starts with a sync (T-FRESH): `sync.opening` → `sync(root, "survey")`; a
  result other than `synced` stops the survey ("no run starts: the opening sync ended …").
- `sync_push.push_commit(root, commit, built_on, remote, timeout)`: list the remote, push with
  `--force-with-lease=refs/heads/<state branch>:<built_on>`, list and fetch again, and judge by commits:
  `accepted` (the commit is contained in the remote's head), `lost_race` (the head moved and still
  holds `built_on`), `refused` (the head did not move), `rewritten`, `missing`, `unknown` (the listing
  or the fetch failed as well). In the module's words, "the reason git printed is never the answer".

### 1.10 The work claim (`P/state/claims.py`; `SPEC/topics/team-claims.md`; `SPEC/records/work-claim.md`)

- A claim is one tracked file, `cycles/<cycle>/claims/<scope>.json`, cap 1,000 bytes: `{schema, scope,
  cycle, workflow, subject, holder: {name, email, clone, label}, run, at, plugin}` and `taken_from`
  after a takeover. "A claim the remote has not accepted is held by nobody."
- Five scopes (`_TEMPLATES`, the typed view of `SPEC/tables/work-claim-scopes.toml`, held to it by a
  test):
  - `story.<id>` — held `unit` (until delivered, descoped, released or taken over); workflows `story,
    wave, feature, verify, maintain, multi`; covers the story's closure, its red copy, its demo folder,
    its holdout evaluations, the creation of its decisions, and the branch `story/<id>`.
  - `cycle` — held `run` (from a run's survey to its checkpoint); workflows `spec, plan, feature, wave,
    verify, release, multi, ingest, maintain`; covers `cycles/<cycle>/cycle.json`, every unit record of
    the cycle that is not a story's, a spike's or a discover's, the cycle's evaluations, the creation of
    the cycle's decisions.
  - `spec` — held `run`; `open` and `open.hotfix` — held `act` (the moment a cycle is opened).
- Reading never raises: `read` answers the record, `None`, or an `unreadable` answer, which every
  caller treats as held by somebody else. `state_of(root, cycle, story)` answers `none` (team use off),
  `here`, `elsewhere`, `free`.
- `take(root, wants, run, workflow, subject, optional, expect, taken_from)` — "the one way a claim is
  taken or changed" (T-PUBLISH). Under `sync.lock`, at most five rounds, each: (1) a sync with reason
  `claim` (partial, flushing nothing of its own); (2) `_judge` reads the claims in the mount — a wanted
  scope another clone holds ends the take `elsewhere`; a scope this clone holds under another run is
  "entered again" and becomes pending; a free one is pending; an optional scope another clone holds
  joins `lost`; (3) one commit is built on the synced head with a temporary index, "the claim files and
  nothing else" (`_claim_commit`), each record measured against the cap first; (4) `push_commit`, leased
  to that head — `lost_race` goes round again, `unknown` is recorded in the clone record and answers
  `unpushed`, anything but `accepted` ends the take; (5) a second sync takes the pushed commit into the
  mount, and `_held_answer` reads that every wanted scope names this clone.
- The budget: `TAKE_BUDGET = 30.0` seconds, one deadline for the whole process, started by the first
  take and never renewed (`_budget`); a spent budget answers `busy` with `SPENT_BUDGET_REMEDY`.
- `admit_claim(root, cycle, story, run)` is the admission's claim: nothing when the state is `none` or
  `here`; otherwise a take of the one story scope.
- The write-path guard: `store.write_via_tmp` calls `claims.guard(path)` before every write under
  `.factory/` (not under `local/`). Case 1: a claim on the covering scope names another clone, or cannot
  be read — `StoreRefused("claim_not_held")`. Case 2 (`_guard_free`): no claim stands, the run bound in
  this process (`claims.bind`, through `run_require`) is of a workflow that takes the scope, the run
  started after the clone record was made, and for a story scope the story is in the run's `stories` or
  is its subject — refused too, "so a code path that skipped the survey cannot write another clone's
  unit". A standing decision record is passed over (any clone may settle). Team use off: no check.
- `takeover` (`vsdd claim take`, `P/state/cmd_claim.py`): person only, in a terminal; shows the claim,
  rewrites it with this clone as holder, an empty `run` and the old holder in `taken_from`; the claim's
  bytes as shown are the `expect` of the push, so a claim that changed ends `changed`.
- `_claimed_opening` / `_opening` wrap `cycles.cycle_open`: the `open` claim is taken, the cycle record
  written, the claim unlinked, all published in the opening's own push.

### 1.11 The claim's half of the sync (`P/state/claims_sync.py`)

- `begun(root, cycle, story)`: the story's branch here holds a commit beyond its recorded base, or its
  closure records a pushed head other than the base.
- `releasable(claim, ending=, full=, root=)` is T-RELEASE's table. At the checkpoint of run R: R's
  `cycle` and `spec` claims go whatever the outcome; a story claim of R goes when the story is
  delivered or descoped or not begun; a begun story's claim stays. In a full sync: a run-held claim
  whose run is not live goes; a story claim goes when the story is delivered or descoped, or when its
  run is not live and the story is not begun; an `open` claim goes when the opening is done. A claim
  whose `run` is empty stays. Another clone's claim is never removed.
- `release_run(root, run)` unlinks the releasable claims of a run under `flush.lock`; the checkpoint's
  flush commits the unlinks (`row_team_claims.checkpoint_release`, placed after `notify`, before
  `flush` and `push`).
- The sync's rows: `early` (work is left when a full sync has a claim to release or a switch's claims
  are owed), `switch_refusal`, `carried` (a claim file is the claim unit's to reconcile), `local`
  (T-HOLD: a claim this clone held and lost is reported and remembered in `local/claims.json`; every
  path this clone changed under a scope another clone holds is set aside; in a full sync the
  releasable claims leave the tree; a switch's or a join's in-flight stories are claimed).
- `local/claims.json` (cap 4,000 bytes): `in_flight` and the last ten `lost`.

### 1.12 The survey's claim rows (`P/state/surveys/row_team_claims.py`)

- `survey_claim` (after `begin`): with team use on and a lock entry naming the run, one `take` of the
  run's own scopes. `_wants`: a `story` run wants `story.<subject>`; every workflow of the `cycle`
  row wants `cycle`; a run that may write the specification wants `spec`; a batching workflow
  (`claims.BATCH_WORKFLOWS`: wave, feature, verify, maintain, multi) adds, as optional, the free
  stories of `the_batch`. A take that is not ok stops the survey and the lock is released.
- So a `wave` run on a team must hold the cycle claim: "One clone at a time drives the wave, because
  the `wave` run holds the cycle claim" (`SPEC/topics/team-claims.md`). A standalone `story` run takes
  its story's claim alone, which is how different people work stories of one wave at once in 1.0.
- `survey_answer`: `elsewhere` in the answer, and `limits.stories_per_run` cut to the here-prefix.
- `checkpoint_release`: T-RELEASE for the run's claims.

### 1.13 Hand-off, release, delivery on a team

- `handoff.hand_off(root, cycle, story, strict)` (T-HANDOFF): the latest passing red record is written
  to its tracked copy `cycles/<cycle>/red/<story>.json`, the story branch is pushed under its own name
  with a plain push, the head the remote took is recorded as `delivery.pushed`. The checkpoint runs it
  for each undelivered story of the run this clone holds (`row_team_records.checkpoint_handoff`, after
  `closure`). "Nothing else is pushed: a push inside a run would publish half-written work, and the
  checkpoint is already the boundary every workflow ends on."
- `handoff.release(root, scope, cycle)` (`vsdd claim release`): under `sync.lock`, a sync; refused when
  another clone holds the claim or its run is live here; the hand-off (strict: no uncommitted files);
  the claim's unlink under `flush.lock`; a partial sync of the claim and the paths it covered. A failed
  second sync leaves the release `pending`.
- `delivery/team.py::refusal` (T-DELIVERY): with team use on a delivery starts with a sync (reason
  `deliver`), refuses `local` mode and `ci = none`, and refuses a story whose claim is not here.
  `team.lost` tells the checkpoint that a story is no longer this clone's; `checkpoint.apply_assessment`
  then assesses nothing for it.
- `vsdd gate wave` on a team puts a story another clone holds in `pending` with its holder and does
  not measure while one is pending (T-WAVE, `SPEC/tables/team-delivery-more-checks.toml`; the gate's
  code is outside this area and was not read).

### 1.14 Ids minted on a team (`P/state/minting.py`)

`mint(root, kind, group, values, render, run)` (T-MINT): under `sync.lock`, five rounds at most: a sync
(reason `mint`), the next free number in the fetched tree, the file rendered and checked, one commit on
the remote's head that adds that file alone (`_file_commit`), a leased push, a second sync that takes
it in. A lost answer is recorded in the clone record with the request's digest and recovered by a later
command with the same request. The first caller is the fix story (`gates/fixstories.py::_minted`); with
team use off the fix story's id is minted under `flush.lock` (`_write_story`, `artifacts.next_id`).

### 1.15 The hub (`P/hub.py`, `P/state/hub.py`, `P/gates/hubgate.py`, `P/state/surveys/row_hub.py`)

- A hub is `project.layout == "hub"` or any `[[repo]]` entry. A `Site` is one member's directory,
  configuration view and integration branch, or the hub level (`state/hub.py::site`, `unit_site`). A
  story names its member in its `repo` frontmatter (`_story_repo`).
- Lock scopes (`state/hub.py::scopes`, decision D5): a member's run takes that member's scope alone
  (`<member>:<its integration branch>`); a hub-level run takes the hub's own scope and every member's
  (`run_begin` for the first, `lock_join` for the rest, all or nothing, the run released when one is
  refused: `row_hub.hub_join`). Two members' wave runs can therefore be live side by side in one clone
  in 1.0; a hub-level run excludes them all.
- A wave at a hub is run in parts, one per member, subject `W-NN.<repo>` (`hub.unit_subject`,
  `split_subject`); the wave is closed when every member with a story in it has its part closed
  (`state/hub.py::wave_closed`, `owes_part`). `cycle_units(..., repo=)` keeps a member's run to that
  member's stories.
- `hubgate.sites` resolves the sites a gate measures (the named member, the run's `repository`, or
  every member with a story in the cycle) and `hubgate.joined` joins the members' results; a pending
  member's answer is the join whole. `hub_head` is one string over every member's integration head.
- Team use at a hub is refused (1.9), so no claim exists at a hub in 1.0.

### 1.16 Jobs, slots and the product lock (`P/gates/jobs.py`, `P/gates/env.py`)

- A long command runs in a detached worker and re-attaches. The job key is the hash of the command's
  words, its subject and the commit (`job_key`); it "never holds `--run`". `attach` takes
  `jobs/<key>.lock`; a held lock means a live worker, and a second caller waits for that worker's
  result. Two runs that ask the same gate of the same story at the same commit attach to one job.
- `_take_slot`: a worker takes one of `limits.parallel_gates` slot locks (default 4) and holds it until
  it exits. All gates of all runs of a clone share those slots.
- A started product is a job record of kind `product`, keyed by subject (`job_key("env", subject,
  "")`). `env.start`: the starts of one subject run one at a time under `<key>.settle.lock`; the product
  process holds `<key>.lock` (the product lock); a second start at the same commit answers the running
  product, at a new commit replaces it; the port is the lowest free of 28100 to 28199, chosen under
  `ports.lock`. A subject that is no story's (a wave) starts with `--head`, and the integration worktree
  is forced to that head under `deliver.lock`.
- `gatelib.integration_under_lock` is the one home of forcing `.worktrees/_integration` (at a hub
  `_integration/<repo>`): `deliver.lock`, the proof that the worktree is the tool's
  (`gate_wave.integration_is_ours`), then `worktrees.set_integration`. A busy lock is answered ("a
  delivery holds .worktrees/_integration; run the same command again"), never raised.
- The delivery: `delivery/local.py::move_branch` moves the target branch only from the head that was
  read — `git update-ref refs/heads/<branch> <new> <old>`, "whose `<old>` argument is the only guard" —
  or by `git merge --ff-only` where the branch is checked out; `("stale", <head now>)` when the branch
  is no longer at `old`.

### 1.17 Exclusive creation and compare-and-set, as they exist today

| Primitive | Where | What it guarantees |
|---|---|---|
| read, check, write under a file lock | `locks.run_begin`, `lock_join` (`lock.flock`); `cycles.closure_update`, `cycle_open`, `clone_new` (`flush.lock`) | one decider at a time inside one clone; `closure_update` writes only after `mutate` returns, so a `mutate` that raises writes nothing |
| `mkdir(exist_ok=False)` | `runs.run_open` (line 93) | exactly one creator of a run directory |
| `os.open(O_CREAT | O_EXCL)` | `spikes.py` (line 1338) | exactly one creator of a file |
| `os.link` | `catalogue.py` (line 1193), `export/engine.py` (line 448) | a create that fails when the name exists (not read further) |
| `git update-ref <ref> <new> ""` (the ref must not exist) | `cmd_init.py` (line 151), `imports/apply.py` (line 547), `gates/release_land.py` (line 125), `gates/release.py` (line 1165) | exactly one creator of a ref in one repository |
| `git update-ref <ref> <new> <old>` | `delivery/local.py::move_branch`, `delivery/branch.py` (line 363), `imports/apply.py` (line 1205) | a move only from the expected value |
| `git branch <name> <commit>` | `worktrees.create_story`, `create_spike` | git refuses an existing name (inferred from git's behaviour; the code checks `_ref_exists` first and treats an existing branch as its own leftover) |
| `git push --force-with-lease=<ref>:<expected>` | `sync_push.push_commit`, `commits._run_push`, `delivery/remote.py` (line 156) | the remote moves only from the expected head; of two pushes one wins (`SPEC/topics/team-git-facts.md`, facts 1 and 2) |
| the registers and decisions | `registers.py`, `decisions.decision_open` | read, decide, write under `flush.lock`; `decision_open` replaces a record, it is not an exclusive create |

### 1.18 The four questions of the brief, answered

**Can two workflow runs in ONE clone admit the same story today?** No, as the product is built — and
only because of the run lock. `admit` refuses a run that holds no lock entry (`not_holder`), and
`run_begin` gives one scope to one live run. Every frame that admits a story takes the scope of the
integration branch (or of the hotfix branch, or of one member at a hub), so two runs that could admit
the same story cannot both be live in one clone. The second survey ends "the lock is held by a live
run"; a survey of the same session, workflow and subject does not make a second run either — it gets
the first run back, or ends it and replaces it. The cases where two runs are live at once in one clone
are a hotfix run beside an integration run (different cycles), two members' runs at a hub (different
members' stories), and a lock-free `spike` or `discover` run (which cannot admit).

**What stops them if the lock were loosened?** Nothing else. `admit` has no test of its own (1.4): both
runs would pass, both would be written into their run's `stories`, and both would be handed the one
worktree `.worktrees/<story>` on the one branch `story/<id>`; `delivery.run` in the closure would name
whichever wrote the first admission. With team use on, the claim does not help inside one clone: it is
per clone (`holder.clone`), `state_of` answers `here` for both runs, `admit_claim` returns at once for
both, and the second run's survey would only enter the claim again under its own run id.

**What does a claim cost?** With team use off, nothing: no claim exists. With team use on, one `take`
is one commit on the state branch ("factory: work claims", with the trailers) and one push, however
many scopes it carries — a wave survey takes the cycle claim and its whole batch of story claims in one
take. Around the push stand two syncs. Counted from the code for the quiet case (the mount level with
the remote, no race): the first sync's listing (it then answers `synced` on the fast path, no fetch);
in `push_commit` a listing, the push, a listing and a fetch; in the second sync a listing and a fetch,
then a local fast-forward — seven network round trips (inferred from reading; not measured), all inside
one 30-second budget per process, each call bounded at 30 s, repeated on a lost race up to five rounds.
The take holds `sync.lock` throughout, so every other sync, take, mint and release of that clone waits.
Further costs that follow from the rules: every survey on a team opens with a sync (T-FRESH); a claim
this clone holds under another run is rewritten with the new run's id — a second push — each time a
new run enters it (`_judge`); a fix story admitted on a team costs a mint (one push) and a claim (one
push); the removal of a claim at a checkpoint rides the checkpoint's own flush and push and costs no
push of its own (a `vsdd claim release` is two syncs of its own).

**What could an atomic admission be built on?** Inside one clone (no network): (a) the run lock's own
table — an entry per admitted story, taken with the all-or-nothing `lock_join` under `lock.flock`,
which brings the holder's name, liveness by `seen`, the stale takeover, the release at the checkpoint
and at session end, and the line in `vsdd status`; (b) a compare-and-set in the story's closure under
`flush.lock` — `closure_update` with the "already admitted to a live run" test moved inside `mutate`;
(c) an exclusive create of a small local record (`mkdir(exist_ok=False)` or `O_CREAT | O_EXCL`), as
`run_open` and the spikes do; (d) `git update-ref refs/heads/story/<id> <base> ""`, which gives exactly
one creator of the branch but carries no holder, and meets `create_story`'s rule that an existing
branch is this story's own leftover. Across clones: the existing leased push, `claims.take` of
`story.<id>` — the one mechanism in 1.0 by which exactly one of two clones wins. Section 3 sets the
options against each other.

---

## 2. Hard constraints a rolling design must keep

Each is something that would be weaker than 1.0 if lost. "Where" names the code and the page.

**HC-1. Every gate, every stored step and every delivery belongs to a live run that admitted the
story.** `runs.run_require` (`run_unknown`, `run_ended`, `story_not_in_run`);
`admission.require_story`; `delivery/checks.py` rows 2 and 3. A run that was taken over or released
"can store and measure nothing more" (`SPEC/topics/run-lock.md`). Rolling must not create a moment in
which a story's gate can pass under a run that does not hold the story.

**HC-2. A script may pass only a unit the tool returned to this run.** `SPEC/topics/story-admission.md`:
"A parent may pass only a unit the tool returned to this run, and every gate and delivery command
re-checks it, so a garbled unit stops at the first gate and delivers nothing." The lead's loop
"recompute what is ready, admit it" must go through the tool's admission, never through a list the
script computed.

**HC-3. A story is cut from the target head read at the moment of its admission, and that base is
recorded by one writer.** `admission.admit` (step 7), `admission.record_base`,
`worktrees.create_story` ("at exactly `base`"), `worktrees.verify_story` (the descent check every gate
and delivery repeats). Under rolling the target head moves between admissions; each story's base is
its own, and the red gate, the green gate and the delivery at the reviewed head all hang on it.

**HC-4. The take of the run lock is atomic and names its holder; a live holder is never taken over
silently.** `locks.run_begin`, `lock_join` (read, check and write under `lock.flock`; "Every scope is
judged before one is written"); the refusal carries the holder and `stale_at`. Stale means `seen` plus
`state.lock_stale_minutes`; the main session's own calls never refresh `seen`
(`locks._lock_seen`), "so a run that stopped inside a session that stays open goes stale like any
other".

**HC-5. Ending is total.** A release or a takeover ends the run and its live children before the entry
goes (`lock_release`, `_take_over`); the hook releases a session's entries at `SessionEnd` whatever the
reason (`hooks/liveness.py::release`); an entry whose run could not be ended stays and is named
(`StoreBusy.kept`); the checkpoint releases "whatever happened" (`checkpoint_release`). No run may be
left live behind a session that is gone, and none may be closed while it is not.

**HC-6. A survey with no caller marker starts no run.** `surveys/steps.py::survey_marker` (every
frame), `surveys/story.py::_marker_step` (the story), the `hooks_alive` row of `preconditions.check`;
the page's "Caller identity". The session a lock entry records is the marker's, never a guess.

**HC-7. A claim the remote has not accepted is held by nobody (T-PUBLISH).** `claims.take`: a sync
first, one commit on the remote's head holding the claim files and nothing else, a push leased to that
head (`sync_push.push_commit`), the verdict measured by a listing and a fetch and never from git's
text, the mount moved only after the remote accepted. "the loser has nothing to undo, and a clone that
cannot reach the remote cannot hold a claim at all" (`SPEC/topics/team-claims.md`).

**HC-8. No claim expires and no program decides that a clone is dead (T-TAKEOVER).** `claims.takeover`,
`cmd_claim.py` (`inv.require_person`): a person, in a terminal, shown the claim first; the push carries
the shown bytes as `expect`. An atomic admission across clones must not add a timeout that frees
another clone's story.

**HC-9. The claim precedes the admission, and no story starts unclaimed.** `row_team_claims.survey_claim`
runs after `begin`, `admit_units` reads `state_of` before `admit`, and `survey_answer` cuts the script's
limit to the stories this clone holds; a test holds the tool's batch and the script's batch together
(`SPEC/tables/work-claim-scopes.toml`). Under rolling the same must hold for whatever replaces "the
first N units": the set the script starts equals the set claimed (or already held).

**HC-10. The write-path guard (T-CLAIM, both cases).** `store.write_via_tmp` → `claims.guard`,
`_guard_free`. A run cannot write a unit another clone holds, and a run of a claiming workflow cannot
write a unit nobody claimed. A new workflow name or a new scope in 1.1 must be entered in the scopes
table, or case 2 silently stops judging it (it reads `template.workflows`).

**HC-11. A lost claim withholds, reports and ends nothing by force (T-HOLD).** `claims_sync.local`,
`_set_asides`, `_claims_span`: the remote's version stands, this clone's is set aside and listed; the
loss is in the sync's answer, the briefing and `vsdd status`; "It ends no run and releases no lock".
`delivery/team.lost` and `checkpoint.apply_assessment` then assess and deliver nothing for that story.

**HC-12. A claim's removal never reaches the remote ahead of the records it covered, and a begun
story's claim outlives its run (T-RELEASE).** `claims_sync.releasable`, `begun`, `release_run`;
`handoff.release` (the covered paths are read before the unlink and travel in the same sync). A claim
with an empty `run` stays until a run enters it or a person releases it.

**HC-13. Nothing is pushed in the middle of a run; the checkpoint is the boundary (T-HANDOFF,
T-NEVER).** `handoff.hand_off` and its head text; `row_team_records.checkpoint_handoff`. "No
checkpoint, release or sync moves a target branch" (`SPEC/tables/work-claim-checks.toml`, T-HANDOFF).
A loop that lands stories while other stories are in flight must say what its boundary is for each
story's records and branch.

**HC-14. Flush is the one writer of state commits, validates everything it commits, and never
raises.** `commits.flush`, `_flush_locked`, `record_kinds` (a tracked record no validator claims is
refused). It "never touches a product branch, a product file or the person's index". On a team it
refuses a clone without identity or record and every tracked path under `local/`.

**HC-15. The sync's lock discipline.** `sync.lock` for the whole sync, take, mint and release;
`flush.lock` for local steps only; no `flush.lock` across a network call; the order `sync.lock` then
`flush.lock` (`minting.mint` refuses the inverse); the mount moves only by a fast-forward that refuses
to overwrite an uncommitted file (`sync._local`, `_blocked_file`); the remote is never rebased or
rewritten; a push is leased and judged by commits. An in-clone admission lock must not be held across
the claim's network take (the hook's refresh waits 1 s for `lock.flock`, the session-end release
0.5 s).

**HC-16. The target branch moves only from the head that was read, one delivery at a time.**
`delivery/local.py::move_branch` (the guarded `update-ref`), `deliver.lock` around the merge, the move
and the merge-in (`deliver.py::_under_lock`, `pr.py` line 570). The integration worktree is forced to a
head only under the same lock and only after it is proven the tool's
(`gatelib.integration_under_lock`). The integration check "after each batch of landings" forces that
one worktree and so shares this lock with every delivery.

**HC-17. Delivery on a team: a sync first, `pr` mode with CI required, the claim here (T-DELIVERY).**
`delivery/team.py::refusal`. A story lands only from the clone that holds it.

**HC-18. Two clones never give two files one id (T-MINT).** `minting.mint`. Fix stories written from
the integration check on a team are minted inside a sync.

**HC-19. At a hub a member's run holds its member's scope and a hub-level run holds them all, taken
all or nothing.** `state/hub.py::scopes`, `row_hub.hub_join`, `lock_join`. A gate at a hub measures a
named site (`hubgate.sites`), and a pending member is never folded into a finished join
(`hubgate.joined`). Team use and a hub do not go together in 1.0 (`claims._hub_refusal`,
`claims_sync.switch_refusal`).

**HC-20. One gate job per command, subject and commit, whatever run asks.** `jobs.job_key` (no
`--run`), `attach`. Two batches that ask the same measure at the same commit must go on sharing one
job and one result.

**HC-21. The records a judge or a later reader relies on keep their meaning.**
- The story closure: `admitted_by` (`plan`, or the id of the run that admitted a fix story — read by
  `surveys/wave.py::_own_fix_stories` and `_ghost_of_this_wave`), `position`, `delivery.run`,
  `delivery.at`, `delivery.branch`, `delivery.base`, `delivery.pushed`, `delivery.merged_sha`,
  `adoption`, `descoped`.
- The run record: `stories`, `parent`, `cycle`, `session`, `ended`, `ended_by`, `rounds_given`.
- `lock.json`: one entry per scope with its run, workflow, subject, session, `taken`, `seen`.
- The claim file, and the state branch's history, which "says who held what and when, with no second
  record" (`SPEC/topics/team-claims.md`).
- The trailers of a state commit: `Run:`, `Code-Head:`, `Clone:`, `Plugin:` (`commits._message`).
- `local/claims.json` (`in_flight`, `lost`) and the clone record (`sync.unknown`, `settled`, `aside`).

---

## 3. The seams: the smallest places rolling delivery would have to change, and what could replace each

**S-1. One live locking run per scope per clone.**
Where: `locks.run_begin` (one entry per scope), `surveys/steps.py::survey_begin` and `_lock_scope`,
`state/hub.py::scopes`; the schema `lock.schema.json`; the pages `SPEC/topics/run-lock.md` and
`SPEC/records/lock.md` ("One lock per repository and branch a run can write").
Why it is in the way: "several batches side by side" in one clone are several live runs that can all
merge into the integration branch.
What could replace it:
- (a) One long-lived run of the lead holds the integration scope; each batch is a child run. The store
  has this already (`run_begin(parent=…)`, `_begin_child`, `lock_holder`, the child's refresh in
  `lock_seen`, children ended with the parent). What it lacks: `admission.admit`, `_lock_named`,
  `row_flags_fill.step` and `flags/lifecycle._run_is_locked` test the run id against `lock_entries`
  directly and would refuse a child; `_begin_child` demands the parent's session, so a second session
  ("later several tabs") cannot be a child; `runs.run_admit` writes into a record capped at 2,000
  bytes, which one long run that admits many stories would exceed (inferred: about 300 bytes of fixed
  fields, then some 10 bytes a story, more with `rounds_given`).
- (b) Each batch is a run of its own with entries of a finer scope: one entry per admitted story
  (`<repository>:story/<id>`; the scope's branch grammar `_BRANCH_RE` allows the slash), taken with
  `lock_join`'s all-or-nothing judgment. The integration branch's own scope then belongs to whatever
  writes cycle-level records and runs the integration check. `run_begin` takes exactly one scope and
  `lock_join` needs a run that already holds one, so the first take needs a form for "a batch's own
  entry".
- (c) A shared mode on the integration scope (several holders of one scope). This changes the meaning
  of every reader in 1.2's two lists and of the schema.
Whatever is chosen, the readers of "the" live run change with it: `route._live_lock_answer` (today the
route tells the person to wait while any live entry stands), the status report's `running`,
`commits._live_lock_run`, `sync._no_live_run_but`, `row_leftovers._contested`.

**S-2. The re-entry rule keys a run on session, workflow and subject.**
Where: `locks.run_begin` (the `holder.get("session") == session and … workflow … subject` branch),
`surveys/steps.py::resumable`.
Why: two batches launched by one lead session with the same workflow and the same subject are, to the
lock, one run interrupted — the second survey would end the first batch's run. (That the agents of a
workflow carry the lead's session id is inferred from `callers.caller` and `lock_seen`; not tested.)
What could replace it: a batch identity in the subject, or a fourth key; the two-case test of the page
("a run interrupted straight after its survey, and one interrupted after its first step") must still
hold for one batch.

**S-3. Admission has no exclusive step of its own.**
Where: `admission.admit` (steps 3, 7 and 9 of 1.4); `runs.run_admit`; `worktrees.create_story`.
What could replace it, with what each brings:
- the run lock's table (S-1 (b)): atomic under `lock.flock`, local, with a named holder, liveness, the
  stale takeover after `state.lock_stale_minutes`, release at the checkpoint and at session end,
  visible to `vsdd status` and the route. It answers "who has this story in this clone" in the place
  the product already answers "who has this branch".
- a compare-and-set in the closure: `closure_update` whose `mutate` refuses when `delivery.run` names
  another live run. One tracked record, under `flush.lock`; but liveness then needs the run records
  (local, not tracked), and the closure travels to other clones, where that run id names nothing.
- an exclusive local file: the cheapest, with no liveness and no release rule of its own; both would
  have to be designed.
- an expected-absent `update-ref` of `story/<id>`: one creator, no holder, and against
  `create_story`'s kill-recovery rule; usable only beside one of the above.
Order with the claim (HC-15): the in-clone step is local and cheap, the claim is a network take of up
to 30 s under `sync.lock`. Taking the in-clone step first and undoing it when the claim is refused
keeps `lock.flock` short; the design must say what a kill between the two leaves and who clears it
(for the claim, T-RELEASE already says: a story claim whose run is not live and whose story is not
begun leaves at the next full sync).

**S-4. The cycle claim makes one clone the driver of a cycle's batches.**
Where: `row_team_claims._wants` (every workflow of the `cycle` row wants it, not as optional);
`claims._TEMPLATES["cycle"].workflows`; `SPEC/tables/work-claim-scopes.toml` (the `cycle` row's `why`:
"The pipeline's own preconditions already order these runs one after another within a cycle, so the
claim takes no parallel work away"); `SPEC/topics/team-claims.md`, "A wave on a team".
Why: with rolling that sentence stops being true. A second clone's batch would be refused M-HELD for
as long as any clone's batch is live.
What could replace it: batch runs take story claims only (as the standalone `story` run does today),
and the `cycle` claim is taken by the run that writes the cycle's shared records — the plan, the
integration check and its rounds, the verify and the release. The guard's case 2 and T-RELEASE's
checkpoint rule ("removes its run's `cycle` and `spec` claims whatever the outcome") then need the new
workflow names in the table.

**S-5. The batch is "the first N units of the wave"; its arithmetic is written twice.**
Where: `row_team_claims.batch`, `the_batch`, `survey_answer` (the limit handed to the script);
`runStories` in `next/workflow-lib/prelude.js`; `surveys/units.py::cycle_units` and `admit_units`;
`config.py::prelude_limits` (`stories_per_run` is `limits.stories_per_wave_run`).
Why: under rolling the batch is "what is ready, up to capacity", and capacity is the tool's cap of
sixteen agents a workflow run, not 24 stories or 900 agents.
What could replace it: one function in the tool that answers the admitted set for a batch (the
frontier, the claim state, the capacity), with the script reading that set and no arithmetic of its
own; HC-9's test then compares the two sets directly.

**S-6. A claim names the run that entered it, and each new run rewrites it.**
Where: `claims._judge` ("a claim this clone holds that names another run is entered again with the new
run"), `claims_sync.releasable` (reads `run`), `claims._record`.
Why: under rolling a story may pass from one batch run to the next (a batch ended at the agent cap, a
story waiting on a decision). Each passage is a claim commit and a push, and holds `sync.lock`.
What could replace it: leave the claim's `run` as written at the first take while the story is begun
and held here (T-RELEASE's full-sync row then needs another way to know that nobody works under the
claim), or accept the push per passage and say so in the cost.

**S-7. A sync is full only when no other run is live.**
Where: `sync._sync_under_lock` (`full = reason in _FULL_REASONS and _no_live_run_but(root, run)`),
`claims_sync.early` and `local` (the unasked removals run only when `full`).
Why: in a loop that always has a batch in flight no sync of that clone is ever full, so the claims
"a run ended without a checkpoint, a dying command or a lost push answer left behind" are never
removed, and nothing of the clone's other changed state is flushed by a sync.
What could replace it: a quiet point of the lead's loop at which a full sync is asked; or a narrower
test (no other live run holds a path the flush would commit).

**S-8. A whole flush commits whatever any run of the clone has written.**
Where: `surveys/steps.py::survey_flush` and `checkpoint_flush` (both `flush(root, reason)` with no
`paths`), `delivery/deliver.py` line 823; the trailer `Run:` from `commits._live_lock_run` (`-` with
more than one live run when the caller names none).
Why: with several batches live, one batch's survey or checkpoint commits the other batches' records as
they stand, and the checkpoint's push publishes them — before those batches reached their own
boundary (HC-13). 1.0 already lives with this where two runs are live (a hotfix beside the
integration run; two members at a hub), so it is not new; rolling makes it the usual case.
What could replace it: `flush` already takes `paths`; a batch's flush could name its own stories'
covered paths (the scopes table's `covers_paths` is the typed list of them) and the cycle's shared
records could be left to the run that holds the cycle.

**S-9. `sync.lock` and the take's budget serialise a clone's batches at their surveys.**
Where: `sync.hold`, `claims.take` (`TAKE_BUDGET`, `_budget`), `sync.opening`.
Why: every batch survey on a team is an opening sync and a take, each under the clone's one
`sync.lock`; a take that cannot have the lock within its wait raises `StoreBusy` out of `take` (the
`with hold(…)` has no handler; the docstring says "Never raises" — inferred from reading, not run), and
the survey then ends on the frame's fault path.
What could replace it: one take per round of the lead's loop that claims every story the round admits
(the take already carries several scopes in one commit), rather than one take per batch survey.

**S-10. The integration check and the fix stories it writes are tied to a wave's run.**
Where (the parts of it in this area): `gates/fixstories.fix_units` admits with `admitted_by=run`, the
run being the gate's; `surveys/wave.py::_own_fix_stories` and `_ghost_of_this_wave` find "this wave's
own fix stories" by the admitting run's workflow and subject, and by the wave closure's
`stages.gate-r<n>.run`; `admission.admissible` and `_wave_closed` read the plan closure's `waves`;
`state/hub.py::wave_closed` reads the parts.
Why: after each batch of landings the check runs on the target's head of that moment and "what it
finds becomes fix stories". Those stories need an admitting run, a claim on a team (a mint and a take,
two pushes each), and a mark by which the frontier knows them.
What could replace it: the admitting run is the run that holds the cycle (S-4); `admitted_by` keeps
its two meanings (`plan`, or a run id) so that the readers above keep working. The scheduler and the
gate themselves are other maps' areas.

**S-11. The serial points that bound a rolling loop's throughput stay serial.**
Where: `deliver.lock` (one delivery, and one forcing of the integration worktree, at a time);
`limits.parallel_gates` (4 slots for every gate of every batch of the clone, `jobs._take_slot`); one
integration worktree per clone (per member at a hub); the product ports 28100 to 28199.
Why: these are guards (HC-16, HC-20), not seams to cut. They are named here so that the design counts
them: with sixteen stories in flight the gates queue four at a time and the landings one at a time,
and the integration check waits for `deliver.lock` (30 s or 120 s, then "run the same command again").
What could change without weakening anything: the default of `limits.parallel_gates`, as a number.

**S-12. The stories of a run that are refreshed, released and reported together.**
Where: `locks._belongs` (a call in a story's worktree refreshes the entry of the run whose `stories`
hold it; a call of the holder's session refreshes every entry of that session);
`lock_release(session=…)` (a session's end releases all its entries); `claims_sync.release_run` (a
checkpoint releases its run's claims); `row_team_records.checkpoint_handoff` (a checkpoint hands on
its run's undelivered stories).
Why: these are per run today and are right for a batch that is a run. If the design puts many batches
under one run (S-1 (a)), each of them becomes "the whole session's stories" and loses its grain.

---

## 4. What I could not find, and what I did not read

Not found:
- A directory `team/` or modules `state/team*`: there is none. Team use lives in `state/claims.py`,
  `claims_sync.py`, `sync.py`, `sync_push.py`, `sync_combine.py`, `clone.py`, `minting.py`,
  `mint_sites.py`, `handoff.py`, `remotes.py`, `preflight.py`, `status_claims.py`, `status_team.py`,
  the `row_team_*.py` survey rows, `delivery/team.py` and `delivery/branch.py`.
- A module `state/locks`-like home for a "product lock" other than the job locks of `gates/jobs.py`
  and `gates/env.py`: the product lock is `jobs/<key>.lock` of a job record of kind `product`.
- Any shipped caller that opens a child run (`run_begin(parent=…)`): grep finds only readers of the
  `parent` field.
- Any test inside `admit` against a second live run (section 1.4).

Read in part only (the parts named; the rest not read):
- `P/state/sync.py`: lines 1 to 1652 (the rows, `sync`, `_sync_under_lock`, `_finished`, the flush
  step, `_local` whole) and 2084 to the end (`hold`, `opening`, `stamp`, `remedy`, the job functions).
  Not read: lines 1653 to 2083 (`_travelled_paths`, `_judge_arrived`, `_settle_unknown`, the aside
  writers, `_record_entries`, `_record_outcome`, `_ahead_count`).
- `P/state/mount.py`: lines 1 to 275 (the branch, `detect`, `mounted`, `mount_state`). Not read: the
  holders and remote scans, `track_remote`.
- `P/state/cycles.py`: lines 1 to 420. Not read: closing, pruning.
- `P/state/worktrees.py`: `create_story`, `create_spike`, `verify_story`, `remove_story`. Not read:
  the path and target functions, `set_integration`, `detached`.
- `P/state/surveys/steps.py`: lines 150 to 410 and 560 to 790.
- `P/state/surveys/row_hub.py`: lines 180 to 280. `row_leftovers.py`: `_contested` only.
  `row_team_delivery.py`, `row_team_records.py`: the head text and the row tables only.
- `P/gates/jobs.py`: the head, `take_lock`, the spec and key, `_take_slot`, `_take_cmd_lock`,
  `attach`. Not read: the worker, `stop_products`, the pruning.
- `P/gates/env.py`: the head and the first 80 lines of `start`.
- `P/gates/gatelib.py`: `integration_under_lock` and the two `gate-<story>.lock` sites.
- `P/delivery/local.py`: the head and `move_branch`. `deliver.py`: `_under_lock`'s first 40 lines.
  `pr.py`: lines 555 to 590. `checks.py`: rows 2 and 3.
- `P/state/route.py`: the head and `_live_lock_answer`. `P/state/cmd_claim.py`: lines 1 to 120.
- `workflows/wave.js`: the stamped `relay` and `runStories`, the script's head, and the lines that call
  the survey, the gate and the checkpoint. `workflows/story.js`: the lines that tell a child from a
  standalone run.
- `SPEC/topics/team-git-facts.md`: facts 1 to 9 of the list.

Not read at all, though they touch this area:
- `P/state/sync_combine.py` (the combine), `remotes.py`, `preflight.py` (beyond its one listing),
  `adoption.py`, `status_claims.py`, `status_team.py`, `stuck.py`, `handcommits.py`,
  `delivery/branch.py`, `delivery/governed.py`, `delivery/remote.py`.
- `P/gates/gate_wave.py`, `gate_integration.py`, `schedule.py`, `hubdue.py`, `repos.py` — the wave
  gate, the integration gate and the schedule are other maps' areas; T-WAVE's words above are the
  table's, not the gate's code.
- The hook rules (the walls) other than `hooks/liveness.py`; whether any rule ties an agent's write to
  the run that owns the worktree was not checked.
- The tests. In particular I did not read the test that holds the tool's batch and the script's batch
  together, the team proof's script and judges (`SPEC/packaging/proof-team.md`,
  `proof-team-run.md`), or `tests/gitfloor/`.
- `SPEC/topics/team-use.md`, `team-sync.md`, `team-delivery.md`, `team-records.md`,
  `SPEC/commands/sync.md`, `claim-take.md`, `claim-release.md`, `lock-release.md`,
  `SPEC/tables/team-checks.toml`, `sync-checks.toml`, `team-delivery-checks.toml`,
  `team-branch-checks.toml`, `SPEC/config/team.md`. The rules T-PUSH, T-COMBINE, T-SOLO, T-BRANCH and
  T-DELIVERY are cited from the code and from the pages that quote them, not from their own rows.
- `rewrite/history/design-v1`: not opened for this map.

Stated by inference, to be checked before the design relies on it:
- The count of seven network round trips for a quiet take (section 1.18).
- That `take` can raise `StoreBusy` when `sync.lock` is not had within its wait (S-9).
- That the agents of one workflow run carry the lead session's id (S-2).
- That a run record overflows its 2,000-byte cap at some tens of stories (S-1 (a)).
- That `git branch <name> <commit>` is an exclusive create of the ref (1.17).

---

## 5. Questions for the designer

1. **What is a batch, to the stores?** A run of its own (its own id, step records, checkpoint, claims
   released at its checkpoint), or a child of one lead run? Sections S-1, S-2 and S-12 turn on this.
   The stores are built for both; nothing shipped uses the child form, and four readers would refuse
   it as they stand.
2. **Which holder does the in-clone admission record, and what frees a story whose holder died?** The
   run lock frees by staleness (20 minutes without a call of the run) and at session end. A
   closure-based or file-based admission has no such rule yet. Is the run lock's rule the one wanted
   for a story?
3. **"Several tabs": several sessions in one clone, or several clones?** In one clone with team use
   off there is no claim at all and the in-clone admission is the whole answer. In several clones,
   team use must be on, which 1.0 allows only with `state.push`, `delivery.mode = "pr"`,
   `delivery.ci = "required"`, a host that serves the remote, and no hub. Does 1.1's "across sessions
   or clones" accept those conditions as they are?
4. **Which run takes the `cycle` claim under rolling?** If batches take story claims only, the
   integration check, the plan and the verify remain the cycle's holders. Is "one clone at a time
   runs the integration check of a cycle" the rule wanted, and may another clone's batches go on while
   it runs?
5. **Is a claim rewritten at each passage of a story from one batch to the next (one push each), or
   does it stop naming the batch's run?** If it stops, T-RELEASE's full-sync rows need another sign
   that nobody works under a claim.
6. **When is the loop's quiet point?** A full sync (the unasked removal of dead claims, the whole
   flush) happens only when no other run is live. Does the lead's loop make such a point between
   rounds, or does 1.1 narrow what "full" needs?
7. **May a batch's flush and push carry another live batch's records?** 1.0 allows it wherever two
   runs are live. If 1.1 does not, the batch's flush names its own paths and the question becomes who
   flushes the cycle's shared records.
8. **Who admits the fix stories of the integration check, and under which mark?** `admitted_by` is
   `plan` or a run id today, and two readers find a wave's own fix stories by that run's workflow and
   subject. On a team each fix story costs a mint and a claim.
9. **Rolling at a hub.** Members' runs are already side by side there, each on its own scope, and team
   use is refused. Is the frontier per member, and does a story that depends on another member's story
   wait on that member's delivery as recorded at the hub? Does 1.1 leave team use at a hub refused?
10. **Capacity.** The tool's cap is sixteen agents a workflow run; the clone's caps are four gate
    slots and one delivery at a time. Does 1.1 state the expected number of stories in flight per
    clone, so that `limits.parallel_gates` and the wait on `deliver.lock` of the integration check
    (30 s, 120 s) can be judged against it?
11. **The limits' names.** `limits.stories_per_wave_run` (24) and the run record's cap (2,000 bytes)
    were sized for a wave's run. Which limit bounds a batch, and which bounds the stories one lead
    keeps in flight?
12. **The route and the status while batches run.** Today any live lock entry makes the route answer
    "wait" and the status name one running run. What should a person, and the lead's own loop, be told
    while three batches are live and a fourth can be admitted?
