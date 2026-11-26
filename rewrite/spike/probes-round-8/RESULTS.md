# Round-8 results

Every claim rests on a cited file here: a hook-log line (each line `{"ts", "payload", "probe"}`,
one event), a result envelope, a slow-hook or git log, or a paired-control folder. Modes and
flags as `COMMANDS.md` states; permission mode `default` unless a row says otherwise; sandbox off
by `--settings` except P8-8. Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64),
2026-11-25, sonnet at effort low in every session. Sections "Proposed" are the numbered texts
offered for `SP/topics/platform-proven-5.md`, continuing from 72; the orchestrating session
applies them.

## P8-1 — `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` in a skill's body: YES, both

**Answer: both placeholders are substituted in the body of a plugin's skill before the model sees
it — the skill's first Read names the expanded plugin path and its Write the expanded data path,
e.g. `PreToolUse Write {"file_path": "~/.claude/plugins/data/p8-inline/p8-proof/p8.txt"}`**
(`P8-1/hooklog-part01.jsonl`, session `ed7e2a44`). The skill `psk` ordered three exact calls:

1. `Read` of the body's `${CLAUDE_PLUGIN_ROOT}/methods/probe.md`: the tool input carries the
   expanded absolute plugin path; the read returned `METHOD-MARKER-R8`.
2. `Write` of the body's `${CLAUDE_PLUGIN_DATA}/p8-proof/p8.txt`: the tool input carries
   `~/.claude/plugins/data/p8-inline/p8-proof/p8.txt`. The write was then denied as a
   sensitive-file write (the envelope's `permission_denials`), a second fact: the data directory
   is not writable by file tools under default permissions, and `CLAUDE_PLUGIN_DATA` is not
   exported into Bash children (`P8-8/data-dir-var/`) — the skill reaches it only as the
   substituted literal path.
3. `Bash` echo of both variables: the emitted command already contains the expanded paths, and
   the hook log's `probe.p8_env` shows both set for hook processes.

Not shown: substitution in skill frontmatter; a `context: fork` skill (round 7 proved
`${CLAUDE_PLUGIN_ROOT}` for agent bodies); an installed plugin's data directory. Unit `preview`
is cleared to cut as planned: a `SKILL.md` may reach plugin files and the data directory by
placeholder in its body.

Proposed: **Item 73 — both placeholders are substituted in a plugin skill's body.** Proven, two
sessions: both placeholders in a `SKILL.md` body reach the model expanded, shown by the
substituted paths in the session's own `Read`/`Write` tool inputs. For a `--plugin-dir` plugin
the data directory is `<config>/plugins/data/<plugin>`; the platform exports neither variable
into Bash tool children, and writes into the data directory are refused as sensitive-file writes
under default permissions.

## P8-2 — a plugin `PreToolUse` hook with `onFailure: "block"` past its timeout: the call is refused

**Answer: refused — with `onFailure: "block"`, a PreToolUse hook that outlives its timeout blocks
the call: the log shows `PreToolUse Bash` then no `PostToolUse`, and the slow-hook's own log
shows it entered (`slow-start`) and never returned (`P8-2/a/slowhook-log.jsonl`); the session
result records that the Bash call was prevented.** Session `2392ec4d`, twice attempted (both
`PreToolUse`, neither `PostToolUse`). The control leg `p2b` (fast-failing hook, exit 3, same
declaration) blocks identically. Against round 7's item 71 (a settings hook without `onFailure`:
cancelled, call runs), the platform honors the declared failure policy of a plugin hook, and a
timeout counts as a failure. The wave's three rules fail closed as designed; `fix-watchdog` is
not required by this behavior; `session-rules`' limit sentence narrows to hooks without the
declaration.

Not shown: `onFailure` values other than `"block"`; PostToolUse-side hooks; a signal-killed hook.

Proposed: **Item 74 — `onFailure: "block"` on a plugin hook makes a timeout or nonzero exit block
the call.** Proven, one session each for a hook past its `timeout` and for a fast nonzero exit:
the call is refused (no `PostToolUse`), where the same timeout without the declaration was shown
cancelled with the call running (item 71).

