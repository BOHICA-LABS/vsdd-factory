# Seam review of wave 6, group Tree close

Units: `docs-contrib` (package D3) and `lint-close` (package B6). I read both plans in `wave-6/` in
full. Beside them I read `../SHARED-FILES.md`, `../ORDER.md` sections 1, 2 and 6, and `ORDER.md` in
this directory in full (the fence of section 1, tables 1.1 and 1.2, the planning-groups row for Tree
close, and section 3). `wave-6/paths.txt` is not written yet. So "inside another unit's lines" is
judged against the fence of `ORDER.md` section 1, table 1.2, and `wave-3/paths.txt` and
`wave-4/paths.txt`.

For the seams with other groups and other waves I read:
- of wave 5, `release-tools.md` sections 1 to 3, 5 and 6 (the file of Dec 2 00:44, three minutes
  newer than the one `docs-contrib` read), and `team-records.md` section 2;
- of wave 4, `e2e-smoke.md` 1.3, 3.1 and 6, and `origin-refusals.md` sections 2, 3.4 and 6;
- of wave 3, the rows of `paths.txt` for `rules-bash`, `survey-build`, `flags-plan` and
  `fix-git-forms`;
- of wave 7, `docs-user.md` sections 1.3, 2, 4 and 6 (what it takes of both units here);
- of wave 6, `hand-commits.md` section 2 (its "No line of `UL` changes").

I read the code at the trunk commit `df1669a3` (`git show df1669a3:<path>`):
- `tools/check.py`: `SKELETON_DIRS`, `MANIFEST_DESCRIPTION`, `RUFF_KNOWN`, `_run_gen_reference`,
  `_static`, `main` and the module docstring;
- `tools/build.py`: the marker guard at the end of `build`, `_mapping_problems`, `is_reviewer`;
- `T/lint/shipped_lint.py`: the header, `COMPLETE`, `_load_check_module`, `command_names*`,
  `_inline_spans`, `mention_problems`, `dead_word_problems`, `changelog_problems`,
  `_has_version_heading`, `version_tagged`;
- `T/lint/test_roster_lint.py` (`reference_problems`, `absence_problems`, the skip),
  `T/lint/test_ci_workflow.py` (its names), `T/lint/test_lint_tree.py` (the changelog tests),
  `T/lint/test_lint_check_cmd.py` (the command tests), `T/lint/test_lint_homes.py`,
  `T/lint/checks.toml`, `T/lint/roster.toml` (`[platform]`, `[skills]`), `T/lint/dead-words.toml`;
- `H/registry.py` between its markers, `R/step_results.py::_store`, `R/script_origin.py`,
  `H/caller.py::write_marker`, `H/emit.py` (how a block leaves), `S/gate_evidence.py::evidence`,
  `S/unit_outcome.py::failed_runs`, the import line of `S/artifacts.py`, `C/dispatch.py`
  (`COMMAND_PACKAGES`);
- the five placeholders `next/{CLAUDE,CONTRIBUTING,README,RELEASING,CHANGELOG}.md`,
  `P/README.md`, `P/.claude-plugin/plugin.json`, `next/.github/workflows/{ci,e2e}.yml`;
- of the spec, `packaging/{repo-claude-md,check-command,documentation,plugin-release,repo-layout}.md`,
  `packages/D3.md`, the L-DOC row of `tables/lint-checks.toml`, the order of `tables/rules.toml`, the
  frame paragraphs of `topics/skill-file.md`.

I checked that every path the five documents will name, as `docs-contrib` section 3 lists them,
exists at the base or is in a row of `WAITS`. All of them do. I also checked that every name each
plan takes of the base exists in the form it quotes.

I read the ledger entries of `lint-close`'s triage (`rewrite/findings/triage/widen-wave6.json`):
`LINT-F1`, `LINT-F3`, `WR-lint-15`, `fix-lint-C2-1`, `S5B-agents-3`, `L2-catchup-fix-3`, `L2-b6-1`,
`L2-c2-b6-fix-1`, `widen-agents-support-r3-C2-1`, `WR-ci-8`, `WR-ci-12` and `PR8-6`. `docs-contrib`
has no entry.

## Verdict

