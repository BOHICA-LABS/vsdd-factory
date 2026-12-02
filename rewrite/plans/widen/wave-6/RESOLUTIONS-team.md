# Resolutions: wave 6, the Team group

What was decided on `REVIEW-team.md` and written into the two plans (`team-delivery`,
`hand-commits`). The plans cite this file as `RT`. Section 1 is the findings, one line each.
Section 2 holds the readings both plans share (P1 to P7, each normative for the builder that
cites it). Section 3 is for `paths.txt` and the order. Section 4 is what the planning close must
carry to the fence, to other groups, to units of earlier waves and to the user. Section 5 holds
the texts moved out of the plans to keep them under their size (T1 to T4 of `team-delivery`, T5
to T8 of `hand-commits`); they are part of those plans, unchanged but where a finding of section
1 is named.

Only the two plans and this file could be written here. `ORDER.md`, `paths.txt`, the plans of
other groups and waves and the spec pages are corrected by the close from sections 3 and 4. Both
plans are under 28,000 bytes (`team-delivery` 27,984; `hand-commits` 27,970) and keep their
eight sections. Planned against the trunk `df1669a3`; what is said of a unit that is not on it
is that unit's promise.

Checked in the code at that commit before deciding: `S/surveys/__init__.py` (`Ctx`, a dataclass
without slots; `_load`, modules in name order; `run_survey`); `S/surveys/steps.py`
(`survey_done` replacing `ctx.measured`; `survey_answer`, `_head`; `checkpoint_assess`,
`checkpoint_decide`, `checkpoint_answer`, which answers `blocked` for an opened decision before
it reads `--outcome`); `S/surveys/outcome.py::assess` (the shape of a blocked row);
`S/unit_outcome.py` (a result a script makes itself is never stored: only a stored step of kind
`environment` opens that decision); `S/worktrees.py` (`target_head`, `_remote_head`, `_git`'s 60
seconds); `S/admission.py::admit` (its own `target_head`); `S/story_unit.py::build` (`head`,
`delivery`, the place before `_validate`); `G/gate_wave.py::_measure` and
`G/gate_release.py::_measure` (both hold `run`; the `pending` answer returns before `base`);
`D/deliver.py` (`record`, `_remembered`); `WF/story.js` (`flagItems`, `takeGreen`, the delivery
loop and its guard on `d.reviewed_sha`); the schemas `delivery-data` (every property required),
`closure-record`, `wave-gate-data`; `next/tools/check.py::relayed_outputs_require_every_property`
(a relayed output schema, `delivery-data` and `wave-gate-data` among them, has `required` equal
to its top-level properties); `TW/harness.mjs::validateValue` (a canned answer that lacks a
required key throws). Read beside them: `../wave-4/{wf-wave,wf-verify,team-claims,
release}.md` section 3, `../wave-3/survey-build.md` 3.1 to 3.5, `../wave-5/hub-run.md` 2 and
`../wave-5/RESOLUTIONS-hub.md` sections 3 and 5 (T1), the ledger entries `D33-5`, `D33-17`,
`D33-23`, `D33-27`, `D33-33`, `D33-34`, and `SP/topics/human-stops.md` ("the checkpoint maps the
stored result, not the script").

**What the planning close changed** (2026-12-02; `RESOLUTIONS.md`, and `ORDER.md`, which holds
over this file). Each unit is two keys, a plan each: `team-delivery-a` (part A) and
`team-delivery` (part B); `hand-commits-1` (part 1) and `hand-commits` (part 2). Wave 5's keys:
where this file says "`hub-run`'s second stage" it is the unit `hub-deliver`; `hand_off` and
`vsdd claim release` are `team-handoff`'s (its 3.1, 3.2), on part B's base; `S/verdicts.py` has
a third changer of `_rebuild`, `team-handoff`, and H3 is After it. Ruled since: `WF/verify.js`
is opened to B6, so `HC.PRESENTED` is `("story", "wave", "verify")` and HC-2 is not written;
B7's hunks and the one-line hunks of canned delivery answers are sanctioned; HC-4 is built by
`hand-commits` as H9 (the green gate's line: T6); part B is built as on a yes of T1's probe.
P2 and T6 are corrected below; section 3 is superseded by `ORDER.md` and `paths.txt`.

Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `FR` = `S/surveys`; `HC` = `S/handcommits.py`;
`RH` = `FR/row_hand_commits.py`; `BR`, `DV` = `D/{branch,deliver}.py`; `RTD`, `RTB` =
`FR/row_team_{delivery,blocks}.py`; `WT` = `S/worktrees.py`; `GW`, `GR` =
`G/gate_{wave,release}.py`; `SJ`, `WJ`, `VJ` = `WF/{story,wave,verify}.js`; `TC`, `WW`, `WV`,
`REL` = `../wave-4/{team-claims,wf-wave,wf-verify,release}.md`; `TDC` =
`SP/tables/team-delivery-checks.toml`. "A", "B" are `team-delivery`'s parts; "1", "2"
`hand-commits`'.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG6-team-1 | fixed | Two halves, each with one owner. The items (P2): `team-delivery` builds, in part B, the named statements of `WJ`'s `review(k)` (B5): each entry of `g.metrics.hand_commits` is an item `hand:<12>` given to the adversary with its patch, and the pass's `coverage_missing` is the items no reviewer record of the pass marks `checked`; `tw:hand` holds them, `T/lint/test_wave_workflow.py` goes with the script. The `history_` answers (P3): no script changes, because a script cannot open a decision; `hand-commits`' gate notes its refusal and its checkpoint row opens `blocked.<unit>` with the reason `environment`, on which the checkpoint answers `blocked` whatever `--outcome` says (`hg::rewritten`, `hr::history`). `hand-commits`' part 2 is cut After `team-delivery`'s part B, so `hw::wave` gives the real gate answer to the shipped `wave.js`: no cross test is needed. Carried: section 3's lines; section 4, item 3 |
| WG6-team-2 | fixed here; carried: canned delivery answers of other units | P2, P6. `hand_items` is a key of every answer of `story deliver`, `[]` but where `SJ` reviews next (`conflict`, `ci_failed`, `review_stale`): there it is `HC.unit_items(..., write=True)` at the story's head, set in `DV._remembered`. Two things are wider than the review asked. The key is on every exit and in `required`, because `check.py` holds a relayed schema to `required` equal to its properties: an optional key would fail that check. And it is set for all three states, because a delivery killed after its bring-in may answer `review_stale` at the next call. Two statements of `SJ` (B5): after the guard on `d.reviewed_sha` the answer's items replace the hand items of `flagItems`; `takeGreen` keeps every hand item when it takes the green result's flag items. `dl:items` and `tw:arrived` (C's push arrives at the delivery, the run converges in the same run, flag items on) hold them. HC-3 is gone from `hand-commits`. Carried: section 4, item 9 |
| WG6-team-3 | needs-a-person (the orchestrating session) | Both plans hold for either answer. `hand-commits` gives the verdict items only at the perimeters of `HC.PRESENTED` (`story`, `wave`; `verify` only when the script shows them), so the tool never asks for an item no script presents; the `history_` answers of `gate release` become `blocked`, `environment` by P3 with `verify.js` unedited. `team-delivery` plans B6, the same statements over `VJ`, only if the close opens the file. Without it the release perimeter's items are HC-2 (W7) and `D33-23` is `left-for-builder`. Carried: section 4, item 1, with a recommendation |
| WG6-team-4 | fixed | P4: the deadline is the attribute `ctx.remote_deadline` of the `Ctx` instance, never a key of `ctx.measured`; what T-BRANCH's row keeps for the row after `answer` is `ctx.team_arrivals`, kept the same way (the same defect, not in the review). `sv:budget` runs `survey wave`, whose `done` is the built-in one, as well as `survey story`; its break keeps the deadline in `ctx.measured` |
| WG6-team-5 | fixed here; carried: two hunks for `paths.txt`, one finding | P4. One fetch of the target a survey, inside the budget: the `answer` step's (B7, a keyword on `WT.target_head` and one statement of `survey_answer`, `team-delivery`'s part B). T-NOTICE's row makes no network call: it lists to the ref that fetch wrote and records `unreachable` where this survey did not fetch it. T-FRESH's sentence states the real sum (T2). `sv:budget` runs in `pr` mode with team use on. What stays outside the budget is written down as TD-2 (S3): admission's fetch for a story with no branch, and a gated stage the survey measures. Carried: section 3 (B7's two files); section 4, items 2 and 5 |
| WG6-team-6 | fixed | Part A is cut when the builder of `hub-run`'s second stage is done, from its built tree, which stands on `flags-lifecycle`; A1 to A5 are written onto its statements and pass `home`. The "keeps both" sentence is gone, `hub-run` is code in the cut table, and the hub case is a plain test (`dl:hub`, `sv:hub`) where a cross test was named |
| WG6-team-7 | fixed | P5: the `units` row is `FR/row_team_blocks.py`, which sorts before `row_team_claims`; `branch` and `held` stay in `row_team_delivery.py`. `sv:batch` works the review's case by hand: `stories_per_run` is 1, and the one story claimed is the one started |
| WG6-team-8 | fixed | P6: `hand-commits`' H7 declares `metrics.elsewhere` in `wave-gate-data`, with a fixture, at `team-delivery`'s word (its 3.6 says where it is declared) |
| WG6-team-9 | fixed | P1: one grammar, 40 or 64 lowercase hex, in both plans and as the `pattern` of `closure-record` |
| WG6-team-10 | fixed | `HC.unit_items(..., *, write=False)`. H4 runs only for a story with no `delivery.merged_sha`, and asks for the patches there: a delivered story, which is all a gate builds, costs no ancestry test and gets no file. `hi::unit` asserts that a gate call leaves no folder for a closed story |
| WG6-team-11 | fixed, by the review's second form; the first rejected | `hand-commits` D9: T-NOTICE's `unmeasured` cell states the window. A filter by trailer is not built: it would let a line of a commit message hide a commit from the report, a grant read from text anybody writes |
| WG6-team-12 | fixed | Part 1 is cut when `survey-build` is on the stack; `HC.target_branch`, `hl::ties` and the checkpoint row then stand on its code |
| WG6-team-13 | fixed | Both cut statements name `flags-jobs`, `hub-gates` and `hub-run`. In `GW`: B1 and B2 first, H1 After them (section 3) |
| WG6-team-14 | fixed | Folded into WG6-team-5: a ref this survey did not fetch is never `listed`; `SH` reports `unreachable` as `hand_unmeasured` |
| WG6-team-15 | fixed | `team-delivery` 3.4 and P5: `blocked = {kind: "environment", decision: "", open: true}`; the break `open` false is in `sv`'s row |
| WG6-team-16 | fixed | P6: `release.page`, an optional string, in the same edit of `closure-record` |
| WG6-team-17 | fixed here; carried: a question for `release`'s builder | P7 states the promise `hand-commits` codes against; `X/test_team_delivery__hand_commits.py` gains the leg (T7). Carried: section 4, item 4 |
| WG6-team-18 | fixed | `hand-commits` D7 cites `TD` D7; its header says it reads `team-delivery.md` as corrected, and its 3.2, 3.5 and section 4 were read again against 3.2 and 3.3 there |
| WG6-team-19 | needs-a-person (the user) | The design is the user's (`hand-commits`, question 2; HC-6). Until the answer the packet of a wave or a release at a hub holds one line saying that no perimeter reviews the members' hand commits (`hand-commits` 3.5, `hr::packet`), so it is no longer silent. Carried: section 4, item 6 |

