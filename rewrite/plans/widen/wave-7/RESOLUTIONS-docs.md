# Resolutions: wave 7, the Documents group

What was decided on `REVIEW-docs.md` and written into `docs-user.md`. The plan cites this file as
`RS`: section 1 has one line a finding; section 2 holds the readings R1 to R10, which the plan cites
by number and which bind the builder as the plan does; section 3 is what the closes and the
orchestrating session must carry. Only the plan and this file could be written here, so `ORDER.md`,
`paths.txt`, the plans of the other groups and of wave 6, `../SHARED-FILES.md`, the launch notes and
`rewrite/tools/` are corrected from section 3. Abbreviations as in the plan (`GR`, `CK`, `SL`, `DL`,
`RL`, `RF`, `SU`, `TP`, `DOC`, `REF`, `OD`, `DS`, `RP`, `O7`); `RT` = `RESOLUTIONS-teamproof.md` here.

Read for it: the trunk commit `df1669a3` with `git show` (the code of every name below was opened
there); `../wave-6/{lint-close,docs-contrib}.md` and `../wave-6/REVIEW-tree.md` (no resolutions file
of wave 6 stood); `../wave-5/release-tools.md` with its group's `RESOLUTIONS-proof.md`;
`../wave-4/origin-refusals.md`; `proof-team.md` with `RT`; `RESOLUTIONS-proofs.md`. The plan is
27,961 bytes. To keep it under 28 KB with fourteen findings worked in, three passages that were in
the plan moved here whole and are cited from where they stood: R8 (the recipe, from 3.6), R9 (what
each hand-written page is written from, its fixed sentences, the bullet `DS` gains) and R10 (the
facts about tools, with their figures).

## 1. The findings

| Id | State | What was done |
|---|---|---|
| WG7-docs-1 | fixed | `proof-team` 3.6, the provider's form, stands: after step 5 of `SU`, a `text` fence holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`. Plan, 4 Seams: `DOC/team.md` under `## Turning it on` holds one `text` fence with that line and no `toml` block; `X/test_proof_team__docs_user.py` asserts the two fences equal and skips only while `SU` has no `text` fence with a line starting `vsdd config set team.`, naming `proof-team` 3.6. `RT` (WG7-teamproof-10) words the promise identically and names this cross test as `docs-user`'s. Carried: the promise in `O7` 6 (3.2) |
| WG7-docs-2 | fixed | The end state is in the plan's section 2: `[L-DOC].open == ""` once both units have landed, in either order; each unit removes its own clause and the `; ` that joins it, and from `[L-DOC].what` its own words. The hunk in `L/test_lint_close_done.py` is dropped. Carried to wave 6's close: R2 (b), (c), which its own review asks as WG6-tree-8 |
| WG7-docs-3 | needs-a-person | The plan no longer offers two branches: it takes the first as R1 and makes it a condition of P1's cut (2 Generated, 5.5 (2), 8). The four changes are the orchestrating session's, in files this step may not write: 3.1 |
| WG7-docs-4 | fixed | `dp::links` skips only while `SL` has no `link_targets`, naming `lint-close` 3.1, and fails on a dead link once the name stands (plan 1.3, EARLY CUT; R2 (a), (e)). No second reader is written. Carried to wave 6's close: R2 (a), which its own review asks as WG6-tree-7; refused, the fallback of R2 (d) |
| WG7-docs-5 | fixed | `dp::references` calls `RL.reference_problems(paths, roster)` with a roster built from `GR.agents`, `GR.skills` and `GR.workflows` of the real plugin (plan 4, 5.4; R7). `names_on_disk` is gone from 3.2: nothing needed it |
| WG7-docs-6 | fixed | 3.4 covers the whole function: missing, exit 1 (drift) and any other code (`cannot measure: tools/gen_reference.py exited <n>`). The stub that exits 2 is `dr::exit_2`, in the unit's own file and not in `lint`'s class, so no further hunk in a closed file. Section 8: the generator lands ruff-clean, `tools/` being in `RUFF_SCOPE` and `RUFF_KNOWN` gaining no row |
| WG7-docs-7 | fixed | The second form: the walk starts at each value of the root's `properties`; `SCHEMA_KEYWORDS` holds the nine, `ROOT_ANNOTATIONS` the root's three, and a root key outside both tuples is exit 2 (3.2, 5.1, `gp::keywords_tie`; R10 (3)). 3.3: `## Top level` first, for a root leaf (`schema`); `## [[<section>]]` for an array of objects (`component`, `reference`, `repo` at the base) |
| WG7-docs-8 | fixed | R7: every design read of a test through `CK.design_path`; the codes' words from `RF.CODES` and `RF.WORDINGS`; `dp::origin_plain` refuses `set(RF.STATE_CODES) - set(RF.ALL_CODES)`, a path and a digest |
| WG7-docs-9 | fixed | R6: the copy, run as a child, for a source that is a file; `render`'s keywords for a source read in process. `check` and `write` take the same four keywords (3.2) |
| WG7-docs-10 | fixed | R4 has the lines of `paths.txt`; the plan's section 2 names each hunk and takes none without its line. `L/test_lint_close_done.py` is out. Carried: the close writes `paths.txt` from R4 and corrects the fence's glob in `O7` 1 |
| WG7-docs-11 | fixed | With one change to the proposed form, R3: without `TP` the withheld state, whole; with `TP` the withheld or the turned state, never a half; P3 adds `dp::team_page`, which pins the turned state. The proposed two-way test would redden the trunk from the commit that writes `TP` until P3 lands. The test reads the unit's own pages, the six generated ones and `P/README.md`, not `migrating-from-rc.md` |
| WG7-docs-12 | fixed | R5 is the table; the plan's section 8 makes a differing result a light round on this unit. `proof-green.md`, `proof-brown.md` and `RESOLUTIONS-proofs.md` name no page. Carried: the close copies R5 into `O7` (3.2) |
| WG7-docs-13 | fixed | EARLY CUT, the row of `docs-contrib`: the skip only while `L/docs_contrib_lint.py` is no file, a missing name an error; `dp::skeleton` calls `DL.heading_problems` once `DL` stands |
| WG7-docs-14 | fixed | 3.5's fixed sentences and `dp::origin_limit` hold `OD`'s one sentence for `configuration.md`; R9 (c) has it whole |

