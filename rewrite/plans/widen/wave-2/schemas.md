# Unit plan: `schemas` (wave 2)

- **Package** C1 (`rewrite/spec/packages/C1.md`). Spec: `SP/topics/result-schemas.md` (the rules); the
  seven files `SP/schemas/<name>.schema.json`; `SP/conflicts/records.md` Part 2 (the design gives these
  field lists no types); the lists, `rewrite/history/design-v1/pipeline.md` 2.10.8 and `state.md` 2.16.
- **Base** trunk `f8db295b`, seam 1 (`widen/seam-1`, `49c010cb`) and seam 2 below the unit. After: none,
  so no promise of wave 1 is used. Rules: `../SHARED-FILES.md`, "Schema files", "Schema name sets".
- **Paths** as `../ORDER.md`; `SC` = `P/schemas`, `FX` = `U/fixtures/schemas`, `SP` = `rewrite/spec`.
  **The seven:** `delta-data`, `outline-data`, `module-map-data`, `score-data`, `sweep-data`,
  `release-result`, `repos-split-result`.
- Planned against the base, not the checkout's uncommitted files; of those it uses only
  `story_ready.make_project` and `write_caller`, the same in both.

## 1. Scope

**1.1 Built by this unit.** The seven schemas, typed and with every field required, each with fixtures;
three additions to shipped schemas (two members of the survey's `config` typed; the descriptions of
`head` and `bc_paths` made true); the seven spec files turned into pointers and three sentences in
`result-schemas.md`; one test file.

**1.2 Already there** (the functions are in section 4). `SC/` holds 30 schemas:
`survey.config` is a bare object, and `step-result.head` reads "Commit the step left its branch at; empty
if it made none." `U/test_schema_fixtures.py` runs every `FX/<name>/valid_*.json` and `invalid_*.json`
(with its `.expect.txt`), so a new directory is tested with no edit of that file. `tools/build.py` writes
each file in `LITERAL_NAMES` as a `const S_* =` into the `generated:schemas` block of
`workflow-lib/prelude.js`; a property's `description` stays in the literal, so agents read it.

**1.3 Left out, and to whom.**

| What | Who | Meanwhile |
|---|---|---|
| The 13 other schemas the tree lacks; `workflow-launch` | Their units (`../SHARED-FILES.md`); `origin-verdict` (3) | Not this unit's names |
| `survey.config`: `tier_override` typed, its three members required (D7) | `prelude` (3); a line each for S3, S1 (section 6) | The story script blocks on a `tier_override` that is neither (step 6's test); nothing reads `config.holdout` before `wf-wave` (4); T9b fails if a member is required before the survey prints it |
| The values of `release-result.state`; the names of a score's `dimension` | `release` (4); `wf-spike-discover` (3) | Any string passes; the script's gate is `ok` |
| `data.feasibility`, `data.superseded`: read, and in no schema | Open question 1 | `S5P-N2` part 3 |
| The two tool outputs in `tools/check.py`'s `relayed` | That file's owner (need N1) | T6 holds the rule |

**1.4 Ordinary use.** The unit ships data files and no command, and reads no shell text: the corpus
does not apply. The rows are what shipped files lead to.

| # | Row | Test |
|---|---|---|
| | *Must work* | |
| 1 | After `tools/build.py`, `tools/build.py --check` and `tools/check.py` pass; the seven literals exist | T7; the checks |
| 2 | `sh P/bin/vsdd survey story --subject S-9.01 --json` in a story-ready project prints an object the edited schema accepts, with `review_rules` and three thresholds | T9a |
| 3 | The same call with no caller marker (exit 1): the refusal object is accepted, `config` is `{}` | T9b |
| 4 | An object of each designed shape passes the tool's checker and the workflow harness | T5; `test_valid_fixture_passes` |
| 5 | What an exit 2 prints for a command with one of the two tool outputs passes its schema | T6 |
| | *Must be refused* | |
| 6 | In each of the seven: a missing field, a wrong type, a value outside its range | T5; `test_invalid_fixture_fails` |
| 7 | A survey whose `holdout` lacks a threshold or holds one outside 0 to 1, or whose `review_rules` is no string | T8; `FX/survey` |

## 2. Files

**New.**
- `SC/<name>.schema.json` for the seven: 3.1. Layout as `SC/intake-data.schema.json`.
- `FX/<name>/valid_<x>.json` and `invalid_<x>.json` for the seven, as below. Each invalid file has
  `invalid_<x>.expect.txt`, words of the checker's message (`$.ui: missing required property`;
  `expected array, got string`; `11 is greater than the maximum 10`; `is not one of`).
