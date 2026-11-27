# Unit plan: `skills-control` (wave 3, K1)

Brief `rewrite/spec/packages/K1.md`. Spec (`SP` = `rewrite/spec`): `SP/skills/{status,setup,decide,drive}.md`
and `SP/topics/skill-file.md`. **Base, and the code planned against:** trunk `8e1bbf81`, which holds
nothing of K1. **Planned against promises, not code:** the plans section 4 names, none of them on the
trunk; the plan is corrected at the cut. Paths as `../ORDER.md`; `K` = `P/skills`; `st`, `su`, `de`, `dr`
= `K/{status,setup,decide,drive}/SKILL.md`; `Tf` = `TL/test_skills_control_files.py`; `Tc` =
`U/test_skills_control_commands.py`; `KS` = `U/test_skills_control_support.py`; `GG`, `dc`, `AA` =
`R/{gate_guard,decisions,auto_allow}.py`; `TL` = `T/lint`; `RS` = `RESOLUTIONS-skills.md` of this
directory.

## 1. Scope

**1.1 Built.** The four skill files, and no product code: a skill is text the main session follows.

**1.2 Already there.** The roster rows (`status = "both"`, the rest `"person"`);
`test_plugin_frontmatter_agrees`; the `[main]` row of `walls.toml`, which grants every command the
skills run.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| A hub: `repos scan`, `init --hub`, how the confirmed list reaches `init` (SC-3) | `hub-run` (5), `hub-state` (4) | `su` stops at the scan, nothing written (`Tc::hub`) |
| The passage that offers team use (`D33-30`) | `proof-team` (7) | Absent (`Tf::absent`) |
| `setup` creating the remote or its protection | Nobody (D40, answer 22) | `su` says a person does both |

**1.4 Ordinary use.** `M(line)`: the line as the main session: `run_hook` on a `PreToolUse` Bash payload,
then the command the runner returned, run by `sh` in the project with `P/bin` first on `PATH`.

| # | Must work | Test |
|---|---|---|
| W1 | `st`: `M(vsdd status)` and `M(vsdd status --fix)`, ready: exit 0, a `Next:` line; no state: exit 2 naming `/vsdd-factory:setup`; pre-1.0 or unmounted state: exit 1 with `error` | `Tc::status` |
| W2 | `st`: `M(vsdd note 'Keep reviews under 400 lines, é included.')` is stored whole | `Tc::note` |
| W3 | `dr`, `de`: `M` of `driver on`, `status --json`, `driver pause <first id>`; the typed decide through the hook; `driver on`; `driver off`: the flag is `on`, `paused` at the id, `on`, absent | `Tc::drive` |
| W4 | `dr`: the `Workflow` call of 3.5 by the main session is permitted at scope `core` | `Tc::workflow` |
| W5 | `su`, in a directory named with a space and `é`: no state, `init --auto-allow core` gives `ready`, `created` true; ready, `init` exits 0, `created` false; pre-1.0, `import --dry-run` gives `planned`; a fresh clone, `init --label 'Ada laptop'` mounts | `Tc::setup` |
| W6 | `su`: `M(vsdd doctor)` exits 0 or 1 with the ids `su` names; `--install-shim` writes under the test's `HOME`; the `Write` of the settings file passes; the architect lists `conventions` | `Tc::doctor`, `::offers` |
| W7 | Every `sh` line of the four files is a corpus entry: the whole registry passes it | `Tf::corpus` |

| # | Must be refused | Test |
|---|---|---|
| B1 | A person-only line (`vsdd import --auto-allow core`, `vsdd decide spec approve`) as the main session: `gate-guard/person_only`; `vsdd import --dry-run` passes the same row | `Tc::person_only` |
| B2 | `--hub`: `M(vsdd repos scan --list)` exits 2 and writes nothing | `Tc::hub` |

**The corpus.** The unit reads no shell text; it appends entries (section 2).

## 2. Files

**New.** `st`, `su`, `de`, `dr`, each the only file of its folder; `Tf`, `Tc`, `KS` (helpers, no test).

**Extended.** `TH/cases/ordinary-commands.toml` (additive): `skills-control-<n>`, `caller = ""`, `where =
"root"`, one entry for each distinct `sh` line of the four files, filled (`vsdd import --dry-run` is
`importer-1`). An entry a rule blocks is reported with its tag, not added. No test changes.