## 2. The readings

### R1. The reference pages after every sync (WG7-docs-3)

From the commit that holds `GR`, `check.py static` fails on any tree whose sources changed and whose
pages did not: `_run_gen_reference` no longer skips. `lint-close` part A sorts `RULES`, and `rules.md`
follows that order; every fix round and close-out batch that touches an agent's or a skill's
frontmatter, a `meta`, a rule row, a command, an option or the configuration schema changes a page.
So, before P1 is cut:

- (a) `rewrite/tools/unit.sh::build_generated` runs `uv run --no-sync python tools/gen_reference.py`
  after `tools/build.py`, while `next/tools/gen_reference.py` is a file; a failure dies as
  `build.py`'s does.
- (b) `rewrite/tools/resolve_generated.py` takes `next/docs/reference/*.md` as wholly generated: the
  trunk's copy, and the generator writes it again. `WHOLLY_GENERATED` is tested with `path in` today;
  a pattern needs `fnmatch.fnmatch` there, which the module imports.
- (c) The row "Generated text" of `../SHARED-FILES.md` gains "the six pages of
  `next/docs/reference/`, by `tools/gen_reference.py`".
- (d) The bullets "Every unit" that hold from then on gain: "a unit that changes an agent's or a
  skill's frontmatter, a workflow's `meta`, a rule row, a command, an option or the configuration
  schema runs `uv run --no-sync python tools/gen_reference.py` from `next` and commits the pages".

