# Unit plan: `agents-support`

Wave 2; packages A5 and A1; briefs `rewrite/spec/packages/{A5,A1}.md`. Spec files
(`R` = `rewrite/spec`): `R/agents/{demo-recorder,devops,technical-writer,clerk}.md`,
`R/topics/{agent-file,agent-shared-block}.md`, `R/tables/severity.toml`. Base: trunk `f8db295b` with
seam 1 (`49c010cb`), read there. Cited as built (trunk `4ee27b22`): `T/unit/story_ready.py`
and the first run's story fixture under `E/fixtures/` (kind `feature`, `demo: false`). "The frame" is `rewrite/plans/step-5/agents.md`
section 2 with `step-5/ORDER.md` section 3. Paths as in `ORDER.md`; `M`, `A` = `P/methods`,
`P/agents`; `AF`, `RL` = `T/lint/{test_agent_files,test_roster_lint}.py`; tests `L`, `U`, `X` =
`T/lint/test_agents_support_files.py`, `T/unit/test_agents_support_story.py`,
`T/cross/test_schemas__agents_support.py` (`L::x` is its `test_x`). "The six" are the new methods;
"the nine" are A5's: the six, `docs`, `repo-setup`, `demo`. **After:** seam 2; `export`. `RA` =
`RESOLUTIONS-agents.md` beside this file: the rulings SA to SF the six agent plans share.

## 1. Scope

**1.1 Built by this unit.** Six method files: for devops `ci`, `toolchain`, `observability`; for
technical-writer `docs-drift`, `claude-md`, `release-notes`. The two agent files list them. `demo`,
`repo-setup` and `ci` cite the plugin's assets, which the slice left to this build (step-5 D17).
The frame's two findings, the spec files brought to what is built, the unit's own lint.

**1.2 Already there** (read at the base). Ten agent files, each tools line with an MCP name quoted;
fifteen methods; `demo`'s Finish without the re-run sentence, `A/clerk.md` with the two sentences
of ORDER correction 3: most of both findings is built. `AF` holds the frame's sentences as
constants. `RL.METHOD_WRITE_NEEDS` names the classes the six write: `L2-b6-1` needs no row here.

**1.3 Left out, and to whom.**

