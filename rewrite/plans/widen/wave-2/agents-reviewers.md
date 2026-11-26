# Unit plan: `agents-reviewers` (wave 2, group Agents)

Packages A6a, A6b (`SP/packages/A6a.md`, `A6b.md`). Spec: the six files `SP/agents/<reviewer>.md`;
`SP/topics/{agent-file,method-files,tool-sets,convergence,holdout-findings,walled-findings}.md`;
`SP/tables/{methods,step-methods}.toml`; `SP/workflows/*.md`; `SP/skills/review.md`;
`SP/rules/step-results.md`. Base: trunk `f8db295b` with seam 1 (`49c010cb`). Neither seam 1 nor the
uncommitted step 6 files touch `P/agents`, `P/methods` or the agent lint: planned against the commit.
Builds on `rewrite/plans/step-5/agents.md`. `P` = `next/plugins/vsdd-factory`, `SP` = `rewrite/spec`,
`TL` = `next/tests/lint`, `X` = `next/tests/cross`, `AF` = `TL/test_agent_files.py`. **After:** seam 2;
`agents-product`. `RA` = `RESOLUTIONS-agents.md` beside this file: the rulings SA to SF the six agent
plans share.

## 1. Scope

**1.1 Built.** Four agent files (3.1) and ten method files (3.3); additions to the two shipped reviewer
files and their two methods, so that each serves every step and lens the spec gives it; the unit's lint;
two cross tests.

**1.2 Already there.** `P/agents/{adversary,security-reviewer}.md`, one method each, and
`P/methods/{review-story-diff,security-review}.md`. `next/tools/build.py::is_reviewer` is true for the whole
reviewer tier. `AF` has tables for ten agents and fifteen methods and asserts that exactly those exist. Of
the data schemas, `sweep-data` and `score-data` are not shipped.

**1.3 Left out.** Step prompts and the `review` skill's prompt (the workflow units, `skills-authoring`) and
`verdicts.REVIEW_METHODS` beyond the story (`verdicts-rest`) are written from 3.3. And:

| What | Whose | Meanwhile |
|---|---|---|
| `P/methods/score-ideas.md` | `agents-product` (D4), on the base | `adversary.md` lists it (t10) |
| `Feature flags` sections; `hand:<12 hex>` items | `flags-duties`, `hand-commits` | Room is kept (D9) |
| `AF`'s tables; L-METHOD, L-XREF | seam 2; `lint` | N1 |
| `toy-build.js` names a method `evaluate` | The fence's owner (`RA` SE) | D10; meanwhile that task is `blocked` |

**1.4 Ordinary use.** Closed. The unit reads no shell text; the corpus does not apply.

| # | Row | Test |
|---|---|---|
| W1 | One of the six agents is given a method of 3.3: its file lists it and the method file exists | t1, t2, t4 |
| W2 | holdout-evaluator, ui-reviewer: the `env start` and `env stop` commands of R10 | t6, x1 |
| W3 | An on-demand reviewer writes its one report at the path given | t7 |
| W4 | A step returns every field its data schema requires | t5, x3 |
| W5 | The story run uses the two shipped methods as before | `AF` unchanged; section 8, step 5 |

Refused: a method the agent does not list or that has no file (t1); a file naming a `vsdd` command its
agent's row does not grant (t6, x1); a tools line beyond the agent's sets or its wall row (t3); a finding
owner the finding schema does not have (t8).

## 2. Files

**New.** `P/agents/<name>.md` for the four agents of 3.1; `P/methods/<name>.md` for the ten methods of 3.3;
`TL/test_agents_reviewers_files.py` (t1 to t10); `X/test_gate_guard__agents_reviewers.py` (x1),
`X/test_schemas__agents_reviewers.py` (x3).

