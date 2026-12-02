# Seam review of wave 6, group Team

Units: `team-delivery` and `hand-commits`, both of package M4. I read both plans in `wave-6/` in full.
Beside them I read `../SHARED-FILES.md`, `../ORDER.md` sections 1, 4 and 6, and `wave-6/ORDER.md` in
full (section 1, 1.1, 1.2, 3 and the planning-groups row for Team). `wave-6/paths.txt` is not written
yet, so "inside another unit's lines" is judged against the Owns column of `../ORDER.md` 4, the fence of
`wave-6/ORDER.md` 1 and its table 1.2.

For the promises both plans take I read: `../wave-3/survey-build.md` 2 and 3 and `survey-upkeep.md` 3.4;
`../wave-4/team-claims.md` 2 and 3, `release.md` 3, `wf-wave.md` 3; `../wave-5/hub-run.md` 2 and
`team-records.md` 3.4 and 3.5. Of the spec: `tables/team-delivery-checks.toml` (all seven rows),
`packages/M4.md`, T-FRESH and T-RELEASE, the Team use passage of `commands/survey.md`, and item 37 of
`topics/platform-proven-2.md`. Of the ledger: `D33-5`, `D33-17`, `D33-23`, `D33-26`, `D33-27`,
`D33-34`, `d33-fix-2-C2-1`, `d33-fix-2-C2-2`, `d33-fix-2-C2-4`, `WB-delivery-pr-3`.

I read the code at `df1669a3` (`git show df1669a3:<path>`): `S/surveys/__init__.py` (the step tables,
`_load` in name order, `run_survey`, `run_checkpoint`), `S/surveys/steps.py` (`survey_done`,
`survey_answer`, `_head`), `S/surveys/row_team_sync.py`, `S/surveys/packet.py` (`_SECTIONS`),
`S/worktrees.py` (`target_head`, `_remote_head`, `_git`), `S/admission.py::admit`,
`S/checkpoint.py::_status`, `S/story_unit.py::build` and its callers, `S/verdicts.py` (`_rebuild`'s
pass loop, `_measured_review`, `_compute`), `S/preflight.py`, `S/sync.py::REASONS`, `S/remotes.py`,
`G/gate_wave.py` (`result`, `_measure`, `_finish`, `_settle`, `_pending`), `G/gate_release.py`
(`_measure`, `_target`, `_base_of`), `G/baseline.py` (`load`, `BaselineError`), `D/pr.py` (A1 to A5's
functions, `_rebase_kept`, `_closure_delivery`), `D/remote.py`, `D/checks.py` (`pr_strategy`,
`review_state_pr`, `delivery_mode`), `D/deliver.py` (`merged_answer`, `record`, `EMPTY`),
`D/host.py::merge`, `D/local.py::merge_story`, `WF/story.js` (the review loop, `takeGreen`, the
delivery loop, `end`), the prelude's `relay` and `emptyOf`, and the schemas `wave-gate-data`,
`gate-result`, `delivery-data`, `closure-record`, `story-unit`.

## What fits

- **The closure keys.** `team-delivery` 3.2 writes `delivery.merged_by = {person, clone, how}`,
  `delivery.landed` and `delivery.hand_commits = [{commit, author}]`; `hand-commits` 3.1 and 3.2 read
  exactly those, with the same absent-key rule (`landed` absent reads `[merged_sha]`; a closure whose
  `how` is `unreviewed` is left out). Nobody else writes them; `hand-commits` writes no `delivery` key.
- **One writer of a story's hand patches.** `team-delivery` D7 drops T-BRANCH's "writes the patch of
  each"; `hand-commits` writes `hand.<12>.patch` in `unit_items` and in the gates. Agreed both ways.
- **`TDC` by row.** `team-delivery`: T-DELIVERY, T-BRANCH, T-NEVER, T-WAVE (and T-FRESH); `hand-commits`:
  T-NOTICE, T-ITEMS, T-GAP. No row is edited by both.
- **Schemas, one editor each.** `team-delivery`: `delivery-data`, `closure-record`; `hand-commits`:
  `gate-result`, `wave-gate-data`, `status`. Disjoint, with disjoint fixture folders.
