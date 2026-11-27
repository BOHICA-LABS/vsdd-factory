# Platform probes, round 10, group steps — method and commands

2026-11-27, Claude Code 2.1.332 (`claude --version`, `~/.local/bin/claude`), macOS 26.5.2
(Darwin 25.5.0, arm64), git 2.50.1. Machine load 454 to 556 as warned. Eight headless sessions, no
interactive session. Scratch directory `~/.vsdd-probes/round-10-steps.MI4pe8/` (kept: it holds the
raw hook logs). Legs: P10-13 (twice, first, per the brief), P10-4 (twice), P10-5 (twice), P10-6.

Plugin `p10s` (`$S/plugin`, `$S` is the scratch directory; the exact copy that ran): whole-payload
logger `hooks/log.py` on `SessionStart`, `PreToolUse`, `PostToolUse`, `SubagentStart`,
`SubagentStop`, `SessionEnd` (record `{"ts", "event", "payload", "probe"}` to `P10_LOG`; and, when
`P10_WATCH=1`, on every tool and subagent event it reads the session folder's `workflows/wf_*.json`
at that instant and appends a reduced `runrec_at_event`: folder listing, per record its size and
status, every `workflow_agent` entry reduced to index/label/agentId/state/agentType, the entry whose
`agentId` equals the payload's `agent_id`, and the first entry whose label matches
`^spike \d+: `), and `hooks/allow.py` answering every `PreToolUse` with `permissionDecision: allow`
when `P10_ALLOW=1`. Agent `w` (tools `Bash, Read, Write`, model sonnet, effort low); workflows
`adm.js` (two sequential steps, labels `spike 7: probeKey` and `controlLabel two`, one Bash echo and
one StructuredOutput each), `bud.js` (script probes `typeof budget`, `budget.total`,
`budget.remaining()`, `Object.getOwnPropertyNames(globalThis)`, then one echo step),
`schem.js` (one step, schema `data: {type: "object"}`, prompt names two data fields verbatim),
`wid.js` (twenty steps in one `parallel()`, each: Bash echo, Write `wid-<i>.txt`, Bash echo,
StructuredOutput); typed commands `adm`, `bud`, `schem`, `wid`.

Project `$S/proj`: `git init -b main`, one commit, local identity
`Round Ten Steps <round10-steps@example.invalid>`, no `.claude/` directory.

Launcher `$S/scripts/run.sh STEM PROMPT BUDGET PROJECT`, the round-9 canonical flags:

```
cd "$PROJ"
env -u <names> CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P10_ALLOW=1 P10_WATCH=1 P10_LOG=... \
  claude -p "$PROMPT" \
  --plugin-dir "$S/plugin" --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd "$BUDGET" \
  --output-format json < /dev/null > logs/STEM-result.json 2> logs/STEM-stderr.txt
```

Environment of every probe session: the launching session's own variables were removed by name, each
launcher unsetting all sixteen names present in this shell — `ANTHROPIC_CUSTOM_HEADERS, CLAUDE_CODE_
AUTO_MODE_SERVER, CLAUDE_CODE_BRIDGE_SESSION_ID, CLAUDE_CODE_CHILD_NOTES_DIR,
CLAUDE_CODE_CHILD_SESSION, CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_EXECPATH,
CLAUDE_CODE_MAX_OUTPUT_TOKENS, CLAUDE_CODE_MAX_THINKING_TOKENS, CLAUDE_CODE_MESSAGING_SOCKET,
CLAUDE_CODE_MESSAGING_TOKEN, CLAUDE_CODE_SESSION_ATTENDED, CLAUDE_CODE_SESSION_ID,
CLAUDE_EFFORT, CLAUDE_PID, CLAUDECODE` (names only recorded; no value of any of them appears in a
command, file or result here). No leg studied the environment itself, so no leg ran unstripped.

| Stem | Prompt | Budget | Leg | Cost |
|---|---|---|---|---|
| admA | `/p10s:adm` | 1 | P10-13, run 1 | $0.084 |
| admB | `/p10s:adm` | 1 | P10-13, run 2 | $0.068 |
| bud | `/p10s:bud` | 1 | P10-4, run 1 | $0.057 |
| bud2 | `/p10s:bud` | 0.05 | P10-4, run 2 (cap stop) | $0.059 |
| schem | `/p10s:schem` | 1 | P10-6, **voided** (see below) | $0.089 |
| schem2 | `/p10s:schem` | 1 | P10-6, valid run | $0.047 |
| wid | `/p10s:wid` | 3 | P10-5, run 1 | $0.816 |
| wid2 | `/p10s:wid` | 3 | P10-5, run 2 | $0.793 |

Total $2.01. Every session's envelope `subtype: success` except bud2
(`error_max_budget_usd`: the 0.05 cap stopped the session after the workflow had completed; the run
record is `completed`, which is what the leg needs).

Voided run: the first schem prompt said "the two keys its method names"; the model read that as a
JavaScript question about function-valued properties (`Object.keys`) and the step never called
StructuredOutput. The prompt was rewritten to name the two data fields verbatim and the leg rerun
(`schem2`). The voided run's log stayed in `$S/logs/` and is not evidence.

## Deviation on P10-5, recorded by the check (CHECK.md section 2, P10-5)

The plugin's `wid.js` (above, and as copied under `plugin-files/workflows/wid.js`) passed promises to
`parallel()`; wid2's named run `wf_6b462e11-cad` failed with "parallel() expects an array of functions,
not promises". In both sessions the main model edited the saved copy under the session folder
(`jobs.push(() => agent(…))`) and ran it — by `resumeFromRunId` (wid) and by `scriptPath` (wid2). The
result reported for P10-5 holds for that corrected script, which the run records' `script` fields hold:
the two scripts that actually ran are copied under `P10-5/` as
`wid-script-that-ran-wf_93dec72d-8a4.js` and `wid2-script-that-ran-wf_648d4eed-f7c.js` (the `script`
fields of the two completed run records; identical text, thunks instead of promises).

Reduction (`$S/scripts/reduce_all.py`): the JSONL files here are reduced hook logs (whole payloads of
selected events plus the `runrec_at_event` snapshots), home directory written `~`; no session
transcript, no status line, no value of an environment variable, no field naming a credential. Of the
copies beside this file, `run.sh` and `plugin-files/` are byte-identical to what ran, while
`reduce_adm.py` and `reduce_all.py` differ from the scratch originals only in redacted lines (the home
read as `os.environ["HOME"]`, the project slug's `<home>`). Long
lines are hook-log records (exempt from the 400-character rule); every file is under 16 KB. The
platform created, for this scratch project: eight session folders under
`~/.claude/projects/-Users-<home>--vsdd-probes-round-10-steps-MI4pe8-proj/` (left in place) and one
empty project `memory/` directory (removed after the round). Nothing was installed or registered; the
plugin ran by `--plugin-dir` alone. Also written by the platform and reported by nobody (`CHECK.md` section 5):
`skillUsage`/`pluginUsage` entries for `p10s*` in the configuration file (names counted, nothing printed),
task outputs under `/private/tmp/claude-501/<probe slug>/<session>/tasks/`, and the empty
`~/.claude/plugins/data/p10s-inline/`, which is this group's.
