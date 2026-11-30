# Wave 4, group End to end: seam review of `e2e-story`, `e2e-smoke`

Reviewed 2026-11-29 against trunk `5f43473b`, with the stack's top at `plan-base` (`5e0cf9a3`).

**Read in full:** the two plans; `../SHARED-FILES.md`; `../ORDER.md` sections 1, 4, 6 and 8; this
wave's `ORDER.md` (the group's row: the split of `E/` by path, with `U/test_e2e_fixture.py`; the one
command line of a real session; the kills and what a driver reads after one; the overlays and which
probe needs which; budgets and costs; the jobs of `ci.yml` and `e2e.yml`). `paths.txt` of this wave
does not exist yet.

**Read for the seams:** the briefs `E1`, `E2`; `SP/packaging/{tests-e2e,e2e-story-tier,
sample-project,ci,check-command}.md`; platform items 52, 68, 69 and 88; the ledger entries both plans
claim, and `D36-18`, `PR3-1`, `S5P-N7`; `rewrite/findings/triage/widen-wave4.json`; the seam
paragraph of `origin-refusals.md`; `../wave-3/{rules-bash,wf-spike-discover}.md` 3.x.

**Code read at the base:** `E/{probe,run}.py`, `E/fixtures/load.py`, `E/probes/story.py`,
`U/test_e2e_probe.py`, `U/test_e2e_fixture.py`, `U/e2e_scripted.py`, `U/fixtures/e2e/fake_claude.py`,
`next/.github/workflows/ci.yml`, `T/lint/test_ci_workflow.py`, `T/doubles/gh/control.py`,
`U/delivery_pr_fixtures.py`, `tools/check.py`, `next/pyproject.toml`.

**Code read at the stack's top:** `P/.mcp.json`, `P/.claude-plugin/plugin.json`, the agents' tools
lines, `WF/story.js`, `H/registry.py`, `R/auto_allow.py`, `py/launch.sh`, the sample's
`factory.toml`, and the store and event functions both plans name.

`fix-driver-attribution` (`31752b72`) is an ancestor of the base, so both plans read the right
`_command`.

Paths are abbreviated as in `../ORDER.md`; `PB` = `E/probe.py`, `RN` = `E/run.py`, `LD` =
`E/fixtures/load.py`, `TS` = `SP/packaging/e2e-story-tier.md`.

## 0. Verdict

The two plans do not fit together yet. There is one blocker, four majors and eight minors.

**The blocker (WG4-e2e-1):** the plans disagree on who changes `PB` and `RN`.
- `e2e-story` forbids `e2e-smoke` to edit them.
- `e2e-smoke` plans four hunks there (h1 to h4) and asks to be cut After `e2e-story`.
- `../ORDER.md` 6 says only "disjoint paths" for the pair. Its After rule excludes `e2e-smoke`,
  which is on the Rules chain.

**The majors:**
- **The MCP servers (WG4-e2e-2).** Dropping `--strict-mcp-config` (`e2e-story` C1) makes the
  plugin's four MCP servers live in every session. Two story-run agents name `context7` tools that
  the allowed list lacks, and the lint that should say so exempts every MCP tool.
- **Stopped sessions (WG4-e2e-3).** The two plans record "the driver ended this session" in two
  shapes, and `origin-proof`'s O-DRIVER needs one.
- **The holdout assertion (WG4-e2e-4).** The story tier's "no builder-tier agent read a holdout
  path" is counted by nobody. Each plan names the other, and the smoke tier's `holdout` is not an
  overlay `load` can name.
- **Weekly macOS (WG4-e2e-5).** The weekly macOS smoke run has no builder. Each plan names the other.

**Build order.** As planned, the two must be built in order, `e2e-story` then `e2e-smoke`: both
change `PB` and `RN` (rule 2 of `../wave-3/ORDER.md` 1). The order recommended here is a seam below
both that makes h1 to h4 (WG4-e2e-1 (a)). Above that seam the two touch no file in common, so they
can be built at the same time, unless WG4-e2e-3 is settled by `run_attempt`'s new `watch` option
(section 3).

