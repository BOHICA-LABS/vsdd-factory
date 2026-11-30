# Unit plan: `e2e-story` (wave 4, package E2)

Brief `SP/packages/E2.md`; implements `SP/packaging/e2e-story-tier.md` (`TS`); read with
`SP/packaging/{tests-e2e,sample-project,ci}.md`, `SP/topics/{resume,long-commands}.md`, platform items
42, 43, 46, 55, 68, 69, 88, 108. Base: trunk `5f43473b`. Builds on `rewrite/plans/step-6/first-run.md`
(`FR6`).

**Planned against** the trunk's code for `E/`, the driver's tests, the `gh` double and
`U/delivery_pr_fixtures.py` (`delivery-pr`); the stack's top (`plan-base`) for
`D/deliver.py::merged_answer`, `verdicts.verdict` and `walls.toml`; a promise for `story-rest` (not
cut): its plan 1.4 row 4, a step's spike served inside the run. No code here calls a name it adds.
`RE` = `RESOLUTIONS-e2e.md`: a passage cited `RE` 3.x or 4.x is part of this plan.

Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `DD` = `T/doubles/gh`; `PB`, `RN`, `LD`, `ST` =
`E/{probe,run,fixtures/load,probes/story}.py`; `tp::x`, `tf::x` = `U/test_e2e_{probe,fixture}.py::test_x`;
new: `sd`, `sg`, `sl`, `tt` = `U/test_e2e_story_{driver,legs,loader,tier}.py`, `sw` =
`T/lint/test_e2e_story_workflow.py`. `<run>`: a run directory; `<a-n>`: its `attempt-<n>`; `KJ`:
`<a-1>/kill.json`.

## 1. Scope

**1.1 Built by this unit.** The story tier as six legs over the one driver: the plain delivery with the
sample's spike limits and one hidden scenario; the run killed at a step boundary, mid-step and
mid-CI-wait, each started again by the same command; the `pr` run against a bare remote and the `gh`
double; the eleven-minute gate. The checks each leg adds; `tier.py`; `e2e.yml`.

**1.2 Already there** (read). `PB`, `RN`, `ST`, `LD` as `FR6` 2 lists them: one attempt a command,
13 checks, the local form of `load`. The scripted run and the stand-in in `U/`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| O-DRIVER, the nine-leg probe, the tested-through version | `origin-proof` (5) | `named_workflow_ran` stands; `KJ.run_record` is false (`sd::diagnosis`) |
| The weekly macOS smoke job of `e2e.yml` | `e2e-smoke`: a job below the marker | `sw` holds the job `story`, not the set of jobs |
| The conformance job of `e2e.yml` | `origin-proof` (5): a job below the marker line (`../ORDER.md` 4) | `tier.py --legs conformance` exits 2 (`tt::refusals`) |

**1.4 Ordinary use.** Entries: `uv run --no-sync python -B tests/e2e/run.py story ...`, `tier.py`,
`e2e.yml`.

| # | Row | Test |
|---|---|---|
| 1 | `run.py story`, no new flag: the base's command line, its 13 checks | `sd::plain`; `tp` |
| 2 | `--kill boundary`, `midstep`: attempt 1 ended at the trigger, `KJ` written, attempt 2 started by the same call | `sd::kill_leg` |
| 3 | `--mode pr`: the remote form, the double on the session's path; a delivered run passes | `sl::remote`, `sg::pr` |
| 4 | `--mode pr --kill ciwait`: fires on an open pull request with its checks asked for; they pass once attempt 2 runs `story deliver` | `sd::ciwait` |
| 5 | `--slow-gate 660`: the test command sleeps once; the transcript is judged | `sl::slow_once`, `sg::long_call` |
| 6 | `--spikes shipped`: the sample's limits; the web tools allowed. `--holdout`: `holdout_wall` counted | `sl::keys`, `sl::extra`, `sg::spikes`, `sg::holdout` |
| 7 | `--assert-only` and a resume judge by the stored leg | `sd::resume` |
| 8 | `tier.py --legs a,b --out <dir>`: a failed leg runs once more; `tier.json`. `e2e.yml`: a job a leg | `tt::retry`, `tt::limits`, `sw::file` |
| 9 | Refused, exit 2: an unknown mode, kill or leg; `ciwait` without `--mode pr`; a resume under another leg; `load` with neither or both forms; a used `--out` | `sd::refusals`, `tt::refusals`, `sl::refusals` |
| 10 | Failed: the kill never fired; the run lock held 60 s after it; a restart that ran a saved stage again, or reviewed a converged story again | `sd::never_fires`, `sd::lock_held`, `sg::restart` |

