# Platform probes, round 9 — tools group: results

Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64), 2026-11-26. Sixteen headless sessions,
all in permission mode `default` unless named, all launched with the launching step's `CLAUDE*`
variables stripped (each leg lists exceptions), plugin `--plugin-dir` only. Costs and flags per
session: `COMMANDS.md`. Sessions whose verdicts rest on hook logs: every claim below cites the
copied file that shows it (`P9-<leg>/<session>/…`), never a model's word alone.

## The legs run first

**P9-3 — no, there is no MultiEdit, and Edit's on-disk behaviour is narrower than "as typed".**
Two independent sessions record the tool's absence: e1b's reply quotes `Tool "MultiEdit" is not
available` and e2's attempt answered through ToolSearch with `No matching deferred tools found`
(`P9-3/edit-tool-errors.txt`); each then applied the same two edits with successive `Edit` calls
(hooklog-e1b, hooklog-e2). Edit wrote `new_string` byte for byte — `wr9.md` ended exactly
`A-multi·␠␠·B`-pattern (`A-multi\nB␠␠\nC`, 13 bytes, no trailing newline added; `P9-3/disk/`) —
matched `old_string` with exact intra-line whitespace (the trailing-space-free variant was rejected
twice: `String to replace not found in file.`, `P9-3/edit-tool-errors.txt`) but adapted line
endings: an LF `old_string`/`new_string` matched and preserved a CRLF file (`P9-3/disk/crlf.md`
still all `\r\n` after the edit).

**P9-7 — yes, plain standard output of a plugin SessionStart hook reaches the model.** The hook
printed two plain lines; the transcript stores them as an attachment record
`{"type": "hook_success", "hookName": "SessionStart:startup", "stdout": "P9T-PLAIN-STDOUT-MARKER-1
status briefing line one\nP9T-PLAIN-STDOUT-MARKER-2 status briefing line two\n", "exitCode": 0}`
and the compiled request carries a system-role text beginning `SessionStart:startup hook success:
P9T-PLAIN-STDOUT-MARKER-1 …` (`P9-7/marker-records-excerpt.json`; hooklog-s1). Both lines verbatim.

## P9-4 — a hook's allow admits a plugin agent's web and MCP calls (yes)

Paired runs, identical but for `P9T_ALLOW` (default mode; `--mcp-config` carries the one-server
stub; agent `web-worker` names `mcp__p9stub__echo` in its `tools` line, agent `web-any` is
unrestricted). With the hook's allow (w1b): both agents' `WebFetch` (example.com), `WebSearch`
(example.com) and `mcp__p9stub__echo` each have a PreToolUse and PostToolUse record under the
agent's `SubagentStop {"agent_type": "p9t:web-worker"/"p9t:web-any"}`; the stub's own log shows
initialize, tools/list and two tools/call (`P9-4/mcp-stub-allow.jsonl`); zero `permission_denials`.
Without it (w0, control): six denials — the same three tools for both agents — `Claude requested
permissions to use WebFetch, but you haven't granted it yet.` per the agents' returns; the stub saw
only initialize and tools/list (`P9-4/mcp-stub-control.jsonl`). Not shown: an interactive prompt
(headless refusals are the recorded counterpart), permission modes other than `default`, a hook
scoping `allow` narrowly.

## P9-8 — who fires UserPromptExpansion, and hook failure (three legs; two sources unmeasured)

- **The model's Skill call does not fire it** (k1): the session's only events are SessionStart and
  Pre/PostToolUse `Skill`; the command ran (`NOPDONE` in the result) with no UserPromptExpansion
  record in hooklog-k1. Typed-command-only stands for the model-invoked case.
- **A failing hook ends the prompt** (k2, `/p9t:boom`, hook exit 2): the session returned 0 turns
  and the result text `UserPromptExpansion operation blocked by hook: [sh "<plugin>/hooks/boom.sh"]:
  No stderr output\nThis hook comes from the p9t@inline plugin.\n\nOriginal prompt: /p9t:boom`
  (`P9-8/k2/result-envelope.json`). The platform's blocker names the plugin.
- **A late hook does not** (k3, `timeout: 3`, `sleep 60`, no `onFailure`): success in 4.6 s,
  `NOPDONE` — the hook was abandoned at its timeout and the expanded prompt proceeded
  (`P9-8/k3/result-envelope.json`, hooklog-k3).
