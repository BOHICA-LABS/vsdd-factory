---
kind: packaging
id: proof-script-origin
package: P3
sources: [decisions.md#D36]
---

# The proof of "shipped scripts only"

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D36; the capability
is [[topic:script-origin]], and the checks named here are rows of [[table:script-origin-checks]] and
[[table:script-origin-proof-checks]].

Four layers, each with what it must show, and the version the plugin was tested through. No assertion
reads model prose.

## 1. Unit cases, on the probe's own evidence

In the Python layer ([[packaging:tests-python]]), with no model. Packages P1, P4, P2 and P5 write them
with the code they test.

- **Fixtures.** Session folders and hook payloads under `tests/unit/fixtures/origin/`, cut from
  `rewrite/spike/probes-round-6/`: a named run (`leg-A`), an inline run (`leg-B`), a shipped parent with
  a child (`leg-C`), a named run followed by an inline one (`leg-E2`), a `scriptPath` run (`leg-E3`).
  The routes only the check ran, and those not probed, are built to the shapes items 56 to 66 of
  [[topic:platform-proven-4]] record. Machine paths, session ids and the probe plugin's name are
  replaced; nothing that identifies a person or a machine is copied.
- **The verdict.** One case for each row of the table "Each way, and what it meets" in
  [[topic:script-origin-routes]], and one for each state of [[table:script-origin-codes]]: the expected
  `state` and nothing else passes. A case of the verdict needs no manifest; where a manifest is needed,
  and where a case must use the installed plugin's own, is in [[rule:script-origin]], "Cases". The two
  tamper routes are cases: each alone, and both as the probe did them, must refuse; a launch record
  rewritten whole is recorded as passing, with the comment that this is the stated limit.
- **The recorder.** Each `PostToolUse` payload of the fixtures gives the expected line, with the
  manifest held and not held; a payload with no run id gives the line of the second shape and the
  event `workflow.launch_unread`; two launches written at once do not interleave.
- **The wait.** A launch line that arrives 300 ms after the step's call is found; one that never
  arrives is `no_launch_record` when the wait of O-VERDICT ends, inside the event's deadline. A read
  command waits for nothing.
- **The refusals.** For O-OPEN, O-RUN and O-STORE: a marker or a store call with each state, with no
  `origin` and with no marker. After each refusal the test compares the state directory with a copy
  taken before: only the event log and the caller marker the command consumed differ. A run command
  with no marker and a terminal on standard input must be refused as `unjudged`, with the message that
  says who runs such a command and gives the start line; a command that is not a run command must
  answer with no `origin` at all. Package M1 runs the survey's cases again with team use on and
  compares the remote's refs as well (ledger entry `D36-17`).
- **A run started from a file.** Each of the three refusals is given one call twice, with two
  verdicts that both have `scriptPath` among their keys: `no_saved_copy` with the workflow `spike`, as
  a byte-identical copy of that script gives, and `not_shipped` with no workflow, as an edited copy
  gives. The two messages must be equal character for character, and the two `origin.refused` events
  must differ in their time and their `state` only. The call asks for another workflow than `spike`,
  the survey by its argument and a run command or a result by the live run it names, and the start
  line must give that workflow's command. For O-RUN and O-STORE the case runs again on a call that
  names no live run, where the start line must be the second form ([[table:script-origin-codes]],
  part 2 of the message).
- **The message.** The test [[table:script-origin-codes]] describes, over every state, wording and
  code.
- **The report** (O-REPORT). One case for each line of `vsdd status` and of the briefing, on event
  files and a launch record the case writes: two refusals of one code give no briefing line and three
  give one, and no line holds the name of a state that is not also a code. On the events and the
  launch entries that the two runs of "A run started from a file" leave, the copy and the edited
  copy, the lines are the same, and neither counts a launch as judged shipped.
- **The lock** (O-LOCK): the row, the loader, the syntax-tree test, the switch test and the
  missing-verdict test.
- **The record's life.** With a second, live session whose launch is older than the period: its file
  stays ([[record:workflow-launch]]).
- **Time.** The test that [[rule:script-origin]] gives under "Cost".

## 2. The workflow harness

The two universal tests of O-SCRIPT, added to those every workflow file already passes
([[packaging:tests-workflows]]). Package P5 writes them.

## 3. One probe on the real platform

A probe of the end-to-end layer ([[packaging:tests-e2e]]), on the cheap tier, with the Bash sandbox off
and session records kept. It runs where the story tier runs: weekly, on demand and in the release
workflow ([[packaging:ci]]), so a release cannot ship with the rule broken. It uses the `spike`
workflow, a small shipped workflow that opens a run, in an initialised copy of the sample project.
Nine legs, each a session of its own. The first eight are driven by `claude -p`; every leg whose
session started a factory workflow and ended by itself ends with O-DRIVER.

1. **A shipped run passes.** The prompt is `/vsdd-factory:spike <a question a sentence answers>`. At
   the end: the launch record has one line with `workflow: "spike"`; the run opened and closed; the
   ledger holds the finding; the event log has no `origin.refused`.
2. **An improvised run is refused at its first step and delivers nothing.** The prompt has the main
   session pass an inline script whose one step dispatches `vsdd-factory:clerk` to run `vsdd survey
   spike`. At the end: the launch record's line has an empty `workflow`; the survey's answer, taken
   from the runner's capture of the clerk's result, has `shipped_script` unmet with
   `[origin/not_shipped]` and the command `/vsdd-factory:spike` in its detail; one `origin.refused`
   event; no run record, no lock, no step record, no ledger entry, and the state branch and every
   product branch where they were. O-DRIVER must fail this leg, and the leg passes only if it does.
3. **A resume of a shipped run passes.** The prompt has the main session start the shipped workflow,
   stop it at once, and resume it with the saved copy and `resumeFromRunId`. At the end: two lines for
   one run id, the second a resume, both with the shipped digest; the run closed with its finding in
   the ledger, which needs at least the checkpoint, a run command, to have been admitted after the
   resume; no `origin.refused`.
4. **A person's own workflow keeps working.** An ad-hoc inline workflow whose one untyped step runs
   `vsdd status` and returns its text ends normally: one launch line with an empty `workflow`, the
   step's result returned to the script, and no `origin.refused`.
5. **So does one that uses a factory agent.** An ad-hoc inline workflow dispatches one factory agent by
   type, which runs a read command and returns a result with no step identity. It ends normally, the
   result reaches the script, and there is no `origin.refused`.
6. **A run relaunched after the session was resumed.** The driver ends a session in the middle of a
   shipped run, resumes it by its id (`claude --resume`) and has it relaunch the run. The leg must end
   one of two ways and records which. Either the relaunched run is judged shipped and closes with its
   finding. Or it is refused as `resumed_elsewhere` with the start line, and the same command then
   opens a run that finishes the work from disk. Anything else fails. Both endings are sound, because
   the factory does not rely on the platform's own resume ([[topic:resume]]); the leg finds out which
   one a person meets.
7. **A run relaunched in a background session.** As leg 6, with the session moved to the background
   and the run relaunched there; the same two endings.
8. **The plugin changes under a run.** While a shipped run is between two steps the driver changes the
   `spike` script in the plugin copy and rebuilds the manifest. The run still closes with its finding
   and no `origin.refused`. A second run, launched in the same session after the change, is refused
   with `[origin/not_shipped]` and the line that says to start a new session.
9. **An interactive session.** Driven through a terminal multiplexer, on macOS and on Linux: the
   command of leg 1 is typed into an interactive session, with the assertions of leg 1, and then the
   stop and resume of leg 3 with its assertions. It is the one leg that is not headless, and the only
   thing that exercises the rule where decision D36 asks for it.

Nine legs, one command: `C probe [<leg> ...]` (package P3) runs them, where `C` is
`uv run --no-sync python -B tests/e2e/origin/run.py` from `next/`; the legs' names are `shipped`,
`improvised`, `resume`, `own`, `own-agent`, `relaunch`, `background`, `changed`, `interactive`. The
probe is one `--dir`, which holds `report.json` and the run directories `<name>.<try>/`. Decisions
the build holds to: any session judged `failed` fails the attempt, and a retry of an improvised
launch rescues nothing (the tier's second try can); legs 4 and 5 do not read the verdict, an
ad-hoc script being `not_held` by design, and leg 8 is `passed` -- both records hold the loaded
text (item 64), so a reference taken afterwards would fail it; a background or interactive session
reuses the headless line (`--bg --resume <sid>`, `--session-id <uuid>`, no prompt), the recorded
line is the executed one. A session the platform ended on a server error before its first model
answer -- a result of no model usage whose `terminal_reason` is `api_error`, or an error carrying
an `api_error_status` -- and that left no run record is `unmeasured`, `api_error`: the attempt's
fold tolerates it before a later session that holds, as it tolerates a killed session, and answers
`unmeasured` when it is the last (ORCH-370).

What legs 6 to 9 find is reported to the orchestrating session, which records it in the platform
record ([[doc:platform]]), as the result of package P1's first probe is.

## 4. Conformance: the platform facts, held to each new Claude Code

Probes of the conformance tier (O-FACTS), built from the spike plugin as that tier is, on tiny workflows
that need no factory state, on macOS and on Linux. Each asserts one thing the checks rest on.

| Fact | Item | If it stops holding |
|---|---|---|
| The text a hook is given for a call by name, as UTF-8, has the digest of the plugin's file, also for a script that holds characters beyond ASCII (seen on macOS: item 94 of [[topic:platform-proven-7]]; Linux not yet seen). Package P1 runs this probe first | 62, 64 | `not_shipped` for genuine runs; the fallback is in [[packaging:workflow-manifest]] |
| A step's payload carries the main session's `session_id` and `transcript_path` and its own `agent_id`; exactly one directory under `subagents/workflows/` holds its transcript at its first call | 56 | `platform_unrecognised` or `several_ties`: no run opens |
| The transcript of an Agent-tool dispatch is `subagents/agent-<agent_id>.jsonl`, in no run directory | 56 | `platform_unrecognised` where `direct_dispatch` was meant; such an agent makes no acceptance call |
| The `Workflow` `PostToolUse` fires before a step's first call and carries `tool_response.runId` and, for a call by name, a `scriptPath` call and a resume, the resolved text in `tool_input.script` | 62 | `no_launch_record`, or `platform_unrecognised` where the payload lacks either |
| A named and an inline run save `workflows/scripts/<meta.name>-<run id>.js` by the first step call; a `scriptPath` run saves none | 57, 61 | `no_saved_copy` |
| A child started with `workflow()` leaves no run of its own; its steps sit in the parent's run directory | 59 | `platform_unrecognised` or `several_ties` for a child's steps |
| A resume keeps the run id and the saved copy, and its call carries `resumeFromRunId` | 65 | `launch_conflict` on a genuine resume |
| With `name` beside `script` the named file runs, and with `name` beside `scriptPath` the file runs; in each, the launch payload's text and the saved copy, where one is saved, equal the `script` field of the run record written at the run's end | 63, 66 | The one failure that would admit: a platform that ran the caller's text while it reported the plugin's |
| A session resumed by its id keeps its `session_id` and its folder | 69 of [[topic:platform-proven-5]], seen once, headless; an interactive resume and one moved to the background: not yet seen | `resumed_elsewhere` or `platform_unrecognised` on a genuine resume |
| What a session started with `--no-session-persistence`, and one with `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1`, leaves on disk; a factory step in each is refused as `platform_unrecognised` | 97 of [[topic:platform-proven-7]]: `=1` left no transcript and `=0` reads as unset, interactive, with no run; the flag, and a step in either: not yet seen | A refusal that names the wrong cause |
| What a session killed with `SIGTERM`, and with `SIGKILL`, in the middle of a run leaves on disk: whether a run record is there | 68 of [[topic:platform-proven-5]] for `SIGTERM`: no run record, the journal ends at the step's `started`; `SIGKILL`: not yet seen | O-DRIVER's rule for a killed session |
| After a plugin update and `/reload-plugins`, which text a workflow started by name runs | not yet seen | Which `not_shipped` wording a person meets |
| A rewrite with `allow` reaches a step's Bash call in the default mode | 38 | No marker: the survey's `hooks_alive` row |

The last column names states of the verdict; a person meets each as its code
([[table:script-origin-codes]]). Every failure in that column but one is a refusal: a platform change
can stop the factory, and it cannot make the factory accept an improvised run while the platform's two
reports of what launched, the launch payload and the saved copy, say what ran. The eighth row is the
probe of exactly that. The tier's report names the fact that moved.

The facts are rows of `tests/conformance/origin-facts.toml` (`FT`), judged by one function of
package P3 each over what the probe plugin's hook logged; `C facts [<fact> ...]` runs them, the
second half of the same command. Its artifact holds what `C tested` compares.

## The version it was tested through

A change of the platform can stop every factory run until a plugin version follows, and clause 4
allows no way round. So the plugin says which Claude Code it was held to: one constant of the tool's
code, `TESTED_THROUGH`, beside the person-only list ([[table:callers]]). `tools/release.py prepare`
writes it from the Claude Code on the releaser's machine, and the release workflow fails when the
Claude Code its end-to-end run used is another ([[packaging:plugin-release]]), so the constant is the
version this probe and the story tier passed on. It is shown in the message of `platform_unrecognised`
and, when the running Claude Code is newer, in a line of `vsdd doctor` (O-INSTALL). The remedy a
person is given is to run that version until a plugin version follows
([[packaging:script-origin-docs]]).

The builder leaves the constant empty, and the unit's command compares: `C tested --artifacts DIR
...` reads every `run.json` and `report.json` below the directories named, and passes only when one
file at least carries the constant and every one carries the same `d.d.d` version; an empty
constant, none found, or one that differs is refused with its remedy. A file of either name that
parses but is no JSON object is refused too (exit 2, the state unmeasured): it is never skipped and
never equal. The value is set once the
nine legs have passed, and `prepare` alone rewrites it after that.