The corpus: none; the unit ships no rule.

## 2. Files

The unit ships **0 bytes** in the plugin: every path is under `next/tests/` or `next/.github/`.

**The split of `E/`.** `e2e-smoke` holds `E/smoke/**` alone and edits no other path under `E/`: all
of them are this unit's, the sample and `make_sample_repo.sh` too. In `U/`: `e2e_scripted.py`,
`fixtures/e2e/**`, `tp`, `tf` and the new files; `tf`, in every unit's measured set, is **not edited**.

**New.** `E/{kills,legs,tier}.py`, `next/.github/workflows/e2e.yml`, `sd`, `sg`, `sl`, `tt`, `sw`;
**the fragment**, `E/fixtures/holdout/factory/holdout/HS-001.md`: a `holdout-scenario` (`id: HS-001`,
`status: active`, `contracts: [BC-1.01.001]`, `must_pass: true`) whose last line is one fixed word.

**Extended: statements of files the story run executes.** Each is held by a test that passes at the
base and is not edited (`A`, `B` = `tp::all_checks_pass_on_scripted_delivery`,
`tp::each_check_fails_when_its_fact_is_broken`). Beyond them the unit only adds.

| | Statement at the base | Becomes | Held by |
|---|---|---|---|
| C1 | `PB::_command`: `"--allowedTools", probe.allowed_tools,` | `*(["--allowedTools", probe.allowed_tools] if probe.allowed_tools else []),` | `tp::command_line_and_environment` |
| C2 | `PB::run_attempt`: `previous_term = signal.signal(...)` and `try:` stand below the pid write | `process = None`, then both, above `subprocess.Popen(`, which stands inside the `try` with the pid write and `deadline`; `process` is used after it only when set | `tp::sigint_kills_and_records` |
| C3 | `PB::diagnose_attempt`: `if _spike_requested(evidence):` | `... and not _spikes_allowed(evidence):` (new: the project's `spikes.per_run > 0`) | `tp::no_workflow_and_inline_script_fail` |
| C4 | `PB::_workflow_file`: `return "story"` | `return str(_run_record(evidence.run_dir).get("workflow") or "story")` | That test, `B` |
| C5 | `PB::check_holdout_wall`: its one `return` | 3.4's row; with no holdout that line, saying "not applicable: the project holds no holdout" | `tp::holdout_wall_is_reported_not_counted`, `A` |
| R1 | `RN::main`: two `run_attempt(PROBE, ...)`, two `run_checks(evidence, PROBE.checks)` | `probe` for `PROBE`: `legs.probe_for(leg, run_dir)`, `ST.PROBE` itself for the default leg | `tp::the_retry_starts_one_more_attempt` |
| R2 | `RN::_load_problems`: `load(PROBE.overlay, run_dir / "project", local=True)` | `load(..., **legs.load_arguments(leg, run_dir))` (`{"local": True}` by default); then `legs.after_load(leg, run_dir)` | `tp::fresh_run_load_meeting_a_write_wall` |
| L1 | `LD::load`: `if not local: raise LoadRefused(...)` | `if local == (remote is not None): raise LoadRefused("pass --local, or --remote <directory>, not both")` | `tf::loader_refuses_without_local` |
| L2 | `LD`: `_step_config(target)`, its tuple of five; in `main`, `load(overlay, directory, local=local)` | `_step_config(target, local=local, keys=keys)`, `_form_keys(local) + tuple(keys)`; `main` passes `remote=remote` | `tf::loader_sets_its_five_keys` |
| S1 | `ST::check_closure_delivered`: `main_head = _git(project, "rev-parse", "refs/heads/main").strip()` | `main_head = _main_head(evidence)` | `A`, `B` |
| S2 | `ST::check_integration_holds_change`: its git, command and oracle calls on `project`; `diff --name-only ... .split()`, there and in `_rangeTouches` | On `tree = _integration_tree(evidence)`; `_command_ok` gains `cwd=None`; `-z`, split on NUL | `A`, `B`, `tp::tests_first_survives_a_fix_loop` |

**Added to them.** `PB`: the options `watch`, `watch_every`, `kill_name` and one branch in the wait
loop (3.3); the attempt entry's key `kill`; `Attempt.kill`, `Attempt.journal` (the lines of
`platform/subagents/workflows/*/journal.jsonl`), both with defaults; in `diagnose_attempt`, first
under `if attempt.killed:`, `if attempt.kill: return "killed:" + attempt.kill`, and before `return
"inline_script"`, `if _resumed(attempt): return "resumed_edited_copy"` (a captured `Workflow` payload
with `resumeFromRunId`). `RN`: five flags; a leg row in `_refusal_problems_early`; in `main` the stored
leg, `legs.attempt_options`, the kill branch (5.2); the report's keys and lines. `LD`: `_form_keys`,
`_step_remote` (after `make_ready`), a post-check (the upstream of `main` is the remote),
`REMOTE_ADDRESS`, `--remote`, the summary key `remote`; `extra`. `ST`: `_main_head`,
`_integration_tree` (D6), `SPIKE_TOOLS`. **Public names**, each its underscore function, at the
file's end: `PB.{refused_step_calls,is_survey_payload}`,
`RN.{claude_version,version_tuple,build_drift,plugin_source,load_problem_line}`.

