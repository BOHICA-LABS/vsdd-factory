# Resolutions: wave 6, the planning close

Written on 2026-12-02 by the close's integrator. Read: the three group returns
(`rewrite/findings/results/plan-wave6-{tree,team,duties}.json`, `result.integrated`), the three
group records, `REVIEW-cross-groups.md`, the six plans the groups wrote, the 32 notes of
`../launch/plan-wave6-close.json`, each taken as decided, wave 5 as its close left it (`../wave-5/`:
`ORDER.md`, `paths.txt`, `RESOLUTIONS.md`, `LAUNCH-NOTES.md` and the plans of `hub-deliver`,
`team-handoff`, `flags-approve` and `release-tools`), wave 7's `ORDER.md` and the passages of its
three group records that carry something here, the two pending records of the batch
`co-preview-lint`, and, for HC-4 and the table of tolerated ruff findings, the code of
`gates/gatelib.py`, `gates/gate_green.py` and `tools/check.py` at `df1669a3`. Written or corrected
here: the plans `docs-contrib.md`, `proof-drivers.md`; `lint-close.md`, `team-delivery.md`,
`hand-commits.md` and `flags-duties.md`, each now the plan of its unit's last cut; the new plans
`lint-first.md`, `team-delivery-a.md`, `hand-commits-1.md`, `flags-duties-a.md`,
`flags-duties-b.md`; `ORDER.md`, `paths.txt`, `LAUNCH-NOTES.md`; a paragraph at the head of each of
`RESOLUTIONS-{tree,team,duties}.md` with the sentences it names; this file; and `../ORDER.md`.
Nothing under `next/`, `rewrite/spec/`, `rewrite/history/` or `rewrite/tools/` was touched; the
ledger and the generated files are the orchestrating session's. Every plan is under 28,000 bytes
and keeps its eight sections.

"Fixed" means the plans and the wave's record now say it. Where the orchestrating session must
still act, the line says "carried:" and section 3 lists the act.

## 1. The cross review, one line a finding

