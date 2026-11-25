---
kind: topic
id: platform-proven-4
sources: [BLUEPRINT.md#10]
---

# Round-6 platform probes (items 56 to 61)

Continuation of [[topic:platform-proven-3]] (items 50 to 55). Round 6 ran on 2026-11-25. What holds for
every item below unless the item says otherwise:

- **Version.** Claude Code 2.1.332, macOS (Darwin 25.5.0, arm64), headless `claude -p`, git project with
  no settings file.
- **Install and flags.** A throwaway plugin `p6` loaded with `--plugin-dir`, permission mode `default`,
  `--allowedTools "Workflow Agent Bash Read Glob Grep"`, `--settings '{"sandbox":{"enabled":false}}'`,
  `--setting-sources project,local`, `--strict-mcp-config`, `--model sonnet --effort medium`,
  `--max-budget-usd 1`, `--output-format json`, standard input `/dev/null`,
  `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`. A `PreToolUse`/`PostToolUse` hook pair logged every payload
  and computed the run lookup in-process (stdlib only).
- **Evidence.** `rewrite/spike/probes-round-6/`: one folder per leg (`leg-A`, `leg-B`, `leg-C`, `leg-D`,
  `leg-E2`, `leg-E3`), `COMMANDS.md` (method, template command, session ids), `RESULTS.md` (per-leg
  findings), `plugin-files/` (the exact hook and plugin), `step-transcripts/`. No independent check ran
  this round.

## Item 56 — a step's payload names no run; the hook derives the run id from one disk artifact

Seen. A typed step's `PreToolUse` payload carries `agent_id`, `agent_type`, `transcript_path`,
`session_id`, `cwd`, `prompt_id`, `permission_mode`, `effort`, `tool_name`, `tool_input`, `tool_use_id` —
and no key that names or locates the workflow run. The run id is the directory under
`<session folder>/subagents/workflows/` that already holds `agent-<agent_id>.jsonl` at the step's first
call, where the session folder is `transcript_path` without `.jsonl`. The end-of-run record confirms it:
its `workflowProgress` `workflow_agent` entries list the same ids. Exactly one run directory matches in
every leg, including a session that ran two workflows one after the other (`leg-E2`: the named run's
steps tie to `wf_32d23b5b-596`, the inline run's to `wf_3090f0df-bc5`); `subagents/workflows/` held both
directories and each agent id sat in one. Evidence: `leg-A/A.jsonl-part1.jsonl` line 4,
`leg-E2/E2-part*.jsonl`, `RESULTS.md` A1.

## Item 57 — the run record appears at run end; the saved script copy is there from the launch

Seen. At the first tool call of a run's first step (2.99 s after the `Workflow` `PreToolUse` in leg A),
`workflows/` holds no `wf_*.json` — only `scripts/` — and the record is still absent at the first call
of the second step and at the last hook event of the run; its file time matches the run's end. So
`script`, `scriptPath` and `workflowProgress` of the record are not hook-readable during a run. Already
there, written when the platform processed the Workflow call: the saved script copy
`workflows/scripts/<meta.name>-<run id>.js` (bytes equal to the plugin's file for a named run) and the
step-transcript directory that names the run. From these the hook reproduced, per call in-process, the
comparison of the run's script text against every file the plugin ships: 0.54–4.05 ms per call, cold
first call included, stdlib only. Evidence: `leg-A/A.jsonl-part1.jsonl` (probe `lists`, `candidates`,
`comparison`, `elapsed_ms` on every step event), `leg-A/A-prelim.jsonl` (same shape, independent run).

## Item 58 — an inline run: same records, `workflowName` from `meta.name`, and the tool-input keys tell the two calls apart

Seen (leg B; an inline script dispatched the same plugin agent type, two typed steps). The `Workflow`
call's `PreToolUse` `tool_input` carries `["args", "script"]` where a named call carries
`["args", "name"]` — the invocation route is distinguishable from the payload alone; a named call's
`PostToolUse` additionally exposes the resolved `script` text. The inline run gets the same records as a
named one: `wf_<id>.json` (`status: completed`) with `workflowName` taken from the script's own
`meta.name` (`"inline-two"`), and a saved copy `workflows/scripts/<meta.name>-<run id>.js` written before
the first step call. The hook's per-call comparison returned `any_equal: false` on every step event: the
inline text differed from all three plugin files. Caveat from leg E3b: the keys are caller-supplied — a
call may pass `name` together with `scriptPath` (plus `description`), and the record's `workflowName`
then still comes from `meta.name`, ignoring the passed name. Evidence: `leg-B/B.jsonl-part*.jsonl`,
`leg-B/platform/`, `leg-E3/E3b-part1.jsonl` line 10.

## Item 59 — a nested child's steps are recorded under the parent's run; the child's own script never appears on disk

Seen (leg C; plugin workflow `outer.js` called `workflow('p6:inner', …)`, which succeeded). The session
folder held one run record (`wf_88203be7-c61.json`, `workflowName: "outer"`) and one saved script copy
(the parent's `outer.js`). The child created no run record, no `workflows/scripts` entry and no
`subagents/workflows/` directory of its own; the child's step transcript
(`agent-a578959e0e6337757.jsonl`, meta `workflowPhase: "▸ p6:inner"`) sits in the parent's run directory,
and the parent's `workflowProgress` counts the child's agent (`label: CHILD`). The hook's comparison on
the child's events matched the parent's file: the step is tied to a shipped script, but attribution to
the specific file whose `agent()` dispatched it is lost one level down — the child's `inner.js` appears
as text nowhere in the session folder. Evidence: `leg-C/C.jsonl`, `leg-C/platform/`, `RESULTS.md` C.

## Item 60 — an exit-2 refusal on a step's tool call reaches the step verbatim and ends the run cleanly

Seen (leg D; inline run as in item 58, the hook refusing the step's first Bash call with exit 2 and a
184-character stderr message). The tool call never ran: no `PostToolUse Bash` followed the gated
`PreToolUse`. Both steps saw the message verbatim as the tool's error result (`step-transcripts/
leg-D-I1-…`, `leg-D-I2-…`), neither retried (one gated Bash `PreToolUse` per step), and both returned
the gate text as their schema'd result. The run record reads `status: completed` with both agents
`done`, and the session ended `success`, exit 0. Evidence: `leg-D/D-part*.jsonl`,
`leg-D/platform/wf_8b90ee5d-cce.json`, `step-transcripts/`.

## Item 61 — the improviser's routes a hook can and cannot catch

Seen (leg E, three runs). (1) Renaming an inline script after a shipped workflow changes only the saved
copy's file name, which the comparison never reads: a same-named inline script with different text is
caught by the bytes (legs B, E2). (2) A named run followed by an inline run in one session is caught: the
item-56 tie attributes every step to its own run (E2). (3) The Workflow tool rejects a `scriptPath`
pointing at the plugin's file — `scriptPath must be a script path this tool returned, or a file you can
already read (the working directory or a directory you have added)` — and a rejected call leaves no
records at all (`leg-E3/E3-result.json`; no `workflows/` in the session folder). (4) `scriptPath`
pointing at a copy the model wrote in the project is accepted, the run's text is byte-identical to the
shipped file, and the run is indistinguishable from a shipped run to any byte comparison
(`leg-E3/platform-e3b/wf_95148449-07a.json`); a `scriptPath` run also saves no copy under
`workflows/scripts/`, so during the run a disk-artifact hook has no script text to compare at all
(`cand: []` on every step event) — the record settles it only at run end. The guarantee a hook can give
is therefore exactly "this run's script text is byte-identical to a file the plugin ships"; `meta.name`
and the `name` argument are both spoofable and carry no proof. Concurrent runs and resumed runs were not
probed. Evidence: `leg-E2/`, `leg-E3/`, `RESULTS.md` E.
