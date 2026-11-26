# Platform probes, round 7 — method and commands

2026-11-25, Claude Code 2.1.332 (`claude --version` recorded in the run shell), macOS 26.5.2 (Darwin
25.5.0, arm64), git 2.50.1. Sixteen headless sessions, one interactive session in a tmux pane, one
recorded not-run (Linux). Scratch directory `~/.vsdd-probes/round-7.JcdxM2/` under the home directory,
with `plugin/` (throwaway plugin `p7`), `mkt/` (a local marketplace that serves the same plugin),
projects `project/`, `projt/` (tmux), `projmp/` (marketplace), `projc-c0` … `projc-c4` (leg C),
`logs/`, `scripts/`, `prompts/`, `outside/`. Each leg folder here holds that leg's hook log (splits are
whole records), result JSON, exit code and platform records; `step-transcripts/` holds the tool records
of the workflow steps, extracted with `step-transcripts/extract.py` (round 6's, unchanged).

The plugin `p7` (the exact copy that ran is kept in the scratch directory
`~/.vsdd-probes/round-7.JcdxM2/plugin/` and copied here under `plugin-files/`): round-6's whole-payload
hook logger (env names `P7_LOG`/`P7_WFDIR`, gate code left in, unused) extended with `SessionStart`,
`SubagentStop` and `SessionEnd` hooks; `agents/worker.md` (tools
`Bash, Read, Write, Edit, Glob, Grep, Agent`, model sonnet, effort low, body says to first Read
`${CLAUDE_PLUGIN_ROOT}/methods/probe.md`); `methods/probe.md` (`METHOD-MARKER-R7`); skills `sk`
(`context: fork`, `agent: p7:worker`); commands `c52`, `cfat`, `conc`, `term`, `resume`, `noop`;
workflows `w52` (two steps: Glob/Grep/Read in `.factory/specs`, a Write outside the project, then a
second step re-reading it), `fat` (one step told to make 26 separate Bash calls), `na`/`nb` (three steps
each: `sleep 12 && echo NX<k>-TICK`).

Canonical session (`scripts/run-leg.sh LEG PROJECT PROMPTFILE [SETTINGS|-|NONE] [MODEL] [EFFORT] [CAP]`;
`NONE` omits `--settings`, for the leg that takes its sandbox from the project's settings file):

```
cd "$PROJECT"
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P7_LOG="$S/logs/<L>.jsonl" P7_WFDIR="$S/plugin/workflows" \
claude -p "$(cat "$PROMPTFILE")" \
  --plugin-dir "$S/plugin" \
  --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd 1 \
  --output-format json < /dev/null > "$S/logs/<L>-result.json" 2> "$S/logs/<L>-stderr.txt"
```

Deviations per leg are named below. Sessions, cost as `total_cost_usd`:

| Leg | Session | Prompt | Cost |
|---|---|---|---|
| item 52 | `2b069038` | `/p7:c52 $S/plugin\|$S` | $0.275 |
| item 52, write target corrected | `353b6b37` | `/p7:c52 $S/outside\|$S` | $0.200 |
| item 54 | `787ff3cd` | `/p7:cfat`, cap 0.02 | $0.050 |
| item 36 | `b559acc9` | `/p7:cfat`, from `projmp`, **no `--plugin-dir`**, `P7_WFDIR` at the installed copy, cap 0.06 | $0.063 |
| leg B, two runs | `ece554b9` | `/p7:conc` | $0.261 |
| leg B, SIGTERM | `16940eb8` | `/p7:term`, SIGTERM mid-step-2 (`scripts/term-driver2.sh`) | $0.076 |
| leg B, resume attempt | `f80821c3` | `/p7:resume wf_9a977dad-76a` | $0.024 |
| leg B, resume in new session | `1814abf6` | `/p7:resume wf_9a977dad-76a` | $0.054 |
| leg B, resume after `--resume` | `16940eb8` | `claude --resume 16940eb8… -p "/p7:resume wf_9a977dad-76a"` (no `--plugin-dir`; the resumed session restores its own) | $0.292 |
| leg D, inline improv | `901fe7c6` | prompt-only, no typed command | $0.062 |
| leg D, forked skill | `04ad39b9` | `/p7:sk` | $0.025 |
| leg D, detached job | `b9cd681a` | `/p7:noop`, `--settings` carries a `UserPromptExpansion` hook (`scripts/job-hook.sh`), first try on a plain prompt (`job`) failed to fire the event | $0.011 |
| leg D, hook timeout | `901e4a62` | `run echo TIMEOUTPROBE-R7`, `--settings` carries a `PreToolUse` Bash hook of timeout 2 s sleeping 60 (`scripts/slow-hook.sh`) | $0.022 |
| leg C, c0–c3 | `32edbf63`, `55cff11b`, `b011845c`, `432296f5` | three git commands (in `legc.sh`), sandbox on, allowances in the table of RESULTS | $0.57 in all |
| leg C, c4 | `f59c6275` | as c0–c3, sandbox and allowance from `projc-c4/.claude/settings.json`, no `--settings` | $0.141 |
| item 46 | (tmux, `p7clear5`) | interactive `claude` in `projt` with the plugin; `/p7:term` typed, then `/clear` mid-step (`scripts/clear-driver4.sh`, then `clear-driver5.sh`, the decisive one; `leg-A/clear5.jsonl`, `clear-driver5.log`, panes under `leg-A/panes/`) | interactive |

Three settings-only sessions earlier than the table (a plain prompt, `ack.txt`) are not counted: a plain
prompt fires no `UserPromptExpansion`, so the first detached-job try produced no event (the lesson that
produced `/p7:noop`), and two dry runs failed on missing prompt files.

Item 36's install, before its session: `cp -R $S/plugin $S/mkt/p7`; `claude plugin marketplace add
$S/mkt` (a `.claude-plugin/marketplace.json` naming `source: "./p7"`); `claude plugin install
p7@probe7mkt --scope project` (writes `projmp/.claude/settings.json`,
`enabledPlugins: {"p7@probe7mkt": true}`; the copy lands in
`~/.claude/plugins/cache/probe7mkt/p7/0.0.1`). Uninstalled again after the run. An isolated
`CLAUDE_CONFIG_DIR` was tried first and rejected: `Not logged in · Please run /login` (the login lives
with the machine's own state, and nothing of this probe may touch it), so the marketplace was added to
the user's own config and removed again afterwards.

Prompts and plugin files carry probe text only. Checked with `grep -rl` over this folder for
the marker words of the user's own instruction files, which the orchestrating session keeps, and for
`rewrite/STATE.md` and `dev2/vsdd-factory`: no hit. Whole-file size cap and the
400-character line rule hold everywhere but the hook-log lines, which are single JSON records
(round-6 practice).
