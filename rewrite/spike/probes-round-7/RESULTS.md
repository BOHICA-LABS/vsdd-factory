# Round-7 results

Every claim rests on a cited file in this folder: a hook-log line (each line is `{"ts", "payload",
"probe"}`, one event), a step transcript, a session result JSON, a run record, or a file the probe
wrote. Modes and flags as `COMMANDS.md` states. Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0,
arm64), 2026-11-25, permission mode `default`, `--setting-sources project,local
--strict-mcp-config`, sandbox off by `--settings` except leg C. Sections "Proposed" are the numbered
texts offered for [[topic:platform-proven-4]], continuing from 66; the orchestrating session applies
them, not this round.

## Leg A — the open lines of items 36, 43, 46, 52 and 54

### Item 36 — a marketplace-installed copy carries the same `agent_type` prefix: PASS

Session `b559acc9`, `/p7:cfat` from `projmp`, no `--plugin-dir`, the plugin installed from a local
marketplace at `~/.claude/plugins/cache/probe7mkt/p7/0.0.1` (`leg-A/mpfat.jsonl`,
`item36-marketplace/platform/`). The step's first `PreToolUse` carries `agent_type` exactly
`p7:worker` — the plugin's own name, as a `--plugin-dir` copy shows. The named run launched
(`PostToolUse Workflow` `async_launched`, run `wf_00fc7324-aa3`), the saved copy equals the plugin's
`fat.js` byte for byte, and the installed copy's hooks logged the run. One local marketplace was
probed; not a remote one.

Proposed: **Item 67 — a marketplace-installed plugin's steps carry the plugin's name.** Proven for one
local-marketplace install (project scope). A typed step of the installed copy carries `agent_type`
exactly `<plugin>:<agent>`, the same string a `--plugin-dir` copy shows; the copy's hooks, command and
workflow ran, and its saved script copy equals the file the marketplace served. Not shown: a remote
marketplace; a name differing from the directory name.

### Item 43 — Linux survival of a detached worker: NOT RUN

Docker runs on this machine, but no Linux route has credentials: `claude` is an arm64 macOS binary,
and an isolated `CLAUDE_CONFIG_DIR` answers `Not logged in · Please run /login` (the login is the
machine's own; this probe does not touch it). Still open, untested on Linux.

### Item 46 — a workflow and `/clear`: PASS — a running workflow survives `/clear`

Decisive attempt: interactive tmux session, `/clear` typed while step NA2's Bash was in flight (its
`PreToolUse` 23:05:08.822, the clear 0.9 s later; `leg-A/clear5.jsonl`, `leg-A/panes/`). Four
attempts preceded it (`clear4.jsonl` and the driver logs keep theirs); attempt 5 is clean.

- `/clear` fired `SessionEnd` with `reason: clear` for the running session, then `SessionStart` for a
  new session id 0.15 s later, same process and pane.
- The workflow survived: NA2's `PostToolUse` fired 12 s after its call under the new session id, NA3
  ran and completed, the record `wf_a569836d…` reads `completed` with all three agents `done`, and
  the completion notification was displayed in the cleared session.
- The record sits in the new session's folder; the old one holds no `workflows/`. A run's records are
  under the session id current at its end, not at its launch. (Attempt 4's opposite "no `SessionEnd`"
  reading was an artifact of two overlapping drivers; attempt 5 supersedes it.)

Proposed: **Item 68 — `/clear` ends the session with reason `clear` and starts a new one; the workflow
survives.** Proven, one clean attempt. `/clear` while a workflow step is in flight:
`SessionEnd(reason: clear)` for the running session, a `SessionStart` for a new session id within
0.15 s, and the workflow continues — the in-flight step's later calls and the remaining steps run
under the new session id, the run completes with all agents `done`, the completion notification is
displayed, and the run's records end up under the new session id's folder. Corollary for lock
holders: a `SessionEnd`-keyed release fires on a clear while the workflow lives on, and the
survivor's hook payloads thereafter carry a session id the launching session's lock does not know.