- **`gate_wave.py`.** B1 (`_settle`), B2 (the `pending` answer) and H1 (after `base = _wave_base(...)`,
  and the two returns) are different statements with unchanged lines between them; `gate_release.py`
  is `hand-commits`' alone. `BR.left` is provided under the name `hand-commits` imports.
- **Cross tests.** `X/test_team_delivery__hand_commits.py` (consumer `hand-commits`) and
  `X/test_hub_run__team_delivery.py` are named, each skipping with its promise.
- Every base name both plans cite exists at `df1669a3` in the form quoted (`preflight.run`,
  `remotes.branch_remote`, `baseline.load`, `sync.REASONS` holding `deliver`, `checks.delivery_mode`,
  `gatelib.capped_failures`, `sync_combine.changed_between`, `project.path_class`, the `pr.py`
  functions of A1 to A5, `_rebase_kept`'s reading of `delivery.hand_commits`). Squash and `merge` are
  the only `pr` strategies (`checks.pr_strategy`) and local mode merges `--squash` or `--no-ff`, so
  the tool puts one commit on the first-parent line, which `landed = [merged_sha]` matches.

## Findings

### WG6-team-1 (blocker): no unit presents the `hand:` items at the wave perimeter

Plans: `hand-commits` (1.3 HC-1, H1, H3), `team-delivery` (D1, B4, 1.3).

`hand-commits` makes the wave's tool verdict open while a `hand:<12>` item of the wave's range is not
`checked` (H3, `_hand_source` for `wave`), and makes `gate wave` answer `ok` false with
`history_rewritten:` or `history_unmeasured:` (H1). Only `WF/wave.js` can give those items to the
adversary, and `wave-6/ORDER.md` 1 gives that file to `team-delivery`, whose plan adds only the stop
on `pending` (B4) and says the scripts gain no prompt (D1); its 1.3 hands T-ITEMS to `hand-commits`.
`hand-commits` 1.3 hands the script's side back to `team-delivery` and records it as HC-1, "NOT promised
by any plan". Each plan points at the other.

Put together: `wave.js`'s `review(k)` returns `coverage_missing: []` (`wf-wave.md` 3.5), so the script
converges, while the tool's verdict does not; the wave checkpoint closes only on a converged tool
verdict (`survey-build.md` 3.2), so every wave whose range holds one hand commit answers M2 run after
run until a person takes the cap's `finding`. That holds with team use on or off: any commit on the
integration branch, with an upstream, that no delivery recorded. The `history_*` answers reach
`wave.js` as "the gate's `ok` false" and end the run `failed` (`wf-wave.md` 3.3), where T-NOTICE says
"The unit is blocked with the reason `environment`, and a person decides"; failed runs count toward
`stuck`. `D33-23` part 3 and `proof-team` scenario 34 cannot pass.

**Resolution.** Give the hunk to the script's owner. In `team-delivery`'s part B, which is cut on the
join anyway, add named statements in `wave.js`: in `review(k)`, for each entry of
`g.metrics.hand_commits`, `hand:<first 12 hex>` with its `patch` joins the adversary's items to account
for; the pass's `coverage_missing` is the items no record of the pass marks `checked`; a gate answer
whose `error` begins `history_` ends the run `blocked` with the unit blocked `environment`, not
`failed`. `team-delivery` then consumes `hand-commits` 3.1 and 3.3 (`ITEM`, the entry's five keys,
the two codes) as a promise, with a cross test `X/test_hand_commits__team_delivery.py`, and holds
`T/lint/test_wave_workflow.py`. `hand-commits`' `hw::wave` stops skipping on it. The close writes the
need into `wave-6/ORDER.md` 6 and the hunk into `paths.txt`.

### WG6-team-2 (major): hand commits that arrive during a delivery never reach the story's review

Plans: `team-delivery` (D1, 3.1 `conflict` row, A2), `hand-commits` (H3, H4, 1.3 HC-3).

`team-delivery` D1 answers `conflict` when commits arrive during a delivery, so `story.js` repairs,
measures green and runs the scoped loop (`story.js` 4619 to 4650 at the base). That loop names
`items.concat(flagItems)`, and `flagItems` is `u.review_items`, built by the survey (4419). The
arrived commits enter `delivery.hand_commits` in the delivery, after the survey, and `hand-commits`
writes their items and patches only in `story_unit.build` (H4), at the next survey. The tool's story
verdict, though, gains them at once: `_hand_source` for `story` reads the closure's `hand_commits`
that the head holds (H3). The script converges without them; `story deliver` then finds no covering
verdict (`checks.review_state_pr` reads `verdicts.covering`), answers `review_stale`, and the run
spends its delivery rounds and ends `blocked`. T-ITEMS places these items "in the loop that reviews
the commits a story's hand commits arrived with", which is this loop.

The second half is HC-3: `takeGreen` replaces `flagItems` with the green result's
`metrics.flags.review_items` (4427), so with flags on, every green taken in a review or repair drops the
unit's `hand:` items as well. `story.js` is `team-delivery`'s file; neither plan changes this.

**Resolution.** In `team-delivery`'s plan: the `conflict` answer of a bring-in carries the `hand:`
items of the closure's `hand_commits` that its `reviewed_sha` holds, from `HC.unit_items` (which writes
their patches), imported inside; `delivery-data` declares the key (this unit is its editor). Two named
statements in `story.js`: after a `conflict`, those items join `flagItems`; `takeGreen` keeps every
`hand:` item when it takes the green result's flag items. Held by `T/lint/test_story_workflow.py` and
`U/test_story_ready.py`; a `tw` case where C's push arrives at the delivery and converges in the same
run. `hand-commits` drops HC-3 from its 1.3 and its `hi::meanwhile` row for it.

