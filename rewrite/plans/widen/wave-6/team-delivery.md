# Unit plan: `team-delivery` (wave 6; package M4; the second of the two cuts of the unit)

Brief `SP/packages/M4.md` (`SP` = `rewrite/spec`); `TDC` = `SP/tables/team-delivery-checks.toml`.
`team-delivery` was cut in two at the planning close of wave 6 (`O6` = `ORDER.md` here, section 4
and THE ORDER OF THE CUTS; its 9.1 has the map). `team-delivery-a.md` (`TDA`) built the delivery
on a team; **this part**, which keeps the unit's key, builds the survey's step, the wave, the
`hand:` items at the three perimeters and the release. Subsections 3.1 to 3.7, decisions D1 to D9
and the statements A1 to A5, B1 to B7 keep one numbering over the two files. **Base:** a join of
the built trees of `team-delivery-a`, `team-handoff`, `hand-commits-1`, `wf-wave` and `wf-verify`
(`O6`): on it these are **code**, read there; the plan was written against `df1669a3` (`GW`,
`S/{checkpoint,worktrees}.py`, `FR/steps.py`, `SJ`, the `gh` double) and against the promises of
`TC`, `REL`, `WW`, `WV` = `../wave-4/{team-claims,release,wf-wave,wf-verify}.md`; `SB`, `SU` =
`../wave-3/survey-{build,upkeep}.md`; `THO` = `../wave-5/team-handoff.md`; `HC1`, `HCP` =
`hand-commits-1.md`, `hand-commits.md` here. `RT` = `RESOLUTIONS-team.md` here: its P1 to P7 and
T1 to T4 are part of this plan, and `O6` holds over it. Paths as `../ORDER.md`; `FR` =
`S/surveys`; `PR`, `DV`, `BR`, `AD`, `TM` = `D/{pr,deliver,branch,adopt,team}.py`; `RTD`, `RTB` =
`FR/row_team_{delivery,blocks}.py`; `HC`, `WT` = `S/{handcommits,worktrees}.py`; `GW` =
`G/gate_wave.py`; `RL`, `RD` = `G/release{,_land}.py`; `SJ`, `WJ`, `VJ` =
`WF/{story,wave,verify}.js`. `P`, `L`, `R` and "X holds Y" as `TDA`. Tests: `sv`, `wv`, `rl` =
`U/test_team_delivery_{survey,wave,release}.py`; part A's `dl`, `br`, `tw`; `dl:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** T-BRANCH's survey step and the survey's fetch of the target in one
budget; adoption's rule `here`; TC-2; T-WAVE in `GW` and `WJ`; `hand_items` in every answer of
`story deliver`, and the `hand:` items as `SJ`, `WJ` and `VJ` show them (`RT` P2: what wave 7's
team proof calls HC-3, HC-1 and HC-2); REL-5 and the protected-branch scenario. The tests hold
T-NEVER.

**1.2 Already there** (the base). From part A: 3.1 to 3.3, 3.5, 3.7 of `TDA`; `BR.{bring_in,
left, asked, REMOTE_BUDGET}`, `remote.{heads, fetch_many}`, `TM.{refusal, lost}`; `dl`, `br`,
`tw`; `U/team_delivery_breaks.json`. From `hand-commits-1`: `HC.unit_items`; the keys
`metrics.{hand_commits, hand_start, hand_more, elsewhere}` declared in `wave-gate-data`.

**1.3 Left out, and to whom.** The gates' `metrics.hand_commits` and what the verdict asks of
T-ITEMS: `hand-commits` (part 2, cut After this part); meanwhile `tw:hand` and `tw:verify` can
the gate's answer, and that unit's `hw::wave`, `::release` run both. A `history_` refusal of a
gate: `hand-commits-1`'s checkpoint row; no script changes for it (3.6). Admission's fetch of
the target: TD-2 (S3). Which perimeter reviews a hand commit of a hub's member: the user's
(`O6` 9); meanwhile none, and the packet says so.

