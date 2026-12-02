# Seam review of wave 6, group Duties and proofs

Units: `proof-drivers` (E3, E4) and `flags-duties` (F4). I read both plans in `wave-6/` in full
(`proof-drivers.md` of 01:13, `flags-duties.md` of 01:31 on 2026-12-02). Beside them I read
`../SHARED-FILES.md`, `../ORDER.md` sections 1, 4 (the two rows), 6 and 7, and `wave-6/ORDER.md` in
full (1, 1.1, 1.2, 2 with the row "Duties and proofs" and "Across the groups", 3). `wave-6/paths.txt`
is not written yet, so "inside another unit's lines" is judged against the Owns column of
`../ORDER.md` 4, the fence of `wave-6/ORDER.md` 1 and its table 1.2.

Promises read: `../wave-5/origin-proof.md` 1 to 3 with `../wave-5/RESOLUTIONS-proof.md` 2.4, 3.1, 3.2
and 3.4; `../wave-5/flags-lifecycle.md` 3.2 and 5.2; `../wave-5/release-tools.md` 3.5 and D1;
`../wave-4/e2e-smoke.md` 1 to 3 and D6; `../wave-3/flags-story.md` 3.3 to 3.5; `../wave-3/flags-plan.md`
1.4; `wave-6/hand-commits.md` H8 and its EARLY CUT row; `wave-6/lint-close.md` EARLY CUT, D11;
`RESOLUTIONS-team.md` and `RESOLUTIONS-tree.md` where they name this group. Because `proof-drivers`
has consumers that are already planned, I also read `../wave-7/proof-green.md`, `proof-brown.md` and
`RESOLUTIONS-proofs.md` (01:42) where they cite `proof-drivers`. Spec, as `df1669a3` holds it:
`packaging/{sample-project,proof-greenfield,proof-brownfield}.md`, `tables/{flag-duties,
decision-kinds}.toml`, `topics/flag-system-choice.md`, `skills/{decide,drive}.md`, `records/evidence.md`,
`schemas/status.schema.json` (`next`), `tables/routes.toml`, platform items 7, 46, 52, 69.

Code read at `df1669a3` (`git archive`): `E/probe.py` (`run_attempt`, `OPTIONS_DEFAULTS`, `_command`,
`_environment`, `_plugin_copy`, `_copy_platform`, `_run_record`, `_budget`, `_refused_step_calls` and
the public aliases at the end), `E/run.py` (`_load_problems`, `_directory_problem`, the aliases),
`E/legs.py` (whole), `E/probes/story.py` (`PROBE`, `_oracle`, `_stored_gates`), `E/fixtures/load.py`
(whole), `E/tier.py`, `T/doubles/gh/control.py` and the state lock of `gh_double.py`,
`T/unit/fixtures/e2e/fake_claude.py`, `TH/runner_helpers.py`, `U/importer_layouts.py`,
`U/test_e2e_story_tier.py`, `T/lint/test_e2e_story_workflow.py`, `T/lint/test_ci_fixtures_tracked.py`,
`next/.github/workflows/e2e.yml`, `T/lint/test_agent_files.py` (names), the six `T/lint/test_agents_*.py`
(their bounds), `U/test_skills_authoring_support.py` (`AUTHOR_TYPES`, `M3`), `tools/check.py`
(`design_path`, `RUFF_SCOPE`), `S/route.py`, `S/status_report.py` (`_decisions_part`), `S/cycles.py`
(`closures_list`, `_prune*`), `S/steps.py`, `S/cmd_import.py`, `S/cmd_init.py`, `S/surveys/feature.py`
(`INTENTS`), `schemas/step-result.schema.json`, and the 24 method files the duty table names.

## What fits

