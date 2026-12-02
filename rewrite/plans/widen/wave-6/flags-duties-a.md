# Wave 6 plan: `flags-duties-a` (package F4; the first of the three cuts of `flags-duties`)

Brief `SP/packages/F4.md` (`SP` = `rewrite/spec`). Spec: `SP/tables/flag-duties.toml` (`DT`),
`SP/topics/flag-system-choice.md` (`FSC`); `TS` = `SP/tables/flag-story-checks.toml`.
`flags-duties` was cut in three at the planning close of wave 6 (`O6` = `ORDER.md` here, section
4 and THE ORDER OF THE CUTS; its 9.1 has the map): **this part, A,** the sections, L-FLAG and the
type `flag`; `flags-duties-b.md`, the scenarios; `flags-duties.md`, part C, the overlay and the
leg. Subsections 3.1 to 3.5, decisions D1 to D6 and the hunks A1 to A4, C1 to C4 keep one
numbering over the three files. **Base:** the top of the stack of closed units (`df1669a3`),
with the batches `co-methods` and `co-spec-delivery-team` on it: planned against its code; the
units of 4's table are promises taken by name.

Paths as `../ORDER.md` and `O6`. `FDL` = `T/lint/test_flag_duties.py`; `AL` =
`T/lint/test_agents_architect_files.py`; `SK` = `P/skills/author/SKILL.md`; `SS`, `SF` =
`U/test_skills_authoring_support.py`, `T/lint/test_skills_authoring_files.py`; `fd::n` =
`test_n` of `FDL`. `W3`, `W4` = `../wave-3`, `../wave-4`; `RD` = `RESOLUTIONS-duties.md`, whose
4.2 is part of this plan; `O6` holds over it. "On": the project's flag state is `on`.

## 1. Scope

**1.1 Built.** A section `## Feature flags` in each of the 24 method files `DT` names; the
sentence FLAG out of three; L-FLAG (`FDL`), its row in both check tables; the type `flag` of
`author`.