**Extended**, by additions only: the story run reads all four (D2). No existing test changes.
- `P/agents/adversary.md`: the list becomes "Your methods: `review-specs`, `review-stories`,
`review-story-diff`, `review-wave`, `review-system`, `review-extraction`, `score-ideas`."; before the last
sentence of `## Inputs`, "Which of these a task must carry is the `## Inputs` of its method file."; after
the first sentence of `## Result`, "For `score-ideas`, return `scores`."
- `P/agents/security-reviewer.md`: the same `## Inputs` sentence.
- `P/methods/review-story-diff.md`: last line of `## When`, "Also the lens `code <story>` of an on-demand
review."; step 6, R5 then "This is the only file the method writes, never in a story's review loop."
- `P/methods/security-review.md`: last line of `## When`, "Also `security-r<k>` of a wave gate and of
`verify`, the audit of an ingest, the dependency triage of `maintain`, and the lens `security`."; step 5,
"In an ingest only: Write the audit once, as a new file, at the path the task gives (frontmatter `title`
and `pass`), and name it in `artifacts`."; step 6, R5 then "Steps 5 and 6 are the only files the method
writes, never in a story's review loop."; last line of `## Result`, R9.

**Generated.** The stamped regions of the six agent files, by `next/tools/build.py`.

**Spec files** (`SP/agents/`), edited with the code, each addition under "Is given" or "Returns":
- `holdout-evaluator.md`: "and where the scenario files are: a path each, or the scenario directory, in
which a scenario's file is `<id>.md`" (D5).
- `ui-reviewer.md`: "with screenshots" becomes "; its screenshots stay in the temporary directory and the
report names them" (D7); "`measurements` go in `summary`: review data has no such field" (D6).
- `code-reviewer.md`: "With no specification to cite, a critical or high finding of `review-diff` is
anchored by `repro`." `adversary.md`: "`reviewed_sha` is copied from the task." (D8).
- `scenario-reviewer.md`: "`owner` is always `product-owner`; `summary` carries counts only. In `maintain`
it fills sweep data when the step gives that schema." (D6); the last sentence also in
`security-reviewer.md`.
- A finding, not an edit: in `SP/workflows/maintain.md` (W11) "each returns sweep data" should end
", except `holdout-eval`, which returns holdout data".

**Not touched.** Every other file under `next/`: the other lint files, `TL/roster.toml`, `next/tools/`,
`next/workflow-lib/`, `next/tests/workflows/`, `P/py/`, `P/schemas/`, every other agent and method file. A
check there that the unit's files fail is returned as a need.

Test support: a lint over shipped files needs no project builder; x1 uses `make_project`, `payload` and
`run_hook` of `next/tests/hooks/runner_helpers.py`.

## 3. Interfaces this unit provides

### 3.1 The agent files

The frame is that of `P/agents/adversary.md`, section for section (D1): its `## Severity` with the two empty
marker pairs, its `## Method` paragraph with the agent's own list, the two closing sentences of its
`## Result`, the empty shared pair last. The reviewer tier's values; `tools` in double quotes
(`L2-c2-b6-fix-1`), as is a `description` that holds ": ". Body at most 60 lines. Opening, Inputs and
Result fields: the agent's spec file.

| Agent | `tools`: its sets written out, in order | Methods |
|---|---|---|
| `code-reviewer` | READ, REPORT, SPAWN, RESULT | `review-diff`, `pattern-sweep` |
| `holdout-evaluator` | `Read`, SHELL, SPAWN, RESULT, BROWSER in both spellings | `holdout-eval` |
| `scenario-reviewer` | READ, SPAWN, RESULT | `review-scenarios` |
| `ui-reviewer` | READ, REPORT, SHELL, SPAWN, RESULT, BROWSER in both spellings, STORYBOOK as `mcp__storybook__<tool>` | `ui-review` |

`description`: the first sentence of the spec file's opening, less its tier word, then `Use for <when>.`,
the when from 3.3; at most 200 characters. Each file but the evaluator's carries the adversary's rules on
defects, proof, scope, `coverage`, and severity with key and owner; an agent with REPORT writes a report
only at a report path. Then, each wall "(enforced)" and citing the agent's walls row:

