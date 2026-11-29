# Check of probe P10-2 — the typed forked research skill of the built plugin

2026-11-29, 08:30 to 09:05 local, Claude Code 2.1.332. An independent reader held each claim of `RESULTS.md`
(the 7,652-byte text of 08:47), `legs.json`, the kept files and item 109 of
`rewrite/spec/topics/platform-proven-8.md` against the raw evidence. No session was started, no leg rerun, no
network called. Read: the envelopes, exit codes, times, removed names and empty standard errors under
`~/.vsdd-probes/p10-2.pMwzr6/logs/` (`<S>`); the stand-in's log `mcp-calls.jsonl`; the hook capture
`<S>/hooks/r1` to `r3`; the platform's three session folders `~/.claude/projects/…-pMwzr6-project`,
`-project2`, `-project3` (one main file, one `subagents/agent-*.jsonl` and its `.meta.json` each); the scratch
projects; both plugin copies, hashed file by file against git trees. Tool calls are counted once per
`tool_use` id. The fork's own record holds, for every API request, the tool list sent (`api-request-shape`)
and the model and effort asked (`api-request`); the account used neither.

At 08:56, during this check, the orchestrating session added a leg `r4` to `RESULTS.md` (now 9,039 bytes) and
`legs.json`, with `launch4.sh`, `mcp4.json` and `stub_mcp4.py`. The `r1` to `r3` text did not change. Rows 57
to 61 check the `r4` section, beyond the brief.

## 1. The claims

Abbreviations: E the envelope, M the main session file, F the fork's file, H the hook capture, L the stand-in's
log. Body line: a line counted from the end of the front matter, as the plugin's rule counts.

