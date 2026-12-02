# Resolutions: wave 7, the Team proof group

What was decided on `REVIEW-teamproof.md` and written into the one plan of the group,
`proof-team.md`. The plan cites this file as `RT`: section 2 holds the readings the plan rests on,
each normative for the builder that cites it, and section 3 the passages moved out of the plan to
keep it under the cap; a builder reads both with the plan. Section 4 is what the planning close, the
orchestrating session and the user must still carry: only the plan and this file could be written
here, so `ORDER.md`, `paths.txt`, the ledger and the plans of the other two groups (`docs-user`,
`proof-brown`) are corrected by the close from it. Paths and abbreviations as the plan's head; also
`ST` = `E/probes/story.py`, `DD` = `T/doubles/gh`, `WS` = `TW/wave_scenario.mjs`, `REL` =
`../wave-4/release.md`. The plan is under 28,000 bytes and keeps its eight sections. Planned
against the trunk `df1669a3`; what is said of a unit that is not on it is that unit's promise.
Opened in the code at that commit before deciding: `E/{legs,tier,run,probe}.py`,
`E/probes/story.py`, `E/fixtures/load.py`, `U/test_e2e_story_tier.py`,
`T/lint/test_e2e_story_workflow.py`, `e2e.yml`, `S/gitrun.py`, `S/sync.py::_result`,
`S/cmd_init.py::_NOTICE_OFF`, `SU`, `U/test_skills_control_commands.py` (`VALUE_WORDS`),
`T/lint/test_skills_control_files.py`, `U/{wave_project,release_project}.py`. Read as promises,
as they stood on 2026-12-02 at 01:20: `TH`, `TC`, `OR`, `TR`, `OP`, `TD`, `HC`, `hub-run`,
`release-tools`, `docs-user` (01:15), `proof-brown`, and the reviews of the other two groups.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG7-teamproof-1 | needs-a-person | The plan now states the need and codes against it: `T3` is the tree with `team-delivery`, `hand-commits` and the rounds that build HC-1 and HC-4; its EARLY CUT table (3.5) has their row with the redo "s34, s35, s38"; its 1.3 says part 2 is not cut before they stand; 2.1 gives each promise in `hand-commits`' words and what each scenario asserts with it, with no model. Who builds them is the orchestrating session's ruling (section 4, item 1). The other answer, measuring those clauses at the tool alone and rewording `PT` 34 and 35, is the user's and is not planned |
| WG7-teamproof-2 | fixed | `W.two_stories(directory, *, root_name="proj")` loads into `directory / root_name`. `make_team` and `Team.clone` gain `root_name=None` (the name of the root the builder returned) and `make_team` raises `bad_root` when that root is no direct child of `<directory>/a` or is not named as asked. `RN` passes `partial(W.two_stories, root_name="project")` and `root_name="project"`. `k:overlay` and `n:paths` hold both roots and that neither is its clone's `HOME` (2.2) |
| WG7-teamproof-3 | fixed | 2.2: `RN` writes each run directory's `run.json` as `RU` does before a first attempt (`tier`, `budget_usd`, `timeout_minutes`, `claude_version`, `workflow`); its own record carries `claude_version`; B's wave session has its own run directory, `<dir>/b-wave`, whose `project` is a symbolic link to B's root, so no file of `PB` changes; `tier_applied` joins the per-session checks; `n:paths` asserts each record's keys and `n:checks` has a roster case |
| WG7-teamproof-4 | fixed | `--timeout M` limits each session. The tier gives the leg its own attempt minutes: `LG.MINUTES = {"team": 20}`, read by one statement of `TI::_run_leg` (2.3, T2). 2.3 states what `--within 50` and the job's 60 minutes give the leg; `n:tier` has the `--within` case. Carried: the lines of `paths.txt` (section 4, item 2) |
| WG7-teamproof-5 | fixed | Decision D9 of the plan: a leg of `RUNNERS` is out of the tier's default set (one statement of `TI::_legs_requested`, T1), so the story run of `../ORDER.md` 7 stays the driver's legs and its booking; `team` runs when named, as the matrix names it. `legs.refusals` lists only legs without a runner (L4); the header line of `e2e.yml` changes with the matrix (Y2); PT-1 carries the sentence for `e2e-story-tier.md` |
| WG7-teamproof-6 | fixed | The leg stays; the fallback (no leg, a job of its own) is dropped from the plan. Every hunk beyond the fence is named by file and statement in 2.3 and listed in the plan's section 2: L1 to L4, T1 to T3, R1, U1, Y1, Y2, and part 3's two (`PINNED["setup"]`, `VALUE_WORDS`). Part 2's tier hunks are cut only when the close has written them in `paths.txt`; until then `n:not_a_leg` holds that `tier.py --legs team` exits 2. Carried: section 4, item 2 |
| WG7-teamproof-7 | fixed | `GR.REMOTE_COMMANDS`: `gitrun`'s three and `pull`, `clone`, `submodule`, `fetch-pack`, `send-pack`, `archive --remote`, and `remote` followed by `update`, `show`, `prune` or `set-head`. The three are read by the grammar; a call of any other member is `unread` and fails the scenario; `pull` leaves the grammar. `k:reader` ties `NETWORK_COMMANDS` to be a subset and has the `pull`, `remote update` and `clone` cases, with the break "drop `pull` from the set". The product's plain `git remote` (four callers at the base) is no member |
| WG7-teamproof-8 | fixed | D8 reads `RN.CLAIM_CODES` (`claim_not_held`, `claim_held`, `claim_lost`, `claim_held_elsewhere`) in three places: each clone's event log, the tool results of its sessions' transcripts, and the `problems` of `vsdd status --json` run on the clone after the run. `team-claims` gives the codes no one tuple, so `n:codes` ties the list to the literals of `S/{claims,claims_sync,status_claims}.py`. `n:checks` has a case a code and a place. The hand-on to the ledger and the question to `team-claims`' planner are gone |
| WG7-teamproof-9 | fixed | The first option, which is T-JOIN's own wording and D33's rule. The plan records `D33-30` part 1 as not confirmed; writes finding PT-3 for M6 with the replacement text of `_NOTICE_OFF` (2.4); makes part 3 wait for it (1.1, 1.3, EARLY CUT) and holds it by `k:notice`; and rewords 3.6 to "on the clone that has the project". Carried: PT-3 into the ledger and to a round before part 3 (section 4, item 3). The other option, a notice that keeps the line, would need the user to amend D33 and is not planned |
| WG7-teamproof-10 | fixed | As WG7-docs-1 resolves it, and as `docs-user.md` now words it: 3.6's `text` fence stands. The plan's section 4 names `docs-user` P3 as the consumer with the promise in the same words and the cross test `X/test_proof_team__docs_user.py`, which `docs-user` writes; "no cross test" is gone. Both units turn on `TT/PASSED`. Carried: the promise in `ORDER.md` 6 (section 4, item 4) |
| WG7-teamproof-11 | fixed | 3.6 now says E4 types `setup` in runs 1, 2 and 4, none on a clone whose condition is `unmounted`, the one condition that runs step 5; so part 3's hunk reruns no run of E4, and leg S is the passage's one real typing. Carried: the ruling written once and the exception in `proof-brown`'s rerun map (section 4, item 5) |
| WG7-teamproof-12 | fixed | AS READ (3.1) and the EARLY CUT rows are corrected against `team-records` (01:14), `team-delivery` (00:58) and `hand-commits` (00:57): `merged_by` is `{person, clone, how}`; `metrics.elsewhere`; a wave run's `next` of kind `human`; `PT` 23 and 44 as `TD` 6 words them. s23's first case is a `make_team` team with team use off and A in `local` mode, walked to `delivered` with its rebase; its second is `U/test_story_ready.py` under the wrapper. s44 has the first-push case |
| WG7-teamproof-13 | fixed | 2.2: `RN` carries the rows of `RU` that can apply to it, each an exit 2, through `RU`'s public names: the version floor, build drift and the two workflow files before anything is made; the sandbox and the plugin's validation for each clone once the team is made. The sandbox row needs one public binding in `RU` (R1). The settings-file row, the resume rows and the total cannot apply, and 2.2 says why. `n:refusals` has a row each |
| WG7-teamproof-14 | fixed | The hunk is named in section 2 and 2.3: `VALUE_WORDS` gains `off`, `on`, `unmeasured`, `pr`, `required` under one comment naming step 5. The passage keeps its backticks |
| WG7-teamproof-15 | fixed | s16 skips on a failed bind only where `CI` is unset; with `CI` set a failed bind fails it with the daemon's output. `k:skip_reason` covers both |
| WG7-teamproof-16 | fixed | `l:brackets` and `l:complete` read `PT` and the four tables through `tests.design.design_path`, or through `CK.design_path` while `release-tools` is not on the tree |
| WG7-teamproof-17 | fixed | The rewording of `PT` 15 and 16 is withdrawn: no scenario's words change. D5 now says how each time clause is held without a number of seconds asserted by the harness's clock: 15 measures and reports the sync's seconds and takes "inside the budget" from the product's own answer; 16 takes "at once" from the cause; 42 takes `busy` while the hold still waits. Nothing is left to list for the user |
| WG7-teamproof-18 | fixed | `runs_overlapped` replaces `sessions_overlapped`: on the remote's state branch, the commit that added each story's claim is an ancestor of the one that removed the other's. `integration_holds` runs the overlay's oracle, which covers both stories, in a checkout of the remote's integration head |
| WG7-teamproof-19 | needs-a-person | The plan states part 1's cut as subject to the close's ruling, with parts 1 and 2 cut as one on `T3` if it is refused, and asks the user, in its question 3, whether M5 passes on D7's two local runs or only after P10-11. Section 4, items 6 and 7 |
| WG7-teamproof-20 | fixed | 2.2 names the session environment key by key: the double's directory before the caller's `PATH`, `GH_DOUBLE_STATE`, `GH_DOUBLE_PYTHON`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, and nothing else of `Clone.env()`. `command.json` records no environment, so `n:paths` reads the keys from what the stand-in `--claude` records |
| WG7-teamproof-21 | fixed | (a) `pytest tests/team` is held inside 20 of the job's 30 minutes; over that, the remedy is the job's `timeout-minutes`, a hunk of `team-harness`' job that the orchestrating session makes, never a dropped scenario. (b) The builders are named: `U/wave_project.py::make` (s33), `U/release_project.py::make` and `REL`'s `U/release_cmd_project.py::make` (s34, s38, s39), `TC`'s `U/_team_claims.py`, each through an adapter that returns its root. (c) `W.at_once` runs one thread a clone behind one barrier; the in-process fixture writes of `W.to` keep the test's clock, and no clause rests on their times |

