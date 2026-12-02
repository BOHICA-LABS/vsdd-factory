# Wave 6 plan: `flags-duties` (package F4; part C, the third of the three cuts of the unit)

Brief `SP/packages/F4.md` (`SP` = `rewrite/spec`). Spec: `SP/topics/flag-system-choice.md`
(`FSC`). `flags-duties` was cut in three at the planning close of wave 6 (`O6` = `ORDER.md` here,
section 4 and THE ORDER OF THE CUTS; its 9.1 has the map): `flags-duties-a.md` (`FDA`) built the
sections, L-FLAG and the type `flag`; `flags-duties-b.md` the scenarios; **this part, C,** which
keeps the unit's key, builds the overlay `story-behind-flag`, its loader and the leg
`behind-flag` of the story tier. Subsections 3.1 to 3.5, decisions D1 to D6 and the hunks A1 to
A4, C1 to C4 keep one numbering over the three files. **Base:** a join of the built trees of
`flags-approve`, `origin-proof` and `flags-duties-a`, with the batch `co-e2e` on it (`O6`): on
it these and the units below them are **code**, read there; the plan was written against
`df1669a3` for the story tier's files and against their promises for the rest. It needs nothing
of part B.

Paths as `../ORDER.md` and `O6`. `FO` = `E/fixtures/story-behind-flag`; `FY`, `FG` =
`E/{fixtures/flag_layer,flag_leg}.py`; `LD`, `LG`, `RN`, `PS` =
`E/{fixtures/load,legs,run,probes/story}.py`; `FL` = `V/flags/fill.py`; `x::n` = `test_n` of
`U/test_flags_duties_{overlay,leg}.py` (`ov`, `lg`). `FL5`, `FA5`, `OP5` =
`../wave-5/{flags-lifecycle,flags-approve,origin-proof}.md`; `W3` = `../wave-3`; `RD` =
`RESOLUTIONS-duties.md`, whose 4.1 and 4.2 are part of this plan; `O6` holds over it. "On": the
project's flag state is `on`.

## 1. Scope

**1.1 Built.** The overlay `story-behind-flag`, its loader, the leg `behind-flag` of the story
tier.

**1.2 Already there** (the base). Part A's sections, which give four agents their flag duties:
the story this leg delivers behind `median` needs them, and the stand-in does not show their
absence. The story tier (`LD`, `LG`, `RN`, `PS`), with `origin-proof`'s check last in
`probe_for`'s lists and the batch `co-e2e`'s changes of `LG`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The tier's page; the sample's page | E2: FD-3; `proof-drivers`, in its one hunk of `sample-project.md` (`RD` 3.3) | The code holds (`ov::`, `lg::`) |
| The real story run; the real run of the leg | The orchestrating session (8) | A stand-in plays the leg (`lg::stand_in`) |
| The leg `team` of the story tier | `proof-team-2` (7), last in `LEGS`, `FLAGS` and the matrix | The unit that lands second merges the three lines |

**1.4 Ordinary use.** No shell text is read and no command is added: the corpus is unchanged.

| # | Must work (what leads there) | Test |
|---|---|---|
| 4 | `fixtures/flag_layer.py <dir> --local`; `run.py story --overlay story-behind-flag`; `tier.py --legs behind-flag` (`e2e.yml`) | `ov::load`, `lg::stand_in`, `::matrix` |
| R2 | `--overlay nope`; `--overlay` with another leg's flags; a resume under another overlay: exit 2 | `lg::refusals` |
| R3 | The load: not on after it, a product path outside the checkout: exit 1, `load: <step>: <reason>`; a used directory: exit 2 | `ov::not_on`, `::inside`, `::used` |

## 2. Files

**New.** `FO/{overlay.toml,oracle.py,factory/**,product/**}`, `FY`, `FG`, `ov`'s and `lg`'s
files. **Extended, part A's:** `U/flags_duties_breaks.json` (this part's rows). **Shipped
bytes:** none.