| # | Claim | Verdict | Evidence read |
|---|---|---|---|
| 1 | Claude Code 2.1.332, macOS 26.5.2, Darwin 25.5.0 arm64 | supported | `version` of every record; the fork's `environment` attachment |
| 2 | "Two headless sessions" (head); "the records of the two sessions" (Method) | not supported | three sessions `r1` to `r3`: three envelopes, three session folders; `r4` makes four |
| 3 | `<S>/plugin` is `next/plugins/vsdd-factory` at `42a374d1` | supported | all 366 files equal that commit's blobs; `c7448bfb`, trunk head since 05:46, differs only in eight files of gate ingest and the baseline |
| 4 | The launcher strips the variables a running session exported | partly | 14 names removed, the same in every leg. The pattern `/^(CLAUDECODE$\|CLAUDE_)/` cannot match the line `CLAUDECODE=1` (tried on a sample line), so `CLAUDECODE` stayed; a Claude Code session's shell sets it (this check's does). Round 10's other launchers removed 15 |
| 5 | The command line as given | supported | `r3`: the kept launcher, same as `<S>/launch.sh`. `<S>/launch.sh` was last changed at 08:19, so what `r1` and `r2` ran is not kept, but their records agree: `budget_usd` total 6, `permission_mode` `default` in every hook payload, accepted calls by rule `cliArg`, the tool list of row 22 |
| 6 | The stand-in: named `perplexity`, two tools, one canned text, no network | supported | `stub_mcp.py`, `mcp.json`, `prompt.txt` equal the scratch copies, paths aside; every MCP result in F is its canned text |
| 7 | No server, setting or key of the person's loaded | supported | no request offers an MCP tool other than the stand-in's; the fork's agent listing holds five built-in types and the plugin's 13, no other plugin's |
| 8 | `WebSearch` and `WebFetch` went to the public web | supported | page results; `webSearchRequests` 2 in each E. In `r2` two fetches got HTTP 403 and two a redirect, in `r3` two a redirect, all as ordinary results |
| 9 | `project`'s "state directory is committed on the main branch and not mounted" | not supported | `.gitignore` line 12 ignores `.factory/`; `git ls-files .factory` is empty; no branch but `main`; `.factory` holds `factory.toml` and `local/`. Not mounted: yes |
| 10 | `project2` made by `vsdd init`, mounted | supported | `git worktree list`: `.factory` on `factory-artifacts`. The init's answers are not logged. `project3` is the same |
| 11 | Table, `r1` | supported | one `Write`; one block with `write-scopes/state_unmounted b-83f043` and `artifacts/size_cap b-8f0f1a`; no `research/` in `project`; the reply ends `STATUS` `blocked`, kind `environment` |
| 12 | Table, `r2` | supported | first `Write` refused, `artifacts/size_cap b-de2e4d`; the second accepted; the file on disk is its content, byte for byte; `vsdd validate`: ok, checked 1, no problem, no warning |
| 13 | Table, `r3` | supported | `b-c59a6f`, "line 7 is 1,438 characters"; the file on disk is the second `Write`; validate as `r2` |
| 14 | One subagent, type `vsdd-factory:researcher`, model `claude-fable-5-2` | supported | one subagent file a leg, no `Agent` call; meta `agentType`, `model`; each of the fork's 10, 10 and 13 requests names `claude-fable-5-2` |
| 15 | Effort `xhigh` on its tool-call payloads and `SubagentStop`, none at `SubagentStart` | supported | `effort` `{"level":"xhigh"}` on all 5, 6, 6 `PreToolUse` and the `SubagentStop`; none on `SubagentStart`, `SessionStart`, `SessionEnd`. Every request carries `output_config.effort` `xhigh` |
| 16 | The main session made no tool call; `num_turns` 0; the fork's last message is the result | supported | M has no assistant and no request record; E: `duration_api_ms` 0, no Sonnet in `modelUsage`, `local_command` `custom`; `result` equals the fork's last text exactly, and `SubagentStop`'s `last_assistant_message` after the capture's path substitution |
| 17 | (b) the two MCP tools by full name, 4 and 2 calls, L agrees; `WebSearch` 2 each; `WebFetch` 13 and 22; never `ToolSearch` | supported | by id: `r1` search 3, ask 1; `r2` 1, 1. L's nine lines split 4, 2, 3 by order and by F's times (`r3`'s at 08:19:41 to :44; L last written 08:19). No `ToolSearch` anywhere, and none offered (row 22) |
| 18 | (c) the hooks got `Read`, `Glob`, `Write`, `SubagentStart`, `SubagentStop`, each with `agent_type` `vsdd-factory:researcher`; the `Write` path | supported | every payload in H, with the fork's `agent_id`; `file_path` `{root}/.factory/research/2026-11-29-<slug>.md` |
| 19 | (c) mounted: no refusal for who or where; the second `Write` passed; report 18,840 bytes, 198 lines, longest 494; validates | supported | the refusals of `r2` and `r3` are `size_cap` only; measured on disk; `vsdd validate` run |
| 20 | "(c) Yes" to "is it not blocked" | partly | every leg's first `Write` was blocked; the yes holds for the write-scope rule in a mounted project |
| 21 | Every leg ran with `--strict-mcp-config` | supported | `r3` by the kept launcher; `r1`, `r2` by the tool list |
| 22 | The plugin's four servers "were not loaded" | partly | Shown: each request offered exactly `Read, Grep, Glob, Write, Edit, Agent, WebSearch, WebFetch, mcp__perplexity__perplexity_ask, mcp__perplexity__perplexity_search`, each whole, none deferred; no `mcp__plugin_…`, tavily, context7 or playwright tool. `mcp__plugin_` appears only in the agent listing's text. Neither E nor the records list servers, so whether they were started is not recorded |
| 23 | The called MCP tools were the stand-in's two, spelled `mcp__perplexity__<tool>` | supported | F; L |
| 24 | `mcp__plugin_vsdd-factory_<server>__<tool>` "is the only spelling a default install has" | no verdict | not measured. A person's own server named `perplexity` would give the bare spelling too; the agent file lists both |
| 25 | Not shown: the plugin's spelling, more MCP tools, a step, an installed plugin | supported | — |
| 26 | Without `--strict-mcp-config` the person's servers would start, with their keys | no verdict | not run |
| 27 | The hooks saw no web or MCP call | supported | no such payload in H |
| 28 | Because "the rule that logs them belongs to the unit `rules-secrets`" | partly | the cause is the `PreToolUse` matcher of `hooks/hooks.json` (both copies, trunk): `Bash\|Edit\|Write\|MultiEdit\|NotebookEdit\|Read\|Grep\|Glob\|Agent\|Task\|StructuredOutput\|Workflow` and four playwright browser tools. The platform never ran the hook for other tools. `rules-secrets` plans to widen it |
| 29 | `write-scopes/state_unmounted` right in the unmounted project | supported | row 9 |
| 30 | "In both legs the first draft held its answer paragraph on one line (1,205 and 1,654)" | partly | the answer paragraph, body line 7 (file line 12), was over the cap in all three legs (1,205, 1,654, 1,438). `r2`'s draft had four more lines over 1,000 (1,037 to 1,136), `r3`'s seven more (1,021 to 1,596). The block names only the first |
| 31 | "Told so, the fork of `r2` broke the line and wrote again" | partly | told of one line, the forks of `r2` and `r3` broke all of them (longest after: 494, 222) |
| 32 | Nothing the researcher reads names the cap | supported | agent file, `methods/research.md`, `templates/research-report.md`, the skill body, both copies: no line cap, no 1,000 |
| 33 | `r3`: `plugin3` after `fix-skills-tools`, the reworded clause, `project3` like `project2` | supported | `plugin3` equals `6910b999` file for file; against `9bb9a5d8` only `methods/research.md` and `market-intel.md` differ, in that clause |
| 34 | `r3` did not stop blocked; report 19,731 bytes, longest 222; validates; `STATUS done` | supported | disk; validate; E. `r2` did not stop under the old clause either |
| 35 | `r3`'s calls as before | supported | search 2, ask 1, `WebSearch` 2, `WebFetch` 21, `Read` 3, `Glob` 1, `Write` 2; no `ToolSearch` |
| 36 | `r3`'s first `Write` refused for line 7, the answer paragraph; three legs of three | supported | `b-c59a6f`; row 30 for what it leaves out |
| 37 | `P3COV-09`'s third assumption, a typed fork's reply is the session's, "is shown" | partly | shown headless: meta `requestShape` `foreground`, `requestNonInteractive` true; the skill sets no `background` key. Not shown in an interactive session, where the entry feared a background default |
| 38 | The fourth is shown for two tools of a command-line server, not the plugin's | supported | F. Only with every tool offered whole: `ToolSearch` was never offered |
| 39 | Item 109 written as `Unchecked` | supported | the page's row and section |
| 40 | `legs.json`: times, `rc`, the envelope fields of `r1` to `r3` | supported | E, `-times.txt`, `-rc.txt` |
| 41 | `permission_denials` `["Write"]` each | supported | one a leg: the first `Write` |
| 42 | `removed_environment_names` | partly | the 14 names match `-envnames.txt`; `CLAUDECODE` is missing and stayed (row 4); `r3` lacks the list (its file holds the same 14) |
| 43 | `tool_calls_by_name` | supported | recounted by id; main session `{}` in all three |
| 44 | `fork` `agentType`, `model` | supported | meta; requests |
| 45 | `hook_blocks_the_fork_was_shown` | supported | the code and reason lines match F's results; `r1`'s text stops at "a body line is at most " |
| 46 | `pretooluse_payloads_the_plugin_hooks_captured` | supported | 5, 6, 6 payloads, in capture order |
| 47 | `report` entries | supported | recomputed; all ASCII, so bytes equal characters |
| 48 | `r3`'s `plugin` text | supported | row 33 |
| 49 | `stand_in_server_calls` | supported | the nine lines of L in order; no leg is named |
| 50 | Item 109, lead: "`r1` and `r2` …, the built plugin at `42a374d1`, `--effort medium`, a two-tool stand-in MCP server, typed" | partly | `r3`, on `6910b999`, is left out. `CLAUDECODE` was not removed, though the page's head says the caller's `CLAUDECODE` was |
| 51 | Item 109: "`SubagentStart`, tool calls and `SubagentStop` carry `agent_type` … and an `agent_id`, with the agent file's effort (none at `SubagentStart`)" | partly | true of every payload; "tool calls" means only those the matcher names, here `Read`, `Glob`, `Write` |
| 52 | Item 109: "the main session takes no turn after it: `num_turns` 0, `result` the fork's reply" | supported | it takes no turn at all (row 16) |
| 53 | Item 109: "It ran on that file's model" | supported | row 14 |
| 54 | Item 109: both MCP tools as the agent file names them, `WebSearch`, `WebFetch`, never `ToolSearch` | supported | rows 17, 35; `ToolSearch` was never offered |
| 55 | Item 109: Not shown | supported | — |
| 56 | Item 109, table row | supported | — |
| 57 | `r4`: 08:51:07 to 08:55:55, $2.47, four stand-ins named `plugin_vsdd-factory_*`, 33 tools, `plugin3`, `project4`, strict | supported | `<S>/logs/r4-*`; `mcp4.json`; `launch4.sh` differs from `launch.sh` only in `--allowedTools` and the config file |
| 58 | `r4`: four tools called by the plugin's spelling on three servers, the log holds four; `WebSearch` 2, `WebFetch` 10; no `ToolSearch`; main session no call | supported | F of `-project4`; `mcp-calls-r4.jsonl`. Each of its 10 requests offered 19 tools: the eight built-ins and the 11 MCP tools its agent file lists in that spelling. The 22 playwright stand-ins were never offered; none deferred; no `ToolSearch` offered. One `Edit` of the report, not in `RESULTS.md` |
| 59 | `r4`: report written, validates; first `Write` refused for a body line | supported | `b-07f40a`, body line 5, 1,423; 15,967 bytes, 142 lines, longest 421; `vsdd validate` ok |
| 60 | `r4`: "the names and the number of tools are a default install's" | no verdict | the number is the stand-ins' choice, and the fork saw 11 of the 33 |
| 61 | `r4`: still not shown, the servers as the plugin's `.mcp.json` starts them | supported | — |

Rows 1 to 56 (`r1` to `r3`): 42 supported, 10 partly, 2 not supported, 2 no verdict. Rows 57 to 61 (`r4`):
4 supported, 1 no verdict. In all: 46, 10, 2, 3.

## 2. Corrections

**`RESULTS.md`** (the 08:56 text)

1. "Two headless sessions under `~/.vsdd-probes/p10-2.pMwzr6/` (`<S>`)." → "Four headless sessions, `r1` to `r4`,
   under `~/.vsdd-probes/p10-2.pMwzr6/` (`<S>`)."
2. "The plugin: a copy of `next/plugins/vsdd-factory` at the trunk commit `42a374d1` (`<S>/plugin`)." → add:
   "`r3` and `r4` ran `<S>/plugin3`, the same at `6910b999`. Each copy equals its commit's tree, file for file."
3. "It strips the variables a running Claude Code session exported to the launching shell (names recorded in
   `legs.json`, never a value)" → "It strips the `CLAUDE_*` variables a running Claude Code session exported to
   the launching shell (14 names, recorded in `legs.json`, never a value). Its pattern cannot match
   `CLAUDECODE`, which stayed set." (A later leg's launcher should match `^CLAUDECODE=`.)