- **No file in common.** `proof-drivers` writes `E/proofs/**`, `E/briefs/tally.md`,
  `E/fixtures/{brownfield,no-tests,legacy-tally,hub}/**` and `U/*proof_drivers*`; it edits no file of
  another unit. `flags-duties` writes the 24 method files, `AL`, `T/lint/checks.toml`, `SK`, `SS`, `SF`,
  `E/{legs,run,probes/story}.py`, `e2e.yml`, `E/fixtures/{story-behind-flag/**,flag_layer.py}`,
  `E/flag_leg.py`, `TW/flag_*` and `U/*flags_duties*`. Nothing appears in both lists. `proof-drivers`
  reads only `LG.probe_for("pr", run_dir).env`, `RN.{claude_version, version_tuple, build_drift,
  plugin_source, MIN_CLAUDE_CODE}` and `ST.{ALLOWED_TOOLS, SPIKE_TOOLS}` from the three files
  `flags-duties` changes. None of the statements C1 to C3 changes any of those reads.
- **O-DRIVER, one caller.** origin-proof's `PB` hunk (`RP` 3.2) puts `origin_driver.before` and `after`
  inside `run_attempt` and stores `origin` on the entry of the attempt's own `n`, with
  `expects_run=bool(probe.workflow)`. Every proof session is a `run_attempt`, and each turn's probe
  carries D2's `workflow`, so `proof-drivers` needs no call of its own. `extra_argv` is appended at
  the end of `_command`, which is where `--resume <id>` must go.
  `flags-duties` C1 adds its check in `probe_for` before the last `return`. origin-proof's changed
  `return` statements put `check_origin_driver` at the end of each list, so that check stays last
  (`lg::probe`).
- **Every name at the base, as quoted.** All of these exist in the quoted form:
  `PB.refused_step_calls`, `project_slug`, `run_record` and `is_survey_payload` (public aliases);
  RN's five public names; `LD.{make_ready, REMOTE_ADDRESS, LoadFailed, LoadRefused}`;
  `control.{seed, read, set_checks}`; `decisions.parse_decide`; `cycles.closures_list`;
  `detection.detect_values`; `G/planlib.lacks`; `vsdd import --dry-run --auto-allow` (`import` alone
  is person-only); `vsdd init --auto-allow` (only `--fresh` is person-only);
  `INTENTS = (feature, enhancement, bug-fix, ...)`; `AF.{listed_methods, section, ROSTER_AGENTS}`;
  `check.design_path`; `SS.{AUTHOR_TYPES, M3}`; `runStory`, `runPlan`, `runSpec`; the step-result
  kind `other`; and `payload("UserPromptExpansion/decide")`. The double's `update_state` writes under
  `fcntl` locks, so D4's `set_checks` while a session runs is safe.
- **The seventh leg is held where it must be.** `T/lint/test_e2e_story_workflow.py` requires the
  `story` matrix to equal `tier.py --list-legs`, which prints `legs.LEGS`. C4 is therefore required,
  and it is sufficient. The landed test `test_flags_and_leg_of_round_trip` walks `LEGS` through
  `_flags_values`, `values_of` and `leg_of`. C1 changes all three, so the round trip holds for
  `behind-flag`. No landed test builds a namespace without the new attribute.
- **Bounds.** The 24 files hold 25 to 34 lines. The bounds in `UL` are 60 and 120 lines. A section of
  at most 12 lines fits everywhere, and no bound changes. `hand-commits` adds 3 lines to
  `review-story-diff`, and 28 + 3 + 13 lines stays well inside 100.
- **`review-story-diff`.** Both plans and `RESOLUTIONS-team.md` agree on the order: `## Feature
  flags`, then hand-commits' section, then `## Do not`. Whichever unit is cut second syncs.
  L-FLAG's clause (b) only asks that the section stands between `## Steps` and `## Do not`, so both
  cut orders give the same file.
- **L-FLAG's row** carries `open = ""`, as `RESOLUTIONS-tree.md` item 5 requires of `lint-close`
  part B. `lint-close` keeps `AF.listed_methods` and `section` (its D11 moves only tables). FDL reads
  `tables/` and `topics/`, and `release-tools`' `MANIFEST.toml` copies both directories.
- **F-APPROVE against FY.** `make_ready` opens `spec` with a digest only, so `flags-lifecycle`'s
  `confirmation` finds nothing to confirm and the loader's plain `approve` stands. FY then opens the
  decision again with `files` and `accepted` and settles `approve flags=named`. That is the path
  F-APPROVE asks for.