**Build order.** One unit, three parts, in order. Part 1 on `T0` (if the early cut is ruled; else
with part 2). Part 2 on `T3`, after the ruling on HC-1 and HC-4 and with 2.3's lines in
`paths.txt`. PT-3's round, then part 3, after M5 has passed (`TT/PASSED`). `docs-user` P3 with or
after part 3. Parts 1 and 2 share no file with `docs-user`, `proof-green` or `proof-brown` and can
be built beside them.

## 2. Readings the plan rests on

### 2.1 HC-1 and HC-4: what part 2 needs and no unit yet builds

`hand-commits` 1.3 leaves these out as findings for other packages, and `team-delivery` plans no
prompt of `wave.js`. The promises, in `hand-commits`' words:

- **HC-1** (W3, `WF/wave.js`): the script names each `hand:<12>` of `g.metrics.hand_commits` with
  its `patch` in the review's prompt, returns as `coverage_missing` those not `checked` in the
  pass, and ends `blocked`, `environment` on a gate `error` beginning `history_`.
- **HC-4** (G3, the green gate): its failed result names each hand commit of the story's
  `delivery.hand_commits` beside the failure.

HC-2 (W7, `verify.js`, the same hunk at the release perimeter) is asked for with them, because a
release with a hand commit otherwise ends at the cap with a person, which E3 can meet; no clause
of `PT` 34 or 39 reads `verify.js`: the packet's line is `HC.packet`'s and the release's records
are the tool's. HC-3 (W2) touches a run with flags on, which no scenario makes.

