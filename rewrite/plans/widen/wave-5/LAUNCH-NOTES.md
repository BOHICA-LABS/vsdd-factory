# Wave 5: what each unit's launch notes carry

Written at the planning close of wave 5 (2026-12-02) and kept by the orchestrating session from then
on, as `../wave-4/LAUNCH-NOTES.md` is for wave 4. A unit's plan was closed before these were known; the
plan in a unit's worktree is the one its base commit holds, so a later correction reaches the unit
through its launch file (`rewrite/plans/widen/launch/widen-<key>.json`, field `notes`, committed before
the worktree is cut). Where a note and the plan differ, the note holds.

A bullet reaches a unit when its head (the text before the first colon) names the unit's key, as in
waves 2 to 4. The tool is `rewrite/tools/make_unit_args_w5.py`, which `RESOLUTIONS.md` 4 describes. Under
"Every unit", the first six bullets are this wave's; the nine after them are the bullets of
`../wave-4/LAUNCH-NOTES.md` that still hold, word for word.

## Every unit

- The wave's planning was closed on 2026-12-02 (`rewrite/plans/widen/wave-5/RESOLUTIONS.md`). Seven
  questions are the user's, each built at the default its section 5 names; until an answer is recorded
  in `rewrite/spec/decisions-later-2.md`, the default is what you build.
- `rewrite/plans/widen/wave-5/ORDER.md` holds over your plan where the two differ, and over a group
  record (`RESOLUTIONS-proof.md`, `RESOLUTIONS-records.md`, `RESOLUTIONS-hub.md`) that your plan cites:
  its section 6 gives each need inside the wave as the exact promise you code against, with the test
  that holds it; its section 8 the tree you are cut from and what is owed when you meet a unit you were
  cut without; its section 9 the texts the plans cite and what the close decided. A plan's base line
  reads the commit the unit is cut from.
- A wave 5 plan was written against the top of the stack of closed units as it stood on 2026-12-01
  (`df1669a3`) and, for every unit that was then not on it, against the promise of its plan. Your
  worktree is cut from a built tree, or a join of built trees, in which a unit below you may still be in
  review: what such a unit built in place of its promise is in the lines below that name your unit, and
  when it closes your unit is synced onto it. You edit no file of a unit below you beyond the hunks your
  lines of `rewrite/plans/widen/wave-5/paths.txt` give you; a test of yours that needs a unit you were
  cut without skips, naming the unit and the promise.
- Run your own test files while you work, and the pytest line of your checks once before you report, in
  one process, inside your turn: it is the set your unit is measured on, and you never run the whole
  suite (the orchestrating session runs the full check of the commit that lands). A file you changed
  outside your lines of `rewrite/plans/widen/wave-5/paths.txt` is named in your return as a hunk with its
  reason and left alone unless that file names it for you; the check command is `tools/check.py static`.
- Your breaks are data: the table your lines of `paths.txt` name (`<key, with underscores>_breaks.json`),
  entries `{id, file, old, new, tests, why}` (`"runner": "node"` for a test of `tests/workflows`), run
  with `python3 -B /Users/jmagady/dev2/vsdd-factory/rewrite/tools/run_breaks.py <key> <your tree's
  table>`: every break must make a test it names fail. After a hunk in a file of a unit below you, run
  that unit's table too, from your tree's copy: every break still held.
- A test that reads a design file (a table, a schema, a page of `rewrite/spec`) reads it through
  `design_path` of `tools/check.py` (after cutover `tests.design.design_path`), never by a path built
  from `rewrite/spec`, and under a directory that `next/tests/design/MANIFEST.toml` lists once
  `release-tools` is on your base (`tables`, `schemas`, `commands`, `topics`, `packaging`, `workflows`); a
  test that needs another directory adds its name to that file's `dirs`, which is additive. In a plan or
  a record of the Records group the letters `RR` mean `RESOLUTIONS-records.md`; in one of the Hub group
  they mean `state/surveys/row_release.py`: a note below spells each file's name.
