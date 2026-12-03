# Wave 6: what each unit's launch notes carry

Written at the planning close of wave 6 (2026-12-02) and kept by the orchestrating session from then
on, as `../wave-4/LAUNCH-NOTES.md` is for wave 4 and `../wave-5/LAUNCH-NOTES.md` for wave 5. A unit's
plan was closed before these were known; the plan in a unit's worktree is the one its base commit
holds, so a later correction reaches the unit through its launch file
(`rewrite/plans/widen/launch/widen-<key>.json`, field `notes`, committed before the worktree is cut).
Where a note and the plan differ, the note holds.

A bullet reaches a unit when its head (the text before the first colon) names the unit's key, as in
waves 2 to 5. The tool is `rewrite/tools/make_unit_args_w6.py`, which `RESOLUTIONS.md` 4 describes.
Under "Every unit", the first six bullets are this wave's; the nine after them are the bullets of
`../wave-4/LAUNCH-NOTES.md` that still hold, word for word; the last two are new with this wave.

## Every unit

- The wave's planning was closed on 2026-12-02 (`rewrite/plans/widen/wave-6/RESOLUTIONS.md`). Nine
  questions are the user's, each built at the default its section 5 names; until an answer is recorded
  in `rewrite/spec/decisions-later-2.md`, the default is what you build.
- `rewrite/plans/widen/wave-6/ORDER.md` holds over your plan where the two differ, and over a group
  record (`RESOLUTIONS-tree.md`, `RESOLUTIONS-team.md`, `RESOLUTIONS-duties.md`) that your plan cites:
  its section 6 gives each need inside the wave as the exact promise you code against, with the test
  that holds it; its section THE ORDER OF THE CUTS the tree you are cut from and what is owed when you
  meet a unit you were cut without; its section 9 the texts the plans cite and what the close decided.
  A unit that was planned in parts is two or three keys, a plan each (its 9.1): where a plan, a record
  or a note says part A, part B, part C, part 1 or part 2, it means the key of that table.
- A wave 6 plan was written against the top of the stack of closed units as it stood on 2026-12-01
  (`df1669a3`) and, for every unit that was then not on it, against the promise of its plan. Your
  worktree is cut from the stack's top, from a built tree, or from a join of built trees, in which a
  unit below you may still be in review: what such a unit built in place of its promise is in the
  lines below that name your unit, and when it closes your unit is synced onto it. You edit no file of
  a unit below you beyond the hunks your lines of `rewrite/plans/widen/wave-6/paths.txt` give you; a
  test of yours that needs a unit you were cut without skips, naming the unit and the promise, and
  never passes in silence.
- Run your own test files while you work, and the pytest line of your checks once before you report, in
  one process, inside your turn: it is the set your unit is measured on, and you never run the whole
  suite (the orchestrating session runs the full check of the commit that lands). A file you changed
  outside your lines of `rewrite/plans/widen/wave-6/paths.txt` is named in your return as a hunk with its
  reason and left alone unless that file names it for you; the check command is `tools/check.py static`.
- Your breaks are data: the table your lines of `paths.txt` name, entries `{id, file, old, new, tests,
  why}` (`"runner": "node"` for a test of `tests/workflows`), run with `python3 -B
  /Users/jmagady/dev2/vsdd-factory/rewrite/tools/run_breaks.py <key> <your tree's table>`: every break
  must make a test it names fail. A table two keys share is made by the first and gains the later
  key's rows; after a hunk in a file of a unit below you, run that unit's table too, from your tree's
  copy: every break still held.
- A test that reads a design file (a table, a schema, a page of `rewrite/spec`) reads it through
  `design_path` of `tools/check.py` (after cutover `tests.design.design_path`), never by a path built
  from `rewrite/spec`, and under a directory that `next/tests/design/MANIFEST.toml` lists once
  `release-tools` is on your base (`tables`, `schemas`, `commands`, `topics`, `packaging`, `workflows`); a
  test that needs another directory adds its name to that file's `dirs`, which is additive.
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
- A suite started without `-B` must stay clean: a test that starts a child Python passes `-B`, or lets
  the child inherit the environment that holds `PYTHONDONTWRITEBYTECODE`, so that no `__pycache__`
  appears under `next/plugins` however the suite was started; a test that asserts the tree is clean
  must hold after any other test file ran before it.