**Story-path code, generated files.** None.

**Spec files,** under `SP/skills/`. `status.md`, `setup.md`, `drive.md`: each frontmatter block gains the
`description` of 3.2, 3.3, 3.5 (F-a). `status.md`: the arguments are nothing or `--fix`, added only as
N1 says; the skill never starts the next command; a note goes in single quotes. `setup.md`: the hint
is `"[--hub]"`; the steps are 3.3's. `decide.md`: the body is 3.4's; "What it does" gains "If no context
came from the hook, nothing was recorded and the session says so ([[topic:platform-proven-7]], item
91). A paused driver is resumed by `vsdd driver on`, `vsdd status --json` and the steps of
[[skill:drive]] from its third." `drive.md`: 3.5's table, with D7 and D8 as sentences.

**Not touched.** `TL/roster.toml`; `K/.gitkeep`; `K/preview/`; `dc`; `S/route.py`; `P/agents/`,
`P/methods/`; `E/`; the spec files of SC-1 and SC-2.

**Test support.** `U/_fresh_repo.py` (`repo`, `bare_remote`, `cli`, `launcher`); `U/_repo.py`;
`TH/runner_helpers.py` (`run_hook`, `payload`); `TH/test_runner.py` (`bash_call`); `importer`'s
`tests.unit.importer_layouts`. No tracked fixture but the corpus entries.
`KS`, the unit's own (F-i): `skill(name) -> (frontmatter, body)`; `blocks(body, kind) -> list[str]`, the
lines of the `sh`, `text` or `prompt` blocks; `spans(body) -> list[str]`, the backticked spans of the
body less its blocks; `SAMPLES`, a value for each placeholder, and `fill(line)`; `as_main(root, line, *,
entries=(), session="s-1") -> Ran(hook_code, hook_err, code, out)`; `row_of(next) -> int`, 3.5's table
by its conditions; `NOT_BUILT = {("repos", "scan"): "hub-run"}`.

## 3. Interfaces this unit provides

**3.1 The frame.** The frame is `RS` section 2, rules F-a to F-i (WG3-skills-1): one text for the twelve skill files
of `skills-control`, `skills-authoring` and `skills-tools`, read as part of this plan, its quoted
sentences held word for word.

Of this unit: numbered steps addressed to the main session; N1 to N20 and P1 are held word for word,
once, and the rest of a step is the builder's wording.

**3.2 `st`.** `description: Shows where this vsdd-factory project stands, what is in flight, each problem
with the command that fixes it, and the exact next command. Use it for the project's state or next step,
and to save a standing instruction the person gives.`; `argument-hint: "[--fix]"`. (1) The arguments
(F-b): nothing or `--fix`; for anything else say so and run the plain form. (2) `vsdd status`, or
`vsdd status --fix` (Bash `timeout` 600000). N1: "Add `--fix` only when the person typed it, or when a factory message in
this session named `/vsdd-factory:status --fix` as its fix." (3) Show all it printed, then in at most
three lines the next command and each problem's fix. Exit 1 and 2 are answers: show the message. (4)
N2: "Do not start the next command yourself." A person types it, or `/vsdd-factory:drive`. (5) What
the person wants kept across a compaction or a new session is saved by `vsdd note '<note>'`: one line
of at most 200 characters, N3: "in single quotes, reworded so that it holds no single quote; never a
credential". A refusal: do what it says and run again. (6) `## If something fails` (F-f).