**Extended**, each a named hunk of `paths.txt`.
- **C1 `LG`** (story path; after `origin-proof`, `co-e2e`). Changed, each to carry `overlay`
  (default `""`) or the leg: `LEGS`; `values_of`'s return; the `leg_of(...)` call of `stored`;
  `refusals`' pair tuple; the literals of `_explicit_flags` and `_flags_values`;
  `_leg_flags_match`'s key tuple; `_leg_sentence`. Added: `OVERLAYS`; `FLAGS["behind-flag"] =
  ("--overlay", "story-behind-flag")`; `leg_of`'s keyword `overlay: str = ""` and first branch
  `if overlay: return "behind-flag"`; R2's rows; in `probe_for`, before the last `return`, for
  this leg: `checks = [*checks, flag_leg.check_flag_story]`, so that `OP5`'s check stays last.
- **C2 `RN`** (story path). Added: the argument `--overlay`, default `""`. Changed: in
  `_load_problems`, `summary = load(PROBE.overlay, ...)` becomes the `else` of `if leg ==
  "behind-flag": summary = flag_layer.load(run_dir / "project", **legs.load_arguments(leg,
  run_dir, values))`.
- **C3 `PS`** (story path). Changed: `_oracle` returns `OVERLAY.parent / _leg_overlay(evidence) /
  "oracle.py"`. New `_leg_overlay`: the run record's `leg.overlay`; absent or `""`:
  `story-ready`; a member of `LG.OVERLAYS` (imported in the function): itself; anything else
  raises `NotMeasurable("unknown overlay <x>")`, a failed check (`PB.run_checks`): an edited
  `run.json` names no file that is run.
- **C4 `e2e.yml`,** above the marker: `story`'s matrix gains `behind-flag`.
- Held, unedited and passing at the base: `U/test_e2e_story_{legs,tier,driver,loader}.py`,
  `U/test_e2e_{probe,fixture}.py`, `T/lint/test_e2e_story_workflow.py`; their five-key leg
  records still load.

**Generated.** None. **Spec files.** None: the sample's page is `proof-drivers`' hunk, the
tier's page FD-3.

**Not touched.** `LD`, `E/{tier,kills,probe}.py`, `TW/`, `M/`, `T/lint` but as held above; any
statement of `LG`, `RN`, `PS` but C1 to C3; the builders of `U/`. **Test support.**
`U/e2e_scripted.py`; `U/flags_{story,plan}_project.py` as built, their public functions only.

## 3. Interfaces this unit provides

**3.5 The overlay and the leg.** `FO` is S-1.01 again, "Add median() to tally.stats", behind the
flag `median` (D5). `factory/`: story-ready's contract, subsystem, capabilities and epic, byte for
byte; `S-1.01.md` with `flag: median` and a fifth criterion holding `flag off`; the record
`stories/flags/median.md`; `toolchain.toml` with `[flags]`, `source = "named"`; `ADR-001` with
`FSC`'s headings; four contracts. `product/`: `tally/flags.py` (interface, wiring, double,
override variable `TALLY_FLAGS`), `tally/flags.json` (definitions, no entry), `tests/__init__.py`
(the suite's setup), `README.md` with the runbook's headings. `oracle.py`: `median` is the
contract's with the flag on, else raises `NotImplementedError`.

`FY.load(directory, *, local, remote=None, keys=(), extra=()) -> dict`: `LD.load(
"story-behind-flag", ...)`, unchanged; `product/` laid over the checkout and committed on `main`
(pushed, with a remote); the `spec` decision opened again with `files` and `accepted=("ADR-001",)`
and settled `approve` with `flags=named`; `FL.fill`, then `commits.flush`; post-checks: on, the
story's preconditions met, a clean checkout on `main`. It returns `LD`'s summary, `base` and
`state_commit` read again, and `flags: "on"`. It raises `LD`'s own classes and defines none, so
`RN._load_problems` catches them: `LD.LoadRefused` (exit 2) before anything is made;
`LD.LoadFailed(step, reason)` (exit 1), steps `product`, `approve`, `flags`, `post`.
`main(argv)`: `<directory> --local | --remote <dir>`.

`FG.check_flag_story(evidence) -> Result` (`flag_story`, `enforceable`), from
`steps.steps_list`: ok when the newest passing green entry's `metrics.flags` holds `key`
`median`, `states.on`, `off` and `default` each neither empty nor zero and `on_suite.ran` true,
and a review record marks `flag-off:median` `checked`; a record or key absent: failed, counted,
"not measurable: <what>". The leg is the default probe, that check, then `OP5`'s, within the
tier's 12 agent starts and 12 minutes an attempt. Expected as the default run: 6 starts, 0.4 to
0.7 dollars at the cheap tier; not measured. It is a seventh story leg: each release's run of
the tier gains it (FD-3).

**Messages with a remedy.** R2: "unknown overlay <x>: pass --overlay story-behind-flag, or none
for story-ready" (`lg::refusals` runs it). **Changed promises.** `LG.LEGS`, the leg record and
`leg_of` gain a member; callers: `RN`, `E/tier.py`. **To `proof-drivers`:** the sentence of 3.5
on `story-behind-flag`, which its hunk of `sample-project.md` carries (`RD` 3.3). **To
`proof-team-2` (7):** `behind-flag` stands in `LEGS`, `FLAGS` and the matrix; `team` goes last.

## 4. Interfaces this unit needs

**At the base** (opened). `LD.{load, LoadFailed, LoadRefused}`; `decisions.{decision_open,
settle_decision}` (the first replaces that id's record); `digests.spec_digest -> (digest,
files)`; `preconditions.check`; `steps.steps_list`; `PS.{PROBE, STORY_ID, NotMeasurable}`.

**EARLY CUT.** `built`: the code must import and run on the tree the part is cut from.

| Unit (where fixed) | Needed, by name | Cut; owed | Redone if it changes |
|---|---|---|---|
| `flags-duties-a` (6) | The sections of the four agents the story meets | `built` | - |
| `flags-story` (`W3`, its 3.2 to 3.5) | `metrics.flags` of the green record (`key`, `states`, `on_suite`); `review_items` | `built` (under `flags-approve`'s tree) | `FG` |
| `flags-plan` (`W3`, its 3.1, 3.2, 3.6) | `FL.fill(root) -> dict` | `built` (the same) | `FY` |
| `flags-lifecycle`, `flags-approve` (`FL5` 3.2; `FA5` 2: H1) | `approve` taking `flags=<source>`; "the toolchain file among `files`, `decision` in `accepted`" | `built`, both | what `FY` opens |
| `origin-proof` (`OP5` 2, 3.1) | `probe_for`'s lists end with `origin_driver.check_origin_driver` | `built` | C1's branch |
| `proof-drivers` (6) | Nothing in code: `FO` is loaded by name, not by `extra`, and keeps `LD`'s `overlay.toml`; its recipes hold `recipe.toml` (`RD` 2) | The name | `RD` 3.3 |

**The cut:** when the builders of `flags-approve`, `origin-proof` and `flags-duties-a` are done,
from a join of their built trees in that order, with the batch `co-e2e` on it.

**WAVE 5 AS READ:** `RD` 4.1, as the close corrected it: H1 is `flags-approve`'s.

**Seams.** Through the real code of the units cut at `built`: no cross test. **One home.** Read,
never retyped: `PS.STORY_ID`; story-ready's four shared files (`ov::shared`). **New shared
names:** `FY.load`; `FG.check_flag_story`; `LG.OVERLAYS`; the leg record's `overlay`;
`--overlay`. **Facts about tools:** `RD` 4.2, facts 2 and 4.

## 5. Design decisions

- **D5.** The overlay keeps story-ready's story id, title and contract: the prompt, `STORY_ID`,
  the kills and the title check stand, only the oracle differs (C3); its four copied files are
  held equal to story-ready's (`ov::shared`).
- **D6.** Flags come on in the loader by the real route: the typed approval, then F-FILL.

The cost of a seventh story leg on every run of the tier is accepted (`O6` 9).

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `FY`: `FL.fill` answers `refused`; not on; a precondition unmet | `LoadFailed`, step `flags` or `post` | `ov::not_on` |
| `FY`: a `product/` path resolving outside the checkout; a symlink | `LoadFailed`, step `product`; nothing copied | `ov::inside` |
| `FG`: no step record; no `metrics.flags`; `states` a list or a number | failed, "not measurable"; by length or value | `lg::check` |

No broad `except`.

**5.2 Kill points and shared state.** `FY.load` writes, in order: the project, the product
commit, the decision, `[flags.approved]`, the flush. A kill in a gap leaves a directory the next
call refuses as not empty (exit 2): a load is made fresh, never resumed (`ov::used`). No record
has a second writer.

**5.3 Destructive actions.** The product layer replaces files of the sample only inside the
checkout `LD.load` made in this call, each path resolved under it (`ov::inside`).

**5.4 Text the unit reads but does not control.** Closed: the run record's `leg.overlay`, a
member of `LG.OVERLAYS` or refused (C3); step records, by key.

## 6. Findings

None is held by this part: `D31-5` is part A's. Written here. **FD-3** (E2; B6; R1):
`e2e-story-tier.md` gains the leg and its cost; "eighteen" in two comments of `T/lint`; "the six
story legs" that `release-tools` writes into `plugin-release.md` becomes "the story legs". The
sample's half is `proof-drivers`' hunk of `sample-project.md` (`RD` 3.3).

## 7. Tests

Breaks: this part's rows of `U/flags_duties_breaks.json`, one at least for `FY`, `LG`, `PS`.

| Test | Proves | Break |
|---|---|---|
| `ov::load`, `::shared`, `::checks`, `::oracle` | `FY.load`: on; D5; `plan_checks.choice` and `.plan` find nothing; the oracle red on the load, green on a reference change | `FL.fill` skipped; a plain `approve` |
| `ov::not_on`, `::inside`, `::used` | R3; 5.1 to 5.3 | no resolve |
| `lg::stand_in`, `::probe`, `::check`, `::oracle` | The leg on the stand-in; the checks' order; `FG`'s paths; C3: no key and `story-behind-flag` each pick their oracle; `../x` and `holdout`: "not measurable", no file run | `_oracle` back to `OVERLAY`; the check out of the branch; the membership test dropped |
| `lg::refusals`, `::matrix`, `::old_records` | R2, its remedy run; a load `FY` refuses, through `RN`'s `main`: its `load:` line, exit 2, no traceback; C4; a five-key leg record reads | a default dropped; a class of `FY`'s own |

Environment: the template's; `ov` and `lg` also under a path with a space and `é`; no test pins
a count; a child Python gets `-B`; `ov` starts jobs, 120 s each under load.

## 8. Order of work, and what the builder returns

`FO` against `ov::checks` and `ov::oracle`; `FY`; C1 to C4; `FG`; the breaks. Set: `ov`, `lg`,
`tests/unit/test_e2e_*.py`, `tests/unit/test_origin_proof_*.py`, the four story-path files of
`O6` 1, `tests/lint`. Not to be touched: 2's list; any statement of `LG`, `RN`, `PS` but C1 to
C3.

Before the part lands the orchestrating session makes the real story run from its worktree
(story-path code, A below it) and `uv run --no-sync python -B tests/e2e/tier.py --legs
behind-flag --out <dir>`: cheap tier, about a dollar with a retry.

Return the template's seven items; the anchors of C1 to C3 as the base held them (the batch
`co-e2e` and `origin-proof` changed `LG` first); FD-3.

**Open questions.** A probe: whether the cheap tier delivers a story behind a flag in 12 agent
starts: this part's first real run shows it.