- `U/test_schemas_widen.py`: section 7.

| Schema | Valid | Invalid |
|---|---|---|
| delta-data | `trivial` (feature, severity `""`, empty lists, 0); `hotfix` (bug-fix, critical; a module name with a space and an é) | `missing-field` (no `ui`); `unknown-intent`; `negative-estimate` |
| outline-data | `empty` (`epics: []`); `two-epics` (a title with an é, a story id with a space) | `missing-depends-on`; `contracts-as-text` |
| module-map-data | `empty`; `two-modules` | `missing-language`; `files-as-list` |
| score-data | `bounds` (values 1, 10, 5.5) | `zero`; `eleven`; `value-as-text` |
| sweep-data | `none`; `one-finding` (the object of `FX/finding/valid_code-finding.json`, its key in `fixable`) | `missing-sweep`; `bad-finding` (the object of `FX/finding/invalid_owner.json`) |
| release-result | `done`; `refused` (`ok` false, `error` set, the rest `""`) | `missing-error`; `ok-as-text` |
| repos-split-result | `two-repos`; `refused` (`repos: []`) | `missing-error`; `repo-without-path` |

**Extended.** No existing test changes.
- `SC/survey.schema.json`: `config` gains `properties` and a description (3.2). Nothing else.
- `SC/step-result.schema.json`, `SC/story-unit.schema.json`: one description each (3.3).
- `FX/survey/`: `valid_config-typed` (`valid_minimal` with the three members, `tier_override` null);
  `invalid_holdout-short` (one threshold); `invalid_holdout-over` (1.01); `invalid_review-rules-as-number`.
- `FX/story-unit/valid_empty-contract-path.json`: `valid_minimal` with two ids in `bcs` and `bc_paths`
  `["/p/x.md", ""]`.

**Generated** by `tools/build.py`: the schema block of `workflow-lib/prelude.js`; the stamped regions
of `TW/toys/*.js` and `WF/*.js`.

**Spec files.**
- `SP/schemas/<name>.schema.json` for the seven: each becomes a pointer, in the words of
  `SP/schemas/intake-data.schema.json` with its own name.
- `SP/topics/result-schemas.md`, three additions. After "required by that step's data schema.": "A fact
  an agent's row or method names that the step's data schema does not declare is not a `data` field: the
  agent says it in `summary`." After "a clerk relaying an error invents nothing.": "Each of those schemas
  declares `ok` and `error`: the dispatcher prints both on every refusal." A new bullet: "A schema that
  becomes a prelude literal gives each property one `type` name. The workflow harness refuses a `oneOf`,
  an `anyOf` and a list of types, and `emptyOf()` has no empty value for one; so
  `survey.config.tier_override` stays untyped, and `config` requires no member, until both read a union."

**Not touched.** `tools/build.py`, `tools/check.py` (seam 2; `lint`): a missing `LITERAL_NAMES` row is
reported, not added. The hand-written prelude and `TW/` (fenced). `U/test_schema_fixtures.py`,
`S/survey.py`, `C/dispatch.py`, `V/schema.py`. `SP/commands/`, `SP/agents/`: a stale sentence there is
a finding with its replacement (section 6).

**Test support.** `U/story_ready.py` for T9. Every fixture is a tracked file under `FX/`; the builder
runs `git check-ignore -v` on the new paths.

## 3. Interfaces this unit provides

**3.1 The seven.** Each: draft 2020-12, `$id` its file name, root `type: object`. At every object node
`required` lists every property and there is no `additionalProperties`. Every property has a
one-sentence `description` in the design's words; those a decision fixes are given. Keywords: `type`
(one name), `properties`, `required`, `enum`, `items`, `minimum`, `maximum`, `$ref`.

