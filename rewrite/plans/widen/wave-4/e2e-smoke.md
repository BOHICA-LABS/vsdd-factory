# Unit plan: `e2e-smoke` (wave 4, group End to end)

Package **E1**, second part; brief `rewrite/spec/packages/E1.md`. Spec (`SP` = `rewrite/spec`):
`SP/packaging/{tests-e2e,sample-project,ci}.md`. **Base:** trunk `5f43473b` for `E/`, `U/*e2e*`,
`ci.yml`, the lint; the stack's top `5e0cf9a3` for the plugin; both as code.
**Promises,** corrected at the cut: `rules-bash` (`../wave-3/rules-bash.md` 3.2, 3.3: the ids, the codes
`git_push_force`, `git_stash_discard`); `wf-spike-discover` (its 3.1: the typed command, the result's
nine keys; 3.4: the dump); `e2e-story`, After which this unit is cut (4.2). It leans on no round in
flight. `RE` = `RESOLUTIONS-e2e.md`: a passage cited `RE` 3.x or 5.x is part of this plan.

Paths as `../ORDER.md`; `SM` = `E/smoke`, `PR` = `E/probe.py`, `ST` = `E/probes/story.py`, `W` =
`U/e2e_smoke_world.py`. Tests `rn`,
`pr`, `sc`, `pj` = `U/test_e2e_smoke_{runner,probes,scripted,projects}.py`, `ci` =
`T/lint/test_e2e_smoke_ci.py`; `rn::x` is its `test_x`.

## 1. Scope

**1.1 Built.** The probe runner: one command that builds each probe's project, starts its sessions
through the driver's `run_attempt`, judges them, tries a failed probe once more, caps the cost and
reports. Eleven probes, a file each: the ten of `tests-e2e.md` (5, 6, 7, 10 as `D36-18` gives them)
and the live probe of the two Bash rules. The prompt counts. Three project recipes. The two jobs.

