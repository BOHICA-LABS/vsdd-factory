# Wave 4: what each unit's launch notes carry

Kept by the orchestrating session, as `../wave-3/LAUNCH-NOTES.md` is for wave 3. A unit's plan was closed
before these were known; the plan in a unit's worktree is the one its base commit holds, so a later
correction reaches the unit through its launch file (`rewrite/plans/widen/launch/widen-<key>.json`, field
`notes`, committed before the worktree is cut). Where a note and the plan differ, the note holds.

A bullet reaches a unit when its head (the text before the first colon) names the unit's key, as in waves 2
and 3. The tool is `rewrite/tools/make_unit_args_w4.py`.

## Every unit

- The wave's planning was closed on 2026-11-30 (`rewrite/plans/widen/wave-4/RESOLUTIONS.md`). Twelve questions
  went to the user, each built at the default its section 5 names; until an answer is recorded in
  `rewrite/spec/decisions-later-2.md`, the default is what you build.
- `rewrite/plans/widen/wave-4/ORDER.md` holds over your plan where the two differ: its section 6 gives each need
  inside the wave as the exact promise you code against, with its cross test; its section 9 holds the texts the
  plans cite and what the close decided. A plan's base line reads the commit the unit is cut from.
- A wave 4 plan was written against the trunk and the stack of closed units as they stood on 2026-11-29 and 30
  and, for every unit that was then on neither, against the promise of its plan. What such a unit built in place
  of its promise is in the lines below that name your unit; the orchestrating session adds them as those units
  close.
- Run your own test files while you work, and the pytest line of your checks once before you report, in one
  process, inside your turn: it is the set your unit is measured on, and you never run the whole suite (the
  orchestrating session runs the full check of the commit that lands). A file you changed outside your lines of
  `rewrite/plans/widen/wave-4/paths.txt` is named in your return as a hunk with its reason and left alone unless
  that file names it for you; the check command is `tools/check.py static`.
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

## From the planning close of wave 4

- `origin-refusals` (P2): OR-1 of your plan's section 6 is yours to make, as a sanctioned hunk, in place of a spec
  round before your cut: the one row `"origin.refused"` of `rewrite/spec/tables/event-types.toml`, word for word
  as that section gives it (the landed test `tests/unit/test_observe_event_types.py` reads the table in your own
  tree). The fence is opened to you in three grants, as `rewrite/plans/widen/wave-4/ORDER.md` 1.2 words them: Q1
  as planned; Q2 as a class by form (F1, F3, F4 and no other) for the tests of other units that your first full
  run shows refused: apply only those forms and return the list of files, each of which the orchestrating session
  reads and sanctions at your report; Q3 on its condition (`lk::store_calls` reads the plugin's source and holds
  that every product call of `store_step` passes `origin=`).
- `hub-state` (S1, S2a, S3): your second stage is cut as a unit of its own, `hub-gates`, the first of wave 5; your
  plan as the close left it holds stage 1 alone, with `f::ingest`, `f::cross_hold` and `SH.baselined`. You wait
  for `origin-refusals` and `team-claims`, and for neither `release` nor `flags-jobs`.
- `team-claims` (M2): N1 and N2 of your section 4 are asked of `team-sync`; the orchestrating session reads that
  unit's tree for both before your cut and writes here what it built. Until that line stands, a name of N1 or N2
  you do not find is a hunk in its file, one assignment a name, named in your return.
- `flags-jobs` (F6): the five names you code against (`SCK.Item`, `SCK.Entry`, `SCK.normal`, `PC.remove_when`,
  `flags_story_project.product`) are given to `flags-story` and `flags-plan` in their launch notes
  (`../wave-3/LAUNCH-NOTES.md`); the orchestrating session writes here what each built before your cut.