**1.4 Ordinary use.** No shell text is read: no corpus; no command is registered. As `TDA`:
`P/bin/vsdd`, a real job, the `gh` double, clones A and B and a pusher C; `tw` through the
harness. In brackets: `proof-team.md`'s scenario.

| # | Must work | Test |
|---|---|---|
| 4 | C's push to A's story branch is brought in by `survey story` under its id, with team use on and off; a changed frozen test fails green (35, 38) | `sv:arrived` |
| 7 | B takes S after A's `vsdd claim release story.S`: the branch at `P`, no upstream (29) | `sv:taken` |
| 8 | `local` mode, an unpushed branch, a local rebase: no listing, no fetch (23) | `sv:quiet` |
| 9 | Five pushed stories, `pr` mode, team on, a slow remote, `survey story` and `survey wave`: inside the budget; unread units `environment` | `sv:budget` |
| 10 | `gate wave`, a story B holds: `pending` with the holder, unmoved by `--settle`; `partial`, `next` `human` (33) | `wv:pending`, `tw:wave` |
| 11 | `checkpoint wave` after B took a unit: the others written, `partial`, exit 0 | `wv:lost` |
| 12 | A default `pr` release, a bare repository declining pushes to shared branches: the page; each branch by a pull request (39) | `rl:page`, `:protected` |
| 14 | The shipped `SJ`, C's push arriving at the delivery: the scoped loop names `hand:<12>`, only `checked` converges, merged in the same run (35) | `dl:items`, `tw:arrived` |
| 15 | The shipped `WJ`, and the shipped `VJ`, a gate answer with `metrics.hand_commits`: each item with its patch; one not `checked`, or `hand_more` 1, is in `coverage_missing` (34) | `tw:hand`, `tw:verify` |
| 16 | A wave of three, the first blocked by T-BRANCH, room for two: the one story claimed is the one started | `sv:batch` |

## 2. Files

