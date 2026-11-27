# Unit plan: `skills-tools` (wave 3, package K3b)

Brief `SP/packages/K3b.md`. Spec: `SP/skills/{research,retro,observe,export-pdf}.md`, with
`SP/topics/skill-file.md`, `SP/agents/researcher.md`, `SP/commands/{obs,export-pdf,retire}.md`.
**Base:** trunk `8e1bbf81`; it holds no skill. **Planned against
promises, not code** (none is on the trunk): `agents-analysis` (`AA`), `observe` (`OB`), `export`
(`EX`), `gate-guard`, `walls-read`, `lint`; against code for the rest (section 4).

Paths as `../ORDER.md`; also `K` = `P/skills`, `L` = `T/lint`, `SP` = `rewrite/spec`, `AF` =
`L/test_agent_files.py`, `CORPUS` = `TH/cases/ordinary-commands.toml`; `AA`, `OB`, `EX` =
`../wave-2/agents-analysis.md`, `../wave-1/observe.md`, `../wave-1/export.md`; `PP7` =
`SP/topics/platform-proven-7.md`; `RS` = `RESOLUTIONS-skills.md` of this directory.

## 1. Scope

**1.1 Built by this unit.** Four `SKILL.md` files: two forked (`research`, `retro`: the body is the task
of a forked `researcher`) and two that instruct the main session (`observe`, `export-pdf`: which `vsdd`
command to run, what to relay). Their tests, seventeen corpus entries, four spec files. No product code.

**1.2 Already there.** The four roster rows (`person`) and `skill_file_lines = 150`;
`U/test_frontmatter.py::test_plugin_frontmatter_agrees`, which will parse the four files; `vsdd
retire`; in `CORPUS` the `obs` and `export pdf` forms without `--json`.

**1.3 Left out, and to whom.** The forked-skill leg of platform item 10 (`P3COV-09` part 4): B8, by
probe Q1; meanwhile the fork, its fallback written into the spec. Deleting a superseded report without
the person's word: Q2; meanwhile M1 (c3). L-SKILL, L-XREF, L-DEAD and L-METHOD's reach as general
checks: `lint`, `lint-close`; meanwhile s1, s3, s4. `vsdd obs up --adopt`: the person's (`gate-guard`,
`person_only`); observe's step 7 (s6).

**1.4 Ordinary use.**

| # | Must work | Test |
|---|---|---|
| W1 | `/vsdd-factory:research <kind> <topic>`: the task names method and topic; the fork's report `Write` passes | s2, s3, h1 |
| W2 | M1, run as printed: `vsdd retire '<path>'` deletes a research report | c3, s5 |
| W3 | `/vsdd-factory:retro [scope]`: the researcher may read every place the task names | s2, s7, h1 |
| W4 | `/vsdd-factory:observe <word>`: each block line is registered, passes the whole registry as the main session, and answers the keys the body relays | s4, s5, c1 |
| W5 | `/vsdd-factory:export-pdf <file.md> [--css path]`, a path with a space, `é`, `[v1]*`; `--out`, `--replace` | s4, s5, c2 |
| W6 | Export's first use: the refusal, its set-up command, then the same command works | c2 |
| | **Must be refused** | |
| B1 | A file of the unit outside the frame of 3.1: another key, no `disable-model-invocation: true` | s1 |
| B2 | A block line that is a person-only form (`vsdd obs up --adopt`) | s6 |
| B3 | A file of the unit naming the `Workflow` tool or a roster workflow | s6 |
| B4 | The fork reads a run record, searches from above `.factory`, or writes outside `research` | h1 |
| B5 | `vsdd retire` on a path outside `deferred` and `research` | c3 |

**The corpus.** The unit reads no shell text; it adds the commands its files lead to (section 2).

## 2. Files

**New.** `K/{research,retro,observe,export-pdf}/SKILL.md` (3.1 to 3.5), each the only file of its folder.
`L/test_skills_tools_files.py` (s1 to s8; each check is a function returning `list[str]`).
`TH/test_skills_tools_calls.py` (h1). `U/test_skills_tools_commands.py` (c1 to c3).
`X/test_skills_authoring__skills_tools.py` (x1).