The two plans fit each other. They write no file in common. Each takes of the other only what the
other names:
- `lint-close` takes the line `## 1.0.0` of `next/CHANGELOG.md`;
- `docs-contrib` takes the usage line of `tools/check.py` and the lint that keeps the rule rows in
  order.

The one order inside the group is sound, and both plans state it: `docs-contrib` lands before
`lint-close` part B, which turns on clause (c) of L-DOC.

Five majors, no blocker:
- **Inside the group** (WG6-tree-1): the exit codes and steps of `tools/check.py` that
  `CONTRIBUTING.md` is to copy from `check-command.md` are the ones ES-1 changes, and no test holds
  them.
- **Across waves, `docs-contrib`** (WG6-tree-2): the first release depends on `release-tools`
  answering `already` for the bare `## 1.0.0`. The current `release-tools.md` does not say so, and
  the decision `docs-contrib` cites there (D10) no longer exists.
- **Across waves, `lint-close`** (WG6-tree-3): part A is to be cut "at once", but it changes a
  statement that `origin-refusals` is changing now, and statements in functions that `team-records`,
  `survey-build` and `flags-plan` change.
- **Inside `lint-close`** (WG6-tree-4, WG6-tree-5):
  - its check on who reads the origin verdict does not read the form the code uses,
    `getattr(ctx, "origin", None)`;
  - two CI-lint findings are recorded `fixed` with changes that do not resolve them.

Minors: WG6-tree-6 to WG6-tree-15.

## Findings

### Majors

**WG6-tree-1 (major; `docs-contrib`, `lint-close`). `CONTRIBUTING.md` would state the exit codes and
static steps of `tools/check.py` from before ES-1, and no test holds them.**

`docs-contrib` 3.2 writes `## The check command` as "`CC`'s three forms, what each runs, its exit
codes", `CC` being `check-command.md`. At the base that page says three things that `lint-close`
changes:
- "Exit 0: all passed; 1: a failure; 2: usage, or a tier not built."
- Ruff "tolerates what `RUFF_KNOWN` lists". Part A empties `RUFF_KNOWN`, and `lint-close` asks for
  that sentence to go.
- The static tier prints `SKIP gen_reference: tools/gen_reference.py is not built (package D2)`.

`lint-close` 3.2 makes `check.py e2e-smoke` a real tier with four exits:
- 0 passed;
- 1 failed, or any other code;
- 2 for usage, the runner absent, or the runner refusing;
- 130 interrupted.

It asks for the sentence of `CC` to change to "or the smoke runner absent or refusing" (its hunk;
LC-4 if not granted).

Copied as `CC` stands, `CONTRIBUTING.md` would say "a tier not built". That breaks `docs-contrib`'s
own D4 ("No document carries a sentence saying something is not built"). It would also miss the 130
exit and keep the `RUFF_KNOWN` tolerance after part A has removed it.

`docs-contrib`'s tests cannot see any of this. `tf::check_words` reads only the usage line, and
`tf::build` only the exit of `build.py --check`. This is the ES-1 item of the group's row in
`ORDER.md` section 2.

*Resolution.*
- `docs-contrib` 3.2 gives the text of `## The check command` from `lint-close` 3.2 and from `CC` as
  `lint-close`'s hunk leaves it:
  - the e2e-smoke tier: 0 passed, 1 failed, 2 usage or the runner absent or refusing, 130
    interrupted;
  - the static tier: the registry, ruff with no tolerance, the lint suite, `gen_reference --check`
    (named, with no "not built");
  - no word for `RUFF_KNOWN`.
- `lint-close` exposes the exit table of 3.2 as a constant of `CK` (for example
  `SMOKE_EXITS = {0: "passed", 1: "failed", 2: "refused", 130: "interrupted"}`, which `_smoke` uses).
  `docs-contrib` adds `tf::check_exits`, which holds each exit code named in `CONTRIBUTING.md`'s
  section to that constant and to `main`'s usage exit.