| Id | Outcome | What was done |
|---|---|---|
| WC6-1 | fixed | Every cut cell, After cell and order row names the key wave 5's close gave. `team-delivery-a` is cut when `hub-deliver`'s builder is done, from its tree, and writes A1 to A5 onto `hub-deliver`'s `home=` statements. B7's hunk of `S/worktrees.py`, the release files, `hand-commits`' H2 and H5 are after `hub-deliver`. `flags-duties` (part C) is cut after `flags-approve` and `origin-proof`; `flags-duties-b` meets `flags-approve` as a plan. `lint-first`'s row of `S/unit_outcome.py` and `S/gate_evidence.py` names `team-handoff`, its row of `S/decisions.py` the three units of wave 5 (`ORDER.md` 1.2). `claim release` is `team-handoff`'s in `lint-close`'s table. `brown-hub`'s rehearsal waits for `hub-run` and `hub-deliver`. Each row of WAVE 5 AS READ is in section 6 |
| WC6-2 | fixed | `team-delivery` (part B) names `team-handoff` in its EARLY CUT (its 3.1, `hand_off` setting `delivery.pushed`; its 3.2, `vsdd claim release`), and its base is a join that holds `team-handoff`'s built tree; `sv:taken` and `sv:batch`, the tests that need them, are part B's. `team-delivery-a` stays cut from `hub-deliver`'s tree alone: it calls neither, and the code that makes a branch at the pushed head is tested on a closure the test writes |
| WC6-3 | fixed | `hand-commits` (part 2) is After `team-handoff`: its base, `team-delivery`'s tree, holds it. H3 lists the one changed statement, `_compute`'s call of `_rebuild`, with the three changes in order (`flags-story`'s `extra`, `team-handoff`'s `given`, `hand=`), and is held by `U/test_verdicts{,_rest_perim}.py` and `U/test_team_handoff_*.py`, run on that tree; a break drops `given` from the call (`ORDER.md` 1.2, 1.3) |
| WC6-4 | fixed | HC-4 is `hand-commits`' H9: one statement of `gates/gatelib.py::_measured` directly before `built = result(`, and `_hand_beside`, which puts `HC.failure_line(...)` second in a failed green result's `failures` (the cap of 20 lines keeps it; `error` stays the gate's own first failure). `HC.failure_line` is built by `hand-commits-1`. The source is `delivery.hand_commits`, which `team-delivery`'s bring-in writes with team use on and off. Test `hg::green`, through the real survey and gate, both ways; breaks: H9 dropped, the line put first, the line on a passing result. After `flags-story`, `hub-gates` and the round that emits `commit.made`. One spec sentence in `commands/gate-green.md`. HC-2 and HC-4 are out of its findings. The split in two plans keeps both far under 28 KB (`ORDER.md` 9.2) |
| WC6-5 | fixed; carried: one line for `origin-refusals` | (1) The live clause of `order::readers` skips, naming `origin-refusals` and its promise, while `step-results`' source holds no `getattr` form, and is owed at the meeting. (2) `origin-refusals` makes the whole change of the `_store` statement, the binding dropped with its own change of the call; `lint-first` does not touch `rules/step_results.py`; `RUFF_KNOWN` keeps that one row while the finding stands, and T15 holds the table current both ways; the row is removed by the unit synced second (`origin-refusals` holds it as a named hunk of `tools/check.py` in `paths.txt`); `lint-close` holds the table empty and drops the binding itself if it still stands (`ORDER.md` 9.3). (3) `never_emitted_problems` stays in `lint-first` as a function with fixtures and ships no exemption; the live assertion is `lint-close`'s T20, above the round; `NEVER_EMITTED` and LC-1 are gone |
| WC6-6 | fixed, by the review's second way; carried: the round's launch file, a person's setting | `lint-first` no longer changes `tests/lint/test_ci_workflow.py` and writes no `ci::collect`: both are `lint-close`'s (T13), cut above the round `ci-legs`, so one order holds, `ci-legs` then `lint-close`. What the round must keep is `ORDER.md` 9.4: a new test file under an existing directory falls in exactly one leg with no edit of `ci.yml`; the job `workflows` and its node line stay; it names the new required check names |
| WC6-7 | fixed | `lint-close` D17 plans the four as their outcome records give them: `METHOD_HEAD` only before a block, which it keeps; `BOUND_HEAD` and `PROPERTY_HEAD` keeping only an arrow, a function expression or an object literal; the member match only for `fs` bindings and object-literal bodies; the closed set brought from `refs/kept/fix-preview-r2-2`; a `try` case; one `TAIL_WORD`; the two false docstring sentences. T23 has a test and a break for each. `tests/lint/test_preview_catch_lint.py` and `tests/unit/co_preview_lint_breaks.json` are its hunk lines; its base holds the batch's sealed commit. The four ids are in its findings (`ORDER.md` 5) |
| WC6-8 | fixed | `team-delivery`'s set runs every `TW/*.test.mjs` on its base that runs `story.js`, `wave.js` or `verify.js`; `hand-commits`' set runs `TW/team_delivery.test.mjs`; `team-delivery-a`'s every one that runs `story.js` (section 4; the plans' sections 8) |
| WC6-9 | fixed | `ORDER.md` 1.2, the row of `UL`: no bound changes in this wave; `flags-duties-a` lifts L9, `hand-commits-1` changes no line. `lint-close`'s table takes of `hand-commits-1` its three sections and `test_hand_commits_methods.py`, of `flags-duties-a` `[L-FLAG]` and L9; its D11 says the views allow `##` sections between `## Steps` and `## Do not` (T19 has the case) |
| WC6-10 | fixed | `paths.txt` names each file of `lint-first` and `lint-close` on a line of its own, `own` for a new file and `hunk` for a changed one, split between the two keys; no directory glob over `tests/lint` or `tests/e2e/proofs` |
| WC6-11 | fixed | `ORDER.md` 1.2 has the rows of `AF`, `test_lint_xref.py`, `test_roster_lint.py` and `test_agents_analysis_files.py` with `release-tools`' and `hub-run`'s hunks by function; the comments of `paths.txt` name them; the unit that lands second syncs and keeps both |
| WC6-12 | fixed; carried: one cell of wave 7's order file | `ORDER.md` 9.2, "For wave 7": the items and `coverage_missing` are the script's; the `blocked` end on a `history_` answer is the checkpoint's, seen only through the real `checkpoint`. `team-delivery` 3.6 says so |
| WC6-13 | fixed | `docs-contrib` lands after `lint-first`, synced onto it (its section 4; the cuts row; `LAUNCH-NOTES.md`) |
| WC6-14 | fixed | One row of THE ORDER OF THE CUTS: every other builder of the wave, twelve units of waves 3 to 5, the two rounds and six batches; `lint-close.md` 4 says the same |
| WC6-15 | fixed here; carried: one bullet for `release-tools` | `docs-contrib` codes against P1 and holds it by `xr::first_release`, owed at the meeting (`ORDER.md` 6.4, 9.6). Wave 5's plan still pins no such case: section 3, item 3 has the bullet |
| WC6-16 | fixed | Promise 3 of `ORDER.md` 6.1, in both plans: a delivery that answers `queued` ends the story run `partial` with no decision and a `workflow` next; row 5 of the driver's loop types `drive` again, and `dr::loop_examples` has the case. The first rehearsal with a remote shows whether the double ever queues (`LAUNCH-NOTES.md`, item 16) |

## 2. Findings the group integrators left open, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG6-tree-2 | fixed; carried: the bullet of section 3, item 3 | `docs-contrib` cites `release-tools` 3.1, 3.2 and D6 and states P1; `xr::first_release` asserts it. WC6-15 |
| WG6-tree-3 | fixed; carried: one line of `../wave-3/paths.txt` | `lint-first` is cut at once (ruled). The orders are `ORDER.md` 1.2; the ruling on `_store` is 9.3. `rules-bash`'s line: section 3, item 4 |
| WG6-tree-13 | fixed; carried: `../SHARED-FILES.md` | The registry stays on the additive list (`ORDER.md` 9.5). The sentences: section 3, item 5 |
| WG6-tree-14 | fixed; carried: one sentence of `../SHARED-FILES.md` | `docs-contrib`'s three lint files are `own` lines of `paths.txt`; neither lint unit touches them |
| WG6-team-3 | fixed | Ruled: `WF/verify.js` is opened to `team-delivery`'s B6 as one named hunk, with `tests/lint/test_verify_workflow.py`; `HC.PRESENTED` is `("story", "wave", "verify")`; `D33-23` is fixed in this wave and HC-2 is built (`ORDER.md` 9.2) |
| WG6-team-19 | needs-a-person | The user's: which perimeter reviews a hand commit of a hub's member. Built at the default: none does, and the packet of a wave or a release at a hub says so in one line (`hr::packet`). Section 5, question 5 |
| WG6-duties-14 | fixed | Ruled: no real run is a condition of `proof-drivers`' close; the rehearsals are one series with wave 7's, items 13 to 18 of `LAUNCH-NOTES.md`, "For the orchestrating session at a cut" |
| WG6-duties-1 | fixed | The asked rows N3 and N8 to N12 stand in `proof-drivers.md`; `ORDER.md` 2 and 9.7 carry the split with wave 7's checks. The two sentences that are the user's are questions 6 and 7 of section 5, built at their defaults |
| WG6-duties-3 | fixed | `ORDER.md` 1.1, 2, 3 and `../ORDER.md` 4 are written: one unit, cut when `origin-proof`'s builder is done; the hub half first runs at the sync onto `hub-run` and `hub-deliver` |
| WG6-duties-4 | fixed | The hunk of `sample-project.md` is granted to `proof-drivers` (a line of `paths.txt`), with the sentence of `flags-duties` 3.5; PD-1 is not written |
| WG6-duties-5 | needs-a-person | Run 3's sentence of `proof-brownfield.md` waits for the user's answer on the import fixture; `legacy-tally` is built as the stand-in, and the page's run 3 is not edited. Section 5, question 2 |
| WG6-duties-13 | fixed; carried: one count | Every path and hunk of both plans is a line of `paths.txt`. FD-3's count in `plugin-release.md`: section 3, item 3 |

