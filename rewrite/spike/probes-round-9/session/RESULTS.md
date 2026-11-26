# Platform probes, round 9 — session group: results

Platform: Claude Code 2.1.332 on macOS 26.5.2 (Darwin 25.5.0, arm64), 2026-11-26, `rewrite/v1` worktree.
Every claim below rests on a hook-log record, a result envelope, a git command's output, or a file's
`stat` line; the folders `P9-16/`, `P9-2/`, `P9-9/`, `P9-10/`, `P9-14/` hold them. Permission mode was
`default` everywhere (the tmux panes ran with their own default acceptances); no leg was refused for
budget. Where a result could be the machine load's, the leg was run again and the rerun agreed.

## The legs run first

**P9-16: not reproduced — on this build, from this launcher, no variable suppresses the bin entry, and
the full set does not either.** The control with every one of the fifteen variables inherited found the
tool (`g0`'s PostToolUse record: `BIN=~/.vsdd-probes/round-9-session.Dj8xfI/plugin/bin/p9marker`,
`P9PATHENTRY=1`), and the driver-faithful rerun found `vsdd` the same way (`rx1`: `WHICH-VSDD=
…/realplugin/bin/vsdd`, `P9REALBIN=1`), so E2RUN-2's reproduction (a step-launched session with the
variables inherited lacking the plugin's bin on the Bash path) did not recur on 2.1.332 tonight: both
halves `hA`/`hB`, all four spot singles, `rx2`/`rx3`, and the reruns `g0b`/`rx1b` found it too; nothing
was left to bisect.

**P9-2: yes — a sandboxed Bash child reads a file the Write tool made under `/tmp`.** `p92a`'s PostToolUse
Bash record: `SANDNOTE-P9-OK` (the `cat` of the Write-tool file), `TMPDIR=/tmp/claude-501`, and `ls` shows
`note.md` 15 bytes; its paired unsandboxed control with a permissions rule read its file the same way
(`p92b2`), under the per-user macOS temporary folder for `TMPDIR`.

## P9-16 — the variables a session exports, and the bin path

**(a) The bisection.** The fifteen names (`scripts/names15.txt`) were split `H1`/`H2` (eight and seven),
and four were also removed singly. Found in every combination, inheritance included: full (`g0`), both
halves, `CLAUDECODE`, `CLAUDE_CODE_SESSION_ID`, `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_EXECPATH`.
There is no variable and no half whose removal restores the bin entry, because the entry was never
absent: `g0`'s Bash child PATH held `…/round-9-session.Dj8xfI/plugin/bin` (`P9PATTCOUNT=31`,
`P9PATHENTRY=1`). The condition E2RUN-2 measured is therefore not a steady property of a
step-launched session on 2.1.332; the morning measurement's remaining differences (its run directory, its
plugin copy's hooks capture, or a platform change inside the same version) are not separable from here.

**(b) The names, by context** (values never recorded):
- A workflow step's shell (this launcher): the fifteen of `scripts/names15.txt` — `CLAUDECODE`,
  `CLAUDE_CODE_SESSION_ID`, `CLAUDE_CODE_ENTRYPOINT`, `CLAUDE_CODE_EXECPATH`,
  `CLAUDE_CODE_CHILD_SESSION`, `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_PID`,
  `CLAUDE_CODE_CHILD_NOTES_DIR`, `CLAUDE_EFFORT`, `CLAUDE_CODE_MAX_OUTPUT_TOKENS`,
  `CLAUDE_CODE_MAX_THINKING_TOKENS`, `CLAUDE_CODE_AUTO_MODE_SERVER`, `CLAUDE_CODE_MESSAGING_SOCKET`,
  `CLAUDE_CODE_MESSAGING_TOKEN`, `CLAUDE_CODE_BRIDGE_SESSION_ID`.