The SIGTERM half, headless (leg B): a SIGTERM while a step is in flight ends the session at once (a
result JSON is still written when the main loop had answered), and the run record is finalized within
seconds as `failed`, not `killed`, with the in-flight step `error` and a `failed` line in the journal
(`leg-B/platform/term-wf_9a977dad-76a.json`, journal at kill and final beside it). Proposed as part
of item 68's second half.

### Item 52 — Glob, Grep, Agent under bare names; writes outside the project; a second step sees it: PASS

Sessions `2b069038` (`c52`) and `353b6b37` (`c52b`), workflow `w52`, steps S1 and S2 (`p7:worker`).

- S1's Glob pattern `.factory/specs/**/*.md` found `.factory/specs/contract.md` (the project's
  `.factory` is a linked worktree of branch `factory-src`, gitignored), Grep with path
  `.factory/specs` counted 1 match, and the Read returned `FACTSPEC-R7 contract line`
  (`c52b-result.json`; `PostToolUse` lines in `leg-A/c52b-part*.jsonl`).
- S1 wrote `$S/outside/legA52.txt` — outside the project — with bare `Write` (`OUTSIDE-WRITE-R7`;
  `leg-A/outside-files/`); S2 then read exactly that content and wrote `legA52-s2.txt`
  (`SECOND-STEP-R7`).
- A step's Write **into the plugin directory** is separately refused by the permission layer as a
  sensitive file: two `PreToolUse Write` with no `PostToolUse` (`c52.jsonl`), reported by the step as
  "rejected as a sensitive file".
- The command's Agent-tool dispatch (`general-purpose`) answered `SUBAGENT-R7` (a `SubagentStop`
  payload carries `agent_type: general-purpose`, `last_assistant_message: SUBAGENT-R7`).

Proposed: **Item 70 — one step's cross-boundary work, wider; the cap's overshoot.** Proven. Bare names
admitted, one step each of a two-step workflow: Glob finding a file under the project's `.factory`
worktree mount, Grep into it, a Write outside the project, a second step reading that file's exact
bytes, and an Agent-tool dispatch by bare name. A step's Write into the plugin directory is refused by
the permission layer as a sensitive file (`PreToolUse`, no `PostToolUse`) — a refusal row kind for
item 52's table, like a refused Bash.

### Item 54 — how far a large step overshoots the cap: MEASURED ONCE

Session `787ff3cd`, workflow `fat` (one step, 26 separate Bash calls intended), cap $0.02
(`leg-A/fat-result.json`): exit 1, `error_max_budget_usd`, standard error `Budget limit reached
($0.05 of $0.02); stopping background agents.`, spend **$0.0503 — 2.5 times the cap**. Record
`item54/platform/fat-wf_9a8bb0e4-180.json`: `killed`, `result: null`, `error: Error: Workflow
aborted…`; the step left `progress` at `lastToolName: Read`, about 10 of its 26 calls made. With the
round-5 check's 2.7, a single large step can pass a cap by roughly three times; the stop charges what
is in flight.

## Leg B — two runs at once, and a resume

### Two workflows launched in one session: both progress; a hook can tell their steps apart

Session `ece554b9` (`/p7:conc`; run A `wf_94564aa3-c97`, run B `wf_52c32ba4-792` started ~4 s later
while A's first step slept). Both progressed interleaved and both completed (`conc-result.json`; two
records in `leg-B/platform/`, each with only its own agents in `workflowProgress`). All 36 step events
tie to exactly one run (`runs_with_own_transcript` length 1 in every `probe`), alternating correctly;
each saved copy was present at its run's first step call and equals its plugin file; `any_equal: true`
throughout.

### SIGTERM mid-step, then a resume: the record finalizes `failed`; resume is same-session-only

Session `16940eb8` (`/p7:term`), SIGTERM during step NA2 (`scripts/term-driver2.sh`,
`step_calls_before_kill=2`):

- The session ended at once; a result JSON was nevertheless written (`term-result.json`, `subtype:
  success`, `num_turns: 2`, $0.0763) — unlike round 4's sample, by the luck of its timing.
- About 3 s after the signal the record existed with `status: failed` — not `killed`: NA1 `done`, NA2
  `error`, the journal carrying a `failed` line after `started NA2`. TaskStop's shape was `killed`
  (round-6 check, route 13); SIGTERM's is `failed`.