| Item | Owner | Meanwhile |
|---|---|---|
| `maintain.js` dispatching `docs-drift`; fix stories from `fixable` | `wf-maintain` (4); G4b | Shipped and listed; nothing runs it (`L::drift`, `X`) |
| The clerk re-running a moved job command other than `story deliver` | `prelude` (3): D7 | The clerk follows the notice; the job is detached (item 43) |
| A story whose `impl_method` its agent does not list | G5, the plan gate: AS-1 | The agent returns `blocked` (the frame's Method sentence); `U::unknown` |
| Stamps by whether an agent returns findings, not by tier | B4a: AS-2 (D6) | `docs-drift` states table and key rule, tied to the source |
| Flag duties of `ci`, `docs`, `release-notes` | `flags-duties` (6) | The six stay within 60 lines |
| The six's rows in `AF`'s tables; `P/assets/`; the screenshot route (`S5P-N12`) | `lint-close` (6): 3.5; `export` (1); B8 | `L` holds the same checks; cited only |

**1.4 Ordinary use.** The unit reads no shell text. The six name three commands, all named by
built methods; two corpus entries are added (section 2): `vsdd -C {root} config --json` as the
technical-writer at `root` and as devops at `worktree`.

| # | Must work (the file that leads there) | Test |
|---|---|---|
| 1 to 7 | A chore or docs story reaches its agent and a method that exists and is listed: with no `impl_method` (`repo-setup`, `docs`: `V/policy/artifacts.toml`), and with `ci`, `toolchain`, `observability`, `claude-md`, `release-notes` (`R/artifacts/story.md`) | `U::served` |
| 8 | A `maintain` step: technical-writer, `docs-drift`, data `sweep-data`, no closing command (`R/workflows/maintain.md`) | `L::drift`, `X` |
| 9 | The six and the two agent files name `vsdd -C <project dir> config --json`, `vsdd -C <project dir> path <id>` and `gate green`: registered, a `vsdd` call the whole command of its Bash call | `L::commands` |
| 10 | A fix pass: both agents still list `fix-findings` | `L::lists` |
| 11 | A demo script, a scaffold, a demo CI job started from the cited asset | `L::assets` |
| 12 | `tools/build.py` stamps the two agent files; `--check` is clean | Section 8 |
| | **Must be refused** | |
| 13 | `impl_method: no-such-method`: no file, no listing | `U::unknown` |
| 14 | A tools line with an MCP name, unquoted | `L::quoted` |
| 15 | A Finish with a job gate and no re-run sentence; one with the sentence and no job gate | `L::rerun` |
| 16 | A devops method naming `paths.source`; a cited asset that does not exist | `L::paths`, `L::assets` |

## 2. Files

**New.** `M/{ci,toolchain,observability,docs-drift,claude-md,release-notes}.md`; `L`; `U`; `X`.
**Extended.** `A/devops.md`, `A/technical-writer.md` (3.3); `M/demo.md` (c1, c4), `M/repo-setup.md`
(c2): added sentences. None is on the first run's path. `TH/cases/ordinary-commands.toml`
(additive: `RA`): the two entries of 1.4, named `agents-support-<n>`; one the base blocks is
reported with the rule's tag, not added. No existing test changes. **Generated.** The stamped
regions of the two agent files, by `tools/build.py`.

**Spec files.**
- `R/topics/agent-file.md`. (a) Template: `tools` "in double quotes when it names an MCP tool";
`effort` "(low for the clerk)"; `color` "yellow for the clerk"; Inputs ends with
`AF.BLOCKED_SENTENCE`; the Method paragraph is the frame's item 5 and, for an agent that may be
handed a closing command (the builders and the four planners), is followed by the builders'
closing line, as `A/implementer.md` has it; last, the empty pair `stamped:shared`. (b) "Two more keys" gains: "A `tools` value
that names an MCP tool is written in double quotes, the whole list: the reader refuses a bare value
that holds an underscore." (c) A new section "Method files": the seven headings; the lint
(`next/tests/lint/test_agent_files.py`) as the one source of the sentences every method carries;
"a `## Finish` carries the re-run sentence exactly when its closing command is a job command".
(d) The complete example: Method and Inputs in the frame's words. `RL` reads the heading
`## The complete example` and its one `markdown` block: keep both, and run `RL`.
- `R/agents/devops.md`: D1's two sentences; the "When" of the three.
`R/agents/technical-writer.md`: for `docs-drift` it is given the sweep name and the tree root and
writes nothing; the "When" of `claude-md` and `release-notes`; D6's two sentences.
`R/agents/demo-recorder.md`: its scripts may start from `assets/demo/`. In all three, "Returns" as
built: `test_defects` in `data` (the sweep: its three fields, no gate); `files`, `unverified` and
the criteria lists in `summary`.
- `R/agents/clerk.md`, `R/topics/agent-shared-block.md`, `R/tables/severity.toml`: read back, unchanged.
- Not edited. `R/topics/research-and-browser-tools.md` is `agents-analysis`' in wave 2 (`RA`): it
adds, after the example block, "In an agent file the whole `tools` value is written in double
quotes." A finding each: `R/tables/methods.toml` (B6): a description for each of the six, its
"When". `R/topics/long-commands.md` (G1): "the job commands the clerk relays" becomes
"`story deliver`, until the relay says which command is a job" (D7).

**Not touched.** `AF`, `RL`, `T/lint/roster.toml`, `tools/`; `next/workflow-lib/`, `TW/`, `WF/`
(fenced); `A/clerk.md` (D7); `M/fix-findings.md` (`agents-builders`'); `V/policy/`, `P/assets/`;
`TH/cases/` but the hunk. Test support: `U` uses `T/unit/story_ready.py`; fixture texts are strings
in the tests.

## 3. Interfaces this unit provides

**3.1 The methods.** A step's task is the base's `brief()`: the `Method:` line, the story's
`where` line, the project directory, the closing command.

| Method | Agent | Step | Closing | `data` | Writes |
|---|---|---|---|---|---|
| `ci`; `toolchain`; `observability` | devops | `implement` of a chore story whose `impl_method` names it | `gate green` | `implement-data` | `paths.ci`; `paths.repo_config`, `paths.manifests`; all three |
| `claude-md`, `release-notes` | technical-writer | the same, of a docs story | `gate green` | `implement-data` | `paths.docs` |
| `docs-drift` | technical-writer | the docs-drift sweep of `maintain` | none | `sweep-data` | nothing |

**3.2 Content.** Each file: the seven headings, at most 60 lines. The five building methods take
word for word from `M/docs.md` the tail of `## Inputs`, from "the commands and globs, from" to its
end (M2, M1, the blocked sentence), and the four bullets of `## Finish`; before the tail come the
story path, the worktree path and what the story asks for. Their Steps begin "Read the story" and
end with the configured commands passing and a commit, as `M/repo-setup.md`'s do; only the steps
between are given here. `## Result` is `M/repo-setup.md`'s for devops, `M/docs.md`'s for
technical-writer. A sentence marked p or c stands word for word; `PD` in it stands for
`AF.PLUGIN_DIR_PHRASE` (SA), "in the plugin directory (the parent of this file's `methods`
folder)", since `${CLAUDE_PLUGIN_ROOT}` is substituted in a skill's or an agent's body only (items
73, 82). RS3 is the three bullets of `M/repo-setup.md`'s Do not, DC2 the two of `M/docs.md`'s.

