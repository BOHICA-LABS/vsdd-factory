# Unit plan: `agents-builders` (wave 2, package A4)

Brief `rewrite/spec/packages/A4.md`. Implements `SP/agents/{implementer,test-writer,verifier}.md`; read
with `SP/topics/{agent-file,tool-sets,gates,story-script}.md`,
`SP/tables/{methods,step-methods,config-keys}.toml`, `SP/commands/gate-{red,green,release}.md`.
Base: trunk `f8db295b` with seam 1 (`49c010cb`). Builds on `rewrite/plans/step-5/agents.md`: the frame
of its section 2 and M1 to M5, as the base's files and lint hold them. The checkout's uncommitted work
touches none of this unit's files; what a step is given is taken from `SP/topics/story-script.md`, not
from the uncommitted `story.js`.

Abbreviations: `ORDER.md`'s (`P`, `T`, `SP` = `rewrite/spec`); `M` = `P/methods`; `AG` = `P/agents`;
`af` = `T/lint/test_agent_files.py`; `tb` = `T/lint/test_agents_builders.py`, `tb::x` its test `test_x`;
`cfg` = `vsdd -C <project dir> config --json`, always written out in a shipped file; `RA` =
`RESOLUTIONS-agents.md` beside this file, with the rulings SA to SF that the six agent plans share.
**After:** seam 2 only.

## 1. Scope

**1.1 Built by this unit.** The ten methods of A4 that the story path did not need: `ui-tests`,
`e2e-tests` (test-writer); `ui-implementation`, `data-migration`, `sdk-generation` (implementer);
`fuzzing`, `mutation`, `security-scan`, `performance`, `clone-fidelity` (verifier). The three agent
files list their whole method sets; one lint file holds it all.

**1.2 Already there** (read at the base). The three agent files (45, 45 and 43 lines), whole but for
the list after `Your methods:`. Nine of A4's methods: `failing-tests`, `regression-test`,
`equivalence-tests`, `test-fixes`, `tdd`, `fix-findings`, `port-translation`, `service-clone`, `proofs`.
`af`, the frame's checker. The story keys `impl_method` and `tests_method` in `artifacts.toml`.

**1.3 Left out, and to whom.**
- The flag duties (`SP/tables/flag-duties.toml`): `flags-duties` (6), as sections of these files (D8).
  No refusal here: until `flags-core` the story row has no `flag` key.
- The frame, the shared block, `probes-4-apply-C2-3`: `agents-support` (A1).
- A harness scenario that dispatches one of the ten: `story-rest` (W2); `T/workflows` is fenced.
  `tb::frame` and `tb::lists` hold the four facts universal test 6 asserts.
- Whether a story's `impl_method` names a method of its agent (N5). The refusal is built, in the agent
  file: "A method not in this list, or a missing file, means blocked".
- How `gate wave` finds a fidelity harness: `wave-checks` (N2). `clone-fidelity.md` names no command.

**1.4 Ordinary use.**

| | Must work | Cited | Test |
|---|---|---|---|
| W1 | A step whose prompt starts `Method: <m>.`, for each of the ten: the file exists, its agent lists it, its Finish names the closing gate, its Result the data field | `story-script.md` | `tb::frame`, `tb::lists` |
| W2 | `cfg` prints, under `config`, each key the eleven files name (`paths.<class>`, `commands.<key>`, `mutation.kill_rate`), and the line C1 asks for once added | the Inputs | `tb::config_keys` |
| W3 | `gate red`, `gate green`, `config`, `path` are in a group the method's agent holds | `walls.toml` | `tb::grants` |
| W4 | Each `mcp__storybook__<tool>` a method names is in the tools line of its agent | `tool-sets.md` | `tb::storybook` |
| W5 | Every `vsdd` subcommand the eleven files name is registered | L-XREF | `tb::words` |