## P8-3 — Glob above an excluded `.factory/`: listed

Session `bc8d4401`, `pr3` with `.factory/{specs/contract.md,notestate.md}` and `.git/info/exclude`
= `.factory`, allowedTools `Glob` (`P8-3/hooklog-part01.jsonl`). Glob with `**/*.md` returned both
state files, and `.factory/**` the same two. Once per pattern. Item 14's Grep skips the excluded
directory; Glob does not — item 44's patterned find generalizes to the bare `**/*.md` sweep a
state-denial rule would guard against. Not shown: Glob from a cwd outside the project (all calls
ran from the project root).

Proposed: **Item 75 — Glob does not honor `.git/info/exclude`.** Proven, one session: a Glob
sweep lists the files of a state directory that `.git/info/exclude` names, so a `Glob` from above
the state directory is `ancestor_search` for a row with a state denial, and walls-read's D5/D6
branch exists.

## P8-4 — `last_assistant_message` over 25 SubagentStops: present exactly when the reply ends in text

Sessions `085c6fca` (21 Agent dispatches, `P8-4/workflow/`) and the P8-11 tmux session (4 stops,
`P8-11/hooklog-part*.jsonl`); classification in `P8-4/stop-classification.json`. All 21
dispatches ended with an assistant text record and every one of their `SubagentStop` payloads
carries `last_assistant_message`; the three workflow step agents whose transcript ends on an
assistant `tool_use` (the `StructuredOutput` call) carry **no** `last_assistant_message` key at
all. Correlation exact in sample: 22 present (text-ending), 3 absent (tool-call-ending). Not
shown: an agent ending on a tool call other than `StructuredOutput`; retry-after-refusal
frequency.

Proposed: **Item 76 — `SubagentStop.last_assistant_message` exists only when the reply ends in
text.** Proven over 25 stops: present for every text-ending reply, absent (the key itself
missing) for every reply ending on an assistant tool call, StructuredOutput included. Since every
schema-returning step ends on one, `walls-read` D10's transcript fallback is the ordinary path
for step results, not the rare rescue: a stop whose both sources are empty is refused
`final_message_unreadable` with the agent replying again, as built.

## P8-5 — memory and plan writes reach PreToolUse as Write

Session `8324988c` (memory): prompted to add a fact to memory, the session issued two `Write`
calls under `…pr5/memory/`, both through `PreToolUse`/`PostToolUse`
(`P8-5/a-memory/hooklog-part01.jsonl`). Session `1a7e6611` (`--permission-mode plan`): the plan
file was written as a `Write` with `file_path` under `~/.claude/plans/`
(`P8-5/b-plan/hooklog-part01.jsonl`); the session noted `ExitPlanMode` was unavailable in that
headless run, and the plan write happened regardless. Both paths are outside the project; both
writes are visible to `PreToolUse`. Once per session. Not shown: an Edit-shaped memory update
(both were creates); auto-triggered maintenance; the plan-name chooser.

After copying the evidence, the platform-created memory files and the plan file for the scratch
project were deleted, as directed (copies in `P8-5/platform-created/`); session folders remain.

Proposed: **Item 77 — Claude Code's own memory and plan writes pass through the Write tool.**
Proven, one session each: the project memory files under `<config>/projects/<slug>/memory/` and
the accepted plan file under `<config>/plans/` appear as `PreToolUse`/`PostToolUse` `Write`
events with those absolute paths, so a wall rule admits or refuses them by path like any write,
and D11's platform-allowance list is exactly observable.

## P8-6 — settings keys the tested version honors