The second branch (P1 waits for wave 6's builders) is not taken: it leaves every later fix round
exposed. P1 does not wait for wave 6.

### R2. What `docs-user` takes of `lint-close`, and what wave 6's close writes (WG7-docs-2, -4, -10)

- (a) `lint-close` part A, 3.1, gains: "`SL.link_targets(text) -> list[str]` is `_link_targets`'
  reading, public" (the move it makes for `inline_spans`; callers by `grep`; a case in its T5). Its
  review asks the same as WG6-tree-7.
- (b) Its T18, `done::open_cells`, reads: "every `open` cell is empty; L-DOC's may hold only its
  gen_reference clause, and only while `tools/gen_reference.py` is no file". Then neither unit
  edits the other's test. As T18 stands ("empty but L-DOC's") `docs-user`'s hunk does not break it.
- (c) Part B removes clause (c) from `[L-DOC].open`, with the `; ` that joins it to another clause if
  one stands, and "-- with COMPLETE" from `[L-DOC].what`. It does not set the cell to a fixed text:
  WG6-tree-8's first bullet, taken literally, would write the gen_reference clause back when P1 has
  landed first. `docs-user` removes the gen_reference clause the same way and ", once the file
  exists". End state in either order: `open == ""`; `what` without both phrases.
- (d) If (a) is refused: `docs-user` asks one hunk in `SL`, `link_targets = _link_targets` with its
  docstring, and nothing else there. No second reader in either case.
- (e) `dp::links`, once the name stands: for each target of `SL.link_targets(text)` of a page that
  has no URI scheme and does not start with `#`, the path before any `#`, resolved against the
  page's folder, exists. Until then the skip names `lint-close` 3.1.
- (f) The docstring of `TestCommandShape` in `L/test_lint_check_cmd.py` is edited by both units cut
  from `df1669a3`: `docs-user` takes "the SKIP line" out, `lint-close` A deletes
  `test_e2e_smoke_is_refused_loudly`. Whichever lands second merges the docstring by hand at its
  sync. `rules.md` after `lint-close` A's sort is written again by R1 (a).

### R3. Team use, withheld and turned (WG7-docs-11; plan D4)

The tokens: `[team]`, `team.enabled`, `team.min_plugin`. The pages read: the seven of the plan's 3.5,
`DOC/team.md` when it stands, the six of `REF`, `P/README.md`. No other unit's page is read
(`DOC/migrating-from-rc.md`, the root documents).

- **Withheld, whole:** `GR.WITHHELD == ("team",)`; no `DOC/team.md`; no token in any page read.
- **Turned, whole:** `GR.WITHHELD == ()`; `DOC/team.md` stands with `## Turning it on`; the map of
  `next/README.md` has its line; a token stands in `DOC/team.md` and `REF/configuration-keys.md`
  only.

| `TP` | The tree | `dp::team_withheld` | `dp::team_page` (from P3) |
|---|---|---|---|
| No file | Withheld | Passes | - |
| No file | Turned, or a half | Fails: team use is named before M5 has passed | Fails |
| A file | Withheld | Passes: P3 has not landed | Fails |
| A file | Turned | Passes | Passes |
| A file | A half (`WITHHELD == ()` with no page; the page with `("team",)`; a token in a page of 3.5) | Fails | Fails |

The rule is one pure function in `dp`, worked on these five rows with made states, then applied to
the tree. `TP` is the orchestrating session's (`proof-team.md` 2: one line, the commit M5 passed
on); the passage of `SU` turns on the same file (`RT` 2.4, 4).

### R4. The lines of `paths.txt` (WG7-docs-10)

```
*          any   next/docs/reference/*.md
docs-user  own   next/tools/gen_reference.py
docs-user  own   next/tests/unit/test_gen_reference_*.py
docs-user  own   next/tests/unit/docs_user_breaks.json
docs-user  own   next/tests/lint/test_docs_user_*.py
docs-user  own   next/tests/cross/test_proof_team__docs_user.py
docs-user  own   next/docs/{getting-started,concepts,running-the-pipeline,configuration,observability,troubleshooting,architecture,team}.md
docs-user  own   next/plugins/vsdd-factory/README.md
docs-user  hunk  next/tools/check.py
docs-user  hunk  next/tests/lint/test_lint_check_cmd.py
docs-user  hunk  next/tests/lint/checks.toml
docs-user  hunk  next/README.md
docs-user  hunk  rewrite/spec/packaging/{reference-pages,documentation}.md
docs-user  hunk  rewrite/spec/tables/lint-checks.toml
```

Never `next/tests/lint/test_docs_*.py`, the fence's glob in `O7` 1: it matches `docs-contrib`'s
`test_docs_contrib_files.py`. The hunks: in `check.py`, `_run_gen_reference` whole, its docstring and
both branches (the fence names the SKIP branch alone); in `test_lint_check_cmd.py`, the one test and
the words "the SKIP line" of the class docstring; in `checks.toml`, `[L-DOC].open`; in
`next/README.md`, the map's line for `docs/team.md` (P3; `docs-contrib`'s DC-F1); in
`lint-checks.toml`, `[L-DOC].what`. `P/README.md` is the fence's, whole. No line in
`L/test_lint_close_done.py`. `next/tests/team/PASSED` is the orchestrating session's (`RT` 4, item 2).