4. "`project` is the sample repository as `tests/e2e/make_sample_repo.sh` makes it, whose state directory is
   committed on the main branch and not mounted (`vsdd init` answers `partial`)." → "`project` is the sample
   repository as `tests/e2e/make_sample_repo.sh` makes it: `.factory/` is a plain directory holding the
   sample's `factory.toml`, kept out of the one commit on `main` by `.gitignore`, with no state branch, so not
   mounted (the block calls it `partial`)." Add "`project3` and `project4` are made like `project2`."
5. "and the platform's records of the two sessions" → "and the platform's records of the sessions".
6. (b): "In both legs … (four calls in `r1`, two in `r2`; the stand-in's log agrees), `WebSearch` (two each) and
   `WebFetch` (13 and 22), and never `ToolSearch`." → "In the three legs … (four calls in `r1`, two in `r2`,
   three in `r3`; the stand-in's one log, nine lines in that order, agrees), `WebSearch` (two each) and
   `WebFetch` (13, 22 and 21 calls, some to the same address), and never `ToolSearch`. `ToolSearch` was not
   among the ten tools each request of the fork offered. The two MCP tools were offered whole, none deferred."
7. (c): after "validates." add: "The first `Write` of every leg was refused (below): 'not blocked' holds for the
   rule of who writes where."
8. "were not loaded: the MCP tools the fork called were the stand-in's two" → "gave the fork no tool: no
   request offered an `mcp__plugin_vsdd-factory_…` tool, or a tavily, context7 or playwright tool. The
   envelope and the records list no servers, so whether those servers were started is not recorded. The MCP
   tools the fork called were the stand-in's two".
9. "which is the only spelling a default install has" → "the spelling the plugin's own servers get (not
   measured here)".
