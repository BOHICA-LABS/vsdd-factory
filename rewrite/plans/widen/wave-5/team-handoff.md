# Unit plan: `team-handoff` (wave 5; package M3, the second of its three units)

Brief `SP/packages/M3.md` (`SP` = `rewrite/spec`); its page `commands/claim-release.md`; its rows
T-HANDOFF and T-MINT (`tables/work-claim-checks.toml`). M3 is built by three units (`ORDER.md` 9.1):
`team-records` (`TR` = `team-records.md`: decisions, order, settlement, the rule, status), this one,
and `team-mint` (`team-mint.md`: T-MINT at the five other minting sites, through 3.3's `mint`).
**This unit:** the hand-off of a story in flight, `vsdd claim release`, `mint` with the stories of
`E-0`, the counts and the run ids, the order of `cycles_open`. Base: `team-records`' built tree
(it holds `team-claims`' and `survey-build`'s); the plan was written against the trunk `df1669a3`
and, for what is not on it, **against promises**: `TR` 3.1; `TC` = `../wave-4/team-claims.md` (2,
3, N2); `SB` = `../wave-3/survey-build.md` (3.2, 3.3); `hub-run.md` 3.6 for `G/fixstories.py`.
`RR` = `RESOLUTIONS-records.md`: its P3, P4 and T1 to T3 are normative, as `ORDER.md` 9 corrects
them. Paths as `../ORDER.md`; `FR` = `S/surveys`; `HO`, `MT`, `ST` =
`vsdd.state.{handoff,minting,stuck}`. Tests: `h`, `r`, `m`, `c` =
`U/test_team_handoff_{push,release,mint,counts}.py`; `g` = `TH/test_team_handoff_callers.py`;
`h:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** The red record's tracked copy, the push of a story in flight and the
checkpoint's three keys; `vsdd claim release`; an id minted inside a sync (the function, the
request's digest, the lost answer) and its first caller, the stories of `E-0`; the stuck count in
the closure; the clone in a run id; the rounds a survey hands on; the order of open cycles
without a clock.

**1.2 Already there** (base, with `team-records` and `team-claims`). The decision store's two
doors; `claims`; `sync.unknown` and `settled` in the clone record; `FR/row_team_records.py`,
empty.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| T-MINT at the five other minting sites (`catalogue` epics, `register_ideas`, `request_new` and the settlement request, `spike open`, `review prepare`) | `team-mint`, through 3.3 | Minted in the mount as built; no test of this unit pins that |
| T-BRANCH: the next holder taking the pushed head, what arrived, `hand_commits`; `merged_by` | `team-delivery`, `hand-commits` (6) | A push not accepted is in `not_pushed` with git's line; a release is refused (`h:not_taken`, `r:refused`) |
| The cleanup story's id | `flags-approve` calls 3.3 (`RR` P3) | - |

**1.4 Ordinary use.** No shell text is read: no corpus but the registered command's own row.
Through `P/bin/vsdd` and the hook runner, on clones A and B of one bare repository.

| # | Must work | Test |
|---|---|---|
| 1 | `checkpoint wave`, a story in flight: the red copy, the branch on the remote under its own name, `delivery.pushed`, the three keys; the target unmoved | `h:checkpoint`, `h:target` |
| 2 | A: `vsdd claim release story.S-1`; B: `survey story` takes it; with B's branch at the pushed head (the test sets it: T-BRANCH), `evidence` for `red` answers from the copy | `r:story`, `h:reader` |
| 3 | `story new-fix` on A and B at once: two ids; a lost answer, the command again: the same id | `m:race`, `m:lost` |
| 4 | Team use off: `U/test_story_ready.py` and section 2's held tests, unedited | `c:off` |
| 5 | Refused, first accepted: `claim release` of another clone's claim, with a live run or uncommitted files, by an implementer; with team use off (exit 1, `off`) | `r:refused`, `g:release` |

## 2. Files

**New** (about 30 KB shipped; no stamped script changes). `S/{handoff,minting,stuck,
cmd_claim_release}.py`; the five test files; `U/team_handoff_breaks.json`.

**Story-path statements that change.** Each is held by the test named, passing at the base,
unedited.

| # | File: statement | Held by |
|---|---|---|
| C5 | `S/runs.py::run_open`: `_new_id(stamped)` becomes `_new_id(stamped, clone)`; `_new_id`'s return gains the part (3.4) | `U/test_state_runs.py` |
| C6 | `S/verdicts.py::rounds_used`: `largest = max(...)` gains the term `_given_plus_own(...)` | `U/test_verdicts.py` |

**Added, nothing else changed.**
`FR/row_team_records.py` (`team-records`' file), between its markers: the three rows of 3.1 and
their functions. `gate_evidence.evidence`, directly after `records = _evidence_records(...)`: `if
gate == "red" and not records: records = HO.travelled(project, subject)`.
`commits.record_kinds`: the row `red-copy` (`/red/`, `.json`; `evidence-record`;
`EVIDENCE_CAP`), after `TC`'s. `cycles.cycles_open`, before its sort: `if ST.travels(project):`
sort by (the place of `kind` in the cycle schema's enum, `id`) and return (`D33-7`, part 4).
`unit_outcome.failed_runs`, `FR/outcome.py::failed_runs`: first, `if ST.travels(root): return
ST.next_count(...)`. `verdicts._rebuild`: the keyword `given=None` and, first in the loop-1
`else:`, `if given and run in given: used = given[run]`; `_compute` passes it. `runs.run_set`:
`rounds_given=None`. `S/store.py`: the new public `holds(project, name="flush.lock") -> bool`
(this thread holds that lock: one read of the table `locked` keeps; 3.3's guard).
`S/claims.py::WAYS`: the second way of M-HELD (TC-1; `RR` T3).
`U/test_index_wall_markers.py`: `ARGUMENTS[("claim", "release")] = ("cycle",)` and its row of
`EXIT_ONE` (team use off; `RR` T2). `TH/cases/ordinary-commands.toml`: `vsdd claim release
story.S-1.01`. `TC`'s `g:release` (`TH/test_team_claims_callers.py`): its exit-2 leg goes; by
`RR` T3, where they pin M-HELD's whole text, `U/test_team_claims_{take,survey}.py`.

**`G/fixstories.py`, second in the file** (`ORDER.md` 1.1, 9.2; `hub-run` is first and adds the
keyword `repo` to `fix_units`, `_one`, `_write_story` and `_frontmatter`). Added, first in
`_write_story`: `if MT.on(root): return _minted(...)`, with every argument `_write_story` takes;
new `_minted`, which takes the same arguments and renders the story by the two calls the locked
block makes, `_frontmatter(...)` and `_body(...)`, argument for argument. Cut from a tree without
`hub-run`'s hunk, the call and `_minted` are written without `repo`; **owed at the meeting with
`hub-run`** (three lines, by whichever of the two units is synced second): the call, `_minted`'s
signature and its `_frontmatter` call gain `repo`. `m:same_text` holds it.

**Generated.** None: no schema is edited.

**Spec files.** Own: `commands/claim-release.md` (3.2, D2, `RR` T2). `topics/team-records.md`: the
passage "Ids" (D3) and the red copy. M3's rows T-HANDOFF and T-MINT. By findings, the Team use
sentences of `records/{closure,run,evidence}.md` (`closure.md` after `wf-release`'s bullet) and
`commands/checkpoint.md`.

**Not touched.** `S/{decisions,cmd_decide}.py`, `R/decisions.py`, `S/{sync,status_report}.py`
(`team-records`'); `D/newfix.py`, `D/cmd_story_new_fix.py` (the mint is `fixstories`'); `D/`;
`S/survey.py`; `C/dispatch.py`; `S/cmd_claim.py`; the builders of `U/`.

**Test support.** `U/_team_sync.py::{pair,hook}` (base); `TC`'s `U/_team_claims.py`.

## 3. Interfaces this unit provides

**3.1 `HO.hand_off(root, cycle, story, *, strict=False) -> dict`.** Never raises; `_result`:
`ok`, `story`, `state`, `red` (`written`, `same`, `none`), `branch`, `remote`, `pushed`,
`uncommitted` (paths, at most 20), `error`, `remedy`.

| `state` | `ok` | When |
|---|---|---|
| `handed` | true | The copy is `evidence(root, "red", story)`'s record; `delivery.pushed` is the head |
| `nothing` | true | The head is the base and nothing was pushed; with no worktree, the story branch's head is read (`RR` T1) |
| `uncommitted` | false | `strict`, and `git status --porcelain -z` lists paths: no push |
| `not_pushed` | false | `branch_remote` not `ok`; an upstream naming another ref; `remote.push` not `accepted`; a head `delivery.pushed` is no ancestor of ("vsdd story deliver pushes it") |
| `failed` | false | A store or git fault, named |

`HO.travelled(project, story) -> list[dict]`: the copy `cycles/<cycle>/red/<story>.json` of the
story's open closure, `[]` when absent. Rows of `FR/row_team_records.py`, no-ops with team use
off: `handoff` (checkpoint, after `closure`: each undelivered story of the run that
`claims.state_of` gives `here`; it sets `not_pushed`, `[{story, state, error}]`, and
`uncommitted`, `[{story, paths}]`, and stops nothing); `sync` (after `push`: `{state, remote,
head, remote_head, pushed, error}` of `ctx.push`); `rounds` (survey, after `answer`:
`run_set(..., rounds_given={story: n})`, each unit with `rounds_used` above 0). The three keys
are absent with team use off and where a checkpoint ends before `closure`.

**3.2 `vsdd claim release <scope> [--cycle <id>]`** (`needs="mounted"`; `HO.release`, under
`sync.hold`). `_answer`: `ok`, `state`, `scope`, `cycle`, `claim`, `handoff`, `sync`, `error`,
`remedy`:

| `state` | Exit | When |
|---|---|---|
| usage; `off` | 2; 1 | `claims.parse_scope` refuses, no cycle or several hold the scope; team use off (`RR` T2) |
| a sync state | 1 | `sync.sync(root, "claim")` not `synced`: nothing removed |
| `free`; `elsewhere` | 1 | No claim file; `holder.clone` is not this clone, or unreadable (M-HELD) |
| `live_run` | 1 | `claim["run"]` is live here: "finish it, or vsdd lock release" |
| `uncommitted`, `not_pushed` | 1 | A story: `hand_off(..., strict=True)` not `ok` |
| `released` | 0 | The file unlinked; `sync(root, "claim", paths=(<claim>, <each changed path its scope covers>))` `synced` |
| `pending` | 1 | Unlinked, that sync not `synced`: `vsdd sync` publishes it (`TC`'s check) |

**3.3 `MT`: an id minted inside a sync.** `on(root)`: `claims.team_on`. `request_digest(kind,
values) -> str`: SHA-256 of `kind` and each `name=value` in order, joined by NUL. `mint(root,
kind, group, values, render, *, run="") -> dict`; never raises; `_result`: `ok`, `state`, `id`,
`path`, `commit`, `error`, `remedy`.

| `state` | `ok` | When |
|---|---|---|
| `off` | false | Team use off: nothing done; the caller mints as built |
| `recovered` | true | A `settled` entry holds this digest and the remote took it: its id, the entry removed. One the remote did not take is removed and the mint goes on |
| `minted` | true | `sync(root, "mint")` `synced`; `artifacts.next_id(root, kind, group)` in the mount; `render(id)`; one commit on the remote's head that adds the file and nothing else; `push_commit` `accepted`; the taking-in sync `synced`: the file is in the mount |
| `refused` | false | `render` raises; the minted path exists; `check_text` errors: nothing pushed, the cause in `error` |
| `busy` | false | Five rounds each lost the race |
| `unpushed` | false | The push's answer is `unknown`: `{commit, request}` joins `sync.unknown`; no id |
| a sync state or a push verdict | false | Any other answer, with `sync.remedy`'s text in `remedy` |

**What a caller may rest on** (`team-mint` and `flags-approve` code against this; `ORDER.md` 9.4).
`kind` and `group` are any pair `artifacts.next_id` takes: `("story", "0")`, `("epic", "")`,
`("change-request", "")`, `("idea", "")`, `("spike-ledger-entry", "")`, `("review-report",
"<date>-<lens>")` (`m:kinds`). `values` is a dict of what the caller was given for the new file,
in the order of the file's fields; nothing the tool adds (the id, a time, the run) is in it.
`render(id) -> (rel, bytes)` is called once in each round, after that round's sync, with the
fetched tree in the mount and no lock held but `sync.lock`; any exception it raises ends the mint
`refused` with the exception's text in `error`, nothing pushed (`m:render_refuses`). The
whole mint runs under `sync.hold`; the lock order is `sync.lock`, then `flush.lock` (`S/sync.py`'s
head), so **a caller holds no `flush.lock` when it calls `mint`**: called with it held
(`store.holds`), `mint` answers `refused`, "mint called under flush.lock", and starts no sync
(`m:lock_order`). Callers here: `fixstories._minted`.

**3.4 Counts and ids.** `ST.travels(root)`: a clone record exists. `ST.next_count(root, cycle,
workflow, subject, unit, run) -> int`, by section 7's table, stored as the closure's `stuck`:
`{count, run, stages, settled}`. `runs._new_id(stamped, clone="")`: with a clone record,
`r-<date>-<minute>-<first 8 of the clone id>-<2>`.

**Messages;** `r:remedies` runs each as the refused caller. M-HELD (TC-1) gains, second: "ask
the holder to run: vsdd claim release <scope> --cycle <cycle>".

**Changed promises** (callers by `grep` at the base): `failed_runs` writes the closure on a
team clone; `fix_units` refuses a group when the mint does; `cycles_open` orders by kind and id
where a clone record exists.

## 4. Interfaces this unit needs

**At the base** (opened): `clone.{clone_read, clone_update}`; `sync.{sync, hold, remedy}`;
`sync_push.push_commit(root, commit, *, built_on, remote, timeout)`; `commits.record_kinds`;
`gate_evidence.evidence`; `cycles.{closure_update, closure_find}`; `remotes.branch_remote`;
`worktrees.{story_path, is_ancestor, branch_name, branch_exists}`; `D/remote.py::push(ctx, tree,
remote, branch, head, *, pushed, lease) -> (state, detail)`; `runs.{run_set, run_live}`;
`artifacts.{next_id, path_for, check_text}`; `store.locked` (re-entrant in a process).

**EARLY CUT.**

| Unit | Needed, by name | Fixed in; at the base | Code or name | Redo if changed |
|---|---|---|---|---|
| `team-records` | `FR/row_team_records.py` with its markers; the decision store's two doors, through which `next_count` reads a unit's settled decisions | `TR` 2, 3.1 | Code: cut from its built tree | The rows' place; section 7's table |
| `team-claims` (in `team-records`' tree) | `claims.{read(root, cycle, scope), rel(scope, cycle), parse_scope, team_on, state_of(root, cycle, story), covering(rel), claims_all, WAYS}`; the flush row `work-claim`; `"claim release"` in `[callers].author`; the check `claim_release_unpublished`; `commits.state_message(root, reason, *, run="")` (N2); `U/_team_claims.py`; `g:release` | `TC` 2, 3, 4 | Code: `HO` and `r`, `h`, `m` import and run it | The calls of 3.1, 3.2; M-HELD's hunk; `g:release`'s leg |
| `survey-build` (in that tree) | The story as a frame, so that checkpoint rows run for it; `run.stories` | `SB` 3.1 to 3.3 | Code | The rows' steps |
| `hub-run` (this wave; cut when `hub-gates` is built) | `fixstories.fix_units(root, *, cycle, run, origin, groups, criticality, kind="fix", repo="")`; `_frontmatter` writes `repo: <name>` after `kind:` when it is not empty | `hub-run.md` 3.6; `RESOLUTIONS-hub.md` P8 | The name: section 2's three lines at the meeting | `_minted` |

**The earliest cut: when `team-records` is `built`, from its tree** (`ORDER.md` 8).

**One home.** Read, not retyped: `EVIDENCE_CAP`; the cycle kinds (the schema's enum); the
scopes (`claims.covering`); `remote.push`; `sync.remedy`; `next_id`. New shared names: `hand_off`,
`travelled`, `release` (`S/handoff.py`); `on`, `request_digest`, `mint` (`S/minting.py`);
`travels`, `next_count` (`S/stuck.py`); `_minted` (`G/fixstories.py`); the closure's `stuck`; the
run's `rounds_given`.

**Facts about tools.** `git status --porcelain -z` printed ` M c d/é.json\0?? new.txt\0` (run in
`mktemp -d`, git 2.50.1). A commit on a head by a temporary index, and its fast-forward:
`../wave-3/team-sync.md`, T1. `-u` at a first push: `D/remote.py`, F4.

## 5. Design decisions

- **D1.** `cycles_open` and the stuck count change only where a clone record exists: one clone
  has one clock, and the story path keeps its statements.
- **D2.** `claim release` removes nothing when its first sync fails; after the unlink a failed
  sync leaves it `pending` (T-RELEASE).
- **D3. `D33-10` by the id** (the finding's alternative, eight characters): every comparison of
  run ids names the clone; no writer or reader changes.
- **D4.** A hand-off pushes plainly, with no lease (T-NEVER).
- **D5.** `mint` adds one file a call: a caller that needs several ids mints one after another.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| The red copy corrupt; over its cap; the worktree gone; no closure; `branch_remote` refuses | `StoreCorrupt`; `failed`; `RR` T1; `failed`; `not_pushed` | `h:blind`, `h:paths` |
| A story `S 1`, `é`, `../x`; a scope `*` | Exit 2 | `r:paths` |
| `render` raises; the minted path exists; `check_text` errors; a kind with no `mint` cell; a group the kind refuses | `refused`, nothing pushed | `m:paths` |
| The clone record corrupt at a count | `StoreCorrupt` naming it | `c:blind` |

No broad `except` but in `hand_off` and `mint`: the state above, the fault in `error`.

**5.2 Kill points and shared state.** `hand_off`: copy, push, `delivery.pushed`: a kill after
the push repeats a push git answers as done. Release: sync, hand-off, unlink, sync: a kill
after the unlink is `pending`. `mint`: one loop, five rounds, over sync, settled, number,
render, commit, push, take in: a kill after an accepted push leaves a file the next sync brings
in, which `fix_units` finds by its `source`. `next_count` returns the stored count for the
stored `run`. The closure is written under `flush.lock`; release and mint hold `sync.lock`.

**5.3 Destructive actions.** The unlink of a claim: the file parses, `holder.clone` is this
clone's id, no live run, the hand-off `ok` (`r:proofs`). The push: plain, to the story branch's
own name (`h:target`).

**5.4 Text the unit reads but does not control.** All closed. Git's `-z` records: shown and
stored. A typed scope: `TC`'s grammar. A `settled` entry's `request`: equality with the digest.

## 6. Findings

In the triage each id below is `team-records`' or `team-mint`'s; this unit records its parts in
its own outcome file as "Built here: ...".

| Id | Built here | Outcome |
|---|---|---|
| `D33-10` | D3: `c:run_ids`; the three pages | `fixed` |
| `D33-11` | Copy, flush row, reader: `h:*` | `fixed` |
| `D33-15` | The closure count: `c:stuck` | `fixed` (D1) |
| `S4R-verdicts-15` | The figure recorded and replayed, the comment, the probe's case: `c:rounds` | `fixed` |
| `D33-7` (`team-records` holds it) | 4 `cycles_open`: `c:cycles` | "Built here: 4"; the id is whole |
| `D33-16` (`team-mint` holds it) | 1 the function, 2 the digest, 3 the lost answer, 4 the stories of `E-0`: `m:*` | "Built here: 1 to 4; the five other sites: `team-mint`" |

Parts taken by name: `D33-5` (the three writers: `h:checkpoint`); `D33-6` (T-HANDOFF before
T-RELEASE: `h:order`); `D33-4`, `D33-25` (the command; the push: `g:release`, `h:target`); TC-1;
TS-3 (`sync`).

Written here. TR-4 (M2): `TC`'s builder of a claim's commit and `MT`'s are two: one commit
builder.

## 7. Tests

From `D33-15` (`c:stuck`), limit 2:

| Stored `stuck` | This run | Count |
|---|---|---|
| none | no progress | 1 |
| 1, run R1, same stages and settlements | R2, no progress | 2: `stuck` opens |
| 1, run R2 | R2 again | 1 |
| 1, then a run stored a stage | no progress | 1 |
| 1, then a decision of the unit was settled | no progress | 1 |

| Test | Proves | Break |
|---|---|---|
| `h:checkpoint`, `:order`, `:target`, `:reader`, `:not_taken`, `:paths`, `:blind`, `:kill` | Row 1; the hand-off before `TC`'s release row; 3.1 by key, `RR` T1; the copy read only without a local record; 5.2 | Push after the claim's removal; read the copy first; `nothing` for any missing worktree |
| `r:story`, `:refused`, `:pending`, `:proofs`, `:paths`, `:remedies` | 3.2 on every row, each cause first absent | Unlink before the hand-off; no live-run test |
| `m:race`, `:lost`, `:kill`, `:digest`, `:paths`, `:kinds`, `:render_refuses`, `:lock_order`, `:same_text` | Row 3 with `hook`; 5.2; equal values one digest on two days, another title another; 3.3's table and its rules for a caller, each of the six pairs by hand in a tree that holds two of the kind; `RR` P4's tie: one group served with team use off and on gives one id and the same bytes, and `_minted` takes every parameter of `_write_story` (`inspect.signature`); its leg with `repo="api"` skips, naming `hub-run` and `RESOLUTIONS-hub.md` P8, until `_write_story` takes `repo` | Write in the mount first; an id after `unknown`; the render drops an argument; sync under `flush.lock` |
| `c:stuck`, `:rounds`, `:run_ids`, `:cycles`, `:blind`, `:off` | The table; `S4R-verdicts-15`'s case; two clones, one minute, one suffix; two open cycles whose times contradict their kinds; row 4 | Count from run times; no clone part; sort by `opened` |
| `g:release` | `run_hook` with the gate guard's row: main passes, an implementer does not; the blocked twin first | The command out of `[callers].author` |

The breaks are data: `U/team_handoff_breaks.json` (`rewrite/tools/run_breaks.py`), its first
entries the last column, one at least for each new module and each hunk. The environment: the
template's and `../wave-3/ORDER.md` 6.4; one project at `pro j é/`; waits end at 20 s; no count
is pinned; children run with `-B`.

## 8. Order of work, and what the builder returns

**Before the start:** `team-records` `built`; this plan corrected for its names and for
`team-claims`' by `RR` T2, T3. **Owed before the unit lands:** the real story run; section 2's
three lines once `hub-run` is on the tree. Order, each with its tests: (1) `HO`, the rows: `h`;
(2) the command, the battery's entries, the corpus: `r`, `g`; (3) `MT`, `_minted`: `m`; (4) 3.4,
`cycles_open`: `c`; (5) the spec files, `rewrite/tools/spec_lint.py`. Once, through the queue:
this unit's files, section 2's held tests, the unit set of `ORDER.md` 1, the files that walk
`dispatch.commands()`; then `team-sync`'s, `TC`'s and `team-records`' breaks. Return: the
template's seven items; each hunk; the bytes; `mint`'s rules for a caller as built.

**Open questions.** None for the user; no probe. To the orchestrating session: `RR` T2 and T3
are read on `team-claims`' built tree at the cut (the battery's `SKIPPED` row; the two tests
that read M-HELD).
