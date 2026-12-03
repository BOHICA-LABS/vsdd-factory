# Wave 7: what each unit's launch notes carry

Kept by the orchestrating session, as `../wave-4/LAUNCH-NOTES.md` is for wave 4; first written by the
planning close of wave 7 on 2026-12-02. A unit's plan was closed before these were known; the plan in a
unit's worktree is the one its base commit holds, so a later correction reaches the unit through its
launch file (`rewrite/plans/widen/launch/widen-<key>.json`, field `notes`, committed before the worktree
is cut). Where a note and the plan differ, the note holds.

A bullet reaches a unit when its head (the text before the first colon) names the unit's key, as in waves
2 to 4. The wave has eight keys: `proof-green`, `proof-brown`, `proof-team-1`, `proof-team-2`,
`proof-team-3`, `docs-user-1`, `docs-user-2`, `docs-user-3`. What the launch tool must do otherwise than
`rewrite/tools/make_unit_args_w4.py` is `RESOLUTIONS.md` 5.

## Every unit

- The wave's planning was closed on 2026-12-02 (`rewrite/plans/widen/wave-7/RESOLUTIONS.md`). Seven questions
  went to the user, each built at the default its section 4 names; until an answer is recorded in
  `rewrite/spec/decisions-later-2.md`, the default is what you build.
- `rewrite/plans/widen/wave-7/ORDER.md` holds over your plan, and over the resolutions file your plan names,
  where they differ: its section 6 gives each need inside the wave as the exact promise you code against, with
  its cross test; its section 8 gives your cut and what you owe when you meet another unit; its section 10 holds
  the texts the plans cite and what the close decided. A plan or a resolutions file that names THE ORDER OF THE
  CUTS or THE ORDER OF THE RUNS means its sections 8 and 9. A plan's base line reads the commit the unit is cut
  from.
- A wave 7 plan was written against the top of the stack of closed units, `df1669a3`, as it stood on 2026-12-01
  and 02 and, for every unit that was then not on it, against the promise of its plan. Your worktree is cut from
  the stack's top, a built tree, or a join of built trees, in which a unit below you may still be in review: what
  such a unit built in place of its promise is in the lines below that name your unit, and when it closes your
  unit is synced onto it. You edit no file of a unit below you beyond the hunks your lines of
  `rewrite/plans/widen/wave-7/paths.txt` give you.
- Your unit is one of eight keys. `proof-team` and `docs-user` are each built as three keys (`-1`, `-2`, `-3`),
  a plan a key: `proof-team.md` and `docs-user.md` are only maps. A later part finds the earlier part's files as
  code on its base and changes them only by its own hunk lines; it edits no test file of an earlier part, has
  test files and a table of breaks of its own (`next/tests/unit/<key, with underscores>_breaks.json`), and runs
  the earlier part's table after its hunks.
- Run your own test files while you work, and the pytest line of your checks once before you report, in one
  process, inside your turn: it is the set your unit is measured on, and you never run the whole suite (the
  orchestrating session runs the full check of the commit that lands). A file you changed outside your lines of
  `rewrite/plans/widen/wave-7/paths.txt` is named in your return as a hunk with its reason and left alone unless
  that file names it for you; the check command is `tools/check.py static`.
- Your breaks are data: the table your lines of `paths.txt` name, entries `{id, file, old, new, tests, why}`, run
  with `python3 -B /Users/jmagady/dev2/vsdd-factory/rewrite/tools/run_breaks.py <key> <your tree's table>`: every
  break must make a test it names fail. After a hunk in a file of a unit below you, run that unit's table too,
  from your tree's copy: every break still held.
- A test that reads a design file (a table, a schema, a page of `rewrite/spec`) reads it through `design_path` of
  `tools/check.py`, loaded by path, never by a path built from `rewrite/spec`, and under a directory that
  `next/tests/design/MANIFEST.toml` lists once `release-tools` is on your base (`tables`, `schemas`, `commands`,
  `topics`, `packaging`, `workflows`). No test of this wave reads a page of another directory: what a plan says of
  `rewrite/spec/skills/` or `rewrite/spec/config/` is the builder's read-back, not a test.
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
- Since the round `fix-no-abbrev` (on the stack below you; `ORCH-59`) vsdd reads an option by its whole name only:
  an unambiguous prefix of a long option is a usage error (exit 2, `unrecognized arguments:` and the prefix).
  Every option of every vsdd command that your code, your scripts, your methods, your stubs, your corpus entries
  and your tests write is spelled whole; a stub that answers a usage error for an abbreviated option is right.