**Extended.** `CORPUS` (additive): seventeen entries appended, `skills-tools-1` to `-17`, `caller = ""`,
`where = "root"`, none changed. 1 to 12: the observe block's lines (3.4) in order, `<path>` as `{root}`.
13 to 15: the export block's lines (3.5) with `docs/report.md`, `docs/house.css`, `build/r.pdf`. 16:
`vsdd retire '.factory/research/2026-11-01-old-report.md'`. In all, the single quotes stay (F-e).
17: `npx -y playwright@1.65.1 install --no-remove --only-shell chromium` (`EX` 3.4; c2 ties it). An
entry the base blocks is reported with the rule's tag, not added. No existing test changes.

**Generated, story-path code:** none.

**Spec files.**
- `SP/skills/research.md`. The body block becomes 3.2's. (a) "and the main session runs `vsdd retire
<path>` for each" becomes "and the command that deletes one, `vsdd retire <path>`: a typed forked
skill gives the main session no turn ([[topic:platform-proven-7]], item 89), so the person asks
for the deletion or runs the command." (b) "its result carries `sources_count` and
`tools_used`, so the workflow can refuse a report with no sources" becomes "its `summary` names the
count of sources and the tools used" (AA-3). (c) Added: "The first word is the kind: `domain`,
`general` or `market`; any other is part of the topic, read as `general`. Outside the root of a
factory project the skill writes nothing and says so. If a forked researcher cannot call the
research tools its list names, this skill and `retro` take the fallback of [[doc:platform]] items
11 and 32: the main session dispatches the researcher."
- `SP/skills/retro.md`. (a), and: "An empty argument means the last run. The task names the records
that hold the facts: the cycles, the spike ledger, the event log, earlier retrospectives. Run
records are closed to every caller ([[table:walls]]), so a run's cost is reported as inconclusive."
- `SP/skills/observe.md`. Added: "The first word is one of the ten of [[command:obs]]; none means
`status`. `reset`, `telemetry --off` and `telemetry --replace` run only on the person's word; `vsdd
obs up --adopt` is the person's alone."
- `SP/skills/export-pdf.md`. Added: "`--out` and `--replace` are passed on when typed. The skill runs
the set-up command a first use names, and adds `--replace` after a refusal, only on the person's
word."

**Not touched.** `K/.gitkeep`, the other skill folders, `P/agents/`, `P/methods/`, `L/roster.toml`,
`AF`, `V/policy/`, `tools/`, every other spec file (section 6).

**Test support.** h1: `TH/rule_projects.story_project`, `TH/runner_helpers`. c3: `project`, `launch` of
`U/test_registers_ideas_support.py` (a root with a space and `é`). c1, c2: `docker_double`, `tool_dir`
of `U/test_observe_support.py`; `doubles`, `launcher_env` of `U/test_export_support.py`, as built (an
absent helper is returned). No tracked fixture.

## 3. Interfaces this unit provides

**3.1 The frame.** The frame is `RS` section 2, rules F-a to F-i (WG3-skills-1): one text for the twelve skill files
of `skills-control`, `skills-authoring` and `skills-tools`, read as part of this plan, its quoted
sentences held word for word.

Of this unit. `research`'s `description` is the skeleton's, `Research a topic with cited sources and
save a dated report.`; `retro`'s is double quoted. A fork's body is its task: no block, no closing
section. `observe` and `export-pdf` hold one `sh` block each and no `text` line.

**3.2 `research`: the body,** six lines; quoted text is exact.

1. ``Method: `research` (`methods/research.md`), or `market-intel` (`methods/market-intel.md`) when the first word is `market`; your Method section gives the plugin directory.``
2. `Topic: $ARGUMENTS`
3. "Read `.factory/factory.toml` in your working directory first. If it is not there, write nothing and
reply only:" **M2** `blocked: this is not the root of a factory project. Run /vsdd-factory:setup, or
start Claude Code in the project's root.`
4. "The first word of the topic line is the kind of report: `domain`, `general` (your method's
`technical`) or `market`. Any other first word belongs to the topic, and the kind is `general`. No
topic: write nothing and reply only:" **M3** `blocked: no topic. The command is
/vsdd-factory:research <domain or general or market> <topic>.`
5. "Read your method's file and follow it. You were given no result schema and no earlier report: your
method says what to do then. Write the report to the research directory, and end your reply as
your Result section says when no schema was given, with a summary of at most five lines."
6. "If the `SUPERSEDED` list is not empty, make this the last line of your reply, word for word:"
**M1** `To delete a report this one replaces, ask for it in this session or run in a terminal:
vsdd retire '<path>'`

**3.3 `retro`: the body.** Line 1: ``Method: `retrospective` (`methods/retrospective.md`); your Method
section gives the plugin directory.`` Line 2: `Scope: $ARGUMENTS`. Line 3 of 3.2. Then:

- "The scope is `last run`, `wave <N>` or `release`; an empty scope line means the last run."
- "No facts were collected for this task, and run records are closed to every agent. Take the facts
from these places under `.factory/`, searching inside each and never above it:", then exactly four:
`cycles/` ("the cycle, closure and decision records: stages, gate rounds, review verdicts");
`spikes/` ("the spike ledger"); `local/events/` ("the event log, one `.jsonl` file a day: agent
starts and stops, rule blocks, steps"); `research/` ("earlier retrospectives"). "A missing or empty
place is not a stop. What these do not show, the run's cost among it, goes under `Inconclusive:`."
- Line 5 of 3.2, the report's kind `retrospective`. "List each proposal: its line, and under it the
command that adopts it, `/vsdd-factory:author conventions <line>` or `/vsdd-factory:author
review-rules <line>`." Line 6 of 3.2.

**3.4 `observe`: the body.** `Arguments: $ARGUMENTS`. "The first word chooses the command; no argument
means `status`. Run one line of this block." Then F-c's sentence.

```sh
vsdd obs status --json
vsdd obs up --json
vsdd obs down --json
vsdd obs logs --tail 50 --json
vsdd obs dashboard --json
vsdd obs list --json
vsdd obs register '<path>' --json
vsdd obs unregister '<path>' --json
vsdd obs telemetry --json
vsdd obs telemetry --off --json
vsdd obs telemetry --replace --json
vsdd obs reset --json
```

1. A first word that is none of the block's ten: run nothing; show the ten.
2. `<path>` is the person's, or `.` when none was given, always in its single quotes (F-e).
`--off`, `--replace` and `reset` run only when the person typed them.
3. `up`: the Bash tool's `timeout` at 600000. On `ok` true show each of `projects` with its `state`,
then run the `dashboard` line and give its `url`.
4. Relay: `status`: `running`, `owner`; `logs`: `lines`; `list`: `projects`; `register`, `unregister`:
`path` with `added` or `removed`; `telemetry`: `file`, `changed`; `down`, `reset`: `compose_exit`.
5. Exit 1 is an answer: nothing is running (`status`); a compose command failed (`compose_exit`);
`telemetry` found another value: show each `key` and `found` of `conflicts`; the `--replace` line
waits for the person's yes.
6. Exit 2: show `error` and stop. Never reach Docker another way.
7. `vsdd obs up --adopt` is the person's alone: relay a message that names it; never run it.
8. `## If something fails` (F-f).

