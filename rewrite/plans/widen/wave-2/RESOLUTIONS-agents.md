# Resolutions of the seam review, wave 2, group "agents"

The integrating step for `REVIEW-agents.md`, 2026-11-26. One line per finding, then the rulings the six
plans now cite (SA to SF), then what the wave's close must carry. "Fixed" means the six plans
(`agents-product.md`, `agents-analysis.md`, `agents-architect.md`, `agents-builders.md`,
`agents-support.md`, `agents-reviewers.md`) now say it, identically where two of them state the same
thing. Where a fix also needs a file this step may not write (`ORDER.md`, `paths.txt`,
`additive-files.txt`, seam 2's task, a plan of another group, the fence), the line ends "Close:" and
the action is in section 3. Code read at the trunk commit `f8db295b` and in the seam 1 worktree
(`49c010cb`). Paths as in `../ORDER.md`; `AF` = `T/lint/test_agent_files.py`, `RL` =
`T/lint/test_roster_lint.py`. Each plan abbreviates this file as `RA`.

Sizes after the corrections, in bytes: `agents-product` 27,980, `agents-analysis` 27,985,
`agents-architect` 27,995, `agents-builders` 27,938, `agents-support` 27,989, `agents-reviewers`
27,984. Each keeps its eight sections.

## 1. The findings

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WG2-agents-1 | blocker | fixed in the plans | Every plan's need N1 is now one promise, SA: seam 2 makes the whole agent-table change in `AF` and stands below all six units; no agent unit edits `AF`; each plan names the items of SA it uses and its section 8 stops the builder when `AF` lacks one. Close: seam 2's task, `ORDER.md` section 3, and `lint` dropping E3 and E4 (items 1 to 3) |
| WG2-agents-2 | blocker | fixed in the plans | SA-e and SA-f: one table `AF.ID_FORM` (`path`, `glob`, `none`) with a tie test to the tool sets and `walls.toml`, the researcher the one row set by hand; a method carries the sentence of each form its owners have and no other; the stop sentence by tier, `spike` taking `AF.SPIKE_STOP_SENTENCE`. `agents-analysis`: the five researcher methods carry `RESEARCH_NO_SHELL`, neither id sentence, and end `## Inputs` with `AF.BLOCKED_SENTENCE`; `spike` cites `AF`'s constant, whose words are this unit's. `agents-reviewers`: R1 and t4 are written by form (`glob` the adversary's five, `path` `ui-review`, `none` the other four). Close: `lint`'s T29 (item 3) |
| WG2-agents-3 | blocker | fixed in the plans; the change itself is the fence owner's | SE. The four plans state one need in the same words; `agents-reviewers` (D10) writes the one finding for B5, with its run as evidence, and the other three cite it and write none. No plan can make the change. Close: the hunk in `toy-build.js` and its `ORDER.md` section 6 row (item 8) |
| WG2-agents-4 | major | fixed | The strict rule (SA-b: a listed method has a file). `agents-architect` and `agents-reviewers` are After `agents-product`; `agents-reviewers` N1 (b) is gone. Because the provider is now on their base, the two cross tests on `agents-product` became tests of their own lints, run by their builders: `agents-reviewers` t10, `agents-architect` L10. Close: the After cells (item 1) |
| WG2-agents-5 | major | fixed in the plans | SD. Each plan's header states its After list, and its section 8 checks it. Two cells go beyond the review's list, each for a finding below: `gate-guard` for `agents-product` (WG2-agents-16), `agents-builders` and `agents-support` for `agents-architect` (WG2-agents-18). Close: `ORDER.md` sections 4 and 6 (item 1) |
| WG2-agents-6 | major | fixed in the plans; one sentence and one row are another group's | SB. `data` holds the given schema's fields and a field a script reads (`superseded`, `feasibility`, `clones_required`, `port_candidates`, `recommended`); every other role fact is a labelled line of `summary`. `agents-analysis` D5, 3.4, C5 and its spec edits moved the counts and lists to `summary`; `agents-architect` D5 and 3.3 moved `decisions`, `properties`, `requests` there and its spec edits say so; `agents-builders` now edits the "Returns in `data`" rows of its three spec files to the same rule (`S5P-N2` part 2), as `agents-support` already planned. Picked: `recommended` is returned in `data` (`design-variants`, and `architecture` for the topology the packet also names), beside the screen file. Close: `schemas`' sentence and `survey-plan`'s rows (items 4, 5) |
| WG2-agents-7 | major | fixed, with the home moved | SC. One text per fact: `path <id> --json` with `exists` `false`; one above the highest; the closing command returns directly; `validate` three tries, a failing closing gate twice more. The words are `agents-product` 3.3 (P1 to P6) and their one home is `PLANNER_TEXT` in `T/lint/test_agents_product_files.py`; `agents-architect` reads it and retypes nothing, keeping only its own PS, PE, PL and FLAG. The review proposed the home in `agents-architect`'s lint: rejected, because WG2-agents-4 puts `agents-product` below `agents-architect`, and a lower unit cannot import from a higher one. The templates sentence is `AF.PLUGIN_DIR_PHRASE` (SA-g), used by all four units |
| WG2-agents-8 | major | fixed | P4 of the common text: "On a stop every field of that schema is still present, empty". `agents-product` 3.5 and `agents-architect` 3.4 say "the given schema's fields, each empty; `{}` only with no schema"; tested in `agents-product` L4 and `agents-architect` L6 |
| WG2-agents-9 | major | fixed | `agents-product` 3.4: `score-ideas.md` holds one line a role, exactly "product-owner: `value`, `alignment` and `urgency`.", "architect: `feasibility` and `effort`.", "adversary: `novelty` and `challenge`." (L4); `intake.md`'s Inputs hold "for the architect, the architecture directory". `agents-architect` 3.4 gives the directory to a step naming `intake`; L10 and `agents-reviewers` t10 hold the words |
| WG2-agents-10 | major | fixed | `agents-architect`'s `architecture` method: "each `[[module]]` row carries `criticality`, the highest of the capabilities it serves in `prd.md`'s `## Criticality`"; L6 names the key. `agents-product` D8 and its finding for A2b name the sentence, and its spec edit says the architect carries the criticality to the module map |
| WG2-agents-11 | major | fixed in the plans | The reader hunk is seam 2's (SA-d). `agents-builders` lists `AF` as not touched, checks `tb::reader` on its base first, and its "changed promises" is none. Close: `paths.txt` gives `AF` to `lint` alone in wave 2 (item 7) |
| WG2-agents-12 | minor | fixed in the plans | `AF.section` is seam 2's (SA-g): the private section readers of `agents-architect`, `agents-support` and `agents-builders` are gone. The per-method rows (`METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`, `COMMITTING_METHODS`) stay in the units' own lints until `lint-close`, and the three plans say so. Close: `lint` publishes `grant_parts` and `stamping_sources` (item 3); until then `agents-builders` splits a grant itself and `agents-reviewers` builds the stamping sources in its test, as planned |
| WG2-agents-13 | minor | fixed in the plans | Each unit that wants entries adds them itself: `agents-analysis` three, `agents-support` two, `agents-architect` one a Bash row of its o1 and o2. Entries are named `<unit>-<n>`, appended, none changed; one the base blocks is reported with the rule's tag, not added. Close: the additive list and the hunks (items 6, 7) |
| WG2-agents-14 | minor | fixed | `SP/topics/research-and-browser-tools.md` is `agents-analysis`' alone in wave 2: PR3-4's sentence, `agents-support`'s quoting sentence, and the sentence SB makes stale ("Its result carries `sources_count` ..."). `agents-support` writes the closing-command sentence into `SP/topics/agent-file.md` (its item a). Close: the two spec hunks (item 7) |
| WG2-agents-15 | minor | fixed | `agents-support` plans against `sweep-data` with every property required: all three fields on every path. `agents-product` writes "a number from 1 to 10", the type `schemas` gives |
| WG2-agents-16 | minor | fixed | `agents-product` L5 parses each span with `vsdd.hooks.shell.parse` and judges it with `gate_guard.tool_call` and `decide_tool_call` (P12); `granted` is no longer a name; the reveal case moved to X3, through `read-walls`; P3 and D7 name `gate spec --only <part>`. `gate-guard` joined the unit's After list |
| WG2-agents-17 | minor | fixed | `diagram` takes neither P2 nor P3; `agents-architect` L8 excludes the raw kind |
| WG2-agents-18 | minor | fixed | `X/test_schemas__agents_product.py` and `X/test_schemas__agents_analysis.py` are planned. For the builders' need the review's second form was taken: `agents-architect` is After `agents-builders` and `agents-support`, its `story` method names the methods a story may ask for, and L11 holds each name to the agent file's list |
| WG2-agents-19 | minor | fixed in the plans; needs a probe | SF: one probe item, named in the same words by `agents-analysis` (Q2) and `agents-architect` (fact c), each with the command of another group a "no" changes. Close: the probe (item 9) |
| WG2-agents-20 | minor | fixed | One finding for B4a, `agents-support`'s AS-2, whose text names both cases; `agents-reviewers` D3 cites it and writes none |
| WG2-agents-21 | minor | fixed | The base form everywhere: `paths.<class>`, `commands.<key>`, `mutation.kill_rate`, with no `config.` prefix. `agents-builders` C2, C5, its line in `proofs.md`, `tb::config_keys`, `tb::write_lines` and `tb::no_measure` read it; `tb::config_keys` also fails a token that begins `config.` |

## 2. The rulings the six plans cite

### SA. Seam 2's `next/tests/lint/test_agent_files.py`

Seam 2 stands below all six agent units and makes this change. `lint` (wave 2) keeps its E1 and E2 in
`AF` and nothing of E3 and E4; no agent unit edits the file.

- **a.** `AGENT_METHODS: dict[str, list[str]]` is `rewrite/spec/tables/methods.toml` inverted: twenty
  agents, `clerk` with `[]`, 77 methods. Compared as sets.
- **b.** The file checks are one-sided, and they replace the exact-set test and the exact comparison in
  `agent_file_problems`: every agent file on disk has a row; every method file on disk is in a row; the
  methods an agent file lists are a subset of its row, and the clerk lists none; every listed method
  has a file. A row, or a method of a row, with no file yet is no problem.
- **c.** `AGENT_TOOL_SETS` holds the twenty rows of `rewrite/spec/topics/tool-sets.md`, "Who gets
  what", by set name. `VSDD` expands to `Bash`, `DEEP` to its seven tools in both spellings (`MCP_DEEP`),
  and a name that is no set (`Read`, the holdout-evaluator's) stands as itself. An agent with no row is a
  problem naming it, never a `KeyError`.
- **d.** `listed_methods` reads `` `([a-z0-9-]+)` ``.
- **e.** `ID_FORM: dict[str, str]`, one form for each agent that has a method. `path`: product-owner,
  architect, ux-designer, story-writer, codebase-analyzer, spike-runner, test-writer, implementer,
  verifier, demo-recorder, technical-writer, devops, ui-reviewer. `glob`: adversary, security-reviewer.
  `none`: researcher, code-reviewer, scenario-reviewer, holdout-evaluator. A tie test holds the table to
  its sources: `path` exactly when the agent's sets hold SHELL or VSDD and its wall row holds the `read`
  group (no `vsdd` key, or one that names `read`); `glob` only when the agent has no Bash and its
  `read_deny` names none of `spec-product`, `spec-arch`, `spec-ux`; the researcher is the one row set by
  hand, because it is given paths and never ids. `method_file_problems` holds a method to its owners'
  forms: `ID_PATH_SENTENCE` when an owner is `path`, `GLOB_SENTENCE` when an owner is `glob`, each
  required, and neither sentence when no owner has that form; a method whose owners are all `none`
  also holds `BLOCKED_SENTENCE` in `## Inputs`. `score-ideas` so carries both sentences. *As built by
  seam 2 (finding `seam-2-C1-2`, 2026-11-26):* "neither sentence" is held for the `none` form; a
  `path`-form method may carry the Glob sentence as a fallback for a caller without a shell (the
  shipped `failing-tests.md` does), and that is the one departure. Still to build, by `lint`: the
  id-to-path sentence in a method none of whose owners is of the `path` form is a problem.
- **f.** The stop sentence: `M4_REVIEWER_STOP_SENTENCE` for a method whose owners are all of the
  reviewer tier; `SPIKE_STOP_SENTENCE` for `spike`; `M4_STOP_SENTENCE` for every other. `REVIEWER_METHODS`
  stays as a name: the methods whose owners are all of the reviewer tier.
- **g.** New public names: `section(text, heading) -> str` (today's `_section`); `ID_FORM`; `MCP_DEEP`;
  `PLUGIN_DIR_PHRASE = "in the plugin directory (the parent of this file's `methods` folder)"`;
  `SPIKE_STOP_SENTENCE = "A stop is a finding: `inconclusive` when the time box ended or nothing settled
  the question, `refused` when the tool refused; never `needs_spike`."`
- **h.** Kept as built: `listed_methods`, `agent_file_problems(agents, methods, listed_by=None)`,
  `method_file_problems(methods)`, `word_problems(paths)`, `subcommand_problems(paths)` (registered
  commands only: the agent units wait for their commands), `METHOD_HEADINGS`, `TOOL_SETS`, `MCP_DOCS`,
  `MCP_LOOKUP`, `MCP_BROWSER`, `STORYBOOK`, `JOB_GATE_NAMES`, every sentence constant, and
  `METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`, `COMMITTING_METHODS` with their present rows: the rows
  of the 62 new methods stay in the units' own lints until `lint-close`.
- **i.** Worked cases for seam 2's own tests, one per form and stop: `review-story-diff` (`glob`,
  reviewer stop), `research` (`none`), `holdout-eval` (`none`, though its agent has Bash; reviewer stop),
  `arbitrate` (`path`), `score-ideas` (`path` and `glob`), `spike` (the spike stop).

### SB. Step data

1. `data` holds the fields of the data schema the step gives and, beside them, only a field a script
   reads; the method's `## Result` names each, whether or not a schema types it yet. Today: `superseded`
   (the five researcher methods; the checkpoint retires the paths); `feasibility` with `ok` and `issues`
   (`architecture`, `feasibility`; the `spec` script and the packet's `issues` row); `clones_required`
   and `port_candidates` (`architecture`, `clone-assessment`, `port-assessment`; the `spec` script);
   `recommended`, a list of strings (`design-variants`: one `<screen id>: <letter>` a screen;
   `architecture`: one `topology: single` or `topology: split`; the packet's `recommended` row).
2. Every other role fact is a labelled line of `summary`: `Added:`, `Changed:`, `Retired:`, `Requests:`,
   `Scenarios:` (`agents-product`); `Decisions:`, `Properties:`, `Requests:`, `Oversized:`, `Untraced:`
   (`agents-architect`); `Covered: <n> of <m> files`, `Low confidence:`, `Sources: <n>`, `Tools:`,
   `Inconclusive:` (`agents-analysis`). The builders' and the support methods already do this.
3. On a stop every field of the given schema is present and empty (`[]`, `""`); `data` is `{}` only
   when the step gave no schema. `stepSchema` passes the schema's `required` list through, and the
   platform checks the result against it.

### SC. Common text

1. The planner text P1 to P6: the words are `agents-product.md` 3.3; the one home in code is
   `PLANNER_TEXT: dict[str, str]` in `next/tests/lint/test_agents_product_files.py`; `agents-architect`
   reads it there, by path.
2. A method names a plugin file with `AF.PLUGIN_DIR_PHRASE` (SA-g): the skeletons of `agents-product`,
   `agents-architect` and `agents-analysis`, the assets of `agents-product` and `agents-support`.
3. A configuration key is written as the built methods write it: `paths.<class>`, `commands.<key>`.
4. The four planners carry the builders' closing line after the Method sentence, as
   `agents/implementer.md` has it; `agents-support` writes the rule into `SP/topics/agent-file.md`.

### SD. Order, and files more than one unit touches

After, for `ORDER.md` section 4. All six: seam 2.

| Unit | After, wave 1 | After, inside wave 2 |
|---|---|---|
| `agents-product` | `catalogue`, `export`, `gate-guard` | `gate-plan` |
| `agents-analysis` | `registers-spikes`, `catalogue`, `walls-write`, `gate-guard` | - |
| `agents-architect` | `catalogue`, `gate-guard`, `walls-write`, `walls-read` | `gate-plan`, `agents-product`, `agents-builders`, `agents-support` |
| `agents-builders` | - | - |
| `agents-support` | `export` | - |
| `agents-reviewers` | - | `agents-product` |

None of the six is on a chain of `ORDER.md` section 8. `lint` is cut beside or after them: nothing of
it is needed below. Files: `AF` is seam 2's, then `lint`'s alone. `TH/cases/ordinary-commands.toml` is
additive, with a hunk for `agents-analysis`, `agents-support` and `agents-architect`.
`rewrite/spec/topics/research-and-browser-tools.md` is `agents-analysis`'; `agent-file.md` and
`agent-shared-block.md` are `agents-support`'s. `intake.md` and `score-ideas.md` are `agents-product`'s,
written for every owner.

### SE. The fence: `toy-build.js`

`next/tests/workflows/toys/toy-build.js` gives the holdout-evaluator `method: 'evaluate'`. Before the
last of `agents-product`, `agents-analysis`, `agents-architect` and `agents-reviewers` is stacked (that
unit completes the roster and turns `fullRoster` on in `universal.test.mjs`), the fence's owner changes
it to `method: 'holdout-eval'`. Shown by `agents-reviewers`' planner in a scratch copy: 26 passed, 1
failed before; 27 passed after. `agents-reviewers` writes the one finding (B5).

### SF. The `/tmp` read probe

One item: does a sandboxed Bash child read a file the Write tool made under `/tmp`? Platform item 80
shows only that the child's `TMPDIR` differs. It decides `vsdd spike record --json-file` and `spike open
--question-file` (`agents-analysis` D7; a "no" changes `registers-spikes` or `spike-bounds`) and `vsdd
feature route --delta-file` (`agents-architect` D7; a "no" changes `gate-plan`).

## 3. Left for the close

1. `../ORDER.md`: section 3, wave 2 row: "seam 2 is below it if it adds a schema, and below every agent
   unit". Section 4: the After cells of SD. Section 6, wave 2 rows: `agents-product` and
   `agents-architect` wait on `gate-plan` (After: `gate spec --only`, `gate plan --story --run`, `feature
   route --run --delta-file` registered); `agents-architect` and `agents-reviewers` wait on
   `agents-product` (After); `agents-architect` waits on `agents-builders` and `agents-support` (After);
   the promises with their cross tests: `schemas` to `agents-product` (`score-data`), to `agents-analysis`
   (`module-map-data`), to `agents-architect` (`delta-data`, `outline-data`), to `agents-support` and
   `agents-reviewers` (`sweep-data`); `spike-bounds` and `baseline` to `agents-analysis`; and the row of
   SE with the fence's owner as provider.
2. Seam 2's task: SA, beside the schema name sets it already has.
3. `lint.md` (tools group): D13 loses E3 and E4, and question 2 is answered (seam 2); T28 and T29 become
   tests of seam 2's tables, T29 taking `holdout-eval` as `none`; its `RL` aliases gain `grant_parts` and
   `stamping_sources`; section 4 no longer needs `REVIEWER_METHODS` beyond the name; LINT-F2 stands.
4. `schemas.md` (state group): its new sentence in `result-schemas.md` gains "except a field a script
   reads, which stays in `data` and is named in the method's Result until a schema types it (`S5P-N2`
   part 3)"; its open question 1 now covers five fields (SB 1); `score-data.value` stays `number`. Its
   D8 and the row of 1.3 follow.
5. `survey-plan.md` (state group): the packet rows read `data.feasibility.issues` (a list) and
   `data.recommended` (a list of strings, from the `ux` and the `architecture` step). If the state group
   settled another shape, `agents-product` 3.4 (`design-variants`) and `agents-architect` 3.3
   (`architecture`) change with it: one sentence each.
6. `../additive-files.txt` gains `next/tests/hooks/cases/ordinary-commands.toml`, and
   `../SHARED-FILES.md` says so: entries are whole and unordered, named `<unit>-<n>`.
7. `paths.txt`, wave 2. Own, under `next/plugins/vsdd-factory/`:
   - `agents-product`: `agents/{product-owner,ux-designer}.md`;
     `methods/{domain-spec,requirements,holdout-scenarios,spec-delta,recover-contracts,brief,intake,score-ideas,ux-spec,design-system,design-variants}.md`.
   - `agents-analysis`: `agents/{codebase-analyzer,researcher,spike-runner}.md`;
     `methods/{ingest-broad,ingest-deepen,ingest-synthesis,port-analysis,disposition,research,market-intel,discovery,risk-sweep,retrospective,spike}.md`.
   - `agents-architect`: `agents/story-writer.md`;
     `methods/{architecture,decision-record,verification-properties,feasibility,clone-assessment,port-assessment,verification-assessment,data-model,conventions,delta-analysis,multi-repo-synthesis,diagram,decompose,story}.md`.
   - `agents-builders`:
     `methods/{ui-tests,e2e-tests,ui-implementation,data-migration,sdk-generation,fuzzing,mutation,security-scan,performance,clone-fidelity}.md`.
   - `agents-support`: `methods/{ci,toolchain,observability,docs-drift,claude-md,release-notes}.md`.
   - `agents-reviewers`: `agents/{code-reviewer,holdout-evaluator,scenario-reviewer,ui-reviewer}.md`;
     `methods/{review-specs,review-stories,review-wave,review-system,review-extraction,review-diff,pattern-sweep,holdout-eval,review-scenarios,ui-review}.md`.

   Own, under `next/tests/`: `lint/test_agents_product_files.py`,
   `cross/test_{walls_read,schemas}__agents_product.py`; `lint/test_agents_analysis_files.py`,
   `hooks/test_agents_analysis_calls.py`, `cross/test_{spike_bounds,baseline,schemas}__agents_analysis.py`;
   `lint/test_agents_architect_files.py`, `hooks/test_agents_architect_walls.py`,
   `cross/test_schemas__agents_architect.py`; `lint/test_agents_builders.py`;
   `lint/test_agents_support_files.py`, `unit/test_agents_support_story.py`,
   `cross/test_schemas__agents_support.py`; `lint/test_agents_reviewers_files.py`,
   `cross/test_{gate_guard,schemas}__agents_reviewers.py`.

   Hunks in files of the slice or of another unit: `agents-architect` `agents/architect.md`;
   `agents-builders` `agents/{test-writer,implementer,verifier}.md`, `methods/proofs.md`;
   `agents-support` `agents/{devops,technical-writer}.md`, `methods/{demo,repo-setup}.md`;
   `agents-reviewers` `agents/{adversary,security-reviewer}.md`,
   `methods/{review-story-diff,security-review}.md`; `agents-analysis`, `agents-support` and
   `agents-architect` `next/tests/hooks/cases/ordinary-commands.toml`. No agent unit has a line for
   `next/tests/lint/test_agent_files.py`.

   Spec hunks, no file twice: `agents-product` `rewrite/spec/agents/{product-owner,ux-designer}.md`;
   `agents-analysis` `rewrite/spec/agents/{codebase-analyzer,researcher,spike-runner}.md` and
   `rewrite/spec/topics/research-and-browser-tools.md`; `agents-architect`
   `rewrite/spec/agents/{architect,story-writer}.md`; `agents-builders`
   `rewrite/spec/agents/{test-writer,implementer,verifier}.md`; `agents-support`
   `rewrite/spec/topics/agent-file.md` and `rewrite/spec/agents/{devops,technical-writer,demo-recorder}.md`
   (it reads back `agents/clerk.md`, `topics/agent-shared-block.md` and `tables/severity.toml` and plans
   no change to them); `agents-reviewers`
   `rewrite/spec/agents/{holdout-evaluator,ui-reviewer,code-reviewer,adversary,scenario-reviewer,security-reviewer}.md`.
8. The fence (SE): the one-word change in `toy-build.js`, in step 6's work or as a sanctioned hunk of
   seam 2, landed before the last of the four roster units is stacked.
9. The probe of SF: one item for `probes-7` (B8) or the first probe round of wave 2. With it, the three
   probes the plans already carried: an MCP tool under an explicit, quoted `tools` list
   (`agents-product` question 1, `agents-support` question 2) and `${CLAUDE_PLUGIN_ROOT}` in the agent
   body of a forked skill (`agents-analysis` Q1).
10. The ledger, once each: B5 for the toy (`agents-reviewers`); B4a for stamping (`agents-support`
    AS-2); K3b for `rewrite/spec/skills/research.md`, which still has the result carry `sources_count`
    and `tools_used` (`agents-analysis` AA-3).

## 4. For the user

Unchanged by this step, and still open in the plans: `agents-product` question 2 (are the scenario
seeds an ingest writes evaluated like any scenario? default: yes, `active` with `must_pass: false`);
`agents-support` question 1 (does `observability` mean the product's monitoring configuration, as
planned, or running the plugin's own stack?).

## 5. What was cut to stay under 28 KB

Every plan was within 90 bytes of the limit before the corrections, so each addition was paid for in
the same plan. Continuation lines lost their indentation in `agents-analysis`, `agents-support` and
`agents-reviewers`. The tables of 5.1 became prose in `agents-product`, `agents-analysis` and
`agents-support`. `agents-architect` no longer repeats the planner texts: it cites `agents-product` 3.3,
which is on its base. In `agents-product` the test functions got short names, P1 cites the built text
instead of quoting it, and the left-out row for the workflow units went. In `agents-analysis` the
method names of 1.1 are cited from 3.3, the second sentence of D2 went, and the cross tests are named
x1 to x3 after section 2. Needs that the plans only handed on (the toy, the public names, the section
readers) became one line each, pointing here. Elsewhere, sentences that repeated the spec, the
template or another part of the same plan were shortened or dropped. No method's content, path table,
test or break was removed; where a test moved (the two cross tests of WG2-agents-4, the reveal case
of WG2-agents-16) it kept its break.
