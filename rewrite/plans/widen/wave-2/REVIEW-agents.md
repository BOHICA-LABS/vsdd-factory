# Seam review of wave 2, group Agents

Units: `agents-product`, `agents-analysis`, `agents-architect`, `agents-builders`, `agents-support`,
`agents-reviewers`. Plans read in full: `wave-2/agents-{product,analysis,architect,builders,support,reviewers}.md`,
with `SHARED-FILES.md`, `ORDER.md` sections 2 to 6, `wave-2/ORDER.md` (`wave-2/paths.txt` is not written yet).
Read beside them, for the seams across groups: `wave-2/{lint,schemas,gate-plan,survey-plan,spike-bounds,
baseline,verdicts-rest}.md` and `wave-1/{catalogue,export,registers-spikes,gate-guard}.md` with
`wave-1/ORDER.md` 6. The code is the trunk commit `f8db295b`, read with `git show`, and seam 1 at
`vsdd-factory-units/seam-1` (`49c010cb`). All six plans say they planned against the commit; the two
uncommitted files cited (`U/story_ready.py` by `agents-support`, `workflow-lib/prelude.js` outside
`runSpike()` by `agents-analysis`) are used read-only and agree with the commit. Paths as in `ORDER.md`;
`AF` = `T/lint/test_agent_files.py`, `RL` = `T/lint/test_roster_lint.py`.

## Verdict

The six plans do not fit together as written. Three blockers:

1. `AF` must change before any of the six can pass its own run. No unit below them owns the change.
   `SHARED-FILES.md` gives seam 2 only the method table. The tool-set table, the M1 forms, the stop
   forms and the method-name reader are left between seam 2 and `lint`, and `lint` is built in the same
   wave (WG2-agents-1).
2. The rule `lint` plans for which id sentence and which stop sentence a method carries (its E4)
   contradicts ten method files that `agents-analysis` and `agents-reviewers` plan (WG2-agents-2).
3. `toy-build.js` names the method `evaluate`. When the twentieth agent file is stacked, universal test
   6 fails on it, and the file is fenced from every unit of the wave (WG2-agents-3).

There are eight majors. Four are ordering and ownership decisions the close must write into `ORDER.md`
and `paths.txt`. The other four are content seams: where step data goes, the two planner frames, data on
a stop, and the two shared method files. A ninth major is a chain that silently breaks: module
criticality.

Between the six units, file ownership is clean. Every new file has one writer, and each extended file
(`architect.md`, `adversary.md`, `security-reviewer.md`, the three builder agents, `devops.md`,
`technical-writer.md`, `proofs.md`, `demo.md`, `repo-setup.md`, `review-story-diff.md`,
`security-review.md`) has exactly one. The exceptions:
- `AF`, which `agents-builders` asks to edit while seam 2 and `lint` also edit it;
- the corpus of ordinary commands;
- two spec topic files.

Several seams across the groups were checked and agree:
- `gate-plan`'s flags (`--only`, `--story`, `--run`, `--delta-file`) and its nine delta keys;
- the fields `schemas` gives `delta-data`, `outline-data` and `module-map-data`;
- `baseline`'s citation grammar and `ANALYSIS_DIR` against `ingest-deepen`;
- `spike-bounds`' opening sequence (O1, O4) against `spike.md`;
- `registers-spikes`' reply states and reasons (`busy`, `finding_invalid`, `entry_invalid`);
- `verdicts-rest`'s perimeter rows against `tables/methods.toml`;
- the finding schema's `owner`, `scope` and `category` enums against every owner and category the
  reviewer and `docs-drift` methods name;
- the wall rows against every tools line planned.

## Findings

### WG2-agents-1 (blocker): no unit below the six makes `AF` hold twenty agents
*Plans: all six; across groups: `lint`, seam 2.*

At the base, `AF` cannot pass once any of these files exists. Each piece is opened at `f8db295b`:
- `agent_file_problems` indexes `listed_by[name]` and `AGENT_TOOL_SETS[name]`, so a new agent file is a
  `KeyError`.
