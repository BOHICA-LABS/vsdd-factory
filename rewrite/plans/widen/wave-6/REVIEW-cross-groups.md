# Wave 6: review across the planning groups

Written on 2026-12-02 at about 02:35, before the planning close of wave 6. Read whole: the three group
returns (`rewrite/findings/results/plan-wave6-{tree,team,duties}.json`, `result.integrated` and
`result.review`), the 32 notes of `rewrite/plans/widen/launch/plan-wave6-close.json`, this folder's
`ORDER.md` (the preparation draft of 2026-12-01; no `paths.txt` stands here yet),
`RESOLUTIONS-tree.md` 2 to 4, `RESOLUTIONS-team.md` 1 to 4 and T4, T8, `RESOLUTIONS-duties.md` 2 and
5, and `rewrite/findings/triage/widen-wave6.json`. Read in part, for the crossing interfaces only:
`lint-close.md` 1 to 4 and 6 to 8, `docs-contrib.md` 1 to 4, `team-delivery.md` 4,
`flags-duties.md` 3 and 4, and lines of `hand-commits.md` and `proof-drivers.md` found by search.
Checked against the code at `df1669a3` where a claim rested on it (`tools/check.py::RUFF_KNOWN`,
`tests/lint/test_ci_workflow.py`, `gates/gate_green.py` and `gatelib.py`, `state/decisions.py`,
`schemas/closure-record.schema.json`), and against `../wave-5/paths.txt` (written 02:30) and the
headers of the four plans the close of wave 5 has just made (`hub-deliver`, `flags-approve`,
`team-handoff`, `team-mint`). That close has not yet rewritten `../wave-5/ORDER.md` (still the
draft of 23:13) nor written its `RESOLUTIONS.md` or `LAUNCH-NOTES.md`; what is said below of wave 5
is read from its `paths.txt` and its plans as they stand. Wave 7's `RESOLUTIONS-teamproof.md` 2.1 and
`proof-team-2.md` were read for HC-1 to HC-4.

The 32 notes are taken as decided. Where a plan's text still says otherwise, section 6 lists it for
the close to write; none of that is a finding.

Paths as `ORDER.md` of this folder: `D/`, `G/`, `S/`, `WF/`, `TW/`, `T/lint/`, `E/`; `CK` =
`next/tools/check.py`; `UL` = the six `T/lint/test_agents_*.py`; `AF` = `T/lint/test_agent_files.py`;
`TDC` = `rewrite/spec/tables/team-delivery-checks.toml`. "A", "B" are `team-delivery`'s parts; "1",
"2" `hand-commits`'; "A", "B", "C" of `flags-duties` are named with the key.

## 1. Verdict

