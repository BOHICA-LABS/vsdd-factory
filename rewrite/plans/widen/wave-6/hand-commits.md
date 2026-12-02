# Unit plan: `hand-commits` (wave 6; package M4; the second of the two cuts of the unit)

Brief `SP/packages/M4.md` (`SP` = `rewrite/spec`); `TDC` = `SP/tables/team-delivery-checks.toml`,
row T-ITEMS (edited here). `hand-commits` was cut in two at the planning close of wave 6 (`O6` =
`ORDER.md` here, section 4 and THE ORDER OF THE CUTS; its 9.1 has the map). `hand-commits-1.md`
(`HC1`) built the library `HC`, its rows, the schema keys and the method section; **this
part**, which keeps the unit's key, builds the gates' use of the library, the verdict's items,
the story unit's, the change log's row and the green gate's line, and proves each perimeter
through the shipped scripts. Subsections 3.1 to 3.8, decisions D1 to D10 and the hunks H1 to H9
keep one numbering over the two files. **Base:** `team-delivery`'s built tree, which holds
`hand-commits-1`, `team-handoff`, `flags-story`, `release`, `wf-wave`, `wf-verify` and the hub
units, with the round that emits `commit.made` on it (`O6`): all **code**, read there. The plan
was written against `df1669a3` (`GW`, `GR` = `G/gate_{wave,release}.py`, `GL` = `G/gatelib.py`,
`VD` = `S/verdicts.py`, `SU` = `S/story_unit.py`) and against the promises of `TDB` =
`team-delivery.md` here; `REL`, `WW`, `WV` = `../wave-4/{release,wf-wave,wf-verify}.md`; `FS` =
`../wave-3/flags-story.md`; `THO`, `FL` = `../wave-5/{team-handoff,flags-lifecycle}.md`. `RT` =
`RESOLUTIONS-team.md` here, whose P1 to P7 and T5 to T8 are part of this plan; `O6` holds over
it. Paths as `../ORDER.md`; `HC`, `RH`, `HP` as `HC1`; `RF` = `G/release_files.py`. Tests: `hg`,
`hi` = `U/test_hand_commits_{gates,items}.py`, `hw` = `TW/hand_commits.test.mjs`; part 1's `hl`,
`hr`, `hm`; `hg::x` is `test_x`. `<12>`: an id's first 12 hex.

## 1. Scope

**1.1 Built by this unit.** Both gates, binding: `metrics.hand_commits`, a patch a commit,
`history_rewritten` and `history_unmeasured`, each noted for the checkpoint row. The verdict,
open while an item `hand:<12>` is not `checked`, at the three perimeters whose scripts show the
items. The story unit's `review_items`. The row of `RF.SECTIONS`. The green gate's line: a
failed green result names each hand commit of the story beside the failure (what wave 7's team
proof calls HC-4). A scenario a perimeter through the shipped `story.js`, `wave.js` and
`verify.js`; the two cross tests.

**1.2 Already there** (the base). From part 1: `HC` whole, `RH`, `SH`, H6 to H8, `hl`, `hr`,
`hm`, `U/hand_commits_breaks.json`. From `team-delivery`: the `hand:` statements of the three
scripts (`RT` P2), `hand_items` in a delivery's answer, the survey's bring-in that writes
`delivery.hand_commits` (team use on or off), B1 and B2 in `GW`. `VD` gives a measured row no
items; the gates list nothing.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A hub: the joined answer, the `multi` verdict | Not designed: the user's question (`O6` 9) | A member's gate runs H1, H2 on its root; `multi` has no item (T-ITEMS' `unmeasured`); the packet says so (part 1's `hr::packet`) |
| Scenarios 34, 35, 37 to 39 on two clones | `proof-team-2` (7) | `hg`, `hi`: one clone, a bare remote |

**1.4 Ordinary use.** No shell text is read: no corpus.