- A test never depends on the length or the place of pytest's temporary folder: no path is built
  from its depth, no socket or lock name is assumed to fit under it, and no assertion pins a string
  that holds it; a test that needs a short path makes its own with `mktemp -d` and removes that one
  path.

## From the planning close of wave 6

- `lint-first` (B6): you are part A of the plan `lint-close` once held, a unit of your own, cut at
  once from the top of the stack; `lint-close` is part B and is cut last. You do NOT touch
  `rules/step_results.py`: the binding `stored =` of `_store` is `origin-refusals`' to drop with its
  own change of that call, and your `RUFF_KNOWN` keeps the one row of that file while ruff reports it;
  `test_known_table_is_current` holds the table both ways, every row a finding and every finding a
  row. The live clause of `order::readers` skips, naming `origin-refusals` and its promise, while the
  source of `step-results` holds no `getattr` form: it never passes in silence. You do NOT touch
  `tests/lint/test_ci_workflow.py`, write no `ci::collect` and no `shape_problems`: they are part B's,
  below the round `ci-legs`. You ship no exemption for an event type: `never_emitted_problems` takes
  its exemptions as an argument and is tested on fixtures; the live check is part B's. The four hunks
  you asked for are GRANTED, as lines of `paths.txt`: the 49 corpus entries (show once, by a test or a
  measured table in your return, that each gets the same verdict bare and quoted on a root without a
  space), the two tests and the docstring of `tests/cross/test_schemas__agents_architect.py`, and the
  sentences of `check-command.md` and `skill-file.md`; LC-1 and LC-4 are not written. Your new files
  keep the stem `test_lint_close_`. The batches `co-load-tests` and `co-check-bound` change the two
  launcher checks of `tools/check.py`: other functions, and they land before you do.
- `lint-close` (B6): you are part B, cut last of the wave from a join that holds every other unit of
  waves 3 to 6 your section 4 names. Before you write, read on your tree and say in your return what
  differs from your plan: `ci.yml` and `tests/lint/test_ci_workflow.py` as the round `ci-legs` left
  them (your `ci::collect` and `shape_problems` are written for that file); the emit site of
  `commit.made`; whether `rules/step_results.py::_store` still binds `stored =` (drop it only then);
  `tests/lint/test_preview_catch_lint.py` at the sealed commit of the batch `co-preview-lint`, with
  `refs/kept/fix-preview-r2-2` for the closed set. From `[L-DOC].open` you remove your own clause
  alone and set no fixed text; `done::open_cells` allows the gen_reference clause only while
  `tools/gen_reference.py` is no file. No bound of the six agent lints was changed by this wave, and
  `hand-commits-1` changed no line of them: your views of `test_agent_files.py` must read a method
  file that holds `## Feature flags` and `## Commits made by hand` between `## Steps` and `## Do
  not`. With the switch on, a check that fails on another unit's file is that unit's finding: name
  it, and change no file outside your lines.
- `docs-contrib` (D3): you are cut at once, whole, from the top of the stack, and you land after
  `lint-first`, synced onto it, so that `tf::check_exits` runs. The promise you take of the lint is
  `lint-first`'s 3.2 (your `LC`), word for word in `ORDER.md` 6.1, row 1. `ci.yml`'s job `unit` will
  be split into legs by a round `ci-legs`: you name no job but `workflows`, whose `node --test` line
  that round keeps. P1 (one bare `## 1.0.0`, no tag: `prepared`, `changelog` `already`) is carried to
  `release-tools`; your `xr::first_release` holds it when the two units meet. `next/RELEASING.md`
  names each secret by its name alone; the repository's root `CLAUDE.md` is not touched.
