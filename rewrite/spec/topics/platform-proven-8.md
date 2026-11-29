---
kind: topic
id: platform-proven-8
sources: [BLUEPRINT.md#10]
---

# Round-10 platform probes (items 100 to 109)

Continuation of [[topic:platform-proven-7]] (items 84 to 99). Round 10 ran on 2026-11-27 in three
groups; an independent check the same day read their folders and scratch logs, reran the legs of
items 100, 101 and 108 and ran short legs for items 105 and 107. The items answer ten of the
thirteen legs (P10-1 to P10-13) the planning of wave 3 left to a probe; the three
not run are listed last. What follows for the design is in the ledger (PR10-steps-1, PR10-steps-2,
PR10-session-1); nothing is settled here. For every item, unless it says otherwise:

- **Version.** Claude Code 2.1.332, git 2.50.1, macOS 26.5.2 (Darwin 25.5.0, arm64), 16 CPUs, load
  average 390 to 560. Not probed: Linux.
- **Mode and flags.** Headless `claude -p`, permission mode `default`, scratch projects under
  `~/.vsdd-probes/`; a throwaway plugin loaded with `--plugin-dir`; `--allowedTools` naming the
  leg's tools, the Bash sandbox off through `--settings`, `--setting-sources project,local`,
  `--strict-mcp-config`, `--model sonnet --effort low`, a `--max-budget-usd`, `--output-format
  json`, standard input `/dev/null`, `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`; the caller's
  `CLAUDECODE` and `CLAUDE_*` variables removed. In the steps group's sessions a plugin hook
  answered `allow` to every call.
- **Evidence.** Under `rewrite/spike/probes-round-10/`: the leg's folder, named in the table; its
  group's `COMMANDS.md` and `RESULTS.md`; and `CHECK.md`, which holds wherever they differ. The
  check's sessions (`k…`) are logged outside the repository; it quotes the lines that decide.
- **States.** *Proven*: the check supported the prober's result. *As corrected*: in part, or not as
  concluded; the item holds what the logs show as the check read them. *Seen*: the prober gave no
  verdict; it is the check's, from the prober's log and a session of its own.
  *Unchecked*: the prober's result; no check ran.

| Item | Leg, folder | State | Result |
|---|---|---|---|
| 100 `$ARGUMENTS` in a plugin skill | P10-1, `skills/P10-1` | Proven | Replaced by the typed text, whole, in a typed skill, a Skill-tool call and a fork's task |
| 101 a workflow script's `budget` | P10-4, `steps/P10-4` | As corrected | `total` null and `remaining()` Infinity, whatever the cap or the directive |
| 102 the width of one `parallel()` | P10-5, `steps/P10-5` | As corrected | Twenty thunks: 14 at once, the rest queued; the cap is `min(16, CPUs - 2)` |
| 103 an open `data` object in a schema | P10-6, `steps/P10-6` | Proven | The step returned the two keys its prompt named; one run |
| 104 a variable from shell start-up files | P10-7, `session/P10-7` | As corrected | In no hook process; the Bash child had it through the login-shell fallback |
| 105 `Grep` and a kept worktree | P10-8, `session/P10-8` | Seen | With no exclude line, a search from the project root prints lines of its files |
| 106 `/clear` under a running workflow | P10-9, `session/P10-9` | As corrected | The step's next call carried the new session id, seconds after `SessionStart` |
| 107 typed arguments with `--` and quotes | P10-10, `skills/P10-10` | Proven | Reach the script's `args` whole, as one string; models passed scripts of their own |
| 108 a step's label during the run | P10-13, `steps/P10-13` | As corrected | No run record, no label in `SubagentStart`; the step journal and a meta file hold it |
| 109 the built plugin's typed fork | P10-2, `skills/P10-2` | Unchecked | Its reply is the session's; two MCP tools, web tools, no `ToolSearch` |

## Item 100 — `$ARGUMENTS` in a plugin skill

Proven: the prober's `m1` to `m3` and the check's `k1m1` to `k1m3`, one session a case, each given
the text `open x -- a "b"`. Extends item 73 of [[topic:platform-proven-6]], which showed the plugin
variables only.

- **A typed main-session skill** (`m1`, `k1m1`): the body reaches the model in an `isMeta` user
  record that opens `Base directory for this skill: <folder>`. Its line `Arguments: $ARGUMENTS`
  reads `Arguments: open x -- a "b"`, and the model's Bash call carried that text.
- **A model-visible skill called through the Skill tool** (`m2`, `k1m2`): the call's `args` field is
  substituted the same way. The body is in the `isMeta` record that follows the `Launching skill`
  tool result, not in that result.
- **A typed `context: fork` skill** (`m3`, `k1m3`): the fork's agent's first record reads `Topic:
  open x -- a "b"`. The main transcript holds no `Agent` call, `num_turns` is 0, and the agent's
  `SubagentStart` came 0.5 s after the expansion (`k1m3`).
- `UserPromptExpansion` carries the typed text as `command_args`.
- The platform's delivery is exact; a model's copy need not be: `m3`'s agent retyped the text with
  two more spaces in its own Bash call.
- Not shown: a single quote or a newline in the text; a skill given no argument; a fork inside a
  step; an installed plugin.

## Item 101 — a workflow script's `budget`

As corrected. The prober's `bud` and `bud2` varied the session's dollar cap only; the check's
`k4cmd`, `k4plain` and `k4ctl` tried the source the Workflow tool's own description names, and it
read the binary's text. Each script read `budget` before and after its one step.

- A script has a global `budget`: an object with `total`, `spent()` and `remaining()`.
- **`total` is null and `remaining()` is Infinity in every run:** under `--max-budget-usd 1` and
  `0.05` (the second stopped its session on the cap, `error_max_budget_usd`, its run `completed`);
  with a `+500k` directive typed as the command's arguments (`k4cmd`) and as the prompt's first line
  (`k4plain`); and with neither (`k4ctl`).
- The tool's description calls `budget.total` "the turn's token target from the user's
  "+500k"-style directive". The 2.1.332 binary's runner starts every run with `tokenBudget: {total:
  null, …}`: on this version no input gives a finite total, so a floor tested against `remaining()`
  never fires.
- `spent()` counts output tokens: across the step it rose from 65 to 130, from 29 to 82 and from 30
  to 66 (the check's three runs).
- Not run: an interactive session; another version.

## Item 102 — the width of one `parallel()`

As corrected: two runs (`wid`, `wid2`), not rerun; the check recomputed the overlap from the run
records' own stamps.

- One `parallel()` over twenty agent thunks, each step writing one file: 14 ran at once from the
  start, and the rest started as slots freed. All twenty ended `done`, none was refused, and no hook
  log holds a batch message. The runs took 79.8 s and 56.4 s.
- **The cap** is per workflow, `min(16, available CPUs - 2)`, by the Workflow tool's description: 14
  on this 16-CPU machine. Calls beyond it queue.
- **A `parallel()` given promises throws:** "parallel() expects an array of functions, not
  promises". The plugin's script passed promises, and its named run failed so (`wid2`).
- **What ran was a corrected copy.** In both sessions the main model edited the run's saved copy
  under the session folder, to `() => agent(…)`, and started that: by `resumeFromRunId` (`wid`) and
  by `scriptPath` (`wid2`). The run records' `script` fields hold it. The launch result invites that
  route (item 66 of [[topic:platform-proven-4]]).
- Not shown: a machine with another CPU count; more than twenty calls; two workflows at once; what
  a nested child's calls count against.

## Item 103 — an open `data` object in a step's schema

Proven, one valid run (`schem2`), not rerun. Beside items 37 and 96 (a closed object; a `oneOf`).

- The step's schema typed `data` as `{type: "object"}` and nothing more, and its prompt named two
  fields. The `StructuredOutput` input at `PreToolUse` held `data` with both keys and their values
  verbatim, and the run record's result holds the same object: nothing was stripped or refused.
- The keys were named in the step's prompt, not in a method file the step read.
- An earlier run is void: its step never called `StructuredOutput`.
- Not shown: keys that only a method file names; a schema that names some properties of `data`.

## Item 104 — a variable from the shell's start-up files

As corrected: the session group's `p107a` and its control `p107b`, allowedTools `Bash`, not rerun;
the check read their logs, the start-up trace and the binary's text. Extends item 78 of
[[topic:platform-proven-6]] (`env` from settings) and item 99 of [[topic:platform-proven-7]] (the
shell snapshot).

- **The arms.** `p107a` ran with `ZDOTDIR` naming a scratch folder whose four zsh start-up files
  each export one variable, its value naming the file; `p107b` ran without `ZDOTDIR`. One Bash call
  printed the variable, and the plugin's logger recorded it as its own process had it.
- **No hook process had it:** unset at all four events of `p107a` (`SessionStart`, `PreToolUse`,
  `PostToolUse`, `SessionEnd`), while the Bash child printed the value of `.zlogin`. In `p107b` it
  is unset in both.
- **The Bash child got it from the fallback.** The trace shows two login shells 10.0 s apart and
  the `PostToolUse` 0.2 s after the second: the snapshot timed out, and the command ran in the login
  shell of item 99.
- **The snapshot,** by the binary's text: it sources the home directory's own `.zshrc` whatever
  `ZDOTDIR` says. In the CLI it carries `PATH`, functions, aliases and options and no other
  variable; only the `claude-desktop` entrypoints carry more.
- Not shown: which start-up files reach a Bash command when the snapshot works; another shell; a
  step's or an agent's call.

## Item 105 — `Grep` and a kept worktree

Seen: the session group's `p108` and the check's `k8b`, allowedTools `Grep`. Goes beyond item 14 of
[[topic:platform-proven]], which covers a folder that `.git/info/exclude` names.

- Each project held a linked git worktree at `.claude/worktrees/keeper` and no exclude or ignore
  line that names it (in `p108`, `git status` lists `?? .claude/worktrees/`).
- `Grep` with no `path`, from the project root, printed lines of the worktree's files
  (`.claude/worktrees/keeper/keeper-notes.md:1:…`), of a plain file under `.claude/` and of a file
  in the root. With a `path` under `.claude` it printed the worktree's lines again.
- Not shown: a worktree the platform made (items 81 and 84); `Glob` there (an excluded folder: item
  75); the same search once an exclude line names the folder; a step's or an agent's call.

## Item 106 — `/clear` under a running workflow: the order of the events

As corrected: the session group's four interactive sessions in tmux panes (the flags above, less
`-p`, the output format and the `/dev/null` input), not rerun; the check read the four hook logs.
Below, A1 and A2 are `arm-A-sample1` and `-sample2`, B1 and B2 `arm-B-attempt1` and `-attempt2`.
Goes beyond item 68 of [[topic:platform-proven-5]], whose two sessions each had a step's call in
flight, and none a `/clear` between two steps.

- **The pair.** `SessionEnd` with `reason: clear`, then `SessionStart` with `source: clear` and the
  new session id, 77, 105, 208 and 451 ms later (item 68 saw it within 0.15 s).
- **A step's call in flight** (A1, A2): the step's next hook event carried the new id, 4.86 s and
  4.16 s after that `SessionStart` hook began. In A2 it was the `PostToolUse` of the call in flight.
  In A1 the platform had put the step's `sleep 45` in the background, and the call in flight was the
  model's own poll.
- **Between two steps** (B2, the script pausing 45 s): the second step's first `PreToolUse` came
  44.5 s after the `SessionStart` hook began, and every event of that step carried the new id.
- B1's `/clear` came after its run had ended, and decides nothing.
- Not shown: a step's call that falls inside the `SessionStart` hook's own run. The order was seen
  with margins of seconds, in three cases; "always" is not claimed. Nor: a second `/clear`.

## Item 107 — typed arguments with `--` and double quotes

Proven: the prober's `t1` and `t1b`; the check's `k10` and `k10b` read the script's own view. Each
typed `/<plugin>:args open x -- a "b"`, the command telling the model to call `Workflow` with the
named workflow and that text as `args`. Goes beyond item 31 of [[topic:platform-proven]], which
left `--` and quotes untested.

- `UserPromptExpansion` holds `command_args: 'open x -- a "b"'`, the model's `Workflow` call carries
  `args` as that one string, and the run record's `args` holds it whole (`t1`, `t1b`).
- **The script's own view** (`k10`, `k10b`): a script returning `{ args }` gave the run record the
  result `{"args":"open x -- a \"b\""}`: one string, `--` and the quotes intact.
- **The model passed a script of its own** in 3 of the 4 sessions, against the command's words: in
  `t1` beside the name, in `k10` and `k10b` alone, so that script ran. The text still arrived whole.
  Which script ran is what the run record's `script` field shows (items 49 and 50).
- Not shown: a newline or a single quote in the text; long input; `args` given as an object.

## Item 108 — a step's label during the run

As corrected: the prober's `admA` and `admB` and the check's `k13a` and `k13b`, each one workflow of
two typed steps in turn, labelled `spike 7: probeKey` and `controlLabel two`; a hook read the
session folder at every step event. The prober's three answers hold; its conclusion, that no hook
can read a label while the step runs, does not. Goes beyond items 56 and 57 of
[[topic:platform-proven-4]]; the folder's layout is item 55 of [[topic:platform-proven-3]].

- **No run record during the run.** At every step event of the four runs (22 in the check's two)
  `workflows/` held `scripts/` only. `wf_<run id>.json` is written once, at the run's end: 22, 26,
  65 and 112 ms after the last `SubagentStop` began.
- **No label in the payload.** A step's `SubagentStart` carries `agent_id`, `agent_type`, `cwd`,
  `hook_event_name`, `prompt_id`, `session_id` and `transcript_path`, and nothing else.
- **The step journal holds it.** In the run directory of item 56,
  `subagents/workflows/<run id>/`, `journal.jsonl` gains one line a step,
  `{"type":"started","key":…,"agentId":"<agent id>","label":"<label>","phase":…}`. Beside the
  step's transcript, `agent-<agent id>.meta.json` holds the label as `description`.
- **When.** Both were on disk at the first `PreToolUse` of each of the four steps of `k13a` and
  `k13b`. At its `SubagentStart` the first step found the `launched` line alone and no meta file (2
  of 2); the second found its own `started` line already written, and its meta file not (2 of 2).
- The saved script under `workflows/scripts/` holds every label from the launch, and ties none to
  an agent id. The prober's own session folders hold the same `started` lines; its watcher read
  `workflows/` only.
- The platform documents neither file.
- Not shown: steps started by one `parallel()`; an untyped step; a nested child's steps or a
  resumed run (items 59 and 65 there); a run that a `/clear` cut in two.

## Item 109 — the built plugin's typed fork

Unchecked: `r1` and `r2` on 2026-11-29, the built plugin at `42a374d1`, `--effort medium`, a
two-tool stand-in MCP server, typed `/vsdd-factory:research`. Extends item 89 of
[[topic:platform-proven-7]].

- The fork's `SubagentStart`, tool calls and `SubagentStop` carry `agent_type` `<plugin>:<agent>` and
  an `agent_id`, with the agent file's effort (none at `SubagentStart`); the main session takes no
  turn after it: `num_turns` 0, `result` the fork's reply. It ran on that file's model.
- By the session's records it called both MCP tools as its agent file names them, `WebSearch` and
  `WebFetch`, never `ToolSearch`.
- Not shown: the plugin's own servers (`mcp__plugin_…`); more MCP tools; a fork in a step; an
  installed plugin.

## Legs not run

| Leg | Question | Why not run |
|---|---|---|
| P10-3 | One real `drive` session over two workflows: a pause, a typed `decide`, the resume | Needs the `drive` skill and two workflows, which are not built |
| P10-11 | What the CI image gives the jobs `git-floor` and `team`: git 2.34.1, an sshd, a root container | Needs a push, which waits for the user's word |
| P10-12 | `gh pr close` of an open and of a closed pull request: the exit status and the state after | Needs a repository the user names |
