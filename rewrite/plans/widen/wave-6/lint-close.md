# Unit plan: `lint-close` (wave 6, package B6; the second of the two units of the lint's close)

Brief `rewrite/spec/packages/B6.md`; pages `SP/packaging/tests-lint.md`, `SP/tables/{lint-checks,
methods,roster}.toml`. Part B of the plan this file once held: part A is the unit `lint-first`
since the planning close of wave 6 (`LF` = `lint-first.md`; `O6` = `ORDER.md` here, section 4 and
THE ORDER OF THE CUTS; its 9.1 has the map). Subsections 3.1 to 3.4, decisions D1 to D18 and
tests T1 to T23 keep one numbering over the two files. **Base:** a join of the built trees of
every other key of the wave, with the units of waves 3 to 5 that section 4 names, the round
that emits `commit.made`, the round `ci-legs` and six close-out batches below it (`O6`): on it
everything this unit judges is **code**, read there; a plan is corrected for the names built
before the cut. `RS` = `RESOLUTIONS-tree.md` here (`RS` 5, L1, L3, L6: texts moved out of this
plan, part of it); `O6` holds over it. Paths as `LF`: `N`, `P`, `V`, `L`, `U`, `TH`, `X`, `SL`,
`RL`, `AF`, `CK`, `BD`, `SP`; `UL` = the six `L/test_agents_*.py`; `PV` =
`L/test_preview_catch_lint.py`; `CIW` = `L/test_ci_workflow.py`. A new test file is
`L/test_lint_close_<x>.py`, written `<x>`; `x::t` is its `test_t`.

## 1. Scope

**1.1 Built.** The switch on, and with it every half that waited; the skip of the roster lint
deleted; the per-method rows of `UL` in `AF`; the `open` cells of `L/checks.toml` emptied; the
tag's name read (RT-F3); the manifest's version and the two spec readers of `CK` (RT-F7, RT-F8);
what pytest really collects in CI, and one shape check of `ci.yml`, on the file as the round
`ci-legs` leaves it (`WR-ci-8`, `WR-ci-12`); every documented event type emitted, with no
exemption; `RUFF_KNOWN` empty; the column `findings` of `methods.toml` (`WB-prelude-4`); the
four entries the batch `co-preview-lint` left.

**1.2 Already there** (the base, from `lint-first`). The sorted rows and their lint; the
Markdown readers; `CK.COMPLETE = False` with every `complete` parameter; `CK.SMOKE_EXITS`;
`SL.never_emitted_problems`; `L/lint_close_breaks.json`; `L/test_lint_close_events.py`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `gen_reference --check` | `docs-user-1` (7), by shipping `tools/gen_reference.py` | The one `SKIP` line; L-DOC's `open` cell may keep its clause on the generated pages only while that file is absent (D16) |
| `holdout-evaluator`'s `## Severity` | LC-2 (`LF`), for A6b | D12's clause is one-way (`agents::findings`) |
| The two launcher checks of `CK` | The batches `co-load-tests`, `co-check-bound`, below this unit | - |

**1.4 Ordinary use.**

| # | Must work (the file that leads there) | Test |
|---|---|---|
| U1 | `uv run --no-sync python tools/check.py [static]` from `N`, the switch on, on the tree that holds every unit of waves 1 to 6 | Section 8; `done::live` |
| U5 | A unit adds a `test_*.py` under a directory a job of `ci.yml` runs: it is collected by exactly one job, with no edit of `ci.yml` | `ci::collect` |
| U6 | `tools/release.py prepare <the next patch>` in a layout as after X3, then the registered checks: none fails | `U/test_release_tools_x3.py::test_after_prepare` |
| R2 | Refused with the switch on: a design command not registered; a roster name or design schema not on disk; an untagged version with no heading; a table rule with no row; a documented event type nothing emits; a row of `RUFF_KNOWN` | `done::live`, `events::live`, `done::ruff` |
| R3 | Refused by the preview lint: a bare catch over a file-touching call through a method shorthand, or beside a call outside the closed set; passed: an honest bare catch beside a function that touches files elsewhere | T23 |