- `team-delivery-a` (M4): you are part A of `team-delivery`, cut from `hub-deliver`'s built tree.
  Every `home=` statement of `delivery/` is `hub-deliver`'s (the second unit of wave 5's `hub-run`):
  read each as your tree holds it and write A1 to A5 onto it. `team-handoff` is not on your tree and
  you need nothing of it. `BR.left`, `BR.asked`, `remote.heads`, `remote.fetch_many` and `TM.lost` are
  yours to build although their callers are part B's: return their names and signatures as built.
  Your `queued` end of `story.js` is a promise to `proof-drivers` (`ORDER.md` 6.1, row 3). The batches
  `co-state` and `co-spec-delivery-team` are on your base and changed `delivery/local.py` and
  `rewrite/spec/tables/team-delivery-checks.toml` before you. Your two schema fixtures are
  `tests/unit/fixtures/schemas/delivery-data/valid_queued.json` and
  `tests/unit/fixtures/schemas/closure-record/valid_team-delivery.json`, as `paths.txt` names them.
- `team-delivery` (M4): you are part B and keep the unit's key, cut from a join of the built trees of
  `team-delivery-a`, `team-handoff`, `hand-commits-1`, `wf-wave` and `wf-verify`. `WF/verify.js` is
  OPENED to you for one hunk, B6, with `tests/lint/test_verify_workflow.py`; B7's hunks in
  `state/surveys/steps.py` and `state/worktrees.py` are sanctioned; so is the one-line hunk
  `hand_items: []` in any test of another unit that writes a delivery answer in full: name each file
  in your return. `HO.hand_off` (which sets `delivery.pushed`) and `vsdd claim release` are
  `team-handoff`'s, its 3.1 and 3.2. You build REL-5 as on a yes of its probe (`host.release`, the
  part `page`); the probe writes on a real host and waits for the user's word, and a no is a light
  round after it. Which commit `Landing.commit` holds in `pr` mode is read on `release`'s built tree
  at your cut and written here before you start. What wave 7 calls HC-1, HC-2 and HC-3 are your B5,
  B6 and `hand_items`: a gate error beginning `history_` changes no script of yours. The batch
  `co-tests-small` is on your base and changed `tests/workflows/story_scenario.mjs`,
  `story_resume.test.mjs` and `tests/doubles/gh/gh_double.py` before you. Your schema fixture is
  `tests/unit/fixtures/schemas/delivery-data/valid_hand-items.json`.
- `hand-commits-1` (M4): you are part 1 of `hand-commits`, cut from the top of the stack once
  `survey-build` stands on it. `HC.PRESENTED` is `("story", "wave", "verify")` from the start:
  `verify.js` is opened to `team-delivery`. You build `HC` whole, `failure_line` among it, which part 2
  calls from the green gate. `team-delivery-a`'s closure keys, `release`'s closure and `team-claims`'
  survey property are names to you: your builder `HP` writes them into closures. You change no line of
  the six agent lints. In `methods/review-story-diff.md` your section stands after `flags-duties-a`'s
  `## Feature flags` where that stands; whichever of you two lands second keeps both. HC-1 to HC-4 are
  not findings of yours: they are built. Each schema fixture of yours holds `hand-commits` in its
  file name (`valid_hand-commits.json`, `invalid_hand-commits.json` with its `.expect.txt`): the
  lines of `paths.txt` match that.
- `hand-commits` (M4): you are part 2 and keep the unit's key, cut from `team-delivery`'s built tree.
  `_rebuild` of `state/verdicts.py` has two keywords before yours, `extra` (`flags-story`) and `given`
  (`team-handoff`): H3 adds `hand=None` after both, and `_compute`'s call keeps their arguments. H9 is
  new since your group's plan: the green gate's line, in `gates/gatelib.py::_measured`, after
  `flags-story`, `hub-gates` and the round that emits `commit.made`; read that function on your tree
  and name the statement H9 stands before. `hw::release` is not skipped: `verify.js` shows the items.
  Which commit `Landing.commit` holds in `pr` mode is written here before you start
  (`hg::release_real`).
- `flags-duties-a` (F4): you are part A of `flags-duties`, cut at once from the top of the stack with
  the batches `co-methods` and `co-spec-delivery-team` on it; they changed `methods/fix-findings.md`,
  `methods/test-fixes.md` and `methods/architecture.md` before you, and your hunk in each method file
  is the section alone. D4 STANDS: a person names the intent of a flag request, and `story` stops
  `blocked` with the sentence that names the request to file again. Your `[L-FLAG]` row carries
  `open = ""`. No bound of the six agent lints changes. Before you land you are synced onto the
  batches `co-skills-lint` (`tests/lint/test_skills_authoring_files.py`) and `co-tests-late`
  (`methods/fix-findings.md`).