**3.3 `su`.** `description: Makes this project a factory project, mounts factory state on a fresh clone,
or prepares the import of pre-1.0 state.`; `argument-hint: "[--hub]"`.
The steps of `SP/skills/setup.md`, with what it leaves open; `init`, `import --dry-run` and `doctor` get
the Bash `timeout` 600000.
1. The arguments (F-b): nothing or `--hub`; anything else: say so and stop.
2. `vsdd status --json`; read `condition`; exit 2 without one counts as `none`. `none`: steps 3, 4 and
8 to 11. `unmounted`: 5, 8 to 11. `legacy`: 6. `ready`: 7 to 11. `partial`: name
`/vsdd-factory:status --fix`, and stop.
3. The scope question, a line a scope from `SP/rules/auto-allow.md` (`WB-auto-allow-6`): `core`
approves the build and test commands of `[commands]` and of each `[[component]]`; `extended`
approves the other configured commands too, never `test_report`, and the read-only commands inside
the caller's own worktree, and is recommended for unattended runs.
N4: "Never choose for the person. With no answer, stop: nothing has been written."
4. With `--hub`, first `vsdd repos scan --list`; if it does not exit 0, show what it printed, N5: "say
that this build cannot set a hub up, and stop: nothing has been written"; else the person confirms
the list. Then `vsdd init --auto-allow <scope>`, "with `--hub` for a confirmed hub".
5. Offer the host name as this clone's label. `vsdd init`, or `vsdd init --label '<label>'`. A reply
of `state` `unmounted` lists `remotes`: ask which the team shares, then `vsdd init --remote
<remote>`, with the label if given. Show `notice` word for word, `team`, and from `vsdd config
--json` the scope, the delivery mode, the branches and the commands: the shared settings. N6:
"Write none of them and ask no scope question."
6. `vsdd import --dry-run`. `blocked`: show `uncommitted`, stop. Else show `counts`, `left_out`,
`nonconforming`, `not_imported`, `worktrees`, `report`; do step 3; then, as `text`, `vsdd import
--auto-allow <scope>`. N7: "Only a person may run it, in their own terminal, in this directory."
With no `vsdd` there: step 11a first, or, as `text`, `sh "${CLAUDE_PLUGIN_ROOT}/bin/vsdd" import
--auto-allow <scope>`. They type `/vsdd-factory:setup` again afterwards. Stop.
7. Say the project is initialised; show the scope from `vsdd config --json` and, as `text`, the two
lines that set it in `.factory/factory.toml`, `[hooks.rules.auto-allow]` and `scope = "<scope>"`:
a person changes the second, or adds both. Then `vsdd init`, which changes nothing here.
8. `init` exited 0: show `detected`, `undetected`, the `checks` not `ok`, `unclassed` with
`unclassed_count`, `leftovers`. N8: "No tool call can write `.factory/factory.toml`." A wrong value
is a line the person changes in the file `config` names. Another exit: show the message and stop.
9. `vsdd doctor`. Exit 0 or 1: show it and go on.
10. The spec's step 5 in its four sentences, with N9: "the factory relies on the repository's own
protection", N10: "never that it is fine", N11: "make no call that changes the repository's rules
on the host". At a `project.storybook` warning the person registers the project's Storybook server,
N12: "under the name `storybook`", in `.mcp.json` at the project root; until then the UI methods
read its `index.json`. N13: "A person creates the remote and sets `delivery.mode`: setup does
neither."
11. The spec's four offers, each only on a yes. (a) `vsdd doctor --install-shim`. (b) The `fix:` of
`machine.attribution`: write the settings file it names whole, with the Write tool, as valid JSON,
that key added and every other kept; the offer says N20: "Without it, a commit whose message
carries Claude Code's trailer is refused by the factory's git rule. With it, a line the model
writes itself, such as 'Generated with Claude Code', is still refused: the commit is made again
without it." (c) Dispatch
`vsdd-factory:architect` with the Agent tool, method `conventions` (`methods/conventions.md`), the
prompt P1 and nothing else. On done, remove from `CLAUDE.md` the lines its summary lists, N14: "each
only if it is there word for word"; on blocked, say why and change nothing. (d) Show the headings of
the sections on how the factory worked before 1.0; those confirmed go, unchanged, to the end of
`docs/archive/CLAUDE-pre-1.0.md` first and are then removed. After (c) or (d): commit nothing, and
N15: "the factory's agents never read `CLAUDE.md`, and an unattended session may not load it, so
nothing a factory run needs may live only there".
12. `## If something fails` (F-f).

**P1**, `su`'s `prompt` block: F-h's on-demand form with `Method: conventions.`, the directory line
`Architecture directory: <project dir>/.factory/specs/architecture.` and the task line `Task: copy the
build conventions of <project dir>/CLAUDE.md into conventions.md, leave CLAUDE.md as it is, and list in
your summary each line you copied.`

**3.4 `de`**: the skeleton of `SP/skills/decide.md` as it stands, frontmatter and three body lines, then
exactly:

````
If no such context was given, nothing was recorded: say so. The person types the command again.

If the context says the driver was paused at this decision, run these two lines.
An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

```sh
vsdd driver on
vsdd status --json
```

Then carry on as `/vsdd-factory:drive` does from its step 3, with the `next` of that reply. If those steps
are no longer in front of you, ask the person to type `/vsdd-factory:drive`.
````

**3.5 `dr`.** `description: Runs the factory pipeline from where it stands, one workflow after another,
until a person is needed.`; no hint. Opening: you steer; each workflow checks for itself whether it
may run. (1) `vsdd driver on`. (2) `vsdd status --json`; take `next`. (3) Apply
the first row that fits, each time there is a `next`:

| `next` | Do |
|---|---|
| `kind` is `workflow` | N16: "Call the Workflow tool with exactly two keys: `name`, which is `vsdd-factory:` followed by the workflow's name, and `args`, which is `next.args`. Never pass `script` or `scriptPath`." The name is `next.command` less a leading `/vsdd-factory:`, in lower-case letters, digits and hyphens, or this row does not fit. At the run's end take `next` and `progress` from its result, do step 4, come back here |
| `kind` is `human`; `next.args.decisions` lists ids | `vsdd driver pause <decision id>` with the first; `vsdd status --json` again; tell the person each open decision, its packet (`decisions` of that reply) and `/vsdd-factory:decide <id> <choice>`; stop |
| `kind` is `human`; no ids | `vsdd driver off`; tell `next.args.reason`, and `next.command` if it holds one; stop |
| `kind` is `done` | `vsdd driver off`; say that nothing is left to do; stop |
| N17: "Anything else: no `next`, another `kind`, a Workflow call that was refused or gave no result" | `vsdd driver off`; show what came back; stop |

(4) N18: "Count the runs in a row whose result does not say `progress: true`. At two, run `vsdd driver
off`", show the person both results and stop. (5) A result that lists `decisions` while `next` is a
workflow: tell the person each in a line and carry on. (6) N19: "Start nothing that `next` did not name."
(7) After a compaction, follow the briefing's driver line. (8) F-f, and `vsdd driver off` if step 1 had
succeeded.

**3.6 Results.** Only `dr` starts a workflow, and only after a person typed it (platform item 4). Each
skill ends with the person told the report, the decision, the line to run next, or what was refused.
**Changed promises.** `setup`'s hint loses `[--repo]`, which `grep` finds in `SP/skills/setup.md` alone;
`de` grows by three paragraphs and a block.

## 4. Interfaces this unit needs

**At the base, each opened there.** `vsdd.frontmatter.split(text) -> tuple[dict, str]`;
`vsdd.hooks.shell.parse(text: str, cwd: str) -> Command`; `vsdd.hooks.caller.is_vsdd_call(command) ->
bool`; `vsdd.cli.dispatch.commands() -> dict[tuple[str, ...], Command]`; `route.next_step(root) ->
{kind, command, args}`, whose `_workflow("wave")` gives the bare name and whose waiting row sets
`args.decisions`; `cmd_init`'s reply keys, as step 8 names them; `vsdd config --json` (`config`).

**Promises** (section 3 of each plan, `wave-2/` but where said; the tests go through the provider's
real code, on the trunk at the cut). `status` 3.2, 3.4, 3.5: `vsdd status [--json]` and
`--fix` with `condition`, `next`, `driver`, `decisions[].packet`, exit 2 with no state and 1 for
`legacy` and `unmounted`; `vsdd note <text...>`; `vsdd driver on | pause <decision> | off`, refused
without a marker. `doctor` 3.1, 3.2: `vsdd doctor [--json] [--install-shim]`; the five ids of
`Tc::doctor` in `CHECKS` of `V/doctor/table.py`; `branches[].answer`; M8's `fix`. `importer` 3.1, 3.6:
`import --dry-run` (`planned`, `blocked`); `importer_layouts`. `team-core` 3.6: `init [--remote <name>]
[--label <text>]`; `notice`, `remotes`, `team`. `wave-1/gate-guard` 3.2: `GG.HUMAN_ONLY`,
`decide_tool_call`, `person_only`. `rules-order` 3.5: `dc.COMMAND`; the context's "The driver was
paused at this decision."; `TH/payloads/UserPromptExpansion/decide.json`. `wave-1/auto-allow` 3.1: the
row `workflow`. `agents-architect` 3.2, 3.3: the architect lists `conventions`; `P/methods/conventions.md`
requires the architecture directory, which P1 gives; a required input of its `## Inputs` that P1
lacks is a finding, not an edit. `lint` 3.2: `SL.skill_problems`, `budget_problems`,
`mention_problems`, `root_path_problems`, `dead_word_problems`.