- It requires `sorted(parsed) == sorted(listed_by[name])`, and it walks `listed_by[name]`, not the
  parsed list, for "has no method file".
- `test_ten_agent_files_and_fifteen_methods_exist` compares exact sets.
- `_tools_expected` knows neither `DEEP` (researcher) nor `VSDD` (the four planners), nor a lone tool
  (`tool-sets.md`: the holdout-evaluator has `Read`, not READ).
- `listed_methods` reads `` `([a-z-]+)` ``, which drops `e2e-tests`. Once the table is one-sided, the
  test-writer could then miss that method silently.

`SHARED-FILES.md` gives seam 2 only "the method table of `test_agent_files.py` the whole of
`tables/methods.toml`, one-sided". `lint` plans the rest as its E3 and E4 (D13), "unless the close gives
them to seam 2" (its question 2). `lint` is a wave 2 unit with no After, so it is not below the agent
units. Every agent plan says its builder stops and returns if `AF` is unchanged (product 8, analysis 8,
architect 8, builders 8, support 4, reviewers 8). As planned, no agent unit can be built.

**Resolution.** Seam 2 owns the whole agent-table change in `AF`, below all six units. `lint` keeps E1 and
E2 and drops E3 and E4. Seam 2's task, written from the six plans:
- (a) `AGENT_METHODS` is `tables/methods.toml` inverted: twenty agents, `clerk` empty.
- (b) One-sided, both ways: each file on disk is in the table, and an agent file lists a subset of its
  row. Every listed method has a file (WG2-agents-4).
- (c) `AGENT_TOOL_SETS` holds the twenty rows of `tool-sets.md`, "Who gets what". `VSDD` expands to
  `Bash`, `DEEP` to its seven tools in both bundled spellings, and a lone tool name stands as itself. An
  agent with no row is a problem, not a `KeyError`.
- (d) `listed_methods` reads `[a-z0-9-]+`. This is `agents-builders`' hunk; see WG2-agents-11.
- (e) The M1 and stop forms of WG2-agents-2.
- (f) The public names the six load are kept: `listed_methods`, `method_file_problems`, `word_problems`,
  `subcommand_problems`, the sentence constants, `METHOD_HEADINGS`, `TOOL_SETS`, `MCP_*`, `STORYBOOK`,
  `JOB_GATE_NAMES`, `AGENT_METHODS`, `METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`,
  `COMMITTING_METHODS`.
- (g) `section(text, heading)` is published beside `_section` (WG2-agents-12).

Change `ORDER.md` section 3 from "seam 2 is below it if it adds a schema" to "and, for an agent unit,
seam 2". `lint`'s T28 and T29 move into seam 2, or become `lint`'s tests of seam 2's tables.

### WG2-agents-2 (blocker): `lint`'s E4 and ten planned method files disagree on M1 and the stop sentence
*Plans: agents-analysis, agents-reviewers; across groups: `lint`.*

`lint` D13 E4 replaces `REVIEWER_METHODS`:
- the Glob sentence goes to a method whose owners all hold neither SHELL nor VSDD, and every other method
  must carry `ID_PATH_SENTENCE`;
- the reviewer stop sentence goes to a method whose owners are all of the reviewer tier, and every other
  method carries `M4_STOP_SENTENCE`.

Its T29 even names `research` and `holdout-eval` as worked cases. Against the plans:
- The five researcher methods (`research`, `market-intel`, `discovery`, `risk-sweep`, `retrospective`).
  E4 requires `GLOB_SENTENCE`. `agents-analysis` D6 and its test f3 carry neither form, and use
  `RESEARCH_NO_SHELL` instead, because the Glob form "finds contracts only".
- `spike`. E4 requires `M4_STOP_SENTENCE`, because the spike-runner is of the planner tier.
  `agents-analysis` replaces it with `SPIKE_STOP`, because the result is a `spike-finding`, not a step
  result.
- `review-diff`, `pattern-sweep` (code-reviewer) and `review-scenarios` (scenario-reviewer). E4 requires
  `GLOB_SENTENCE`. `agents-reviewers` D5 carries none: the code-reviewer's row denies every spec class,
  and the scenario-reviewer's denies `spec-arch` and `spec-ux`.
