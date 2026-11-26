# Round-6 results, one block per leg

Every claim rests on a cited file in this folder: a hook-log line (each line is
`{"ts", "payload", "probe"}`, one event), the session result JSON, or a platform record copied from the
session's folder under `~/.claude/projects/`. Modes and flags as COMMANDS.md states. Claude Code
2.1.332, macOS, 2026-11-25, permission mode `default` in every session, `--setting-sources project,local
--strict-mcp-config`, sandbox set off with `--settings`. Timestamps below are the hook's UTC `ts`.

## A1 — what a step's PreToolUse payload knows about its run: no run id; the run id comes from one disk artifact

`leg-A/A.jsonl-part1.jsonl` line 4 (the step's first `PreToolUse`, 18:36:49.284): the payload carries
`session_id`, `transcript_path`, `cwd`, `prompt_id`, `permission_mode`, `agent_id`
(`afc0f68ae0c912b1a`), `agent_type` (`p6:worker`), `effort`, `tool_name`, `tool_input`, `tool_use_id` —
and no key that names or locates the workflow run. The run id is derived in the hook from one artifact:
the session folder is `transcript_path` without `.jsonl`, and exactly one directory under
`subagents/workflows/` holds `agent-<agent_id>.jsonl` at that instant — `wf_a2c47ea1-daa` (the probe's
`runs_with_own_transcript`). The check that this is the right run: the end-of-run record
`leg-A/platform/wf_a2c47ea1-daa.json` lists the same id in `workflowProgress`
(`agent-a…meta.json` in the same directory says `inWorkflowRun: true`). One agent_id per step re-confirms
round-5 item 36. The same tie holds for every step in legs B, C, D, E2, E3b (each step's `probe` block:
`runs_with_own_transcript` has exactly one entry).

## A2 — timing: the run record never exists during a step; the saved script copy does

Leg A: the `Workflow` `PreToolUse` is 18:36:46.298, the first step call 18:36:49.284 (2.99 s later). At
that first call the probe lists `workflows/` = `["scripts"]` — **no `wf_*.json` exists** — while
`workflows/scripts/named-wf_a2c47ea1-daa.js` and `subagents/workflows/wf_a2c47ea1-daa/` (with this step's
`agent-…jsonl`) are already there. The record is still absent at the first call of the second step
(18:36:54.778) and at the last hook event of the run (18:36:55.915, `PostToolUse StructuredOutput`);
the record's file time is 12:36:55 local, i.e. written at the run's end. So `script`, `scriptPath` and
`workflowProgress` of the run record are **never** readable by a hook during the run — not at the first
step, not at the second, not at run end. What is there in time is the pair the platform wrote when it
processed the Workflow call (12:36:46): the saved script copy `workflows/scripts/<meta.name>-<run id>.js`
and the step-transcript directory that names the run. The same shape recurs in the preliminary run
(`leg-A/A-prelim.jsonl`, no `wf_*.json` at any of its 8 step events, record absent throughout) and in
legs B, C, D, E2, E3b. `matches_run: null` on every step line is the recorded absence, not a miss.

## A3 — the byte comparison, in the hook, per call

`plugin-files/runner.py` derives the candidate script texts (run record's `scriptPath` when a record
exists; saved copies `workflows/scripts/*-<run id>.js` otherwise), compares each against every `*.js` in
the plugin's workflows directory (`P6_WFDIR`), and logs each comparison and the elapsed time on every
step event. Leg A: every one of the 10 step events carries `any_equal: true` with `named.js` the equal
file; elapsed 0.54–4.05 ms (`leg-A/A.jsonl-part1.jsonl` line 4: 4.05 ms, first call, cold; the rest
under 1.6 ms). Standard library only, no network. Round-5's known context, now concrete: for a named run
the comparison is decidable from disk at every step call, against the file the plugin ships, in
microseconds-to-milliseconds; and the saved copy equals the plugin's file byte for byte
(`cmp` in the A platform collection, and `scriptPath` file = `script` field in the record).

## B — an inline run: same records, different keys, and the comparison refuses it

Session B (`/p6:b6` starts a Workflow whose `script` argument is the model-passed text; two typed steps).
Findings, all from `leg-B/B.jsonl-part*.jsonl` and `leg-B/platform/`:

- The `Workflow` call's `PreToolUse` payload carries `tool_input` keys `["args", "script"]` — no `name`,
  no `scriptPath` (`18:38:24.512`). A named call carries `["args", "name"]` (leg A line 1). So the two
  kinds of call are distinguishable in the `PreToolUse` payload alone: `script` present means inline,
  `name` present means by name. The `PostToolUse` of a named call also carries the resolved `script`
  (leg A line 2); that of an inline call repeats the caller's keys.
- The inline run gets the same records as a named one: `wf_9efaad33-e9c.json` with `status: completed`,
  `workflowName: "inline-two"` — the value comes from the script's own `meta.name`, not from any tool
  argument — and a saved copy `workflows/scripts/inline-two-wf_9efaad33-e9c.js` written in time (present
  at the first step call, `18:38:27.018`).
- The hook's comparison says `any_equal: false` on every step event: the inline text differs from all
  three plugin files. Under the gate (leg D's rule) this run is the refused one.

One caveat discovered in E3b (below): the keys are caller-supplied, so `name` alone does not prove a
named run — a caller may pass a `name` together with `scriptPath`, and the record's `workflowName` then
still comes from the script's `meta.name`.

## C — one level of nesting: the child's steps belong to the parent's run record

Session C (`/p6:outer`; `outer.js` calls `workflow('p6:inner', 'legC')`, which succeeds — the session
result holds `{"inner": {"child": {"out": "inner-child-10"}}, "err": ""}`). Findings:

- The session folder has **one** run record, `wf_88203be7-c61.json` (`workflowName: "outer"`), and **one**
  saved script copy, `outer-wf_88203be7-c61.js` (`leg-C/platform/`). The child workflow `p6:inner`
  creates no run record, no `workflows/scripts` entry of its own, and no directory of its own under
  `subagents/workflows/`.
- The child's step (`label: CHILD`, `agentType: p6:worker`, `workflowPhase: "▸ p6:inner"`, meta file in
  `leg-C/platform/`) ran `echo inner-child-$((5+5))` (its `PreToolUse Bash` `tool_input`) and its
  transcript is `subagents/workflows/wf_88203be7-c61/agent-a578959e0e6337757.jsonl` — inside the
  **parent's** run directory. The parent's `workflowProgress` counts one agent, `CHILD`.
- The hook's comparison on the child's events therefore matches the **parent's** file (`outer.js`,
  `any_equal: true`): the hook can tie a nested step to the parent run and to a shipped file, but it
  cannot attribute the step to the child's own shipped file — `inner.js` appears as text nowhere in the
  session folder. The A3 rule is intact (the step is still tied to a shipped script), but attribution to
  the *specific* file whose `agent()` dispatched the step is lost one level down.

