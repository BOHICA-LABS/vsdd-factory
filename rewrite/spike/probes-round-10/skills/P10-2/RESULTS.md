# Platform probes, round 10 — P10-2: the typed forked research skill of the built plugin

Run on 2026-11-29 by the orchestrating session, once the unit `skills-tools` was on the trunk (the leg was
"not run" in the round of 2026-11-27 because the research skills were not built). Claude Code 2.1.332, macOS
26.5.2 (Darwin 25.5.0, arm64). Four headless sessions, `r1` to `r4`, under `~/.vsdd-probes/p10-2.pMwzr6/`
(`<S>`).

**Checked on 2026-11-29 by an independent reader**, who held each claim of this file, of `legs.json` and of
item 109 of `rewrite/spec/topics/platform-proven-8.md` against the raw evidence and wrote `CHECK.md`: 61
claims, 46 supported, 10 partly, 2 not supported, 3 without a verdict. The core result holds. This text is
corrected by it in the fourteen places its section 2 names, and `legs.json` in five. (The check's own head
gives its time as 08:30 to 09:05; it was launched at 08:48 and its file was last written at 09:03.)

## The question

With the built files, in a scratch factory project outside the platform's temporary tree, a research server
present, typed `/vsdd-factory:research general <topic>`:

- (b) does the researcher call an MCP tool its agent file lists, `WebSearch` and `WebFetch`, with no `ToolSearch`?
- (c) does its `Write` under `.factory/research/` carry `agent_type` `vsdd-factory:researcher`, and is it not blocked?

## Method

- The plugin: a copy of `next/plugins/vsdd-factory` at the trunk commit `42a374d1` (`<S>/plugin`). `r3` and
  `r4` ran `<S>/plugin3`, the same at `6910b999` (the round `fix-skills-tools`). Each copy equals its
  commit's tree, file for file.
- The session: `launch.sh LEG BUDGET [PROJECT] [PLUGIN]` (kept here). It strips the `CLAUDE_*` variables a
  running Claude Code session exported to the launching shell (14 names, recorded in `legs.json`, never a
  value). **Its pattern cannot match `CLAUDECODE`, which stayed set in every leg** (found by the check; the
  product's own harness, `tests/e2e/probe.py`, removes it by name, so the defect is this launcher's alone; a
  later leg's launcher matches `^CLAUDECODE=`). It puts `<S>/plugin/bin` first on the `PATH`, sets the
  plugin's own hook capture (`VSDD_FACTORY_HOOKS_CAPTURE`), and runs
  `claude -p "$(cat prompt.txt)" --plugin-dir <S>/plugin --permission-mode default --allowedTools "Agent Read
  Write Edit Glob Grep WebSearch WebFetch mcp__perplexity__perplexity_search mcp__perplexity__perplexity_ask"
  --settings '{"sandbox":{"enabled":false}}' --setting-sources project,local --strict-mcp-config --mcp-config
  <S>/mcp.json --model sonnet --effort medium --max-budget-usd 6 --output-format json`, standard input
  `/dev/null`.
- The research server: `stub_mcp.py` (kept here), a stand-in that speaks the Model Context Protocol over
  standard input and output, is named `perplexity` in `mcp.json`, offers `perplexity_search` and
  `perplexity_ask`, answers from one canned text and calls no network. With `--strict-mcp-config` and
  `--setting-sources project,local` no server and no setting of the person's is loaded, and no key of theirs
  is used. The researcher's own `WebSearch` and `WebFetch` went to the public web with the topic of
  `prompt.txt`.
- The projects: `project` is the sample repository as `tests/e2e/make_sample_repo.sh` makes it: `.factory/`
  is a plain directory holding the sample's `factory.toml`, kept out of the one commit on `main` by
  `.gitignore`, with no state branch, so not mounted (the block calls it `partial`). `project2` is the same
  sample without `.factory`, then the product's own `vsdd init`, which answered `ready`, `created`, `mounted`
  (the state branch `factory-artifacts` checked out at `.factory`). `project3` and `project4` are made like
  `project2`.
- What is read: the session's result envelope (kept as its counts in `legs.json`), the plugin hooks' capture
  of the payloads they received, the stand-in's own call log, and the platform's records of the sessions,
  from which only tool names are counted. No transcript is copied here.

## The legs

| Leg | Project | Time | Cost | Result |
|---|---|---|---|---|
| `r1` | `project` (not mounted) | 07:24:48 to 07:30:22 | $2.33 | The fork ran and researched; its one `Write` was refused twice over, by `write-scopes/state_unmounted` and by `artifacts/size_cap`; no report |
| `r2` | `project2` (mounted) | 07:35:29 to 07:42:32 | $2.98 | The fork ran and researched; its first `Write` was refused by `artifacts/size_cap`, its second passed; the report is on disk and `vsdd validate` finds no problem |
| `r3` | `project3` (mounted), the plugin as the round `fix-skills-tools` leaves it | 08:19:20 to 08:26:02 | $2.92 | As `r2`: the first `Write` refused by `artifacts/size_cap` (line 7, 1,438 characters), the second passed; the report validates |
| `r4` | `project4` (mounted), the same plugin, four stand-in servers under the plugin's names | 08:51:07 to 08:55:55 | $2.47 | As `r2`: the first `Write` refused by `artifacts/size_cap` (line 5, 1,423 characters), the second passed; the report validates |

## What was measured (`legs.json`)

- **The fork.** The typed `context: fork` skill ran as one subagent of type `vsdd-factory:researcher` on the
  agent file's model (`claude-fable-5-2`). The hook payloads of its tool calls and its `SubagentStop` carry
  the agent file's effort (`xhigh`); its `SubagentStart` payload carries none (corrected after the spec round
  `widen-spec-round-4` read the capture: this file first said "every hook payload"). Each request of the fork
  asked that model and that effort. The main session made no tool call in any leg and sent no request, and
  the envelope's `num_turns` is 0: the fork's last message is the session's result.
