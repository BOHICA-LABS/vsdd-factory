# Unit plan: `docs-user-2` (wave 7; package D2; the second of the three cuts of `docs-user`)

Brief `rewrite/spec/packages/D2.md`; pages `SP/packaging/{documentation,reference-pages,script-origin-docs}.md`
(`DS`, `RP`, `OD`). The second part of `docs-user` (`O7` = `ORDER.md` here, section 4 and THE ORDER
OF THE CUTS): `docs-user-1.md` (`P1`) built the generator, its pages, the step of `CK` and the seven
hand-written pages as far as the base went; **this part (P2)** writes what names a unit that was not
on that base: the scripts, the rules and the refusals of waves 3 to 6, and the schedule recipe;
`docs-user-3.md` (P3) the team page. Subsections 3.1 to 3.7, decisions D1 to D8 and the tests' names
are numbered once over the three files. `RS` = `RESOLUTIONS-docs.md`: its readings R5, R7, R8 and R9
bind here; `O7` holds over both. **Base:** a join of the built trees of wave 6 (`lint-close`,
`docs-contrib`, `team-delivery`, `hand-commits`, `flags-duties`, `proof-drivers`, each when its
builder is done) with `P1` below; on it every unit of waves 1 to 5 is **code**, read there. The
plan was written against `df1669a3` and those units' plans. Paths and names as `P1`: `SP`, `N`,
`DOC`, `REF`, `L`, `GR`, `CK`, `SL`, `DL`, `RL`, `RF`, `TP`. Tests: `dx` =
`L/test_docs_user_recipe.py`; `dn` = `L/test_docs_user_named.py`; `dp` = `L/test_docs_user_pages.py`,
`P1`'s, which this part does not edit; `f::t` is `test_t`.

## 1. Scope

**1.1 Built by this unit.** In `running-the-pipeline.md`: a subsection for each script the tree now
ships, `OD`'s sentence on a run refused at its first step, and `## On a schedule`, the recipe for
`maintain` and `discover`. In `configuration.md`: a rule named once its row stands. In
`troubleshooting.md`: `## Refused runs`, with an entry `### origin/<code>` for each refusal code
(OR-5), and the link to the migration page. The six reference pages, generated again. The tests
that hold each to the tree.

**1.2 Already there** (base, from `P1`). `GR`, the six pages, the step of `CK`, the seven pages with
3.5's headings, `dp` with its skeleton, mention, reference, link, count and withheld tests,
`U/docs_user_1_breaks.json`. From wave 6: `SL.link_targets` (so `dp::links` runs), `DL` (so
`dp::counts`, `::staging` run and `dp::skeleton` calls `DL.heading_problems`),
`DOC/migrating-from-rc.md` (`release-tools`).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The real run of the recipe (platform item 25) | The orchestrating session, after `wf-maintain` has closed: leg D-R1 of `O7` | `dx` on a stand-in; the recipe lands with the line that run used |
| Team use in what a person reads | `docs-user-3` | `P1`'s `dp::team_withheld`, unedited |
| A page of `release-tools` or `docs-contrib` | Its unit | Linked, never edited |

**1.4 Ordinary use.** The unit reads no shell text: the corpus has no row here.

| # | Must work (the file that leads there); must be refused | Test |
|---|---|---|
| W4 | Every `vsdd <words>`, `/vsdd-factory:<name>` and relative link of a page is on the tree, and so is the heading a refusal names: `More: docs/troubleshooting.md, under origin/<code>.` | `P1`'s `dp::mentions`, `::references`, `::links`; `dn::origin_headings` |
| W5 | The recipe: its wrapper run under `sh` starts `claude -p "/vsdd-factory:maintain"` in the project with what R8 lists; the cron line and the launchd list both run the wrapper | `dx::recipe`, `::plist`, `::cron` |
| R | A code with no entry, an entry for a state that is no code, a path or a digest in an entry; a script on the tree with no subsection | `dn::origin_headings`, `dn::origin_plain`, `dn::scripts` |

## 2. Files

**New.** `dx`; `dn` (`origin_headings`, `origin_plain`, `scripts`); `U/docs_user_2_breaks.json`, a
row a test.

**Generated** by `GR`, run again on this base: `REF/*.md` (the scripts, rules, commands and keys of
waves 3 to 6); never merged.