- From the commit that holds `next/tools/gen_reference.py` on (the unit `docs-user-1`), the six pages of
  `next/docs/reference/` are generated text: a unit that changes an agent's or a skill's frontmatter, a workflow's
  `meta`, a rule row, a command, an option or the configuration schema runs `uv run --no-sync python
  tools/gen_reference.py` from `next` and commits the pages. `tools/check.py static` fails on a tree whose pages
  are not current, the helper runs the generator after `tools/build.py` at every sync, and a page is never
  merged by hand.
- A suite started without `-B` must stay clean: a test that starts a child Python passes `-B` or lets the child
  inherit the environment, so that no `__pycache__` appears whoever started the suite and however.
- A test never depends on the length or the place of pytest's temporary folder: no path of a fixed length, no
  assumption about the folder above `tmp_path`. The orchestrating session's own temporary roots are short.
- A cross test of this wave skips only while the other unit's named file is absent (`ORDER.md` 6.1 and 6.4 name
  the file for each); once that file stands, a name or a record row the test reads and does not find is a
  failure that names it, never a skip.

## From the planning close of wave 7

- `proof-green` (E3), `proof-brown` (E4): your base is the built tree of `proof-drivers`, not the trunk. The
  record you read is `RESOLUTIONS-proofs.md` 3.1 (N1 to N12) as corrected at the close: `proof-drivers.md` and
  `../wave-6/RESOLUTIONS-duties.md` 3.1 and 3.2 hold each row your plan once marked "asked" (`commit` and `dirty`
  in the record; `RC.KEEP` with `runs/**/*.json`; the recipe `empty` without a remote, and `drive` typed before
  the `brief` approval by the opening row `drive-open`; the two `config set` rows of `brown-ingest`, its inherited
  lint finding in `tally/units.py`; the act `commit`, which lays `tally/audit.py`; the condition `waves=passed`).
  Read each row on your tree before you write its check; a row the tree lacks is named in your return, and the
  check that reads it answers "not measurable" meanwhile. A condition's command is the bare word `vsdd status`
  prints (`next=workflow:verify`): the driver refuses one that holds `/` or `:`. A `--until` stop before any
  workflow was launched exits 1, so your cross test asserts the check `record` and never the driver's exit.
  `RC.build` is the one builder of `proof.json`: your stand-in world calls it as your tree signs it, and where
  it cannot be called without a driver you write the JSON in N2 to N5's form and say so. Sections 3.3 to 3.5,
  4.1, 5.1 and 5.2 of that resolutions file are replaced by `ORDER.md` 9; you start no run.
- `proof-green` (E3): you are the provider of promise 3 of `ORDER.md` 6.1. `GC.CHECKS` is a tuple of
  `Check(name, fn)`, and it holds checks named exactly `driver_ok`, `hooks_healthy` and `caps`, each
  `fn(evidence) -> PB.Result`; `proof-brown` writes the cross test that holds them equal to its own.
- `proof-brown` (E4): you write two cross tests: `test_proof_drivers__proof_brown.py` and
  `test_proof_green__proof_brown.py` (promise 3 of `ORDER.md` 6.1, with its six cases). Run 1's pushed commit
  is a hand commit that the wave's reviewer must check (HC-1, built by `team-delivery`): B3's and B6's
  "failure means" name W3 and W7 for a round left open on the item `hand:<12>`. `verify` and `release` at a
  hub are `hub-deliver`'s since wave 5's close cut `hub-run` in two, and no check of yours asserts either: run 4
  ends at its wave's close (`ORDER.md` 10.6). The fact B11 reads (a hub-level `ingest`
  opens one run with `parent` `""` and `repository` `""`) is stated in no plan of waves 4 and 5: read it on
  your tree; if the runs are shaped otherwise, say so in your return and let B11 answer "not measurable"
  rather than guess. `P3REQ-03` and `P3REQ-05` join the triage file under your key when their holders close;
  record your part of each as your plan's section 6 words it.
- `proof-team-1` (M5): your plan is `proof-team-1.md`; `proof-team.md` is only the map of the three parts.
  Your base is the tree of `team-harness` after its fix pass, not the trunk: read the harness there, and where
  it differs from `../wave-3/team-harness.md` 3 the code holds. Your eight scenarios are in one file,
  `tests/team/test_proof_team_base.py`; the six files by the page's groups are `proof-team-2`'s. In your
  pytest line `tests/team` is named by its path, as a folder. Which checks of `RN` you build and which
  `proof-team-2` adds is `ORDER.md` 10.1. `RN` builds its session environment itself (`ORDER.md` 10.3) and
  imports no underscore name; R1, the one binding in `tests/e2e/run.py`, is yours alone. In `tests/lint/` the
  design is read through `tools/check.py`'s `design_path`, loaded by path, as `test_lint_homes.py` loads it.
  `H.marker`'s call of `caller_markers.write` is made if `origin-refusals` is on your base; else say so, and
  it is made at your sync onto that unit. You enter PT-2 in your findings file; PT-3 is entered by the
  orchestrating session.
