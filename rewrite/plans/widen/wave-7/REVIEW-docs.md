# Wave 7, group Documents: seam review

One plan: `docs-user.md` (package D2), in three parts (P1 the generator and the pages that name only
what stands at the base; P2 what names a unit still to be built; P3 the team page after M5). Read
with it: `../SHARED-FILES.md`, `../ORDER.md` 4 and 6, `ORDER.md` here (sections 1, 2, 3; the row
"Documents"), the planning launch `../launch/plan-wave7-docs.json` (its rulings 7 to 9), the plans it
takes promises from (`../wave-6/{lint-close,docs-contrib}.md`, `../wave-4/origin-refusals.md`,
`../wave-5/release-tools.md`) and the plan it meets in this wave (`proof-team.md`; `proof-green.md`
and `proof-brown.md` name no page). `paths.txt` of this wave does not exist yet. The code is the
trunk commit `df1669a32b9c`, read with `git show` and, for the facts below, run from a `git archive`
copy of `next/` in a scratch directory.

**Verdict.** P1 and P2 fit the base and the promises they cite, with the gaps below closed before the
cut. P3 does not fit `proof-team`: the two plans give the team line in two different forms, and the
cross test that should catch it would skip for ever (WG7-docs-1). Three majors are seams with
wave 6 and with every unit that lands after P1: who empties L-DOC's `open` cell (2), what keeps the
generated pages current after every later sync (3), and the link check that skips with no promise
behind it (4).

## What was checked against the base, and holds

- `CK::_run_gen_reference` and `_static` are as 1.2 says; the step reads `NEXT` at call time, so the
  rewritten test can monkeypatch `CK.NEXT`. The test that asserts the generator absent is
  `test_lint_check_cmd.py:234`; it is the only other reader of the SKIP line in `next/`.
- `dispatch.Command` has `words`, `summary`, `configure`, `needs`, `raw`, `output`;
  `dispatch.main(["--help"], stdout=...)` writes `vsdd <command> [--json] [--wait <seconds>]` first;
  `--json` and `--wait` are added by `main`, not by `configure`, so D1 and the usage line are right.
  76 commands at the base; their actions are `_StoreAction`, `_StoreTrueAction` and `_AppendAction`
  only; no summary, option help or rule summary holds `team`, `[team]`, `%(` or a count in G-COUNT's
  form; nor does any agent or skill frontmatter value.