- The size cap of the shipped plugin is 10 MB (10 x 1024 x 1024 bytes) since 2026-12-01, decision D42 in
  `rewrite/spec/decisions-later-2.md`, and the lint check L-SIZE passes on your base; an older sentence of
  your plan or of a note that tells of one failing check is void. A shipped file may still hold at most 256 KB.
  Give in your return the plugin's size on your tree and the bytes your unit adds.
- A queue lets a few test lines run at a time on this machine (it has sixteen cores and many units at work).
  Run the pytest line of your checks, and any pytest run of more than a few files, through it:
  `cd <your worktree>/next && python3 -B /Users/jmagady/dev2/vsdd-factory/rewrite/tools/test_slot.py -- uv run
  --no-sync python -B -m pytest -q -p no:cacheprovider <targets>`, in the background with its output in a file
  of your own, waited for inside your turn; it prints a line while it waits for a slot. With `run_breaks.py`
  it is the one tool you run from the main checkout. ONE TEST LINE A ROUND: the builder and the fixers run the
  unit's whole line, once each; a reviewer and a confirmer run the set their own step names (the unit's own
  tests and the tests of what they judge), every break and their own probes, and not the whole line again;
  the orchestrating session runs the set on the chained tree before the level counts.
- Never clean or empty a directory you did not make. Remove a scratch directory only by the exact path that your
  own `mktemp -d` call printed, one path at a time: never by a wildcard, a pattern, a loop over the temp folder or
  a search. Stop a process only by the PID your own command printed (`kill <pid>`, `pkill -P <pid>` for its
  children), never by a name or a pattern. No builder, fixer or reviewer starts a real `claude` session or the
  Workflow tool, and none copies, changes or writes under a person's Claude Code configuration.
- The real story run that rule 3 of `../ORDER.md` section 1 asks before a unit lands, and a real run of a script
  or a typed skill your unit ships, is made by the orchestrating session from the unit's worktree, not by the
  unit.
- What the building of waves 2 and 3 taught, each of which cost a fix round: a test never pins a count or a
  listing of a shipped directory or table that a later unit adds to (the shipped workflow scripts, the rows of a
  table, the names a package exports): it names the files and rows it means, or reads the tree it judges. A test
  that needs a stand-in in a registry (gates, hooks, checks) installs it with monkeypatch and pops nothing. A test
  never replaces a whole module in `sys.modules`; a cross test whose other unit is absent skips with a reason
  that names the unit and the promise, and never rests on that unit's absence. A test that reads a file a child
  process writes waits on the event, not on a sleep: this machine runs under a load average of two to four
  hundred. A pytest line never names a folder together with a file inside it. Every refusal a command prints
  names a remedy, and a test runs that remedy as a person would type it. Leave no `__pycache__` under
  `next/plugins` (python `-B`; `PYTHONDONTWRITEBYTECODE=1` for a shell probe). A structured return holds every
  field its schema names, an empty list where there is nothing.
- Once `origin-refusals` is on your base, the four rules of `rewrite/plans/widen/wave-4/ORDER.md` 1.2 hold your
  tests: caller markers only through the marker helper and the builders that call it; no module-level import of
  `vsdd.rules` in a status section, a store hook or a dispatcher path; an option added to a run command does
  nothing when it is parsed; a hook-runner test that sends a step identity adds the stand-in verdict row and the
  session keys. A test written on a base without that unit is brought to those forms, and no other, at its
  replay.
- A unit that ships a workflow script: the universal tests run over it by the `UNIVERSAL` export of its own
  scenario module. Universal test 10 holds its marker and claim assertions for a script whose run under the
  universal stubs reaches a review, and exempts one that reaches none only when its own test file
  `tests/workflows/<script>.test.mjs` names a top-level `test(` call whose literal name begins `walls`; that test
  holds for your script what test 10 holds for one it can reach. You add no line to `workflow-lib/prelude.js` and
  edit no file of the prelude's.
