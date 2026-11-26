---
kind: doc
id: platform
sources: [BLUEPRINT.md#10]
---

# Platform facts: proven and not yet proven

Everything below is platform-documented or design-assumed. Eight rounds of probes have been run
against it with the spike plugin (rounds 1-4: 2026-11-23/24, 2.1.331; 5-8: 2026-11-25, 2.1.332;
macOS, headless, `--plugin-dir`, but where an item says otherwise). Package [[package:B8]] tests each open item
before the packages that depend on it. Every settled item, its result, mode and evidence are in
[[topic:platform-proven]] (items 1 to 35), [[topic:platform-proven-2]] (36 to 49),
[[topic:platform-proven-3]] (50 to 55), [[topic:platform-proven-4]] (56 to 66),
[[topic:platform-proven-5]] (67 to 72) and [[topic:platform-proven-6]] (73 to 83); the table below is the index.
Slice-deciding items: 6, 10, 27-31, 34, plus 32, 35, 13's missing-launcher case, and the standing
CLAUDE.md observation (round 3).

| Item | State | Result in one line |
|---|---|---|
| 1 step result in the hook | Proven | Whole result in `tool_input`; a block makes the agent return again |
| 2 typed decision command | Proven | Expansion event carries name and args; block ends the prompt, reporting `is_error: false` (item 46) |
| 3 refused stop | Partly | Holds a text-returning agent, not a schema step; block the result call instead |
| 4 skill starts a workflow | Proven | Headless, invoked by a person; never on the model's own judgment |
| 5 plugin bin on PATH | Proven | Main session, dispatched agent, workflow step; person-typed `! vsdd` covered by the shim |
| 6 long Bash calls | Proven | A 600000 ms foreground call ran to its end in a step (item 42); leading `sleep 240` was guard-refused, `sleep 12` ran (item 83); what happens past the timeout is item 43 |
| 7 hook permission approval | Proven | Default mode, main session, agent, step; wave count is E3's |
| 8 tool lists | Proven | Steps strip Agent; schema results survive a Bash-only list |
| 9 hooks fire for MCP tools and WebFetch | Proven | Catch-all PreToolUse fired for `mcp__tiny__ping` in all three contexts and for WebFetch; named regex and alternation matchers fire in the main session (rerun C9); WebFetch upgrades http to https: a plain-http loopback fixture is unreachable (PR3-4) |
| 10 MCP tool lists | Proven | An agent listing `mcp__tiny__ping` called it from a dispatch and a step, and the main session called it with no tool list; a nonexistent spelling is dropped silently (visible-count is the agent's own account) |
| 11 agent frontmatter | Proven | `isolation: worktree` honoured for dispatches, ignored for steps, which pass it themselves (item 81); `omitClaudeMd` removes the injected CLAUDE.md (user-level shown; project leg untested); forked skills name plugin agents |
| 12 compaction hooks inside a step | Partly | The main session's manual compaction fired the hook, a step in flight (item 83); a step's own: block below |
| 13 missing hook launcher | Settled | Fail-open: exit 127 surfaced as a non-blocking hook error and did not block; prompt-expansion and PreToolUse legs unexercised; the self-guarding launcher is load-bearing (PR3-2) |
| 14 search tools and git exclude | Proven | `Grep` skipped the excluded directory; `Glob` lists its files (item 75) |
| 15 hook working directory | Proven | Payload cwd is the worktree for an isolated agent or step (item 81) |
| 16 worktree commands and the state mount | Partly | One clean isolated dispatch left a mounted `.factory` worktree intact; a kept-worktree dispatch is untested; the compaction-timing leg: one manual sample (item 83) |
| 17 fixed cost of an agent start | Measured | About 2.7-3.4k tokens with an explicit tool list, about 19k without |
| 18 survey tier override | Open | Needs the product; see the block below |
| 19 packaging assumptions N2-N8 | Open | Needs the installer; see the block below |
| 20 Node harness conformance | Open | Weekly conformance tier; see the block below |
| 21 perimeter yield | Open | Counted in E3; see the block below |
| 22 agent-start budgets | Open | Measured in E2 and E3; see the block below |
| 23 JUnit report detection | Open | Needs `vsdd init`; see the block below |
| 24 PDF and diagram engines | Open | First T5 task; see the block below |
| 25 scheduled headless commands | Open | Needs the scheduler recipe; see the block below |
| 26 step inherits agent effort | Open | Moot: every step is dispatched with its effort, which its payloads carry (item 53) |
| 50-55 round 5 | Proven | Typed command, no skill; isolation flags; tool names; a step's refusal; step effort; budget stop; records |
| 56-66 round 6 | Checked | Proven: 56, 59, 60, 62; as corrected: 57, 58; not supported: 61; seen by the check only: 63-66 |
| 67-72 round 7 | Checked | Marketplace `agent_type`; `/clear`, SIGTERM; resume; a step's writes; the cap; a hook's timeout; the sandbox wall |
| 73-83 round 8 | Checked | Indexed at the head of [[topic:platform-proven-6]] |
| 27 hook rewrite through updatedInput | Proven | Bash rewritten in main, dispatch and step, and a `StructuredOutput` field, in auto mode; the default mode is item 38; nested slot is the honoured spelling |
| 28 session id inside steps | Proven | Every hook event, step events included, carries the main session's id |
| 29 platform process among ancestors | Partly | On macOS with no sandbox, a Bash call in a step finds the session's `claude` as its nearest `claude` ancestor; hook, sandbox-on and Linux legs untested |
| 30 hook approval for Workflow | Proven | In the default mode (check rerun C30), a hook `allow` admitted a Workflow call absent from allowedTools; the round-3 run was in auto mode with no control |
| 31 typed workflow arguments | Proven | The typed text reaches the script's `args` as one string through the model's own Workflow call; quotes, newlines and long input untested |
| 32 forked skill dispatches | Proven | The fork's agent (tool list: Agent) dispatched and relayed; the fork returned synchronously |
| 33 bundled and user browser servers | Open | Needs a browser and the user's own server; see the block below |
| 34 encodeURIComponent | Proven | Present in the workflow script runtime |
| 35 runner-dispatch pairing | Proven | Overlapping dispatches (R5): each `SubagentStart` carries the session id, its dispatch's agent type and a distinct agent id; a pending admission keys on session and agent type |
| 36 a step's hook payload | Proven | Typed step: `agent_type` is exactly `<plugin>:<agent>`; untyped: `workflow-subagent`; main session: no such key |
| 37 a rewrite adds a key | Proven | The key reaches the script, declared or not, unless the object is closed: then the step fails |
| 38 allow plus rewrite, default mode | Proven | Bash and `StructuredOutput` in a step run rewritten; the silent-hook control is refused |
| 39 rewrite with no decision | Proven | Applied, then permission-checked as rewritten: it grants nothing and always changes what runs |
| 40 hook before the schema check | Proven | The hook sees a result first, the platform checks the rewritten input after; a block arrives wrapped |
| 41 Bash sandbox against git | Proven | Sandbox on, nothing granted: every write under `.git/worktrees/` is refused (what lifts it: item 72); a refused `worktree add -b` leaves its branch |
| 42 ten-minute foreground call | Proven | A 590 s call with timeout 600000 ran to its end in a step |
| 43 call past its timeout | Proven, macOS | Backgrounded, then killed at the step's final response; a double-forked `setsid` worker survives; Linux open |
| 44 Glob and Read on `.factory` | Proven | From a project-root working directory; from a story worktree unprobed |
| 45 git hooks in a linked worktree | Proven | An automatic merge runs `pre-merge-commit`, an explicit commit `pre-commit`; a hook sees the worktree's tracked files only |
| 46 expansion block; session end | Proven | Exit 2 ends a typed plugin command at zero turns; SIGTERM ends session and workflow; a workflow survives `/clear` (item 68) |
| 47 headless ten-minute ceiling | Proven | `claude -p` stops background workflows ten minutes after the last turn unless a variable is set (below) |
| 48 effort in hook payloads | Seen | Every payload of a step carries `effort.level` |
| 49 inline Workflow script | Proven | The tool accepts a `script`; a typed skill does not guarantee the named workflow runs |

Where a probe did not land as assumed, the deviation is a finding in `rewrite/findings/sources/`:
`extra-probes.json` (PR3-1 the temp-tree CLAUDE.md gap, PR3-2 fail-open launchers, PR3-3 `ask` in auto
mode, PR3-4 WebFetch and localhost), `extra-probes-4.json` (PR4-1 sandbox vs git,
PR4-2 the past-timeout call, PR4-3 the inline script), `extra-probes-5.json` (PR5-1 the
budget stop), `extra-probes-6.json` (PR6-1 to PR6-3), `extra-probes-7.json` (PR7-1 to PR7-6) and `extra-probes-8.json`
(PR8-1 to PR8-7); each
names what follows for the design or, for PR7-3, the choice still to make.

## Headless runs: what the first one (step 6) must set

What a `claude -p` run needs before it can deliver a story. The planner of [[package:W2]], the
`story-ready` fixture and [[package:E2]]'s first run provides each; so do the scheduler recipe of item
25 and every probe harness:

- **`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`** (item 47): `0`, or more than the longest run, in the driver's
  environment; without it the run is stopped ten minutes after the last turn, leaving no result.
- **The Bash sandbox off** (item 41) in 1.0 ([[packaging:sandbox-needs]]): with it on and nothing
  granted, the survey, every builder's commit and delivery are refused.
- **A block is not an error** (item 46): the driver tests `num_turns == 0` and the result text.
- **The named workflow ran** (items 49, 50, 66): the driver checks the run record's `script` field
  against the plugin's file.
- **A step's refusal** (item 52) is not in `permission_denials`: the driver reads the step transcripts.
- **A budget stop** (item 54) can exit 0 as `success` with a `result` key, and the cap is soft: on every
  run, whatever the exit code and subtype, the driver reads standard error and the run record,
  `completed` with the result, or `killed` with the running step's result lost.

## Items still open

### 12 (remaining leg)

- **The design relies on.** A step agent's own compaction fires the pre-compaction hook, as the main
  session's manual one did (item 83)
- **How to test.** A long step
- **If it fails.** The repeated identity in the prompt is the only protection
- **Why still open.** Round 8 could force only the main session's compaction; tested when E2 runs long steps

### 18

- **The design relies on.** Cheap models can be forced for tests through the survey's tier override
- **How to test.** A smoke run with `VSDD_TEST_TIER`
- **If it fails.** The smoke tier costs several times more
- **Why still open.** The survey is product, not platform; tested by the smoke run it names

### 19

- **The design relies on.** The packaging assumptions N2 to N8 (version floor, CI without credentials, tag pins,
  `claude plugin tag` in a subdirectory, keyless server silence, stale `agent` setting, cache migration)
- **How to test.** `install-check` and step X0
- **If it fails.** Each has a fallback in [[packaging:packaging-assumptions]]
- **Why still open.** Needs the marketplace installer and CI; R0 territory

### 20

- **The design relies on.** The Node harness matches the platform's workflow rules, including the agent counter
  shared by parent and child
- **How to test.** The weekly conformance tier
- **If it fails.** Fix the harness
- **Why still open.** Tests the harness against the platform; runs when the harness exists

### 21

- **The design relies on.** One clean pass per perimeter lets through few enough defects
- **How to test.** In E3, count findings first caught at a later perimeter
- **If it fails.** Raise the cap or add a lens (D9)
- **Why still open.** Needs the full delivery to measure

### 22

- **The design relies on.** A realistic story costs 8 to 12 agent starts and a six-story wave 70 to 90
- **How to test.** Measure in E2 and E3
- **If it fails.** Set the budgets from the measured numbers; cut clerk steps further
- **Why still open.** Needs the delivery the budgets price

### 23

- **The design relies on.** JUnit reports can be detected for the toolchains in use
- **How to test.** `vsdd init` on the eight projects in dry-run mode
- **If it fails.** The red gate opens a `blocked` decision with the reason `environment`, naming the missing report
- **Why still open.** Needs `vsdd init`

### 24

- **The design relies on.** The PDF and diagram engines work through `npx`
- **How to test.** The first task of T5
- **If it fails.** Decision D14: drop the skill
- **Why still open.** Belongs to T5; D14 is the exit

### 25

- **The design relies on.** `maintain` and `discover` start from a scheduled headless command
- **How to test.** The schedule recipe's probe
- **If it fails.** They run on demand only
- **Why still open.** Needs the scheduler (launchd or cron) that hosts the recipe

### 33

- **The design relies on.** What happens to the bundled browser server when the user runs their own; and that the
  pinned server refuses `file:` addresses with no option set
- **How to test.** Start a session with both configured, and open a `file:` address
- **If it fails.** The hook's check of navigation addresses applies to both spellings and to `browser_tabs`; a
  click cannot move a Chromium page from `http` to a `file:` address
- **Why still open.** Needs an interactive browser session and a second configured server

### 29 (remaining legs)

- **The design relies on.** The same ancestor walk on Linux, with the Bash sandbox on; and on macOS the walk
  from a hook and with the sandbox on
- **How to test.** Walk the process tree on a Linux machine; walk from a hook and with the sandbox on on macOS
- **If it fails.** The offered cut of lock liveness by process is not taken ([[topic:run-lock]]); nothing else
  depends on it
- **Why still open.** No Linux machine in the probe round; the macOS Bash-call result is in
  [[topic:platform-proven]]

### 36 (remaining leg)

- **The design relies on.** A step of the plugin installed from a remote marketplace, its root in the
  plugin cache, carries `agent_type` `vsdd-factory:<agent>`, as a `--plugin-dir` copy does
- **How to test.** One typed step from an installed copy, its payload logged ([[packaging:install-check]])
- **If it fails.** No review pass counts and delivery refuses, listing each uncounted pass and its type
- **Why still open.** Round 7 saw it from a local marketplace, the root its source folder (item 67)

### 41 (remaining legs)

- **The design relies on.** The factory's own git writes reach `.git/worktrees/` with the sandbox on; a
  hook runs outside the sandbox, as documented; whether a detached job worker does
- **How to test.** By the route of [[packaging:sandbox-needs]], commit in a linked worktree from a
  step, a hook and a detached worker
- **If it fails.** Factory runs need the Bash sandbox off ([[packaging:sandbox-needs]])
- **Why still open.** Round 7 lifted the wall from the main session only, for no factory git call (item 72)

### 43 (remaining leg)

- **The design relies on.** The detached job worker survives the kill of its starting call on Linux too
- **How to test.** The rerun of item 43 on a Linux machine, sandbox off and on
- **If it fails.** A job cannot outlive its step there, and a long gate fails out loud ([[topic:long-commands]])
- **Why still open.** No Linux route with credentials, round 7 included

### 44 (remaining leg)

- **The design relies on.** A reviewer with no shell whose working directory is a story worktree finds a
  contract by Glob under the absolute `<project dir>/.factory/specs`
- **How to test.** One step with that working directory and the tools Glob and Read
- **If it fails.** Contracts reach reviewers as paths in the story unit
- **Why still open.** Round 4 probed the project root only

Related lists: the packaging assumptions behind item 19 are [[packaging:packaging-assumptions]], and the hook
design's own platform facts are [[topic:hook-platform-facts]]. The caller-identity fallbacks that item 27 feeds
are [[topic:caller-identity]], and [[rule:step-results]] carries the step-result rule the StructuredOutput half
of item 27 grounds.