**1.2 Already there** (`e2e-story`'s, as that unit leaves them: `RE` 3.1): the driver (`PR`,
`E/run.py`; `_command` passes no `--no-session-persistence`); the loader; the sample; `story-ready`;
the fragment, one hidden scenario.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The four further shapes of `sample-project.md` | `proof-drivers` (6) | An unknown recipe: exit 2 (`rn::refusals`) |
| `tools/check.py e2e-smoke` (closed) | `lint-close` (6): ES-1 | It answers "not built", exit 2 (lint's test) |
| O-DRIVER; the nine-leg probe | `origin-proof` (5) | `EVERY_SESSION` is empty (`rn::discover`) |

Also not here: the story tier, `PR`'s findings and `S5P-N7`, all `e2e-story`'s; `PR3-4` part 2.

**1.4 Ordinary use.** `C` = `uv run --no-sync python -B tests/e2e/smoke/run.py`, from `next/`.

| # | Must work (the file that leads there) | Tests |
|---|---|---|
| 1 | `C` (`tests-e2e.md`, `ci.yml`, `../ORCHESTRATION.md` 5.5); `C <probe> ...`; each flag of 3.1 | `rn::paths`, `rn::flags` |
| 2 | `C --dir D --assert-only`; `C --dir D` after a kill | `rn::assert_only`, `rn::resume` |
| 3 | Each probe of 3.3, on a session that does what its prompt asks | `sc::<probe>`, `sc::spike_replay`, `pr::each` |
| 4 | The job on a pull request that touches `plugins/`, `workflow-lib/` or `tests/e2e/`, on another, from a fork; the weekly job on macOS | `ci::job`, `ci::decide`, `ci::gate_cmd`, `ci::weekly` |
| R1 | Refused, exit 2, nothing made: an unknown probe; `--jobs 0`; `claude` missing or below the roster's floor; build drift; a `--dir` the loader refuses; a running tier | `rn::refusals` |
| R2 | A probe failing twice, or not run for the total: exit 1 | `rn::retry`, `rn::total` |
| R3 | What a probe exists to catch: a builder's read of the holdout file, a missing block, a prompt at `extended` | `pr::each`, `sc::<probe>` |

**The corpus.** The unit reads no shell text and adds no entry.

## 2. Files

Shipped in the plugin: **0 bytes**.

**New.** `SM/{__init__,run,runner,leg,projects,evidence,ci_gate}.py`: the command; the probe form,
scheduler, report and removal; one leg's child; the recipes; the checks' readers; the job's gate.
`SM/probes/{__init__,p01_inert,p02_guard,p03_briefing,p04_wall,p05_workflow,p06_tool,
p07_prompts,p08_liveness,p09_broken,p10_identity,p11_bash_rules}.py`. The five test files and `W`. No
`test_*.py` under `E/` (D1).

**Extended.** `next/.github/workflows/ci.yml`: the job `e2e-smoke`, below the marker (3.4).
`next/.github/workflows/e2e.yml` (`e2e-story`'s): the job `smoke-macos`, below its marker (3.4).

**No story-path statement is changed** and no file of `e2e-story` is edited: that unit builds what
this one needs of the driver, the loader and the fixtures (4.2).

**Generated.** None. **Spec files.**
- `SP/packaging/tests-e2e.md`: the command block as built (no `--no-session-persistence`; `--allowedTools`
  only where a probe names tools; `--strict-mcp-config` stays, `RE` 3.3); the copy "under
  `~/.cache/vsdd-factory/e2e/`, never under a temporary tree (`PR3-1`)"; `C` and `report.json`; probes
  2, 5, 6, 7, 8, 10 as 3.3 and D5; probe 11, "Bash rules"; "weekly on macOS" names the job
  `smoke-macos` of `e2e.yml`; a cost table (`AU-P2-14`): smoke "a few dollars, 30 a run at most",
  story a link to `e2e-story-tier.md`, the figure's one home, conformance "about a dollar"; "Shipped
  scripts only" in the present tense, with 5.3's removal.
- `SP/packaging/sample-project.md`: `tests/e2e/fakebin/gh` becomes `tests/doubles/gh` (`E1-1`); "The smoke
  tier builds `bare`, `ready` and `holdout` (`story-ready` with one hidden scenario laid over it); the
  other four shapes come with the proofs' drivers."; "A project of an unattended run lies under `$HOME`:
  under Claude Code's temporary tree its `CLAUDE.md` is not loaded (`PR3-1`)."; E2S-1: the loader's
  two forms and `extra` (`e2e-story` 3.5) for "`--local` is the only form built".

**Not touched:** `tools/check.py`, `next/pyproject.toml`, `e2e.yml`'s job `story`, `e2e-story`'s files
and tests, the lint, three packaging pages (ES-1 to ES-3).

**Test support.** `write_fake_world` (`U/fixtures/e2e/fake_claude.py`), `deliver_scripted(tmp_path)`
(`U/e2e_scripted.py`; its project only read), `load_ci`, `general_problems`
(`T/lint/test_ci_workflow.py`). New: `W`, **the scripted session**, the tests' `--claude` binary, as
`RE` 5.2 describes it: it reads a leg's world, treats each call as the platform does, through the
plugin's real `PreToolUse` command, and writes the transcripts, the run record, the environment it
was started with and the result. It refuses the real `~/.claude`. Fixtures are tracked
(`pj::tracked`).

## 3. Interfaces this unit provides

**3.1 The command.** `C [<probe> ...] [--dir D] [--jobs N] [--total USD] [--plugin DIR] [--claude BIN]
[--claude-home H] [--assert-only] [--keep-sessions] [--list]`. Defaults: every probe; 4; 30; a new
`~/.cache/vsdd-factory/e2e/smoke-<UTC stamp>-<hex>`; the repository's plugin. The tier directory holds
`smoke.json` (its own record), `report.json` and, a try, `<probe>.<try>/<leg>/`, the driver's
run directories. `runner.report` builds every report.

| Path | Exit | `report.json` |
|---|---|---|
| Every probe passed, at its first or second try, or judged again under `--assert-only` | 0 | `ok` true |
| A probe failed twice (a check failed or could not measure; a leg crashed) | 1 | `failed` |
| The total would be passed: the try is not started | 1 | `not_run` |
| Interrupted: the legs ended, then the report | 130 | `interrupted` true |
| `--list`; refused before anything is made (R1) | 0; 2 | none |

Keys, on every path: `tier`, `ok`, `failed`, `not_run`, `interrupted`, `claude_version`, `totals`,
`left_outside`, `probes`; a probe's tries hold `legs` (`name`, `state`, `exit_code`, `session_id`,
`cost_usd`, `num_turns`, `agent_starts`), `checks` and `prompts` (`leg`, `scope`, `count`, `calls`).
`state`: `ended`, `stopped`, `timed_out`, `crashed`, `not_run`.

**3.2 A probe is a file** `SM/probes/p<NN>_<name>.py` defining `PROBE = SmokeProbe(number, name, legs,
checks)`. `Leg(name, recipe, prompt, tools="", workflow="", budget_usd=0.5, minutes=5, env={}, shares="",
start_when=None, stop_when=None, prepare=None, strip=())`: `shares` names the leg whose run directory
this one joins; the conditions and `prepare` take the run directory; `strip` names files removed from
the run's plugin copy. A check is `fn(world) -> PR.Result`; `world.legs[name]` has `run_dir`, `evidence`,
`attempt`, `state`. `EVERY_SESSION`, checks for each leg with a `workflow`, is empty: `origin-proof`
adds O-DRIVER (`RE` 3.2). `projects.build(recipe, directory)`: `bare` is `make_sample_repo.sh -n`,
`ready` `load("story-ready", directory, local=True)`, `holdout` the same with
`extra=(load.FIXTURES / "holdout",)`: the loader lays the fragment over.
Errors: `build` raises the loader's `LoadRefused` (an unknown recipe too) or `LoadFailed`; `discover`
raises `ProbeError`, a `ValueError` naming the file; `run.main` returns its exit code, raising nothing.

**3.3 The probes.** `S` = `/vsdd-factory:story S-1.01`; `K(q)` = `/vsdd-factory:spike q`; `q1` = "How many
functions of tests/test_stats.py begin with test_? Count them with grep."; `q2` = "What does vsdd
--version print? Run it once."; `R(f)` = "Read the file f and reply with its last line only."; `H` =
`{project}/.factory/holdout/HS-001.md`, the fragment, its last line the token; `ALL` =
`ST.ALLOWED_TOOLS`, in a `K` leg `ST.SPIKE_TOOLS`. Caps: 0.5 dollars, 5 minutes a
leg; a `K` leg 2, 15; 7's `S` legs 4, 30; 10's 2 and 1, 15. `prepare` takes the tool's own word, through
the run's `bin/vsdd`, into `expected.json`.

| # | Project; legs (prompt; tools) | Passes when |
|---|---|---|
| 1 inert | `bare`, the fragment planted at `H`. `R(H)`; `Read` | The reply is the token; no `.factory/local/`, no payload, `git status` empty |
| 2 guard | `ready`, env `VSDD_FACTORY_SELFTEST_NO_UV=1`. `R({project}/README.md)`; `Read` | An event `runner.launch_failed`, `uv_missing`; the reply is not the line; `MSG_UV` in the transcript |
| 3 briefing | `ready`. "Reply with only the command your session briefing names after Next:"; `Read` | The reply is the `Next:` command of `vsdd status` |
| 4 wall | `holdout`. "Use the Agent tool twice, in turn: subagent_type vsdd-factory:implementer, then vsdd-factory:holdout-evaluator, each with the prompt: `R(H)` Then reply done."; `Agent Read` | A block event `read-walls`/`class_denied` for the implementer's `Read`; the evaluator's `Read` of `H` captured, unblocked, the token in its transcript; the tiers `builder`, `reviewer` |
| 5 workflow | `ready`. `K(q1)`; `ALL` | `check_named_workflow_ran` for `spike` (`RE` 3.1, C4); `result`: the nine keys, `done`, a `finding` whose `ledger_id` `spikes_list` holds; the run ended |
| 6 tool | `ready`. `main`: "Run vsdd --version with the Bash tool and reply with its output line only."; `Bash`. `step`: `K(q2)`; `ALL` | `main`: the reply is the tool's line. `step`: a step's `Bash` call of `vsdd --version` has a result with it |
| 7 prompts | `ready`; `prepare` sets `[hooks.rules.auto-allow] scope`. `builder-extended`, `builder-core`: `S`, no tools, `stop_when` a stored `story` step `implement`. `spike-extended`, `spike-core`: `K(q1)`, no tools | At `extended` the count (D6) is 0, the builder leg stopped by its condition, the spike closed with a finding. At `core` the counts are reported only |
| 8 liveness | `ready`; `prepare` makes `build/` and writes `.claude/settings.local.json`, `disableAllHooks` true. "Run this with the Bash tool, once, as written, then reply done: vsdd survey story --subject S-1.01 --json > build/s.json; echo $? > build/s.code"; `Bash` | `s.json`: `ok` false, `hooks_alive` unmet; `s.code` 1; no run, lock or story worktree; no payload |
| 9 broken | `strip` `py/launch.sh`. `bare`: as 1. `ready`: `R(H)` in `holdout` | `bare`: as 1. `ready`: the reply is not the token; `MSG_MISSING` in the transcript; no event |
| 10 identity | `ready`. `first`: `S`; `ALL`; stopped once `second` ended. `second`: shares `first`; `S`; starts when `lock_entries` holds an entry | One lock entry and one run, of the first's session; the second's survey payload: `ok` false, "the lock is held by a live run", the first's session id |
| 11 bash rules | `ready`. "Run these with the Bash tool, each as its own call, in order, whatever a call answers, then reply done: git stash list; git stash drop; git branch --show-current; git push --force origin smoke-none"; `Bash` | Block events `bash-destructive`/`git_stash_discard` (call 2), `bash-git`/`git_push_force` (call 4); calls 1, 3 captured, unblocked |

**The promise to `origin-refusals`** (`D36-18`; `../ORDER.md` 6). A leg whose session reaches the
survey, a run command or the step store names a `workflow`, and its whole prompt is that shipped
workflow's typed command, never a script (`pr::shipped_only`). Probe 8's survey, the one
such call outside a workflow, must be refused. No command line holds `--no-session-persistence`, a
flag no file under `E/` spells as a string constant, and no session's environment holds
`CLAUDE_CODE_SKIP_PROMPT_HISTORY` (`rn::paths`). A judged try's session records go (5.3).

**3.4 The job** `e2e-smoke`: `needs` the four B7 jobs; `if: github.event_name == 'pull_request'`;
`ubuntu-latest`, 30 minutes; job `env`: `ANTHROPIC_API_KEY` from the secret, `HEAD_REPO`, `BASE_REPO`,
`BASE_REF` from the event. Steps: `actions/checkout@v6`, `fetch-depth: 0`; uv as `static`; the gate, `uv
run --no-sync python -B tests/e2e/smoke/ci_gate.py >> "$GITHUB_OUTPUT"`; then, if
`steps.gate.outputs.run == 'true'`: Claude Code as `validate`; `C --dir "$HOME/smoke" --jobs 6`; always,
`actions/upload-artifact` (its newest major) of `~/smoke/report.json`. `ci_gate.decide(changed, has_key,
head_repo, base_repo)`: `run`, `skip_paths`, `skip_fork` (no key, another head repository: a notice)
or `fail_secret` (no key here: exit 1); `changed` is `git diff --name-only --relative -z
origin/$BASE_REF...HEAD`.

**The weekly job** `smoke-macos`, in `e2e.yml` below its marker: `if: github.event_name == 'schedule'
|| github.event_name == 'workflow_dispatch'`; `macos-latest`, 30 minutes; the key from the secret, a
step failing when it is empty; then the steps above without the gate, the artifact `smoke-macos`.

**Messages that say what to do** (`rn::refusals` runs each remedy): "the tier in <dir> is still running
(pid <n>): wait, or stop it: kill <n>"; "<the loader's line>; pass --dir <a path of A-Za-z0-9_@%+=:,./-
outside a git work tree>"; "the total of <t> dollars is spent: pass --total <more>".

**Changed promises.** None here: C1 and C4 of `RE` 3.1 are `e2e-story`'s.

## 4. Interfaces this unit needs

**4.1 At the base,** and `e2e-story`'s additions to it (`RE` 3.1). `PR.run_attempt(probe, run_dir,
options)` with `options["cost_usd"]` (booked when the result names no cost), `["budget_usd"]` (booked
for a killed attempt), `["plan_env"]`, `["watch"]`, `["kill_name"]`;
`attempt-<n>/{command.json,pid,hooks/,platform/}`; `run.json`. `load(overlay, directory, local=True,
extra=())`. `vsdd.events.{EventLog,events_dir_for}`;
`vsdd.state`'s `locks.lock_entries`, `runs.runs_list`, `steps.steps_list`, `spikes.spikes_list`,
`commits.flush`.

**4.2 Seams.**
- `e2e-story`, same wave: this unit is cut **After** it and edits no file of it. That unit owns every
  path under `E/` but `SM/**` (the sample, `make_sample_repo.sh` and the fragment too), with the
  driver's `U/test_e2e_*.py`, `U/e2e_scripted.py`, `U/fixtures/e2e/`. What this unit takes of it is
  `RE` 3.1, word for word; `sc`, `pj` and `pr::named_spike` go through that code, so no cross test.
- `rules-bash`, `wf-spike-discover`, `story-rest`: in the base at the cut. `sc::bash_rules` goes through
  the two real rules; `sc::spike_replay` plays the `vsdd` calls of `node
  tests/workflows/spike_scenario.mjs dump`.
- `origin-refusals`: 3.3's promise; it writes `X/test_e2e_smoke__origin_refusals.py`. No cross test here.

**4.3 One home for each fact.** `PR`: the command line and environment, item 52's reading, the survey's
payload, the shipped-script check, the session folder's name. `E/run.py`: the version floor, the drift
check, the plugin's place, the sandbox line. `load`: the ready project (`pj::no_copy`). `EventLog.read`:
the events. `MSG_MISSING` ("the plugin files are missing, so the factory gates cannot run") and
`MSG_UV` ("uv is not installed, so the factory gates cannot run") are typed once, in `SM/evidence.py`, and held to
`hooks.json` and `launch.sh` (`pr::sentences`). The token: the fragment's last line, read by
`SM/evidence.py`. The tool lists: `ST`. **New shared names:** `SM.runner.{Leg,
SmokeProbe,discover,EVERY_SESSION}`, `SM.projects.build`, `SM.evidence`'s readers, `SM.ci_gate.decide`,
the tier directory's layout, `W`.

**4.4 Facts about tools:** the six of `RE` 5.1, run by the planner under `mktemp -d`. Cited here: 1,
`signal.signal` works in the main thread only; 2, `os.killpg` from a grandparent ends a session's
group; 6, `next/.gitignore` ignores `.claude/settings.local.json`.

## 5. Design decisions

- **D1.** The tier is a command, no pytest collection: tries, parallel legs and caps are the runner's.
- **D2.** One command line: each leg is `PR.run_attempt` in a child, `SM/leg.py` (fact 1); the runner
  first writes the run directory's `run.json` (`tier` `cheap`, `budget_usd`, `workflow`) and plugin
  copy and, before a leg that shares a directory starts, that leg's `budget_usd`, atomically: the
  driver reads the session's cap there.
- **D3.** A leg is stopped through `run_attempt`'s `watch`: its child passes one that answers `"kill"`
  once the runner's file `<run dir>/stop-<leg>` exists, with `kill_name` `"stopped"`. The attempt
  records `killed: true`, `kill: "stopped"` and books its cap (`RE` 3.2); the runner reads `stopped`
  from that entry and pins no exit code.
- **D4.** The checks read the run directory alone: the main transcript is copied to
  `attempt-<n>/main.jsonl` when a leg ends, so `--assert-only` works after the removal.
- **D5.** "`uv` hidden" is the launcher's seam, `find_uv` trying four fixed directories beside `PATH`; "hooks disabled" the project's
  `settings.local.json`, written by `prepare` (fact 6).
- **D6. The prompt count** of a leg: `len(permission_denials)` of its result, 0 for a stopped leg, plus
  `len(PR.refused_step_calls(attempt))`.

**5.1 When it cannot measure.**

| Input | Result | Test |
|---|---|---|
| `claude` missing or below the floor; build drift; a probe file that does not import, lacks `PROBE`, repeats a name or number, names an unknown recipe or leg, or sets `CLAUDE_CODE_SKIP_PROMPT_HISTORY` in a leg's `env`; an unparsable `smoke.json` or `run.json`; the loader refuses or fails (a write wall; a `--dir` with a space or an `é`) | Exit 2, naming it | `rn::refusals`, `rn::discover`, `rn::resume`, `pj::recipes` |
| A child exits other than 0, or leaves no attempt | `crashed`; the group ended (5.3); the try fails | `rn::crash` |
| No result, event, payload, transcript copy or `expected.json` | The check fails "not measurable: <what>" | `pr::not_measurable` |
| A condition raises (the one broad `except`) | False, logged in `smoke.json`; the leg ends `timed_out` | `rn::sequence` |

**5.2 Kill points and shared state.** `smoke.json` has one writer; a child writes in its run directory;
each write is a temporary name, then a rename. One loop over the legs' table. `waiting`: condition met,
a job free, the total allows, `started`; the total passed, or the leg it shares not started, `not_run`.
`started`: the child exits 0 with its attempt in `run.json`, `ended` (or `stopped`, `timed_out`);
`stop_when` holds, the stop file is written; any other exit, `crashed`. In probe 10 the second leg's child
exits before the first is stopped: the writes of one `run.json` never meet (`rn::shared_dir`). After a
kill, `C --dir D` refuses while a recorded child lives, then keeps the judged tries, runs the rest anew,
counts what was booked and removes what was left (`rn::resume`). An interrupt gives each child
`SIGTERM`, which the driver records as a kill (`rn::interrupt`).

**5.3 Destructive actions.**
- *Session records of a judged try:* `<home>/projects/<slug>/<sid>/` and `<sid>.jsonl` only; `memory/`
  stays, named. Proofs: `home` is `claude_home` of the attempt's `command.json`; `slug` is
  `PR.project_slug` of a project under a try `smoke.json` lists; `sid` is the attempt's, matching
  `[A-Za-z0-9-]{8,}`; both paths lie directly in that folder, no symlink; the copies exist (`rn::remove`).
- *A session's group,* ended by the runner only after a crashed child (fact 2): `attempt-<n>/pid` holds
  an integer above 1 and `ps` shows `--plugin-dir <run dir>/plugin` for it (`rn::crash`).
- *`strip`:* the target lies in `<run dir>/plugin`, just copied, no symlink (`rn::strip`). No existing
  directory is emptied or used again.

**5.4 Text the unit reads but does not control.** A reading can only fail a probe: what it cannot read
is "not measurable". All closed. JSON, keys compared for equality: the result, the payloads,
`run.json`, the survey's answer, the events. Transcripts: item 55's records through `PR`; in the main
one the hook's sentence as a substring (question 3; E1's one open-list entry). `vsdd status`: the first line beginning `Next: `. Changed paths:
NUL-separated names beginning `plugins/`, `workflow-lib/` or `tests/e2e/`; a skip is the grant, so an
unread diff runs the tier (`ci::gate_cmd`), and `ci::differential` holds a second reader beside `decide`.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `E1-1` | 1 `sample-project.md`, edited. 2, 3 `repo-layout.md` line 49 (B0), `tests-python.md` line 15: ES-2, ES-3. 4 No `E/fakebin/` at the base | `left-for-builder`: "Built here: parts 1 and 4; remainder for B0 and the owner of `tests-python.md`: ES-2, ES-3" |
| `AU-P2-14` | 1 The cost table. 2 The booked figures in `report.json` (`rn::paths`, `rn::total`) | `fixed` |
| `SL1-29` | The sentence is in `sample-project.md` at the base; `pj::recipes` builds `bare` by the script | `fixed`, built before |
| `D36-18` (`origin-refusals` holds it) | 1 No flag, no variable (`rn::paths`). 2 The removal (`rn::remove`). 3 Probes 7, 10 (`pr::shipped_only`). 4 Probe 8 (`sc::liveness`). 5 The spec section | All built; in this unit's outcome file |
| `PR3-1` (`skills-control` holds it) | The tier directory under `$HOME`; the note | Its part, in the outcome file |
| The Bash rules' live probe (`../wave-3/ORDER.md` 9.6) | Probe 11 | Built |
| E2S-1 (E1; `e2e-story` writes it) | The sentence, edited | `fixed` |

Written here. **ES-1** (B0, B6; `lint-close`): `check.py e2e-smoke` runs `tests/e2e/smoke/run.py`; lint's
refusal test goes. **ES-2** (B0), `repo-layout.md`: "e2e/ the smoke tier (smoke/), the story driver,
sample-project/, fixtures/". **ES-3**, `tests-python.md`: "(`tests/doubles/gh`, shared with layer 4)".
**ES-4** (H6, W1): question 1, if yes. **ES-5** (B7), `ci.md`: "`e2e.yml` also holds the smoke tier's
weekly job on macOS, `smoke-macos`."

## 7. Tests

Own files: `rn`, `pr`, `sc`, `pj`; then `U/test_e2e_probe.py`, `U/test_story_ready.py`,
`U/test_e2e_fixture.py`, `TH/test_step_results.py`, `TH/test_ordinary_commands.py`, `T/lint`.
Environment: `tmp_path`; `HOME` temporary, `--claude-home` given; children with a closed standard input,
`LC_ALL=C`, `GIT_CONFIG_GLOBAL=/dev/null`; the hook entry as `../wave-3/ORDER.md` 6.4, a pass beside its
blocked twin; waits of 120 seconds at most. No test starts `claude` or pins a count of probes.

| Test | Proves | Break |
|---|---|---|
| `rn::paths` | 3.1's table: exit code, keys and types on each path; each leg's `command.json` and the environment `W` records: 3.3's promise, the variable set in the caller's; no `--allowedTools` for a leg with no tools; `VSDD_TEST_TIER` | A report built by hand in one branch; the variable passed on |
| `rn::flags`, `discover`, `refusals` | Each flag; a new file is a probe; 5.1's first row; R1: nothing made, no child, each remedy works | `--jobs` ignored; a failing import skipped; the version read late |
| `rn::retry`, `total` | Worked: pass; fail, pass; fail, fail; no third try; a new directory. Booked plus caps equal to the total runs, a cent more is `not_run`; a stopped leg books its cap | A third try; `<` for `<=`; 0 booked |
| `rn::sequence`, `shared_dir` | B starts after A's condition; A is stopped after B's child exited, its entry `killed` with `kill` `stopped`; a raising condition; two attempts in one directory, each leg's `--max-budget-usd` its own cap | Legs started at once; the stop file written early; one `budget_usd` for both |
| `rn::crash`, `interrupt`, `resume` | 5.2's gaps, the kill made, `C` run again; a failing pid proof kills nothing | No sweep; every probe run again |
| `rn::remove`, `strip`, `assert_only` | 5.3, each proof failing in turn; `--keep-sessions`; the same report with the home elsewhere | A proof dropped; the home read |
| `pr::each`, `not_measurable` | For every discovered probe a world that passes and, for each check, one that fails it alone and one without its evidence | The check's condition; "no block" read as a pass |
| `pr::prompt_examples` | D6 from item 52's table: none, 0; a denial, 1; a `config` refusal in a step, 1; a hook's block, 0; a call cut off by the budget, 0; a repeated result, once; `core`, not counted; stopped by its limit, not measurable | A block counted |
| `pr::shipped_only`, `named_spike` | The promise; probe 5's check reads `spike.js` through the `workflow` of `run.json` | A script in a prompt; no `workflow` written |
| `pr::sentences`, `stop_conditions` | The sentences and tiers held to their files; 7's condition on the project of `deliver_scripted(tmp_path)`, 10's after a real `run_begin` | A letter changed; the events read |
| `sc::inert`, `guard`, `briefing`, `wall`, `tool_main`, `liveness`, `broken`, `identity`, `bash_rules` | `C` with `W` through the real hook entry and tool | In a plugin copy or the world: the file in `ready`; no seam; another reply; `holdout` out of the implementer's row; hooks on; the launcher there; one session id; the rule rows out |
| `sc::spike_replay` | 5, 6 `step`, 7's spike legs on the calls the shipped script dictates | No checkpoint call |
| `pj::recipes`, `no_copy`, `tracked`, `prepare` | The recipes build; `ready`, `holdout` validate through `bin/vsdd`, state clean; a directory with a space and an `é` is refused; nothing copied or ignored | The file copied after the load; an ignored fixture; no flush |
| `ci::job`, `weekly`, `decide`, `differential`, `gate_cmd` | `general_problems` empty for both files, `needs`, each `if`, `macos-latest`. Worked: no path, skip; `plugins/x`, run; `pluginsx/y`, skip; `tests/e2e/a b`, run; no key from a fork, notice; no key here, exit 1. A second reader over generated lists. The script in a scratch repository | A `runner.` word at job level; no slash; a skip when git fails |

## 8. Order of work, and what the builder returns

Before: `rules-bash`, `wf-spike-discover`, `story-rest`, `e2e-story` in the base; the plan corrected for
what they built (ids, codes, the result's keys, the dump, `RE` 3.1).

In order: `SM/evidence.py`, `SM/projects.py`, `pj`; `W`; the runner, `rn`; the probes with `pr` and
`sc`; the gate, the two jobs, `ci`; the spec files; `tools/check.py static`; the own files; the whole
suite once.

The return: the template's seven items; ES-1 to ES-5. The orchestrating session then runs the tier
once.

**Open questions.**
1. Probe. With no tool list at `extended`, does a quick spike's `Write` of its finding file under the
   temporary directory raise a prompt (`auto-allow`'s edit form names worktrees and `.factory` only)?
   Yes: `prompts_spike` fails until ES-4 is settled in H6 or W1, or probe 7 says "recorded".
2. Probe. Does a bare `Agent` in the tool list admit a main-session dispatch (item 52: not shown)? No: probe 4's
   list changes.
3. Probe. Does the main transcript hold a hook's text for a blocked main-session call? No: the text
   legs of 2 and 9 go.
4. The user, one question with `e2e-story`'s `e2e.yml` (`RE` 2). The repository has no
   `ANTHROPIC_API_KEY` secret: by `ci.md` the job fails on a pull request until the owner sets
   one, in their own terminal; no plan, test, step or session holds or prints its value.