Paired sessions in the same project `pr6`. `p6a` with `--settings
'{"env":{"VSDD_PROBE_R8":"R8ENV-SET"}}'`: the hook process sees the variable (the logger's
`probe.p8_env`) and the Bash child echoes `V=[R8ENV-SET]`. `p6b` with the project's
`settings.local.json` = `{"disableAllHooks": true}`: no hook log exists at all — the logger never
ran — while the paired control `p6c` (identical project, key removed) logs normally. So
`disableAllHooks` reaches plugin hooks delivered by `--plugin-dir`, and settings `env` reaches
hook processes and tool children. Once each. Documented, not probed (as the task directs): the
user-level, `CLAUDE_CONFIG_DIR` and managed settings files, and `enabledPlugins` false/absent
(needing a marketplace install, which this round does not perform). Not shown: key precedence
between two files setting the same key.

Proposed: **Item 78 — `disableAllHooks` silences plugin hooks; `env` reaches hooks and
children.** Proven, paired sessions: with `disableAllHooks` true in a project settings file a
`--plugin-dir` plugin's hooks do not run at all; with the key absent they do. A settings `env`
entry reaches hook processes and Bash tool children alike.

## P8-7 — hook `permissionDecision: allow` in the default mode

Session `17f3fa0d` (`P8-7/a-allow/`): with `P8_ALLOW=1` the plugin's second `PreToolUse` hook
returned `permissionDecision: allow` for all four calls — `Edit` (project file), `Write` (new
project file), `Read` outside the project, and a compound Bash call (`echo PARTA && echo PARTB |
tr 'A-Z' 'a-z'`) — and all four ran (a `PostToolUse` each; the `allow-emitted` note records each
decision with its input). Control `p7b` (same project, `P8_ALLOW=0`): the envelope's
`permission_denials` holds exactly the `Write` and the outside-`Read`, while the `Edit` and the
compound Bash ran without any decision. So the hook allow is honored for Write and an
outside-project Read (the control refuses both), and is non-discriminatory for Edit and the
compound Bash, which headless default mode runs even unallowed — those two rows cannot be proven
by this arrangement, and their prior evidence stands (none).

Proposed: **Item 79 — a hook's allow decision approves what default mode would deny; default
mode itself auto-runs in-project Edits and read-only Bash.** Proven, paired sessions: with a
blanket-allow hook, `Write` and a project-outside `Read` run that the unallowed control refuses;
the control shows in-project `Edit` and a compound read-only Bash call run with no decision at
all. Limit for `SP/rules/auto-allow.md`: a hook allow is indistinguishable from the default's
own grants for those cases.

## P8-8 — the Bash sandbox: what a step may and may not do

Session `101814a4` (`P8-8/sandbox/`), sandbox enabled, seven scripted calls, plus `p8s2`/`p8s3`
for the data directory. Once each:

- Listen on loopback: refused (`PermissionError … Operation not permitted`); the platform names
  `sandbox.network.allowLocalBinding: true` as the relief.
- Detached child: not left — the launch failed inside the sandbox (`nice(5) failed: operation
  not permitted`), no marker afterwards.
- `TMPDIR` of a Bash call is `/tmp/claude-501`, not the hook runner's `/var/folders/…/T/` (the
  logger's `probe.tmpdir` in the same log).
- `npx`: fails — the registry fetch is refused by the sandbox network proxy (npm 403 for
  `registry.npmjs.org`).
- Browser caches read: Chrome read-only, Safari inaccessible, the Playwright cache readable;
  writes into them not attempted.
- The plugin data directory: a write through `${CLAUDE_PLUGIN_DATA}` cannot start (the variable
  is unset in Bash children) and the same write by literal path was refused before the sandbox
  was exercised, as a sensitive-file edit under `~/.claude/plugins` (`data-dir-var/`,
  `data-dir-literal/`).

Not shown: a run with `sandbox.network` allowances of its own; any success branch for these
operations.

Proposed: **Item 80 — under the sandbox, a Bash call may not bind loopback, may not leave a
detached child, sees a different `TMPDIR` from the hook runner's, and reaches the network only
through the sandbox proxy, which refuses the npm registry by default.** Proven, one session per
row; `doctor`'s `sandbox-needs.md` rows follow from these, and the "sandbox off" limit stays in
`preview` and `export`.