## 2. Readings the two plans share

**P1. Ids and items.** A commit id is 40 or 64 lowercase hex,
`^[0-9a-f]{40}([0-9a-f]{24})?$`. `team-delivery` gives that `pattern` to each id of
`delivery.landed` and to `delivery.hand_commits[].commit` in `closure-record`; `HC` reads any
other value in a record as `unmeasured`. An item is `hand:` and the id's first 12 hex: `HC.ITEM
= re.compile(r"hand:[0-9a-f]{12}")`, `HC.item(commit)`; a script builds it as `'hand:' +
commit.slice(0, 12)` and tests it with `/^hand:[0-9a-f]{12}$/`. `HC.MORE = "hand:more"` is the
one item for the commits of a range beyond the 50 listed (`hand_more` over 0). No reviewer can
mark it, so such a range runs to the cap and opens `finding`; a person who has read the range
waives it by name (`waive-coverage item=hand:more`). An entry of `metrics.hand_commits` is
`{commit, author, subject, files, patch}` (`hand-commits` 3.1), `patch` the path of
`hand.<12>.patch`.

**P2. The items at each perimeter** (WG6-team-1, -2, -3). The tool's verdict (`hand-commits`,
H3) holds a pass open for each item that no counted reviewer of the pass marks `checked`. The
script of the perimeter gives the adversary each item and returns as the pass's
`coverage_missing` the items for which no reviewer record of the pass holds `{item, state:
"checked"}` in `data.coverage`: the same set by the same rule, or the script converges where
the tool does not. `converge()` already keeps a pass open on `coverage_missing` and reads a
waiver as `coverage:<subject>:<item>`.

| Perimeter | The items | Given to the reviewer by | The patch |
|---|---|---|---|
| Story | The entries of `delivery.hand_commits` that the head holds: `HC.unit_items(root, cycle, story, head, *, write=False) -> list[str]` | The survey: `u.review_items` (H4, a story not delivered). A delivery: the answer's `hand_items` where its `state` is `conflict`, `ci_failed` or `review_stale`. `SJ` holds both in `flagItems` | `hand.<12>.patch` in the story's evidence folder, the folder of its diff patch, written by `unit_items` with `write=True` |
| Wave | The listing before `W` at the gate's head; beyond 50, `HC.MORE` | `WJ`, from `g.metrics.hand_commits` and `g.metrics.hand_more` | The entry's `patch` |
| Release | The cycle's listing at the gate's head; `HC.MORE` | `VJ`, likewise (B6) | The entry's `patch` |

- **The delivery** (`team-delivery`, part B). `deliver.EMPTY` gains `"hand_items": []`, so
  every exit prints the key (the relay rule, P6). `DV._remembered` gains, last: for a result
  whose `state` is `conflict`, `ci_failed` or `review_stale`, `result["hand_items"] =
  HC.unit_items(root, <the story's cycle>, story, <the head of the story's worktree>,
  write=True)`, `HC` imported inside. These are the three states after which `SJ` runs its
  scoped loop; on every other path, and where the closure holds no hand commit (local mode
  always), the key is `[]`.
- **`SJ`** (`team-delivery`, part B). Added above `takeGreen`: `const isHand = (i) =>
  /^hand:[0-9a-f]{12}$/.test(i)`. Changed, in `takeGreen`: `flagItems =
  g.metrics.flags.review_items` becomes `flagItems = g.metrics.flags.review_items.filter((i) =>
  !isHand(i)).concat(flagItems.filter(isHand))`. Added, in the delivery loop directly after the
  guard on `d.reviewed_sha`: `if (Array.isArray(d.hand_items)) flagItems = flagItems.filter((i)
  => !isHand(i)).concat(d.hand_items.filter(isHand))`. The review prompt and `coverage_missing`
  already read `flagItems`, so nothing else changes.
- **`WJ`** (`team-delivery`, part B), in `review(k)`, on the path where the gate passed. Added:
  `hand`, one `{item, patch}` an entry of `(g.metrics || {}).hand_commits`. Changed: the
  adversary's task gains, when `hand` is not empty, "Hand commits to account for, each an item
  with its patch: `hand:<12>` at `<patch>`, ...". Changed: `coverage_missing: []` of the passed
  pass becomes the items of `hand` that no reviewer record of the pass marks `checked`, and
  `hand:more` when `g.metrics.hand_more > 0`. A failed round adds nothing, as in the tool.
- **`VJ`** (B6): the same three statements over the measured answer (`g`, else `b`), in place
  of "Account for each of: nothing."; the file is opened to this one hunk, with
  `T/lint/test_verify_workflow.py` and `WV`'s tests holding the rest.
- **`HC.PRESENTED`**: the workflows whose shipped script shows the items, `("story", "wave",
  "verify")`. For a
  workflow outside it `_hand_source` gives `[]`. `hw::presented` holds the tuple to the scripts:
  each of `SJ`, `WJ`, `VJ`, given a canned answer with one hand commit, names the item in a
  prompt exactly when its workflow is in the tuple.

**P3. A range that cannot be measured** (`hand-commits`; WG6-team-1, -3). For a listing that is
`rewritten` or `unmeasured`, `_hand` in `GW` and `GR` calls `HC.refuse(root, run, workflow,
subject, error)`, which writes `evidence_dir(root, "_hand")/refused.json` (`{schema: 1, at, run,
workflow, subject, error}`, one rename), and then raises the gate's `_Refused`. `RH` holds
`Row("checkpoint", "assess", "hand_history", _history)`: in a `wave` or `verify` checkpoint,
when `ctx.assessed["decision"]` is `None` and `HC.refused(root, ctx.run_id)` gives the error of
a record whose `run` is this run, it sets `ctx.assessed["decision"] = {kind: "blocked", unit,
detail: {id: "blocked.<unit>", reason: "environment", summary: <error>, detail: <error>}}`,
`unit` being `ctx.subject or ctx.frame.workflow`: the shape `FR/outcome.py::assess` gives a
blocked step. `checkpoint_decide` opens it; `checkpoint_answer` answers `blocked` for an opened
decision before it reads `--outcome`. So neither script changes: `WJ` ends through `--outcome
failed` and `VJ` through `usable()`, and both runs end `blocked` with the gate's message, its
remedy in it, as T-NOTICE asks. A record that is absent, unreadable or another run's opens
nothing. A row after `assess` that sets the decision has a precedent in `wf-release`'s
(`../wave-5/RESOLUTIONS-hub.md`, WG5-hub-10).

**P4. The one remote budget** (`team-delivery`; WG6-team-4, -5, -14).
- `BR.REMOTE_BUDGET = 20.0`. `BR.left(ctx) -> float`: `deadline = getattr(ctx,
  "remote_deadline", None)`; with `None` it sets `ctx.remote_deadline = monotonic() +
  REMOTE_BUDGET`; it returns `max(0.0, deadline - monotonic())`. The attribute is the `FR.Ctx`
  instance's own: `survey_done` replaces `ctx.measured` between the rows after `begin` and the
  `answer` step (`FR/steps.py` 278 at the base), so nothing a survey must keep is put there.
- The calls it bounds, in the order made: T-BRANCH's one listing and one fetch (`RTD.branch`,
  after `begin`); in `pr` mode the `answer` step's fetch of the target. Each gets
  `timeout=left(ctx)`; one that would get 0 is not made.
- **B7.** `WT.target_head(root, config, *, timeout=60)` and `WT._remote_head(root, branch, *,
  timeout=60)`: the keyword reaches the fetch's `_git`; with `timeout <= 0` `_remote_head`
  raises `WorktreeError("git", "no time left to fetch <branch>")` before any git call.
  `FR/steps.py`: `_head(root, timeout=60)` passes it on; in `survey_answer`, `output["head"] =
  _head(ctx.root)` becomes `output["head"] = _head(ctx.root, timeout=left(ctx))`, `left`
  imported inside from `vsdd.delivery.branch`. A fetch that fails, is cut or is not made leaves
  `head` `""`, as a failed fetch does at the base. Every other caller of `target_head` keeps 60.
- T-NOTICE's survey step makes no network call (`hand-commits` 3.5).
- Outside the budget, said in T-FRESH's sentence (T2) and written down as TD-2 (S3):
  `admission.admit` fetches the target for each story that has no branch yet
  (`S/admission.py` 123 at the base), and a frame's gated stage measured in the survey may fetch
  it (`G/planlib.py` 392); each should take the survey's head.
- `sv:budget`, by hand. `pr` mode, team use on, the budget 2 s, a git wrapper that sleeps 30 s
  in every `ls-remote` and in every fetch of a story branch or of the target, not in the sync's
  fetch of the state branch. No story asked: the target's fetch alone, cut at 2 s; `head` is
  `""`. One story, five stories: the listing is cut at 2 s, no fetch follows it and none of the
  target is made (nothing is left); every held story is `unread`, its unit blocked
  `environment`; the survey is back within 20 s. With no delay and the shipped budget: a
  listing, one fetch of the story branches and the target's fetch, three calls of the remote at
  most, however many stories are held (a count, not a time). Run for `survey story` and for
  `survey wave`.

**P5. T-BRANCH's rows in the survey** (`team-delivery`; WG6-team-7, -15).
- `RTD.branch` (`FR/row_team_delivery.py`; survey, after `begin`; after `TC`'s `claim` by module
  order) keeps `{story: Arrival}` in the attribute `ctx.team_arrivals` (P4's reason).
- `RTB.units` (`FR/row_team_blocks.py`; survey, after `answer`) writes the blocks. It is a
  module of its own because rows run in module-name order and `row_team_blocks` sorts before
  `row_team_claims`, whose `answer` row counts `limits.stories_per_run` over the units that
  `starts` (`TC` 3.3). Blocked: the closure's `adoption = {kind: "conflict", detail, at}`, the
  unit's `blocked = {kind: "conflict", decision: "", open: true}`. `unread`: `blocked = {kind:
  "environment", decision: "", open: true}`, no closure key. `open` is true in both: `starts(u)`
  and the scripts start any unit whose `blocked.open` is not true.
- `RTD.held` (checkpoint, after `answer`) is as planned.
- `sv:batch`, by hand. A wave of three: `A` held here, its branch `replaced` on the remote; `B`
  and `C` free; room for two. `TC`'s `claim` takes `B` (it counts `A` and `B`). After
  `RTB.units`, `TC`'s `answer` finds the first two units that start, `B` and `C`, of which `C` is
  not held here: `stories_per_run` is 1. The run starts `B` alone, and `B` is the one story
  claimed (T-WAVE). The break puts the row in `row_team_delivery.py`: the number is 2 and `C`
  starts unclaimed.

**P6. The schemas, one editor each** (WG6-team-8, -9, -16).
- `team-delivery`: `delivery-data`. Part A: `state` gains `queued`. Part B: `hand_items`, an
  array of strings of `HC.ITEM`'s pattern, a property and a member of `required`:
  `check.py::relayed_outputs_require_every_property` holds this schema to `required` equal to
  its properties, and the command prints every key on every exit. The harness refuses a canned
  answer that lacks a required key, so in the same part every canned delivery answer gains
  `hand_items: []`: in `TW/story*` and `TW/wave*` (this unit's by the fence: the builder
  `DELIVERY`, the default of `story_scenario.mjs` and the answers written in full in
  `story_{rest,resume,pr_note}.test.mjs`), and in whatever file a search of `T/` for
  `needs_person:` finds at the part's base (section 4, item 9). `closure-record`:
  `delivery.merged_by`, `delivery.landed`, `delivery.hand_commits`, `delivery.pushed`, and
  `release.page`, a string; all optional; ids by P1.
- `hand-commits` (H7): `gate-result` and `wave-gate-data`, under `metrics.properties`:
  `hand_commits` (an array of P1's entry, its five keys required, `commit` by P1's pattern),
  `hand_start` (string), `hand_more` (integer); in `wave-gate-data` also `elsewhere`, an array of
  `{story, holder, at}` (strings), at `team-delivery`'s word: `WJ` reads it, and the prelude
  carries the schema as a literal (`D33-5`). `status`: `hand_commits`, optional. No `required`
  list changes. Each with one valid and one invalid fixture.

**P7. What a release records** (WG6-team-17). `hand-commits` reads `release.commit` and each
`release.landed[i].commit` as commits on a target's first-parent line. The promise it codes
against, asked of `release`'s builder: `Landing.commit` is the commit the landing put at the
branch's head. In `pr` mode that is the host's merge commit (`RD.land` merges by
`host.merge(..., "merge", ...)`, so `R` itself is not on the first-parent line); in `local` mode
`R`, or the merge commit made in the integration worktree. With `R` recorded in `pr` mode
T-NOTICE lists every `pr` release's landing as a hand commit; the cross test's third leg (T7)
shows which was built.

## 3. For `paths.txt`, and the order

**`team-delivery`, own.** A: `D/{branch,adopt,team}.py`; `U/test_team_delivery_{deliver,
branch}.py`; `TW/team_delivery.test.mjs`; `U/team_delivery_breaks.json`; a valid fixture in
`U/fixtures/schemas/{delivery-data,closure-record}/`. B: `S/surveys/row_team_delivery.py`,
`S/surveys/row_team_blocks.py`; `U/test_team_delivery_{survey,wave,release}.py`. By the fence
(`ORDER.md` 1): `D/`, `G/release{,_land}.py`, `WF/{story,wave}.js`, `TW/{story,wave}*`,
`T/lint/test_{story,wave}_workflow.py`. `X/test_hub_run__team_delivery.py` is no longer written.

**`team-delivery`, hunks.**

| File (owner) | Hunk | Part; order |
|---|---|---|
| `D/{pr,deliver,remote,checks,governed}.py` (the fence) | A1 to A5 and the additions of the plan's section 2; `hand_items` in `deliver.EMPTY` and `DV._remembered`'s last statement (P2) | A, After `hub-run`'s second stage; the last two in B |
| `WF/story.js` (the fence) | The `queued` line; `isHand`, the `takeGreen` statement, the statement after the guard on `d.reviewed_sha` (P2) | A; B |
| `TW/story_scenario.mjs`, `TW/story_{rest,resume,pr_note}.test.mjs`, `TW/wave*` (the fence); any other file of `T/` that writes a delivery answer in full | `hand_items: []` in each canned delivery answer (P6) | B; the files outside the fence are section 4, item 9 |
| `WF/wave.js` (the fence) | B4 (the stop on `pending`); B5 (P2) | B, After `wf-wave` |
| `G/gate_wave.py` (`gate-wave`) | B1 `_settle`; B2 the `pending` answer; `_elsewhere` | B; after `flags-jobs`, `hub-gates`, `hub-run`; before `hand-commits`' H1 |
| `S/adoption.py` (`survey-upkeep`) | B3: `RULES["here"]` | B, After `team-claims` |
| `S/checkpoint.py` | TC-2: the first statement of `apply_assessment` | B, After `team-records` |
| `S/surveys/steps.py` (`survey-plan`) | B7: `_head`'s keyword; the `head` statement of `survey_answer` | B; new to `ORDER.md` 1.2 |
| `S/worktrees.py` | B7: `timeout=60` on `target_head` and `_remote_head`, in place of the T-NEVER hunk 1.2 names, which the plan's D9 does not need | B, After `survey-upkeep`, `hub-state`, `hub-run` |
| `WF/verify.js`, `T/lint/test_verify_workflow.py` (`wf-verify`) | B6, only if opened | B, After `wf-verify` |
| `G/release.py`, `G/release_land.py`; `D/host.py` | The `page` row of `PARTS`, `RD.page`, `host.release`; the M-HOST refusal goes | B, on a yes of the probe (T1) |
| `P/schemas/{delivery-data,closure-record}.schema.json`, their copies in `SP/schemas/` | P6 | A; `hand_items` in B |
| `T/doubles/gh/gh_double.py` | The rows `("release", "create")`, `("release", "view")` | B, after `co-tests-small` |
| `U/test_delivery_pr_flow.py`, `U/test_delivery_pr_update.py`; `release`'s test of the host release | The three named cases; `rl::host_release` | A; B |
| `TDC` (T-DELIVERY, T-BRANCH, T-NEVER, T-WAVE); `SP/topics/team-delivery.md`; `SP/tables/sync-checks.toml` (T-FRESH); `SP/packaging/proof-team.md` (23, 44); `SP/commands/{story-deliver,release}.md`, `SP/records/closure.md`, `SP/workflows/{story,wave}.md` (the Team use passages) | The plan's section 2 and T2 | A; B |

**`hand-commits`, own.** 1: `S/handcommits.py`, `S/surveys/row_hand_commits.py`,
`S/status_hand.py`; `U/hand_commits_project.py`, `U/hand_commits_oracle.py`;
`U/test_hand_commits_{list,rows}.py`; `T/lint/test_hand_commits_methods.py`;
`U/hand_commits_breaks.json`; the fixtures of
`U/fixtures/schemas/{gate-result,wave-gate-data,status}/`. 2:
`U/test_hand_commits_{gates,items}.py`; `TW/hand_commits.test.mjs`;
`X/test_team_delivery__hand_commits.py`, `X/test_flags_lifecycle__hand_commits.py`.

**`hand-commits`, hunks.**

| File (owner) | Hunk | Part; order |
|---|---|---|
| `G/gate_wave.py` | H1: the `hand` statement after `base = _wave_base(...)`; the two returns; `_hand`, `_hand_stamp` | 2; After `team-delivery`'s B1, B2 |
| `G/gate_release.py` | H2: likewise in `_measure` | 2; after `flags-jobs`, `hub-gates`, `hub-run` |
| `S/verdicts.py` | H3: the keyword `hand=None`; the statement in the pass loop; one argument in `_compute` | 2; After `flags-story` |
| `S/story_unit.py` | H4: one statement before `_validate(unit)` | 2; After `flags-story` |
| `G/release_files.py` (`release`) | H5: the row `("hand", "vsdd.state.handcommits:changelog"),` of `SECTIONS`; the function takes `repo=""` (`hub-run`'s rows) | 2; beside `flags-lifecycle`'s row |
| `S/status_report.py` (additive) | H6: `Section("hand", "vsdd.state.status_hand"),` | 1 |
| `P/schemas/{gate-result,wave-gate-data,status}.schema.json`, their copies in `SP/schemas/` | H7 (P6) | 1 |
| `P/methods/{review-story-diff,review-wave,review-system}.md` | H8: the section before `## Do not` (T6) | 1; in `review-story-diff` after `flags-duties`' section, whichever is cut second syncing onto the first |
| `TDC` (T-NOTICE, T-ITEMS, T-GAP); `SP/commands/{survey,gate-wave,gate-release}.md` | The plan's section 2 | 1; 2 |