- **What survives a close.** Evidence is pruned when a unit or cycle closes, and `local/runs/` is
  pruned when a cycle closes (`cycles._prune_runs`, `_prune_evidence`). `proof-drivers`' `kept/` copy
  answers the first. `flags-duties`' `FG` reads step records, whose gate entries survive a unit's
  close (`_stored_gates`), and no cycle closes in the story tier.

## Findings

### WG6-duties-1 (blocker): `proof-drivers` does not hold the record and scripts its wave-7 consumers were written against

Plans: `proof-drivers` (3.2, 3.3, 3.4, D5, PD-2, questions 2 and 5); against `../wave-7/RESOLUTIONS-proofs.md`
2 item 1 and 3.1 (N1 to N12), on which `proof-green` and `proof-brown` rest.

The wave-7 integrator read `proof-drivers.md` as it stood at 00:57. The integrator marked six rows
**asked** and wrote "Into `../wave-6/proof-drivers.md`, before the unit is cut". The plan of 01:13
holds none of them, and three contradict its current decisions:

- **N3.** The record has no `commit`, the 40 hex of the tree `plugin/` was copied from. Both
  proofs' `record` checks and their rerun rule (`RP` 3.4) read it.
- **N8.** `RC.KEEP` is `("evidence/**/*.json",)`. A release prunes `local/runs/`, so the step records
  that `proof-green`'s `escape_rate` reads are gone by the end of the run.
- **N9 (a) and (b).** D5 gives the `empty` recipe a bare origin. `RP` plans no remote (a question for
  the user, `RP` 2 item 6 a). `green`'s phase `build` has no `session /vsdd-factory:drive` opening
  row. As planned, `decide brief approve` is therefore typed into the `brief` session (the newest
  one that ended by itself). No driver is paused there, so the next iteration meets `next.kind
  workflow` and plays row 5, a `drive` row. `proof-green`'s `sessions` check fails on any `drive`
  row, so the driver's own design fails that check on every run.
- **N10.** The known lint finding is in `tally/spread.py`, the file the `brown-ingest` bug fix edits
  (`spread([])`). No SARIF report and no `config set` rows exist. `proof-brown`'s B1 and B2 then read
  "not measurable": a lint part of mode `exit` cannot fail a gate, and the inherited finding can
  vanish with the fix.
- **N11.** There is no act `commit` (PD-2, question 5). `proof-brown`'s B3 has no turn to read, and a
  script row that names the act is refused with exit 2.
- **N12.** The condition grammar (`condition=`, `next=`, `open=`, `cycle=`) cannot say "the wave has
  closed". `brown-hub` cannot be stopped where `RP` plans to stop it (verify ends `blocked` at a hub).

