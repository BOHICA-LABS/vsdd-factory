# Unit plan: `lint-first` (wave 6, package B6; the first of the two units of the lint's close)

Brief `rewrite/spec/packages/B6.md`; pages `SP/packaging/tests-lint.md`, `SP/tables/{lint-checks,
rules}.toml`. Part A of the plan `lint-close` once held, a unit of its own since the planning
close of wave 6 (`O6` = `ORDER.md` here, section 4 and THE ORDER OF THE CUTS; its 9.1 has the
map); `lint-close.md` (`LC`) is part B, cut last of the wave. Subsections 3.1 to 3.4, decisions
D1 to D18 and tests T1 to T23 keep one numbering over the two files. **Base:** the top of the
stack of closed units, `df1669a3`: planned against that code, and cut at once. Builds on
`../wave-2/lint.md`, whose decisions stand; `RS` = `RESOLUTIONS-tree.md` here (`RS` 5, L1, L2,
L4: texts moved out of this plan, part of it); `O6` holds over it. Paths: `N` = `next`; `P` =
`N/plugins/vsdd-factory`; `V` = `P/py/vsdd`; `L` = `N/tests/lint`; `U`, `TH`, `X` =
`N/tests/{unit,hooks,cross}`; `SL`, `RL`, `AF` = `L/{shipped_lint,test_roster_lint,
test_agent_files}.py`; `CK`, `BD` = `N/tools/{check,build}.py`; `RG` = `V/hooks/registry.py`;
`RT` = `SP/tables/rules.toml`; `SP` = `rewrite/spec`. A new test file is
`L/test_lint_close_<x>.py`, written `<x>`: the stem stays `lint_close` for both units, and
`paths.txt` gives each file to one of them; `x::t` is its `test_t`.

## 1. Scope

**1.1 Built.** The rows of `RG` sorted into `RT`'s order, with the lint that keeps them; the
Markdown readers on a stated grammar (`WR-lint-15`); six of ruff's seven findings cleaned and
the table of tolerated findings held current both ways (`LINT-F1`); every half the base already
satisfies made two-sided; every waiting half a pure function behind one switch, fixture-tested;
`check.py e2e-smoke` (ES-1); the frame in L-SKILL (SC-6); the reader of event types nothing
emits, as a pure function; section 6's small findings.

**1.2 Already there** (read). `SL.COMPLETE = False`, read by four lint files; what waits at the
base is fact 3.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The switch on, the skip deleted, the per-method rows, the `open` cells of L-ROSTER, L-XREF, L-POLICY, L-TEMPLATE, L-DOC; `ci::collect` and the shape check of `ci.yml`; the live check that every documented event type is emitted; an empty `RUFF_KNOWN`; the preview lint's four entries | `lint-close`, cut last of the wave | Each half reads the switch (`halves::*`); `events::fixture` holds the function |
| The binding `stored =` in `V/rules/step_results.py::_store` | `origin-refusals` (4), in its own change of that call; `lint-close`, if it still stands at its cut | Its row of `RUFF_KNOWN` stays while ruff reports it (T15) |
| `gen_reference --check` | `docs-user-1` (7), by shipping `tools/gen_reference.py` | The one `SKIP` line |
| `holdout-evaluator`'s `## Severity` | LC-2, for A6b | D12's clause, part B's, is one-way |
| Forms the grammars do not read (5.4) | LC-3, one entry | Passed without a word (`markdown::unread`) |

**1.4 Ordinary use.**

| # | Must work (the file that leads there) | Test |
|---|---|---|
| U1 | `uv run --no-sync python tools/check.py [static]` from `N` (both `CLAUDE.md`, `ci.yml`) | Section 8 |
| U2 | `… tools/check.py e2e-smoke` (`check-command.md`) | `cmd::smoke` |
| U3 | A unit adds a rule row at its place of `RT`, or a design command, schema or workflow: no edit of `L` | `order::examples`, `halves::*` |
| U4 | The story run under the sorted rows; `vsdd rules` lists them in `RT`'s order; shipped Markdown with a fence in a list item | T4, the real story run; T5 |
| R1 | Refused: a row out of place; a reader of the verdict above `script-origin`; a ruff finding the table lacks, or a row ruff no longer reports; a skill off the frame | `order::*`, T15, `frame::clauses` |