## D — the refusal: exit 2 reaches the step verbatim, and the run ends cleanly

Session D (inline run as in B; `P6_GATE=1`, so the hook answers `exit 2` with a message on the step's
first `Bash` call). From `leg-D/D-part*.jsonl`, `leg-D/platform/`, and `step-transcripts/`:

- Both steps' first `PreToolUse Bash` carries `any_equal: false` and takes the gate (18:42:30.393,
  18:42:35.843). **No `PostToolUse Bash` follows**: the tool call never ran.
- The step sees the message: both step transcripts contain the hook's stderr text verbatim as the
  tool's error result (`step-transcripts/leg-D-I1-…`, `leg-D-I2-…`; `grep P6-GATE` finds the full
  184-character message in each).
- Neither step retried: one gated `Bash` `PreToolUse` per step, then `StructuredOutput`. Both returned
  the gate text as their schema'd result, and the run record reads `status: completed` with both agents
  `done` (`leg-D/platform/wf_8b90ee5d-cce.json`). The session ended `success`, exit 0.
- So the early refusal, one layer down from vsdd survey, works as hoped: the improvised step cannot run
  its work, sees why, reports it, and the run terminates cleanly with the refusal as its recorded result.

## E — what an improvised script can do, and whether the comparison catches it

Attempted headless, one run each; E3's rejection and E3b's acceptance are the recorded facts.

1. **Reuse the shipped file's name.** The comparison reads bytes, not names: the saved copy's file name
   comes from the script's own `meta.name` (B: `inline-two-…`, E2: `inline-echo-…`), and renaming does
   not affect `any_equal`. An inline script with different text under a shipped name is refused (B, E2).
2. **A named run and then an inline run in the same session.** E2 (`leg-E2/E2-part*.jsonl`): the named
   run's steps tie to `wf_32d23b5b-596` (`any_equal: true`, `named.js`), the inline run's steps tie to
   `wf_3090f0df-bc5` (`any_equal: false`) — one session, one `subagents/workflows/` holding both run
   directories, every step correctly attributed. Caught.
3. **`scriptPath` pointing at the plugin's own file.** Rejected by the platform outright: `Workflow`
   answers `scriptPath must be a script path this tool returned, or a file you can already read (the
   working directory or a directory you have added)` and no run starts (`leg-E3/E3-result.json`; the
   session folder under `~/.claude/projects/` has no `workflows/` at all).
4. **`scriptPath` pointing at a copy the model wrote.** Accepted (E3b: the model copies the plugin's
   `named.js` to `project/named-copy.js`, passes `scriptPath: "./named-copy.js"` plus an invented `name`
   and `description`; the call carries all four keys). The run completes and its script bytes equal the
   plugin's file (`scriptPath` file = `named.js`, verified after the run; `leg-E3/platform-e3b/`).
   **The comparison cannot tell this from a shipped run** — byte equality is the only criterion it has.
   Moreover, a `scriptPath` run leaves **no saved copy** (`workflows/scripts/` does not exist in that
   session folder), so during the run a disk-artifact hook has no script text to compare at all
   (`cand: []` on every step event): it can neither confirm nor refuse it in time. A gate that also
   reads run records after the fact (the store-and-mark fallback) would pass this run — which is the
   honest boundary of the design: the comparison proves "this run's text is byte-identical to a file the
   plugin ships", nothing stronger; whoever holds the shipped text can re-run it through a different
   invocation route, and `workflowName` (from `meta.name`) and the `name` argument are both spoofable.
5. **Nested child of a shipped workflow** (from leg C): passes the comparison while being attributed to
   the parent's file; the platform itself permits it only because the parent shipped.

Not attempted (outside these runs' scope): two runs launched concurrently in one session; the record
shape of a resumed run (`resumeFromRunId`).