- `holdout-eval`. E4 requires `ID_PATH_SENTENCE`, because the evaluator has SHELL. Its wall row grants
  only `vsdd = ["env"]`, so `vsdd path` is `gate-guard/not_granted`. `agents-reviewers` t6 and x1 assert
  that the sentence is absent, and that the call is blocked.

No version of `AF` satisfies E4 and those ten files at once. The base `AF` also fails them, because none
of the ten is in `REVIEWER_METHODS`.

**Resolution.** Seam 2, under WG2-agents-1 (e), writes one rule with three M1 forms and an explicit
exception table:
- **`path`**: every owner holds Bash and a row whose `vsdd` groups include `read`. The method carries
  `ID_PATH_SENTENCE`.
- **`glob`**: an owner has no shell, and its row denies no class under `.factory/specs` (the adversary
  and the security-reviewer). The method carries `GLOB_SENTENCE`.
- **`none`**: neither, which covers the researcher, the code-reviewer, the scenario-reviewer and the
  holdout-evaluator. The method carries neither sentence, and its `## Inputs` holds `BLOCKED_SENTENCE`.
- A method with several owners carries each owner's form: `score-ideas` carries `path` and `glob`, as
  `agents-product` plans.
- The stop sentence follows tier: reviewer tier takes the reviewer stop; `spike` takes `SPIKE_STOP`,
  pinned in `AF` from `agents-analysis`' wording; everything else takes `M4_STOP_SENTENCE`.

`lint`'s T29 takes `holdout-eval` as a `none` case. `agents-analysis` keeps `RESEARCH_NO_SHELL`, and
`agents-reviewers` keeps R1's sentence for the `none` methods.

### WG2-agents-3 (blocker): `toy-build.js` names `evaluate`, and the fence leaves no one to fix it
*Plans: agents-product (N6), agents-analysis (AA-2), agents-architect (AA-2), agents-reviewers (D10).*

`fullRoster` in `TW/universal.test.mjs` turns true when every name of `ROLE` has an agent file. These four
units add the ten missing files, so whichever of them is stacked last completes the roster. Tests 3 and 6
then go deep on every toy. `toy-build.js` line 3801 at the base (3763 in the checkout) gives the
holdout-evaluator `method: 'evaluate'`, which is no method in `methods.toml`.

`agents-reviewers` ran it: "26 passed, 1 failed (methods/evaluate.md does not exist)", and 27 passed
with `holdout-eval`. The toys are inside the fence: step 6, then `prelude`, which is wave 3 and waits for
the first real run. All four plans hand the fix on, and none can make it. It is still unfixed in the
checkout. The stack therefore cannot go green once the last of the four is on it.

**Resolution.** The orchestrating session puts the one-word change (`'evaluate'` to `'holdout-eval'`,
`toy-build.js` only) into step 6's work, or into a sanctioned hunk of seam 2. It lands before the last of
`agents-product`, `agents-analysis`, `agents-architect` and `agents-reviewers` is stacked. Write it in
`ORDER.md` section 6 as a row whose provider is the fence owner. Record B5's finding once, not four
times.

### WG2-agents-4 (major): "a listed method with no file" is asked both ways
*Plans: agents-product (N5), agents-builders, agents-support, agents-architect (N3), agents-reviewers
(N1 b).*

Three plans want one rule:
- `agents-product`: an agent listing `intake` or `score-ideas` before the file exists fails "has no method
  file", so its co-owners come after it.
- `agents-builders`: "a listed name must be in the table and have a file".
- `agents-support`: "a listed method has a file".

The other two do not:
- `agents-reviewers` N1 (b) asks the opposite: "a listed method with no file yet is no problem until
  `lint-close`".
- `agents-architect` N3 chooses a promise or an After, depending on which rule seam 2 takes.

Seam 2's task cannot hold both. The tolerant rule would also let an agent ship listing a method with no
file, a gap that only universal test 6 catches, and only for the steps the toys and scripts call.