**3.5 `export-pdf`: the body.** `Arguments: $ARGUMENTS`. "Run one line of this block, with the Bash
tool's `timeout` at 180000." Then F-c's sentence.

```sh
vsdd export pdf '<markdown file>' --json
vsdd export pdf '<markdown file>' --css '<css file>' --json
vsdd export pdf '<markdown file>' --out '<pdf file>' --replace --json
```

1. No file in the arguments: run nothing; say **M4** `The command is /vsdd-factory:export-pdf <file.md>
[--css path].`
2. Paths are the person's, in their single quotes (F-e). `--css`, `--out` and `--replace` are passed
only when the person typed them, in any combination, before `--json`; nothing else is added.
3. Exit 0: give `output`, `bytes` and each line of `warnings`. Exit 1: nothing was written; show
`reason` and `detail` and stop.
4. Exit 2: show `error`. Two errors have a next step, each only after the person's yes. The engine `is
not set up on this machine`: run exactly the set-up command the message ends with, `timeout`
600000, then the first command again. The target `exists; nothing was written`: run the command
again with `--replace`.
5. "Never convert the file another way, and never write the PDF yourself."
6. For an author (`WR-export-16`): "Write the file in plain
Markdown. These are printed as typed, not formatted: inline HTML, underscore emphasis, setext
headings, reference links, footnotes, autolinks, indented code, an asterisk with a space on each
side, a quoted line without its `>`." Then `## If something fails` (F-f).