- `RuleEntry` has `id`, `on`, `kind`, `fail`, `locked`, `spike_exempt`, `summary`, `tunable`;
  `model.relax_class(entry)` exists. `config.loads(text).data` exists and is built from `SPECS`
  alone: no default depends on the machine. `frontmatter.parse`, `FrontmatterError`,
  `workflow_manifest.SKIP_VARIABLE` (`CLAUDE_CODE_SKIP_PROMPT_HISTORY`) and
  `checks_delivery.mode(env)` exist; `mode` answers in local mode the very sentence 3.5 fixes
  ("guarded by the rule merge-guard only, which cannot see git run by a script, make or an
  interpreter"), and the `pr` answers `protected`, `not protected`, `unmeasured` are the branch
  lines'. ORCH-7's outcome asks exactly that of D2.
- The four shipped scripts open with `export const meta = {` and close it on a lone `}`;
  `name`, `description`, `whenToUse` and `phases` of `{ title: '...' }` items are all they hold.
- `plugin.json` has `documentationUrl`; `P/README.md` is 26 lines and 1,238 bytes.
- Platform item 47: `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` is "wait indefinitely"; the recipe's
  `--allowedTools` string is the one the probe rounds used. Item 25 is open, as the plan says.
- `ALL_CODES` (`origin-refusals.md` 3.1) is `CODES`' keys and `not_shipped`: the ten `[code.*]` rows
  of `script-origin-codes.toml`, `unjudged` included. The message's end is word for word the one the
  plan cites. `docs-contrib`'s `WAITS` row for `tools/gen_reference.py` lists exactly P1's seven
  pages and `docs/reference/`, so P1 must land all seven with the generator, as it plans.

## Findings

### WG7-docs-1 (blocker): the team line has two forms, and its cross test would never run

`docs-user` (4, Seams; the report's `needs_same_wave`) takes from `proof-team` "the fenced `toml`
block the passage of `SU` shows" and puts its copy in `DOC/team.md` under `## Turning it on`; its
cross test `X/test_proof_team__docs_user.py` "reads both and skips ... until `SU` has it".
`proof-team.md` 3.6 gives something else: after step 5 a **`text` fence holding
`vsdd config set team.enabled true`**, and its part-3 lint pins that `SU` has that one `text` line
and **no `[team]`**. It also says "Same wave: no need by code, no cross test". So the passage will
never hold a `toml` block: the cross test's skip condition never lifts (a silent pass for ever), and
the team page would show a person a `toml` block while `setup` shows a command, which
`ORDER.md` 2 ("the passage and the team page, which show a person the same line") forbids.

Resolution. `proof-team` 3.6 is the provider's form and is the right one (`config/team.md`: "`vsdd
init` writes the section with both defaults", so the person changes a value, and `config set` is
person-only). `docs-user` P3: `DOC/team.md` under `## Turning it on` holds one `text` fence whose
line is 3.6's line exactly. The cross test reads the first `text` fence after step 5 of `SU` and the
fence under that heading, and asserts they are equal; it skips only while `SU` has no `text` fence
holding a `vsdd config set team.` line, naming `proof-team` and 3.6, and fails if `SU` has one and
the page differs. The close writes the promise in `ORDER.md` 6 ("`proof-team` 3.6: the `text` fence
after step 5 of `SU`; consumer `docs-user` P3; cross test `X/test_proof_team__docs_user.py`") and
corrects `proof-team`'s "no cross test". `dp::team_withheld`, turned round in P3, allows
`team.enabled` in `DOC/team.md` alone.

### WG7-docs-2 (major): L-DOC's `open` cell and `lint-close`'s `done::open_cells` pin incompatible states

At the base the cell reads "clause (c) waits for COMPLETE (lint-close); the generated reference pages
wait for docs-user's gen_reference --check (D2's SKIP line)". `../wave-6/ORDER.md` 1.1 gives every
non-empty `open` cell, L-DOC's included, to `lint-close`; its part B empties them, and its T18
`done::open_cells` holds "every `open` cell empty but L-DOC's", with 1.3 "L-DOC's `open` cell keeps
it". `docs-user` section 2 removes "the clause on the generated reference pages and its semicolon"
and keeps "what stands before it", which is clause (c): text written against the base, which fits
only if P1 lands before part B (the early cut it proposes), and which leaves clause (c) standing
after `COMPLETE` is on if part B does not touch it. If part B lands first and has emptied clause (c),
there is no semicolon and nothing before. Either way the end state is not stated, and `docs-user`
asks to edit `L/test_lint_close_done.py`, a file of a unit cut from the same base that may not exist
when P1 is cut.

Resolution. The end state, whatever the order: `[L-DOC].open == ""` once both have landed. Wave 6's
close words T18 as "every `open` cell is empty; L-DOC's may hold only its gen_reference clause, and
only while `tools/gen_reference.py` is no file", so neither unit edits the other's test and
`docs-user` drops its hunk in `test_lint_close_done.py`. `lint-close` part B removes clause (c) and
its semicolon; `docs-user` removes the gen_reference clause; whichever lands second leaves `""`.
`docs-user`'s section 2 sentence becomes "the gen_reference clause goes, with the `; ` that joins
it to another clause if one stands". The same order-free wording for `tables/lint-checks.toml`'s
L-DOC `what`, where `lint-close` B removes "-- with COMPLETE" and `docs-user` ", once the file
exists".

### WG7-docs-3 (major): from P1's landing every later source change fails the static tier, and nothing regenerates the pages

The plan raises this as its question 2; it must be ruled before P1 is cut, because without a ruling
the first sync after P1 goes red. `rewrite/tools/unit.sh::build_generated` runs `tools/build.py`
alone; `resolve_generated.py` knows `hooks.json` and the workflow manifest as wholly generated; the
"Generated text" row of `../SHARED-FILES.md` does not list `docs/reference/`. Concretely:
`lint-close` part A sorts `RULES` into `tables/rules.toml`'s order, and `rules.md` follows the table
order, but its plan says "Generated. None changes"; every fix round of waves 3 to 6, every close-out
batch that touches a command, an option, a meta block, a frontmatter value, a rule row or a config
key, and any fix round a proof opens on the proofs' commit, changes a page. Their builders do not
know the generator, and `unit.sh check` runs `check.py static`, which then fails on a drift they
did not cause.

Resolution (the first of the plan's two branches; holding P1 until wave 6's builders are done still
leaves every later fix round exposed). Before P1 is cut, the orchestrating session: (a) makes
`build_generated` run `tools/gen_reference.py` after `tools/build.py`, skipping it only while the
file is absent; (b) adds `next/docs/reference/*.md` to `resolve_generated.py`'s wholly generated
paths (it holds a list of exact paths today: a pattern needs `fnmatch` there, which it imports);
(c) adds the six pages to the "Generated text" row of `../SHARED-FILES.md`; (d) adds to the
"Every unit" bullets of the launch notes: "a unit that changes an agent or skill frontmatter, a
workflow's `meta`, a rule row, a command, an option or the configuration schema runs
`uv run --no-sync python tools/gen_reference.py` and commits the pages". `docs-user`'s plan then
cites the ruling instead of offering two branches.

### WG7-docs-4 (major): the link check of W4 skips with no promise behind it

W4 ("every relative link of a page is on the tree") is held by `dp::links` alone, which skips until
`lint-close` provides a public `SL.link_targets(text) -> list[str]`. `../wave-6/lint-close.md` 3.1
makes `SL.inline_spans` public and offers no link reader; nothing promises one. The base has the
reader, private: `SL._link_targets(text)` and `SL._relative_link_problems(md_path, text, label)`,
which is exactly W4's check for a file. As planned, a broken link in a user page passes the static
tier until someone notices the skip.

Resolution. Wave 6's close adds to `lint-close` part A's 3.1 "`SL.link_targets(text) ->
list[str]` is `_link_targets`' reading, public" (the same move as `inline_spans`, one name, its
callers by `grep`). `dp::links` skips only while `SL` has no `link_targets`, naming `lint-close` and
that row of 3.1, and fails on a page with a dead link once it has. If the close refuses, `docs-user`
takes a named hunk in `SL` that adds the one public name over `_link_targets`; no second reader in
either case.

### WG7-docs-5 (minor): no reader is named for `/vsdd-factory:<name>` on a page

`dp::references` holds that every `/vsdd-factory:<name>` of a page is on disk, through
`GR.names_on_disk`. The plan names `SL.mention_problems` for mentions, but that function skips every
span that starts `vsdd-factory:` (its docstring says so), and at the base `SL.inline_spans` is still
private (`lint-close` part A makes it public). "Through `SL`'s readers alone" leaves the builder no
reader to call at P1.

Resolution. Name `RL.reference_problems(paths, roster)` of `T/lint/test_roster_lint.py` (at the
base; a regular expression over the raw text, the reading L-XREF already uses), called with
`{"agents": ..., "skills": ..., "workflows": ...}` built from `GR.agents`, `GR.skills` and
`GR.workflows` of the real plugin, so the gate is the tree and not the roster (D7).

### WG7-docs-6 (minor): an exit 2 of the generator is reported as drift

`_run_gen_reference` prints "FAIL gen_reference: the generated reference pages have drifted" for any
non-zero exit, so a source the generator cannot read (exit 2, `cannot read <source>: <why>`) is
told as drift, and the step's remedy then misleads. The plan keeps "the other paths" as they are.
It fails, so nothing passes silently; but `check.py`'s own rule (D3 of `lint`) is that a step that
cannot measure says `FAIL <step>: cannot measure: <why>`.

Resolution. The hunk of 3.4 also covers the non-zero branch: exit 1 keeps the drift line, any other
code prints `FAIL gen_reference: cannot measure: tools/gen_reference.py exited <n>` after the
child's lines. A case in `test_gen_reference_absent_cannot_measure`'s class with a stub script
under the monkeypatched `CK.NEXT` that exits 2. Also state in the plan that `tools/` is in
`RUFF_SCOPE` and `RUFF_KNOWN` has no row for the new file (and is emptied by `lint-close`): the
generator lands ruff-clean, or the static tier fails at its ruff step.

### WG7-docs-7 (minor): the schema's keyword set in fact (3) is incomplete

Fact (3) says the configuration schema uses nine keywords "and no other". The root also holds
`$schema`, `$id` and `description` (once each). A keyword walk from the root with
`SCHEMA_KEYWORDS` built from fact (3) exits 2 on the real tree. The root's one leaf, `schema`, is no
`[<section>]` either, and 3.3 does not say where it goes.

Resolution. `SCHEMA_KEYWORDS` holds the twelve, or the walk starts at each `properties` value and
the root's three annotations are named as read and ignored; `gp::keywords_tie` holds whichever is
chosen. 3.3 gains a line for top-level leaves (a first table "Top level" holding `schema`).

### WG7-docs-8 (minor): the tests read the design without `design_path`, and one reading would fail every entry

`release-tools` (`../wave-5/release-tools.md` 1.1, 3.5, `ds::static`, `x3::readers`) makes every test
that reads `rewrite/spec` read through `design_path`, and runs every such test in a tree laid out as
after cutover X3, `rewrite/` removed. `docs-user` names spec files as homes of facts its tests hold
(the codes' words in `SP/tables/script-origin-codes.toml`; `OD`'s fixed sentences and its limit) and
says nothing of `design_path`: a literal `rewrite/spec` path in `dp` fails `release-tools`' guard and
stops measuring after X3. Separately, `dp::origin_plain` asserts "no entry holds a state's name";
seven codes are also state names (`main_session`, `platform_unrecognised`, `direct_dispatch`,
`resumed_elsewhere`, `no_reference`, `not_shipped`, `unreadable`), so read literally every
heading fails it.

Resolution. Every spec read in a test is `CK.design_path("<dir>/<file>")` with a directory of the
manifest (`tables`, `packaging`, `topics` are listed); the codes' `told` and `do` come from
`RF.CODES`, the code's one home, not from the table. `dp::origin_plain` refuses a state name that is
not also a code (`several_ties`, `no_launch_record`, `launch_conflict`, `no_saved_copy`,
`sources_differ`, computed as `[state.*]` names minus `ALL_CODES`), a path and a digest.

### WG7-docs-9 (minor): the generator's tests cannot drive every source through `check(next_dir)`

`render(plugin, *, rules, commands, schema, defaults)` takes `rules`, `commands` and `defaults` from
the modules imported at the generator's own import, whatever `plugin` is, and `check(next_dir)` has no
such keywords. `SL.plugin_tree` lays a tree out at `<tmp>/plugin`, while the generator finds its tree
as `<next>/plugins/vsdd-factory` beside `<next>/tools/`. So `gc::drift_each_source` ("an agent, skill,
script, rule, command, option, key in turn"), `gc::stray`, `::missing` and `::kill` cannot be built as
written on a `plugin_tree`, and an in-process `check(scratch)` would mix the scratch plugin's agents
with the real tree's rules.

Resolution. Say the route: the file sources (agents, skills, scripts, schema) through a copy of
`next/plugins/vsdd-factory` laid out under `<tmp>/next/` with a copy of the generator in
`<tmp>/next/tools/`, run as a child; the in-process sources (rules, commands, options, defaults)
through `render`'s keywords, compared against the pages of an unchanged render. `check` and `write`
gain the same four keywords, passed to `render`.

### WG7-docs-10 (minor): hunks outside the fence that `paths.txt` must name

The fence (`ORDER.md` 1) gives `docs-user` the SKIP branch, one test function, one cell, one spec
phrase, `DOC` but the migration page, `P/README.md` and the globs `T/lint/test_docs_*.py`,
`U/test_gen_reference*.py`. The plan also changes: the docstring of `_run_gen_reference`; the class
docstring of `TestCommandShape` in `L/test_lint_check_cmd.py`, which `lint-close` part A also touches
when it deletes `test_e2e_smoke_is_refused_loudly` (both cut from `df1669a3`: the second to land
merges that docstring by hand); `U/docs_user_breaks.json`; `X/test_proof_team__docs_user.py`; the
map's line for `docs/team.md` in `next/README.md` (P3; `docs-contrib`'s DC-F1 already hands it over).
The glob `T/lint/test_docs_*.py` also matches `docs-contrib`'s `test_docs_contrib_files.py`.

Resolution. `paths.txt`: `own` `T/lint/test_docs_user_*.py`, never `test_docs_*.py`; a hunk line
each for the two docstrings, the map line, the breaks table and the cross test.
`L/test_lint_close_done.py` drops out if WG7-docs-2 is ruled as proposed.

### WG7-docs-11 (minor): "M5 has passed" has two homes, and the withheld test reads another unit's page

`proof-team`'s `l:not_yet` keys team use on `tests/team/PASSED`, the orchestrating session's file of
one line. `docs-user` keys its P3 on build order alone: `dp::team_withheld` holds
`WITHHELD == ("team",)` and no `[team]` under `DOC`, and P3 "turns it round". Also "every file under
`DOC`" includes `DOC/migrating-from-rc.md`, which is `release-tools'`, so a sentence there would
fail `docs-user`'s test.

Resolution. `dp::team_withheld` reads `tests/team/PASSED`: absent, it asserts `WITHHELD == ("team",)`,
no `DOC/team.md` and none of the three tokens in `docs-user`'s own pages, the six generated pages and
`P/README.md`; present, it asserts `WITHHELD == ()`, `DOC/team.md` there and the map's line. The
passage and the page then turn on the same fact.

### WG7-docs-12 (minor): no proof plan names the pages its result can reopen

`ORDER.md` 2 ("Across the groups") names a page of `DOC` that a proof's result changes
(`running-the-pipeline.md`, `getting-started.md`, `troubleshooting.md`). `docs-user` makes such a
change "a light round"; `proof-green.md` and `proof-brown.md` name no page and no passage, so
nothing says when that round is due.

Resolution. The close writes one table in `ORDER.md`: each passage that rests on a proof's run and
the run that settles it (e.g. "Set up a project" and "The session briefing" of `getting-started.md`
on E4's typed `setup`, runs 1 and 3; "Where a run stops", "Resuming" and "Driving" of
`running-the-pipeline.md` on E3's P10-3 rehearsal; "The plugin did not load" and "uv is missing" of
`troubleshooting.md` on neither). A run whose result differs from the passage reopens that passage
as a light round on `docs-user`, before the cutover.

### WG7-docs-13 (minor): the `docs-contrib` helpers skip too widely, and one is not reused

`dp::counts` and `::staging` "import `DL` in the test and skip, naming it". If the skip also covers a
missing attribute, a rename in `docs-contrib`'s review switches R2 off without a word. `DL` also
offers `heading_problems(texts, headings)` (in order, others may stand between), which is
`dp::skeleton`'s rule.

Resolution. Skip only while `T/lint/docs_contrib_lint.py` is no file; a missing name is an error.
`dp::skeleton` calls `DL.heading_problems` once `DL` stands (one home), its own reading until then.

### WG7-docs-14 (minor): `OD`'s one point for `configuration.md` is not among the fixed sentences

`script-origin-docs.md` asks one thing of `docs/configuration.md`: "No setting relaxes this rule, and
the two emergency switches stop the factory and do not open it". 3.5's fixed sentences under
"What no setting changes" are `OD`'s limit and "judged shipped"; `dp::origin_limit` holds those.

Resolution. Add that sentence to 3.5's fixed sentences of "What no setting changes" and to
`dp::origin_limit`.

## Building the group

The group is one unit in three parts. It writes no file that `proof-team`, `proof-green` or
`proof-brown` writes: those take `tests/team/`, `tests/e2e/` (their check files, the leg table, the
tier), `SU`, `T/lint/test_skills_control_files.py`, `SP/skills/setup.md` and `SP/config/team.md`;
`docs-user` takes `tools/gen_reference.py`, `next/docs/` but the migration page, `P/README.md`, its
own test files and the named hunks of WG7-docs-10.

**At the same time.** P1 and P2 beside the three proofs. P1 beside wave 6's `lint-close` part A and
`docs-contrib`, all three cut from `df1669a3`, once WG7-docs-2 and -3 are ruled: their only overlaps
are the class docstring of `TestCommandShape` and the page `rules.md`, which the ruled
`build_generated` regenerates.

**In order.**
1. The orchestrating session rules question 2 (WG7-docs-3) before P1 is cut.
2. P1, then P2, then P3.
3. P2 after the builders of `wf-spike-discover`, `wf-maintain` and the other workflow units whose
   commands it names, `origin-refusals`, `origin-report`, `rules-bash`, `release-tools`, `wf-release`
   and `hub-run`. The recipe's real run comes after `wf-maintain` closes (ruling 9), and the recipe
   lands with the line that run used.
4. P3 after M5 has passed (`tests/team/PASSED`) and with or after `proof-team` part 3, the passage.
   The cross test first runs on the tree that holds both.
5. Whichever of P1 and `lint-close` part B lands second leaves `[L-DOC].open` empty (WG7-docs-2).