- code-reviewer: no specification, story or factory state; no asking for the intent; it may read the
conventions, the review rules and evidence its task names.
- holdout-evaluator: only the scenarios given, the brief and the product's documentation; its shell starts
and exercises the product: no git, no search over the tree, no source, test or specification path; one
`scores` entry per scenario; symptoms in its own words; never findings or a pass. First under
`## Severity`: "You assign no severity: the table is here because the findings built from your scores
carry one."
- scenario-reviewer: scenarios, never code; `owner` is always `product-owner`; its findings are walled and
`summary` is not: counts only.
- ui-reviewer: one lens a task; the browser at `http` addresses only (a `file:` address is judged as a
read); a finding names a file it read and, in `repro`, how to see the defect.

### 3.2 Common text of the method files

No frontmatter; `AF`'s `METHOD_HEADINGS`; a new file at most 100 lines (D9). Every method ends `done`,
`needs_spike` or `blocked` with kind `reviewer_blocked`; `gates` is empty. Review data: `reviewed_sha`,
`findings`, `claim_checks`, `coverage`. In these words where they apply:

- R1, by the owner's `AF.ID_FORM` (SA). `glob`, the adversary's five: from "Use paths as given." to the
end of `## Inputs` in `review-story-diff.md`. The other five: "Use paths as given; build none. A
required input that is missing means `blocked`, not a substitute."; four are `none` and carry no id
sentence; `ui-review` is `path` and adds "An id becomes a path with `vsdd -C <project dir> path <id>`,
which prints the path alone."
- R2. "Per item to account for, those not yet covered first: one `coverage` entry, the item copied:
`checked`, `not_checkable` with the reason, or `skipped` with a note."
- R3. "Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`."
- R4. A step "Shape each finding:" with the `scope`, `owner` and categories of 3.3, then "`location.path`
relative to <the root>, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or
`repro`, when critical or high."
- R5. "Only when the task gives a report path (an on-demand review): Write the report there, once, as a new
file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most
severe first; at most 16,000 bytes."
- R6 to R8, from `review-story-diff.md`, each less its words on writing no file: `## Do not` ends with its
bullets; `## Finish` is its own, the `reviewed_sha` sentence replaced by "`reviewed_sha` is the commit
the task names as reviewed, copied; of a range, its second commit."; `## Result` is its own, word for
word, but that `ui-review` writes "`head` is empty: you run no git." for the `head` sentence.
- R9. "When the step's schema is sweep data (a maintenance sweep): `data` holds `sweep`, the sweep's name
from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes."
- R10. "Start the product: `vsdd -C <project dir> env start --subject <subject> --json`, as the whole
command of its own Bash call, gives the `url`; `ok` false means `blocked`, with its `error` and `log`."
In `## Finish`: "Stop it the same way: `vsdd -C <project dir> env stop`."

### 3.3 The methods

Each entry: where it is used (`## When`); what the task gives beyond the items, the claims and the commit
reviewed (`## Inputs`, with R1); the steps; "Not" (`## Do not`). All but `pattern-sweep` and `holdout-eval`
apply R2, R3 and R6 to R8 and return review data. The eight with a lens apply R5 and are given a report
path on demand. "R4:" gives scope; categories; owner; the root of `location.path` (P the project root, T
the tree root).

