---
kind: packaging
id: tests-e2e
package: E1
sources: [packaging.md#layer-4-end-to-end-headless, BLUEPRINT.md#5.5]
---

# Test layer 4: end to end, headless

Each probe starts a real session, as the driver's command builder lays it
out:

```
claude -p "<prompt>" \
  --plugin-dir <the run's copy of plugins/vsdd-factory> \
  --permission-mode default \
  [--allowedTools <the leg's tools, when it names any>] \
  --disallowedTools <the platform's session tools> \
  --settings <the session settings, JSON> \
  --output-format json \
  --model <the tier's model> \
  --effort medium \
  --max-budget-usd <the leg's cap> \
  --setting-sources project,local --strict-mcp-config
```

It runs in a temporary copy of `tests/e2e/sample-project/` ([[packaging:sample-project]]) with a scenario overlay
from `tests/e2e/fixtures/` laid over by the loader. `--setting-sources project,local` keeps the developer's own plugins, hooks
and servers out of the run. Assertions are made on the exit code, the JSON result (`is_error`, cost, turns), files
on disk, the sample project's git log and the hook runner's event log. No assertion reads model prose, except for a
fixed token that a prompt asks for. The command names no `--no-session-persistence`, and no file under `tests/e2e/`
spells that flag or the variable `CLAUDE_CODE_SKIP_PROMPT_HISTORY` ([[table:script-origin-checks]]).

The `--disallowedTools` word names the platform's session tools, the seven that
`next/tests/e2e/probe.py::SESSION_TOOLS` holds: `ListAgents`, `SendMessage`, `RemoteTrigger`,
`CronCreate`, `CronDelete`, `CronList` and `ScheduleWakeup` (ORCH-491). A real test session reaches no other
session of the machine or of the account, schedules nothing and starts no remote work (ORCH-314); the
constant is the list's one home in code, and a later platform's new session tool is added there. What
was read of the platform's tool list is recorded in [[topic:platform-proven-9]].

The driver also passes `--settings` with the sandbox off (item 41 of [[topic:platform-proven-2]]) and the two
attribution keys empty (item 93 of [[topic:platform-proven-7]]), so that a commit a step writes carries no trailer
of the platform's.

A probe is a prompt, a fixture name, the allowed tools, a budget and a Python assertion over the result, the files,
the git log and the event log. Other subsystems add probes by adding files.

Results (cost, turns, agent starts per probe) are uploaded as a JSON artifact on every run. A probe that fails is
retried once; a second failure fails the job. The smoke tier is one command, `tests/e2e/smoke/run.py`, which builds
each probe's project, starts its sessions through the story driver's `run_attempt`, judges them, tries a failed probe
once more, caps the cost and reports. Its directory lies under `~/.cache/vsdd-factory/e2e/`, never under a temporary
tree: a project file under Claude Code's temporary tree is not loaded into a headless session ([[topic:platform-proven-9]],
`PR3-1`). It holds `smoke.json` (the tier's own record), `report.json` and, a try, `<probe>.<try>/<leg>/`, the
driver's run directories; `report.json` carries `tier`, `ok`, `failed`, `not_run`, `interrupted`, `claude_version`,
`totals`, `left_outside` and `probes`, and a probe's tries hold `legs`, `checks` and `prompts` — the prompt count
(D6): the session result's own permission denials plus the step refusals of item 52, a hook's block and a call cut
off by the budget among them not prompts at all. A judged try's session records go: the session's folder
`<home>/projects/*/<sid>/` and its `<sid>.jsonl`, found by the session id under one of the
project folders of the home and never by a folder name built here — the platform 2.1.336 names
such a folder with every character that is no letter or digit a `-`, `memory/` staying; what a
removal left is named in the report, and only that: the courteous sweep of a resume treats a recorded
session id whose records no project folder of the home holds as nothing to remove, and names it
nowhere (e2e-smoke-owed-C2-1).

All probes run on cheap models through `VSDD_TEST_TIER`, which `vsdd survey` turns into a tier override
([[doc:conventions]]).

## The tiers

**Smoke** (package E1) — runs on every pull request that touches `plugins/`, `workflow-lib/` or `tests/e2e/`, and
weekly on macOS as the job `smoke-macos` of `e2e.yml`:

1. Inert: in a project that is not initialised, a command the gates would block is allowed, and nothing is written.
2. Guard: with `uv` hidden, a tool call is blocked with the `uv` message.
3. Briefing: in an initialised fixture, the session can repeat the exact next command its briefing gave.
4. Wall: a builder-tier agent is blocked from a holdout file and a reviewer-tier agent reads it.
5. Workflow: the smallest workflow runs with `Workflow` allowed and returns its structured result.
6. Tool: `vsdd --version` runs from the main session and from a workflow step ([[command:version]]).
7. Prompts: in the default permission mode, with `[hooks.rules.auto-allow] scope = "extended"` and no pre-allowed
   tools, one builder step (it edits a file, runs one test by name, runs `ls` and `git status`, commits and runs its
   gate) and one experiment spike requested by a step raise no permission prompt; with `scope = "core"` the count is
   recorded, not asserted. The count over a whole wave is taken in the greenfield proof
   ([[packaging:proof-greenfield]]).
8. Liveness: with hooks disabled, `vsdd survey` refuses to start a run, because its call has no caller marker.
9. Inert with a broken install: with the launcher file removed, a guarded tool call in a project that is not
   initialised is allowed and prints nothing, and the same call in an initialised project is blocked with the
   reinstall message.
10. Caller identity: two sessions in one project; the first holds the run's lock, and the second's survey -- asked
    the way the story workflow's own clerk step asks it, on the path the walls grant -- is refused with the first as
    holder, its own marker read ([[topic:caller-identity]]).
11. Bash rules: `bash-destructive` blocks the discard of a stash, `bash-git` blocks a forced push, and the harmless
    calls between them are captured, unblocked (the live probe of the two rules).

**Story** (package E2, on demand, weekly and in the release workflow) — the story tier, with its kills, its
eleven-minute gate and its budgets: [[packaging:e2e-story-tier]].

The smoke tier's costs (finding `AU-P2-14`): a few dollars. The default total is sized for two tries of every
selected probe at its legs' caps -- 47 dollars for the eleven probes -- and `--total` overrides it. The story tier's
cost has one home, [[packaging:e2e-story-tier]]; the conformance tier's is about a dollar.

**Conformance** (built from the spike plugin; weekly, against the newest Claude Code) — tiny workflows that assert,
on the real platform, each row of the harness table ([[packaging:tests-workflows]]), plus the items not yet proven
([[packaging:packaging-assumptions]]) and the platform facts the design rests on (the hook sees and can block a
step's result; the decide event; the hook permit; the command rewrite that carries the caller marker). It also
records the model ID behind each alias (`fable`, `sonnet`, `opus`) and triggers the story tier when one has changed
since the last run.

Delivered by package E1: the sample project, fixtures, probe runner, the smoke probes and the `e2e-smoke` job
([[package:E1]]). Which tiers CI runs where is [[packaging:ci]].

Alternative considered: `claude plugin eval`, the platform's eval runner. It gives isolation and graders for free,
but it caps a run at one hour, hides project configuration from the run, and has not been tried with workflows. The
spike proved plain `claude -p --plugin-dir`, so that is the harness. Evals are a reasonable later addition for one
narrow question, whether each model-invocable skill triggers on the prompts it should, and are not part of 1.0.

## Team use (decision D33; built when the build widens)

The team proof adds one run to the story tier, with two sessions in two clones; its scenarios on the tool
alone are a Python suite ([[packaging:proof-team]]).

## Shipped scripts only (decision D36)

Not on the thin slice path. The two things below are built this way (ledger entry `D36-18`).

- The command line above carries no `--no-session-persistence`. The verdict reads the session folder and
  the driver's check reads the run records in it (O-VERDICT in [[table:script-origin-checks]], O-DRIVER
  in [[table:script-origin-proof-checks]]), and the platform documents that flag as not saving the
  session to disk. The driver removes a probe's session records once the probe has been judged.
- A smoke probe that reaches the survey, a run command or a stored step result starts a shipped
  workflow by its name: a step of an inline or toy script is refused there. Probe 7 takes its builder
  steps from the `story` workflow on the `story-ready` fixture, stopped by the driver once the
  implement step has returned, and its experiment from the `spike` workflow started by its command.
  Probe 10 starts the `story` workflow on the same fixture in two sessions, the second once the first
  holds the lock. Both legs ask the survey the way the workflow's own clerk step asks it (ORCH-313): one
  plain `vsdd survey` Bash call through the real hook, whose rewrite carries the caller marker, and the
  answer relayed as the clerk's own `StructuredOutput` call through the hook — the capture the plugin's
  own, so the checks read no key the platform does not write, and the refused survey's exit status is read
  from the `tool_result` matched to the survey call in any step transcript of the attempt: the call is
  found by its form (the words `vsdd survey story` with the story's subject, the relay's `-C <dir>`
  prefix and further flags such as `--wait 540` allowed), under whatever agent id the platform's record
  carries (ORCH-313). The second leg's prompt is the typed
  command, which the platform expands, its tools the story's list; the sentence that tells the session the
  briefing's running-story line is expected travels as the driver's system-prompt addition
  (`--append-system-prompt`), because the workflow's argument parser folds every trailing word of a prompt
  into the story subject. The second's survey is refused with the first as holder, and the driver then stops
  the first.
  Probe 8 is unchanged: with the hooks off its survey has no marker, and `hooks_alive` refuses.

Two more come with package P3 ([[packaging:proof-script-origin]]).

- One probe with nine legs runs where the story tier runs.
- The conformance tier gains the probes of the platform facts the rule rests on, on macOS and on
  Linux (O-FACTS).

## What the checking of this package carries with it

The tree checks of package E1, recorded with their takers (the plan's section 6):

- **ES-1** (B0, B6; taker `lint-close`): `check.py e2e-smoke` runs
  `tests/e2e/smoke/run.py`; lint's refusal test goes.
- **ES-2** (B0; taker `repo-layout.md`): `e2e/` is "the smoke tier (`smoke/`), the story driver,
  `sample-project/`, `fixtures/`".
- **ES-3** (taker `tests-python.md`): the doubles line names `tests/doubles/gh`, shared with layer 4.
- **ES-4** (H6, W1; taker of the open question on probe 7): whether a quick spike's `Write` of its
  finding file under the temporary directory raises a prompt at `extended`, settled with the
  `auto-allow` scope's edit form.
- **ES-5** (B7; taker [[packaging:ci]]): `e2e.yml` also holds the smoke tier's weekly job on macOS,
  `smoke-macos`.