**Group resolutions the close changed,** because a ruling or the cross review came after the group
closed. WG6-tree-3: part A is cut at once, not After `origin-refusals`. WG6-tree-5: the two
remainders of `WR-ci-8` and `WR-ci-12` are built by `lint-close`, not in part A. WG6-tree-8: the
unit removes its own clause of `[L-DOC].open` and sets no fixed text. WG6-team-6 and -13: "the
second stage of `hub-run`" is `hub-deliver`. WG6-team-1, -2: the scripts' statements stand at three
perimeters, `verify.js` among them. WG6-team-5: B7 is sanctioned. WG6-duties-3: the hub half also
waits for `hub-deliver`.

## 3. For the orchestrating session

1. **The cuts.** `ORDER.md`, THE ORDER OF THE CUTS, gives each key its cut, its tree and what is
   owed at a meeting; `LAUNCH-NOTES.md`, "For the orchestrating session at a cut", what to read
   first and the rehearsals. `lint-first`, `docs-contrib` and `flags-duties-a` are cut at once.
2. **`origin-refusals` (wave 4), one line for its launch notes or its next fix round**
   (`ORDER.md` 9.3): "`origin-refusals`: in `rules/step_results.py::_store` your change of the
   `store_step` call also drops the binding `stored =`, which nothing reads: the statement has
   one writer, you. Ruff then reports no `F841` there; if `lint-first` is on your tree, remove
   the row `plugins/vsdd-factory/py/vsdd/rules/step_results.py` from `RUFF_KNOWN` in
   `tools/check.py` (your one hunk there: `wave-6/paths.txt`), else `lint-first` removes it at
   its sync."
3. **`release-tools` (wave 5), two bullets for `../wave-5/LAUNCH-NOTES.md`.** (a) P1: "`release-tools`:
   one more case of `rl::changelog` (D6): one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag
   `vsdd-factory--v1.0.0` and no `## [Unreleased]`: `prepare 1.0.0` answers `prepared`,
   `files.changelog` `already`, and writes `TESTED_THROUGH`; the heading whose tag is absent is
   judged before R1. `docs-contrib` (wave 6) ships exactly that changelog, and its
   `xr::first_release` runs the case when the two units meet." (b) FD-3: "`release-tools`: 'the
   six `story` legs' of your 3.3 and of your hunk of `plugin-release.md` reads 'the `story` legs':
   `flags-duties` (wave 6) adds a seventh, `behind-flag`, and `proof-team-2` (wave 7) an eighth."
4. **`rules-bash` (wave 3):** its line of `../wave-3/paths.txt` for `hooks/registry.py` reads "its
   two rows at their place in `tables/rules.toml`" (between `merge-guard` and `spike-bounds`) in
   place of "before `# <<< rules`", once `lint-first` has landed; the same holds for any later
   unit that adds a rule row.
5. **`../SHARED-FILES.md`,** three sentences (`RESOLUTIONS-tree.md` 4, item 4, word for word): the
   row "Hook rule rows in `H/registry.py`"; the paragraph "The additive list"; the row of
   `test_roster_lint.py`. And one more row: "`WF/verify.js`: opened in wave 6 to one hunk of
   `team-delivery`, the hand items in `review(k)`."
6. **The triage,** `rewrite/findings/triage/widen-wave6.json`, re-keyed by `ORDER.md` 5:
   `LINT-F3`, `WR-lint-15`, `fix-lint-C2-1`, `S5B-agents-3`, `L2-b6-1`,
   `widen-agents-support-r3-C2-1`, `PR8-6` to `lint-first`; `d33-fix-2-C2-4`, `WB-delivery-pr-3`
   to `team-delivery-a`; `D31-5` to `flags-duties-a`; every other entry keeps its key. When the
   landing's record is made, the ten pending ids join it as `ORDER.md` 5 gives them (eight to
   `lint-first`; `WR-agents-reviewers-C1-3` and `WB-prelude-4` to `lint-close`), with
   `WR-spike-bounds-C1-6` for `lint-first` and the four of `co-preview-lint` for `lint-close`.
   The record of `WB-prelude-4`, which names `step-methods.toml`, is corrected: the column
   `findings = true` stands in `methods.toml`.