- `review-specs` (adversary). Spec loop of `spec` and `feature`, once a review unit; review of `ingest`;
lens `specs`. Given: the unit's files, the brief, the review rules; items: each contract. Per contract: a
test can decide it; one reading; no conflict with the other files. Across: behaviour the brief asks for
that no contract states; a contract nothing asks for; an id resolving to no file; a recovered contract
against its analysis. R4: `spec`; `spec` or `traceability`; the file's planner (`product-owner`,
`architect`, `ux-designer`; `codebase-analyzer` for an analysis file); P. Not: design the fix.
- `review-stories`. Review of `plan`; lens `stories`. Given: story and epic paths, the contracts cited, the
module map; items: each story. Per story: each criterion decidable by a test and traced to a contract
clause; the kind fits; one story's size; dependencies declared, no cycle. Across: a clause in scope no
criterion covers; two stories of a wave writing the same files unordered. R4: `spec`; `spec` or
`traceability`; `story-writer`, or the contract's owner when the contract is wrong; P.
- `review-wave`. `integration-review-r<k>`; the scoped review of `feature`. Given: the integration worktree,
range and patch, stories, contracts, deferred findings; from round two the fix commits only. Where
stories meet: a call against a definition another story changed; one thing defined twice; shared state;
an error crossing the seam unhandled. A deferred finding is an item: still there, a finding under its
own key; gone, `checked` with a note. R4: `integration` (`unit`: one story alone at fault; `system`: only
the whole product shows it); `integration`, `spec-fidelity`, `code` or `test`; the owner rule of
`review-story-diff`, in its words; T.
- `review-system`. `system-review-<unit>-r<k>`; `multi`; lens `system`. Given: T; a subsystem's paths, or
the delta's patch and range; its architecture, contracts and properties. A contract's behaviour end to
end; the architecture's boundaries in the code; drift: behaviour no contract states (scope `spec`), a
contract with no code. R4: `system`, narrower when it is; `spec-fidelity`, `integration`, `code`,
`performance` or `docs`; owner as `review-wave`; T.
- `review-extraction`. `validate` of `ingest`, per module; lens `extraction`. Given: the source root, the
module's analysis and source paths; items: each analysis file. Per claim that cites code, read the lines:
true, wrong (the correction in `expected`), or citing nothing that exists. Every count is recounted with
Glob and Grep, never estimated. R4: `spec`; `spec-fidelity`; `codebase-analyzer`; the analysis file (P),
the claim quoted; `repro` the source lines that contradict it. Not: correct the analysis.
- `review-diff` (code-reviewer). Lens `diff [base]` only. Given: the patch, T, the conventions and review
rules or `none`. The patch, then each changed file whole: logic and boundaries; error handling; whether
each test would fail on wrong code; departures from the conventions and review rules. R4: `unit`; `code`,
`test`, `security`, `performance` or `docs`; as the task says, else `test-writer` for `test`, else
`implementer`; T; no `spec_ref`: "a critical or high finding carries `repro`: a command or an input that
shows the defect." Not: the wall of 3.1; infer intent from names.
- `pattern-sweep`. Pattern consistency in `maintain`. Given: T, the conventions, the sweep's name; no diff,
items or claims. Per convention, Grep and Glob for code that departs from it (`spec_ref`: its line). One
thing done two ways where the conventions are silent: one finding, `medium` at most, at the rarer form.
R4: `unit`; `code`; `implementer`; T. No R2, R3, R5, R7; `## Result` is R8's with `data` holding `sweep`,
`findings`, `fixable` as in R9.
- `holdout-eval` (holdout-evaluator). `holdout-r<k>-b<i>` of a wave gate and of `verify`; `multi`; the
re-run half of scenario freshness. Given: scenario ids; the subject; and "The file of a scenario is the
path given, or `<id>.md` in the scenario directory given; with neither, `blocked`." Read each scenario;
R10; do its steps against the running product only: the browser tools at the `url`, `curl`, or the
product's command the scenario names; with no browser tool, the Playwright command line where installed.
`satisfaction` is the share of the scenario's expected outcomes observed, 0 to 1; `must_pass` is copied
from its frontmatter; "`ran` is false, with `satisfaction` 0, when you could not exercise it." Per
scenario under 1, one `symptoms` entry: "`observed` and `expected` as a user would say them: no scenario
text, no path, no contract id." Not: the walls of 3.1; return findings; decide a gate. Finish: one
`scores` entry per id; R10. Result: R8's, with "`head` is empty: you run no git.", "`data` holds `scores`
and `symptoms`." and a `summary` "with no scenario text".
- `review-scenarios` (scenario-reviewer). Scenario loop of `spec` and `feature`; the judging half of
scenario freshness. Given: scenario paths and the contract paths they cite. Per scenario: its contracts
exist and are not retired; it expects what the cited clauses state, no more, no less; it can be judged
from outside; stale when a cited clause no longer says it. Per contract given: some scenario exercises
it. R4: `spec`; `spec` or `traceability`; `product-owner`; the scenario file (P); `spec_ref` the clause.
Not: read code (enforced); "put scenario text, a title or a path in `summary`: counts only." Result also
R9.
- `ui-review` (ui-reviewer). Spec loop on the UX files; `ux-review-r<k>`; two sweeps of `maintain`; lens
`ui`. Given: the lens; a subject, a URL, or neither when the UX files are under review; UX and design
system paths. With a product: R10, then "open `http` addresses only"; with no browser tool, the Playwright
command line where installed, else "an item that needs a browser is `not_checkable`, with that reason."
Lenses: `accessibility` (keyboard, names and roles, contrast); `visual` (the design system's tokens, the
screen files); `responsive` (the breakpoints the UX files name); `heuristics` (the ten usability
heuristics; with no product, over the UX files); `completeness` (every screen and state named can be
reached); `design drift` (a value written out where a token exists; by the Storybook tools, else
Storybook's `index.json`). R4: `spec` for the UX files, else as the task says; `accessibility` or `ux`;
`ux-designer` for the UX files, `demo-recorder` for the final demo, else `implementer`; a file read: the
screen file (P) or the source that renders it (T); `repro` the address, viewport and steps. After R5:
"Screenshots stay in the temporary directory; the report names them." Measurements go in `summary`.
Finish also R10; Result also R9.

**Changed promises.** None.

## 4. Interfaces this unit needs

**At the base.** `next/tools/build.py`: `_stamp_agents`, `is_reviewer`, the three marker pairs.
`TL/test_roster_lint.py`: `agent_problems(path, roster, lib)`, `load_roster`; `lib` is what
`_stamping_sources` returns, built in the test from `workflow-lib/severity.md` and `finding-key.md` until
`lint` publishes `stamping_sources` (`RA`). `AF`: `TOOL_SETS`, `MCP_BROWSER`, `STORYBOOK`,
`listed_methods`, `BLOCKED_SENTENCE`, `GLOB_SENTENCE`, `ID_PATH_SENTENCE`, `M4_REVIEWER_STOP_SENTENCE`,
`METHOD_HEADINGS`; both modules are loaded by path, as `test_roster_lint.py` loads `build.py`.
`vsdd.cli.dispatch.commands()` holds `env start`, `env stop`, `path`. `walls.toml`: `[callers]`;
holdout-evaluator `vsdd = ["env"]`, ui-reviewer `["read","env"]`, the other four no `vsdd` key.
`artifacts.toml`: `[review-report]` (`commit`; `max_bytes = 16000`), `[holdout-scenario].glob =
".factory/holdout/HS-<NNN>.md"`, `[analysis]` (`title`, `pass`).

**Seams.**
- N1, seam 2, below this unit: `RA` SA. Used here: (a) the method table is `SP/tables/methods.toml`
whole; an agent's list is a subset of its row and the files on disk a subset of the table; (b) a
listed method has a file; (c) `AGENT_TOOL_SETS` holds the six rows, the evaluator's lone `Read`
standing as itself; (d) `ID_FORM` is `glob` for the adversary and the security-reviewer, `path` for
the ui-reviewer, `none` for the other three, and a `none` method carries neither id sentence; (e) the
reviewer stop sentence for every method whose owners are all of the reviewer tier.
- N2, `agents-product`: After. On the base: `P/methods/score-ideas.md` with the seven headings and the
line "adversary: `novelty` and `challenge`."; `## Result` names `scores`, `idea`, `dimension`, `value`
and `evidence`. Test t10.
- N3, `schemas`: `P/schemas/sweep-data.schema.json` with `sweep`, `findings`, `fixable`, each required:
a method that carries R9 returns all three on every path of a sweep. Cross test x3.
- N4, wave 1, not in the base: `gate-guard` judges a `vsdd` call by the row's groups (`../wave-1/ORDER.md`
6.1, P12: `decide_tool_call`, verdict `not_granted`). Cross test x1.
- N5, the fence (`RA` SE): D10.