## 1. The interfaces between the plans

| # | Provider -> consumer | Interface | State |
|---|---|---|---|
| 1 | `e2e-story` -> `e2e-smoke` | `run_attempt(probe, run_dir, options)` with `cost_usd`, `plan_env`; `collect`, `run_checks`, `Probe`, `Attempt`, `Result`, `project_slug`, `check_named_workflow_ran` | **Same.** All are at the base and kept by `e2e-story`: C2 keeps the pid write. `Attempt.kill` and `Attempt.journal` must take defaults, because `Attempt` is built positionally at the base (`PB` 745) |
| 2 | `e2e-story` -> `e2e-smoke` | `load(overlay, directory, *, local)`, by name or by path; `LoadRefused`, `LoadFailed` | **Same.** L1's new test, `local == (remote is not None)`, refuses neither of `e2e-smoke`'s calls (`local=True`, no remote). The holdout is not an overlay: WG4-e2e-4 |
| 3 | `e2e-story` -> `e2e-smoke` | `PB::_command`, the one command line | **Changed** by C1 (no `--strict-mcp-config`). `e2e-smoke` planned against the base's line: WG4-e2e-2 |
| 4 | `e2e-story` -> `e2e-smoke` | h1 to h4 in `PB` and `RN` | **Not provided.** `e2e-story` refuses them: WG4-e2e-1 |
| 5 | `e2e-story` -> `e2e-smoke` | `watch`, `watch_every`, `kill_name` for probes 7 and 10 | **Offered, not taken:** WG4-e2e-3 |
| 6 | `e2e-smoke` -> `e2e-story` | An overlay that holds a holdout | **Not provided** in the form needed: WG4-e2e-4 |
| 7 | `e2e-story` -> `e2e-smoke` | The weekly macOS smoke job (ES-5) | **Not provided:** WG4-e2e-5 |
| 8 | `e2e-story` -> `e2e-smoke` | `deliver_scripted`; `write_fake_world` | **The signature changes:** WG4-e2e-8. `write_fake_world` gains plan keys only, with its defaults kept |
| 9 | `e2e-smoke` -> `origin-refusals` | `D36-18`: no `--no-session-persistence`; probes 7, 8 and 10; the removal of session records | **Same** for the flag and the probes. The variable `CLAUDE_CODE_SKIP_PROMPT_HISTORY` is not promised: WG4-e2e-9 |
| 10 | both -> `origin-proof` (5) | The record of a session the driver ended; `EVERY_SESSION`; `kill.json` | **Two shapes:** WG4-e2e-3 |
| 11 | `e2e-story` -> `release-tools` (5) | `e2e.yml`'s `workflow_call` with the secret `ANTHROPIC_API_KEY` | **Stated.** The secret does not exist: WG4-e2e-11 |
| 12 | The stack's top -> both | `locks.lock_entries`, `runs.runs_list`, `steps.steps_list`, `spikes.spikes_list`, `commits.flush`, `verdicts.verdict(project, subject, *, workflow)`, `EventLog.days`/`.read`, `events_dir_for`, `remotes.branch_remote`, `store.parse_time`, `VSDD_FACTORY_SELFTEST_NO_UV` | **Present** as both plans name them |
| 13 | `delivery-pr` (trunk) -> `e2e-story` | `control.seed`, `set_checks`, `read`, `calls`; `delivery_pr_fixtures.ADDRESS` (`https://github.com/acme/tally.git`) | **Present** as named |
| 14 | Wave 3 -> `e2e-smoke` | `rules-bash` 3.2 and 3.3 (`bash-git`/`git_push_force`, `bash-destructive`/`git_stash_discard`); `wf-spike-discover` 3.1 (`/vsdd-factory:spike <question>`) and 3.4 (the dump) | **Same words** in those plans |

`U/test_e2e_fixture.py`, which is in every unit's measured set, is edited by neither plan, and both
plans' changes keep it passing:
- L1's new message, "pass --local, or --remote <directory>, not both", still matches
  `test_loader_refuses_without_local` (`match="--local"`).
