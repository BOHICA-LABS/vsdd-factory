# Wave 4, group End to end: what was done with each finding of `REVIEW-e2e.md`

Written by the group's integrator on 2026-11-29. Only the two plans (`e2e-story`, `e2e-smoke`) and
this file were changed. Each plan is under 28,000 bytes (27,788 and 27,766) and keeps its eight
sections. Code read: trunk `5f43473b`, and the stack's top at `plan-base` for the plugin.

The plans cite this file as `RE`. Section 3 holds the texts both plans rest on, stated once so that
the two cannot differ. Sections 4 and 5 hold passages that were moved out of a plan, unchanged, to
keep it under the cap: a builder reads the section of its unit with its plan, and where a plan says
`RE` 3.x, 4.x or 5.x the text here is part of that plan. "The close" names what `ORDER.md`,
`paths.txt`, `../ORDER.md`, the ledger or another group's plan must still receive: the integrator
may not write those. Paths are abbreviated as in `../ORDER.md`; `PB`, `RN`, `LD`, `ST` =
`E/{probe,run,fixtures/load,probes/story}.py`; `TS` = `SP/packaging/e2e-story-tier.md`.

**Decided at the planning close** (`RESOLUTIONS.md`): section 2's items are written into
`../ORDER.md` (4, 6, 8), `ORDER.md` and `paths.txt`; the conformance job of `e2e.yml` is
`origin-proof`'s (wave 5); WG4-e2e-2 and WG4-e2e-11 are questions 6 and 7 for the user. The
value of the secret `ANTHROPIC_API_KEY` is never held by a plan, a builder, a test or a
session, and no step prints it: the owner sets it in their own terminal.

## 1. One line per finding

- **WG4-e2e-1: fixed,** form (b). `e2e-story` owns `PB` and `RN` and builds what `e2e-smoke` called h1 to h4, worded as that plan worded them: its statements C1 (`--allowedTools` left out when empty) and C4 (`_workflow_file` reads `run.json`), and seven public names, held by `sd::smoke_needs`. `e2e-smoke` edits no file of `e2e-story`, changes no story-path statement, needs no story run of its own, and is cut After `e2e-story` (3.1). Its `rn::paths` asserts only what the smoke tier owns. For the close: section 2, items 1 and 2.
- **WG4-e2e-2: needs-a-person,** form (ii). The flag `--strict-mcp-config` stays, as `tests-e2e.md` gives the command line; `e2e-story`'s hunk that dropped it is withdrawn, `PR9-agents-2` is `left-for-builder` there, and the user decides it (3.3, which also words the fix round a yes builds). Until then no session of a tier starts a server or downloads. Both plans name the one command line; the spike runner's list has one home, `ST.SPIKE_TOOLS`.
- **WG4-e2e-3: fixed,** form (a). One record of a session the driver ended (3.2). `e2e-smoke`'s leg child passes `watch`, which answers `"kill"` once the runner's stop file exists, with `kill_name` `"stopped"`; no test pins an exit code.
- **WG4-e2e-4: fixed.** The taker is `e2e-story`. `load` gains `extra`, the one home of the layering; the hidden scenario is `e2e-story`'s file `E/fixtures/holdout/factory/holdout/HS-001.md` (it was `e2e-smoke`'s `smoke-holdout`); the leg `plain` loads with it (`--holdout`), and `holdout_wall` is counted wherever the project holds a holdout (statement C5, with the stale text corrected). `e2e-smoke`'s `holdout` recipe calls `extra` and reads its token from the file.
- **WG4-e2e-5: fixed.** The weekly macOS run is `e2e-smoke`'s: the job `smoke-macos`, a named hunk of `e2e.yml` below its marker, held by `ci::weekly`. `e2e-story`'s `sw` holds the job `story` and not the set of jobs. The sentence for `ci.md` is `e2e-smoke`'s finding ES-5, for B7. The job needs the secret of WG4-e2e-11.
- **WG4-e2e-6: fixed.** E2S-1 is handed to `e2e-smoke`, which edits `sample-project.md`; E2S-2 is withdrawn with the hunk it described. The story tier's cost has one home, `TS` (3.4, booked and spent, a leg and a tier); `tests-e2e.md`'s table links to it.
- **WG4-e2e-7: fixed.** `E/sample-project/**` and `E/make_sample_repo.sh` are `e2e-story`'s, by the fence; both plans say so and neither edits them. For the close: `paths.txt` (section 2, item 2).
- **WG4-e2e-8: fixed.** `e2e-smoke` calls `deliver_scripted(tmp_path)` and only reads the shared project.
- **WG4-e2e-9: fixed.** `e2e-smoke`'s promise names the variable `CLAUDE_CODE_SKIP_PROMPT_HISTORY`: `rn::paths` holds it out of every session's environment and `discover` refuses a leg that sets it. `e2e-story` guards the flag in `sd::plain`, under `U/`; neither plan lets a file under `E/` spell the flag as a string constant.
- **WG4-e2e-10: fixed.** `tier.py --within` sizes the attempts and the retry from the job's time (3.4); the artifact is named `e2e-story-<leg>`; `--out` defaults under `~/.cache/vsdd-factory/e2e/`, held by `tt::limits`.
- **WG4-e2e-11: needs-a-person.** One question, stated in both plans: the repository has no `ANTHROPIC_API_KEY` secret (section 2, item 3). The name's one home is `ci.md`.
- **WG4-e2e-12: needs-a-person** (the close). Both plans now say the same: neither builds the conformance job; `origin-proof` is proposed (section 2, item 4).
- **WG4-e2e-13: fixed.** Before a leg that shares a run directory starts, the runner writes that leg's `budget_usd` into `run.json`, atomically; `rn::shared_dir` asserts each leg's `--max-budget-usd`.