### WG6-team-3 (major): the release perimeter cannot converge with a hand commit, and no unit is named

Plans: `hand-commits` (H3 `verify`, 1.3 HC-2, open question 2).

H3 makes the `verify` verdict open for each hand commit since the last closed wave. `WF/verify.js` is
closed to all in wave 6 (`wave-6/ORDER.md` 1) and no unit of wave 7 is given it. Once `hand-commits`
lands, a release whose range holds a hand commit stops at the cap for a person in every project with
an upstream, team use on or off, and the `history_*` answers of `gate release` reach `verify.js` as a
failed gate. This is a behaviour change on the ordinary release path with no owner for its other half.

**Resolution.** The orchestrating session decides before the planning close: either open `verify.js`
to one named hunk in wave 6, given to `team-delivery` with the same statements as WG6-team-1 (the
items of `g.metrics.hand_commits` of `gate release`, the `history_` stop), or move H3's `verify` leg
and `hw::release` to the unit that will own `verify.js`, recording the release perimeter's items as
not built. Do not leave the tool requiring items no script can present.

### WG6-team-4 (major): the one remote budget is reset between T-BRANCH and T-NOTICE

Plans: `team-delivery` (3.3 `left`, D3), `hand-commits` (3.5 `RH`).

`BR.left(ctx)` keeps the deadline in `ctx.measured.setdefault("remote_deadline", ...)`. The
`branch` row runs after `begin`; T-NOTICE's row runs after `answer`. Between them, the built-in
`survey_done` replaces the whole dict: `ctx.measured = measured` (`S/surveys/steps.py` 278 at the
base). In every frame that uses the built-in `done` (`wave`, `verify`, `release`, `maintain`, and the
others), T-NOTICE's `left(ctx)` finds no deadline and starts a fresh 20 seconds. The calls get 40
seconds, not 20, and nothing reports it. `sv:budget` and the cross test would not see it if they run
`survey story`, whose frame replaces `done`.