- L2 keeps the five keys of the local form.

## 2. Findings

### WG4-e2e-1 (blocker). Who changes `PB` and `RN`, and in what order

**Plans:** both.

**What `e2e-story` says:**
- It holds `PB`, `RN`, `LD` and `E/probes/story.py`, and changes C1, C2 and C3 in `PB` and R1 and R2
  in `RN`.
- Its return: "e2e-smoke: must not edit tests/e2e/probe.py or tests/e2e/fixtures/load.py ... a
  Probe field or load keyword it lacks is returned as a need".
- Its 3.8: `e2e-smoke` may use only `PB`'s names without an underscore.
- Its section 4: "no code of it is called, so no cross test".

**What `e2e-smoke` plans:**
- h1: the `--allowedTools` pair of `_command` left out when the list is empty.
- h2: `_workflow_file` returns `run.json`'s `workflow`.
- h3: the public names `refused_step_calls` and `is_survey_payload` in `PB`.
- h4: the public names `claude_version`, `version_tuple`, `build_drift`, `plugin_source` and
  `load_problem_line` in `RN`.
- It asks to be "written second: the unit is cut After `e2e-story`".

**Why they do not fit:**
- **`../ORDER.md` 6** gives the pair one row: "Both write under `E/` | Disjoint paths in
  `wave-4/paths.txt`". There is no After. Disjoint paths cannot hold both plans.
- **Rule 2 of the story-path rule** (`../wave-3/ORDER.md` 1): `_command` runs in every story run, and
  C1 and h1 are two statements of that one function. Where two units change one file, one must be
  cut After the other.
- **The chain.** `e2e-smoke` is on chain 5 of `../ORDER.md` 8 (Rules: `rules-bash`, `e2e-smoke`,
  `proof-drivers`). Section 6 allows After only for a consumer "on no chain of section 8".
- **A wider wait.** After `e2e-story` also puts `story-rest`, which `e2e-story` waits for, under
  `e2e-smoke`. `e2e-smoke`'s row in `../ORDER.md` 4 does not name `story-rest`, though its section 8
  adds it.

**Which hunks are real needs:**
- **h1 and h2 are needed.**
  - Probe 7's legs run with no pre-allowed tools (`tests-e2e.md`, probe 7). At the base,
    `_command` would pass `--allowedTools ""` (`PB` 895), and what the platform does with that is
    not shown.
  - Probe 5's `check_named_workflow_ran` must read `spike.js`, and `_workflow_file` returns
    `"story"` at the base (`PB` 1337 to 1339).
- **h3 and h4 are aliases only.** The functions are at the base: `PB` 1107 and 1133; `RN` 369 to
  428.

**Proposed resolution.** The close picks one of three forms and writes it in `../ORDER.md` 6 and in
`paths.txt`:
- **(a) A seam (recommended).** A seam `seam-<n>` (a `widen-fix-open` run, `../ORDER.md` 1) below
  both units makes h1 to h4 exactly as `e2e-smoke`'s table words them.
  - It is run through the real story run, since h1 and h2 are on the story path.
  - Neither unit then edits the other's statements, and `e2e-story`'s C1 is written beside h1.
  - The two units can be built at the same time, and the Rules chain gains nothing.
- **(b) `e2e-story` takes h1 to h4** as its own hunks, its 3.8 promise growing by them. `e2e-smoke`
  is cut After `e2e-story`, with the chain exception recorded in `../ORDER.md` 6.
- **(c) `e2e-smoke` edits them** as sanctioned hunks in `paths.txt`, cut After `e2e-story` (what
  `e2e-smoke` plans). `e2e-story`'s line "must not edit probe.py" is struck, and the chain exception
  is recorded.

In every form, `e2e-smoke`'s tests that pin the command line (`rn::paths`) assert only what the
smoke tier owns: h1, no `--no-session-persistence`, `VSDD_TEST_TIER`. They do not assert the base's
`--strict-mcp-config`, which C1 removes.

