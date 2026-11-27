# Platform probes, round 10 — skills group: results

Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64), 2026-11-27, load average 430 to 491.
Five headless sessions, permission mode `default`, the launching step's fifteen `CLAUDE*` variables
stripped in every leg, the plugin loaded with `--plugin-dir` and nothing else, the sandbox off
through `--settings`. Flags, budgets and costs: `COMMANDS.md`. Every claim below cites the copied
file that shows it (`P10-<leg>/…`), never a model's word alone.

## Corrected by the check

The independent check (`../CHECK.md`) holds over this file. What it corrects or narrows, with its
section, so the reader is sent there:

- **P10-10 (CHECK.md sections 1–3):** the yes stands, but the script's own view of `args` was
  inferred by this group, not read: `wfargs.js` never reads `args`, so the `typeof args === "string"`
  below rests on the run records only. The check read the script's own view (reruns `k10`, `k10b`):
  one string, `open x -- a "b"` — and those two scripts were the models' own (`return { args }`), not
  the named workflow; the model passed its own script in place of the named workflow in 3 of the 4
  sessions given this command text (`t1`, `k10`, `k10b`; CHECK.md sections 2, 3 and 6 item 7), so
  `t1` below is not a second run of the named workflow.
- **The left-list (CHECK.md sections 2 and 5):** transcript `07f42941` — whose indices 29, 31, 33 and
  46 are the case-2 records of `P10-1/delivery-records.json`, and which this group's notes had labelled
  "aborted-none" — is `m2`'s transcript, and the check found the indices exact there; and the empty
  `~/.claude/plugins/data/p10s-inline/` named in `COMMANDS.md`'s list of leftovers is the steps
  group's, not this group's.

## Answer first