**New.** `RTD`, `RTB`; `sv`, `wv`, `rl`. **Extended, part A's:** `dl` (`items`), `tw` (`wave`,
`arrived`, `hand`, `verify`), `U/team_delivery_breaks.json` (this part's rows). Shipped: the
rest of the unit's 38 KB, 9 bytes a stamped script; the builder returns the bytes.

**Story-path statements that change.** Each is held, unedited, by `U/test_story_ready.py` and
the test named, passing at the base. All else is added.

| # | File: statement | Becomes | Held by |
|---|---|---|---|
| B1 | `GW._settle`: `waiting = [...]`; `if any(one in delivered ...)` | no story of `_elsewhere` moves, nor one it depends on | `U/test_gate_wave_cli.py` |
| B2 | `GW._measure`: `error`, `metrics` of the `pending` answer | 3.6 | the same |
| B3 | `adoption.RULES["here"]` (`TC`'s tuple) | one rule, `none` | `SU`'s `ad::table` |
| B4 | `WJ`: the statements ending a run on `pending` (`WW` 3.5) | 3.6 | `WW`'s `pt::pending` |
| B5 | `WJ`, `review(k)`: the adversary's task; `coverage_missing: []` of the passed pass. `SJ`, `takeGreen`: the assignment of `flagItems` | `RT` P2 | `WW`'s `pt::clean`; `T/lint/test_{wave,story}_workflow.py` |
| B6 | `VJ`, `review(k)`: B5's two, over the measured answer (`g`, else `b`), in place of "Account for each of: nothing." | `RT` P2 | `WV`'s tests; `T/lint/test_verify_workflow.py` |
| B7 | `FR/steps.py::survey_answer`: `output["head"] = _head(ctx.root)` | `RT` P4 | `U/test_survey_plan_frame.py`, `U/test_worktrees.py` |

B1 and B2 stand after the hunks of `flags-jobs`, `hub-gates` and `hub-run` in `GW`, and before
`hand-commits`' H1, which is another statement. `VJ` and `T/lint/test_verify_workflow.py` are
opened to B6 as one named hunk; B7's two files are sanctioned hunks (`O6` 1.2).

**Added.** `checkpoint.apply_assessment`, first: `if TM.lost(root, cycle_id, story): return
False, None, []`. `GW._elsewhere(root, cycle, pending)`. `SJ`: `isHand`, `d.hand_items`;
`DV.EMPTY`, `DV._remembered`: `hand_items` (`RT` P2). `P/schemas/delivery-data`, with
`SP/schemas`: `hand_items`, a property and a member of `required` (`RT` P6). `WT.target_head`,
`WT._remote_head`, `FR/steps.py::_head`: `timeout=60` (`RT` P4). `RL.PARTS`: `("page",
"vsdd.gates.release_land:page"),` after `tag`'s row; `RD.page`; `host.release`; `RL`'s
statement that refuses with M-HOST goes (REL-5: built as on a yes of `RT` T1's probe; question 1).

**Landed tests that change:** `REL`'s `rl::host_release`. Each canned delivery answer gains
`hand_items: []` (`RT` P6): in `TW/story_scenario.mjs` (the builder `DELIVERY`, the default) and
the answers written in full in `TW/story_{rest,resume,pr_note}.test.mjs` and `TW/wave*`, after
the batch `co-tests-small`; and in any other file of `T/` on the base that writes a delivery
answer in full (a search for `needs_person:`; `TW/flag.test.mjs` where it stands): a one-line
hunk, sanctioned, each named in the return, no assertion changed. `T/doubles/gh/gh_double.py`, after `co-tests-small`: the rows
`("release", "create")`, `("release", "view")`.

**Generated,** by `tools/build.py`: the prelude's tables, every stamped script and toy,
`H/workflow-scripts.toml`.

**Spec files,** by sentence, after part A's: `TDC`, the rows T-BRANCH (`runs`: D3), T-NEVER and
T-WAVE (D4, D8, D9; `RT` T2); the survey's, the wave's and the release's passages of
`SP/topics/team-delivery.md`; `SP/tables/sync-checks.toml` (T-FRESH: `RT` T2);
`SP/packaging/proof-team.md` (23); the Team use passages of `SP/commands/release.md` (after
`release` and `hub-deliver`) and `SP/workflows/{story,wave}.md`.

**Not touched.** `D/{local,newfix,dependencies}.py`; `PR`; `S/{survey,route,unit_outcome}.py`;
`FR/units.py`; `G/release_files.py`; `G/gate_release.py`; `T/team/`; the prelude; `TW/*_scenario.mjs`
of other units. **Test support.** Part A's; `SB`'s, `REL`'s, `WW`'s and `WV`'s builders;
`TW/{wave,verify}_scenario.mjs`.

## 3. Interfaces this unit provides

**3.1 `vsdd story deliver`,** beyond `TDA` 3.1: every answer holds `hand_items` (`RT` P2), a
required key: the story's items (`HC.unit_items(..., write=True)` at the head of the story's
worktree) where `state` is `conflict`, `ci_failed` or `review_stale`, after which `SJ` reviews;
`[]` on every other path, and always in `local` mode.

**3.4 The survey's rows** (`RT` P5). `RTD.branch` (survey, after `begin`, so after `TC`'s
`claim`): the subject of a `story` run, else `FR.units.cycle_units(...)`, each `here` or, team
off, `none`; for those `asked`, by remote: `heads`, `fetch_many` of the listed, each with
`left(ctx)`, then `bring_in`; a failure or no time left: `unread`. It keeps each outcome in the
attribute `ctx.team_arrivals`. `RTB.units` (survey, after `answer`, before `TC`'s row there): a
blocked story's closure gets `adoption = {kind: "conflict", detail, at}`, its unit `blocked =
{kind: "conflict", decision: "", open: true}`; `unread`: `blocked = {kind: "environment",
decision: "", open: true}`, no key; in a `story` run either is `FR.Stop(detail)`. `RTD.held`
(checkpoint, after `answer`): a story of the run for which `TM.lost`: `status` is `partial`
unless `failed`.

**3.6 Scripts, the gate, the release.** `SJ`, `WJ`, `VJ`: the `hand:` items, the statements of
`RT` P2, word for word: the review's prompt names each `hand:<12>` with its patch, and the
pass's `coverage_missing` is the items no reviewer record of the pass marks `checked`, with
`hand:more` when `hand_more` is over 0. A gate `error` beginning `history_` changes no script:
`WJ` ends through `--outcome failed` and `VJ` through `usable()`, and the run ends `blocked`,
`environment` through `hand-commits-1`'s checkpoint row (`RT` P3), seen only through the real
`checkpoint`. `GW`: `pending` stays ids; `metrics.elsewhere` is `[{story, holder, at}]` from
`claims.read`, as the survey's, absent when empty, declared by `hand-commits-1`'s H7; `error`
names each holder. `WJ`: the stop's summary names them; when they cover `pending`, the returned
`next` is `{kind: "human", command: "", args: {reason, stories}}`. `host.release(run, repo,
tag, title, notes_file) -> str`: `RT` T1's call (a), then, whatever its exit, (b): the `url`,
else `HostError`. `RD.page(rel) -> Step`: done in `local` mode, with `release.github_release`
false, or with `release.page` in the closure; else the call (`Release <V>`, `RF.changelog`'s
section).

**Changed promises** (callers by `grep`): `story deliver` prints `hand_items` (`SJ`; every
canned answer); `gate wave`'s `metrics` (`WJ`); `WT.target_head`'s keyword, whose default is
today's. **To `hand-commits`, `flags-duties-b`, `proof-drivers`** (`O6` 6): the statements of
`RT` P2 in the three scripts; `HC.PRESENTED` is `("story", "wave", "verify")`.

## 4. Interfaces this unit needs

**At the base** (opened): `cycles.{closure_update, closure_find}`; `worktrees.{branch_name,
target_head, _remote_head}`; `deliver.{record, EMPTY, _remembered}`; `FR.{Row, Stop, Ctx}`,
`FR/steps.py::{survey_done, survey_answer, _head}`; part A's names (1.2).

**EARLY CUT.** Every row is code on the base.

| Unit (state) | Needed, by name | Fixed in | Redo if changed |
|---|---|---|---|
| `team-delivery-a` (6) | 1.2's names; the schemas as it left them | `TDA` 3 | 3.4; `hand_items` |
| `team-handoff` (5) | `HO.hand_off(root, cycle, story, *, strict=False) -> dict`, which sets `delivery.pushed`; `vsdd claim release <scope> [--cycle <id>]` | `THO` 3.1, 3.2 | `sv:taken`'s setup, `sv:batch` |
| `team-claims` (4) | `claims.{team_on, state_of, read}`; the survey's `elsewhere`; `RULES["here"]`; `starts`, the `answer` row; `U/_team_claims.py` | `TC` 3.1, 3.3, 2 (7) | B1 to B3; `sv` |
| `survey-build`, `survey-upkeep` (3) | The story as a frame; rows after `begin` and `answer`; `FR.units.cycle_units`; `checkpoint.apply_assessment`; a unit's `blocked`; `adoption.RULES`, the key `adoption` | `SB` 3.1 to 3.3; `SU` 3.4 | 3.4 |
| `release` (4) | `RL.PARTS`, its markers, `Step(done, wait, error)`, `Rel`, the M-HOST statement, `RF.changelog`, `release_cmd_project.make`. `Landing.commit` in `pr` mode (the host's merge commit, or `R`: read on its tree at this cut): `rl:protected` reads a landing's `commit` only as a commit its branch holds, true of both | `REL` 3.2 to 3.7; `RT` P7 | `RD.page`, `rl` |
| `wf-wave`, `wf-verify` (4) | `WJ`, its stop on `pending`, `review(k)`; `wave_scenario.mjs`; `VJ`'s `review(k)`, `verify_scenario.mjs` | `WW` 3.3 to 3.5; `WV` 3.4 | B4 to B6, `tw` |
| `flags-jobs` (4), `hub-gates`, `hub-run` (5) | `GW._measure`, `_settle` after their hunks | `O6` 1.2 | B1, B2 |
| `hand-commits-1` (6) | `HC.unit_items(root, cycle, story, head, *, write=False) -> list[str]`; `metrics.{hand_commits, hand_more, elsewhere}` in `wave-gate-data` | `HC1` 3.1, H7; `RT` P1, P2, P6 | `hand_items`; B5 |

**A promise, not code:** `hand-commits` (part 2, After this part): `gate wave` and `gate
release` put entries `{commit, author, subject, files, patch}` in `metrics.hand_commits` and
the overflow count in `hand_more` (`HCP` 3.3). `tw:hand` and `tw:verify` can that answer;
`HCP`'s `hw::wave` and `hw::release` give the real one to the shipped scripts.

**The cut:** when the builders of `team-delivery-a`, `team-handoff`, `hand-commits-1`,
`wf-wave`, `wf-verify`, `survey-upkeep`, `release`, `flags-jobs` and `hub-gates` are done, from
the join named above (`release`, `flags-jobs`, `hub-gates`, `hub-run` and the survey units
stand under `hub-deliver`'s tree, part A's base), with the batch `co-tests-small` on it. The
cut does not wait for the probe of REL-5.

**One home.** Read, not retyped: the item's form and `unit_items` (`HC`); `left`, `asked`
(`BR`); `sync.remedy`. **Facts about tools:** `RT` T3. **WAVE 5 AS READ:** `RT` T4, as the
close corrected it.

## 5. Design decisions

- **D1.** Commits that arrive during a delivery answer `conflict` (`TDA`); the scoped loop
  reviews them as `hand_items`.
- **D3.** One listing and one fetch for every held story, and the survey's fetch of the
  target, share 20 s; T-NOTICE makes no call (`RT` P4). 60 + 30 + 20 stay inside the Bash
  limit (T-FRESH); TD-2 is outside it.
- **D4.** The step runs before admission, which sees the head it left; its block reaches the
  unit after `answer`, since `SU`'s call empties `adoption`, and before `TC` counts the batch.
  `RULES["here"]` decides nothing.
- **D8.** TC-2 asks the claim before any write: the store's refusal would follow an opened
  decision. `ok` true; `TC`'s `claim_lost` line reports it.
- **D9.** T-WAVE's `next` is the run's; the route still names `wave`: the next run looks.
  `WT` runs no rebase, amend, revert or forced push: T-NEVER gives it no statement.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| The listing or fetch fails, times out, or has no time left | `unread`, never "nothing arrived" | `sv:budget` |
| The target's fetch fails, is cut, or has no time left | `head` `""`, as at the base | `sv:budget` |
| A gate answer whose `metrics.hand_commits` is absent, no list, or holds an entry with no `commit` | No item of it; the pass as at the base | `tw:hand` |
| `gh release view` with no `url` or another `tagName` | The part's `error` | `rl:blind` |

No broad `except` is added.

**5.2 Kill points and shared state.** `RD.page`: the page, then the closure; a second call
finds the page. The survey's rows write through `bring_in` (`TDA` 5.2) and `closure_update`;
`ctx.team_arrivals` and `ctx.remote_deadline` are attributes of one survey's `Ctx`.

**5.3 Destructive actions.** None beyond `TDA` 5.3, reached here from the survey.

**5.4 Text the unit reads but does not control.** Closed. `gh release view`: `tagName` equal,
`url` beginning `https://`. A reviewer's `coverage` in the scripts: `{item, state}` by equality.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `D33-17` | 5, T-BRANCH in the survey (`sv`); 1 to 4 and the table are part A's | `fixed`; the readers: `hand-commits` |
| `D33-34` | 1 one listing, one fetch and the target's fetch in one budget (B7); 2 `environment`, `open` true; 3 T-BRANCH, T-FRESH; 4 five stories (`sv:budget`) | `fixed` |
| `d33-fix-2-C2-1` | T-NEVER's `runs` (`RT` T2); 23 gains a local delivery that rebases (`sv:quiet`) | `fixed` |

By name: `D33-23` part 3, the scripts' side at the story, the wave and the release (`tw:arrived`,
`:hand`, `:verify`; `hand-commits` records the id); `D33-26` part 3 (B3, `sv:taken`); `D33-27`
part 5's scenario (`rl:protected`), recorded when `release` has closed; REL-5 (`rl:page`;
`not-fixed` after a no); TC-2 (`wv:lost`): `claim_not_held` is met in
`checkpoint.apply_assessment`, at its `closure_update` (`TC` 2, hunk 1, and 1.3; no plan of
wave 5 fixes another place). Written here: TD-2 (S3; `RT` P4): admission's fetch of the target.