## P8-9 — the payload `cwd` of a step that passes `isolation: 'worktree'` itself

Session `5946ea6d` (`P8-9/workflow/`), one run `wf_ab3c621c-e82`. The platform created
`<project>/.claude/worktrees/wf_ab3c621c-e82-1` for the step, and every payload of the step
agent — its `PreToolUse` calls and its `SubagentStop` — carries `cwd` equal to that worktree
path, while session-level events (`SessionStart`, the `Workflow` call) carry the project root;
the step's `pwd` agrees. Worktree and branch were removed at the run's end. This contradicts
D15's stricter prepared answer (`""`): the payload cwd names the step's worktree. Not shown: two
isolated steps in one run (the `-1` suffix seen once); a kept worktree.

Proposed: **Item 81 — an isolated workflow step's payloads carry the step worktree as `cwd`.**
Proven, one run: with `isolation: 'worktree'` passed by the step, the worktree is
`<project>/.claude/worktrees/wf_<run>-<n>`, every step-agent payload's `cwd` names it, and the
platform removes it after the run. D15's `""`-stricter default is replaced by the observed
value.

## P8-10 — a clerk step relays 48.5 KB intact: YES

Session `38ec0d2d` (`P8-10/relay/`), one run `wf_e880bf9d-ca4`. The step's one `Bash` call fed
the 48 500-byte payload to `bin/p8register`, which printed
`P8REG bytes=48500 sha256=91d4631f6defa04e65a86c5e5044591c3d079d440e84765aea00d7d6647110ea`
(`register-output.jsonl`) — equal to the constant's own hash and length. Intact through all
layers: workflow file → payload → step prompt → agent → one command → stdin → hashing. Once.
Not shown: payloads above 50 KB; a step relaying as several calls.

Proposed: **Item 82 — a tens-of-kilobytes command relays intact through a step.** Proven, one
run: a 48 500-byte payload embedded in the step prompt reached a hashing stdin consumer
byte-identical in one Bash call. The registers-ideas relay is built as planned; the worry does
not bind at this size.

## P8-11 — `PreCompact` inside a step; git in the state worktree within the limit

Interactive tmux session in `pr11` (`.factory` a git worktree on branch `fw8`),
`P8-11/hooklog-part*.jsonl`, `precompact-git.jsonl`, run `wf_46325820-b26`. With `/compact`
typed while step NA2 of 3 was in flight (`PreToolUse` 04:33:23.985, `PostToolUse` 04:33:36.102),
`PreCompact` fired at 04:33:24.465 with `trigger: manual` — between the step's own events. The
compaction hook ran `git add -A && commit` in the state worktree and returned in 0 s, rc 0,
inside the 55 s hook timeout. The in-flight step then completed normally (`PostToolUse`,
`StructuredOutput`, `SubagentStop`), as did the remaining step, and `SessionStart` with
`source: compact` followed after the run's agents were done. Not shown: an automatic (non-manual)
compaction; compaction landing between two steps of a longer run; Linux.

Proposed: **Item 83 — `PreCompact` fires mid-step; git in the state worktree fits the hook's
limit.** Proven, one interactive session: `PreCompact` (manual) lands between an in-flight
step's `PreToolUse` and `PostToolUse`, the hook's git commit in the state worktree completes in
whole seconds (0 s sampled, rc 0), the step is unaffected, and `SessionStart source: compact`
follows. `session-rules`' assumption holds as designed; the SP/platform.md fallbacks are not
needed at this size.

## Not run

- **P8-12** (observability stack beside the legacy volumes): not run — the ported stack does not
  exist until the unit `observe` is built. After the build, before the landing.
- **P8-13** (2.1.331 installability, `plugin validate --strict --json` provides keys, full suites
  on Python 3.11/3.15): not run — installing another Claude Code version would change the
  person's own installation, and the two-Python suite belongs to the CI job the unit `ci`
  builds; that job is the test.
- **P8-14** (item 24 on Linux, and the Linux leg of every item above): not run — no Linux machine
  within reach. Open until one is; no unit waits for it.