- **`ci`.** When: a chore story that builds or changes the pipeline. Steps: in files of
`paths.ci`, a pipeline that runs the configured build, test, lint and format commands as
configured, keeps the test report, and pins every outside action or image to a full commit id
or digest; c3 "Where the story asks for the demo job, start from `assets/demo/demo-ci.yml`
PD."; parse each file written. p3 "A first run of the pipeline on its host is named in
`summary` as not run." `summary` also names the line `ci = "required"` of `[delivery]`, for a
person to set once the pipeline has run (D3). p1 "A command or glob missing from
`factory.toml`: `blocked`, kind `environment`, naming the line to add." p2 "A file the story
asks for outside your write scope: `blocked`, kind `spec_gap`, naming the file. Do not write it
another way." Do not: p4 "No secret value in any file: name the host's secret by reference.";
p14 "Change no setting of the repository on its host."; RS3.
- **`toolchain`.** When: a chore story that makes the configured commands run and report: version
pins, linter and formatter configuration, the test runner's configuration and its report (so
the test-harness chore: D2). Steps: run each configured command and note which fails and why;
write the configuration in files of `paths.repo_config` and `paths.manifests`; run the test
command and read the report at the path `commands.test_report` names; `summary` names a new
dependency. p1, p2. Do not: p5 "Never make a command pass by weakening it, unless the story
says so."; RS3.
- **`observability`.** When: a chore story that sets up the product's own monitoring
configuration: dashboards, alert rules, collector and exporter configuration (D1). Steps:
write the files, in `paths.ci`, `paths.repo_config` and `paths.manifests`; check each name a
file uses in the code or the product's output; p6 "A name the code does not have is named in
`summary` as unverified, never invented."; parse each file. p1, p2. Do not: p4; "Start, stop
or reset the plugin's own observability stack: a person does."; RS3.
- **`claude-md`.** When: a docs story about the project's `CLAUDE.md`, a file of `paths.docs`.
Steps: read the file as it is and the conventions file; write each fact once: what the
project is, its layout by the configured globs, how to build, test, lint and run it with the
configured commands, and where the conventions file is; p10 "Keep what a person wrote that is
still true; name each removal in `summary`." Do not: describe the factory's process, gates or
agents; p11 "A build convention belongs in the conventions file, which is not yours: name it
in `summary`."; DC2.
- **`release-notes`.** When: a docs story that asks for the notes of a release; it names the
release or the commit range, and the file to write. p12 "A story that names no release and no
commit range: `blocked`, kind `spec_gap`." Steps: read the commits of the range with git's
read commands; in a file of `paths.docs`, for a user of the product: first each breaking
change with what to do, then new behaviour, then fixes; check each statement in the code at
the head or by running it. Do not: p13 "Never edit the change log the tool renders
(`release.changelog` of the configuration)."; copy commit subjects as notes; DC2.
- **`docs-drift`.** When: the docs-drift sweep of `maintain`. Inputs: the sweep name; the tree
root; the documentation paths to compare; the source paths in scope; the commands, from `vsdd
-C <project dir> config --json`, run as the whole command of its own Bash call; a command that
reads runs as `cd <tree root> && ...`; M1's two sentences; the blocked sentence. Steps: (1) per
documentation file, list what can be checked: commands, flags, paths, names, defaults,
outputs, examples; (2) check each in the code or by a command that only reads; one that would
build or write is not run, and `summary` names the statement as unverified; (3) each statement
the code contradicts is one finding: `category` `docs`, `owner` `technical-writer`, `scope`
`system`; `severity` `medium` where a reader who follows the statement gets a wrong result,
else `low`; `key` `docs:<path>:<symbol or clause>`; `location` the documentation file, relative
to the tree root, with the line and a `quote` copied from it; `observed` what it says,
`expected` what the code does, `repro` the command or the code line, `spec_ref` empty; (4) a
finding is fixable when the code alone decides the corrected text (a renamed command, flag,
path or default), not when a person must decide what to say; p9 "`fixable` holds only keys of
`findings`." Do not: p8 "Write nothing: no file, no commit." Finish: no closing command; p7
"A path that is missing or unreadable, or a comparison that did not run, means `blocked`:
never an empty `findings` list."; p15 "No drift is `done` with both lists empty; `summary`
says how many statements you checked." Result: `step` unchanged; `head` the commit of the tree
root; `gates` empty; `data` holds `sweep` (as given), `findings`, `fixable`, all three on every
path, the lists empty on a stop; `M/docs.md`'s stop sentence.
- c1, in step 2 of `M/demo.md`: "A terminal script may start from `assets/demo/AC.tape` and a
browser script from `assets/demo/AC.spec.ts`, PD: Read it, fill every placeholder, and Write
your copy into the evidence directory." c2, in step 2 of `M/repo-setup.md`: "Where the story
lists a task runner, start from `assets/scaffold/justfile` PD." c4, ending step 1 of
`M/demo.md`: P-READY's sentence (`ORDER.md` 6.1).