**3.6 What comes back.** A fork, done: the researcher's reply as `AA` D11 gives it, for `retro` with the
proposals, M1 last when a path is listed; otherwise M2, M3, or the method's `blocked` reply (`AA` 3.4;
a hook's block included). No main-session turn follows a fork (D1). `observe`, `export-pdf`: by exit
code, as their steps say. **Messages:** c3 runs M1's remedy; M3 and M4 repeat the file's
`argument-hint` (s2); M2 names a typed skill, which no test can type: s4 holds `setup` to the roster;
c1 and c2 hold the phrases quoted from other units to their real messages. **Errors, changed
promises:** none.

## 4. Interfaces this unit needs

**In the base** (each opened at `8e1bbf81`). `vsdd.frontmatter.split(text) -> (dict, str)`;
`vsdd.cli.dispatch.commands() -> dict[tuple[str, ...], Command]`; `vsdd.hooks.paths.classes_of(path,
project, where=None, plugin_root="")`; `vsdd.hooks.policy.tables().row(agent_type).get("read_deny")`;
`vsdd.hooks.registry.RULES` (rows with `.id`). `vsdd retire`: keys `ok`, `code`, `path`, `class`,
`error`; exit 1 on `not_deletable`. `TH/runner_helpers`: `payload`, `run_hook(payload, "gate",
entries=, env=)`; `TH/test_runner.base_env`; a block is exit 10 with `[<rule>/<code> b-…]` on stderr.
`TH/test_ordinary_commands`: `corpus()`, `PERSON_ONLY_FORMS`. `AF`: `AGENT_METHODS`, `listed_methods`,
`subcommand_problems`, `word_problems`. `L/test_roster_lint.load_roster`.

**Seams** with base code, through it: c3, s5, s7.

