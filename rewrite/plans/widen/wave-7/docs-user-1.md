# Unit plan: `docs-user-1` (wave 7; package D2; the first of the three cuts of `docs-user`)

Brief `rewrite/spec/packages/D2.md`; pages `SP/packaging/{documentation,reference-pages,script-origin-docs}.md`
(`DS`, `RP`, `OD`). `docs-user` is cut in three parts, each a unit with a plan of its own (ruled on
2026-12-02; `O7` = `ORDER.md` here, section 4 and THE ORDER OF THE CUTS): **this part (P1),** the
generator, its six pages, the step of `CK`, and the seven hand-written pages as far as they name
what stands at the base; `docs-user-2.md` (P2), what names a unit not yet built; `docs-user-3.md`
(P3), the team page. Subsections 3.1 to 3.7, decisions D1 to D8 and the tests' names are numbered
once over the three files. `RS` = `RESOLUTIONS-docs.md` here, whose readings R1 to R10 bind the
builder; where `RS` says "the plan" it means these three files, and `O7` holds over both. **Base:**
the top of the stack of closed units, `df1669a3` (the worktree `fix-battery-import`), or the trunk
once that stack has landed; never the trunk's head before the landing, which lacks names read here
(`checks_delivery.mode`). Every interface of section 4 was opened at `df1669a3`; the rest is
promises (EARLY CUT, AS READ). Paths as `../ORDER.md`; also `SP` = `rewrite/spec`, `N` = `next`,
`DOC` = `N/docs`, `REF` = `DOC/reference`, `L` = `T/lint`, `GR` = `N/tools/gen_reference.py` (this
unit's name for the generator; `O7` calls it `GEN`), `CK` = `N/tools/check.py`, `SL` =
`L/shipped_lint.py`, `DL` = `L/docs_contrib_lint.py`, `RL` = `L/test_roster_lint.py`, `RF` =
`S/origin_refusal.py`, `SU` = `P/skills/setup/SKILL.md`, `TP` = `N/tests/team/PASSED`. Tests: `gp`,
`gc` = `U/test_gen_reference_{pages,cmd}.py`; `dr`, `dp` = `L/test_docs_user_{reference,pages}.py`;
`f::t` is `test_t` of `f`.

## 1. Scope

**1.1 Built by this unit.** `GR`, which writes `RP`'s six pages from the shipped files, `--check`
exact to the byte; the `gen_reference` step of `check.py static` without its SKIP branch; `DS`'s
seven hand-written pages, with `OD`'s passages for what stands at the base and the D38 words
(`ORCH-7`); `P/README.md`; the lints that hold a page to the tree.

**1.2 Already there** (read). `CK::_run_gen_reference` prints its SKIP line when `GR` is no file,
else runs `[sys.executable, "-B", GR, "--check"]` in `N`. `P/README.md`: 26 lines, 1,238 bytes.
Since 2026-12-02 the helper runs `GR` after `tools/build.py` at every sync while it is a file, and
takes `REF/*.md` as wholly generated (`RS` R1, made by the orchestrating session).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `DOC/migrating-from-rc.md` | `release-tools` (5) | Linked in P2 only; a link to an absent file fails `dp::links` |
| A public reader of Markdown links | `lint-close` (6) A: `SL.link_targets` (EARLY CUT) | `dp::links` skips meanwhile; no second reader |
| A script, a rule row, a refusal's heading, the recipe: what names a unit not on the base | `docs-user-2` | `dp::mentions` and `::references` fail on a name the tree lacks |
| Team use in what a person reads | `docs-user-3` | `dp::team_withheld` |

**1.4 Ordinary use.** The unit reads no shell text: the corpus has no row here.

| # | Must work (the file that leads there); must be refused | Test |
|---|---|---|
| W1 | `uv run --no-sync python tools/gen_reference.py` from `N` (`N/CLAUDE.md`): six pages, exit 0; a second run writes nothing | `gc::write`, `::idempotent` |
| W2 | The same with `--check` on a current tree: exit 0; `check.py static` runs it, no SKIP line | `gc::check_clean`, `dr::current`, `::step` |
| W3 | A source added: `--check` exits 1 naming the page; the printed remedy, run, clears it | `gc::drift_each_source`, `::remedy` |
| W4 | Every `vsdd <words>`, `/vsdd-factory:<name>` and relative link of a page is on the tree | `dp::mentions`, `::references`, `::links` |
| R1 | A reference page edited by hand, a stray file, a missing page: exit 1. An unknown argument: 2 | `gc::hand_edit`, `::stray`, `::missing`, `::usage` |
| R2 | A page with a count, a version but the floor, `[team]` before M5, an unregistered command | `dp::counts`, `::versions`, `::team_withheld`, `::mentions` |

## 2. Files

**New.** `GR`. `gp`, `gc`, `dr`, `dp`; `U/docs_user_1_breaks.json`.
`DOC/{getting-started,concepts,running-the-pipeline,configuration,observability,troubleshooting,architecture}.md`.

**Generated** by `GR`: `REF/{agents,skills,workflows,rules,cli,configuration-keys}.md`; again at
every sync (`RS` R1), never merged.

**Extended,** each a line of `paths.txt`; none is taken without.
- `P/README.md` (the fence gives it whole): at most thirty lines; the requirements and install
  lines stay (`docs-contrib`'s `tf::ties` reads them); one line gains `plugin.json`'s
  `documentationUrl`. The unit's only shipped bytes (D42): 1,238 at the base, at most 1,600.
- `CK::_run_gen_reference`, whole: the docstring and both branches (3.4). The close-out batches
  `co-load-tests` and `co-check-bound` change other functions of `CK`; this part lands after both,
  and a sync merges them.
- `L/test_lint_check_cmd.py`: `test_the_skip_line_when_gen_reference_is_absent` becomes
  `test_gen_reference_absent_cannot_measure`; "the SKIP line" leaves the docstring of
  `TestCommandShape` (R2).
- `L/checks.toml`, `[L-DOC].open`: the gen_reference clause goes, with the `; ` that joins it to
  another clause if one stands; clause (c) is `lint-close` B's. With both landed the cell is `""`.
- `SP/tables/lint-checks.toml`, `[L-DOC].what`: ", once the file exists" goes.

**Spec files.** `RP` gains a sentence each for 3.3's table, 3.1's exits, D1, D3 and D4. `DS` gains,
under Principles, "a page names a command, skill or workflow only when it is on the tree" (its
bullet for `docs/team.md` is P3's). `OD`: read back only.

**Not touched.** `tools/build.py`; `SL`, `DL`, the rest of `L/` and `CK`; `H/registry.py`;
`DOC/{migrating-from-rc.md,.gitkeep}`; `SU`; the root documents (the map's line is P3's).

**Test support.** No project builder fits. `RS` R6 gives the two routes to a source: **the copy** of
the tree, run as a child, and `render`'s keywords. The breaks table is the one tracked fixture.

## 3. Interfaces this unit provides

**3.1 The command.** `python -B tools/gen_reference.py [--check]` reads the tree its own file stands
in. One function, `main(argv=None) -> int`, builds every exit. Only the first path writes.

| Path | Exit | Standard output | Standard error |
|---|---|---|---|
| Write, something differed | 0 | `wrote docs/reference/<page>` a line each, in `PAGES` order | - |
| Write, nothing differed; `--check`, current | 0 | - | - |
| `--check`, not current | 1 | `drift: <path> line <n>` (the first that differs), `missing: <path>`, `stray: <path>`, sorted; then `run: uv run --no-sync python tools/gen_reference.py` | - |
| A source cannot be read (5.1) | 2 | - | `gen_reference: cannot read <source>: <why>` |
| A target is no regular file (5.3) | 2 | - | `gen_reference: will not write <path>: <why>` |
| Usage | 2 | - | `usage: gen_reference.py [--check]` |

**3.2 The module.** At import, as `tools/build.py` does: `sys.dont_write_bytecode = True`, then
`sys.path.insert(0, str(PLUGIN / "py"))`. `PAGES`, the six names in `RP`'s order; `WITHHELD =
("team",)`; `SCHEMA_KEYWORDS`, the nine of `RS` R10; `ROOT_ANNOTATIONS = ("$schema", "$id",
"description")`; `SourceError(Exception)` with `source` and `why`, the one exception that leaves the
functions below; `main` turns it into exit 2.
- `agents(plugin)`, `skills(plugin)`, `workflows(plugin) -> list[dict]`: one reader a source, each
  entry with its `name`, sorted by it.
- `read_meta(text, label) -> dict`: `name`, `description`, `whenToUse` (`""` when absent), `phases`.
- `options(command) -> list[dict]`: a parser made with `add_help=False, allow_abbrev=False`, given to
  `command.configure` when set; of each action of `parser._actions`: `flags`, `dest`, `metavar`,
  `nargs`, `choices` (sorted), `required`, `help`.
- `render(plugin=PLUGIN, *, rules=None, commands=None, schema=None, defaults=None) -> dict[str, str]`,
  page name to text. A keyword left `None` is the tree's: `registry.RULES`, `dispatch.commands()`,
  `plugin/schemas/config.schema.json`, `config.loads("schema = 1\n").data`.
- `check(next_dir=NEXT, **sources) -> list[str]` (the lines of 3.1); `write(next_dir=NEXT, **sources)
  -> list[str]`. The plugin is `next_dir/plugins/vsdd-factory`; `sources` are `render`'s four
  keywords, passed on.

**3.3 The pages.** UTF-8, `\n` endings, one final newline, no trailing space, date, count or absolute
path. Line 1: `<!-- Generated by tools/gen_reference.py. Do not edit: run the generator. -->`; then
`# <title>` and a sentence naming the source. Free text passes through one `md(text)`: `&` to `&amp;`,
`<` to `&lt;`, `|` to `\|`, a newline to a space.

| Page | An entry for | Order | Holds |
|---|---|---|---|
| `agents.md` | `P/agents/*.md` | `name` | `## <name>`; `description`; model and effort; `tools`, split at commas |
| `skills.md` | `P/skills/*/SKILL.md` | `name` | `## /vsdd-factory:<name>`; `description`; `argument-hint`; `disable-model-invocation`, as who invokes it; `context`, `agent` |
| `workflows.md` | `P/workflows/*.js` | Stem | `## /vsdd-factory:<stem>`; `description`; `whenToUse`; the phase titles |
| `rules.md` | `registry.RULES` | The table's | `## <id>`; `summary`; `kind`; `fail`; `model.relax_class(entry)`; `spike_exempt`; each pair of `on`. No hand-written text (`OD`) |
| `cli.md` | `dispatch.commands()` | Words, sorted | The usage line, the first that `dispatch.main(["--help"], stdout=buffer)` writes; `## vsdd <words>`; `summary`; `needs`; `output`; for a raw command, that its words are read as typed; else a row an option, in parser order |
| `configuration-keys.md` | The root's properties | The file's | `## Top level` first, for a root leaf (`schema`); then `## [<section>]`, or `## [[<section>]]` for an array of objects; a row a leaf: dotted key; type text from `type`, `enum`, `minimum`, `maximum`, `items`, `additionalProperties`; the default as `json.dumps(value, sort_keys=True)`, `-` where there is none. A section of `WITHHELD` is left out whole |

**3.4 Changed promise: `CK::_run_gen_reference`.** `False` and a last line on every path but the
clean one. `GR` no file: `FAIL gen_reference: cannot measure: tools/gen_reference.py is missing`.
The child exits 1: the drift line, as now. Any other code but 0: `FAIL gen_reference: cannot
measure: tools/gen_reference.py exited <n>`. Callers, by `grep`: `_static`; the one test, which now
monkeypatches `CK.NEXT` to an empty directory; DU-1's page. `dr::exit_2`: a stub exiting 2 under a
monkeypatched `CK.NEXT`.

**3.5 The hand-written pages.** `dp::skeleton` holds each to these `##` headings in order; more may
stand, and P2 adds its own (`docs-user-2.md` 3.5). Each sentence states what the tree does; `RS` R9
names what each page is written from.

| Page | `##` headings |
|---|---|
| `getting-started.md` | Requirements; Install; Set up a project; The session briefing; Check the install |
| `concepts.md` | The specification chain; Stories and waves; Tests before code; Review and convergence; Holdout scenarios; Spikes; Glossary |
| `running-the-pipeline.md` | The commands; Where a run stops; Resuming; Driving; Your own workflows |
| `configuration.md` | The project file; API keys; Tuning a rule; Delivery mode; What no setting changes |
| `observability.md` | The event log; Reading it; The dashboards; Sending events elsewhere |
| `troubleshooting.md` | A tool call was blocked; uv is missing; The plugin did not load; Old state found |
| `architecture.md` | The parts; How one story travels; Decisions that shaped 1.0 |

Fixed sentences (R9 has each whole). Under "Delivery mode": for `local`, doctor's words on
`merge-guard`, as `checks_delivery.mode` returns them; for `pr`, the answers `protected`, `not
protected`, `unmeasured` and what each asks of the person. Under "What no setting changes": `OD`'s
one sentence for this page, on the settings and the two emergency switches, word for word; `OD`'s
limit, whole; and "judged shipped" wherever a page says what a run was. Under "Your own workflows":
`OD`'s first four points. A page names a script, a command or a rule only when the base holds it:
"The commands" lists the scripts on the tree, and P2 adds the rest.

3.6 (the recipe) is P2's; 3.7 (the team page) is P3's.

## 4. Interfaces this unit needs

**In the code at the base** (opened). `V/frontmatter.py::parse(text) -> dict`, `FrontmatterError`.
`C/dispatch.py`: `commands() -> dict[tuple, Command]`, `Command`'s fields `words`, `summary`,
`configure`, `needs`, `raw`, `output`, `main(argv, *, stdout=...)`, `RegistrationError`.
`H/registry.py::RULES`; `H/model.py::relax_class(entry) -> str`; `V/config.py::loads(text).data`;
`V/doctor/checks_delivery.py::mode(env) -> list`. `SL.plugin_tree`, `mention_problems(texts,
names)`, `command_names_registered()`, `dead_word_problems(texts, words)`.
`RL.reference_problems(paths, roster) -> list[str]`: raw text, the names from `roster`'s `agents`,
`skills`, `workflows`. `CK.design_path(rel) -> Path`. `tools/build.py::meta_ok`, the layout rule.

**One home for each fact.** Names on disk: `GR.agents`, `skills`, `workflows` of `P`, given to
`RL.reference_problems` as its `roster`: the tree is the gate (D7). A registered command:
`SL.command_names_registered()`, never the design's names. A count, a staging path, headings in
order: `DL` (EARLY CUT). The floor: the roster's `[platform].min_claude_code`. M5 passed: `TP` is a
file. A design file in a test: `CK.design_path` alone (`RS` R7). **New shared names:** `GR.PAGES`,
`WITHHELD`, `render`, `check`. No underscore name of another module is imported; `parser._actions`
is argparse's own table, read as `U/test_no_abbrev_cli.py` does.

**Facts about tools** (`RS` R10 has each with its figures). Formatted help changes with `COLUMNS`;
an action's fields do not. `dispatch.commands()` holds three kinds of action, none with `%(` in its
help. Below the root's `properties` the schema uses nine keywords; the root adds three annotations.
5.4's grammar read the `meta` of twelve scripts.

**Seams.** With the base: `dr::current` and `gc::check_clean` go through the real tree, `dispatch`,
registry and loader. Same wave: this part needs nothing of a unit built beside it and promises
nothing to one (`O7` 6); to every unit that lands after it, the generator and the step of 3.4
(`O7`'s launch notes, "Every unit").

**EARLY CUT.** "No": not at the base.

| Unit (state) | Needed, by name | Fixed where; at the base | Code or name | Redone if it changes |
|---|---|---|---|---|
| `lint-close` (6) | `CK::_run_gen_reference`; the order of `RULES`; `SL.mention_problems`; in A's 3.1, `SL.link_targets(text) -> list[str]`, `_link_targets`' reading, public; T18 (`done::open_cells`) exempting L-DOC's cell only while `GR` is no file | `../wave-6/lint-close.md` 1.3, 3.1, T18, D16; the first three stand | Name. `dp::links` skips only while `SL` lacks `link_targets`, naming 3.1 | The hunks; R2's fallback |
| `docs-contrib` (6) | `DL.count_problems(texts)`, `staging_problems(texts)`, `heading_problems(texts, headings)`; `WAITS`' row for `GR`: the seven pages and `REF` stand on the commit that holds it; `tf::map` | `../wave-6/docs-contrib.md` 3.6, 4, D4; no | Name. `dp::counts`, `::staging` skip only while `DL` is no file, naming it; a missing name is an error. `dp::skeleton` calls `heading_problems` once `DL` stands, its own in-order reading until then | The calls |
| `co-load-tests`, `co-check-bound` (close-out) | Their hunks of `CK` (a launcher bound; the launcher check's cache folder) and `L/test_check.py` | Their launch files; `co-load-tests` cut, the second waits for it | Code at the landing: this part lands after both | A sync merges: other functions |

**The cut: at once after the close, from the base named above** (ruled); P2 and P3 follow as their
plans say.

**AS READ** (Dec 2; each row checked at the close, `RESOLUTIONS.md` 3). Wave 6: its tree group's
resolutions stand; its close has not run.

| Place here | Plan, section (time) | Name taken | If it changes |
|---|---|---|---|
| 2, 3.4, `rules.md`, `dp::links` | `../wave-6/lint-close.md` 1.3, 3.1, T18, D16 (01:44) | The `SKIP` line; `SL.link_targets`, public; T18's exemption; `rules.toml`'s row order | The hunks; the page |
| `dp::counts`, `::staging`, `::skeleton` | `../wave-6/docs-contrib.md` 3.6, 4, D4, DC-F1 (01:42) | `DL`'s three; `WAITS`; no "not built" sentence | The calls |
| R7 | `../wave-5/release-tools.md` 3.5 (01:31) | In `T/lint/`, `CK.design_path`, loaded by path | One load |

## 5. Design decisions

- **D1. Options from data.** `cli.md` is built from each action's fields, never from `format_help()`,
  which changes with `COLUMNS` and the Python version.
- **D2. `meta` by a grammar** (5.4) on `build-step.md`'s layout rule; no JavaScript parser.
- **D3. Defaults from the loader:** the schema carries none.
- **D4. `team` is withheld** until `TP` stands, the one fact the passage of `SU` turns on too.
  `dp::team_withheld` holds `RS` R3: no half state. P3 turns it.
- **D5. A fixed temporary name,** `REF/.<page>.tmp`: the next run overwrites a leftover.
- **D6. The team page is `DOC/team.md`,** P3's: it changes no other page but a link line of
  `getting-started.md` and the map.
- **D7. The tree is the gate, and no page states a number another file owns:** no count; no version
  but the roster's floor; the tested-through version is what `vsdd doctor` prints.
- **D8. A missing generator cannot measure** (3.4): a skip passes a tree that lost the file.

**5.1 When it cannot measure, and input it does not expect.** Exit 2, `cannot read <source>: <why>`,
nothing written, and no broad `except`, for: an agent or skill file whose frontmatter is refused or
lacks `name` or `description` (`gp::bad_frontmatter`); a script outside 5.4's grammar, or whose `name`
is not its stem (`gp::meta_cases`); the schema absent, no JSON, with a keyword outside
`SCHEMA_KEYWORDS` below the root's `properties`, or with a root key outside both tuples
(`gp::schema_cases`, `::keywords_tie`); a command table or registry that fails to import,
`RegistrationError` or `ImportError` (`gp::bad_table`); a help text with `%(` or an action outside
R10's three kinds (`gp::option_cases`); a source with no entry (`gp::empty`). Text with `<`, `&`, a
pipe, a backtick or a non-ASCII letter, and a skill folder with a space, pass through `md`
(`gp::odd_text`). `REF` absent: write makes it, `--check` lists six `missing:` (`gc::missing`). CRLF
endings or no final newline are `drift:` (`gc::bytes`).

**5.2 Kill points.** `write` renders all six pages first, so a `SourceError` writes nothing. Then, a
page at a time in `PAGES` order: the bytes to `REF/.<page>.tmp`, then `os.replace`. A kill leaves
earlier pages new, later ones old and at most one `.tmp`: `--check` answers 1 with `drift:`,
`stray:` and the remedy, and the next write finishes it (`gc::kill`: an exception injected after the
third replace). No record has two writers; of two runs at once one may exit 2.

**5.3 Destructive actions.** The one overwrite is of `REF/<page>` for a page of `PAGES`. First: `REF`
is a directory and no symlink; the target is absent or a regular file and no symlink. Else exit 2, no
page written (`gc::not_a_file`: a directory named `cli.md`; a symlink). Nothing is deleted.

**5.4 Text the unit reads but does not control.** No grant and no block rests on any of it.
- *A script's `meta`* (closed). Read: line 1 `export const meta = {`; up to the first line that is
  exactly `}`; lines `<key>: <string>,` for `name`, `description`, `whenToUse`, the string one literal
  in single or double quotes with `\'`, `\"`, `\\` its only escapes; `phases: [` to its `]`, holding
  only `{ title: <string> }` items and commas, on one line or several; blank lines. Everything else
  (another key, a template literal, a joined string, a comment) is exit 2 with the line; a later form
  is a row.
- *The pages' Markdown:* through readers that stand, none the unit's own: `SL.mention_problems`;
  `RL.reference_problems` for `/vsdd-factory:<name>`, which the first passes over; `SL.link_targets`;
  `DL`'s. `lint-close`'s surface (`WR-lint-15`).

**5.5 Open questions.** None for the builder. `RS` R1 is made; R2 is in `lint-close`'s plan as it
stands (AS READ) and wave 6's close keeps it; the probe of the recipe is P2's.

## 6. Findings

- **`ORCH-7`,** part 4. Parts: 1, no guard at the ref: backlog item 4; 2, the check: built by `doctor`,
  closed; 3, the step of `setup`: built by `skills-control`, closed; 4, here: "Delivery mode" of
  `configuration.md` (3.5), `dp::d38`; 5, `merge-guard` not widened: a stance, nothing to build.
  Outcome `fixed`, naming the pending outcomes of those two units for 2 and 3.
- **Handed with no ledger entry** (`O7` 3). The step without its SKIP line: 3.4. (OR-5 and the recipe
  are P2's.)
- **Written here.** DU-1 (B0): `check-command.md`, "once that file exists — until then the step prints
  `SKIP gen_reference: ...`" becomes "; with the file missing the step fails, as it cannot measure".
  DU-2 (B6): `tests-lint.md`, "nothing waits but the generated reference pages" becomes "nothing waits".

## 7. Tests

The breaks are data: `U/docs_user_1_breaks.json`, rows `{id, file, old, new, tests, why}`, for
`rewrite/tools/run_breaks.py`: first the third column, one at least for every guarded line of `GR`
and of `CK`'s hunk; a page's text is broken by an edit of the page.

| Test | Proves | Break |
|---|---|---|
| `gc::write`, `::idempotent`, `::check_clean` | W1, W2, by a child; the real tree is current on every Python of the unit job | `write` skips the last page |
| `gc::drift_each_source`, `::remedy` | W3: an agent, skill, script, key in turn in the copy; a rule, command, option by `render`'s keywords | `check` compares stripped text |
| `gc::hand_edit`, `::stray`, `::missing`, `::bytes` | R1, in the copy; a trailing space, CRLF and a missing final newline are drift | `==` on `splitlines()` |
| `gc::usage`, `::paths` | Every row of 3.1: exit code and both streams | `--chekc` read as write |
| `gc::kill`, `::not_a_file` | 5.2, 5.3 | Write in place; the symlink test dropped |
| `gp::meta_cases` | 5.4, worked from the layout rule: one line; several; double quotes; an escaped quote; no `phases`; an empty list; each other form and a missing `}` refused with its line | Any line accepted |
| `gp::schema_cases`, `::keywords_tie`, `::defaults` | Each keyword's type text; the real schema within the two tuples, as 5.1 walks it; `schema` under `## Top level`; the loader's default, or `-` | `minimum` dropped; the walk from the root |
| `gp::option_cases` | A positional, a flag, a value, choices, `required`, each `nargs`, an append, no help; a raw command; `--json`, `--wait` in the usage line only | `format_help` read |
| `gp::bad_frontmatter`, `::bad_table`, `::empty`, `::odd_text`, `::withheld` | 5.1; the section appears with `WITHHELD = ()` only | An empty source returns `[]`; the filter removed |
| `dr::current`, `::step`, `::exit_2`; section 2's renamed test | W2 through `CK._run_gen_reference`; 3.4's lines; no `gen_reference` in `[L-DOC].open` | The branch returns `True`; exit 2 told as drift |
| `dr::listed` | The test's own listing of the disk, the registry and `dispatch`: a `## ` heading for every name | Raw commands skipped |
| `dp::skeleton`, `::set` | 3.5's headings; the pages on disk are those due, no other but `migrating-from-rc.md` and, in R3's turned state, `team.md`. `dp`'s page tests read every `DOC/*.md` but the migration page, so a later part's page is held with no edit of `dp` | A heading removed |
| `dp::mentions`, `::references`, `::links` | W4, by 5.4's readers; each passes on the page, then fails on a copy with one bad span, name or link | Names taken from the design or the roster |
| `dp::counts`, `::staging`, `::versions`, `::readme` | `DL`'s two functions over the pages; the floor is the roster's, no other Claude Code `d.d.d` stands; `P/README.md`: thirty lines at most, the address, no dead word | "20 agents" in a page |
| `dp::team_withheld` | R3, its five rows first worked on made states by one pure function, then the tree | `WITHHELD = ()` |
| `dp::d38`, `::origin_limit`, `::own_workflows` | 3.5's fixed sentences: `OD`'s by `design_path`, the local words from `checks_delivery.mode` | The sentence reworded |

**The environment:** every tree under `tmp_path`; every child `[sys.executable, "-B", ...]` with a
closed standard input and `LC_ALL=C`; nothing written under `N`; no count or listing of another
unit's table pinned; no bound in seconds. The unit's set: the two files of `U`, the folder
`tests/lint`, and `tools/check.py static`.

## 8. Order of work, and what the builder returns

(1) `GR`, ruff-clean (`tools/` is in `CK.RUFF_SCOPE`; `RUFF_KNOWN` gains no row), with `gp`, `gc`;
(2) the generator run, the six pages committed; (3) section 2's hunks; (4) `dr`; (5) the seven
pages and `P/README.md`, with `dp`; (6) the spec sentences; (7) the breaks table; (8) the set,
once, through the queue. A passage that rests on a run (`O7`, THE ORDER OF THE RUNS, the table of
passages) is a light round when the run's result differs. No builder starts a `claude` session.

**The return:** the seven items of the template's section 8, with: the read-back of `RP`, `DS`, `OD`
and of each page against its sources; what `--check`, `check.py static` and the pytest line printed;
`ORCH-7` in parts, DU-1, DU-2; each standing skip and what it waits for; the bytes added.
