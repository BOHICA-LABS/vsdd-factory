# Platform probes, round 10 — session group: results

Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64), 2026-11-27, permission mode `default`
everywhere, flags as `COMMANDS.md` records, the launching session's fifteen `CLAUDE*` variables
stripped in every leg. Every claim below rests on a file in `P10-7/`, `P10-8/` or `P10-9/`, or, where
it says so, on CHECK.md; never on a model's word alone. This file is written under the round's check
(`../CHECK.md`, sections 1 to 3), which holds over it.

## P10-7 — does a variable set only by the Bash tool's shell start-up files reach a hook process? No.

Two sessions, one Bash call each (`bash probe7.sh`, echoing `PROBE7-R10P7=<value or UNSET>`), sandbox
off through `--settings`, sonnet, effort low, budget cap 1. Arm `p107a` ran with `ZDOTDIR` pointing at
the scratch `zdot/`, whose start-up files each export a distinguishable literal into `R10P7`; control
`p107b` ran without `ZDOTDIR`.

- **The Bash child saw the variable.** The Bash call's stdout is `PROBE7-R10P7=R10-ZLOGIN` — the
  `PostToolUse` record's `tool_response.stdout` in `P10-7/p107a-hooklog.jsonl` — `.zlogin`'s literal;
  the control's is `PROBE7-R10P7=UNSET` (`P10-7/p107b-hooklog.jsonl`). The result envelopes' `result`
  fields are the model's reply quoting that line (`p107a-result.json`, `p107b-result.json`).
- **No hook process did.** At all four hook events of each arm (`SessionStart`, `PreToolUse`,
  `PostToolUse`, `SessionEnd`; `P10-7/p107a-hooklog.jsonl`, `p107b-hooklog.jsonl`) the logger's
  `probe.p10_r10p7` field is empty — the hook processes' environments had no `R10P7` in either arm.
  The `CLAUDE*` name lists in the same records hold 14 names at `SessionStart`, `PreToolUse` and
  `PostToolUse` and 11 at `SessionEnd`, in both arms, and nothing else was studied.

Where the child's value came from: `P10-7/startup-trace.txt` shows login shells 15397
(19:34:26.750) and 19453 (36.737), 10.0 s apart, and the `PostToolUse` at 36.917. That timing matches
the snapshot timing out and the platform falling back to a login shell for the Bash child; the
fallback's login shell read `.zlogin`, whose literal is what the child printed. The snapshot itself
sources the home directory's `.zshrc` whatever `ZDOTDIR` says, and in the CLI carries no variable but
PATH — the check's wording (CHECK.md sections 2 and 3), which this file adopts.

**Answer: no for hooks — a variable that only the Bash tool's shell start-up files set does not reach
a hook process (all four events, both arms); the Bash child's value came from the login-shell fallback
after the snapshot timed out.** Headless, one session per arm, $0.051 the pair.

## P10-8 — does Grep from the project root see a kept worktree under `.claude/worktrees/`? Yes.

One session (`p108`), permission mode `default`, `allowedTools "Grep"`, in `project8` with a linked
worktree under `.claude/worktrees/keeper` and no exclude or ignore line naming it. Exactly two Grep
calls, both `R10-` content searches: from the project root, and with path `.claude`. The root call's
`tool_response` lists `.claude/worktrees/keeper/keeper-notes.md:1:R10-KEEPER marker line` among its
matches, and the `.claude`-scoped call lists the worktree's files as well (`P10-8/p108-hooklog.jsonl`,
the two `PostToolUse` records). Nothing excludes the worktree: `.git/info/exclude` holds only its
default lines and `git status` shows `?? .claude/worktrees/` (read by the check, CHECK.md section 2,
P10-8) — yet the search from above prints its files. The check's rerun in a fresh project agrees
(`k8b`, CHECK.md sections 1 and 2). $0.025, one session.

## P10-9 — after a mid-run `/clear`, do the in-flight step's next hook calls carry the new session id? Yes as observed, in three cases.

Four interactive pane legs (arm A: one slow step; arm B: two steps with a 45-second pause between
them; the clear typed at the moment the arm's plan chose — see `COMMANDS.md`), each caught by the
whole-payload hook logger with session ids in every record.

- **A1** (`arm-A-sample1`): `SessionStart(clear)` 451 ms after `SessionEnd(clear)`; the step's next
  hook calls carry the new id from 4.86 s after the `SessionStart` began. In A1 the step's `sleep 45`
  ran in the background (its `PreToolUse` input carries `run_in_background: true` and its `PostToolUse` a
  `backgroundTaskId`; `CHECK.md` section 2 has it backgrounded by the platform), and the call in flight at
  the clear was the step model's own poll of its output.
- **A2** (`arm-A-sample2`): the same, 105 ms and 4.16 s.
- **B2** (`arm-B-attempt2`): the clear landed between the steps — 208 ms after the `SessionEnd`, and
  the next step's first hook call under the new id 44.5 s after the `SessionStart` began.
- **B1** (`arm-B-attempt1`): the run was over before the clear; its `SessionStart(clear)` came 77 ms
  after the `SessionEnd(clear)`.

Across the four logs the `SessionStart(clear)` landed 77 to 451 ms after the `SessionEnd(clear)`
(`P10-9/*/hooklog-part*.jsonl`). No case put a step call inside the `SessionStart` hook's own run, so
"always" rests on margins of seconds and is not claimed here; the evidence holds no 50-millisecond
timing.

## What was not shown

- P10-7: which start-up files reach a Bash command when the snapshot works — both arms ran while the
  snapshot timed out; a working snapshot is not in this record (CHECK.md section 2, P10-7).
- P10-8: nothing withheld by the leg; the check's fresh-project rerun `k8b` is its own (CHECK.md
  sections 1 and 2) and is not copied here.
- P10-9: any case with a step call inside the `SessionStart` hook's own run; margins tighter than
  seconds; a case where the new id failed to reach the step's next hooks (none occurred in the four
  legs, which is the whole observation).

## Findings

P10-7 is filed by the orchestrating session as PR10-session-1 with section 3's text (CHECK.md
section 4). The platform-record texts for P10-8 (beyond item 14) and P10-9 (beyond item 68, "always"
not claimed) are in CHECK.md section 3. P10-8 and P10-9 hold their plans as written (CHECK.md
section 6 items 6 and 7); P10-7 takes its row's no-side (item 5), which PR10-session-1 carries.