7. **Two rounds to write.** (a) `ci-legs`, as `ORDER.md` 9.4 asks, below `lint-close`. After it,
   the new required check names go into the repository's branch protection: a person's setting.
   (b) The round that emits `commit.made` (`ORDER.md` 9.5), cut once `flags-story` is built,
   below `hand-commits` and `lint-close`.
8. **Reads at a cut.** `Landing.commit` in `pr` mode, on `release`'s built tree, before
   `team-delivery` and `hand-commits` are cut (`RESOLUTIONS-team.md` P7). The names `BR`, `TM` and
   `HC` built, for the cuts of the second parts. The anchors of `flags-duties`' C1 on the tree
   that holds `co-e2e` and `origin-proof`.
9. **The real runs.** The real story run for every unit of `ORDER.md` 1.3 and for
   `flags-duties-a` and `hand-commits-1`; `tier.py --legs behind-flag` for `flags-duties`; the
   rehearsals of `LAUNCH-NOTES.md`, items 13 to 18; the probe of REL-5 on the user's word.
10. **Wave 7.** Its After cells and cuts name `team-delivery`, `hand-commits`, `flags-duties` and
    `lint-close`: each is the key of its unit's last cut, so those cells stand. "The units that
    build HC-2 and HC-4" are `team-delivery` and `hand-commits`. One cell to correct in
    `../wave-7/ORDER.md` 6.4 (the row of HC-1): "and ends `blocked`, `environment` on a gate
    `error` beginning `history_`" is the checkpoint's, by `hand-commits-1`'s row, not `wave.js`'s
    (`ORDER.md` 9.2). `docs-user-1` codes against `lint-first` for `SL.link_targets`.
11. **PT-3** (`../wave-7/RESOLUTIONS-teamproof.md` 2.4; M6) is a light round of this session's,
    before the proofs' commit and before `proof-team-3` is cut. No unit of wave 6 builds it, and
    none changes `state/cmd_init.py`.
12. **`../PACKAGES.md`:** B6 is built by `lint-first` and `lint-close`; M4 by `team-delivery-a`,
    `team-delivery`, `hand-commits-1`, `hand-commits`; F4 by `flags-duties-a`, `flags-duties-b`,
    `flags-duties`; the unit count is 111. Not edited here.
13. **The spec round and the close-out list** take the labels of section 7 when their units land.
14. **The size cap** (D42): each plan states its bytes (`ORDER.md` 4); the wave ships about
    88,000 bytes, most in the team units.

## 4. For make_unit_args_w6.py

What the launch of a unit of this wave needs that `rewrite/tools/make_unit_args_w4.py` does not
write. The readers of `make_unit_args_w3.py` (`section`, `table_rows`, `after_units`, `notes_for`,
`cut_items`) and of `make_unit_args_w2.py` (`bullets`, `pytest_set`) read this wave's three files
unchanged: that was run at the close (eleven rows of each table; one bullet and one to seven cut
items for every key; `unit_scope.rules` parses `paths.txt`, 255 lines, no `own` path twice).

**Fields.**
- `plan`: `rewrite/plans/widen/wave-6/<key>.md` for every key. The four keys that keep a unit's
  name (`lint-close`, `team-delivery`, `hand-commits`, `flags-duties`) have the plan of that
  unit's last cut under the old file name.
- The units table: the section of `wave-6/ORDER.md` whose heading begins `4. The units`, as in
  waves 4 and 5; no row uses "The same, and ...", and no key cell holds "(wave".
- The cuts table: the section whose heading begins `THE ORDER OF THE CUTS` (no number), one row
  a key, six cells: `Key`, `Cut when these builders are done`, `From which tree`, `Coded against
  a plan`, `Tests that skip until`, `Owed at the meeting`. In the second cell the backticked
  names are the units whose mark `built` the cut waits for ("None: at once" for three keys;
  `survey-build` for `hand-commits-1`, where the word after it says the unit must be closed and on
  the stack). In the third, the backticked names before the words "with the batch" are the units
  whose built trees make the base, in join order; those after are close-out batches (`co-...`)
  and, for `lint-close`, the round `ci-legs`, which must be on it; "the round that emits
  `commit.made`" is a second round, named in words ("The stack's top" for four keys). In the
  fourth, the backticked names are the units the builder is told are plans.
- The notes file: `rewrite/plans/widen/wave-6/LAUNCH-NOTES.md`; the path file the shared text
  names: `rewrite/plans/widen/wave-6/paths.txt`.
- The After cells name units of five order files: `../wave-2/ORDER.md` and `../wave-3/ORDER.md`
  (section `2. The units`), `../wave-4/ORDER.md` and `../wave-5/ORDER.md` (section `4. The
  units`) and this wave's. Two names are in none: `ci`, a unit of wave 1, and the round
  `ci-legs`. The words "the agents" in `flags-duties-a`'s cell stand for the six agent units of
  wave 2, as `after_units` reads them.

**Checks that differ.**
- A unit is not cut when its After units have landed, but when every unit of the second cell of
  its cuts row is `built`; the units of its After cell that are in neither that cell nor on the
  stack are plans, and the tool must not stop on them.
- The base is not `refs/widen/<key>/onto` of a worktree cut from the trunk: it is the stack's
  top, the commit of a built tree, or of the join, that the third cell names; a batch or a round
  named after "with the batch" must be an ancestor of it.