### R5. Passages that rest on a run (WG7-docs-12)

A run whose result differs from the passage reopens it as a light round on `docs-user`, before the
cutover.

| Passage | Rests on | The run that settles it |
|---|---|---|
| `getting-started.md`: "Set up a project", "The session briefing" | What a typed `/vsdd-factory:setup` asks and writes; the briefing's lines | `proof-brown`'s rehearsal R1 (`setup` typed for real) and E4's runs that type `setup`: 1, 2 and 4 (its section 8; `RT` 2.4. The review's "1 and 3" was `O7`'s draft) |
| `running-the-pipeline.md`: "Where a run stops", "Resuming", "Driving" | One driven session over two workflows, with a pause, a typed decision and the resume | `proof-green`'s leg R2, probe P10-3 |
| `running-the-pipeline.md`: "On a schedule" (P2) | R8's line | Ruling 9's run, after `wf-maintain` closes (platform item 25) |
| `team.md`: "Turning it on" (P3) | The passage's offer and line | `proof-team`'s leg S: `setup` typed on the passage's commit |
| `troubleshooting.md`: "uv is missing", "The plugin did not load" | No run of this wave | - |

### R6. How the generator's tests reach each source (WG7-docs-9)

`render` takes its rules, commands and defaults from the modules imported with the generator,
whatever plugin it is given, and the generator finds its tree as `<next>/plugins/vsdd-factory`
beside `<next>/tools/`; `SL.plugin_tree` lays a tree out at `<tmp>/plugin`. So there are two routes.

- **A source that is a file** (an agent, a skill, a script, the schema). For a reader or `render`:
  `SL.plugin_tree(tmp_path, files)`, given as `plugin` (`gp`). For the command: **the copy**, which
  is `next/plugins/vsdd-factory` copied to `<tmp>/next/plugins/vsdd-factory` (no `__pycache__`) and
  `GR` copied to `<tmp>/next/tools/gen_reference.py`; a first child run writes its six pages; then
  the test changes one file and runs `[sys.executable, "-B", "<tmp>/next/tools/gen_reference.py",
  "--check"]`. `gc::drift_each_source` (agent, skill, script, key), `::hand_edit`, `::stray`,
  `::missing`, `::bytes`, `::not_a_file` and `::remedy` run there. An unchanged copy may be shared
  by a module fixture; a test that changes it has its own.
- **A source read in process** (a rule, a command, an option, a default): `render(rules=...)`,
  `render(commands=...)`, `render(defaults=...)` in the test process, compared page by page with
  `render()`: the one page differs, the other five are equal. `check(<copy>, rules=...)` names
  `rules.md` alone. `check` and `write` pass the four keywords on to `render` and add no other.
- `gc::kill`: `write(<copy>)` in process, `os.replace` made to raise after the third call by
  `monkeypatch`; then `check(<copy>)` and `write(<copy>)` again.
- `gc::remedy`: the test asserts the printed line (`run: uv run --no-sync python
  tools/gen_reference.py`) and runs what follows `python` in the copy, with `sys.executable` and
  `-B`: no test depends on where `uv` is installed.

### R7. The homes the page tests read (WG7-docs-5, -8)

- **A design file** is read in a test through `CK.design_path("<dir>/<file>")` alone, `CK` being
  `tools/check.py` loaded by path once in the test module, as `L/test_lint_homes.py` loads it. The
  argument is a literal; `<dir>` is one that `release-tools`' `MANIFEST.toml` lists (`tables`,
  `schemas`, `commands`, `topics`, `packaging`, `workflows`); nothing takes `.parent` of the result;
  no test holds a `rewrite/spec` path (`../wave-5/release-tools.md` 3.5, `ds::static`,
  `x3::readers`). This unit's one design read is `packaging/script-origin-docs.md`, for R9 (c).
- **The codes** are `RF.ALL_CODES`. Their `told` and `do` are `RF.CODES[code]` and, for
  `not_shipped`, `RF.WORDINGS` (`../wave-4/origin-refusals.md` 3.1); the table of the design is not
  read for them. `dp::origin_headings`: under `## Refused runs` of `troubleshooting.md` one
  `### origin/<code>` for each code, none more.
