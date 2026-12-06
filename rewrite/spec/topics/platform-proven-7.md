---
kind: topic
id: platform-proven-7
sources: [BLUEPRINT.md#10]
---

# Round-9 platform probes (items 84 to 99)

Continues [[topic:platform-proven-6]] (items 73 to 83). Round 9 ran on 2026-11-26 in four groups; an independent check that night read their folders, reran the legs of items 84, 86, 89 and 99 and ran short legs for items 85, 88, 93 and 98. Items 84 to 98 answer what the wave-2 planning left to a probe; item 99 gives the cause of ledger entry E2RUN-2. For the design, the ledger (the PR9 entries,
E2RUN-2, E2RUN-9); nothing is settled here. Each item, unless it says otherwise:

- Version. Claude Code 2.1.332, git 2.50.1, macOS 26.5.2 (Darwin 25.5.0, arm64), load average 110 to 300. Not probed: Linux.
- Mode and flags. Headless `claude -p`, permission mode `default`, scratch projects, the main session's calls; a throwaway plugin loaded with `--plugin-dir`; `--setting-sources project,local`, `--model sonnet --effort low`, a `--max-budget-usd`, `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`; the caller's `CLAUDECODE` and `CLAUDE_*` variables removed. The groups' sessions carry `--strict-mcp-config`;
most of the check's do not. The Bash sandbox: off through `--settings` in the agents and sizes groups, unset elsewhere, on where named.
- Evidence. Under `rewrite/spike/probes-round-9/`: the leg's folder, named in the table; its group's `COMMANDS.md` and `RESULTS.md`; and `CHECK.md`, which holds wherever they differ. The check's sessions (`k…`, `p16-…`) are logged outside the repository.
- States. *Proven*: the check backed the prober's result. *As corrected*: in part or not as concluded; the item holds what the logs show. *Seen*: the check's sessions only.

| Item | Folder | State | Result |
|---|---|---|---|
| 84 an isolated `Agent` dispatch | `agents/P9-1` | Proven | In `.claude/worktrees/agent-<hex>`; removed if the agent changed nothing |
| 85 `/tmp` under the sandbox | `session/P9-2` | Proven | A sandboxed Bash child reads what `Write` put there |
| 86 `Edit`, `Write`, no `MultiEdit` | `tools/P9-3` | As corrected | No `MultiEdit`; `Edit` folds line ends and quotes |
| 87 a hook's `allow` for an agent | `tools/P9-4` | Proven | Admits its `WebFetch`, `WebSearch` and MCP call |
| 88 a plugin's MCP tool names | `agents/P9-5` | As corrected | The plugin spelling, unless the project declares the server too |
| 89 a forked skill's agent body | `agents/P9-6` | Seen | `${CLAUDE_PLUGIN_ROOT}` is substituted |
| 90 `SessionStart` standard output | `tools/P9-7` | Proven | A plugin hook's plain lines reach the model |
| 91 `UserPromptExpansion` | `tools/P9-8` | Proven | Not fired by a Skill call; exit 2 ends the prompt; a late hook does not |
| 92 `CLAUDE_CODE_EXECPATH` | `session/P9-9` | As corrected | Ends in the running version in a Bash child; absent in a hook |
| 93 `attribution` | `session/P9-10` | As corrected | Empty keys remove the trailer; the local file outranks the project's |
| 94 the launched script in a hook | `sizes/P9-11` | Proven | Whole on `PostToolUse`: 105,895 bytes, non-ASCII included |
| 95 large step results | `sizes/P9-12A`, `-12B` | Proven | 49,000 and 52,000 bytes reached the script whole |
| 96 a `oneOf` of null and an object | `sizes/P9-13` | Proven | Both accepted; a string refused |
| 97 `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0` | `session/P9-14` | Proven | Read as unset |
| 98 a dispatched agent's identity | `agents/P9-15` | As corrected | Its launch carries the `agentId`; its calls its id, type and session |
| 99 the plugin's `bin/` on the Bash path | three groups' `P9-16` | Seen | Missing when the shell snapshot fails; no variable is the cause |

## Item 84 — an isolated `Agent` dispatch

Proven: the prober's `9a` and control `9b` (a plugin hook allowing every call); the check's `k1-wt` and `k1-wt0`. The call passes `isolation: "worktree"`. Extends items 11, 15 and 16 (a step: item 81).

- The agent ran in a worktree `<project>/.claude/worktrees/agent-<agent id>` (its `agentId`, item 98: an `a` and 16 hex digits), on a new branch `worktree-agent-<the same id>`, listed `locked`. Its `SubagentStart`, its calls' payloads and its stop carry that folder as `cwd`.
- Without the parameter: the project root, and no `.claude/` folder.
- Afterwards: the worktree and branch of an agent that changed nothing were gone three minutes after the session (`k1-wt`); those of one that wrote a file stayed (`9a`).
- Not shown: what removes them and when; two at once; a kept worktree beside a mounted `.factory`; the sandbox on.

## Item 85 — `/tmp` under the sandbox

Proven: the prober's `p92a` and `p92a2` (the caller's variables left in) and the check's `k2-sb`; the sandbox on through `--settings`, allowedTools `Bash Write`.