| File, literal | Properties |
|---|---|
| `delta-data`, `S_DELTA_DATA` | `intent`: string, enum `feature`, `enhancement`, `bug-fix`, `deprecation`, `port`. `severity`: string, enum `""`, `critical`, `high`, `medium`, `low` ("Of a bug fix; empty for any other intent."). `contracts_changed`, `contracts_added`, `modules`, `critical_modules` ("Those of modules that are critical; empty when none."), `cross_repo`: array of string. `ui`: boolean. `files_estimate`: integer, minimum 0 |
| `outline-data`, `S_OUTLINE_DATA` | `epics`: array of {`id`, `title`: string; `contracts`: array of string; `stories`: array of {`id`, `title`: string; `depends_on`: array of string}} |
| `module-map-data`, `S_MODULE_MAP_DATA` | `modules`: array of {`name`, `language`: string; `paths`: array of string; `files`: integer, minimum 0 ("The number of source files in the module.")} |
| `score-data`, `S_SCORE_DATA` | `scores`: array of {`idea`, `dimension`, `evidence`: string; `value`: number, minimum 1, maximum 10} |
| `sweep-data`, `S_SWEEP_DATA` | `sweep`: string. `findings`: array of `{"$ref": "finding.schema.json"}`. `fixable`: array of string ("Keys of the findings that can be fixed mechanically.") |
| `release-result`, `S_RELEASE` | `ok`: boolean. `error`: string ("One line; empty when ok."). `state`: string ("The part of the release the command reached; empty when it could not run."). `version`, `tag`: string |
| `repos-split-result`, `S_REPOS_SPLIT` | `ok`: boolean. `error`: string. `repos`: array of {`name`, `path`: string} |

**3.2 `survey.config`.** `type` stays `object`; no `required`; no `tier_override` property. `R` is
`{"type": "number", "minimum": 0, "maximum": 1}`.

```
"description": "The configuration values a run needs: tier_override (an object with model and effort, or null), review_rules, holdout with its three thresholds (topic:holdout-findings), and frame (a workflow's own values). Empty when the survey refused; a queued feature request prints it whole.",
"properties": {
  "review_rules": {"type": "string", "description": "The path of review-rules.md; empty when the project has none."},
  "holdout": {"type": "object", "description": "The thresholds holdoutFindings() needs, each a ratio from 0 to 1.",
    "properties": {"mean_min": R, "must_pass_min": R, "stddev_max": R},
    "required": ["mean_min", "must_pass_min", "stddev_max"]}
}
```

**3.3 Two descriptions.**
- `step-result.head`: "The commit the step's worktree is at when it returns. A step that ends with a gate
  returns that gate's sha, also when it committed nothing: gated() passes a gate only when its sha equals
  head. Empty when the step has no worktree, or no shell to read it."
- `story-unit.bc_paths`: "The absolute project path of each id in bcs, in the same order; the empty string
  in the position of an id that derives to no project file (S5P-N11: a reviewer has no shell to resolve
  an id)."

**3.4 Paths of the two tool outputs.** Every path carries every key. Done: `ok` true, exit 0, `error`
`""`. Refused, usage error or failed: `ok` false, exit 1 or 2, `error` one line, the rest as
`dispatch.empty_of(name)` gives them. The clerk silent twice: `emptyOf(S_*)`, `error` set by `relay()`.
While the job runs: `pending-output`, another schema.

**Errors.** None of its own: `ValidationError` and `ValueError` of `V/schema.py`, unchanged.
**Messages that say what to do.** None.
**Changed promises.** `survey.config` (3.2). Its producers at the base (`grep -rn '"config"\|config:'`):
`S/survey.py::_success` prints all three members, `_empty` prints `{}`, the canned surveys of `TW/` hold
`{}` or only `tier_override`. All pass (fact 3); no reader changes. `head`, `bc_paths`: text only.

## 4. Interfaces this unit needs

**In the code at the base.** `V/schema.py`: `validate(instance, schema, registry=None) ->
list[ValidationError]`; `load_registry(directory)` refuses a keyword outside its subset.
`C/dispatch.py`: `empty_of(name) -> dict`; `_relay_failure` prints `ok` and `error` for every command
with an output schema. `V/config.py`: `loads(text)`, `ConfigError`. `tools/build.py`: `LITERAL_NAMES`
(loaded as `T/lint/test_build.py` loads it). `TW/harness.mjs`: `validateValue(schema, value, where)`.
The prelude's `emptyOf(schema)`. `U/story_ready.py`, as the header says.