**3.3 The agent files.** `A/devops.md`: `Your methods:` lists `repo-setup`, `ci`, `toolchain`,
`observability`, `fix-findings`; the description is "Builds chore stories: project scaffold, CI,
repository and toolchain configuration, and the product's monitoring configuration. Use for a
chore story and its fix passes."; the opening gains "the monitoring configuration".
`A/technical-writer.md`: `Your methods:` lists `docs`, `docs-drift`, `claude-md`, `release-notes`,
`fix-findings`; the description ends "Use for a docs story, its fix passes and the documentation
sweep."; Rules gain "Outside a story worktree you write no project file
(enforced): a sweep returns findings."; Inputs gain, before the blocked sentence, "for
`docs-drift`, the sweep name, the tree root and the documentation paths to compare"; Result gains
"For `docs-drift` there is no gate: `sweep`, `findings` and `fixable` go in `data`."

**3.4 What a step returns.** Every path carries `step`, `status`, `summary`, `head`, `data`;
`gates` holds one entry when the gate ran; `blocked` is on the blocked rows only, `spike_request`
on the last only. `data` is `test_defects: []` on every path of a building method; for the sweep,
its name and the two lists, empty unless it compared.

| Path | `status` | `blocked.kind` |
|---|---|---|
| Built and the gate run; compared, drift or none | `done` | - |
| p1; a git write the sandbox refuses (M2) | `blocked` | `environment` |
| p2, p12 | `blocked` | `spec_gap` |
| A missing input; a method not listed; p7 | `blocked` | `other` |
| An experiment is needed | `needs_spike` | - |

