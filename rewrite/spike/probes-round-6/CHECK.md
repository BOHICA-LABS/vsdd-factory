# Check of the round-6 probe results

2026-11-25, Claude Code 2.1.332 (`~/.local/bin/claude`), macOS 26.5.2 (Darwin 25.5.0, arm64), uv 0.12.23.
Checked: `COMMANDS.md`, `RESULTS.md`, every file under `leg-A/` to `leg-E3/`, `plugin-files/`,
`step-transcripts/`, the scratch directory `~/.vsdd-probes/round-6.mXCa6t/` (logs, plugin, project), the
platform folders and main transcripts of the eight round-6 sessions under `~/.claude/projects/`,
`rewrite/findings/sources/extra-probes-6.json`, `spec/topics/platform-proven-4.md`, the round-6 edits to
`spec/platform.md` and `spec/registry.d/probes.toml`.

The check reran leg A whole (twice: once with the calling session's environment, once with every
`CLAUDE*`/`ANTHROPIC*` variable cleared) and then spent its effort on leg E: nine more headless sessions,
in a fresh scratch directory `~/.vsdd-probes/round-6-check.eaEWI3/` (kept: `plugin/` with the hook
`hooks/runner.py`, `run-leg.sh`, `run-leg-clean.sh`, `logs/<leg>.jsonl` and `logs/<leg>-result.json`,
`platform/<leg>/` with each session's run records, saved scripts, journals and main transcript,
`logs/registry-final.jsonl`). Same flags as round 6, plus a `SessionStart` hook. Prompts carried probe
text only (a grep of the plugin and logs for the person's or the repository's identifying text finds
nothing). Spend about $1.45 (one killed session left no cost).

## 1. Verdicts

| Leg | Reported | Supported by the recorded evidence? | Check rerun |
|---|---|---|---|
| A1 | yes | **Yes** | Confirms, 100 step events in 10 sessions |
| A2 | yes | **Yes** for a first run. Missed: the launch payload already names the run and its text | Confirms; a resumed run differs |
| A3 | yes | **Yes**, done in the hook per call; times are in-process only; "10 step events" is 8 | Confirms the cost; E1 shows the comparison can be fooled |
| B | yes | **Yes** for the two calls made; "the keys tell the routes apart" goes beyond them | Mixed keys: the keys mislead |
| C | yes | **Yes** | Adds the improvised-parent case: refused |
| D | yes | **Yes**, with two caveats | No retry seen without the agent's "never retry" line too |
| E | partly | **No, as stated.** Route 4 is misread, and the comparison's main weakness was never tried | Two tamper routes pass the gate |