| | Must be refused | Test |
|---|---|---|
| R1 | A method the agent file does not list: the list is exact, a name with a digit included | `tb::lists`, `tb::reader` |
| R2 | A write outside the agent's classes: each method's first Do-not bullet names them | `tb::write_lines` |
| R3 | The verifier running the measuring command | `tb::no_measure` |
| R4 | Work without the command or glob it needs (C1); an id `vsdd path` cannot place (C3) | `tb::sentences`, `tb::unplaced` |
| R5 | A migration against a data store the test run did not start; a generated file edited by hand; `vsdd env start` by the test-writer | `tb::sentences` |

The corpus: none; the unit ships no rule and reads no shell text.

## 2. Files

**New.** `M/{ui-tests,e2e-tests,ui-implementation,data-migration,sdk-generation,fuzzing,mutation,security-scan,performance,clone-fidelity}.md`
(section 3); `T/lint/test_agents_builders.py` (section 7).

**Extended.**
- `AG/test-writer.md`, `AG/implementer.md`, `AG/verifier.md`: only the names between `Your methods:` and
  its full stop, in 3.1's order. No other byte; no test of theirs changes.
- `M/proofs.md`: one line added as the last of `## Steps`: "`commands.proofs` runs the harness, in a
  gate." and C1.

**Generated.** The stamped regions of the three agent files (`tools/build.py`; unchanged, seen).

**Spec files.** `SP/agents/test-writer.md`, "Methods": after `e2e-tests`, "(journeys through the running
product, which the tests start themselves)". `SP/agents/implementer.md`, "Methods": after
`data-migration`, "(a new versioned migration with its way back)". `SP/agents/verifier.md`, "Methods",
added: "Each method names the configured command whose check runs its harness: `commands.proofs` for
`proofs` and `fuzzing`, `commands.mutation`, `commands.scan`, `commands.bench`; `clone-fidelity` names
none. The verifier builds a harness and never runs that command." In all three, "Returns in `data`"
as built (`S5P-N2` part 2, D5): `test_defects` and `resolutions` in `data`; `tests_added`, the
criteria lists, `spec_gaps`, `concerns`, `harnesses` and `not_buildable` in `summary`.
`step-methods.toml` (B6): N3.

**Not touched.** `M/fix-findings.md` (A4's and A5's agents list it; this unit owns it and changes
nothing); the other built methods; `af` (seam 2 gives `listed_methods` the digit: SA);
`T/lint/test_roster_lint.py`, `roster.toml`; `T/workflows/`; the policy tables; `workflow-lib/`. A
defect there is a finding.

Test support: `T/unit/_repo.py::make_project`; no fixture file.

## 3. Interfaces this unit provides

### 3.1 The steps the ten serve

| Methods | Agent, and its list | Stage, selected by | Closing | Data schema |
|---|---|---|---|---|
| `ui-tests`, `e2e-tests` | test-writer: `failing-tests`, `regression-test`, `equivalence-tests`, `test-fixes`, `ui-tests`, `e2e-tests` | `tests`; the story's `tests_method` (kinds `feature`, `fix`, `port`) | `gate red` | none: `data` is `{}` |
| `ui-implementation`, `data-migration`, `sdk-generation` | implementer: `tdd`, `fix-findings`, `port-translation`, `ui-implementation`, `data-migration`, `sdk-generation`, `service-clone` | `implement`; `impl_method` (`feature`, `fix`, `port`, `facade`) | `gate green` | `implement-data` |
| `fuzzing`, `mutation`, `security-scan`, `performance`, `clone-fidelity` | verifier: `proofs`, `fuzzing`, `mutation`, `security-scan`, `performance`, `clone-fidelity`, `fix-findings` | `implement`; `impl_method` (`harness`) | `gate green` | `implement-data` |

These rows stay in `tb` until `lint-close` takes them into `af.METHOD_GATE`, `METHOD_DATA` and
`BUILDER_METHODS` (`RA`). They are the values `agents-architect`'s `story` method names for the two
keys: that unit is cut after this one, and its lint holds each name to the agent file's list.

### 3.2 What a step with one of the ten returns

Every path carries `step`, `status`, `summary`, `head`, `gates`, `data`; `data` holds exactly the schema's
fields on every path: `test_defects` for the eight implement methods, nothing for the two tests methods.