**Seams.** After, by `../ORDER.md`: `status`, `doctor`, `importer`, `gate-guard`, `rules-order`,
`agents-architect`, `team-core`, `lint`. Same wave: no need, no cross test.

**One home.** No fact is retyped: the tests import `GG.HUMAN_ONLY`, the marker grammar, `AA.SCOPES`,
the roster, `dc.COMMAND`, `CHECKS`. New shared names: none (`KS` is the unit's own, F-i).

**Facts about tools.** The call grammar, run on the base's code: `RS` section 2, "Facts". The four
frontmatters parse alike by `frontmatter.split` and PyYAML. Platform items 4, 30, 42, 63 (`scriptPath`
wins over `name`), 73, 91.

## 5. Design decisions

- **D1.** `setup` reads the condition first, by `vsdd status --json`, which writes nothing: a joining
clone and a ready project need no scope question, and the label comes before `init`.
- **D2 to D5.** `--repo` leaves the hint: no file of `SP` or `rewrite/history/design-v1` gives it a
meaning. A hub stops at the scan until `hub-run` registers it. The import line is given with the
shim or the launcher's path (item 73). Long calls get the Bash `timeout` 600000 (`doctor` F3; item 42).
- **D6.** A note is one single-quoted argument: the double quotes of `SP/commands/note.md` get no
marker and no approval (SC-1).
- **D7.** `next.command` is read with or without `/vsdd-factory:`: the code gives `wave`, the example
of `SP/topics/status-report.md` `/vsdd-factory:wave` (SC-2). The driver pauses at the first id; a
`human` answer with no id turns it off. Packets are read after the pause: step 2's reply predates
the run, and a result carries none.
- **D8.** "Two runs with `progress: false`" is two in a row, and a result that does not say `progress:
true` counts as none. By the sentence of `SP/skills/drive.md`, with T, F and `-` (absent): `F F` off
after the second; `F T F` goes on; `T F F` off after the third; `F -` off.
- **D9.** A resume is `vsdd driver on`, `vsdd status --json`, then step 3 of `dr`: else the flag stays
`paused` at a settled decision (SC-4). `de` reads no file: a Read under `skills/` is outside
`auto-allow`'s `plugin-read` row and would wait at a prompt. `su` names its method by F-h.
- **D10.** `CLAUDE.md` is the person's: sections move on a yes to their headings, the archive is
written first, the text is unchanged, nothing is committed.

**5.1 When it cannot measure, and input it does not expect.** `Tf::pinned` holds the sentence; the test
named brings the path about. Exit 127, an exit or an output the page does not name, a hook's block:
F-f, show and stop (`Tf::pinned`). `status --json` exits 2 with no `condition`: as `none`, and `init`
refuses by itself; `init` exits 1 or 2: step 8's last sentence (`Tc::setup`). A `next` of another
shape, a refused Workflow call: N17, off; `progress` not `true`: counted as none (`Tc::drive`). No
context from the hook: "nothing was recorded"; the architect blocked: said, `CLAUDE.md` untouched
(`Tf::decide`). A note with a single quote, too long or with a credential: reworded; the refusal
followed (`Tc::note`). No code, so no `except`.

**5.2 Kill points and shared state.** Each step of `su` is one command or one confirmed edit; `setup`
typed again lands on the row of the condition it left. The driver flag, which `status` writes, by event:

| Flag | `/drive` typed | `human` with ids | Any other stop | The paused decision typed here |
|---|---|---|---|---|
| absent | `on` | - | - | - |
| `on` | `on` | `paused` at the first | absent | - |
| `paused` | `on` | - | - | `de`: `on`, then step 3 |

A session that ends leaves the flag naming it; another session resumes nothing until `/drive` is typed
there (`status` D9).

**5.3 Destructive actions.** None of the unit's own. `status --fix` and `doctor --install-shim` carry
their proofs; `Tc::doctor` gives the shim a `HOME` under `tmp_path`. The settings file is rewritten
whole, every other key kept, and `Tc::offers` sees the Write blocked once it carries
`"disableAllHooks": true`. `CLAUDE.md`: D10.

**5.4 Text the unit reads but does not control.** None in code: no surface is open. On instruction the
main session reads the typed arguments (nothing, `--fix`, `--hub`), what a command or a workflow
prints (N17) and the architect's summary (N14), each with its forms in the body and the rest sent to
a stop. What rests on them is measured by `gate-guard`, each workflow's survey and `settle_decision`.
No second checker applies.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `ORCH-7` | 1 no guard at the ref: backlog 4. 2 the check: `doctor`. 3 `setup`'s step: step 10, N9 to N11. 4 the documents: D2. 5 `merge-guard` not widened: H5 | `left-for-builder`: "Built here: 3; remainder for D2: 4" |
| `PR3-1` | 1 the drivers' project root: E2, E1. 2 the note in `SP/packaging/sample-project.md`: E1. 3 `setup` says it where it edits `CLAUDE.md`: N15 | `left-for-builder`: "Built here: 3; remainder for E1: 1 for the smoke driver, 2" |
| `D33-30` | 1 `su` without the passage: `Tf::absent`. 2 the passage: M5, after step 5's `notice` | `left-for-builder`: "Built here: 1; remainder for M5: 2" |
| `P3COV-12` | 1 the check, `doctor`'s `project.storybook`: confirmed by `Tc::doctor`. 2 the step: N12 | `fixed` |
| `P3COV-13` | The first alternative (D40, answer 22). 1 `doctor`'s line: confirmed by `Tc::doctor`. 2 N13 | `fixed` |
| `P9A-3c` (K1's list; RO-3) | 1 the sentence in `de`: `Tf::decide`. 2 `SP/skills/decide.md` | `fixed` |

Handed on, and built: `WB-auto-allow-6` (step 3: `fixed`); with no ledger entry, `doctor` F3 (the
time limit, N12, N13); `rules-bash` RB-4, K1's part: step 11(b) stays an offer and says what a no costs (N20). The builder
writes these in `extra-widen-skills-control.json`:
- **SC-1** (S2a). `SP/commands/note.md`, Syntax: "`vsdd note '<text>'`: one single-quoted argument that
holds no single quote; a double-quoted text gets no caller marker ([[topic:caller-identity]])."
- **SC-2** (S2c). `SP/topics/status-report.md`: the example reads `"command": "wave"`, with "for `kind`
`workflow`, `command` is the workflow's bare name; the briefing prints `/vsdd-factory:<name>`".
- **SC-3** (S1 `hub-state`; W12 `hub-run`). How the confirmed list reaches `init --hub`; then a hunk in
`su` step 4 (its last sentence), `NOT_BUILT` and `Tc::hub`.
- **SC-4** (H7). The rule `decisions`, returning the resume sentence, also sets the flag `on`; `de`'s
`vsdd driver on` then changes nothing and stays.
- **SC-5** (B8). The probes of Q1 and Q2.
- **SC-6** (no package; B6 `lint-close`). `SP/topics/skill-file.md` gains `RS` section 2 as "## The
frame"; L-SKILL then holds every skill file to it, `preview` brought to it or named.

## 7. Tests

While working, in `next`: `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` on `Tf`, `Tc`
and `tests/hooks/test_ordinary_commands.py`.

| Test | Proves | Break |
|---|---|---|
| `Tf::frontmatter` | 3.2 to 3.5: keys, order, values; the name is the folder's; the roster's mode; `status` under 400 characters; 150 lines; one file a folder | Add `allowed-tools` |
| `Tf::frame` | F-c to F-e: only `sh`, `text` and `prompt` blocks; each `sh` line, filled, passes `is_vsdd_call`, holds no `-C`, begins with a key of `dispatch.commands()` or of `NOT_BUILT`, and is `granted` to `[main]` by `decide_tool_call`; each `text` line starting `vsdd` is `person_only`; each `vsdd` span of `KS.spans` names such a key (F-i) | Double-quote the note; move the import line into an `sh` block; `` `vsdd obs nosuch` `` after a block |
| `Tf::pinned` | N1 to N20, P1 (in a `prompt` block) and the sentences of F-c and F-f, each once in its file (texts: this plan, `RS`) | Cut N13; drop P1's directory line |
| `Tf::decide` | `de`'s body is 3.4's, character for character; `dc.COMMAND` is `vsdd-factory:` and its `name` | Drop RO-3's sentence |
| `Tf::absent` | `team.enabled`, `[team]`, `config set team`; `--repo`; `Workflow` outside `dr`; `$ARGUMENTS` outside F-b's line; `${CLAUDE_PLUGIN_ROOT}` outside a `text` block; `rewrite/` | Name the Workflow tool in `st` |
| `Tf::lint`, `::corpus` | The five `SL` functions find nothing, `mention_problems` given each body less its blocks (F-i); the scopes `su` names are `AA.SCOPES`. W7 | Name `vsdd nosuch`; drop an entry |
| `Tc::status`, `::note` | W1, W2; a note of 201 characters is refused and its remedy, run, stores | Run `--fix` for the plain form; double quotes in `SAMPLES` |
| `Tc::drive` | W3, 5.2: `driver_read` after each step; the hook's context holds the phrase `de` names; `dr`'s table has 3.5's five conditions in order, and each `next` the real route gives in built projects, with the survey's empty form, fits the row `KS.row_of` names; a decision opened after step 2 is in the second `status --json` reply, with its packet | Drop the `human` row without ids; drop the second `status --json` |
| `Tc::workflow` | W4: `{name: "vsdd-factory:story", args: {}}` gets `allow` with the `auto-allow` row at `core`; with `script` added, none | Add `scriptPath` to N16's form |
| `Tc::setup` | W5, a case a condition: `condition`, the codes, every key 3.3 names; outside a git repository both commands exit 2; step 7's second line, changed, is the scope `config --json` gives | Rename `unclassed_count` in `su` |
| `Tc::doctor` | W6, one run, bound 150 s: `delivery.mode`, `delivery.branches`, `project.storybook`, `machine.attribution`, `machine.shim` are in `CHECKS` and in the lines; with no host tool the `answer` is `unmeasured`; the shim under `HOME` | Rename `project.storybook` |
| `Tc::offers` | W6, 5.3: the Write accepted, then blocked with the disabling key (`entries`: the `gate-guard` row); the architect's list and the method file; main's `Agent` call of `vsdd-factory:architect` with P1 passes | Drop the control |
| `Tc::person_only` | B1; step 6's line by `run_import(..., tty=True)` imports; its path form, with `--dry-run`, reaches the tool | Put the import line in an `sh` block |
| `Tc::hub` | B2; `("repos", "scan")` is unregistered, else the test fails naming SC-3 | A stand-in command |

Computed rules: none in code; D8's examples are for the reviewer's reading of N18.
Environment: the template's and `ORDER.md` 6.4; `HOME`, the project and the remote are under `tmp_path`; `as_main` passes
`entries=()` unless a rule is what the test is about; no test reads `rewrite/spec`.

## 8. Order of work, and what the builder returns

Before the cut: the After units on the trunk, and Q1 answered.
Steps: (1) `KS`. (2) `de`, `dr`; `Tf::decide`, `Tc::drive`,
`::workflow`. (3) `st`; `Tc::status`, `::note`. (4) `su` and the rest of `Tc`. (5) The corpus entries;
`Tf` whole. (6) The four spec files. (7) The checks of `ORCHESTRATION.md` 3, the whole suite once. Touch
nothing outside section 2.

Return the template's seven items; with them SC-1 to SC-6, each command the skills run with the exit
code seen, the line count of each file, and a search of `SP` for `[--repo]`.

**Open questions.**
- **Q1 (probe P10-1),** the group's, before the first cut (`RS` section 4). No on its leg 1 or 2:
F-b's fallback sentence in `st` and `su`.
- **Q2 (probe P10-3,** with the built files). One real `/vsdd-factory:drive` session over two
workflows, a pause, a typed decide and the resume. No: the "three human
actions" of `SP/skills/drive.md` do not hold, and what replaces the loop is the user's.
- **Q3 (user).** `--repo` in `setup`'s hint has no meaning in the design and is dropped; a meaning for
it is a new capability.
