# Wave 6 plan: `flags-duties-b` (package F4; the second of the three cuts of `flags-duties`)

Brief `SP/packages/F4.md` (`SP` = `rewrite/spec`). Spec: `SP/tables/flag-duties.toml` (`DT`);
`TS` = `SP/tables/flag-story-checks.toml`. `flags-duties` was cut in three at the planning close
of wave 6 (`O6` = `ORDER.md` here, section 4 and THE ORDER OF THE CUTS; its 9.1 has the map):
`flags-duties-a.md` (`FDA`) built the sections, L-FLAG and the type `flag`; **this part, B,**
builds the brief's eight scenarios; `flags-duties.md`, part C, the overlay and the leg.
Subsections 3.1 to 3.5 and decisions D1 to D6 keep one numbering over the three files. **Base:**
a join of the built trees of `flags-lifecycle`, `wf-feature`, `wf-maintain` and `flags-duties-a`
(`O6`): on it these and the units below them are **code**, read there; the plan was written
against their promises.

Paths as `../ORDER.md` and `O6`. `FS`, `FT` = `TW/flag_scenario.mjs`, `TW/flag.test.mjs`; `RL` =
`U/test_flags_duties_real.py`; `x::n` = `test_n` of `FT` (`fs`), `RL` (`rl`). `FL5`, `FA5` =
`../wave-5/{flags-lifecycle,flags-approve}.md`; `W3`, `W4` = `../wave-3`, `../wave-4`; `RD` =
`RESOLUTIONS-duties.md`, whose 4.1 is part of this plan; `O6` holds over it.

## 1. Scope

**1.1 Built.** The brief's eight scenarios, each a shipped script unedited in the harness, its
tool answers measured through `bin/vsdd`.

**1.2 Already there** (the base). Part A's sections and L-FLAG. `flagItems` and the
`test-defects` step of `WF/story.js`; `flagUnit` and `dump` of `TW/story_scenario.mjs`; the
scenario modules of `plan`, `spec`, `feature`, `maintain`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The overlay and the leg | `flags-duties` (part C) | - |
| F-APPROVE in `vsdd decide` (`flags=` on a `spec` approval) | `flags-approve` (5), which this part is cut without | `rl::approval` skips, naming `flags-approve` and its H1, while `KINDS["spec"]` takes no `flags`; owed at the meeting |
| `hand_items` in a delivery's answer; the `hand:` statements of `story.js` | `team-delivery` (6), onto which this part syncs | `fs` runs again there; a delivery answer goes through `story_scenario.mjs`'s builder, so no line of `FT` changes |

**1.4 Ordinary use.** No shell text is read and no command is added: the corpus is unchanged.

| # | Must work (what leads there) | Test |
|---|---|---|
| 3 | Each scenario of 3.4, canned and measured | `fs::<name>`, `rl::<name>` |
| R | D4's stop, typed as the remedy says | `rl::kinds` |

## 2. Files

**New.** `FS`, `FT`, `RL`, `U/flags_duties_project.py`. **Extended, part A's:**
`U/flags_duties_breaks.json` (this part's rows). **Shipped bytes:** none.

**Story-path statements changed.** None: every shipped script runs unedited. **Generated.**
None. **Spec files.** None.

**Not touched.** `TW/harness.mjs`, the other scenario modules, the scripts, `M/`, `T/lint`,
`E/`, the builders of `U/`. **Test support.** `U/flags_duties_project.py`, on
`U/flags_{story,plan,jobs,lifecycle}_project.py` as built, their public functions only.

## 3. Interfaces this unit provides

**3.4 The scenarios.** `FS` exports `FLAG_SCENARIOS` (name to `{script, scenario}`) and
`runFlag(name, overlay = {})`: the script's own scenario module run (`runStory`, `runPlan`,
`runSpec`, `runFeature`, `runMaintain`), the overlay laid over. `node FS dump <name> [<file>]`
prints `{script, calls, result, error}`. `fs` runs the canned answers; `rl` runs the commands
the dumped prompts dictate through `bin/vsdd` in a real project and feeds their output back as
the overlay: the run ends as `fs` says.

| Name (script) | Canned, and asserted by `fs` | Measured by `rl` |
|---|---|---|
| `moved` (`story`) | `implement` `blocked` with `test_defects`; `test-defects`; `implement-2`; `flag-off:k` `checked`: `done`, the defect in the prompt. `not_checkable`: no `deliver-1` | green refuses, `F-ON:` naming a test of the base report; renamed `__flag_old_<k>`, re-freeze and green pass, `moved` names it |
| `required` (`plan`) | the schedule gate fails on a story F-REQUIRE wants behind a flag, then passes: `schedule-fix-1` carries what the gate printed; never passing: `blocked` | `gate plan` refuses; with `flag_exempt` it passes |
| `approval` (`spec`) | the close answers `needs_human`, decision `spec`: that result | `decide spec approve`: exit 1, `flags_needed`; `FL5` M1's line typed: settled; the next survey: on |
| `enable`, `enablePending` (`feature`; `story`) | route `trivial`, one child, `done`. `implement` `blocked`: no review, `blocked` | red on the definitions test, green once the entry serves the flag on; with a `pending` test green refuses, naming it |
| `removalHuman`, `removalAuto` (`maintain`) | `new-fix` answers no unit, the close `needs_human` with `merge.flag-k`: no child; again: one child, `done`. `auto`: at once | `checkpoint maintain` opens `merge.flag-<stem>`; `new-fix --maintain` writes nothing (`FL5` M4); after `approve`, a `fix` story, `flag_change: remove`; green refuses a read left; `flag-removed:<key>` |
| `withdraw` (`story`) | kind `fix`, `flag-removed:k`: `done` only when `checked` | red passes with no red test, `withdraw: true`; refused while a moved test is not back; green refuses a token left |