**3.5 For `lint-close` and the group.** `L.SUPPORT_METHODS`: per method its agent, closing gate,
data schema and whether it commits: the rows `AF`'s `METHOD_GATE`, `METHOD_DATA`,
`BUILDER_METHODS` and `COMMITTING_METHODS` lack (`docs-drift` belongs in none); they stay here
until `lint-close` takes them (`RA`). This unit changes none of `AF`'s sentences.
**Errors, messages:** no code but tests. **Changed promises:** the two method lists, read by
`AF.AGENT_METHODS` (seam 2) and by universal test 6, unchanged.

## 4. Interfaces this unit needs

**In the code at the base.**
- `AF`: `listed_methods(text) -> list`; `BLOCKED_SENTENCE`, the four `M2_*_SENTENCE`,
`ID_PATH_SENTENCE`, `M4_STOP_SENTENCE`, `FINISH_BACKGROUND_SENTENCE`, `JOB_GATE_NAMES`,
`AGENT_METHODS`. `L` loads the file by path. `AF`'s live-tree tests glob both folders, so they
hold the new files too.
- `vsdd.frontmatter.parse(text) -> dict`, `FrontmatterError`; `vsdd.policy.load("walls")`;
`vsdd.cli.dispatch.commands()`; `next/workflow-lib/finding-key.md`.
- `T/unit/story_ready.py`: `make_project(tmp_path)`, `write_caller(root)`, `run_vsdd(root, *args,
environ=None) -> (code, out, err)`. The survey's `units[0]` carries `impl_agent`, `impl_method`.
- `tools/build.py` stamps `A/*.md`; `RL` holds body 60, file 70, description 200.

**Seams.**
- Base code: `U::served` goes through the real survey. Tried at seam 1: with the story file rewritten as kind `chore`, `impl_method: ci`, `survey story --subject
S-9.01 --json` printed `impl_agent` `devops`, `impl_method` `ci`, exit 0; `docs` with
`release-notes` gave `technical-writer`.
- Seam 2, below the unit: `RA` SA. Used here: `AF.AGENT_METHODS` holds every agent's methods of
`R/tables/methods.toml`, and `AF` is one-sided: a file on disk is in the table, an agent may
list fewer, a listed method has a file; `ID_FORM` is `path` for both agents; `section`;
`PLUGIN_DIR_PHRASE`. Without it the builder stops and reports.
- `export` (wave 1; its plan, section 2): `P/assets/demo/{AC.tape,AC.spec.ts,demo-ci.yml}`,
`P/assets/scaffold/justfile`. The unit is cut after it.
- `schemas` (same wave): `P/schemas/sweep-data.schema.json` as its plan's 3.1 gives it: `sweep` (a
string), `findings` (an array of `finding.schema.json`), `fixable` (an array of strings), each
required. Stood in by a tuple in `L::drift`; cross test `X`.
- `lint` (same wave) keeps the names above; 3.5 waits for `lint-close`. `agents-builders` keeps
`M/fix-findings.md` and its sentence for a kind with no red gate.
- Wave 1, promises behind "(enforced)": `write-scopes` check 6, the class grants, `gate-guard` P12.

**One home for each fact.** The frame's sentences and job gates: `AF`. The key rule:
`next/workflow-lib/finding-key.md`. Write classes and story kinds: `V/policy/`. A section is read
with `AF.section`; a key is named as the built methods name it (`paths.<class>`: `RA`). New shared
name: `L.SUPPORT_METHODS`.

**Facts about tools.** `vsdd.frontmatter.parse` on `tools: Read, mcp__context7__query-docs` raises
"is a YAML number spelling; quote it to keep it as text"; quoted, it returns the string (run at
seam 1). That Claude Code reads the quoted list is in no platform item (open question 2).

## 5. Design decisions

