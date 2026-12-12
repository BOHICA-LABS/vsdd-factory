---
kind: packaging
id: e2e-story-tier
package: E2
sources: [packaging.md#layer-4-end-to-end-headless, BLUEPRINT.md#9.6, BLUEPRINT.md#5.5]
---

# The story tier

Runs in the release workflow, weekly, and on demand. From the `story-ready` fixture, one story is delivered ("add
`median()`"). Then the same run is killed three ways and started again as a new process with the same command:

- at a step boundary (the event log holds a `step.recorded` line whose step's name starts `review`);
- in the middle of a step (a `tests` step is recorded and the story worktree holds uncommitted work);
- in the middle of a CI wait (the `gh` double holds a pull request `OPEN` whose checks the run asked for).

The kill is SIGTERM to the session's process group and nothing else: the detached jobs live on by design, and the
driver releases no lock — a lock that stays held is the product failing to restart. The driver records the kill in
the run directory's `kill.json` — trigger, session id, the steps recorded before the kill, the story verdict, the
lock entries left, and the labels started and not ended in the journal — and starts the second attempt by the same
command. A session the tier killed may leave no record at all (item 68 of [[topic:platform-proven-5]]): the second process reads the journal and
the absence of a record, never a record's status.

The second process must not review a converged story again: `converged_not_reviewed_again` fails a leg whose
second session recorded a review step after the verdict had converged. In the `ciwait` leg the `--remote`-form
pull request's checks stay `pending` until the second attempt runs `story deliver`; the driver's restart watch
then sets them to `pass`, and so the wait ends.

The tier also carries an eleven-minute gate: the probe for the platform fact that a Bash call inside a workflow step
accepts a ten-minute timeout and a detached job outlives the call that started it ([[doc:platform]], item 6;
"The full ten minutes is tested in E2"). `long_call` passes when a step's ten-minute `Bash` call answered pending
(no backgrounding key), the agent's next `Bash` call was the same command, and one job ran at least `slow_gate`
seconds (`job.started` to `job.done`, detail `ok`); `backgrounded_rerun` holds for a call the platform moved to
the background, and is not counted in a run in which no call was moved. A run in which no call was moved says that
this was not measured.

## The legs

Six legs over the one driver, one leg the default: `plain` (the sample's own spike limits and one holdout
scenario laid over the fixture), `boundary`, `midstep`, `pr`, `ciwait`, `gate11` (the eleven-minute gate,
`--slow-gate 660`). `tests/e2e/tier.py` runs every leg a command, one retry a leg (`--within MINUTES` sizes the attempts and
starts a second try only when the time left covers two attempts. An attempt is 12 minutes, 24 for `gate11`
and 20 for the leg `team`, its own window; where the caller names a tier it is, for every leg but `team`,
the larger of that and the driver's own default for the tier; `--attempt-minutes` and
`--gate-attempt-minutes` set the caller's own. Where the caller names a tier or a flag and passes a
limit, a first try that failed, whose every attempt ended at its limit before the leg's point with no
run record of the platform, is not tried again: `timeout_before_point`). `e2e.yml` ([[packaging:ci]])
runs the tier as one job a leg, `story (<leg>)`, weekly, on dispatch, and
on `workflow_call` with the secret `ANTHROPIC_API_KEY`; each uploads its tier directory as `e2e-story-<leg>`.

## What the story tier asserts

One group per design goal:

- **Enforceable:** the failing-test commit precedes the implementation commit, and the closure of the delivered
  story holds its `tests` and `implement` entries, in that order of commits ([[record:closure]], decision D35);
  the merged commit is the one the reviewer approved; and — no builder-tier agent read a holdout path — counted in
  the leg `plain`, which lays one hidden scenario over the fixture: no captured call that the read-walls rule
  blocks — read as the hook wrote the capture, the capture's own placeholders (`{root}`, `{home}`, `{plugin}`)
  put back before a call is judged — of an agent the wall table denies `holdout` names a holdout path unless a
  `rule.block` event of the read-walls rule answers it. Only an agent the wall table denies `holdout` is judged at
  all: the row that allows the holdout (the holdout evaluator's, the product owner's) makes no hit whatever its
  call spells. A call whose working directory is gone (a walled agent's story worktree, which the delivery
  removes) is still judged, never dropped: a read-walls block event of the same agent id whose cwd and target or
  command equal the call's answers it, and otherwise the read-walls rule's own verdict over the restored call,
  which needs no directory (WR-e2e-story-C1-1: the lexical reading of the tool input, measured, judged a call
  whose verdict the rule acquitted, and is gone). Where the
  project holds a holdout and a walled agent made calls, a result with none judged is not measurable, failed and
  counted, never a pass; a run whose walled agents left no captured call of theirs answers the same — without one
  call of theirs the builder tier was not measured. The wall is measured by agent: every agent type of the run
  whose row denies `holdout` owes a judged call of its own, and a type without one is not measurable, named
  (widen-e2e-story-r3-C1-2). Every result says how many calls of walled agents were judged
  with their directory, how many without it, and how many could not be judged.
- **Low touch:** the run reached its first designed human stop with no input.
- **Restartable:** after the kill, the second process finishes; the end state satisfies the same assertions; and it
  starts fewer agents than a full run, counted by stage: of the steps recorded before the kill, `tests` and
  `implement` — and the review steps when the verdict had converged — are saved, and the second session records
  none of them again.
- **Lean:** agent starts and total cost are recorded and fail the run above a budget; every state file is under its
  cap.

## The budget

Measured on 43 runs: 6 agent starts (41 of 42 cheap runs, and the roster run), 8 with one fix loop; $0.39 to $0.69
a cheap run, $1.26 the roster run. The budget stays 12 agent starts for a story: the largest measured figure, 8,
and two more rounds of a fixer and a pass ([[doc:platform]], items 6 and 22). The pipeline design's planning figure
is 8 to 12 starts for a realistic story and 70 to 90 for a six-story wave; its "4 to 6" is the floor of a
simulation in which every step succeeded first time, and a budget of 1.5 times that would fail ordinary runs.

A leg books each session's own cost and a killed attempt at its session cap (6 dollars at the cheap tier, 30 at
the roster tier). Without a retry the six legs book about 22 dollars at the cheap tier, under 7 of them spent, and
about 98 at the roster tier, from the one measured run.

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

The driver builds the `PATH` each session starts with in this order: the run's own `shell/bin`,
which holds the run's `vsdd` launcher; the folder of the `gh` test double; the run's `plugin/bin`;
and then every entry the caller brought (ORCH-108, after E2RUN-12 and platform item 99). The
platform takes a shell snapshot as the session's first Bash call starts; when the snapshot fails —
a slow shell start-up, a loaded machine, a ten-second limit — the Bash tool falls back to a login
shell whose `PATH` holds no entry of the session's own, for the whole session
([[topic:platform-proven-10]], item 99). An entry the session itself is started with survives that
fallback, so the tool is found whichever shell runs.

Because a login shell's start files can put a machine's own folders — Homebrew's `bin` on macOS —
before every entry the session brought, and so put a real `gh` in the double's place (measured on
2026-12-02, in the first real run of the leg `pr`), the run's own files lead the name `gh` to the
double whatever the shell does. The run's `vsdd` launcher puts the double's folder first on the
`PATH` and then execs the plugin's own launcher, so the product's child lookup finds the double in
every shell. `ZDOTDIR` names the run's `shell/zdot`, whose four start files each source the
person's file of the same name first — from the caller's own `ZDOTDIR` folder when one was held,
else the home — and then put the double's folder first on the path, so the person's setup survives
and the double leads in every zsh mode. `BASH_ENV` names the run's `shell/bashenv`, which sources
the caller's `BASH_ENV` first and puts the double's folder first, read by a bash that is not
interactive. Two exported-function variables name the double's `gh` for an interactive bash, which
reads no `BASH_ENV`: `BASH_FUNC_gh%%` and `__BASH_FUNC<gh>()` (Apple's bash
3.2.57, whose Shellshock patch wraps the function name between `__BASH_FUNC<`
and `>()`). The limit, in plain words: in an
interactive bash the `PATH` itself is not mended, so a child process of another program, which
looks `gh` up itself, finds there what the start files put first — and that program has no
credentials, for the driver also gives every session a `GH_CONFIG_DIR` pointed at an empty folder
of the run, and removes the four token variables `GH_TOKEN`, `GITHUB_TOKEN`,
`GH_ENTERPRISE_TOKEN` and `GITHUB_ENTERPRISE_TOKEN` after every other row is in place (their
names, never a value, join the removed names in the attempt's `command.json`): a real `gh`, were
one ever reached, answers that nobody is logged in. The `command.json` records the `plugin/bin`
entry. In a leg that runs against nothing the double's state is not seeded: the double refuses
with its own sentence, and a session that types `gh` reaches nothing. The product itself learns
nothing of a double — no product file changes, and every path written into a shell file is quoted
for that shell, so a run directory that holds a space is no fault (WR-e2e-story-1).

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