**Resolution.** Keep the strict rule (WG2-agents-1 b). Make `agents-architect` and `agents-reviewers`
After `agents-product` in `ORDER.md` section 4, and drop `agents-reviewers` N1 (b). Their cross tests on
`agents-product` (`X/test_agents_product__agents_architect.py`, `__agents_reviewers.py`) then run at once
on the stack.

### WG2-agents-5 (major): the After units the plans rest on are not in `ORDER.md`
*Plans: all six.*

`ORDER.md` section 4 gives every agent unit "After: -", and section 6 has no agents row. The plans need
the following:
- **`agents-product`**: `catalogue` (templates; `list`, `refs`, `coverage`) and `export`
  (`assets/design-system/`), from wave 1. `gate-plan` (`gate spec --only`), in the same wave. Otherwise
  `AF.subcommand_problems` fails nine methods.
- **`agents-analysis`**: `registers-spikes` (`spike open`, `record` and `close` registered), `catalogue`,
  `walls-write`, `gate-guard`. Its h-tests go through their real rules.
- **`agents-architect`**: `catalogue`, `gate-guard`, `walls-write`, `walls-read` (N2), and `gate-plan`
  (N4). Its H4 reads the real `Command.configure` of `gate spec`, `gate plan` and `feature route`, so no
  promise can stand in.
- **`agents-support`**: `export` (`assets/demo/*`, `assets/scaffold/justfile`, cited and tested by
  `L::assets`).
- **`agents-reviewers`**: none in wave 1, since `gate-guard` is crossed by x1; `agents-product`
  (WG2-agents-4).
- **`agents-builders`**: seam 2 with the `listed_methods` hunk. `catalogue` is a promise, covered by its
  C3 sentence.

If `lint`'s E2 is below the agent units, it lets a design command name pass the subcommand lint. Even
then, `agents-architect` needs `gate-plan` for H4. Taking `gate-plan` as After is the plain answer.

**Resolution.** Write these as After cells in `ORDER.md` section 4. Add a section 6 row: `agents-product`
and `agents-architect` wait on `gate-plan` (After), and `agents-architect` and `agents-reviewers` wait on
`agents-product` (After). `agents-product`'s chain then runs catalogue, export, gate-plan, agents-product,
then agents-architect and agents-reviewers. That is three deep within the wave, and none of it is on a
critical chain of `ORDER.md` section 8.

### WG2-agents-6 (major): step data that scripts read, against "data holds the schema's fields only"
*Plans: agents-analysis (D5), agents-architect (D5, 3.3), agents-product (D4), agents-builders and
agents-support (D5); across groups: `schemas` (`S5P-N2`), `survey-plan`.*

`S5P-N2` is open for C1: "make each agent file's data fields those of the step data schema the prelude
uses, and drop the others". `schemas` resolves it with a new sentence in `result-schemas.md`: "A fact an
agent's row or method names that the step's data schema does not declare is not a `data` field: the agent
says it in `summary`."

`agents-product`, `agents-builders` and `agents-support` follow that rule. Two plans do not:
- `agents-analysis` D5 says the opposite. Every data field of 3.4 goes in `data`: `files_covered`,
  `files_total`, `low_confidence`, `sources_count`, `tools_used`, `inconclusive`, `superseded`.
  `module-map-data` declares only `modules`, and no schema declares the rest.
- `agents-architect` says it follows the schema (D5). Its methods nevertheless name `feasibility`,
  `clones_required`, `port_candidates`, `decisions`, `requests` and `properties` as data fields, in PR's
  `<fields>`. None of them is in a schema (its own AA-1). It returns `requests` in `data`, where
  `agents-product` writes the same role fact as a `Requests:` line of `summary`.

The scripts read some of these fields:
- `survey-plan` 3.4: the packet's `issues` row reads `data.feasibility.issues`, and its `recommended`
  row reads `data.recommended`.
- `artifact-rules.md` and `release.md`: the checkpoint retires `data.superseded`.
- `agents-product` writes the recommended variant into the screen file (D10), and D4 keeps it out of
  `data`.

As planned, then:
- the packet's recommended variant is always empty;
- the feasibility issues are empty or present depending on which plan's rule the builder follows;
- under the `schemas` sentence, superseded research reports are never retired.