**Rows for `ORDER.md` 1.2.** `GW`: `team-delivery` (B1, B2), then `hand-commits` (H1), both
after `flags-jobs` and the hub units. New rows: `FR/steps.py` and `S/worktrees.py`
(`team-delivery`, B7); `WF/verify.js` (`team-delivery`, B6), if opened. `wave-gate-data` has one
editor, `hand-commits`, which also declares `team-delivery`'s `elsewhere`.

**Needs inside the wave, for `ORDER.md` 6.**
- `team-delivery` B of `hand-commits` 1 (code, on its base): `HC.unit_items(root, cycle, story,
  head, *, write=False) -> list[str]`; `metrics.hand_commits`, `hand_more`, `elsewhere` declared
  in `wave-gate-data`.
- `team-delivery` B of `hand-commits` 2 (a promise, built After it): `gate wave` puts entries
  `{commit, patch}` in `metrics.hand_commits` and the count in `hand_more`; the verdict asks each
  item of P2. The test through both is `hand-commits`' `hw::wave`.
- `hand-commits` 1 of `team-delivery` (the name): `delivery.merged_by.how`, `delivery.landed`,
  `delivery.hand_commits` as `team-delivery` 3.2.
- `hand-commits` 2 of `team-delivery` B (code, below it): B1 and B2 in `GW`; the items in `SJ`
  and `WJ` (and `VJ`).

