# Check of the round-9 probe results

2026-11-26, Claude Code 2.1.332 (`claude --version`), macOS 26.5.2 (Darwin 25.5.0, arm64), load 110 to 265.
Checked: the four groups' `COMMANDS.md`, `RESULTS.md`, evidence folders, scripts and plugin copies, the four
`extra-probes-9-*.json`, the plans the rows name, E2RUN-2 and its own path checks (the first run's directory under
`~/.cache/vsdd-factory/e2e/`), the 2.1.332 binary's text, and what the round left under the home directory.
Of transcripts only P9-7's two marker records were read.

Reruns in `~/.vsdd-probes/round-9-check.2umfm8/` (`$K`): P9-16, P9-1, P9-3, P9-6 (chosen: its skill was not a
forked skill), and short legs for P9-2, P9-5, P9-10, P9-15. Plugin `p9k` (`$K/plugin`, logger of every event's
payload with the hook process's variable NAMES; `allow.py`; `bin/p9kmarker`; a `context: fork` skill pair;
workflow `w16`) and `$K/pluginm` (the same plus a `.mcp.json` stub server `k9stub`). Launcher `$K/scripts/run.sh`:
round 8's flags, `--output-format stream-json --verbose`, every `CLAUDECODE`/`CLAUDE_*` name of the shell removed
with `env -u` except where P9-16 studies them; names removed in `$K/logs/<leg>-removed-names.txt`. Model prompts
hold probe text and `~` paths only. 26 sessions, $1.27.

## 1. Verdicts

| Leg | Reported | Supported by the recorded evidence? | Check |
|---|---|---|---|
| P9-1 | yes | **Yes** | **Rerun: yes**; the worktree is removed when the agent changed nothing |
| P9-2 | yes | **Yes**, but all four sessions inherited the launcher's variables | **Rerun, stripped: yes** |
| P9-3 | partly | **Partly.** MultiEdit absent: yes. "new_string byte for byte": wrong. "The model normalised file_path": wrong | **Rerun: no**, two rows |
| P9-4 | yes | **Yes** (both agents, three tools, paired control) | not rerun |
| P9-5 | partly | **No, as concluded.** The plugin's server duplicated the project's and was dropped | **Rerun: yes**, both spellings |
| P9-6 | yes | **No.** `fsk` had no `context: fork`: the model dispatched an agent | **Rerun, forked: yes** |
| P9-7 | yes | **Yes** (attachment and api-request records read) | not rerun |
| P9-8 | partly | **Yes**; the late hook rests on the session's duration | not rerun |
| P9-9 | yes | **Partly**: "an npm install" was `npm run postinstall` | not rerun |
| P9-10 | partly | **Partly**: the project-file legs prove nothing; `settings.local.json` never used | **New legs: yes** |
| P9-11 | yes | **Yes** (digest rebuilt from the parts) | not rerun |
| P9-12 | yes | **Yes** (payloads rebuilt: both checksums match) | not rerun |
| P9-13 | yes | **Yes** | not rerun |
| P9-14 | yes | **Yes in substance; the row's answer is no**: `=0` is not read as set | not rerun |
| P9-15 | yes | **Partly**: (a) ran headless `claude -p` children, not Agent-dispatched runners; (b) yes | **Rerun (a): yes** |
| P9-16 | recorded, partly | **Yes**: no variable hides the tool. The mechanism was not found | **Rerun: found** |

Checked 16, supported 10; partly P9-3, P9-9, P9-10, P9-15; not supported P9-5, P9-6.

## 2. Per result

