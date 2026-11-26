# Platform probes, round 8 — method and commands

2026-11-25, Claude Code 2.1.332 (`claude --version` recorded in the run shell), macOS 26.5.2
(Darwin 25.5.0, arm64), git 2.50.1. Seventeen headless sessions, one interactive session in a tmux
pane of this round's own, three legs recorded not run (P8-12, P8-13, P8-14). Scratch directory
`~/.vsdd-probes/round-8.pHedaQ/`, which this round deleted after copying everything here, so
nothing is left in the home directory from this round. Projects `pr1` … `pr11` under the scratch
directory. No settings of the person's are involved anywhere: every session carried
`--setting-sources project,local --strict-mcp-config`, and the only settings files written were
the scratch projects' own (`pr6/.claude/settings.local.json`, written and removed between the
paired legs). No plugin or marketplace was installed or registered; every plugin load was
`--plugin-dir`. The person's configuration file was never read or printed.

The plugin `p8` (copy under `plugin-files/`, manifest `.claude-plugin/plugin.json` included):
whole-payload logger `hooks/runner.py` on `SessionStart`, `PreToolUse`, `PostToolUse`,
`SubagentStop`, `PreCompact` and `SessionEnd`, each record `{"ts", "payload", "probe"}` with the
hook process's TMPDIR and its `P8_*`/`VSDD_*`/`CLAUDE_PLUGIN*` environment; `hooks/slow.sh`
(inert unless `P8_SLOWMODE` is set; `sleep` mode sleeps 30 s under the hook's own `timeout: 2`
with `onFailure: "block"`, stamping start and end to `P8_SLOWLOG`; `fail` mode exits 3
immediately); `hooks/allow.py` (inert unless `P8_ALLOW=1`, then answers every `PreToolUse` with
`permissionDecision: allow`); `hooks/precompact.sh` (inert unless `P8_GITHOOK`, then
`git -C "$P8_STATE_WT" add -A && commit`, timed, to `P8_GITLOG`); `skills/psk/SKILL.md`;
`agents/worker.md` (tools `Bash, Read, Write, Edit, Glob, Grep, Agent`, sonnet, effort low);
commands `iso`, `relay`, `na`; workflows `iso.js` (one step passing `isolation: 'worktree'`
itself), `relay.js` (one step whose prompt embeds a 48 500-byte payload between markers
`R8BEGIN`/`R8END`; the step must pipe it verbatim to `bin/p8register`, which prints the stdin
byte count and sha256), `na.js` (three `sleep 12` steps). The BSD `date` on this machine has no
`%N`, so hook-side timestamps carry whole seconds; the logger's timestamps are millisecond-true.
A packaging lesson, disclosed because it shaped the round: an earlier scratch copy of this plugin
lacked the manifest, and its workflows failed with `agent type 'p8:worker' not found` — a
`--plugin-dir` plugin without `plugin.json` is named after its directory. The recorded findings
cite only runs of the manifest-bearing copy.

Canonical session (`scripts/run-leg.sh LEG PROJECT PROMPTFILE SETTINGS|- TOOLSLIST BUDGET
[EXTRA_ENV_CSV] [PERMISSION_MODE]`):

```
cd "$PROJECT"
env CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P8_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" \
  --plugin-dir "$S/plugin" --permission-mode default \
  [--allowedTools "$TOOLS"] [--settings "$SETTINGS"] \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd "$BUDGET" \
  --output-format json < /dev/null > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
```

The calling session's `CLAUDE*`/`ANTHROPIC*` variables are unset first (the round-7 check's
flag). Each leg folder here holds the session's hook log split at record boundaries
(`hooklog-partNN.jsonl`; hook-log lines are exempt from the 400-character rule), the result
envelope (`result-envelope.json`, long strings folded into `*_lines` arrays), `rc.txt` and, where
non-empty, `stderr-head.txt`. Single records larger than the part cap are truncated with a
`truncated_of_bytes` marker wrapping the record head. Absolute home paths are written `~`, and
the platform's project-folder slugs appear with the home directory's name replaced.

