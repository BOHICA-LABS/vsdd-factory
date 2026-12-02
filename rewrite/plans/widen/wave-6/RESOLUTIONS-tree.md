# Resolutions: wave 6, the Tree close group

What was decided on `REVIEW-tree.md` and written into the two plans (`docs-contrib`, `lint-close`).
The plans cite this file as `RS`. Section 1 is the findings, one line each. Section 2 holds the
readings both plans state identically. Section 3 is for `paths.txt` and the order. Section 4 is
what the planning close must carry to other groups, to units of earlier waves and to the user.
Section 5 holds texts moved out of the plans to keep them under their size; they are part of
those plans, and a builder reads them where its plan says `RS` 5.

Only the two plans and this file could be written here. `ORDER.md`, `paths.txt`,
`../SHARED-FILES.md`, the plans of other groups and waves, and the spec pages of other packages are
corrected by the close from sections 3 and 4. Both plans are under 28,000 bytes (`docs-contrib`
27,978; `lint-close` 27,971) and keep their eight sections. Planned against the trunk `df1669a3`;
what is said of a unit that is not on it is that unit's promise.

Checked in the code at that commit before deciding: `next/tools/check.py` (the module docstring,
`ROSTER_PATH`); `next/tests/lint/shipped_lint.py` (`_inline_spans`, `_link_targets` and their
callers, `version_tagged`, `changelog_problems`); `next/tests/lint/test_ci_workflow.py`
(`_pinned_action`, `general_problems`, `pytest_calls`, `coverage_problems`,
`test_coverage_loopholes`, `test_general_rules`); `next/tests/lint/checks.toml`;
`rewrite/spec/packaging/{check-command,repo-claude-md,plugin-release}.md`; the L-DOC row of
`rewrite/spec/tables/lint-checks.toml`; every reader of the origin verdict under
`next/plugins/vsdd-factory/py/vsdd/` (`hooks/caller.py:248`, `rules/script_origin.py:127`). Read
beside them: `../wave-5/release-tools.md` (Dec 2 00:44), `../wave-4/origin-refusals.md` section 2,
`../wave-5/team-records.md` section 2, `../wave-7/docs-user.md` 1.3, 2, 4 and 5.5, and the ledger
entries `WR-ci-8` and `WR-ci-12` with their outcome records.

**What the planning close changed** (2026-12-02; `RESOLUTIONS.md`, and `ORDER.md`, which holds
over this file). `lint-close`'s part A is the unit `lint-first`, cut at once; part B keeps the
key `lint-close` and is cut last. `lint-first` does not touch `rules/step_results.py`: that
statement is `origin-refusals`', and `RUFF_KNOWN` keeps its one row until the finding is gone
(`lint-first` D18); `lint-close` holds the table empty. `ci::collect` and `shape_problems` are
`lint-close`'s, written for `ci.yml` as the round `ci-legs` leaves it. No event type is
exempt: `events::live` is `lint-close`'s, above the round that emits `commit.made`. The four
asked hunks are granted; `WB-prelude-4`'s column is in `methods.toml`. `lint-close` also takes
RT-F7, RT-F8 and the four entries of `co-preview-lint`. Wave 5's keys: `claim release` and the
hunks of `unit_outcome.py` and `gate_evidence.py` are `team-handoff`'s. Sections 3 and 4 are
superseded by `ORDER.md`, `paths.txt` and `RESOLUTIONS.md`; L3 is corrected below.