**The order of building.**
- `hand-commits` 1: when `survey-build` is on the stack, from its top. It shares no file with
  `team-delivery`.
- `team-delivery` A: when the builder of `hub-run`'s second stage is done, from its built tree.
  By `../wave-5/RESOLUTIONS-hub.md` 3 that stage is cut After `flags-lifecycle`, `release`,
  `flags-jobs`, `team-records`, `hub-gates` and `hub-state`, so its tree holds them and what
  they stand on (`team-claims`, `survey-build`, `survey-upkeep`, `flags-story`); the plan still
  names each unit part B needs, in case the close cuts `hub-run` otherwise.
- `team-delivery` B: when the builders of `release`, `wf-wave`, `flags-jobs`, `hub-gates`,
  `survey-upkeep` and `hand-commits` 1 (for B6, `wf-verify`) are done too, from a join of their
  built trees with part A below.
- `hand-commits` 2: After `team-delivery` B, with `flags-story` and `wf-verify` in the join. The
  close may build it beside part B from a join that holds part A; `hw::wave`, `::presented` and
  `::release` then skip, naming `team-delivery` and P2, until it is synced onto part B, and H1
  is synced onto B1 and B2.
- The real story run is owed before each of the four lands: all change story-path code, a
  workflow script or an agent file.