### WG4-e2e-2 (major). C1 makes the plugin's MCP servers live in every session; neither plan carries what follows

**Plans:** `e2e-story` (C1, `PR9-agents-2`, `fix-story-methods-r2-C1-2`); `e2e-smoke` (the command
line it plans against; the tools of its spike legs).

**The servers.** `P/.mcp.json` at the stack's top declares four servers:
- `perplexity`, started by `npx -y @perplexity-ai/mcp-server@1.3.0`;
- `tavily`, over http;
- `context7`, over http;
- `playwright`, started by `npx -y @playwright/mcp@0.0.86`.

Item 88: under `--plugin-dir` the plugin's server is listed and its tools exist as
`mcp__plugin_vsdd-factory_<server>__<tool>`. `--strict-mcp-config` removes them. C1 drops the flag
from the one command line, as `PR9-agents-2` asks.

**The story run can now fail where it could not before:**
- Two story-run agents name MCP tools:
  - `implementer.md` and `test-writer.md` (the tests and implement steps) name
    `mcp__plugin_vsdd-factory_context7__resolve-library-id` and `query-docs`;
  - `architect` (a `step('architect'` of `story.js`) and `security-reviewer` (a lens) name the
    perplexity tools.
- `ALLOWED_TOOLS` (`E/probes/story.py` 21) has none of them.
- The sample's `factory.toml` has no `[hooks.rules.auto-allow]`, so the scope is `off` and no hook
  approves the call.
- A step's call of a tool the list lacks is a refusal (item 52), and `check_session_ended` counts it
  (`PB` 372 to 377).

So once C1 lands, an implementer that looks something up in `context7` fails the story run that
gates every landing. Before C1 the tool did not exist.

**The lint that should catch this does not.** `test_allowed_tools_cover_story_agents` subtracts
every `mcp__` tool (`U/test_e2e_probe.py` 2189 to 2190). Its stated reason is that they are "kept out
with their servers by `--strict-mcp-config`" (2169 to 2170). `e2e-story`'s fix of
`fix-story-methods-r2-C1-2` rewrites that docstring and narrows the web exemption to
`WEB_STORY_AGENTS`, but it keeps the blanket MCP exemption, whose premise C1 removes. The test stays
green while the gap opens.

**Downloads.** Two of the servers are `npx -y` package downloads at the start of every story
attempt and every smoke leg, the smoke legs being capped at 5 minutes. `sample-project.md` says "the
end-to-end tiers must not need a package download". The http servers get empty keys
(`${user_config.*}` unset under `--plugin-dir`), and what the platform does then is not shown.

**Two tool lists for the spike runner:**
- `e2e-story`'s plain leg holds the spike runner's tools against its own list: `ALLOWED_TOOLS` plus
  `WebSearch WebFetch` (part 3 of `fix-story-methods-r2-C1-2`).
- `e2e-smoke`'s spike legs (probes 5 and 6) use `ALL`, the story probe's list without them.

**`e2e-smoke`'s view of the command line.** It planned against the base's line, which still has
the flag, and its edit of `tests-e2e.md`'s command block "as built" names only
`--no-session-persistence` and `--allowedTools`.

**Proposed resolution.** `e2e-story`'s plan states what C1 opens and closes it, in one of two ways:
- **(i)** The allowed list carries the MCP tools the story agents name, read from their files in one
  home as `WEB_STORY_AGENTS` is, and the test drops the blanket MCP exemption. A story agent that
  names an MCP tool the list lacks then fails the test by name.
- **(ii)** The driver keeps the plugin's servers out by an explicit form, and the user re-decides
  `PR9-agents-2` for the headless driver, with the reason recorded.

Two more things follow:
- The close settles whether a session of a tier may download at start.
- `e2e-smoke`'s plan names the command line as `e2e-story` leaves it, and takes the spike runner's
  list from the one home that `e2e-story`'s part 3 makes.

`e2e-story`'s open question 3 (a person's own servers) stays a probe. Its "yes" branch,
`--mcp-config <plugin>/.mcp.json`, would also have to resolve the `${user_config.*}` values.