- **D1.** `observability` is the product's monitoring configuration, built in a chore story in
the classes the devops row grants. That row holds no `obs` command (`operator` is the main
row's), so "runs the observability stack" cannot mean `vsdd obs`. `R/agents/devops.md` says
"the product's monitoring configuration" there, and adds "The plugin's own stack is started
by a person ([[command:obs]])." Open question 1.
- **D2.** The test-harness readiness chore is `toolchain`: `R/workflows/plan.md` names three
chores and the kind row three methods.
- **D3.** No file says who sets `delivery.ci` after a CI chore, and devops may not edit
`factory.toml`: `ci` names the line in `summary`. AS-3, for S1 and G4a. p14: branch
protection is the repository's (D38).
- **D4.** `claude-md` writes facts only: agents do not load `CLAUDE.md`, so process stays with
the plugin and conventions with the architect's file. **D5.** `release-notes` runs in a docs
story before the release; the change log is the tool's.
- **D6.** `docs-drift`: `scope` `system`; severity by the one rule of 3.2; the key is the
source's form with the category fixed, held by a test that loads the source.
`R/agents/technical-writer.md` carries both. AS-2 (B4a), the group's one finding on stamping:
"stamp the severity table and the key rule by whether an agent returns findings, not by tier: the
technical-writer returns findings and gets neither; the holdout-evaluator gets both and assigns no
severity".
- **D7.** `A/clerk.md` is not changed: it is on the first run's path and the lint pins its two
sentences, which cover `story deliver`. The clerk cannot know which other command is a job;
the relay can. Handed on (section 6).

**5.1 When it cannot measure, and input it does not expect.** A file of the unit, the walls row
or a constant of `AF` missing or unreadable: the test fails, naming it; nothing is skipped
(`L::methods`, `L::paths`). An agent file the reader refuses: a failure naming file and line
(`L::quoted`). Held by `L::pinned`: a step that cannot compare, or lacks a path, is `blocked`, never
an empty list (p7); a missing command, glob or grant, or no range, is `blocked` with the line or
the file (p1, p2, p12); a name the code does not have is named, never invented (p6). No `except` in
the unit's code.

**5.2 Kill points and shared state.** None in code: the tests write nothing. A killed step is
started again by the prelude; each building method reads the tree before it writes.

**5.3 Destructive actions.** None in code. `claude-md`, `ci` and `toolchain` change files a
person owns: in the story worktree only (`write-scopes` check 6), under review, behind
`delivery.protected_paths`; p10 and p5 are the methods' own rules.

**5.4 Text the unit reads but does not control.** One surface, closed: `L::rerun` reads the `##
Finish` of every method on disk, other units' included. (1) A lint verdict, an early block;
`AF`'s own test measures the same over its table. (2) Grammar: the literal `gate <name>` with
`<name>` in `AF.JOB_GATE_NAMES`. (3) Anything else is "no job gate": the sentence must then be
absent, so a method that words its gate another way fails loudly. (4) Row 15. (5) None.

## 6. Findings

**`L2-c2-b6-fix-1`.** (1) Every tools line with an MCP name is quoted: confirmed built in the ten
files; `L::quoted` holds every agent file on disk. (2) `R/topics/agent-file.md`: spec text, section
2 (a), (b). (3) `R/topics/research-and-browser-tools.md`: `agents-analysis` writes the sentence of
section 2. (4) A looser reader: rejected, as the entry says the design did. Outcome: `fixed` if the
builder finds (3) in the file on its base; else `left-for-builder`, "Built here: 1, 2; remainder
for A3 (`agents-analysis`): the sentence of (3)".

**`probes-4-apply-C2-3`.** (1) to (3) The re-run sentence only under a job gate, `demo` without
it, the clerk's two sentences: confirmed built, by `AF`'s two tests of them; built here for the
six and held over every method by `L::rerun`. (4) Spec: `R/topics/long-commands.md` already says
"whose closing command is a job command"; `R/topics/agent-file.md` gains the rule, section 2 (c).
(5) The job commands the relay will send beyond `story deliver`: not built (D7). Outcome:
`left-for-builder`, "Built here: 1
to 4; remainder for B4a (`prelude`): `relay()` in `next/workflow-lib/prelude.js` adds 'This command
is a job.' to the task of a job command; the rule in `A/clerk.md` and
`AF.CLERK_BACKGROUND_SENTENCES` become 'If the call is moved to the background and your task says
the command is a job, run the same command again: it re-attaches. Otherwise wait for it, as the
notice says.'; a harness test that the relay of `story deliver` carries the line and that of
`survey` does not; break: drop the line".

Not this unit's: `P3BLD-24` (A5's list) is brief edits, the orchestrating session's; `S5P-N2`
(`schemas`): the three "Returns" are corrected here. The unit writes, in
`extra-widen-agents-support.json`: AS-1 to AS-3 and the two spec findings of section 2.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `L::methods` | The five building methods: title; the four M2 sentences and M1 in Inputs; `gate green` and the re-run sentence in Finish; `` `test_defects` `` and the stop sentence in Result. The six: at most 60 lines | Drop the sandbox sentence from `M/ci.md` |
| `L::drift` | `docs-drift`: no `gate ` and no re-run sentence in Finish; the three field names in backticks in Result; its key form is `finding-key.md`'s with `<category>` replaced by `docs` | Add `gate green` to its Finish |
| `L::lists` | Each agent's `listed_methods` is the five of 3.3 and `AF.AGENT_METHODS[name]`, as sets | Remove `ci` from `A/devops.md` |
| `L::rerun` | 5.4 over every method on disk; a fixture with gate and sentence passes, then the two of row 15 fail | Add the sentence to `M/demo.md` |
| `L::quoted` | Row 14 over every agent file on disk, with the shipped reader; the fixture line passes quoted and raises `FrontmatterError` bare | Unquote `A/demo-recorder.md`'s tools line |
| `L::paths` | Each `paths.<class>` the nine name is an unsuffixed `write` class of the agent's row in `walls.toml` (`_` for `-`); row 16's fixture fails | `paths.ci` to `paths.source` in `M/ci.md` |
| `L::assets` | Each `assets/` path the nine cite exists under `P/assets/`; c1 to c3 name the four files; row 16's fixture fails | `AC.tape` to `AC.tap` in `M/demo.md` |
| `L::pinned` | p1 to p15, c1 to c4 (PD read from `AF`), each in the file and section 3.2 gives | Delete p7 |
| `L::commands` | Row 9, over the backticked spans that begin `vsdd `, `gate ` or `git ` | Add `` `vsdd obs up` `` to `M/observability.md` |
| `U::served` (seven cases) | Rows 1 to 7, through the real survey and `AF.listed_methods` | Delete `M/ci.md` |
| `U::unknown` | Row 13: the survey names the method; the same check finds no file, no listing | Add the name to `A/devops.md` |
| `X::sweep_fields` | The shipped schema's three properties, its `findings` a list of `finding.schema.json`; each property and `required` name in backticks in the Result | Rename `fixable` in the method |