Also unfixed: the value of a script's `proof` key (N2 needs `proof` to be the script's name:
`green`, `brown-ingest`, and so on), and the PBF sentences `RP` gives this unit (run 1's SARIF and
pushed-commit sentence, run 4's "one `ingest` run measures a baseline for each").

Failure: if `proof-drivers` is built as planned, `proof-green` and `proof-brown` cannot be built to
fit. Their cross tests skip on each asked row, and on a real run `sessions` fails, while `record`,
`escape_rate`, B1, B2, B3 and B9 read not measurable. That forces a second build of `proof-drivers`
after its review.

Resolution: the close folds `RP` 2 item 1 into `proof-drivers` before its cut:
- add `commit` to 3.2;
- add `runs/**/*.json` to `KEEP`;
- in `green`, the `empty` recipe gets no remote (the user rules on item 6 a; D5 is rewritten to the
  answer, with the double kept on `PATH` and not called), and phase `build` ends with `session
  /vsdd-factory:drive` expecting `open=brief`;
- the `brownfield` lint finding moves to a file no request names, the lint command writes a SARIF
  report, and two `terminal vsdd config set` rows follow `setup`;
- add `commit` to `DR.ACTS`, which closes PD-2 and question 5;
- add a condition kind for a closed wave;
- `SC.load` refuses a script whose `proof` is not its file's stem.

The plan is at 27,978 bytes, so these rows need a resolutions file beside it. The close also
rewrites the group row of section 2 as `RP` 2 item 2 asks ("each driver's command and the record it
leaves").

### WG6-duties-2 (major): `--until next=workflow:/vsdd-factory:wave` can never hold

Plan: `proof-drivers` 3.3 (the condition `next=<kind>[:<command>]`), D2, section 8.

`vsdd status --json` prints `next.command` as the bare word: `route._workflow("wave")` gives
`{"kind": "workflow", "command": "wave"}` at the base, and so does `topics/status-report.md`'s example.
D2 takes "the bare name of `next.command`", as if a prefix had to be stripped there. Nothing says
how a condition's `<command>` is compared.

Failure: built literally, `sc::grammar` accepts the rehearsal's `--until next=workflow:/vsdd-factory:wave`.
The condition never holds, so `C green` drives on through the waves, `verify` and `release` until
`done` or a stop, and spends up to `green`'s total (60 dollars cheap, 250 roster) with nothing
printed about the condition. `RP` N12's new condition would carry the same ambiguity.

Resolution: one rule, written in 3.3. `<command>` is compared with `next.command` exactly as status
prints it. `SC.load` and the `--until` parser refuse a `<command>` that holds `/` or `:`, with the
remedy "status prints the bare name: write next=workflow:wave". `sc::grammar` gains that case, and
section 8's line becomes `--until next=workflow:wave`.

### WG6-duties-3 (minor): `wave-6/ORDER.md` 1.1, section 3 and `../ORDER.md` 4 still describe a different `proof-drivers`

Plan: `proof-drivers` D6, D7, 4.3 ("The earliest cut").

`wave-6/ORDER.md` 1.1 says `proof-drivers` takes `SM.runner` and its recipes, `SM.runner.EVERY_SESSION`,
`E/kills.py`'s `kill_watch` and `load`'s `extra`. Section 3 hands it "`load`'s `extra` for the proofs'
fixtures". The plan uses none of them: D7 has no smoke runner, D6 has no `load`, and it has no kill.
The across-groups item "`check.py e2e-smoke` and the proofs' drivers on one smoke runner" is answered
no. `../ORDER.md` 4 makes the unit After `e2e-smoke, hub-run, wf-release, origin-proof`. The plan cuts
the whole unit when `origin-proof`'s builder is done: `hub-run` and `wf-release` become names only,
and "the hub part ... is owed at the meeting with `hub-run`, or is cut as a second unit".
`../ORDER.md` 6 moves After only by a change of that file.

Also, the planner's report says `flags-duties`' overlay is "laid through `load`'s `extra`". It is not:
an extra cannot replace `S-1.01.md`, lays no product file and gives no typed approval, and
`flags-duties` loads it by name through `FY.load` over `LD.load("story-behind-flag", ...)`. This has
no code consequence. The plan body says only "disjoint".

Failure: the launch reads 1.1 and the After list, and the cut and its sync are made against
promises the plan does not take.

Resolution: the close rewrites `proof-drivers`' row of 1.1 to what it takes (`PB.run_attempt`,
`extra_argv`, the entry's `origin`, `OD.judge`, `LG.probe_for("pr").env`, RN's public names). It
closes section 3's `extra` item as "not built: the proofs' shapes are built without `load` (D6)",
answers the across-groups item (the shared parts are `run_attempt` and e2e-smoke's D6 count:
WG6-duties-7), and writes in `../ORDER.md` 4 either the reduced After list with `pj::hub` skipping,
or a second unit for the hub half. The planner's report sentence on `extra` is corrected.

### WG6-duties-4 (minor): `sample-project.md` has no editor, and three overlay grammars share `E/fixtures/`

Plans: `proof-drivers` 2 (overlay format), 3.4, PD-1; `flags-duties` 3.5, FD-3.

Neither unit edits `SP/packaging/sample-project.md` (E1's page). `proof-drivers` writes PD-1 and
`flags-duties` writes FD-3 for it, and E1's unit `e2e-smoke` (wave 4, not cut) edits the same page
first. After wave 6 the page still lists its five shapes by description only. It names no
`legacy-tally`, no `story-behind-flag` and no loader of either, and still says "`--local` is the
only form built".

`E/fixtures/` will then hold three `overlay.toml` grammars:
- `LD`'s: `story`, `cycle`, `plan.waves`, `factory/**`;
- `proof-drivers`': `base`, `remove`, `remote`, `[files]`;
- `flags-duties`': `LD`'s, plus a `product/` that `LD` ignores.

`LD._resolve_overlay` accepts any directory there that holds an `overlay.toml`. `load.py brownfield
<dir> --local` therefore makes the sample, runs `init`, and only then fails "the overlay holds no
factory/ directory": exit 1 after work, where an unknown overlay is refused with exit 2 and nothing
made. `proof-drivers`' grammar also has no key for what 3.4 does with `legacy-tally`, whose state
goes to a parentless `factory-artifacts` commit and not into the tree. The builder would have to
invent that key.

Resolution: the close gives `proof-drivers` one hunk of `sample-project.md`, after `e2e-smoke`'s. The
hunk names the shapes (`empty`, `brownfield`, `no-tests`, `hub`, `legacy-tally`), states 2's format,
and adds `story-behind-flag`'s sentence written from `flags-duties` 3.5 and its loader. That closes
FD-3's sample half; its tier half stays with E2. `proof-drivers` names its file `recipe.toml` (or
`shape.toml`), so that `LD`'s existing "holds no overlay.toml" refusal answers for a proof's shape,
and it gives the format a key for state files (for example `[state]`, destination = source,
committed to the state branch).

### WG6-duties-5 (minor): `proof-brownfield.md` run 3 is rewritten before the user answers

Plan: `proof-drivers` 2 ("Spec files"), question 4.

The plan rewrites PBF run 3 to "An import fixture in the shape of a pre-1.0 project, synthetic: no
content of a real project is committed", while its own question 4, whether to cut it from a project
of the user's, is open. The fixture's shape is `importer_layouts.LAYOUTS["in-flight"]`, the
importer unit's own test layout. Run 3 would then show the importer on its own fixture, not "a
project on the old plugin" (`BLUEPRINT.md` 3.4's route, which PBF names).

Failure: the unit lands a narrower proof in the spec before anyone has ruled on it, and E4 passes
on it.

Resolution: build `legacy-tally` as planned, as the stand-in and the rehearsal's fixture. Leave PBF's
run-3 sentence as it stands until the user answers. The close puts the question to the user with
`RP` 2 item 6, and the hunk lands only on a "synthetic" answer.

### WG6-duties-6 (minor): O-DRIVER over a chain of sessions, and the exits that read it

Plans: `proof-drivers` 3.1, 3.2 (`origin`), 1.4 row R; `origin-proof` 3.1 (`judge`); `RP` 3.2 (`driver_ok`).

`OD.judge` was written for one attempt's sessions. It answers `passed` only when the last verdict is
`passed`, and `unmeasured` when the last is `not_applicable` and an earlier one is not. A resumed
session's `attempt-<n>/platform` is the whole session folder, so a `reply` into a session that never
launched a workflow (the `brief` session, a `setup` reply) is `not_applicable`. A run, or a
`--until` stop, whose last session turn is such a reply therefore reads `unmeasured`.

The plan exits 0 on "`passed` or `not_applicable`". `RP` 3.2's `driver_ok` requires `passed`, and
`RP` N6 says "O-DRIVER passed". The `--until` row of 3.1 states no O-DRIVER condition, while 1.4 R
says never exit 0 on `failed` or `unmeasured`.

Failure: a builder can exit 0 on `--until` over an `unmeasured` chain, or exit 1 on a clean run that
ends with a reply, and `driver_ok` then disagrees with the driver's own exit.

Resolution: 3.2 states the fold. Either `OD.judge` over the session turns in order, with the exits
of 3.1 requiring `passed` (as `RP` reads them), or a named fold that skips trailing
`not_applicable` turns. The `--until` row requires the same. `dr::origin` gains the case of a run
ending on a reply.

### WG6-duties-7 (minor): one definition of a prompt count, and turn-local fields

Plans: `proof-drivers` 3.2 (`denials`, `refused_steps`); `e2e-smoke` D6; `RP` WG7-proofs-9.

e2e-smoke's D6 defines a leg's prompt count as `len(permission_denials) +
len(PB.refused_step_calls(attempt))`. `proof-drivers` records both parts, but `refused_steps` covers
"the session so far": a resumed session's `platform/` holds every earlier turn's step transcripts.
`runs`, by contrast, is "new in this turn".

Failure: summing a run's turns counts every resumed session's step refusals again on each resume.
`proof-green` already found this and wrote its own reader (WG7-proofs-9). The smoke tier's count
and E3's count are then two quantities with one name.

Resolution: record `refused_steps` as the refusals new in this turn, counted once by agent id and
`tool_use_id`, as `runs` is. Name e2e-smoke's D6 in 3.2 as the definition this record follows.

### WG6-duties-8 (minor): a typed decision the settle function refuses has no row

Plan: `proof-drivers` 5.2 (rows 4 and 6, `no_progress`).

When the decisions rule refuses a typed `/vsdd-factory:decide` (once `flags-lifecycle` stage 2
lands: F-APPROVE's `flags_needed`; or a stale digest, or `bad_key`), the hook blocks and the session
ends at zero turns with the reason (item 46; `skills/decide.md`). The decision stays open, row 4
types the same answer again, and the run stops `no_progress`. Its `resume` is `C <proof> --dir D`,
the command that repeats the refusal, and the reason is not in `stop`. The case is reachable from
this group: `flags-duties`' `architecture` section decides when a spec approval needs `flags=`.

Resolution: after a row-4 `reply`, if a decision with the same id is still open, the run stops
`needs_person`. `detail` holds the hook's reason (from the result or stderr), and `resume` holds the
`--say '/vsdd-factory:decide <id> <answer>'` line. Add a case to `dr::stops`.

### WG6-duties-9 (minor): two base facts the driver needs before its first act

Plan: `proof-drivers` 3.1 (run directory), 3.3 (`terminal`), 4.1.

`<run>/plugin/` is made only inside `PB.run_attempt` (`_plugin_copy`). `brown-import`'s first act is
`terminal vsdd import ...` through `<run>/plugin/bin/vsdd`, which does not exist before any session.
Separately, `run_attempt` reads `run.json` and calls `record["attempts"].append(...)`. A `run.json`
that the driver "writes first with its `tier`", without `attempts`, raises `KeyError` on the first
session.

Resolution: `run.py` makes the plugin copy before the first act, by PB's own rule (a public alias
asked under PD-4, or `_plugin_copy` cited by name). It writes `run.json` with every key of
`PB._run_record`'s default (`tier`, `budget_usd` 0, `claude_version`, `attempts` [], `cost_usd`,
`warnings`). Add a `cm::paths` case for a terminal-first script.

