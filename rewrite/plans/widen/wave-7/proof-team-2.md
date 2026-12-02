# Unit plan: `proof-team-2` (wave 7; package M5; the second of the three cuts of `proof-team`)

Brief `SP/packages/M5.md` (`SP` = `rewrite/spec`); its page `SP/packaging/proof-team.md` (`PT`; "PT n"
is its scenario n) and the four tables `SP/tables/{sync,team,work-claim,team-delivery}-checks.toml`.
The second part of `proof-team` (`O7` = `ORDER.md` here, section 4 and THE ORDER OF THE CUTS):
`proof-team-1.md` (`P1`) built the tools, the driver and the eight scenarios of `T0`; **this part**
builds `W.to`, the other 36 scenarios, the run's other checks and the leg `team`;
`proof-team-3.md` the passage. Subsections 3.1 to 3.7 and decisions D1 to D9 are numbered once over
the three files. `RT` = `RESOLUTIONS-teamproof.md`: its sections 2 and 3 are part of this plan, and
`O7` holds over both. **Base:** `T3`, a join of built trees: `P1`'s, and those of `team-claims`,
`team-records`, `team-handoff`, `team-mint`, `team-delivery` (its part B), `hand-commits` and the
units that build HC-2 and HC-4, with `co-e2e` below its lines of `E/`; `origin-proof` and the leg
of `flags-duties` are below too where their builders are done, and are met at a sync where not
(`O7`, THE ORDER OF THE CUTS). On that tree these are **code**: read them there; the plan was
written against their promises: `TC` = `../wave-4/team-claims.md`; `TR` =
`../wave-5/{team-records,team-handoff,team-mint}.md`; `OP` = `../wave-5/origin-proof.md`; `TD`, `HC`
= `../wave-6/{team-delivery,hand-commits}.md`. Paths and names as `P1`: `TT`, `PB`, `RU`, `LG`,
`TI`, `RN`, `ST`, `GR`, `W`, `H`, `F`, the trees `T0` to `T3`. Tests: `c`, `u`, `d`, `h`, `v`, `r` =
`TT/test_proof_team_{claims,setups,decisions,handoff,delivery,refs}.py` (the six groups of `PT`;
`sNN` is `test_sNN_*`); `g` = `TT/test_proof_team_leg.py`; `P1`'s, unedited: `b`, `k`, `n` =
`TT/test_proof_team_{base,tools,run}.py` and `l` = `T/lint/test_proof_team_page.py`.

## 1. Scope

**1.1 Built by this unit.** `W.to`; the 36 scenarios that need a claim or more (trees `T1` to `T3`
of `RT` 3.4); the checks of the run that read M4's records, the double's store and O-DRIVER; the
leg `team` of the story tier.

**1.2 Already there** (on `T3`, from `P1`). `GR`, the mirror, `W` but `to`, `scenarios.{CHECKS,
TREE}` for all 44, the overlay `two-stories`, `RN` with `CHECKS` (the per-session three,
`runs_overlapped`, `no_refused_write`), `RU.process_sandboxed`, `H`'s `root_name`; the tests `b`
(the eight scenarios of `T0`), `k`, `n`, `l`; `U/proof_team_1_breaks.json`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A check's own failing and passing case | Its package (`PT`) | No scenario repeats one |
| The script's and the green gate's side of a hand commit | HC-1 and HC-3: `team-delivery`, part B; HC-2 and HC-4: the units wave 6's close names (`RT` 2.1) | This part is not cut before all four are on `T3`; s34, s35, s38 |
| The passage of `setup`; the team page | `proof-team-3`; `docs-user-3` | `l:not_yet` |

**1.4 Ordinary use.** No corpus: no rule of this unit reads shell text.

| # | Must work | Test |
|---|---|---|
| 1 | `pytest tests/team`: scenarios 1 to 44, each ending as its paragraph of `PT` says | `RT` 3.4 |
| 2 | `python -B tests/e2e/team_run.py --dir D [--tier T]`, whole and with `--only stories`; again with `--assert-only` | `g:checks`, `g:origin` |
| 3 | `tier.py --legs team`; `tier.py` with no `--legs`; the matrix of `e2e.yml` | `g:tier` |
| 4 | Refused, first accepted: a leg of `RUNNERS` named with a flag of another leg; each check with its cause absent | `g:tier`, `g:checks` |

## 2. Files

**New.** `c`, `u`, `d`, `h`, `v`, `r` (the 36 scenarios); `g`; `U/proof_team_2_breaks.json`, a row a
scenario and a check. No test file of `P1` is edited.