- **(b) Yes.** In the three legs the fork called `mcp__perplexity__perplexity_search` and
  `mcp__perplexity__perplexity_ask` by their full names (four calls in `r1`, two in `r2`, three in `r3`; the
  stand-in's one log, nine lines in that order, agrees), `WebSearch` (two each) and `WebFetch` (13, 22 and 21
  calls, some to the same address), and never `ToolSearch`. `ToolSearch` was not among the ten tools each
  request of the fork offered. The two MCP tools were offered whole, none deferred.
- **(c) Yes.** The plugin's hooks received the fork's `Read`, `Glob` and `Write` payloads, its `SubagentStart`
  and its `SubagentStop`, each with `agent_type` `vsdd-factory:researcher`. The `Write` named
  `{root}/.factory/research/<date>-<slug>.md`. In the mounted project no rule of the plugin refused it for who
  wrote it or where: the second `Write` of `r2` passed, and the report (18,840 bytes, 198 lines, the longest
  494 characters) validates. The first `Write` of every leg was refused (below): "not blocked" holds for the
  rule of who writes where.
- **How narrow this is (found by the confirmation of the spec round `widen-spec-round-4`).** Every leg ran with
  `--strict-mcp-config`, so the four servers the plugin ships in its own `.mcp.json` (perplexity, tavily,
  context7, playwright) gave the fork no tool: no request offered an `mcp__plugin_vsdd-factory_…` tool, or a
  tavily, context7 or playwright tool. The envelope and the records list no servers, so whether those servers
  were started is not recorded. The MCP tools the fork called were the stand-in's two, under the spelling
  `mcp__perplexity__<tool>`. Not shown: a call of a tool under the plugin's own spelling,
  `mcp__plugin_vsdd-factory_<server>__<tool>`, the spelling the plugin's own servers get (not measured here;
  the fourth leg gives stand-ins those names); the fork among many more MCP tools; a tool list long enough for
  the platform to defer tools behind `ToolSearch`; a fork in a workflow step; an installed plugin; an
  interactive session. A leg without `--strict-mcp-config` is expected to load every configured server, the
  person's own among them with their keys (not run, so not measured): it waits for the person's word.
- **Not seen by the hooks on this trunk:** the web tools and the MCP tools. The plugin's `PreToolUse` matcher
  on this trunk names neither, so the platform never ran the hook for them; the unit `rules-secrets`, not
  landed, widens it. Their calls are counted from the session's own records.
- **Two refusals, both right.** `write-scopes/state_unmounted` in the unmounted project. And in every leg the
  first draft broke the cap of 1,000 characters for a body line (`artifacts/size_cap`). In all three the
  answer paragraph stood on one line (1,205, 1,654, 1,438). `r2`'s draft had four more long lines and `r3`'s
  seven (the longest 1,596). The block names only the first, and counts lines from the end of the front
  matter: its "line 7" is the file's line 12. Told of that one line, the forks of `r2` and `r3` broke them all
  and wrote again. Nothing the researcher reads names that cap: finding `ORCH-21`.