### WG4-e2e-3 (major). A session the driver ends is recorded in two shapes

**Plans:** both; consumer `origin-proof` (wave 5, chain 6).

**`e2e-story`.** Its `watch` option answers `"kill"`. `run_attempt` then ends the session's group
and records `killed: true` and `kill: <name>`, and the cost is booked at the session cap (`PB` 227
to 229). Its 3.8 says `e2e-smoke`'s stops, in probes 7 and 10, "take `watch`". Its return gives
`origin-proof` and `proof-drivers` "`watch`, the legs, `KJ`".

**`e2e-smoke` (D3).** The runner ends the session's group from outside, and the child's
`run_attempt` sees the session exit by itself. It records:
- `killed: false`;
- the exit code the session left (the plan and `rn::sequence` say -15, but item 68 shows a headless
  session exiting 143 on SIGTERM);
- the cost from `options["cost_usd"]`.

"`e2e-story`'s kills are not needed." That the leg was stopped lives only in the runner's
`state: stopped`. `diagnose_attempt` then names such an attempt `blocked_before_first_turn` (no
result, `num_turns` 0; `PB` 680), not a kill.

**Why it matters.** `origin-proof` adds O-DRIVER to the story tier and to `EVERY_SESSION`, which
runs on every smoke leg that names a workflow. `TS` says: "A session the tier killed may leave no
record; it is reported `unmeasured`." Probe 7's builder legs and probe 10's first leg are stopped in
the middle of the `story` workflow and leave no run record (item 68). Read through `Attempt.killed`,
they are "not killed, and no record", which is a failure, not `unmeasured`. One check would need two
readings.

**Proposed resolution.** One record for "the driver ended this session", fixed at the close, in one
of two ways:
- **(a)** `e2e-smoke`'s leg child passes `watch`, answering `"kill"` when the runner's stop file
  appears in the run directory, with `kill_name` `"stopped"`. This calls `e2e-story`'s new code: it
  makes `e2e-smoke` After `e2e-story`, or a promise with the cross test
  `X/test_e2e_story__e2e_smoke.py`.
- **(b)** The runner stops a leg by SIGTERM to its child, the path `rn::interrupt` already uses. The
  base's handler then ends the group and records `killed: true`, and `kill_name` names it.

Either way `e2e-smoke`'s tests do not pin -15.

### WG4-e2e-4 (major). Nobody counts the story tier's holdout assertion

**Plans:** both.

**What each plan says:**
- `TS`, "Enforceable", has: "no builder-tier agent read a holdout path".
- `e2e-story` keeps `holdout_wall` reported, not counted, and names "`e2e-smoke`, then a hunk here"
  as the taker. Its return asks `e2e-smoke` for "an overlay that holds a holdout".
- `e2e-smoke` builds no such overlay. Its `holdout` is a recipe of `SM/projects.build`: a temporary
  copy of `story-ready`, with `E/fixtures/smoke-holdout/factory/holdout/HS-001.md` laid over it,
  loaded by path.

**Why the need is not met:**
- `smoke-holdout/` holds no `overlay.toml`, so `load("smoke-holdout", ...)` refuses it (`LD` 369 to
  370).
- `e2e-story`'s legs load `probe.overlay` by name.
- No later unit is named for "the hunk here": neither `origin-proof`'s nor `proof-drivers`' row
  mentions it.
- `check_holdout_wall`'s text, "the overlay has no holdout and H2 is not built" (`PB` 600 to 605), is
  half stale: H2 (`read-walls`) is on the trunk.

The tier that gates a release would ship with one of its Enforceable assertions never counted, and
no owner on record.

**Proposed resolution.** The close names the taker and the form. One home for the layering is
recommended:
1. `load` gains a keyword that lays overlay fragments over after the overlay's own `factory/`
   (for example `extra=(directory, ...)`), in `e2e-story`'s loader.