**The corpus.** None is read; 49 of its entries are data the unit quotes (D14).

## 2. Files

Shipped bytes: **about 60 fewer** (six statements; `RG` keeps its bytes).

**New.** `L/test_lint_close_{order,markdown,halves,frame,events,cmd}.py`;
`L/lint_close_breaks.json`; `X/test_e2e_smoke__lint_close.py`.

**Extended.**
- `RG`, between `# >>> rules` and `# <<< rules`: the rows (sixteen at the base) in `RT`'s order,
  `gate-guard` first and `auto-allow` last; each row, and the comment above `script-origin`, moves
  whole.
- **Story-path statements** (`O6` 1). Each holder passes at the base; the builder plants a `raise` in a
  scratch copy to show the holder reaches the function, and names another if it does not. In each
  file a unit still in flight changes another statement (`O6` 1.2): the unit that lands second
  syncs and keeps both, and the holder runs where both stand.

| File, statement | Change | Held by |
|---|---|---|
| `RG`: the element order of `RULES` | As above | `TH/test_{step_results,ordinary_commands}.py`, `TH/test_origin_verdict_runner.py::test_order`, `L/test_origin_verdict_wire.py::test_row`, `U/test_session_rules_rules_cmd.py` |
| `V/state/artifacts.py`: `from dataclasses import dataclass, field, replace as _dc_replace`; `_item_ids`: `registry_ = registry()` | `field` dropped; the statement deleted (`kind_of` calls the cached `registry()`) | `U/test_catalogue_new.py` |
| `V/state/decisions.py`, in `decision_open`: `f"a blocked decision's reason is one of "` | The `f` dropped | `U/test_state_decisions.py` |
| `V/state/gate_evidence.py`: `f"*.json"` in `_evidence_records`; `from .store import git` in `evidence` | The `f` dropped; the import deleted | `U/test_state_gate_evidence.py` |
| `V/state/unit_outcome.py::failed_runs`: `from .cycles import closure_read` | Deleted | `U/test_checkpoint_mapping.py` |

  `V/rules/step_results.py` is not touched (1.3).
- `CK`: `COMPLETE = False` (D2); `schema_name_problems`, called by `schemas_are_the_single_source`;
  `relayed_outputs_require_every_property` fails on a missing file when `COMPLETE`; `RUFF_KNOWN`
  holds exactly the rows ruff reports on the tree (at the base one, `rules/step_results.py`:
  `F841`); `SMOKE_RUNNER`, `SMOKE_EXITS` and the `e2e-smoke` branch of `main`, with the
  docstring's sentence on the exits (3.2; `RS` L2). The two launcher checks are the batches
  `co-load-tests` and `co-check-bound`'s: they land first, in other functions. `BD`:
  `_mapping_problems(complete: bool = False)`. `SL`: `COMPLETE = _check.COMPLETE`; D6's readers,
  `link_targets` among them; 3.1's functions; `step_name_problems` (D9).
- Existing tests that change: the callers of `_inline_spans` (3.3); the placeholder test asserts (D14);
  `test_lint_steps.py::test_a_step_outside_converge_is_not_read` becomes two cases (D9); in
  `test_lint_check_cmd.py` `test_e2e_smoke_is_refused_loudly` goes (with its words of
  `TestCommandShape`'s docstring, which `docs-user-1` edits too: the unit that lands second
  merges the docstring) and `test_known_table_is_current` holds the table both ways (T15);
  `test_lint_method.py` gains the live reach test with `True`;
  `AF::test_files_on_disk_are_covered_by_the_tables` holds equality both ways (the pure functions stay
  one-sided, for fixtures); section 6's additions; `L/checks.toml` (the `open` cells of L-HOOK,
  L-METHOD and L-PY emptied).