| # | Row (the file that leads to it) | Must | Test |
|---|---|---|---|
| 2 | `vsdd gate wave --wave W --run R` (`wave.js`), local and `pr`; `vsdd gate release --run R`, `--only baseline` too (`verify.js`) | 3.3; the patch beside the evidence; a failed result names the commit | `hg::wave`, `::release` |
| 3 | Row 2 with no remote; with no hand commit | `[]`, no file; else the base's answer | `hg::off` |
| 4 | `survey story`, the closure holding `hand_commits`; the shipped `story.js`, `wave.js`, `verify.js` | `review_items` holds `hand:<12>`; the prompt names it; only `checked` converges | `hi::unit`, `hw::story`, `::wave`, `::release` |
| 6 | `vsdd release`, then a survey and a gate | its commits are no hand commit | `hg::release_real` |
| 7 | `vsdd gate green` after the survey brought in a commit that changed a frozen test, team use on and off | `passed` false; `failures` hold the frozen test's path and the commit's `<12>` | `hg::green` |
| No | A shallow clone; a target that lost the last covered head | exit 1, M-SHALLOW, M-REWRITTEN; no job; the run's checkpoint opens `blocked.<unit>`, `environment` | `hg::shallow`, `::rewritten` |

## 2. Files

**New.** `hg`, `hi`, `hw`; `X/test_team_delivery__hand_commits.py`,
`X/test_flags_lifecycle__hand_commits.py`. **Extended, part 1's:** `U/hand_commits_breaks.json`
(this part's rows). Shipped: about 3 KB in the hunks below.

**Extended**, each a named hunk of `paths.txt`; nothing else in the file is touched.
- **H1 `GW._measure`.** Added after `base = _wave_base(...)`: `hand = _hand(root, run, cycle,
  subject, branch, head)`. Changed: `return cached` and `return _finish(...)` each become
  `return _hand_stamp(hand, <the same value>)`. New `_hand`, `_hand_stamp` (3.3). Held unedited
  by `U/test_gate_wave_{cli,settle}.py`. After `flags-jobs`, `hub-gates`, `hub-run` and
  `team-delivery`'s B1, B2, which are other statements.
- **H2 `GR._measure`.** Added after `base = _base_of(...)`: `hand = _hand(root, run, cycle,
  branch, head)`; changed, the last `return _finish(...)`, likewise. Held by
  `U/test_gate_release_cli.py`. After `flags-jobs`, `hub-gates` and `hub-deliver`.
- **H3 `VD`** (story path). `rebuild`, `_rebuild` gain `hand=None`, after `FS`'s `extra` and
  `THO`'s `given`; in the pass loop, once `review` is set and after `FS`'s `extra` statement:
  `if hand is not None and review.get("ok") and (round_entry is None or
  round_entry.get("passed")): review = _hand_review(review, hand, winners, problems)`. **The
  one statement changed:** `_compute`'s call of `_rebuild`, which `FS` and `THO` changed before,
  gains `hand=_hand_source(project, workflow, subject)` and keeps their arguments. Held by
  `U/test_verdicts{,_rest_perim}.py`, `THO`'s verdict tests (`U/test_team_handoff_*.py`),
  `tests/conformance/`, `T/lint/test_story_workflow.py`, all run on this base.
- **H4 `SU.build`** (story path; after `FS`). Added directly before `_validate(unit)`: `if not
  delivery.get("merged_sha"): unit["review_items"] = list(unit.get("review_items") or []) +
  HC.unit_items(root, cycle, story, head, write=True)`, `HC` imported inside: a delivered
  story, all a gate builds, costs no git call and no file. Held by
  `U/test_story_{unit,ready}.py`.
- **H5 `RF.SECTIONS`** (`REL` 3.5; after `FL`'s row and `hub-deliver`'s hunk): the row `("hand",
  "vsdd.state.handcommits:changelog"),`.
- **H9 `GL._measured`** (story path; after `FS`, `hub-gates` and the round that emits
  `commit.made`). Added directly before `built = result(`: `if gate == "green" and not
  record.get("passed"): failures = _hand_beside(ctx.root, spec, failures)`. New `_hand_beside`
  (3.8). Held by `U/test_gate_green.py`, `U/test_story_ready.py`, `U/test_e2e_fixture.py`.

**Generated,** by `tools/build.py`: every stamped script, if a schema literal moved.

**Spec files.** `TDC`: T-ITEMS (D5; `unmeasured`: the hub). The D33 passages of
`SP/commands/{gate-wave,gate-release}.md`, after the batch `co-spec-gates`: the condition
becomes "where T-NOTICE's `runs` cell has it act ([[table:team-delivery-checks]])", the key
`metrics.hand_commits`. `SP/commands/gate-green.md`, one sentence: "A result that did not pass
names, in the line after its first failure, each hand commit the story's closure records and
the head holds ([[table:team-delivery-checks]])."

**Not touched.** `WF/`, `TW/*_scenario.mjs` (imported), `G/diffpatch.py`, `S/survey.py`, `D/`,
`T/team/`, the six agent lints, `tools/check.py`, the schemas, `HC` but for a fault the tests
show (named in the return).

## 3. Interfaces this unit provides

**3.3 The gates.** `_hand` calls `HC.listing(..., evidence=<the wave, or the cycle>)`; for
`rewritten` and `unmeasured` it calls `HC.refuse` (`HC1` 3.3) and raises the gate's
`_Refused(_not_attempted(subject, listing.error, sha=head))`. `_hand_stamp(hand, output)`
changes only a dict with `ok` true and a `metrics` dict: it sets the three keys and, where
`passed` is false and commits are listed, appends to `failures` (`gatelib.capped_failures`)
`RT` T6's line, cut at 400. Paths B, C, D, H and a usage error: the keys absent. E, G, F:
`hand_commits` (the entries with `patch`; `[]` for `off`), `hand_start` (`""` for `off`),
`hand_more`. `rewritten`, `unmeasured`: `ok` false, exit 1, `metrics` `{}`, the M-text in
`error`, no job; the run's checkpoint then answers `blocked` through part 1's row, and no
script changes.

**3.4 The verdict.** `_hand_source` returns `hand(head) -> (items | None, why)`, remembered by
`head`, from `HC.review_items` (`HC1` 3.4). `_hand_review`: with `None`, `{"ok": False}` and the
`problems` line `no hand items for <row>: <why>`; else `coverage_missing` gains each item that
no winner of the pass with state `ok`, of any method, marks `checked`: the rule
`team-delivery`'s scripts apply (`RT` P2).

**3.7 Changed promises.** `VD.rebuild` gains a keyword whose default is today's result;
`unit["review_items"]` may hold `hand:` items; the gates' `metrics` gain three keys; a failed
green result may hold one more line. **To wave 7's `proof-team-2`** (`../wave-7/ORDER.md` 6.4):
3.3, 3.4 and 3.8, and `HC.PRESENTED`.

**3.8 The green gate's line** (H9). `_hand_beside(root, spec, failures) -> list[str]`: `line =
HC.failure_line(root, spec["cycle"], spec["story"], spec["head"])`, `HC` imported inside;
`""`: `failures` as given; else `failures[:1] + [line] + failures[1:]`, so `error` stays the
gate's first failure and the line is inside the cap of 20. The result's `passed`, `metrics` and
record are untouched; a gate that passed gains nothing. The source is the closure's
`delivery.hand_commits`, which `team-delivery`'s bring-in writes at a delivery's push and in
the survey, with team use on and off (`TDB` 3.4: a unit whose claim state is `none` is read
when team use is off).

## 4. Interfaces this unit needs

**At the base** (each opened). Part 1's names (`HC1` 3); `gatelib.{capped_failures, result,
_measured}`; `GW._measure`, `GR._measure`, `_Refused`, `_not_attempted`; `VD.{rebuild,
_rebuild, _compute}`; `SU.build`; `TH/runner_helpers.py`.

**Seams.** Real code: `gate-wave`, `gate-release` (`hg`), `verdicts-rest` (`hi::verdict`),
`story-rest`, `wf-wave`, `wf-verify` and `team-delivery` (`hw`).
`X/test_team_delivery__hand_commits.py`: four legs, `RT` T7 (a `pr` delivery, an `unreviewed`
adoption, a `pr` release, a slow remote). `X/test_flags_lifecycle__hand_commits.py`: the real
`release` packet holds the lines. Each skips, naming the unit and the promise, only while that
unit is not on the tree: on this base both run.

**EARLY CUT.** Every row is code on the base.

| Unit (state) | Needed, by name | Fixed in | Redo if changed |
|---|---|---|---|
| `hand-commits-1` (6) | `HC.{listing, refuse, review_items, unit_items, failure_line, changelog, PRESENTED}`; H7's keys | `HC1` 3 | 3.3, 3.4, 3.8 |
| `team-delivery` (6) | B1, B2 in `GW`; the items in `story.js`, `wave.js`, `verify.js` (B5, B6); `delivery.hand_commits`, written by its bring-in; `delivery.landed`, `merged_by.how` | `TDB` 2, 3.4, 3.6; `RT` P1, P2 | H1; `hw`; `hg::green` |
| `flags-story` (3); `team-handoff` (5) | `VD._rebuild(..., extra=)` and its statement in `_compute`; `SU.build`'s `review_items` statement. `_rebuild`'s keyword `given=None` and its branch; `_compute` passes it | `FS` 2, 3.5; `THO` 2 | H3, H4 |
| `release` (4) | `closure(C, "release")["release"]`: `commit`, `landed: [{branch, commit, pr}]`, `approved`; `RF.SECTIONS`, rows `("<name>", "<module>:<function>")`; `U/release_cmd_project.py`. Which commit `Landing.commit` holds in `pr` mode is written in this cut's notes | `REL` 3.4, 3.5; `RT` P7 | H5, `hg::release_real`; question 1 |
| `wf-wave`, `wf-verify` (4) | `runWave`, `gate()`, `WAVE_FILE`; `runVerify` | `WW` 3.7; `WV` 3.5 | `hw::wave`, `::release` |
| `flags-lifecycle`, `hub-deliver` (5); `flags-jobs` (4), `hub-gates`, `hub-run` (5) | Its row of `RF.SECTIONS`, and the caller that passes `repo=`; `_measure` of both gates and `GL` after their hunks | `FL` 2, H5; `O6` 1.2 | H1, H2, H5, H9 |
| The round that emits `commit.made` | Its statement of `GL`, where a gate records the head it measured | Its launch file | H9's place |

**The cut:** when the builders of `team-delivery`, `flags-story` and `team-handoff` are done
and that round is sealed, from `team-delivery`'s built tree, with the round and the batch
`co-spec-gates` on it.

**One home.** Read, never retyped: the listing and the items (`HC`), the failure cap
(`gatelib`). **Facts about tools:** `RT` T5. **WAVE 5 AS READ:** `RT` T8, as the close
corrected it.

## 5. Design decisions

- **D4.** Either code is an `ok` false answer before a job starts; the gate notes it and the
  checkpoint opens `blocked`, `environment` (`HC1` D4; `RT` P3).
- **D5.** A `hand:` item is judged pass by pass at each perimeter of `PRESENTED`, as the
  shipped `story.js` judges `review_items`; any counted reviewer's `checked` accounts. T-ITEMS'
  "in the first round" becomes "in each round whose range holds the commit". `TDC`.
- **D6.** The survey writes a patch only for an open story's own items (H4).
- **D10.** The green gate's line is information beside a failure, never a second failure: it
  is one line whatever the count, placed second, and absent from a passing result, so no
  caller that reads `passed`, `error` or the record changes.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A shallow clone; a rewritten range | `unmeasured`, `rewritten`: the gate's refusal, noted | `hg::shallow`, `::rewritten` |
| No remote; no hand commit | The keys with `[]`, `""`, 0; no file | `hg::off` |
| `hand` gives `None`; a `hand_commits` entry with no `commit` | the pass not ok, the `problems` line | `hi::unmeasured` |
| H9: the closure does not load, or an entry holds no id | The line `hand commits: not measurable: <why>`; the result otherwise as the base's | `hg::green` |

No broad `except` is added.

**5.2 Kill points and shared state.** A gate writes each patch by rename, then answers: after
a kill the next call writes all again. The verdict only reads.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** Closed: a reviewer's `coverage`, by
equality; the records, by `HC`'s grammar (`HC1` 5.4).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `D33-23` | 1 `hand_commits` in both gate results (D1): `hg::wave`, `::release`. 2 the patch: `hg::patch`. 3 the items, only `checked`: the tool (`hi::verdict`) with `team-delivery`'s scripts at the story, the wave and the release (`hw::story`, `::wave`, `::release`). 4 the release's records: `hg::release_real`. 5 the two codes, `environment`: `hg::shallow`, `::rewritten`, part 1's `hr::history`. 6 team use on or off: part 1's `hl::team_off`, `hg::green`. 7 a scenario a perimeter: `hw` | `fixed` |
| `d33-fix-2-C2-2` | Spec text: the two gate pages here, the survey's in part 1 | `fixed` |
| `D33-17`, `D33-34` (`team-delivery`'s); `D33-27` part 5 (`release`'s); `D33-5` (`team-claims`') | The readers in the gates and the story unit (`hi::unit`); the release's records (`hg::release_real`) | this unit's outcome file: built |

HC-1 to HC-4 are built and are no finding: HC-1 to HC-3 by `team-delivery`, HC-4 here (H9).
HC-5 to HC-7 are part 1's.

## 7. Tests

A refusal test first shows the input accepted. By hand, each example a case of its test
(`RT` T7): T-ITEMS (`hi::verdict`).

| Test | Proves | Break |
|---|---|---|
| `hg::wave`, `::release`, `::off`, `::patch`, `::schema` | Rows 2, 3, measured and served, against the schemas; the patch's bytes | Stamp the measured answer only; write the patch in place |
| `hg::shallow`, `::rewritten`, `::remedies`, `::release_real` | The No row, each through the real checkpoint: `blocked`, `environment`; `HC1` 3.6's remedies run, the gate then lists; row 6, the real `vsdd release` | Skip the shallow test; list on a rewritten range; read no release closure; write no `refused.json` |
| `hg::green` | Row 7, through the real `survey story` and `vsdd gate green`, team use on and off: `failures[0]` is the gate's own, `frozen test changed: <path>`; the next line holds the `<12>`; with no hand commit the base's bytes; a passing gate gains nothing; 5.1's row | Drop H9; put the line first; add it to a passing result |
| `hi::unit`, `::verdict`, `::unmeasured`, `::presented` | Row 4; 3.4; a gate call leaves no folder for a closed story; an item at each perimeter of `PRESENTED` and none for `multi` | Accept `not_checkable`; pass no `hand=`; drop H4, or its guard; drop `THO`'s `given` from `_compute`'s call |
| `hw::story`, `::wave`, `::release`, `::presented` | Row 4 on the shipped scripts, the real gate answer given to `wave.js` and to `verify.js`; each of the three scripts names a canned item in a prompt | Drop the `checked` filter in a copy; take `verify` out of `PRESENTED` |

This part's rows of `U/hand_commits_breaks.json`: first the breaks above, one at least for each
of H1 to H5 and H9. The environment is the template's; 1.4's rows go through `bin/vsdd`, real
jobs, the hook runner and the harness; no test rests on the temporary folder's place or pins a
table another unit adds to.

## 8. Order of work, and what the builder returns

(5) H1, H2: `hg`; (6) H3, H4: `hi`; (7) H9: `hg::green`; (8) H5, `hw`; (9) the cross tests, the
spec files, the breaks. Measured on: the new test files and part 1's; those section 2 names as
holding a hunk; `U/test_verdicts.py`, `U/test_team_handoff_*.py`, `U/test_gate_green.py`,
`U/test_status_report.py`, `tests/conformance`, `tests/lint`; `node --test` over `hw`,
`TW/team_delivery.test.mjs`, `TW/story.test.mjs`, `TW/wave.test.mjs`, `TW/verify.test.mjs`;
part 1's, `team-delivery`'s and `team-handoff`'s tables of breaks. H3, H4 and H9 change
story-path code: the real story run is made before the part lands. Return: the template's
seven items; by name, each test of another unit that pins a gate's `metrics` keys or a green
result's `failures`.

**Open questions.**
1. `release`: is `landed[i].commit` the head the branch took (the merge commit) or `R`? Planned
   for the first (`RT` P7); with the second `hg::release_real` lists the merge, and the cut's
   notes say which was built.
2. The user: hand commits at a hub (nothing joins the members' lists; HC-6).