Paths as `../ORDER.md`; `N` = `next`; `L` = `N/tests/lint`; `CK` = `N/tools/check.py`; `SL` =
`L/shipped_lint.py`; `DL` = `L/docs_contrib_lint.py`; `RG` = `H/registry.py`; `CT`, `RE`, `CH` =
`N/{CONTRIBUTING,RELEASING,CHANGELOG}.md`; `CC` = `rewrite/spec/packaging/check-command.md`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG6-tree-1 | fixed | S1 of section 2. `lint-close` 3.2 gives `CK.SMOKE_EXITS`, which `_smoke` builds every exit from, and changes `CK`'s docstring; T12 holds the codes returned to its keys. `docs-contrib` 3.2 writes `CT`'s `## The check command` from the command as `lint-close` leaves it (no tolerated ruff finding, nothing "not built", the four exits as backticked numbers); `tf::check_exits` holds those numbers to the constant's keys (grammar G-EXIT; break B15) and skips, naming `lint-close` 3.2, until the constant stands. If the hunk in `CC` is not granted, LC-4 names `CT` beside `CC` |
| WG6-tree-2 | fixed here; carried: `release-tools` 3.1 | S2. `docs-contrib` cites `release-tools` 3.1, 3.2 and D6 in place of D10 and states the promise it codes against as P1; `xr::first_release` asserts `prepared`, `files.changelog` `already` and the constant written; D7 and open question 2 say why no other changelog is possible. Carried: section 4, item 1 |
| WG6-tree-3 | fixed here; carried: the orders, one ruling, one line of `../wave-3/paths.txt` | `lint-close` no longer cuts part A "at once": it is cut After `origin-refusals`, and section 2's row for `_store` changes the statement as that unit leaves it (nothing, if that unit dropped the binding). EARLY CUT's first row names the five open units, and section 8 measures each holder where both changes stand. Carried: section 3, table O; section 4, items 2 and 3 |
| WG6-tree-4 | fixed | `SL.VERDICT_READ` = `\bctx\.origin\b\|getattr\(\s*ctx\s*,\s*["']origin["']`, `script-origin` left out by id (`lint-close` 3.1, D5). T3's fixture reads by `getattr` first; its live clause finds `step-results` once that rule's source holds the `getattr` form, else `cannot measure:`; its break drops the `getattr` alternative. 5.4 states what stays unread (a helper module, another name than `ctx`), in LC-3 |
| WG6-tree-5 | fixed in the statement; the proposed code changes rejected | Every part the review lists as unplanned stands in the code at the base and is held by a test there (section 5, L6): the ledger's own outcome records of both entries say so and hand `lint-close` only the remainders. Section 6 of `lint-close` now states the parts as confirmed built, with the tests' names, and the remainders it builds (`ci::collect`, `shape_problems`). So `fixed` is sound by the template's rule |
| WG6-tree-6 | fixed | `lint-close` part B takes RT-F3: `SL.version_tagged` lists `vsdd-factory--v<version>`; `done::tag` works it with a scratch tag (no tag, `v1.2.3`, the plugin's tag). `docs-contrib` section 6 hands it to `lint-close` by name |
| WG6-tree-7 | fixed | `lint-close` part A makes `SL._link_targets` public as `SL.link_targets(text) -> list[str]` (one caller, in `SL`), lists it in 3.1, 3.3 and the new shared names, and adds a case to T5. Carried to wave 7: section 4, item 6 |
| WG6-tree-8 | fixed | `lint-close` D16 with section 5, L3: after part B every `open` cell is empty; L-DOC's alone keeps its clause on the generated pages, and `done::open_cells` allows it only while `tools/gen_reference.py` is absent; the two pointer cells move into the header comment. A non-empty `[L-FLAG].open` fails `done::open_cells`. Carried: section 4, items 5 and 6 |
| WG6-tree-9 | fixed | `DL.path_problems(texts, root, waits=WAITS, complete=False)`: with `complete` the first row (`release-tools`, wave 5) waives nothing; `tf::waits` adds the case and the live test passes `SL.COMPLETE`; D4 and `DL`'s docstring say how the second row ends |
| WG6-tree-10 | fixed | `docs-contrib` 3.2, `## Changelog`: until the tag `vsdd-factory--v1.0.0` exists, an entry goes under `## 1.0.0` |
| WG6-tree-11 | fixed | `docs-contrib` 3.4: `release.yml` runs on push to `main` and to `develop`; the `check` item states the three cases (no tag, the tag at this commit, the tag at another); `## What holds` takes the properties as `release-tools`' hunk leaves them (an empty `CLAUDE_MP_PAT` fails no job). Corrected again when the integrated plan stands |
| WG6-tree-12 | fixed | G-JOBS and G-SECRET read only an item that begins with a whole backticked span (`[a-z][a-z0-9-]*`, `[A-Z][A-Z0-9_]*`); `DL.RELEASE_JOBS` holds the eight ids of `release-tools` 3.3, and `tf::jobs` holds `RE`'s list to it until `xr::jobs` can read `release.yml` (break B16) |
| WG6-tree-13 | decided; carried: `../SHARED-FILES.md` | The registry stays on the additive list (`lint-close` D4). The sentences for the row and for the paragraph "The additive list" are section 4, item 4 |
| WG6-tree-14 | fixed here; carried: `paths.txt`, one sentence | `docs-contrib` section 2 asks for both files; `lint-close` lists them under "Not touched". Carried: section 3, lines D; section 4, item 4 |
| WG6-tree-15 | fixed, by the first of the two resolutions | The limit is stated: `docs-contrib` D6, `DL`'s docstring and DC-OPEN-1 say that a `## ` line inside a fence reads as a heading. No document of 3.1 to 3.5 holds such a line. The fence rule was not taken: D6 keeps `DL` free of a Markdown reader, and a section cut short fails its own check loudly (a secret, a job or a page then missing) |

## 2. Readings both plans share

- **S1. The exits of `tools/check.py e2e-smoke`.** `CK.SMOKE_EXITS: dict[int, str] = {0: "passed",
  1: "failed", 2: "refused", 130: "interrupted"}`, in `next/tools/check.py`, owned by `lint-close`
  (part A). `_smoke` returns no code outside its keys. `docs-contrib` reads only the keys.
  A usage error stays exit 2 with `usage: check.py [static | e2e-smoke]`, which three tests of
  `L/test_lint_check_cmd.py` pin and `lint-close` keeps.
- **S2. The changelog before the first release.** `next/CHANGELOG.md` holds one `## ` heading, the
  bare line `## 1.0.0` (`docs-contrib` 3.5). `lint-close` takes the line in L-DOC's form (`## 1.0.0`,
  optionally ` — <text>`). Clause (c) of L-DOC is on from `lint-close` part B, so the heading stands
  before the tag, and `tools/release.py prepare 1.0.0` must take it: P1 of section 4, item 1.