What the scenarios assert with them; none starts a model:

- **s34,** "the reviewer was given its patch": the file at each `metrics.hand_commits[i].patch` of
  the real `vsdd gate wave` answer holds that commit's patch; and `node WS dump <name> <file>` of
  the shipped `wave.js`, the file holding that real answer, shows a review prompt with
  `hand:<12>` and that path (HC-1). "The verdict stays open until `hand:<sha>` is checked": the
  tool's verdict over a stored pass without, then with, `checked` for the item; and the dumped
  script's `coverage_missing` (HC-1).
- **s35,** "green fails naming the test and the commit": the real `vsdd gate green` answer after
  the survey brought C's commit in has `passed` false, and its `failures` hold the frozen test's
  path and the commit's first 12 hex (HC-4).
- **s38** asserts both again with team use off.

If the dump form of `WS` differs when `wf-wave` is built, s34 takes the form `wf-wave`'s own cross
tests use; the scenario's clause does not change.

### 2.2 The run: directories, records, refusals, the session environment

**Directories,** all under `--dir`, which `RN` makes: `remote/` (the bare repository, its control
directory, the double's store `remote/gh`); `a/project` and `b/project`, the two clones' roots, so
that `a` and `b` are run directories of `PB` and no clone's `HOME` (`<dir>/<name>`) is its root;
`b-wave/`, the wave session's run directory, in which `project` is a symbolic link to
`../b/project`; `c/work`; `run.json` and `attempt-1/report.json`, `RN`'s own. `PB` reads a
session's platform folder by its session id (`_copy_platform`), not by the project's path, so no
check loses its evidence to the link; paths are compared resolved.

**Records.** Before a run directory's attempt, `RN` writes its `run.json` by a rename, as
`RU::_save_run_record` does for a fresh run: `{"probe": "team", "tier": <--tier, else "cheap">,
"budget_usd": <ST.BUDGET_USD for the tier>, "timeout_minutes": <--timeout, else
ST.TIMEOUT_MINUTES for the tier>, "claude_version": <RU.claude_version(binary)>, "workflow":
"story" (a, b) or "wave" (b-wave), "attempts": [], "cost_usd": 0.0, "warnings": []}`. `PB` reads
the tier, the budget and the workflow from that file (`evidence_tier_of`, `_budget`,
`_workflow_file`), so `--tier roster` reaches the sessions and each session is judged against its
own script. `RN`'s own `<dir>/run.json` carries `claude_version` beside 3.5's keys: `origin-proof`
3.4 `C tested --artifacts` reads every `run.json` under the uploaded `e2e-story-team`, and each of
the four holds a `d.d.d`.

**The attempt.** Each child is `python -B tests/e2e/team_run.py --child <run directory> ...` (the
driver's own form, no row of 1.4), in its main thread, since `run_attempt` sets a signal handler:
`PB.run_attempt(probe, run_dir, options)`,
`probe` a `PB.Probe` with the prompt, `workflow` `story` or `wave`, `ST.ALLOWED_TOOLS`,
`ST.BUDGET_USD`, `ST.TIMEOUT_MINUTES`, the story probe's agent budget, `env` the session
environment below and no checks; `options`: `claude_bin`, `claude_home`, `plugin_source =
RU.plugin_source()`, `timeout_seconds = 60 x timeout_minutes`, `budget_usd`.

**The session environment** (`probe.env`, which `PB._environment` lays over the caller's):
`PATH` = `DD`, then the caller's `PATH`, as `LG._double_env` builds it; `GH_DOUBLE_STATE` =
`<dir>/remote/gh`, absolute; `GH_DOUBLE_PYTHON` as `Clone.env()` gives it;
`GIT_CONFIG_GLOBAL=/dev/null`; `GIT_CONFIG_NOSYSTEM=1`. Nothing else of `Clone.env()`: no `HOME`
(the session signs in from the caller's), no `TT/bin`, no `PYTHONPATH`, no `TEAM_*`. Each clone's
identity and its `insteadOf` are in its local git configuration. `PB`'s `command.json` records no
environment: `n:paths` asserts these keys, and the absence of the others, from what the stand-in
`--claude` writes of its own environment. `RN`'s own `status --json` on a clone after the
sessions runs through that run directory's plugin copy, `sh <run directory>/plugin/bin/vsdd -C
<root> status --json`, in that same environment, so not under B's shifted clock. The oracle runs
as `python -B <overlay>/oracle.py` in a new `git clone` of `remote/bare.git` at its integration
head.

**Refusals,** exit 2, one line each on standard error, in this order. Before anything is made:
an unknown `--only`; a `--dir` that holds anything or lies in a work tree (unless
`--assert-only`); `RU.claude_version(binary)` is `None` ("`<binary> --version` printed no
version"); that version below `RU.MIN_CLAUDE_CODE` by `RU.version_tuple` ("claude <v> is below
the roster's min_claude_code <floor>"); `RU.build_drift()` not empty ("tools/build.py --check
reports drift: <text>"); no `workflows/story.js` or `workflows/wave.js` under
`RU.plugin_source()`. Once the team is made, for `a` and for `b`: `RU.process_sandboxed(<run
directory>)` gives a line (item 41; R1 of 2.3); `sh <plugin source>/bin/vsdd -C <root> validate
--json` does not exit 0 ("the plugin refuses the loaded project: <its error, 400 characters>").
Not carried, each for a reason `n:refusals` or `k:overlay` holds: the settings-file row (the
project is the overlay's, which holds no `.claude/settings*.json`); the resume rows (`RN` never
resumes); the total (`RN` starts three sessions and retries none, so it books at most three
times `budget_usd`: 18 dollars cheap, 90 roster).

### 2.3 The leg: its hunks by file and statement, and its time

The fence (`ORDER.md` 1) names L1, "the line of `test_tier_refusals`" and Y1. No line of
`test_tier_refusals` changes; the others are asked of the close, which writes them in
`paths.txt`. Statements are quoted as the base holds them.

| # | File (owner) | Statement | Becomes, or is added |
|---|---|---|---|
| L1 | `E/legs.py` (`e2e-story`) | `LEGS = (...)` | Gains `"team"`, last, after `flags-duties`' leg |
| L2 | | `FLAGS` | Added: the row `"team": ()` |
| L3 | | After `REMOTELY_RUN` | Added: `RUNNERS: dict[str, str] = {"team": "tests.e2e.team_run:main"}`; `MINUTES: dict[str, int] = {"team": 20}`; `runner(leg, default)`: the function `RUNNERS[leg]` names, imported at the call, else `default` |
| L4 | | In `refusals`: `for leg in LEGS` of the "built legs" message | `for leg in LEGS if leg not in RUNNERS` |
| T1 | `E/tier.py` (`e2e-story`) | `_legs_requested`: `return list(legs.LEGS)` | `return [leg for leg in legs.LEGS if leg not in legs.RUNNERS]` |
| T2 | | `_run_leg`: `attempt_minutes = GATE_ATTEMPT_MINUTES if leg == "gate11" else ATTEMPT_MINUTES` | `attempt_minutes = legs.MINUTES.get(leg, GATE_ATTEMPT_MINUTES if leg == "gate11" else ATTEMPT_MINUTES)` |
| T3 | | `_run_leg`: `code = run_main(argv)` | `code = legs.runner(leg, run_main)(argv)` |
| R1 | `E/run.py` (`e2e-story`) | After `load_problem_line = _load_problem_line` | Added: `process_sandboxed = _process_sandboxed` |
| U1 | `U/test_e2e_story_tier.py` | `test_flags_and_leg_of_round_trip`: the loop `for leg in legs_module.LEGS:` | Its body begins `if leg in legs_module.RUNNERS: continue` |
| Y1 | `e2e.yml` | The matrix of `story` | `team`, last |
| Y2 | | The header's "one job a leg, six legs over the one driver" | "one job a leg: the legs of the one driver, and `team`, whose driver is `tests/e2e/team_run.py`" |
| H1 | `TT/harness.py` (this unit's, after `team-harness`) | `make_team`, `Team.clone`; `marker` | Section 2 of the plan |
| S1 | `SU` (`skills-control`, `hub-run`) | Step 5; after it | 3.6 of the plan |
| S2 | `T/lint/test_skills_control_files.py` | The team clause of the pin; `PINNED["setup"]` | Section 2 of the plan; the two pinned sentences of 3.6 |
| S3 | `U/test_skills_control_commands.py` | `VALUE_WORDS` | Gains `"off", "on", "unmeasured", "pr", "required"`, under the comment "the values of `team.use` and of the delivery keys, named in step 5" |

R1 and H1 are part 1's hunks (`RN` calls `RU.process_sandboxed`, and builds its team with
`root_name`); L1 to L4, T1 to T3, U1, Y1 and Y2 are part 2's; S1 to S3 are part 3's. Each part is
cut only with its lines in `paths.txt`. **At the wave's close** every line of this table was
sanctioned and written there, a key a part (`RESOLUTIONS.md`, WC7-11). No part edits an earlier
part's test file, and each has a table of breaks of its own, `U/proof_team_{1,2,3}_breaks.json`
(`ORDER.md` 10.4): part 1's eight scenarios are in `TT/test_proof_team_base.py` and the six files by
`PT`'s groups are part 2's; part 2's other tests are in `TT/test_proof_team_leg.py` (`g:walk_to`,
`g:checks`, `g:codes`, `g:origin`, `g:tier`, which this file calls `n:checks` to `n:tier`), and
`n:not_a_leg` is dropped; part 3's are `lp:passage` (`T/lint/test_proof_team_passage.py`, here
`l:passage`) and `p:notice` (`TT/test_proof_team_passage.py`, here `k:notice`). Which checks of `RN`
part 1 builds and which part 2 adds is `proof-team-1.md` 3.5. S3 is quoted again from the tree
that holds `co-skills-control-tests` (WC7-17). `RN` imports no name of `E/legs.py` for its
environment and R1 stays the one writer of `process_sandboxed` (WC7-16).

Held by these, unedited and passing at the base: `test_list_legs_matches_the_built_legs`
(`--list-legs` still prints `LEGS`), `T/lint/test_e2e_story_workflow.py` (the matrix is that
listing), the stand-in of the tier's tests (`tier.run_main` is still read at the call). No test at
the base calls the tier without `--legs`.

**The default set (D9).** `tier.py` with no `--legs` runs the legs that have no runner: the
story run of `../ORDER.md` 7 and its booking (about 22 dollars cheap, 98 roster) are unchanged.
`team` runs when named: `--legs team`, and the matrix row, so weekly and before a release, as
`PT` says ("on demand and before a release").

**Time.** `--timeout M` limits each session. A call of `RN` has two stages, the two story
sessions at once and then the wave session, so it ends inside `2 x M` minutes and its fixed
steps (the refusals, the team, the checks), which start no session. With `--within 50` the tier
passes `--timeout 20`: a call ends inside 40 minutes and those steps, under the window's 50 and
the job's 60. A second try starts only with 40 minutes left, that is when the first ended in its
first 10. Without `--within` no `--timeout` is passed and each session has the story probe's
limit, 45 minutes cheap and 120 roster: R3 and M5-b. A cheap story run measured 113 to 310
seconds (`../wave-4/RESOLUTIONS-e2e.md` 3.4); a wave session is not measured. **Corrected at the
wave's close** (WC7-2): the wave session is measured before the proofs' commit, by rehearsal T-R4
of `ORDER.md`, the whole run at the cheap tier on part 2's built tree; a session over 14 minutes
there changes `MINUTES["team"]` and the window in part 2, before it lands. After the proofs'
commit the value changes only with part 3, under the exemption `ORDER.md` writes: `E/legs.py` is
executed by the drivers of E3 and E4 and cannot go on a closed list.

### 2.4 The notice, the passage and the line

- **PT-3** (M6; major; `S/cmd_init.py`, which is `team-core`'s and `team-sync`'s). At the base
  `_NOTICE_OFF` ends "first turn team use on there: set enabled = true under [team] in its
  .factory/factory.toml (vsdd config set team.enabled true, in your own terminal there)." Step 5
  of `SU` shows the notice word for word, so a person already reads `[team]` and the line, which
  D33 forbids before M5 has passed and T-JOIN does not word. Replacement: "This state was written
  on another clone. If both will run the factory, first turn team use on, on the clone that has
  the project." A test of M6 holds the notice to hold none of `[team]`, `enabled` and `config
  set`. The line's one home is the passage of `SU`.
- **`k:notice`** (part 3): a third clone of a `make_team` team, team use off, made with
  `init=False`; its real `vsdd init` as a person answers a `notice` with "another clone" and
  none of the three tokens.
- **The line** has one form, which `docs-user` P3 copies: after step 5 of `SU`, a `text` fence
  holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`.
- **E3 and E4.** `setup` is typed in E3 (script `green`, on the recipe `empty`, which has no remote
  and is never `unmounted`) and in E4's runs 1, 2 and 4 (`proof-brown` 8: `setup`, then `ingest`;
  run 3 is the person's `vsdd import`). None of them is typed on a clone whose condition is
  `unmounted`, and step 2 of `SU` runs step 5 on `unmounted` alone. Part 3 changes step 5's last
  line and adds a fence after it: no run of E3 or E4 executes either (WC7-8).
- **PT-3 lands before the proofs' commit** (WC7-3): landed after it, a change of `S/cmd_init.py`
  would make all three proofs run again. Part 3 waits for `TT/PASSED` alone and keeps the test of
  the notice, in its own file (`proof-team-3.md`: `p:notice`, which this file calls `k:notice`).

## 3. Passages moved out of the plan

### 3.1 AS READ (its section 4)

Read on 2026-12-02 at 01:20; none of these plans had its group's resolutions integrated but
`team-records` (`../wave-5/RESOLUTIONS-records.md`) and `hub-run`.

| Place in the plan | Plan, section (time) | Name taken | Changes with the name |
|---|---|---|---|
| s14, s21, s24 to s30, s43 | `TR` 3.1 to 3.6 (01:14) | `vsdd claim release <scope> [--cycle <id>]`; `decide`'s `published` and `sync`; `sync.unpublished`, M-UNPUB; `cycles/<cycle>/red/<story>.json`; the checkpoint's `sync`, `not_pushed`, `uncommitted`; the mint's states | Those assertions |
| 3.5 `origin_driver` | `OP` 3.1 (01:17) | `check_origin_driver(evidence) -> Result`; `run_attempt` stores each attempt's `origin` | One import; `n:origin` |
| 3.6 | `../wave-5/hub-run.md` 2 (01:10) | Steps 4 and 7 and the `sh` block of `SU` change, step 5 does not | The anchor's number |
| s6, s23, s32, s33, s36, s37, s40, s44; 3.5 | `TD` 3.1 to 3.6, 6 (00:58) | `delivery.merged_by` `{person, clone, how}`, `clone` the clone record's `id`; `delivery.{pushed, landed}`; `queued`; `gate wave`'s `pending` and `metrics.elsewhere` `[{story, holder, at}]`; a wave run's `next` `{kind: "human", command: "", args: {reason, stories}}`; `PT` 23 with a local delivery that rebases; `PT` 44 with a first push whose answer and fetch were both lost | Those assertions; `merged_by`, `wave_gate` |
| s28, s29, s34, s35, s37 to s39 | `HC` 1.3, 3.1 to 3.5 (00:57) | `metrics.{hand_commits, hand_start, hand_more}`; `hand.<12>.patch`; `hand:<12 hex>`; `delivery.hand_commits` `[{commit, author}]`; the packet's line; HC-1, HC-4 left out | Those assertions; 2.1 |
| Section 2, `LG` | `../wave-6/flags-duties.md` 2 (01:17, being corrected) | The leg `behind-flag`: one entry of `LEGS` and `FLAGS`, one of the matrix | The place of `team` in two lists |
| `l` | `../wave-5/release-tools.md` 3.5 (00:44) | `tests.design.design_path(rel) -> Path` | One import |
| 3.6; `TT/PASSED` | `docs-user.md` 4, D4 (01:15, being corrected) | The fence's line; `TP`, one line, the commit M5 passed on | The cross test |

### 3.2 The runs (its section 8)

**Taken into `ORDER.md`, THE ORDER OF THE RUNS, at the wave's close,** which holds where the two
differ: R1 is run once, as leg G-R1 (`--legs plain,pr`); R2 and R3 are T-R2 and T-R3; T-R4 is new
(the whole run on part 2's tree: WC7-2); leg S signs in from the caller's home, under the home
rule there, and no longer names PT-3 as its condition: that round lands before the proofs' commit.

The runs are the orchestrating session's, each in a new `D` under `~/.cache/vsdd-factory/e2e/`,
from `next/` of the commit, from a shell outside the Bash sandbox; `C` = `uv run --no-sync python
-B tests/e2e`.

| Leg | When | Command | Cap, cheap / roster ($) | A yes; a no |
|---|---|---|---|---|
| R1 | Now | `C/tier.py --legs pr --out D` | 6 / 30 | A pull request merged on the double; G4's |
| R2 | `e2e-smoke` built | `C/smoke/run.py p10_identity --dir D` | Its own | Two sessions, one lock; E1's |
| R3 | Part 1, `team-claims` built | `C/team_run.py --dir D --only stories` | 12 / 60 | Two claims, `runs_overlapped`, `no_refused_write`, each session's seconds; M2's, or question 4 |
| M5-a | The one commit | `pytest tests/team`; D7's job | None | 44 pass; D6 |
| M5-b | After M5-a | `C/tier.py --legs team --out D`, then `--tier roster` | 18 / 90 booked; about 2 / 4 spent | 3.5's checks and each session's seconds (2.3); the first failed check's package |
| S | Part 3's worktree, PT-3 landed | `/vsdd-factory:setup` typed in a `git clone` of a `make_team` remote, `HOME` and `CLAUDE_CONFIG_DIR` in a scratch directory | 2 | The notice without the line, 3.6's offer and its one line, no `config set` call, nothing newer than a stamp file outside the scratch directory; K1's |

### 3.3 The order of the three proofs (its section 8)

**Replaced at the wave's close** (WC7-1, WC7-7) by `ORDER.md`, THE ORDER OF THE RUNS: the order is
the one of the three proofs (M5-a; then M5-b, E3 and E4's runs 3 and 2 together; E4's runs 1 and 4
when M5-b has ended; six sessions at most). After a fix: M5-a again, whole; M5-b by the one rerun
rule, against M5's closed list of paths, which is written there; a fix of a check of `RN` alone is
judged again with `RN --assert-only` on the kept directory. Part 3's commit reruns none of the
three (2.4); leg S is run on it.

### 3.4 The 44 scenarios: the tree of each and what forces its case (its section 7)

`scenarios.TREE` is the second column. The rows are the plan's as first written, but 15, 16, 23,
32 to 35, 39 and 44, corrected for section 1.

| n | Tree | Forced by |
|---|---|---|
| 1 | T1 | 20 rounds: `hold(F, barrier=2)`, two surveys of one story at once |
| 2 | T1 | The barrier; `c.push` before B's push; `outlast`, then `c.push` |
| 3 | T1 | `decline(F)` |
| 4 | T1 | `outlast`, a `timeout`, `offline()`, `online()`; again for `open` |
| 5 | T1 | `b.offline()`, `online()` |
| 6 | T3 | A delivers, checkpoints; B surveys unsynced |
| 7 | T1 | `c.push(F, old, force=True)`, also between A's sync and claim push |
| 8 | T0 | `c.push(F, delete=True)`; the remedy as a person |
| 9 | T1 | C removes A's claim file |
| 10 | T0 | C commits a closure failing its schema, a valid one, a repair |
| 11 | T0 | A and B change one `code` record no scope covers |
| 12 | T0 | Both edit `conventions.md`: apart; one line; a person's merge |
| 13 | T0 | `vsdd note` on each |
| 14 | T2 | `hold_fetches()`; a typed `decide` through the hook; a live run's step record |
| 15 | T1 | `long_history(bare, F, 50000)`; B's sync, its seconds measured and reported; B's survey starts the run (D5) |
| 16 | T0 | `t.sshd()`; `vsdd sync` as `person` at its address; ssh's own line, `Sshd.clients()` empty (D5); a failed bind skips where `CI` is unset and fails where it is set |
| 17 | T1 | Off: A pushes, B's push; A switches; stories begun on each, on both; `TH`'s sentence |
| 18 | T0 | A clone with two remotes: `init`, `init --remote`; `mirror(t).serve(t.b)`; `doctor` |
| 19 | T1 | `local`; `ci` none; `[[repo]]`; `depth=1`; an unserved `address`; each `status --fix` |
| 20 | T1 | `min_plugin` 99; a stand-in git 2.33; a `Plugin: 99` commit; `schema` 99 |
| 21 | T2 | No identity; one in the environment only |
| 22 | T0 | `paths.tests` absolute; C pushes `local/x` |
| 23 | T3 | Team use off with a remote: a `make_team` team, A set to `local` mode (and `delivery.ci` to `none`, which `local` mode asks) by a person's `vsdd config set`, `W.to(delivered)` with its rebase (`TD` 6); `GR.network(t.a.git_calls())` holds no `fetch` and no `ls-remote`, the remote's `F` holds no claim file, `t.a.record()` is `None`. No remote: `U/test_story_ready.py` in a child pytest (`-B`) under `TT/bin/git` with `TEAM_GIT_LOG`; `GR.network` of its calls is empty |
| 24 | T2 | A's checkpoint opens `finding.S`; B's briefing; B decides; A surveys |
| 25 | T2 | `a.offline()`, A settles; B settles, pushes; `online()` |
| 26 | T2 | The settle job's push held; the run reads; release |
| 27 | T2 | Two `merge` openings at the barrier |
| 28 | T3 | A to `green`; B surveys; `claim take` as agent, as person; B to `green`; A returns |
| 29 | T3 | A dirty file; a commit; `claim release`; B surveys |
| 30 | T2 | `story new-fix` on both; a lost answer; again; another request |
| 31 | T1 | Two cycle openings at the barrier |
| 32 | T3 | `W.at_once`: `W.to(delivered)` on A and on B, one thread a clone |
| 33 | T3 | Four stories (`U/wave_project.py::make`), limit 2; agents for one; only held stories; the gate |
| 34 | T3 | C pushes a failing commit, an uncovered one, on the target; `gate wave`; `wave.js` dumped on its real answer (HC-1; 2.1); a stored pass without and with `checked`; the packet |
| 35 | T3 | C changes a frozen test on A's branch; survey, green naming the test and the commit (HC-4; 2.1), re-freeze, deliver |
| 36 | T3 | A's rebase unpushed; C pushes between A's fetch and push |
| 37 | T3 | A merge outside the tool, same patch, other patch; `control.force` to queued |
| 38 | T3 | Off, `pr` mode: 34, 35 again; a first push |
| 39 | T3 | `decline(<integration>)`; a release with a hotfix (`U/release_project.py::make`; `REL`'s `U/release_cmd_project.py::make` for the real `vsdd release`) |
| 40 | T3 | The integration branch checked out in A only; five commands on both; `GR` |
| 41 | T1 | A releases one claim, takes one like it |
| 42 | T1 | `hold_fetches()` under a `vsdd sync` job; a survey, which answers `busy` while the hold still waits (D5); release |
| 43 | T2 | The rule's job ends uncollected; `c.push`; `vsdd sync`; a settlement during a job |
| 44 | T3 | `outlast(story/S)` on A's leased push; with `offline()`; the same at a first push, measured at the branch's next push (`TD` 6); a rebase never taken |

### 3.5 EARLY CUT (its section 4)

None of these stands at the base.

| Unit (state; fixed in) | Needed, by name | Code or name | Redo if changed |
|---|---|---|---|
| `team-harness` (fix pass; `TH` 3.1 to 3.6) | `make_team(directory, *, project, team, address, path) -> Team`; `marker`; `HarnessError.code`; `Team`, `Clone`, `Outsider`, `Remote`, `Hold`, `Sshd`, `Call` and `long_history`, each as `TH` signs it; the job `team` | Code | The calls of `W` and the scenarios |
| `origin-refusals` (built; `OR` 3.5) | `U/caller_markers.py::write(root, *, session_id, agent_id, agent_type, cwd, origin) -> key` | Code | `marker`'s call |
| `team-claims` (built; `TC` 3) | `take`'s states; `elsewhere`; M-HELD, M-SWITCH; the four codes of D8; `vsdd claim take <scope> [--cycle <id>] [-- note]`; `cycles/<cycle>/claims/<scope>.json`, a story's claim being `story.<id>.json`, removed when its run ends | Code (`T1`) | Those rows; `runs_overlapped` |
| `team-records` (planned; `TR` 3) | `vsdd claim release <scope> [--cycle <id>]`; `decide`'s `published`; `sync.unpublished`; `cycles/<cycle>/red/<story>.json`; the mint's states | Code (`T2`) | Those rows |
| `team-delivery`, `hand-commits` (planned; `TD` 3.1 to 3.6, `HC` 3.1 to 3.5) | `delivery.merged_by` (`{person, clone, how}`), `delivery.{pushed, landed, hand_commits}`; `queued`; `gate wave`'s `pending` and `metrics.elsewhere`; `partial` with `next.kind` `human`; `metrics.hand_commits`, `hand.<12>.patch`, `hand:<12 hex>`; PT 23 and 44 as `TD` 6 words them; `WF/{story,wave}.js` | Code (`T3`) | Those rows; `W.to`'s last step; two checks of `RN` |
| HC-1, HC-4 (findings of `HC` 1.3 with no builder: the plan's question 1) | 2.1's two promises | Code (`T3`) | s34, s35, s38 |
| `origin-proof` (planned; `OP` 3.1) | `E/origin_driver.py::check_origin_driver(evidence) -> Result` | Name: imported inside `RN._checks`; `n:origin` skips, naming the unit and `OP` 3.1, until both stand | The import |
| `co-e2e`, `flags-duties`, `hub-run`; `release-tools` | `LG` as they leave it; steps 4 and 7 of `SU`; `tests.design.design_path` | Name | The place of one entry; one import |

## 4. For the close, the orchestrating session and the user

**What became of each item at the wave's close** (`RESOLUTIONS.md`): 1 is ruled (HC-1 to HC-4 are
built in 1.0; part 2's tree holds all four; nothing of `PT` is reworded); 2 is `paths.txt`, a key a
part, every line of 2.3; 3: PT-3 before the proofs' commit, PT-1 written by part 2, PT-2 by part 1;
4 is `ORDER.md` 6, row 1; 5 is written there and in `proof-brown.md`; 6 is ruled yes; 7 is the
user's, built at the default `ORDER.md` gives; 8: T-R4 for `MINUTES`, the job's minutes as written.
Where this file says "the plan", it means `proof-team-{1,2,3}.md` (`proof-team.md` has the map);
`team-records` is three units since wave 5's close (`team-records`, `team-handoff`, `team-mint`).

1. **The orchestrating session, before part 2 is cut (WG7-teamproof-1):** which rounds build HC-1
   and HC-4, and HC-2 with them, on which packages (W3, G3, W7), and their place before
   `proof-team` in `../ORDER.md` 4 and in this wave's After cell. The other answer is the user's:
   `PT` 34 and 35 reworded to what the tool alone shows.
2. **The close, `paths.txt` and `ORDER.md` 1 (WG7-teamproof-4, -5, -6, -13, -14):** the lines of
   2.3 by file and statement: L1 to L4, T1 to T3, R1, U1, Y1, Y2, H1, S1 to S3; and
   `X/test_proof_team__docs_user.py` as `docs-user`'s. The fence's "line of `test_tier_refusals`"
   is not used. The new paths: `E/team_run.py`; under `TT`, `gitread.py`, `mirror.py`, `walk.py`,
   `scenarios.py`, `fixtures/two-stories/**`, `test_proof_team_*.py`, `proof_team_breaks.json`,
   `PASSED` (the orchestrating session's); `T/lint/test_proof_team_page.py`.
3. **The ledger and a round (WG7-teamproof-9):** PT-3 as 2.4 words it, on M6, built by a light
   round before part 3 is cut. With it, the plan's other findings: PT-1 (E2,
   `packaging/e2e-story-tier.md`) and PT-2 (B5, `packaging/sample-project.md`).
4. **The close, `ORDER.md` 6 (WG7-teamproof-10):** "`proof-team` 3.6: after step 5 of `SU`, a
   `text` fence holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`;
   consumer `docs-user` P3; cross test `X/test_proof_team__docs_user.py`. Both turn on
   `tests/team/PASSED`, one line, the commit M5 passed on, written by the orchestrating session."
5. **The close, once, and `proof-brown.md` (WG7-teamproof-11, WG7-proofs-7):** "The passage of
   `proof-team`'s part 3, a change of step 5's last line of `skills/setup/SKILL.md` and one fence
   after it, reruns no run of E4"; `proof-brown`'s rerun map gains that exception by name, and
   `ORDER.md` 2 and 3 read "runs 1, 2 and 4".
6. **The close (WG7-teamproof-19):** whether part 1 may be cut from `team-harness`' tree before
   the After point of `ORDER.md` 1 (a change of an After cell of `../ORDER.md` 4). Refused: parts
   1 and 2 are cut as one on `T3`, and R3 is run on that tree.
7. **The user (WG7-teamproof-19, and the plan's question 3):** is a pass of M5-b at the cheap
   tier the proof, or must the roster tier pass too; and does M5 pass, so that `TT/PASSED` is
   written and part 3, `docs-user` P3 and the cutover may go on, on D7's two local runs with
   P10-11 confirming, or only after P10-11, the first push, which waits for the user's word.
8. **The orchestrating session:** the job `team`'s `timeout-minutes` if `pytest tests/team`
   passes 20 minutes on a leg of M5-a (WG7-teamproof-21); `MINUTES["team"]` and the window after
   M5-b's cheap run (2.3).