- `wf-wave` (W3), `wf-verify` (W7): you are After the round `fix-measured-verdicts` (`ORCH-38`, `ORCH-39`;
  `rewrite/plans/widen/wave-4/ORDER.md` 9.6): a gate's stored finding of a failed round is judged as the gate
  raised it, and for a passed round the tool resolves each claim on a measured or holdout finding that the round
  does not raise again. Your script adds the same lines, and your rebuild test holds its verdict to the tool's.
  WHAT THAT ROUND BUILT (closed on the stack at 09:22 on 2026-11-30): both gates' `_cut_findings` keep what
  `convergence.judge` reads of a finding, the `spec_ref` whole, the `repro` to `gate_wave.REPRO_KEPT` (512)
  characters with a cut mark, and `grounded` where the finding carries it; the release gate gives a failing row
  that carries no finding of its own the default finding, as the wave gate does (`gate_release._default_findings`);
  in `state/verdicts.py::_measured_review` a passed round adds `{key, outcome: 'resolved'}` for each claim on a
  key an earlier round of the loop raised from measurement (a stored round finding, or a holdout finding rebuilt
  from that round's own thresholds) and that the round does not raise again; a reviewer's own claim check on a
  key keeps the reviewer's word, `not_resolved` included. The conformance pair is
  `r31-wave-measured-finding-resolved` and `r36-wave-measured-finding-raised-again-open` (Python only: the
  prelude's `converge` and `convergence.replay` did not change). `rewrite/spec/topics/wave-script.md` still
  builds `claim_checks` from reviewers alone: your plan's WW-1 adds the lines, and your rebuild test holds them
  to the tool's. One limit stands for `fix-gate-release` (`ORCH-48`): a passed round that scored no holdout
  still resolves a holdout key; do not build on it.
- `wf-maintain` (W11), `flags-jobs` (F6), `hub-state` (S1, S2a, S3): `gate-sweep` is closed (2026-11-30; on the
  stack). As built: `vsdd gate sweep` is one job keyed by command, run and integration head; no stored record is
  served (the run that asked gets its result, any other call measures again); six checks (`audit`, `bench`,
  `fidelity`, `spec`, `debt`, `collect`), `--only <check>` one; a check not due is named with its reason in
  `metrics.skipped`; a full sweep records under the subject `sweep`, an `--only` call under `sweep.<check>`;
  the result's findings are cut from the end within 48,000 bytes (`metrics.findings_total`, `metrics.fixable`);
  sweep data lies at `local/evidence/sweep/data/<run>/<check>.json` and `gate_sweep.sweep_data(root, run)` reads
  it; `gate_sweep.drop_run(root, run)` removes a run's files and is the maintain checkpoint's to call. The lock
  and the integration tree are taken only when a row outside `NO_TREE` (`spec`, `debt`, `collect`) is due.
  `wf-maintain` (`WB-gate-sweep-4`): `maintain.js` reads the result with defaults: `metrics.checks.audit`
  present with `passed` false is 'the audit reported something', an absent key is no audit measured, `findings`
  and `metrics.fixable` default to empty. `flags-jobs`: `--only flags` is exit 1 today ('check flags is not
  built yet') and a full sweep names `flags` in `metrics.skipped`: your GS-4 row goes into the sweep's table
  (`gate_sweep.CHECKS`) and takes both sentences out. `hub-state` and `hub-run`: a hub is refused with exit 2,
  'gate sweep is not built for a hub'. The round `fix-gate-sweep` (six small entries in the sweep's files) runs
  beside wave 4's first cuts and changes none of these names.
- `wf-wave` (W3), `wf-verify` (W7), `wf-maintain` (W11): WM-4 IS RULED (2026-11-30; the limit of
  `rewrite/plans/widen/wave-4/ORDER.md` 9.5, a stale integration worktree read as current). The reader holds the
  head and one home sets the tree: `vsdd env start` for your run's subject takes `--head <commit>`, the `sha` of
  the gate result your round holds, and makes the integration worktree stand at it before anything is launched
  (the round `fix-env-head`, below you on the stack; its plan is `wave-4/env-head-amendment.md`). You do NOT
  write the limit sentence into your spec page: the limit is closed (`ORDER.md` 9.5's sentences for
  `SP/workflows/maintain.md` and `verify.md` are not written; P9 of `RESOLUTIONS-workflows.md` stands). THE LINE
  EACH SCRIPT DICTATES, appended to the task of each step that runs the product (`<dir>` is
  `shellWord(RUN.dir)`; `<sha>` is the gate result's `sha`, through `safe()`): "Start the product with: `vsdd -C
  <dir> env start --subject <subject> --head <sha> --json`, the method's start command with the commit to run,
  as the whole command of its own Bash call with a Bash timeout of 600000." (A start with a head can wait up to
  170 s for its settle lock and 120 s for the delivery lock: the default Bash timeout would not cover it.)
  `wave.js`: its UI review and holdout steps; subject `W`; `g.sha` of `integration-r<k>`; a passed gate whose
  `sha` is empty or fails `safe()` is `{ok: false}`. `verify.js`: the same two steps; subject `E`; `b.sha` of
  `baseline-r<k>`; a bad `sha` is M4, as planned. `maintain.js`: `scenario-freshness-b<i>`, `accessibility`,
  `design-drift`; subject `maintain`; `g.sha` of `measured-sweeps`; a bad `sha` leaves the three tree sweeps
  `unfinished` as `unmeasured`. PLAN LINES THIS CHANGES, which hold over your plan: `wf-wave.md` 1.4 row 7, 2
  'Extended', 3.4, 3.5 `review(k)`; `wf-verify.md` 1.3 row 4, 1.4 row 9, 2 'Extended' and (d), 3.3, D5, F2;
  `wf-maintain.md` 1.3 row 4, 2 'Spec file' (3), 3.3, 3.4 stage 2, N2 (`sha`), 5.1's gate-result row with
  `sweeps::gate` and `seam::run`, F5 (and `ORDER.md` 9.9), 6. The methods `ui-review.md` and `holdout-eval.md`
  still give the start without `--head` (`ORCH-50`, for the round of `WW-3`): the task's line and the refusal's
  message lead the agent until then, and your scenario module holds that the task carries the line.
- `flags-jobs` (F6), `hub-state` (S1, S2a, S3) for `hub-gates`, and wave 5's planning: `env start` for a subject
  that is no story id requires `--head <commit>` since the round `fix-env-head` (`ORDER.md` 1.1 has its row).
  `flags-jobs.md` 1.4 W4 carries `--head` on its command line; its one statement after `record =
  _product_record(...)` is not met (`_worktree_dir` and `_launch_locked` are untouched). `hub-gates` is second in
  `start`: `--repo`; `_head_refused` and row 2's read take the site's git and integration branch; `repo` at
  `_launch_at`'s call of the home; its 1.4 row 6 and `g::env` carry `--head`; `paths.txt` 476 to 480 name
  `start`, `_head_refused` and `_launch_at`. `multi.js` (`hub-run`) and every later script that starts a product
  for a subject that is no story dictates the same line.
- `e2e-smoke` (E1): from three real typed runs of the authoring skills on 2026-11-30 (`ORCH-42`): for the main
  session in a mode that prompts, a skill line that writes (`vsdd review prepare`, `vsdd new brief`, `vsdd defer
  add`, `vsdd retire`) is answered `ask` by the hook; a headless session at the default permission mode is
  denied it. A smoke probe that types a skill either runs in a permission mode that grants the line or holds the
  denial as the expected end, and in both cases holds that the main session ran the line once and in no other
  form. The driver's check `session_ended` counts every permission denial, an agent's refused search among them:
  a probe of a typed skill does not use it as its criterion.
  Seen again at 06:08 on 2026-11-30 with the skills' rule for a refused line in place: the run ended at the
  denied line with one Bash call. The lines asked for the main session, as the gate answers them:
  `review prepare`, `new brief`, `checkpoint brief`, `defer add`, `defer list`, `retire`. The session took the
  hook's reason for the command's output (`ORCH-46`), so a probe that holds the denial as its expected end
  reads it from the run's result (the permission denials), never from the session's last text.
- `e2e-smoke` (E1): from the close of skills-control on 2026-11-30: `/vsdd-factory:setup` WAS NOT TYPED by the
  orchestrating session and is not typed by a probe at a person's real home: its offers install a shim under the
  home directory and write the settings file the fix of `machine.attribution` names, the hook lets the main
  session's Write of that file pass, and a headless session that ignored 'each only on a yes' would change the
  person's own configuration. A probe that types `setup` runs with HOME and the Claude configuration directory
  in a scratch directory and asserts that nothing outside it was written, or it does not type it. `status` and
  `decide` were typed (10:10): `status` ran its one line and named the next command without starting it; a
  typed `decide` on a settled decision was refused by the rule before the model's first turn.
- `team-claims` (M2): N1 and N2 of your plan were read in the tree of team-sync at its report (2026-11-30) and
  are NOT built: `sync.ROWS` and its `local` rows stand; `sync_combine.Plan` is a dataclass of `take`, `stage`,
  `remove` (a list of paths), `aside` and `conflicts`, with none of `full`, `base`, `ours`, `theirs`,
  `set_aside()`, `remove()`, `add()` or `lost`; `state/commits.py` builds a flush's message in a private
  `_message(reason, trailer_run, integration_head, *, clone_id=...)` and has no `state_message`. Both are hunks
  you make in team-sync's files, as `ORDER.md` 6.4 provides, named in your return; read team-sync as it stands
  after its third round before you write either, and run its table of breaks after your hunks
  (`python3 -B rewrite/tools/run_breaks.py team-sync next/tests/unit/team_sync_breaks.json`, from your tree's
  copy of the table): every break still held.
- `wf-wave` (W3), and every unit that writes a workflow script: since the fifth round of the prelude (2026-11-30) a
  command a script dictates holds each argument as one POSIX shell word, and the project directory goes into it
  through the prelude's `shellWord(RUN.dir)`, never bare. The two lines of `rewrite/spec/topics/wave-script.md` that
  dictate `vsdd -C ${RUN.dir} env start --subject ${W}` are corrected by you with the script
  (`widen-prelude-r5-C1-2`); the universal test 'the dictated vsdd lines' holds every such line of every recorded
  prompt with a directory that holds a space, a quote and accented letters.
- `e2e-story` (E1): the fixture's refusal of a run directory outside `A-Za-z0-9_@%+=:,./-` states a reason that is
  stale since the same round (`widen-prelude-r5-C1-3`): the hook approves and marks `vsdd -C '<a directory with a
  space>'`. `rewrite/spec/packaging/sample-project.md` and `tests/e2e/fixtures/load.py` state the grammar as it
  stands and refuse only what the hook refuses (an apostrophe until `fix-hook-caller` closes; a control
  character), and one story of the tier runs under a directory with a space and an accented letter.
- `e2e-story` (E2): `tests/unit/test_e2e_probe.py::test_timeout_kills_and_resume_continues` failed once under a
  load average of 160 to 250 and passed alone (`WR-skills-control-C2-2`): the resumed attempt was itself killed
  by the driver's limit. Give the resume leg a limit well above the stand-in's run time, or let the stand-in
  say it finished by its own record; it is the sixth test that fails only under load.
- `e2e-story` (E2): `story-rest` is closed (2026-11-30) and is the top of the stack you are cut from: the promise
  your plan was planned against (its plan's 1.4 row 4) is code in your base. As built: a step's spike is served
  at every stage, within the survey's limits (`workflows/story.js`; the dump of
  `tests/workflows/story_scenario.mjs` carries a `spikes` list, and `label` and `prompt` on every dumped call);
  where the code differs from the promise the code holds, and you say so in your return. Since your plan's
  base three things changed in what you read: the `gh` double gained one handler (`api -i <path>`,
  `control.set_api`, built by `doctor`; `seed`, `set_checks`, `read` and `calls` are as you read them); every
  `vsdd -C` line a script dictates carries the project directory as one shell word, bare for a plain path and
  single-quoted otherwise (the prelude's fifth round), which is what a transcript check of yours reads; and the
  universal test of dictated lines holds a script's own task text too. EVERY REAL RUN IS THE ORCHESTRATING
  SESSION'S: the plain story run and each of your six legs are made from your worktree after your build
  (`ORDER.md` 1.1), so your tests rest on the scripted run and the stand-in, and your return gives, for each
  leg, the exact command, what it should cost and how long it should take, and what a failure of each of its
  checks would mean. Your pytest line gains `tests/cross`: your tree stands on a stack.

- `wf-wave` (W3), `wf-verify` (W7), `wf-maintain` (W11), `wf-feature` (W6): WHAT A CHILD STORY RUN RETURNS FOR A STORY
  THAT IS ALREADY DELIVERED (the round `fix-story-resume`, on the stack below you since 2026-12-01; `ORCH-61`,
  found by a real kill leg of the story tier): status `done` with `merged_sha` and `pr` as the closure's delivery
  record holds them, read back through one delivery step that re-attaches and merges nothing; where the
  read-back names no merge the result is `done` with both fields empty and a summary that says the merge could
  not be read back. A script that runs stories as children reads `merged_sha` from the child's result and never
  from a unit's `head`: the survey's row of a delivered unit does not carry the merge (`ORCH-62`, close-out).

## For the orchestrating session at a cut

1. `origin-refusals`: After `origin-verdict`, `survey-build` and `rules-order`. The hunk for OR-1 stands in
   `wave-4/paths.txt`. At its report: read each file of Q2's class and add its line to `paths.txt`; a change of
   another form is refused.
2. `team-claims`: read `team-sync`'s tree for N1 (the members of `Plan` a `local` row reads and calls) and N2
   (`commits.state_message(root, reason, *, run="")`), and write what was built as a line above.
3. `flags-jobs`: read `flags-story` and `flags-plan` for the five names, and write what was built as a line above.
4. `wf-wave`, `wf-verify`: cut only when `fix-measured-verdicts` is closed on the stack below them; write what it
   built as a line above.
5. `wf-maintain`, `wf-verify`, `wf-wave`: WM-4 is ruled (see the line above); cut only when the round
   `fix-env-head` is closed on the stack below them and its three dictated lines are written above.
6. `e2e-smoke`: After `e2e-story`; `rules-bash` and `wf-spike-discover` of wave 3 below it.
7. Every unit: `survey-build`'s correction (`launch/owed-survey-build.json`) is in before a unit that reads a
   frame is cut, and the plan is read against what that unit built.