**1.2 Already there.** Nothing of F4. Read: FLAG in `## Do not` of `architecture`, `decompose`,
`story` (`AL`, L9).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The eight scenarios through the shipped scripts; the overlay and the leg | `flags-duties-b`; `flags-duties` (part C), each over this part | The sections are held by the lint alone (`fd::`) and the real story run |
| The kind a fast route dictates (`feature` on `trivial`, `fix` on `bugfix`, `hotfix`) against the kind F-REQUIRE asks with `flag_change` | G5, W6, F3: FD-1; that `feature route` takes the kind from `flag_change` is not built in 1.0 (`O6` 9) | `story` stops `blocked`, naming the request to file (D4; `fd::kind_stop`; part B's `rl::kinds`) |
| The `flag` row of `SP/skills/author.md` | K2: FD-2 | The code holds (`fd::author_row`) |
| The real story run | The orchestrating session (8) | - |

**1.4 Ordinary use.** No shell text is read and no command is added: the corpus is unchanged.

| # | Must work (what leads there) | Test |
|---|---|---|
| 1 | Each of the 24 methods on a story that names no flag: the section asks nothing, every landed lint passes; with `flag`, the names the gates read are there | `fd::openers`, `::live`, `::items`; `T/lint`; the real story run |
| 2 | `/vsdd-factory:author flag <key> <what>` (`SK`) | `SF::test_tables`, `::test_texts`; `fd::author_row` |
| R1 | Refused by L-FLAG: each clause of 3.2. `decompose` or `story` asked for a flag while not on: `blocked` | `fd::clauses`, `::not_on` |

## 2. Files

**New.** `FDL`; `U/flags_duties_breaks.json` (parts B and C add their rows). **Shipped bytes:**
about 20,000 in `M` (`DT`'s duties are 8,566 bytes; the files hold 25 to 34 lines) and 150 in
`SK`; the plugin is 5,056,289 bytes at the base. No file is shortened.

**Extended**, each a named hunk of `paths.txt`.
- **A1 `M/<m>.md`, 24 files:** 3.1's section, added, placed by heading. **Changed:** the bullet
  FLAG leaves `## Do not` of `architecture`, `decompose`, `story` (none on the story path). In
  `fix-findings`, `test-fixes` and `architecture` the batches `co-methods`,
  `co-spec-delivery-team` and `co-tests-late` change other lines: the batch lands first, and
  this hunk is the section alone.
- **A2 `AL`:** L9 lifted: the constant `FLAG`; its clause of `planner_problems`;
  `flag_room_problems`; `TestFlagRoom`'s three tests of the sentence and the heading.
  `FLAG_METHODS` and the bound tests stay; no bound of the six agent lints changes.
- **A3 `T/lint/checks.toml`:** `[L-FLAG]`, `home = "tests/lint/test_flag_duties.py"`, `open = ""`
  (a non-empty cell fails `lint-close`'s `done::open_cells`).
- **A4 `SK`:** the row ``| `flag` | `story-writer` | `story` (`methods/story.md`) |`` after the
  `story` row; step 4 is "4. " and M3 (3.3). **`SS`:** `AUTHOR_TYPES` gains `(("flag",),
  "story-writer", ("story",)),` there; `M3` is 3.3's text. **`SF`** (after the batch
  `co-skills-lint`): `table_problems` loses its `re.search` for a `flag` row with the `append`.

**Generated.** None. **Spec files.** `DT`: the header's "Built when ... slice path" becomes
"`next/tests/lint/test_flag_duties.py` reads this table (L-FLAG)"; 3.1's place, S1, S2 and 3.2's
(d) as sentences. `FSC`: its "Built when" line; "the method `architecture` names each heading
below". `SP/tables/lint-checks.toml`: `[L-FLAG]`, `what` = 3.2's clauses.

**Not touched.** `AF`, the rest of the six agent lints, the scripts, `E/`, `TW/`. **Test
support.** None: the lint reads the tree.

## 3. Interfaces this unit provides

**3.1 A section.** The line `## Feature flags`, then at most 12 lines (8 under a builders' or
the support's lint), directly before `## Do not`, so `AF`'s headings keep their order; in
`review-story-diff` before `hand-commits-1`'s section where that stands (`O6` 1.2). Rules, each
held by `FDL`:
- **S1.** The first sentence says when the section applies and begins `Only when`, `Only while`,
  `Only for` or `In every`. In the six methods a story run executes (`failing-tests`, `tdd`,
  `test-fixes`, `fix-findings`, `review-story-diff`, `security-review`) the condition is the
  story's `flag` key, or an item to account for named `flag-...` or `not-a-flag`.
- **S2.** Each backticked span of a row's `duty` stands, in backticks, in the section of one
  method of the row at least; a span that is a method name of the row is exempt.
- **S3.** Each span of `TS` `[F-STATES].reads` holding `<k>`: in a test-writer section. Each item
  name of `TS` `[F-ITEMS].refuses`: in `review-story-diff` or `security-review`, which says that
  only `checked` accounts for one and `not_checkable` leaves it open (`D31-8`). Each bold lead
  of `FSC` "What the record must answer": in `architecture`.
- **S4.** One way to each fact: on and the setting, `flags.state` and `flags.require` of `vsdd -C
  <project dir> status --json` (no `flags` there: not on); the record, by `vsdd -C <project dir>
  list flag --json`; `<k>`, the key in lower case, each run outside `a-z0-9` one `_`, none at
  the ends; the interface, double, override variable, definitions and runbook, `flags` of `vsdd
  -C <project dir> config --json`; a gate's line, its prefix (`F-ON:`).
- **S5.** `decompose` and `story` hold "name no flag" for a project not on; a task that asks for
  one there is `blocked`, kind `other`.

A row with one method carries its whole duty; the others, by the duty's words:

| Method | Carries |
|---|---|
| `requirements`; `spec-delta`; `recover-contracts` | the four contracts by name and what each states: new; by an amendment; recovered, the lacks as new |
| `decompose` | `flags.require` in the outline; one flag a feature; the order (interface, runbook, owning story); the stories of "Existing flag reads" |
| `story` | the four keys; the record; both states' criteria, with `flag off`; nothing irreversible; `flag_change` for a request; the `author` task (the record's fields); D4 |
| `failing-tests` | three states and tokens; `off`, `default` for the `flag off` criterion alone; the stored-data test; moving a test (`old`, `pending`, a split); the turn-on test; `startup`; the double only |
| `regression-test` | a removal: `remove`, what goes and the regression test; `withdraw`, what goes, moved tests back, no failing test |
| `equivalence-tests`, `ui-tests`, `e2e-tests` | three states and tokens; the double only; a test is moved, never dropped |
| `test-fixes` | move the test returned under `test_defects` that `F-ON:` named; its name back when it passes on; why for each left |
| `tdd` | the read (interface, literal key, the record's default); the definition; an `enable` story's entry; `VSDD-NOT-A-FLAG:`; `F-ON:`'s test: fix code at fault, else `blocked` with `test_defects`; never the service or a key |
| `port-translation`; `fix-findings` | the read, the marker, `F-ON:`'s rule; `fix-findings` also a removal's deletes |
| `review-story-diff` | the three items, each clause; the other review methods: what `checked_by` gives the adversary in the other rows |
| `docs`; `release-notes` | the runbook at `flags.runbook` (`Kill switch`, `Verify a rollback`), the rollout plan; a release's flags turned on or removed |

Which sentence carries a clause is the reviewer's to judge, by this table.

**3.2 L-FLAG.** `flag_duty_problems(table, methods, agents, design) -> list[str]` in `FDL`, pure,
over the parsed `DT`, the method and agent texts by name and the texts S3 reads. `[]` on a tree
that holds; else one line a fault, `<file>: <clause>: <what>`: (a) a method of a row with
no section, or no file; (b) a section in a method no row names; a heading that folds to `feature
flag(s)` and is not that line; two in a file; one outside `## Steps` to `## Do not`; (c) an
agent of a row that has no file or does not list a method of its row
(`AF.listed_methods`); (d) no row; a row without `agent`, `methods`, `duty` or `checked_by`; an
agent off the roster; a method in two rows; (e) S1; (f) S2; (g) S3; (h) S5; (i) a section over
its lines. It raises nothing; a design file in neither home is `CheckError`, in the test.

**3.3 `author flag`.** M3, word for word: "`flag`: the task names the flag's key and what changes
in its record. Turning a flag on, or removing one, is a change request: /vsdd-factory:feature
<the change>." Part B's `rl::enable` types that request.

**Messages with a remedy.** D4's stop names the request to file again (part B's `rl::kinds`
types it). **Changed promises.** None. **To `lint-close`:** `[L-FLAG]` with `open = ""` in both
tables, and L9 lifted in `AL`; `flag_duty_problems(table, methods, agents, design) -> list[str]`.
**To `hand-commits-1`:** in `review-story-diff` this section stands before its `## Commits made
by hand`; the unit that lands second syncs and keeps both.

## 4. Interfaces this unit needs

**At the base** (opened). `AF.{listed_methods, section, ROSTER_AGENTS}`; `check.design_path`;
`SS.{AUTHOR_TYPES, M3}`.

**EARLY CUT.** Every row is a name: nothing of these units is imported or run.

| Unit (where fixed) | Needed, by name | Redone if it changes |
|---|---|---|
| `flags-story` (`W3`, its 3.2 to 3.5) | The prefix `F-ON:`; the item names of `TS` `[F-ITEMS]` | S3 |
| `flags-plan` (`W3`, its 3.1, 3.2, 3.6) | `flags.state`, `flags.require` of `status --json` | S4 |
| `hand-commits-1` (6) | Its section of `review-story-diff` after `## Feature flags` | The place |
| `lint-close` (6) | It reads `[L-FLAG]` and `AL` as left here; it is cut above this part | - |

**The cut:** at once, from the stack's top with the two batches named above on it. Parts B and C
are cut from joins over this part's built tree.

**One home.** Read, never retyped: `DT`, `TS`, `FSC` through `design_path`; the roster;
`SS.AUTHOR_TYPES`. **New shared name:** `FDL.flag_duty_problems`. **Facts about tools:** `RD`
4.2, facts 1 and 3. **WAVE 5 AS READ:** nothing of wave 5 is read by this part.

## 5. Design decisions

- **D1.** `D31-5`'s "data beside the roster" is `design_path`'s home (`tests/design` once
  `release-tools` fills it): no second copy of `DT`.
- **D2.** `author flag` dispatches the story-writer with `story` (`SP/artifacts/flag.md`, "Who
  writes"); turning on and removing are change requests (M3).
- **D4.** A person names the intent of a flag request (ruled, `O6` 9). Where the kind the task
  dictates is not the kind the flag change needs, `story` stops: `blocked`, kind `other`, "A
  story that <turns on | removes> a flag is a <feature | fix> story: file the request again with
  intent=<enhancement | bug-fix>." It never writes the other kind.

D3 is part B's; D5 and D6 part C's.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `DT` in neither home; not TOML | `CheckError`; `TOMLDecodeError`: the test fails | `fd::table` |
| No row; a row short of a key; an agent off the roster; a method twice; a method or agent file absent | (d); (a); (c) | `fd::table`, `::clauses` |
| A `duty` with no span; a span holding `<`, `:` or a glob character | no fault; compared as text | `fd::examples` |

No broad `except`.

**5.2 Kill points and shared state.** None: the unit ships text and a lint. **5.3 Destructive
actions.** None.

**5.4 Text the unit reads but does not control.** All closed. (1) Method files, on which L-FLAG
passes or fails the tree: a heading is a whole line `## Feature flags` outside a code fence, a
span `` `[^`\n]+` ``; anything else is neither. Second checker `fd::differential`: a line walk
from 3.2's sentences over 300 generated files. (2) `DT`, `TS`, `FSC`: `tomllib`; a bold lead is
`**...**` at a line's start.

## 6. Findings

- **D31-5** (`fixed`). (1) to (3): clauses (a) to (c). (4) One source: D1. (5) The rows: A3 and
  the spec row.
- **D31-8**, this unit's part ("what each item asks", `W3/flags-story.md` 1.3): S3,
  `fd::items`. Recorded: "Built here: the reviewers' texts of the four items".

Written here. **FD-1** (major; F3, with G5 and W6), `SP/topics/flag-lifecycle.md`, "Who turns a
flag on" and "Removal": "The request is filed with intent `enhancement` to turn a flag on and
`bug-fix` to remove or withdraw one: the fast route then asks for the kind F-REQUIRE needs."
**FD-2** (K2), `SP/skills/author.md`: the row "`flag` | `story-writer` | `story`".

## 7. Tests

Breaks are data, `U/flags_duties_breaks.json` (`{id, file, old, new, tests, why}`, run by
`rewrite/tools/run_breaks.py`): the breaks below first, one at least for `M`, `SK`, `FDL`.

| Test | Proves | Break |
|---|---|---|
| `fd::live`, `::homes`, `::author_row`; `SF::test_tables`, `::test_texts` | 3.2 over the tree; A3; A4 | `tdd.md`: the heading to `## Flags`; the row out of `SK` |
| `fd::clauses` (a to i) | each fault named, the same text accepted first | each clause a no-op; a section added to `demo.md` |
| `fd::examples` | S2 by hand: a span in one of two methods passes; in none, or in another row's method only, named; a method's own name, exempt; no span, passes | search every method |
| `fd::openers`, `::not_on`, `::kind_stop` | S1 in the six; S5; D4's sentence | the opener out of `tdd.md` |
| `fd::items` | S3; `D31-8` | `not_checkable` out of `review-story-diff` |
| `fd::table`, `::differential` | 5.1; 5.4 | pass on an empty table; a fenced heading counts |

Environment: the template's; no test pins a count; a child Python gets `-B`.

## 8. Order of work, and what the builder returns

`FDL` with its failing tests; the sections by 3.1; A2 to A4 with the spec row; `DT`, `FSC`; the
breaks table. Set: `tests/lint tests/unit/test_skills_authoring_support.py
tests/hooks/test_skills_authoring_calls.py` and the unit set of `O6` 1, then `tools/check.py
static`. Not to be touched: 2's list.

Before the part lands the orchestrating session makes the real story run from its worktree
(agent files).

Return the template's seven items; the plugin's size and the bytes added; each section's line
count; the landed tests changed beyond 2, by name; FD-1, FD-2.

**Open questions.** None: D4 is ruled.