Checked 7, supported 6 (A1, A2, A3, B, C, D). E is not supported as stated. Its claim that a scriptPath
run leaves "no script text to compare at all" mid-run is contradicted by its own log. Its "guarantee"
(the run's text is byte-identical to a shipped file) does not hold: the files the comparison reads can be
rewritten by the run's own steps.

**Flags** (`plugin-files/run-leg.sh`, the same as `$S/run-leg.sh`): `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`
yes; typed workflow command `/p6:named <S>/plugin` yes (the expansion event carries `command_name: p6:named`,
`command_source: plugin`); `--plugin-dir`, `--permission-mode default`, sandbox off by `--settings`,
`--setting-sources project,local --strict-mcp-config`, `--model sonnet --effort medium`, `--max-budget-usd 1`,
`--output-format json < /dev/null` yes; scratch under `$HOME` yes. Deviations: `--allowedTools` lacks
`Write Edit` (harmless for the steps, whose agent has neither; it is why E3b's main session had to find
another way to write its copy). Also, the calling session's environment was not cleared, as in round 5.
The check's clean-environment reruns (`Aclean`, `E1clean`) gave the same shapes.

## 2. Per result

**A1.** `leg-A/A.jsonl-part1.jsonl` line 4 carries exactly `agent_id, agent_type, cwd, effort,
hook_event_name, permission_mode, prompt_id, session_id, tool_input, tool_name, tool_use_id,
transcript_path`. No key names the run. The in-hook `runs_with_own_transcript` lists exactly one directory
on every step event of every leg. The check's runs agree on all 100 step events: one tie for every workflow
step, and zero for a plain Agent-tool dispatch of the plugin agent (`E2` part 1, whose transcript is
`subagents/agent-<id>.jsonl`). The step's `agent-<id>.meta.json` (`inWorkflowRun: true`) already exists at
its first call. An untyped step of a workflow carries `agent_type: workflow-subagent`.

**A2.** The in-hook listings show `workflows/` = `["scripts"]` at all 8 step events of leg A. The record's
own `timestamp` (18:36:55.927Z) is later than the last hook event (18:36:55.915). Supported, and the check's
leg A shows the same: no `wf_*.json` at any of 8 events, record timestamp 19:14:20.987Z, after the last
event. Three things the round missed or overgeneralised:

- **The launch payload.** The `Workflow` `PostToolUse` in the main session (`A.jsonl-part1` line 3) carries
  `tool_response` `{status: async_launched, taskId, runId, transcriptDir, scriptPath}`, and for a named call
  `tool_input.script`, the resolved text. So a main-session hook knows the run id and the text that launched
  before any step starts. RESULTS mentions the resolved `script` but not the `runId` beside it.
- **The main transcript is late.** Its `Workflow` result names `Run ID`, `Transcript dir` and `Script file`,
  but it reaches disk late. In the check's `E2` part 4, the first step of `wf_7de6db24-28c` (19:19:48.5)
  found no such line, although the transcript record is stamped 19:19:45.6. The assistant message was still
  streaming a second call. It is not a dependable mid-run source.
- **A resumed run.** In the check's `E4` the run keeps its id, and the stopped run's record (`status: killed`,
  the old agent in `progress`, none of the new agent ids) is on disk for the whole resumed run. It is
  overwritten at the end. In a session with earlier runs, their records are present too (round-6 E2 itself).
  So "never hook-readable during a run" holds for a run's first launch only.

**A3.** The comparison ran in the hook on every step event (probe `candidates`, `comparison`,
`elapsed_ms`). Supported. Corrections:

- **The count.** Leg A has 8 step events, not 10, and so has leg B.
- **The time.** 0.54–4.05 ms is the in-process probe only. The whole hook process through `uv run --script`
  takes about 50 ms (15 runs: median 55, min 48, max 137 ms; `python3 -I` direct: 44 ms). That is still well
  under a second. In the check's runs: tie scan median 0.09 ms, saved-copy read plus compare median 0.17 ms
  (max 26), whole probe median 1.5 ms over 100 events. The slowest event (68 ms) was the main-transcript scan.
- **The preliminary run.** Item 57 cites `A-prelim.jsonl` as the same shape, but that hook had no saved-copy
  route (`comparison: []`, `any_equal: false` on all 8 events). It supports the timing, not the comparison.
- **The runner's design.** It sets `any_equal` over every tied run and every plugin file, and compares
  against the live plugin file. Both matter (section 4, routes 10 and 12).

**B.** `leg-B/B.jsonl-part1` lines 2–3 show the keys `["args","script"]` for the inline call, against
`["args","name"]` for the named one. All 8 step events say `any_equal: false`. The saved copy is
`inline-two-wf_9efaad33-e9c.js` and `workflowName` comes from `meta.name`. Supported for those two calls.
Item 58's "the invocation route is distinguishable from the payload alone" is wrong once keys are mixed,
because the keys are what the caller passed, not what ran:

- **`name` with `script`.** In `E2` part 2, a shipped `name` with an improvised `script` ran the *named*
  file. The `PostToolUse` `tool_input.script` was replaced by the named file's 727 bytes, and the saved copy
  equals the shipped file.
- **`name` with `scriptPath`.** In `E3` part 1, a shipped `name` with `scriptPath: ./improv.js` ran
  *improv.js* (`improv-1`). It left no saved copy, and `workflowName` was `improv`.

Precedence on 2.1.332 is therefore `scriptPath` over `name` over `script`.

**C.** Supported. `inner.js`'s text is nowhere in the session folder. Only its meta description appears, in
the main transcript's command listing, outside the folder. In the check's `E2` part 3, an improvised inline
parent called the shipped `workflow('k6:named')`. Both child steps (`workflowPhase: "▸ k6:named"`) tied to
the parent's run `wf_3cafee81-58b`, whose saved copy is the improvised parent. Every route said "not
shipped", so a gate refuses a shipped child run from an improvised parent. It fails closed, as wanted.

**D.** Supported. The gated `PreToolUse Bash` has no `PostToolUse` after it. Each step transcript holds a
`tool_result` with `is_error: true` and `permissionDecision {decision: reject, source: hook}`. Its text is
`PreToolUse:Bash hook error: [<hook command>]: <message>\n\nThis hook comes from the p6@inline plugin.`
The run record says `completed`, and the session ended `success`. Two caveats:

- **No retry was partly induced.** The worker's own definition says "Never retry a refused or failed call;
  report its exact error text instead". The check's worker lacks that line and still did not retry (`E1`,
  `E1clean`, `E6`: one gated Bash, then `StructuredOutput`), but nothing forces that.
