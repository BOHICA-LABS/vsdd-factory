# Check of the round-10 probe results

2026-11-27, Claude Code 2.1.332 (`claude --version`), macOS 26.5.2 (Darwin 25.5.0, arm64), 16 CPUs, load 392 to 498.
Checked: the three groups' folders, the two `extra-probes-10-*.json`, the plans the rows name, the groups' scratch
directories and raw logs, the platform's session folders of the scratch projects (run records, journals, meta files;
of transcripts only the records carrying the probes' arguments), and the 2.1.332 binary's text. The session group wrote
no `COMMANDS.md`, `RESULTS.md` or findings file and copied only P10-9; P10-7 and P10-8 were judged from its scratch logs.

Reruns in `~/.vsdd-probes/round-10-check.vljTmo/` (`$K`): P10-13, P10-1, P10-4 (chosen: the prober tested a source
the platform does not document), and short legs for P10-10 and P10-8. Plugin `p10k` (`$K/plugin`): a logger of every
event's payload with the hook process's variable NAMES and, on step events, what the whole session folder holds at
that instant (run records, `subagents/workflows/<run>/` files, every file holding a probe label); `allow.py`; skills
`msk`, `mvsk`, `frk` (`context: fork`, `agent: p10k:researcher`); workflows `adm`, `bud`, `wfargs`. Launcher
`$K/scripts/run.sh`: round 9's flags (`--permission-mode default`, sandbox off by `--settings`, `--setting-sources
project,local --strict-mcp-config`, sonnet, effort low, `--output-format json`, stdin `/dev/null`), every
`CLAUDECODE`/`CLAUDE_*` name of the shell removed with `env -u` (15 names, in `$K/logs/<leg>-removed-names.txt`).
12 sessions, $0.55 (five more stopped before starting: a relative prompt path). `k8` is void (pattern `R10K- `).

## 1. Verdicts

| Leg | Reported | Supported by the recorded evidence? | Check |
|---|---|---|---|
| P10-13 | no | **Yes on the three questions. The consequence is wrong**: the label is on disk mid-run elsewhere | **Rerun: no, no, no**; journal and meta found |
| P10-1 | yes | **Yes** (delivery records read in the transcripts) | **Rerun: yes**, three cases |
| P10-4 | partly | **Partly**: only session USD caps were varied; the documented source was not tried | **Rerun: no**; binary: `total: null` |
| P10-5 | yes | **Yes**, but both completed runs ran a copy the session's model had edited (unreported) | not rerun |
| P10-6 | yes | **Yes** (one valid run) | not rerun |
| P10-7 | no | **Yes for hooks.** The Bash child's value came through the snapshot fallback; the parenthetical is wrong | not rerun |
| P10-8 | recorded | **No verdict given**; its own log shows yes | **Rerun: yes** |
| P10-9 | yes | **Yes as observed** (3 cases); "always" is not shown | not rerun |
| P10-10 | yes | **Yes**; the script's own view of `args` was not read | **Rerun (inline route): yes** |

Checked 9; supported 7; partly P10-4; no verdict P10-8. Not run, rightly: P10-2, P10-3, P10-11, P10-12.

## 2. Per result

**P10-13.** `k13a` (`9812c0d6`), `k13b` (`911049e3`), two sequential steps each, labels `spike 7: probeKey` and
`controlLabel two`, step 1 with two Bash calls. At all 22 step events `workflows/` held `scripts/` only; the record
appeared after the run (mtime 65 and 112 ms after the last `SubagentStop` began; the steps group's 22 and 26 ms, checked
against their files). `SubagentStart` keys: `agent_id, agent_type, cwd, hook_event_name, prompt_id, session_id,
transcript_path`; no payload holds a label. Item 57 already showed the record's absence; the new facts are these:
- `subagents/workflows/<run id>/journal.jsonl` gains `{"type":"started","key":…,"agentId":"<agent id>","label":"spike
  7: probeKey","phase":"P"}`, and `agent-<agent id>.meta.json` holds `"description":"spike 7: probeKey"`. Both were there
  at the first `PreToolUse` of all four steps. At `SubagentStart` the first step saw only `{"type":"launched"}` and no
  meta file (2 of 2); the second step's `started` line was already written (2 of 2), its meta file not.
- The steps group's own session folders hold the same `started` lines (`wf_7c9cdf95-5fe`, `wf_192a3361-249`). Their
  watcher read `workflows/` only, so "the only label-bearing file is the saved script" and "the label is unreadable by
  any hook while the step runs" (PR10-steps-1) are contradicted.

**P10-1.** `k1m1`: the `isMeta` user record (index 4) and its `api-request-blob` copy read `Arguments: open x -- a
"b"`; the Bash call carried it. `k1m2`: the Skill `tool_use` `{"skill":"p10k:mvsk","args":"open x -- a \"b\""}` (index
28), the body in the `isMeta` record after it (30), the echo printed it. `k1m3`: `SubagentStart` `p10k:researcher` 0.5 s
after the expansion, no `Agent` call in the main transcript, `num_turns 0`; the fork's first record reads `Topic: open x
-- a "b"`. The skills group's indices (29, 31, 33, 46 of `07f42941`) and m3's first record were read too: exact. Its
"aborted-none 07f42941" is m2's transcript.

**P10-4.** The Workflow tool's own description says `budget.total` is "the turn's token target from the user's
"+500k"-style directive". `k4cmd` (`/p10k:bud +500k`), `k4plain` (`+500k` as the prompt's first line), `k4ctl`: each run
record's result has `total "null"`, `remaining "Infinity"` before and after its step; `spent()` counts (65 to 130, 29 to
82, 30 to 66). The binary's runner launches every run with `tokenBudget: {total: null, getTurnSpent: …}`: on 2.1.332
no input gives a finite total. The answer is no.

**P10-5.** Recomputed from the run records: 14 at once from t=0, the rest started as slots freed, all 20 `done`, twice.
The Workflow description gives the cap: `min(16, available CPUs - 2)` per workflow, 14 on this machine. Not reported:
the plugin's `wid.js` passed promises to `parallel()`; wid2's named run `wf_6b462e11-cad` failed with "parallel()
expects an array of functions, not promises"; in both sessions the main model edited the saved copy under the session
folder (`jobs.push(() => agent(…))`) and ran it, by `resumeFromRunId` (wid) and by `scriptPath` (wid2). The result
holds for that corrected script, which the run records' `script` fields hold.

**P10-6.** `StructuredOutput` input and the run record's result carry both keys. One valid run; the keys came from
the prompt, not a method file.

**P10-7.** `p107a`: the Bash child printed `R10-ZLOGIN`; R10P7 empty at all four hook events; `p107b` unset in both.
The start-up trace shows login shells 15397 (19:34:26.750) and 19453 (36.737), 10.0 s apart, and the `PostToolUse` at
36.917. That timing matches the snapshot timing out and the platform falling back to a login shell (round 9). In the
binary the snapshot runs `source "<home directory>/.zshrc"`, whatever `ZDOTDIR` says. For entrypoints other than
`claude-desktop`/`claude-desktop-3p` it carries PATH, functions, aliases and options, and no other variable. So the
Bash child's value came from the fallback, and which start-up files reach a Bash command when the snapshot works was
not shown. "vsdd status reading the hook process environment cannot see it either" is wrong: `vsdd status` through the
Bash tool reads the Bash child's environment, which saw the variable here.

**P10-8.** `p108`: the root search's `tool_response` lists `.claude/worktrees/keeper/keeper-notes.md:1:R10-KEEPER…`,
`.git/info/exclude` default, `git status` `?? .claude/worktrees/`. `k8b` (fresh project, linked worktree under
`.claude/worktrees/keeper`, no exclude or ignore line): the root Grep printed `…/keeper/keeper-notes.md:1:R10K-KEEPER…`.

**P10-9.** Read from the four logs: `SessionStart(clear)` 77 to 451 ms after `SessionEnd(clear)`. The in-flight step's
next hook calls carry the new id, 4.86 s (A1), 4.16 s (A2) and 44.5 s (B2, between steps) after the `SessionStart`
began; B1's clear came after the run. In A1 the step's `sleep 45` was backgrounded by the platform and the call in flight
was the model's own poll. "The clear fired 50 ms before the sleep ended" is not in the log. No case put a step call
inside the `SessionStart` hook's own run, so "always" rests on margins of seconds.

**P10-10.** Run records of `t1`, `t1b` hold `args` whole; `wfargs.js` never read `args`, so `typeof args === "string"`
was inferred. `k10`, `k10b`: the model again passed its own script, `return { args }`; both run records' results are
`{"args":"open x -- a \"b\""}`: the script's own `args`, one string. The model passed its own script in 3 of the 4
sessions given this command text (`t1`, `k10`, `k10b`).

## 3. Platform-record texts the evidence bears

- **P10-13 (beyond items 56, 57):** the steps group's text, with "22 to 112 ms after the last `SubagentStop`", adding:
  during the run the step journal's `started` line (`agentId`, `label`) and `agent-<agent id>.meta.json`
  (`description` = the label) are on disk by each step's first `PreToolUse` (4 of 4); at `SubagentStart` the first
  step's line was not yet written (2 of 2). Undocumented files.
- **P10-1, P10-6:** as proposed (P10-6: one run; keys named in the prompt).
- **P10-4:** replace: a script's `budget` has `total`, `spent()`, `remaining()`; on 2.1.332 `total` is null and
  `remaining()` Infinity whatever `--max-budget-usd` (1, 0.05) or a `+500k` directive in a headless prompt; the runner
  launches every run with `total: null` (binary). `spent()` counts output tokens.
- **P10-5:** replace the last sentence: the per-workflow cap is `min(16, CPUs - 2)` (tool description; 14 seen on 16
  CPUs); excess calls queue. A `parallel()` given promises throws.
- **P10-7:** a variable set only by the Bash tool's shell start-up files does not reach a hook process (4 of 4 events).
  The snapshot sources `~/.zshrc` of the home directory whatever `ZDOTDIR`, and in the CLI carries no variable but PATH.
  Here the Bash child got the variable from the login shell used when the snapshot timed out. Not shown: a working
  snapshot.
- **P10-8 (beyond item 14):** Grep from the project root prints lines of files in a kept linked worktree under
  `.claude/worktrees/` while no exclude or ignore line names it (`p108`, `k8b`).
- **P10-9 (beyond item 68):** the facts of section 2, "always" not claimed.
- **P10-10 (beyond item 31):** as proposed, the script's view from `k10`/`k10b`; the inline-script substitution noted.

## 4. The findings files

PR10-steps-1: rewrite. The run record and the payload fail as 9.3 has them, but the label is hook-readable from the
first `PreToolUse` through the journal; the choice goes to the user. PR10-steps-2: replace "a session-level cap does
not populate them" with section 3's P10-4 text. PR10-session-1 (P10-7) is not filed; file it with section 3's text.
`extra-probes-10-skills.json` is rightly empty.

## 5. Conduct

- **Not changed, nothing installed:** `settings.json` and `installed_plugins.json` (2026-11-25), no probe name in
  them; `known_marketplaces.json` was rewritten at 13:31 local with no probe name (during the session group's panes);
  no registration; `~/.claude/plans/` empty. Every plugin ran by `--plugin-dir`.
- **Written by the platform, reported by nobody:** `skillUsage`/`pluginUsage` entries for `p10*`, `p10s*` and the
  check's `p10k*` in the configuration file (names counted, nothing printed); a trust entry for `round-10-session`
  `project9` (the panes' dialog); task outputs under `/private/tmp/claude-501/<probe slug>/<session>/tasks/` for all
  eleven scratch projects. `p10s-inline` is the steps group's, not the skills group's.
- **A probe model edited under `~/.claude/`:** the steps launcher allowed every call (`allow.py`) with `Edit` in
  `--allowedTools`; both P10-5 sessions' main models Read and Edited their own saved script copies under
  `~/.claude/projects/<steps slug>/<session>/workflows/scripts/`. No other path under the home configuration was
  touched by any probe tool call (all logs searched).
- **P10-7's isolation:** the probers never read, printed or changed a start-up file of the person. But the platform's
  snapshot sourced the person's `~/.zshrc` in both arms, as in every session. The control arm ran without `ZDOTDIR`.
- **Environment rule:** every session of the three groups and the check removed the 15 names; no hook of any of them
  saw `CLAUDE_CODE_EXECPATH`, `…_AUTO_MODE_SERVER`, `…_BRIDGE_SESSION_ID` or `…_MAX_*_TOKENS`.
- **No token value** of any `TOKEN`/`KEY`/`SECRET`/`SOCKET`/`HEADERS` variable in the repo folders or the four scratch
  directories (searched by value). No whole transcript, no status line, e-mails only `example.invalid`, no
  `credential_expires_at`.
- **Before any commit:** redact the home name in `steps/COMMANDS.md`, `steps/P10-13/admA-events.jsonl`,
  `admB-events.jsonl`, `steps/P10-6/schem2-structured-output.jsonl` (73 places, project slugs). Copy the steps plugin,
  launcher and reducer, and the scripts that ran (from the run records), into `steps/`. Session group: write
  `COMMANDS.md` and `RESULTS.md`, copy P10-7 and P10-8 redacted, fix the copied `pane-command.sh` (`S="/.vsdd-probes…"`
  is not what ran), and add B2's pane script and the removed-names lists. The `/tmp/claude-501` scratchpad paths in
  P10-9's logs carry a uid only.
- **Left as reported:** the three scratch directories; session folders (steps 8, skills 5, session 11 transcripts
  with three empty `memory/` folders); panes killed.
- **The check left:** `$K`; five session folders `…round-10-check-vljTmo-*` (12 transcripts; their empty `memory/`
  removed); empty `~/.claude/plugins/data/p10k-inline/`; its task outputs under `/private/tmp/claude-501/`; the usage
  entries above.

## 6. For the session that cuts the units

1. **`spike-bounds`, then `spike-walled` S3 (P10-13):** the no-side for 9.3 as written; do not add a run-record
   reader. Put two ways to the user before designing either. (a) 9.3 amended: at the runner's first guarded
   `PreToolUse`, read the journal's `started` line whose `agentId` is the payload's (its run directory is the one
   holding `agent-<agent_id>.jsonl`, item 56). No new command, D2 kept, but the file is undocumented: a missing line
   keeps today's reading and the limit says so. (b) The clerk step, a new command. Until then cut `spike-bounds`
   without `step`; `spike-walled` keeps S3 open with its limit.
2. **`prelude` (P10-4):** the no-side. `prelude-steps.md` says the floor never fires on 2.1.332 (`total` always
   null); no code changes; `SL1-22` closes on that sentence.
3. **`wf-ingest`, `wf-plan` (P10-5):** yes. Twenty are not refused; at most `min(16, CPUs - 2)` run at once and the
   rest queue. `WIDTH` may rise to 16, no batches; `wf-plan`'s write stage is one `parallel()` as planned. Thunks only.
4. **`wf-spec` (P10-6):** D13 as planned; no schema joins the registry; D40 answer 23 stays closed.
5. **`flags-plan` (P10-7):** the no-side, worded: hooks, so the briefing, never see a variable that only the Bash
   tool's start-up files set, so the warning is a lower bound. `vsdd status` sees what the Bash tool's shell has; with a
   working snapshot that is the session's own variables, PATH and `.zshenv`'s (binary, not run). Write "the fuller
   check", not "the full check".
6. **`spike-walled` (P10-8):** yes: SW-6 (`.claude/worktrees/` in `mount.ensure_excludes`); the bound blocks a search
   from above while the line is missing; the limit keeps that clause.
7. **`origin-verdict` (P10-9):** as planned; it holds no cut. **`wf-spike-discover` (P10-10):** as built, D5
   unchanged. Models replaced the named workflow with their own script in 3 of 4 sessions: keep the run-record check
   of item 50 wherever the run matters.
8. **`skills-control`, `skills-authoring`, `skills-tools` (P10-1):** F-b as written, no fallback sentence, the forks
   stay typed. `skills-tools` still waits on P10-2, `skills-control` on P10-3 (both Built).
9. **Not run:** P10-2, P10-3 (Built), P10-11 (the push waits for the user), P10-12 (a repository the user names).
10. Apply section 5's redactions and copies, and rewrite the findings of section 4, before committing round 10.