- `proof-team-2` (M5): your base is a join of built trees (`ORDER.md` 8), on which every
  team unit is code. `team-records` is three units since wave 5's close: `team-records` (the decisions, the
  settlement, `published`), `team-handoff` (`vsdd claim release`, the red record's copy, the checkpoint's three
  keys, `mint`) and `team-mint` (the five other minting sites). HC-1 and HC-3 are built by `team-delivery`'s
  part B; the units that build HC-2 and HC-4 are named in the line the orchestrating session adds below when
  wave 6's close has run. Scenarios 34, 35 and 38 assert what `RESOLUTIONS-teamproof.md` 2.1 says, with no
  model. `MINUTES["team"]` stays 20 unless the orchestrating session's rehearsal T-R4, run on your built tree
  before you land, shows a session over 14 minutes: then it tells you the value. Where the leg of
  `flags-duties` is not on your base, you add `team` last and the second to land merges the three lines. You
  edit no test file of `proof-team-1`: your tests of `W.to`, of the run's checks and of the leg are in
  `tests/team/test_proof_team_leg.py`. You enter PT-1 in your findings file.
- `proof-team-3` (M5): you are cut only when `next/tests/team/PASSED` stands. The round that built PT-3 is on
  your base: `vsdd init`'s notice holds none of `[team]`, `enabled` and `config set`, and your test `p:notice`
  holds that. Your two tests are in files of your own (`tests/team/test_proof_team_passage.py`,
  `tests/lint/test_proof_team_passage.py`); `RESOLUTIONS-teamproof.md` calls them `k:notice` and `l:passage`.
  S3 is quoted from your base, where `co-skills-control-tests` changed how the setup keys are listed: if
  `VALUE_WORDS` no longer stands, the five words go into the list that took its place. The passage's exemption
  names E3 beside E4's runs 1, 2 and 4. After your build the orchestrating session types `setup` for real from
  your worktree (leg S); you land when it has answered yes.
- `docs-user-1` (D2): your plan is `docs-user-1.md`; `docs-user.md` is only the map of the three parts. Your
  base is the top of the stack of closed units (`df1669a3`), or the trunk once that stack has landed: never an
  older trunk commit, which lacks `checks_delivery.mode`. The helper already runs `tools/gen_reference.py` at
  every sync and takes `next/docs/reference/*.md` as wholly generated. The lines of `paths.txt` replace
  `RESOLUTIONS-docs.md` R4: a path a line; you own the seven pages, the generator and four test files; the
  later parts hold hunks in the pages and the generator and edit none of your test files, so your page tests
  read every page of `next/docs` but the migration page, and your rule for team use judges the turned state too. Two close-out batches, `co-load-tests` and `co-check-bound`, change other
  functions of `tools/check.py`; you land after both and a sync merges them: touch `_run_gen_reference` alone.
  `lint-close`'s part A makes `SL.link_targets` public and edits the docstring of `TestCommandShape` too:
  whichever of you lands second merges that docstring by hand. A page names a script, a command or a rule
  only when your base holds it; `docs-user-2` adds the rest.
- `docs-user-2` (D2): your base is a join of the built trees of wave 6 with `docs-user-1` below; every name of
  your plan's section 4 is code there, and none of your tests skips. The recipe lands with the line the
  orchestrating session's real run used (leg D-R1 of `ORDER.md`); until that run has answered, `dx` holds the
  candidate of `RESOLUTIONS-docs.md` R8.
- `docs-user-3` (D2): you are cut only when `next/tests/team/PASSED` stands and `proof-team-3` is built. Your
  cross test skips only while that file is absent; with it present, a missing fence after step 5 of the setup
  skill, or on your page, fails and names `proof-team` 3.6. Record "`D33-30` part 3, the team page: built
  here" in your outcome file: the finding is `proof-team-3`'s and is whole with your part.

## From the rehearsals of 2026-12-02