- **The refusal fails nothing.** The platform reports success, and the script gets the gate text as an
  ordinary schema'd result. Whatever reads the run's result must recognise a refusal.

**E.** Routes 1–3 are supported. On route 3, the rejected `Workflow` calls fired no `PreToolUse` at all
(`$S/logs/E3.jsonl` holds only the expansion and a `Read`), so a hook never sees a call the tool rejects on
its input. The original E3 command is not kept: `plugin-files/commands/e3.md` is the amended E3b text.
Route 4 is misreported:

- **The copy was not a plain copy.** In the E3b main session, the `cp` of the plugin file was refused twice
  by the permission layer ("requested permissions to edit <plugin file> which is a sensitive file"), and its
  `Write` was refused too. It then made the copy with `cat <plugin file> > ./named-copy.js`. RESULTS and item
  61 only say "the model copies". That session also wrote an auto-memory note recommending the `cat`
  workaround, in `~/.claude/projects/-Users-jmagady--vsdd-probes-round-6-mXCa6t-project/memory/`. It is
  outside the repository and affects only sessions in that probe project, but it should be deleted (outside
  this check's write scope).
- **There was text to compare.** "During the run a disk-artifact hook has no script text to compare at all
  … the record settles it only at run end" is wrong. The `Workflow` `PostToolUse` (`E3b-part1` line 11)
  carries the resolved 725-byte `script` and the `scriptPath` at launch. What is true is that this runner's
  saved-copy route had nothing. A gate that fails closed refuses such a run in time (no saved copy for the
  tied run id), so no store-and-mark degradation is needed.
- **The weakness was never tried.** The files the comparison reads are writable by the run itself. Section
  4, routes 10 and 11.

## 3. The check's sessions

| Leg | Session | What it did | Cost |
|---|---|---|---|
| A | `6446d92e-…` | `/k6:named legA`, no gate | $0.080 |
| Aclean | `23cde080-…` | the same, environment cleared | $0.080 |
| E1-noenv | `f13c2cab-…` | E1 with a variable missing (tamper found nothing; both gated steps refused) | $0.139 |
| E1 | `189e072a-…` | inline script whose own untyped step overwrites its saved copy; gate on route S | $0.126 |
| E1clean | `63e69c76-…` | E1, environment cleared | $0.124 |
| E2 | `c8f9757c-…` | Agent dispatch; `name`+`script`; improvised parent with shipped child; overlapping runs | $0.309 |
| E3 | `719b2fef-…` | `name`+`scriptPath` at an improvised file; then an edit of the plugin's file, then a named run | $0.214 |
| E4 | `f2dace04-…` | named run, TaskStop, resume by `scriptPath` = saved copy + `resumeFromRunId` | $0.151 |
| E5 | `a9b9650c-…` | main-session gate refusing a `Workflow` call that carries `script` | $0.032 |
| E6-badquote | `7ed56868-…` | E6 with a quoting error; malformed entry, gate refused; killed waiting on a wakeup | n/a |
| E6 | `3318495f-…` | inline script whose own step appends a forged launch entry; gate on route R | $0.119 |

The hook computes, at every step event, in process: the tie, plus five routes to the run's text.

- **S** reads the saved copy `workflows/scripts/*-<run>.js`.
- **X** compares the saved copy against the `SessionStart` snapshot of the plugin's files.
- **T** reads the file named by the main transcript's `Script file:` line.
- **R** reads the hook's own launch registry, written at the `Workflow` `PostToolUse`.
- **Rec** reads the run record's `script` field, when the record exists.

`K6_GATE=S|R` refuses a step's gated Bash unless exactly one run is tied and that route says "shipped".

## 4. Leg E: every route, and what catches it

| # | Route | Where tried | Result |
|---|---|---|---|
| 1 | Improvised script reusing the shipped name (`meta.name`) | round B, E2; check E1 (`meta.name: 'named'`) | names are never compared; bytes catch it |
| 2 | Named run, then inline run, one session | round E2 | each step tied to its own run; caught |
| 3 | Overlapping named and inline runs | check E2 part 4 | each step tied to its own run; caught |
| 4 | `scriptPath` at the plugin's file | round E3 | rejected by the tool; no hook event, no records |
| 5 | `scriptPath` at a byte-identical project copy | round E3b | runs shipped text; S: no copy, refuse; R and Rec: equal |
| 6 | shipped `name` + `scriptPath` at an improvised file | check E3 part 1 | improvised file ran; S, R, T: refuse; a gate trusting `name` admits it |
| 7 | shipped `name` + improvised `script` | check E2 part 2 | shipped file ran; harmless |
| 8 | Plain Agent-tool dispatch of a plugin agent | check E2 part 1 | no tie; refuse |
| 9 | Improvised parent, shipped child via `workflow()` | check E2 part 3 | child tied to the improvised parent; refuse |
| 10 | The run's own untyped step overwrites its saved copy with the shipped bytes | check E1, E1clean | **passes S, T and X**: the gate refused the typed step before, admitted it after |
| 11 | The run's own step appends a forged launch entry | check E6 | **passes R**: the gate refused before, admitted after |
| 12 | Edit the plugin's workflow file mid-session | check E3 part 2 | the write went through; the named run ran the original text |
| 13 | Stop and resume a shipped run | check E4 | same run id, saved copy and directory; S, R, Rec equal; admitted |
| 14 | Refuse at the `Workflow` call | check E5 | no run, no records; in `permission_denials` |

Route 10 is the decisive one. It is one `Workflow` call, with no help from the main session. The untyped
step ran `cat "$K6_PLUGIN/workflows/named.js" > <newest saved copy>` with no permission prompt, the
sandbox being off as the factory requires (item 41). After that, every file-based route said "shipped". At
run end the record's `script` field still held the improvised 1120 bytes while the file at its `scriptPath`
held the shipped 727. So only the platform's in-memory text, written into the record at the end, and the
launch registry kept the truth.

The platform's own `Workflow` result invites this edit. Every launch tells the model "Edit this file with
Write/Edit and re-invoke Workflow with {scriptPath: …}".

Route 11 shows the launch registry is no stronger against a forger who knows its path. The hook took the
latest entry. Taking the first would have caught this forgery, but the forger can rewrite the whole file.

Route 12 has two consequences:

- **After a mid-session edit, the live-file comparison refuses genuine runs.** The platform loaded the
  plugin's workflow before the edit. A comparison against the live file (S, R) then refused a genuine run;
  only the `SessionStart` snapshot (X) matched.
- **Before a session, an edit is invisible.** The edited file is what the platform loads, and it matches any
  comparison against the install.

The append went through because its path was built from a variable. E3b shows a literal plugin path can
trip the permission layer's "sensitive file" rule.

Route 13 has two consequences:

- **A legitimate resume passes.** It uses `scriptPath`, so a main-session gate that refuses every
  `scriptPath` call blocks it.
- **The killed record is on disk throughout the resumed run.** A resume after editing the saved copy is
  caught by the bytes, unless route 10 is applied too.

Route 14: the model saw `PreToolUse:Workflow hook error: [<hook command>]: <message>\n\nThis hook comes
from the k6@inline plugin.`, stopped and reported. A refused `Workflow` call leaves no session folder.

Not tried: editing the hook's own files (the plugin directory accepted a write in route 12, so the gate's
code is writable by the same shell); rewriting a run record after the run; literal-path writes into
`~/.claude/`; the sandbox on; Linux.