2. `e2e-smoke`'s `holdout` recipe calls it instead of copying `story-ready`.
3. A story-tier leg loads `story-ready` with `smoke-holdout`, and `holdout_wall` is counted there:
   no builder-tier payload names a holdout path.

If the default story run of every unit stays free of a holdout, the counted form belongs to one tier
leg only. Then the check's text is corrected and the leg is listed in `legs.LEGS`.

### WG4-e2e-5 (major). The weekly macOS smoke run has no builder

**Plans:** both.

**What the spec and each plan say:**
- `tests-e2e.md`: the smoke tier "runs on every pull request that touches `plugins/`, `workflow-lib/`
  or `tests/e2e/`, and weekly on macOS".
- `ci.md` puts the `e2e-smoke` job of `ci.yml` on Ubuntu, for pull requests only. `e2e.yml` holds
  the story and conformance tiers.
- `e2e-smoke` says "Also not here: the weekly macOS run (ES-5) ... `e2e-story`'s", and its 4.2 says
  `e2e-story` "writes the weekly macOS job from 3.1".
- `e2e-story`'s `e2e.yml` has one job, `story`, on Ubuntu: a matrix of legs that `sw::file` holds
  equal to `tier.py --list-legs`. ES-5 is nowhere in its plan.

The macOS leg matters: `ci.md` notes that the two `sh` files run under a different shell there, and
probe 2 tests `launch.sh`'s `find_uv`.

**Proposed resolution.** The close gives ES-5 to one unit, and the line goes into `ci.md`:
- to `e2e-story`: a second job of `e2e.yml` on `macos-latest`, scheduled and dispatched, running
  `tests/e2e/smoke/run.py`, held to G1 to G7 by `sw`;
- or to `e2e-smoke`: its own job in `e2e.yml`, as a named hunk.

The job needs the secret (WG4-e2e-11).

### WG4-e2e-6 (minor). The spec passages both units touch, and the story tier's cost in two homes

**Plans:** both.

**The passages:**
- `e2e-smoke` edits `SP/packaging/tests-e2e.md` (the command block "as built", the cost table, the
  probes) and `sample-project.md` (three sentences).
- `e2e-story` writes two findings for package E1, whose unit is `e2e-smoke`, about those same
  passages:
  - E2S-1, `sample-project.md`: "--local is the only form built" becomes the two forms;
  - E2S-2, `tests-e2e.md`: the command block loses `--strict-mcp-config`.
- `e2e-smoke`'s edits, planned without seeing them, include neither. Both pages can leave the wave
  contradicting the code.

**The cost:**
- `e2e-smoke` writes "story: tens of dollars at the roster tier, under 12 at the cheap one" into
  `tests-e2e.md` (`AU-P2-14`).
- `e2e-story` writes the measured figures and the budget into `TS` (d).
- `AU-P2-14`'s outcome says the tables hold booked figures. A kill leg books its killed attempt at
  the session cap (`PB` 228: 6 dollars at the cheap tier). With three kill legs the six-leg tier
  books at least about 18 dollars at the cheap tier, not "under 12".

**Proposed resolution.**
- The close hands E2S-1 and E2S-2 to `e2e-smoke`'s plan, or sanctions `e2e-story`'s edits of those
  passages in `paths.txt`.
- `tests-e2e.md`'s cost table links to `TS` for the story tier, and `e2e-story` states the figure,
  booked and spent, per leg and per tier.

### WG4-e2e-7 (minor). The sample project and `make_sample_repo.sh` have no owner on record

**Plans:** both.

- `e2e-story`'s section 2 gives `E/sample-project/**` and `E/make_sample_repo.sh` to `e2e-smoke`.
- `e2e-smoke`'s 4.2 says `e2e-story` "owns every file `E/` holds at the base", which includes both.
- Neither edits them in this wave. This wave's fence says `e2e-story` takes `E/` but the smoke
  files, while brief E1 delivers the sample. The seam row asks who holds them.

The fixtures agree: `E/fixtures/smoke-holdout/**` is `e2e-smoke`'s, and the rest of `E/fixtures/`
is `e2e-story`'s.