### WG6-duties-10 (minor): `fix_red_reads_junit` picks its chores by an absence

Plan: `proof-drivers` 3.5; finding `P3REQ-02` part 4.

`chores` are "the closures with `delivery.merged_sha` and no red record", and `reds` are every
subject's newest red record. A delivered story that is not a readiness chore and has no red record
is counted as a chore. A readiness chore that did run red is not counted, so its own red must then
descend from every chore, including the CI chore merged after it.

Failure: false fails or false passes, on a check meant to show that the fix story stood on the
harness.

Resolution: take `chores` from the story files: kind `chore` with an implement method of
`planlib.READINESS`. Take `reds` from the change stories of the same cycles (kind `feature` or
`fix`). Every other rule stays, and `jr::examples` gains one case of each.

### WG6-duties-11 (minor): part C of `flags-duties` must stand over part A

Plan: `flags-duties` 4 ("Earliest cut"), 8.

C is cut "when those of `flags-lifecycle` (stage 2) and `origin-proof` are done; it needs nothing of
B". The plan does not say C stands over A. C's real story run delivers S-1.01 behind the flag
`median`. That needs the story-writer, test-writer, implementer and adversary to carry their flag
duties, and those duties are A's sections. Without them, F-STATES' tokens and `flag-off:median` are
never written. The stand-in (`lg::stand_in`) does not show this.