**Resolution.** `left(ctx)` keeps the deadline where no step replaces it (an attribute of its own on
the `Ctx` instance, which is a dataclass without slots, or a key the frame's owner promises to keep),
and says so in 3.3. The cross test `X/test_team_delivery__hand_commits.py` runs `survey wave` (the
built-in `done`) with both rows against a remote that delays every call, and asserts the two rows end
inside 20 seconds together.

### WG6-team-5 (major): D3's sum leaves out the survey's own target fetches, so `D33-34` is not resolved

Plans: `team-delivery` (D3, 1.4 row 9, `sv:budget`, finding `D33-34`), `hand-commits` (3.5 `RH`).

D3 says the sync (60), the claim (30) and the shared 20 seconds stay inside the Bash limit. The survey
already makes another network call in `pr` mode: `survey_answer` prints `head` through
`_head` → `worktrees.target_head` → `_remote_head`, a `git fetch` with `_git`'s 60-second timeout
(`steps.py` 297 and 675; `worktrees.py` 51 and 135 to 179). Admission fetches again for a story with
no branch (`admission.py` 123). Team use requires `pr` mode (M-MODE), so on a team the survey can take
60 + 30 + 60 + 20 seconds and more. `D33-34`'s own problem names "in `pr` mode the fetch of the target
branch (T-NOTICE)" as one of the unbounded calls; D3 bounds instead the new fetch `RH` adds, which
fetches the same branch the answer step fetched a moment before. `sv:budget` as written (a remote whose
`uploadpack` sleeps 30 seconds, "back within 20 s") fails in `pr` mode on the answer's fetch.

**Resolution.** One target fetch per survey, inside the budget: the answer step's fetch takes
`timeout=BR.left(ctx)` (a named hunk for the owner of `FR/steps.py`, or `team-delivery` asks it), and
`RH` makes no fetch of its own but lists to the tracking ref that fetch wrote, recording `unreachable`
when it failed or was skipped. T-FRESH's corrected sentence states the real sum. `sv:budget` runs in
`pr` mode with team use on. If the close keeps `RH`'s fetch instead, `RH` names the function it calls:
`D/remote.fetch(ctx, remote, branch, timeout=BR.left(ctx))`, the one `+` refspec (finding D33-33).

### WG6-team-6 (major): `team-delivery`'s part A cannot be cut "now"

Plans: `team-delivery` (4, "The earliest cut"; 2, A1 to A5).

Part A changes statements of `D/pr.py`, `D/deliver.py`, `D/remote.py`, `D/checks.py` and
`D/governed.py`. `hub-run` (wave 5, not built) gives every git-running function of `D/` `home=None`
and changes "the statements `RH` T1 lists", in `pr.py` after `flags-lifecycle`'s H2 (`hub-run.md` 2);
`team-delivery`'s own shared-files list says `hub-run` adds `home=` to the statements of A1 to A5.
`wave-6/ORDER.md` 1.1 has `team-delivery` edit `D/` after `hub-run`, `flags-lifecycle` and
`team-records`, and the story-path rule allows no statement changed by two units unless the second is
cut After the first. "Owed at the meeting with `hub-run`: a statement of A1 to A5 both change keeps
both" is a merge of one statement by two units, which the rule forbids.

**Resolution.** Part A's earliest cut is the join of the built `flags-lifecycle` and `hub-run` (and
`team-records` where it touches `D/`), with A1 to A5 written onto their statements; or the plan shows,
statement by statement against `hub-run.md`'s T1, that A1 to A5 are not among them. Drop the
"keeps both" sentence.

### WG6-team-7 (minor): T-BRANCH's block reaches the units after the claim batch is counted

Plans: `team-delivery` (3.4 `units` row); promise `team-claims.md` 3.3.

Rows run in module name order, so after `answer` the order is `row_hand_commits`, `row_team_claims`,
`row_team_delivery`. `team-claims`' `answer` row sets `limits.stories_per_run` from `starts(u)`
(not `blocked.open`), and its `claim` row has already taken the batch's free stories. Then the `units`
row blocks a unit (`conflict` or `environment`). `wave.js` starts `s.units.filter(starts)` with that
number, which reaches one unit past the claimed batch and leaves the blocked one claimed: T-WAVE's
"it claims no story the run will not start" and `team-claims`' promise to the workflows group both
break.

**Resolution.** The block is decided by the `branch` row (after `begin`); put the `units` row in a
module that sorts before `row_team_claims` (for example `row_team_blocks.py`), still after `answer`,
reading what `branch` left on `ctx`; keep `branch` and `held` in `row_team_delivery.py`. A test: a
wave of three, the first blocked by T-BRANCH, two runs fitting: the batch's claims are the two the run
starts.

### WG6-team-8 (minor): `metrics.elsewhere` is read by a script and declared nowhere

Plans: `team-delivery` (3.6, B2, B4), `hand-commits` (H7).