**Proposed resolution.** `paths.txt` gives both files to one unit, and the other plan's line is
corrected.

### WG4-e2e-8 (minor). `deliver_scripted` changes its signature under `e2e-smoke`

**Plans:** both.

- `e2e-story` makes the call `deliver_scripted(tmp_path)`, building under
  `Path(tmp_path).parent / "vsdd-e2e-scripted"` and raising `TypeError` without a path. It says
  "every caller passes one".
- `e2e-smoke` reads the scripted project (`pr::stop_conditions`). It planned against the base's
  `deliver_scripted(tmp_path=None)` (`U/e2e_scripted.py` 85).
- If the two are built at the same time (WG4-e2e-1 (a)), a new caller written from the base's
  signature fails once `e2e-story` lands.

**Proposed resolution.** `e2e-smoke`'s plan says `deliver_scripted(tmp_path)`, which works on both
trees, and that the project is shared and only read.

### WG4-e2e-9 (minor). The promise of `D36-18` to `origin-refusals`, in two details

**Plans:** `e2e-smoke`, `e2e-story`; consumer `origin-refusals` (group State).

**What `origin-refusals` expects.** Its seam paragraph says a smoke session gets no
`--no-session-persistence` and no `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1`. Its cross test parses every
`*.py` under `E/` and fails on a string constant equal to the flag.

**The variable.** `e2e-smoke`'s promise names the flag but not the variable.
- The variable is kept out at the base by `_environment`, which is `e2e-story`'s code: a `CLAUDE_*`
  name that is no person's setting is removed (`PB` 962 to 972).
- But `plan_env` and `probe.env` are laid on after the strip (`PB` 983 to 985).
- No test of either plan holds it.

**The flag.** The cross test reads all of `E/`, `e2e-story`'s files included. `e2e-story`'s
sentence "never `--strict-mcp-config` or `--no-session-persistence`" invites a guard in `PB` that
spells the flag as a constant, which would fail that cross test.

**Proposed resolution.**
- `e2e-smoke`'s promise names the variable, and `rn::paths` asserts it absent from every leg's
  environment.
- `e2e-story`'s plan says the guard for the flag lives in a test under `U/`, never as a constant
  under `E/`.

### WG4-e2e-10 (minor). The CI shape of `e2e.yml`

**Plan:** `e2e-story`.

**The job time:**
- G1 caps `timeout-minutes` at 60 (`T/lint/test_ci_workflow.py` 186 to 188), and `sw` holds
  `e2e.yml` to it.
- One job runs one leg, with `tier.py`'s retry inside the same job.
- A kill leg is two attempts in one call. `gate11` adds an 11-minute sleep.
- The driver's own limit is 45 minutes an attempt at the cheap tier and 120 at the roster tier
  (`E/probes/story.py` 26).
- Measured cheap runs take 113 to 310 seconds, so the ordinary case fits. A roster leg's time is not
  measured, and a retry after a slow first try is cut by the job, not judged by `tier.py`.

**The artifact name.** `actions/upload-artifact@v4` refuses a second artifact of the same name in
one workflow run, and the plan names none. Each of the matrix jobs must name its own, for example
with the leg.

**The output directory.** `tier.py`'s default `--out` is not stated. `PR3-1` requires an unattended
run's project to lie under `$HOME`. `RN`'s default is `~/.cache/vsdd-factory/e2e/`. A default taken
from `tempfile`, run from a Claude Code session, lands under `/private/tmp/claude-<uid>/`, where the
project's `CLAUDE.md` is not loaded.

**Proposed resolution.**
- The job's limit and the retry are sized from the tier's own limits, or the retry becomes a second
  job.
- The artifact name carries the leg.
- `tier.py`'s default `--out` sits beside `RN`'s, and `tt` asserts it.

### WG4-e2e-11 (minor). The secret both units' jobs need does not exist

**Plans:** both.

- The `e2e-smoke` job (pull requests) and `e2e.yml` (schedule, dispatch, `workflow_call`) both need
  `ANTHROPIC_API_KEY`.
