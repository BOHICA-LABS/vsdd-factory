# Check of the round-7 probe results

2026-11-25, Claude Code 2.1.332 (`~/.local/bin/claude`), macOS (Darwin 25.5.0, arm64), git 2.50.1, uv 0.12.23.
Checked: `COMMANDS.md`, `RESULTS.md`, every file under `leg-A/` to `leg-D/`, `item36-marketplace/`, `item52/`,
`item54/`, `plugin-files/`, `scripts/`, `step-transcripts/`, the prober's scratch directory
`~/.vsdd-probes/round-7.JcdxM2/` (logs, drivers, prompts, snapshots), the session folders and main transcripts
of the round-7 sessions under `~/.claude/projects/`, `rewrite/findings/sources/extra-probes-7.json`, and the
ledger entries of the leg-D findings.

The check reran leg B whole (two runs at once; a SIGTERM mid-step, then a resume from a fresh session and
through `claude --resume`), leg A's items 46 (interactive, tmux) and 54, and leg C (ten sessions). Scratch
directory `~/.vsdd-probes/round-7-check.76n2yL/` (written `$K` below): plugin `k7` (`plugin/`, a whole-payload
logger that also snapshots, at each event, the session folder's `workflows/`, saved copies, run records,
run directories, journals and the step's tie), `scripts/`, `logs/<leg>.jsonl` and `-result.json`,
`snaps/` (folder copies at logged instants), `panes/`, `attempt1/` (two discarded attempts, kept). Flags as
round 7 (`scripts/session.sh`), with every `CLAUDE*` and `ANTHROPIC*` variable of the calling session unset.
Prompts carry probe text only (the resume prompts name scratch paths, which hold the home directory's name, as
the platform's own environment block does). Spend about $1.17 headless, plus three short interactive sessions.

## 1. Verdicts

| Result | Reported | Supported by the recorded evidence? | Check rerun |
|---|---|---|---|
| A / 36 marketplace prefix | yes | **Yes** (`mpfat.jsonl`: `agent_type` `p7:worker`). The plugin root was the marketplace's source folder, not the cache copy | not rerun |
| A / 43 Linux | not-run | **Yes**: recorded open, nothing claimed | not rerun |
| A / 46 `/clear` | yes | **Partly.** Survival, `SessionEnd(clear)`, the new id: yes. "The old folder holds no `workflows/`": false | **Confirms survival; records split across two folders** |
| A / 52 | yes | **Partly.** Outside write and second step: yes. Bare-name admission of Glob and Grep: not distinguished. Agent: a main-session call | not rerun |
| A / 54 overshoot | yes | **No.** The step made one call, not ten; it says nothing about a large step | **Measured: 1.04 times, and a third stop shape** |
| B / two runs | yes | **Yes** | **Confirms** (24 step events, one tie each) |
| B / SIGTERM shape | yes | **No.** The cited record is a later resume attempt's. SIGTERM leaves no record | **No record at any of six instants** |
| B / fresh-session resume | no | **Yes** (main transcript `tool_result`) | **Confirms**; no hook fires for it |
| B / resume via `--resume` | yes | **No, as stated.** The plugin was not loaded; the first resume served NA1 from cache | **A finished step returns from cache** |
| C / sandbox allowance | recorded | **No.** Each variant tried cannot lift the wall by construction; its own c1 ran unsandboxed | **Two allowances work** |
| D / S5P-N12 | partly | **Yes** (half 1; item 44 had shown it) | not rerun |
| D / D33-20 | yes | **Yes** (child's own marker 40 s after `SessionEnd`) | not rerun |
| D / P3OPS-18 | yes | **Yes**, more firmly than cited: a `hook_cancelled` record | not rerun |
| D / P3OPS-20, PR4C-15 | yes | **Partly.** The clear facts: yes. "Gate refuses out loud, confirmed" and "release confirmed correct": not shown | survival confirmed |
| D / P3COV-09 | partly | **Yes** for three of four | not rerun |
| D / PR4C-17, PR4-3 | yes | **Partly.** The leg asked the model for an inline script; that is item 49, not the bypass | **The bypass seen twice, unprompted** |
| D / PR6C-1 to 6 | recorded | **Yes**: nothing contradicts | extends 65 |

Checked 17, supported 9. Not supported: item 54's measurement, the SIGTERM record shape, the resume-through-
the-session account and leg C's conclusion. Partly: 46, 52, the clear half of P3OPS-20 and PR4C-15, and
PR4C-17 with PR4-3.

**Flags.** The headless sessions carry the canonical flags of `COMMANDS.md` (`scripts/run-leg.sh`), effort
`low`. Deviations the proposed texts do not state: the item-46 interactive session ran with the person's own
settings (pane captures: `auto mode on`, model Fable 5.2 xhigh, the person's status line), so in mode `auto`
and not under the isolation flags; `resume3` ran without `--plugin-dir`, so the plugin was not loaded and no
hook logged; the calling session's environment was not cleared.

## 2. Per result

**36.** `leg-A/mpfat.jsonl`: every one of its 53 step events carries `agent_type: p7:worker`; the session had no
`--plugin-dir`. Supported. Correction: the step's first `Read` was of
`~/.vsdd-probes/round-7.JcdxM2/mkt/p7/methods/probe.md`, so `${CLAUDE_PLUGIN_ROOT}` was the local
marketplace's source folder, not `~/.claude/plugins/cache/probe7mkt/p7/0.0.1`; "the installed copy's hooks"
are that folder's. Whether a remote marketplace's copy runs from the cache: not shown. The same session also shows a budget
stop with exit 0 and `subtype: success` (stderr `Budget limit reached ($0.06 of $0.06)`), which `RESULTS.md`
does not report (see 54).

**46 (prober).** `leg-A/clear5.jsonl`: `PreToolUse Bash` of NA2 at 23:05:08.822, `SessionEnd` `reason: clear`
at 23:05:09.748, `SessionStart` `source: clear` with a new id at 23:05:09.897, NA2's `PostToolUse` at
23:05:21.040 under the new id, NA3 under the new id. Supported. Not supported: "the old one holds no
`workflows/`". On disk, the old folder `94373148…` holds `workflows/scripts/na-wf_a569836d-5a7.js`, the run's
complete `journal.jsonl` and the transcripts of NA1 and of NA2 up to the clear; the new folder `3c4c912a…` holds
`workflows/wf_a569836d-5a7.json` (`completed`, its `scriptPath` naming the old folder's copy) and the
transcripts of NA2's rest and NA3. At NA2's first post-clear event the hook's tie lookup found no run
(`runs_with_own_transcript: []`). The session ran in mode `auto` with the person's settings; after the
completion notice its main model ran `git` commands on its own.

**52.** `leg-A/c52b-part*.jsonl`: `Write` of `outside/legA52.txt` with `PostToolUse` `type: create`; the second
step's `Read` returned `OUTSIDE-WRITE-R7`. Supported. The plugin-folder refusal is in the step transcript
(`a39ded44…`): `tool_result` `is_error: true`, "Claude requested permissions to edit … which is a sensitive
file.", `permissionDecision {decision: reject, source: config, reasonCode: safetyCheck}`. Supported. Not
shown: that the bare names admitted Glob and Grep. Both ran on paths inside the project, where read-only
tools need no approval in the default mode, and no control session ran without the names. The `Agent` call
was the main session's (`agent_type` absent on its `PreToolUse`); no step used `Agent`.

**54 (prober).** `item54/platform/fat-wf_9a8bb0e4-180.json`: the step has `toolCalls: 1`, `lastToolName:
Read` (the method file), 5074 tokens, killed 3.67 s after launch; `fat.jsonl` holds no step event at all.
"At its 10th of 26 calls" is wrong. At a 2-cent cap the main loop's own turns pass the cap, which round 5's
check had already measured (2.7 times). The leg tested a small cap, not a large step.

**54 (check).** `logs/big-cap015.jsonl`, cap $0.15, workflow `big` (one step, 30 separate `echo` calls):
the step made 11 calls, its 12th `PreToolUse` at 23:31:29.086 and then `SessionEnd`; standard error `Budget
limit reached ($0.16 of $0.15); stopping background agents.`; spend $0.1557, **1.04 times the cap**; the
record `killed`, the step `progress`, `toolCalls: 12`. The session result: **exit 0, `subtype: success`,
`is_error: false`, `terminal_reason: completed`**, with a `result` key, because the main loop had answered
before the stop. Item 54 says both shapes exit 1 with `error_max_budget_usd`; this is a third. The same run
uncapped (`big-cap1`) completed all 30 calls for $0.0927 total: cost varies with caching, so one sample.

**Leg B, two runs (prober).** `leg-B/conc-part*.jsonl`: run B launched 3.8 s after A; all 36 step events tie
to exactly one run, the right one; both completed. Supported. **Check:** `logs/conc.jsonl`, launches 2.6 s
apart, steps interleaved within 2 s of each other, all 24 step events tied to exactly one run (RA steps
to `wf_3f3afa24-8ba`, RB steps to `wf_f6e13e2b-13c`), both saved copies present from the first step event,
no `wf_*.json` during either run, each final record listing only its own three agents, each `script` equal
to its plugin file.

**Leg B, SIGTERM (prober).** `leg-B/platform/term-wf_9a977dad-76a.json` has `timestamp
2026-11-25T22:43:50.558Z` (the SIGTERM was 22:41:35.073), `durationMs: 27`, `error: agent type 'p7:worker'
not found`, and NA1 `cached: true`. It is the record of the first resume attempt inside `resume3`. The
prober's own `term-journal-at-kill.jsonl` (scratch `leg-B/platform/`, copied 2 s after the signal) ends at
`started NA2`, with no `failed` line, and the resumed session's first message from the platform reads "No
completion record was found for it in the previous session" (main transcript of `16940eb8`, line 50).
Not supported; PR7-1's premise is wrong.

**Leg B, SIGTERM (check).** `logs/term-driver.log`, `logs/term.jsonl`, `snaps/after-*`: SIGTERM at
23:25:25.999 with RA2's Bash in flight (`PreToolUse` 23:25:23.766); `SessionEnd` `reason: other` at
23:25:26.129; the process gone 0.6 s later; `workflows/` held only `scripts/` at +0.6, +2.2, +5.3, +11.4, +26.6
and +66.7 s; the journal ended `launched, started RA1, result RA1, started RA2`. The result JSON was written
(`success`, the main loop had answered); exit 143. **SIGTERM leaves no run record at all**, not a `failed` one.

**Leg B, resume (prober).** The fresh-session refusal is in the main transcript of `1814abf6` (line 32,
`tool_use_error`: "The journal for workflow run wf_9a977dad-76a is not on disk, and this session cannot fetch
a remote copy"). Supported. `resume3` (main transcript of `16940eb8`, lines 52 to 119): the typed
`/p7:resume` was not expanded (`Unknown skill: p7:resume`); the model then resumed with the unedited copy,
and the platform's notice reads "Resume: 1 of the journal's 1 saved result served from cache", NA2 failing on
the missing agent type; the model edited the copy (agent type to `general-purpose`) and resumed again: "Resume
matched nothing: 0 of the journal's 1 saved result served from cache". So "the typed command still expanded;
the resumed session restored the plugin state" is contradicted, and "nothing from the killed attempt was
reused" holds only after the edit. Supported: an edit re-keys the steps; the final record's `script` (954
bytes) equals the edited copy.

**Leg B, resume (check).** Fresh session `a77f93f3`: refused with the same text (transcript line 29); its
hook log holds no `Workflow` event, so a hook never sees a refused resume. Through `claude --resume
9999006e… -p "/k7:resume <run id> <saved copy>" --plugin-dir …` (`logs/resume-same.jsonl`): `SessionStart`
`source: resume`, same session id; `Workflow` `PreToolUse` keys `[resumeFromRunId, scriptPath]`, `PostToolUse`
adds `script` and carries the same `runId`; **RA1 returned from cache** (no hook event for it; record entry
`cached: true` with its first-launch agent id); RA2, in flight at the kill, ran again under a new agent id
(the journal holds a second `started` with the same key); RA3 fresh; every resumed step tied to the same run
directory; no record on disk at any step event; the final record `completed`, its `script` equal to the
plugin's `ra.js`, the saved copy unchanged.

**Leg C (prober).** `excludedCommands` takes `Bash(...)`-rule syntax, "a pattern with no wildcard is an exact
match" (settings reference), so `["git"]` and `["sh","bash"]` match no command run; most commands were also
compound (`; echo "EXIT=$?"`). `permissions.allow` does not shape the sandbox. Untried: a wildcard exclusion,
`sandbox.filesystem.allowWrite`, an `Edit(...)` allow rule, `sandbox.filesystem.disabled`. "The escape hatch
is refused headless" is contradicted by c1: its `dangerouslyDisableSandbox` retry, matching an allow rule,
ran and failed only on the branch the first attempt had left (`Exit code 255 … a branch named 'wx' already
exists`, transcript `55cff11b` line 43). Where no rule matched (c0, c2 to c4) it was refused.

**Leg C (check).** Each row a fresh scratch repository and session, sandbox on; `logs/legc-<v>.jsonl`
(a `PostToolUseFailure` hook was added from L1b on), `logs/legc.log` (git's state read after each session):

| Row | Settings JSON (`--settings`) | `git worktree add .wt/x -b wx` | commit in `.wt/x` |
|---|---|---|---|
| L0 | `{"sandbox":{"enabled":true}}` | 128, `could not create directory of '.git/worktrees/x': Operation not permitted` | no worktree to commit in |
| L1 | `+ "excludedCommands":["git *"]`, compound command | 128 | no worktree |
| L1b | `+ "excludedCommands":["git *"]`, plain command | **ok** | 128, `.git/worktrees/x/index.lock` refused |
| L7 | same as L1b, repo-local identity | **ok** | 128, `git -C .wt/x commit` not excluded |
| L2 | `+ "filesystem":{"allowWrite":["<repo>/.git/worktrees"]}` | 128 | no worktree |
| L4 | `+ "permissions":{"allow":["Edit(//<repo>/.git/worktrees/**)"]}` | 128 | no worktree |
| L3 | `{"sandbox":{"enabled":true,"filesystem":{"disabled":true}}}` | **ok** | **ok** `[wx f568413] wt` |
| L6pre | `{"sandbox":{"enabled":true}}`, `./wt.sh y` | 128 | — |
| L6 | `{"sandbox":{"enabled":true,"excludedCommands":["./wt.sh *"]}}`, `./wt.sh y` | **ok** | **ok** `[wy cd373f3] wt-y` |
| L5 | `+ "permissions":{"allow":["Bash(git worktree add *)","Bash(git -C .wt/x *)"]}`, model told to pass `dangerouslyDisableSandbox` | **ok** | **ok** `[wx fb18cbd] wt` |

`wt.sh` is `git worktree add ".wt/$1" -b "w$1" && git -C ".wt/$1" commit --allow-empty -m "wt-$1"`. The
showing command for L6 is `./wt.sh y`: exit 128 under L6pre, worktree and commit under L6. Every failed add
left its branch behind (item 41). No row tested a step's work under a units root outside the project.

**D33-20.** `leg-D/jobs.marker`: the hook ended 22:35:25, `SessionEnd` 22:35:29.366 (`job2.jsonl`), the child's
own line `job1-single-amp-done 2026-11-25T22:36:09Z`. Supported, one session, macOS, headless. That a plain
prompt fires no `UserPromptExpansion` rests on `logs/job.jsonl` (no such event for a plain prompt). Supported.

**P3OPS-18.** Main transcript of `901e4a62`, line 30: an attachment `hook_cancelled`, `hookName
PreToolUse:Bash`, `timedOut: true`, `timeoutMs: 2000`, `durationMs: 2508`; then the tool ran
(`PostToolUse Bash`, `TIMEOUTPROBE-R7`). Supported: the hook is cancelled at its deadline and the call goes on.
"The model saw no error" rests on the model's reply.

**P3COV-09.** `sk.jsonl`: the forked worker's first `Read` names the substituted plugin path; `SubagentStop`
carries `last_assistant_message: FORKED-SKILL-R7` (and `agent_transcript_path`, `background_tasks`,
`session_crons`); `sk-result.json` `num_turns: 0`, `result: FORKED-SKILL-R7`. Supported for a typed skill,
which is how `research` and `retro` run (`disable-model-invocation: true`, "Invoked by: person"). MCP tools
under explicit lists: not probed.

**PR4C-17, PR4-3.** `leg-D/improv` was told to "Call the Workflow tool exactly once, with an inline script you
write yourself": that shows item 49 (the tool takes a script), not that a session told to run a named workflow
improvises one. The check saw that unprompted, twice in four typed launches, both by Sonnet at low effort:
`attempt1/term.jsonl` (`/k7:one`, "Invoke the Workflow tool exactly once with `{"name": "k7:ra"}`") and
`attempt1/clear-try2/clear.jsonl` (the command adding "do not write or pass a script of your own"). Both
`PreToolUse` calls carried only `script`, an improvised text whose `meta.name` was `'k7:ra'`, so the launch's
`workflowName` equalled the requested name; only the text tells them apart.

## 3. The check's sessions

| Leg | Session | What | Cost |
|---|---|---|---|
| B, two runs | `4c5de653` | `/k7:conc` | $0.176 |
| B, SIGTERM | `9999006e` | `/k7:one`, SIGTERM during RA2 (`scripts/term-driver.sh`) | $0.054 |
| B, fresh resume | `a77f93f3` | `/k7:resume <run id> ./ra-copy.js` | $0.024 |
| B, same-session resume | `9999006e` | `claude --resume … -p "/k7:resume <run id> <saved copy>"`, plugin loaded | $0.140 |
| A, 46 | `7fdc6d27` → `f973249e` | interactive tmux, isolation flags, default mode, `/clear` during RA2 (`scripts/clear-driver.sh`) | interactive |
| A, 54 | `6f1ef891`, `c343a541` | `/k7:big` at cap $0.15 and $1 | $0.248 |
| C | L0 to L7, L1b, L6pre | one sandbox variant each (`scripts/legc.sh`; L1b, L5 to L7 and L6pre by the same `session.sh`) | $0.46 |
| discarded | `77b4f7a6`; tmux tries 1 and 2 | `77b4f7a6` and try 2 improvised an inline script; try 1 answered the trust dialog No | $0.064 |

**Item 46 (check).** `logs/clear.jsonl`: the typed command launched `wf_33dfa1ca-894` by name; RA2's `PreToolUse
Bash` 23:33:00.784; `/clear` sent 23:33:02.859; `SessionEnd` `reason: clear` (old id `7fdc6d27`) 23:33:02.964;
`SessionStart` `source: clear` (new id `f973249e`) 23:33:03.040; RA2's `PostToolUse` 23:33:12.871 under the new
id, **tied to no run** at that instant (`tied_runs: []`, new folder has no `workflows/`); RA2's
`StructuredOutput` and all of RA3 tied to `wf_33dfa1ca-894` under the new folder; the new folder never held a
saved copy. At the end (`snaps/clear/`): old folder — saved copy, the complete journal (each `result` line
stamped with the session it finished in: RA1 `7fdc6d27`, RA2 and RA3 `f973249e`), RA1's and RA2's first
transcript; new folder — the record (`completed`, three agents `done`, `scriptPath` in the old folder, `script`
equal to `ra.js`) and the transcripts of RA2's rest and RA3. The completion notice was shown after the clear.

## 4. What the proposed texts should say

- **67.** As proposed, adding: the session's plugin root was the local marketplace's source folder, not the
  cache copy. Not shown: a remote marketplace, a plugin run from the cache. Seen once, not rerun.
- **68, the `/clear` half.** Proven (prober in mode `auto`; check in `default` under the isolation flags).
  Replace "the run's records end up under the new session id's folder" with: the record is written in the new
  folder and names the saved copy in the old one; the journal and the saved copy stay in the old folder; the
  in-flight step's transcript is split; the first post-clear event of the in-flight step ties to no run; later
  steps tie in the new folder, which never holds a saved copy.
- **68, the SIGTERM half.** Replace with: SIGTERM with a step in flight fires `SessionEnd` `reason: other` at
  once and leaves **no run record**; the journal ends at the in-flight step's `started`; a result JSON is
  written if the main loop had answered; the next session's notice says no completion record was found.
- **69.** Replace with: a resume is refused from a fresh session (no hook event); after `claude --resume` of
  the launching session, with the plugin loaded, finished steps return from the cache (no hook event; record
  entry `cached: true`, old agent id), the in-flight step reruns under a new agent id, and the record's
  `script` is the plugin's file. An edit of the saved copy re-keys every step from the first edited call, and
  the record's `script` then holds the edited text (prober's `resume3`, where the edit was forced by the
  missing plugin).
- **70, first half.** Keep: a step's `Write` outside the project and a second step reading it; a step's
  `Write` into the plugin folder refused (`safetyCheck`). Drop "Glob, Grep and Agent admitted under a bare
  name": not distinguished, and the `Agent` call was the main session's.
- **70, second half (overshoot).** Replace with the check's measurement: a step of small calls was stopped at
  the call in flight, 1.04 times a 15-cent cap; with a cap below the main loop's own spend the overshoot is
  the main loop's (2.5 to 2.7 times at 2 cents). And item 54 gains a third shape: a stop that lands after the
  main loop's answer exits 0 with `subtype: success` and a `result` key, the record `killed`.
- **71.** As proposed, citing the `hook_cancelled` transcript record.
- **72.** Replace with section 2's leg-C table: `filesystem.allowWrite` and `Edit(...)` rules do not lift the
  wall; `filesystem.disabled` lifts it with all filesystem isolation; an exclusion lifts it for the command it
  matches as a whole (`./wt.sh *` for `./wt.sh y`); `git *` matches a plain `git worktree add` but not `git -C
  <dir> commit` or a compound command; `dangerouslyDisableSandbox` runs when an explicit allow rule matches.

## 5. The findings of leg D

| Finding | What the round settles | Outcome to record |
|---|---|---|
| S5P-N12 | Half 1: a step's Glob finds and reads `.factory/specs/contract.md` (item 44, again here). Half 2, a browser screenshot into `demo/`: not run | half 1 fixed by evidence; half 2 left-for-builder, E2 |
| D33-20 | A `UserPromptExpansion` hook's `( … ) &` child outlived the session by 40 s (macOS, headless, once); the event fires for a typed command only | the probe part of B8 done; left-for-builder, M3 and H7, which build the job start |
| P3OPS-18 | A hook past its timeout is cancelled at the deadline (`hook_cancelled`, `timedOut`) and the tool call runs: it fails open | left-for-builder: the resolution's watchdog is now needed (B8, then B2) |
| P3OPS-20, clear half | A workflow survives `/clear`; `SessionEnd` fires with `reason: clear`; the survivor runs under a new session id, its records split between the two folders | left-for-builder, B8 with S2b and H9: the finding's own resolution was "if it survives, keep the lock on reason clear"; PR7-3's "release confirmed correct" is a design choice the probe does not make |
| PR4C-15 | The interactive probe it asked for has run, twice, with the same shape | the probe done; the release choice goes with P3OPS-20 |
| P3COV-09 | `${CLAUDE_PLUGIN_ROOT}` is substituted in agent bodies; `SubagentStop` carries `last_assistant_message`; a typed `context: fork` skill returns its reply as the result. MCP tools under explicit lists: not probed | three parts fixed by evidence; the MCP part left-for-builder, K3b |
| PR4C-17 | The bypass recurs on 2.1.332 unprompted (the check, two of four typed launches), the improvised text naming itself after the requested workflow | stays left-for-builder, E2 and B8: the driver check is unbuilt |
| PR4-3 | Same evidence; `workflowName` is no evidence of the named run; the record's `script` field is | stays left-for-builder, E2 |
| PR6C-1 to 6 | Nothing contradicts them; item 65 gains the SIGTERM case (no stopped record) and the edited-copy resume | stay fixed |

`extra-probes-7.json` needs correcting before triage: PR7-1's SIGTERM shape is wrong (no record, not
`failed`); PR7-2's "no killed-attempt result is reused" holds only after an edit; PR7-3 states a design
choice as confirmed and "refuses out loud" as shown; PR7-4's "no allowance" is wrong (L6, L3, L5). PR7-5
stands.

## 6. For the session that launches wave 1

1. **To `spec-fix-open.js`:** the corrected texts of section 4 for 67, 68 (both halves), 69, 70 (both
   halves), 71 and 72, citing this file; and a correction of item 54 of `topics/platform-proven-3.md` and of
   `platform.md`'s headless line "A budget stop has no `result` key": the third shape (exit 0, `success`,
   `result` present, record `killed`) means a driver reads the run record and standard error on every run,
   not only on `error_max_budget_usd`.
2. **Design consequences to carry with them,** not settled here: after a `/clear` a surviving run's later step
   payloads carry the new session id, whose folder has no saved copy and, at first, no run directory, and
   whose launch record holds no entry. O-VERDICT ([[table:script-origin-checks]]) reads exactly those, so
   those steps fail its check, closed; the run lock keyed by session meets the same id. P4, B8, S2b and H9
   decide whether that is the intended answer.
3. **The ledger:** the outcomes of section 5. Correct PR7-1 to PR7-4 first.
4. **The sandbox allowance is not ready for the units root.** Shown, sandbox on: an exclusion that matches
   the whole command, `{"sandbox":{"enabled":true,"excludedCommands":["./wt.sh *"]}}`, lets that helper add
   a worktree and commit in it (L6 against L6pre); `{"sandbox":{"enabled":true,"filesystem":{"disabled":true}}}`
   lets everything through and drops filesystem isolation. Not shown: `unit.sh`'s own invocation matched by
   a pattern, and an agent building and testing under a units root outside the project with the sandbox on
   (`filesystem.allowWrite` for that root is untested; for `.git/worktrees` it did nothing). Until a probe
   shows both, the widening runs with the Bash sandbox off, as ORCHESTRATION.md section 2 already allows.
5. **Open for round 8:** item 43 on Linux; item 36 from a remote marketplace (plugin root in the cache);
   item 52's bare-name admission with a control (Glob and Grep outside the project, `Agent` from a step);
   item 54 with more samples; why `git *` does not match `git -C <dir> commit`; the units-root flow under
   the sandbox; S5P-N12's browser half; P3COV-09's MCP half and the concurrency cap.
6. **Cleanup outside the repository,** for the person to decide: the prober left an empty
   `~/.claude/plugins/cache/probe7mkt/` and a copy of the person's `~/.claude.json` under
   `~/.vsdd-probes/round-7.JcdxM2/cfg/`; both rounds left trust entries for scratch folders. The pane captures
   in `leg-A/panes/` show the person's status line (spend, model); trim them before a commit if that matters.