- **S3. The lint files of `docs-contrib`** are `L/docs_contrib_lint.py`,
  `L/docs_contrib_breaks.json` and `L/test_docs_contrib_files.py`. `lint-close` owns the rest of
  `L/` as its fence gives it and touches none of the three.
- **S4. The tag's name** is `vsdd-factory--v<version>` (`release-tools` 3.2, `tag_name`). `RE`
  writes it so; `SL.version_tagged` lists it from `lint-close` part B.
- **S5. The switch.** `CK.COMPLETE` is the home; `SL.COMPLETE` is the same object and keeps its
  name. `docs-contrib`'s `tf::changelog` passes `True` itself, and its live path test passes
  `SL.COMPLETE`.

## 3. For `paths.txt`, and the order

**D. `docs-contrib`, `own`:** `next/{CLAUDE,CONTRIBUTING,README,RELEASING,CHANGELOG}.md`;
`next/tests/lint/docs_contrib_lint.py`; `next/tests/lint/docs_contrib_breaks.json`;
`next/tests/lint/test_docs_contrib_files.py`; `next/tests/cross/test_release_tools__docs_contrib.py`;
`rewrite/spec/packaging/repo-claude-md.md`. No hunk in another unit's file.

**L. `lint-close`.** `own`: `next/tools/check.py`; `next/tests/lint/` but S3's three files,
`test_flag_duties.py`, `roster.toml`, `test_hooks_wiring.py`, `test_{story,wave}_workflow.py` and
the workflow lints of the workflow units; new `next/tests/lint/test_lint_close_*.py`,
`next/tests/lint/lint_close_breaks.json`, `next/tests/cross/test_e2e_smoke__lint_close.py`;
`rewrite/spec/tables/{lint-checks,methods}.toml`, `rewrite/spec/packaging/tests-lint.md`. `hunk`
(part A, each a statement of its plan's section 2): `H/registry.py` (the rows between the markers,
in the order of `tables/rules.toml`); `R/step_results.py`; `S/{artifacts,decisions,gate_evidence,
unit_outcome}.py`; `next/tools/build.py` (`_mapping_problems`). Asked, not taken without the close:
`next/tests/cross/test_schemas__agents_architect.py` (two tests, the docstring);
`next/tests/hooks/cases/ordinary-commands.toml` (49 `command` values quoted); `tools/build.py`
`is_reviewer` (the tier clause); `rewrite/spec/packaging/check-command.md` and
`rewrite/spec/topics/skill-file.md` (section 4, item 4).

