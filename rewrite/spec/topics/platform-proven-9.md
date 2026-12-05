---
kind: topic
id: platform-proven-9
sources: [BLUEPRINT.md#10]
---

# Round-10 platform probes: item 109, the built plugin's typed fork

Continuation of [[topic:platform-proven-8]] (items 100 to 108). Item 109 answers leg P10-2 of round
10: four headless sessions, `r1` to `r4`, run on 2026-11-29 by the orchestrating session once the
unit `skills-tools` was on the trunk. An independent check the same day read their records; it
started no session and reran no leg. What follows for the design is in the ledger (P3COV-09,
ORCH-21, ORCH-22); nothing is settled here. That page's head holds for this item, except:

- **Version.** Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64). The record gives no git
  version, CPU count or load.
- **Mode and flags.** The built plugin, not a throwaway one: a copy of `next/plugins/vsdd-factory`
  at the commit `42a374d1` in `r1` and `r2`, at `6910b999` in `r3` and `r4`. `--effort medium`.
  Stand-in MCP servers, given with `--mcp-config` under `--strict-mcp-config`, which answer from a
  canned text and call no network. The caller's `CLAUDE_*` variables removed (14 names) and its
  `CLAUDECODE` not: the launchers' pattern cannot match it, and it stayed set in every leg.
- **Evidence.** `rewrite/spike/probes-round-10/skills/P10-2/`: `RESULTS.md`, `legs.json`, the
  stand-ins, the launchers (the first as `r3` ran it: what `r1` and `r2` ran is not kept, and
  their records agree with it) and the folder's own `CHECK.md`, which holds wherever they differ.
  The sessions' logs and the platform's records are outside the repository.
- **States.** As that page defines them.

| Item | Leg, folder | State | Result |
|---|---|---|---|
| 109 the built plugin's typed fork | P10-2, `skills/P10-2` | As corrected | Its reply is the session's; two MCP tools offered whole and called, web tools; `ToolSearch` not offered |

## Item 109 — the built plugin's typed fork

As corrected: `r1` to `r3`, each with one stand-in server named `perplexity` that offers two tools,
and `r4`, with four servers (the third bullet); typed `/vsdd-factory:research`. The first two
bullets hold what `r1` to `r3` show. Extends item 89 of [[topic:platform-proven-7]].

- The fork's `SubagentStart`, the tool calls the plugin's hooks are registered for (`Read`, `Glob`,
  `Write`) and `SubagentStop` carry `agent_type` `<plugin>:<agent>` and an `agent_id`, with the
  agent file's effort (none at `SubagentStart`); the main session takes no turn at all: `num_turns`
  0, `result` the fork's reply. It ran on that file's model. Each request of the fork asked that
  model and the file's effort (`claude-fable-5-2`, `xhigh`, not the session's).
- By the session's records it called both MCP tools as its agent file names them
  (`mcp__perplexity__<tool>`), `WebSearch` and `WebFetch`, never `ToolSearch`, which was not
  offered: each request sent its ten tools whole.
- **Under the spelling of a plugin's own servers** (`r4`): four stand-in servers, 33 tools in all,
  were given on the command line under the names `plugin_vsdd-factory_perplexity`, `_tavily`,
  `_context7` and `_playwright`, so that a tool is spelled as a plugin's own server's is,
  `mcp__plugin_<plugin>_<server>__<tool>` (item 88 of [[topic:platform-proven-7]]). Each request
  of the fork offered 19 tools whole: its eight built-in tools and the 11 MCP tools its agent file
  lists in that spelling, and none of the fourth server's 22. It called four of the 11 by that
  spelling, on three servers, with `WebSearch` and `WebFetch`, and never `ToolSearch`, which was
  not offered. The main session again made no call. The number of tools is the stand-ins'.
- Not shown: the servers as the plugin's own `.mcp.json` starts them (`r4` copies their names
  only); a tool list the platform defers ("never `ToolSearch`" is shown only where nothing was
  deferred); an interactive session; the hooks' view of web and MCP calls (the plugin's
  `PreToolUse` matcher names none of those called); a fork in a workflow step; an installed
  plugin; a run without `--strict-mcp-config`; what the `CLAUDECODE` left set did; Linux.

The flag `--strict-mcp-config`, which the canonical command of the probe rounds has carried since
round 5, suppresses the project's and the plugin's own MCP servers: only servers given with
`--mcp-config` survive it (probe round 9, session `9c`, on Claude Code 2.1.332: with the flag set,
no `mcp__` tool exists in the session at any spelling). An agent whose tools are MCP tools cannot
be probed with the canonical command.

## A reading of the session's tool list, not an item

Beside the item above, and a reading and not a probe (no session was started, no record under
`rewrite/spike`): the seven session tools that `next/tests/e2e/probe.py::SESSION_TOOLS` holds —
`ListAgents`, `SendMessage`, `RemoteTrigger`, `CronCreate`, `CronDelete`, `CronList` and
`ScheduleWakeup`, named by [[packaging:tests-e2e]] — were read from the tool list of the platform
2.1.33x by the orchestrating session on 2026-12-04 (ORCH-491). A later platform's new session tool
is added to the constant.