- **`dp::origin_plain`:** no entry holds a state that is no code, `set(RF.STATE_CODES) -
  set(RF.ALL_CODES)` (`several_ties`, `no_launch_record`, `launch_conflict`, `no_saved_copy`,
  `sources_differ` in the design's table), a path or a digest, the last two as the header of
  `tables/script-origin-codes.toml` measures them for the message: a slash outside `origin/<code>`,
  a command and a document's path; sixteen or more hexadecimal characters in a row. The codes that
  are state names too stand in the headings (eight of the base's eleven `[code.*]` rows; the
  review's "seven" and "ten" are each one short, and no test pins either number).
- **`dp::references`:** `RL.reference_problems(paths, roster)` with `roster = {"agents": ...,
  "skills": ..., "workflows": ...}`, each the names `GR.agents`, `GR.skills` and `GR.workflows` give
  for the real plugin. `SL.mention_problems` passes over a span that starts `vsdd-factory:`, and
  `SL.inline_spans` is private at the base. The gate is the tree, not `L/roster.toml`.

### R8. The recipe (P2; moved from the plan's 3.6)

Under `## On a schedule` of `running-the-pipeline.md`: this wrapper in a fenced `sh` block, then a
cron line and a launchd property list that both run it; `discover` has the same wrapper.

```sh
#!/bin/sh
cd "<project>" || exit 1
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 exec claude -p "/vsdd-factory:maintain" --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep"
```

The page names what the line rests on: the project's settings (sandbox off, the auto-allow scope),
the ceiling variable (platform item 47), session records kept (no `--no-session-persistence`;
`workflow_manifest.SKIP_VARIABLE` unset). `dx` runs the wrapper under `sh` with a stand-in `claude`
first on `PATH` and sees: the run in the project; `-p` and the command; `Workflow` allowed; the
ceiling variable `0`; `SKIP_VARIABLE` unset. The line is the candidate of the plan's question 1:
the run of ruling 9 says what a scheduled run needs, and the recipe lands with the line that run
used.

### R9. The hand-written pages (moved from the plan's 2 and 3.5; WG7-docs-14)

- **(a) What each is written from:** the pages its bullet of `DS` links; `OD`; the shipped file a
  sentence describes; and, for `getting-started.md`, the roster's `[platform]`, `SU`,
  `SP/packaging/sandbox-needs.md`; for `concepts.md`, `SP/README.md`; for
  `running-the-pipeline.md`, `SP/workflows/*.md`, `SP/topics/{human-stops,resume}.md`; for
  `configuration.md`, `plugin.json`'s `userConfig`, D38; for `troubleshooting.md`,
  `SP/commands/{explain,import}.md`; for `architecture.md`, `rewrite/BLUEPRINT.md`; for `team.md`,
  `SP/config/team.md`, `SP/topics/team-use.md`.
- **(b) The bullet `DS` gains:** "`docs/team.md` — for a team. Turning team use on, what is shared
  and what belongs to one clone, claims and handing work over. Written when the team proof has
  passed ([[packaging:proof-team]], [[config:team]])."
- **(c) The fixed sentences.** "Delivery mode", for `local`: the two branches "are guarded by the
  rule merge-guard only, which cannot see git run by a script, make or an interpreter", the words
  `checks_delivery.mode` answers in local mode (`dp::d38` takes them from that call); for `pr`: the
  answers `protected`, `not protected`, `unmeasured` and what each asks of the person. "What no
  setting changes": `OD`'s one point for this page, "No setting relaxes this rule, and the two
  emergency switches stop the factory and do not open it"; `OD`'s limit, the quoted paragraph under
  "The limit, in these words or plainer", whole; and "judged shipped" wherever a page says what a
  run was (`dp::origin_limit` reads `OD` through R7 and holds all three). "Your own workflows":
  the first four points of `OD`'s section for `running-the-pipeline.md` (`dp::own_workflows`).

### R10. Facts about tools (moved from the plan's 4; WG7-docs-7)

Each was run in a `mktemp -d` directory or read from the base with `-B`. (1), (2) and (4) are the
planner's; the review confirmed (2)'s kinds on 76 commands; (3) was walked again here on
`git show df1669a3:next/plugins/vsdd-factory/schemas/config.schema.json`.

1. Formatted help is not stable: one parser's usage took four lines under `COLUMNS=30` and one under
   `COLUMNS=200` (Python 3.11.7); its `_actions` were the same. So `cli.md` is built from each
   action's fields (D1).
2. `dispatch.commands()` imported in 4.2 s under load; its actions are `_StoreAction`,
   `_StoreTrueAction` and `_AppendAction` only, the three kinds of 5.1; 33 of 140 carry no help;
   none holds `%(`.
3. `SCHEMA_KEYWORDS`, the nine keywords the schema uses below the root's `properties`, and no
   other: `additionalProperties`, `enum`, `items`, `maximum`, `minLength`, `minimum`, `properties`,
   `required`, `type`. The root's own keys are `$schema`, `$id`, `description` (`ROOT_ANNOTATIONS`,
   read and passed over) and `type`, `properties`, `additionalProperties`, `required`. Its
   properties are `schema`, an integer, twenty-three objects and three arrays of objects
   (`component`, `reference`, `repo`).
4. The grammar of 5.4 read the `meta` of the four shipped scripts and of eight in worktrees.

## 3. What is carried

**What became of each item at the wave's close** (`RESOLUTIONS.md`). 3.1: R1 (a) to (c) are made
(`rewrite/tools/unit.sh`, `resolve_generated.py`, `../SHARED-FILES.md`), and (d) is a bullet of
this wave's `LAUNCH-NOTES.md`, "Every unit". 3.2: item 1 is `paths.txt`, with R4's lines written a
path a line and a key a part (the brace globs of R4 match nothing in the tool that reads them: the
block above is kept as it was asked, and `paths.txt` holds); item 2 is `ORDER.md` 6, row 1, whose
cross test now skips only while `TP` is absent; item 3 is in `ORDER.md`, THE ORDER OF THE RUNS;
item 4: the three parts are units, `docs-user-{1,2,3}`, each with its plan (`docs-user.md` has the
map), and part 1 is cut at once from the stack's top `df1669a3`, which is not the trunk until the
stack lands; item 5: `RESOLUTIONS.md` 3. Where this file says "the plan", it means those three.

**3.1 The orchestrating session, before P1 is cut (WG7-docs-3):** R1 (a) to (d). Until they are
made, P1 is not cut: the first sync after it would be red in the static tier.

**3.2 This wave's close.**
1. `paths.txt` from R4; in `O7` 1 the fence's `T/lint/test_docs_*.py` becomes
   `T/lint/test_docs_user_*.py`, and "the SKIP branch of `CK::_run_gen_reference`" becomes the
   function whole.
2. `O7` 6, the one need inside the wave, in `RT`'s words (its section 4, item 4): "`proof-team` 3.6:
   after step 5 of `SU`, a `text` fence holding the one line `vsdd config set team.enabled true`; no
   `[team]` in `SU`; consumer `docs-user` P3; cross test `X/test_proof_team__docs_user.py`. Both turn
   on `tests/team/PASSED`, one line, the commit M5 passed on, written by the orchestrating session."
   `proof-team.md` 4 (Seams) holds the promise and the cross test's skip in the same words since its
   integration; "no cross test" is gone there.
3. R5's table into `O7`; the run plans of `proof-green` and `proof-brown` name it where a result is
   read.
4. The cuts: P1 at once from the trunk once 3.1 is made; P2 when the builders of wave 6 are done;
   P3 when `TP` stands, with or after `proof-team`'s part 3. Whether the three parts become units of
   their own is the close's ruling; R4's lines hold for all three.
5. The AS READ rows that were not integrated when this was written: `../wave-6/lint-close.md` and
   `../wave-6/docs-contrib.md`. Wave 5's three groups were, and the names taken of them stand
   (`next/docs/migrating-from-rc.md`, `design_path`, `/vsdd-factory:release`, `:multi`, `vsdd claim
   release`, `TESTED_THROUGH`).

**3.3 Wave 6's close, or the integration of its tree group:** R2 (a), (b), (c) into
`lint-close.md`; (f) into its order file. `docs-contrib.md` keeps `DL.count_problems(texts)`,
`staging_problems(texts)` and `heading_problems(texts, headings)` under those names: a rename is an
error in `docs-user`'s tests, not a skip.

**3.4 Open, for a probe:** the plan's question 1, what a scheduled `claude -p
"/vsdd-factory:maintain"` needs to run to its end (platform item 25). Ruling 9's run answers it.
