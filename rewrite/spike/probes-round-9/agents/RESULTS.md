# Platform probes, round 9, group agents — results

2026-11-26, Claude Code 2.1.332, macOS 26.5.2 (arm64). Fifteen headless sessions, all
`--permission-mode default`, all with `{"sandbox":{"enabled":false}}`, `--setting-sources
project,local`, sonnet, effort low, `P9_ALLOW=1` hook allowance. Method, flags and the
environment rule: `COMMANDS.md`. Costs about $0.90.

## The two legs that were owed first

**P9-1 — yes.** An `Agent`-tool dispatch carrying `isolation: "worktree"` ran in a linked
worktree of the project under `<project>/.claude/worktrees/`: the record
`P9-1/evidence-9a-isolated.jsonl` holds `PreToolUse Agent … "subagent_type": "p9:worker",
"isolation": "worktree"` and the same log's `PostToolUse Bash` answers from inside
`~/…/prA/.claude/worktrees/agent-a5c9fbb93bd40930f` with
`TOP9=~/…/prA/.claude/worktrees/agent-a5c9fbb93bd40930f`,
`worktree-agent-a5c9fbb93bd40930f`, and `git worktree list` showing the main checkout on
`main` plus `~/…/prA/.claude/worktrees/agent-a5c9fbb93bd40930f  4a763852
[worktree-agent-a5c9fbb93bd40930f] locked`. The no-isolation control `9b-control` ran the same
dispatch with no worktree: cwd `prA0` itself, branch `main`, no `.claude/worktrees/` directory
ever created (`P9-1/evidence-9b-control.jsonl`). After the session ended, the host-side
`git -C prA worktree list --porcelain` still listed the linked worktree and its branch, and
`wt-report.md` written by the worker was inside it (the worktree was left behind, not
removed).

**P9-5 — yes for the bare server spelling; no for the plugin spelling.** An agent whose
quoted tools line is `tools: "Read, mcp__storybook__ping"` called `Read` first and then the
MCP tool successfully: `P9-5/evidence-9h-quoted.jsonl` has the agent-context `PreToolUse Read`
followed by `PreToolUse mcp__storybook__ping` and `PostToolUse mcp__storybook__ping` with
`[{"type": "text", "text": "PONG-9"}]`, and the agent's stop message
`READ9 … PING9: PONG-9 (from mcp__storybook__ping)`. The plugin-namespaced name
`mcp__plugin_p9_storybook__ping` was never obtainable: the agent quoting it in its tools line
reported `NOPLUGIN9 — the tool … is not among my available tools` (`9h`, twice), and the
tools-unrestricted discovery agent could not find or call it either (`9d`,
`SECOND9 … NOPLUGIN9`). With `--strict-mcp-config` on (`9c`), no MCP tool existed at any
spelling — ToolSearch queries for both names answered "No matching deferred tools found", and
no `mcp__*` call was possible; without the flag the project-scope `.mcp.json` server worked
immediately (`9d`, `POSTToolUse mcp__storybook__ping → PONG-9`).

## P9-1 — the isolated dispatch's worktree (unit: spike-bounds)

Seen (one isolated session `9a`, one control `9b`):

- The worktree directory is `<project>/.claude/worktrees/agent-<16 hex>`; the branch is
  `worktree-agent-<16 hex>` (the same hex); the worktree is registered **locked** in
  `git worktree list` while the session runs, and it is not removed by the platform within the
  observed window (still present host-side afterwards; the branch is left checked out in it).
- Every hook payload fired inside the dispatched agent names the worktree as `cwd`
  (`PreToolUse Bash`, `PostToolUse Bash`, `PreToolUse Write`, `PostToolUse Write`); the
  worker's `Write` of `wt-report.md` landed inside the worktree at `file_path` under it.
- The `git rev-parse --show-toplevel` inside the agent equals the worktree directory.
- The control dispatch (no `isolation`) has no `isolation` key in its recorded
  `tool_input` at all, and ran in the project root.