Failure: C's first real run fails for want of A, which costs another real run after a sync.

Resolution: C is cut above A. Its real story run and its `tier.py --legs behind-flag` run are made
with A below.

### WG6-duties-12 (minor): part C's three story-path hunks, stated closed

Plan: `flags-duties` 3.5 (`FY`), C2, C3.

`RN._load_problems` catches `LoadRefused` and `LoadFailed` of `tests.e2e.fixtures.load` only. The plan
gives `FY` "`LoadRefused` ... `LoadFailed(step, reason)`" without saying that these are `LD`'s own
classes. Classes of its own would turn a refused flag load into a traceback. C3's `_leg_overlay`
joins the run record's `leg.overlay` into a path that `check_integration_holds_change` then runs as
Python. R2 refuses an unknown overlay only on the command line, so an edited or foreign `run.json`
reaches the join.

Resolution: `FY` raises `LD.LoadRefused` and `LD.LoadFailed`, and C2's test runs one refusal through
`RN`. `_leg_overlay` answers a value only when it is a member of `LG.OVERLAYS`, else `NotMeasurable`
("not measurable: unknown overlay <x>"). Add one break for each.

### WG6-duties-13 (minor): paths beyond the rows, and the seventh leg's count elsewhere

Plans: both; `RP` 2.2 and 3.4.