- `lint-close` is refused while `rewrite/plans/widen/launch/ci-legs.json` is absent.

**The sentence that replaces "Your worktree is cut from the trunk commit ..."**, by kind of base;
`<plans>` is the fourth cell's names.
- The stack's top (`lint-first`, `docs-contrib`, `flags-duties-a`, `hand-commits-1`): "Your
  worktree is cut from the commit <base>, the top of the stack of closed units above the trunk
  (with the close-out batch <batch> on it): it holds what has landed of the widening (<LANDED>)
  and every closed level of the stack. No unit of your row of
  rewrite/plans/widen/wave-6/ORDER.md section 4 that is not closed is in it: <plans> are plans to
  you, as your row of THE ORDER OF THE CUTS says; a test of yours that needs one of them skips,
  naming it, and your unit is synced onto each when it closes."
- One unit's built tree (`proof-drivers`, `team-delivery-a`, `hand-commits`): "Your worktree is
  cut from the commit <base>, the built tree of <unit> (with <the batches and the round> on it):
  its builder is done and its review is not, and below it stand the units it was cut from and
  the stack. Read that unit's code as your tree holds it; a name its review changes reaches you
  when your unit is synced onto it at its close. <plans> are plans to you, as your row of THE
  ORDER OF THE CUTS of rewrite/plans/widen/wave-6/ORDER.md says."
- A join (`flags-duties-b`, `flags-duties`, `team-delivery`, `lint-close`): "Your worktree is cut
  from the commit <base>, a join of the built trees of <units, in order> (with <the batches and
  the rounds> on it): each of those units' builders is done and its review may not be. Read
  their code as your tree holds it; a name a review changes reaches you when your unit is synced
  onto that unit at its close. <plans> are plans to you, as your row of THE ORDER OF THE CUTS of
  rewrite/plans/widen/wave-6/ORDER.md says."

**Each unit's own tests,** for the builder's line and the reviewer's and the confirmers' sets.
`pytest_set(key)` gives the test files of the unit's lines of `paths.txt` outside `tests/lint`
and `tests/cross`, then the spine. Beside it, the held files a plan names and does not edit, and
the node suites:

| Key | Added to its set |
|---|---|
| `lint-first` | THE WIDER SET, in place of the spine's four files: `tests/lint`, `tests/hooks` (whole), and `tests/unit/test_story_ready.py`, `test_e2e_fixture.py`, `test_session_rules_rules_cmd.py`, `test_observe_event_types.py`, `test_catalogue_new.py`, `test_state_decisions.py`, `test_state_gate_evidence.py`, `test_checkpoint_mapping.py`; then `tools/build.py --check` and `tools/check.py static` |
| `lint-close` | The same wider set, with `tests/unit/test_release_tools_x3.py` and `tests/hooks/test_step_results.py`; then `tools/build.py --check` and `tools/check.py static`, green but for the one `SKIP` line of `gen_reference` while `tools/gen_reference.py` is absent |
| `docs-contrib` | Nothing beyond the spine (its tests are under `tests/lint`); `tools/check.py static` once |
| `team-delivery-a` | `tests/unit/test_delivery_pr_*.py`, `tests/unit/test_delivery_governed_*.py`, `tests/unit/test_hub_deliver_*.py`; `node --test` on `tests/workflows/team_delivery.test.mjs`, `story*.test.mjs` and every other `*.test.mjs` of its base that runs `story.js` |
| `team-delivery` | `tests/unit/test_team_delivery_branch.py`, `test_gate_wave_*.py`, `test_survey_plan_frame.py`, `test_worktrees.py`, `test_survey_upkeep_*.py`, `test_team_claims_*.py`, `test_team_handoff_*.py`, `test_release_*.py`; `node --test` on every `tests/workflows/*.test.mjs` of its base that runs `story.js`, `wave.js` or `verify.js` (`flag.test.mjs` where it stands) |
| `hand-commits-1` | `tests/unit/test_status_report.py`, `test_status_cmd.py`, `test_doctor_table.py`, `test_survey_plan_*.py`, `test_survey_build_*.py` |
| `hand-commits` | `tests/unit/test_hand_commits_list.py`, `test_hand_commits_rows.py`, `test_verdicts.py`, `test_verdicts_rest_perim.py`, `test_team_handoff_*.py`, `test_gate_green.py`, `test_gate_wave_*.py`, `test_gate_release_cli.py`, `test_story_unit.py`, `test_status_report.py`, `tests/conformance`; its two cross tests, which run on its base; `node --test` on `tests/workflows/hand_commits.test.mjs`, `team_delivery.test.mjs`, `story.test.mjs`, `wave.test.mjs`, `verify.test.mjs` |
| `flags-duties-a` | `tests/hooks/test_skills_authoring_calls.py`; `tools/check.py static` once |
| `flags-duties-b` | `node --test` on `tests/workflows/flag.test.mjs` and the suites of `story`, `plan`, `spec`, `feature` and `maintain` |
| `flags-duties` | `tests/unit/test_e2e_*.py`, `tests/unit/test_origin_proof_*.py` |
| `proof-drivers` | `tests/unit/test_e2e_probe.py`, `test_e2e_story_driver.py`, `test_origin_proof_driver.py` |

A cross test of a unit that is cut without its provider is not in its set and first runs at the
meeting (`docs-contrib`'s `xr`, `lint-first`'s `X/test_e2e_smoke__lint_close.py`).