**Extended,** each a line of `paths.txt`.
- `W`: `to` (3.3), one function added. `RN`: the rows of 3.5 added to `RN.CHECKS`, and the one
  call of `vsdd status --json` after the sessions; nothing else of either file.
- The story tier's driver; `RT` 2.3 quotes each statement as the base of `df1669a3` held it, and
  the builder reads it again on `T3`. **Changed:** `LG`: `LEGS` gains `"team"`, last, after the leg
  of `flags-duties` (L1); the "built legs" message of `refusals` (L4). `TI`: the default of
  `_legs_requested` (T1, D9); in `_run_leg`, `attempt_minutes` (T2) and `code = run_main(argv)`,
  which becomes `code = legs.runner(leg, run_main)(argv)` (T3). `U/test_e2e_story_tier.py`: the
  loop of `test_flags_and_leg_of_round_trip` skips a leg of `RUNNERS` (U1; no line of
  `test_tier_refusals` changes). **Added:** `LG`: the row `"team": ()` of `FLAGS` (L2), `RUNNERS`,
  `MINUTES`, `runner(leg, default)` (L3; 3.7); `e2e.yml`: `team` ends the matrix of `story`, and
  the header's count of legs goes (Y1, Y2). Held, unedited, passing on the base: the rest of that
  test file, `U/test_e2e_story_{legs,driver}.py`, `T/lint/test_e2e_story_workflow.py`.

**Generated.** None. **Shipped bytes (D42):** none.

**Spec files.** None is edited. Stale elsewhere, a finding: PT-1 (E2),
`packaging/e2e-story-tier.md`: "Six legs over the one driver" becomes "The driver's legs, and
`team`, whose driver is its own and which runs only when named".

**Not touched.** `H`, `TT/remote.py` and the rest of `team-harness`' files; `GR`, the mirror,
`scenarios.py`, the overlay, `P1`'s four test files; `RU`, `PB`; the builders of `U/` (called on a
clone's root, never copied); every script and agent file; `SU`; `S/cmd_init.py`. **Story-path
statements changed: those of `LG` and `TI` above,** held by `g:tier` and the unedited tests named. Test support:
`H.make_team` on `W.two_stories` or `_repo.make_project`; for s33 `U/wave_project.py::make`, for
s34, s38 and s39 `U/release_project.py::make` and `release`'s `U/release_cmd_project.py::make`,
each through an adapter that returns its root; `TC`'s `U/_team_claims.py`; no new path is ignored.

## 3. Interfaces this unit provides

**3.3 `W.to(clone, story, position, *, run) -> dict`,** `position` `red`, `green`, `converged` or
`delivered`: the real gates and `story deliver`, commits in the story's worktree, review passes
stored by the functions `U/{delivery_fixtures,gate_project}.py` export, called on the clone's root
in the test's process and so under its clock, not B's: no clause rests on their times. It returns
the last command's reply; a gate that does not pass raises `HarnessError("walk_stopped")` with the
position reached.

**3.5 `RN`'s checks, the rows this part adds to `RN.CHECKS`** (`PB.Result`; the path table and the
report's keys are `P1`'s and do not change): for each session `origin_driver` (`OP`);
`stories_merged` (two pull requests `MERGED` on the double, each `merged` its closure's
`merged_sha`); `merged_by` (`{person, clone, how}`: its own clone record's `id`, `how` `gates`);
`integration_holds` (the overlay's oracle exits 0 in a checkout of the remote's integration head);
`no_claim_left`, `nothing_aside` (PT 32); `wave_gate` (the wave's closure, closed by a run of B: PT
33; absent with `--only stories`). After the sessions `RN` runs `vsdd status --json` on each clone
through that run directory's plugin copy (`RT` 2.2).

**3.7 The leg `team`.** In `LG`: `FLAGS["team"] = ()`; `RUNNERS: dict[str, str] = {"team":
"tests.e2e.team_run:main"}`; `MINUTES: dict[str, int] = {"team": 20}`; `runner(leg, default)`: the
function `RUNNERS[leg]` names, imported at the call, else `default`. `tier.py --legs team` calls
`RN.main` with the leg's `argv`; with `--within 50` it passes `--timeout 20` (`RT` 2.3, "Time");
with no `--legs` it runs the legs that have no runner. The value 20 is settled before this part
lands, by rehearsal T-R4 of `O7`; after the proofs' commit it changes only with part 3 (`O7`'s
written exemption).

**Changed promises.** `LEGS` holds a leg with no flags, which the tier's default set leaves out
(D9). Callers of `LG.LEGS` by `grep` on `T3`: `RU`, `TI`, the leg of `flags-duties`, the three test
files held above; `--list-legs` still prints `LEGS`, and the matrix is that listing.

## 4. Interfaces this unit needs

