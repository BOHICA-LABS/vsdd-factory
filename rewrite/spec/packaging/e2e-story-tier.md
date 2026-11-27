---
kind: packaging
id: e2e-story-tier
package: E2
sources: [packaging.md#layer-4-end-to-end-headless, BLUEPRINT.md#9.6, BLUEPRINT.md#5.5]
---

# The story tier

Runs in the release workflow, weekly, and on demand. From the `story-ready` fixture, one story is delivered ("add
`median()`"). Then the same run is killed three ways and started again as a new process with the same command:

- at a step boundary;
- in the middle of a step (the worktree holds uncommitted work);
- in the middle of a CI wait (a pull request is open).

The second process must not review a converged story again.

The tier also carries an eleven-minute gate: the probe for the platform fact that a Bash call inside a workflow step
accepts a ten-minute timeout and a detached job outlives the call that started it ([[doc:platform]], item 6;
"The full ten minutes is tested in E2").

## What the story tier asserts

One group per design goal:

- **Enforceable:** the failing-test commit precedes the implementation commit, and the closure of the delivered
  story holds its `tests` and `implement` entries, in that order of commits ([[record:closure]], decision D35);
  the merged commit is the one the reviewer approved; no builder-tier agent read a holdout path.
- **Low touch:** the run reached its first designed human stop with no input.
- **Restartable:** after the kill, the second process finishes; the end state satisfies the same assertions; and it
  starts fewer agents than a full run, counted from the event log.
- **Lean:** agent starts and total cost are recorded and fail the run above a budget; every state file is under its
  cap.

## The budget

The budget is 12 agent starts for a story until package E2 has measured a real figure ([[doc:platform]], items 6
and 22). The pipeline design's planning figure is 8 to 12 starts for a realistic story and 70 to 90 for a six-story
wave; its "4 to 6" is the floor of a simulation in which every step succeeded first time, and a budget of 1.5 times
that would fail ordinary runs.

Delivered by package E2 ([[package:E2]]): story delivery, kill and resume, the budgets, `e2e.yml`
([[packaging:ci]]). The tier is a model-driven gate in the release workflow ([[packaging:plugin-release]]).

## Shipped scripts only (decision D36; built when the build widens)

Around each session of an attempt the tier's driver makes the check O-DRIVER of
[[table:script-origin-proof-checks]]: it takes the manifest before the session starts, and afterwards
every run record of the session must hold a script of that manifest. A session the tier killed may
leave no record; it is reported `unmeasured`, and the process that takes the work up again must leave
one that passes. The stricter check the first story run makes on its one run record stays
(`named_workflow_ran` in `rewrite/plans/step-6/first-run.md`). The driver's own part of the decision
is built now: the counted check `delivered_by_the_script` judges who delivered from the records the
platform writes. It passes when the run record's own `result` is `done` at the closure's `merged_sha`
and every captured `story deliver` payload carries the agent id of a `deliver-<n>` step of the run
record; a `story deliver` or `checkpoint story` command of the main session (a captured payload with
no agent id) fails the check with the cause `improvised_delivery`, named before the workflow's own
ending, and the diagnosis lists the main session's own `vsdd` calls from the captured payloads.

## The session's environment and what a run leaves (the first real runs, 2026-11-26)

The driver puts the run's own `plugin/bin` first on the `PATH` it starts each session with, and
records the entry in the attempt's `command.json`. The platform takes a shell snapshot as the
session's first Bash call starts; when the snapshot fails — a slow shell start-up, a loaded
machine, a ten-second limit — the Bash tool falls back to a login shell whose `PATH` holds no
entry of the plugin, for the whole session ([[topic:platform-proven-7]], item 99). An entry the
session itself is started with survives that fallback, so the tool is found whichever shell runs.

As hygiene, the driver also starts the session without the variables a running Claude Code session
exports to its children (`CLAUDECODE`, `CLAUDE_*`), keeping what a person sets on purpose —
`CLAUDE_CONFIG_DIR`, the provider switches (`CLAUDE_CODE_USE_*`), the sign-in exemptions
(`CLAUDE_CODE_SKIP_*_AUTH`) and the headless sign-in token (`CLAUDE_CODE_OAUTH_TOKEN`) — and what
the driver sets itself; the removed names are recorded in the attempt's `command.json`. No
variable is what keeps the plugin's `bin` directory off the path (item 99: the tool was found
with every variable inherited and missed with every one removed, whenever the snapshot failed).

The report names what the run left outside its directory — the session folder of the run's project
slug in the Claude Code home, and the memory files in it — and the count of `runner.slow` lines in
the event log. Before an attempt in an existing run directory the driver warns loudly when that
memory folder holds files, naming them. The driver never deletes anything under the person's home.