**One home for each fact.** Read, never retyped: wall rows, `[callers]`, artifact rows, the finding schema's
enums, the data schemas' `required`, the roster, `AF`'s sentences and tool lists. Typed in the lint and
tied by its tests: the rows of 3.1, the forms of 3.3. New shared names: none.

**Facts about tools.** `_stamp_region` appends a missing region at the file's end, so both pairs must be in
all six. With every roster agent on disk, test 6 of `universal.test.mjs` goes deep on every toy: in a
`mktemp -d` copy of the seam 1 tree with a stub for each missing agent, `node --test
tests/workflows/universal.test.mjs` gave 26 passed, 1 failed ("S-1.01 · holdout #1: methods/evaluate.md
does not exist"), and 27 passed with `method: 'holdout-eval'` in `toy-build.js`.

## 5. Design decisions

- D1. The frame is the built one (step 5, section 2), not the example of `SP/topics/agent-file.md`: lint
and harness read the built sentences.
- D2. The four story-path files gain sentences and the longer list; no other word of them changes. An
added step says when a reviewer does write a file.
- D3. The evaluator and the scenario-reviewer carry `## Severity`: the build stamps by tier and the roster
lint compares byte for byte. Leaving it out would change `build.py` (B4a): `agents-support`'s AS-2 is
the group's one finding on it, and names this case.
- D4. A method file with several owners is written by the unit of its first owner in `tables/methods.toml`.
- D5. The evaluator has no Glob and no `read` group, so the task gives each scenario's path or the
directory. `review-scenarios`, `review-diff` and `pattern-sweep` carry no Glob sentence: a search under
`.factory/specs` crosses classes their rows deny. These four are `AF.ID_FORM` `none`.
- D6. A method fills the schema its step gives (step 5, D13): sweep data in a maintenance sweep, else review
data; `holdout-eval` always holdout data; `measurements` go in `summary`.
- D7. The report's form is the `[review-report]` row (t7); no template is cited, so nothing is needed of
`catalogue`. A screenshot has no artifact kind under `.factory/reviews/`: the temporary directory.
- D8. `reviewed_sha` is copied from the task. `review-diff` has no specification to cite, so `repro` is its
anchor (`SP/topics/convergence.md`, condition 2). The roots of `location.path` are those of
`SP/rules/step-results.md`, item 4.
- D9. A new method file is at most 100 lines: 50 are left for the sections of wave 6.
- D10. `toy-build.js` is fenced: its owner changes `method: 'evaluate'` to `method: 'holdout-eval'`
before the last of `agents-product`, `agents-analysis`, `agents-architect` and this unit is stacked
(`RA` SE). This unit writes the one finding for B5, for all four.

**5.1 When it cannot measure.** The lint: a missing file or wall row, a schema that is absent or does not
parse, each fails the test by name; nothing is skipped (t9). The methods, each a sentence t4 pins: a missing
input and a product that does not start, `blocked`; a scenario not exercised, `ran` false with 0; no
browser, `not_checkable`. Unexpected input: a path with a space is used as given; a scenario id only as
`<id>.md` in the directory given.

**5.2 Kill points and shared state.** None: no code of the unit writes.

**5.3 Destructive actions.** None: a report is one Write of a new file.

**5.4 Text the unit reads but does not control.** None: the unit ships no reader. No open surface.

## 6. Findings

None assigned: no entry in the triage file of wave 2, no list for A6a or A6b in `by-package/`, nothing
handed on in `../wave-1/ORDER.md` section 9. Followed: `L2-c2-b6-fix-1`. Written by the unit:
`toy-build.js` (B5; D10); the sentence for W11 (section 2). `stamping_sources` and D3 are no findings
of this unit (`RA`).

## 7. Tests

`TL/test_agents_reviewers_files.py`. "The six": the unit's agent files; "the twelve": its methods, the two
extended included.

| Test | Proves | Break |
|---|---|---|
| t1 `test_frame` | The six: the frame of 3.1 in order, word for word where shipped, at most eight Rules bullets; `agent_problems` gives `[]` | Move `## Severity` below `## Inputs`; drop "A method not in this list" |
| t2 `test_methods_listed` | Each of the six lists exactly its methods; each has a file | Drop `review-wave` from `adversary.md` |
| t3 `test_tools` | Each `tools` value is quoted and is its sets written out; by the wall row, `Write` only with a `write` grant, `Bash` only with a `vsdd` key, `Agent` only with the spike runner in `dispatch`, and each then present | Add `Grep` to the evaluator; give the scenario-reviewer `Write` |
| t4 `test_method_frame` | The twelve: title, headings in order, the reviewer stop sentence, R1 in the owner's `AF.ID_FORM` (`glob`, `path`; `none`: neither sentence); the ten new at most 100 lines; the quoted sentences of 3.3; `<id>.md` against `[holdout-scenario].glob`; `env stop` in two `## Finish` | Add the id sentence to `holdout-eval.md`; delete a quoted sentence |
| t5 `test_result_names_the_data` | Each `required` name of `review-data` or `holdout-data`, read from `P/schemas/`, is in backticks in the `## Result` of each method returning it; `sweep`, `findings`, `fixable` in `pattern-sweep.md` | Drop `claim_checks` from `ui-review.md` |
| t6 `test_commands_fit_the_row` | Each backticked `vsdd` command in the six and the twelve is registered and in a `[callers]` group its agent's row holds; an agent without `Bash` names none. First: `vsdd -C <project dir> path <id>` in an evaluator's text is reported | Add that command to `holdout-eval.md` |
| t7 `test_report_sentence` | R5 is in the eight methods with a lens and no other, with each key of `[review-report].frontmatter` and its `max_bytes` | Write `sha` for `commit` |
| t8 `test_finding_shape` | In each "Shape each finding:" step: every backticked roster agent is in the schema's `owner` enum; the scopes and categories of 3.3 are in the enums; `review-scenarios.md` names only `product-owner` | Name `scenario-reviewer` as an owner |
| t9 `test_broken_files_are_named` | Each check of t1 to t8 names a missing file, row or section, and gives `[]` on the shipped files | Return `[]` for a missing file |
| t10 `test_score_ideas_serves_the_adversary` | N2, on the file `agents-product` built | Delete the adversary's line |
| x1 `X/test_gate_guard__agents_reviewers.py` | In a factory project, each `vsdd` command the files name, as its agent, through `run_hook` with `entries=None`: no block; `vsdd -C <root> path HS-001` as the evaluator: a `gate-guard/` block | Add `path` to `holdout-eval.md` |
| x3 `X/test_schemas__agents_reviewers.py` | N3: each property of `sweep-data` in backticks in the `## Result` of the four methods that carry R9 | Drop R9 from one |

No rule of the unit is computed by code, so there are no worked examples. Only x1 starts a hook, in
process, on a project under `tmp_path`.

## 8. Order of work, and what the builder returns

Before the builder starts: seam 2 with SA and `agents-product` on the base. If `AF` fails on a new file,
or `score-ideas.md` is absent, stop and return the need.

1. The four new agent files with empty marker pairs; the additions to the two shipped.
2. `cd next && uv run --no-sync python tools/build.py`, then `tools/build.py --check`: clean.
3. The ten method files; the additions to the two shipped.
4. The lint and the two cross tests.
5. The spec edits. `git diff --word-diff` of the four extended files: no word removed, but in the list
   sentence of `adversary.md`.

While working: `uv run --no-sync pytest -q tests/lint` and `node --test
tests/workflows/universal.test.mjs`; once, the whole suite with `--ignore-glob='tests/cross/*'`. No commit,
branch or push.

Return the seven items of the template's section 8: in 4, the six spec files against the files built; in
5, also the diff of step 5; in 7, x1 and x3 and any need beyond N1 to N5.

**Open questions.** None for a person or a probe. For the planning close: N5.
