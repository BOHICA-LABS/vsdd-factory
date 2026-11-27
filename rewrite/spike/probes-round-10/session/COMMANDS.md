# Platform probes, round 10 — session group: method and commands

2026-11-27, panes 13:05 to 13:34 local (19:05 to 19:34 UTC), Claude Code 2.1.332 (`claude --version`),
macOS 26.5.2 (Darwin 25.5.0, arm64). Scratch directory `~/.vsdd-probes/round-10-session.6ACe2C/`
(`$S`, kept; the evidence here was copied out of it). Legs: P10-9 in four interactive tmux panes
(arms A1 = `arm-A-sample1`, A2 = `arm-A-sample2`, B1 = `arm-B-attempt1`, B2 = `arm-B-attempt2`) and
P10-7 and P10-8 as three headless sessions. This `COMMANDS.md` and the `RESULTS.md` beside it were
written after the round, from the scratch logs and the round's check (`../CHECK.md`); the session
group itself wrote neither. No interactive session besides the panes, no leg of another group.

Plugin `p10` (`$S/plugin/p10`, ran by `--plugin-dir` alone, nothing installed or registered):
whole-payload logger `hooks/runner.py` on `SessionStart`, `PreToolUse`, `PostToolUse`, `SubagentStop`,
`SessionEnd` — each record `{"ts", "payload", "probe"}` appended to `P10_LOG`, the `probe` field
carrying the hook process's pid, the NAMES of its `CLAUDECODE`/`CLAUDE_*` variables (never a value)
and the value of the probe's own literal variable `R10P7` (empty when unset), whose provenance P10-7
traces. Agent `worker` (tools `Bash, Read, Write, Edit, Glob, Grep`, sonnet, effort low). Commands
`clearA`/`clearB` driving workflows `clearA.js` (one step whose single Bash call is
`sleep 45; echo ARM-A-STEP1-SLEPT`, so the clear can land while the call is in flight) and `clearB.js`
(two steps `SB1`, `SB2` with a 45-second `setTimeout` pause between them). Copied into this folder:
both commands and both workflows under `P10-9/`.

## Panes (P10-9)