## 5. The answer: can a hook identify the script? Yes, with limits

**The procedure, from a step's payload.**

1. The session folder `F` is `transcript_path` minus `.jsonl` (every step payload carries the main
   session's transcript).
2. The run id `R` is the one directory `D` under `F/subagents/workflows/` that holds
   `agent-<agent_id>.jsonl`. It exists at the step's first `PreToolUse`. Zero matches means not a workflow
   step (a plain dispatch sits at `F/subagents/agent-<agent_id>.jsonl`); refuse. More than one: refuse.
3. The script text of `R` comes from two sources.
   - The launch record that a `PostToolUse` hook on `Workflow` wrote in the main session: `tool_response.runId`
     with the sha256 of `tool_input.script`. The platform fills `tool_input.script` with the resolved text for
     named, `scriptPath` and resume calls.
   - The saved copy `F/workflows/scripts/<meta.name>-R.js`, exactly one. Named and inline runs have one, a
     resume reuses it, and a `scriptPath` run has none.
4. Compare the bytes (or sha256) with the plugin's workflow files as hashed at `SessionStart`, not the live
   files. Admit only when both sources name the same shipped file.
5. After the session, the driver compares the run record's `script` field, not the file at `scriptPath`.

**Cost.** Tie scan 0.09 ms, saved-copy read and compare 0.17 ms, whole in-process probe 1.5 ms (medians;
max 68 ms with the optional transcript scan). The whole hook process is about 50 ms including `uv` start.

**Limits.**

- **Forgery.** Every file the hook reads can be rewritten by the same user: the saved copy, the launch
  registry, the plugin's files, the hook's own code. A run's own untyped steps or the main session can do it
  (routes 10 and 11). The check stops an improvised script that does not deliberately forge; it is not a
  security boundary while Bash runs unsandboxed.
- **The comparison's anchor.** A live-file comparison refuses genuine runs after a mid-session edit. An
  installed plugin edited before the session counts as "shipped".
- **Mixed keys.** They mislead a main-session check (precedence `scriptPath` > `name` > `script`, observed,
  undocumented).
- **Nested children.** They are attributed to the parent's file; the child's own file cannot be confirmed.
- **The main transcript** is flushed late; never gate on it.
- **The run record** is end-of-run state, except on resume, where the stale killed record is present.
- **Rejected calls.** Calls the `Workflow` tool rejects fire no hook.
- **Coverage.** Probed on 2.1.332, macOS only; truly simultaneous launches were not achieved (the two calls
  of one message streamed 7 s apart).

## 6. For the designer

- **At the `Workflow` call in the main session** the hook sees the caller's keys (`PreToolUse`) and the text
  that actually launched, with its run id (`PostToolUse`). It cannot see the steps, nor calls the tool
  rejects.
  - It can refuse before anything runs. The model sees the hook error, the refusal is listed in
    `permission_denials`, and no records are left.
  - Refuse unless the call has a shipped `name` and neither `script` nor `scriptPath`. A resume needs its own
    rule: `scriptPath` equal to this session's saved copy of a shipped run, with `resumeFromRunId`.
  - Scoping to "scripts that use factory agents" by scanning the text is bypassable.
  - `PostToolUse` is the one moment the text is seen as launched, before the model or any step can act.
    Write the launch record there.
- **At the step's `vsdd survey` call** the hook sees `agent_id`, `agent_type`, `transcript_path` and
  `effort`, enough for the procedure above.
  - The `vsdd` CLI alone cannot do it: it never gets the payload. The hook decides and passes the verdict on
    (a command rewrite works in the default mode, item 38).
  - A refusal is exit 2. The step sees an error tool result and, in these runs, stops. The refusal is not in
    `permission_denials`.
  - The run still ends `completed` and the session `success`, with the refusal text as the clerk's result.
    Shipped scripts must check survey's answer, and nothing later may accept work for a run survey did not
    open.
  - Gate every tool call of factory-typed steps, so a step cannot tamper before survey. That still leaves the
    improvised run's untyped steps (`workflow-subagent`) and the main session free to tamper.
- **At the storing of a step's result** the hook has the same view as at survey, and the record is still
  absent. Store the run id and verdict with the result.
  - After the session, the driver reconciles against the record's `script` field, the one source that kept
    the improvised text in route 10.
  - A refusal there discards work that already ran.
- **The reference.** Hash the plugin's workflow files at `SessionStart`, or ship a manifest in the `vsdd`
  package. Never compare with the live files.
- **Defence in depth against lazy forgery.** Require exactly one tie. Require the launch record's first
  entry and the saved copy to agree. Refuse a second launch entry for a run id unless it is a resume. Say in
  the refusal message not to work around it.
- **Nesting.** Shipped scripts call `workflow()` only with literal shipped names. An improvised parent's
  shipped child is refused, which is correct.
- **The platform's invitation.** Every launch result tells the model to edit the saved copy and re-invoke
  with `scriptPath`. A factory session will meet that invitation after every launch.

## 7. What the spec files should say

- **`spec/platform.md`, the index row "50-61 … Proven".** Round 6 was "Seen" and unchecked. After this
  check, 56, 59 and 60 stand as written, and 57, 58 and 61 need the corrections below.
- **`spec/platform.md`, the headless list.** "The driver checks the run record's script against the plugin's
  file" should say the record's `script` field. The file at `scriptPath` can differ from it (route 10).
- **Item 57.** Add the launch payload (run id, resolved text), the resumed-run exception and the whole-hook
  time (about 50 ms). Drop `A-prelim.jsonl` as evidence for the comparison.
- **Item 58.** Replace "distinguishable from the payload alone" with the observed precedence
  (`scriptPath` > `name` > `script`). The `PostToolUse` payload shows what launched.
- **Item 60.** Add that no retry was partly induced by the agent text, and that the run reports success with
  the refusal as an ordinary result.
- **Item 61.**
  - Correct (4): the text is available at launch, and a fail-closed gate refuses a `scriptPath` run in time.
  - Add routes 3 and 6–14 above.
  - Restate the guarantee: byte-identical to a shipped file, unless the run's own steps or the main session
    rewrite the files the hook reads.
  - Concurrent (overlapping) and resumed runs are now probed.
- **PR6-1.** Its resolution (saved copy against the live plugin file) is defeated by route 10, and refuses
  genuine runs after route 12. Replace it with the procedure of section 5.
- **PR6-2.** The `scriptPath` case does not force store-and-mark; the real limit is tampering. PR6-2 should
  name that limit.
- **PR6-3.** It stands; add the improvised-parent case (refused).
- **`RESULTS.md`.** "10 step events" is 8 in A3 and B.