- `proof-green`, `proof-brown`, `proof-team-2`, `proof-team-3` (measured by the orchestrating session in the
  rehearsals of 2026-12-02, with real sessions; each holds over your plan where the two differ; the legs and
  their directories are in `rewrite/STATE.md`, search `rehearse-`): (1) NO SCRATCH HOME: a session started
  with `HOME` and `CLAUDE_CONFIG_DIR` in a scratch folder answers "Not logged in" (leg B-R1, scratch form);
  item 4 of the home rule (`wave-7/ORDER.md` 9) falls away; every run signs in from the caller's home, and no
  driver sets either variable or passes `--claude-home` to sign in. (2) A PLAIN REPLY TYPED BY `--resume`
  CONTINUES `setup`'s CONVERSATION (B-R1, caller form: three turns, one session id, `scope = "extended"`
  written, the project `ready`); item 5 does not apply; the scripts keep their `setup` rows and PB-2 is not
  written. (3) `--claude <binary>` REACHES EVERY SESSION UNCHANGED: the first try, a retry, every resumed
  turn, and a session a helper starts; a driver never resolves the binary itself and never starts a bare
  `claude`. The orchestrating session passes `U/.orch/claude_guarded.sh`, which starts the installed binary
  under a profile that denies every write to the person's configuration files (`settings.json`,
  `settings.local.json`, `CLAUDE.md`, `keybindings.json`, `agents/`, `commands/`, `skills/`, `hooks/`) and the
  start of the real `gh`; a session started another way is a finding. (4) THE `gh` DOUBLE IS NOT REACHED BY
  ITS PLACE ON `PATH` ALONE (`ORCH-108`): a session's Bash runs a login shell, and on this machine a login
  shell puts Homebrew's `bin` before every entry the session brought; the leg `pr` of the story tier called
  the person's own `gh`, signed in, once. A session's environment is built by
  `tests/e2e/probe.py::_environment` and not by a copy of it, so that the repair (an empty `GH_CONFIG_DIR` of
  the run, no token variable, the double reached whatever the start files do) reaches every driver; a check
  reads the double's log for the delivery's calls and fails by name when it holds none. (5) TIME IS SET FROM
  MEASUREMENTS, NOT FROM A QUIET MACHINE: the model's answers stall in clusters (for 24 minutes every request
  of every session was retried, ten tries each; over three hours such stalls were 31 per cent of the time
  spent waiting for the model); a turn that drafts the brief does not fit five minutes; a turn of `setup` took
  256 and over 300 seconds; the story leg `pr` took 1,433 seconds with a stall inside it; the first typed
  `ingest` took 59 minutes. A turn's cap is no less than 15 minutes and a session that runs a workflow no less
  than 90, each a constant the orchestrating session can raise on the command line. (6) A TURN KILLED AT ITS
  CAP IS NOT TYPED OVER: it may have done its work (B-R1's second turn was killed after it had written the
  scope), and the resumed session records the line "No response requested." for it; after a kill the driver
  reads the project's state and decides from it, and never types the next line of its script blind. (7) A
  TURN'S DOLLAR CAP ENDS IT WITH `error_max_budget_usd`: the turn that drafted the brief cost 0.65 against a
  cap of 0.5 and the next resume finished the draft; a brief's turn gets 1.5 or more. (8) `drive` PAUSES ONLY
  WHEN `next` IS `human` AND `args.decisions` LISTS IDS (the skill's own row); until the round
  `fix-route-waits` (`ORCH-107`) is on the tree, `next` at an open `brief` or `spec` decision is the guard's
  line and `drive` turns the driver off; the id it pauses with is the one `vsdd status --json` lists. (9)
  `ingest` NEEDS survey-build ON THE TREE: without it an extraction review that has a finding is blocked
  `tree_unknown` (the reviewed tree is resolved for `story` alone) and the run ends failed after five tries.
  (10) AN IMPORTED PROJECT'S STATUS CARRIES THE PROBLEM `commands_unset` until `[commands]` holds `test` and
  `test_report` (B-R3); a check that asserts no problem after `vsdd import` is wrong. (11) A LAUNCH OF A WORKFLOW BY NAME, with or without an `args` object, WRITES THE EVENT `workflow.launched` on a tree that holds the round `fix-launch-by-name` (the recorder reads the run's saved copy; measured for the driver's shape, `args` {} and no script, through the real launcher on 2026-12-02) and `workflow.launch_unread` (reason `script`) on a tree without it; a check that counts events of a run expects exactly one of the two for each launch, and a proof's yes for a launch is `workflow.launched`. SHOWN BY A REAL SESSION on 2026-12-02 at 14:12 (`rewrite/findings/results/rehearse-g-r2-e-launch.json`, claude 2.1.334): the driver's launch of `spec` after the typed approval of the brief, `args` {} and no script, wrote `workflow.launched` at PostToolUse and no `workflow.launch_unread`, so the saved copy stands when the hook fires. (12) THE CONTROL OF THE HOME RULE'S ITEM 3 IS NOISY HERE: other running
  sessions rewrite `plugins/known_marketplaces.json`, files under `plugins/store/`,
  `backups/.claude.json.backup.*`, `policy-limits.json.*`, `remote-settings.json.*`, `projects/` and
  `sessions/` about once a minute; a control names each hit by its path and time and compares with a listing
  taken with no run going; a hit under `plugins` is never called the run's on its name alone. THE LISTING WITH NO RUN GOING was taken on 2026-12-02 at 12:46 (files changed in ten minutes, by top folder): `projects/` (72), `backups/` (5), `sessions/`, `history.jsonl`, `file-history/` and the four stamp files of `remote-settings.json.*` and `policy-limits.json.*`; no file of the never-list changed, so the control compares the never-list's files and folders by time and size before and after a run, and reads the rest only to name a hit. A real session from the caller's home marks each enabled plugin of the caller with a file `plugins/cache/<marketplace>/<plugin>/<version>/.in_use/<pid>` and rewrites `known_marketplaces.json` and files under `plugins/store/`: Claude Code's own bookkeeping of a running session, never a hit and never the run's change of the configuration (read by name and time in `rehearse-b-r1-f` on 2026-12-02 at 15:07, where the control's own line said NOT CLEAN for them alone); such a session also loads the caller's enabled plugins beside the product's, which a proof's reading of a transcript must expect.