**The files that walk what a unit registers.**
- A command: no unit of the wave registers one, so no file that walks `dispatch.commands()` joins
  a set.
- A status section (`hand-commits-1`): `tests/unit/test_status_report.py`, `test_status_cmd.py`,
  `test_doctor_table.py`, `test_team_sync_report.py`.
- A row of the survey, checkpoint or packet tables (`hand-commits-1`, `team-delivery`): the
  spine's `tests/unit/test_story_ready.py`, and `tests/unit/test_survey_plan_*.py` and
  `tests/unit/test_survey_build_*.py` as the unit's tree holds them.
- A hook rule row moved (`lint-first`: the order of `RULES`): `tests/hooks`, whole, and
  `tests/unit/test_session_rules_rules_cmd.py`.
- A row of a release table (`team-delivery`: `RL.PARTS`; `hand-commits`: `RF.SECTIONS`):
  `tests/unit/test_release_*.py`.
- A schema edited (`team-delivery-a`, `team-delivery`: `delivery-data`, `closure-record`;
  `hand-commits-1`: `gate-result`, `wave-gate-data`, `status`): the schema fixture walk
  (`tests/unit/test_schema_fixtures*.py` as the tree names it), `tools/build.py --check`, and
  `node --test` on `tests/workflows/universal.test.mjs`, which reads the stamped prelude.
- A check row (`flags-duties-a`: `[L-FLAG]`): `tests/lint/test_lint_homes.py`, in `tests/lint`.
- A leg of the story tier (`flags-duties`): `tests/unit/test_e2e_story_{legs,tier}.py`,
  `tests/lint/test_e2e_story_workflow.py`.

**Each unit's table of breaks,** run with `rewrite/tools/run_breaks.py <key> <table>`:

| Key | Table | Also runs |
|---|---|---|
| `lint-first`; `lint-close` | `next/tests/lint/lint_close_breaks.json` (the first creates it); `lint-close` also `next/tests/unit/co_preview_lint_breaks.json` | - |
| `docs-contrib` | `next/tests/lint/docs_contrib_breaks.json` | - |
| `team-delivery-a`; `team-delivery` | `next/tests/unit/team_delivery_breaks.json` | `delivery_pr`, `hub_deliver`; the second also `wf_wave`, `wf_verify`, `team_handoff` |
| `hand-commits-1`; `hand-commits` | `next/tests/unit/hand_commits_breaks.json` | The second also `team_delivery`, `team_handoff` |
| `flags-duties-a`; `flags-duties-b`; `flags-duties` | `next/tests/unit/flags_duties_breaks.json` | - |
| `proof-drivers` | `next/tests/unit/proof_drivers_breaks.json` | - |

The table's name is not the key with underscores for six keys: the tool takes it from this
table, or from the one line of `paths.txt` of that key that ends `_breaks.json`.

**What else a builder of this wave must be told.**
- The first six bullets of "Every unit" are this wave's and replace wave 4's first four; the
  last two are new.
- The owed column of its cuts row, word for word, as "what is owed when you meet <unit>".
- For a key that is a later cut of a unit: the earlier cut's names as built (`BR`, `TM`; `HC`),
  written by the orchestrating session as a line of its bullet before the cut.
- For `team-delivery` and `hand-commits`: the answer on `Landing.commit` (section 3, item 8).
- For `lint-close`: the new check names of `ci.yml` as the round `ci-legs` left them.

## 5. Questions for the user

Each is planned and built at its default; the plans stay as they are. needs-a-person; none blocks
a cut.

| # | Question | Default the plans build | What a different answer changes |
|---|---|---|---|
| 1 | A development dependency on a CommonMark parser for the lint's Markdown readers (`WR-lint-15`) | None: `lint-first` reads Markdown by hand on a stated grammar, standard library only, and says what it does not read | A parser as a development dependency: the readers of D6 are replaced, `uv.lock` changes |
| 2 | Is E4's import fixture cut from a project of the user's? | No: `legacy-tally`, shaped on the importer's own test layouts; no content of a real project enters the repository; run 3's sentence of `proof-brownfield.md` is not edited | Yes: the user supplies what may be committed; the recipe's `[state]` files change, and the page's sentence stays as it is |
| 3 | Do headless sessions run with the plugin's MCP servers (`../wave-4/RESOLUTIONS.md` 5, question 6)? | No: `--strict-mcp-config` stays in every session's line | Yes: only what the caps `story` and `spike` name changes, through `PS` |
| 4 | The secret `ANTHROPIC_API_KEY` (question 7 there) | `RELEASING.md` names it and `CLAUDE_MP_PAT` by name alone, and keeps the pin job, as the release tooling builds them | Another answer changes two items of `RELEASING.md` |
| 5 | Which perimeter reviews a hand commit of a hub's member, and where is its item shown (WG6-team-19)? | None: a member's gate lists its hand commits, the `multi` verdict has no item, and the packet of a wave or release at a hub says so | A design for the hub: the joined answer and the `multi` verdict carry items (HC-6) |
| 6 | E3 with a remote or without | Without: the recipe `empty` has no remote and the `gh` double is on `PATH`, never called; `proof-greenfield.md` asserts three typed decisions | With: `remote = true` for `empty`, a CI chore and a fourth decision; the page's sentence changes |
| 7 | Run 1's hand commit, and the last paragraph of `proof-brownfield.md` | `brown-ingest` pushes one commit with a new lint failure; the paragraph reads "only run 1 holds such a commit" (`RESOLUTIONS-duties.md` 3.3) | The act `commit` leaves `brown-ingest`; `proof-brown`'s B2 and B3 lose their turn |
| 8 | The probe of REL-5 writes on a real host (`gh release create --verify-tag` on a scratch repository): may it run? | `team-delivery` is built as on a yes (the host's release page); nothing is written on a host until the user's word | A no of the probe, or no probe: a light round takes step 8 out, M-HOST stays, REL-5 is `not-fixed` |
| 9 | A pull request the host merges later (`queued`): who asks the host again? | The next delivery of that story, not the survey (`team-delivery-a` D6); `stuck` shows such runs to a person | The survey asks: one more remote call in the survey's budget |

Ruled, and no longer a question: D4 of `flags-duties-a` (a person names the intent of a flag
request; that `feature route` could take the kind from `flag_change` is not built in 1.0);
delivery in a hub's members in the proof (local; the double keyed by repository is not built in
1.0); the cost of the seventh story leg; `WF/verify.js` opened.