`hand-commits` is this wave's one editor of `wave-gate-data` and declares only `hand_commits`,
`hand_start` and `hand_more` under `metrics`. `team-delivery` adds `metrics.elsewhere` to the `pending`
answer, and `wave.js` decides its `next` of kind `human` on it. `metrics` stays open, so it validates
(platform item 37), but `D33-5` holds that an undeclared field is not part of the contract a script may
read, and the prelude carries the schema as a literal.

**Resolution.** H7 also declares `metrics.elsewhere` (an array of `{story, holder, at}`, optional), with
a valid fixture, at `team-delivery`'s word; or B2 states why it stays undeclared.

### WG6-team-9 (minor): the id grammar of `delivery.landed` differs

Plans: `team-delivery` (3.2: "40 hex"), `hand-commits` (5.1, 5.4: "40 or 64 lowercase hex", anything
else `unmeasured`).

If `team-delivery`'s `closure-record` edit pins 40 hex, every delivery in a SHA-256 repository fails the
schema, or the reader and the writer disagree. **Resolution.** One grammar in both plans and in the
schema's `pattern`: 40 or 64 lowercase hex.

### WG6-team-10 (minor): H4 runs git and writes patches inside both gates

Plans: `hand-commits` (H4).

`story_unit.build` is called by `gate_wave._delivered_units` (`gate_wave.py` 832) and
`gate_release._delivered_units` (`gate_release.py` 408), inside the gate jobs. With H4 every gate call
runs an ancestry test per entry of each delivered story's `hand_commits` and writes `hand.<12>.patch`
into evidence folders that `evidence_drop` removed when the story closed. **Resolution.** `unit_items`
writes patches only when asked (a keyword whose default writes none), and H4's call asks only on the
survey's and admission's path; or H4's statement moves to admission. `hi::unit` asserts that a gate
call leaves no folder for a closed story.

### WG6-team-11 (minor): a queued or outside-merged pull request is reported as a hand commit until adopted

Plans: `hand-commits` (3.5 `RH`, `SH`), `team-delivery` (D6, D5).

Between the host's merge of a `queued` (or an outside-merged) pull request and the next delivery that
records `merged_sha`, the merge is on the target's first-parent line and in no record. The binding gates
are not reached (the story is `pending`), but `survey`, `vsdd status` and the briefing count it as a
teammate's hand commit, and D6 makes that window last until a person runs the story again.
**Resolution.** `RH` leaves out a first-parent commit whose message carries the trailer of a story whose
closure has no `merged_sha` and whose delivery state is `queued` (the trailer test is `pr.trailer_ok`),
or T-NOTICE's `unmeasured` states the window.

### WG6-team-12 (minor): `hand-commits`' first part does not stand on the stack's top alone

Plans: `hand-commits` (4, "The earliest cut").

`HC.target_branch` calls `WT.hotfix_branch`, and `hl::ties` holds it to `WT.target_of`; both are
`survey-build`'s (in fix rounds, absent at `df1669a3`). `RH` reaches a story survey only once the story
is a frame (`survey-build`). **Resolution.** Part 1 is cut when `survey-build` has landed, or
`target_branch` and `hl::ties` move to part 2.

### WG6-team-13 (minor): both gate hunks omit "after `flags-jobs` and the hub units"

Plans: `team-delivery` (B1, B2), `hand-commits` (H1, H2).