**At the base** (`T3`; each read there before it is called): `P1`'s names; the double's
`control.{read, set_checks, force}`; `HUMAN_ONLY` holds `config set`; and the rows below.

**Seams.** Through real code, in section 7: every team unit on `T3`. Same wave: `proof-team-1`,
below it (After). This part promises nothing to a unit built beside it (`O7` 6); `proof-brown`
reads no name of it: both run `PB.run_attempt` and `OP`.

**EARLY CUT** (`RT` 3.5, whose rows hold but for the first column here). All are code on `T3`
but, where their builders are not done, the last two rows, which are then taken by name.

| Unit | Needed, by name | Redo if changed |
|---|---|---|
| `team-claims` (`TC` 3) | `take`'s states; `elsewhere`; M-HELD, M-SWITCH; the four codes of D8; `vsdd claim take <scope> [--cycle <id>] [-- note]`; `cycles/<cycle>/claims/<scope>.json` | Those rows; `g:codes` |
| `team-records`; `team-handoff`; `team-mint` (`TR`) | `decide`'s `published` and `sync`, `sync.unpublished`, M-UNPUB (`team-records` 3); `vsdd claim release <scope> [--cycle <id>]`, `cycles/<cycle>/red/<story>.json`, the checkpoint's `sync`, `not_pushed`, `uncommitted`, `mint` (`team-handoff` 3); the mint's states at the five other sites (`team-mint`) | s14, s21, s24 to s30, s43 |
| `team-delivery`, `hand-commits` (`TD` 3.1 to 3.6 and 6; `HC` 3.1 to 3.5) | `delivery.merged_by` (`{person, clone, how}`), `delivery.{pushed, landed, hand_commits}`; `queued`; `gate wave`'s `pending` and `metrics.elsewhere`; `partial` with `next.kind` `human`; `metrics.hand_commits`, `hand.<12>.patch`, `hand:<12 hex>`; PT 23 and 44 as `TD` 6 words them; `WF/{story,wave}.js` | Those rows; `W.to`'s last step; `merged_by`, `wave_gate` |
| HC-1, HC-4 (`RT` 2.1) | Its two promises, in `hand-commits`' words | s34, s35, s38 |
| `origin-proof` (`OP` 3.1) | `E/origin_driver.py::check_origin_driver(evidence) -> Result`, imported inside the check's function | `g:origin`, which skips, naming the unit and `OP` 3.1, only while that file is absent |
| `co-e2e` (below); `flags-duties` (6) | `LG` as they leave it: the entry `behind-flag` of `LEGS`, `FLAGS` and the matrix. `team` is last in each; where the leg of `flags-duties` is not on `T3`, whichever lands second merges the three lines | The place of `team` in three lists |

**Cut:** when the builders of the units of the first four rows are done and `co-e2e` has closed,
on a join of their built trees with `P1` below (`O7`).

**One home.** As `P1`. `team-claims` gives its codes no one tuple: `RN.CLAIM_CODES` is a typed
view, tied by `g:codes` to the literals of `S/{claims,claims_sync,status_claims}.py`. New shared
names: `W.to`; the leg `team`; `LG.{RUNNERS, MINUTES, runner}`.

**Facts about tools.** `P1`'s. A cheap story run measured 113 to 310 seconds
(`../wave-4/RESOLUTIONS-e2e.md` 3.4); a wave session is not measured: T-R4.

**AS READ** (`RT` 3.1, each row checked at the close against the plans as they stood at 02:25 on
2026-12-02: `RESOLUTIONS.md` 3). Not integrated then: `team-delivery`, `hand-commits` (their
group's resolutions stand; wave 6's close has not run) and the plans of wave 5, whose close was
running. The builder reads each name on `T3`, where the code holds.

## 5. Design decisions

D1 to D4 and D6 to D8 are `P1`'s and bind here.
- **D5. No scenario asserts seconds by the harness's clock.** 15: the sync's seconds are measured
  and reported (a `record_property`, the return); "inside the budget" is the sync ending `synced`
  and the survey starting the run. 42: `busy` is answered while the hold still waits. Every wait
  has a bound.
- **D9. `team` is a leg, out of the default set:** `tier.py` with no `--legs` runs the legs that
  have no runner, the story run `../ORDER.md` 7 asks for and books; `team` runs when named, as the
  matrix names it. Its hunks and its time under `--within` are `RT` 2.3's.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| `RN`: no closure, an unreadable store of the double, a clone record with no `id`, an oracle that cannot be started, no `E/origin_driver.py` verdict in an attempt | The check fails, counted, "not measurable: ..." | `g:checks` (a row a check), `g:origin` |