**Messages with a remedy.** D4's stop (`rl::kinds`); M3 (`rl::enable`); `FL5` M1
(`rl::approval`). **Changed promises.** None: nothing shipped changes.

## 4. Interfaces this unit needs

**At the base** (opened). `runStory`, `runPlan`, `runSpec`; `decisions.{decision_open,
settle_decision}`; part A's M3 and D4 texts.

**EARLY CUT.** `built`: the code must import and run on the tree the part is cut from.

| Unit (where fixed) | Needed, by name | Cut; owed | Redone if it changes |
|---|---|---|---|
| `flags-duties-a` (6) | The sections (S1 to S5), M3, D4's sentence | `built` | `rl::kinds`, `::enable` |
| `flags-story` (`W3`, its 3.2 to 3.5) | `gate red`, `gate green`, `metrics.flags` (`moved`, `states`, `on_suite`, `withdraw`, `review_items`); `U/flags_story_project.py` | `built` (under `flags-lifecycle`'s tree) | `moved`, `withdraw` |
| `flags-plan` (`W3`, its 3.1, 3.2, 3.6) | F-REQUIRE's M2; `flags_plan_project.{proposal, approve, product}` | `built` (the same) | `required` |
| `flags-jobs` (`W4`, its 3.3) | A due flag's finding, `spec_ref == "remove-due"` | `built` (the same) | the removals |
| `flags-lifecycle` (`FL5` 3.2, 3.3) | `merge.flag-<stem>`, M4, the cleanup story; `flags_needed`, M1 as a function | `built` | the removals |
| `flags-approve` (`FA5` 2: H1) | `approve` taking `flags=<source>` in `vsdd decide` | A plan: `rl::approval` skips, naming the unit and H1, while `KINDS["spec"]` takes no `flags`; its first run is owed at the meeting | `approval` |
| `wf-feature`, `wf-maintain` (`W4`, their 7 and 2) | `runFeature({args, survey, route, steps, children, close})`; `runMaintain`, `frame` | `built` | `enable`, the removals |
| `team-delivery` (6) | `WF/story.js` under `runStory`: the `queued` line, `isHand`, the two `flagItems` statements (`RESOLUTIONS-team.md` P2) | A plan; this part syncs onto it | `fs` again |

**The cut:** when the builders of `flags-lifecycle`, `wf-feature`, `wf-maintain` and
`flags-duties-a` are done, from a join of their built trees in that order.

**WAVE 5 AS READ:** `RD` 4.1, as the close corrected it: stage 2 of `flags-lifecycle` is the
unit `flags-approve`.

**Seams.** Through the real code of the units cut at `built`: no cross test but the skip above.
**One home.** Read, never retyped: the scripts' own scenario modules; the tools' printed lines
(`rl` fixes the canned ones). **New shared names:** `FLAG_SCENARIOS`, `runFlag`.

## 5. Design decisions

- **D3.** A scenario is two halves tied by `dump` (3.4): `fs` asserts the script's path on
  canned answers, `rl` shows the tool prints those answers.

**5.1 When it cannot measure, and input it does not expect.** A scenario name `FS` does not
hold: `runFlag` throws, naming the names (`fs::names`). A tool line `rl` does not find in the
real output: the test fails, printing both. No broad `except`.

**5.2 Kill points and shared state.** None: the unit ships nothing. **5.3 Destructive
actions.** None. **5.4 Text the unit reads but does not control.** None beyond the tools' JSON,
read by key.

## 6. Findings

- **d31-fix-2-C1-2**, this unit's part (the moved test through the unchanged prompt): `moved`.
  Recorded in this unit's outcome file; the holder is `flags-story`.

## 7. Tests

Breaks: this part's rows of `U/flags_duties_breaks.json`, one at least for `WF/story.js`
(`"runner": "node"`).

| Test | Proves | Break |
|---|---|---|
| `fs::<name>` (eight), `fs::names` | 3.4's canned paths, through the shipped scripts | `story.js`: the `test-defects` branch off; `flagItems` out of the prompt |
| `rl::<name>` (eight), `rl::kinds` | 3.4's measured column; each remedy typed (M3, D4, `FL5` M1) | a canned line the tool does not print |

Environment: the template's; no test pins a count; a child Python gets `-B`; `rl` starts jobs,
120 s each under load.

## 8. Order of work, and what the builder returns

`rl` first, which fixes the canned lines; `FS`, `FT`; the breaks. Set: `RL`, the four
story-path files of `O6` 1, `node --test` over `FT` and the five scripts' suites, `tests/lint`.
Not to be touched: 2's list. No real run is owed: nothing shipped changes.

Return the template's seven items; the landed tests changed, by name (none is planned); each
tool line that differs from 3.4's table.

**Open questions.** None.