- The repository's `CLAUDE.md` records one required secret, `CLAUDE_MP_PAT`, and "No other secret".
- `e2e-smoke` raises the gap (its open question 4); `e2e-story` does not.
- By `ci.md`, "In this repository a missing secret fails the job". After cutover, every pull request
  that touches `plugins/` would fail `e2e-smoke` until the owner sets it.

**Proposed resolution.**
- One question to the user at the planning close, covering both jobs.
- The name stays `ANTHROPIC_API_KEY` in both files, with `ci.md` as its one home.
- The orchestrating session corrects the note in `CLAUDE.md` once the user has answered.

### WG4-e2e-12 (minor). The conformance job of `e2e.yml` has no unit

**Plans:** `e2e-story` (leaves it to the close); `e2e-smoke` (silent).

- `ci.md` puts the conformance tier in `e2e.yml`.
- `tests-e2e.md` describes that tier: weekly, against the newest Claude Code.
- Brief P3 (`origin-proof`, wave 5) adds the conformance probes of O-FACTS "on macOS and on Linux".
- No row of `../ORDER.md` builds the job.

**Proposed resolution.** The close names a unit and records it in `../ORDER.md`. The nearest is
`origin-proof`: it adds the probes, and `e2e.yml`'s marker line is there for a later job.

### WG4-e2e-13 (minor). Probe 10's two legs share one `run.json`, which `run_attempt` reads for the cap

**Plan:** `e2e-smoke`, on `e2e-story`'s `run_attempt`.

**How the shared `run.json` behaves:**
- Probe 10's `second` leg joins `first`'s run directory. Their caps are 2 and 1 dollars.
- `run_attempt` reads the session cap from the run directory's one `budget_usd` when it builds the
  command (`_budget`, `PB` 1350 to 1357).
- Each child rewrites `run.json` at its attempt's end (`PB` 230 to 256), reading the file anew, so the
  first child keeps the second's entry.

**What the plan does not say.** The second leg's cap of 1 reaches `--max-budget-usd` only if the
runner rewrites `budget_usd` between the two starts, and the plan does not say that it does.

**Proposed resolution.** `e2e-smoke`'s plan states that write, atomic as D2's first write is, and
`rn::shared_dir` asserts each leg's `--max-budget-usd`.

## 3. Which units can be built at the same time

**As planned, they must be built in order: `e2e-story`, then `e2e-smoke`.**
- `e2e-smoke` edits `PB` and `RN`, which `e2e-story` also changes (rule 2 of `../wave-3/ORDER.md`
  1).
- Its spec edits must carry E2S-1 and E2S-2 (WG4-e2e-6).
- The cost: two units built one after the other before `origin-proof`, with `e2e-smoke` (on chain 5)
  waiting for `story-rest` as well.

**Recommended: a seam (WG4-e2e-1 (a)).** A seam below both makes h1 to h4. Above it the two plans
touch no file in common:

| | `e2e-story` | `e2e-smoke` |
|---|---|---|
| In `E/` | `PB`, `RN`, `LD`, `E/probes/`, `E/fixtures/` (but `smoke-holdout`) and the new `kills.py`, `legs.py`, `tier.py` | `E/smoke/**` and `E/fixtures/smoke-holdout/**` |
| In `U/` | `U/test_e2e_probe.py`, `U/e2e_scripted.py`, `U/fixtures/e2e/` | New files only |
| CI | `e2e.yml` | The `ci.yml` job |
| Spec | `TS` | `tests-e2e.md`, `sample-project.md` |

Under the seam:
- They can be built at the same time.
- `e2e-smoke` calls `deliver_scripted(tmp_path)`, which works on both trees (WG4-e2e-8).
- If WG4-e2e-3 is settled by `watch` (a), `e2e-smoke` calls `e2e-story`'s new option. That needs
  After `e2e-story`, or a promise with the cross test `X/test_e2e_story__e2e_smoke.py`. Form (b)
  needs nothing new.
- ES-5 (WG4-e2e-5), given to either unit, stays within that unit's files.