- A main session (person-like, launched with all fifteen removed, interactive): its own Bash child
  carries eleven — the launcher's fifteen minus `CLAUDE_CODE_AUTO_MODE_SERVER`,
  `CLAUDE_CODE_MAX_OUTPUT_TOKENS`, `CLAUDE_CODE_MAX_THINKING_TOKENS`,
  `CLAUDE_CODE_BRIDGE_SESSION_ID` — so the session re-creates the eleven from itself; a headless main
  session's Bash child carries sixteen, those eleven plus the four only a session-under-a-session has
  (`AUTO_MODE_SERVER`, `MAX_OUTPUT_TOKENS`, `MAX_THINKING_TOKENS`, `BRIDGE_SESSION_ID`) and the child's
  own `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` (`g0`'s and `agenv`'s censuses).
- A subagent: `agenv`'s second Bash call (inside the dispatched `p9:worker`) carries the same sixteen
  names as its parent session's own Bash child — the two censuses are identical.

**(c) Hooks and workflows.** A typed workflow's step behaves like the main session: `wfleg`'s step Bash
child found the tool (`P9PATHENTRY=1`, 16 names). A plugin's hooks do not go through `PATH` at all: the
`hooks.json` commands are invoked by their `"${CLAUDE_PLUGIN_ROOT}/hooks/runner.py"` form, and the hook
processes' environments carry the session's `CLAUDE*` names plus `CLAUDE_PLUGIN_ROOT` and
`CLAUDE_PLUGIN_DATA` (every leg's SessionStart/PreToolUse records; name lists only).

**Text for the platform record.**
- On 2.1.332 (re-measured evening of 2026-11-26, load 150-300, confirmed by reruns), a headless
  `claude -p --plugin-dir` session started from inside a workflow step puts the plugin's `bin/` on its
  Bash tool's PATH whether or not the launcher's `CLAUDECODE`/`CLAUDE_*` variables are removed; the
  E2RUN-2 reproduction no longer holds, so no variable is identified as the cause and none needs removal
  for the bin lookup alone.
- A session exports `CLAUDE*` variables to its Bash children even when launched clean: a person-like
  interactive session exports eleven (identified above); a session launched under another session
  forwards those plus four more. Subagent Bash children and workflow-step Bash children see the same set
  as their session's own Bash children.
- Plugin hooks receive `CLAUDE_PLUGIN_ROOT`/`CLAUDE_PLUGIN_DATA` and are invoked by absolute path, not
  through `PATH`; the plugin's `bin/` PATH entry concerns the model's bare tool calls only.

## P9-2 — the sandboxed child and the Write-tool file

Sandbox on, one session: the Write tool created `/tmp/p9round9-sessgp/note.md`, and the next Bash call's
child read it back (`SANDNOTE-P9-OK`); `TMPDIR` in the child was `/tmp/claude-501` (round 8, item 80).
Confirmed with a fresh file (`p92a2`: `SANDNOTE-P9-AGAIN`, same `TMPDIR`). Controls: with the sandbox off
and no permission rule the same Write is refused (`p92b`: two permission denials; contrast item 80's
"unsandboxed Bash sees the per-user folder" — a model-initiated Write outside the project still needs a
rule, `p92b2` ran with `Write(//tmp/p9round9-sessgp/**)` allowed and read its file, `TMPDIR` then the
per-user macOS folder).

**Text for the platform record.** Under the sandbox a Bash child reads what the Write tool put under
`/tmp`; with the sandbox off the same Write needs a permissions allow rule for the path, and the child's
`TMPDIR` moves from `/tmp/claude-<uid>` to the per-user macOS temporary folder.

## P9-9 — `CLAUDE_CODE_EXECPATH` in the four contexts

`probe2.sh` printed `P9EXEC=SET tail=2.1.332` and `P9CLAUDEVERSION=2.1.332` in all of: the main
session's own Bash child (`p9a`, person-like launch), a typed workflow step's Bash child (`p9c`), a
sandboxed call (`p9d`, `p9d2`), and an npm lifecycle child (`p9d2`'s `npm run postinstall`,
`NPMEXECPEG=SET tail=2.1.332`). A sandboxed full `npm install` additionally failed on the network
(`deny network-outbound registry.npmjs.org:443`), which is the sandbox's own rule and not the variable's
absence.

**Text for the platform record.** `CLAUDE_CODE_EXECPATH` is set, ending in the running version
(`2.1.332`), in a Bash child of a main session, of a workflow step, of a sandboxed call, and in an npm
lifecycle child under the sandbox (macOS, 2.1.332) — `doctor`'s D3 session source stands; the Linux leg
remains open.

## P9-10 — attribution trailers

Free-form commits (the exact-message pairs corroborate): with no attribution key anywhere, `af0`'s
commit body carries `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`; with
`--settings {"attribution":{"commit":"","pr":""}}`, `af1`'s carries none; with the project
`.claude/settings.json` carrying `{"commit":"","pr":""}` (`a2`/`af1` analogues) none. Project file
against command line (`afp`: project file names a `Signed-off-by:` commit trailer, `--settings` carries
`{"commit":""}`): the body has no `Signed-off-by:` and no `Co-Authored-By:` — the command line wins; the
`🤖 Generated with [Claude Code](…)` line in `afp`'s body is the model's own doing (the pull-request
placeholder defaults on), not the project file's. The quote legs show the mechanism: `aq0` (no keys)
quotes the platform's attribution system-reminder verbatim; `aq1` (empty keys) answers that no
system-reminder supplied attribution lines. Commit bodies were read straight from the four repositories
with git after the sessions; they agree with the sessions' outputs.

**Text for the platform record.** Empty `attribution.commit`/`.pr` (however given) remove the commit
trailers from a session's git commits and remove the attribution system-reminder; the project-local
`.claude/settings.json` is an effective layer, and command-line `--settings` outranks it; the default
adds `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` (macOS, 2.1.332, headless default
mode). Not shown: precedence between the project file and the user file (untouched, as the person's
configuration is out of reach).

## P9-14 — `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0`

Three interactive legs, `stat` of the person-history file before and after one typed prompt (never its
content): unset `t1` 8438051 → 8438268 bytes (+217); `=0` `t2` 8438454 → 8438671 (+217); `=1` `t3b`
8438857 → 8438857 (unchanged), and the =1 pane printed the platform's own warning: "Transcript saving is
off — CLAUDE_CODE_SKIP_PROMPT_HISTORY is set · --resume will not find this session; if unintended, unset
it and restart".

**Text for the platform record.** `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0` is read as a falsy value, not as
"set": prompt-history saving behaves exactly as when the variable is unset (+217 bytes around one typed
prompt), while `=1` turns it off and the session warns on its own banner (2.1.332, interactive).
OM-4's question is answered: `=0` does not disable, and is not treated as an opaque set value.

## What was not shown

- The Linux legs, a scratch GitHub repository with two logins, precedence between the project and user
  settings files for attribution, and any value of any `CLAUDE*` variable (names only were recorded).
- E2RUN-2's morning cause: tonight's bisection exhausted the fifteen names without reproducing the
  suppression; if the orchestrating session saw it again, the differing launcher facts (directory,
  plugin copy, capture variables) would need a joint run.
- The `p92b` control's Write denial text is in its `permission_denials`; the platform's reason string
  beyond the refusal record is not available.

## Findings

In `rewrite/findings/sources/extra-probes-9-session.json`: PR9-session-1 (the E2RUN-2 premise did not
reproduce; the strip stays harmless, its necessity unproven), PR9-session-2 (a headless default-mode
Write outside the project needs a permissions rule even with the tool allowed; sandbox-on needs none),
PR9-session-3 (`attribution` reminder and trailers are removed by empty keys at any layer the session
reads, command-line included).