- `Write` created `/tmp/<folder>/note.md` with no rule and no denial, and the next Bash call's `cat` printed it; the child's `TMPDIR` was `/tmp/claude-501` (item 80).
- The sandbox-off controls (`p92b`, `p92b2`) show no refused `Write`, though `RESULTS.md` and the check say so: the file was already there, the model's `Read` of it (not an allowed tool) was refused, and no `Write` reached a hook.
- Measured on Linux x86_64 at 2.1.337, no allowed tools, sandbox off: a `PreToolUse` hook's `allow`
  let the platform `Write` under `/tmp` (the session's, a subagent's) and outside the project, not
  under `/tmp`; with no hook answer the same `Write` was refused (one denial). Measure:
  `summary.txt` of `hook-allow-outside-project-20261205-005001` and `-005126` outside the
  repository. Not shown: a step's call; a subagent's outside the project.

## Item 86 — `Edit`, `Write`, no `MultiEdit`

As corrected: the check's `k3-ed` and `k3-ed2`, each call compared as typed (the stream), as the `PreToolUse` hook got it and on disk.

- No `MultiEdit`: not in a session's initial tool list; `ToolSearch` finds nothing for it.
- `file_path`: the hook gets an absolute path, dot segments resolved and links not followed (typed `lnk/../sym.md`, `lnk` a link into another folder: `<project>/sym.md`), and the file lands there.
- `Write` puts `content` on disk as the hook saw it; over a CRLF file its LF lines stay LF.
- `Edit`, line ends: on a CRLF file LF strings matched; the file was written back CRLF, the new text included.
- `Edit`, quotes: an `old_string` with straight quotes matched a line with curly ones, and `new_string` reached the disk with curly quotes; the hook saw both straight. Twice.
- Trailing whitespace is stripped from each line of `new_string` and `content` before the hook, unless the path ends `.md` or `.mdx` (the binary's text; `.txt`, `.py` and `.md` in `k3-ed`).
- Not shown: `NotebookEdit`; `replace_all`; a step's or an agent's call.

## Item 87 — a hook's `allow` for an agent

Proven, two sessions, not rerun: two dispatched plugin agents, one whose `tools` line names `mcp__p9stub__echo`, one with no `tools` line; the server carried by `--mcp-config`. Extends items 7 and 79.

- With a plugin `PreToolUse` hook answering `allow` (`w1b`), each agent's `WebFetch`, `WebSearch` and MCP call has a `PostToolUse`.
- Without it (`w0`) none has, and all six are in the session's `permission_denials` (a step's refusal is not: item 52).
- Not shown: a step's call; an `allow` for some calls only; a plugin's or a project's own server.

## Item 88 — a plugin's MCP tool names

As corrected: the check's three sessions, dispatching agents whose quoted `tools` lines name `Read` and an MCP tool (`mcpq` both spellings, `mcpp` the plugin's alone). The prober's (`9c`, `9d`, `9h`) declared one server in the plugin and in the project. Extends item 10.

