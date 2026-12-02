# Wave 7: the three proofs and the user documents

The seventh and last wave of `../ORDER.md` (section 4, the table "Waves 4 to 7 and the end"; section 7:
the three proofs and the user documents). Rewritten at the wave's planning close on 2026-12-02, from the
preparation's draft of 2026-12-01, the three groups' plans and resolutions and the review across the
groups (`REVIEW-cross-groups.md`; one line a finding in `RESOLUTIONS.md`). The wave has four units in
**eight keys**, each a cut of its own with a plan file `<key>.md` here: `proof-green`, `proof-brown`,
`proof-team-1`, `-2`, `-3` and `docs-user-1`, `-2`, `-3`. `close-out` is no unit of a plan: the
orchestrating session runs it apart, as light rounds cut from the stack's top. The cutover (CO2,
`SP/packaging/cutover-steps.md`) is a sequence the user steps through and no unit: section 11. The
plans and the resolutions files cite sections 8 and 9 by name, in capitals: "the order of the
cuts" and "the order of the runs".

Paths are abbreviated as in `../ORDER.md`; also `SP` = `rewrite/spec`, `O5`, `O6` =
`../wave-{5,6}/ORDER.md`, `L4` = `../wave-4/LAUNCH-NOTES.md`, `PG`, `PAGE`, `PT` =
`SP/packaging/proof-{greenfield,brownfield,team}.md`, `DS` = `SP/packaging/documentation.md`, `TT` =
`T/team`, `EP` = `E/proofs`, `DOC` = `next/docs`, `SU` = `P/skills/setup/SKILL.md`, `CK` =
`next/tools/check.py`, `TP` = `TT/PASSED`, `K` = the one commit the three proofs pass on, `RP`, `RT`,
`RS` = `RESOLUTIONS-{proofs,teamproof,docs}.md` here, `PDR` = `../wave-6/proof-drivers.md`, `RC` =
`EP/record.py`, `DRV` = `uv run --no-sync python -B tests/e2e/proofs/run.py` (from `next/`), `GC`,
`BC` = `EP/{green,brown}_checks.py`, `PB` = `E/probe.py`, `RN` = `E/team_run.py`, `LG` =
`E/legs.py`, `W`, `H` = `TT/{walk,harness}.py`, `SL`, `DL` =
`T/lint/{shipped_lint,docs_contrib_lint}.py`, `RF` = `S/origin_refusal.py`, `VH`, `SH` =
`vsdd.hub`, `vsdd.state.hub`. Two modules whose plans both write `GR` have their own names
here: `TG` = `TT/gitread.py` (`proof-team`) and `GEN` = `next/tools/gen_reference.py` (`docs-user`).
`team` is two things: **the job `team`** of `ci.yml` (`pytest tests/team`, no session; M5's "passes
in CI") and **the leg `team`** of the story tier, the entry `team` of the matrix of the job `story`
of `e2e.yml` (three real sessions). A plan named alone is `<key>.md` here.

## 1. What the units are built against

- **The code.** The trunk is `rewrite/v1`, frozen at `0cb20ebbb` until the stack lands; above it
  stands one stack of forty-three closed levels whose top is `df1669a3` (the worktree
  `fix-battery-import`). Every plan of the wave was written against `df1669a3`. A unit's base is
  never the trunk's head before that landing: it is the stack's top, a built tree, or a join of
  built trees, as section 8 names it. Where the code on a base and a plan differ, the
  code holds, and the builder says so in its return.
- **Promises.** What is not code on a unit's base is read from the plan of the unit that builds it:
  its sections 1 and 3, sections 6, 8 and 9 of its wave's order file and its wave's launch notes.
  When this was written, wave 5's close had just ended (it cut `team-records` in three,
  `team-records`, `team-handoff` and `team-mint`; `hub-run` in two, `hub-run` and `hub-deliver`; and
  `flags-lifecycle` in two, with `flags-approve`) and wave 6's had not run: its three groups'
  resolutions stand (the group `duties`' since 02:30, with `PDR` integrated), its `ORDER.md` is
  still the draft and it has no `paths.txt`. Every row of a plan's table AS READ that was not "yes"
  was checked against those plans as they stood between 02:25 and 02:55 on 2026-12-02:
  `RESOLUTIONS.md` 3 has each row and what was found, and what stays open for the orchestrating
  session.
- **Ruled by the orchestrating session,** and binding here:
  - The checks of a run's result are the proofs': `proof-green` and `proof-brown` each own one file
    of checks under `EP` with its test; the drivers, fixtures, overlays and `E/briefs/` are
    `proof-drivers`'. `P3REQ-02` part 4 stays with `proof-drivers`; the assertion of `P3REQ-05`
    part 9 and `P3REQ-03`'s E4 assertion are `proof-brown`'s.
  - A unit is cut when the builders of the units it stands on are done; `close-out`'s rounds bind
    the proofs' **runs**, not the cut of a unit. `proof-team` and `docs-user` are three cuts each.
  - The proofs are real runs that only the orchestrating session starts. No builder, fixer,
    reviewer or test starts a real `claude` session.
  - HC-1 to HC-4 (the script's and the gates' side of a hand commit) are built in 1.0, in wave 6;
    the scenarios 34, 35 and 38 of `PT` are not reworded, and `proof-team-2` is cut on a tree that
    holds all four.
  - The hunks of the leg `team` beyond the fence are sanctioned, every line of `RT` 2.3 (1.2).
  - Claude Code on this machine is 2.1.333 and accepts `--permission-mode default`: no round on
    the driver's command line.
  - Each proof books both tiers and runs the cheap tier first; a proof signs in from the caller's
    home (section 9).
- **The findings** a key takes: section 5.
- **The fence.** `proof-team` takes `TT` after `team-harness` (new files; `TT/harness.py` by the
  hunk H1), `SU` after `skills-control` and `hub-run`, and `PT` after `team-harness` and
  `team-delivery`. `docs-user` takes `GEN`, `DOC` but `migrating-from-rc.md`, `P/README.md` and the
  test files `T/lint/test_docs_user_*.py` and `U/test_gen_reference_*.py` (never
  `T/lint/test_docs_*.py`, which matches `docs-contrib`'s file). `proof-green` and `proof-brown`
  take one file of checks each under `EP`, which reads the record a driver leaves and starts no
  session, its test file, its table of breaks and its cross tests. Closed but for the hunks of
  1.2. Closed to all: the hand-written prelude, `TW/`, every shipped script, agent file and method
  file, the hook core, `C/dispatch.py`, `S/survey.py`, `S/cmd_init.py`, `D/`, `tools/build.py`, the
  rest of `CK` and of the existing files of `T/lint/`, `E/` outside the places named,
  `DOC/migrating-from-rc.md`, the documents of `docs-contrib` but one line of the map, the root
  `CLAUDE.md`, the test project builders. The rest of `../SHARED-FILES.md` holds. A unit that needs
  a closed file changed says what its owner must change and plans the loud refusal, with its test,
  it gives meanwhile.
- **The story-path rule** holds as `O6` 1 states it. The story-path statements this wave changes
  are those of `LG` and `E/tier.py` in `proof-team-2` (1.2), held by `g:tier` and three test files
  left unedited. `SU` is a typed skill: the orchestrating session types it for real from
  `proof-team-3`'s worktree before that key lands (leg S). A fix round that a proof opens follows
  the rule, and after it come the story run and what section 9 makes again.
- **Decisions and platform facts.** D42 is the last decision and 109 the last platform item. This
  wave meets: D42 (10 MB in all, 256 KB a file; of this wave only `SU`, plus 0.9 KB, and
  `P/README.md`, at most 1,600 bytes, ship); D41, answer 16 (the pin keeps its `--repo` assertion);
  D33 (nothing a person reads names `[team]` before M5 has passed: `TP` is that fact); D36, D37,
  D38 with `ORCH-7`; items 7, 21, 22, 102, 107, 109. Open with the user and assumed by no plan:
  `RESOLUTIONS.md` 4.
- **How units are built here:** each key in its own git worktree, by a Sonnet builder that has only
  its plan, the resolutions file its plan names and the files they cite; measured on its own set
  through the queue for test lines; reviewed by `../REVIEW-CHECKLIST.md`. `pytest tests/team` lies
  outside `testpaths` and is `proof-team`'s own line. The launch notes are `LAUNCH-NOTES.md` here;
  what the launch tool must do otherwise than for wave 4 is `RESOLUTIONS.md` 5. A free place goes
  first to `proof-team-1` and `-2`, which end chain 1 of `../ORDER.md` 8.

### 1.1 What stands on the one commit

The three proofs pass on one commit `K` (`../ORDER.md` 7). On it, before any of their runs:

1. Wave 6 green with `close-out`'s rounds landed, so `lint-close` shows nothing of the design
   missing from disk; every check passed in the main checkout on a quiet tree.
2. The story run passed at the roster tier and in `pr` mode; the smoke tier passed.
3. `proof-green`, `proof-brown`, `proof-team-1`, `proof-team-2` and `docs-user-1` landed
   (`gen_reference --check` holds there); `proof-drivers` as built holds N1 to N12 of `RP` 3.1.
4. The round that builds PT-3 landed: `S/cmd_init.py::_NOTICE_OFF` holds none of `[team]`,
   `enabled` and `config set`. Landed after `K` it would change a module every run executes.
5. HC-1 to HC-4 built; `LG.MINUTES["team"]` settled by rehearsal T-R4; the forms of
   `WB-auto-allow-1` written in `SP/rules/auto-allow.md` (`close-out`'s part).
6. Each proof's last rehearsal answered yes, or its no was fixed (section 9).

After `K` come, in this order, `TP`, `proof-team-3` and `docs-user-3` (and `docs-user-2` if it
has not landed); none changes a path that makes a proof run again (section 9, the
exemptions).

### 1.2 Files of other units that this wave changes

Each is a `hunk` line of `paths.txt`; the statement is quoted in the plan or the resolutions file
named. A file is edited in landing order (1.3).

| File (its owner) | Key: hunk | Where it is quoted |
|---|---|---|
| `TT/harness.py` (`team-harness`) | `proof-team-1`, H1: `make_team` and `Team.clone` gain `root_name=None`, `make_team` raises `bad_root`; `marker`'s body becomes one call of `caller_markers.write` with the keyword `origin` | `proof-team-1.md` 2 |
| `E/run.py` (`e2e-story`) | `proof-team-1`, R1: after `load_problem_line = _load_problem_line`, the one statement `process_sandboxed = _process_sandboxed` | `RT` 2.3 |
| `LG` (`e2e-story`) | `proof-team-2`. L1: `LEGS` gains `"team"`, last. L2: the row `"team": ()` of `FLAGS`. L3, after `REMOTELY_RUN`: `RUNNERS`, `MINUTES`, `runner(leg, default)`. L4: in `refusals`, `for leg in LEGS if leg not in RUNNERS` | `RT` 2.3 |
| `E/tier.py` (`e2e-story`) | `proof-team-2`. T1: `_legs_requested` returns `[leg for leg in legs.LEGS if leg not in legs.RUNNERS]`. T2: `attempt_minutes = legs.MINUTES.get(leg, ...)`. T3: `code = legs.runner(leg, run_main)(argv)` | `RT` 2.3 |
| `U/test_e2e_story_tier.py` (`e2e-story`) | `proof-team-2`, U1: the loop of `test_flags_and_leg_of_round_trip` begins `if leg in legs_module.RUNNERS: continue`. No line of `test_tier_refusals` changes | `RT` 2.3 |
| `e2e.yml` (`e2e-story`) | `proof-team-2`. Y1: `team` ends the matrix of `story`. Y2: the header's count of legs goes | `RT` 2.3 |
| `SU` (`skills-control`, `hub-run`) | `proof-team-3`, S1: step 5 gains the passage after its last sentence; one `text` fence after step 5 | `proof-team-3.md` 3.6 |
| `T/lint/test_skills_control_files.py` (`skills-control`) | `proof-team-3`, S2: the team clause of the pin excepts `setup`'s one line; `PINNED["setup"]` gains two sentences | `proof-team-3.md` 2 |
| `U/test_skills_control_commands.py` (`skills-control`; `co-skills-control-tests` first) | `proof-team-3`, S3: the list of value words gains `off`, `on`, `unmeasured`, `pr`, `required` | `proof-team-3.md` 2 |
| `PT`; `SP/skills/setup.md`, `SP/config/team.md` | `proof-team-1`: three sentences of `PT`; `proof-team-3`: the two pages | The plans' section 2 |
| `CK` (`lint`; `lint-close` in wave 6) | `docs-user-1`: `_run_gen_reference`, whole | `docs-user-1.md` 3.4 |
| `T/lint/test_lint_check_cmd.py` (`lint`) | `docs-user-1`: one test renamed; three words of a class docstring | `docs-user-1.md` 2 |
| `T/lint/checks.toml`, `SP/tables/lint-checks.toml` (`lint`, `lint-close`) | `docs-user-1`: the gen_reference clause of `[L-DOC].open`; ", once the file exists" of `[L-DOC].what` | `RS` R2 |
| `SP/packaging/reference-pages.md`, `DS` | `docs-user-1`: its sentences; `docs-user-3`: `DS`'s bullet for `docs/team.md` | The plans' section 2 |
| `next/README.md` (`docs-contrib`) | `docs-user-3`: the map's line for `docs/team.md` | `docs-user-3.md` 2 |
| `PG`; `PAGE` (`proof-drivers` writes each first) | `proof-green`: one paragraph after the assertions; `proof-brown`: one sentence | The plans' section 2 |

### 1.3 Files that more than one unit changes, and the order

| File | Units, and what each changes | Order |
|---|---|---|
| `TT/walk.py`, `E/team_run.py` | `proof-team-1` creates; `proof-team-2` adds `W.to` and its rows of `RN.CHECKS`. No part of a unit edits an earlier part's test file | Part 2 After part 1 |
| The tables of breaks, `U/<key, with underscores>_breaks.json`, one a key | A later part runs the earlier part's table after its hunks; `docs-user-3` turns one row of `docs-user-1`'s (the break of `WITHHELD`) | In order |
| `LG`, `e2e.yml` | `co-e2e` (close-out); `origin-proof` (5: `probe_for`'s returns); the leg of `flags-duties` (6); `proof-team-2` (L1 to L4, Y1, Y2) | `proof-team-2` After `co-e2e`; with the other two, whichever lands second merges, `team` last |
| `U/test_skills_control_commands.py` | `co-skills-control-tests`; `proof-team-3` (S3) | The batch first; S3 is quoted again from that tree |
| `SU` | `hub-run` (5: steps 4, 7, the `sh` block); `proof-team-3` (S1: step 5) | `proof-team-3` After |
| `CK` | `co-load-tests`, `co-check-bound` (two launcher checks); `lint-close` (6); `docs-user-1` (`_run_gen_reference`) | Disjoint functions. `docs-user-1` lands after the two batches; `lint-close` syncs onto whichever is first |
| `T/lint/test_lint_check_cmd.py` | `docs-user-1` (one test; three words of a docstring); `lint-close` A (deletes one test, edits that docstring) | The second to land merges the docstring by hand (`RS` R2 f) |
| `T/lint/checks.toml`, `SP/tables/lint-checks.toml` | `docs-user-1` and `lint-close` B: each removes its own clause of `[L-DOC]` | Either order: the end state is `open == ""` |
| `GEN`; `DOC/getting-started.md`; three pages of `DOC` | `docs-user-1` creates; `docs-user-2` extends the three pages, `docs-user-3` one statement of `GEN` and one line of `getting-started.md` (`paths.txt`) | In order |
| `DS` | `docs-user-1` (one sentence under Principles); `docs-user-3` (the bullet for `docs/team.md`) | In order |
| `PG`, `PAGE` | `proof-drivers` (6) writes the driver's sentences; `proof-green`, `proof-brown` add theirs after them | After `proof-drivers` |
| `DOC/reference/*.md` | Every unit that changes a source, through `GEN` | Generated: every sync runs `GEN`; never merged |

## 2. Planning groups

The wave was planned in three groups, side by side with waves 5 and 6: Platform proofs
(`proof-green`, `proof-brown`; `RP`), Team proof (`proof-team`; `RT`) and Documents (`docs-user`;
`RS`). Each group's resolutions file is part of its plans: a builder reads the sections its plan
names. Where a resolutions file and this file differ, this file holds; the places are marked in
those files as corrected at the wave's close.

## 3. Handed to this wave with no ledger entry

| Thing | Key | Where it is written |
|---|---|---|
| Scenarios 1 to 44 as tests on the harness; a reader of the recorded git calls and a mirror (18, 23, 40) | `proof-team-1` (the tools; the eight of tree `T0`), `proof-team-2` (the other 36) | `../wave-3/team-harness.md` 1.3; `O6` 2 |
| The run of two sessions, and its leg | `proof-team-1` (the driver), `proof-team-2` (its other checks; the leg) | `PT`, "One run through the platform" |
| `tools/gen_reference.py --check` behind the `gen_reference` step of `check.py static`; the SKIP line's test goes, and L-DOC's `open` clause | `docs-user-1` | `../wave-2/lint.md` 1.3; `O6` 1.1 |
| OR-5: in `DOC/troubleshooting.md` a heading `origin/<code>` for each of `ALL_CODES`, held by a test that reads it | `docs-user-2` | `../wave-4/origin-refusals.md` 1.3, 6 |
| The recipe for `discover` and `maintain` on a schedule, with session records kept | `docs-user-2`; its real run is leg D-R1 | `../wave-3/wf-spike-discover.md` 1.3; `DS` |
| A run that types `setup` writes nothing under a person's Claude Code configuration beyond what a session writes by itself | The home rule of section 9, for E3, E4's runs 1, 2 and 4, legs B-R1 and S | `L4`, the line of `e2e-smoke` |
| P10-3: one driven session over two workflows with a pause, a typed decision and the resume | Leg G-R2; `proof-green`'s D2 rests on it | The pending record of `skills-control` |
| The figures of platform items 7, 21 and 22 at wave scale | `proof-green` (`figures`); the probe record is the orchestrating session's | `SP/platform.md` |

## 4. The units

"After" names the units whose builders must be done before the key is cut: first the units and
rounds of earlier waves, then, after the semicolon, the keys of this wave. A name of wave 5 or 6 is
the key its wave's close gives it; a condition that is no unit (`TP`; a tree) is in THE ORDER OF
THE CUTS.

| Key | Packages | Builds | Owns | After (earlier; inside the wave) |
|---|---|---|---|---|
| `proof-green` | E3 | The checks of the greenfield proof's run: the six assertions of the proof's page, the driver's verdict read back, the figures of platform items 7, 21 and 22, a command that judges a run directory and starts no session | `EP/green_checks.py`, its test, its table of breaks, one cross test | `proof-drivers`; - |
| `proof-brown` | E4 | The checks of the brownfield proof's four runs, with the E4 assertion of P3REQ-03 and the assertion of P3REQ-05 part 9; a command that judges a run directory again | `EP/brown_checks.py`, its test, its table of breaks, two cross tests | `proof-drivers`; - |
| `proof-team-1` | M5 | The reader of the recorded git calls, the mirror, the scenario support, the table of the 44 scenarios, the overlay of two stories, the driver of the two-session run, the eight scenarios whose checks are M1's and M6's | New files of `TT`, `E/team_run.py`, the lint of the proof's page; hunks H1 and R1 | `team-harness`; - |
| `proof-team-2` | M5 | The other 36 scenarios, the walk of a story to a position, the run's checks that read M4's records and the driver's check, the leg `team` of the story tier | Six scenario files and one test file of `TT`; two hunks in part 1's modules; the hunks of the story tier's driver | `team-claims`, `team-records`, `team-handoff`, `team-mint`, `team-delivery`, `hand-commits`, `co-e2e`, and the units that build HC-2 and HC-4 as wave 6's close names them; `proof-team-1` |
| `proof-team-3` | M5 | The passage of the setup skill that offers team use, its lint clause, the value words, two spec pages | Two test files; hunks S1 to S3 | `hub-run`, `co-skills-control-tests`, and the round that builds PT-3; `proof-team-2` |
| `docs-user-1` | D2 | The reference generator and its six pages; the gen_reference step of the static check without its skip; the seven hand-written pages as far as they name what stands at the base; the plugin's README; the lints that hold a page to the tree | `tools/gen_reference.py`, seven pages of `next/docs`, the plugin's README, four test files | -; - |
| `docs-user-2` | D2 | What names a unit of waves 3 to 6: a subsection a script, the rules, the refused runs with a heading a code, the schedule recipe, the link to the migration page | Two test files; hunks in three pages of part 1 | `lint-close`, `docs-contrib`, `team-delivery`, `hand-commits`, `flags-duties`, `proof-drivers`; `docs-user-1` |
| `docs-user-3` | D2 | The team page; team use shown in the generated configuration keys; the link line and the map's line; the cross test with the passage | `next/docs/team.md`, one test file, one cross test; hunks | -; `docs-user-2`, `proof-team-3` |

**Bytes shipped** (D42): `proof-team-3`, 0.9 KB in `SU`; `docs-user-1`, at most 362 bytes more in
`P/README.md`; every other key none.

## 5. Findings: one unit each

A key's ledger findings are its entries of `rewrite/findings/triage/widen-wave7.json`, which the
orchestrating session keeps. As the keys now stand:

| Finding | Key in the triage | Also |
|---|---|---|
| `D33-30` | `proof-team-3` (the file says `proof-team`): part 2, the passage; `left-for-builder` | Part 1, the notice: M6, by the round of PT-3. Part 3, the team page: `docs-user-3` records "`D33-30` part 3, the team page: built here" in its outcome file |
| `ORCH-7` | `docs-user-1` (the file says `docs-user`): part 4, "Delivery mode" of `configuration.md`; `fixed`, naming the outcomes of `doctor` and `skills-control` for parts 2 and 3 | - |
| `P3REQ-03` | `proof-brown`, when `wf-feature` has closed: the E4 assertion as code (B8); `left-for-builder` | The briefing line: `close-out`; the fixture and driver: `proof-drivers` |
| `P3REQ-05` | `proof-brown`, when `hub-state` has closed: part 9's assertion as code (B11); `left-for-builder` | The fixture and driver: `proof-drivers` |

A holder keeps the id and a key of this wave meets a part: `d33-fix-2-C2-3` (`team-sync`: scenario
17's case, `proof-team-2`, which takes the id if `team-harness`' outcome leaves the scenario
open); `d33-fix-2-C2-1`, `-4` (`team-delivery`: scenarios 23 and 44, `proof-team-2`); `D36-9`
(`origin-refusals`: markers through the one helper, `proof-team-1`); `ORCH-16` (P10-11: the job
`team` on the first push, a condition of M5's pass). `P3REQ-02` part 4 stays `proof-drivers`'.
`D33-24` and `WB-delivery-pr-2` leave this wave no part.

Findings the plans write, entered in the ledger by the unit named, or by the orchestrating session
where a round must be cut before that unit: **PT-3** (M6, major; the orchestrating session, now:
`RT` 2.4 has the text), **PT-2** (B5; `proof-team-1`), **PT-1** (E2; `proof-team-2`), **DU-1**
(B0), **DU-2** (B6; both `docs-user-1`), **PB-2** (K1, E4; `proof-brown`, only if leg B-R1 answers
no). PB-1 is withdrawn. Their takers: section 8, "Rounds", and section 11.

## 6. Needs inside the wave

Keys built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's in these words; where the words differ, these
hold.

### 6.1 Promises

| # | Provider | Consumer | The promise | Cross test (the consumer writes it) |
|---|---|---|---|---|
| 1 | `proof-team-3` (its 3.6) | `docs-user-3` (its 3.7) | After step 5 of `SU`, a `text` fence holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`. `DOC/team.md` under `## Turning it on` holds one `text` fence with that line and no `toml` block | `X/test_proof_team__docs_user.py`: the first `text` fence after step 5 of `SU` equals the one under `## Turning it on`. It skips, naming `proof-team` 3.6, only while `TP` is absent; with `TP` present a missing fence on either side fails. `docs-user-3` is cut After `proof-team-3`, so the test first runs with both on its base |
| 2 | The orchestrating session | `proof-team-3`, `docs-user-3` | `next/tests/team/PASSED` (`TP`): one line, the 40 hex of the commit M5 passed on, written when section 9 says M5 has passed. Its presence is the one fact both keys turn on; no unit writes it | `l:not_yet` (`proof-team-1`) and `dp::team_withheld` (`docs-user-1`), each by its own rule on made states |
| 3 | `proof-green` | `proof-brown` | `RP` 3.2's three checks stand in both files under the names `driver_ok` (group `enforceable`, counted), `hooks_healthy` and `caps`: `GC.CHECKS` is a tuple of `Check(name, fn)` and `BC.checks_for(run)` returns such a tuple; each `fn(evidence) -> PB.Result`. On one run directory both files' three give equal `(name, group, ok, counted)` | `X/test_proof_green__proof_brown.py`: one made run directory a case (`done`; `stopped` at `until`; `stopped` at `needs_person`; `origin.state` `failed`; a counted check of the record not ok; `checks` absent). It skips, naming `proof-green` and `RP` 3.2, only while `EP/green_checks.py` is no file |

`proof-green` and `proof-brown` share no file and no helper: each rests on `RP` 3.1 and 3.2 word
for word and defines its own `Check = namedtuple("Check", "name fn")`. `proof-team` needs no code
of another unit of the wave; `proof-brown` takes of it only the sentence that the passage makes no
run again.

### 6.2 Rows

None. No table of the wave takes a row from two keys. The entries the leg `team` adds to `LEGS`,
`FLAGS` and the matrix are hunks in `e2e-story`'s files (1.2), beside the entry `behind-flag` of
`flags-duties` (6): `team` is last in each; whichever lands second merges the three lines.

### 6.3 After

| Consumer | Waits for | Why |
|---|---|---|
| `proof-team-2` | `proof-team-1` | It adds `W.to` and rows of `RN.CHECKS` to part 1's two modules, and its scenarios stand on part 1's tools |
| `proof-team-3` | `proof-team-2`; `TP` | The passage is written when the proof has passed; `p:notice` runs on the harness as part 1 left it |
| `docs-user-2` | `docs-user-1` | It extends three of its pages, and its tests read `GEN` |
| `docs-user-3` | `docs-user-2`; `proof-team-3`; `TP` | It turns `WITHHELD` of `GEN`, and its cross test reads the passage |

### 6.4 What units of earlier waves owe this wave

Carried by the orchestrating session into those units' launch notes or checked at the cut
(`LAUNCH-NOTES.md`, "For the orchestrating session at a cut"); no file of another wave is edited
here.

| Provider | Consumer | The promise | Held by |
|---|---|---|---|
| `proof-drivers` (6) | `proof-green`, `proof-brown` | `RP` 3.1, N1 to N12: the run directory; `RC.read(run_dir) -> dict` (`OSError` with no file, `ValueError` with no object), the one reader of `proof.json`; the record's `commit` of 40 hex; `turns`; `snapshots/<n>.json` with `status` and `heads`; `DRV`'s line; the stand-in; `RC.KEEP` matching `runs/**/*.json`; the script `green` on a recipe with no remote, `drive` typed before the `brief` approval; `brown-ingest`'s lint finding in a file no request names, reported as SARIF, with `commands.lint` and `lint_report` set before `ingest` measures; the act `commit`, once, as the first opening row of its phase `feature`; `--until waves=passed` for `brown-hub`; `RC.build`, the one builder of the record | The two cross tests `X/test_proof_drivers__proof_{green,brown}.py`, which run the real `DRV` behind the stand-in |
| `team-harness` (3) | `proof-team-1` | `../wave-3/team-harness.md` 3.1 to 3.6, as `RT` 3.5 lists the names | Every scenario |
| `origin-refusals` (4) | `proof-team-1`; `docs-user-2` | `U/caller_markers.py::write(root, *, session_id, agent_id, agent_type, cwd, origin) -> key`; `RF.ALL_CODES`, `CODES`, `WORDINGS`, `STATE_CODES`, and the message's end `More: docs/troubleshooting.md, under origin/<code>.` | `H.marker`'s tests; `dp::origin_headings` |
| `team-claims` (4); `team-records`, `team-handoff`, `team-mint` (5); `team-delivery`, `hand-commits` (6) | `proof-team-2` | The names of `RT` 3.5, each code on `T3` | The 36 scenarios; `g:checks`, `g:codes` |
| `team-delivery`, part B (HC-1, HC-3); the units wave 6's close names (HC-2, HC-4) | `proof-team-2`; `proof-brown`'s run 1 | `RT` 2.1. HC-1: `wave.js` names each `hand:<12>` of `g.metrics.hand_commits` with its `patch` in the review's prompt, returns as `coverage_missing` those not `checked`; that a wave or a verify run ends `blocked`, `environment` on a gate `error` beginning `history_` is the checkpoint's, by `hand-commits-1`'s checkpoint row, not `wave.js`'s (`../wave-6/ORDER.md` 9.2; corrected on 2026-12-02 as wave 6's close asks). HC-4: the green gate's failed result names each hand commit of the story's `delivery.hand_commits` beside the failure. HC-2: the same statements as HC-1 in `verify.js` | s34, s35, s38; leg B-R5 |
| `origin-proof` (5) | `proof-team-2`; every driver | `E/origin_driver.py::check_origin_driver(evidence) -> Result` | `g:origin` |
| M6, by the round of PT-3 | Every proof's run; `proof-team-3` | `_NOTICE_OFF`: "This state was written on another clone. If both will run the factory, first turn team use on, on the clone that has the project." A test of M6 holds the notice to hold none of `[team]`, `enabled` and `config set` | `p:notice` |
| `hub-run` (5) | `proof-team-3` | Steps 4 and 7 and the `sh` block of `SU` change; step 5 does not | `lp:passage` |
| `hub-state` (4), `hub-gates`, `hub-run` (5) | `proof-brown` | `VH.names(config) -> tuple`; `SH.baselined(root, name) -> bool`; `SH.wave_parts(root, cycle, wave) -> [(repo, closure \| None)]`; a story's `repo`; `U/hub_project.py`; a hub-level `ingest` opens one run with `parent` `""` and `repository` `""`, a member's run naming it as `parent` (stated in no plan of waves 4 and 5 as read: open, `RESOLUTIONS.md` 3) | `t::hub_*`, which skip, naming `hub-state`, until `vsdd.state.hub` imports |
| `survey-build` (3) | `proof-brown` | `config.frame.first_release`, a boolean, in the `verify` survey's answer | `t::delta` |
| `lint-close` (6), part A | `docs-user-1` | `SL.link_targets(text) -> list[str]`, public; T18 exempts L-DOC's `open` cell only while `tools/gen_reference.py` is no file; part B removes its own clause and sets no fixed text | `dp::links`, which skips only while `SL` lacks the name |
| `docs-contrib` (6) | `docs-user-1`; `docs-user-3` | `DL.count_problems(texts)`, `staging_problems(texts)`, `heading_problems(texts, headings)`; `WAITS`' row for `GEN`; the map of `next/README.md`, whose line for `docs/team.md` it hands over (DC-F1) | `dp::counts`, `::staging`, `::skeleton`; `tf::map` |
| `release-tools` (5) | `docs-user-1`, `proof-team-1` | In `T/lint/`, a design file is read through `CK.design_path`, `CK` loaded by path; `DOC/migrating-from-rc.md` | `dp::origin_limit`, `l:brackets` |

## 7. The seam

None. No mechanical change is needed by more than one key of the wave before it is cut. What the
wave needs of earlier work is a round the orchestrating session cuts on a finding, not a seam: the
round of PT-3 on M6 (before `K`), and the close-out batches that stand below a key's files
(`co-e2e`, `co-load-tests`, `co-check-bound`, `co-skills-control-tests`). The one public binding
`proof-team-1` needs in `E/run.py`, `process_sandboxed`, is its own sanctioned hunk (1.2):
`proof-drivers` asks E2 for four other public names (its PD-4) and never for this one, so the
statement has one writer. No `widen-fix-open` run in a worktree `seam-<n>` is asked for.

## 8. The order of the cuts

A key is cut when the builders named in its row are done (the mark `built`), from the tree named.
"The stack's top" is the top of the stack of closed levels, or the trunk once the stack has landed.
A join names its trees. "Coded against a plan" names what is not code on that tree; "Owed at the
meeting" is what is made when the key first stands on one tree with the unit named.

**Stages.** A stage is where a key can first start.

- **A, now:** `docs-user-1`, at once. `proof-team-1`, when the fixes of `team-harness` are done.
- **B, as wave 6's builders finish:** `proof-green` and `proof-brown`, each when the builder of
  `proof-drivers` is done; `proof-team-2`, on `T3`; `docs-user-2`, when all six units of wave 6
  are built. These four can be built beside each other and beside stage A: their paths are
  disjoint and none reads another's code but through promise 3.
- **C, after the proofs have passed on `K`:** `proof-team-3`, then `docs-user-3`.

**Rounds the orchestrating session cuts.**

- **PT-3** (M6; major), a light round on `S/cmd_init.py`, **landed before `K`** (1.1, item 4).
  Text and test: `RT` 2.4.
- **PT-1** (E2: one sentence of `SP/packaging/e2e-story-tier.md`), **PT-2** (B5: the overlay
  `two-stories` in `SP/packaging/sample-project.md`), **DU-1** (B0: `check-command.md`), **DU-2**
  (B6: `tests-lint.md`): spec sentences, for the spec round or `close-out`, before the cutover.
- **The R5 rounds:** a passage of `docs-user` whose run answered otherwise than the page says
  (section 9, the table of passages) is a light round on the key that owns the page.

**The cuts,** one row a key.

| Key | Cut when these builders are done | From which tree | Coded against a plan | Tests that skip until | Owed at the meeting |
|---|---|---|---|---|---|
| `docs-user-1` | None: at once after this close (the three tool changes of `RS` R1 are made) | The stack's top (df1669a3 when this was written), or the trunk once the stack has landed | `lint-close` A (`SL.link_targets`; T18), `docs-contrib` (`DL`'s three functions; `WAITS`) | `dp::links`, until `SL.link_targets` stands; `dp::counts` and `dp::staging`, until `T/lint/docs_contrib_lint.py` is a file | It lands after `co-load-tests` and `co-check-bound`; the docstring of `TestCommandShape` with `lint-close` A; `rules.md` again after `lint-close` A's sort, by the sync's run of `GEN` |
| `proof-team-1` | `team-harness` (its fixes) | `T0`: the tree of `team-harness` after its fix pass | `origin-refusals` 3.5 where it is not below; `team-claims` 3 (the claim file's path; four codes) | `s16`, on a failed loopback bind where `CI` is unset; none on another unit | `H.marker`'s one call of `caller_markers.write` (`D36-9`) with `origin-refusals`; rehearsals T-R2 and T-R3 |
| `proof-green` | `proof-drivers` | The built tree of `proof-drivers`, on which N3, N8 and N9 of `RP` 3.1 hold; a row it lacks is corrected in the plan first | `e2e-smoke` (the prompt count's definition), `wf-wave`, `wf-feature`, `wf-release` (a literal each) | The cross test, only while `EP/record.py` is no file: never on this tree | N1 to N9 as built, in its return; legs G-R4 to G-R6 |
| `proof-brown` | `proof-drivers` | The built tree of `proof-drivers`, on which N3 and N10 to N12 hold | `survey-build` (`first_release`); `hub-state`, `hub-gates`, `hub-run` (B11 to B13); `team-delivery` part B and `hand-commits` (run 1's hand commit: no code) | `t::hub_*`, until `vsdd.state.hub` imports; `X/test_proof_green__proof_brown.py`, only while `EP/green_checks.py` is no file | The hub-level `ingest` run's `parent` and `repository` with `hub-gates`; legs B-R4 and B-R5 |
| `proof-team-2` | `team-claims`, `team-records`, `team-handoff`, `team-mint`, `team-delivery` (its part B), `hand-commits`, the units that build HC-2 and HC-4, `co-e2e`, `proof-team-1` | `T3`: a join of the built trees of `proof-team-1`, `team-claims`, `team-records`, `team-handoff`, `team-mint`, `team-delivery`, `hand-commits` and the units that build HC-2 and HC-4, with the batch `co-e2e` on it | `origin-proof` 3.1 and the leg of `flags-duties`, where their builders are not done | `g:origin`, only while `E/origin_driver.py` is no file | The three lines of `LEGS`, `FLAGS` and the matrix with the leg of `flags-duties`, `team` last; `MINUTES["team"]` after leg T-R4; the job `team`'s `timeout-minutes` if `pytest tests/team` passes 20 minutes |
| `docs-user-2` | `lint-close` (both parts), `docs-contrib`, `team-delivery`, `hand-commits`, `flags-duties`, `proof-drivers`, `docs-user-1` | A join of the built trees of `docs-user-1`, `lint-close`, `docs-contrib`, `team-delivery`, `hand-commits`, `flags-duties` and `proof-drivers` | None: every name is code there | None | The recipe's line as leg D-R1 used it; the passages of the table below |
| `proof-team-3` | `proof-team-2`; `TP` stands (M5 has passed on `K`) | The stack's top, or the trunk: the commit that holds `TP`, with the batch `co-skills-control-tests` on it; the round of PT-3 and the hunk of hub-run in the skill are below it | None | None | Leg S, typed from this key's worktree before it lands; S3 quoted again from the base |
| `docs-user-3` | `proof-team-3`, `docs-user-2`; `TP` stands | A join of `proof-team-3`'s built tree with `docs-user-2` | None | `X/test_proof_team__docs_user.py`, only while `TP` is absent: never on this tree | "Turning it on" against what leg S showed |

A key is synced onto each unit of its After cell when that unit closes. A plan is read against
the launch notes and `RESOLUTIONS.md` 3 before its key is cut, and corrected where a name on the
tree differs.

**On landing.** A cross test runs once both its units are on one tree; a failure there is settled
by the unit whose code departs from the promise as section 6 words it. The first sync of any unit
after `docs-user-1` has landed runs `GEN`; a unit of waves 3 to 6 that lands later and changes a
source of a page commits the pages (`LAUNCH-NOTES.md`, "Every unit").

## 9. The order of the runs

Every real run is the orchestrating session's, from a shell outside the Bash sandbox, in a new
directory `<D>` under `~/.cache/vsdd-factory/e2e/` (`PR3-1`), from `next/` of a detached tree `$W`
of the commit named (`git worktree add --detach $W <commit>` outside the repository; `cd $W/next &&
UV_SYSTEM_CERTS=1 uv sync`). `C` = `uv run --no-sync python -B tests/e2e`; `GCK`, `BCK` = `C/proofs/{green,brown}_checks.py`.
Every session is `PB.run_attempt`'s, with `--strict-mcp-config` in its line (question 6 of
`../wave-4/RESOLUTIONS.md` 5 stands) and `gh` the double; O-DRIVER judges each once `origin-proof`
is on the tree. A rehearsal is a run of a part of a proof on the tree as it stands: it cuts no unit
and is no condition of a unit's close. This section holds over `RP` 3.3 to 3.5, 4.1, 5.1 and 5.2
and over `RT` 3.2 and 3.3, which keep the set-ups and the reasons.

### The home rule

One text for every run that types `setup`: leg B-R1, E3, E4's runs 1, 2 and 4, leg S.

1. A run signs in from the caller's home, as the story tier does: neither `HOME` nor
   `CLAUDE_CONFIG_DIR` is set for it, and no `--claude-home` is passed.
2. Before the run: `touch <D>/stamp`.
3. After it, nothing of the person's Claude Code configuration is newer than the stamp. With `H` =
   `${CLAUDE_CONFIG_DIR:-$HOME/.claude}`: `find "$H" -newer <D>/stamp -type f`, less the files a
   session writes by itself, prints nothing; and so does `find` on the path `vsdd doctor
   --install-shim` writes (`SU`, step 11 a). What a session writes by itself is measured, not
   assumed: leg G-R1, which types no skill, is run after a stamp of its own, and the top-level names
   under `H` it leaves newer are the list (expected: `projects/` and the session folders;
   `~/.claude.json` lies outside `H`). `settings.json`, `settings.local.json`, `CLAUDE.md`,
   `agents/`, `commands/`, `skills/`, `hooks/`, `plugins/` and `keybindings.json` are never on that
   list, whatever the control shows. Other sessions run on this machine: a hit on one of those
   names is read with its time and owner before it is called the run's.
4. A scratch directory is used only if leg B-R1 has shown that a session signs in under one and
   the orchestrating session chooses it. The run is then started as `HOME=<D>/home DRV ...
   --claude-home <D>/home/.claude`, and item 3 still holds over the caller's real `H`.
5. If leg B-R1 shows that a plain reply typed by `--resume` does not continue `setup`'s
   conversation, the scripts' `setup` rows become `terminal vsdd init --auto-allow extended`
   (`PDR`, question 4), no proof types `setup`, `proof-brown` writes PB-2, and leg S is typed in an
   interactive session.

### The rehearsals, in order

The first five run from the stack's top once the stack has landed (`$W` at the trunk); the others
as the units they need are built. Caps are in dollars, cheap tier unless two are given (cheap /
roster).

| Leg | When | Command line | Cap | A yes; a no |
|---|---|---|---|---|
| G-R1 | The stack landed | `C/tier.py --legs plain,pr --tier cheap --out <D>`; a stamp first, as the home rule's control | 12 a leg | Exit 0, `tier.json` `ok`, a pull request merged on the double. No: the story path's owner; `pr`: G4a. It stands for `proof-team`'s `pr` rehearsal too: run once |
| G-R2 | The stack landed | P10-3: the four sessions a to d of `RP` 4.1 (`brief`; `drive`; `decide brief approve` and `decide spec approve`, each by `--resume`) | 20 in all; an hour | `RP` 4.1's yes: the decisions typed into the driving session launch `spec`, then `plan`. Each no and what it changes: `RP` 4.1. `proof-green`'s D2 and its booking's counts rest on it |
| B-R1 | The stack landed | `setup`: `RP` 5.1, R1 (three turns: the command, `extended`, `no`). First as written there, with `HOME` and `CLAUDE_CONFIG_DIR` in `<D>/home`: the probe of a scratch home. If that session does not sign in: again from the caller's home, under the home rule | 0.5 a turn | `scope = "extended"` in the project file, `condition` `ready`, the home rule's item 3. No: items 4 and 5 of the home rule |
| B-R2 | After B-R1, on its project | `/vsdd-factory:ingest`, then `/vsdd-factory:decide spec approve`: `RP` 5.1, R2 | 8; 45 minutes | `workflow.launched` with `workflow: "ingest"`; the `spec` decision opened, then approved; B1 reads `mode` `exit` (N10, measured). No: W9, G1 |
| B-R3 | The stack landed | `vsdd import` on a layout of `U/importer_layouts.py`: `RP` 5.1, R3. No session | None | `state` `imported`; `next` is `feature` with a request of the report. No: S5 |
| T-R2 | `e2e-smoke` built | `C/smoke/run.py p10_identity --dir <D>` | The probe's own | Two sessions in one project, one lock. No: E1 |
| G-R3 | `e2e-smoke` built | `C/smoke/run.py prompts` (probe 7) | The probe's own | The count 0 at `extended`. No: H6, and the user's question on the prompt count |
| T-R3 | `proof-team-1` and `team-claims` on one tree | `C/team_run.py --dir <D> --only stories` | 12 / 60 | Two claims, `runs_overlapped`, `no_refused_write`, each session's seconds. No: M2; or the story sessions run one after the other and "at the same time" rests on scenario 32 |
| G-R4 | `proof-drivers` built | `DRV green --until open=spec --dir <D>` | The script's total, within E3's 75 | The driver stops at `until`; `GCK <D>` judges what is there. No: E3's driver, K1, W4 |
| B-R4 | `proof-drivers` built | `DRV brown-ingest --until open=spec`; `DRV brown-bare --until open=spec`; `DRV brown-import --until next=workflow`; with `hub-run`, `DRV brown-hub --until open=spec` | Each run's cap below | Each record ends `stopped` at `until` (`brown-import` exits 1 all the same: nothing was launched, so `origin` is `not_applicable`; the record is what is read). No: E4's driver; the recipe |
| G-R5 | With `wf-wave` | `DRV green --until next=workflow:verify --dir <D>` on a tree that does not ship `verify.js` (the bare word: `PDR` 3.3; a condition is judged only on the snapshot after an act); on a tree that ships it, `--until open=release` | Within E3's 75 | `scaffold_alone`, `config_by_code`, `prompts_wave` measured. No: 3.3 of `proof-green.md` names the owner |
| B-R5 | `proof-drivers`, `team-delivery` part B and `hand-commits` on one tree, with `wf-wave` and `wf-feature` | `DRV brown-ingest --until waves=passed --dir <D>`, then `BCK <D>` for B1 to B3 | Run 1's 40 | The feature's wave closes: its reviewer checked `hand:<12>` of the pushed commit, a round failed on the new lint finding and a later one passed. A round left open at its cap on the item: W3 (HC-1). It is the first real review of a hand commit |
| T-R4 | `proof-team-2` built, before it lands | `C/team_run.py --dir <D>`, whole, cheap | 18 / 90 | Every check of `RN`; the wave session's seconds. A session over 14 minutes: `MINUTES["team"]` and the window change in `proof-team-2` before it lands |
| G-R6 | With `wf-verify`, `release`, `wf-release` | `DRV green --tier cheap --dir <D> --total 75`, then `GCK <D>` | 75 | E3's pass, before `K`. No: the owner 3.3 of `proof-green.md` names |

### The three proofs' runs, on `K`

On the one commit `K`, when 1.1 holds there. At most six sessions of the proofs run at once,
unless the orchestrating session sets another number. Unit builds and fix rounds may run beside
them; no whole-suite run and no other real session does. Each run has its own run directory,
project, plugin copy and double state; the runs share the tree of `K` (read only), the sign-in
and the `uv` cache. A run whose record says `dirty` true is no run of `K`.

1. **M5-a** first: no session, minutes.
2. **Together: M5-b** (two sessions, then one), **E3** (one) and **E4's runs 3 and 2** (one each),
   the cheapest of E4.
3. **E4's runs 1 and 4** when M5-b has ended.

| Leg | Command line | Booked: cheap; roster | Hours | Passed when |
|---|---|---|---|---|
| M5-a | `cd $W/next && uv run --no-sync python -B -m pytest -q -p no:cacheprovider tests/team`, on macOS outside the sandbox; the same steps in `docker run ubuntu:22.04` at git 2.34 on a copy without `.git`; the job `team` of `ci.yml` on a push of `rewrite/v1` that holds `K` (P10-11) | None | Minutes | 44 scenarios pass on both legs; a failing scenario is a finding on the package of its first check |
| M5-b | `C/tier.py --legs team --tier cheap --out <D>`; then with `--tier roster` | 18 capped, about 2 spent; 90 capped, about 4 | Under 1 | Exit 0: every counted check of `RN`. A failed check: its package (`proof-team-2.md` 3.5) |
| E3 | `DRV green --tier cheap --dir <D> --total 75`, then `GCK <D>` | 18 expected, 75 capped; 34, 135 | 3; 5 | Both commands exit 0, neither alone (`RP` 3.2) |
| E4-3 | `DRV brown-import --tier cheap --total 15 --dir <D>`, then `BCK <D>`: the person's `vsdd import`; the queued feature. 28 starts booked | 3, 15; 6, 25 | 1 | The same |
| E4-2 | `DRV brown-bare --tier cheap --total 35 --dir <D>`, then `BCK <D>`: `setup`; `ingest`, the approval; a bug fix, the chores first, through its release; a second fix. 74 starts | 9, 35; 16, 65 | 2.5 | The same |
| E4-1 | `DRV brown-ingest --tier cheap --total 40 --dir <D>`, then `BCK <D>`: `setup`, N10's rows; `ingest`, the approval; N11's commit; a standard feature, then a bug fix, each through its release. 86 starts | 10, 40; 18, 75 | 3 | The same |
| E4-4 | `DRV brown-hub --tier cheap --total 35 --until waves=passed --dir <D>`, then `BCK <D>`: `setup --hub`; `ingest`, the approval; the cross feature to its wave's close. 70 starts | 8, 35; 15, 60 | 2.5 | The same |

Nothing of E3 and E4 is measured: booked at a story's 0.69 dollars cheap and 1.26 roster for 6
agent starts, the cap four times that, two minutes a start; the cheap run corrects the roster's
booking (D37). E4, all four: 30 dollars expected, 125 capped, about 3 hours; roster 55 and 225,
about 4.5.

**The tiers.** Until the user rules (`RESOLUTIONS.md` 4): the cheap tier first, all three; when
all three have passed there, the roster tier in the same order on `K`. `TP` is written on the
cheap pass; the cutover waits for the user's line on the tier.

**When M5 has passed, and `TP`.** M5-a passed on both local legs and M5-b exited 0 on `K`: the
orchestrating session writes `TP`, one line, `K`'s 40 hex, so that `proof-team-3` and
`docs-user-3` are cut. The job `team` green on the first push that holds `K` confirms it
(P10-11); the cutover does not start before that job is green. A red job there is a finding on
the package of the first failing scenario, and `TP` is removed until it is fixed. Whether the
two local legs may stand in this way is the user's question; this is the default.

### After a fix: what is made again

One rule for the three proofs. On the new commit `K2`: `git diff --name-only <the record's commit>
K2 -- next/plugins/vsdd-factory next/tests/e2e next/tests/doubles`, and for M5 also
`next/tests/team`, which its run executes. A run stands only when every path printed is on its
closed list of paths its sessions and driver never execute; otherwise the story run is made, then
the run again, whole, on `K2`, and "passed on one commit" is said of `K2`. No Python module of the
plugin is on a list (an import is an execution) but the importer. A change of a checks file alone
needs no run: its command is run again on the kept directory (`GCK`, `BCK`; `RN --assert-only`).
M5-a is made again, whole, after any fix. No run is resumed across commits.

| Run | Its closed list |
|---|---|
| Each of the three proofs | `P/README.md`; `E/smoke/`; `S/imports/` and `S/cmd_import.py` (but E4-3) |
| E3 | Also `WF/ingest.js`, `WF/multi.js`, `WF/discover.js`, `WF/maintain.js`; `EP/brown_checks.py`, `EP/scripts/brown-*.toml`; each directory under `E/fixtures/`; `E/sample-project/`; `E/tier.py`; `RN` |
| E4, each run | Also `WF/discover.js`, `WF/maintain.js`; `EP/green_checks.py`, `EP/scripts/green.toml` and the three other `brown-*.toml`; `E/briefs/`; `E/tier.py`; `RN`; `E/fixtures/story-ready/`, `holdout/`, `story-behind-flag/` |
| E4-1 | Also `WF/multi.js`; `E/fixtures/no-tests/`, `legacy-tally/`, `hub/` |
| E4-2 | Also `WF/multi.js`; `E/fixtures/legacy-tally/`, `hub/` |
| E4-3 | Also `WF/ingest.js`, `WF/multi.js`; `E/fixtures/brownfield/`, `no-tests/`, `hub/`. Not `S/imports/`, `S/cmd_import.py` |
| E4-4 | Also `E/fixtures/brownfield/`, `no-tests/`, `legacy-tally/` |
| M5-b | Also `WF/spec.js`, `plan.js`, `ingest.js`, `discover.js`, `maintain.js`, `feature.js`, `verify.js`, `release.js`, `multi.js` (not `spike.js`: a story's step may ask a spike); `EP/`; `E/briefs/`; each directory under `E/fixtures/` (the run loads `TT/fixtures/two-stories/` through `E/fixtures/load.py`, which is on no list, onto `E/sample-project/`, which is on none either); under `TT`: `test_*.py`, `scenarios.py`, `gitread.py`, `mirror.py`, `proof_team_breaks.json`, `PASSED` |

**Two written exemptions,** each a hunk the diff by file cannot tell from a fix:
- **The passage** (`proof-team-3`, S1): step 5's last sentences of `SU` and the fence after step
  5. `setup` is typed in E3 and in E4's runs 1, 2 and 4, none on a clone whose condition is
  `unmounted`, the one condition that runs step 5; M5's sessions type no skill. It makes no run
  again; leg S is its one real typing.
- **`LG.MINUTES["team"]`**: one integer, read by one statement of `E/tier.py` and only under
  `--within`, which no run of the proofs passes. It is settled before `K` (T-R4); if it must
  change after `K`, it lands with `proof-team-3` and makes no run again.

What lands after `K` otherwise (`TP`; `docs-user-2`, `-3`; the tests and spec pages of
`proof-team-3`) is outside the diff's paths or on every list. The passes stand on the cutover's
commit when that diff from `K` prints only listed paths and the two exempted hunks.

### Outside the proofs' window

Two real runs of other plans, each made when no proof's run is going:

| Leg | When | Command line | Cap | A yes; a no |
|---|---|---|---|---|
| D-R1 | `wf-maintain` closed; before `docs-user-2` lands | The recipe's wrapper of `RS` R8, run under `sh` in a project made by `E/make_sample_repo.sh -n` and initialised at scope `extended`: `claude -p "/vsdd-factory:maintain" --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep"` with `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`; for this run only, `--max-budget-usd 8` is appended | 8; 45 minutes (set at the close: the plan gave none) | The run reaches its end and `workflow.launched` names `maintain`: the page lands with that line. No: what the run lacked changes the line, or `## On a schedule` says both run on demand only and `dx` goes (`docs-user-2.md` 5.5) |
| S | `proof-team-3` built, before it lands | `/vsdd-factory:setup` typed in a `git clone` of a `make_team` remote with team use off (condition `unmounted`), from that key's worktree, under the home rule | 2 | The notice without the line; 3.6's offer and its one line; no `config set` call in the run's result; the home rule's item 3. No: K1, a fix round on `proof-team-3` |

### The passages of `docs-user` to compare after a run

A run whose result differs from the passage reopens it as a light round on the key that owns the
page, before the cutover.

| Passage | Key | Compared after |
|---|---|---|
| `getting-started.md`: "Set up a project", "The session briefing" | `docs-user-1` | B-R1; E3; E4's runs 1, 2 and 4: what a typed `setup` asks and writes, the briefing's lines |
| `running-the-pipeline.md`: "Where a run stops", "Resuming", "Driving" | `docs-user-1` | G-R2 (P10-3); E3 |
| `running-the-pipeline.md`: "On a schedule" | `docs-user-2` | D-R1 |
| `troubleshooting.md`: "Refused runs" | `docs-user-2` | Any run a driver ended on `origin`: the entry of that code |
| `team.md`: "Turning it on" | `docs-user-3` | Leg S |

## 10. Decided at the close, and texts the plans cite

**10.1 The parts of `RN`'s checks** (`proof-team-1.md` 3.5, `proof-team-2.md` 3.5). `RN.CHECKS` is
one table of `(name, fn)`. `proof-team-1` builds the per-session `session_ended`,
`named_workflow_ran` and `tier_applied`, with `runs_overlapped` and `no_refused_write`: what leg
T-R3 reports. `proof-team-2` adds `origin_driver`, `stories_merged`, `merged_by`,
`integration_holds`, `no_claim_left`, `nothing_aside` and `wave_gate`, and tests every check on an
end state `W.to` made. The report's keys do not change between the parts; no test pins the count.

**10.2 The hunks of the leg `team`.** The orchestrating session's ruling names "in
`tests/e2e/legs.py` the row of FLAGS, RUNNERS and runner(); one statement of
`tests/e2e/tier.py::_run_leg`; the loop line of the tier's test; `root_name` and `marker` in
`tests/team/harness.py`", and cites `RT` 2.3. It is read by that citation: every line of `RT` 2.3
is sanctioned and written in `paths.txt`, L1 to L4, T1 to T3, R1, U1, Y1, Y2, H1 and S1 to S3. T1
carries decision D9: without it `tier.py` with no `--legs` would run `team`, and the story run of
`../ORDER.md` 7 would change its booking.

**10.3 The session environment of `RN`** is `RT` 2.2's, key by key, built in `RN`: `PATH` with
`T/doubles/gh` first; `GH_DOUBLE_STATE` = `<dir>/remote/gh`; `GH_DOUBLE_PYTHON`;
`GIT_CONFIG_GLOBAL=/dev/null`; `GIT_CONFIG_NOSYSTEM=1`. `LG._double_env` names another state
directory (`<run directory>/gh-double`), so no name of `LG` is imported for it.

**10.4 No part of a unit edits an earlier part's test file, and each key has a table of breaks of
its own,** `next/tests/unit/<key, with underscores>_breaks.json`, so that every key owns its tests
and the launch tool finds them by its `own` lines. `proof-team-1` holds its eight scenarios in one
file, `TT/test_proof_team_base.py`; `proof-team-2` owns the six files by the page's groups and
`TT/test_proof_team_leg.py` (`g`: `walk_to`, `checks`, `codes`, `origin`, `tier`; `RT` calls them
`k:walk_to` and `n:checks` to `n:tier`); `n:not_a_leg` of `RT` is dropped: before part 2 an unknown
leg is refused by `e2e-story`'s own test. `proof-team-3` has `lp:passage`
(`T/lint/test_proof_team_passage.py`) and `p:notice` (`TT/test_proof_team_passage.py`), which `RT`
calls `l:passage` and `k:notice`. `docs-user-2` has `dx` and `dn` (`T/lint/test_docs_user_named.py`:
`origin_headings`, `origin_plain`, `scripts`); `docs-user-3` has `dt::team_page`
(`T/lint/test_docs_user_team.py`). `docs-user-1`'s page tests read every page of `next/docs` but
the migration page, and its rule for team use already judges the turned state.

**10.5 The old plan files.** `proof-team.md` and `docs-user.md` are maps from the one plan each
group wrote to the three plans of its keys; a citation "the plan, section n" in `RT` or `RS` is
read through them.

**10.6 E4's run 4 ends at its wave's close** (`--until waves=passed`). The proof's page asserts of
the hub run two baselines from one `ingest`, one story a member and a wave that closes with both
parts (B11 to B13), and nothing of a hub's `verify` or `release`. Those are `hub-deliver`'s since
wave 5's close, which lets both end without a hand-made decision; the driver serves either end
(`../wave-6/RESOLUTIONS-duties.md` 5, item 5). A run 4 through its release is not planned: if the
orchestrating session wants one, it is the same script without `--until`, at the script's total.

**10.7 Names the checks rest on,** from `../wave-6/RESOLUTIONS-duties.md` 3.1, 3.2 and 5: the
opening row of the script `green` that types `drive` has the `row` `drive-open`; in `brown-ingest`
the lint command is set by `terminal vsdd config set commands.lint ...` and `commands.lint_report
sarif:build/lint.sarif`, the inherited finding lies in `tally/units.py`, and the act `commit` lays
`tally/audit.py` (the mark); a snapshot's `heads` are refs, of which one of `refs/heads` moves at
that act; a `--until` stop before any workflow was launched exits 1 with `origin`
`not_applicable`, so the cross tests assert the check `record` and never the driver's exit.

## 11. For the cutover

This is the last wave: nothing is triaged to a next one. Before step X0 of
`SP/packaging/cutover-steps.md`:

1. E3, E4 and M5 passed on `K` (the tier as the user rules; the job `team` green on a push that
   holds `K`); `TP` written; the passes still standing on the cutover's commit by the diff rule.
2. `proof-team-3` and the three keys of `docs-user` landed; each passage of the table above
   compared with its run; `gen_reference --check` clean.
3. Each proof's figures written where `close-out`'s limits stand, so that the user sees them with
   the list of limits 1.0 ships with (`../ORDER.md` 7): E3's prompt count, escape rate, agent
   starts and cost; E4's four costs; M5-b's seconds a session; and the limits the user's answers
   set (`RESOLUTIONS.md` 4).
4. The findings the wave wrote are built or written as limits: PT-1, PT-2, DU-1, DU-2 (spec
   sentences); PB-2 if written; the hub-level `ingest` fact of 6.4.
5. The user's rulings of `RESOLUTIONS.md` 4, above all which check names of the job `team` (and of
   `git-floor`) step X4 requires, and whether the entry `team` of the job `story` of `e2e.yml` is
   among them.
6. The secret `CLAUDE_MP_PAT` replaced and checked by name and date before step X5's release (the
   repository's `CLAUDE.md`); the question on `ANTHROPIC_API_KEY` for `e2e.yml` answered.

At X3, `uv run python tools/check.py` from the root runs `gen_reference --check`, which fails when
it cannot measure, and the root `next.yml` that carried the job `team` is deleted, so that job then
runs from the promoted `ci.yml`: its first run there is read before X4.