| Path | `status` | `gates` | `data` | Also |
|---|---|---|---|---|
| The closing gate passed, or still fails after two more runs (M3) | `done` | its last output | `{}`, or `test_defects: []` | `head` = the gate's `sha` |
| `pending` | no end: the same command again | | | |
| A wrong frozen test (the implementer's three) | `blocked` | what ran | `test_defects` listed | kind `other` |
| C1; no recording or description path; git refused by the sandbox | `blocked` | what ran | `[]` or `{}` | `environment` |
| C3; an unsatisfiable contract; description and contract differ | `blocked` | what ran | the same | `spec_gap` |
| Another required input missing | `blocked` | `[]` | the same | `other` |
| A question only an experiment settles | `needs_spike` | what ran | the same | `spike_request` |

`blocked` only with status `blocked`, `spike_request` only with `needs_spike`; a method never returns
`failed`. Held by `tb::siblings` (Finish and Result are the sibling's, byte for byte) and `tb::frame`.

### 3.3 The frame of the ten

Headings as built (`af.METHOD_HEADINGS`); at most 60 lines a file (D8). Each has a **sibling**:
`failing-tests` (the two tests methods), `tdd` (the implementer's three), `proofs` (the verifier's five).
From the sibling, word for word: `## Inputs` from "Run that command as the whole command of its own Bash
call" (in `proofs.md`: "run that command ...") to its end, and everything from `## Finish` to the end of
the file. Before that, `## Inputs` is the sibling's list plus the entry's inputs and `KEYS`, "from `cfg`".
New common text, each word for word:

- **C1**, the last line of `## Steps` (the sentence of `M/repo-setup.md`): "A command or glob missing from
  `factory.toml`: `blocked`, kind `environment`, naming the line to add."
- **C2**, the first bullet of `## Do not`. Test-writer: "- Write outside `paths.tests`, but for a
  stub in `paths.source` before the red gate (enforced)." Implementer: "- Write outside
  `paths.source` and `paths.manifests` (enforced)." Verifier: "- Write outside `paths.harness` and
  `paths.tests` (enforced)."
- **C3**, in `## Inputs`, straight after the sibling's "which prints the path alone; run it as the whole
  command of its own Bash call.": "An id the tool cannot place means `blocked`, kind `spec_gap`, naming
  the id."
- **C4**, the two UI methods: "With no Storybook tool, read Storybook's `index.json` instead; with neither,
  work from the screens and the components that exist, and say so in `summary`."
- **C5**, the verifier's four with a key, a Do-not bullet: "- Run `commands.<key>` yourself: a gate
  runs it as a job."

A key is written as the built methods write it: `` `paths.<class>` ``, `` `commands.<key>` ``,
`` `mutation.kill_rate` ``, with no `config.` prefix (`RA`). No file names a toolchain's program
(`SP/topics/gates.md`); Storybook is named by its tools.

### 3.4 The ten

**Keys** (`KEYS`), named in `## Inputs` in that form; below, "the tests glob", "the run command" and
the like stand for them. `ui-tests`: `paths.tests`. `e2e-tests`: `commands.run`,
`paths.tests`. `ui-implementation`: `commands.ui_check`. `data-migration`, `sdk-generation`:
`paths.source`. `fuzzing`: `commands.proofs`, `paths.harness`. `mutation`: `commands.mutation`,
`mutation.kill_rate`, `paths.harness`, `paths.tests`. `security-scan`: `commands.scan`,
`paths.harness`. `performance`: `commands.bench`, `paths.harness`. `clone-fidelity`: `paths.harness`.

**By group.** `## When`: "The `<stage>` step of a story whose `<key>` is `<name>`.", then what it
makes. C1 ends every `## Steps`; every `## Do not` starts with C2. The two tests methods give all their
steps. The others give the steps between their sibling's first and last, numbered from 2; a "(1)"
replaces the first or, as "And ...", extends it. The implementer's three: first and last are `tdd`'s
steps 1 and 3; after C1, `tdd`'s two sentences (a wrong frozen test; an unsatisfiable contract); Not
ends with `tdd`'s three bullets. The verifier's five: first and last are `proofs`' steps 1 and 3; C5
follows C2 (but in `clone-fidelity`).

- `ui-tests`. Inputs: the story's `screens`, each id through `vsdd path`. (1) Read the story, each
  `AC-<N>`, its contract, the screens. (2) `mcp__storybook__get-storybook-story-instructions` before
  writing a story file; `mcp__storybook__list-all-documentation` for the components that exist; C4. (3)
  Per criterion one component test or more in the tests glob, named with `ac<N>` then a non-digit: each
  state the criterion or its screen names, and what a keyboard or a screen reader meets where the
  criterion says so; one that passes by design carries `green_by_design` or `wiring`. (4) The stubs the
  tests import, in the words of `failing-tests`' step 3. (5) Run the suite: each new test is in the
  report and fails on an assertion or the stub's error, none on a build error; one the report lacks is
  a command missing. Commit. Not: implement a component; write a test that only records what is rendered.
- `e2e-tests`. (1) Read the story, the criteria, the contracts. (2) Per criterion the journey it states,
  through the product's own surface: the start, the steps, the end a user can observe; named as above.
  (3) The tests start the product in a fixture: the run command with a free port in `VSDD_PORT`, waited
  for with a bound, stopped when the run ends; `vsdd env start` is not yours. (4) Stubs, so that the
  product builds and starts. (5) As `ui-tests` (5); a product that did not start is a build error. Not:
  implement; wait a fixed time; call a real outside service; assert on internals.
- `ui-implementation`. Inputs: the screens. (1) And the screens. (2)
  `mcp__storybook__list-all-documentation`, `mcp__storybook__get-documentation`: use a component that
  exists before writing one; C4. (3) `tdd`'s step 2; every state the screen lists; each control reached
  by keyboard and named for a screen reader. (4) `mcp__storybook__preview-stories`, where it is there,
  for each variant. (5) Where the story has `ui`, run the UI check command: its green gate does. Not:
  add a component the project has.
- `data-migration`. (2) A new versioned migration file where the project keeps them, never an edit of
  one the story's base holds; forward and back, unless a criterion says it cannot be undone, and then
  the summary says so. (3) Existing data is carried by the migration; a column or table goes only where
  a criterion names it. (4) `tdd`'s step 2. Not: "Connect to a data store the test run did not start."
- `sdk-generation`. Inputs: the API description's path, as the story file gives it (none given:
  `blocked`, kind `environment`). (1) And the description. (2) Generate the client with the generator
  the manifests name, into the directory the story names; one you add is a dependency, named in
  `summary`. (3) Change generated output only through the generator's configuration or templates, or in
  code beside it. (4) Generate twice: the second run changes no file. Description and contract differ:
  `blocked`, kind `spec_gap`. Not: "Edit a generated file by hand."; change the description; put a
  credential in an example.
- `fuzzing`. (2) Per property a fuzz target under the harness glob, for code that takes input it does
  not control; it asserts the property, not only that nothing crashes; a small seed corpus beside it.
  (3) An input that crashes while you build stays in the corpus and is reported in `summary`; the defect
  is not yours. Not: `proofs`' two bullets.
- `mutation`. (1) Read the story and the modules it names. (2) Under the harness glob, what the mutation
  command needs to run over them; nothing left out but generated code and what the story names. (3) Per
  surviving mutant the story lists, the test that kills it, in the tests glob; one no test can kill is
  `not_buildable`, with the reason. Not: leave out a module or a mutant to raise the rate; edit product
  source.
- `security-scan`. (2) The scanner's configuration and the project's own rules under the harness glob,
  one rule a property, each with a file it must flag and one it must not. Not: silence a finding (an
  ignore comment, a left-out path, a lower severity); edit product source.
- `performance`. (1) Read the story and each budget it names. (2) Per budget a benchmark under the
  harness glob that measures what the budget names, on inputs of fixed size and seed, the set-up outside
  the measured part. (3) It reports numbers and holds no threshold: the gate compares. Not: shape the
  input to meet a budget; edit product source.
- `clone-fidelity`. Inputs: the recording's path, in `service-clone`'s words. (1) Read the story, the
  service's contract, the recording, the fake. (2) Under the harness glob, the harness that sends each
  recorded request to the fake and compares the answer with the recorded one, field by field; a field
  that differs on every call is named in the harness with the reason and compared by form. (3) A
  contract clause the recording has no request for: `not_buildable`. Not: change the fake or the
  recording; call the real service; drop a recorded case the fake fails.

**Errors.** None: no code interface. **Messages.** C1's remedy is a line in `factory.toml`:
`tb::config_keys` sets one and sees it. **Changed promises.** None: the reader's digit is seam 2's.

## 4. Interfaces this unit needs

**In the code at the base** (each opened). `af`: `listed_methods(text) -> list`,
`method_file_problems(methods: dict) -> list`, `word_problems(paths)`, `subcommand_problems(paths)`, and
the tables `AGENT_METHODS`, `METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`, `COMMITTING_METHODS`, which
the checker reads at call time. `vsdd.policy.load("walls")`: a row's `vsdd` and `write` lists,
`[callers]`. `P/py/launch.sh cli`. `tests.unit._repo.make_project(tmp_path) -> Path`,
`set_keys(root, section, **values)`. `tools/build.py`.

**Seams.**
- Seam 2, **below this unit: `RA` SA.** At the base `af` fails once a new method file or listed name
  exists. Used here: `AGENT_METHODS: dict[str, list[str]]` holds the three agents' whole sets; a listed
  name must be in the table and have a file, and a table name with no file is no problem;
  `listed_methods` reads `[a-z0-9-]+`, so `e2e-tests` is read; `ID_FORM` is `path` for the three;
  `section(text, heading)`; `METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS` unchanged.
- `lint` (same wave): nothing of it is needed. The rows of 3.1 stay here: `tb` runs the checker under
  its own (`mock.patch.dict`, `mock.patch.object`; tried), and `tb::table` holds the two together.
- `wave-checks` (same wave): how the fidelity check finds a harness (N2).
- `catalogue` (wave 1, its 3.1): `vsdd path` answers for a `screen` id. Until then C3 makes the call a
  `blocked`.
- `agents-support`: the frame as the base holds it; a changed M sentence is copied by the sibling rule.
- No cross test: this unit calls no code of a unit built at the same time.

**One home.** The method sets: `af.AGENT_METHODS`; `tb.SET` is A4's exact view, tied by `tb::table`. The
frame's sentences: `af`'s constants, imported. The grants: `walls.toml`, read. New shared names: C1 to
C5, `KEYS` and the rows of 3.1, homed in `tb`. A section is read with `af.section`.
`test_roster_lint._grant_parts` is an underscore name: `tb` reads a grant's class with one split
until `lint` publishes `grant_parts` (`RA`).

**Facts about tools** (run in a `mktemp -d` copy of the stack's top, `.venv/bin/python -B -m pytest`).
- At the base, with `M/fuzzing.md` added or a list edited, `af`'s exact-set tests fail; and
  `af.listed_methods` of the edited `test-writer.md` printed `['failing-tests', 'regression-test',
  'equivalence-tests', 'test-fixes', 'ui-tests']`: `[a-z-]+` drops `e2e-tests`. Hence seam 2's SA.
- After the edits `tools/build.py --check` printed "all generated copies are current".
- In a `make_project` project `config --json` exited 0 with `ok`, `config`, `hook_problems`, every key
  of `KEYS` there; `path BC-1.01.001` exited 1 with "vsdd path: no contract artifact ...". With `HOME`
  set to the project root `config` exits 2, so the tests set `HOME` beside it.
- Registered at the base: `config`, `path`, `gate red`, `gate green`, `env start`; no `list`.
- Platform item 43: a call past its Bash timeout is moved to the background and killed at the step's
  end. Item 10: a listed MCP tool is called from a step; an unknown spelling is dropped silently.

## 5. Design decisions

- **D1.** The set is `SP/tables/methods.toml`'s for the three agents. `security-scan` has no row in
  `step-methods.toml`; it is reached as L-METHOD's last clause says, by `impl_method` (N3).
- **D2.** Content: what the gates read, and the working rules of the old skills.
- **D3.** A verifier builds and never runs the measuring command: its own rule ("You measure nothing; the
  gates do"), and a mutation or fuzz run outlasts a Bash call (item 43). Each method names the key its
  harness runs under, so that an unset one stops the step early (C1): `proofs` for `fuzzing` too, since
  `formal` blocks on a failing proof or a crashing fuzz target (`gate-release.md`) and no other key
  fits; nothing names a fidelity command. Changes `SP/agents/verifier.md`.
- **D4.** C1 is `repo-setup`'s sentence, the same in every method.
- **D5.** `data` holds declared fields only (step 5, D13; `RA` SB: no script reads another field of
  the ten); the rest goes in `summary`.
- **D6.** One checker: `tb` runs `af.method_file_problems` under the unit's rows and writes no second
  frame check; once `lint` adds the rows the patch changes nothing.
- **D7.** E2E tests start the product in their own fixture: the test-writer's row holds no `env` group.
- **D8.** At most 60 lines of the 150 a file: room for the sections of `flags-duties` and `hand-commits`
  (6). No agent or method file has a D36 section.
- **D9.** No screen or property path reaches a step (N4): the methods resolve ids with `vsdd path`.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| One of the ten files is absent | `tb` fails naming it; never skipped | `tb::frame` |
| A method with no C2 bullet, or two | a problem "no write line", not an empty set | `tb::write_lines` |
| An agent's row lacks `vsdd`, or the table `[callers]` | a problem naming the row | `tb::grants` |
| `cfg` exits non-zero, or lacks a key a method names | the test fails with the output, or the key | `tb::config_keys` |
| In a method: a missing input; an unplaced id; an unset command | `blocked`: `other`; C3; C1 | `tb::siblings`, `tb::sentences` |
| A project path with a space | M2's sentence is A1's; the ten add no path form | - |

No broad `except` in `tb`.

**5.2 Kill points and shared state.** None: the unit ships text and a lint. A step killed between its
commit and its closing gate is run again, and the gate measures the head.

**5.3 Destructive actions.** None in code. A method could lead to one, a migration run against real
data: R5's sentence, pinned.

**5.4 Text the unit reads but does not control.** None: `tb` reads the unit's own files and two shipped
tables. No open surface.

## 6. Findings

**`L2-b6-1`** (minor; A4, B6). Parts: (1) when an agent package widens its method set, the need rows of
L-KIND change with it; (2) a third reader of the need table moves it into a shipped table.
- (1), A4: built here. No row changes: each of the ten writes only classes its agent's row grants, and
  `tb::write_lines` fails the day one names another, saying to extend `walls.toml` and the need rows
  together.
- (1), A5: `agents-support`, for its six methods.
- (2): not met; `tb` reads `walls.toml`, never the need rows. It stays B6's rule.

Outcome: `left-for-builder`. "Built here: A4's ten methods held within their agents' grants by
`tb::write_lines`; no need row changes. Remainder for A5: the same check over its methods. Remainder for
B6: part 2."

`probes-4-apply-C2-3`: `agents-support`'s; see 1.3.

The unit writes, in `extra-widen-agents-builders.json`:
- **N2** (G6a). Nothing says how the fidelity check of `gate wave` finds and runs a harness.
  `gate-wave.md` states it; `clone-fidelity.md` then gains its key and C5.
- **N3** (B6). `step-methods.toml`, the story `implement` note, lacks `security-scan`.
- **N4** (S3, W2). The story unit carries no screen and no property paths, as `S5P-N1` found for the
  conventions. G6b: nothing says how `formal` learns that a property has a harness.
- **N5** (G5). `impl_method` and `tests_method` are free strings: `gate plan` holds each to the list in
  the stage's agent file. Until then the step returns `blocked`.

## 7. Tests

All in `tb`. `E` = the ten files and `proofs.md`.

| Test | Proves | Break |
|---|---|---|
| `frame` | Each of the ten exists, has at most 60 lines, and `af.method_file_problems` under the rows of 3.1 is empty | Delete `## Do not` from `mutation.md` |
| `frame_bites` | `fuzzing.md` with `test_defects` out of backticks is reported under the rows and not without them | Drop `fuzzing` from the data rows |
| `lists` | `af.listed_methods` of each agent file equals 3.1, in order | Drop `mutation` from `verifier.md` |
| `reader` | `listed_methods` of "Your methods: `e2e-tests`, `tdd`." gives both names (SA, on the base) | In a scratch copy of `af`, `[a-z0-9-]` back to `[a-z-]` |
| `table` | `af.AGENT_METHODS[a]` lies within `SET[a]`; a row `af`'s three tables hold for one of the ten is 3.1's | Drop `fix-findings` from `SET["verifier"]` |
| `siblings` | From `## Finish` to the end each file equals its sibling, and holds its common Inputs sentences | Change the `data` sentence of `fuzzing.md` |
| `sentences` | C1 in `E`; C3 in the ten, after its anchor; C4 in the two; R5's three sentences | Remove C1 from `e2e-tests.md` |
| `write_lines` | One C2 bullet a file; its classes are the agent's of 3.3, within the row's `write` in `walls.toml`; a line naming `paths.manifests` for the verifier is reported, the same line with `paths.tests` is not | Add `paths.manifests` to `fuzzing.md` |
| `grants` | W3 over the real table; a copy without `story-gate` in the verifier's row is reported | Remove the group test |
| `config_keys` | Through `launch.sh cli`: every backticked `paths.`, `commands.` or `mutation.` token of `E` resolves under `config` in the printed object, and none begins `config.`; each method names its `KEYS`; after `set_keys(root, "commands", proofs="make proofs")` the object shows it | Write `commands.fuzz` in `fuzzing.md` |
| `unplaced` | Through `launch.sh cli`: `path SCR-404` exits non-zero and prints a `vsdd path:` line | Make `cmd_path` answer `ok` for an unknown id |
| `storybook` | W4 | Name `mcp__storybook__run-story-tests` in `ui-tests.md` |
| `words` | `af.word_problems` and `af.subcommand_problems` over `E` are empty; none holds `cargo`, `npm`, `pytest` or `semgrep` | Write `vsdd env` in `e2e-tests.md` |
| `no_measure` | C5 with the method's key in the four; `clone-fidelity.md` holds no `commands.` token | Delete the bullet from `mutation.md` |

No rule here is a count or a threshold. Environment: `tmp_path` only; the two launcher tests pass
`stdin=DEVNULL`, `timeout=120` and the environment `HOME` (a directory beside the project), `PATH`,
`LC_ALL=C`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`; `tb` imports the checker with
`import test_agent_files as af` (tried). No test reads `rewrite/spec`.

## 8. Order of work, and what the builder returns

Before the start: seam 2 on the stack, with SA. If `af` still holds the two-sided table, or
`tb::reader` fails on the base, stop and report: write no second reader, edit no line of `af` and bend
no file to the lint.

1. `tb::reader`, against the base.
2. The three lists in `AG/`; `tools/build.py`; `tb::lists`.
3. The ten files, a sibling group at a time; the line in `M/proofs.md`; `tb` whole.
4. The three spec files; `python3 -B rewrite/tools/spec_lint.py`.
5. While working: `uv run --no-sync python -m pytest -q tests/lint`. Before reporting, every check of
   `../ORCHESTRATION.md` section 3.

Not touched: section 2's list. No commit, branch or push.

Return the seven items of the template's section 8: each test of section 7; each break and the test
that failed on it; each departure, also as a finding; the three spec files read against the shipped
files; what each check printed; `L2-b6-1` in its parts, and N2 to N5; no cross test, and any need of a
same-wave unit met while building.