Each of these fails silently.

**Resolution.** One ruling at the close, written into `schemas`' sentence and the five plans. A field a
script reads stays in `data` and is named in the method's `## Result`, whether or not a schema declares
it yet. These are `superseded` (the researcher), `feasibility` (`architecture`, `feasibility`),
`clones_required`, `port_candidates` and `recommended` (`design-variants`, for `survey-plan`'s row). Every
other role fact goes to `summary`, which takes `agents-analysis`' counts and lists and `requests` out of
`data` everywhere. `schemas`' sentence gains "except a field a script reads (`S5P-N2` part 3)". Its open
question 1 then owns the typed home. `agents-product` returns `recommended` in `design-variants`' data
beside the screen file, or `survey-plan` reads the screen file; pick one.

### WG2-agents-7 (major): two planner frames, each offered as the one for every planner
*Plans: agents-product (P1 to P6; new shared names `PLANNER_*_SENTENCE`), agents-architect (PS, PN, PE,
PF, PX, PL, PR, FLAG).*

Each plan pins its own common method text in its own lint and says the other planners must adopt it.
`agents-product`: "which `agents-architect` and the story-writer's unit need in the same words".
`agents-architect`: "offered to the other planner units ... as the one frame". Neither consumer plans to
take the other's. The texts differ in substance, not only in words:

| Point | agents-product | agents-architect |
|---|---|---|
| A new id | "one above the highest that `vsdd list <kind> --json` shows" | "the next free number" (can reuse a gap, against "never reused") |
| Where a new file goes | `vsdd path <id>` fails and names the path in its message | `vsdd path <id> --json`, `exists` must be `false` |
| The closing command | "It returns directly: if moved to the background, wait for it" | "again while it prints state `pending`" (no planner closing command is a job: `long-commands.md`) |
| `validate` failing | three tries, then `blocked`, kind `other` | no cap; PE: exit 2 is `environment` |
| The templates folder | "beside the `methods` folder this file was read from" | "beside this file's `methods` folder" |

`agents-analysis` (C3) and `agents-support` (PD) write the templates sentence two more ways. The wave
2 group row asks for "one frame for every agent file".

**Resolution.** The close picks one planner text per fact:
- `--json` with `exists` (no message parsing);
- highest plus one;
- "returns directly";
- one retry cap.

It homes them in one lint file, `agents-architect`'s (the planner unit with more methods). It names the
constants there. `agents-product`'s lint imports them by path, and `agents-product` drops
`PLANNER_*_SENTENCE` as new names. The templates sentence becomes one constant used by all four units.

### WG2-agents-8 (major): data on a stop is `{}` in two plans and every field in three
*Plans: agents-product (3.5), agents-architect (3.4), against agents-analysis (`ON_STOP`), agents-builders
(3.2), agents-support (3.4).*

`stepSchema(o.data)` puts the given data schema in the step result as it is, `required` included
(`prelude.js` 3412). The schemas the planners get require their fields:
- `fix-data` requires `resolutions`;
- `intake-data` requires `covers`;
- `score-data` and `sweep-data`, as `schemas` plans them, require every property.

The platform checks the result against the schema (`platform.md` item 40). Yet `agents-product` 3.5 and
`agents-architect` 3.4 return `data: {}` on every blocked row. A blocked fix step would then be refused at
the result call, and the method text would tell the agent to do what fails. The other three plans already
say "every field present and empty".

**Resolution.** In both plans, the blocked rows say "the schema's fields, each empty (`[]`, `""`)". With
no schema given, the answer is `{}`. Pin it in the common text of WG2-agents-7 and test it in L4 and L6.

### WG2-agents-9 (major): the shared method files promise less than their co-owners test
*Plans: agents-product (D1), agents-architect (N3, X2), agents-reviewers (N2, x2).*

`score-ideas.md`. `agents-reviewers`' x2 asserts the exact line "adversary: `novelty` and `challenge`."
`agents-product` 3.4 writes the dimensions in one sentence ("PO `value`, `alignment`, `urgency`; architect
...; adversary `novelty`, `challenge`"), so x2 fails as soon as both units are stacked.

`intake.md`. `agents-architect` writes fixed-name architecture files only "under AD, which the task gives"
(D4). Its input contract to the workflow units lists AD for its writing methods, and `intake` is not
among them. `agents-product`'s `intake` is given "the `sources` paths; the brief", with no architecture
directory. So the architect's intake step has no place to write `overview.md` or `modules.toml`, which
`vsdd path` cannot place because they carry no id.

**Resolution.** `agents-product` writes, in `## Steps` of `score-ideas.md`, one line per role in the form
`` <role>: `<dim>`, `<dim>` and `<dim>`. ``. This gives "adversary: `novelty` and `challenge`." and
"architect: `feasibility` and `effort`.", and its L4 pins the three lines. `intake.md`'s `## Inputs`
gains "for the architect, the architecture directory", and `agents-architect`'s input contract (3.4,
"To the workflow and skill units") adds `intake`.

### WG2-agents-10 (major): no method writes a module's criticality
*Plans: agents-product (D8), agents-architect (`architecture`, `verification-properties`,
`delta-analysis`); across groups: `gate-plan`, `wave-checks`.*

`agents-product` D8 moves "module criticality" out of `requirements` into a `## Criticality` section of
`prd.md`, per capability, "because the product-owner cannot write the module map". `module-map.md` says
criticality is the module map's, in `spec-arch`.

`agents-architect` reads criticality from `modules.toml` in three places:
- `verification-properties`: "each critical module of `modules.toml` gets one";
- `delta-analysis`: `critical_modules`;
- `architecture`: it writes `modules.toml` but says nothing about `criticality`, nor that it carries
  `prd.md`'s section over.

`gate-plan` reads `[[module]]` `name` and `criticality`, and a row with none is never `trivial`.
`wave-checks` takes the mutation kill rate by module criticality. So the chain is broken between two
units of this group:
- no module is ever critical;
- the fast route is never taken;
- every module falls back to a default kill rate.

**Resolution.** `agents-architect`'s `architecture` method gains: "each `[[module]]` row of `modules.toml`
carries `criticality`, the highest of the capabilities it serves in `prd.md`'s `## Criticality`". `prd.md`
is among its inputs ("the product spec paths"). Its L-tests name the key. `agents-product`'s D8 finding to
A2b names this sentence.

### WG2-agents-11 (major): three writers of `AF` in one wave, and no `paths.txt` line
*Plans: agents-builders; across groups: `lint`, seam 2.*

`AF` is `lint`'s file (`SHARED-FILES.md`), and seam 2 edits it below the wave. `agents-builders` plans a
hunk in `listed_methods` "asked for, owner `lint`", to be cut above it "if the close gives the hunk to
seam 2 or `lint`". `lint`'s plan does not take it: its `AF` edits are E1 to E4 only. Two units of one wave
would write the same function. `unit.sh scope` refuses the builders' change unless `paths.txt` sanctions
it, and the hunk is a precondition of `agents-builders`' own test `tb::reader`.

**Resolution.** Give the hunk to seam 2, as WG2-agents-1 (d). `agents-builders` then lists `AF` under "not
touched", and its step 1 becomes "check the hunk is below". `paths.txt` gives `AF` to `lint` alone in wave
2.

### WG2-agents-12 (minor): rows and public names asked of `lint` that its plan does not take
*Plans: agents-builders, agents-support, agents-architect (AA-5), agents-reviewers; across groups:
`lint`.*

`agents-builders` and `agents-support` offer `lint` their rows for `METHOD_GATE`, `METHOD_DATA`,
`BUILDER_METHODS` and `COMMITTING_METHODS`: 3.1 of builders, and `SUPPORT_METHODS`. Four plans ask for
`section(text, heading)`, `grant_parts`, or `RL._stamping_sources` to be made public. `lint`'s plan does
neither; it adds only aliases for `parse_frontmatter`, `hand_written_region` and
`strip_comments_and_strings`. Each unit's own lint holds its rows, so nothing goes unchecked, but four
private section readers get written.

**Resolution.** Seam 2 publishes `section` (WG2-agents-1 g). `lint` publishes `grant_parts` and
`stamping_sources` with its `RL` aliases. The per-method rows stay in the units' lints until `lint-close`,
and the plans say so.

### WG2-agents-13 (minor): the corpus of ordinary commands has no wave 2 owner
*Plans: agents-analysis (N6), agents-support (1.4), agents-architect (1.3).*

Three units want entries in `TH/cases/ordinary-commands.toml`: the analyzer's three commands, and
`config --json` for the technical-writer and for devops. A fourth offers its table. Seam 1 wrote the file;
`SHARED-FILES.md` names no wave 2 owner and no additive rule for it.

**Resolution.** Add the file to `additive-files.txt` (entries are whole and unordered). Give each of the
three units a named hunk in `paths.txt`.

### WG2-agents-14 (minor): edits to two spec topics, uncoordinated
*Plans: agents-analysis (N5, PR3-4), agents-support (L2-c2-b6-fix-1, section 2), agents-architect
(AA-4).*

Two units propose sentences for `SP/topics/research-and-browser-tools.md` and neither owns it.
`agents-analysis` has the localhost sentence of `PR3-4`, "asked for". `agents-support` has the quoting
sentence, "a finding, no package owns it". `agents-architect`'s AA-4 asks that `SP/topics/agent-file.md`
give the closing-command sentence to every agent that is handed a closing command. `agents-support`, which
rewrites that file, does not list it.

**Resolution.** Give `research-and-browser-tools.md` to `agents-analysis` in `paths.txt`, with both
sentences. Both ledger entries name the file, and A3 is a package of each. Add AA-4's sentence to
`agents-support`'s item (a) for `agent-file.md`.

### WG2-agents-15 (minor): two schema details differ from the consumers' wording
*Plans: agents-support, agents-product; across groups: `schemas`.*

- `sweep-data`: `agents-support` plans against "no `required` list" (the spec file's present text).
  `schemas` makes every property required. `docs-drift` and the four R9 methods must then return `sweep`,
  `findings` and `fixable` on every path, a blocked one included. That is the WG2-agents-8 rule.
- `score-data.value`: `agents-product` writes "an integer from 1 to 10". `schemas` types it `number`, with
  a valid fixture of 5.5.

**Resolution.** `agents-support` plans against the required list `schemas` gives. `agents-product` writes
"a number from 1 to 10", or `schemas` types it `integer`. The close chooses; the geometric mean takes
either.

### WG2-agents-16 (minor): `agents-product`'s `granted()` is a second gate-guard, and fails its own spans
*Plans: agents-product (L5); across groups: `gate-guard` (P12).*

`granted(agent_type, span)` reads `[callers]` and `[reveals]` "by hand from `walls.toml`" and is offered
as a new shared name. That is a second decision of whether a row grants a call, beside
`gate_guard.decide_tool_call` (P12) and the real hook that `agents-architect` and `agents-reviewers`
use. L5 also requires every span of the eleven methods to be granted to every owner. P3 writes the
closing command as `` `gate spec` ``, and L5's own example, like `gate-guard`'s R2, makes a bare
`gate spec` not granted.

**Resolution.** L5 calls `decide_tool_call`, since `gate-guard` is below the unit by WG2-agents-5, or it
runs the spans through `run_hook`. Drop `granted` as a shared name. P3 names `` `gate spec --only <part>` ``,
which still holds universal test 6's `gate spec`.

### WG2-agents-17 (minor): `diagram` is held to a skeleton its kind has none of
*Plans: agents-architect.*

PN applies to every writing method: "a missing skeleton means `blocked`". `diagram` writes the `asset`
kind, which is `raw`. `catalogue` gives raw kinds no template, so `diagram` would always block, and L8
("each skeleton exists") fails on it.

**Resolution.** `diagram` takes no PN, as it already takes no PF. L8 excludes the `raw` kinds.

### WG2-agents-18 (minor): needs inside the wave taken with no cross test
*Plans: agents-product (N7), agents-analysis (N4), agents-builders (on `agents-architect`).*

- `agents-product` N7: `score-data`, of `schemas`. It is held only in the unit's own L4, which "fails if
  the file, once there, differs".
- `agents-analysis` N4: `module-map-data`'s required names. The check is deferred to universal test 6 in
  wave 3.
- `agents-builders`: the values that `agents-architect`'s `story` may give `tests_method` and
  `impl_method`.

`ORDER.md` section 6 requires `X/test_<provider>__<consumer>.py` for a promise.

**Resolution.**
- `X/test_schemas__agents_product.py`;
- `X/test_schemas__agents_analysis.py`, for the required names of `module-map-data` in `ingest-broad`'s
  Result;
- `agents-architect`'s L-tests check its `story` method against builders' 3.1 rows, read from
  `tests/lint/test_agents_builders.py`;
- or the close turns these into After.

### WG2-agents-19 (minor): one platform question, asked by two plans
*Plans: agents-analysis (Q2), agents-architect (probe).*

Both rest a design on whether a sandboxed Bash child (`vsdd spike record --json-file`, `vsdd feature
route --delta-file`) reads a file the Write tool made under `/tmp`. Item 80 shows only that the child's
`TMPDIR` differs. One probe answers both, and both fallbacks change a command of another group:
`registers-spikes` or `spike-bounds` for one, `gate-plan` for the other.

**Resolution.** One probe item for `probes-7` (B8), or the first probe round of wave 2. Each of the two
plans names it.

### WG2-agents-20 (minor): two findings to B4a on stamping, in opposite directions
*Plans: agents-support (AS-2), agents-reviewers (D3).*

AS-2 asks for the severity table and key rule in the technical-writer, a builder whose `docs-drift`
writes findings. D3 notes that the holdout-evaluator and the scenario-reviewer get them by tier, though the
first assigns no severity. Both point at stamping by tier.

**Resolution.** One finding for B4a: stamp by whether the agent returns findings, not by tier. List both
cases in it.

### WG2-agents-21 (minor): two ways to name a configuration key in a method file
*Plans: agents-builders (3.3, `test_config_keys`), agents-support (`L::paths`).*

`agents-builders` makes `` `config.<section>.<key>` `` "the convention" and adds it to `proofs.md`.
`proofs.md`, the other base methods and `agents-support`'s six write `` `paths.harness` ``,
`` `paths.docs` `` and the like. `proofs.md` would carry both forms, and each unit's lint reads only its
own.

**Resolution.** Keep the base form (`` `paths.<class>` ``, `` `commands.<key>` ``). `tb::config_keys` reads
it and resolves each under `config`.

## Order of building

The six touch disjoint files once WG2-agents-11 moves the `AF` hunk to seam 2. Their order comes from
what they read, not from what they write.

**Built at the same time:**
- `agents-product`, `agents-analysis`, `agents-builders` and `agents-support` can be built together. This
  needs seam 2 below them, with WG2-agents-1 and WG2-agents-2, and each one's After units on the stack
  (WG2-agents-5).
- `agents-architect` and `agents-reviewers` can be built together once `agents-product` is on the stack.
  `agents-architect` also waits for `gate-plan`.

**In order:**
1. Seam 2, with the agent tables and the `listed_methods` hunk, before all six.
2. In wave 1:
   - `catalogue` and `export` before `agents-product`;
   - `registers-spikes`, `catalogue`, `walls-write` and `gate-guard` before `agents-analysis`;
   - `catalogue`, `gate-guard`, `walls-write` and `walls-read` before `agents-architect`;
   - `export` before `agents-support`.
3. `gate-plan` before `agents-product` and `agents-architect`.
4. `agents-product` before `agents-architect` and `agents-reviewers`: it writes `intake.md` and
   `score-ideas.md`, which both of them list.
5. The fence's change to `toy-build.js` before the last of `agents-product`, `agents-analysis`,
   `agents-architect` and `agents-reviewers` is stacked.
6. `lint` comes after the six, or beside them. Its live tests then meet their files on the stack. With E3
   and E4 gone to seam 2, nothing of `lint` is needed below them.