**P10-1 — yes, all three cases: `$ARGUMENTS` is replaced by the typed arguments, byte for byte.**
Case 1, a typed main-session plugin skill: the transcript record that carries the delivered body
reads `Arguments: open x -- a "b"` where the skill file has `Arguments: $ARGUMENTS`
(`P10-1/delivery-records.json`, session `m1`; `P10-1/hooklog-m1-part01.jsonl` PreToolUse shows the
skill's own echo run as `echo 'MAIN-ARGS' 'open x -- a "b"'`, and the reply was `MSDONE`). Case 2,
a model-visible skill called through the Skill tool: the model's call carried
`{"args": "open x -- a \"b\"", "skill": "p10:mvsk"}`, the body that came back to the model reads
`Arguments: open x -- a "b"`, and its echo tool result printed `MVSK-ARGS open x -- a "b"`
(`P10-1/delivery-records.json`, session `m2`; `P10-1/hooklog-m2-part01.jsonl`). Case 3, a typed
`context: fork` skill: the fork's task, as the `p10:researcher` agent received it on its transcript,
reads `Topic: open x -- a "b"` where the file has `Topic: $ARGUMENTS`
(`P10-1/delivery-records.json`, session `m3`; its `SubagentStop` carries
`agent_type: p10:researcher`). In no case was `$ARGUMENTS` delivered unsubstituted.

**P10-10 — yes: a typed `spike open x -- a "b"` reaches `args` whole.** After typing
`/p10:args open x -- a "b"`, the expansion payload holds `command_args: 'open x -- a "b"'`
(`P10-10/hooklog-t1b-part01.jsonl`), the Workflow tool call carries
`{"name": "p10:wfargs", "args": "open x -- a \"b\""}`, and the platform's own run record — the file
`workflows/wf_<run id>.json` in the session's project folder — holds
`"args": "open x -- a \"b\""`: one string, `--` and the double quotes intact, both runs
(`P10-10/run-records.json`, runs `wf_853b3155-4d4` and `wf_5fb9c1c7-7c6`, both `status: completed`;
`t1b` repeats `t1` under load).

## P10-1 in detail (three cases, one session each)

All three skills carry the argument on one labelled line, as F-b has it (`Arguments: $ARGUMENTS`,
or `Topic: $ARGUMENTS` in the fork), and ask for one Bash `echo` of that line's text. The arguments
in every leg: `open x -- a "b"` — the separator and a double-quoted word, the two shapes item 73
did not cover and the frame's F-e must survive.

- **Case 1 (`m1`, typed main-session skill `msk`).** Two records show the delivered body with the
  substitution: the first `user` record after the typed prompt (transcript index 5) and its
  `api-request-blob` copy (index 25), both introduced by the platform's
  `Base directory for this skill: <plugin>/skills/msk`. The model then made exactly one Bash call,
  `echo 'MAIN-ARGS' 'open x -- a "b"'` (PreToolUse and PostToolUse in the hook log), and replied
  `MSDONE`. Not shown: an argument holding a single quote (F-e forbids it), a skill taking no
  argument.
- **Case 2 (`m2`, model-visible skill `mvsk`).** The chain is on the transcript: the model's
  `Skill` tool_use with `args` exactly `open x -- a "b"` (index 29); a `tool_result` `Launching
  skill: p10:mvsk` (index 31); the expanded body delivered to the model in the user-role record
  that follows (index 33) — the Skill tool_result itself does not carry the body, a separate
  injected record does; then the echo's `tool_result` `MVSK-ARGS open x -- a "b"` (index 46). The
  hook log shows the same call as `POST Skill {"success": true, "commandName": "p10:mvsk"}`.
- **Case 3 (`m3`, typed `context: fork` skill `frk`).** The platform ran the fork with no main-
  session turn (`num_turns 0` in the envelope); the subagent's transcript begins with its task,
  delivered with the substitution: `Topic: open x -- a "b"`. The fork's echo, recorded by the hook
  under the agent's `SubagentStop {"agent_type": "p10:researcher", "agent_id": a307163771d3d3574}`,
  reads `echo 'FORK-TOPIC' 'open x -- a   "b"'` — two spaces more than typed, and its returned text
  repeats that: the agent's own re-copy at effort `low`, not the platform, which delivered the task
  exactly. The fork returned in the same run (`m3` result: `FORK-TOPIC … FORKDONE`).

Cost of the leg: $0.075, three sessions.

## P10-10 in detail

`t1b` (the clean route): typed prompt `/p10:args open x -- a "b"`; the `UserPromptExpansion`
payload carries `command_name p10:args`, `command_args 'open x -- a "b"'`,
`expansion_type slash_command`; the model made one Workflow call named `p10:wfargs` with
`args "open x -- a \"b\""` and no script; the run record written by the platform beside the
session's other state holds `args` as that one string with `workflowName wfargs` and
`status completed`. `t1` (the repeat) differed only in the model passing an inline `script` field
alongside `name` and `args` against the prompt's instruction; its run record again holds `args`
whole. `typeof args === "string"` in both (the value is a JSON string in the run record). The two
runs bracket the hop item 31 left open — the model copying text with `--` and double quotes into
the Workflow call — and the hop item 31 named untested — the transport from that call to the
script's `args`: both whole, twice, under load 430 to 491. Cost of the leg: $0.118, two sessions.

Not shown: newlines in the mission (F-b's line is single-line and the plans' missions are
single-line); an argument holding a single quote; the programmatic object form of `args` (item 31's
caveat stands).

## Proposed additions to the platform record (unnumbered; the orchestrating session numbers them)

- **Arguments in a plugin skill's body.** In a plugin skill, the placeholder `$ARGUMENTS` is
  replaced by the arguments typed after the command's name — whole, `--` and quotes included — in
  a typed main-session skill and in a `context: fork` skill's task; in a skill the model invokes
  through the Skill tool, the args field of the model's call is substituted the same way. The
  `UserPromptExpansion` payload records the platform's own parse of the typed text as
  `command_args`. The delivered body arrives in a `user` transcript record introduced by
  `Base directory for this skill: <folder>`; for a model-invoked skill the body rides a separate
  injected user record, not the `Launching skill` tool result. (Round 10, `P10-1`; Claude Code
  2.1.332.)
- **A typed command's arguments reach the workflow script whole.** The `args` a Workflow run
  receives is the string as typed after the command's name, `--` and double quotes included, as
  the run record `workflows/wf_<run id>.json` shows (`args`, a JSON string; here
  `open x -- a "b"`), on both the plugin-workflow route and an inline-script route; the model's
  copying of the text into the Workflow call is part of the path and was itself faithful. Extends
  item 31, which left `--` and quotes untested. (Round 10, `P10-10`; Claude Code 2.1.332.)

No entry in `extra-probes-10-skills.json`: nothing in either leg contradicts what a plan or the
design assumes — both rows' "A yes" branches hold as written.