- `lint-close` also changes the module docstring of `CK` ("2 on a usage error or a tier that is not
  built").
- If the close does not grant the `CC` hunk, LC-4 names `CONTRIBUTING.md` beside `CC`.

**WG6-tree-2 (major; `docs-contrib`, with `release-tools` of wave 5). The first release runs
`prepare 1.0.0` over a bare `## 1.0.0`. The current `release-tools` plan does not say that this
answers `already`, and one reading of it refuses it.**

`docs-contrib` makes three statements that rest on `prepare 1.0.0` accepting the changelog as
written:
- 3.5 writes `next/CHANGELOG.md` with one heading, `## 1.0.0`, and no `## [Unreleased]` (D7);
- 4.2 says "a `## <v>` there: `already`", citing `RT` 3.1, 3.2 and D10;
- `xr::first_release` asserts that `prepare 1.0.0` gives `files.changelog` `already`.

`release-tools.md` as it stands (Dec 2 00:44) has decisions D1 to D6 and no D10. Its 3.1 refuses
with R1 a version "not above the newest released heading, or below `plugin.json`'s". Its D6 gives
the cases this way:
- "Released `1.0.0` ... with `## 1.0.1` there: `already` ... `1.0.0`, `0.9.9`: R1";
- the first release is "`1.0.0`, nothing released, one entry: written". That changelog is
  `## [Unreleased]` with an entry and no `## 1.0.0`.

`docs-contrib`'s changelog matches no case of D6. If "released" means "has a `## x.y.z` heading",
R1 refuses `prepare 1.0.0`, and every file stays `unchanged`. `TESTED_THROUGH` is then never
written, and the first run of `release.yml` fails at `tested`, unless someone sets `skip_e2e`.

`release-tools`' way out, an `[Unreleased]` changelog until `prepare`, is closed by this group:
- with `COMPLETE` on (`lint-close` part B, before the release), clause (c) of L-DOC requires that
  the untagged manifest version `1.0.0` has its heading;
- `T/lint/test_lint_tree.py::test_the_live_changelog_holds_the_manifest_version` then fails on a
  changelog without `## 1.0.0`.

So the bare heading must stand before the release, and `prepare` must accept it.

*Resolution.*
- The planning close fixes, in `release-tools` 3.1 (or in `wave-5/ORDER.md`), the case: a `## <v>`
  heading for an untagged `v` answers `files.changelog: already`, judged before R1. R1 then compares
  with the newest heading other than `v`, or with the tagged versions.
- `rl::changelog` gains `docs-contrib`'s case: one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag.
  It gives `prepared`, `changelog` `already`, and `TESTED_THROUGH` written.
- `docs-contrib` 4.2 and the table WAVE 5 AS READ cite 3.1 and D6 in place of D10, and are
  corrected again when the integrated plan stands.

**WG6-tree-3 (major; `lint-close`). Part A is planned to be cut at once from `df1669a3`, but its
seven statements stand in files and functions that open units change, one of them the same
statement.**

`lint-close` says "Part A needs no unit that is open" and names no order for its section 2 table.
Against `wave-3/paths.txt`, `wave-4/paths.txt` and the plans of wave 5:

| `lint-close`'s change | The other unit's change | Unit, state |
|---|---|---|
| `R/step_results.py::_store`: `stored = step_store.store_step(` loses `stored =` | The same call gains `origin=getattr(ctx, "origin", None)` (`origin-refusals.md` section 2, row (c)); its holder `TH/test_step_results.py::call` also changes | `origin-refusals` (4), being built |
| `S/unit_outcome.py::failed_runs`: `from .cycles import closure_read` deleted | `failed_runs` gains a first statement, `if ST.travels(root): return ST.next_count(...)` | `team-records` (5), not cut |
| `S/gate_evidence.py::evidence`: `from .store import git` deleted | `evidence` gains a statement after `records = _evidence_records(...)` | `team-records` (5) |
| `S/decisions.py`: an `f` dropped | `team-records` owns `S/decisions.py` this wave ("Extended, own") | `team-records` (5) |
| `S/unit_outcome.py` (the file) | `_decision`: the `VERDICT_ROWS` constant and a `merge` branch | `survey-build` (3), in fix rounds |
| `S/artifacts.py`: the import line and `_item_ids` | A hunk in the file | `flags-plan` (3), not cut |
| `H/registry.py`: the rows sorted | `rules-bash` adds two rows "before `# <<< rules`"; sorted rows put them between `merge-guard` and `spike-bounds` | `rules-bash` (3), in rounds |

The story-path rule (`wave-3/ORDER.md` 1, which `ORDER.md` here keeps) has two parts:
- no statement is changed by two units;
- where two units change one file, the second is cut After the first.

The first row breaks the first part outright. Rows 2 to 6 need the order written. The last row
makes the landing of `rules-bash` fail `order::live` if part A is below it.

*Resolution.*
- Row 1, either way:
  - part A is cut After `origin-refusals`, and the close rules the binding drop as a change on
    `origin-refusals`' statement;
  - or `origin-refusals`' fixer drops `stored =` in its own change of that call, and `lint-close`'s
    row for `step_results.py` (and its `RUFF_KNOWN` row) goes to that unit.
- Rows 2 to 6: the close writes the order in `paths.txt` and in `ORDER.md` 1.2, and `lint-close`'s
  EARLY CUT table gains these units:
  - part A is first in these files;
  - `team-records`, `survey-build` and `flags-plan` are cut After it and sync onto it;
  - or part A is cut After each.
- Last row: `rules-bash`' row in `wave-3/paths.txt` is corrected to "at its place in
  `tables/rules.toml`".
- The holders of section 2's table are measured on the tree where both changes stand.

**WG6-tree-4 (major; `lint-close`). The check of who reads the origin verdict does not read the
form the code uses. Once `origin-refusals` lands it finds no reader, and it passes.**

D5 and 3.1: `SL.verdict_reader_problems` holds that "any other rule whose source matches
`\bctx\.origin\b` stands below `script-origin`". The code reads the verdict another way:
- `H/caller.py:248` reads `origin = getattr(ctx, "origin", None)`;
- `origin-refusals` writes `origin=getattr(ctx, "origin", None)` in `R/step_results.py::_store`, and
  `_origin_refusal` reads `getattr(ctx, ...)` (its 3.4).

So the pattern matches no reader that is built or planned. The only source it matches at the base
is `R/script_origin.py:127`, `ctx.origin = _origin.judge(...)`: the writer, which the check would
have to leave out by name.

A rule placed above `script-origin` that reads the verdict in the codebase's idiom passes in
silence. This is the failure OV-4 exists to catch. T3's fixture ("a fixture rule reading
`ctx.origin` above the row") tests only the form nobody writes. Its break ("the pattern made never
to match") cannot tell the difference, because on the live tree the pattern already matches
nothing.

*Resolution.*
- The pattern is `\bctx\.origin\b|getattr\(\s*ctx\s*,\s*["']origin["']`, with `script-origin`
  excluded by id.
- `order::readers` gains a live clause: once `R/step_results.py` holds the `getattr` form, the set of
  readers found includes `step-results`, else `cannot measure:`.
- T3's fixture is written in the `getattr` form.
- 5.4 states the remaining limit: a reader through a helper module, or under another name.

**WG6-tree-5 (major; `lint-close`). `WR-ci-8` and `WR-ci-12` are recorded `fixed` with changes that
do not resolve them.**

Section 6 says "Outcome `fixed` unless said".
- **`WR-ci-8`:** `ci::collect` "runs each pytest call of `ci.yml` with `--collect-only -q`". The
  ledger entry is about context around the pytest line that changes what it collects:
  - (1) a `cd tests/unit` before it;
  - (2) `working-directory:` on the step;
  - (3), (4) `PYTEST_ADDOPTS` in the step's or the job's `env`;
  - (5) `if: false`;
  - (6) an `exit 0` before the line;
  - (7) a subdirectory run by a second job.

  Running the parsed pytest line alone, outside its step, sees none of (1) to (6). Only (7) is met.
- **`WR-ci-12`:** only part (4) is planned, `shape_problems(doc)` first in `general_problems`. Not
  planned:
  - (1) G3 taking `evil@<40 hex>`;
  - (2) G5 not reading workflow-level `env`;
  - (3) G7's inverted message;
  - (5) the ruff findings in `test_ci_workflow.py` and `test_ci_validate.py`;
  - (6) `ROSTER_PATH` defined three times.

*Resolution.*
- `WR-ci-8`: take the ledger's own resolution. `pytest_calls` refuses as unreadable a pytest line
  that is not the whole run text of its step, or whose step carries `working-directory`, `if` or
  `env`; `general_problems` refuses `PYTEST_ADDOPTS` anywhere. Keep `ci::collect` for part (7) and
  for coverage. T13 gains one case per part, each with its break.
- `WR-ci-12`: plan parts 1, 2, 3, 5 and 6 as the entry gives them, or record them
  `left-for-builder` with an owner. Neither entry is marked `fixed` on part (4) alone.

### Minors

**WG6-tree-6 (minor; `lint-close`, `docs-contrib`). RT-F3 is handed to B6, and B6's unit does not
take it.**

`release-tools` writes RT-F3 for package B6: `SL.version_tagged` lists the tag `v<version>`, and the
tag is `vsdd-factory--v<version>`. `docs-contrib` section 6 hands it on ("not planned again ... for
B6"). `lint-close` is B6, and its plan does not name it.

With `COMPLETE` on, clause (c) then treats every version as untagged, the released one included.
Today that is harmless, because the heading stays. But L-DOC's "if `plugin.json`'s version has no
tag yet" is not measured.

*Resolution.* `lint-close` part B takes RT-F3: `version_tagged` lists `vsdd-factory--v<version>`
(the name of `release-tools`' `tag_name`), and a test with a scratch tag holds it. Or the plan
records RT-F3 `left-for-builder` with its owner.

**WG6-tree-7 (minor; `lint-close`, with `docs-user` of wave 7). The public link reader that
`docs-user` asks of `lint-close` is not answered.**

`docs-user` 1.3 and its open question 3 ask "`lint-close`'s planner" for
`SL.link_targets(text) -> list[str]`. Its `dp::links` skips until that function exists, and it
writes no second reader. `lint-close` makes `_inline_spans` public as `inline_spans` (D6, 3.3) but
not `_link_targets`.

After `lint-close` closes, `T/lint/shipped_lint.py` has no owner. So the skip would stand unless the
close of wave 7 grants a hunk.

*Resolution.* `lint-close` part A also makes `_link_targets` public as `link_targets` (callers by
`grep`), lists it under 3.3 and "New shared names", and adds one case to T5.

**WG6-tree-8 (minor; `lint-close`, with `docs-user` and `flags-duties`). The `open` cells after
part B are not stated, and `done::open_cells` exempts L-DOC by id.**

`lint-close` empties the cells of L-HOOK, L-METHOD and L-PY in part A. For part B it says only
"`L/checks.toml`" and, in T18, "every `open` cell empty but L-DOC's". Three cells are left
uncertain:
- **L-DOC.** Its cell today reads "clause (c) waits for COMPLETE (lint-close); the generated
  reference pages wait for ...". `docs-user` section 6 plans to delete "the clause on the generated
  reference pages and its semicolon", and says "what stands before it stays". That is the clause (c)
  text, which part B makes stale.
- **L-TEMPLATE.** Its cell is a pointer to `tests/unit/test_catalogue_templates.py`, not a waiting
  half.
- **L-FLAG.** `flags-duties` adds this row this wave. If it carries a non-empty `open`, T18 fails.

*Resolution.*
- Part B sets L-DOC's cell to exactly "the generated reference pages wait for docs-user's
  gen_reference --check (D2's SKIP line)", and `docs-user`'s hunk empties it.
- `done::open_cells` exempts L-DOC only while `tools/gen_reference.py` is absent, so the exemption
  ends by itself and `docs-user` needs no hunk in a `lint-close` file.
- L-TEMPLATE's pointer moves into the file's header comment.
- The close tells `flags-duties` to leave L-FLAG's `open` empty, or T18 exempts it by the same
  mechanism.

**WG6-tree-9 (minor; `docs-contrib`). A row of `WAITS` ends only when its marker file appears. A
marker that never lands under that name waives the row's paths in silence, through cutover.**

D4: "a missing path passes only while its row's marker file is absent". Row 1 belongs to
`release-tools`, of wave 5. That unit is on the tree before `lint-close` part B, so the switch can
end the row for certain. Row 2 belongs to `docs-user`, which changes
`CK._run_gen_reference` so that an absent generator cannot measure. That makes the marker mandatory
from its landing.

*Resolution.*
- `path_problems` ignores row 1 when `COMPLETE` is true, and `tf::waits` adds that case.
- DL's docstring says that row 2 ends with `docs-user`'s change of `_run_gen_reference`.

**WG6-tree-10 (minor; `docs-contrib`). The rule of `CONTRIBUTING.md`'s `## Changelog` does not fit
the changelog the unit writes.**

3.2 says two things: an entry goes under `## [Unreleased]`, "added when absent"; and "`tools/release.py
prepare` alone writes a version's heading". `docs-contrib` itself writes `## 1.0.0` by hand.

Suppose a later unit or the close-out follows that rule before 1.0.0 is tagged. It adds
`## [Unreleased]` above `## 1.0.0`. Then `prepare 1.0.0` answers `already` (WG6-tree-2) and moves
nothing. The entry is left out of `notes 1.0.0`, and it stays above the released heading.

*Resolution.* `## Changelog` says that the `1.0.0` heading is the one exception: until the tag
`vsdd-factory--v1.0.0` exists, an entry goes under `## 1.0.0` itself.

**WG6-tree-11 (minor; `docs-contrib`). Three clauses of `RELEASING.md` do not match `release-tools`
3.3.**

- **The trigger.** "`release.yml` runs on every push to the integration branch". 3.3 runs it on push
  to `main` and to `develop`.
- **The `check` job.** "The tag ... exists: the run ends in seconds". 3.3 has three modes. In `full`
  there is no tag. In `finish` the tag is at `HEAD`, and `release` and `marketplace` publish what is
  missing. Only `none` stops.
- **What holds.** `## What holds` takes "`PR`'s properties". At the base, `PR` says that a missing
  `CLAUDE_MP_PAT` "fails the `marketplace` job". `release-tools`' spec hunk rewrites that to "warns
  and skips", which is what `## Secrets` says.

*Resolution.* 3.4 names the two branches, states the three modes, and takes the property in
`release-tools`' rewritten form. `docs-contrib`'s correction once the integrated plan stands covers
these clauses.

**WG6-tree-12 (minor; `docs-contrib`). The grammars of the job list and of the secrets list read
any list item that begins with a backticked span, and the only live test of them skips until the
meeting.**

G-JOBS reads "the items of `## The procedure` that begin with a backticked id". G-SECRET reads, in
`RELEASING.md`, "the items of `## Secrets` that begin with a backticked name". So a list item that
starts with a backticked command would be read as an id:
- step 1's `prepare` line, if it is written as an item, would be read as a job id;
- U8's `gh secret set` line, if it is written as an item, would be read as a secret.

`xr::jobs` and `xr::secrets` (with `both=True`) are the only tests that hold the two lists against
`release.yml`. Both skip until `release-tools` stands. So such a slip shows first at the meeting.

*Resolution.*
- A job id is a whole backticked span of `[a-z][a-z0-9-]*`. A secret name is one of
  `[A-Z][A-Z0-9_]*`.
- `tf` holds `job_names(RELEASING.md)` equal to the eight ids of `RT` 3.3, as a constant, until
  `release.yml` stands.

**WG6-tree-13 (minor; `lint-close`). The definition of the additive list goes stale as well as the
row of the hook rule rows.**

`lint-close` gives the close one sentence for the row of `../SHARED-FILES.md`. The paragraph "The
additive list" defines the list as files in which "order carries no meaning, but for that one row of
the hook registry". After part A, order carries meaning for every row. D4 itself says a sync that
keeps both sides' rows may leave one out of place. `ORDER.md` 1.2, last row, asks the close to say
whether the registry leaves `../additive-files.txt`.

*Resolution.* The close rewrites that paragraph with the row: the registry stays on the list, a
sync may misplace a row, and `order::live` prints the move. Or it takes the registry off the list.

**WG6-tree-14 (minor; `docs-contrib`, `lint-close`). Two files of `docs-contrib` under `T/lint/` are
not `test_<x>.py`.**

The two files are `T/lint/docs_contrib_lint.py`, whose names `docs-user` imports as shared names,
and `T/lint/docs_contrib_breaks.json`.

`../SHARED-FILES.md` (the row of `test_roster_lint.py`) allows another unit's lint as "its own
`T/lint/test_<x>.py`". The fence of `ORDER.md` 1 gives `lint-close` all of `T/lint/` "but ... a lint
file another unit of this wave adds".

*Resolution.* `paths.txt` gives `docs-contrib` `own` lines for both files. The close says that a
helper module and a breaks table of a unit's lint count as "a lint file" of that unit. `lint-close`
treats neither as its own.

**WG6-tree-15 (minor; `docs-contrib`). `section` and `heading_problems` are shared names that read a
`## ` line inside a fence as a heading. The limit is unstated.**

D6 reads no Markdown. `section(text, heading)` cuts at the next line that begins `## `. A fenced
example in `CONTRIBUTING.md`'s `## Changelog`, such as a sample `## [Unreleased]`, would end the
section there.

`docs-user` takes `DL.section` among the new shared names. A user page with a fenced Markdown or
changelog sample would meet the same cut.

*Resolution.* DL's docstring and DC-OPEN-1 state the limit. Or `section` skips fenced blocks by the
fence rule of `SL` (a run of three or more backticks or tildes, closed by a run as long), with one
case in `tf`.

## What was checked and holds

- **Names `docs-contrib` takes of the base.** Each exists in the form 4.1 quotes:
  - `CK.main(argv=None, *, tiers=None)`, `CK.SKELETON_DIRS`, `CK.MANIFEST_DESCRIPTION`;
  - `SL.NEXT`, `SL.COMPLETE`, `SL.plugin_tree`, `SL.changelog_problems(text, version, tagged,
    complete)`, `SL.mention_problems`, `SL.command_names(complete)`, `SL.dead_words()`,
    `SL.dead_word_problems`;
  - `RL.reference_problems(paths, roster)`, `CIW.load_ci(path=None)`;
  - `vsdd.rules.secrets.token_format`.

  `lint-close` changes none of their signatures. Its changed promises (3.3) are `_inline_spans`
  (private), `AF._tools_expected`, the order `vsdd rules` prints, and `check.py e2e-smoke`.
- **The usage line `usage: check.py [static | e2e-smoke]`.** Three tests of
  `T/lint/test_lint_check_cmd.py` pin it at the base, and `lint-close` keeps them. Only the
  `e2e-smoke` branch changes. So `tf::check_words` holds after ES-1.
- **The switch.** `SL.COMPLETE = _check.COMPLETE` (`lint-close` D2) keeps the name that
  `docs-contrib`'s `tf::names_live` and four lint files of the base read. `tf::changelog` passes
  `True` itself, so it measures clause (c) before part B.
- **Clause (c) against the changelog.** `changelog_problems("## 1.0.0 ...", "1.0.0", False, True)`
  is empty: `_has_version_heading` reads `1.0.0` from the bare heading, and `plugin.json`'s version
  is `1.0.0`. So part B turns clause (c) on with no failure once `docs-contrib` has landed, which
  both plans require.
- **The marker.** `tools/build.py`'s guard scans `.md` and `.json` under `next/` for
  `// >>> stamped:prelude` and `// <<< stamped:prelude`. So D1 (the skeleton's sentence names
  `stamped:prelude` alone) and B11's JSON escapes are needed, and they suffice.
- **The secrets.** At the base the workflows read `ANTHROPIC_API_KEY` alone (`e2e.yml`).
  `release-tools` 3.3 adds `CLAUDE_MP_PAT`. `tf::secrets`, one-way, passes before and after;
  `xr::secrets` holds both ways once both stand.
- **The documents against the four spec pages.**
  - `documentation.md`: `README.md` under 150 lines; no counts; `CONTRIBUTING.md`'s five "adding"
    sections and four layers.
  - `repo-claude-md.md`: the skeleton, the one page D3 changes.
  - `plugin-release.md`: the procedure, as `release-tools` changes it.
  - `repo-layout.md`: the paths.

  They fit, but for WG6-tree-1, -10 and -11. The statements of `CLAUDE.md` checked against the
  code: a hook blocks with exit 2 and its reason on stderr (`H/emit.py` exits 10, and the launcher
  maps it to 2); `cmd_<family>[_<x>].py` modules in the four packages of
  `C/dispatch.COMMAND_PACKAGES`.
- **Files.**
  - The two units' files are disjoint, in `next/` and in `rewrite/spec/`:
    - `docs-contrib`: `packaging/repo-claude-md.md`;
    - `lint-close`: `tables/lint-checks.toml`, `packaging/tests-lint.md`, `tables/methods.toml`,
      and asked, `packaging/check-command.md` and `topics/skill-file.md`.
  - Neither writes inside the fence's closed list.
  - `lint-close`'s four asked hunks are named as asks, none taken without the close.
- **The sort.**
  - `tables/rules.toml` puts `decisions` directly above `script-origin`, and `script-origin`
    directly above `step-results`, so the sort keeps D36-2's pair.
  - `fix-git-forms`' hunk in `H/registry.py` is on the base (commit `0f3d0288c`).
  - `CONTRIBUTING.md`'s `## Adding a rule` ("where the lint that keeps the rows in order says")
    matches `lint-close`'s message and the sentence it gives `../SHARED-FILES.md`.
- **ES-1 and the runner.** `check.py e2e-smoke` starts `tests/e2e/smoke/run.py` with no argument,
  which runs every probe (`e2e-smoke.md` 3.1). The runner's exits 0, 1, 2 and 130 are the four
  that `lint-close` 3.2 maps.
- **Cross tests.**
  - `X/test_release_tools__docs_contrib.py` and `X/test_e2e_smoke__lint_close.py` follow the
    naming rule, each the consumer's.
  - The needs between the two units of this group need no cross test. `lint-close` part B is After
    `docs-contrib`. What `docs-contrib` takes of `lint-close` is code on the base, measured live by
    `tf` on the merged tree.

## Which units can be built at once, and which in order

The two units share no file:

| `docs-contrib` only | `lint-close` only |
|---|---|
| `next/{CLAUDE,CONTRIBUTING,README,RELEASING,CHANGELOG}.md` | `H/registry.py` (rows), `R/step_results.py`, `S/{artifacts,decisions,gate_evidence,unit_outcome}.py` |
| `T/lint/docs_contrib_lint.py`, `test_docs_contrib_files.py`, `docs_contrib_breaks.json` | `tools/{check,build}.py`, `T/lint/shipped_lint.py`, `test_roster_lint.py`, `test_agent_files.py`, the six `UL`, the other lint tests it names, `T/lint/checks.toml` |
| `X/test_release_tools__docs_contrib.py` | `T/lint/test_lint_close_*.py`, `lint_close_breaks.json`, `X/test_e2e_smoke__lint_close.py`; asked: `X/test_schemas__agents_architect.py`, `TH/cases/ordinary-commands.toml` |
| `SP/packaging/repo-claude-md.md` | `SP/tables/{lint-checks,methods}.toml`, `SP/packaging/tests-lint.md`; asked: `SP/packaging/check-command.md`, `SP/topics/skill-file.md` |

**At once:** `docs-contrib`, and `lint-close` part A (the proposed `lint-first`). `docs-contrib`'s
live tests read `SL`'s readers. Part A rewrites their insides but no name, so a sync of either onto
the other re-runs `tf` and needs no edit. Part A's own cut waits on WG6-tree-3, not on
`docs-contrib`.

**In order:**
- `docs-contrib` lands before `lint-close` part B. Part B turns `COMPLETE` on, and clause (c) of
  L-DOC then needs `## 1.0.0` in `next/CHANGELOG.md`. Kept as one unit, `lint-close` is cut at
  part B's point, After `docs-contrib`.
- `lint-close` part A comes after `origin-refusals` (the same statement of
  `R/step_results.py::_store`), unless that unit drops the binding itself. It is ordered by the
  close against `team-records`, `survey-build`, `flags-plan` and `rules-bash` (WG6-tree-3).
- Part B also waits for every unit of its EARLY CUT table: the workflows and commands of waves 3 to
  5, `work-claim`, `release`, and the builders of `flags-duties` and `hand-commits` done.
- `docs-contrib`'s `xr` first runs with `release-tools` (wave 5) below it, after WG6-tree-2 is
  settled in `release-tools`' plan.