## 6. WAVE 5 AS READ: each row marked "no", against wave 5 as its close left it

Read against `../wave-5/ORDER.md` (`O5`), `paths.txt` and the plans named. No plan of wave 5 is
still un-integrated: none of these rows stays open.

| Plan of this wave, table | Row: the wave-5 plan and the name taken | Found | Changed here |
|---|---|---|---|
| `team-delivery`, `RT` T4, row 1 | `team-records.md` 3.4, 3.5: `hand_off` sets `delivery.pushed`; `vsdd claim release <scope>`; `S/claims.py` keeps `state_of`, `read` | Moved to `team-handoff` (its 3.1, 3.2; `state/handoff.py` and `state/cmd_claim_release.py` are its `own` lines, with a hunk of `claims.py` for `WAYS`); `state_of` and `read` stay `team-claims`' | `team-delivery.md` 4 names `team-handoff`, and its base holds it (WC6-2) |
| `team-delivery`, `RT` T4, row 2 | `wf-release.md` 4: `release.js` reads `{ok, error, state, version, tag}` | Unchanged (`O5` 6.1, row 1; 6.4) | Nothing |
| `team-delivery`, `RT` T4, row 3 | `hub-run.md` 2, 3.6: `home=None`, `deliver.home_of`, the statements of `D/`; `flags-lifecycle.md` 2: H2, H5 | The `D/` statements and `deliver.home_of` are `hub-deliver`'s (its 2, 3.1); H2 and the row `flags` stay `flags-lifecycle`'s | `team-delivery-a.md`: base and EARLY CUT (WC6-1) |
| `hand-commits`, `RT` T8, row 1 | `flags-lifecycle.md` 2, H4, H5: `detail["_kind"]`, `detail["_unit"]`; the row `("flags", ...)` | Unchanged: H4 sets both keys in `packet.open_unit_decision`; the row is last in `SECTIONS` (`O5` 6.2) | Nothing |
| `hand-commits`, `RT` T8, row 2 | `hub-run.md` 2, P9: a row of `RF.SECTIONS` is `fn(root, cycle, *, repo="")` | The caller that passes `repo=` is `hub-deliver`'s hunk of `release_files.py` (`O5` 1.1, 9.3) | H5 is after `hub-deliver`; `HC.changelog` keeps the keyword |
| `hand-commits`, `RT` T8, row 3 | `wf-release.md` 1.3: `release.js` reads no hand commit | Unchanged | Nothing |
| `lint-close`, `RS` L5, row 1 | `wf-release.md` 3.4; `hub-run.md` 3.1 to 3.3, 3.5; `team-records.md` 3.5: `release.js`; `multi.js` and four commands; `claim release` | `claim release <scope> [--cycle <id>]` is registered by `team-handoff` (`O5` 6.2); the rest unchanged | `lint-close.md` 4 names `team-handoff` |
| `lint-close`, `RS` L5, row 2 | `release-tools.md` 2, 3.5: `design_path`; `MANIFEST.toml` lists `tables`, `commands`, `topics` | The list is wider: `tables`, `schemas`, `commands`, `topics`, `packaging`, `workflows` (`O5` 6.1, row 6) | The sixth bullet of "Every unit" |
| `lint-close`, `RS` L5, row 3 | `release-tools.md` 3.2: `tag_name(version)`, `vsdd-factory--v<version>` | Unchanged. New from wave 5's close: RT-F7 and RT-F8 are handed to `lint-close` with RT-F3 (`O5` 9.7) | `lint-close.md` builds both, with the two hunks of `U/test_release_tools_x3.py` |
| `docs-contrib`, `RS` C1, rows 1 to 3 | `release-tools.md` 3.1, 3.3, 2: `prepare`'s arguments, writes and refusals R1 to R6; the eight job ids, the push to `main` and `develop`, `skip_e2e`, the two secrets, an empty `CLAUDE_MP_PAT` warns and skips | Unchanged; one step added to `verify` (`tools/release.py notes --out`), which changes no id (`O5` 9.6) | Nothing |
| `docs-contrib`, `RS` C1, row 4 | 3.1, 3.2, D6, 1.3: the `## 1.0.0` heading is this unit's; P1 asked | D6 pins `1.0.0` with one entry under `[Unreleased]`, not the bare heading with no tag: P1 is still in no case | Carried: section 3, item 3 (WC6-15) |
| `docs-contrib`, `RS` C1, rows 5, 6 | 2, 3.5, D1: the four paths, `tests/design/`; `origin-proof.md` 3.5: `prepare` alone writes the tested version | Unchanged (D1 stands: no copy of the design is committed; `prepare`, run again, rewrites the line alone) | Nothing |
| `flags-duties`, `RD` 4.1 (marked yes) | `flags-lifecycle.md` 3.2, H1: stage 2 | Stage 2 is the unit `flags-approve` (`O5` 9.1) | `flags-duties-b.md` and `flags-duties.md` 4 |
| `proof-drivers`, `RD` 3.5 (marked yes) | `hub-run.md` 1.4, 3.3, 3.5: the hub commands | Unchanged; delivery in a member is `hub-deliver`'s | `proof-drivers.md` 1.3, 4.3 |