Not shown: what removes the worktree, branch and lock and when (nothing recorded here; the
worktree survived past `SessionEnd`); two isolated dispatches racing in one project (the
suffix pattern of item 81, `wf_<run>-<n>`, was not exercised — this path form is
`agent-<hex>`, a third shape beside the step's); behaviour of an isolated dispatch inside a
workflow step; behaviour under the sandbox.

What the settled behaviour would add to the platform record — *unnumbered item*: an `Agent`
dispatch with `isolation: "worktree"` runs the agent in a new git worktree linked under
`<project>/.claude/worktrees/agent-<id>` on a branch `worktree-agent-<id>`, registered locked;
all hook payloads of the agent's own calls name the worktree as `cwd`; without the parameter
the agent runs in the project root. Distinct from a workflow step's `<project>/.claude/
worktrees/wf_<run>-<n>` (item 81) in the name pattern.

## P9-5 — quoted tools line with an MCP name (units: agents-product, agents-support)

Seen (sessions `9c` strict, `9d` non-strict discovery, `9h` non-strict quoted agents; three
projects' worth of attempts at the plugin spelling):

- Bare server spelling + quoted line works, and `Read` still works (details above).
- The plugin-namespaced spelling `mcp__plugin_<plugin>_<server>__<tool>` did not exist in any
  configuration tried: a `--plugin-dir` plugin whose `.mcp.json` declares server `storybook`
  (the same `.mcp.json` form the product plugin ships) produced no tools under that name,
  with and without `--strict-mcp-config`.
- Deferred-tool machinery: in `9c` the discovery agent tried ToolSearch for both spellings
  (`select:mcp__storybook__ping,…`, `+ping storybook`, `+mcp__`), all answered "No matching
  deferred tools found"; the failure is at server registration, not at name matching.
- In `9h` the successful agent made the ping call twice (two `PreToolUse`/`PostToolUse`
  pairs); one call is the norm (`9d`).

Not shown: an installed (marketplace) plugin's MCP naming — a `--plugin-dir` load only, so the
product's dual-spelling lines may yet be right for installed plugins; the `echo` tool of the
stub; name collisions between a project server and a plugin server of the same name.

What the settled behaviour would add to the platform record — *unnumbered item*: on 2.1.332, a
project-scope `.mcp.json` server reaches agents whose quoted tools line names it as
`mcp__<server>__<tool>`, beside their other tools; the spelling
`mcp__plugin_<plugin>_<server>__<tool>` did not come into existence for a `--plugin-dir`
plugin's `.mcp.json` server in any run (with and without `--strict-mcp-config`), so an agent
tools line naming only that spelling grants nothing; `--strict-mcp-config` suppressed
project- and plugin-scope servers alike (no `mcp__*` tool anywhere in that session).

## P9-6 — `${CLAUDE_PLUGIN_ROOT}` in the agent body of a forked skill (unit: agents-analysis)

Seen (one model-invoked session `9e`, one typed control `9f`):

- `9e`: the model called the Skill tool (recorded `PreToolUse Skill` input
  `{"skill": "p9:fsk"}`), the skill's step dispatched `p9:researcher`, and the researcher's
  `Read` went to the substituted absolute path `~/…/plugin/methods/research.md` (recorded
  `file_path`), returning the marker `RESEARCH-METHOD-R9` as its final message. No literal
  `${CLAUDE_PLUGIN_ROOT}` survived into any recorded path.
- `9f`: the typed `/p9:fsk` behaved identically (same substituted `Read`, same marker), minus
  the Skill-tool call.

Not shown: `${CLAUDE_PLUGIN_DATA}` in the same position; a second-level fork; the forked skill
under a workflow step.

What the settled behaviour would add to the platform record — *unnumbered item*:
`${CLAUDE_PLUGIN_ROOT}` is substituted in the body of a plugin agent dispatched by a plugin
skill, whether the skill was invoked by the model through the Skill tool or typed as a
command; the agent receives the absolute plugin root in place of the placeholder (closing the
gap item 73 leaves for skills, "a model-invoked or forked skill").

## P9-15 — dispatched runners and the dispatching agent's identity (unit: e2e-smoke)

Seen (one chain session `9g` with two overlapping runner children; one grandchild session
`9i`, environment-cleaned):

- Two `claude -p` runners dispatched 34 ms apart from one Bash call, both alive simultaneously
  (exit stamps 21.5 s and 21.7 s after launch; `OVERLAP-PIDS` two distinct pids), each ran to
  `SessionEnd`, each read exactly its own question file (`out-r1.json` holds
  `QUESTION-ONE-R9 … `, `out-r2.json` `QUESTION-TWO-R9 …` — no crossing), each logged
  `SessionStart/PreToolUse/PostToolUse/SessionEnd` through the plugin hooks into its own
  `P9_LOG`, each `SessionStart` payload carrying its own `session_id` and `transcript_path`
  (`P9-15/runner-timestamps.txt`, `runner-results.txt`, `RL1.jsonl-sessionstart-fields.txt`).
- The children's environment holds no name tying them to their dispatcher: the twelve platform
  names (below) include the child's own session id but no parent id; the dispatching side knew
  nothing of the children's ids before or after beyond what the children's own logs hold.
- `9i`: the `PreToolUse` payload of an `Agent` call made **inside** an agent carries
  `agent_type: "p9:worker"` and `agent_id` (payload keys
  `[agent_id, agent_type, cwd, effort, …, tool_name, tool_use_id, …]`); the same payload
  fired for the main session's own dispatch carries neither key (`agent_type: ABSENT`). The
  chain main → `p9:worker` → `p9:leaf` completed; each level's `SubagentStop` carries the
  stopped agent's `agent_type` (`p9:leaf`, then `p9:worker`) and `agent_id`.

Not shown: a runner whose admission is written by a hook (that is the plugin's design, not
the platform's); what the platform itself would do with a second concurrent isolated
worktree; the grandchild's own environment beyond the name census.

What the settled behaviour would add to the platform record — *unnumbered item*: a hook
payload raised by a call made inside a dispatched agent carries `agent_type` and `agent_id`
of that agent; the main session's identical calls carry neither. A headless child dispatched
through Bash is a normal session (own ids, own hook stream) with no platform-visible link to
its dispatcher; two dispatched children overlap without interference, each resolving the file
paths its dispatcher passed it.

## P9-16 — which variables keep the plugin `bin/` off the Bash path

Antecedent: ledger entry E2RUN-2 — a session started with the inherited `CLAUDE*` variables
did not find a `--plugin-dir` plugin's `bin/` tool by bare name; with every such variable
removed it did.

(a) **No variable's removal is needed today; the antecedent symptom did not reproduce in four
baseline sessions and two command sessions.** Both arms were run twice (`16a`+`16c` inherited,
`16b`+`16d` cleaned): in all four, `which -a probe-marker` found
`~/…/plugin/bin/probe-marker`, `BINRC9=0`, 31 path entries, exactly 1 path entry under the
scratch root (`P9-16/evidence-16a…16d`). The paired `/p9:mark` sessions agree (`16e` inherited,
`16f` cleaned: `SessionStart`/`SessionEnd` fired, `CMD-MARKER-R9` appended, and the command's
own bare `which -a probe-marker` printed the absolute plugin path both times). So there is no
smallest set to isolate: removal halves and singles have nothing to swing — the bisection was
not run, by this finding, not skipped. What differs from the antecedent: those reproductions
launched from an orchestrating session's own shell with that shell's variables inherited; the
four sessions here inherit a workflow-step shell's variables (the fifteen names below),
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` added by the launcher in every arm.

(b) Variable names (only names, as instructed):

- Workflow-step shell (this prober's own, `P9-16/step-envnames.txt`), fifteen:
  `CLAUDECODE`, `CLAUDE_PID`, `CLAUDE_EFFORT`, `CLAUDE_CODE_SESSION_ID`,
  `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_CODE_ENTRYPOINT`, `CLAUDE_CODE_EXECPATH`,
  `CLAUDE_CODE_CHILD_SESSION`, `CLAUDE_CODE_CHILD_NOTES_DIR`, `CLAUDE_CODE_MESSAGING_SOCKET`,
  `CLAUDE_CODE_MESSAGING_TOKEN`, `CLAUDE_CODE_AUTO_MODE_SERVER`,
  `CLAUDE_CODE_BRIDGE_SESSION_ID`, `CLAUDE_CODE_MAX_OUTPUT_TOKENS`,
  `CLAUDE_CODE_MAX_THINKING_TOKENS`.
- Bash child of a headless main session started from the cleaned environment (`16b`/`16d`,
  twice identical) — twelve, the platform's own additions plus the probe's
  `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`: `CLAUDECODE`, `CLAUDE_PID`, `CLAUDE_EFFORT`,
  `CLAUDE_CODE_SESSION_ID`, `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_CODE_ENTRYPOINT`,
  `CLAUDE_CODE_EXECPATH`, `CLAUDE_CODE_CHILD_SESSION`, `CLAUDE_CODE_CHILD_NOTES_DIR`,
  `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_MESSAGING_TOKEN`,
  `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`. Absent from the cleaned child:
  `CLAUDE_CODE_AUTO_MODE_SERVER`, `CLAUDE_CODE_BRIDGE_SESSION_ID`,
  `CLAUDE_CODE_MAX_OUTPUT_TOKENS`, `CLAUDE_CODE_MAX_THINKING_TOKENS`.
- Bash child of a dispatched agent (`p9:leaf`, session `9g`): the same twelve as the cleaned
  main-session child.
- Workflow-step child versus these: the step adds the four latter names plus
  `CLAUDE_CODE_SESSION_*` inheritances — a superset relation, nothing removed.

(c) Hooks and commands: `SessionStart`/`SessionEnd` and the `/p9:mark` command behaved
identically in both arms (`16e`, `16f`); the `bin/` finding is not extended by them, because
the `bin/` asymmetry itself did not reproduce to extend.

Not shown: the antecedent's own conditions re-measured (an orchestrating main session's shell
was not available to this prober); behaviour on a version other than 2.1.332; non-macOS.

What the settled behaviour would add to the platform record — *unnumbered item*: on
2.1.332, a headless `--plugin-dir` session's Bash path contains the plugin's `bin/` whether or
not the launching environment carries the `CLAUDECODE`/`CLAUDE_*` variables (four sessions,
plus two command sessions that also resolved the tool by bare name from inside a command
expansion); the earlier contrary observation (E2RUN-2) did not reproduce from a workflow-step
shell and should be re-tested before it is relied on.

## What was left on the machine

- The scratch directory `~/.vsdd-probes/round-9-agents.j3AMY7e/` was deleted after the
  evidence copies above were verified; `~/.vsdd-probes/` holds rounds 5–8 and their checks
  only.
- Under the person's configuration the platform created session folders
  `~/.claude/projects/-H--vsdd-probes-round-9-agents-j3AMY7e-<project>/` for the eight scratch
  projects (left in place, as directed). Within each, a `memory/` folder exists and is empty,
  and no memory or plan file was created anywhere; `~/.claude/plans/` is empty. Nothing
  removed.
- No trust entries, installs, registrations or settings changes; every session carried
  `--setting-sources project,local` and its settings came from `--settings` or the scratch
  projects.
