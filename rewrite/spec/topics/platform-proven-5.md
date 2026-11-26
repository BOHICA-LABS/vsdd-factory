---
kind: topic
id: platform-proven-5
sources: [BLUEPRINT.md#10]
---

# Round-7 platform probes (items 67 to 72)

Continuation of [[topic:platform-proven-4]] (items 56 to 66). Round 7 ran on 2026-11-25; an independent
check the same day read every log and reran the two-runs, kill and resume leg whole and the `/clear`,
budget and sandbox legs. Item 67 extends item 36 of [[topic:platform-proven-2]], item 68 its item 46
and item 72 its item 41; item 70 extends items 52 and 54 of [[topic:platform-proven-3]]; items 68 and
69 extend item 65 of platform-proven-4. For every item, unless it says otherwise:

- **Version.** Claude Code 2.1.332, git 2.50.1, macOS (Darwin 25.5.0, arm64). Not probed: Linux.
- **Mode and flags.** Headless `claude -p`, permission mode `default`, a scratch project. A throwaway
  plugin (the prober's `p7`, the check's `k7`) loaded with `--plugin-dir`, each session started by a
  typed plugin command, with `--allowedTools "Workflow Agent Bash Read Write Edit Glob Grep"`,
  `--settings '{"sandbox":{"enabled":false}}'`, `--setting-sources project,local`,
  `--strict-mcp-config`, `--model sonnet --effort low`, `--max-budget-usd 1`, `--output-format json`,
  stdin `/dev/null`, `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`. The check's sessions ran with every
  `CLAUDE*` and `ANTHROPIC*` variable of the calling session unset; the prober's did not.
- **Evidence.** `rewrite/spike/probes-round-7/`: a folder per leg, `plugin-files/`, `step-transcripts/`,
  `COMMANDS.md`, the prober's `RESULTS.md`, and the check's `CHECK.md`, which holds wherever they
  differ. The check's own sessions (its section 3) are logged outside the repository; it quotes the
  lines that decide.
- **States.** *Proven*: seen by the prober and supported by the check. *Seen*: observed in the check's
  sessions only, or in the prober's log as the check read it. What the check did not support is not
  recorded here.

## Item 67 — a step of a plugin installed from a local marketplace carries the plugin's name

Proven, one session, not rerun. Evidence: `leg-A/mpfat-part*.jsonl`, `item36-marketplace/platform/`;
`COMMANDS.md` (the install); `CHECK.md`, section 2 (36).

- **Install.** A local folder added with `claude plugin marketplace add`; then `claude plugin install
  p7@probe7mkt --scope project`, which wrote `enabledPlugins` into the project's
  `.claude/settings.json`. The session ran with no `--plugin-dir`.
- **Seen.** Each of the 53 step events carries `agent_type` exactly `p7:worker`, the string a
  `--plugin-dir` copy gives (item 36). The plugin's command, workflow and hooks ran, and the run's
  saved script copy equals the file the marketplace served.
- **The plugin root was the marketplace's source folder.** The step's first `Read` was of
  `<marketplace folder>/p7/methods/probe.md`: `${CLAUDE_PLUGIN_ROOT}` named the local marketplace's
  source folder, not the copy under `~/.claude/plugins/cache/probe7mkt/p7/0.0.1`, and the hooks that
  ran were that folder's.
- **Not shown.** A remote marketplace; a plugin run from the cache copy; a plugin whose name differs
  from its folder's.

## Item 68 — a running workflow survives `/clear`; a SIGTERM leaves no run record

**`/clear`.** Proven, two interactive sessions under tmux, `/clear` typed while a step's Bash call was
in flight: the prober's in mode `auto` with the person's own settings, not under the isolation flags;
the check's in mode `default` under the flags above. Evidence: `leg-A/clear5-part*.jsonl`; `CHECK.md`,
sections 2 (46) and 3.

- `SessionEnd` fires with `reason: clear` for the running session and, within 0.15 s, `SessionStart`
  with `source: clear` and a new session id, in the same process.
- The workflow goes on. The in-flight step's later events and the remaining steps carry the new
  session id; the run ended `completed` with all three agents `done`, and its completion notice was
  shown after the clear.
- **The run's records are split between the two session folders.** The old folder keeps the saved
  copy, the whole `journal.jsonl` (each `result` line stamped with the session its step finished in)
  and the transcripts up to the clear. The new folder gets the rest of the in-flight step's
  transcript, the later steps' transcripts and, at the run's end, the run record, whose `scriptPath`
  names the saved copy in the old folder. The new folder never holds a saved copy.
- **The tie of item 56.** The in-flight step's first event after the clear ties to no run: the new
  folder has no run directory yet. That step's later events and the later steps tie to the run in the
  new folder.
- Not shown: a `/clear` between two steps; a second `/clear` in one run.

**SIGTERM.** Seen: the check, one headless session, the signal sent 2.2 s into a step's Bash call;
the prober's copy of its journal, taken 2 s after its own signal, agrees. Evidence: `CHECK.md`,
section 2 (leg B, SIGTERM).

- `SessionEnd` fires with `reason: other` 0.13 s after the signal; the process is gone within 0.6 s,
  exit code 143.
- **No run record is written.** At six instants from 0.6 to 67 s after the signal the session's
  `workflows/` held only `scripts/`. The journal ends at the in-flight step's `started` line, with no
  `failed` line.
- A session result JSON is written when the main loop had already answered (`subtype: success`, in
  both sessions). Round 4's sample wrote none (item 46).
- After `claude --resume` of the prober's killed session the platform's first message says: "No
  completion record was found for it in the previous session".
- Not shown: `SIGKILL`; a signal to an interactive session; a signal between two steps.

## Item 69 — a resume needs the launching session; finished steps come from the cache; an edit re-keys

Each leg resumed a run that a SIGTERM had cut off (item 68), by a `Workflow` call with
`resumeFromRunId` (item 65). Evidence: `leg-B/platform/`, `step-transcripts/resume3-*`; `CHECK.md`,
section 2 (leg B, resume).

- **Refused from a fresh session.** Proven, one session each of the prober and the check: the call
  returns the tool error "The journal for workflow run <run id> is not on disk, and this session cannot
  fetch a remote copy". The check's hook log holds no `Workflow` event for it: a hook never sees a
  refused resume.
- **Accepted after `claude --resume <session id>` with the plugin loaded.** Seen: the check, one
  session, `-p` with the typed resume command and `--plugin-dir`. `SessionStart` has `source: resume`
  and the launching session's id. The call's `PreToolUse` keys are `resumeFromRunId` and `scriptPath`;
  its `PostToolUse` adds `script` and carries the first launch's `runId`.
  - The finished step returned from the cache: no hook event fires for it, and its entry in the final
    record has `cached: true` and its first-launch agent id.
  - The step in flight at the kill ran again under a new agent id (the journal holds a second
    `started` line with the same key); the third ran fresh. Each tied to the same run directory.
  - No record was on disk at any step event, where a run stopped with `TaskStop` leaves one (item 65).
    The final record reads `completed`, its `script` equal to the plugin's file, the saved copy unchanged.
- **`claude --resume` does not bring a `--plugin-dir` plugin back.** Seen in the prober's log as the
  check read it (one session, resumed with no `--plugin-dir`). The typed command was not expanded
  (`Unknown skill: p7:resume`). The model's own resume call with the unedited copy served the finished
  step from the cache ("Resume: 1 of the journal's 1 saved result served from cache") and failed at
  the next step with `agent type 'p7:worker' not found`, leaving a `failed` record.
- **An edit of the saved copy re-keys every step from the first edited call.** Same session: the model
  then changed the `agentType` of all three calls in the saved copy and resumed again. The platform
  said "Resume matched nothing: 0 of the journal's 1 saved result served from cache", all three steps
  ran fresh, and the final record's `script` holds the edited text (954 bytes, equal to the edited
  copy; the plugin's file has 936). The journal's keys are `v2:<hash>` strings.
- Not shown: an edit that leaves the first calls as they were; a resume after a budget stop; a resume
  in an interactive session.

## Item 70 — a step's write outside the project and into the plugin folder; how far a cap is overshot

**Writes.** Proven, two sessions, not rerun: a workflow of two typed steps, bare names only in
`--allowedTools`. Evidence: `leg-A/c52-part*.jsonl`, `leg-A/c52b-part*.jsonl`,
`step-transcripts/c52-*`; `CHECK.md`, section 2 (52).

- A step's `Write` created a file outside the project, in another folder under the home directory
  (`PostToolUse`, `type: create`), and the second step's `Read` returned its content.
- A step's `Write` into the plugin folder was refused, in both steps of the first session: a
  `PreToolUse` with no `PostToolUse`, and in the step transcript a `tool_result` with `is_error: true`
  and the text "Claude requested permissions to edit <path> which is a sensitive file.", its record
  carrying `permissionDecision {decision: reject, source: config, reasonCode: safetyCheck}` and
  `toolDenialKind: user-rejected`. By the reading of item 52 that is a refusal.
- Not shown: that a bare name admitted `Glob` or `Grep`. Both ran on paths inside the project, where
  a read-only tool needs no approval in the default mode, and no control session ran without the
  names. No step called `Agent`.

**The cap.** Seen: the check, one session at each cap, so one sample each; cost varies with caching.
Workflow `big`, one step told to make 30 separate `echo` calls. Evidence: `CHECK.md`, section 2 (54).

- At `--max-budget-usd 0.15` the step was stopped with its 12th call in flight: standard error
  `Budget limit reached ($0.16 of $0.15); stopping background agents.`, spend $0.1557, 1.04 times the
  cap. The record reads `killed`, the step `progress`. The session result is the third shape of item
  54: the main loop had answered before the stop.
- At a cap of $1 the same workflow made all 30 calls for $0.0927 in all.
- With a cap below the main loop's own spend the overshoot is the main loop's: $0.0503 on a 2-cent
  cap, 2.5 times (the prober's session, whose step had made one call), and $0.0544, 2.7 times (round
  5, item 54).
- The prober's marketplace session (item 67, cap $0.06) ended in the third shape too, unreported in
  `RESULTS.md`: exit 0, `subtype: success`, standard error `Budget limit reached ($0.06 of $0.06)`,
  the record `killed` (`leg-A/mpfat-result.json`, `item36-marketplace/platform/`).
- Not shown: a step of large calls; a second sample at any cap.

## Item 71 — a hook past its timeout is cancelled, and the tool call runs

Proven, one session, not rerun: a plain prompt asking for one `echo`, with a `PreToolUse` hook on Bash
declared through `--settings` with a timeout of 2 s, its command sleeping 60 s. Evidence:
`leg-D/hooktimeout.jsonl`, `leg-D/slowhook.log`; `CHECK.md`, section 2 (P3OPS-18).

- The main transcript holds an attachment `hook_cancelled` with `hookName: PreToolUse:Bash`,
  `timedOut: true`, `timeoutMs: 2000` and `durationMs: 2508`. The hook's own log has its `begin` line
  and no `end`.
- The Bash call then ran: its `PostToolUse` carries the command's output. Past its timeout the hook
  failed open.
- That the model saw no error rests on the model's reply alone.
- With `onFailure: "block"`: item 74 of [[topic:platform-proven-6]]. On `UserPromptExpansion`: item 91
  of [[topic:platform-proven-7]]. Not shown: a step's call; any other event.

## Item 72 — what lifts the sandbox's wall around `.git/worktrees/`, and what does not

Seen: the check, ten sessions, each in a fresh scratch repository with the sandbox on through
`--settings`. The Bash calls were the main session's, asked for by a plain prompt that said not to set
`dangerouslyDisableSandbox` (row L5 said to set it). Evidence: `CHECK.md`, section 2 (leg C). The table
gives each row's settings, then what `git worktree add .wt/x -b wx` and a commit in `.wt/x` did:

| Row | Settings, and the command where it differs | `worktree add` | Commit in the worktree |
|---|---|---|---|
| L0 | `{"sandbox":{"enabled":true}}` | 128, `could not create directory of '.git/worktrees/x': Operation not permitted` | no worktree |
| L1 | L0 and `"excludedCommands":["git *"]`; each command followed by `; echo "EXIT=$?"` | 128 | no worktree |
| L1b | the settings of L1; plain commands | ok | 128, `.git/worktrees/x/index.lock` refused |
| L7 | as L1b, the identity in the repository's own config | ok | 128, `git -C .wt/x commit` not excluded |
| L2 | L0 and `"filesystem":{"allowWrite":["<repo>/.git/worktrees"]}` | 128 | no worktree |
| L4 | L0 and `"permissions":{"allow":["Edit(//<repo>/.git/worktrees/**)"]}` | 128 | no worktree |
| L3 | `{"sandbox":{"enabled":true,"filesystem":{"disabled":true}}}` | ok | ok |
| L6pre | L0; the command `./wt.sh y` | 128 | no worktree |
| L6 | `{"sandbox":{"enabled":true,"excludedCommands":["./wt.sh *"]}}`; `./wt.sh y` | ok | ok |
| L5 | L0 and `"permissions":{"allow":["Bash(git worktree add *)","Bash(git -C .wt/x *)"]}` | ok | ok |

`wt.sh` is `git worktree add ".wt/$1" -b "w$1" && git -C ".wt/$1" commit --allow-empty -m "wt-$1"`.

- `filesystem.allowWrite` and an `Edit(...)` allow rule do not lift the wall (L2, L4).
- `filesystem.disabled` lifts it, and with it all of the sandbox's filesystem isolation (L3).
- An exclusion lifts it for the command it matches as a whole: `./wt.sh *` for `./wt.sh y` (L6 against
  L6pre). `git *` matched a plain `git worktree add`, and neither a compound command nor `git -C <dir>
  ... commit` (L1, L1b, L7); why is open.
- `dangerouslyDisableSandbox` runs a command that an explicit `Bash(...)` allow rule matches (L5; the
  prober's c1). With the bare name `Bash` in `--allowedTools` and no such rule the unsandboxed retry
  was refused (the prober's c0 and c2 to c4).
- Every failed `worktree add` left its branch behind (item 41).
- The prober's five sessions (`leg-C/`) met the wall under settings that could not lift it:
  `permissions.allow` alone, and `excludedCommands` of `["git"]` and of `["sh","bash"]`, exact-match
  patterns that matched no command run; once (c4) with the sandbox set in the project's settings
  file and no `--settings`.
- Not shown: a pattern that matches the factory's own git calls; a step's Bash call under any row; an
  agent building and testing in a worktree with the sandbox on; a hook or a detached worker.

## Also settled in round 7

- **Two runs at once (item 56).** Proven: two workflows launched in one session 3.8 s apart (the
  prober) and 2.6 s apart (the check) ran interleaved and completed. All 36 and all 24 step events
  tied to exactly one run, the right one; each saved copy was present from its run's first step
  event; no record appeared during either run; each final record lists its own agents only. Not
  shown: two launches at the same instant.
- **The inline script, unprompted (items 49 and 50).** Seen: the check, two of four typed launches,
  one headless and one interactive under tmux, Sonnet at effort `low`. The main session passed an
  improvised `script` in place of the `name` its command gave, once after the command added "do not
  write or pass a script of your own". Both texts set `meta.name` to the requested workflow's name,
  so the launch's `workflowName` equalled it: only the text (item 62) tells such a run from the named
  one.
- **A hook's detached child outlives the session.** Proven, one session: a `UserPromptExpansion` hook
  started `( ... ) &` with its stdio at `/dev/null` and returned; the child wrote its marker 40 s after
  `SessionEnd`. The event fires for a typed command and not for a plain prompt.
- **Agent bodies and a forked skill.** Proven, one session each: `${CLAUDE_PLUGIN_ROOT}` is
  substituted in an agent file's body (a worker's first `Read` names the substituted path);
  `SubagentStop` carries `last_assistant_message` (not always: item 76); a typed `context: fork` skill returned its reply as
  the session's `result` with `num_turns: 0`. MCP tools under explicit tool lists: items 87 and 88 of
  [[topic:platform-proven-7]].

Evidence: `leg-B/conc-part*.jsonl`, `leg-D/`; `CHECK.md`, sections 2 and 5.