Environment: `L` and `X` read shipped files and write
nothing; `U` builds under `tmp_path` through `story_ready`, starts no process of its own, and
writes story files valid under `catalogue` 3.1 (`id` and `title` quoted). No test reads
`rewrite/spec`, commits or waits. `X` is not run.

## 8. Order of work, and what the builder returns

**Before.** On the base: seam 2 with SA, and `export`; the plan corrected for what wave 1 built.

**Steps.** (1) Write `L` and `U`; see them fail. (2) The six. (3) The two agent files, then
`tools/build.py`. (4) c1, c2, c4; the corpus entries. (5) The spec files, then `RL`. (6) `X`. (7) From
`next/`: `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` over `L`, `U`, `AF`, `RL`,
`tests/lint/test_build.py`, `tests/hooks/test_ordinary_commands.py`; from the root `python3 -B
rewrite/tools/spec_lint.py`; then the checks of `ORCHESTRATION.md` 3.

**Must not touch.** What section 2 lists; an existing sentence of `M/demo.md` or
`M/repo-setup.md`; a tools line.

**Returns.** The template's seven items; in the read-back, the seven spec files and a search of
`rewrite/spec` for "runs the observability stack"; the two outcomes in parts; `X`, not run.

**Open questions.** (1) For the user: D1's reading of `observability`. If devops is to run the
plugin's stack, its wall row needs the `obs` commands and the method is rewritten. (2) A probe: an agent whose quoted tools line names an MCP tool can call `Read`; the
first real run shows it for the implementer. A no changes the quoting rule and the lint's reader.