- Since the round `fix-no-abbrev` (on the stack below you; `ORCH-59`) vsdd reads an option by its whole name only:
  an unambiguous prefix of a long option is a usage error (exit 2, `unrecognized arguments:` and the prefix).
  Every option of every vsdd command that your code, your scripts, your methods, your stubs, your corpus entries
  and your tests write is spelled whole; a stub that answers a usage error for an abbreviated option is right.
- A unit that registers a command (a module `cmd_*.py` with `COMMANDS`) or adds an option to one: the tests that
  walk the registered commands are in your pytest line, and you run each alone before you report (`grep -rl
  'dispatch.commands()' next/tests` names them: ten files on 2026-12-01, `tests/unit/test_index_wall_markers.py`
  and `tests/unit/test_no_abbrev_cli.py` among them). Where such a test asks the unit that registers a command
  for a decision, it says where the decision is entered (the marker battery: the command is run in its scratch
  project, or named in `SKIPPED` with the reason it cannot be; a raw command: `RAW_WORDS`, after you have shown
  that it reads an option by its whole name only), and you enter it: that file is then a hunk you name in your
  return with its reason. Measured on 2026-12-01 with a stand-in command registered in a scratch copy (the round
  `fix-count-pins`): of the eleven files, ten pass unchanged and one asks for an entry, the marker battery (a row
  of `ARGUMENTS` for a command it runs, or a line of `SKIPPED` with the reason). Two levels were red on the chain
  for a day because a later level registered a command and nobody ran those files (`ORCH-66`, `ORCH-69`).

## From the planning close of wave 5

- `hub-gates` (G1, G2): your plan is `rewrite/plans/widen/wave-4/hub-gates.md`, as the planning close of
  wave 4 left it; your lines stand in `rewrite/plans/widen/wave-5/paths.txt`, and your wave's order file
  is `rewrite/plans/widen/wave-5/ORDER.md` (its 6.4 and 8) beside `rewrite/plans/widen/wave-4/ORDER.md`
  1.1, 6.1 row 5 and 9.1 to 9.4, which your plan cites. You are cut from a join of the built trees of
  `hub-state`, `release`, `flags-jobs`, `flags-plan` and `team-claims`. In your plan's section 8, "once,
  the whole suite" is void: you run your pytest line. Your breaks are data, as for every unit: the
  table `tests/unit/hub_gates_breaks.json`, its entries the last column of your section 7. Its open
  question is settled: FJ-7 and WV-7's keys
  are built by `hub-deliver`, after you, and `story deliver`, `vsdd release` and `story new-fix` at a hub
  with it; the two hub gates, `repos split` and `multi.js` by `hub-run`.