**Granted hunks** (beyond the unit's own files; each a line of `paths.txt`):
`X/test_schemas__agents_architect.py` (two tests, the docstring: `WR-agents-architect-7`);
`TH/cases/ordinary-commands.toml` (49 `command` values, D14); the two spec pages named below.

**Generated.** None changes: `hooks.json` does not follow the row order (fact 1).

**Spec files** (the sentences: `RS` 5, L1; `RS` 4, item 4). `tables/lint-checks.toml`: L-HOOK
gains the order of the rows and the verdict's readers below `script-origin`; L-SKILL the frame;
L-XREF the design's commands once COMPLETE, and the manifest's name before a reference; L-PY's
tolerance clause goes. `packaging/tests-lint.md`: a section "What the Markdown readers read",
D6's list, ending "A construct outside this list is not read: a command named there is not
checked." `packaging/check-command.md`: the exits sentence, and the sentence on ruff.
`topics/skill-file.md`: `preview` "is the exception".

**Not touched.** `L/roster.toml`; `L/test_hooks_wiring.py` (`test_shape` computes from the
registry); `L/test_ci_workflow.py`, `L/test_preview_catch_lint.py` (`lint-close`'s); of the six
agent lints all but the caller of 3.3 and the tests section 6's records give, in the product's,
the support's and the architect's (their row constants are `lint-close`'s); `TH/` but the
granted hunk; agent, method and skill
files; `N/tests/conftest.py`; `L/test_flag_duties.py`; `docs-contrib`'s `L/docs_contrib_*` and
`L/test_docs_contrib_files.py`; `hand-commits-1`'s `L/test_hand_commits_methods.py`.

**Test support.** `SL.plugin_tree` under `tmp_path`, as `lint` did: no project builder fits.

## 3. Interfaces this unit provides

**3.1 Functions.** Each returns `list[str]`, empty when clean; an input it cannot read is a problem
beginning `cannot measure:`; none raises.

| Function | Holds | Only with `complete` |
|---|---|---|
| `CK.schema_name_problems(shipped: set[str], complete: bool)`; `BD._mapping_problems(complete: bool = False)` | No shipped schema outside `DESIGN_SCHEMAS`; as built | Every name is shipped; a mapped name has its file |
| `SL.design_command_problems(design: set, registered: set, complete: bool)` | - | For each design name `d`, a registered `r` with `r == d[:len(r)]` or `d == r[:len(d)]` |
| `SL.rule_order_problems(rows: list[str], order: list[str], complete: bool)` | Every row is in `order`; the rows are a subsequence of it; no id twice; no row: cannot measure | Every id of `order` has a row |
| `SL.verdict_reader_problems(rows: list[str], sources: dict[str, str])` | `script-origin` directly above `step-results`; every rule but `script-origin` (by id) whose source matches `SL.VERDICT_READ` = `\bctx\.origin\b\|getattr\(\s*ctx\s*,\s*["']origin["']` stands below it | - |
| `SL.skill_frame_problems(plugin, roster, exempt=FRAME_EXEMPT)` | D10 | - |
| `SL.prefix_problems(texts: dict, name: str, roster)` | In `agentType: '<p>:<n>'`, a `subagent_type` value, `agent: <p>:<n>` and `workflow('<p>:<n>'`: `<p>` is `name` | - |
| `SL.never_emitted_problems(documented: set, emitted: set, exempt: dict)` | `documented - emitted` is exactly `exempt`'s keys | - |

`SL.inline_spans(text) -> Iterator[str]` and `SL.link_targets(text) -> list[str]` are D6's readings,
public.

**Messages that say what to do.** "`<id>` stands after `<x>`; tables/rules.toml places it directly after
`<y>`: move the row there" (`order::remedy` makes the move on a list and sees it pass).

**3.2 `check.py e2e-smoke`.** `SMOKE_RUNNER = NEXT / "tests" / "e2e" / "smoke" / "run.py"`. The child:
`[sys.executable, "-B", str(SMOKE_RUNNER)]`, `cwd` `N`, closed standard input, output inherited, no
argument, no time limit. `_smoke() -> int` builds every exit from `SMOKE_EXITS: dict[int, str] = {0:
"passed", 1: "failed", 2: "refused", 130: "interrupted"}`, whose keys `docs-contrib`'s
`tf::check_exits` reads.

| Path | Exit | Last line |
|---|---|---|
| The runner is no file | 2 | `check.py e2e-smoke cannot run: tests/e2e/smoke/run.py is absent (package E1). Nothing was run.` |
| The runner exits 0; 1 | 0; 1 | `check: e2e-smoke passed`; `check: e2e-smoke failed` |
| It exits 2 (refused before anything was made); 130 | 2; 130 | `check: e2e-smoke refused: see the runner's line above`; `check: e2e-smoke interrupted` |
| Any other code; the child cannot start | 1 | `FAIL e2e-smoke: cannot measure: <why>` |

**3.3 Changed promises.** `SL._inline_spans` (callers by `grep`: `L/test_agents_product_files.py`,
`test_lint_xref.py`) and `SL._link_targets` (one caller, in `SL`) lose the underscore. The order
`vsdd rules` prints. `check.py e2e-smoke`. **To `docs-contrib`** (`O6` 6.1): 3.2, word for word,
and the usage line `usage: check.py [static | e2e-smoke]` with exit 2 unchanged. **To
`docs-user-1` (7):** `SL.link_targets(text) -> list[str]`. **To `lint-close`:** `CK.COMPLETE`
and every `complete` parameter of 3.1; `SL.never_emitted_problems`; the breaks table.

## 4. Interfaces this unit needs

**At the base** (opened). `SL`: the readers, `mention_problems`,
`command_names_{registered,design}`, `reach_problems`, `changelog_problems`, `step_name_problems`.
`RL.absence_problems(plugin, roster)`. `CK`: `DESIGN_SCHEMAS`, `design_path`, `main`. `BD`:
`LITERAL_NAMES`, `NON_PRELUDE_SCHEMAS`. `RG.RULES`; `V/hooks/main.py` runs the selected rules in
table order, and `emit.finish` prints every block. `caller.PLUGIN_NAME`.
`U/test_observe_event_types.{every_sites, documented_types}`. `AF`: the four per-method tables,
`AGENT_METHODS`.

**One home.** Read, never retyped: `RT` and every design file through `CK.design_path`; the roster; the
registered commands. New shared names: `CK.COMPLETE`, `CK.SMOKE_RUNNER`, `CK.SMOKE_EXITS`;
`SL.inline_spans`, `SL.link_targets`, `SL.VERDICT_READ`, `SL.FRAME_EXEMPT`; 3.1's functions.

**Facts about tools** (2026-12-02, in `git archive` copies of the base; commands and output: `RS` 5, L4).
1. With the rows sorted, `tools/build.py --check` is current.
2. Ruff over `plugins/vsdd-factory/py` and `tools`: seven findings, section 2's six and the
   binding of `_store`; no other. Two rows of `RUFF_KNOWN` are stale.
3. Waiting at the base: eight workflow files, seven design commands with no registered name either
   way, the schema `work-claim`. `reach_problems(…, True)`: none.
4. Documented and never emitted: `commit.made`; `P/py/launch.sh` writes two more types as literals.
5. Under a `TMPDIR` with a space one ordinary command is blocked (`gate-guard/not_granted`); 49
   corpus entries hold a bare placeholder, the case tables none.
6. On the sorted copy the six holders of the `RG` row passed. NOT MEASURED: `tests/hooks` whole;
   it is section 8's step 2.

**EARLY CUT.** The unit imports nothing unbuilt and is cut at once. The units below change
files of section 2: each pair is different statements, so the unit that lands second syncs
without a hand merge (`O6` 1.2 names each by function).

| Unit (state) | Needed, by name | Fixed where | Code or name | Owed at the meeting |
|---|---|---|---|---|
| `origin-refusals` (4, being built) | `origin=getattr(ctx, "origin", None)` in `_store`'s call of `V/rules/step_results.py`, and no other reader of the verdict; the binding `stored =` dropped there | `../wave-4/origin-refusals.md` 2; `O6` 9 | The name: the live clause of `order::readers` skips, naming the unit and this promise, while that source holds no `getattr` form | That clause run; the row of `RUFF_KNOWN` removed by the unit synced second (T15 names it) |
| `survey-build`, `flags-plan`, `rules-bash` (3); `team-records`, `team-handoff`, `flags-approve`, `hub-deliver` (5) | Other statements of the four `V/state/` files; the rows `bash-destructive`, `bash-git` of `RG` | Their plans, 2; `../wave-5/paths.txt` | The name | Section 2's holders on the tree where both stand; a later sync of `rules-bash` moves its two rows as `order::live` prints |
| `e2e-smoke` (4) | `tests/e2e/smoke/run.py`; exits 0, 1, 2, 130; `--list` exits 0 | Its plan, 3.1 | The name: a stub in `cmd::smoke`; `X/test_e2e_smoke__lint_close.py` skips, naming the unit and 3.1 | That test's first run |
| `release-tools`, `hub-run` (5) | Their hunks in `AF`, `L/test_lint_xref.py` and four other files of `L` | `../wave-5/paths.txt` | The name: other functions | A sync keeps both |

**The cut:** at once, from the stack's top. `docs-contrib` lands after this unit.

**WAVE 5 AS READ.** `RS` 5, L5, as the close corrected it: `claim release` and the hunks of
`unit_outcome.py` and `gate_evidence.py` are `team-handoff`'s; `decisions.py` has three units
of wave 5.

## 5. Design decisions

- **D1. Two units.** This one lands early, so every unit still to sync meets the sorted rows,
  the readers and the cleaned statements once.
- **D2. One switch, moved.** `CK.COMPLETE` is its home (`SL` loads `CK`); `SL.COMPLETE` is the same
  object. A half the base satisfies (reach; the agent and method tables against disk) is on in
  this unit; one that waits reads the switch.
- **D4. The sort, and a later row.** A row is added at its place of `RT`. `RG` stays on the additive
  list: a sync that keeps both sides' rows may leave one out of place, and `order::live` prints the
  move. What the order changes: the order of the block lines when two rules block one call, and
  which rule a deadline cuts off.
- **D5. The ordered pair is computed** (OV-4) from source: adjacency, and each reader of the verdict,
  as attribute or as the code writes it, `getattr(ctx, "origin", None)` (`V/hooks/caller.py`).
- **D6. The Markdown readers, by hand** (no parser). Blocks: tabs expand to
  4-column stops; a block quote's `>` and a list item's content column are stripped and the content
  read as blocks of its own, to any depth, by a loop; an ATX heading is a block; a fence opens indented
  at most 3 and closes on a run of its character, at least as long, indented at most 3; indented code
  is 4 columns inside its container and never interrupts a paragraph; an HTML comment block. Inline,
  a block at a time: the first backtick run opens a span, literal to the next run of equal length; a
  reference definition is read only at a paragraph's start; link text balances brackets.
- **D7. No table is lifted.** Mentions have one reader, `SL.mention_problems` (`AF.subcommand_problems`
  calls it); L-KIND's need rows have one, `RL`. A command outside backticks,
  and the words after a command's words, stay unread: said in `tests-lint.md`.
- **D9. Step names** (WV-6). Inside `converge(` as built. Outside, a `step(` or `gated(` call whose
  name is a template literal beginning `review-`, `fix-` or `arbitrate-` has one of the three forms;
  another name there is not read, nor is a name held in a variable.
- **D10. The frame** (SC-6): a second checker written from the sentences of `skill-file.md`, F-a to
  F-h, a clause a paragraph, over every skill directory; the three units' lints stay as the first.
  `FRAME_EXEMPT = {"preview": "K3a"}`; an exempt skill that passes every clause fails.
- **D13.** `SL.never_emitted_problems` takes its exemptions as an argument and ships none: the
  live check, with no exemption, is `lint-close`'s, above the round that emits `commit.made`.
- **D14. The corpus.** Each bare placeholder the lint names is single-quoted in place (`'{root}'`);
  the live test then asserts, so a later bare entry fails at its unit's sync, with the remedy printed.
- **D15. The double negative** (`WR-agents-product-F1-4`): a bullet whose first or second word is `no`,
  `not`, `never`, `nothing` or `none`. The record's wider clause names 26 bullets of the base, a
  pinned one among them.
- **D18. The table of tolerated findings** is held current both ways while it is not empty:
  every row is a finding ruff reports at that count, and every finding is a row. So the one
  row left fails T15 on the tree where `origin-refusals` dropped the binding, and whichever of
  the two units is synced second removes it (that unit holds the row of `CK` as a named hunk).

**5.1 When it cannot measure, and input it does not expect.** A design file in neither home:
`CheckError` (`halves::cannot`). No row, command page, skill directory or emit site: `cannot measure`
(`order::examples`, `halves::design`, `frame::clauses`, `events::fixture`). A rule module absent or not
UTF-8: a problem naming it (`order::readers`). Markdown with a NUL, a lone `\r` or 10,000 nested `>`:
no exception (`markdown::unread`). The smoke runner: 3.2. No new broad `except`.

**5.2 Kill points and shared state.** None: the unit writes nothing.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** Early blocks on the repository's own files, measured
as `lint` 5.4 says. All closed.
**Markdown:** the grammar is D6; HTML blocks, setext headings, lazy continuation, table cells and
entities pass unread, and are LC-3. **Rule sources:** `VERDICT_READ`;
`TH/test_origin_verdict_runner.py::test_order` measures the pair; a reader through a helper module
or another name than `ctx` is unread (LC-3). **`SKILL.md`:** the fence words, labelled lines and key
order of F-a to F-h; a file outside them is a problem, not a pass. **Step names:** D9.

## 6. Findings

Outcome `fixed` unless said.
- `WR-spike-walled-C2-4`: the six statements; the two stale rows. `LINT-F1` (held by
  `lint-close`): "Built here: six of the seven statements, the table current both ways".
- `WR-lint-15`: (1) to (9) by D6, a case each; (10) two tests, one a mechanism; the limit in
  `tests-lint.md`. `WR-agents-product-F1-3`: `inline_spans`. ST-4: confirmed built.
- `LINT-F3`: (1), (2) stated limits (D7); (3) D9. `S5B-agents-3`, `L2-b6-1` part 2: rejected, D7.
- `fix-lint-C2-1`, `widen-agents-support-r3-C2-1`, `WR-agents-architect-C2-1`,
  `widen-agents-product-r3-C1-2`: the test each record gives, with its break. `WR-agents-architect-7`:
  its two tests and the docstring. `WR-agents-product-F1-4`: D15, worked on both sides.
- `PR8-6`: (1) confirmed (`CK.plugin_manifest`); (2) `prefix_problems`, and `caller.PLUGIN_NAME` is the
  manifest's name; (3) rejected: it needs a real session, and probe round 8 shows it.
- `OV-4`: D5, section 2's sentence. `WB-skills-control-6`: D10. ES-1: 3.2. WV-6: D9.
- `WR-spike-bounds-C1-6`, with the expected failure that names `WR-gate-guard-F2-1`: D14; the
  builder shows once, by a test or a measured table in its return, that each of the 49 entries
  gets the same verdict bare and quoted on a root without a space. What the spaced run then
  still fails is a finding for the rule that blocks.
- Written here: LC-2 (A6b: `holdout-evaluator` carries `## Severity` and returns no findings);
  LC-3 (B6: 5.4's open list). Not this unit's: the two launcher checks (`co-load-tests`,
  `co-check-bound`).

## 7. Tests

Breaks are data: `L/lint_close_breaks.json`, rows `{id, file, old, new, tests, why}`, run by
`rewrite/tools/run_breaks.py`. A refusal case first sees its input pass. No test pins a count: each
reads the tree.

| # | File, name | Proves | Break |
|---|---|---|---|
| T1 | `order::live` | The live rows against `RT` | Two rows of `RG` swapped |
| T2 | `order::examples`, `remedy` | Worked: sorted; one late; a row outside the table; a table rule with no row, switch off and on; none; twice | `complete` ignored; the subsequence test dropped |
| T3 | `order::readers` | A fixture rule above the row reading the verdict by `getattr`, then by attribute; adjacency. Live: `step-results` is found below `script-origin` once its source holds the `getattr` form; while it does not, the clause skips, naming `origin-refusals` and its promise: never a silent pass | The `getattr` alternative dropped |
| T4 | The holders of section 2's table | The story path, unchanged | Standing tests |
| T5 | `markdown::cases` | `WR-lint-15` (1) to (9), each text of the record with CommonMark's answer; (10) twice; `link_targets`: an inline and a reference link, none from a fence | Each mechanism of D6 removed in turn |
| T6 | `markdown::unread` | 5.1's inputs and 5.4's unread forms; 2,000 seeded texts never raise | The loop made a recursion |
| T7 | `halves::schema`, `mapping`, `relay` | Worked: none missing; one, switch off and on; a stray file | `complete` dropped in each |
| T8 | `halves::design`, `cannot` | `driver on` under `driver`; `events` over `events top`; `claim take` missing; no heading | One direction of the prefix rule dropped |
| T9 | `halves::switch`, `two_sided` | `SL.COMPLETE is CK.COMPLETE`; the live tables equal disk; a row with no file is named | `<=` restored in `AF` |
| T10 | `frame::clauses`, `live`, `exempt` | D10: a fixture a clause, passing then broken; the twelve; `preview` fails | Each clause removed; `preview` off the walk |
| T11 | `events::fixture` | D13: launcher literals counted; with an exemption, a type that gains a site fails; with none, a type no site emits is named | The launcher reader dropped |
| T12 | `cmd::smoke` | 3.2's table through `main`, a stub runner under `tmp_path`; the first row's remedy; the codes returned are `SMOKE_EXITS`' keys | Every code mapped to 1 |
| T14 | `test_lint_xref.py::test_prefix_cases`; `test_lint_steps.py`, two cases | `PR8-6`: `vsdd:adversary` in each form. D9: a bad `review-` name outside `converge(`; `'setup'` passes | A form dropped; the outer reading dropped |
| T15 | `test_lint_check_cmd.py::test_known_table_is_current` | D18: each row is a finding ruff reports at its count and each finding a row; a row with no finding fails, naming the row to remove | An unused import planted; a stale row planted |
| T16 | The tests section 6's records give; the placeholder test, asserting (D14) | Each record's own break | As recorded; a corpus entry unquoted |
| T17 | `X/test_e2e_smoke__lint_close.py` | The real runner's `--list` exits 0 | Skips until both stand |

T13 and T18 to T23 are `lint-close`'s. Environment: the template's; the children of
`cmd::smoke` run with `-B`.

## 8. Order of work, and what the builder returns

Nothing must land first. The measured set is wider than a unit's own: `tests/lint`,
`tests/hooks`, section 2's holders and `U/test_{story_ready,e2e_fixture,
session_rules_rules_cmd,observe_event_types,catalogue_new,state_decisions,state_gate_evidence,
checkpoint_mapping}.py`, one line through the queue; then `tools/build.py --check` and
`tools/check.py static`. Steps: (1) sort `RG`; (2) run `tests/hooks` and report by name any test
the order fails, before going on: none is edited; then `order`, the six statements, the
readers, the halves and the switch, the rest, the spec sentences, the breaks. The real story
run from the worktree is the orchestrating session's, before the landing (`O6` 1).

**Not touched:** section 2's list; a check that fails on a shipped file is its unit's finding.

**The return:** the template's seven items; the plugin's size; step 2's result; the measured
table of D14's 49 entries; LC-2, LC-3.