## 7. Tests

By hand, each example a case of its test: `D33-34` (`sv:budget`) and T-WAVE's batch
(`sv:batch`), `RT` P4, P5.

| Test | Proves | Break |
|---|---|---|
| `sv:arrived`, `:taken`, `:quiet`, `:budget`, `:hub`, `:units`, `:batch` | Rows 4, 7 to 9, 16, the real survey under a git wrapper that counts calls; 3.4 | List an unpushed branch; a fetch a story; drop the block; the deadline in `ctx.measured`; `units` in `RTD`; `open` false |
| `wv:pending`, `:shape`, `:lost`, `tw:wave` | Rows 10, 11; `elsewhere` as the survey's; team off: the base's bytes | Move a held story; write the lost unit |
| `dl:items`, `tw:arrived`, `:hand`, `:verify` | Rows 14, 15: the real answer names the item, its patch written; `RT` P2's statements in the three shipped scripts, flag items on | Drop `hand_items`; let `takeGreen` replace them; return `coverage_missing: []` in `WJ`, in `VJ` |
| `rl:page`, `:blind`, `:protected` | Row 12, the real `vsdd release`; the `update` hook saw no push to a shared branch | Create twice; push the target |

The breaks are data: this part's rows of `U/team_delivery_breaks.json`, first the last column,
one at least for each of B1 to B7 and each new module. The environment: as `TDA`.