- `hub-gates`: A CORRECTION OF YOUR PLAN (1 of 3; `hub-run.md` 4, `RESOLUTIONS-hub.md` P8). The fix-story
  hunk is not yours: you add no `repo` to `fixstories.fix_units` or to a fix story's frontmatter, and you
  leave the argument of `gate_wave.py`'s failing-path call as it is. Until `hub-run` lands, a failed `gate
  wave --repo api` at a hub answers, for the group, a refusal line with `hub-state`'s M2 (`story <s> names
  no member`): that is the loud meanwhile, and `g::wave` holds a passing gate only.
- `hub-gates`: A CORRECTION OF YOUR PLAN (2 of 3; `RESOLUTIONS-hub.md` P1). The `head` of `gate release`'s
  hub path, which is the `sha` of the joined answer and the `head` you give `GR.standing(..., head=)`, is
  the hub head over EVERY member of the hub (each `[[repo]]` entry), the string `SH.head` gives for all
  of them and the one a hub-level survey holds as its `head` (`hub-state.md` 3.6): not a head over
  `GH.sites(every=True)`, which leaves out a member with no story in the cycle. `g::joined` and
  `X/test_gate_release__hub_gates.py` hold it on a hub where `web` has no story. `GH.sites` and
  `GH.joined(results, head)` keep the signatures of your 3.1.
- `hub-gates`: A CORRECTION OF YOUR PLAN (3 of 3; `RESOLUTIONS-hub.md` P5). `GH.joined(results, head)`
  stays as your 3.1 promises it, with `metrics.repos`, and `gate ingest` keeps it. The row of your 1.3 on
  `metrics.repos` and the release case of `g::joined` end with `hub-deliver`, which adds
  `GH.joined_release(sites, results, head)` beside it and takes two statements of `gate_release.py`'s hub
  path: write that release case as one test function of its own, which a later unit can replace whole,
  and keep the call of `GH.joined` at `gate_release.py`'s hub path as one statement.
- `hub-gates`: the words your 3.1 left to this close. `HubError("repo_needed")` from a gate takes M3's
  form with the command that was run: `<command> at a hub needs --repo <name> (members: a, b)`, where
  `<command>` is `gate wave`, `gate sweep` or `env start`; `g::refused` holds the text and runs the
  remedy as typed.
- `hub-gates`: since the round `fix-env-head` (on the stack below you) `env start` for a subject that is
  no story id requires `--head <commit>`. You are second in `start`: `--repo`; `_head_refused` and its read
  of the integration branch take the site's git and branch; `repo` at `_launch_at`'s call of the home;
  your 1.4 row 6 and `g::env` carry `--head`. `GR._review_patch` is `wf-verify`'s H1: where your tree
  holds it you pass `repo` in its `integration_path` call; where it does not, you name that one argument
  in your return and it is added when you meet `wf-verify`.
- `wf-release` (W7): you are cut at once, from the top of the stack: `release`, `survey-build`'s `release`
  frame, `hub-state` and `origin-report` are plans to you, and s1, s2 and your two cross tests skip as
  your section 4 says. The unit that builds a release at a hub is `hub-deliver` (the second unit of the
  Hub group's `hub-run`): your cross test is `tests/cross/test_hub_deliver__wf_release.py`, on
  `tests/unit/hub_run_project.py::release_hub`, and its skip names `hub-deliver` and HS-6. In
  `rewrite/spec/records/closure.md` your bullet is first; `team-handoff` adds its sentence after it. In
  your plan and in `RESOLUTIONS-hub.md` the letters `RR` mean `state/surveys/row_release.py`. A command
  your script dictates holds each argument as one POSIX shell word, the project directory through the
  prelude's `shellWord(RUN.dir)`.
- `release-tools` (R1, CO1): you are cut at once, from the top of the stack. Both statements your plan
  asks for in files closed to all are GIVEN, as lines of `paths.txt`: in `tools/build.py::build`, the
  marker guard's statement that skips `.venv` and the caches also skips a path under `NEXT / "rewrite"`
  or `NEXT / "tests" / "design"`; in `tests/workflows/universal.test.mjs`, test `6b.` reads
  `designPath('tables/methods.toml')`, with the import of `../design/design_path.mjs`. Build both, and
  not the fallbacks of your 1.3: `x3::registry` expects every registered check to pass in the layout,
  `x3::node` runs that file too, and RT-F1 and RT-F6 are not written. Your D1 stands: no copy of the
  design is committed under `tests/design/`; `tests/design/MANIFEST.toml` is on the additive list.
- `release-tools`: one step is added to your `release.yml` (`RESOLUTIONS-proof.md` 3.4, item 5). The job
  `tag` runs before `release`, which is the first to read the notes: a version with no `## <v>` section
  would be tagged and then fail, and a tag is never moved. So the job `verify` first runs `python3 -B
  tools/release.py notes --out "$RUNNER_TEMP/notes.md"`, before `tools/check.py`; `wf::graph` holds the
  step and its place, and its break is the step taken out. Of `RESOLUTIONS-proof.md` 2.3 you build (b):
  the release's run installs the newest Claude Code, and `prepare`, run again, rewrites the line alone.