**O. The order of `lint-close` part A against the open units** (WG6-tree-3). The story-path rule
allows no statement changed by two units and cuts the second unit of a file After the first.

| Part A's statement | The other unit (wave, state) and its change | Order |
|---|---|---|
| `R/step_results.py::_store`, `stored = step_store.store_step(` | `origin-refusals` (4, being built): the same call gains `origin=getattr(ctx, "origin", None)`; `TH/test_step_results.py::call` changes | Decided in the plan: part A is cut After `origin-refusals`. Asked: section 4, item 2 |
| `S/unit_outcome.py::failed_runs`, an import | `survey-build` (3, in rounds): `_decision`. `team-records` (5, not cut): a first statement of `failed_runs` | Proposed: part A After `survey-build`; `team-records` After part A |
| `S/gate_evidence.py`: an `f` in `_evidence_records`, an import in `evidence` | `team-records`: a statement after `records = _evidence_records(...)` | Proposed: `team-records` After part A |
| `S/decisions.py`: an `f` | `team-records`, which owns the file this wave | Proposed: `team-records` After part A |
| `S/artifacts.py`: an import line, a statement of `_item_ids` | `flags-plan` (3, not cut): a hunk | Proposed: `flags-plan` After part A; part A After it, if it is cut first |
| `H/registry.py`: the rows sorted | `rules-bash` (3, in rounds): two rows "before `# <<< rules`" | Part A After `rules-bash` sorts eighteen rows. Else section 4, item 3 |

In each pair the two changes are different statements, part A's a deleted line or a dropped
letter, so the unit cut second syncs without a hand merge; part A's holders are run on the tree
where both stand.

**B. What `lint-close` part B waits for** (the rows moved out of its EARLY CUT table; all built
code, none at the base).

| Unit | Needed, by name | Fixed where | If it changes |
|---|---|---|---|
| `wf-spike-discover` (3), `wf-{wave,verify,maintain,feature}`, `team-claims`, `release` (4) | The roster's file names, under D9's rule; `work-claim.schema.json`, `claim take`; `release` registered | Their plans | A step name off the forms is its unit's finding |
| `wf-release`, `hub-run`, `team-records` (5) | `P/workflows/release.js`; `multi.js`, with `gate contracts`, `gate integration`, `repos split`, `repos scan` registered; `claim release` registered | Their plans, 3.4; 3.1 to 3.3, 3.5; 3.5 | Nothing: the roster and the design name them |
| `release-tools` (5) | `tools/release.py::tag_name(version)`, `vsdd-factory--v<version>`; `tests.design.design_path` is `CK.design_path`; `MANIFEST.toml` lists `tables`, `commands`, `topics` | Its plan, 3.2, 2, 3.5 | A directory off the list: a test that reads it cannot measure after X3 |
| `docs-contrib` (6) | A line `## 1.0.0`, optionally ` — <text>`, in `N/CHANGELOG.md` | S2; its plan, 3.5 | Nothing |
| `flags-duties`, `hand-commits` (6) | `[L-FLAG]` in `L/checks.toml`, its `open` cell empty, and in `lint-checks.toml`; their hunks in the six `L/test_agents_*.py` | `ORDER.md` 1.2 | Part B is cut above both; D11 takes the rows as left |
| `team-delivery` (6); `co-load-tests`, `co-skills-lint`, `co-preview-lint`, `co-methods` | `L/test_{story,wave}_workflow.py`; `CK`, two lint files, `technical-writer.md` | `ORDER.md` 2; the launch files | Part B syncs; the batches stand below part A |