`wave-6/ORDER.md` 1.2 puts both units' hunks of `GW` (and `hand-commits`' of `GR`) after `flags-jobs`
and the hub units. Neither earliest cut waits for `flags-jobs`, `hub-gates` (whose `--repo` and member
join rework `_measure` of both gates) or `hub-run` (`GW`'s failing path); `hand-commits` calls it a
replay. **Resolution.** Both cut statements name them; the close orders `GW`: `team-delivery`'s B1 and
B2 first, `hand-commits`' H1 synced onto them.

### WG6-team-14 (minor): `RH` reports a stale listing as measured

Plans: `hand-commits` (3.5).

"Without that name, or with nothing left, no fetch. It lists to the tracking ref", and the record's
`state` is then `listed`. `vsdd status` and the briefing give the count of an old tracking ref as
measured. **Resolution.** In `pr` mode, a listing with no fetch in this survey records `unreachable` (or
`listed` with a field saying the ref was not fetched), and `SH` reports it as `hand_unmeasured`. Folds
into WG6-team-5 if `RH` stops fetching.

### WG6-team-15 (minor): an unread story's `blocked.open` is not stated

Plans: `team-delivery` (3.4 `units`).

"`unread`: `blocked.kind` `environment`, no key." `starts(u)` and `wave.js` start a unit whose
`blocked.open` is not true, so a builder who writes `open: false` starts a story whose branch could not
be read, against `D33-34` ("not worked on in this run"). **Resolution.** State `blocked = {kind:
"environment", decision: "", open: true}`.

### WG6-team-16 (minor): `release.page` is a closure key no schema edit declares

Plans: `team-delivery` (3.6 `RD.page`, 2).

`RD.page` writes `release.page` into `closure(C, "release")`; `team-delivery`'s `closure-record` edit
lists 3.2's keys and `pushed` only, and it is the schema's editor in this wave. **Resolution.** Declare
`release.page` (optional string) in the same edit.

### WG6-team-17 (minor): what `release.landed[i].commit` holds is not pinned between the two halves of `D33-27` part 5

Plans: `hand-commits` (3.2 records, open question 1), `team-delivery` (`rl:protected`).

In `pr` mode `RD.land` merges by `host.merge(..., "merge", ...)` (`release.md` 3.6), so the target's
first-parent commit is the host's merge commit, not `R`. If `Landing.commit` is `R`, T-NOTICE lists every
`pr` release's landing as a hand commit at the next perimeter. `team-delivery`'s `rl:protected` makes
exactly that release. **Resolution.** The close asks `release`'s builder which it records; the cross
test `X/test_team_delivery__hand_commits.py` gains a leg: after a default `pr` release through pull
requests (`rl:protected`'s setup), `HC.listing` lists nothing.

### WG6-team-18 (minor): a stale reference to `team-delivery`'s decisions

Plans: `hand-commits` (D7).

D7 cites "`TD` D8 leaves a story's patches to where the item is made"; in the final plan that is D7
(D8 is TC-2). `hand-commits` read `TD` as of 00:36. **Resolution.** Correct the reference and re-read
`TD` 3.2 and 3.3 at the close.

### WG6-team-19 (minor): hand commits at a hub pass every perimeter unreviewed

Plans: `hand-commits` (1.3, T-ITEMS `unmeasured`, open question 3).

The `multi` verdict carries no `hand:` item and nothing joins the members' listings, so at a hub a hand
commit passes the story, wave and release perimeters with no item and no line in any result. It is
written into T-ITEMS' `unmeasured` and asked of the user, but at run time it is silent. **Resolution.**
Until the user answers, a hub gate's joined result or the `multi` packet names each member's hand
commits as not reviewed (a line, not a block), so a person sees them.

## Building the two units

- **At the same time.** The two units share one file, `G/gate_wave.py`, in disjoint statements (B1 in
  `_settle`, B2 in the `pending` answer; H1 after `base = _wave_base(...)` and at the two returns), with
  unchanged lines between B2's block and H1's insertion, so a sync merges them. Every other file is one
  unit's. `hand-commits` takes `team-delivery`'s names (3.2's keys, `BR.left`) as a promise with its
  cross test. So `team-delivery`'s part A beside `hand-commits`' part 1, and `team-delivery`'s part B
  beside `hand-commits`' part 2, once each part's own predecessors are built.
- **In order, and why.** `flags-lifecycle` and `hub-run` before `team-delivery`'s part A: A1 to A5 are
  statements of `D/` they change first (WG6-team-6). `flags-jobs`, `hub-gates` and `hub-run` before
  both units' gate hunks (WG6-team-13). `survey-build` landed before `hand-commits`' part 1
  (WG6-team-12). Within the group: if the close gives the script hunks of WG6-team-1 and WG6-team-2 to
  `team-delivery`, as proposed, `team-delivery`'s part B consumes `hand-commits`' promise and the two
  still build at once; land `team-delivery`'s part B first and sync `hand-commits`' part 2 onto it, so
  `GW` takes B1 and B2 before H1 and `hw::wave` runs on the script that holds the items. If the close
  gives those hunks to `hand-commits` instead, `hand-commits` is cut After `team-delivery`'s part B:
  `story.js` and `wave.js` are story-path files, and two units' statements there need the second cut
  After the first.