- `origin-proof` (P3): your hunk lines stand in `paths.txt` as `RESOLUTIONS-proof.md` 3.1 words them, and
  `e2e.yml` takes two jobs below its marker, `origin` and `conformance`; no line above the marker is
  given (`RESOLUTIONS-proof.md` 2.3, (b)). The close-out batch `co-e2e` is on your base and changed
  `tests/e2e/probe.py` and `tests/e2e/legs.py`: read the anchors of `RESOLUTIONS-proof.md` 3.2 again on
  your tree ("after `env, removed_session_vars` is bound", "after the block `if attempt.records:`",
  `probe_for`'s two returns) and name in your return each that moved. `PR7-2` is `e2e-story`'s id: you
  record your part in your outcome file. How `e2e-smoke`'s runner calls an entry of `EVERY_SESSION` is
  read on its built tree (your question 5).
- `hub-run` (G7, W12): you are the first of two units; `hub-deliver` builds stage 2 of
  `RESOLUTIONS-hub.md`, and where that file says "stage 1" it means you. You are FIRST in
  `gates/fixstories.py`: write your hunk on the file as your tree holds it, and add `HubError`
  (`vsdd/hub.py`, imported inside the function) to `_one`'s `except`; `c::member_missing` holds the
  refusal line for a member that is not cloned. `team-handoff` adds, first in `_write_story`, the call of
  its `_minted(...)`; whichever of you two is synced second onto the other gives that call, `_minted`'s
  signature and its `_frontmatter` call the argument `repo` (three lines). u14 and u15 of
  `tests/workflows/universal.test.mjs` run over `multi.js` once `origin-report` is on your tree, and your
  refused-survey path ends `blocked` at once, as u15 asks. A child `story` run of a story that is already
  delivered returns `done` with `merged_sha` and `pr`: read the merge from the child's result, never from
  a unit's `head`. A command your script dictates holds each argument as one POSIX shell word, the
  project directory through the prelude's `shellWord(RUN.dir)`. The close-out batch
  `co-skills-control-tests` is on your base and changed `tests/unit/test_skills_control_commands.py`
  before you. In `RESOLUTIONS-hub.md` the letters `RR` mean `state/surveys/row_release.py`.
- `hub-deliver` (G7): you read two group records. In `RESOLUTIONS-hub.md` (P2 to P6, P9 to P11, T1, T4
  to T7; "stage 2" is you) the letters `RR` mean `state/surveys/row_release.py`; `RESOLUTIONS-records.md`
  (P5, L2) is the Records group's. Three things the close gave you beyond the Hub group's plan
  (`ORDER.md` 9.2, 9.3): the flag rows at a hub, a named hunk of `flags/lifecycle.py` and
  `state/surveys/row_flags_life.py`; `repo=` passed to `_other_writer` as to `fix_units` in
  `delivery/newfix.py::_serve`; `HubError` in the `except` of `LC.cleanup`. `flags-approve` changes the
  first statement of `LC._write_cleanup`, two cells of `KINDS` and one row of `SETTLE_CHECKS`: you touch
  none of them, and if that unit is not on your tree you meet it at its close. The close-out batch
  `co-state` is on your base and changed `delivery/local.py` before you. In `TC.removal` you come after
  `flags-lifecycle`'s FL-6, where that unit made the hunk.
- `team-records` (M3): you are the first of three units of M3; `team-handoff` and `team-mint` build the
  rest, and `rewrite/spec/records/closure.md`, `gates/fixstories.py` and `state/claims.py` are not yours.
  A PROBE ON THE REAL PLATFORM IS OWED BY THE ORCHESTRATING SESSION, and no unit waits for it: a
  `UserPromptExpansion` hook starts the job layer's worker (`jobs.attach(..., wait=0)`) and returns. You
  build as your plan says (the rule starts the job and tells the fallback) and record `D33-20` and
  `PR7-5` as `fixed` with the note "pending the probe of section 8". A yes changes nothing. A no is a
  light round that takes the job's start out of the rule and makes its note the fallback's (the next sync
  publishes; `vsdd sync` does it at once). The close-out batches `co-spec-delivery-team` and
  `co-spec-state` are on your base and changed `rewrite/spec/tables/team-checks.toml` and
  `rewrite/spec/records/decision.md` before you.
- `team-handoff` (M3): you are the second of three units of M3, cut from `team-records`' built tree. You
  are SECOND in `gates/fixstories.py`, after `hub-run`, which you are cut without: write the first
  statement of `_write_story` and `_minted` on the file as your tree holds it; whichever of you two is
  synced second onto the other gives the `_minted(...)` call, `_minted`'s signature and its
  `_frontmatter` call the argument `repo` (three lines), and `m:same_text` holds it. Of `D33-16` you
  build parts 1 to 4; the five other sites are `team-mint`'s: you write no finding TR-3 and no test that
  pins a site as unwired. `mint`'s rules for a caller (your 3.3) are a promise to `team-mint` and
  `flags-approve`: return them as built. `RESOLUTIONS-records.md` T2 and T3 are read on `team-claims`'
  built tree at your cut; what was found is written here before you start.
- `team-mint` (M3): your plan was written at the close, against the code of the five sites at
  `df1669a3` and against `team-handoff`'s plan for `MT`. Before you write a hunk, read `MT.mint` and each
  site as your tree holds them, and say in your return what differs. `hub-state` (wave 4) changes other
  statements of `state/spikes.py`, and `flags-lifecycle` other functions of `state/registers.py`: you
  touch neither. Team use is refused at a hub, so no site of yours meets a `repo`.
- `flags-lifecycle` (F3): you are stage 1 of `RESOLUTIONS-records.md` P2 and a unit of your own;
  `flags-approve` is stage 2, and the tests P2 gives stage 2 are its own. Three rules for it and for
  `hub-deliver`, which change your files after you. (1) D7's writer is one function,
  `_write_cleanup(root, *, cycle, run, key, finding, repo) -> str`, which takes `locked(root)` itself:
  `LC.cleanup` holds no `flush.lock` when it calls it, because `flags-approve` adds a first statement
  there that syncs. (2) Case (d) of `rm::ready_examples` (an approval settled on a team clone and not yet
  published) is `flags-approve`'s `fa::unpublished_not_ready`: your tree holds no team clone's view of a
  decision. (3) `changelog(root, cycle, *, repo="")` calls no reader of `TC`. H4 and H6 are sanctioned,
  as lines of `paths.txt`. FL-6's hunk of `flags/tree_checks.py` is not given yet: run `rm::one_answer`
  on `flags-jobs`' code as your tree holds it and return its result; if it fails, return the hunk, and
  the line is added.
- `flags-approve` (F3): you are stage 2 of `RESOLUTIONS-records.md` P2, cut from a join of the built
  trees of `flags-lifecycle` and `team-handoff`. Read `LC._write_cleanup`, `LC.settle_check`, the helper
  `settle`, `DEC.SETTLE_CHECKS` and `MT.mint` as your tree holds them before you write. If `LC.cleanup`
  holds `flush.lock` around `_write_cleanup` on your tree, `MT.mint` refuses there ("mint called under
  flush.lock"): say so in your return and move nothing in `cleanup` yourself. The close-out batch
  `co-spec-state` is on your base and changed `rewrite/spec/tables/decision-kinds.toml` before you.
- `release-tools`: one more case of `rl::changelog` (D6): one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag
  `vsdd-factory--v1.0.0` and no `## [Unreleased]`: `prepare 1.0.0` answers `prepared`, `files.changelog`
  `already`, and writes `TESTED_THROUGH`; the heading whose tag is absent is judged before R1. `docs-contrib`
  (wave 6) ships exactly that changelog, and its `xr::first_release` runs the case when the two units meet.
  (From the planning close of wave 6, `../wave-6/RESOLUTIONS.md` 3, item 3 (a); added on 2026-12-02 after the
  unit was launched: it reaches the unit at its report.)
- `release-tools`: "the six `story` legs" of your 3.3 and of your hunk of `plugin-release.md` reads "the `story`
  legs": `flags-duties` (wave 6) adds a seventh, `behind-flag`, and `proof-team-2` (wave 7) an eighth. (From the
  planning close of wave 6, `../wave-6/RESOLUTIONS.md` 3, item 3 (b); added on 2026-12-02 after the unit was
  launched: it reaches the unit at its report.)

## From rounds closed since the planning close

- `flags-lifecycle`, `flags-approve` (from the round `fix-spec-files`, closed on 2026-12-02; it holds over
  your plan): D1 of `flags-lifecycle.md` is corrected: a decision record of kind `spec` holds no `files`
  (`state/decisions.py::decision_open` drops them, so that a mid-sized project's spec decision stays under the
  record's cap); the row F-APPROVE of `rewrite/spec/tables/flag-checks.toml` now reads the toolchain file
  `specs/architecture/toolchain.toml` of the specification set as it stands, which is the set the digest
  approved because settling refuses a stale decision. So `confirmation` reads the toolchain file at
  `toolchain.TOOLCHAIN_REL` or through `digests.spec_file_set`, never through `record['files']`; the test
  opens a spec decision with `files` passed and holds that a plain approve is refused; its break reads the
  file from `record.get('files')` (`fix-spec-files-C1-1`, parts 2 to 4, which are yours); the row's text test
  that holds only the old phrase is superseded by that behavioural test.

## For the orchestrating session at a cut

1. `wf-release`, `release-tools`: cut at once from the stack's top (or the trunk once the stack has
   landed). Nothing is read first; both plans are corrected.
2. `hub-gates`: cut when the builders of `hub-state`, `release`, `flags-jobs`, `flags-plan` and
   `team-claims` are done, from a join of their built trees in that order. Remove its block from
   `../wave-4/paths.txt` (the lines stand in `paths.txt` here). Read the tree for `wf-verify`'s H1 and
   for what `hub-state` built of the five names of `RESOLUTIONS-hub.md` 4, item 1, and write both as
   lines above.
3. `hub-run`: cut when the builder of `hub-gates` is done, from its tree, with the batch
   `co-skills-control-tests` on it. Check on that tree that the hub-level survey's `head` is over every
   member and that the `verify` close writes it as `release@C`'s digest (`RESOLUTIONS-hub.md` P1): if
   not, it is a light round of `hub-state` before this cut.
4. `team-records`: cut when the builder of `team-claims` is done, from its tree, with the batches
   `co-spec-delivery-team` and `co-spec-state` on it. The probe TR-5 is run before the unit lands.
5. `team-handoff`: cut when the builder of `team-records` is done, from its tree. Read `team-claims`'
   built tree for `RESOLUTIONS-records.md` T2 (a family row `claim` of `SKIPPED`) and T3 (do
   `t:remedies` and `sv:refused` pin M-HELD's whole text), write what was found as a line above, and
   uncomment the two lines of `paths.txt` if T3 needs them.
6. `team-mint`: cut when the builder of `team-handoff` is done, from its tree. Write `MT.mint`'s rules
   as built as a line above.
7. `flags-lifecycle`: cut when the builders of `flags-jobs` and `release` are done, from a join of
   their built trees. Its plan is corrected for the names `flags-story`, `flags-plan` and `flags-jobs`
   built (`../wave-4/LAUNCH-NOTES.md`, item 3), for `RF.SECTIONS`' markers and for H7's search.
8. `flags-approve`: cut when the builders of `flags-lifecycle`, `team-records` and `team-handoff` are
   done, from a join of the built trees of `flags-lifecycle` and `team-handoff`, with the batch
   `co-spec-state` on it.
9. `hub-deliver`: cut when the builders of `hub-run`, `flags-lifecycle` and `team-records` are done,
   from a join of their built trees (and of `flags-approve`'s, last, if its builder is done), with the
   batch `co-state` on it. If `flags-lifecycle` returned FL-6's hunk, the line of
   `flags/tree_checks.py` stands in `paths.txt` before this cut.
10. `origin-proof`: cut when the builders of `wf-spike-discover`, `e2e-smoke` and `origin-report` are
   done, from a join of their built trees in that order, with the batch `co-e2e` on it. Not cut unless
   its lines of `tests/e2e/probe.py`, `legs.py` and `run.py` stand in `paths.txt` (they do).
11. At each meeting (a unit synced onto one it was cut without): the row of `ORDER.md` 8 says what is
   owed; for `hub-run` and `team-handoff` it is the three lines of `ORDER.md` 9.2, made by the unit
   synced second.