The six plans fit each other across the groups. No interface one group needs of another is missing
in name, signature or result shape, no shared name is defined twice, and no command, policy row or
schema is added by two plans. The files two groups both change are three, each with a stated
division: the rows of `T/lint/checks.toml` and `rewrite/spec/tables/lint-checks.toml` (`lint-first`,
`lint-close`; `flags-duties` adds `[L-FLAG]`), and `methods/review-story-diff.md` (`flags-duties`'
`## Feature flags`, then `hand-commits`' `## Commits made by hand`, then `## Do not`).

No blocker. Seven majors: the keys the close of wave 5 has just given its split units are not yet in
this wave's cut cells (WC6-1), and one of them leaves `team-delivery`'s base without a provider it
needs (WC6-2); `hand-commits` H3 and `team-handoff` change one statement of `S/verdicts.py` with no
order (WC6-3); HC-4 has a builder but no plan text (WC6-4); `lint-first`, now cut at once, carries
three checks that stand only once `origin-refusals` or the `commit.made` round are below it (WC6-5);
the round `ci-legs` and `lint-first` both change `T/lint/test_ci_workflow.py` and the meaning of
`ci.yml`'s `unit` job with no order (WC6-6); and the four entries `co-preview-lint` left to
`lint-close` are in no plan (WC6-7). Nine minors follow (WC6-8 to WC6-16).

## 2. The interfaces that cross the groups

Every line of `provides_other_groups`, `needs_other_groups` and `needs_inside_wave` that names a unit
of another group of this wave, with the provider's words.

| Need (consumer, its words) | Provider and its words | Holds |
|---|---|---|
| `docs-contrib` <- `lint-first`: `CK.SMOKE_EXITS: dict[int, str] = {0: "passed", 1: "failed", 2: "refused", 130: "interrupted"}`; `usage: check.py [static \| e2e-smoke]`, exit 2 | `lint-close.md` 3.2: the same dict, the same keys; `RESOLUTIONS-tree.md` S1 keeps the usage line | Yes. `tf::check_exits` skips, naming `lint-close` 3.2, until `CK` holds it; the plan file of `lint-first` must keep 3.2 word for word (section 6) |
| `docs-contrib` <- `lint-first`: "a lint file keeps `RULES`' rows in order" (a sentence of `CONTRIBUTING.md`) | `lint-close.md` 3.1 `SL.rule_order_problems`, `T/lint/test_lint_close_order.py` | Yes; see WC6-13 for the landing order |
| `lint-close` <- `docs-contrib`: `## 1.0.0`, optionally ` — <text>`, in `next/CHANGELOG.md` | `docs-contrib.md` 3.5: one bare `## 1.0.0` | Yes |
| `lint-close` <- `flags-duties`: `[L-FLAG]` in `T/lint/checks.toml`, `open = ""`, and in `lint-checks.toml`; its hunks in `UL` first | `flags-duties` (duties return): "the row `[L-FLAG]` with open empty"; its only `UL` hunk is L9 in `test_agents_architect_files.py`, part A | Yes, of part A alone. "Bounds" of `ORDER.md` 1.2 are not built: WC6-9 |
| `lint-close` <- `hand-commits`: "its bound and pins in the reviewers' lint" | `hand-commits.md` 2: "No line of `UL` changes" | No provider: WC6-9 |
| `lint-close` <- `team-delivery`: `T/lint/test_{story,wave}_workflow.py` as part B leaves them | `RESOLUTIONS-team.md` 3: both by the fence, part B | Yes |
| `flags-duties` and `hand-commits` in `M/review-story-diff.md` | `flags-duties.md` 3.1: "before `hand-commits`' section where that stands"; L-FLAG clause (b) refuses only a section outside `## Steps` to `## Do not`. `hand-commits`: `hm` asks only that its section is last | Yes; either order, the second syncs (note 3, 16) |
| `flags-duties` part B <- `team-delivery` B: `WF/story.js` under `runStory` | `RESOLUTIONS-team.md` P2: `isHand`, the `takeGreen` statement, the statement after the guard on `d.reviewed_sha`; `queued` in A | Yes in name; the scenarios run the shipped script, so they meet B at its sync: WC6-8 |
| `proof-drivers` and `flags-duties` <- `team-delivery` B: the hand items in `story.js`, `wave.js` (team return, `provides_other_groups`) | `proof-drivers` drives real sessions and cans no script answer; `flags-duties` cans through `story_scenario.mjs`'s builder (`flags-duties.md` 1.2) | Yes; `hand_items: []` is settled by note 30 (3) |
| `team-delivery`'s release perimeter <- `docs-contrib`: `RELEASING.md` read against a `pr`-mode release; "it is not `vsdd release`" | `docs-contrib.md` 3.4: the same sentence | Yes |
| `hand-commits` H8 sections and `flags-duties`' `## Feature flags` against `AF.METHOD_HEADINGS` | `flags-duties` measured the 24 sections: six landed tests fail, all of L9 and of the skills-authoring lints; `hand-commits`: three lines a file, no `UL` line | Yes; `lint-close` part B's views of `AF` must keep reading extra `##` sections between `## Steps` and `## Do not` (WC6-9) |

New shared names (the three returns' `new_shared_names`): none is defined by two plans. `RC`, `RD`,
`RS`, `RT` are abbreviations of plans and resolutions, not code names; the code names (`CK.*`,
`SL.*`, `AF.tools_expected`, `DL.*`, `HC.*`, `BR.*`, `TM.*`, `AD.*`, `remote.heads`,
`remote.fetch_many`, `host.release`, `RD.page`, `RC.read`, `RC.KEEP`, `RC.origin_of`, `DR.ACTS`,
`PJ.*`, `flag_duty_problems`, `FY.load`, `check_flag_story`, `LG.OVERLAYS`, `--overlay`) each have one
home. No unit of the wave registers a command; the policy and table rows each plan adds (`RL.PARTS`
`page`, `RF.SECTIONS` `hand`, `Section("hand", ...)`, the survey and checkpoint rows of
`row_team_delivery`, `row_team_blocks`, `row_hand_commits`, the two rows of the gh double, `LG.LEGS`
`behind-flag`) are each added once. The survey rows after `answer` run in module-name order
`row_hand_commits`, `row_team_blocks`, `row_team_claims`, `row_team_delivery`, which is the order
`RESOLUTIONS-team.md` P4 and P5 need (T-NOTICE reads the ref the `answer` step fetched).

## 3. Findings

### WC6-1 (major) The keys of wave 5's split units are not in this wave's cut cells

Plans: `team-delivery`, `hand-commits`, `flags-duties`, `lint-close` (and `lint-first`),
`proof-drivers`.

The close of wave 5 has made eleven keys of seven units (`../wave-5/paths.txt`, header): `hub-run`
(stage 1) and `hub-deliver` (stage 2), `flags-lifecycle` (stage 1) and `flags-approve` (stage 2),
`team-records`, `team-handoff`, `team-mint`. Note 1 asks that an After cell naming one of them name the
key that close gave it. As planned, these cells name the old unit or "its stage":

| Plan, place | Says | The file's owner in `../wave-5/paths.txt` |
|---|---|---|
| `team-delivery` 4, EARLY CUT row 1 and "The earliest cut"; `RESOLUTIONS-team.md` 3 (order), T4 row 3 | Part A "when the builder of `hub-run`'s second stage is done"; A1 to A5 written onto `hub-run`'s `home=` statements of `D/` | Every `D/` hunk of wave 5 is `hub-deliver`'s (`checks`, `deliver`, `governed`, `local`, `newfix`, `pr`, `remote`), with `flags-lifecycle`'s in `pr.py` and `newfix.py`. `hub-run` has none |
| `team-delivery` 2 (fence), `RESOLUTIONS-team.md` 3 row `G/release.py` | `G/release{,_land}.py` after the units of waves 4 and 5 | `hub-deliver` (and `cmd_release.py`) |
| `RESOLUTIONS-team.md` 3, B7 row | `S/worktrees.py` "After `survey-upkeep`, `hub-state`, `hub-run`" | `hub-deliver` (`unit_tree`) |
| `hand-commits` H2; `RESOLUTIONS-team.md` 3 | `G/gate_release.py` "after `flags-jobs`, `hub-gates`, `hub-run`" | `hub-gates` and `hub-deliver` (the joined release); `hub-run` has no line there |
| `hand-commits` H5, 3.5 `changelog`; T8 row 2 | `RF.SECTIONS` rows take `repo=""`: "`hub-run`'s rows" | `hub-deliver` holds the hunk of `release_files.py`, beside `flags-lifecycle`'s |
| `flags-duties` 4, EARLY CUT row 4 and "Earliest cut" | Part C when "`flags-lifecycle` (stage 2)" is built; "H1 is its stage 2" | `flags-approve` (H1 in `S/decisions.py`, `KINDS["spec"]`); part B's "stage 1" is `flags-lifecycle` |
| `lint-close` 4 EARLY CUT; `RESOLUTIONS-tree.md` 3 table O | `S/unit_outcome.py::failed_runs` and `S/gate_evidence.py`: "`team-records` (5)" | `team-handoff` ("failed_runs, twice: a first statement"; "evidence: one statement after `records = _evidence_records(...)`") |
| `RESOLUTIONS-tree.md` 3 table O, row `S/decisions.py` | "`team-records`, which owns the file this wave" | Three units: `team-records` (`decision_open`'s `_place` and more), `flags-approve` (two cells of `KINDS`, a row of `SETTLE_CHECKS`), `hub-deliver` (`_stale`). `lint-first`'s statement is the f-string at `decisions.py` 395, inside `decision_open` |
| `RESOLUTIONS-tree.md` 3 table B, row 2 | "`claim release` registered" under `team-records` | `team-handoff` owns `S/cmd_claim_release.py` |
| `proof-drivers` 4.3, `RESOLUTIONS-duties.md` 5 item 3 | The hub half first runs "at the sync onto `hub-run`" | Right for the commands (`init --hub`, `repos scan`, `setup --hub`, `multi`); delivery in a hub's members is `hub-deliver`'s, so the rehearsal of `brown-hub` waits for it too |

Resolution: the close writes each cell with the wave-5 key: `team-delivery` A is cut when the builder
of `hub-deliver` is done (with WC6-2's addition), from its built tree; B7, the release files and
`hand-commits` H2 and H5 are After `hub-deliver`; `flags-duties` C after `flags-approve` and
`origin-proof`; table O names `team-handoff` for the two state files and the three units for
`decisions.py` (each a different statement from `lint-first`'s, so the unit cut second syncs);
`brown-hub`'s rehearsal in LAUNCH-NOTES' series waits for `hub-deliver`. RESOLUTIONS.md lists each
row as checked (section 5 below).

### WC6-2 (major) `team-delivery` needs two things of `team-handoff`, which its base may not hold

Plan: `team-delivery`.

`team-delivery.md` 4, EARLY CUT row 2, takes of "`team-records` (5)" `HO.hand_off` writing
`delivery.pushed` and `vsdd claim release <scope>` (T4 row 1: `team-records.md` 3.4, 3.5); its tests
`sv:taken` and `:batch` and the calls of `TM` rest on them. Both are now `team-handoff`'s
(`state/handoff.py` and `state/cmd_claim_release.py` are its `own` lines). `hub-deliver` is cut "when
the builders of `hub-run`, `flags-lifecycle` and `team-records` are done, from a join of their built
trees (with `flags-approve`'s where its builder is done)" (`hub-deliver.md` 4), and `team-handoff` is
cut from `team-records`' tree. So the tree `team-delivery` A is cut from need not hold `team-handoff`,
and neither A's nor B's cut list names it: the code that `sv:taken` and `TM` call would be absent on
the builder's base.

Resolution: `team-delivery`'s EARLY CUT row names `team-handoff` (its 3.3 for `hand_off` and
`delivery.pushed`, and `vsdd claim release`), and THE ORDER OF THE CUTS gives the part that first
calls them (B, if only the survey's rows and `sv:taken` do; else A) a base that is a join holding
`team-handoff`'s built tree. If A is to stay cut from `hub-deliver`'s tree alone, the plan says which
tests skip, naming `team-handoff` and its 3.3, until it is below.

### WC6-3 (major) `hand-commits` H3 and `team-handoff` change the same statement of `S/verdicts.py`

Plan: `hand-commits` (against wave 5's `team-handoff`).

`hand-commits` H3 gives `rebuild`/`_rebuild` the keyword `hand=None` and changes `_compute`'s
`_rebuild` call, ordered only "After `flags-story`", which changes that call first.
`../wave-5/paths.txt` gives `team-handoff` "`_rebuild`'s keyword given and its branch" in the same
file. Two units adding a keyword to the one `def _rebuild(` statement, and both touching its call, is
the case the story-path rule forbids unless the second is cut After the first (`ORDER.md` 1, the
story-path rule, its second rule). `hand-commits` names no order against `team-handoff`, and the
verdict is story-path code.

Resolution: `hand-commits` H3 is After `team-handoff` (part 2's base holds its built tree, which
`team-delivery` B's join gives once WC6-2 is done), and the statement is listed with both changes and
its holder test; part 2's builder runs `U/test_verdicts.py` and `team-handoff`'s verdict tests on the
tree where both stand.

### WC6-4 (major) HC-4 has a builder but no plan text

Plans: `hand-commits`; wave 7's `proof-team` part 2 consumes it.

Note 29 gives HC-4 to `hand-commits` as a named hunk of the green gate. `hand-commits.md` still writes
it as a finding for G3 (its 1.3 row 7 and section 6), and nothing in the plan says where, with what
result, or with what test. Wave 7 asserts it exactly (`../wave-7/RESOLUTIONS-teamproof.md` 2.1, s35):
"the real `vsdd gate green` answer after the survey brought C's commit in has `passed` false, and its
`failures` hold the frozen test's path and the commit's first 12 hex", and s38 asserts it again with
team use off. At `df1669a3` `G/gate_green.py` is a 27-line registration; the green gate's failure lines
are built in `G/gatelib.py` (the frozen-test lines at 867 to 873). That file is story-path code that
`flags-story` changes (F-ON:) and, by note 28 (2), the light round that emits `commit.made` changes
too.

Resolution: the plan of `hand-commits` part 2 gains HC-4: the statement in `G/gatelib.py` (or the
place the builder shows the green work builds its `failures`), listed as a story-path statement with
its holder test; the promise in wave 7's words (each failure line of a failed green gate is followed by
a line naming each hand commit of the story's range, `hand:<12 hex>` or its first 12 hex, with the
frozen test's path where the failure is a frozen test); its source (`delivery.hand_commits`, written by
`team-delivery`'s bring-in; the plan says what writes it with team use off, which s38 needs, or reads
the listing through `HC` directly there); a test and a break; order After `flags-story` and the
`commit.made` round where they change the same function. The plan is at 27,970 bytes: text moves to
`RESOLUTIONS-team.md` 5 or to the new RESOLUTIONS.md to keep it under 28 KB. HC-4 and HC-2 leave its
findings (note 21).

### WC6-5 (major) `lint-first`, cut at once, holds three checks that stand only above `origin-refusals` or the `commit.made` round

Plans: `lint-close` (part A, now `lint-first`).

Notes 19 and 28 (2) together change part A's base: it is the stack's top, without `origin-refusals`
(wave 4, being built) and without the light round that emits `commit.made` (cut once `flags-story` is
built). Three things of part A were written for a base that holds them:

1. `order::readers` (T3): "live: `step-results` is found once its source holds the `getattr` form,
   else `cannot measure:`". On the stack's top `step-results` does not read the verdict, so the live
   clause is a problem and the test fails on the builder's own set.
2. `RUFF_KNOWN = {}` and T15 ("the table is empty and ruff is clean"). `CK.RUFF_KNOWN` at `df1669a3`
   holds `rules/step_results.py: {"F841": 1}`, the `stored =` binding. Of the two forms of
   `RESOLUTIONS-tree.md` 4, item 2, the one that lets `lint-first` be cut at once is that
   `origin-refusals` drops the binding in its own change of the call "and takes the row of
   `RUFF_KNOWN`". Then `lint-first`'s table keeps that row until `origin-refusals` is below, T15 cannot
   assert "empty", and the row's removal is a hunk of `CK`, `lint-first`'s own file, that
   `origin-refusals` must be granted.
3. `events::live` (T11) with no exemption row (note 28 (2)): on the stack's top nothing emits
   `commit.made`, so the strict check fails until the round is below.

Resolution: (1) the live clause of `order::readers` skips, naming `origin-refusals` and its promise
(`origin=getattr(ctx, "origin", None)` in `_store`'s call), while that unit's code is not on the tree,
and is owed at the meeting; it never passes in silence. (2) The close writes which unit makes the
change: if `origin-refusals` drops the binding, it is given the row of `RUFF_KNOWN` as a named hunk of
`CK`, and `lint-first`'s T15 holds the table current both ways (every row a finding ruff still
reports, every finding a row), which passes with the row and without it; if `lint-first` drops it,
that is a second change of the statement and `origin-refusals` syncs keeping both. (3)
`never_emitted_problems` stays in `lint-first` as a pure function with its fixtures; the live
assertion, with no exemption, moves to `lint-close` (part B), whose base holds the round; D13's
`NEVER_EMITTED` and LC-1 go. THE ORDER OF THE CUTS gives `lint-first`: cut at once; tests that skip
until `origin-refusals` is below: `order::readers` live; owed at the meeting: that clause run.

### WC6-6 (major) The round `ci-legs` and `lint-first` change the same lint and the same job

Plans: `lint-close` (part A), `docs-contrib`; the orchestrating session's round `ci-legs`.

Note 23 splits the job `unit` of `next/.github/workflows/ci.yml` into legs, in a round that is not yet
written (no `launch/ci-legs.json`). At `df1669a3` `T/lint/test_ci_workflow.py` pins that job:
`B7_JOB_IDS = ("static", "unit", "workflows", "validate")`, `jobs["unit"]["strategy"]["matrix"]`, and
the check names `unit (<os>, py<v>)` (`_expected_check_names`, `test_check_names`,
`test_floors_are_the_rosters`). So `ci-legs` must change that file. `lint-first` changes it too
(`shape_problems(doc)`, first in `general_problems`; `test_shape_slips`) and adds `ci::collect`, which
holds "each tracked `test_*.py` under a directory the verdict counts to exactly one job". Two changers
of one file with no order; and if the legs select files by name, every unit of this wave that adds a
test file (all six do) fails `ci::collect` at its sync until it edits `ci.yml`, which is closed to it.

Resolution: THE ORDER OF THE CUTS puts `ci-legs` below `lint-first` (`lint-first` synced onto it
before it lands, writing `shape_problems` and `ci::collect` for the split file), or `lint-first` leaves
the two to `lint-close`. `ci-legs` is written so that a new `test_*.py` under an existing directory
falls in exactly one leg with no edit of `ci.yml` (legs by directory or by a rule over paths), keeps
the job `workflows` and its `node --test` line (which `docs-contrib`'s `tf::ties` reads), and says
the new required check names, which the repository's branch protection must then list (a person's
setting).

### WC6-7 (major) The four entries `co-preview-lint` left to `lint-close` are in no plan

Plan: `lint-close`.

`rewrite/findings/pending/triage--co-preview-lint.json` triages `fix-preview-C2-1`,
`fix-preview-r2-C1-1`, `co-preview-lint-C1-1` and `co-preview-lint-C1-2` to `lint-close`, and note 31
(8) rules them into its plan. Its `findings_claimed` lacks all four, its files do not name
`T/lint/test_preview_catch_lint.py` or `next/tests/unit/co_preview_lint_breaks.json`, and its plan is
at 27,971 bytes.

Resolution: the plan of `lint-close` gains the four, as their outcome records give them
(`rewrite/findings/pending/outcomes--orchestrator-co-preview-lint.json`): `METHOD_HEAD` counted only
before a block, which it keeps; `BOUND_HEAD` and `PROPERTY_HEAD` keeping only an arrow, a function
expression or an object literal; the member match only for `fs` bindings and object-literal bodies;
the closed set of part (c) brought from `refs/kept/fix-preview-r2-2`; a `try` case with its break; one
`TAIL_WORD`; the two false sentences of the module docstring corrected; a test and a break for each.
Its lines name both files; its base stands on the batch's sealed commit. Text moves out to keep the
plan under 28 KB.

### WC6-8 (minor) `team-delivery` B's set does not run the other units' scenarios of its scripts

Plans: `team-delivery`, `flags-duties`, `hand-commits`.

`flags-duties` B (cut earlier) and `hand-commits` 2 run the shipped `story.js` and `wave.js` in
`TW/flag.test.mjs` and `TW/hand_commits.test.mjs`. `team-delivery` B changes `takeGreen`'s
`flagItems`, the delivery loop and `review(k)`, and makes `hand_items` required. Note 30 (3) sanctions
the one-line hunks it then needs in other units' tests, "each named in the builder's return"; the
builder sees them only if its set runs those files.

Resolution: `team-delivery` B's measured set includes every `TW/*.test.mjs` on its base that runs
`story.js` or `wave.js` (at least `flag.test.mjs` once `flags-duties` B is below), and
`hand-commits` 2's includes `team-delivery`'s `TW/team_delivery.test.mjs`.

### WC6-9 (minor) `lint-close` waits on `UL` hunks that no plan builds

Plans: `lint-close`, `hand-commits`, `flags-duties`.

`ORDER.md` 1.2 (row `UL`), `RESOLUTIONS-tree.md` 3 table B and 4 item 5, and the tree return
(`lint-close part B <- hand-commits: its bound and pins in the reviewers' lint landed first`) expect
bounds raised in `UL` by `flags-duties` and `hand-commits`. `hand-commits.md` 2: "No line of `UL`
changes"; `flags-duties.md` 2: "no bound of `UL` changes", its only `UL` hunk being L9 in
`test_agents_architect_files.py` (part A).

Resolution: the close corrects the row of `ORDER.md` 1.2 and table B: what `lint-close` takes of
`hand-commits` is part 1's three method sections and its own lint `T/lint/test_hand_commits_methods.py`;
of `flags-duties`, part A's `[L-FLAG]` and L9. `lint-close`'s D11 views of `AF` keep allowing `##`
sections between `## Steps` and `## Do not`, which both units add.

### WC6-10 (minor) `lint-close`'s lines cannot be written as "`next/tests/lint/` but ..."

Plans: `lint-close` (both keys), `hand-commits`, `flags-duties`, `docs-contrib`.

`RESOLUTIONS-tree.md` 3 L gives `lint-close` "`own`: `next/tests/lint/` but S3's three files,
`test_flag_duties.py`, ...". `rewrite/tools/unit_scope.py` reads globs with no exclusion, so such a
line covers `hand-commits`' `own` `T/lint/test_hand_commits_methods.py` (not in the exclusions), the
`own` lint files of wave 5 (`test_release_tools_*`, `test_origin_proof_*`, `test_multi_workflow.py`,
`test_release_workflow.py`), and the files in which `flags-duties`, `release-tools` and `hub-run` hold
hunks.

Resolution: `paths.txt` names each file of `lint-first` and of `lint-close` on a line of its own
(`own` for a file it creates, `hunk` for one it changes), split between the two keys by part; no
directory glob.

### WC6-11 (minor) `lint-first`'s other shared files are not in table O

Plan: `lint-close` (part A).

Table O orders only story-path statements. With `lint-first` cut at once, it also meets wave 5's
hunks in `T/lint` (`../wave-5/paths.txt`): `release-tools` in `AF` (`_spec_dir`'s callers,
`test_owner_table_matches_spec`, `_skeleton_problems`, `TestAfterPromotionLayout._lay_out`), in
`test_agents_analysis_files.py`, `test_roster_lint.py` and `test_seam_2_schema_names.py`; `hub-run` in
`test_lint_xref.py` (where `lint-first` renames `_inline_spans`' callers and adds `test_prefix_cases`)
and `test_skills_control_files.py`. Each pair is different functions.

Resolution: the order of the cuts writes, for each file, that the unit that lands second syncs keeping
both, the hunks named by function in `paths.txt`.

### WC6-12 (minor) Wave 7 reads HC-1 in words the team group's P3 changed

Plans: `team-delivery`, `hand-commits`; wave 7's `proof-team` part 2.

`../wave-7/RESOLUTIONS-teamproof.md` 2.1 has HC-1 say that the script "ends `blocked`, `environment`
on a gate `error` beginning `history_`". `RESOLUTIONS-team.md` P3 builds that in `hand-commits`'
checkpoint row: neither script changes, `wave.js` ends through `--outcome failed`, and the run ends
`blocked` through the checkpoint. A scenario that dumps `wave.js` alone on a canned `history_`
answer would not see `blocked`. No scenario of `proof-team-2.md` does so now.

Resolution: the close tells wave 7 HC-1's promise in P3's words: the items and `coverage_missing` are
the script's; the `blocked` end on a `history_` answer is the checkpoint's, shown only through the
real `checkpoint`.

### WC6-13 (minor) `CONTRIBUTING.md` states `lint-first`'s work before it may be on the trunk

Plans: `docs-contrib`, `lint-close` (part A).

Both are cut at once. `docs-contrib`'s `## The check command` gives the exits 2 ("or the smoke runner
absent or refusing") and 130, and `## Adding a rule` "where the lint that keeps the rows in order
says"; `tf::check_exits` skips until `CK.SMOKE_EXITS` stands. If `docs-contrib` lands first, the trunk
holds both sentences while the code says otherwise.

Resolution: `docs-contrib` lands after `lint-first` (synced onto it, so `tf::check_exits` runs rather
than skips); THE ORDER OF THE CUTS says so.

### WC6-14 (minor) `lint-close`'s cut point is written three ways

Plans: `lint-close`.

`lint-close.md` 4: "when the builders of `flags-duties` and `hand-commits` are done"; table B: after
every unit of the table (it omits `proof-drivers`, `flags-duties` B and C, `hand-commits` 2 and the
`commit.made` round); note 6: last of the wave.

Resolution: one row of THE ORDER OF THE CUTS: `lint-close` is cut when the builders of every other key
of the wave are done, with table B's units of waves 3 to 5, the `commit.made` round (WC6-5) and the
close-out batches that stand below it (`co-load-tests`, `co-skills-lint`, `co-preview-lint`,
`co-tests-small`, `co-check-bound`, `co-tests-late`, per note 22), from a join of their trees.

### WC6-15 (minor) The first release's changelog case is still in no case of `release-tools`

Plans: `docs-contrib`; wave 5's `release-tools`.

`release-tools.md` D6 (02:24) answers `already` for "`## 1.0.1` there" after `1.0.0` is released, and
R1 compares with "the newest released heading", so a bare `## 1.0.0` with no tag reads as passing;
but no case of `rl::changelog` pins "one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag, no
`[Unreleased]`: `prepared`, `changelog` `already`, `TESTED_THROUGH` written" (WG6-tree-2, P1).
`docs-contrib`'s `xr` is the only test that would see it, and it runs only once both stand.

Resolution: the close carries P1 to the close of wave 5 as one case of `rl::changelog`, and lists it
among the rows checked; `docs-contrib`'s first `xr` run is owed at the meeting with `release-tools`.

### WC6-16 (minor) The proofs' driver meets `queued`, which it does not name

Plans: `proof-drivers`, `team-delivery`.

`team-delivery` A makes a delivery answer `queued` when the host accepted the merge and has not made
it, and `story.js` then ends `partial` with no decision. `proof-drivers`' green script (with a remote)
delivers through the gh double; its driver acts on `vsdd status --json` and names no `queued` or
`partial` without a decision.

Resolution: `proof-drivers` takes of `team-delivery` A, by name, that a story run may end `partial`
on `queued`, and `DR.ACTS` types `/vsdd-factory:drive` again (or waits on the watch) in that state;
`ORDER.md` 6 writes the need, and the first rehearsal with a remote shows whether the double ever
queues.

## 4. Findings claimed, against `rewrite/findings/triage/widen-wave6.json`

The file assigns 20 ids. Every one is in the `findings_claimed` of the unit it names: `team-delivery`
5 of 5, `hand-commits` 2 of 2, `flags-duties` 1 of 1, `lint-close` 12 of 12. No claimed id is assigned
to another unit by the file. Two plans claim the same id only as parts, each as `ORDER.md` 1 allows
("the second records its part in its own outcome file"):

| Id | File gives | Also claimed, for a part |
|---|---|---|
| `D33-23` | `hand-commits` | `team-delivery`: part 3, the scripts' side at story and wave, and by note 30 (1) the release (B6, HC-2). `hand-commits` records the id, fixed in this wave |
| `D33-17` | `team-delivery` | `hand-commits`: the readers of `delivery.hand_commits` and `delivery.landed` |
| `D33-34` | `team-delivery` | `hand-commits`: T-NOTICE makes no network call |

Claimed and not in the file, each a part of a finding an earlier unit holds or an id the ledger does
not hold yet: `D33-26` part 3, `D33-27` part 5, `D33-5` part, `D31-8` part, `d31-fix-2-C1-2` part,
`D36-13` part, `P3REQ-02` part 4, `P3REQ-03` and `P3REQ-05` part 9 (fixture and driver), the ten
pending ids of `ORDER.md` 3 (all ten in `lint-close`'s list), `WR-spike-bounds-C1-6` (pending), and
`ST-4`, `ES-1`, `WV-6`, `RT-F3`, which are names of plans' sections, not ledger ids. Missing: the four
entries of WC6-7, which `triage--co-preview-lint.json` gives `lint-close`.

## 5. The rows of WAVE 5 AS READ marked "no", against wave 5 as it stands at 02:33

| Plan, table | Row (wave-5 plan, name taken) | Found |
|---|---|---|
| `team-delivery`, T4 row 1 | `team-records.md` 3.4, 3.5: `hand_off` sets `delivery.pushed`; `vsdd claim release <scope>`; `S/claims.py` keeps `state_of`, `read` | Moved to `team-handoff` (its `own` `handoff.py`, `cmd_claim_release.py`; a hunk in `claims.py`): WC6-2. `delivery.pushed` is still written by `team-handoff` and declared in `closure-record` by `team-delivery` alone; `delivery` there has no `additionalProperties: false` at `df1669a3`, so the earlier write is not refused |
| `team-delivery`, T4 row 2 | `wf-release.md` 4: `release.js` reads `{ok, error, state, version, tag}` | Key unchanged; not re-read |
| `team-delivery`, T4 row 3 | `hub-run.md` 2, 3.6: `home=None`, `deliver.home_of`, the `D/` statements | Now `hub-deliver`'s: WC6-1 |
| `hand-commits`, T8 row 1 | `flags-lifecycle.md` 2, H4, H5: `detail["_kind"]`, `detail["_unit"]`; the row `("flags", ...)` | Key unchanged; `flags-lifecycle` keeps its hunk of `release_files.py` |
| `hand-commits`, T8 row 2 | `hub-run.md` 2, P9: `fn(root, cycle, *, repo="")` | Now `hub-deliver`'s hunk of `release_files.py`: WC6-1 |
| `hand-commits`, T8 row 3 | `wf-release.md` 1.3 | Key unchanged |
| `flags-duties`, RD 4.1 | `flags-lifecycle` stage 1 and stage 2 (H1) | Stage 2 is `flags-approve`: WC6-1 |
| `proof-drivers`, RD 3.5; `lint-close`, `docs-contrib`, RS 5 | `origin-proof`, `hub-run`, `wf-release`, `release-tools` | Keys unchanged; `hub-run` keeps the hub commands; P1 of `release-tools`: WC6-15 |

Not checked here, for the orchestrating session: the "Integrated" cell of each row, since the close of
wave 5 has written its `paths.txt` and four new plans but not its `ORDER.md`, `RESOLUTIONS.md` or
`LAUNCH-NOTES.md`; and `S/verdicts.py`, a file `team-handoff` now changes that no wave-6 table named
(WC6-3).

## 6. Settled by the notes; plan text that still says otherwise (not open)

For the close to write; each is decided.

- `lint-close.md` 1.1, 4 (EARLY CUT, "The earliest cut") and `RESOLUTIONS-tree.md` 3, 4 item 8: part A
  is a unit of its own, `lint-first`, cut at once, with its own plan file (note 19); "After
  `origin-refusals`" goes (WC6-5 for what that leaves).
- `lint-close.md` 1.3 row 2, D13, section 6 (LC-1): no exemption for `commit.made` (note 28 (2)).
- `lint-close.md` 2 "Hunks asked of the close", D12, D14: granted as named hunks with note 28's two
  proofs (the 49 entries the same bare and quoted on a root without a space; the six rostered reviewer
  agents carry `## Severity`). The record of `WB-prelude-4` names `methods.toml` (note 28 (1)).
- `hand-commits.md` 1.3 rows 6 and 7, D5, section 6, tests `hi::presented`, `hw::release`:
  `HC.PRESENTED = ("story", "wave", "verify")`; HC-2 and HC-4 leave its findings (notes 21, 29, 30
  (1)).
- `team-delivery.md` 2 and `RESOLUTIONS-team.md` 3: B6 in `WF/verify.js` with
  `T/lint/test_verify_workflow.py` is a named hunk, not "only if opened"; B7's hunks in
  `S/surveys/steps.py` and `S/worktrees.py` are sanctioned (note 30 (1), (2)); its own set gains
  `U/test_survey_plan_frame.py` and `U/test_worktrees.py` (`RESOLUTIONS-team.md` 4 item 2).
- `proof-drivers.md` 4.3, PD-3, question 5: `brown-hub` carries rows `terminal vsdd config set` that
  set each member to local delivery; the double keyed by repository is not built (note 31 (2)).
- `proof-drivers.md` 1.3 row 7 and section 8: no real run is a condition of its close; the rehearsals
  are one series with wave 7's (note 31 (1)).
- `ORDER.md` 2 and 1 (the findings bullet): what each proof asserts is wave 7's; `proof-drivers` gives
  each driver's command line and the record it leaves (note 4).

## 7. What can be built at the same time, and what in order

At the same time:

- `lint-first`, `docs-contrib` and `flags-duties` A, all cut at once from the stack's top
  (`flags-duties` A with `co-methods` and `co-spec-delivery-team` stacked on it). They meet only in
  the rows of `T/lint/checks.toml` and `rewrite/spec/tables/lint-checks.toml`; the unit that lands
  second syncs.
- `hand-commits` 1, once `survey-build` is on the stack, beside those three; with `flags-duties` A it
  meets only in `M/review-story-diff.md`, the second syncing.
- `proof-drivers` (the part that needs no hub), once `origin-proof`'s builder is done, beside every
  other unit: it writes no file another unit of the wave writes.
- `flags-duties` B and C beside each other (both over A; C needs nothing of B), and beside
  `team-delivery` and `hand-commits`.
- `team-delivery` A beside `hand-commits` 1, `proof-drivers` and `flags-duties` B and C.

In order:

- `lint-first`, then `lint-close`, last of the wave (WC6-14).
- `origin-refusals` (wave 4) below `lint-first` before it lands, or the clauses of WC6-5 skip; the
  `commit.made` round below `lint-close`.
- `ci-legs` and `lint-first` in one stated order (WC6-6; recommended `ci-legs` first).
- `lint-first` before `docs-contrib` lands (WC6-13).
- `flags-duties` A, then B; `flags-duties` A, then C.
- `hand-commits` 1, then `team-delivery` B, then `hand-commits` 2.
- `hub-deliver` and `team-handoff` (wave 5), then `team-delivery` A, then `team-delivery` B
  (WC6-1, WC6-2); `team-handoff`, then `hand-commits` 2 (WC6-3).
- `docs-contrib`, `flags-duties` A, `hand-commits` 1 and `team-delivery` B, then `lint-close`.
- `team-delivery` B and `hand-commits` 2 (HC-1 to HC-4), then wave 7's `proof-team` part 2;
  `proof-drivers`, then wave 7's `proof-green` and `proof-brown`.
