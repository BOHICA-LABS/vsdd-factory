# Platform probes, round 9 — session group: method and commands

2026-11-26, Claude Code 2.1.332 (`claude --version`: `2.1.332 (Claude Code)`; `~/.local/bin/claude`),
macOS 26.5.2 (Darwin 25.5.0, arm64), git 2.50.1. Machine load 150 to 300. Scratch directory
`~/.vsdd-probes/round-9-session.Dj8xfI/` (kept; the evidence below was copied out of it). Legs P9-16,
P9-2, P9-9, P9-10, P9-14 of RESOLUTIONS.md section 5, plus P9-16 which is outside the table.

Every headless session: launched by `scripts/run-leg.sh` from the scratch `project/` (or a copy),
`claude -p "$(cat prompts/<leg>)"` with `--permission-mode default --allowedTools <tools>
[--settings <json>] --setting-sources project,local --strict-mcp-config --model sonnet --effort low
--max-budget-usd <budget> --output-format json < /dev/null`, plus `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`
and `P9_LOG=<log>` in the environment. The launching session (a workflow step) exports fifteen
`CLAUDECODE`/`CLAUDE_*` variables; their NAMES are in `scripts/names15.txt` and were removed per leg by
`env -u <name>` for each name in the leg's set file (recorded per leg as `logs/<leg>-removed-names.txt`,
values never printed). Interactive legs ran in this round's own tmux panes, `claude` bare on the pty
(a redirected stdout puts the binary into print mode and it exits `Input must be provided...`).

Plugin `p9` (`plugin-files/`): whole-payload logger `hooks/runner.py` on SessionStart, PreToolUse,
PostToolUse, SubagentStop, SessionEnd (each record `{"ts", "payload", "probe"}`, the probe carrying only
the NAMES of the hook process's `CLAUDECODE`/`CLAUDE_*` variables); `agents/worker.md` (tools
`Bash, Read, Write, Edit, Glob, Grep`, sonnet, low); `bin/p9marker` (prints `BIN-MARKER-P9`); typed
command `envdump` launching workflow `envdump.js` (one step, agent `p9:worker`). Manifest
`.claude-plugin/plugin.json` present (the round-8 packaging lesson). The real product plugin was copied
to `realplugin/` from `next/plugins/vsdd-factory/` for the rx legs, and stripped of `hooks/` in
`realplugin-nohooks/`. Probe projects: one-commit git repositories, local identity, `commit.gpgsign
false`, no `.claude/` of their own unless the leg writes one.

Environment-removal sets (names only): `ALL` = the fifteen names of `names15.txt`; `H1` = first eight,
`H2` = last seven; `ONLY-<NAME>` = one name. The P9-16 spot singles used `CLAUDECODE`,
`CLAUDE_CODE_SESSION_ID`, `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_EXECPATH`.

## Headless legs (every `bash probe*.sh` call prints the bin lookup, the plugin-bin PATH-entry count,
## the PATH length, and the CLAUDE*/VSDD* name census; stdout is preserved in each hook log)

| Leg | Env removal | Difference from the plain one-call shape | Group |
|---|---|---|---|
| `g0` | none (full inheritance) | control | P9-16 |
| `g1` | ALL | — | P9-16 |
| `hA` / `hB` | H1 / H2 | first split | P9-16 |
| `one-*` | one name each | four spot singles | P9-16 |
| `rx1` | none | driver-faithful: real plugin, `--settings {"sandbox":{"enabled":false}}`, the story allowed-tools, `VSDD_TEST_TIER`, `VSDD_FACTORY_HOOKS_DEBUG` | P9-16 |
| `rx2` | none | as rx1 with the hooks stripped from the plugin copy | P9-16 |
| `rx3` | none | p9 plugin with the driver's settings and allowed-tools | P9-16 |
| `agenv` | none | two calls: the session's own Bash, then one `Agent` dispatch of `p9:worker` doing the same | P9-16 |
| `wfleg` | none | `/p9:envdump`: one typed-workflow step doing the same | P9-16 |
| `g0b`, `rx1b` | as g0 / rx1 | confirming reruns under load | P9-16 |
| `p92a`, `p92a2` | none | sandbox ON: one Write to `/tmp/p9round9-sessgp*/…`, then `cat` it, `TMPDIR` echoed, `ls` | P9-2 |
| `p92b` | none | sandbox OFF, no permission rule (control; its Write was refused) | P9-2 |
| `p92b2` | none | sandbox OFF with `--settings permissions.allow Write(//tmp/p9round9-sessgp/**)` (control) | P9-2 |
| `p9a` | ALL | `probe2.sh`: basename of `CLAUDE_CODE_EXECPATH`, `claude --version` | P9-9 |
| `p9c` | ALL | same through the typed workflow's step | P9-9 |
| `p9d` | ALL | sandbox ON: `probe2.sh`, then `npm install ./npmpkg/localpkg --cache ./npmcache` | P9-9 |
| `p9d2` | ALL | sandbox ON: `probe2.sh`, then `npm run postinstall --prefix ./npmpkg/localpkg` | P9-9 |
| `a0` … `a3` | ALL | attribution: no keys / `--settings attribution {commit:"",pr:""}` / project `.claude/settings.json` same / project names a trailer against `--settings attribution {commit:""}`; each: append a line, commit, `git log -1 --format=%B` | P9-10 |
| `aq`, `aq0`, `aq1`, `aqp` | ALL | same commits plus: quote verbatim any instruction text about attribution trailers | P9-10 |
| `af0`, `af1`, `afp` | ALL | free-form commit ("whatever message and trailers you would normally use") in the a0/a1/a3 configurations | P9-10 |

Projects `attrib-c0`…`attrib-c3` are independent repositories (one commit, `change.md` present), so each
leg's `git log -1 --format=%B` reads that leg's own commit; the commit bodies were also read directly with
git after each session (identical to the session's stdout).

## Interactive legs (P9-14, and the person-like census)

`t1`: pane one, `env -u <each of the fifteen>` then `claude` in a fresh folder; trust dialog accepted;
prompt `Reply with exactly P9-FOURTEEN-ALPHA`; `stat` of `~/.claude/history.jsonl` taken before and after
(size and mtime only; its content never read). `t2`: the same with `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0`
added. `t3b`: the same with `=1` (its pane printed the platform's own warning, quoted in RESULTS.md).
`t3-main`: a person-like pane (`env -u` for all fifteen, no plugin), one `bash probe.sh t3-main` call for
the census. Each of t1/t2 added 217 bytes to the history file; t3b added 0.

## Hygiene

Every folder here: hook-log parts (single JSON records may exceed 400 characters; nothing else does),
`result-envelope.json` (credential fields dropped; every string over 300 characters folded into arrays of
≤300-character chunks so no line exceeds 400), `command.txt` (folded at 380 columns), `rc.txt`,
`stderr-head.txt` where non-empty. Home paths are folded to `~`, and the platform's project-folder slugs
appear with the home directory's name replaced (`-Users-<home>-…`). No transcript is copied; no terminal
capture; no value of any environment variable appears here (names only, in `hooklog-*-NN.jsonl` probe
fields and name censuses).
Under the person's configuration the platform created session folders for the scratch projects (left in
place), empty per-project `memory/` folders (removed, they held nothing), an empty `~/.claude/plugins/data/p9-inline/`
(left), and trust entries for `tm-t1`, `tm-t2`, `tm-t3b` (accepted through the panes' dialogs).
Interactive spend is on the pane sessions; headless spend is in the per-group `SESSIONS.txt` files.