## For the orchestrating session at a cut

1. `docs-user-1`: cut at once, from the stack's top or the landed trunk. The three tool changes of
   `RESOLUTIONS-docs.md` R1 are made (`unit.sh`, `resolve_generated.py`, `../SHARED-FILES.md`). It lands
   after `co-load-tests` and `co-check-bound`.
2. `proof-team-1`: cut when the fix pass of `team-harness` is done, from its tree. Read that tree for the
   names of `RESOLUTIONS-teamproof.md` 3.5, row 1, and write what differs as a line above. Enter PT-3 in the
   ledger now and cut its round on M6 so that it lands before the proofs' commit.
3. `proof-green`, `proof-brown`: cut only from a built tree of `proof-drivers` whose `tests/e2e/proofs/record.py`
   holds N3 (`commit`), N8 (`runs/**/*.json` in `KEEP`) and whose scripts hold N9, N10, N11 and N12's
   condition, as `../wave-6/RESOLUTIONS-duties.md` 3.1 and 3.2 give them; read the signature of `RC.build` and
   the key form of a snapshot's `heads` there, and write what was built as a line above. A row that the tree
   lacks: correct the check that reads it in the proof's plan before the cut.
4. `proof-brown`: read `hub-gates`' and `hub-run`'s trees for how a hub-level `ingest` records its runs
   (`parent`, `repository`), and write it as a line above. When `wf-feature` and `hub-state` have closed, add
   `P3REQ-03` and `P3REQ-05` to `rewrite/findings/triage/widen-wave7.json` under `proof-brown`.
5. `proof-team-2`: cut on a join that holds `proof-team-1`, `team-claims`, `team-records`, `team-handoff`,
   `team-mint`, `team-delivery` with its part B, `hand-commits` and the builders of HC-2 and HC-4, with
   `co-e2e` closed below. Write above which units built HC-2 and HC-4, and each name of
   `RESOLUTIONS-teamproof.md` 3.5 that the trees hold otherwise. Before it lands: rehearsal T-R4 for
   `MINUTES["team"]`.
6. `docs-user-2`: cut when the builders of all six units of wave 6 are done. Before it lands: leg D-R1, once
   `wf-maintain` has closed; write the line that run used above.
7. `proof-team-3`: cut only when `next/tests/team/PASSED` is written (M5 passed on the proofs' commit) and
   the round of PT-3, `hub-run` and `co-skills-control-tests` are below. Before it lands: leg S from its
   worktree.
8. `docs-user-3`: cut when `proof-team-3` is built, on a join with `docs-user-2`. Before it lands: compare
   "Turning it on" with what leg S showed.
9. `proof-team-3`, `docs-user-1`: the triage file names `proof-team` for `D33-30` and `docs-user` for
   `ORCH-7`; with the keys of the close they are `proof-team-3` and `docs-user-1`.