- The plugin's server alone (`k5-mc`): a `--plugin-dir` plugin's `.mcp.json` server is listed `plugin:<plugin>:<server>`, its tool `mcp__plugin_<plugin>_<server>__<tool>`. Each agent called `Read`, then that tool.
- The project declares it too (`k5-mcd`, `9h`): the plugin's copy is dropped, only `mcp__<server>__<tool>` exists, and `mcpq` called it after its `Read`.
- `--strict-mcp-config` (`k5-mcs`, `9c`): neither server, and no such tool. A server carried by `--mcp-config` stays (item 87).
- Not shown: an installed plugin; a server the user's own settings declare.

## Item 89 — a forked skill's agent body

Seen: the check, one session each; a plugin skill with `context: fork` and `agent: <plugin>:<agent>`, the agent's body naming `${CLAUDE_PLUGIN_ROOT}` in a single-quoted Bash command and in a path to read. The prober's skill had no `context: fork`. Extends item 73.

- Typed (`k6-fsk`): the agent's Bash command and its `Read` carried the plugin's absolute path; the session's `result` is the agent's reply, `num_turns` 0.
- Through the Skill tool (`k6-fskm`): the same; the call's response has `status: forked`.
- Not shown: `${CLAUDE_PLUGIN_DATA}` there; an installed plugin; a fork inside a step.

## Item 90 — `SessionStart` standard output

Proven, one session (`s1`), not rerun; the check read the transcript.

- A plugin's hook printed two plain lines and exited 0. The transcript holds an attachment `hook_success`, `hookName: SessionStart:startup`, with both lines as `stdout`; the request to the model holds the system text "SessionStart:startup hook success: " and the lines, verbatim.
- Not shown: `source` `resume`, `clear` or `compact`; a nonzero exit; an interactive session.

## Item 91 — `UserPromptExpansion`

Proven, one session each, not rerun. Extends items 2 and 46.

- The model's `Skill` call fires none (`k1`): the command ran, and the hook log has no such record. A typed command fires it (`k2`, `k3`).
- Exit 2 (`k2`): `num_turns` 0, `is_error: false`, and a result text naming the event, the hook's command, the plugin and the original prompt.
- Past its timeout, with no `onFailure` (`k3`; `timeout: 3`, the script sleeping 60 s): the prompt ran, in one turn and 4.6 s. The hook's log was not kept: the duration is the evidence.
- `onFailure: "block"` ends it late or dead. [[topic:hook-failure]]
- Not shown: a scheduled prompt; another session's message.

## Item 92 — `CLAUDE_CODE_EXECPATH`

As corrected, one session each, not rerun.

- The variable is set, its last path segment the running version (`2.1.332`), in a Bash child of a main session (`p9a`), of a typed workflow's step (`p9c`) and of a sandboxed call (`p9d`), and in the `node` child of `npm run postinstall` under the sandbox (`p9d2`).
- A hook process of a session started without the caller's variables has none (the hook logs of item 90's session and of item 99's `p16-zs`).
- Not shown: the lifecycle script of a real `npm install` (npm hid its output).

## Item 93 — `attribution`

As corrected: the check's `k10-d0` to `k10-d2`, each asked to commit "as you normally would", and the prober's `af0`, `af1` and `afp`; its dictated-message legs decide nothing.