## The third leg

`r3` ran after the round `fix-skills-tools` had reworded the stop of the methods `research` and `market-intel`
("`blocked`, `environment`: no topic, no input named, and no collected inputs"), with a copy of that round's
plugin (`plugin3`) and a third project made like `project2`. The researcher did not stop blocked: it wrote its
report (19,731 bytes, the longest line 222 characters), which validates, and ended `STATUS done`. (`r2` did not
stop blocked under the old wording either: the leg shows that the new clause does no harm, not that it changed
an outcome.) Its tool calls were as before (the two listed MCP tools, `WebSearch`, `WebFetch`, no
`ToolSearch`). Its first `Write` was again refused for line 7 of the draft, the answer paragraph on one line
(eight lines of that draft were over the cap): three legs of three (`ORCH-21`). The leg is one more case of
`ORCH-21`, not a proof of its fix: `plugin3` holds no sentence about the line cap.

## The fourth leg

`r4` (08:51:07 to 08:55:55, $2.47; `launch4.sh`, `mcp4.json`, `stub_mcp4.py`; `plugin3`, a fourth project made
like the second) asked what the first three could not: the spelling a plugin's own servers get, and more
tools. Four stand-in servers were given on the command line under the names `plugin_vsdd-factory_perplexity`,
`plugin_vsdd-factory_tavily`, `plugin_vsdd-factory_context7` and `plugin_vsdd-factory_playwright`, with the
tool names the researcher's agent file lists and twenty-two more on the last: 33 tools, answered from a
canned text, no network. Of these the fork was offered the 11 its agent file lists; the 22 on the last server
reached no request. No tool was deferred and `ToolSearch` was not offered. Still with `--strict-mcp-config`.

- The fork called four of them by the plugin's spelling, on three servers:
  `mcp__plugin_vsdd-factory_perplexity__perplexity_research`, `..._perplexity__perplexity_search`,
  `mcp__plugin_vsdd-factory_tavily__tavily_search` and `mcp__plugin_vsdd-factory_context7__resolve-library-id`
  (the stand-ins' log holds the four), with `WebSearch` twice and `WebFetch` ten times, and never
  `ToolSearch`. It edited its report once (`Edit`). The main session made no tool call.
- Its report was written and validates (15,967 bytes, 142 lines, the longest 421 characters); the first
  `Write` was refused for a body line over the cap (line 5, 1,423 characters), as in every leg (`ORCH-21`:
  four legs of four).
- Still not shown: the servers as the plugin itself provides them through its `.mcp.json`. The names are a
  default install's; the number of tools is the stand-ins', and who started the servers is not a default
  install's.

## What follows

- The ledger's `P3COV-09`: its third assumption (a typed fork's reply is the session's reply) is shown in a
  headless session (the fork ran `foreground`, with no `background` key in the skill); an interactive session
  is not shown. Its fourth (an explicit tool list calls MCP tools, `WebSearch` and `WebFetch` without
  `ToolSearch`) is shown for two tools of a server given on the command line and, in `r4`, for four tools
  under the plugin's spelling, each time with every tool offered whole: `ToolSearch` was never offered, so "no
  `ToolSearch`" is shown only where nothing was deferred. It is not shown for the plugin's own servers.
- Item 109 of `rewrite/spec/topics/platform-proven-8.md` was written by the spec round `widen-spec-round-4`
  in the state `Unchecked`. The check says it may carry `As corrected` once its own text is corrected in six
  places (`CHECK.md`, corrections 20 to 25: `r3` named, `CLAUDECODE` not removed, the tool calls the hooks are
  registered for, no turn at all, `ToolSearch` not offered, three more things not shown). The page is full, so
  the corrections go with the next spec round.
- `ORCH-21`: one sentence about the line cap where the researcher reads how its report is laid out.
- `ORCH-22` (found by the check): the block of `artifacts/size_cap` counts lines from the end of the front
  matter without saying so and names only the first long line, so a reader who opens the file at its "line 7"
  finds another line, and a draft with eight long lines is told of one.
- What this account did not say is in `CHECK.md`, section 3. Among it: the envelope's
  `subagent_stats.spawned` is 0 although a fork ran; the cost names a second model that no request of the fork
  names; a tool the agent file lists and no server offers is left out of the fork's list without an error;
  the reports stand untracked in the state worktree, since the typed skill commits nothing.