- `flags-duties-b` (F4): you are part B of `flags-duties`, cut from a join of the built trees of
  `flags-lifecycle`, `wf-feature`, `wf-maintain` and `flags-duties-a`. Stage 2 of `flags-lifecycle`
  is the unit `flags-approve`, which you are cut without: `rl::approval` skips, naming it and H1,
  while `KINDS["spec"]` takes no `flags`. Write every canned delivery answer through
  `story_scenario.mjs`'s builder or default, never in full: `team-delivery` makes `hand_items` a
  required key of that answer, and your `fs` runs again when you are synced onto it.
- `flags-duties` (F4): you are part C and keep the unit's key, cut from a join of the built trees of
  `flags-approve`, `origin-proof` and `flags-duties-a`, with the batch `co-e2e` on it. That batch and
  `origin-proof` changed `tests/e2e/legs.py` before you: read the anchors of C1 on your tree and name
  in your return each that moved. Wave 7's `proof-team-2` adds the leg `team` after yours, last in
  `LEGS`, `FLAGS` and the matrix. The cost of the seventh story leg is accepted.
- `proof-drivers` (E3, E4): one unit, cut from `origin-proof`'s built tree. The checks of a proof's
  run are wave 7's; you fix each driver's command and the record it leaves, and build one check as
  code, `fix_red_reads_junit`. The hunk of `sample-project.md` is GRANTED, with the sentence on
  `story-behind-flag`; PD-1 is not written. A hub's members deliver locally in `brown-hub`: the row
  `terminal vsdd config set delivery.mode local` after `SETUP` (your D8); the double keyed by
  repository is not built, and the brownfield page says so as a limit of the proof. Delivery in a
  hub's member is `hub-deliver`'s: `pj::hub` and `brown-hub` are read against `hub-run` and
  `hub-deliver` when you are synced onto them. A story run may end `partial` with no decision because
  its delivery answered `queued` (`team-delivery-a`): row 5 of your loop types `drive` again. No real
  run is a condition of your close; both forms of the opening rows are planned, and the first
  rehearsal says which stands. No content of a real project goes into a fixture.
- `lint-close`: three more entries come to you from the close-out batch `co-skills-lint`, which the planning
  close did not know (added by the orchestrating session on 2026-12-02): `widen-skills-authoring-r4-C1-2`,
  `widen-skills-authoring-r5-C1-2` and `co-skills-lint-C1-1`. Their texts, with what that batch made and what
  is left of each, stand in `rewrite/findings/pending/outcomes--orchestrator-co-skills-lint.json` in the main
  checkout: read them there as part of your findings. Ruled for `co-skills-lint-C1-1`: in
  `tests/lint/test_skills_authoring_files.py`, `_taskfound_rule` holds both checks, the closed table's entry
  and a content word in the head's own `## Inputs` fragment, with a break for each; the docstring of
  `TaskWordsFound` and the refusal text say what the code does. The batch stands below you, so its table
  `next/tests/unit/co_skills_lint_breaks.json` is on your base and every row of it still holds after your
  hunks.
- `flags-duties-a`: two things the lint of the authoring skills needs of the method files you write, found by
  the close-out batch `co-skills-lint` (added by the orchestrating session on 2026-12-02):
  `methods/review-specs.md` must hold "the contracts of the unit" as a head of its `## Inputs`, and the
  `## Inputs` fragments of `methods/docs.md` hold two sentences that are no heads. You write both files: make
  the heads true as you add your section, with the lint of the authoring skills
  (`tests/lint/test_skills_authoring_files.py`) still passing, and name in your return what you changed in
  each `## Inputs`. For these two files this holds over "your hunk in each method file is the section
  alone": the hunk there is your section and the heads of `## Inputs` named here.

## From the rehearsals of 2026-12-02