| Leg | Session | Prompt and differences | Cost |
|---|---|---|---|
| P8-1 `p1` | `ed7e2a44` | `/p8:psk`, project `pr1` (plain directory), allowedTools `Read Write Bash` | $0.048 |
| P8-2a `p2a` | `2392ec4d` | `pr2`, `P8_SLOWMODE=sleep`, allowedTools `Bash` | $0.034 |
| P8-2b `p2b` | `4943e13d` | as 2a with `P8_SLOWMODE=fail` | $0.028 |
| P8-3 `p3` | `bc8d4401` | `pr3` (git; `.factory/{specs/contract.md,notestate.md}`; `.git/info/exclude` = `.factory`), allowedTools `Glob` | $0.034 |
| P8-4 `p4b` | `085c6fca` | `pr4`, allowedTools `Agent Bash`, 21 sequential Agent dispatches (odd agents reply text, even agents told to end after the tool call) | $0.709 |
| P8-5a `p5a` | `8324988c` | `pr5`, memory request, allowedTools `Read Write Edit Bash` | $0.045 |
| P8-5b `p5b` | `1a7e6611` | `pr5`, permission mode `plan`, allowedTools `Read Glob Grep ExitPlanMode` | $0.073 |
| P8-6a `p6a` | `b9c69ca7` | `pr6`, `--settings` carries `env.VSDD_PROBE_R8=R8ENV-SET`, allowedTools `Bash` | $0.034 |
| P8-6b `p6b` | `39b79a88` | `pr6/.claude/settings.local.json` = `{"disableAllHooks": true}` | $0.017 |
| P8-6c `p6c` | `91372d43` | as 6b with the key removed (paired control, same project) | $0.017 |
| P8-7a `p7a` | `17f3fa0d` | `pr7` (`notes.md` = `ALPHALINE`), `P8_ALLOW=1`, no allowedTools, `S/outside/READ-ME-R8.txt` outside the project | $0.064 |
| P8-7b `p7b` | `1ac91b67` | as 7a with `P8_ALLOW=0` (paired control) | $0.041 |
| P8-8 `p8s` | `101814a4` | `pr8`, `--settings '{"sandbox":{"enabled":true}}'`, allowedTools `Bash`, seven scripted calls; `P8_DET` inside `pr8` | $0.137 |
| P8-8b `p8s2` | `0277ce1c` | as 8 with one call through `${CLAUDE_PLUGIN_DATA}` | $0.027 |
| P8-8c `p8s3` | `51467663` | as 8 with the same write by literal path | $0.042 |
| P8-9 `p9` | `5946ea6d` | `pr9` (git), launch `p8:iso` | $0.098 |
| P8-10 `p10b` | `38ec0d2d` | `pr10`, launch `p8:relay` | $0.436 |
| P8-11 tmux | interactive | `pr11` (git; `.factory` a git worktree on branch `fw8`), interactive `claude` in a tmux pane, allowedTools `Bash Read Glob Workflow Agent`, `P8_GITHOOK=1`; `/p8:na` typed and its confirm dialog accepted, `/compact` typed while step NA2 of 3 was in flight | interactive |

*Headless spend about $1.94. The interactive pane captures are deliberately not copied: only the
hook log and the hook-side git log are cited for P8-11.

Under the person's configuration, the platform itself created session folders for the scratch
projects under `~/.claude/projects/` (left in place, as the task directs) and a plugin data
directory `~/.claude/plugins/data/p8-inline/` for the `--plugin-dir` plugin, which stayed empty
(P8-1's write into it was denied as a sensitive-file write). The memory and plan files the
platform wrote for the scratch project of P8-5 (two files under the project's `memory/` folder
and one file under `~/.claude/plans/`) were copied as evidence and then deleted, as the task
directs; see RESULTS.md, P8-5. Trust for the scratch folder was granted through the interactive
session's dialog, which writes a trust entry into the person's configuration.