**Promises** of After units, corrected at the cut; s3, s4, h1, c1, c2 go through their real files.
- N1 `agents-analysis` (`AA` 3.1 to 3.4): `P/agents/researcher.md`, its `## Method` ending "Dispatched
without that line, read `${CLAUDE_PLUGIN_ROOT}/methods/<name>.md`" and listing `research`,
`market-intel`, `retrospective`; their files; C4 ("else your working directory"); D10 (`general`
is kind `technical`); D11.
- N2 `observe`: the ten commands and keys of `OB` 3.3; exit 1 for `status` with nothing running and
for a `telemetry` conflict; M1 naming `vsdd obs up --adopt`; one JSON object on stdout.
- N3 `export`: `EX` 3.1, 3.2, and 3.5's phrases `is not set up on this machine`, `exists; nothing was
written` and the set-up command after `again: `.
- N4 `gate-guard`: `vsdd.rules.gate_guard.HUMAN_ONLY: tuple[str, ...]`. N5 `walls-read`: the row
`read-walls`, codes `class_denied`, `ancestor_search`. N6 `lint` 3.2: L-SKILL's key set; L-METHOD's
reach clause "a `SKILL.md` names `methods/<name>.md`".

**Same wave.** N7 `skills-authoring`: the type table of `K/author/SKILL.md` holds the rows
`conventions` and `review-rules`, agent `architect`, method `conventions`. Cross test x1,
`test_author_types`, written and not run: the table holds both rows (break: a type renamed there).
The promise: `ORDER.md` 6.1.

**One home.** Commands: the dispatcher. Person-only forms: `PERSON_ONLY_FORMS`, `HUMAN_ONLY`. The
researcher's methods: `AF.AGENT_METHODS`. Classes, walls: the policy tables. The engine pin: `EX`'s
(c2 ties entry 17). **New shared names:** M1, home `K/research/SKILL.md`; the entries
`skills-tools-*`. The checks' reader and key list are the unit's own (F-i).

**Facts about tools.**
- A typed `context: fork` skill: the agent body's `${CLAUDE_PLUGIN_ROOT}` is substituted and the reply
is the session's `result`, `num_turns` 0 (`PP7` item 89; items 11, 32). Read in the check's logs,
`~/.vsdd-probes/round-9-check.2umfm8/logs/k6-fsk{,-stream}.jsonl`: the fork's start, tool calls
and stop carry `agent_type` `p9k:researcher`, an `agent_id` and the agent file's effort; the main
thread's one message after it is synthetic.
- An explicit tool list reaches MCP tools, `WebSearch` and `WebFetch` in a dispatch and a step (items
10, 87, 88); in a fork: Q1. `$ARGUMENTS` in a typed command's body: round 7, sessions `2b069038`,
`353b6b37` (`rewrite/spike/probes-round-7/COMMANDS.md`); in a fork's body: Q1.
- No model starts a workflow by itself (item 4). Exit 127: `E2RUN-3`. A 600000 ms call: items 6, 42.
- Run in a `mktemp -d` on the trunk code: `frontmatter.split` and PyYAML agree on 3.1's four blocks;
unquoted, `retro`'s description raises `FrontmatterError`. `classes_of` in the four places:
`control` (a decision: `decisions, control`), `spikes`, `local`, `research`; of a run record:
`runs, local`. The researcher's `read_deny`: `holdout, runs, outside`.

## 5. Design decisions

- **D1. The fork stays; nothing is deleted without the person.** A typed fork gives the main session
no turn, so the spec's "the main session runs `vsdd retire`" cannot follow from the skill: the reply
carries the paths and M1. Chosen over the blueprint's fallback (the main session dispatches): it
keeps the spec's frontmatter, and no deletion rests on text an agent took from the web. Q2.
- **D2. The first word:** line 4 of 3.2. **D3. A retrospective's facts** (AA-5): a fork's body is
fixed text and no command prints them, so it names the places the researcher's row may read.
- **D4. The method is named with its relative file,** never a root (F-h): `research` is in no step
row, so L-METHOD's reach needs `methods/research.md` in a `SKILL.md`; the agent body resolves the
path (round 9's launch note, row 6).
- **D5. Not a project root is `blocked`** (M2): there the hooks are inert and the fork would make a
stray `.factory/`. **D6.** Every command carries `--json` and the bodies name the keys; `observe`
takes all ten words, its hint keeps the spec's five. **D7. The person's word** for `reset`,
`telemetry --off`, both `--replace` flags and the engine download. **D8.** No `background: false`
(section 6).

The spec sentences of D1 to D3 and D5 to D7: section 2.

**5.1 When it cannot measure, and input it does not expect.** A `SKILL.md`, the agent's file or a
method file absent or unparsable, a command not registered: the check names it; none skips (s8, s4).
No `.factory/factory.toml`: M2; no topic: M3; a first word outside the three: D2 (s2). An unknown
word (`observe`): nothing run, the ten words; no file (`export-pdf`): M4 (s2). A path with a space,
`é`, `[`, `*`: single quotes; the command works (c2, c3). Exit 2, no JSON, exit 127: the message,
then stop; no other route (s2, c1, c2). A fact place missing: `Inconclusive:`; a run record wanted:
the wall blocks (s2, h1). A research server missing, or no source found: `AA` C5. No code, so no
`except`.

**5.2 Kill points and shared state.** No code, no record of its own. A killed fork leaves a partial
report, which the next run finishes (`AA` C4). Every line of the two blocks is safe to run again; the
commands' kill points are `EX` 5.2 and `OB` 5.2.

**5.3 Destructive actions.** `vsdd retire <path>` after a reply: never run by the fork (no shell) or by
the skill; the command deletes only in `deferred` and `research` (c3: a story file is untouched).
`vsdd obs reset`: typed by the person; the command's owner table, `OB` 5.2 (s6). `--replace`: the
person's yes after the command's own refusal (c1, c2: without it nothing changes).

**5.4 Text the unit reads but does not control.** No code of the unit reads any. What its files have a
model read: (1) the person's arguments, in the forms of the two blocks; anything else runs nothing.
No grant rests on it: the command the session then runs is judged like any Bash call (the corpus
test). (2) The JSON of `obs` and `export pdf`: the keys of N2 and N3; anything else is shown and the
session stops. (3) The researcher's reply: shown to the person; nothing acts on it (D1). Closed; open
surfaces: none.

## 6. Findings

**`P3COV-09`** (minor; B8, K3b), by the clauses of its resolution.
1. "Add the four items to section 10 and B8": three are in the record (item 32; round 7; item 89);
the fourth, for a dispatch and a step, is items 10, 87, 88. Remainder for B8: the forked leg, Q1.
2. "Set `background: false`": rejected. A typed fork returned in the same run in those three probes,
and the key is outside the set of `SP/topics/skill-file.md` that L-SKILL holds (s1).
3. "V1's fallback names the plugin root": rejected as moot. The root is substituted in a forked
skill's agent body (item 89); the bodies name none (s1).
4. "One fallback for item 10; WebSearch and WebFetch in its probe": the fallback is the blueprint's
for items 11 and 32, written into `SP/skills/research.md`; Q1 includes both tools.

Outcome `left-for-builder`: "Built here: 2 and 3 (rejected, with the test that holds each) and 4's
fallback sentence; remainder for B8: probe Q1, and items 10 and 89 corrected for its result."

**`WR-export-16`** (T5's): step 6 of 3.5 (s2). `left-for-builder`: "Built here: K3b's sentence;
remainder: T5's grammar, a stated limit of 1.0 (`close-out`)".

**Handed on by `AA`.** AA-3: section 2's sentence (b); D4. AA-5, K3b's half: D3.

**Written by this unit.**
- ST-1 (B8; `PP7` item 89). Add: "The fork's `SubagentStart`, tool calls and `SubagentStop` carry
`agent_type` `<plugin>:<agent>` and an `agent_id`, with the agent file's effort; the main session
takes no turn after it."
- ST-2 (S6; `SP/commands/retire.md`). "The main session runs it in the `defer` and `research` skills"
becomes "The main session runs it in the `defer` skill, and for a research report when the person
asks."
- ST-3 (A3), only if found: a sentence of `P/methods/retrospective.md` that forbids reading a place
3.3 names.
- ST-4 (B6, `lint`): `ORDER.md` 9, handed on at the close.

## 7. Tests

s, h, c: the files of section 2; each `test_<name>`.

| Test | Proves | Break |
|---|---|---|
| s1 `frame` | B1: F-a to F-c, F-f and F-g for the four: frontmatter (keys, order, the two strings as literals); `$ARGUMENTS` once, on its line; one `sh` block and F-f's section in `observe` and `export-pdf`, no fence in a fork; roster `person`; one file a folder; `AF.word_problems` empty; `agent`'s file exists | Add `background: false`; leave the block untagged |
| s2 `texts` | The quoted lines and numbered rules of 3.2 to 3.5, word for word; M1 equal in both forks; M3 and M4 hold the file's own `argument-hint` | Reword M1 in `retro` |
| s3 `method_ties` | N1, N6: each method a fork names is in `AF.AGENT_METHODS["researcher"]` and in `listed_methods` of the built agent file, and has its file; the body names it in F-h's form; `P/methods/research.md` holds `technical` | Misspell `market-intel` |
| s4 `commands_registered` | Each block line's words are a key of `dispatch.commands()`; `AF.subcommand_problems` is empty for each body less its blocks (F-i); each `vsdd-factory:<name>` is a roster name; the block's words are exactly the registered `obs` commands | `vsdd obs start --json`; `` `vsdd obs nosuch` `` in backticks after the block |
| s5 `corpus_tie` | W2, W4, W5: each block line, placeholders as in section 2, and M1's command are the `command` of a `skills-tools-*` entry; none but 17 is left over. `TH/test_ordinary_commands.py` runs them through the whole registry | Add a block line |
| s6 `no_person_only_no_workflow` | B2, B3: no block line matches `PERSON_ONLY_FORMS` or begins with a `HUMAN_ONLY` entry (`vsdd obs up --json` first passes); no file names `Workflow` or `/vsdd-factory:<roster workflow>`; observe's steps 2 and 7 | Add `vsdd obs up --adopt --json` |
| s7 `fact_places` | W3: 3.3 lists exactly the four places; a file in each shares no class with the researcher's `read_deny`; `local/runs/r/run.json` does | Add `local/runs/` |
| s8 `checks_are_loud` | Each check of s1 to s7 names the fault of a bad text: a missing file, an unparsable block, 151 lines (150 pass) | `[]` for a missing file |
| h1 `fork_calls` | W1, W3, B4. `entries=` the rows `write-scopes` and `read-walls` (a missing one fails); caller `vsdd-factory:researcher` with an `agent_id`, `cwd` the root. Pass: `Write` of `.factory/research/2026-11-27-topic.md`; `Read` in each place and of `.factory/factory.toml`; `Glob` `**/*.json` from `.factory/cycles`. Block: `Write` of `.factory/specs/product/prd.md` (`write-scopes/class_not_granted`); `Read` of `.factory/local/runs/r1/run.json` (`read-walls/class_denied`); that `Glob` from the root (`read-walls/ancestor_search`) | Drop `research` from the row's `write` |
| c1 `observe_lines` | W4, N2: each block line, read from the file, run by `sh -c` in a project at `pro j é` with the docker double, `PATH` = `P/bin` then the support's: one JSON object, step 4's keys, the exit steps 5 and 6 say. A differing telemetry value: exit 1, `conflicts`, bytes unchanged; the `--replace` line: 0. `OB`'s M1 holds `vsdd obs up --adopt` | Rename `owner` in step 4 |
| c2 `export_lines` | W5, W6, N3: a source `my docs/rapport é [v1]*.md`, quoted: 0, `rendered` true. Not set up: exit 2, step 4's phrase; the text after `again: ` equals entry 17; run against the double, then the first command: 0. Target exists: exit 2, its phrase, bytes unchanged; with `--replace`: 0 | Another pin in entry 17 |
| c3 `retire_line` | W2, B5: M1's command through `bin/vsdd` on `.factory/research/2026-11-01-old report é.md`: 0, `class` `research`, the file gone; on a story file: 1, `not_deletable`, untouched | `vsdd remove` in M1 |

The one count is the 150-line cap (s8). Environment: the template's, the supports' for c-tests; h1
(`ORDER.md` 6.4) creates no artifact file; no test reads `rewrite/spec`, starts Docker, Node or a session, or writes
under `next/`.

## 8. Order of work, and what the builder returns

**Before the start,** on the trunk: `agents-analysis`, `observe`, `export` (with them `gate-guard`,
`walls-read`, `lint`); Q1 (a) answered. At the base, first: `P/agents/researcher.md` and the three method files exist;
`dispatch.commands()` holds `("obs", "up")` and `("export", "pdf")`; `registry.RULES` holds
`read-walls`. One missing: stop and return it.

**Order.** The four `SKILL.md`; s1 to s8; the corpus entries; h1; c1 to c3; x1; the spec files; the
checks of `../ORCHESTRATION.md` 3. While working, in `next`: `uv run --no-sync python -m pytest -q -p
no:cacheprovider` on the unit's three test files, `tests/hooks/test_ordinary_commands.py` and
`tests/unit/test_frontmatter.py`; the whole suite once, waited for. Touch nothing but section 2's files.

**Return** the template's seven items. In 4: the four spec files against the bodies; a search of `SP/`
for `sources_count`, `tools_used`, `background` and "main session runs"; the three method files read
against 3.2 and 3.3 (ST-3). In 6: `P3COV-09` in four parts; `WR-export-16`; AA-3, AA-5; ST-1 to
ST-3. In 7: x1; N4 to N7 as found.

**Open questions.**
- **Q1 (probes).** (a) P10-1, the group's, before the first cut (`RS` section 4): a typed fork's
task holds the typed text where `$ARGUMENTS` stood; no on its main-session leg: F-b's fallback
sentence in `observe` and `export-pdf`. P10-2, with the built files, in a scratch factory project
outside the platform's temporary tree, a research server present, typed `/vsdd-factory:research
general <topic>`, seen in the hook log: (b) the researcher calls a listed MCP tool, `WebSearch`
and `WebFetch`, with no `ToolSearch`; (c) its `Write` under `.factory/research/` carries
`agent_type` `vsdd-factory:researcher` and is not blocked. Yes: `P3COV-09` closes. No on (a), (b) or (c): both forks become main-session skills that
dispatch the researcher (proven: items 10, 87, 88, 98), a fix round that changes 3.1 to 3.3 and D1.
- **Q2 (the user).** With the fork, a report that a new one replaces is deleted only when the person
asks (M1), and a retrospective run by hand never knows the run's cost. The other shape, the main
session dispatching the researcher, would retire by itself, on a subagent's word. Default: the fork.
