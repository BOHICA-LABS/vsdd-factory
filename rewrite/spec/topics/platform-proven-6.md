---
kind: topic
id: platform-proven-6
sources: [BLUEPRINT.md#10]
---

# Round-8 platform probes (items 73 to 83)

Continuation of [[topic:platform-proven-5]] (items 67 to 72). Round 8 ran on 2026-11-25 (its logs are
stamped in UTC: 2026-11-26); an independent check that night read every file, reran the legs of items
73 and 74 whole and ran the paired sessions of item 79. Item 73 extends, and item 76 qualifies, "Also
settled in round 7" there; item 74 extends its item 71, item 80 its item 72 and item 41, item 75 items
14 and 44, item 79 items 7 and 38, item 81 items 11 and 15, item 83 items 6, 12 and 16 (items 1 to 35 are
in [[topic:platform-proven]], 36 to 49 in [[topic:platform-proven-2]]; the open legs in
[[doc:platform]]). Not run: legs P8-12 to P8-14 (the observability stack, 2.1.331 and the CI suites,
Linux). What follows for the design is ledger entries PR8-1 to PR8-7; nothing is settled here. For
every item, unless it says otherwise:

- **Version.** Claude Code 2.1.332, git 2.50.1, macOS 26.5.2 (Darwin 25.5.0, arm64). Not probed: Linux.
- **Mode and flags.** Headless `claude -p`, permission mode `default`, scratch projects, the calls
  the main session's. The plugin `p8`, with a manifest, loaded with `--plugin-dir`;
  `--setting-sources project,local`, `--strict-mcp-config`, `--model sonnet --effort low`, a
  `--max-budget-usd`, `--output-format json`, `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, the
  caller's `CLAUDE*` and `ANTHROPIC*` variables unset. An item names its `--allowedTools` where
  `COMMANDS.md` records them. The Bash sandbox: off through `--settings` (the prober's sessions by
  its own account), but in item 80.
- **Evidence.** `rewrite/spike/probes-round-8/`: `COMMANDS.md`, the prober's `RESULTS.md`, and the
  check's `CHECK.md`, which holds wherever they differ. The check's sessions (`k1` to `k7d`, its
  section 3) are logged outside the repository; it quotes the lines that decide.
- **States.** *Proven*: the check supported the prober's result; the wording is the check's. *As
  corrected*: the check supported it in part, or not as concluded; the item holds what the logs show
  as the check read them. *Seen*: the check's sessions only. What the check did not support is not
  recorded here.

| Item | State | Result in one line |
|---|---|---|
| 73 plugin variables in a typed skill's body | Proven | Both substituted in a typed plugin skill's body; neither set in a Bash child |
| 74 a plugin hook with `onFailure: "block"` | Proven | Past its timeout, or exiting nonzero, it refuses the call; without the key it is cancelled and the call runs |
| 75 Glob from above the state folder | Proven | From the project root it lists the files of a folder `.git/info/exclude` names |
| 76 `last_assistant_message` at a stop | As corrected | On every Agent dispatch seen; missing on steps that ended on `StructuredOutput` |
| 77 memory and plan files | As corrected | A `Write` and a Bash append under the project's memory folder; a `Write` under `plans/` |
| 78 `disableAllHooks`, `env` | Proven | In `settings.local.json` the key stops a plugin's hooks; `env` from `--settings` reaches hooks and Bash |
| 79 a hook's `allow` in the default mode | Seen | Ran an Edit, a Write, an outside Read and a writing compound that the control refused |
| 80 `TMPDIR` under the Bash sandbox | As corrected | `/tmp/claude-<uid>` in a sandboxed Bash child; the per-user folder for hooks and unsandboxed Bash |
| 81 the `cwd` of an isolated step | Proven | Every payload of the step names `<project>/.claude/worktrees/wf_<run>-<n>` |
| 82 a 48,500-byte payload through a step | Proven | Byte-identical at the consumer, on the second full emission; plain ASCII only |
| 83 `PreCompact` with a step in flight | Proven | Fired for the main session's manual compaction; the hook's commit in the state worktree took 0 s |

## Item 73 — plugin variables in a typed skill's body

Proven: the prober, one session (`ed7e2a44`, allowedTools `Read Write Bash`), and the check's rerun
`k1` (`6270d437`, `Read Bash`), each typing `/p8:psk`. Evidence: `P8-1/`,
`plugin-files/skills/psk/SKILL.md`; `CHECK.md`, section 2 (P8-1).

- The body names `${CLAUDE_PLUGIN_ROOT}/methods/probe.md`, a file under `${CLAUDE_PLUGIN_DATA}` and an
  `echo` of both. The check's transcript record of the body, as the model got it, holds the plugin's
  absolute path and `~/.claude/plugins/data/p8-inline` in their place, with no `${CLAUDE_PLUGIN`
  left. Both sessions' tool inputs agree. A typed skill is also prefixed "Base directory for this
  skill: <its folder>".
- For a `--plugin-dir` plugin the data folder is `<config>/plugins/data/<plugin name>-inline`.
- Neither variable is set in a Bash tool child: `printenv` in `k1`, a workflow step's `env` (item 82),
  a sandboxed child (item 80). Both are set in a hook process (the logger's record of its own).
- In the prober's session the model's `Write` into the data folder, and a Bash `mkdir -p … && printf
  … >` there, were refused with both tools allowed: a `PreToolUse` with no `PostToolUse`, both in
  `permission_denials`. The reason is not recorded.
- Not shown: a program that is given the substituted path and writes there itself; a skill the model
  invokes; a forked skill; an installed plugin.

## Item 74 — a plugin hook declared `onFailure: "block"`

Proven: the prober, one session each for the timeout (`2392ec4d`) and the nonzero exit (`4943e13d`);
the check's rerun, four sessions (`k2a` to `k2d`). A plain prompt asking for one `echo`, allowedTools
`Bash`. The hook: a `PreToolUse` command hook with no matcher in the plugin's `hooks/hooks.json`,
`timeout: 2`, `onFailure: "block"`, its script sleeping 30 s or exiting 3 as a variable says.
Evidence: `P8-2/`, `plugin-files/hooks/`; `CHECK.md`, section 2 (P8-2).

- **Past its timeout** (`k2a`). The hook started 0.14 s after the `tool_use`; 1.93 s later the call
  got a `tool_result` with `is_error` and the text `PreToolUse:Bash hook error: [sh
  "${CLAUDE_PLUGIN_ROOT}/hooks/slow.sh"]: timed out; blocking because onFailure is "block"`. No
  `PostToolUse` or `PostToolUseFailure` fired, and the call is in `permission_denials`. The prober's
  session left the same trace.
- **A nonzero exit** (`k2b`). Refused 46 ms after the `tool_use`: "… failed; blocking because onFailure
  is "block"". In the prober's session the model tried twice and was refused twice.
- **Controls.** With the script inert the call ran (`k2c`). The same plugin hook without the key,
  sleeping (`k2d`): a `hook_cancelled` attachment, `timedOut: true`, `durationMs: 2046`, and the call
  ran, as it did past item 71's settings hook, of which only the event, the tool and the timeout are
  recorded.
- The binary's changelog agrees: under the key, "a hook whose call fails blocks the action".
- Not shown: an async hook; an event other than `PreToolUse`; a tool other than Bash; a step's call; a
  hook killed by a signal.

## Item 75 — Glob from above the state folder

Proven, one session (`bc8d4401`), not rerun; allowedTools `Glob`, the working directory the project
root. Evidence: `P8-3/hooklog-part01.jsonl`; `CHECK.md`, section 2 (P8-3).

- The project: a git repository holding `.factory/specs/contract.md` and `.factory/notestate.md`, with
  `.factory` in `.git/info/exclude` by the prober's word (`COMMANDS.md`): no setup command was kept.
- `Glob` with `**/*.md`, and with `.factory/**`, returned both files, once per pattern. `Grep` skipped
  such a folder (item 14); the Glob of item 44 named the folder in its pattern or path.
- Not shown: a working directory outside the project or in a story worktree; a step's call.

## Item 76 — `last_assistant_message` at a stop

As corrected, not rerun. Evidence: `P8-4/workflow/`, `P8-9/`, `P8-10/`, `P8-11/`; `CHECK.md`, section
2 (P8-4).

- **Agent dispatches.** All 21 Agent-tool dispatches of one session (`085c6fca`, allowedTools `Agent
  Bash`) carry the key in their `SubagentStop` payload. The even ones were told to end after a tool
  call and replied with text all the same: a reply that ends after a tool call was never produced.
- **Workflow steps.** The key is missing, not empty, on the four step agents that ended on
  `StructuredOutput` (three in item 83's session, one in item 82's); their `agent_transcript_path`
  lies under `/subagents/workflows/`. A step with no schema that ended in text carries it (item 81's).
- **A compaction agent** carries it (item 83's session; its stop names no agent type).
- Not shown: an Agent dispatch that ends after a tool call; a step that ends on another tool's call.

## Item 77 — how memory and plan files are written

As corrected, one session each, not rerun. Evidence: `P8-5/a-memory/`, `P8-5/b-plan/`; `CHECK.md`,
section 2 (P8-5).

- **Memory** (`8324988c`, allowedTools `Read Write Edit Bash`). Asked to add a fact to memory, the
  session made a `Write` of a new entry file under `<config>/projects/<project slug>/memory/`, then
  appended the entry's index line with a Bash `printf … >> …/memory/MEMORY.md`. Each fired
  `PreToolUse` and `PostToolUse`.
- **Plan** (`1a7e6611`, `--permission-mode plan`, allowedTools `Read Glob Grep ExitPlanMode`). The plan
  file was a `Write` under `<config>/plans/`, with `PreToolUse` and `PostToolUse`, in mode `plan`.
  `ToolSearch select:ExitPlanMode` matched nothing, so no plan was accepted.
- Not shown: a memory update made with `Edit`; memory upkeep the platform starts itself; an accepted
  plan.

## Item 78 — `disableAllHooks`, and `env` from `--settings`

Proven, paired sessions in one project, not rerun. Evidence: `P8-6/`; `CHECK.md`, section 2 (P8-6).

- **`env`** (`b9c69ca7`, allowedTools `Bash`). With `--settings '{"env":{"VSDD_PROBE_R8":"R8ENV-SET"}}'`
  the variable is in the hook process's environment on every event, and a Bash child echoed it.
- **`disableAllHooks`** (`39b79a88`). With `{"disableAllHooks": true}` in the project's
  `.claude/settings.local.json` no hook of the `--plugin-dir` plugin ran: the session, in which a
  Bash call ran, left no hook log. That the file was in place then is the prober's word.
- **The control** (`91372d43`), the same project with neither: every event was logged, and the
  variable is unset in the hook's environment and in the Bash child.
- Documented, not probed: the user-level, `CLAUDE_CONFIG_DIR` and managed settings files; the
  project's `settings.json`; `env` from a settings file; `enabledPlugins`. Not shown: which file wins
  when two set one key.

## Item 79 — a hook's `allow` in the default mode

Seen: the check, two pairs of sessions in fresh projects with no `--allowedTools`. A `PreToolUse` hook
of the plugin answered every call with `permissionDecision: "allow"` when a variable was set. Evidence:
`CHECK.md`, section 2 (P8-7). The prober's pair decides nothing: its control ran in the project its
first leg had edited.

- **With the allow** (`k7a`, `6d77261d`). `hook_success` attachments carry the decision, and four calls
  ran: an `Edit` of a project file, a `Write` of a new one, a `Read` outside the project, and the
  compound `echo PARTA && echo PARTB | tr …`.
- **Without it** (`k7b`, `b688c228`). The `Edit`, the `Write` and the outside `Read` were refused
  ("Claude requested permissions to write to …/notes.md, but you haven't granted it yet."), all three
  in `permission_denials`. The read-only compound ran with no decision at all.
- **A compound with writing parts.** `git add -A && git … commit -q -m chk8 && git log --oneline |
  head -1` ran with the allow, leaving its commit (`k7c`), and was refused without it (`k7d`: "This
  Bash command contains multiple operations. The following part requires approval: …").
- Not shown: the same calls in a dispatched agent or a step (for Bash there: items 7 and 38).

## Item 80 — `TMPDIR` under the Bash sandbox

As corrected: one session (`101814a4`) with `--settings '{"sandbox":{"enabled":true}}'` and no other
sandbox setting, allowedTools `Bash`; the unsandboxed control is the check's `k1`. Evidence:
`P8-8/sandbox/`, `P8-8/data-dir-var/`; `CHECK.md`, section 2 (P8-8).

- A Bash child printed its `TMPDIR` as `/tmp/claude-501`, while the hook processes of the same session
  logged the per-user temporary folder (under `/var/folders/`). With the sandbox off (`k1`) a Bash
  child's `TMPDIR` equals the hook's: the sandbox makes the difference.
- A loopback bind (`socket.bind(('127.0.0.1', 0))`) and `npx --yes cowsay@1.6.0 hi` failed: each left
  a `PreToolUse` with no `PostToolUse`, and the error texts are in the model's reply alone.
- `CLAUDE_PLUGIN_DATA` is unset in a sandboxed child too (`0277ce1c`; item 73).
- Not shown: whether a detached child survives (`nice(5) failed` is the shell's warning for a
  background job, and no file records what became of the child); a write to the npm, Playwright or
  Puppeteer cache, or to the plugin's data folder; any sandbox allowance; a step's call.

## Item 81 — the `cwd` of a step that passes `isolation: 'worktree'`

Proven, one run (`wf_ab3c621c-e82`, session `5946ea6d`), not rerun: the workflow `iso` in a git
project, one typed step with no schema whose `agent()` call passes `isolation: 'worktree'`. Evidence:
`P8-9/workflow/hooklog-part01.jsonl`, `plugin-files/workflows/iso.js`; `CHECK.md`, section 2 (P8-9).

- Every payload of the step agent, its tool calls and its `SubagentStop`, carries `cwd`
  `<project>/.claude/worktrees/wf_ab3c621c-e82-1`. The step's `pwd` and
  `git rev-parse --show-toplevel` print the same path.
- The session's own events (`SessionStart`, the `Workflow` call, `SessionEnd`) carry the project root.
- Not shown: what becomes of the worktree and its branch after the run (no file records it); two
  isolated steps in one run (the suffix `-1` was seen once); a kept worktree.

## Item 82 — a 48,500-byte payload through a step

Proven, one run (`wf_e880bf9d-ca4`, session `38ec0d2d`), not rerun; the check rebuilt the payload and
reproduced its hash. Evidence: `P8-10/relay/`, `plugin-files/workflows/relay-folded.js`,
`plugin-files/bin/p8register`; `CHECK.md`, section 2 (P8-10).

- The one typed step had the payload in its prompt: 500 lines of plain ASCII, 48,500 bytes, with no
  quote, `$`, backslash or non-ASCII character. Told to feed it verbatim to the plugin's
  `bin/p8register`, the step did so through a quoted heredoc in one Bash call, and the program printed
  `bytes=48500` and the payload's own sha256.
- That was the step's second full emission. The first named the program as
  `"${CLAUDE_PLUGIN_ROOT:-~/.claude/plugins}/bin/p8register"` and has no `PostToolUse`: a
  `${CLAUDE_PLUGIN_ROOT}` in a step prompt is not substituted, and the step's Bash has no such
  variable. The step then searched `~/.claude` unasked and emitted the payload again, the path exported.
- Each emission took about eight minutes.
- Not shown: quotes, `$`, backslashes or non-ASCII in the payload; a payload above 50 KB.

## Item 83 — `PreCompact` with a step in flight

Proven, one interactive session, not rerun: `claude` in a tmux pane, allowedTools `Bash Read Glob
Workflow Agent`, in a git project whose `.factory` is a git worktree of another branch. The typed
`/p8:na` started a workflow of three typed steps, each one Bash call (`sleep 12 && echo …`), and
`/compact` was typed while the second was in flight. The session's command line is not recorded.
Evidence: `P8-11/`, `plugin-files/hooks/precompact.sh`; `CHECK.md`, section 2 (P8-11).

- `PreCompact` fired with `trigger: manual` 0.48 s after the second step's `PreToolUse Bash` and 11.6 s
  before its `PostToolUse`. Its payload has no `agent_id` or `agent_type` key.
- The plugin's `PreCompact` hook (timeout 55 s) ran `git add -A` and a commit in the `.factory`
  worktree: return code 0, in 0 whole seconds.
- The step in flight finished (`PostToolUse`, `StructuredOutput`, `SubagentStop`), and the third ran.
- The guard that refused a leading `sleep 240` in round 3 (item 6) refused none of the three, nor six
  like them headless in round 7 (`probes-round-7/leg-B/conc-part*.jsonl`).
- `SessionStart` with `source: compact` followed 49 s after `PreCompact`, 20 s after the last step's
  stop.
- Not shown: an automatic compaction; a step agent's own compaction; a compaction between two steps;
  a state worktree with much to commit; the sleep guard's rule.