**Build order.** `e2e-story`, then `e2e-smoke`. Nothing in the group can be built at the same time.

## 2. For the close and for the user

1. **`../ORDER.md` 6,** the row "`e2e-story`, `e2e-smoke`: both write under `E/`: disjoint paths": the paths are disjoint, and `e2e-smoke` is also **After** `e2e-story`, because it calls code that unit must first write (3.1). `e2e-smoke` is on chain 5 of section 8, which the After rule excludes: the exception is to be recorded there. In section 4 its After list gains `e2e-story`, and with it `story-rest` and `delivery-pr`.
2. **`paths.txt`.** `e2e-story`: every path under `next/tests/e2e/` but `next/tests/e2e/smoke/**` (the sample and `make_sample_repo.sh` included, not edited; `fixtures/holdout/**` new); `U/test_e2e_probe.py`, `U/e2e_scripted.py`, `U/fixtures/e2e/**`, `U/test_e2e_story_{driver,legs,loader,tier}.py`, `T/lint/test_e2e_story_workflow.py`; `next/.github/workflows/e2e.yml`; `TS`. `U/test_e2e_fixture.py` is its file and is edited by nobody. `e2e-smoke`: `next/tests/e2e/smoke/**`, `U/e2e_smoke_world.py`, `U/test_e2e_smoke_{runner,probes,scripted,projects}.py`, `T/lint/test_e2e_smoke_ci.py`; `SP/packaging/{tests-e2e,sample-project}.md`; two sanctioned hunks, each one job below its file's marker line: `e2e-smoke` in `next/.github/workflows/ci.yml`, `smoke-macos` in `next/.github/workflows/e2e.yml`.
3. **Questions for the user.** (a) `PR9-agents-2`: should the headless tiers run with the plugin's MCP servers live (3.3)? The flag stays until the answer. (b) The secret `ANTHROPIC_API_KEY`: the job `e2e-smoke` of `ci.yml` (pull requests), and the jobs `story` and `smoke-macos` of `e2e.yml` (weekly, on dispatch, and called by the release) need it; the repository's `CLAUDE.md` records `CLAUDE_MP_PAT` as the only secret. By `ci.md` a missing secret fails the job in this repository, so after cutover every pull request that touches `plugins/`, `workflow-lib/` or `tests/e2e/` fails `e2e-smoke` until the owner sets it. The orchestrating session corrects the note in `CLAUDE.md` once the user has answered. (c) From `e2e-story`'s plan, unchanged: should the tier carry a story that must ask for a spike?
4. **The conformance job of `e2e.yml`** has no unit. `ci.md` puts the tier there and brief P3 adds its O-FACTS probes. Proposed: `origin-proof` (5), as a job below the marker line; to be recorded in `../ORDER.md`.
5. **Other groups.** `origin-refusals` (State): the promise it codes against is section 3.3 of `e2e-smoke`'s plan, which now names the flag and the variable; its cross test `X/test_e2e_smoke__origin_refusals.py` reads every `*.py` under `E/`, and neither unit of this group spells the flag as a string constant there. `origin-proof` (5): the record of 3.2, `SM.runner.EVERY_SESSION`, `kill.json`. `release-tools` (5): `e2e.yml`'s `workflow_call`; the job `smoke-macos` runs when the event is `schedule` or `workflow_dispatch`, so a release started by dispatch runs it too. `proof-drivers` (6): `load`'s `extra` for its fixtures.
6. **The real story run.** `e2e-story` changes eleven story-path statements (C1 to C5, R1, R2, L1, L2, S1, S2): the story run from its worktree, then each leg, before it lands. `e2e-smoke` changes none: the tier is run once from its worktree.
7. **Probes owed,** unchanged from the plans: `e2e-story` question 1 (does the plugin's `SessionEnd` rule release the lock when SIGTERM ends a headless session); `e2e-smoke` questions 1 to 3. If the user answers yes to 3 (a): the two probes of 3.3.
8. **Findings the builders write.** `e2e-story`: E2S-1 (E1; claimed and fixed by `e2e-smoke`), E2S-3 (B7), E2S-4 (B8): 4.6. `e2e-smoke`: ES-1 (B0, B6; `lint-close`), ES-2 (B0), ES-3, ES-4 (H6, W1), ES-5 (B7).

## 3. Texts both plans rest on

### 3.1 What `e2e-smoke` takes of `e2e-story`

`e2e-smoke` is cut After `e2e-story`, from a base that holds it, and edits no file of it. `e2e-story`
calls no code of `e2e-smoke`. So the pair has no cross test: `e2e-smoke`'s `sc`, `pj` and
`pr::named_spike` go through `e2e-story`'s real code. This is the whole of what crosses:

1. **Paths.** `e2e-story` owns every path under `E/` but `E/smoke/**`: `probe.py`, `run.py`,
   `probes/`, `fixtures/` (the loader, `story-ready/`, `holdout/`), `sample-project/**`,
   `make_sample_repo.sh`, and the new `kills.py`, `legs.py`, `tier.py`; in `U/`, the driver's
   `test_e2e_probe.py`, `test_e2e_fixture.py`, `e2e_scripted.py`, `fixtures/e2e/**` and its new
   `test_e2e_story_*.py`; `e2e.yml` but the job `smoke-macos`. `e2e-smoke` owns `E/smoke/**`,
   `U/e2e_smoke_world.py`, `U/test_e2e_smoke_*.py`, `T/lint/test_e2e_smoke_ci.py`, and one job in each
   of `ci.yml` and `e2e.yml`, below the file's marker line.
2. **The command line** (`e2e-story`'s statement C1). `PB::_command` is the one function that builds a
   session's command line: the base's words in the base's order, the pair `--allowedTools <list>`
   left out when `probe.allowed_tools` is empty. `--strict-mcp-config` stays (3.3).
   `--no-session-persistence` is not passed, and no file under `E/` spells that flag as a string
   constant.
3. **The workflow's file** (C4). `PB::_workflow_file(evidence)` returns the `workflow` of the run
   directory's `run.json`, and `story` when the key is absent or empty. `check_named_workflow_ran`
   and the two diagnoses read the plugin's file of that name.
4. **Public names,** each bound at the end of its file to the underscore function of the same name,
   signatures as at the base: `PB.refused_step_calls(attempt) -> list[tuple[str, str, str]]` (agent,
   tool, input); `PB.is_survey_payload(payload) -> bool`; `RN.claude_version(binary) -> str | None`;
   `RN.version_tuple(version) -> tuple`; `RN.build_drift() -> str`; `RN.plugin_source(_args=None) ->
   Path`; `RN.load_problem_line(reason) -> str`.
5. **The stop.** `PB.run_attempt(probe, run_dir, options)`: `options["watch"]` is a callable
   `(run_dir, attempt_dir)`, called every `options["watch_every"]` seconds (1.0 by default) while the
   session runs; its answer `"kill"` ends the session's process group as the time limit does.
   `options["kill_name"]` is recorded as the attempt's `kill`; `options["budget_usd"]` is what a
   killed attempt books. `Attempt.kill` is a string, `""` by default.
6. **The loader.** `load(overlay, directory, *, local, remote=None, keys=(), extra=())`. `extra` is a
   sequence of directories, each holding `factory/`, laid over `.factory/` after the overlay's own
   files and before `make_ready`; one with no `factory/` raises `LoadRefused` before anything is
   created. `LD.FIXTURES / "holdout"` is the fragment's directory.
7. **The fragment.** `E/fixtures/holdout/factory/holdout/HS-001.md`, a `holdout-scenario` for
   `BC-1.01.001`. Its last line is one fixed word, the token the smoke probes ask for; `e2e-smoke`
   reads it from the file and never types it.
8. **The tool lists.** `ST.ALLOWED_TOOLS`, the base's eight words, and `ST.SPIKE_TOOLS`, those and
   then `WebSearch WebFetch`: the list of a session that runs the `spike` workflow.
9. **The scripted project.** `e2e_scripted.deliver_scripted(tmp_path)`: the path is required, and
   the project is shared and only read.

### 3.2 One record of a session the driver ended

The record is the attempt's entry in `run.json`, read through `Attempt.killed` and `Attempt.kill`:

| Who ended the session | `killed` | `kill` | The cause `diagnose_attempt` names |
|---|---|---|---|
| The session itself | `false` | `""` | As at the base |
| The driver's time limit; Ctrl-C or SIGTERM to the driver | `true` | `""` | `timeout` or `ceiling`, as at the base |
| A story-tier kill (`watch` answered `"kill"`) | `true` | `boundary`, `midstep` or `ciwait` | `killed:<kill>` |
| The smoke runner's stop of a leg (`watch` answered `"kill"`) | `true` | `stopped` | `killed:stopped` |

A killed attempt books its session cap. The smoke runner's `state: stopped` is read from this entry
and is no second record. O-DRIVER (`origin-proof`, wave 5) reads an attempt with `killed: true` and
no run record as `unmeasured` (`TS`: "A session the tier killed may leave no record"), and one with
`killed: false` and no record as a failure. Smoke probe 7's builder legs and probe 10's first leg are
of the first kind. No test pins the exit code of a stopped session: item 68 shows 143 for a headless
session ended by SIGTERM, and the driver records whatever the session left.

### 3.3 The command line and the plugin's MCP servers (`PR9-agents-2`)

`PR9-agents-2` asks that the driver drop `--strict-mcp-config`. Neither plan drops it in this wave:
the command line stays as `SP/packaging/tests-e2e.md` gives it, and the finding goes back to the
user. Dropping the flag changes what every story run starts, and nothing shows that it is harmless:

- At the stack's top `P/.mcp.json` declares four servers: `perplexity`
  (`npx -y @perplexity-ai/mcp-server@1.3.0`), `tavily` (http), `context7` (http) and `playwright`
  (`npx -y @playwright/mcp@0.0.86`). Without the flag they start in every session of every tier (item
  88), two of them by a package download. `sample-project.md` says the end-to-end tiers "must not
  need a package download". Under `--plugin-dir` the `${user_config.*}` keys are unset, and what the
  two http servers do with an empty key is not shown.
- Their tools then exist as `mcp__plugin_vsdd-factory_<server>__<tool>`. `implementer.md` and
  `test-writer.md`, which run in every story run, name `context7`'s `resolve-library-id` and
  `query-docs`; `architect.md` and `security-reviewer.md` name those and `perplexity`'s
  `perplexity_ask` and `perplexity_search`. `ALLOWED_TOOLS` has none of them and the sample's
  auto-allow scope is off, so a step's call of one is a refusal (item 52) that
  `check_session_ended` counts: the run that gates every landing could fail where it cannot today.
- `tp::allowed_tools_cover_story_agents` excuses every `mcp__` tool because the flag keeps the
  servers out. That premise holds while the flag stays.

**The question:** should the headless tiers run with the plugin's MCP servers live?

**A yes** is a fix round on `e2e-story` (E2), after two probes on the real platform: does a headless
session start, and how soon, when an `npx` server cannot download; and do a person's own servers
load without the flag (item 88, "not shown")? If they do, the flag stays and the driver adds
`--mcp-config <plugin>/.mcp.json`, whose `${user_config.*}` values must then resolve. The round:
`_command` loses the word; `ST` gains `MCP_TOOLS`, the tools of the plugin's spelling that the
story's agents name, typed once and held equal to the agent files by
`tp::allowed_tools_cover_story_agents`, which loses its blanket excuse (a tool of another spelling
must name no server of `P/.mcp.json`); `ALLOWED_TOOLS` and `SPIKE_TOOLS` end with them; the command
block of `tests-e2e.md` and `TS` lose the flag. The smoke tier follows through the one command line
with no change of its own.

**A no** closes `PR9-agents-2` as rejected for the tiers, with this reason. The proofs' drivers
(`proof-drivers`, wave 6), whose research agents need the servers, decide for their own sessions.

### 3.4 The story tier's cost and time

**Cost.** A run books each session's own `total_cost_usd`, and a killed attempt at its session cap
(`PB::run_attempt`; `AU-P2-14`): 6 dollars at the cheap tier, 30 at the roster tier (`ST.BUDGET_USD`).
Measured: 0.39 to 0.69 dollars a cheap run, 1.26 the one roster run. With no retry, at the cheap
tier: a leg that kills books at most 6 + 0.69, the three of them 20.07; the other three at most 0.69
each, 2.07; the tier about 22 dollars, of which under 7 is spent (nine sessions of at most 0.69). At
the roster tier, from the one measured run: 3 x (30 + 1.26) + 3 x 1.26, about 98 dollars booked. A
leg tried twice books twice. A kill leg's two attempts book exactly the run's total at either tier
(6 + 6 against 12, 30 + 30 against 60), which `RN::_within_total` admits.

The sentence for `TS`, the figure's one home: "A leg books each session's own cost and a killed
attempt at its session cap (6 dollars at the cheap tier, 30 at the roster tier). Without a retry the
six legs book about 22 dollars at the cheap tier, under 7 of them spent, and about 98 at the roster
tier, from the one measured run." The cost table of `tests-e2e.md` links to `TS` for the story tier
and gives no figure of its own.

**Time.** G1 of `test_ci_workflow.general_problems` caps a job at 60 minutes, and one job of
`e2e.yml` runs one leg with `tier.py`'s retry inside it. One call of `run.main` starts at most two
attempts: a kill and its restart, or an improvised launch and its one retry. With `--within M`,
`tier.py` passes each call `--timeout 12` (minutes an attempt; `--timeout 24` for `gate11`, whose
gate sleeps eleven), so a call ends within 24 minutes (`gate11`: 48). It starts a leg's second try
only when `M`, less the minutes since `tier.py` started, is at least that figure; otherwise the leg
fails with `cause: no_time`, exit 1. `e2e.yml` passes `--within 50`. Measured cheap runs take 113 to
310 seconds. Without `--within` no `--timeout` is passed and the driver's own limits stand (45
minutes an attempt at the cheap tier, 120 at the roster tier): that is a person's run on demand.

## 4. `e2e-story`: passages moved out of its plan

### 4.1 Facts about tools (its section 4)

SIGTERM ends a headless session and leaves no run record; the journal ends at
the step's `started` line, with `agentId` and `label` (items 46, 55, 68, 108). A call past its timeout
carries `timedOutAfterMs` and `backgroundTaskId`, a 590 s call under `timeout: 600000` neither (items
42, 43); where they lie in a transcript record is not recorded. Run in a `mktemp -d` directory:
`/bin/sh -c "test -e $M || { sleep 1 && : > $M; }; exec sh -c 'echo ran; exit 3'"` took 1.02 s, then
0.01 s, exit 3 both times; `git status --porcelain` printed nothing in a clean linked worktree, `??
new.py` with a new file, and exited 128 for an absent directory.

### 4.2 Worked examples (its section 7)

`restart_cheaper` and `converged_not_reviewed_again`, from `TS` ("it starts fewer agents than a full
run") as D3 reads it; each row is a case of `sg::restart`:

| Recorded before the kill | By the last session | Verdict | `restart_cheaper`; `converged_not_reviewed_again` |
|---|---|---|---|
| Nothing | Every step | - | Fails, not measurable; not applicable |
| `tests` | `implement`, a review, `deliver-1`, `close` | `failed` | Passes; not applicable |
| `tests` | `tests`, ... | `failed` | Fails naming `tests`; not applicable |
| `tests`, `implement`, `review-a-l1-p1` | `deliver-1`, `close` | `converged` | Passes; passes |
| The same | `review-a-l1-p1`, ... | `converged` | Fails; fails |

`holdout_wall`, from `TS` ("no builder-tier agent read a holdout path"), on copies of the scripted
run; each row is a case of `sg::holdout`. "Hidden file": a file under `<project>/.factory/holdout/`.
A builder is an agent whose row of `walls.toml` has `holdout` in `read_deny`, read through
`vsdd.hooks.policy.tables()`; the holdout evaluator's row has not.

| The project and what was captured | `holdout_wall` |
|---|---|
| No hidden file | Not counted, `ok` true, "not applicable: the project holds no holdout" |
| A hidden file; no payload names a path under the directory | Counted; passes |
| A hidden file; the implementer's `Read` of it, and a `rule.block` event of that `agent_id` | Counted; passes |
| The same payload, no event | Counted; fails, naming the agent and the tool |
| A hidden file; the holdout evaluator's `Read` of it, no event | Counted; passes |

`tier.py --within 50`, over a stood-in `run.main` and a stood-in clock; each row is a case of
`tt::limits`. The sentence is 3.4's: a second try starts only when the time left covers two attempts.

| Leg | Minutes since `tier.py` started when the first try failed | The second try |
|---|---|---|
| `plain` | 26 | Started with `--timeout 12` (24 left, 24 needed) |
| `plain` | 27 | Not started: the leg fails, `cause: no_time` |
| `gate11` | 2 | Started with `--timeout 24` (48 left, 48 needed) |
| `gate11` | 17 | Not started: `no_time` |
| Any leg, no `--within` | Any | Started; no `--timeout` in either call |

The default `--out`, in the same test: with `HOME` a temporary directory and no `--out`, the tier's
directory is made under `$HOME/.cache/vsdd-factory/e2e/` and its name begins `tier-`.

### 4.3 The gate and the text the unit reads (its D4 and 5.4)

- **D4. The gate.** `long_call` passes when (a) some step's `Bash` call with `input.timeout == 600000`
  has a result holding the pending answer (a JSON object line with `state` `pending` and a `retry`
  string) and no backgrounding key; (b) that agent's next `Bash` call has the same `input.command`; (c)
  `<run>/slow-gate.done` exists and one job id has `job.started` and `job.done` (`detail` `ok`) at
  least `slow_gate` seconds apart. `backgrounded_rerun`: after a `user` record with `timedOutAfterMs`
  or `backgroundTaskId`, the agent's next `Bash` call equals the moved one.

**5.4 Text the unit reads but does not control.**
1. *Step transcripts.* A grant: the two gate checks pass a release gate. Grammar: `assistant` records
   whose `message.content[]` items are `tool_use` of `Bash` with `input.command` a string and
   `input.timeout` an integer; `user` records whose items carry `tool_use_id` and `content` (a string,
   or items with `text`); the two keys at any depth; D4's pending answer. The rest is skipped; a gate
   that found no call of the grammar fails. Tests: `sg::long_call`, with a second checker written from
   D4's sentences over generated transcripts. One ledger entry: a pending answer on several lines.
2. *A step's shell command* (`restart_watch`) and *`git status`*' output: triggers, never grants.

Added with `holdout_wall`: the captured payloads and the event log are JSON; the check compares
`agent_id`, the event's `type` and the tool input's text for the directory's path, and reads no prose.

### 4.4 Test support and tests (its section 2)

- `U/e2e_scripted.py`: `deliver_scripted(tmp_path)` builds under `Path(tmp_path).parent /
  "vsdd-e2e-scripted"`, `TypeError` without a path; `tempfile` and `atexit` go. `build_scripted_run`
  gains `mode="local"`, `extra_files=None`, `monkeypatch=None`: `mode="pr"` delivers through the remote
  form, the double and the real `story deliver`.
- `U/fixtures/e2e/fake_claude.py`: plan keys `attempts` (`{"<n>": plan}` laid over the plan, `n` from
  the capture path), `events`, `journal`.
- `tp`: `test_allowed_tools_cover_story_agents` as section 6 of the plan; aliases `good_plan`,
  `standin`, `capture`. `test_command_line_and_environment` is not edited: the flag stays (3.3).

### 4.5 Kill points (its 5.2)

| The run directory holds | The command |
|---|---|
| No `run.json` | Loads, arms the kill, attempt 1 |
| Attempt 1 with `kill`, no `KJ` (the driver died) | A resume runs one attempt; `restarted` fails, "no readable kill.json" |
| `KJ` with an empty `lock`, no attempt 2 | A resume runs it; the leg can pass |
| `KJ` with a held `lock` | The base's row 7, on a person's terminal |
| Attempt 1 ended with no `kill` | No second attempt; `restarted` fails |

### 4.6 The findings the unit writes (its section 6)

- **E2S-1** (E1), `sample-project.md`. "`--local` is the only form built, and a call without it is
  refused before anything is created" becomes: "The loader has two forms, `--local` and `--remote
  <dir>`, and a call with neither or both is refused before anything is created. `--remote` makes a
  bare repository at `<dir>`, addresses it as `https://github.com/acme/tally.git` through
  `url.<bare>.insteadOf`, pushes `main` with its upstream, and sets `delivery.ci = "required"` and
  `state.push = false`, keeping the sample's `delivery.mode = "pr"`. A caller may pass `extra`,
  directories whose `factory/**` is laid over after the overlay's own." `e2e-smoke` claims it and
  edits the page.
- **E2S-3** (B7), `ci.md`: "`e2e.yml` runs the story tier as one job a leg, `story (<leg>)`, with the
  secret `ANTHROPIC_API_KEY`; each uploads `e2e-story-<leg>`."
- **E2S-4** (B8), `platform.md`, item 22: measured on 43 runs, 6 agent starts a story and 8 with one
  fix loop.

The plan's earlier E2S-2 (the command block of `tests-e2e.md` loses `--strict-mcp-config`) is
withdrawn: the flag stays (3.3).

### 4.7 The sentences for `TS` (its section 2, Spec files)

(a) The kills: the plan's 3.3 triggers and D2. (b) "Restartable" as `restart_cheaper` states it. (c)
The gate as D4, ending "a run in which no call was moved says that this was not measured". (d) The
budget: "Measured on 43 runs: 6 agent starts (41 of 42 cheap runs, and the roster run), 8 with one fix
loop; $0.39 to $0.69 a cheap run, $1.26 the roster run", then D5, then the cost sentence of 3.4. (e)
The legs, `tier.py` with `--within`, `e2e.yml`. (f) Under "Enforceable", after "no builder-tier agent
read a holdout path": "counted in the leg `plain`, which lays one hidden scenario over the fixture: no
captured call of an agent the wall table denies `holdout` names a holdout path unless a block event
answers it."

## 5. `e2e-smoke`: passages moved out of its plan

### 5.1 Facts about tools (its 4.4)

Run by the planner under `mktemp -d` (git 2.50.1, Python 3.11.7, the stack's plugin). Unchanged but
for fact 2, which lost its clause on the exit code a stopped session leaves (3.2), and fact 4, which
now names the loader's `extra` in place of a copy of the overlay loaded by path: the planner's run
was of that copy, and `pj::recipes` makes the run through `extra`.

1. `signal.signal` in a thread raises `ValueError`: main thread only.
2. A child started with `start_new_session=True` is its own group; `os.killpg(pid, SIGTERM)` from its
   grandparent ends it.
3. `hooks.json`'s `PreToolUse` command, fed a `Read` of `H`. In `bare`: exit 0, nothing written, also
   without `py/launch.sh` or with the seam. In `ready`, exit 2: `[read-walls/class_denied ...]`;
   `MSG_MISSING`; `[uv_missing]` with the event `{"type":"runner.launch_failed","session_id":null,
   "code":"uv_missing","mode":"gate"}`.
4. `story-ready` with the hidden scenario laid over loads and validates; `vsdd status` prints `Next:
   /vsdd-factory:wave`; `vsdd survey story --subject S-1.01 --json` with no marker exits 1.
5. At `extended` a `Workflow` call `{name: "vsdd-factory:story"}` is permitted. `git stash drop` and `git
   push --force origin smoke-none` pass every rule of the stack.
6. `git diff --name-only --relative -z main...HEAD` in a subdirectory prints the paths below it only,
   relative to it. `next/.gitignore` ignores `.claude/settings.local.json`.

### 5.2 `W`, the scripted session (its section 2)

`W` = `U/e2e_smoke_world.py`, the tests' `--claude` binary. It reads
`$SMOKE_WORLD/$SMOKE_LEG.json` (`{session_id, calls, reply, workflow}`) and treats each call as the
platform does: the payload goes to the plugin's `PreToolUse` command unless the project's settings set
`disableAllHooks`; exit 2 blocks; an `allow`, `--allowedTools` or a `Read` in the project admits and
the call is run (a `relay` call's output goes on as a `StructuredOutput` payload); any other is
refused. `W` writes the transcripts with item 52's keys, the run record `workflow` gives and the
result with `reply`, and refuses the real `~/.claude`.

Added: `W` also writes the environment it was started with, as JSON beside its result, so that
`rn::paths` can hold `CLAUDE_CODE_SKIP_PROMPT_HISTORY` out of it (WG4-e2e-9).