**Extended,** each a line of `paths.txt`.
- `DOC/running-the-pipeline.md`, `DOC/configuration.md`, `DOC/troubleshooting.md`: 3.5's column.
  No heading of `P1` is renamed or moved; `dp::skeleton` lets more headings stand, so `dp` is not
  edited: `dx` and `dn` hold `## On a schedule` and `## Refused runs`.

**Spec files.** None is edited: `OD` and `DS` are read back against the pages.

**Not touched.** `GR` (run, not edited; a source it cannot read on this base is a finding for the
unit that wrote the source, returned with `GR`'s line); `CK`; `P/README.md`; the four pages P2
adds nothing to; `DOC/migrating-from-rc.md`; `SL`, `DL`, `RF`.

**Test support.** None beyond `P1`'s: the pages are read on the tree; `dx` builds its stand-in
`claude` and its project directory under `tmp_path`.

## 3. Interfaces this unit provides

**3.5 The hand-written pages, what P2 adds.** `P1`'s headings stand; each sentence states what the
tree does; `RS` R9 names what each page is written from.

| Page | P2 adds |
|---|---|
| `running-the-pipeline.md` | Under "The commands", a `###` subsection for each script of `P/workflows/` that `P1`'s page does not hold, named `/vsdd-factory:<stem>`, written from `SP/workflows/<stem>.md`; under "Where a run stops", a sentence on a run refused at its first step, pointing to "Your own workflows"; `## On a schedule` (3.6), last |
| `configuration.md` | Under "Tuning a rule", each rule of `registry.RULES` that the base's page could not name, by its id, with the link to `reference/rules.md` |
| `troubleshooting.md` | `## Refused runs`, after "Old state found": how a refusal reads, where refusals are listed (`vsdd status`, `vsdd doctor`), then `### origin/<code>` for each code of `RF.ALL_CODES`, each entry `OD`'s form: what was told and what to do, from `RF.CODES[code]` and, for `not_shipped`, `RF.WORDINGS`. Under "Old state found", the link to `migrating-from-rc.md` |

**3.6 The recipe,** under `## On a schedule`: a fenced `sh` block, the wrapper of `RS` R8, then a
cron line and a launchd property list that both run it; `discover` has the same wrapper. The page
names what the line rests on (R8): the project's settings, the ceiling variable (platform item
47), session records kept. The line is the candidate of 5.5: it lands as the run of leg D-R1 used
it.

3.1 to 3.4 are `P1`'s and do not change; 3.7 (the team page) is P3's.

## 4. Interfaces this unit needs

**In the code at the base** (each read there): `P1`'s names; `RF.ALL_CODES: tuple[str, ...]`,
`RF.CODES: dict[str, tuple[str, str]]`, `RF.WORDINGS`, `RF.STATE_CODES: dict[str, str]`; the end of
a refusal's message, `More: docs/troubleshooting.md, under origin/<code>.`;
`H/workflow_manifest.py::SKIP_VARIABLE`; `SL.link_targets(text) -> list[str]`; `DL.{count_problems,
staging_problems, heading_problems}`; `GR.workflows(plugin)`; `CK.design_path`.

**One home for each fact.** The codes, their words and the states that are no code: `RF` (`RS` R7);
the design's table is not read for them. The scripts on the tree: `GR.workflows`. A design file in
a test: `CK.design_path` alone. No new shared name.

**Seams.** Through real code: `dn::origin_headings` reads `RF` as built; `dn::scripts` the shipped
`P/workflows/`. Same wave: `docs-user-1`, below it (After); nothing is promised to a unit built
beside it (`O7` 6).

**EARLY CUT.** All code on the base; the column says what is written again if the tree differs
from the plan it was read in.

| Unit | Needed, by name | Fixed where | Redone if it differs |
|---|---|---|---|
| `rules-bash` (3) | Its two rows of `RULES` | `../wave-3/rules-bash.md` 2 | `rules.md` again; a line of `configuration.md` |
| `origin-refusals`, `origin-report` (4) | `ALL_CODES`, `CODES`, `WORDINGS`, `STATE_CODES`; the message's end; the lines of `status` and `doctor` | `../wave-4/origin-refusals.md` 3.1, 3.2 | The headings |
| `wf-spike-discover` (3); `wf-{wave,verify,feature,maintain}` (4); `wf-release`, `hub-run` (5) | `WF/<name>.js`, so `/vsdd-factory:<name>` | Their plans, 2 | A subsection |
| `release-tools` (5) | `DOC/migrating-from-rc.md` | Its plan, 2 | One link |
| `origin-proof` (5) | `TESTED_THROUGH`: no page states it (D7) | Its 3.5 | Nothing |
| `lint-close`, `docs-contrib` (6) | `SL.link_targets`; `DL`'s three functions; `[L-DOC].open` empty with both landed | Their plans, 3.1 and 3.6 | The calls of `P1`'s `dp`: a light round on `docs-user-1` |