**Seams.**
- **Seam 2, below the unit** (the planning close writes its task). Planned against: `LITERAL_NAMES`
  holds the seven rows with the literal names of 3.1, and the name set of `tools/check.py` lists the
  seven, one-sided. The builder reads both first (section 8).
- **N1, not listed, returned as a need:** `relayed` in `tools/check.py` gains `release-result` and
  `repos-split-result`, one-sided.
- **The three edited schemas.** This is the one unit of wave 2 that edits `survey`, `step-result` and
  `story-unit`: a property another plan needs there is routed here by the planning close.
- **Through real code of the base:** T5, T6, T8, T9.
- **What other units take,** as 3.1 states it; the consumer writes the cross test. `survey-plan`
  (`RESOLUTIONS-state.md`, P2): `delta-data`'s `intent` enum is its `INTENTS`, the `severity`
  enum its `SEVERITIES` and `""`. Gates: `gate-plan` imports both and validates its delta file
  against `delta-data` (`P3SEAM-01`): `X/test_schemas__gate_plan.py`. Agents: the Result line
  of `delta-analysis`, `decompose`,
  `ingest-broad`, `score-ideas`, `pattern-sweep`, `docs-drift` names these fields with these types.
  Later: `gate-sweep`, the workflow units, `release`, `hub-run`.