## 8. Order of work, and what the builder returns

(6) `RTD`, `RTB`, B3, B7, the checkpoint: `sv`, `wv:lost`; (7) `GW`, `WJ`, `VJ`, the items
(`DV`, `SJ`, B5, B6), every canned delivery answer: `wv`, `dl:items`, `tw`; (8) `host.release`,
`RD.page`, the double: `rl`; (9) the spec files, `spec_lint.py`; the breaks. Once, through the
queue: this unit's and part A's files, section 2's held tests, the unit set of `O6` 1, and
`node --test` over every `TW/*.test.mjs` on the base that runs `story.js`, `wave.js` or
`verify.js` (`flag.test.mjs` among them where it stands);
`delivery-pr`'s, `wf-wave`'s and `wf-verify`'s tables of breaks. The real story run is owed
before the part lands. Return: the template's seven items; each hunk, the one-line hunks of
the canned answers by file; the bytes.

**Open questions.**
1. **A probe, the orchestrating session's, on the user's word** (it writes on a host): `RT`
   T1. The part is built as on a yes. A no is a light round after the probe: the `page` row,
   `RD.page` and `host.release` go, M-HOST stays, `rl:protected` runs with
   `release.github_release = false`, REL-5 is `not-fixed`.
2. For the user, nothing waits.