## 4. What the planning close must carry

1. **`WF/verify.js`** (WG6-team-3; the orchestrating session decides). Either open it to one
   named hunk, `team-delivery`'s B6 (P2: three statements of `review(k)`), with
   `T/lint/test_verify_workflow.py` and the scenario file as its workflow files, and tell the
   launch of `hand-commits`' part 2 that `HC.PRESENTED` holds `verify`; or leave it closed, in
   which case `PRESENTED` is `("story", "wave")`, a release whose range holds a hand commit
   converges without an item for it (the gate still lists it, writes its patch and the packet
   prints it), `D33-23` is recorded `left-for-builder` with HC-2 (W7), and a unit of wave 7 must
   be given `verify.js` for it. Recommended: open it. The statements are the ones
   `team-delivery` writes into `wave.js` in the same part, `wf-verify` is on that part's base,
   and without them scenario 34's twin at the release perimeter cannot be proved in 1.0.
2. **B7** (WG6-team-5). `S/surveys/steps.py` is closed in wave 6 and `S/worktrees.py` is open to
   `team-delivery` for another hunk: write section 3's two lines into `paths.txt`. Withheld,
   the survey's fetch of the target keeps its own 60 seconds, `D33-34` is `left-for-builder`
   ("Built here: 2 to 4, T-BRANCH's calls; remainder for S3: the target's fetch") and `sv:budget`
   bounds T-BRANCH's two calls alone. Granted, `team-delivery`'s own set gains
   `U/test_survey_plan_frame.py` and `U/test_worktrees.py`.