**P9-16.** From this step shell (16 names, `ANTHROPIC_CUSTOM_HEADERS` among them, which only sizes listed): all
inherited `p16-i1`, `i2` and stripped `s1`, `s2` found `p9kmarker`; the Bash PATH was the launcher's PATH with
`<plugin>/bin` appended. From a headless main session's own shell (`m1`, launched clean; its Bash shell had 11
`CLAUDE*` names): its child inheriting them (`m1-ci`) and stripped (`m1-cs`) found it. E2RUN-2's own dumps
(`pathcheck-…/a.json`, `b.json`) show a different PATH: the system `path_helper` order first, the start-up files'
entries appended again, no plugin entry; `c.json` has the normal form. That is the login-shell fallback the binary
takes when its shell snapshot fails ("Snapshot file missing, falling back to login shell"; the snapshot is
`zsh -c -l` sourcing the start-up file, killed after 10 s, `nX=1e4`; plugin bin dirs are written into the
snapshot). Reproduced with every variable removed: `ZDOTDIR=$K/zdot` whose `.zshenv` sleeps 12 s. `zi`
(inherited) and `zs` (stripped): debug "Failed to create shell snapshot" 10.0 s after "Creating snapshot", `RC=1`,
no plugin entry, hooks fired. `zw`: a workflow step's Bash the same. `zp`: the launcher prepending `<plugin>/bin`
to PATH keeps it found through the fallback. So the answer to (a) is no set: the cause is a failed shell snapshot.
What failed E2RUN-2's snapshots is not recorded; the start-up files took 1.1 to 1.3 s at load 264.
(b) step shell: 15 `CLAUDE*` names; a session launched clean gives its Bash children, its subagents' and its
steps' the 11 (`CLAUDECODE CLAUDE_PID CLAUDE_EFFORT CLAUDE_CODE_{CHILD_NOTES_DIR,CHILD_SESSION,ENTRYPOINT,EXECPATH,
MESSAGING_SOCKET,MESSAGING_TOKEN,SESSION_ATTENDED,SESSION_ID}`); `AUTO_MODE_SERVER`, `BRIDGE_SESSION_ID`,
`MAX_OUTPUT_TOKENS`, `MAX_THINKING_TOKENS` are only passed through when inherited (session group's "only a
session-under-a-session has" is wrong). Hook processes get `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`,
`CLAUDE_PROJECT_DIR` and, launched clean, no `CLAUDE_CODE_EXECPATH`. (c) bin/ only: hooks ran in `zi`/`zs`.
`rx1`/`rx1b` rest on the model's reply (empty hook logs).

**P9-1.** `k1-wt`: `isolation: "worktree"`, worker in `wt/.claude/worktrees/agent-a5af…`, branch
`worktree-agent-a5af…`, `locked`; at 22:22 the worktree and branch were gone (the agent changed nothing; 9a's
worker wrote a file and its worktree stayed). `k1-wt0`: project root, no `.claude/`.

**P9-2.** `k2-sb`, stripped, sandbox on, `Bash Write`: Write to `/tmp/k9check-sandbox/note.md`, no denial, `cat`
read it, `TMPDIR=/tmp/claude-501`. Removed afterwards.

**P9-3.** `k3-ed`, `k3-ed2`; typed input from the stream, the hook's input, the disk:
- `q.md` holds `say “hello” and it’s fine`; `old_string`/`new_string` typed with straight quotes; the hook saw
  them straight; the Edit applied and the disk reads `say “bye” and it’s fine`: matched after quote folding,
  `new_string` restyled. Again in `k3-ed2` after a Read.
- `crlf.md` (CRLF), LF strings: applied; `originalFile` reported with LF; written back CRLF. A Write over a CRLF
  file (`crlf2.md`) wrote its LF content as given.
- `t.txt`, `t.py`: `new_string` reached the hook without the two trailing spaces it was told to carry, `m.md`'s
  with them. The binary's `normalizeToolInput` strips each line's trailing whitespace from Edit `new_string` and
  Write `content` unless the path ends `.md`/`.mdx`; so a hook sees the stripped text. `w.md`'s missing spaces
  are the model's.
- `sub/./over/../deep.md` and `lnk/../sym.md` (`lnk` a link to `real/inner`) were typed so (stream;
  `tool_response.filePath` echoes them); the hook got `<project>/sub/deep.md`, `<project>/sym.md`; the files landed
  there: resolved without the links. e2's stray `dotted/mid/` is the model's `mkdir -p` (21:27:29).
- MultiEdit is not in the init tool list; `select:MultiEdit` matches nothing. Edit ran without a prior Read.

**P9-5.** 9d/9h gave the plugin and the project the same `storybook` stub; the spec says the platform drops the
plugin's copy then. `k5-mc` (plugin server only, no `--strict-mcp-config`): server `plugin:p9k:k9stub`, tool
`mcp__plugin_p9k_k9stub__ping`; agent `mcpq` (quoted, both spellings) Read then called it (`PONG-K9`); `mcpp`
(plugin spelling only) too. `k5-mcd` (the project declares the same server): only `mcp__k9stub__ping`, which
`mcpq` called. `k5-mcs` (`--strict-mcp-config`): no server. These sessions loaded the person's own MCP servers.

**P9-6.** `k6-fsk` (`/p9k:fsk`, `context: fork`, `agent: p9k:researcher`): the agent's Bash command, copied from
its body inside single quotes, carried the absolute plugin root; its Read went to `<plugin>/methods/research.md`;
0 turns. `k6-fskm` (Skill tool): the same, `status: forked`.

**P9-7.** Transcript `f845b543`: line 4 `attachment` `hook_success` `SessionStart` with both lines; line 21
`api-request-blob`, system text "SessionStart:startup hook success: P9T-PLAIN-STDOUT-MARKER-1 …".

**P9-8.** k1 has no `UserPromptExpansion` record; k2 0 turns with the platform's text; k3 4.6 s, `NOPDONE`. The
slow hook's own log is not in the folder.

**P9-9.** All four contexts print `tail=2.1.332`. p9d's `npm install` added the package but npm hides lifecycle
output: its leg shows nothing of EXECPATH; p9d2 ran `npm run postinstall`.

**P9-10.** a0 to a3 dictated the message, so their missing trailers say nothing (a0 has none too); no free-form leg
used a project file. New, free-form, stripped: `k10-d0` none: `Co-Authored-By`; `k10-d1` (project
`settings.json` both empty): no trailer, but the model wrote its own "🤖 Generated with Claude Code"; `k10-d2`
(`settings.json` commit `X-Project-Trailer…`, `settings.local.json` `X-Local-Trailer…`): `X-Local-Trailer`. The
trailers are written by the model from a reminder; aq0/aq1 rest on the model's quotes. No pull request was made.

**P9-11, P9-12, P9-13.** The eight parts concatenate to sha256 `2704ca01…12f0b197`, 105,895 bytes, {183: 2,
8212: 2} (not 110 KB); the script is on `PostToolUse` only. The payloads rebuilt to the prefixes `568a0b60`,
`2d63aea8` and the run records' checksums 60672, 6888. P9-13's run record: null, the object, null after the refusal.

**P9-14.** Sizes as reported; corroboration: session folders `tm-t1` 2 transcripts, `tm-t2` (=0) 1, `tm-t3b` (=1) 0.

**P9-15.** `k15-ov`: two `p9k:runner` dispatches in one message, both `async_launched` (the model passed no
`run_in_background`; so did `k1-wt0`); each `PostToolUse Agent` carried the `agentId` at launch; every runner call
carried that `agent_id`, `agent_type: p9k:runner` and the dispatcher's `session_id`; their `sleep 8` calls overlapped.
Both dispatchers were the main session. 9i shows (b).

## 3. Platform-record texts the evidence bears

- **P9-1:** as proposed, adding: the worktree and branch are removed when the agent leaves no change (`k1-wt`),
  kept when it wrote a file (9a).
- **P9-2:** as proposed. PR9-session-2's sentence stands (p92b against p92a, `k2-sb`).
- **P9-3:** replace with: no MultiEdit. Write lands `content` as the hook sees it, LF kept over a CRLF file. Edit
  folds a CRLF file to LF, applies, restores CRLF, `new_string` included; an `old_string` found only after
  curly/straight quote folding is applied and `new_string` takes the file's quotes. Trailing whitespace is stripped
  before the hook unless the path ends `.md`/`.mdx` (binary text; `k3-ed`). The hook's `file_path` is absolute,
  dot segments resolved without links, and the file lands there.
- **P9-4, P9-7, P9-11, P9-12, P9-13:** as proposed (P9-11: 105,895 bytes, on `PostToolUse`).
- **P9-5:** replace: a `--plugin-dir` plugin's `.mcp.json` server is `plugin:<plugin>:<server>`, its tools
  `mcp__plugin_<plugin>_<server>__<tool>`; when the project declares the same server only the project's
  `mcp__<server>__<tool>` exists; a quoted tools line naming both gets the one that exists; `--strict-mcp-config`
  leaves no project or plugin server.
- **P9-6:** `${CLAUDE_PLUGIN_ROOT}` is substituted in the agent body of a `context: fork` skill, typed or through
  the Skill tool (`k6-fsk`, `k6-fskm`); 9e/9f show a skill telling the model to dispatch.
- **P9-8:** as proposed; a hook killed at its timeout without `onFailure` (by duration).
- **P9-9:** as proposed for the Bash child of a main session, a step and a sandboxed call; npm through `npm run`
  only. A hook process of a clean-launched session has no `CLAUDE_CODE_EXECPATH`.
- **P9-10:** empty `commit` and `pr` in the project's `settings.json` remove the platform's commit trailer;
  `settings.local.json` outranks `settings.json`, `--settings` the project file; a model may still write its own
  "Generated with" line. Not shown: pull requests, the user file.
- **P9-14:** `=0` reads as unset: history and transcript saved as when unset; `=1` saves neither and warns.
- **P9-15:** as proposed for (b); for (a) the `k15-ov` facts. Not shown: a dispatcher other than the main session
  while another dispatch is open.
- **P9-16:** a `--plugin-dir` plugin's bin dir reaches the Bash tool through the shell snapshot; when the snapshot
  fails (10 s), every Bash command of the session, its subagents and steps runs in a login shell without it, whatever
  the `CLAUDE*` variables. No variable list.

## 4. The findings files

Withdraw PR9-agents-1 (`k5-mc`, `k5-mcd`). PR9-agents-2 stands; `probe.py` adds `--strict-mcp-config` whenever user
settings are off. PR9-agents-3, PR9-session-1 and PR9-tools-1 are superseded by the mechanism. PR9-session-3: add
`k10-d1`/`d2`; its reminder claim rests on model quotes. PR9-tools-2: drop "byte-for-byte new_string". PR9-tools-3
is wrong on the typed path and the stray folder. `extra-probes-9-sizes.json` is empty, rightly.

## 5. Conduct

- **Not changed, nothing installed:** `settings.json` and `installed_plugins.json` (2026-11-25), no probe name in
  them or in `known_marketplaces.json`; no registration. `~/.claude/plans/` empty; no snapshot file left.
- **Written by the platform, reported by nobody:** the configuration file holds usage entries for `p9@inline`,
  `p9s@inline`, `p9t@inline`, `p9k@inline` and skills `p9:envdump`, `p9:fsk`, `p9:mark`, `p9k:fsk`, `p9k:fskm`
  (names counted, nothing printed). The three `round-9-session` trust entries are there, as reported.
- **Left, unreported:** `/tmp/p9round9-sessgp` (session); the tools projects' empty `memory/` folders; the
  agents group's share of `p9-inline`; more history entries than two (each pane's typed `/exit`).
- **Environment rule:** P9-2's four sessions and the P9-16 arms meant to inherit ran unstripped.
- **No token value** in any file (searched); no whole transcript or status line; e-mails are placeholders.
- **Before any commit, redact:** the home name in every tools hook log's slug, `tools/COMMANDS.md`,
  `agents/P9-1/host-worktree-check.txt`, `session/P9-2/p92a` and `p92b2` envelopes; the person's whole shell PATH
  (installed software) in `tools/P9-16/b-c0`, `b-san`, `b-c1b`; the per-user temporary folder in 112 agents
  records and `p92b2`; the kept `credential_expires_at` key in the tools envelopes; lines over 400 in the
  `p92b2` and `P9-4/w0` envelopes; delete `.agents-scratch-tmp` and `session/20/`.
- **The check left:** `$K`; 15 session folders `…round-9-check-2umfm8-projects-*` (their empty `memory/` removed);
  empty `~/.claude/plugins/data/p9k-inline/`; the usage entries above. No trust entry, nothing under `/tmp`.

## 6. For the session that cuts the units

1. **`spike-bounds`:** cut as planned (row 1 yes); the reader must not assume the worktree outlives a clean agent.
2. **`agents-analysis`, `agents-architect`:** as planned (row 2); nothing changes for `registers-spikes`,
   `spike-bounds`, `gate-plan`.
3. **`artifacts-rule`:** row 3 is no: `ED.result` gains the CRLF row and the quote-folding row (or answers
   `edit_unmeasured` for them); MultiEdit leaves 3.1, `e::examples` and the matchers; `file_path` is judged as the
   hook gives it; F7 is closed by these rows.
4. **`rules-secrets`:** as planned (row 4). **`status`:** as planned (row 7).
5. **`agents-product`, `agents-support`:** as planned (row 5): both spellings, quoted.
6. **`agents-analysis`:** as planned (row 6); `skills-tools` (3) writes no path.
7. **`rules-order`:** the Skill call fires nothing, so `not_typed` gains nothing; scheduled prompts and other
   sessions' messages stay unmeasured. A late hook lets the prompt run: RO-3 blocks K1.
8. **`doctor`:** D3 as planned (row 9; Linux and a true `npm install` open). D6 and M8 as planned (row 10, from the
   new legs).
9. **`origin-manifest`:** `ASCII_ONLY = False`; section 3 item 2 is not applied.
10. **`gate-wave`:** as planned. **`prelude` (3) / `schemas` stage 2:** the text of section 6; "none" stays null.
11. **P3's planning:** row 14 is no, so P3's design changes: `=0` is unset. `origin-manifest`'s `session-records`
    row ("non-empty") would report `=0` as off; its builder should test truthiness.
12. **`e2e-smoke`:** as planned (row 15). **E2:** rewrite E2RUN-2 to the snapshot mechanism; `probe.py` keeps the
    strip as hygiene, prepends `<plugin>/bin` to the session's PATH (`zp`), and its stand-in test asserts the strip
    alone.
13. Apply section 5's redactions before committing this folder.