- `proof-drivers` (measured by the orchestrating session in the rehearsals of 2026-12-02, with real sessions;
  each holds over your plan where the two differ; the legs and their directories are in `rewrite/STATE.md`,
  search `rehearse-`): (1) NO SCRATCH HOME: a session started with `HOME` and `CLAUDE_CONFIG_DIR` in a scratch
  folder answers "Not logged in" (leg B-R1, scratch form); item 4 of the home rule (`wave-7/ORDER.md` 9) falls
  away; every run signs in from the caller's home, and no driver sets either variable or passes
  `--claude-home` to sign in. (2) A PLAIN REPLY TYPED BY `--resume` CONTINUES `setup`'s CONVERSATION (B-R1,
  caller form: three turns, one session id, `scope = "extended"` written, the project `ready`); item 5 does
  not apply; the scripts keep their `setup` rows and PB-2 is not written. (3) `--claude <binary>` REACHES
  EVERY SESSION UNCHANGED: the first try, a retry, every resumed turn, and a session a helper starts; a driver
  never resolves the binary itself and never starts a bare `claude`. The orchestrating session passes
  `U/.orch/claude_guarded.sh`, which starts the installed binary under a profile that denies every write to
  the person's configuration files (`settings.json`, `settings.local.json`, `CLAUDE.md`, `keybindings.json`,
  `agents/`, `commands/`, `skills/`, `hooks/`) and the start of the real `gh`; a session started another way
  is a finding. (4) THE `gh` DOUBLE IS NOT REACHED BY ITS PLACE ON `PATH` ALONE (`ORCH-108`): a session's Bash
  runs a login shell, and on this machine a login shell puts Homebrew's `bin` before every entry the session
  brought; the leg `pr` of the story tier called the person's own `gh`, signed in, once. A session's
  environment is built by `tests/e2e/probe.py::_environment` and not by a copy of it, so that the repair (an
  empty `GH_CONFIG_DIR` of the run, no token variable, the double reached whatever the start files do) reaches
  every driver; a check reads the double's log for the delivery's calls and fails by name when it holds none.
  (5) TIME IS SET FROM MEASUREMENTS, NOT FROM A QUIET MACHINE: the model's answers stall in clusters (for 24
  minutes every request of every session was retried, ten tries each; over three hours such stalls were 31 per
  cent of the time spent waiting for the model); a turn that drafts the brief does not fit five minutes; a
  turn of `setup` took 256 and over 300 seconds; the story leg `pr` took 1,433 seconds with a stall inside it;
  the first typed `ingest` took 59 minutes. A turn's cap is no less than 15 minutes and a session that runs a
  workflow no less than 90, each a constant the orchestrating session can raise on the command line. (6) A
  TURN KILLED AT ITS CAP IS NOT TYPED OVER: it may have done its work (B-R1's second turn was killed after it
  had written the scope), and the resumed session records the line "No response requested." for it; after a
  kill the driver reads the project's state and decides from it, and never types the next line of its script
  blind. (7) A TURN'S DOLLAR CAP ENDS IT WITH `error_max_budget_usd`: the turn that drafted the brief cost
  0.65 against a cap of 0.5 and the next resume finished the draft; a brief's turn gets 1.5 or more. (8)
  `drive` PAUSES ONLY WHEN `next` IS `human` AND `args.decisions` LISTS IDS (the skill's own row); until the
  round `fix-route-waits` (`ORCH-107`) is on the tree, `next` at an open `brief` or `spec` decision is the
  guard's line and `drive` turns the driver off; the id it pauses with is the one `vsdd status --json` lists.
  (9) `ingest` NEEDS survey-build ON THE TREE: without it an extraction review that has a finding is blocked
  `tree_unknown` (the reviewed tree is resolved for `story` alone) and the run ends failed after five tries.
  (10) AN IMPORTED PROJECT'S STATUS CARRIES THE PROBLEM `commands_unset` until `[commands]` holds `test` and
  `test_report` (B-R3); a check that asserts no problem after `vsdd import` is wrong. (11) A LAUNCH OF A WORKFLOW BY NAME, with or without an `args` object, WRITES THE EVENT `workflow.launched` on a tree that holds the round `fix-launch-by-name` (the recorder reads the run's saved copy; measured for the driver's shape, `args` {} and no script, through the real launcher on 2026-12-02) and `workflow.launch_unread` (reason `script`) on a tree without it; a check that counts events of a run expects exactly one of the two for each launch, and a proof's yes for a launch is `workflow.launched`. SHOWN BY A REAL SESSION on 2026-12-02 at 14:12 (`rewrite/findings/results/rehearse-g-r2-e-launch.json`, claude 2.1.334): the driver's launch of `spec` after the typed approval of the brief, `args` {} and no script, wrote `workflow.launched` at PostToolUse and no `workflow.launch_unread`, so the saved copy stands when the hook fires. (12) THE CONTROL OF THE HOME RULE'S ITEM 3 IS NOISY HERE: other running
  sessions rewrite `plugins/known_marketplaces.json`, files under `plugins/store/`,
  `backups/.claude.json.backup.*`, `policy-limits.json.*`, `remote-settings.json.*`, `projects/` and
  `sessions/` about once a minute; a control names each hit by its path and time and compares with a listing
  taken with no run going; a hit under `plugins` is never called the run's on its name alone. THE LISTING WITH NO RUN GOING was taken on 2026-12-02 at 12:46 (files changed in ten minutes, by top folder): `projects/` (72), `backups/` (5), `sessions/`, `history.jsonl`, `file-history/` and the four stamp files of `remote-settings.json.*` and `policy-limits.json.*`; no file of the never-list changed, so the control compares the never-list's files and folders by time and size before and after a run, and reads the rest only to name a hit. A real session from the caller's home marks each enabled plugin of the caller with a file `plugins/cache/<marketplace>/<plugin>/<version>/.in_use/<pid>` and rewrites `known_marketplaces.json` and files under `plugins/store/`: Claude Code's own bookkeeping of a running session, never a hit and never the run's change of the configuration (read by name and time in `rehearse-b-r1-f` on 2026-12-02 at 15:07, where the control's own line said NOT CLEAN for them alone); such a session also loads the caller's enabled plugins beside the product's, which a proof's reading of a transcript must expect.