**One home for each fact.** A threshold's range: `V/config.py` (`UNIT_RATIO`); the schema is a typed
view, tied by T8. The field lists: the design's rows, typed a second time by hand in T3. The finding in
sweep data: `finding.schema.json`, by `$ref`. The empty value of a type: `empty_of` and `emptyOf`.
**New shared names:** the seven file names (`SC/`) and literal names (`LITERAL_NAMES`, seam 2's).

**Facts about tools.** Run by the planner in a `mktemp -d` copy of the base, Node v24.21.0.
1. `validateValue` on `{oneOf: [{type: 'null'}, {type: 'object'}]}` with `null` throws `unsupported schema
   type undefined`; on `type: ['object', 'null']`, `unsupported schema type ["object","null"]`. `emptyOf`
   gives `""` for both. `minItems: 1` with `[]` is accepted.
2. `validate({'t': ''}, <that oneOf>)`: `value matches 0 of the 2 oneOf branches`. `empty_of('survey')`
   gives `config` `{}`.
3. With 3.2 put into the base's `S_SURVEY`, `validateValue` passes a `config` of `{}`, of
   `{tier_override: null}`, of `{tier_override: {model, effort}}` and the full one, `minimal(S)` and
   `alternate(S)`; a `holdout` with one key fails `missing required property`, 1.5 `above maximum 1`.
4. `new Function(preludeText + '\nreturn {emptyOf, S_SURVEY}')()` evaluates the base prelude outside the
   harness. `node --input-type=module -e '<script>' <path>` gives `<path>` as `process.argv[1]`.
5. `config.loads('schema = 1\n[holdout]\nmean_min = <v>\n')`: 0 and 1 load; -0.01 and 1.01 raise
   `ConfigError ... must lie between 0 and 1`.
6. Platform item 37: an open object accepts an added key. Not shown: whether the platform's check
   takes a nested `oneOf` with a `null` branch (open question 2).

## 5. Design decisions

- **D1. Which schemas.** The tree lacks 21 names of `SP/schemas/`: 13 have a unit, one is
  `origin-verdict`'s, the other seven are these.
- **D2. Types and required lists.** The design gives names only. Each field gets one JSON type from the
  sentence that uses it, and is required: a script may read any field of a step's data, and a relayed
  output prints every field. Objects stay open, as the built ones are.
- **D3. One `type` name per property, and only keywords both checkers enforce** (facts 1, 2). T5 holds
  it by running every fixture through both, not by a keyword list.
- **D4. `error` beside `ok` in both tool outputs:** `_relay_failure` prints both, and the built relayed
  outputs declare both. The two command files say otherwise: finding F1.
- **D5. Left to the reader's unit.** `state` and `dimension` are strings with no enumeration: the design
  names no values ("novelty and challenge" may be one name or two); the unit that builds the command or
  script adds the enum. A `repos` item is `{name, path}`, the keys every `[[repo]]` entry has
  (`SP/tables/config-keys.toml`), and stays open.
- **D6. Readings.** `value` is a number, not an integer: the design says "from 1 to 10" and the script
  takes a geometric mean. `files` is a count: `paths` already lists. `severity` admits `""`: the route
  reads it only for a bug fix (`SP/workflows/feature.md`).
- **D7. `survey.config` in two stages.** Typed in full it breaks files this wave may not write (facts 1
  to 3): both empty builders give `""` where the value is an object or null; the harness throws on a
  union; `S/survey.py::_empty` prints `config: {}` on every refusal; `TW/universal.test.mjs` hands
  `config: {}` in 19 places. Stage 1, here: the two members every checker can read, not required, which
  no producer at the base fails. Stage 2, handed on with its text (section 6): the rest.
- **D8. `data` holds declared fields only** (`S5P-N2`), as the built method files say ("Other facts go
  in `summary`"). Two fields with a reader are in no schema: open question 1.
- **D9. No wait for the first real run.** No story-path code is rewritten: two property schemas no
  built producer fails, and two descriptions that now say what the method files say. The generated
  text of `WF/story.js` changes; the story run from the stack's top exercises it.

**5.1 When it cannot measure, and input it does not expect.** The unit adds no check and no `except`;
the rows are what the schemas do with unexpected input.

| Case | Result | Test |
|---|---|---|
| A file of the seven does not parse, or holds a keyword outside the subset | `load_registry` raises `ValueError` naming file and path; every command stops. Existing code | `U/test_schema.py` |
| A string with a space, a non-ASCII letter or `../` in an id or title | Accepted: these schemas constrain no string's content. A reader that makes a path from an id refuses it with `store.safe_segment` | T5 over `valid_hotfix`, `valid_two-epics` |
| `true` or `"7"` for a number; `3.5` for a count | Refused: `expected number, got boolean`; `expected integer, got number` | T4 |
| An empty list; a key the schema does not name | Accepted; the script's gate decides on a list | T4 |
| No `node` on the path | T5 and T6 fail, they do not skip (as `T/conformance/test_conformance.py` does) | - |

**5.2 Kill points and shared state.** None: the unit writes nothing at run time.
**5.3 Destructive actions.** None.
**5.4 Text the unit reads but does not control.** None in product code. T5 reads the block the build
wrote as JSON after `const <name> = `; a name it does not find fails the test. Open surfaces: none.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `VSA-14` | 1 survey, 2 story-unit require every field: confirmed built (20 of 20 and 35 of 35 at the base). 3 `release-result` typed, all required: 3.1, T2, T6 | `fixed` |
| `L2-catchup-fix-1` | 1 `review_rules`, 2 `holdout` typed: 3.2, T8, T9a. 3 `tier_override` typed, 4 the three members required: `prelude` (3). 5 `holdoutFindings()` without silent defaults: W3, B4a | `left-for-builder`, text below |
| `S6B-story-workflow-2` | 1 `tier_override` a `oneOf` of null and `{model, effort}`, required: `prelude` (3), in the edit below. 2 the story scenarios run again: W2, with that edit | `left-for-builder`: "Built here: nothing in the shipped file; a union breaks the harness and both empty builders. Remainder: the edit of `L2-catchup-fix-1`, after its probe" |
| `S4B-survey-2-3` | 1 the `where` text skips an empty member: recorded built in `WF/story.js`, which the base lacks; the builder confirms the test `the where text skips an empty contract path` on its base. 2 the schema says the member may be empty (at the base it does not, whatever the ledger says): 3.3, T10 | `fixed` when 1 is confirmed; else `left-for-builder`, remainder W2 |
| `S5P-N2` | 1 the rule: spec text, the first sentence added to `result-schemas.md`. 2 the rows of `SP/agents/*.md` that list as `data` what no schema declares (`tests_added`, `harnesses`, `files_covered`, `screens` and the like): the agents packages, each for its rows ("in `data`: the fields of the linked schema; in `summary`: the others"). 3 `data.feasibility`, `data.superseded`: open question 1 | `left-for-builder`: "Built here: the rule. Remainder: parts 2 and 3" |
| `S5P-N8` | 1 the description says what `gated()` does: 3.3, T10 | `fixed` |

**The text of `L2-catchup-fix-1`.** "Built here: `config.review_rules` and `config.holdout` typed in
`survey.schema.json`, with fixtures. Remainder for B4a and B5 (`prelude`), in one commit: `emptyOf()`
gives `null` for a property with a `null` branch; `validateValue`, `minimal` and `alternate` read
`oneOf`; the canned surveys of `TW/` carry the three members; `config` gains `"tier_override": {"oneOf":
[{"type": "null"}, {"type": "object", "properties": {"model": {"type": "string"}, "effort": {"type":
"string"}}, "required": ["model", "effort"]}]}` and `"required": ["tier_override", "review_rules",
"holdout"]`, with fixtures in `FX/survey`. In that commit, as hunks named in wave 3's
`paths.txt`: `dispatch.empty_of` by the same rule (S1); `S/survey.py::_empty` prints `config` as
`empty_of("survey")["config"]`, and `survey feature`'s queued path prints the three members,
its id in `config.frame.queued` (S3). W3 with B4a: `holdoutFindings()` defaults no threshold."

**Findings this unit writes.** F1, G7: the output lines of `SP/commands/release.md` and `repos-split.md`
become `{ok, error, state, version, tag}` and `{ok, error, repos}`, the registry summaries too. F2, B6:
need N1, if the base lacks it.

## 7. Tests

All in `U/test_schemas_widen.py`, but the last row.

| Test | Proves | Break |
|---|---|---|
| T1 `test_the_seven_ship_with_fixtures` | Each of the seven is in `SC/` with the draft and its `$id`, a valid fixture and an invalid one with its sidecar | Delete `SC/score-data.schema.json` and `FX/score-data/` |
| T2 `test_every_field_is_typed_and_required` | At every object node of the seven: `required` equals the property names; each property has one `type` name or is a lone `$ref` | Drop `ui` from `required` in `delta-data` |
| T3 `test_field_lists_are_the_designs` | The property names of each, root and items, equal a table typed in the test from the design's rows, plus `error` (D4) | Rename `fixable` |
| T4 `test_worked_examples` | The table below, one case a row, through `vsdd.schema.validate` | `maximum` 11 in `score-data`; `minimum` -1 in `holdout` |
| T5 `test_both_checkers_agree_on_every_fixture` | For the seven and `survey`: every `valid_*` passes `validate` and, against the generated literal `LITERAL_NAMES[file]`, `validateValue`; every `invalid_*` is refused by both | Give `value` the type `["number", "string"]` and build: the harness throws on `valid_bounds` |
| T6 `test_relayed_outputs_print_every_field` | For the two outputs: `{**empty_of(name), "ok": False, "error": "refused"}` passes and its keys equal the properties; in Node `{...emptyOf(S), ok: false, error: 'x'}` passes `validateValue` | Remove `error` from `release-result` |
| T7 `test_the_seven_are_prelude_literals` | Each file is a key of `LITERAL_NAMES`; its `const` is in the block with the file's property names; the finding in `S_SWEEP_DATA` is inlined | Add a property to `SC/delta-data.schema.json` and do not build |
| T8 `test_holdout_range_is_the_configurations` | For 0 and 1, `config.loads` loads and the schema accepts; for -0.01 and 1.01, `ConfigError` and a refusal | `maximum` 2 in 3.2 |
| T9a `test_real_survey_passes_the_edited_schema` | Row 2 of 1.4, through `sh P/bin/vsdd`: exit 0, the object passes, `config` has a string and three numbers | Type `review_rules` as `integer` |
| T9b `test_refused_survey_passes_the_edited_schema` | Row 3: with no marker exit 1, the object passes, `config == {}`; the same call with a marker is T9a | Add `"required": ["holdout"]` to `config` |
| T10 `test_descriptions_say_what_the_code_does` | `head`'s description names the gate's sha, in `SC/` and in `S_STEP_RESULT`; `bc_paths`'s says "empty string" | Restore the old `head` sentence |
| Existing: `U/test_schema_fixtures.py::test_valid_fixture_passes`, `test_invalid_fixture_fails` | Rows 4, 6, 7 of 1.4: each new fixture, with its sidecar | Remove `"minimum": 1` from `value` |

**T4, worked by hand from the sentence cited.**

| Sentence | Accepted | Refused |
|---|---|---|
| "`value` from 1 to 10" (`pipeline.md` 2.10.8) | 1, 10, 5.5 | 0, 0.99, 10.01, 11, `"7"`, `true` |
| A threshold "must lie between 0 and 1" (`V/config.py`) | 0, 1, 0.85 | -0.01, 1.01 |
| `files_estimate`, `files`: a count | 0, 3 | -1, 3.5 |
| "Every field of those schemas is therefore required" (`result-schemas.md`) | The valid fixture of each of the seven | The same with each root field removed in turn: the message names the field |
| Objects stay open (D2); a list may be empty | A valid fixture with an added key; each list `[]` | - |

**T5 and T6 in Node.** One inline script, run as `node --input-type=module -e <script> <cases.json>`,
the cases file under `tmp_path`: it imports `validateValue` from `TW/harness.mjs` by file URL, evaluates
`workflow-lib/prelude.js` as in fact 4, and prints one JSON object of case name to `""` or the message.

**Environment.** The template's. A child process has a timeout of 120 s (it holds while eight
suites run), `HOME` the project's parent, `VSDD_CALLER` for T9a, and `PATH` as in
`U/test_survey_cli.py` (the launcher needs `uv` and `git`). No test reads `rewrite/spec`, lists
files or starts a session.

## 8. Order of work, and what the builder returns

**Before.** Seam 2 on the stack below the unit; steps 4 and 5 of the slice committed.

1. Read `LITERAL_NAMES` and the name set of `tools/check.py` at the base. If one of the seven is absent
   or has another literal name, stop and report (`../ORCHESTRATION.md` 6.2).
2. Write the seven schemas and their fixtures; run `tools/build.py`; write T1 to T7.
3. Edit the three shipped schemas (3.2, 3.3), add their fixtures, run `tools/build.py`; write T8 to T10.
4. The spec files of section 2; `python3 -B rewrite/tools/spec_lint.py`.
5. While working: `uv run --no-sync python -m pytest -q tests/unit/test_schemas_widen.py
   tests/unit/test_schema_fixtures.py tests/unit/test_dispatch.py tests/unit/test_survey_cli.py
   tests/lint/test_build.py`, and after each build `node --test tests/workflows/*.test.mjs
   tests/conformance/*.test.mjs`. Then every check of `../ORCHESTRATION.md` 3, once.

**Not to touch:** section 2, "Not touched". If a test of `TW/` or `U/test_dispatch.py` turns red at step
3, the base differs from fact 3: stop and report.

**Return** the template's seven items: the break report, with the build run where a break says
so; the read-back of `result-schemas.md` and the seven pointers, with a search of `rewrite/spec`
for `{ok, state, version, tag}` and `{ok, repos}` (F1); F1, F2 and need N1.

**Open questions.**
1. *For the orchestrating session.* Fields the design reads are in no schema: `data.feasibility`
   (`ok`, `issues`), read by the `spec` script (`SP/workflows/spec.md`) and, with
   `data.recommended`, by `survey-plan`'s packet; and `data.superseded` (paths), read by the
   checkpoint (`SP/commands/checkpoint.md`). Either two names join the registry and seam 2
   (proposed: `architecture-data`, `research-data`, built by a `widen-fix-open` run on this unit's
   files), or the readers' units (`wf-spec`, `survey-build`) take the facts from elsewhere. Default:
   not built here; `S5P-N2` carries it.
2. *A probe, owed before stage 2 of D7, not before this unit.* Does the platform's schema check accept
   a nested property that is a `oneOf` of `{type: null}` and an object, for `null` and for an object?
   Yes: the text in section 6 stands. No: "none" becomes an object with `model` and `effort` `""`,
   which changes `S/survey.py::_tier_override` and the story script's check.