**The corpus.** None is read.

## 2. Files

Shipped bytes: about 10 fewer (the binding, if it stands; `is_reviewer`'s clause).

**New.** `L/test_lint_close_{done,agents,ci}.py`.

**Extended,** each a line of `paths.txt`.
- `CK`: `COMPLETE = True`; `RUFF_KNOWN = {}`; `plugin_manifest` holds `version` to
  `\d+\.\d+\.\d+` and, where `CHANGELOG.md` has a released heading, to the newest of them
  (L-DOC's reader) (RT-F7); `spec_literals_are_the_generated_set` and
  `checkpoint_calls_match_the_signature` read `SPEC_DIR`: while a `rewrite/` is expected an
  absent spec is `CheckError("cannot measure: ...")`, and after X8 they read every `*.md` under
  `tests/design` and cannot measure when it holds none (RT-F8).
- `RL`: the `@unittest.skip` of `test_nothing_in_the_roster_is_absent_from_disk` deleted.
  `AF` and `UL` (D11). `SL.version_tagged` lists `vsdd-factory--v<version>` (RT-F3).
  `L/checks.toml` (D16). `L/test_lint_close_events.py`: `live`. `L/lint_close_breaks.json`:
  this unit's rows.
- `CIW`, after the round `ci-legs`: `shape_problems(doc)`, first in `general_problems`, with
  `test_shape_slips` (`RS` L6).
- `PV` and `U/co_preview_lint_breaks.json`, after the batch `co-preview-lint`: D17.
- `BD::is_reviewer`: the tier clause goes (D12). `U/test_release_tools_x3.py`
  (`release-tools`' file): `test_after_prepare` expects no failure; the `xfail` of
  `test_spec_checks` goes.
- **Story-path statement,** only if the base still holds it: `V/rules/step_results.py::_store`,
  `stored = step_store.store_step(` as `origin-refusals` left the call: the binding dropped,
  the call kept. Held by `TH/test_step_results.py`.

**Generated.** None. **Spec files** (the sentences: `RS` 5, L1). `tables/lint-checks.toml`:
L-ROSTER's second sentence goes; L-DOC's "-- with COMPLETE" goes and its last sentence names
the tag. `packaging/tests-lint.md`: its `COMPLETE` sentence goes. `tables/methods.toml`: D12.

**Not touched.** `L/roster.toml`; `L/test_hooks_wiring.py`; `L/test_flag_duties.py`;
`L/test_hand_commits_methods.py`; `L/docs_contrib_*`, `L/test_docs_contrib_files.py`; the
workflow lints of the workflow units; `ci.yml` itself; agent, method and skill files; the
preview app. A check that fails on a shipped file is its unit's finding.

**Test support.** `SL.plugin_tree` under `tmp_path`; `U/release_tools_layout.py` as built.

## 3. Interfaces this unit provides

**3.3 Changed promises.** `AF.tools_expected(sets) -> list[str]`, in order, replaces
`_tools_expected` (callers: `AF` and three `UL` files); `SL.version_tagged` reads another tag
(no caller pins the name); `CK.COMPLETE` is true; `CK.plugin_manifest` passes a version after
1.0.0.

**3.4 What a later unit meets.** With the switch on, each name, command, schema, row and mention
a unit adds is held from both sides at its sync. `[L-DOC].open` is `""` once
`tools/gen_reference.py` is a file: `docs-user-1` strikes its own clause, and neither unit edits
the other's test (D16). `ci::collect` holds a new test file to exactly one job of `ci.yml`.
`shape_problems(doc) -> list[str]` in `CIW`.

## 4. Interfaces this unit needs

**At the base** (opened; all code). `LF`'s names (its 3.1 to 3.3). `RL.absence_problems`; `AF`:
the four per-method tables, `AGENT_METHODS`, `_tools_expected`; `BD.is_reviewer(name, roster,
text="")`; `CIW`: `general_problems`, `pytest_calls`, `coverage_problems`, `load_ci`;
`U/test_observe_event_types.{every_sites, documented_types}`; `PV`: `METHOD_HEAD`, `BOUND_HEAD`,
`PROPERTY_HEAD`, `_bound_body`, `_file_touchers`, `_offenders`, `_unnamed_calls`,
`OWN_BLOCK_WORDS`, `BLOCK_HEAD_CASES`, `TAIL_WORD`, `WORD_TAIL`.

**EARLY CUT.** Every row is code on the base; "if it changes" says what is read again at the cut.

| Unit (wave) | Needed, by name | If it changes |
|---|---|---|
| `lint-first` (6) | 1.2 | - |
| `wf-spike-discover` (3), `wf-{wave,verify,maintain,feature}`, `team-claims`, `release` (4) | The roster's file names, under D9's rule; `work-claim.schema.json`, `claim take`; `release` registered | A step name off the forms is its unit's finding |
| `wf-release`, `hub-run`, `team-handoff` (5) | `P/workflows/release.js`; `multi.js`, with `gate contracts`, `gate integration`, `repos split`, `repos scan` registered; `claim release` registered | Nothing: the roster and the design name them |
| `release-tools` (5) | `tools/release.py::tag_name(version)`, `vsdd-factory--v<version>`; `CK.design_path`; `MANIFEST.toml` lists `tables`, `commands`, `topics`; `x3::after_prepare`, `x3::spec_checks` | The literal in `SL.version_tagged`; the two hunks |
| `origin-refusals` (4) | `_store`'s call, with or without the binding | The statement of section 2 |
| `docs-contrib` (6) | A line `## 1.0.0`, optionally ` — <text>`, in `N/CHANGELOG.md` | Nothing |
| `flags-duties-a` (6) | `[L-FLAG]` in `L/checks.toml`, `open = ""`, and in `lint-checks.toml`; L9 lifted in `L/test_agents_architect_files.py`; no bound of `UL` changed | D11 takes the rows as left |
| `hand-commits-1` (6) | Its section in three reviewer methods; `L/test_hand_commits_methods.py`; no line of `UL` | D11's views allow `##` sections between `## Steps` and `## Do not` |
| `team-delivery` (6) | `L/test_{story,wave,verify}_workflow.py` as it leaves them | A sync |
| `flags-duties-b`, `flags-duties`, `hand-commits`, `team-delivery-a`, `proof-drivers` (6) | Their test files under directories a job of `ci.yml` runs; their emit sites, schemas and mentions | `done::live`, `ci::collect` name what differs |
| The round that emits `commit.made` | A gate's emit site of that type | `events::live` |
| The round `ci-legs` | `ci.yml` with the job `unit` split into legs; a new `test_*.py` under an existing directory falls in exactly one leg with no edit; the job `workflows` and its `node --test` line kept | `ci::collect`, `shape_problems` are written for that file |
| The batches `co-load-tests`, `co-skills-lint`, `co-preview-lint`, `co-tests-small`, `co-check-bound`, `co-tests-late` | `CK`'s two launcher checks; `PV` at the batch's sealed commit; `tables/step-methods.toml`, `plugin-manifest.md` | D17's anchors |

**The cut:** when every other builder of the wave is done, the units of waves 3 to 5 above are
built, the two rounds are sealed and the six batches closed: from a join of their trees.

**One home.** Read, never retyped: every design file through `CK.design_path`; the roster; the
registered commands; `tag_name`'s form. New shared names: `AF.tools_expected`; `shape_problems`.
**WAVE 5 AS READ.** `RS` 5, L5, as the close corrected it.

## 5. Design decisions

- **D11. The rows into `AF`.** `AF.METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`, `COMMITTING_METHODS`
  gain the rows of `test_agents_builders.py` (`GATES`, `DATAS`, `TEN`), `test_agents_support_files.py`
  (`SUPPORT_METHODS`), `test_agents_architect_files.py` (`DATA_SCHEMAS`) and the data tables of the
  reviewers and the analysis. Each such constant becomes a view computed from `AF`; `_under_rows` and
  every `mock.patch` of an `AF` table go. A view reads a method file by its headings and allows
  `##` sections between `## Steps` and `## Do not`, which two units of this wave add.
- **D12. `WB-prelude-4`.** The column is `findings = true` in `tables/methods.toml`, B6's table of one
  row a method (ruled: whether a method returns findings is the method's property): on each method
  whose `AF.METHOD_DATA` schema has a `findings` property, tied both ways. `AF` holds: an agent that
  owns such a method carries the line `## Severity`. `is_reviewer` loses its tier clause; the
  builder holds with a test that all six rostered reviewer agents carry that heading, so no stamp
  changes.
- **D13.** `events::live` passes no exemption: the gates emit `commit.made` since the round
  below this unit.
- **D16. `open` after this unit** (`RS` 5, L3). Every cell is emptied. From `[L-DOC].open` the
  unit removes its own clause, the one on COMPLETE, with the `; ` that joins it to another: it
  sets no fixed text. `done::open_cells`: every cell is `""`; L-DOC's may hold only the clause
  on the generated pages, and only while `N/tools/gen_reference.py` is no file. Two pointers go
  to the header comment.
- **D17. The preview lint** (`PV`; the four entries of the batch `co-preview-lint`, as their
  outcome records give them). (1) `METHOD_HEAD` counts only where the balanced `(...)` is
  followed by `{`, and `_bound_body` keeps that block: a method shorthand's body is read, a call
  site is not. (2) `BOUND_HEAD` and `PROPERTY_HEAD` keep only an arrow, a function expression or
  an object literal. (3) The member match holds only for `fs` bindings and object-literal
  bodies. (4) The closed set of part (c), `BARE_CLOSED`, is brought from
  `refs/kept/fix-preview-r2-2` into the bare branch: beside a listed call a bare catch passes
  only when every other call of its try body is in the set. (5) `BLOCK_HEAD_CASES` gains a `try`
  case whose honest answer stands in the nested try's own block. (6) Both `WORD_TAIL` go;
  `_unnamed_calls` reads `TAIL_WORD`. (7) The two false sentences of the module docstring state
  the rule as built. The shipped scan stays `(47, [])`.

**5.1 When it cannot measure, and input it does not expect.** A workflow document that is no
mapping at some node: a problem (`test_shape_slips`). A pytest call of `ci.yml` that
`--collect-only` cannot run: `cannot measure`, naming the call (`ci::collect`). No emit site
found: `cannot measure` (`events::live`). The spec absent while a `rewrite/` is expected:
`CheckError` (U6). No new broad `except`.

**5.2 Kill points and shared state.** None: the unit writes nothing. **5.3 Destructive
actions.** None.

**5.4 Text the unit reads but does not control.** All closed. **Workflow YAML:** one shape check
before any rule. **The preview app's JavaScript:** D17's heads, each a definition's form;
anything else is not a toucher's definition, and a bare catch beside a call the closed set
lacks is flagged: the error is toward flagging.

## 6. Findings

Outcome `fixed` unless said.
- `LINT-F1`: `RUFF_KNOWN = {}`, with `lint-first`'s six statements and the binding of `_store`.
- `L2-catchup-fix-3`: part 3, `events::live`. `L2-c2-b6-fix-1`: `TestQuotedToolsLines` stays
  over every agent file (`agents::quoted_kept`).
- `WR-ci-8`, `WR-ci-12`: each numbered part is confirmed built at the base
  (`test_coverage_loopholes`, `test_general_rules`; `RS` L6). Built here, the remainders their
  records hand on: `ci::collect` runs each pytest call of `ci.yml` with `--collect-only -q` and
  holds each tracked `test_*.py` under a directory the verdict counts to exactly one job;
  `shape_problems(doc)`.
- `WR-agents-reviewers-C1-3` (`tools_expected`; `_tools_in_order` and its agreement test go);
  the per-method rows (D11); the 51 schema names; `WB-prelude-4` (D12).
- RT-F3 (`version_tagged`, `done::tag`), RT-F7, RT-F8: `release-tools`' findings for B6.
- `fix-preview-C2-1`: D17 (1), (4), (7), with a test and a break for each head and for the set.
  `fix-preview-r2-C1-1`: D17 (5), with its break. `co-preview-lint-C1-1`: D17 (1) to (3).
  `co-preview-lint-C1-2`: D17 (6).
- Not written: LC-1 (the event is emitted) and LC-4 (the asked texts are granted to
  `lint-first`).

## 7. Tests

Breaks are data: this unit's rows of `L/lint_close_breaks.json`; D17's in
`U/co_preview_lint_breaks.json`. A refusal case first sees its input pass. No test pins a
count: each reads the tree.

| # | File, name | Proves | Break |
|---|---|---|---|
| T13 | `ci::collect`; `CIW::test_shape_slips` | `WR-ci-8`: over the split file, a test file under a counted directory in no leg, and one in two, are named; `WR-ci-12`: each node of the live document replaced in turn | A leg's path dropped; the shape check skipped |
| T18 | `done::live`, `open_cells`, `tag` | Every half clean with the switch on; D16, with and without the generator; a scratch repository with no tag, `v1.2.3`, then `vsdd-factory--v1.2.3`: false, false, true | `COMPLETE = False`; a workflow file removed; L-DOC exempt by id; the prefix dropped |
| T19 | `agents::rows`, `views`, `tools_order`, `quoted_kept`, `findings`, `severity` | D11, D12: the tables cover the methods on disk; no `mock.patch` of them in `L`; a method file with a `## Feature flags` section reads; the six reviewer agents carry `## Severity`; `is_reviewer` worked | A row out of `AF`; the tier clause restored |
| T20 | `events::live` | D13: `documented - emitted` is empty on the tree, launcher literals counted | The emit site of `commit.made` removed in a scratch copy; an exemption passed |
| T21 | `done::ruff` | `CK.RUFF_KNOWN == {}` and ruff is clean | An unused import planted |
| T22 | `U/test_release_tools_x3.py::test_after_prepare`, `::test_spec_checks` | RT-F7: after `prepare`, no failure. RT-F8: the two planted faults fail their checks, no `xfail` | The pin restored; the read put back |
| T23 | `PV`: `test_method_shorthand_is_read`, `test_heads_read_definitions_only`, `test_closed_set`, the `try` case of `test_return_in_a_block_head_is_the_answer` | D17: the record's two shorthand cases are flagged; the honest bare catch beside a toucher elsewhere gives no offender; each spelling of the record beside `JSON.parse(p)` is flagged; `(47, [])` | `METHOD_HEAD` out; `PROPERTY_HEAD` out; `try` out of `OWN_BLOCK_WORDS`; the set emptied; the member match widened |

Environment: the template's; the children of `ci::collect` run with `-B`, and it states no
bound in seconds.

## 8. Order of work, and what the builder returns

Before: every unit section 4 names on one tree. The measured set is `lint-first`'s
(`tests/lint`, `tests/hooks`, its holders and its eight files of `U`) with
`U/test_release_tools_x3.py`, `TH/test_step_results.py` and `L`'s new files, one line through
the queue; then `tools/build.py --check` and `tools/check.py static`, which must be green but
for the one `SKIP` line of `gen_reference`. Steps: the switch; the skip; D11, then D12; the
tag's name, RT-F7, RT-F8; `L/checks.toml`; `events::live`; `ci`; the binding and the table;
D17; the spec sentences; `done`. The real story run is owed before the landing (a rule's
source, if the binding is dropped). The landing commit's full check judges the rest.

**The return:** the template's seven items; the plugin's size; each check that failed on
another unit's file with the switch on, by unit; the new check names of `ci.yml` as read.
