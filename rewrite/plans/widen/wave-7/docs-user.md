# `docs-user` (wave 7; package D2): cut in three parts, a plan a part

This file is no unit's plan. At the planning close of wave 7 (2026-12-02; `RESOLUTIONS.md`,
WC7-10, and the orchestrating session's ruling that the unit is three cuts) the one plan that
stood here was divided into three, each whole in the template's eight sections and each a key of
`ORDER.md` 4 and of `paths.txt`:

| Key | Plan | Builds | Cut |
|---|---|---|---|
| `docs-user-1` | `docs-user-1.md` | `tools/gen_reference.py` and its six reference pages; the `gen_reference` step of `check.py static` without its SKIP branch; the seven hand-written pages as far as they name what stands at the base; `plugins/vsdd-factory/README.md`; the lints that hold a page to the tree; `ORCH-7` part 4 | At once after the close, from the stack's top (`df1669a3`), or the trunk once the stack has landed |
| `docs-user-2` | `docs-user-2.md` | What names a unit not on that base: a subsection a script, the rules, `## Refused runs` with `origin/<code>` (OR-5), the schedule recipe, the migration page's link | When the builders of wave 6 are done, from a join of their trees with part 1 below |
| `docs-user-3` | `docs-user-3.md` | `docs/team.md`; `WITHHELD = ()`; the link line and the map's line; the cross test with the passage of `setup`; `D33-30` part 3 | When `next/tests/team/PASSED` stands and the builder of `proof-team-3` is done |

**How the old plan's sections are cited.** `RESOLUTIONS-docs.md` (`RS`) and the other plans cite
"the plan" by section; the subsections 3.1 to 3.7, the decisions D1 to D8 and the tests' names keep
one numbering over the three files:

| Cited as | Now in |
|---|---|
| 1.1 to 1.4, section 2 | Each part's own section 1 and 2, for what that part builds |
| 3.1 the command, 3.2 the module, 3.3 the pages, 3.4 `check.py`'s step | `docs-user-1.md` |
| 3.5 the hand-written pages | `docs-user-1.md` (the headings, the fixed sentences); the column "P2 adds" in `docs-user-2.md` |
| 3.6 the recipe (`RS` R8) | `docs-user-2.md` |
| 3.7 the team page (was Seams and D6) | `docs-user-3.md` |
| Section 4, Seams: the fence of `proof-team` 3.6 and the cross test | `docs-user-3.md`; the promise itself in `ORDER.md` 6 |
| EARLY CUT, AS READ | The rows of `lint-close`, `docs-contrib` and the close-out batches in part 1; of the units of waves 3 to 5 in part 2; of the team units in part 3 |
| D1 to D8; 5.1 to 5.4 | `docs-user-1.md`; what each later part adds in its own section 5 |
| 5.5, question 1 (the probe of the recipe) | `docs-user-2.md` 5.5; questions 2 to 4 are settled (`RESOLUTIONS.md`) |
| Section 6: `ORCH-7`, DU-1, DU-2 | `docs-user-1.md`; OR-5 and the recipe in part 2; `D33-30` part 3 in part 3 |
| Section 7 | `gp`, `gc`, `dr` and `dp` in part 1; `dx` and `dn` (`tests/lint/test_docs_user_named.py`: the old `dp::origin_headings`, `::origin_plain`, and `scripts`) in part 2; `dt::team_page` (`tests/lint/test_docs_user_team.py`: the old `dp::team_page`) and the cross test in part 3. No part edits an earlier part's test file |
| `U/docs_user_breaks.json` | A table a key: `tests/unit/docs_user_{1,2,3}_breaks.json` |
| `RS` R4 (the lines of `paths.txt`) | `paths.txt`, a path a line and a key a part (`RESOLUTIONS.md`, WC7-12) |
| `RS` R5 (the passages that rest on a run) | `ORDER.md`, THE ORDER OF THE RUNS |