Each pane ran the launcher kept as `pane-command.sh` in its arm folder (restored here from
`$S/notes/paneA.sh`, `paneA2.sh`, `paneB.sh`; the same script ran both B attempts, its second run
recreating the `9B-*` log and names files after B1's were set aside as `9B-attempt1-*`): it strips the
launching session's fifteen names (below) with `env -u`, records the names only in
`logs/9<arm>-removed-names.txt`, then starts `claude` bare on the pty in `$S/project9` (one-commit git
repository, its commit by `probe <probe@example.invalid>`; no identity in its own config, and the pane
launchers set no `GIT_CONFIG_GLOBAL`) with `--permission-mode default --allowedTools "Workflow Agent
Bash Read Write Edit Glob Grep" --settings '{"sandbox":{"enabled":false}}' --setting-sources
project,local --strict-mcp-config --model sonnet --effort low --max-budget-usd 1` and
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P10_LOG=$S/logs/<arm>-hooklog.jsonl`. Trust dialog accepted in
the first pane. No file here holds the typed text of either arm. In arm B the Workflow call is the
first tool call, as when a typed `/p10:clearB` expands. In arm A the hook logs show the model's own
Skill call `{"skill": "p10:clearA"}` before the Workflow call in both samples, so arm A's typed text
was not the bare command (it is in the platform's transcripts, which this record does not copy);
Skill was not in `--allowedTools`, so A1's Skill call waited about eight minutes (19:10:09 to
19:18:15 UTC) on
the pane's permission dialog, whose acceptance wrote `project9/.claude/settings.local.json` (allow
`Skill(p10:clearA)`, 13:18 local) — the file that auto-approved A2's call (0.4 s). The pane's
session was cleared with the platform's own `/clear` at the moment the arm's plan chose — while the
step's Bash call was in flight (arm A), between the steps (arm B; B1's clear came too late, after the
run, B2's landed in the pause). Per arm the folder here holds the redacted hook log, the launcher and
the removed-names list.

## Headless sessions (P10-7, P10-8)

Launcher `head-<leg>.sh` (copied under `P10-7/` and `P10-8/`), the round-9 canonical flags:

```
cd "$PROJ"
env -u <each of the fifteen names> \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P10_LOG="$S/logs/<leg>-hooklog.jsonl" \
  claude -p "$(cat "$S/prompts/<leg>.txt")" --plugin-dir "$S/plugin/p10" \
  --permission-mode default --allowedTools "<tools>" \
  --settings '{"sandbox":{"enabled":false}}' --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd 1 --output-format json < /dev/null \
  > "$S/logs/<leg>-result.json" 2> "$S/logs/<leg>-stderr.txt"
echo $? > "$S/logs/<leg>-rc.txt"
```

| Leg | Project | Extra environment | allowedTools | Prompt | Cost |
|---|---|---|---|---|---|
| `p107a` | `$S/project7` | `ZDOTDIR=$S/zdot`, probe git config | `Bash` | `p107.txt`: one Bash call, `bash probe7.sh` | $0.018 |
| `p107b` | `$S/project7` | as `p107a` without `ZDOTDIR` (control) | `Bash` | as `p107a` | $0.034 |
| `p108` | `$S/project8` | probe git config | `Grep` | `p108.txt`: two Grep calls, patterns `R10-`, root and `.claude` | $0.025 |

The probe's own `GIT_CONFIG_GLOBAL=$S/notes/gitconfig` and `GIT_CONFIG_SYSTEM=/dev/null` isolate the
git identity in every headless leg. `project8` carries a linked worktree under
`.claude/worktrees/keeper` (prepared before the session, no exclude or ignore line naming it) with
marker files, and a plain `.claude/plain/` directory as contrast. `$S/zdot/.zshenv`, `.zprofile`,
`.zlogin` and `.zshrc` each export a distinguishable literal into `R10P7` (`R10-ZSHENV`, `R10-ZPROFILE`,
`R10-ZLOGIN`, `R10-ZSHRC`) and append one `file|pid|timestamp` line through `notes/log-one.sh` to
`notes/startup-trace.txt`; the folder is copied as `P10-7/zdot/`. The probers never read, printed or
changed a start-up file of the person, but the platform's snapshot sourced the person's `~/.zshrc` in
both arms (the isolation caveat of CHECK.md section 5). Cost of the three headless sessions
$0.076 in all; the panes' spend is on the pane sessions.

## Environment removal (names only; values never recorded)

The same fifteen names in every leg of this group (all groups removed at least these, CHECK.md
section 5) — the launching session's `CLAUDECODE`/`CLAUDE_*`
variables — removed per leg by `env -u`, each leg's list kept as `<leg>-removed-names.txt`:
`CLAUDE_CODE_AUTO_MODE_SERVER, CLAUDE_CODE_BRIDGE_SESSION_ID, CLAUDE_CODE_CHILD_NOTES_DIR,
CLAUDE_CODE_CHILD_SESSION, CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_EXECPATH,
CLAUDE_CODE_MAX_OUTPUT_TOKENS, CLAUDE_CODE_MAX_THINKING_TOKENS, CLAUDE_CODE_MESSAGING_SOCKET,
CLAUDE_CODE_MESSAGING_TOKEN, CLAUDE_CODE_SESSION_ATTENDED, CLAUDE_CODE_SESSION_ID, CLAUDE_EFFORT,
CLAUDE_PID, CLAUDECODE`.

## Copies here and redactions

Per leg: the hook log (`<leg>-hooklog.jsonl`; P10-9's split into parts as the round's reducer packs
them, single JSON records may exceed 400 characters), the result envelope (`<leg>-result.json`, the
`credential_expires_at` key removed, strings over 300 characters folded into arrays of
≤300-character chunks so no line exceeds 400), the removed-names list (names only). `plugin-files/`
is the whole plugin `p10` as it ran. `P10-7/` also holds `startup-trace.txt`, the `zdot/` folder, the
prompt, the probe script `probe7.sh` with its logger helper `log-one.sh` (copied with the home
written `$HOME`) and the isolated `gitconfig` (identity `probe@example.invalid`); `P10-8/` the
prompt; the `head-*.sh` launchers and the `P10-9/*/pane-command.sh` files are copies of what ran with
the home directory written `$HOME`. The four `*.unused` files in `P10-7/zdot/` are one-line comment
drafts of the four start-up files; nothing read them. Two boundary records: the copied
`arm-B-attempt2` log ends with a `SessionEnd` for session `688d87cd` — B1's post-clear session,
whose record landed in the recreated `9B` log — and A1's own final `SessionEnd` went to a new
`$S/logs/9A-hooklog.jsonl` that is not copied here. Home paths in payload copies are written `~` and
platform project-folder slugs `-Users-<home>-…`. No transcript, no terminal capture, no value of any
removed variable appears here. The platform created, for these scratch projects, session folders
under the platform's project root (slugs
`-Users-<home>--vsdd-probes-round-10-session-6ACe2C-project7/8/9`, left in place) and an empty
`memory/` folder in each of the three (left in place, CHECK.md section 5); a trust entry for
`project9` came from the pane's dialog. Also written by the platform and reported by nobody:
`skillUsage`/`pluginUsage` entries for this group's `p10*` probes in the configuration file (names
counted, nothing printed) and task outputs under `/private/tmp/claude-501/<probe slug>/<session>/tasks/`
(CHECK.md section 5). Panes were killed at the round's end; `$S` is kept until the round's check passes.