## For the orchestrating session at a cut

1. `lint-first`, `docs-contrib`, `flags-duties-a`: cut at once from the stack's top (or the trunk once
   the stack has landed); for `flags-duties-a` with the batches `co-methods` and
   `co-spec-delivery-team` on it. `docs-contrib` lands after `lint-first`, synced onto it.
2. `lint-first`: before it lands, carry to `origin-refusals` the line of `RESOLUTIONS.md` 3, item 2
   (the binding `stored =` goes with that unit's change of the call). At the meeting of the two, the
   unit synced second removes the row of `RUFF_KNOWN`; run the live clause of `order::readers`.
3. `hand-commits-1`: cut when `survey-build` has closed and stands on the stack, from its top, with
   the batch `co-spec-delivery-team` on it.
4. `team-delivery-a`: cut when the builder of `hub-deliver` is done, from its tree. Check that the
   tree holds `team-claims`, `flags-lifecycle` and the batches `co-state` and `co-spec-delivery-team`.
5. `team-delivery`: cut when the builders of `team-delivery-a`, `team-handoff`, `hand-commits-1`,
   `wf-wave`, `wf-verify`, `survey-upkeep`, `release`, `flags-jobs` and `hub-gates` are done, from a
   join of the built trees of the first five in that order, with the batch `co-tests-small` on it.
   Read on `release`'s built tree which commit `Landing.commit` holds in `pr` mode (the host's merge
   commit, or the head `R`) and write it as a line above for `team-delivery` and `hand-commits`.
   Write `BR`'s and `TM`'s names as `team-delivery-a` built them. The cut does not wait for the probe
   of REL-5.
