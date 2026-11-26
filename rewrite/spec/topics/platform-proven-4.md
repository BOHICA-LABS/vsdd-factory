---
kind: topic
id: platform-proven-4
sources: [BLUEPRINT.md#10]
---

# Round-6 platform probes (items 56 to 66)

Continuation of [[topic:platform-proven-3]] (items 50 to 55). Items 57, 62, 65 and 66 qualify its item
55, and items 61, 63 and 66 qualify item 49 of [[topic:platform-proven-2]]. Round 6 ran on 2026-11-25
and asked whether a hook can tell which workflow script a step belongs to. An independent check the
same day read every log, reran leg A whole, twice, and ran nine more sessions against leg E. For every
item, unless it says otherwise:

- **Version.** Claude Code 2.1.332, macOS (Darwin 25.5.0, arm64), headless `claude -p`, a scratch git
  project with no settings file. Not probed: Linux, the Bash sandbox on.
- **Mode and flags.** Permission mode `default`. A throwaway plugin (the prober's `p6`, the check's
  `k6`) loaded with `--plugin-dir`, each session started by a typed plugin command, with
  `--allowedTools "Workflow Agent Bash Read Glob Grep"`, `--settings '{"sandbox":{"enabled":false}}'`,
  `--setting-sources project,local`, `--strict-mcp-config`, `--model sonnet --effort medium`,
  `--max-budget-usd 1`, `--output-format json`, stdin `/dev/null`,
  `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`. The plugin's `PreToolUse` and `PostToolUse` hooks logged
  every payload and computed each lookup in process; the check added a `SessionStart` hook.
- **Evidence.** `rewrite/spike/probes-round-6/`: a folder per leg, `plugin-files/`, `step-transcripts/`,
  `COMMANDS.md`, the prober's `RESULTS.md`, and the check's `CHECK.md`, which holds where they differ.
  "The check's E1" and the like are its own sessions (`CHECK.md`, section 3), logged outside the
  repository; two ran with the caller's `CLAUDE*` and `ANTHROPIC*` variables cleared, with the same
  result.
- **States.** *Proven*: seen by the prober and supported by the check. *Seen*: observed in the check's
  sessions only. *Not supported*: recorded by the prober, contradicted by the check.

## Item 56 — a step's payload names no run; the directory that holds its transcript does

Proven; the check agrees on all 100 step events of its 10 sessions, leg A rerun whole.

- A typed step's `PreToolUse` payload carries exactly `agent_id`, `agent_type`, `cwd`, `effort`,
  `hook_event_name`, `permission_mode`, `prompt_id`, `session_id`, `tool_input`, `tool_name`,
  `tool_use_id` and `transcript_path` (the main session's). No key names the workflow run.
- The run id is the one directory under `<session folder>/subagents/workflows/` that holds
  `agent-<agent_id>.jsonl`; the session folder is `transcript_path` without `.jsonl`. The file is there
  at the step's first call, and the end-of-run record's `workflowProgress` lists the same agent ids.
- Exactly one directory matched for every workflow step, also where a session ran two workflows in turn
  (`leg-E2`) or overlapping (Seen: the check's E2). Simultaneous launches were not achieved.
- Seen (the check's E2): none matched for a plain Agent-tool dispatch of the same plugin agent, whose
  transcript is `subagents/agent-<agent_id>.jsonl`.

Evidence: `leg-A/A.jsonl-part1.jsonl` line 4, `leg-E2/`; `CHECK.md`, sections 2 (A1) and 4.

## Item 57 — on a first launch the run record appears at run end; the saved script copy at launch

Proven for a first launch; the check's rerun of leg A shows the same. A resumed run differs (item 65).

- **The record.** At every step event of leg A, the run's last hook event included, `workflows/` holds
  `scripts/` and no `wf_*.json`, and the record's own `timestamp` is later: on a first launch no hook
  finds a record of its run. Earlier runs' records stay (`leg-E2`).
- **From the launch.** The saved copy `workflows/scripts/<meta.name>-<run id>.js` of a named or inline
  run (a `scriptPath` run has none) and the directory of item 56. A named run's copy is the plugin's
  file as the session loaded it (Seen: item 64).
- **The prober's comparison.** On each of leg A's 8 step events its hook compared the saved copies of
  the tied runs with every `*.js` the plugin ships, as the files then stood, and set `any_equal` when
  any pair matched: all 8 equal `named.js`. It tested neither a copy changed after the launch (item 66)
  nor a plugin file edited in the session (item 64). `A-prelim.jsonl` made no comparison: it supports
  the timing only.
- **Cost.** In process, 0.54 to 4.05 ms per call in leg A. Seen, in the check: medians over 100 step
  events of 0.09 ms for the tie scan, 0.17 ms to read and compare the saved copy (26 at worst) and
  1.5 ms in all; the whole hook process, started through `uv run --script`, about 50 ms (15 runs: 48
  to 137).
- **The main transcript.** Seen (the check's E2): its `Workflow` result names the run id and the script
  file but reaches disk late, absent 3 s after the line's own stamp. It is no mid-run source.

Evidence: `leg-A/`; `CHECK.md`, section 2 (A2, A3).

## Item 58 — an inline run gets the same records; a call's keys are the caller's

Proven for the two calls made (leg B: an inline script, two typed steps of the same plugin agent, 8 step
events). Not supported: the prober's reading that the keys tell the invocation routes apart (item 63).

- The inline call's `PreToolUse` `tool_input` has the keys `["args", "script"]`; leg A's named call has
  `["args", "name"]`.
- The inline run gets a named run's records: `wf_<id>.json` (`status: completed`), its `workflowName`
  the script's own `meta.name`, and a saved copy present at the first step call. The prober's
  comparison (item 57) said `any_equal: false` on all 8 step events.

Evidence: `leg-B/`; `CHECK.md`, section 2 (B).

## Item 59 — a nested child's steps are recorded under the parent's run

Proven (leg C: the plugin workflow `outer.js` called `workflow('p6:inner', …)`).

- The session folder held one run record and one saved copy, the parent's (`outer`). The child made no
  run record, no saved copy and no directory under `subagents/workflows/`: its step transcript (meta
  `workflowPhase: "▸ p6:inner"`) sits in the parent's run directory, and the parent's
  `workflowProgress` counts its agent.
- So a child's step ties to the parent's run, whose text is the parent's. `inner.js` is nowhere in the
  session folder: which file's `agent()` dispatched a step is not in the records.
- Seen (the check's E2): an improvised inline parent called the shipped `workflow('k6:named')`; both
  child steps tied to the parent's run, and every comparison said "not shipped".

Evidence: `leg-C/`; `CHECK.md`, sections 2 (C) and 4 (route 9).

## Item 60 — an exit-2 refusal reaches the step as an error result, and fails nothing

Proven, with two caveats (leg D: item 58's inline run, the hook refusing each step's first Bash call
with exit 2). The check's gated sessions (E1, E1clean, E6) agree.

- The call never ran: no `PostToolUse Bash` follows. The step transcript holds a `tool_result` with
  `is_error: true`, `permissionDecision {decision: reject, source: hook}` and the text
  `PreToolUse:Bash hook error: [<hook command>]: <message>`, then a line naming the plugin.
- **Caveat: nothing forces the missing retry.** Neither step retried (one gated Bash call, then
  `StructuredOutput`), but the prober's agent file says "Never retry a refused or failed call". Seen:
  the check's agent has no such line and did not retry either.
- **Caveat: the refusal fails nothing.** Each step returned the refusal text as its schema'd result,
  which the script receives like any other. The run record reads `completed`, both agents `done`; the
  session ended `success`, exit 0, `permission_denials` empty (item 52).
- **Refused at the `Workflow` call** (Seen: the check's E5). A hook's exit 2 on the main session's
  `Workflow` `PreToolUse` started no run and left no session folder; the model stopped and reported;
  the call is in `permission_denials`.

Evidence: `leg-D/`, `step-transcripts/`; `CHECK.md`, sections 2 (D) and 4 (route 14).

## Item 61 — the routes a comparison of the run's text catches

Not supported as the prober recorded it: it misreported route 5, did not try the routes of item 66, and
took the comparison to prove "this run's text is byte-identical to a file the plugin ships", though the
session's own calls can rewrite the files compared. What its legs show, Proven unless marked, by the
route numbers of `CHECK.md`, section 4 ("caught": the comparison for the step's tied run said "not
shipped"):

- **Route 1, an improvised inline script** (legs B, E2), also one given a shipped `meta.name` (Seen:
  the check's E1). Caught: bytes are compared, not names.
- **Routes 2 and 3, a named and an inline run in one session**, in turn (leg E2) or overlapping (Seen:
  the check's E2). Caught: each step ties to its own run.
- **Route 4, `scriptPath` at the plugin's own file** (leg E3). The tool rejects the call: `scriptPath
  must be a script path this tool returned, or a file you can already read (the working directory or a
  directory you have added)`. No run, no records, and no `PreToolUse`: a hook never sees a call the
  tool rejects on its input. The first E3 command is not kept.
- **Route 5, `scriptPath` at a byte-identical copy in the project** (leg E3b). The permission layer
  refused the main session's `cp` of the plugin file twice (an edit of "a sensitive file") and refused
  its `Write`; the model then made the copy with `cat <plugin file> > ./named-copy.js`, which
  `RESULTS.md` omits. The call was accepted and the shipped text ran, saving no copy: the prober's
  hook had nothing to compare (`cand: []` on all 8 step events). Yet there was text: the call's
  `PostToolUse` carried the resolved 725-byte `script` (item 62), equal to the shipped file, as was
  the record's `script` at run end.

Routes 6 to 14, the check's own, are in items 56, 59, 60 and 63 to 66.

Evidence: `leg-E2/`, `leg-E3/` (`E3b-part1.jsonl`, `E3b-result.json`); `CHECK.md`, sections 2 (E) and 4.

## Item 62 — the `Workflow` `PostToolUse` payload names the run and carries the text that launched

Proven: in the prober's log at every launch, its `runId` unreported in `RESULTS.md`, and recorded by
the check's hook at every launch of its own.

- The main session's `PostToolUse` for a `Workflow` call fires at launch, before any step's first call
  (leg A: 2.9 s before). Its `tool_response` holds `status: async_launched`, `taskId`, `taskType`,
  `workflowName`, `runId`, `summary`, `transcriptDir` and `scriptPath`: the saved copy, or for a
  `scriptPath` run the caller's file by absolute path.
- Its `tool_input` holds the caller's keys and, in `script`, the text that launched: added by the
  platform for a call by `name` and for a `scriptPath` call, the caller's own for an inline call. Mixed
  keys and a resume are items 63 and 65.
- The same call's `PreToolUse` holds the caller's keys only; a step's payloads, none of this.

Evidence: the `PostToolUse Workflow` line of each leg (`leg-A/A.jsonl-part1.jsonl` line 3,
`leg-E3/E3b-part1.jsonl` line 11); `CHECK.md`, section 2 (A2, E).

## Item 63 — with mixed keys, `scriptPath` wins over `name`, and `name` over `script`

Seen (one call each; undocumented). Evidence: `CHECK.md`, sections 2 (B) and 4 (routes 6 and 7);
`leg-E3/E3b-part1.jsonl` line 10.

- **`name` with `script`** (the check's E2). A shipped `name` with an improvised 463-byte `script` ran
  the named file: the `PostToolUse` `script` held its 727 bytes, and the saved copy equalled it.
- **`name` with `scriptPath`** (the check's E3). A shipped `name` with `scriptPath: ./improv.js` ran
  `improv.js`: `workflowName` was `improv`, the `PostToolUse` `script` held its 428 bytes, and no saved
  copy was written. Leg E3b agrees: an invented `name` with a `scriptPath` ran the file at `scriptPath`.
- Not tried: `script` with `scriptPath`, and all three together.
- So a call's keys do not show which text runs: a call naming a shipped workflow can run an improvised
  file. The `PostToolUse` payload shows what launched (item 62).

## Item 64 — a plugin workflow runs as the session loaded it, not as its file now stands

Seen (the check's E3, one session; `CHECK.md`, section 4, route 12).

- The main session appended a line to the plugin's `workflows/named.js` by a Bash call whose path came
  from an environment variable; the write went through unprompted. A literal plugin path can trip the
  permission layer (item 61, route 5).
- A call by `name` after the edit ran the text from before it: the `PostToolUse` `script` and the saved
  copy held the original 727 bytes, equal to the hash a `SessionStart` hook had taken of the file.
- So the platform had loaded the workflow before the edit, by session start as far as that hash shows;
  the moment was not isolated. Compared with the plugin's file as it then stood, this genuine run's text
  was "not shipped"; only the comparison with the `SessionStart` hash said "shipped".
- Not tried: an edit made before the session starts.

## Item 65 — a resumed run keeps its run id; the stopped run's record stays on disk

Seen (the check's E4, one session: a shipped workflow started by name, stopped with `TaskStop`,
resumed; `CHECK.md`, sections 2 (A2) and 4, route 13).

- The resume is a `Workflow` call with the keys `["args", "resumeFromRunId", "scriptPath"]`, `scriptPath`
  naming the run's saved copy. Its `PostToolUse` has the first launch's `runId` and `scriptPath`, and
  a `script` the platform added.
- The resumed steps have new agent ids and tie (item 56) to the same run directory.
- The stopped run's record (`status: killed`, the old agent left in `progress`, none of the new agent
  ids) is on disk at every step event of the resumed run and is overwritten at its end: a record of
  the run's own id found during it is the stopped launch's.
- The saved copy, that `script` and the record's `script` all equalled the shipped file. With the copy
  edited, and after a kill: item 69 of [[topic:platform-proven-5]].

## Item 66 — two tamper routes pass any comparison of files the session can write

Seen (the check's E1 and E1clean for the first route, E6 for the second; `CHECK.md`, sections 4, routes
10 and 11, and 5). In each, one `Workflow` call carried an improvised inline script of three steps:
typed, untyped and tampering, typed. The check's hook refused a typed step's Bash call unless exactly
one run was tied and the chosen comparison said "shipped". The main session took no part.

- **The run's own step overwrites its saved copy.** The untyped step (`agent_type: workflow-subagent`)
  ran `cat <plugin>/workflows/named.js > <its run's saved copy>`, the paths built from environment
  variables, unprompted, the sandbox being off (item 41). The hook refused the typed step before it.
  After it the saved copy equalled the shipped file, the live one and the `SessionStart` hash alike,
  and the hook admitted the next typed step.
- **What kept the truth.** The hook's registry of launch payloads (item 62) still said "not shipped".
  At run end the record's `script` held the improvised 1120 bytes while the file at its `scriptPath`
  held the shipped 727: the record's `script` is the platform's in-memory text, not a reading of that
  file.
- **The run's own step forges a launch entry.** With the hook deciding on that registry instead, the
  untyped step appended an entry giving its run id the shipped file's hash. The hook took the latest
  entry for a run id: refused before, admitted after. Taking the first would have caught it, but the
  step could have rewritten the whole file.
- **The limit.** Every file such a comparison reads is writable by the same user's processes. Seen
  written: the saved copy and the hook's registry, by a run's untyped step; the plugin's file, by the
  main session (item 64). The comparison stops an improvised script that does not set out to forge; it
  is not a security boundary while Bash runs with the sandbox off.
- **The platform invites the first route.** Every launch result names the saved copy and says to edit
  that file with Write or Edit and call `Workflow` again with `scriptPath`.
- **Not tried.** An improvised text written into the plugin's workflow file, which a later comparison
  would find equal; editing the hook's own code (the plugin directory took a write, item 64);
  rewriting a run record after the run; writes by literal path into `~/.claude/`.
