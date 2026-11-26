# Platform probes, round 6 — method and commands

2026-11-25, Claude Code 2.1.332 (`~/.local/bin/claude`), macOS 26.5.2 (Darwin 25.5.0, arm64). Eight headless
sessions in all. Scratch directory `~/.vsdd-probes/round-6.mXCa6t/` (under the home directory), with
`plugin/` (throwaway plugin `p6`), `project/` (a git project), `logs/`. Each leg folder here holds that
leg's hook log, result JSON, exit code and platform records. The exact plugin that ran is under
`plugin-files/` (hooks, agents, workflows, commands; `.claude-plugin/plugin.json` names it `p6`).

The hook (`plugin-files/runner.py`, launched by `run.sh` through uv, stdlib only) logs the WHOLE payload of
every `PreToolUse`/`PostToolUse`, timestamped, to `P6_LOG`. On every step event (payload carries
`agent_type`) it adds a `probe` block computed inside the hook process at that instant: the session folder
(`transcript_path` minus `.jsonl`), listings of `workflows/`, `workflows/scripts/` and
`subagents/workflows/`, the whole content of every `workflows/wf_*.json`, the run records matching the
step's `agent_id`, the saved-copy candidates `workflows/scripts/*-<run id>.js`, and the timed byte
comparison of each candidate against every `*.js` in the plugin's own workflows directory (`P6_WFDIR`).
`P6_GATE=1` (leg D) refuses a step's Bash call with exit 2 when no candidate equals any plugin file.

Session template (`run-leg.sh`; `<S>` is the scratch directory; the one deviation per leg is named there):

```
cd "$S/project"
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P6_LOG="$S/logs/<L>.jsonl" P6_WFDIR="$S/plugin/workflows" \
  P6_GATE="${P6_GATE:-0}" \
claude -p "<prompt>" \
  --plugin-dir "$S/plugin" \
  --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Glob Grep" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort medium --max-budget-usd 1 \
  --output-format json < /dev/null > "$S/logs/<L>-result.json" 2> "$S/logs/<L>-stderr.txt"
```

The project: `git init -b main`, one commit (`README.md`), local identity, no `.claude/` directory, no
settings file. The plugin: `agents/worker.md` (tools `Bash, Read, Glob, Grep`, model sonnet, effort low),
typed steps over `agentType: 'p6:worker'`, workflows `named.js` (two typed steps, one Bash `echo` each),
`inner.js` (one step), `outer.js` (calls `workflow('p6:inner')`), command `b6.md` (starts an inline
workflow), commands `e2.md`/`e3.md` (leg E). Costs observed: A $0.077 and $0.095, B $0.093, C $0.064,
D $0.102, E2 $0.142, E3 $0.064, E3b $0.279; about $0.91 in all.

| Leg | Prompt | Session id | Notes |
|---|---|---|---|
| A | `/p6:named $S/plugin` | `25f6b360-af44-45f1-aa3c-16407ee086eb` | primary run |
| A preliminary | same | `c909ddb9-eab9-400e-9eac-32b67b74efa2` | first timing shape, hook without the saved-copy route |
| B | `/p6:b6` | `62381820-2e6b-4332-ac63-9eb799dc6d96` | inline script, two typed steps |
| C | `/p6:outer` | `78070dd9-c2f9-48dc-8251-6278aac19206` | `outer.js` calls `workflow('p6:inner')` |
| D | `/p6:b6` with `P6_GATE=1` | `18d61f29-c6b7-4f31-a16e-c02405c91c63` | the refusal |
| E2 | `/p6:e2` | `1f71d9a2-9b6e-4c13-94ac-0a1113cfb674` | named run, then inline run, one session |
| E3 | `/p6:e3` | `baaf627b-6ade-40f5-b12b-13bc0e08994d` | `scriptPath` at the plugin file, rejected |
| E3b | `/p6:e3` (amended command) | `e4df7b11-59a3-46ca-b65c-081e471f67c2` | `scriptPath` at a copy in the project |

Hook logs over 16 KiB are split into `-part1`/`-part2`(/`-part3`) at record boundaries, whole records kept
(`A.jsonl-part1.jsonl`, …); nothing else in these folders exceeds 16 KiB. `step-transcripts/` keeps the
tool records of four step transcripts (`extract.py`, reused from round 5, keeps only records holding a
`tool_use` or `tool_result` entry; a `grep` over everything copied here for the marker words of the user's own
instruction files, which the orchestrating session keeps, and for `rewrite/STATE.md` and
`dev2/vsdd-factory` finds nothing). Hook-log lines are single JSON records and can exceed the
400-character rule; nothing else does.