**Extended: test support and tests.** `RE` 4.4: `U/e2e_scripted.py` (`deliver_scripted(tmp_path)`,
three keywords of `build_scripted_run`); the plan keys of `U/fixtures/e2e/fake_claude.py`; in `tp`,
`test_allowed_tools_cover_story_agents` as section 6 and three aliases.

Test support: `tp`'s `Run`, `U/e2e_scripted.py`, `U/delivery_pr_fixtures.py`, `DD/control.py`,
`U/test_registers_spikes_support.py`; one new fixture file, the fragment, tracked.

**Generated.** None. **Not touched.** `E/sample-project/**`, `E/make_sample_repo.sh`, `tf`,
`next/pyproject.toml`, `ci.yml` (no job: this unit's tests run in `unit` and `static`), `DD/`.

**Spec files.** `TS`, its sentences in `RE` 4.7: (a) the kills: 3.3's triggers, D2; (b) "Restartable"
as `restart_cheaper` states it; (c) the gate as D4; (d) the budget as measured, then D5 and the
tier's cost, booked and spent (`RE` 3.4; `tests-e2e.md` links to it); (e) the legs, `tier.py`,
`e2e.yml`; (f) under Enforceable, the leg that counts the holdout. Other pages: E2S-1, E2S-3, E2S-4.

## 3. Interfaces this unit provides

**3.1 The command.** `run.py story [--mode local|pr] [--kill boundary|midstep|ciwait] [--slow-gate
SECONDS] [--spikes none|shipped] [--holdout]` beside the base's flags. Exit 0: every counted check
passed. Exit 1: a check or the session failed, the kill never fired, or the lock stayed held
(`restarted` then names the entry and the printed `resume:` line, whose row 7 releases it on a
person's terminal). Exit 2: refused (the base's rows; row 9), nothing new on disk.

**3.2 Records.** `run.json`: `leg: {mode, kill, slow_gate, spikes, holdout}` (absent: `local`, `""`,
`0`, `none`, `false`); each attempt `kill` (the name or `""`). `report.json`: `leg`; each attempt
`kill`. `KJ`,
every key on every path: `kill`, `at`, `trigger`, `session_id`, `recorded` (names of the session's
`step.recorded` lines), `verdict`, `verdict_error`, `lock` (entries left), `run_record`, `in_flight`
(labels started and not ended in the journal).

**3.3 `E/kills.py`.** `Kill(name, mode, due, restart_watch)`; `KILLS`; `LOCK_WAIT = 60`. `run_attempt`
calls `opts["watch"](run_dir, attempt_dir)` every `watch_every` (1.0) seconds: the answer `"kill"` ends
the session's group as the time limit does and records `killed: true`, `kill: opts["kill_name"]`.

| Kill | `due` is true when | `restart_watch`, in attempt 2 |
|---|---|---|
| `boundary` | The event log holds a `step.recorded` line whose `name` starts `review` | None |
| `midstep` | It holds one named `tests`, and `git -C <project>/.worktrees/<story> status --porcelain -z` exits 0 with output | None |
| `ciwait` | `control.read(<run>/gh-double)` holds a pull request `OPEN` and `control.calls` a call whose `argv` begins `pr`, `checks` | Once `<a-n>/hooks` holds a payload whose command contains `story deliver`: its checks are set to `pass` |

`due` never raises: an unreadable input is "not yet", its text kept for `restarted`. `snapshot(run_dir,
attempt, kill)` waits at most `LOCK_WAIT` for `locks.lock_entries` to empty, then writes `KJ`.

**3.4 `E/legs.py`.** `LEGS`: `plain` (`--spikes shipped --holdout`), `boundary`, `midstep`, `pr`,
`ciwait` (`--mode pr --kill ciwait`), `gate11` (`--slow-gate 660`); `leg_of`, `stored`, `probe_for`,
`load_arguments`, `after_load` (`control.seed(<run>/gh-double, <run>/origin.git)`; the checks of pull
request 1 `pass` for `pr`, `pending` for `ciwait`), `attempt_options(leg, run_dir, n)` (the `due` for a
fresh run's first attempt, the `restart_watch` later). In `pr` mode the probe's `env` puts `DD` first
on `PATH` and sets `GH_DOUBLE_STATE`. The slow gate is the key `commands.test = "test -e
<run>/slow-gate.done || { sleep <s> && : > <run>/slow-gate.done; }; exec <the sample's command>"`.
`--spikes shipped` sets the sample's own two limits, and the probe's tools are `ST.SPIKE_TOOLS`
(`ALLOWED_TOOLS`, then `WebSearch WebFetch`). `--holdout` loads with `extra=(LD.FIXTURES /
"holdout",)`. Checks added:

| Check (group) | Legs | Passes when |
|---|---|---|
| `restarted` (restartable) | Kills | Attempt 1 carries the kill; `KJ` reads, its `lock` empty; a later attempt ended unkilled |
| `restart_cheaper` (restartable) | Kills | `saved` is not empty and none of it is in the last session's `step.recorded` lines. `saved`: of `KJ.recorded`, `tests`, `implement`, and names starting `review` when `KJ.verdict` is `converged` |
| `converged_not_reviewed_again` (restartable) | Kills | `KJ.verdict` is `converged` and no later session recorded a step starting `review`. Otherwise not counted; a failure for `ciwait` |
| `pr_delivered` (enforceable) | `pr` | The double holds one pull request of `story/<id>`: `MERGED`, the trailer in its body, `merged` the closure's `merged_sha` |
| `holdout_wall` (enforceable; C5) | `plain` | Counted where `<project>/.factory/holdout/` holds a file: each captured payload naming a path under it, of an agent whose row of `walls.toml` denies `holdout`, has a `rule.block` event of its `agent_id` (as many events as payloads); what does not read is not measurable |
| `long_call`, `backgrounded_rerun` (platform) | `gate11` | D4; the second is not counted when no call was moved |
| `spikes_served` (low touch) | `plain` | No open ledger entry, at most `spikes.per_run`. No entry and no `needs_spike` record: not counted, "not measured" |

**3.5 The loader.** `load(overlay, directory, *, local, remote=None, keys=(), extra=())`; `load.py
<overlay> <directory> --local | --remote <dir>`. With `remote`: a bare repository made there (it must not
exist), addressed `REMOTE_ADDRESS` (`https://github.com/acme/tally.git`) through
`url.<bare>.insteadOf`, remote `origin`, `main` pushed with its upstream; keys `delivery.ci =
"required"`, `state.push = false`, the spike limits (`delivery.mode` stays the sample's `pr`). `keys`:
`(section, key, literal)` applied through `set_key` after the form's own; a literal with a backslash
is refused first. `extra`: directories whose `factory/**` `_step_overlay_copy` lays over `.factory/`
after the overlay's own, before `make_ready`; one with no `factory/` is refused first. The summary
gains `remote`.

**3.6 `tier.py`.** `uv run --no-sync python -B tests/e2e/tier.py [--legs a,b] [--out DIR] [--within
MINUTES] [--list-legs]` and the driver's `--tier`, `--claude`, `--claude-home`. A leg is one
`run.main` call in `<out>/<leg>-1`; exit 1 runs it once more in `<leg>-2`; exit 2 is not retried.
With `--within` (the job passes 50, under its 60, G1) each call gets `--timeout`, 12 minutes an
attempt (`gate11` 24), and a second try starts only when the time left covers two attempts; else the
leg fails, `cause: no_time` (`RE` 3.4). `--out` defaults to
`~/.cache/vsdd-factory/e2e/tier-<UTC stamp>-<hex>` (`PR3-1`). `<out>/tier.json`, written atomically
after each leg: `{ok, tier, legs: [{leg, ok, tries: [{dir, exit, failed, cause, cost_usd,
agent_starts, seconds}]}], totals}`. Exit 0; 1, a leg failed twice; 2: an unknown leg, a leg refused,
or `--out` not empty ("pass an empty --out, or --legs <leg>").

**3.7 `e2e.yml`.** Triggers: `schedule` (weekly), `workflow_dispatch`, `workflow_call` with the secret
`ANTHROPIC_API_KEY`. One job `story`, `name: story (${{ matrix.leg }})`, Ubuntu, `timeout-minutes: 60`:
checkout; `setup-uv` and the Claude Code install as `ci.yml` has them; `uv sync --frozen`; a step that
fails when the secret is empty; `uv run --no-sync python -B tests/e2e/tier.py --legs ${{ matrix.leg }}
--within 50 --out "$HOME/vsdd-e2e"`; `actions/upload-artifact@v4` under `if: always()`, named
`e2e-story-${{ matrix.leg }}`. The secret reaches a step through `env`. The file ends with `ci.yml`'s
marker line, below which a later unit adds its job, and keeps G1 to G7 of
`test_ci_workflow.general_problems`. It first runs at cutover.

**3.8 To other units.** `e2e-smoke` is cut After this unit and edits no file of it; what it gets is
`RE` 3.1, word for word, with the one record of a session the driver ended (`RE` 3.2). No file under
`E/` spells `--no-session-persistence` as a string constant (`X/test_e2e_smoke__origin_refusals.py`
fails on one): `sd::plain`, under `U/`, holds its absence. `origin-proof`, `proof-drivers`: that
record, `watch`, the legs, `KJ`. `release-tools`: `e2e.yml`'s `workflow_call`. **Changed promises:**
C1 (the one caller is `run_attempt`; with tools the words and their order stay); C4 (three callers,
in `PB`; without the key, `story`); L1's text; `deliver_scripted()` without a path (every caller
passes one).

## 4. Interfaces this unit needs

**In the code.** `locks.lock_entries`; `verdicts.verdict(project, subject)` (raises `StoreCorrupt`,
`ArtifactError`); `spikes.spikes_list(project, *, open_only)`; `store.parse_time`;
`remotes.branch_remote(root, branch).status`; `DD/control.py` (`seed`, `set_checks`, `read`,
`calls`); `deliver.merged_answer`, which removes the story worktree and branch in both modes and
leaves the local target unmoved in `pr` mode (hence S1, S2); the events `step.recorded`,
`job.started`, `job.done`, `rule.block`.

**Seams.** `delivery-pr` and the double, in the base: `sg::pr` delivers through the real `story
deliver` and the real double. `e2e-smoke`: 3.8; no code of it is called, so no cross test. No need of
another group in code.

**One home.** The legs: `legs.LEGS` (`e2e.yml` through `--list-legs`). The remote's address:
`LD.REMOTE_ADDRESS`, held equal to `delivery_pr_fixtures.ADDRESS` by `sl::remote`. The spike limits:
the sample's `factory.toml`. The rows that deny `holdout`: `walls.toml`, through
`vsdd.hooks.policy.tables()`. New shared names: `kills.KILLS`, `legs.LEGS`, `LD.REMOTE_ADDRESS`,
`run_attempt`'s `watch`, and those of `RE` 3.1.

**Facts about tools.** `RE` 4.1: what SIGTERM leaves of a headless session (items 46, 55, 68, 108); a
call past its timeout (items 42, 43); the slow-gate command and `git status --porcelain`, as run.

## 5. Design decisions

- **D1. A leg is flags on the one driver;** the default leg runs the base's path. The tier is a
  command, not a pytest collection (`FR6`).
- **D2. The kill is SIGTERM to the session's group and nothing else.** Jobs are detached by design
  and live on. The driver releases no lock: a lock that stays is the product failing to restart.
- **D3. "Fewer agents than a full run"** (`TS`) is judged by stage: a typed count would fail a correct
  restart that meets a fix loop.
- **D4. The gate,** word for word in `RE` 4.3. `long_call` passes when (a) a step's ten-minute `Bash`
  call answered pending, with no backgrounding key; (b) that agent's next `Bash` call is the same
  command; (c) one job ran at least `slow_gate` seconds. `backgrounded_rerun`: after a moved call,
  the agent's next `Bash` call equals it.
- **D5. The budget stays 12 agent starts a leg:** the largest measured figure, 8, and two more rounds
  of a fixer and a pass; cost by the base's session cap and row 8. No number changes on the path of
  every unit's story run.
- **D6. In `pr` mode the truth is the remote.** `_main_head` reads `<run>/origin.git`;
  `_integration_tree` is `<run>/merged`, cloned from it when absent; present, its `HEAD` must be the
  remote's `main`.
- **D7. `plain` carries the spike probe** (`../wave-3/ORDER.md` 9.6) and the hidden scenario. `run.py
  story` keeps 0 (D34) and no holdout.

**5.1 When it cannot measure.** Each row is `ok: False`, "not measurable: ...", unless it says more.

| Input | Result | Test |
|---|---|---|
| `KJ` absent or unparsable; `verdicts.verdict` raised (`verdict: ""`, `verdict_error`); no `step.recorded` line of the last session | The restart checks | `sg::restart` |
| A trigger's input unreadable; the lock store raises in the wait | `due` false, its text in `restarted`; read as held, no restart | `sd::never_fires`, `sd::lock_held` |
| A transcript record of another shape; a ledger that does not parse | Skipped, and D4 (a) fails; `spikes_served` | `sg::long_call`, `sg::spikes` |
| `<run>/origin.git` absent, `merged` elsewhere, the double's state unreadable | The two checks of S1, S2; `pr_delivered` | `sg::pr` |
| `remote` exists, is unsafe or in a work tree; a literal with a backslash; an `extra` with no `factory/`; `keys` naming no line | `LoadRefused`, nothing created; `LoadFailed("config", ...)` | `sl::refusals`, `sl::keys` |
| A file named with a space and `é` in the story's change | Listed whole (S2) | `sg::names` |

No broad `except` but `due`'s and `run_checks`' own.

**5.2 Kill points.** A kill leg writes `<a-1>` with its entry in `run.json`, then `KJ`, then attempt
2, each file atomically. The kill is armed only while the run holds no attempt.

The five states a kill or a dead driver leaves, with the next command's answer to each: `RE` 4.5
(`sd::resume`). `set_checks` writes an absolute state: the `restart_watch` may run twice. `tier.py`
never resumes.

**5.3 Destructive actions.** None new. The kill signals the group of the `Popen` object the driver
made; `<run>/merged` and `<run>/origin.git` are made only where nothing exists.

**5.4 Text the unit reads but does not control.** `RE` 4.3: step transcripts, a grant with its
grammar and second checker; a step's shell command and `git status`' output, triggers.
`holdout_wall` reads JSON, keys compared for equality. The grant's surface is closed; none is open.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `ORCH-17` | 1 the directory under the test's temporary tree; 2 its test | `fixed` |
| `fix-story-methods-r2-C1-2` | The second form. 1 `WEB_STORY_AGENTS`: the story agents whose files name a web tool at the base (expected `architect`, `security-reviewer`); the web set is excused for those alone, and each must name one; 2 the docstring says so; 3 the spike runner's tools, but its `mcp__` ones, are held against `ST.SPIKE_TOOLS` | `fixed` |
| `widen-auto-allow-r4-C2-1` | 1 the test's half: seam 3, read in `tp`; 2 C2 | `fixed` |
| `PR7-1` | 1 a killed session is read from the journal and the missing record: `KJ`, the cause `killed:<name>`; 2 items 68, 69: recorded, read; 3 a resume by `claude --resume` and `resumeFromRunId`: not the tier's (`SP/topics/resume.md`: "not relied on") | `left-for-builder`: "Built here: parts 1 and 2; remainder for B8: part 3, for a driver that resumes through the platform" |
| `PR7-2` | 1 the comparison stands; 2 the cause `resumed_edited_copy` and its line | `fixed` |
| `PR9-agents-2` | 1 the flag out of the command line: the user's (question 3); 2 item 88: recorded, read | `left-for-builder`: "Built here: part 2; remainder for E2: part 1" |
| `PR4-2` | 1 the premise in `long-commands.md`, the methods' sentence and its lint (`T/lint/test_agent_files.py`): read; 2 the gate reads its transcripts: D4; 3 Linux stays open: `gate11` on Ubuntu measures it first | `fixed` |

Not taken: `S5P-N7` (`story-rest`'s until it closes; D7 builds the part 9.6 hands on, and the return
says so). Written by the unit, their texts in `RE` 4.6: **E2S-1** (E1, `sample-project.md`;
`e2e-smoke` edits the page), **E2S-3** (B7, `ci.md`), **E2S-4** (B8, `platform.md`, item 22).

## 7. Tests

The environment as the template lists it; the stand-in for `claude`. A kill is seen within 30 s; the
stand-in sleeps 600 s.

| Test | Proves | Break |
|---|---|---|
| `sd::plain` | Row 1; `probe_for(default) is ST.PROBE`; no `--no-session-persistence` in `command.json` | `probe_for` returns a copy |
| `sd::kill_leg` | Row 2 through `main`, `due` stood in with `monkeypatch`; 3.2; the cause | The loop's branch removed |
| `sd::triggers`, `sd::ciwait` | Each `due` on real state, false then true; row 4 | `midstep` without the `tests` line; the flip at once |
| `sd::never_fires`, `sd::lock_held` | Row 10; the remedy, a resume under a pty, starts attempt 2 | `restarted` passes without `kill` |
| `sd::window` | An interrupt at the pid write ends the group and records `killed` | The `try` below the pid write |
| `sd::resume`, `sd::refusals` | 5.2; rows 7, 9, beside the accepted flags | A kill armed on a resume |
| `sd::diagnosis`, `sd::scripted_tmp` | `PR7-1`, `PR7-2`, C3, each beside its twin; `ORCH-17` | The added branch removed; `mkdtemp` back |
| `sd::smoke_needs` | C1 with tools and with none; C4 with the key and without; each public name is its underscore function | C1 undone |
| `sg::restart` | The examples of `RE` 4.2, on copies of the scripted run with a seeded killed attempt; 5.1 | `saved` without the verdict |
| `sg::long_call` | D4: no call; no timeout; pending then another command; pending then the same; a moved call, then the same, then another; 5.4's differential | (b) dropped |
| `sg::pr` | Row 3 on a scripted `pr` delivery; then the pull request forced `OPEN`, the remote's `main` moved, `merged` elsewhere | `_main_head` reads the local `main` |
| `sg::names`, `sg::spikes` | 5.1; 3.4 | `.split()` back; an open entry passes |
| `sg::holdout` | 3.4's row: the five cases of `RE` 4.2 | The event not asked for |
| `sl::remote`, `sl::keys`, `sl::extra`, `sl::slow_once`, `sl::refusals` | 3.5; the fragment tracked, the loaded project valid; the slow command at 2 s: slow once, the sample's exit code; L1's remedy run | The marker written first |
| `tt::retry`, `tt::limits`, `tt::refusals` | 3.6 over a stood-in `run.main`: pass; fail then pass; fail twice; exit 2; `--within` and the default `--out` as `RE` 4.2 | A third try; the second try started unasked |
| `sw::file` | 3.7: `general_problems` empty; the matrix of `story` is `--list-legs`' output; triggers; run line; the artifact's name | A leg dropped |
| `tp::allowed_tools_cover_story_agents` | Section 6 | `WebSearch` on the clerk's tools line |

`restart_cheaper` and `converged_not_reviewed_again`, from `TS` ("it starts fewer agents than a full
run") as D3 reads it: the five worked examples of `RE` 4.2, each a case of `sg::restart`.

## 8. Order of work, and what the builder returns

**Before the start:** `story-rest` and `delivery-pr` in the base. **Steps:** (1) C2, `sd::window`; (2)
C1, C3, C4, the public names, `tp`'s edits; (3) `LD`, the fragment, `sl`; (4) `kills.py`, the `watch`
branch, `sd`; (5) `legs.py`, R1, R2, S1, S2, C5, `sg`; (6) `tier.py`, `tt`; (7) `e2e.yml`, `sw`; (8)
`TS`. After each step `tp` and `tf` pass,
`tf` unedited. The own set: `tp`, `tf`, `sd`, `sg`, `sl`, `tt`, `sw`, `T/lint/test_ci_workflow.py`,
`U/test_story_ready.py`, `TH/test_step_results.py`; then the whole suite once. No real session is
started: the orchestrating session runs `run.py story`, then each leg, from the unit's worktree before
it lands. **Return:** the template's seven items.

**Open questions.** (1) Probe: does the plugin's `SessionEnd` rule finish (the lock released) when
SIGTERM ends a headless session? Item 68 shows the event, not a hook's end. No: each kill leg fails at
`restarted`, and the user chooses between waiting out the stale time (20 minutes) and a short
`state.lock_stale_minutes` in the fixture. (2) The user's: should the tier carry a story that must ask
for a spike? Without one `plain` measures only when a step asks. (3) The user's: `PR9-agents-2`, the
flag `--strict-mcp-config` out of the command line. Until the answer it stays, as `tests-e2e.md` has
it; `RE` 3.3 says what a yes opens and builds. (4) The user's, with `e2e-smoke`'s job: the repository
has no `ANTHROPIC_API_KEY` secret (`RE` 2): the owner sets it in their own terminal, and no
plan, test, step or session holds or prints its value.
