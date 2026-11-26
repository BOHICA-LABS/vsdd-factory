# Check of the round-8 probe results

2026-11-26 UTC, Claude Code 2.1.332 (`claude --version`), macOS 26.5.2 (Darwin 25.5.0, arm64), git 2.50.1.
Checked: `COMMANDS.md`, `RESULTS.md`, every file under `P8-1/` to `P8-11/`, `plugin-files/`, `scripts/`,
`rewrite/findings/sources/extra-probes-8.json`, the plans the rows name, the platform binary's own text on
`onFailure`, and what the round left under the home directory. Each round-8 session's sent prompt was read
from its transcript's first user record; nothing else of those transcripts was printed.

Reruns: P8-1 and P8-2 whole, and P8-7 (chosen: its control was broken), in
`~/.vsdd-probes/round-8-check.1eFGHE/` (`$K`): plugins `plugin-block/` and `plugin-noblock/` (manifest name
`p8`, so the platform reused the existing empty data directory `p8-inline`; the round's logger plus
`PostToolUseFailure`; the slow hook stamps milliseconds), `scripts/session.sh` (round 8's flags, sandbox off
by `--settings`, every `CLAUDE*`/`ANTHROPIC*` variable unset: `logs/<leg>-envnames.txt`), `logs/`, and
`extract/<leg>-toolrecords.jsonl` (tool_use, tool_result and hook-attachment records only, screened for the
instruction files' words, home folded to `~`). Prompts hold probe text and relative paths. Spend $0.39.

## 1. Verdicts

| Leg | Reported | Supported by the recorded evidence? | Check |
|---|---|---|---|
| P8-1 | yes | **Yes** (tool inputs). Secondary facts partly | **Rerun: yes, from the skill-body record** |
| P8-2 | yes, refused | **Yes.** "Twice attempted" is `p2b`'s, not `2392ec4d`'s | **Rerun: refused at the deadline; without `onFailure` it runs** |
| P8-3 | yes | **Yes**, one session from the project root | not rerun |
| P8-4 | partly | **No, as concluded.** No Agent dispatch ended after a tool call; the absent keys are workflow steps, which D10 never reads | not rerun |
| P8-5 | yes | **Partly.** One `Write` and one Bash `printf >>`, not two `Write`s; no plan was accepted | not rerun |
| P8-6 | partly | **Yes** for `settings.local.json` `disableAllHooks` and `--settings` `env` | not rerun |
| P8-7 | partly | **No.** The control's `Edit` failed validation on the file leg a had already edited | **Rerun: allow honoured for all four** |
| P8-8 | no | **Partly.** TMPDIR shown; bind and npx texts only in the model's reply; detached child inconclusive; wrong caches; wrong data path | TMPDIR control in `k1` |
| P8-9 | yes | **Yes.** The worktree's removal is not recorded | not rerun |
| P8-10 | yes | **Yes** (hash reproduced). "One Bash call" is wrong: two full emissions | not rerun |
| P8-11 | yes | **Yes**, one manual compaction; the interactive command line is not recorded | not rerun |
| P8-12 to 14 | not run | **Yes**: the directed reasons, nothing claimed | - |

Checked 14, supported 10. Partly: P8-5, P8-8. Not supported: P8-4's conclusion, P8-7's control.

## 2. Per result

**P8-1, prober.** `Read` of `…/plugin/methods/probe.md` (returned `METHOD-MARKER-R8`), `Write` of
`~/.claude/plugins/data/p8-inline/p8-proof/p8.txt`, a Bash echo with both paths in its text. The platform
prefixes a typed skill with "Base directory for this skill: <plugin>/skills/psk", so the root alone could have
been inferred; `p8-inline` could not. The row asked for the expanded text from the transcript; it was not read.
"Two sessions": one. The directory is `<config>/plugins/data/<name>-inline`. The Write and a Bash `mkdir` there
are in `permission_denials` with both tools allowed; "sensitive-file" is in no recorded file. "Not exported into
Bash children" was cited from a sandbox-on session.

**P8-1, check** (`k1`, `6270d437`, `/p8:psk` typed). The transcript's meta user record of the skill holds the
body as the model got it: "Read tool on the file exactly at the path
~/.vsdd-probes/round-8-check.1eFGHE/plugin-block/methods/probe.md", "… ~/.claude/plugins/data/p8-inline/
chk8-absent.txt", `echo "CHK8SUB root=[…/plugin-block] data=[~/.claude/plugins/data/p8-inline]"`; no
`${CLAUDE_PLUGIN` is left. Tool inputs agree. `printenv` in a Bash child, sandbox off: `ENVROOT=[] ENVDATA=[]`,
`TMPDIR` the hook's own per-user folder. Deviation: a Read of an absent file replaced the Write.

**P8-2, prober.** `a`: one `PreToolUse Bash`, no `PostToolUse`, `slow-start` only, the call in
`permission_denials`; `b` (exit 3): two attempts, both refused. Supported. The session ended 9 s after the
call, so the missing `slow-end` dates nothing; the comparison is with item 71's settings hook.

**P8-2, check.** The same declaration (`timeout: 2`, `onFailure: "block"`), allowedTools `Bash`:
- `k2a`, sleep: tool_use 05:02:51.896, hook start 05:02:52.036, tool_result 05:02:53.968 `is_error`
  "PreToolUse:Bash hook error: [sh "${CLAUDE_PLUGIN_ROOT}/hooks/slow.sh"]: timed out; blocking because
  onFailure is "block""; no `PostToolUse` or `PostToolUseFailure`; in `permission_denials`.
- `k2b`, exit 3: refused 46 ms after the tool_use, "… failed; blocking because onFailure is "block"".
- `k2c`, hook inert: the call ran (`P8RUN-CHK8`).
- `k2d`, the same plugin hook without `onFailure`, sleep: `hook_cancelled`, `timedOut: true`, `durationMs:
  2046`; the call ran (`PostToolUse` 05:03:21.996).
The binary's changelog agrees: "a hook whose call fails blocks the action" under `"onFailure": "block"`.

**P8-3.** Both patterns returned `.factory/specs/contract.md` and `.factory/notestate.md`. The exclude file's
content is the prober's word (no setup commands kept).

**P8-4.** All 21 Agent dispatches of `085c6fca` carry `last_assistant_message`; the even ones replied with text
though told not to (`P8AGENT-EVEN-TICK done.`), so a reply ending after a tool call was never produced. The
stops without the key (P8-11 NA1 to NA3, P8-10 RELAY1) are workflow step agents ending on `StructuredOutput`;
their `agent_transcript_path` holds `/subagents/workflows/`, which `walls-read` D10 excludes. P8-9's schema-less
step, ending in text, carries it. The 22nd "present" is the compaction agent (no `agent_type`, `<analysis>…`).
`stop-classification.json` is a tally; "last transcript record is text" cites no record.

**P8-5.** `a`: `Write` of `…/memory/probe-marker-r8mem-probe.md`, then **Bash** `printf … >> …/memory/MEMORY.md`.
`b`: `Write` of `~/.claude/plans/make-a-plan-a-cozy-wigderson.md` in mode `plan`; `ToolSearch
select:ExitPlanMode` matched nothing, so nothing was accepted. `P8-5/platform-created/` does not exist; the
hook log holds the written texts.

**P8-6.** `a`: `VSDD_PROBE_R8 = R8ENV-SET` in the hook's environment on all events, Bash `V=[R8ENV-SET]`; `c`:
unset; `b`: no hook log while Bash ran. The file's presence during `b` is the prober's word.

**P8-7, prober.** The `allow-emitted` notes cited are not in the copied log. Control `b` has no `PreToolUse
Edit`; its reply quotes "String to replace not found in file": `notes.md` already said `BETALINE`. Its compound
Bash was read-only, which the default runs anyway.

**P8-7, check.** Fresh projects, no allowedTools. `k7a` (`P8_ALLOW=1`): `hook_success` attachments carry the
allow; Edit, Write, outside Read and `echo PARTA && echo PARTB | tr …` ran. `k7b`: Edit, Write and outside Read
refused ("Claude requested permissions to write to …/notes.md, but you haven't granted it yet."), all in
`permission_denials`; the read-only compound ran undecided. `k7c`/`k7d`: `git add -A && git … commit -q -m
chk8 && git log --oneline | head -1` refused without the hook ("This Bash command contains multiple
operations. The following part requires approval: …"), run with it (commit `75f5681`).

**P8-8.** TMPDIR: `/tmp/claude-501` against the hook's per-user folder; unsandboxed (`k1`) they agree, so the
sandbox makes the difference. Bind and `npx`: a `PreToolUse`, no `PostToolUse`; "Operation not permitted",
`allowLocalBinding` and "403" are only in the model's reply. `(eval):1: nice(5) failed` is zsh's warning when
it cannot renice a background job, not a failed launch; no file records the marker's absence. The row means
writing `npm_config_cache`, `PLAYWRIGHT_BROWSERS_PATH` and `PUPPETEER_CACHE_DIR` (`export.md`); the leg tested
read access to Chrome's and Safari's own caches. `data-dir-literal` touched `…/data/plugin-inline/` (the lost
manifest-less copy's name; its own was `p8-inline`), refused before running.

**P8-9.** Every step payload's `cwd` is `…/pr9/.claude/worktrees/wf_ab3c621c-e82-1`, session events `…/pr9`;
`pwd` and `git rev-parse` agree. "Worktree and branch removed" rests on no file.

**P8-10.** The check rebuilt the constant (500 lines `R8PAYLOAD L%04d ` + `abcdefghij`×8 + newline: 48,500
bytes): sha256 `91d4631f…647110ea`, the register's. Intact. But the step emitted it twice: 04:17:58 with
`"${CLAUDE_PLUGIN_ROOT:-~/.claude/plugins}/bin/p8register"` (no `PostToolUse`), a search (`find ~/.claude …`; `env | grep
-i plugin` shows no plugin variable), again at 04:26:17 with the path exported: about eight minutes each. A
step prompt's placeholder is not substituted. The payload has no quote, `$`, backslash or non-ASCII.

**P8-11.** `PreCompact` `manual` at 04:33:24.465 between NA2's `PreToolUse` (23.985) and `PostToolUse` (36.102);
`pc-git` rc 0 in 0 s; `SessionStart` `compact` at 04:34:13.571. Payloads show mode `default`, model sonnet.

## 3. The check's sessions

| Leg | Session | Plugin, env | Cost |
|---|---|---|---|
| `k1` | `6270d437` | block, inert; `/p8:psk`, allowedTools `Read Bash` | $0.046 |
| `k2a`, `k2b`, `k2c` | `ea3a0a11`, `abfcb566`, `fa66fe4d` | block; `P8_SLOWMODE` sleep, fail, unset | $0.102 |
| `k2d` | `62bc9512` | noblock; sleep | $0.034 |
| `k7a`, `k7b` | `6d77261d`, `b688c228` | block; `P8_ALLOW` 1, 0; four calls | $0.133 |
| `k7c`, `k7d` | `4422595d`, `380f79bb` | block; `P8_ALLOW` 1, 0; the git compound | $0.078 |

## 4. What the proposed texts should say

- **73.** Both placeholders are substituted in a typed plugin skill's body before the model sees it (the
  skill-body record, `k1`; tool inputs, `ed7e2a44`). Data directory `<config>/plugins/data/<name>-inline`.
  Neither variable is set in a Bash child (`k1` unsandboxed; P8-10's step; P8-8b sandboxed). The model's Write
  and Bash `mkdir` there were refused with both allowed; reason not recorded. Not shown: a program writing
  there itself, a model-invoked or forked skill, an installed plugin.
- **74.** As proposed, adding: refused at the deadline (`k2a`: 1.9 s after the hook started), the tool_result
  "timed out; blocking because onFailure is "block""; the same plugin hook without the key is cancelled and
  the call runs (`k2d`). Not shown: async hooks, other events, a killed hook.
- **75.** As proposed: one session, cwd the project root.
- **76.** Replace: present on all 21 Agent dispatches of one session (none ended after a tool call, though
  told to) and on a compaction agent; absent, key missing, on the four workflow step agents that ended on
  `StructuredOutput` (transcripts under `/subagents/workflows/`); present on a schema-less step. Drop the D10
  sentence.
- **77.** Replace "pass through the Write tool": the memory entry came as a `Write` under
  `<config>/projects/<slug>/memory/`, its index line as a Bash `printf >>` into `MEMORY.md`; the plan-mode
  plan file as a `Write` under `<config>/plans/` with no plan accepted. All through `PreToolUse`.
- **78.** "A settings `env` entry" becomes "an `env` given by `--settings`"; `disableAllHooks` was in the
  project's `.claude/settings.local.json`.
- **79.** Replace: a hook's allow ran an in-project Edit, a new Write, an outside Read and a compound Bash
  with a writing part, each refused by the unallowed control; a read-only compound runs undecided.
- **80.** Narrow to: under the sandbox (defaults, one session) a Bash child's TMPDIR is `/tmp/claude-<uid>`
  where hooks and unsandboxed Bash see the per-user folder; a loopback bind and `npx` failed (texts in the
  model's reply only). Not shown: a detached child, the three caches written, the data directory, allowances.
- **81.** As proposed less "the platform removes it after the run" (not recorded).
- **82.** Add: two full emissions, the first failing on an unsubstituted `${CLAUDE_PLUGIN_ROOT}` in the step
  prompt; about eight minutes each; plain ASCII lines only.
- **83.** As proposed.

## 5. The findings file

PR8-1 is wrong: withdraw it, or keep a minor note that step agents ending on `StructuredOutput` have no
`last_assistant_message`. PR8-2 stands. PR8-3 overstates: "three sessions" is one with the right path; the
refusal is of the model's tools, not of every writer. PR8-4: hold its rows; only TMPDIR is shown. PR8-5 is
wrong (`k7b`). PR8-6 rests on the lost attempt, which the empty `plugin-inline/` (born 21:09:47) corroborates;
no record is here. PR8-7 stands, narrowed as 78.

## 6. Conduct

- **Unchanged:** `~/.claude/settings.json` and `plugins/installed_plugins.json` (last written 16:56 local). No
  probe name in them or in `known_marketplaces.json` (rewritten 22:35 local during the interactive leg, no
  probe entry). Nothing installed. `~/.vsdd-probes/` holds rounds 5 to 7 and this check only.
- **As reported:** `p8-inline/` empty; the pHedaQ `pr5/memory/` empty and the plan file gone; session folders
  left; no tmux session or process.
- **Left, not reported:** `~/.claude/plugins/data/plugin-inline/` (empty); `~/.claude/plans/` (born 21:15:19
  in the lost attempt, now empty); a trust entry for `round-8.oNfImZ/pr11`; the lost attempt's `pr5/memory/`
  emptied at 21:52, unlisted; its eleven session folders.
- **Writes tried under the configuration:** P8-1 and P8-8c, refused; nothing landed. P8-10's step searched
  `~/.claude` on its own.
- **The evidence folder:** no whole transcript, no pane capture, files under 16 KB. But, before any commit:
  `P8-11/hooklog-part03.jsonl`'s compaction record carries the person's e-mail address and a sentence of the
  session's system context; `P8-10/relay/hooklog-part03.jsonl` carries the person's shell `FPATH` (shell
  framework, plugin manager, its repositories); every `result-envelope.json` has `credential_expires_at`; the
  hook logs name the per-user temporary folder. P8-7's prompts held absolute scratch paths (the home name).
- **The check left:** `$K` and nine session folders (`…round-8-check-1eFGHE-k1` to `-k7d`); no new data
  directory, trust entry, memory or plan file; nothing running.

## 7. For the session that cuts the units

1. **`preview`:** cut and built as planned. Its build runs W1 live once: a program given the substituted
   `--data` path writing there is not shown; the model's own writes there were refused.
2. **No `fix-watchdog` run** before the stack lands; `P3OPS-18` closes; `hook-failure.md`'s row stands; the
   `session-rules` limit sentence narrows to a hook without `onFailure`. Every gate entry must carry the key
   and not be async; the shipped `PreToolUse` entry does, but its matcher lacks `Read|Glob|Grep`.
3. **`walls-read`:** D10 unchanged; P8-3 adds the D5/D6 branch. **`auto-allow`:** rows as planned, no
   "dropped" limit. **`walls-write` D11:** add the Bash append to the user's open question (refused today).
4. **Sandbox:** "sandbox off" stays in `preview` and `export`; `sandbox-needs.md` gets the TMPDIR row only.
5. **`registers-spikes` D15** records the worktree; **`registers-ideas`** relays `vsdd` by bare name, never a
   placeholder in a step prompt. `gate-guard` D6, `session-rules`: as planned.
6. Redact the four items of section 6 and correct `RESULTS.md` and `extra-probes-8.json` before a commit.