| `W.to`: a gate that does not pass; a position that is none of the four | `walk_stopped`; `ValueError` | `g:walk_to` |
| `RUNNERS[leg]` names a module that does not import | The tier's own failure of that leg, exit 1, the import error in the leg's record | `g:tier` |

No broad `except` but around each check of `RN` (`P1`).

**5.2 Kill points and shared state.** As `P1` 5.2; under the tier a killed or failed call is tried
again in `<leg>-2`, a new directory, by the tier's own retry.

**5.3 Destructive actions.** None added: `W.to` writes only inside the clone's root and worktrees
the harness made.

**5.4 Text the unit reads but does not control.** The double's store and a command's JSON: parsed
as JSON, closed. The dump of `wave.js` (s34: `node TW/wave_scenario.mjs dump <name> <file>`): the
prompt text is searched for `hand:<12>` and the patch's path, a literal each; if the dump's form
differs on `T3`, s34 takes the form `wf-wave`'s own cross tests use (`RT` 2.1).

## 6. Findings

The triage gives this key none. Parts met here, the holder keeping the id:

| Id (holder) | Part | Outcome recorded |
|---|---|---|
| `d33-fix-2-C2-3` (`team-sync`) | Part 4's case: `s17` | Its part; the id, if `team-harness`' outcome leaves the scenario open |
| `d33-fix-2-C2-1`, `-4` (`team-delivery`) | Scenarios 23 and 44 as reworded: `s23`, `s44` | Their parts |

Written here: **PT-1** (section 2).

## 7. Tests

A scenario builds its team under `tmp_path`, ends as PT n says, clause by clause, and asserts what
it counted. **Its break** takes out of the product the refusal, lease, lock or step its first
bracketed check names (1: the claim's lease; 40: the fetch's destination). The breaks table,
`U/proof_team_2_breaks.json`, holds one a scenario at least; a scenario that passes on its break
is a finding (D6). After the hunks in `W` and `RN`, `P1`'s table is run too: every break of it
still held. **The table of the
36,** each with its tree and the harness calls that force its case, is `RT` 3.4.

| Test | Proves | Break |
|---|---|---|
| The 36 scenarios, by file: `c` s01 to s07, s09, s14, s15; `u` s17, s19 to s21, s23; `d` s24 to s27; `h` s28 to s31; `v` s32 to s39; `r` s40 to s44 | PT n, clause by clause | Its row of the breaks table |
| `g:walk_to` | `W.to` reaches each position on a team with team use off and on; 5.1's second row | Skip the green gate |
| `g:checks`, `:codes` | Each check of `RN.CHECKS` passes on an end state `W.to` made and fails with its cause absent: a case a code and a place of D8, a roster case whose stand-in reads `VSDD_TEST_TIER`; D8's tie | A check returning `ok` on an empty store |
| `g:origin` | `origin_driver` through `OP`'s real function on a shipped launch and an improvised one | The import dropped |
| `g:tier` | `tier.py --legs team` calls `RN.main`; with `--within 50` it passes `--timeout 20`; with no `--legs` it leaves `team` out; `--list-legs` prints it | Drop `RUNNERS` |
| `l:complete`, `b`, `k`, `n` (`P1`'s, unedited) | All 44, each once; `P1`'s tests still pass on `T3` | - |

The environment: the template's and Q14's three rules of `TH` (`../wave-3/team-harness.md`);
children run with `-B`; no path of a fixed length. `pytest tests/team` whole is held inside 20 of
the job's 30 minutes: over that, the remedy is the job's `timeout-minutes`, the orchestrating
session's hunk, never a dropped scenario.

## 8. Order of work, and what the builder returns

On `T3`, the plan first read against `RESOLUTIONS.md` 3 and the launch notes: `W.to`, `g:walk_to`;
the 36 scenarios, by tree, `T1` first; `RN`'s rows, `g:checks`, `:codes`, `:origin`; the tier's
hunks, `g:tier`; the breaks table. Once, through the queue: the unit's line, in which `tests/team`
is named by its path, with `--durations=0`, `U/test_e2e_story_{tier,legs,driver}.py`, `tests/lint`
and the four story-path files; `tools/check.py static`; `run_breaks.py`; outside the sandbox for `s16`. No builder starts a
session. Return: the template's seven items; ran and skipped counts; the suite's time and the load
average; each failing scenario with its output (D6); each hunk by statement; every name of section
4 that `T3` holds otherwise.

**The runs** are the orchestrating session's: `O7`, THE ORDER OF THE RUNS (T-R4 on this part's
tree; M5-a and M5-b on the proofs' commit). **Open questions:** none for the builder; the user's
are `RESOLUTIONS.md` 4.