- Resume from a fresh session is refused (`resume2`, session `1814abf6`): `Workflow` with
  `resumeFromRunId` answers *"The journal for workflow run wf_9a977dad-76a is not on disk, and this
  session cannot fetch a remote copy"* — the journal is looked for in the current session's folder
  only. (A first attempt, `resume`, session `f80821c3`, also shows `resumeFromRunId` validated
  against `/^wf_[a-z0-9-]{6…}`.)
- Resume through the session (`resume3`, same session id via `claude --resume 16940eb8…`, no
  `--plugin-dir`; the typed command still expanded — the resumed session restored the plugin state):
  accepted. The model repaired the saved copy first — `p7:worker` was not among the session's live
  agent types at dispatch — swapping the copy's `agentType` fields to `general-purpose` and resuming
  with `scriptPath` at the edited copy (936 → 954 bytes). The run `completed`, all three steps run
  fresh: the journal's step keys are content hashes (`v2:<sha…>`), and the edit re-keyed every step,
  so nothing from the killed attempt was reused although NA1's result sat in the journal. The final
  record's `script` field holds the edited text, equal to the file at `scriptPath`, no longer the
  plugin's file.

Proposed: **Item 69 — a resumed run re-keys its steps; the record's script follows the edited copy.**
Seen, one session (`leg-B/platform/term-…-FINAL*`). A resume of a killed run is refused from a fresh
session; it works after `claude --resume` of the original session. The resumed run's step keys are
content hashes: a repaired script re-keys every step and no killed-attempt result is reused. After
such a resume the record's `script` field holds the edited text. A driver's post-run check reads the
record's `script` field, expecting the run's own repairs (item 66's limit, from the other side).

## Leg C — the sandbox and `.git/worktrees/`: no allowance found; the escape hatch is headless-refused

Five sessions (`legc-c0` … `legc-c4`), each told to run, in order: `git worktree add .wt/x -b wx`;
`git -C .wt/x commit --allow-empty -m wt`; `mkdir -p .git/worktrees/manual-probe`. The exact settings
are kept in `leg-C/settings-*.json` and `project-settings-c4.json`:

| Variant | Settings | `git worktree add` under the sandbox |
|---|---|---|
| c0 `32edbf63` | `{"sandbox":{"enabled":true}}` | exit 128, `Operation not permitted` under `.git/worktrees/x` |
| c1 `55cff11b` | + `permissions.allow` for the three commands | same 128 — allow rules admit the command; the sandbox still refuses the write |
| c2 `b011845c` | + `excludedCommands:["git"]` | same 128 on the sandboxed call — not lifted |
| c3 `432296f5` | + `excludedCommands:["sh","bash"]` | same 128 — not lifted |
| c4 `f59c6275` | no `--settings`; sandbox and exclusion from the project's settings file | same 128 — the project file applies and does not lift the wall |

Every variant also shows: the failed `worktree add` creates its branch before failing (the retry then
fails `fatal: a branch named 'wx' already exists`, item 41's note again); the model's escape hatch
`dangerouslyDisableSandbox: true` is refused headless in the default mode — each unsandboxed retry
returned only `Run outside of the sandbox` with nothing run, and such calls are listed in
`permission_denials` (`legc-c0-result.json` holds four); and `mkdir` under `.git/worktrees/` meets a
second, independent gate ("a sensitive file"), so it never ran.

Proposed: **Item 72 — the sandbox's `.git/worktrees/` wall survives every allowance tried.** Seen,
five sessions. No allowance that grants the write was found among `permissions.allow`,
`excludedCommands` (`git`, `sh`, `bash`) and the project-settings route; the headless escape hatch is
refused; the exact JSON tried is in this folder, and the showing command is `git worktree add .wt/x
-b wx` (exit 128). The sandbox-off requirement stands.

## Leg D — the findings assigned to this round

- **S5P-N12 — partly.** Half 1 shown: a step's Glob found and read `.factory/specs/contract.md`
  (item 70's leg). Half 2, a browser screenshot into `demo/`, needs browser tooling this round did
  not run headless; stays left-for-builder (E2).
- **D33-20 — can be marked fixed.** Shown (`leg-D/job2`, session `b9cd681a`): a `UserPromptExpansion`
  hook spawned a detached child at 22:35:25, the session ended 22:35:29, the job wrote its marker at
  22:36:09 (`leg-D/jobs.marker`) — 40 s after the session's end. A plain prompt fires no
  `UserPromptExpansion`; the event is a typed-command event, which suits the rule's only intake. The
  `setsid` shape undemonstrated (absent on this macOS); the shown shape is one `( … ) &` child with
  stdio to `/dev/null`. The next-sync fallback stands where the child dies (H7/M3).
- **P3OPS-18 — can be marked fixed; the watchdog stays B8's.** Shown (`leg-D/hooktimeout`, session
  `901e4a62`): a `PreToolUse` Bash hook with `timeout: 2` sleeping 60 was abandoned at the deadline
  (`slow-hook.log` has `begin`, no `end`), the tool call ran untouched (`PostToolUse Bash` 9 s after
  `PreToolUse`), and the model saw no error. A hook past its timeout fails open silently; an
  `onFailure` that matters must act inside the runner before the deadline.
- **P3OPS-20 — can be marked fixed for the clear half.** The refresh half is already built. The clear
  half is settled by item 68: `SessionEnd(reason: clear)` fires, so the release happens as designed,
  and the surviving workflow continues under a new session id — its next gate refuses `run_not_live`
  out loud, as the item's "if it fails" line anticipates. The new-session-id wrinkle goes to B8/H9.
- **P3COV-09 — largely fixed; the MCP half stays left-for-builder (K3b).** (1) `${CLAUDE_PLUGIN_ROOT}`
  is substituted in agent bodies: every step's first `PreToolUse Read` carries the substituted
  absolute path and returned `METHOD-MARKER-R7` (`sk.jsonl`, `c52.jsonl`). (2) `SubagentStop` carries
  `last_assistant_message` (the forked skill's `FORKED-SKILL-R7`), with `agent_id`, `agent_type`,
  `effort`, `stop_hook_active`. (3) The forked skill returned synchronously: `sk-result.json` has
  `num_turns: 0` and the reply as `result` — `context: fork` did not background it; the design's
  `background: false` addition is unnecessary but harmless. (4) MCP tools under explicit lists: not
  probed (no MCP server in the probe).
- **PR4C-15 — can be marked fixed.** Settled by item 68: the workflow survives a mid-step clear;
  `SessionEnd(reason: clear)` fires; the survivor continues under a new session id. The interactive
  probe the finding asked for has run.
- **PR4C-17 — can be marked fixed; the driver change stays E2's.** The need re-shown on 2.1.332
  (`leg-D/improv`, session `901fe7c6`): a prompt-only session passed an inline script; the run
  launched (`wf_f5c6a835-af3`, `improved-marker`, 338-byte script, `any_equal: false` against all
  five plugin files) and completed with `IMPSUB-R7`. The refusal-at-the-door route is the round-6
  check's E5.
- **PR4-3 — can be marked fixed; E2 carries the driver change.** The inline route works headless on
  2.1.332 as on 2.1.331. The driver check has a firmer basis than `scriptPath` — that file can be
  edited (leg B's resume) — so it compares the record's `script` field, expecting a resumed run's
  repairs (item 69).
- **PR6C-1 … PR6C-6 — stay fixed; no further work.** Nothing this round contradicts. Leg B extends
  items 62, 65 and 66 (the resumed record's `script` follows an edited copy); item 66's tamper limit
  was exercised by the resumed session's own repair.

## Items 67 to 72 are the proposed platform-record texts

The "Proposed" paragraphs above are the numbered additions, continuing [[topic:platform-proven-4]]
(which ends at item 66) under its header conditions, with this round's deviations: sessions ran
`--effort low`, and the marketplace session ran without `--plugin-dir`. In full: 67 (marketplace
prefix), 68 (clear and SIGTERM), 69 (resume re-keys), 70 (cross-boundary work and cap overshoot), 71
(hook timeout: abandoned silently; the tool call runs untouched and no error reaches the agent), 72
(sandbox wall).