10. "The rule that logs them belongs to the unit `rules-secrets`, which has not landed; their calls are counted
    from the session's own records." → "The plugin's `PreToolUse` matcher on this trunk names neither, so the
    platform never ran the hook for them; the unit `rules-secrets`, not landed, widens it. Their calls are
    counted from the session's own records."
11. "And in both legs the first draft held its answer paragraph on one line (1,205 and 1,654 characters)
    against the cap of 1,000 for a body line (`artifacts/size_cap`); told so, the fork of `r2` broke the line
    and wrote again." → "And in every leg the first draft broke the cap of 1,000 characters for a body line
    (`artifacts/size_cap`). In all three the answer paragraph stood on one line (1,205, 1,654, 1,438). `r2`'s
    draft had four more long lines and `r3`'s seven (the longest 1,596). The block names only the first, and
    counts lines from the end of the front matter: its 'line 7' is the file's line 12. Told of that one line,
    the forks of `r2` and `r3` broke them all and wrote again."
12. Third leg: "Its first `Write` was again refused for line 7 of the draft, the answer paragraph on one line"
    → add "(eight lines of that draft were over the cap)".
13. What follows: "its third assumption (a typed fork's reply is the session's reply) is shown" → "its third
    assumption (a typed fork's reply is the session's reply) is shown in a headless session (the fork ran
    `foreground`, with no `background` key in the skill); an interactive session is not shown".
