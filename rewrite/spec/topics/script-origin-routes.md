---
kind: topic
id: script-origin-routes
package: P2
sources: [decisions.md#D36]
---

# Shipped scripts only: every way a step comes to run

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D36; the capability
is [[topic:script-origin]], the checks named here are rows of [[table:script-origin-checks]], and the
states are rows of [[table:script-origin-codes]], which gives the code a person is told for each. Every platform behaviour below is an item of
[[topic:platform-proven-4]] (items 56 to 66), whose evidence is `rewrite/spike/probes-round-6/`, unless
the row says it was not probed; what was not probed is listed in [[topic:script-origin-limit]].

## The places a check could sit

| Place | What a hook sees there | What sits there |
|---|---|---|
| The main session's `Workflow` call, `PreToolUse` | The caller's keys only, which do not show which text will run (item 63) | The platform's own resume of a shipped workflow is refused here with the remedy to start the workflow again by its name; the survey continues the run from its records. Everything else passes. Refusing here in general is the wider form, which was not chosen |
| The same call, `PostToolUse` | The text that launched and its run id, before any step makes a call (item 62) | O-LAUNCH: the launch record, and the judgement against the manifest. It refuses nothing |
| A step's `vsdd` call | `agent_id`, `agent_type`, the main session's `session_id` and `transcript_path`; no key that names the run (item 56) | For `survey` and a run command: O-VERDICT, handed to the tool in the caller marker; O-OPEN and O-RUN. For any other command: nothing |
| Every other tool call of a factory-typed step | The same | Nothing. See "Why not every call" |
| The storing of a step's result (`StructuredOutput`) | The same, and the whole result | O-VERDICT, read first by `step-results` and handed to the store; O-STORE |

## Each way, and what it meets

"Entry" is a line of the launch record; "tie" is the run directory that holds the step's transcript.

| A step comes to run through | At the launch | At an acceptance call |
|---|---|---|
| A shipped workflow started by name | With `args` the text rides the payload; by name alone the entry digests the run's saved copy `tool_response.scriptPath` names, inside the session's `workflows/scripts/`, its own `-<runId>.js`; any other path or copy the read refuses leaves the unread line `script` | One tie; the entry and the saved copy carry one digest: `shipped` |
| An inline `script` | One entry, with no name: the manifest holds no such digest | `not_shipped` |
| `scriptPath` at a file, not a resume | One entry, with the digest of the file's text | `not_shipped`; for a byte-identical copy of a shipped script `no_saved_copy`, because such a run saves none. A person is told the same for both |
| `scriptPath` at the plugin's own file | Where the plugin lies outside the directories the session may read, the tool rejects the call: no hook fires and no run starts (item 61, route 4). Elsewhere it is a `scriptPath` run | Nothing to judge; or as `scriptPath` |
| A shipped `name` beside a `script` | The named file runs (item 63): as started by name | `shipped`, which is right: the bytes are the plugin's. A conformance probe holds the platform to it |
| A shipped `name` beside a `scriptPath` | The file runs, not the named workflow: as `scriptPath` | As `scriptPath` |
| A resume in the same session: `scriptPath` at the run's saved copy, with `resumeFromRunId` | The shipped copy's resume is refused at the launch (`platform_resume`); only a resume of a copy that is not the plugin's is recorded: a second entry for the run id, marked a resume | `shipped` when the first entry was and one digest stands. Changed copy: `launch_conflict`, or `sources_differ` |
| A session ended, resumed with `claude --resume`, the run then relaunched | The CLI's help says a resume reuses the session id unless `--fork-session` is given, so the entry joins the first launch's. Not probed | `shipped`, as the row above, where the id and the folder are kept; otherwise `resumed_elsewhere`. A leg of the probe records which |
| A session moved to the background, the run relaunched there | As the row above where the background session has the same id. Not probed | `shipped`; otherwise `resumed_elsewhere`. A leg of the probe records which |
| A relaunch in a forked session (`--fork-session`), or in the copy `--bg --resume` starts of a running session | A new session id: the entry is a resume, with no launch before it in that session's record. Not probed | `resumed_elsewhere`; or `platform_unrecognised`, where the fork's folder does not hold the run. The message names the workflow's command, which continues the work from disk |
| `workflow()` from a shipped parent | No `Workflow` call, so no entry of its own | The child's steps tie to the parent's run and carry its verdict: `shipped` (item 59) |
| `workflow()` from an improvised parent, the child a shipped script | The parent's entry | The child ties to the improvised parent: `not_shipped` |
| The Agent tool, outside any workflow | No `Workflow` call | The step's transcript is under `subagents/`, in no run directory: `direct_dispatch` |
| Two runs in one session, in turn or overlapping | One entry each, by run id | Each step ties to its own run and is judged alone (item 61, routes 2 and 3) |
| A second session in the same project | Entries in that session's own file | The folder comes from the step's own `transcript_path` and the entries are read by its `session_id`: one session's launch cannot vouch for another's run |
| A run that is open while the plugin is rebuilt, updated or reloaded | Its entry was written before the change | `shipped`, as before the change: no later check reads the manifest ([[packaging:workflow-manifest]]) |
| A run launched after such a change, in a session that began before it | An entry judged against the new manifest | `not_shipped` where the session still holds the earlier text (item 64), with the line that says to start a new session |
| A session started with `--no-session-persistence`, or with `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1` (`=0` reads as unset: [[topic:platform-proven-7]], item 97) | Not probed | Both are documented as writing no transcripts; `=1` left none. Where the step's transcript is not on disk: `platform_unrecognised`, whose message names both switches. A conformance probe records what such a session leaves |
| A run going when the session is cleared with `/clear` | The SessionStart of the cleared session notes the clear in the record | `session_cleared`, the run is not carried (items 68, 106) |
| The main session's own Bash call | None | `main_session`; [[rule:gate-guard]] has already refused the pipeline commands for its row |

The keys of a `Workflow` call are never read to decide. `scriptPath` wins over `name`, and `name` over
`script`, was seen on one version and is undocumented (item 63), so the rule rests on what launched.

## The refused survey's error

A workflow's result keeps 600 characters of `summary`, and most refusal messages do not fit. So the
survey's `error` on this refusal names each unmet row — `hooks_alive: <its detail>` when there is no
marker, then `shipped_script: <lead>` — where `lead` is the message's own sentences with the remedy
moved to the front: the tag `[origin/<code>]`, the filled `do` of the verdict, then `told`, then
parts 3 and 4 of the codes table's head. The remedy ends at or before character 560
(`LEAD_CHARS`), the head a shipped script passes on, and the row's own `detail` stays the message,
the four parts in the table's order. A shipped script answers a refusal at once with `status:
'blocked'`, the first 560 characters of the `error`, and `next` as given; it asks no second time.

A shipped script calls `workflow()` only with a literal name of this plugin's roster, and a universal
test holds every script to that (O-SCRIPT in [[table:script-origin-proof-checks]]). It is what makes
"the parent's verdict" a sound answer for a child, whose own file cannot be confirmed from the records.

## Direct dispatches keep working, and never open a run

The design dispatches factory agents with the Agent tool in five places: the owner agent of an artifact
([[skill:author]]), the product-owner for the brief ([[skill:brief]]), a reviewer for an on-demand
review ([[skill:review]]), the architect when `setup` moves conventions ([[skill:setup]]), and the spike
runner, from the main session or from an agent dispatched in a session ([[topic:spikes]]). None of them
calls `vsdd survey` or another run command: a spike runner dispatched this way opens its entry with
`--question-file` ([[command:spike-open]]), and a planner's `vsdd gate spec --only` is not a run
command. So none is judged and none meets a check. A dispatched agent that did call the survey would
get `direct_dispatch`, as the row above says: only a workflow's own first step opens a run.

## A person's own workflows

Four cases, in a factory project.

1. **An ad-hoc inline workflow that dispatches no factory agent.** Its launch is recorded as one line.
   Its steps are `workflow-subagent`, the row `other` of [[table:walls]], and meet the ordinary rules of
   that row and nothing of decision D36: their results carry no step identity and pass untouched.
2. **One that dispatches a factory agent by type.** The agent starts and works, under its own row's
   walls. Nothing it returns is stored, so no verdict counts it, unless the script copies the factory's
   step identity into the result: that return is blocked with the message (O-STORE). What a builder
   agent leaves in a story worktree is product work like a commit made by hand: the next shipped run's
   gates measure it and its reviewers judge it.
3. **One that runs `vsdd` commands from its steps.** A command that is not a run command answers as
   for any caller under its row; it is not judged and waits for nothing. `vsdd survey` and every run
   command are refused with the message and its start line (O-OPEN, O-RUN); for an
   untyped step `gate-guard` has refused them already. A refused step result also leaves the
   runner's own `rule.block` line. Each refusal writes one event and nothing else.
4. **One a person keeps changing.** The platform's own loop is to edit a run's saved script, which
   lies under the session's directory, and launch it again. [[rule:write-scopes]] blocks that edit as a
   write outside the project, and its fix line says where the loop belongs: keep the script as a file
   in the project and start it with `scriptPath`. Such a run is recorded at its launch and, like case 1,
   meets nothing more of decision D36.

## Why not every call of a factory-typed step

The independent check of the probe (`CHECK.md`, section 6) recommended gating every tool call of a
factory-typed step, so that a step cannot tamper before its survey call. It is not built, for two
reasons. It would stop case 2 above, which decision D36 keeps. And it closes nothing: an improvised
run's untyped steps and the main session can still rewrite the files, which is how the probe did it.
The three refusals are placed where something would be accepted, so nothing is accepted whatever a step
did before.