**The build order of the group.** At the same time: `docs-contrib` and `lint-close` part A (their
files are disjoint). In order: `docs-contrib` before part B (S2); part A After `origin-refusals`
and as table O; part B after every unit of table B. Kept as one unit, `lint-close` is cut at part
B's point. `docs-contrib`'s cross test first runs with `release-tools` below it.

## 4. What the planning close must carry

1. **To `release-tools` (wave 5): P1.** In its 3.1 (or in `../wave-5/ORDER.md`): a `## <v>`
   heading whose tag `vsdd-factory--v<v>` does not exist answers `files.changelog: already`, judged
   before R1; R1 compares with the newest heading other than `<v>`, or with the tagged versions.
   `rl::changelog` gains the case: one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag gives
   `prepared`, `changelog` `already`, `TESTED_THROUGH` written. Without it `prepare 1.0.0` can be
   read to refuse, `TESTED_THROUGH` is never written, and the first run of `release.yml` fails at
   `tested`. The `[Unreleased]` form is closed by S2. `docs-contrib` 4.2, D7, `xr::first_release`
   and open question 2 code against P1.
2. **To `origin-refusals` (wave 4), or as a ruling in `ORDER.md` 1.2.** Either the close rules
   `lint-close`'s drop of `stored =` a second change of that unit's statement, made After it (the
   plan's form); or that unit's fixer drops the binding in its own change of the call and takes
   the row of `RUFF_KNOWN` for `rules/step_results.py`, and `lint-close`'s row then does nothing.
3. **To `rules-bash` (wave 3).** Its line of `../wave-3/paths.txt` for `H/registry.py` reads "its
   two rows at their place in `tables/rules.toml`" (between `merge-guard` and `spike-bounds`) in
   place of "before `# <<< rules`", if it lands after `lint-close` part A; `order::live` prints the
   move at its sync. The same holds for any later unit that adds a rule row.
4. **To `../SHARED-FILES.md` and two spec pages.**
   - The row "Hook rule rows in `H/registry.py`": "The rows stand in the order of
     `tables/rules.toml`; a new row goes to its place there, and
     `tests/lint/test_lint_close_order.py` names the place."
   - The paragraph "The additive list", for "and order carries no meaning, but for that one row of
     the hook registry": "and order carries no meaning but in the hook registry, whose rows stand
     in the order of `tables/rules.toml`: a sync that keeps both sides' rows may leave one out of
     its place, and `tests/lint/test_lint_close_order.py` prints the move." The registry stays in
     `../additive-files.txt` (`lint-close` D4: off the list such a sync would only stop for a hand
     merge); this answers the last row of `ORDER.md` 1.2.
   - The row of `test_roster_lint.py`: "Another unit's lint is its own `T/lint/test_<x>.py`, with
     a helper module and a breaks table named for the unit."
   - `rewrite/spec/packaging/check-command.md` (asked by `lint-close`): "Exit 0: all passed; 1: a
     failure; 2: usage, or a tier not built." becomes "Exit 0: all passed; 1: a failure; 2: usage,
     or the smoke runner absent or refusing; 130: a smoke run interrupted."; the sentence on
     `RUFF_KNOWN` becomes "Ruff reads the shipped Python and `tools/`, and any finding fails the
     tier with the remedy printed."
   - `rewrite/spec/topics/skill-file.md` (asked by `lint-close`): "is brought to it or named as the
     exception" becomes "is the exception".
5. **To `flags-duties` (this wave).** Its row `[L-FLAG]` of `L/checks.toml` carries `open = ""`; a
   non-empty cell fails `done::open_cells` at `lint-close` part B. Its hunks and `hand-commits`'
   in the six `L/test_agents_*.py` stand before part B moves those rows into `AF`.
6. **To `docs-user` (wave 7).** (a) `SL.link_targets(text) -> list[str]` is granted: `dp::links`
   need not skip once `lint-close` part A is below it. (b) `[L-DOC].open` after part B is section
   5, L3; its hunk empties the cell with the generator, and it needs no hunk in a `lint-close`
   file: its asked "L-DOC's exemption in `done::open_cells`" falls away. (c) Its EARLY CUT row
   cites `docs-contrib` D10, which does not exist: D4 is the decision it takes. (d) It takes
   `DL.section` with the limit of WG6-tree-15. (e) It still needs one hunk in `N/README.md`, the
   map's line for a page beyond the design's set (`docs-contrib`'s DC-F1). (f) `docs-contrib`
   writes no sentence that says the generator or a page is not built, so its fence has nothing to
   change there.
7. **To the group of `team-delivery`.** `RE` is read by the close against a `pr`-mode release
   (`ORDER.md` 2): it says that it is the plugin's own release, not `vsdd release`.
8. **To the orchestrating session.** `lint-close` proposes its part A as a unit of its own,
   `lint-first` (its D1): one plan, two cuts. Kept as one unit it is cut at part B's point.
9. **To the user,** unchanged by this review: `RE` names `ANTHROPIC_API_KEY` and the pin job as
   the defaults build them (`../wave-4/RESOLUTIONS.md` 5, question 7; `release-tools`' questions 1
   and 2).
10. **A probe, at X5** (`release-tools`' question 4): `release.yml` first runs at the release of
    1.0.0. Yes: `RE` stands. No: a round on R1, and `RE` follows the file.

## 5. Texts moved out of the plans

### `lint-close`

**L1. The spec sentences** (its section 2). `tables/lint-checks.toml`: L-HOOK gains "The rule rows
stand in the order of [[table:rules]], and a rule that reads the origin verdict stands below
`script-origin`."; L-SKILL gains "Every skill but `preview` holds the frame of
[[topic:skill-file]]."; L-XREF gains "Every command of the design is registered, or the start of a
registered one, once COMPLETE. The name before a reference to an agent, a skill or a workflow is
the manifest's."; L-PY's tolerance clause goes. In part B: L-ROSTER's second sentence goes, and
L-DOC's last sentence becomes "If plugin.json's version has no tag `vsdd-factory--v<version>` yet,
the changelog has a heading for it."

**L2. The docstring of `CK`.** "Exit 0 when every tier passed, 1 when a step failed, and 2 on a
usage error or a tier that is not built." becomes "Exit 0 when every tier passed, 1 when a step
failed, 2 on a usage error or when the smoke runner is absent or refuses, and 130 when a smoke run
is interrupted."

**L3. `L/checks.toml` after part B** (D16). Part A empties the cells of L-HOOK, L-METHOD and L-PY.
Part B empties those of L-ROSTER and L-XREF, and:
- From `[L-DOC].open` the unit removes its own clause, the one on COMPLETE, with the `; ` that
  joins it to another, and sets no fixed text (`../wave-7/RESOLUTIONS-docs.md` R2 (c)): where
  `docs-user-1` has not landed the cell then reads `the generated reference pages wait for
  docs-user's gen_reference --check (D2's SKIP line)`; where it has, the cell is empty.
- `[L-TEMPLATE].open` and `[L-POLICY].open` become empty. Their pointers move into the header
  comment: "L-TEMPLATE's skeleton agreement half is catalogue's, held by
  tests/unit/test_catalogue_templates.py; L-POLICY's [reveals] equals the build by
  tests/unit/test_policy.py (D14)." The header's sentence on the switch names `tools/check.py`'s
  `COMPLETE`.
- `done::open_cells`: every `open` cell is `""`; `[L-DOC].open` may hold only the text above, and
  only while `next/tools/gen_reference.py` is no file. Worked: the text with the
  generator absent passes; the text with a generator present fails; an empty cell with the
  generator absent fails; another cell not empty fails, naming the row. Break: the exemption made
  by id alone.

**L4. Facts about tools,** as run (2026-12-02, in `git archive` copies of the base, under
`mktemp -d`).
1. Rows sorted: `python -B tools/build.py --check` printed "all generated copies are current".
2. `python -m ruff check --no-cache plugins/vsdd-factory/py tools`: 7 findings, the seven
   statements of section 2; the other two files of `RUFF_KNOWN` are clean.
3. `absence_problems`: the workflows `discover`, `spike`, `feature`, `wave`, `verify`, `maintain`,
   `release`, `multi`. Design commands with no registered name either way: `claim take`, `claim
   release`, `release`, `gate contracts`, `gate integration`, `repos split`, `repos scan`. Design
   schema not shipped: `work-claim`. `reach_problems(…, True)`: none.
4. Documented and never emitted: `commit.made`; two more are written by `P/py/launch.sh` as
   `append_event "<type>"`.
5. `TMPDIR='<dir>/sp ace.x' python -m pytest tests/hooks/test_ordinary_commands.py`: 1 failed, 3
   passed; `agents-architect-1` (`vsdd -C {root} path …`) is blocked `gate-guard/not_granted`. 49
   corpus entries hold a bare placeholder; the case tables hold none.
6. On the sorted copy: the six holders of the `RG` row, "56 passed"; `tests/hooks`, stopped after
   about 1,300 of 2,821 tests with one failure, `test_latency.py::test_gate_latency` (3,755 ms
   against 120 ms: the machine's load). NOT MEASURED: the rest; it is section 8's step 2.

The measured set of part A (section 8), in full: `tests/lint`, `tests/hooks` and
`U/test_{story_ready,e2e_fixture,session_rules_rules_cmd,observe_event_types,catalogue_new,
state_decisions,state_gate_evidence,checkpoint_mapping}.py`.

**L5. Wave 5 as read.** No resolutions file of wave 5 stood when the plan was written; the times
are `ls -l`'s of Dec 2; no row is integrated.

| Place in the plan | Plan, section | Name taken | If it changes |
|---|---|---|---|
| Fact 3; `done::live` | `wf-release.md` 3.4 (00:08); `hub-run.md` 3.1 to 3.3, 3.5 (00:16); `team-records.md` 3.5 (00:05) | `P/workflows/release.js`; `multi.js`, and `gate contracts`, `gate integration`, `repos split`, `repos scan` registered; `claim release` registered | Nothing: the roster and the design name them |
| "One home" | `release-tools.md` 2, 3.5 (00:16) | `tests.design.design_path` is `CK.design_path`; `MANIFEST.toml` lists `tables`, `commands`, `topics` | A directory off the list: a test that reads it cannot measure after X3 |
| Part B; `done::tag` | `release-tools.md` 3.2 (00:44) | `tag_name(version)`, `vsdd-factory--v<version>` | The literal in `SL.version_tagged` |

**L6. `WR-ci-8` and `WR-ci-12`, part by part** (WG6-tree-5). All in
`next/tests/lint/test_ci_workflow.py` at the base.
- `WR-ci-8`. (1) a `cd` before the pytest line and (6) an `exit 0` before it: `pytest_calls`
  refuses "a pytest step is not a single pytest line". (2) `working-directory`, (3) a step's
  `env`, (5) `if`, and `continue-on-error`: it refuses "a pytest step carries working-directory,
  if, env or continue-on-error". (4) `PYTEST_ADDOPTS` on a job or at the workflow level: G10 of
  `general_problems`. (7) a subdirectory run by a second job: `coverage_problems` enters the
  directory's `testpaths` owner, so it reads "run by 2 jobs". Held by `test_coverage_loopholes`.
  Left by its outcome record (`orchestrator-widen-ci.json`): "what pytest really collected in CI
  against what the verdict expects". Built by `lint-close`: `ci::collect`.
- `WR-ci-12`. (1) `_pinned_action` wants `<owner>/<name>` before the `@` and 40 hex digits after
  it. (2) G5 reads the workflow's keys outside `jobs`. (3) G7's message is "a step must have
  exactly one of uses and run". (4) a step or a job that is no mapping is reported ("is not a
  mapping"). (5) `ruff check --isolated --select F841,E731,F401` over the base's
  `test_ci_workflow.py` and `test_ci_validate.py`, run 2026-12-02: "All checks passed!". (6)
  `from test_ci_validate import ROSTER_PATH`. Held by `test_general_rules`. Left by its outcome
  record: "a YAML slip of shape in a place the rules do not walk still raises instead of
  reporting". Built by `lint-close`: `shape_problems(doc)`, first in `general_problems`, with
  `test_shape_slips`.

### `docs-contrib`

**C1. Wave 5 as read,** corrected for `release-tools.md` of Dec 2 00:44; no row is integrated.

| Place in the plan | Plan, section | Name taken | If it changes |
|---|---|---|---|
| 3.4 step 1; U7 | `release-tools.md` 3.1 | `prepare`'s arguments, three writes, refusals R1 to R6 | The step; `xr::prepare` |
| 3.4 step 2, `## What holds` | 3.3; 2 (the hunk in `plugin-release.md`) | The eight job ids; push to `main` and `develop`; the modes `full`, `finish`, `none`; `skip_e2e`, `untested`'s summary line; an empty `CLAUDE_MP_PAT` warns and skips | The list; `DL.RELEASE_JOBS`; `xr::jobs` |
| 3.4 `## Secrets` | 3.3, 2 | The two names; warn and skip | The item's last clause |
| 3.5; `xr::notes`, `first_release` | 3.1, 3.2, D6, 1.3 | `notes`' cut; 1.3 gives this unit the `## 1.0.0` heading; R3 refuses only "neither heading"; P1 is asked, not read there | `CH`'s heading |
| 3.2's closing sentence; `WAITS` | 2, 3.5, D1 | The four paths; `tests/design/` | The row; the sentence |
| 3.4 step 1 | `origin-proof.md` 3.5 (Dec 2 00:16) | `prepare` alone writes the tested version | One clause |

**C2. Facts 1 and 4, in full.** 1. `python3 -B tools/check.py nonsense`: `usage: check.py [static
| e2e-smoke]`, exit 2; with `e2e-smoke` at the base: "... is not built ... Nothing was run.", exit
2 (`lint-close` 3.2 replaces that path). 4. With the base's interpreter: `SL.mention_problems`
passes `vsdd doctor`, `vsdd release`, a `gh secret set` line and `vsdd-factory--v<version>`, and
names `vsdd frobnicate`; the workflows read `ANTHROPIC_API_KEY` alone. A draft of `next/CLAUDE.md`
as 3.1: 44 lines, 2.1 KB.

**C3. Left out, and to whom** (the row taken out of 1.3). `P/README.md` is `docs-user`'s;
`tf::ties` holds its install lines to those of `next/README.md` meanwhile.