- **Not run, recorded unmeasured**: a scheduled prompt and another session's message — no
  scheduling facility of the platform is reachable from a headless `-p` session on this machine,
  and a second session's delivery needs a receive loop `-p` sessions lack. Unmeasured, not
  inferred; row 8's first half is answered for the Skill call only.

## P9-16 — the bisection is vacuous: nothing hid the tool in any arm

The question supposed E2RUN-2's contrast (inherited `CLAUDE*` ⇒ plugin `bin/` off the Bash PATH).
It did not reproduce; three census arms:

- all fifteen step-shell variables inherited (b-c0): the Bash child's `PATH` ends
  `…:~/.vsdd-probes/round-9-tools.HqTPjl/plugin/bin`, `BINMARKER-R9-FOUND`, `RC=0`;
- sandbox enabled besides (b-san): same tail, `RC=0`;
- all fifteen stripped (b-c1b): same tail, `RC=0`.

Since the all-present arm ran the tool, no subset of the fifteen can be the hiding set; the
half-and-single bisection was never entered. What the arms measured instead is the census the leg
was asked for: the step shell exports fifteen names (COMMANDS.md); a session launched clean re-emits
eleven of its own into Bash children and subagents alike — CLAUDECODE, CLAUDE_PID, CLAUDE_EFFORT,
CLAUDE_CODE_CHILD_NOTES_DIR, CLAUDE_CODE_CHILD_SESSION, CLAUDE_CODE_ENTRYPOINT,
CLAUDE_CODE_EXECPATH, CLAUDE_CODE_MESSAGING_SOCKET, CLAUDE_CODE_MESSAGING_TOKEN,
CLAUDE_CODE_SESSION_ATTENDED, CLAUDE_CODE_SESSION_ID (plus the launcher's
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS) — and does not re-emit CLAUDE_CODE_AUTO_MODE_SERVER,
CLAUDE_CODE_BRIDGE_SESSION_ID, CLAUDE_CODE_MAX_OUTPUT_TOKENS, CLAUDE_CODE_MAX_THINKING_TOKENS
(`P9-16/census-*.txt`, values never recorded). One subagent-census attempt failed on permissions
(the agent's own Bash ungranted; allowedTools `Agent` alone does not cover it) and is kept as
b-sub. E2RUN-2's cause remains unisolated; see `extra-probes-9-tools.json`.

## What the settled behaviour would add to the platform record

- Edit matches `old_string` with exact intra-line whitespace but adapts line endings to the file
  and writes the file's endings around the replacement; `new_string` lands byte for byte. No
  MultiEdit tool exists on 2.1.332; multi-edit changes are successive Edit calls. Write's recorded
  content can lack trailing spaces the task dictated (attribution open); a repair Edit carried them
  intact. The model normalises dotted segments in `file_path` before the call, so the platform's
  typed-path handling was not exercised.
- In the default mode a PreToolUse hook's `permissionDecision: allow` admits a plugin agent's
  WebFetch, WebSearch and MCP tool call with no prompt; the unallowed control refuses all three
  with the recorded agent-visible text and a denial row per call. A plugin agent's `tools` line may
  name an MCP tool of a flag-carried server and the agent gets it.
- Plain standard output of a plugin SessionStart hook reaches the model verbatim as a
  `hook_success` attachment ("SessionStart:startup hook success: <stdout>") placed in a system-role
  context block.
- UserPromptExpansion fires for the typed slash command only (the model's Skill call on the same
  command fires none, though the command executes). A UserPromptExpansion hook that exits 2 blocks
  the prompt entirely — the platform's message names the plugin and the model sees nothing
  (zero turns). A hook that outlives its timeout without `onFailure` is abandoned and the prompt
  proceeds.
- On this machine a `--plugin-dir` plugin's `bin/` was appended to the Bash child's PATH in every
  probed launch — all fifteen `CLAUDE*` variables inherited, none, and sandbox enabled alike; a
  clean session re-emits eleven `CLAUDE*` names to its children and subagents. E2RUN-2's contrast
  did not reproduce here.

## Conduct

No installation or registration anywhere; the MCP server was flag-carried. The platform created
five project session folders (left), an empty `~/.claude/plugins/data/p9t-inline/` (left), no
memory or plan files, no trust entries. `$S` = `~/.vsdd-probes/round-9-tools.HqTPjl/` retains the
unsanitized originals and is deleted whole once this folder passes its check. Total headless spend
about $1.29.