**The cut:** when the builders of wave 6 are done, from the join named above (`O7`).

**AS READ** (Dec 2, 02:25; `RESOLUTIONS.md` 3): `../wave-5/release-tools.md` 2 (`next/docs/migrating-from-rc.md`);
`wf-release.md` 1.4 (`/vsdd-factory:release`); `hub-run.md` 1.4 row 2 (`/vsdd-factory:multi`). Wave
5's close was running: the builder reads each name on the base.

## 5. Design decisions

`P1`'s D1 to D8 bind; D7 above all: a page names what is on the tree, and no number another file
owns.

**5.1 When it cannot measure, and input it does not expect.** `dn::origin_headings`: `RF` not
importable, or `ALL_CODES` empty, fails the test with the import's error: never a pass on no codes.
`dn::scripts`: a script `GR.workflows` cannot read is `GR`'s exit 2, shown. `dx`: no `sh` fence
under `## On a schedule` fails; a wrapper that exits before it reaches `claude` fails with its
output; a project path with a space and a non-ASCII letter (`my prøject`) is the test's own case.

**5.2 Kill points.** None: the unit ships text and tests.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** No grant and no block rests on any of it.
- *The recipe's block* (closed): the first `sh` fence under `## On a schedule`; none fails `dx`.
- *The pages' Markdown:* through `P1`'s readers, none the unit's own; the headings under `##
  Refused runs` are read as lines that begin `### origin/`, to the line's end.

**5.5 Open question.** *A probe.* Nobody has shown what a scheduled `claude -p
"/vsdd-factory:maintain"` needs to run to its end (item 25 is open); leg D-R1 says. Yes: 3.6 lands
with the line the run used. No: the section says both run on demand only, and `dx` goes.

## 6. Findings

The triage gives this key none (`ORCH-7` is `docs-user-1`'s). **Handed with no ledger entry** (`O7`
3): OR-5, `### origin/<code>` a code of `ALL_CODES`, as `OD` words an entry (`dn::origin_headings`,
`dn::origin_plain`); the recipe, 3.6.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `dn::origin_headings`, `dn::origin_plain` | A heading a code of `RF.ALL_CODES`, none more; no entry holds a state that is no code (`set(RF.STATE_CODES) - set(RF.ALL_CODES)`), a path or a digest (`RS` R7). Each first passing on the page, then failing on a copy | A code dropped; `no_saved_copy` in an entry |
| `dn::scripts` | Each stem `GR.workflows` gives has one subsection `### /vsdd-factory:<stem>` under "The commands", none more | A subsection removed |
| `dx::recipe`, `::plist`, `::cron` | The wrapper under `sh`, a stand-in `claude` first on `PATH`, sees each thing R8 lists: the run in the project; `-p` and the command; `Workflow` allowed; the ceiling variable `0`; `SKIP_VARIABLE` unset. `plistlib` reads the list; both run the wrapper | `--no-session-persistence` added |
| `P1`'s `dp::skeleton`, `::mentions`, `::references`, `::links`, `::counts`, `::staging`, `::set` | The pages as P2 leaves them; none skips on this base | A dead link in a new subsection |

**The environment:** `P1`'s; every child `[sys.executable, "-B", ...]` or `sh` with a closed standard
input, `LC_ALL=C` and a `PATH` the test builds; no bound in seconds. The unit's set: the folder
`tests/lint`, `P1`'s two files of `U`, and `tools/check.py static`.

## 8. Order of work, and what the builder returns

On the base: `GR` run, the six pages committed; 3.5's column, page by page, each against its
sources; `dn`'s three tests; 3.6 and `dx`; the breaks table; `P1`'s table again; the set, once,
through the queue. No builder starts a `claude` session: the orchestrating session runs the recipe
(leg D-R1) and, when its line differs, the page is corrected in a light round before the unit
lands.

**The return:** the seven items of the template's section 8, with: the read-back of `OD` and `DS`
against the three pages; each script, rule and code the tree holds, with the place that names it;
what `--check`, `check.py static` and the pytest line printed; each name of section 4 that the
base holds otherwise.