Found beside the tables: `S/verdicts.py::_rebuild`, which `team-handoff` changes and no table of
this wave named (WC6-3).

## 7. Without an owner, and findings with no unit to come

For the orchestrating session to triage; the close invents none.

- **`widen-spec-round-2-C2-2`** (ledger; `left-for-builder`, minor; no packages). The tools cell
  of `[rules.read-walls]` in `rewrite/spec/tables/rules.toml` lacks `SubagentStop`.
- **`widen-spec-round-2-C1-6`** (ledger; `left-for-builder`, minor; no packages).
  `rewrite/spec/commands/checkpoint.md` states the notify channel contract a second time.

**Findings the plans write whose package has no unit to come,** each a sentence or a small change
with its text in the plan named; for the spec round or a close-out batch when the unit that
writes it lands: FD-1 (F3, G5, W6: the intent of a flag request, `flags-duties-a.md` 6); FD-2
(K2); FD-3 (E2, B6, R1; its count in `plugin-release.md` is section 3, item 3); HC-5 (G7); HC-6
(G7, W12: the hub, with question 5); HC-7 and TD-2 (S3); TD-1 (M4's open list); LC-2 (A6b); LC-3
(B6: what the Markdown readers do not read); PD-3 (G4a: not built in 1.0, a stated limit); PD-4
(E2: four public names); DC-OPEN-1 (D3). DC-F1 (D2) goes to `docs-user-3`.

## 8. Probes owed

No plan builds on an answer but REL-5's, which is built as on a yes. Each line: what a yes and a
no change.

| Probe | Yes | No |
|---|---|---|
| REL-5, on the user's word: `RESOLUTIONS-team.md` T1's four calls on a scratch repository of a real host | Step 8 stands as built | A light round: step 8 out, M-HOST stays, `rl:protected` with `release.github_release = false`, REL-5 `not-fixed` |
| A plain reply typed by `-p --resume <id>` continues a skill's conversation (rehearsal 1) | The opening rows stand | The openings become `terminal vsdd init --auto-allow extended` and one `session` row: data, in this wave's scripts and wave 7's |
| The cheap tier delivers a story behind a flag within 12 agent starts (`flags-duties`' first real run) | The leg stands | The leg's cap or tier changes in a light round; the cost of the leg is then measured again |
| `release.yml` first runs at the release of 1.0.0 (X5) | `RELEASING.md` stands | A round on R1, and `RELEASING.md` follows the file |

## 9. Units moved, and what waits for what

Changes of `../ORDER.md`; no unit changed its wave.

- **Five new units,** the hundred-and-seventh to the hundred-and-eleventh, each a row of section
  4, all in wave 6: **`lint-first`** (B6; cut at once), **`team-delivery-a`** (M4; After
  `hub-deliver`, `flags-lifecycle`, `team-claims`, `team-records`), **`hand-commits-1`** (M4;
  After `survey-build`), **`flags-duties-a`** (F4; cut at once), **`flags-duties-b`** (F4; After
  `flags-lifecycle`, `wf-plan`, `wf-feature`, `wf-maintain`, `flags-duties-a`). Wave 6 has
  eleven units and `close-out`; the header says 111, and the window table 12 for the wave.
- **`lint-close`** (6): its row is the second unit; it waits for every other unit of wave 6, the
  round `ci-legs` and the round that emits `commit.made`. **`team-delivery`** (6): its row is the
  second cut; After gains `team-delivery-a`, `hand-commits-1`, `survey-upkeep`, `release`,
  `wf-wave`, `wf-verify`, `flags-jobs`, `hub-gates`, `hub-run`, and loses `team-records` (below
  `team-delivery-a`) and `wf-release`. **`hand-commits`** (6): the second cut; After gains
  `flags-story`, `team-handoff`, `flags-lifecycle`, `hub-deliver`, `hand-commits-1`,
  `team-delivery`, and loses `wf-release`. **`flags-duties`** (6): the third cut; After is
  `flags-approve`, `origin-proof`, `flags-duties-a`.
- **`proof-drivers`** (6): After is `origin-proof` and `e2e-story`; `e2e-smoke`, `hub-run`,
  `hub-deliver`, `wf-release` and `team-delivery-a` are met as plans.
- **`docs-contrib`** (6): cut at once; it lands after `lint-first`; `release-tools` is met as a
  plan.
- **Section 6:** the row of wave 6 names `hand-commits-1` and `flags-duties-a`, and a second row
  points at `wave-6/ORDER.md` 6. **Section 8:** chain 1 reads "`team-delivery-a` then
  `team-delivery`", chain 4 "`flags-duties-a` then `flags-duties`".
- **Wave 7** is not changed: its cells name the keys of the last cuts.