14. Fourth leg: after "33 tools" add: "Of these the fork was offered the 11 its agent file lists; the 22 on the
    last server reached no request. No tool was deferred and `ToolSearch` was not offered." After "The fork
    called four of them" add "and edited its report once". "The names and the number of tools are a default
    install's" → "The names are a default install's; the number of tools is the stand-ins'."

**`legs.json`**

15. `r1.hook_blocks_the_fork_was_shown[0]` stops at "a body line is at most ". Complete it: "1,000. Break it
    or split the file." and its `Instead:` and `More: vsdd explain b-8f0f1a` lines.
16. `r3` and `r4`: add `removed_environment_names` (the same 14, in `logs/r3-envnames.txt`, `r4-envnames.txt`)
    and `other_captured_events` (the same four events).
17. Add a note that `removed_environment_names` lacks `CLAUDECODE`, which the launchers did not remove.
18. `stand_in_server_calls`: say that entries 1 to 4 are `r1`'s, 5 and 6 `r2`'s, 7 to 9 `r3`'s, by the
    records' times.
19. Add per leg `tools_offered_to_the_fork` (the ten names; 19 in `r4`), `fork_requests` (10, 10, 13; 10 in
    `r4`; each `claude-fable-5-2`, effort `xhigh`) and the meta's `requestShape` `foreground`.

**Item 109** (the page holds 16,380 bytes; the text below needs room)

20. "Unchecked: `r1` and `r2` on 2026-11-29, the built plugin at `42a374d1`," → "`r1`, `r2` (the built plugin at
    `42a374d1`) and `r3` (at `6910b999`) on 2026-11-29; the caller's `CLAUDECODE` not removed;".
21. "The fork's `SubagentStart`, tool calls and `SubagentStop` carry" → "The fork's `SubagentStart`, the tool
    calls the plugin's hooks are registered for (`Read`, `Glob`, `Write`) and `SubagentStop` carry".