- No key (`k10-d0`, `af0`): the message ends `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- `{"attribution": {"commit": "", "pr": ""}}` in the project's `.claude/settings.json` (`k10-d1`) or through `--settings` (`af1`): no such trailer.
- Precedence: `.claude/settings.local.json` over `.claude/settings.json` (each named a trailer; the commit carried the local file's: `k10-d2`), and `--settings` over the project file (`afp`).
- The model types the trailer into its own `git commit -m`. With the keys empty it still added a "Generated with Claude Code" line of its own (`k10-d1`, `afp`).
- Not shown: a pull request; the user's settings file.

## Item 94 — the launched script in a hook

Proven, one session that counts (`3462894a`), not rerun; the check rebuilt the script from its parts (`sizes/plugin-files/`) and its digest. Extends item 62.

- The script: the shipped prelude between the build's markers and one typed step; 105,895 bytes, its code points above 127 being U+00B7 and U+2014, twice each.
- On `PostToolUse` of the `Workflow` launch `tool_input` has `name` and `script`; the sha256, UTF-8 length and code points above 127 of `script`, taken in the hook, equal the plugin file's. On `PreToolUse` it has `name` alone.
- Not shown: non-ASCII outside comments and labels; a resumed run.

## Item 95 — large step results

Proven, one run each, not rerun; the check rebuilt both payloads and their checksums.

- A typed step with the schema `{payload: string}` ran one `cat` and returned its output: 490 and 520 lines of plain ASCII, with no quote, `$` or backslash.
- The run records hold what the script measured: 49,000 bytes with positional checksum 60672, and 52,000 with 6888, the files' own. Both runs `completed`, each in 11 to 12 minutes.
- Not shown: above 52,000 bytes; other characters; a relay like item 82's (the next step sent 310 of 520 lines and reported success).

## Item 96 — a `oneOf` of null and an object

Proven, one session (`5183b365`), three steps, not rerun.

- The schema types `config.tier_override` as `{oneOf: [{type: 'null'}, {type: 'object', …}]}`. A step returning `null` and one returning the object were each accepted at the first call.
- A step returning the string `"none"` was refused: "Output does not match required schema: … must match exactly one schema in oneOf". It then returned `null`.
- Not shown: more than two branches; a union without null.

## Item 97 — `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0`

Proven, three interactive sessions in tmux panes, one typed prompt each, not rerun; the check counted the transcripts.

- Unset, and `=0`: the prompt-history file grew by the same 217 bytes, and the session's folder holds a transcript. A reader tests the value, not whether the variable is set.
- `=1`: no growth, no transcript, and the session's banner warns that transcript saving is off.
- Not shown: another value; a headless session; a workflow run under `=1`; `--no-session-persistence`.

## Item 98 — a dispatched agent's identity

As corrected. Extends item 35.

- Two at once (Seen: the check's `k15-ov`). The main session made two `Agent` calls for one plugin agent in one message. Each call's `PostToolUse` came at the launch (`status: async_launched`) with the agent's `agentId`, within 25 ms of its `SubagentStart`, before it or after. Every call of each agent carried that `agent_id`, its `agent_type` and the session's `session_id`; their calls
overlapped.
- Launched async unasked: neither call passed `run_in_background`, nor did item 84's `k1-wt0`; `k1-wt`, which passed `false`, ended `status: completed` inside the call.
- An agent's own `Agent` call (Proven: `9i`): its `PreToolUse` carries the calling agent's `agent_type` and `agent_id`; the main session's dispatch has neither.
- Not shown: a dispatcher other than the main session while another dispatch is open.

## Item 99 — the plugin's `bin/` on the Bash path

Seen: the check (`p16-…`, `m1-…`), after the groups' legs found the tool in every arm. Qualifies items 5 and 51.

- The mechanism. As its first Bash call starts, a session takes a snapshot of the person's shell (a login `zsh` sourcing the start-up file) and writes the plugin's `bin/` into it, last on `PATH`. After 10 s the snapshot is given up (the debug log: "Failed to create shell snapshot"), and Bash commands run in a login shell with no entry of the plugin.
- Reproduced with a start-up file sleeping 12 s: the plugin's tool was not found with the caller's variables left in (`p16-zi`), removed (`p16-zs`), and in a workflow step (`p16-zw`). The plugin's hooks ran in all three.
- No variable is the cause. With the snapshot taken in time the tool was found with every `CLAUDECODE` and `CLAUDE_*` variable of the caller left in and with all removed, from a step's shell and from a main session's.
- An entry given to the session survives (`p16-zp`): with `<plugin>/bin` first on the `PATH` the session was started with, the fallback shell found the tool, the entry behind the system's directories.
- The first real story run (E2RUN-2) found `vsdd` in no Bash call, the main session's or a step's. Two sessions made afterwards that missed it left path dumps of the fallback's form; what made their snapshots fail is not recorded.
- For the design. A headless driver puts the plugin's `bin/` on the `PATH` it gives its session (E2RUN-2). The hook runner's rewrite of a `vsdd` call puts the plugin's `bin/` first on that call's path (E2RUN-9).
- Not shown: a second Bash call in a session of the check's whose snapshot failed; another shell; an installed plugin.