`proof-drivers` writes paths that its row and the fence do not cover: `E/briefs/tally.md`,
`E/fixtures/legacy-tally/**` (a fifth fixture, where the fence names four further shapes), its
`U/` files, and hunks of PG and PBF. It asks for none of them. `flags-duties` does ask for its own
(question 3): `E/fixtures/flag_layer.py` and `E/flag_leg.py` (new files in `e2e-story`'s directory),
the `U/` files, and the hunks in `SS`, `SF`, `RN`, `PS` and `e2e.yml`.

The leg `behind-flag` is a seventh story leg. `release-tools` writes "the six story legs" into
`plugin-release.md` (`RP` 2.2's table), and every release now runs that leg too: about a dollar and
one 12-minute attempt. FD-3 names only `e2e-story-tier.md` and `sample-project.md`.

Resolution: the close writes all of these lines into `paths.txt`. FD-3 also names `plugin-release.md`'s
count, or that sentence is made count-free, and the close records the cost per release.

### WG6-duties-14 (minor): real runs planned inside wave 6

Plans: `proof-drivers` 8 ("Rehearsed before wave 6 is whole"); `wave-6/ORDER.md` 1 ("the proofs' drivers
are code that the orchestrating session runs in wave 7").

The plan schedules three paid rehearsals on the stack's top before wave 6 is whole. `RP` 4.1 and
5.1 plan wave 7's own rehearsals with `proof-drivers` built. The first rehearsal is also the probe
of question 1 (a plain reply by `--resume`), which no record gives.

Resolution: the orchestrating session rules on when the rehearsals run and how many, and whether
`proof-drivers`' and wave 7's are one series. The probe goes on the list of probes not shown, as
`RP` 2 item 7 already does.

## Building them

- **At the same time:** `proof-drivers` beside any part of `flags-duties`. They share no file.
  `proof-drivers` reads only names in `legs.py`, `run.py` and `probes/story.py` that C1 to C3 leave
  unchanged, and each sync is trivial.
- **In order:**
  - `origin-proof`'s builder done, before `proof-drivers` and before `flags-duties` part C. Both
    are cut from its built tree.
  - `flags-duties` part A before part B (B is cut from a join over A) and before part C
    (WG6-duties-11).
  - `proof-drivers` amended with `RP` 2 item 1 before its cut (WG6-duties-1). `proof-green` and
    `proof-brown` come after it.
  - In `review-story-diff`, `hand-commits` and `flags-duties` may come in either order; the second
    syncs.
  - `lint-close` part B after `flags-duties`' builder (A's rows in `UL`).
  - `proof-drivers`' hunk of `sample-project.md` after `e2e-smoke`'s (WG6-duties-4).