6. `team-delivery`: the probe of REL-5 (`RESOLUTIONS-team.md` T1: `gh release create --verify-tag` and
   `gh release view` on a scratch repository of a real host) is run on the user's word. A no is a
   light round on `team-delivery`'s files: step 8 out, M-HOST back, REL-5 `not-fixed`.
   THE PROBE RAN ON 2026-12-02 (12:41, on the user's word, gh 2.104.0) AND ANSWERS YES
   (`rewrite/findings/results/rel5-probe.json`): (a) exit 0 with the release's URL; (b) exit 0 with
   `tagName` and an `https://` `url`; (c) exit 1, "HTTP 422: Validation Failed ... Release.tag_name
   already exists"; (d) exit 1, "tag v9.9.9-absent doesn't exist in the repo <slug>, aborting due to
   --verify-tag flag"; no tag was made. So step 8 stands as planned and no light round follows; the
   double of `gh` answers (c) and (d) with those two texts and exit 1.
7. `hand-commits`: cut when the builders of `team-delivery`, `flags-story` and `team-handoff` are
   done and the round that emits `commit.made` is sealed, from `team-delivery`'s tree, with that round
   and the batch `co-spec-gates` on it. Write `HC`'s names as `hand-commits-1` built them.
8. `flags-duties-b`: cut when the builders of `flags-lifecycle`, `wf-feature`, `wf-maintain` and
   `flags-duties-a` are done, from a join of their built trees in that order.
9. `flags-duties`: cut when the builders of `flags-approve`, `origin-proof` and `flags-duties-a` are
   done, from a join of their built trees in that order, with the batch `co-e2e` on it. Before it
   lands: the real story run, and `tier.py --legs behind-flag` on the cheap tier.
10. `proof-drivers`: cut when the builder of `origin-proof` is done, from its tree, with the batch
   `co-e2e` on it. `e2e-smoke`'s hunk of `sample-project.md` lands before this unit's.
11. `lint-close`: cut when every other builder of the wave is done, with `wf-spike-discover`,
   `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature`, `team-claims`, `release`, `origin-refusals`,
   `wf-release`, `hub-run`, `team-handoff` and `release-tools` built, the rounds `ci-legs` and of
   `commit.made` sealed, and the batches `co-load-tests`, `co-skills-lint`, `co-preview-lint`,
   `co-tests-small`, `co-check-bound` and `co-tests-late` closed: from a join of their trees
   (`ORDER.md`, THE ORDER OF THE CUTS). Not cut before the round `ci-legs` is written as `ORDER.md`
   9.4 asks.
12. At each meeting (a unit synced onto one it was cut without): the last column of its row of
   THE ORDER OF THE CUTS says what is owed. For `flags-duties-a` and `hand-commits-1` in
   `methods/review-story-diff.md` the unit that lands second keeps both sections, `## Feature flags`
   first.
13. `proof-drivers`, the rehearsals: one series with wave 7's legs (`../wave-7/ORDER.md`, THE ORDER
   OF THE RUNS), started by the orchestrating session alone, from a shell outside the Bash sandbox,
   signed in, each after the landing that holds what it needs; `C` is `uv run --no-sync python -B
   tests/e2e/proofs/run.py`, from `next/` of a detached tree of the commit named. None is a condition
   of the unit's close. Items 14 to 18 are the series.
14. `proof-drivers`, rehearsal 1 (wave 7's G-R4), once the unit is built: `C green --until
   open=spec`: setup, the brief, `drive`, one typed decision. It is also the probe of the plain reply
   typed by `-p --resume <id>`: on a no, the opening rows of both waves' scripts become `terminal`
   rows and one `session` row, which is data; both forms are planned.
15. `proof-drivers`, rehearsal 2 (in wave 7's B-R4), as soon as the unit is built: `C brown-import
   --until next=workflow`. It starts no session, ends `stopped` at `until` and exits 1 (`origin` is
   `not_applicable`); the record is what is read.
16. `proof-drivers`, rehearsal 3 (in B-R4): `C brown-ingest --until open=spec` and `C brown-bare
   --until open=spec`. The first run with a remote shows whether the `gh` double ever answers
   `queued`.
17. `proof-drivers`, rehearsal 4 (G-R5), with `wf-wave` below it: `C green --until
   next=workflow:verify` on a tree that does not ship `verify.js`, else `--until open=release`.
18. `proof-drivers`, rehearsal 5 (in B-R4, then B-R5), with `hub-run` and `hub-deliver` below it: `C
   brown-hub --until waves=passed`; and, with `team-delivery` and `hand-commits` on the tree, `C
   brown-ingest --until waves=passed`, the first real review of a hand commit.