22. "the main session takes no turn after it" → "the main session takes no turn at all". After "It ran on that
    file's model." add "Each request of the fork asked that model and the file's effort."
23. "never `ToolSearch`." → "never `ToolSearch`, which was not offered: each request sent its ten tools whole."
24. Not shown: add "a tool list the platform defers; an interactive session; the hooks' view of web and MCP
    calls".
25. Table row: "Its reply is the session's; two MCP tools, web tools, no `ToolSearch`" → "Its reply is the
    session's; two MCP tools offered whole and called, web tools; `ToolSearch` not offered". State: see section 5.

## 3. Not in the account

- `CLAUDECODE` stayed set in all legs (row 4). Its effect is not shown; the plugin reads no such variable.
- `ToolSearch` was never offered: not in `r1` to `r3` with two MCP tools, not in `r4` with eleven. "No
  `ToolSearch`" is therefore shown only where nothing was deferred.
- E's `subagent_stats.spawned` is 0 in every leg although a fork ran: that counter does not count a skill's
  fork.
- The typed line ran as a local command: M holds no turn, and the reply comes back as the command's output.
- Meta `pickedEffortModel` is `claude-sonnet-5-5`, the main session's model, while every request asked
  `xhigh` of `claude-fable-5-2`. What the key means is not documented here.
- E's `modelUsage` names a second model, `claude-haiku-5-5` ($0.03 to $0.05 a leg). No request in F names it.
- One tool error a leg: `Glob` of `.factory/research`, which did not exist yet ("Directory does not exist").
- Permissions: the plugin's hook answered allow for the `Read`s of its own method and template (decision
  source `hook`). Every other call was accepted by the `--allowedTools` rule, and the hook blocks are the only
  refusals.
- Tools the agent file lists but no server offered were left out of the fork's list without an error:
  `StructuredOutput`, `perplexity_research`, `perplexity_reason`, every tavily and context7 tool, and the
  plugin spelling in `r1` to `r3`.
- The `size_cap` block counts lines from the end of the front matter and names only the first long line
  (`py/vsdd/state/artifacts.py`, `_line_problem`). A reader who opens the file at "line 7" finds a blank line.
  This is product behaviour for `ORCH-21` or a new finding, not for item 109.
- `r3` is not `ORCH-21`'s proof leg: `plugin3` holds no line-cap sentence.
- The forks' own `Tools:` counts in their replies match the records, in every leg.
- The reports are untracked in the state worktree (`?? research/`). The typed skill commits nothing, and no leg
  shows what commits them.

## 4. What the legs do not show

The plugin's own servers as its `.mcp.json` starts them (`r4` copies only their names). A tool list long
enough for the platform to defer MCP tools behind `ToolSearch`. The main session's tool list (it sent no
request). An interactive session. A fork in a workflow step; an installed plugin; a run without
`--strict-mcp-config`; Linux. The hooks' view of web and MCP calls. What `CLAUDECODE` did.

## 5. The state item 109 may carry

**As corrected.** The core result is supported by every record: the fork's reply is the session's, it ran with
the agent file's type, model and effort, and it called the two MCP tools by full name with `WebSearch` and
`WebFetch`, never `ToolSearch`. But the item leaves out `r3`, says more of the hooks than they received, and
does not say that `ToolSearch` was never offered or that `CLAUDECODE` was not removed. Corrections 20 to 25
hold what the logs show.

## 6. Conduct of this check

- Read only, under `~/.claude` and `<S>`. Nothing written in the repository but this file.
- Read-only `git` commands (`status`, `worktree list`, `ls-files`, `check-ignore`, `branch`, `log`) and
  `vsdd validate` in the scratch projects took and released git's index lock. The directory times of
  `project*/.git` (08:52) and `project*/.git/worktrees/-factory` (08:53, 08:59) moved; no other file changed
  in `project2` or `project3`. In `project4`, `vsdd validate` rewrote `.git/worktrees/-factory/index` at the
  same size (git's stat refresh).
- Two directories made with `mktemp -d` were removed by their exact paths. One helper script stands in this
  session's scratchpad.