3. **`ORDER.md`.** Section 1's fence bullet: T-NOTICE's survey step is a row of
   `hand-commits`' and makes no fetch; the survey's fetch of the target is in `team-delivery`'s
   budget. 1.1, `team-delivery` of `hand-commits`: `HC.unit_items`. 1.2 and section 6: section
   3's rows and needs. The planning groups' "Across the groups": `WF/story.js` and `WF/wave.js`
   gain the `hand:` statements of P2 under the scenarios of `flags-duties` and the drivers of
   `proof-drivers`, which sync onto `team-delivery`'s part B; `lint-close` syncs onto
   `T/lint/test_{story,wave}_workflow.py` as they then stand (the scripts read
   `d.hand_items`, `g.metrics.hand_commits`, `g.metrics.hand_more` and `g.metrics.elsewhere`,
   each declared by P6).
4. **`release`'s builder** (WG6-team-17): which commit `Landing.commit` holds in `pr` mode (P7).
   If it is `R`, either `release` records the host's merge commit as well, or `hand-commits`
   3.2 must read a first-parent merge whose second parent is a recorded `R` as recorded: a
   change to T-NOTICE's `reads` cell, not made here.
5. **Findings the units write** (the ledger is the orchestrating session's). `team-delivery`:
   TD-1 (M4's open list: a host merge that lands several commits); TD-2 (S3: admission's and a
   measured gate's fetch of the target outside the survey's budget). `hand-commits`: HC-2 (W7:
   the items in `verify.js`, void if item 1 is a yes); HC-4 (G3: the green gate names no hand
   commit beside an inherited failure); HC-5 (G7: the change log's line in
   `commands/release.md`); HC-6 (G7, W12: the hub); HC-7 (S3: a survey's `head` in a hotfix
   cycle is the integration branch's, so in `pr` mode T-NOTICE's report is `unreachable` there).
   HC-1 and HC-3 are no longer written: `team-delivery` builds them.
6. **The user.** Hand commits at a hub (`hand-commits`, question 2; WG6-team-19): which
   perimeter reviews a member's hand commit, and where its item is shown. Until the answer the
   packet says that none does. And `team-delivery` D6, a judgement a person may overrule: a
   `queued` pull request is asked about again by the next delivery, not by the survey.
7. **Other units.** `hub-run`: `RF.SECTIONS` rows take `repo=""`
   (`../wave-5/RESOLUTIONS-hub.md` P9); `HC.changelog` takes the keyword and returns `[]` with
   it. `team-claims`: the property `hand_commits` of `survey.schema.json` stays its edit.
   `proof-team` (7): scenario 34 runs `wave.js` with a teammate's commit on the target; the
   `history_` scenarios end `blocked` with the decision `blocked.<W>`, reason `environment`.
8. **The probe** of `host.release` (T1) is still the orchestrating session's, before
   `team-delivery`'s part B is cut.
9. **Canned delivery answers outside the fence** (WG6-team-2). `hand_items` is a required key
   of `delivery-data` from `team-delivery`'s part B on (P6). A scenario or test of another unit
   that writes a delivery answer out in full, where it does not use `story_scenario.mjs`'s
   builder or default, fails the harness on that part's tree until it holds `hand_items: []`.
   The builder lists each such file in its return (a search of `T/` for `needs_person:`); the
   close sanctions those one-line hunks, or has each owner add the key at its sync. At the
   trunk only `TW/story*` writes one.

## 5. Texts moved out of the plans

T1 to T4 are `team-delivery`'s and use its abbreviations; T5 to T8 are `hand-commits`'.

**T1. The probe of the host's release page, and `host.release`'s two calls** (`team-delivery`
3.6, question 1). `host.release(run, repo, tag, title, notes_file)` runs (a) `gh release create
<tag> -R <slug> --verify-tag --title <t> --notes-file <f>`, then, whatever its exit, (b) `gh
release view <tag> -R <slug> --json url,tagName`. The probe, run by the orchestrating session
with `gh` logged in, on a scratch repository of github.com that holds the tag `v0.0.1-probe`:
(a) with `v0.0.1-probe`, the title `probe` and `notes.md`; (b) for that tag; (c) (a) again; (d)
(a) with the tag `v9.9.9-absent`. **Yes:** (a) exits 0; (b) prints the `tagName` and a `url`
beginning `https://`; (c) and (d) do not exit 0, (b) answers as before, `git ls-remote --tags`
shows no new tag: step 8 is built. **No**, any other answer: no step 8; M-HOST stays;
`rl:protected` runs with `release.github_release = false`; REL-5 is `not-fixed`.

**T2. Messages and spec sentences of `team-delivery`.** `dl:remedies`, `br:remedies` run each
remedy as the refused caller (`config set` on a pty).
- M-SYNC "the delivery's opening sync ended <state>: <error>. <sync.remedy>".
- M-MODE "team use is on and delivery.<key> is <value>. In your own terminal: vsdd config set
  delivery.<key> <pr, or required>".
- M-CLAIM "story <id> is not held by this clone (<name> <email>, <label>; or "no clone"): vsdd
  status".
- M-LANDED "<url> is merged as <sha12>, which <target> on <remote> does not hold: run the story
  again".
- M-BLOCKED "<branch>: <cause>: <sha12> by <author>, ... Nothing was merged or pushed. <remedy>,
  then run the story again", the remedy by cause: `diverged`, `drop`: `git -C .worktrees/<story>
  merge refs/remotes/<remote>/<branch>`; `replaced`: a person's `git -C .worktrees/<story> push
  --force-with-lease=refs/heads/<branch>:<R> <remote> HEAD:refs/heads/<branch>`; `unheld`: the
  pushing clone's `git push <remote> <branch>`; `unmeasured`: `git fetch --unshallow`.
- A bring-in's detail ends "Make the story pass on this head; never revert them."
- T-NEVER's `runs` (`d33-fix-2-C2-1`): "a story branch for which T-BRANCH's `runs` cell has the
  remote asked, and a target branch with an upstream; no listing decides it".
- T-BRANCH ends (`d33-fix-2-C2-4`): "the next survey measures where the `runs` cell has it look;
  a first push whose answer and fetch were both lost is measured at the branch's next push".
  T-BRANCH's `runs` also gains D3: one listing and one fetch for every held story, inside the
  budget; a story not read inside it is returned blocked `environment`.
- T-FRESH (`D33-34`), in place of the sentence that begins "The opening sync has the budget":
  "The opening sync has the budget of a sync inside a foreground command, which covers its wait
  for another sync of this clone as well as its network calls ([[command:sync]]); the claim
  that follows it has 30 seconds; and the survey's later calls of the remote, which are
  T-BRANCH's one listing and one fetch and, in `pr` mode, the fetch of the target branch, share
  20 seconds more ([[table:team-delivery-checks]]). Together these keep the survey inside the
  Bash tool's default limit ([[topic:long-commands]]). Outside that sum, each with the time
  limit of a network call: a story admitted in the survey that has no branch yet fetches the
  target branch again, and so may a gated stage the survey measures."

**T3. Facts about tools and worked examples of `team-delivery`.** Run in `mktemp -d`, git
2.50.1. F1, `git diff X M | git patch-id --stable`: a squash and a merge commit (`M^1..M`)
printed the story's own `base..head` id, `41f6a751...`, with the target moved in another file,
and `79c3fd45...`, as a rebase merge's `M~2..M`, with it moved inside the hunk's context. F2:
one `git ls-remote up <three refs>` listed the two present and fact 19's decoy; one `git fetch
up <refspecs>` moved each tracking ref, and failed whole with an absent branch.
By hand. T-BRANCH (`br:table`; `a`, `b` the holder's commits, `c` C's, `a'` a rebased copy), as
`P, L, R`: no `P`, no upstream: not asked; `a, a, a` and `a, a', a`: `same`; `a, a-b, a-b`:
`recorded`; `a, a, a-c`: forward, `[c]`; `a, a-b, a-c`: a merge, `[c]`; `a, a', a-c`:
`put_back`, `[c]`, `a` once; `a, a'-b, a-c`: `drop`; `a, a, x`: `replaced`; `P` not held, no
`R`: `unheld`. T-DELIVERY (`dl:outside`): the reviewed head or the covered id: adopted; one
line more, two landed commits, no verdict: `unreviewed`; `M` not in the target: refused.
`D33-34` (`sv:budget`): P4. T-WAVE's batch (`sv:batch`): P5.

**T4. WAVE 5 AS READ, `team-delivery`.** When the plan was written no group's resolutions of
wave 5 stood; the times are `ls -l`'s, 2026-12-02. Read since, for this correction:
`../wave-5/RESOLUTIONS-hub.md` (sections 3 and 5, T1), from which part A's cut and `home` are
taken.

| Here | Plan, section | Name taken | Integrated | Changes here if it changes |
|---|---|---|---|---|
| 1.4 row 7; 3.3 row 3; 3.5 | `team-records.md` 2, 3.4, 3.5 | `hand_off` sets `delivery.pushed`; `vsdd claim release <scope>`; `S/claims.py` keeps `state_of`, `read` | no, 00:05 | `sv:taken`'s setup; `TM`'s calls |
| 3.6 | `wf-release.md` 4 | `release.js` reads `{ok, error, state, version, tag}` | no, 00:08 | Nothing: no state is added |
| 2: A1 to A5; Not touched | `hub-run.md` 2, 3.6, with its group's T1; `flags-lifecycle.md` 2 | `home=None`, `deliver.home_of`, the statements of `D/` that pass the root to git; H2 in `PR.body`, H5 in `RF.SECTIONS` | T1 read; no, 00:17 | A1 to A5 are written onto them |

**T5. Facts about tools, `hand-commits`** (git 2.50.1, `mktemp -d`). After a base `A`, a
`--no-ff` story merge and a commit by Bob, `git log --first-parent --reverse -z
--format=%H%n%an%n%s A..HEAD` gives two entries, the merge and Bob's. `merge-base --is-ancestor`
exits 0, 1, and 128 for an unknown id and, in a `--depth 1` clone (`rev-parse
--is-shallow-repository`: `true`), for `A`; after `git fetch --unshallow`: `false`, 0
(`team-git-facts`, fact 8). After `checkout -B develop A`, a commit and `git merge <old head>`
it exits 0 again, and `<old head>..HEAD` lists the replacing commit and the merge. A patch:
commit, author, date and subject lines, then `git diff --no-color --no-ext-diff <c>^1 <c>`.

**T6. Messages, lines and the method section of `hand-commits`.** `hg::remedies` runs each
remedy and sees the gate list.
- M-SHALLOW `history_unmeasured: this clone is shallow, so <branch> cannot be measured from
  <start12>: run git fetch --unshallow, then the command again`.
- M-REWRITTEN `history_rewritten: <branch> at <head12> no longer holds <start12>, the head the
  last perimeter covered: run git merge <start> on <branch>, then the command again`.
- A failed gate result's line in `failures`: "hand commits in <start12>..<head12>: <12>
  (<author>), ...", cut at 400.
- The green gate's line (H9; `HC.failure_line`), second in a failed result's `failures`: "hand
  commits on this branch: <12> (<author>), ...", cut at 400.
- `SH.brief`: `("notes", "Hand commits: <n> on <branch> since <start12> (<Ann 2, Bob 1>)")`.
- A packet line: `- <12> <author>: <subject> (<wave or release>[; spec-gap.<unit>: <status>])`.
  At a hub, the one line: `hand commits of the members are listed by each member's gate and
  reviewed at no perimeter`.
- A change-log line: `- <subject> (<12>, by hand)`.
- The section, the same words in the three method files: "## Commits made by hand", then: "An
  item `hand:<12 hex>` names a commit that reached the branch outside the factory. Its patch is
  the path the task gives with the item, else the file `hand.<12 hex>.patch` in the folder of
  the diff patch. Read it against the contracts of the modules it touches and report each defect
  as a finding. Its `coverage` entry is `checked` only when you read the patch: `not_checkable`
  and `skipped` leave it open for a person. When the commit changes behaviour a contract fixes,
  or adds behaviour no contract covers, stop: `blocked`, kind `spec_gap`, naming the commit and
  the contract; no other stop of this method has that kind."

**T7. Worked examples and the cross test of `hand-commits`.** Each example is a case of its
test.
- What is a hand commit, from `TDC`'s head and T-NOTICE (`hl::examples`), as the count listed:
  a `--no-ff` delivery 0; a squash 0; a teammate's commit 1; a hand merge of three side commits
  1; a `pr` delivery whose `landed` holds its three ids 0, one id missing 1; `unreviewed` 1; a
  release commit and its recorded merge back 0; the commit at the start 0, the head 1; an empty
  range 0.
- The start (`hl::start`): a baseline at B: B; none, base b1 under b2: b1; W-01 closed with
  `done` rounds at s1, s2, the gate of W-02: s2; W-02 open with a `done` round, a survey: W-01's;
  no story: the head.
- T-ITEMS (`hi::verdict`): none: as the base; `checked`: converged; `not_checkable`, `skipped`,
  no entry: open, `coverage:<subject>:hand:<12>`; checked by the security reviewer alone:
  converged; checked in pass 1, absent in pass 2: open; a failed round: nothing added; 51
  commits: `hand:more` open with the 50 `checked`, converged once it is waived; a `verify`
  verdict while `verify` is outside `PRESENTED`: as the base.
- The oracle (`hl::differential`): 40 seeded histories on a real repository, each a mix of a
  `--no-ff` delivery, a squash, a hand commit, a hand merge, a release commit and an
  `unreviewed` adoption.
- `X/test_team_delivery__hand_commits.py`, four legs: after a real `pr` delivery the gate lists
  nothing; an `unreviewed` adoption is listed; after a default `pr` release through pull
  requests against a bare repository that declines direct pushes (the setup of `team-delivery`'s
  `rl:protected`) `HC.listing` lists nothing (P7); in `survey wave`, `pr` mode, five held
  stories and a remote that delays every call, the survey ends inside `BR.REMOTE_BUDGET`, `RH`
  made no call of the remote (the wrapper's count) and `noticed.json` says `unreachable`.

**T8. WAVE 5 AS READ, `hand-commits`.**

| Here | Plan, section | Name taken | Integrated | Changes if it changes |
|---|---|---|---|---|
| 3.5 `packet`; H5 | `flags-lifecycle.md` 2, H4, H5 | `detail["_kind"]`, `detail["_unit"]`; the row `("flags", ...)` | no (Dec 2 00:17) | the two key names |
| H5; 3.5 `changelog` | `hub-run.md` 2, with its group's P9 | Rows of `RF.SECTIONS` are `fn(root, cycle, *, repo="")` | read for this correction | the keyword |
| 1.3; `hw` | `wf-release.md` 1.3 | Nothing: `release.js` reads no hand commit | no (Dec 2 00:08) | - |
