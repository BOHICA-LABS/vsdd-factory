# Seam review of wave 7, group Platform proofs

Units: `proof-green` (package E3) and `proof-brown` (package E4). I read both plans in `wave-7/` in
full. Beside them I read `../SHARED-FILES.md`, `../ORDER.md` sections 4, 6 and 7, and `wave-7/ORDER.md`
in full, including the planning-groups row for Platform proofs. `wave-7/paths.txt` is not written yet.
So "inside another unit's lines" is judged against the fence of `wave-7/ORDER.md` 1 and the Owns column
of `../ORDER.md` 4.

For the seams with units outside the group I read:
- `wave-6/ORDER.md` in full. Its 1, 1.1 and 2 are what `proof-drivers` will be planned from. No
  `wave-6/proof-drivers.md` exists.
- Of `wave-5/origin-proof.md`, 3.1 to 3.3 and its rows for `E/probe.py`.
- `wave-4/e2e-story.md` 3 (the public names of `E/probe.py`) and `wave-4/e2e-smoke.md` D6.
- `wave-4/wf-wave.md` (the step `integration-r<k>`), `wave-4/release.md` 1.2, and
  `wave-4/RESOLUTIONS-gates.md` Q2 (the `release` row of `BL.SOURCES`).
- Of `wave-4/hub-state.md` and `wave-4/hub-gates.md`, the parts of `P3REQ-05`. Of
  `wave-7/proof-team.md`, its passage paragraph and its order of the three proofs.

The spec pages I read are `packaging/proof-{greenfield,brownfield}.md`, `packages/E{3,4}.md`,
`records/cycle.md`, the T-NOTICE row of `tables/team-delivery-checks.toml`, `commands/survey.md`, the
platform index, and items 69 and 102.

The code is the trunk commit `df1669a3`, read with `git show`. I opened these files:
- `E/probe.py`, almost all of it: `Attempt`, `Evidence`, `OPTIONS_DEFAULTS`, `run_attempt`,
  `collect`, `run_checks`, `GENERAL_CHECKS`, `_command`, `_attempt_from_dir`, `_copy_platform`,
  `_is_survey_payload`, `_refused_step_calls`, `_event_lines`, and the public aliases at the end.
- `S/decisions.py`: `KINDS`, `decisions_list`, `decision_open`, `settle_decision`, `_stale`.
- `S/digests.py` (`RELEASE_REF_RE`) and `R/decisions.py` in full.
- `S/cycles.py`: `cycle_open`, `cycle_close`, `_prune`, `_prune_runs`.
- `S/steps.py`, `S/verdicts.py` (`PERIMETERS`), `S/toolchain.py`, `S/surveys/{plan,routes,feature}.py`,
  and `S/survey.py::_success`.
- `G/baseline.py`: `SOURCES`, `create`, `read`, `load`, `judge_findings`, `_contracts_items`.
- `G/gate_wave.py`, the round writer and `_trim_rounds`. `G/planlib.py`: `READINESS`, `lacks`,
  `_ci_required`. `D/checks.py::ci_required`.
- `V/events.py`, `S/cmd_init.py` (`--auto-allow`), and the `auto-allow` row of `V/config.py`.
- The schemas `finding`, `review-data`, `step-result`, `survey`, `status`, `route-data` and
  `cycle-record`.
- The sample project's `factory.toml` and `tools/lint.py`. The builders `U/story_ready.py`,
  `E/fixtures/load.py::make_ready`, `U/{gate_plan_project,importer_layouts,baseline_project,wave_project}.py`
  and `U/fixtures/e2e/fake_claude.py`.

In the ledger I read `P3REQ-02`, `P3REQ-03`, `P3REQ-05` and `AU-P2-12`. I also read
`rewrite/findings/triage/widen-wave7.json`, which holds `D33-30` and `ORCH-7` and nothing of this
group.

## What fits

Most of what both plans read at the base exists in the form they quote:
- Green: `PB.{collect, run_checks, Result, refused_step_calls, event_lines}`. These four are public at
  the end of `E/probe.py`.
- Green: `DE.decisions_list` and the record's `settled_by` / `settled_by_session`. `settle_decision`
  writes `session` when a session id is given.
- Green: `decision.recorded (decision, choice)` from `R/decisions.py`, and `workflow.launched (run,
  workflow, resume, keys)` from `R/script_origin.py`.
- Green: `TC.{TOOLCHAIN_REL, toolchain_plan, toolchain_apply}` with `{state, lines, text, error}`,
  `CY.cycle_close(project, cycle, *, version=...)`, `VD.PERIMETERS`, and the finding schema's `key` and
  `scope` (`unit`, `integration`, `system`, `spec`).
- Brown: `BL.read`, `Baseline.parts[*].{mode, count}`, `.contracts` (an id of 24 characters or fewer
  verbatim, else `BL.ident`), and `PL.{stories_of, stored_delta, impl_method, admitted_by, READINESS}`.
- Brown: `READINESS` is `{scaffold: repo-setup, harness: toolchain, ci: ci}`. `D/checks.ci_required`
  is there, and `lacks` uses it.
- Brown: `WT.{is_ancestor, target_head}`, `RU.runs_list`, and the run record's `repository`.
- Brown: the wave round `stages["gate-r<k>"] = {state, sha, run, round, failed, findings}`, with a key
  ending in `/<check>`.
- Brown: the route's `{kind: workflow, command: feature, args: {request}}` from `_no_cycle`.
- Brown: the route enum `["", standard, trivial, bugfix, hotfix]` behind `FAST`.

Both scripts can import as `tests.e2e.proofs.*` without an `__init__.py`, as green 4.4 (a) shows,
provided each sets up `sys.path` the way `E/tier.py` does. Neither plan changes story-path code, a
rule, a workflow script or an agent file. Both ship 0 bytes. Neither commits anything of a real
project: run directories are under `~/.cache`.

The two units share no file and no function. Their only common name is the key `proof` of the
driver's `proof.json`.

## Findings

### WG7-proofs-1 (blocker): the driver record both check files read has no provider, and its two definitions do not agree

**Plans:** proof-green, proof-brown.

Both check files are built on a record that `proof-drivers` (wave 6) leaves. That unit has no plan.
`wave-6/ORDER.md` 1.1 gives it none of what these plans need. Each consumer wrote its own need list,
and the two lists use different numbers for the same things:
- Green N2 is `proof.json`. Brown's `proof.json` is part of its N1, and its N2 is the SARIF lint
  overlay.
- Green's `proof.json` has `{proof, commit, tier, marks}`. Brown's adds `run`.

Several needs are driver behaviour, not names. If `proof-drivers` is planned without them, these
assertions can never be measured:
- **Green N4**, `marks.start_config` (the text of `factory.toml` before the first session): needed by
  `config_by_code`.
- **Green N5**, `marks.status["<n>"]` and a copy of `local/runs/` after each attempt as
  `attempt-<n>/runs/`: needed by `route_done` and `escape_rate`. The copy is needed because the release
  prunes the runs.
- **Green N6**, wave sessions with no `--allowedTools`. `_command` already drops the pair when the
  probe names no tools.
- **Brown N2**, run 1's overlay with `[commands] lint_report` in SARIF. The sample's `tools/lint.py`
  writes no SARIF and its `factory.toml` has `lint_report = ""`. A lint part of mode `exit` that
  failed at the baseline "cannot fail this gate" (`BL.judge_findings`), so B1 and B3 cannot pass
  without this.
- **Brown N3**, the `marks.new_lint.sha` commit.
- **Brown N4**, a fixture with two recovered contracts, one of them untouched.
- **Brown N5**, a remote, then a released first cycle, then a second request in run 2.
- **Brown N6**, `marks.after_import.next`.
- **Brown N7**, one bare `/vsdd-factory:ingest` in run 4.
- **The driver command lines.** Brown pins `--run <n> --tier cheap --dir ... --total <cap>`. Green
  names only `--tier cheap`.
- **The stand-in run.** Green needs "the driver on its scripted stand-in". Brown's N9 asks for "a named
  function or command that leaves a run directory from its stand-in".

As things stand, each check file can be built against names, but the units will not fit when they
meet. `proof-drivers` will be planned from a `wave-6/ORDER.md` that lists none of this.

**Resolution:**
- Write one record contract in `wave-7/ORDER.md` section 6, with one shared numbering (D1 to Dn). It
  covers:
  - the file `proof.json` and its keys for each proof (`run` for brown only);
  - each `marks.*` key, with its type and when it is written;
  - the snapshot directory;
  - the payload capture of every session;
  - each driver's command line;
  - the importable name of the stand-in run.
- Hand that contract to the planner of `proof-drivers` through a correction of `wave-6/ORDER.md` 1.1
  before that unit is planned. If `proof-drivers` is planned first, its plan's section 3 is integrated
  against the contract.
- Replace both plans' 3.2 and 4.2 lists with references to the contract's numbers.
- Brown's PB-1 (no SARIF in the sample) belongs in `proof-drivers`' plan as a built overlay, not in a
  wave-7 finding written after the driver exists.

### WG7-proofs-2 (major): who owns the E4 assertions and the sentences of the brownfield page

**Plans:** proof-brown.

`wave-6/ORDER.md` 1 still gives `proof-drivers` "E4's assertions of `P3REQ-02` part 4 and `P3REQ-03`
... and of `P3REQ-05` part 9". Its group row also gives it "what each proof asserts, as code a
stand-in can run".

`wave-7/ORDER.md` 1 moves `P3REQ-03` to `proof-brown`. It keeps `P3REQ-05` part 9 (run 4's fixture,
two existing repositories, the driver) and `P3REQ-02` part 4 with `proof-drivers`, unless the
orchestrating session rules otherwise. It says `wave-6/ORDER.md` "is corrected" for this, and it has
not been.

`proof-brown` then does three things that do not fit this split:
- It builds B11 as "`P3REQ-05` part 9" and records a `left-for-builder` outcome on that id. The id is
  held by `hub-state`, and that part is not ruled to `proof-brown`.
- It adds sentences to `SP/packaging/proof-brownfield.md` about run 2's second request (P3REQ-03), run
  4's single ingest (P3REQ-05) and run 1's SARIF report. These describe driver behaviour that
  `proof-drivers` builds in wave 6.
- It writes those sentences as wave 7's builder, after the driver is built. `proof-drivers`' planner,
  reading the page as it stands, plans no second cycle in run 2, so B8 (`P3REQ-03`'s E4 assertion)
  could never be measured.

Two units could end up building the same assertions and recording outcomes on the same ids.

**Resolution:**
- Correct `wave-6/ORDER.md` 1 and its group row before `proof-drivers` is planned. The drivers carry no
  assertion. `P3REQ-03`'s E4 assertion is `proof-brown`'s B8. `P3REQ-02` part 4 stays with
  `proof-drivers`.
- For B11, rule either that the assertion is `proof-brown`'s (`proof-drivers` keeping the fixture and
  driver half, each recording its own part), or that `proof-brown` drops its outcome line on
  `P3REQ-05`.
- Move the run-2, run-4 and SARIF sentences of the page to `proof-drivers`, or to the spec round, before
  wave 6 builds. `proof-brown`'s builder keeps only "The assertions are code: ...".

### WG7-proofs-3 (major): run 1's "a new lint failure fails a gate" rests on a commit made by hand, which the page says no run contains

**Plans:** proof-brown.

D2 and check B3 assume the new lint finding arrives as N3: a commit on the integration branch that
the driver makes by hand. That is a hand commit in the sense of decision D33. Wherever the target
branch has an upstream, T-NOTICE then does several things in both gates:
- records `hand_commits`;
- writes `hand.<sha12>.patch`;
- makes the commit an item of the review (T-ITEMS);
- prints it in the packet.

Its remedy is "a fix story, never a revert". The last paragraph of `SP/packaging/proof-brownfield.md`
says hand commits are proved in `proof-team` "and none of the four runs above changes". So D2
contradicts the page, and run 1 would take a path the page excludes.

B3 also hard-codes one reading: a failed `gate-r<k>` round with a `/lint` key at the mark or a
descendant, then a `done` round. But how the finding arrives is left as open question 1 to the drivers'
planner. If `proof-drivers` picks another way, such as a story gate, B3 reads "not measurable" on a
correct run.

At the base, `gate_wave._trim_rounds` also empties the `findings` of every round but the newest when
the closure nears its cap. The failed round B3 needs is never the newest. Brown's 4.4 ("the rounds of a
tracked closure stay") is not quite true.

**Resolution:**
- Settle the mechanism at the planning close. Write it in the page, with the D33 sentence amended if a
  hand commit stays, and in the contract of WG7-proofs-1.
- Make B3 read the mechanism chosen.
- A failed round whose findings were trimmed is "not measurable: findings trimmed", never a fail. If a
  hand commit stays, B3 may also accept the round's `hand_commits` naming the mark.

### WG7-proofs-4 (major): B4 asks that each cycle's baseline be `ingest`, which run 1's second cycle cannot meet

**Plans:** proof-brown.

Run 1 has two cycles: the standard feature through its release, then the bug fix. `surveys.feature.baseline_of`
names "the newest closed cycle with a `version`" before it falls back to `import` and `ingest`. At the
base it returns that `version`. `release` (wave 4) adds the third row of `BL.SOURCES`, which sends such
a value to the standing `release` baseline. `SP/records/cycle.md` says the same: a cycle's baseline is
"a release tag, an ingest or an import".

So the bug-fix cycle's `cycle.json` holds the first release's version, not `ingest`. B4 "each cycle's
baseline is `ingest`" fails on a correct run 1 and sends the fix round to the wrong owner (S3,
`FR/verify.py`).

**Resolution:**
- B4 passes when `first_release` is False in every verify answer and the cycle's baseline is non-empty.
- Optionally, it also checks `ingest` for the first cycle and the first cycle's `version` for the
  second, computed as `baseline_of` computes it, never retyped.
- The stand-in world opens the second cycle through `CY.cycle_open(..., baseline=<baseline_of>)`.

### WG7-proofs-5 (major): `feature_delta` expects a tag where the code writes a version

**Plans:** proof-green.

`feature_delta` passes when the feature cycle's `baseline` is "a tag". 4.4 (b) resolves
`refs/tags/v0.1.0^{commit}`, and break B10 is "the tag not resolved". At the base, `baseline_of`
returns the closed product cycle's `version`, `0.1.0`. With `release.tag_format = "v{version}"` the tag
is `v0.1.0`. If the check resolves the stored value literally, it fails on a correct E3.

The test cannot see this. The stand-in world writes the feature cycle by hand with `CY.cycle_write`,
so the builder chooses whatever value the check expects.

**Resolution:**
- Read the baseline as the code writes it. Resolve it to a tag through `release.tag_format`, accepting
  a value already in tag form.
- In `world`, open the feature cycle with `baseline=surveys.feature.baseline_of(root)` after
  `cycle_close`, not with `cycle_write`.
- Pin B10 to the mapping.
- "Runs in delta scope" can also read the feature survey answer's own `scope`. The survey sets it to
  `delta` exactly when the cycle has a baseline (`S/survey.py::_success`; `commands/survey.md`:
  `full` or `delta` for `plan` and `feature`). Brown's B4 can use the same reading where the verify
  frame sets it.

### WG7-proofs-6 (major): what a rerun after a fix repeats is two different rules, and both can leave a stale run standing

**Plans:** proof-green, proof-brown.

Brown maps changed files to runs with a closed list (`skills/setup`, ...: 1, 2, 4; ...). It ends with
"one that no changed file touches stands". Any file the map does not name then lets every run stand
without anyone saying so. Examples are `S/decisions.py`, `S/cycles.py`, `S/survey.py` and
`cmd_decide`.

Green diffs only the plugin copy against the new tree (`diff -rq R/plugin $W2/...`). That misses
changes to what the run executes outside the plugin: the driver, the overlay, `E/briefs/tally.md` and
`E/probe.py`. Its never-executed list also names "the hub's modules" by no path. And `__pycache__`
written into `R/plugin` shows as a difference.

Both claim to satisfy the one-commit rule of `../ORDER.md` 7 ("passed on one commit") while using
different tests.

**Resolution:** one rule for the three proofs, in `wave-7/ORDER.md` 1.1.
- Diff the run's plugin copy, and the files under `next/tests/e2e/` that the run used, against the new
  commit, excluding `__pycache__`.
- A run stands only when every differing path is on that proof's own closed list of paths it never
  executes, given by path.
- Otherwise the story run, then the run again.
- Brown turns its map into such a list. Green adds the `E/` side and spells out the hub's modules.

### WG7-proofs-7 (major): E4's `setup` sessions lack the scratch home the rule asks for, and which runs type `setup` is stated three ways

**Plans:** proof-brown.

`wave-7/ORDER.md` 3 and `wave-4/LAUNCH-NOTES.md` require that a run which types `setup` has HOME and
the Claude configuration directory in a scratch directory, and holds that nothing outside it was
written. Brown carries this only in rehearsal R1. Neither its 8.2 nor its list of needs on the drivers
carries it into the real runs.

The plans also disagree on which runs type `setup`:
- Brown's runs type it in 1, 2 and 4.
- `wave-7/ORDER.md` 2 and 3, and `proof-team.md`, say runs 1 and 3. Run 3 is `vsdd import`, with no
  `setup`.

They also disagree on whether `proof-team`'s passage reruns E4:
- Brown's map reruns 1, 2 and 4 on any change to `skills/setup`.
- `proof-team` says "E4's `setup` step is not run again", because the lines it changes are never
  executed.

On the commit that holds the passage, the second answer costs nothing. The first costs three runs,
about 95 dollars capped at the cheap tier.

R1's check of "nothing outside" hashes two files, `~/.claude/settings.json` and `~/.claude.json`.
`proof-team` checks for nothing newer than a stamp file. Brown's PB-2 ("a headless session cannot
answer `setup`'s scope question") is written before R1 answers that question.

**Resolution:**
- Add the scratch home (HOME, `CLAUDE_CONFIG_DIR`, the token in the shell) and the before/after check
  to the contract of WG7-proofs-1, as a need on `proof-drivers`, using `proof-team`'s stamp-file
  method.
- Correct `wave-7/ORDER.md` and `proof-team.md` to "runs 1, 2 and 4".
- Rule once whether the passage's change to `skills/setup` reruns E4. File-level diffing cannot exempt
  a hunk, so the ruling is written, not computed.
- Write PB-2 only if R1 answers no.

### WG7-proofs-8 (major): the plans contradict each other on what runs beside the three proofs, and on when E4 starts

**Plans:** proof-green, proof-brown.

On what runs beside the proofs:
- Green: "no unit set and no other real session runs meanwhile".
- Brown: "No more than six sessions at once while builds run beside them (item 102)".
- `proof-team`: the three "share the sign-in alone".

On when E4 starts:
- Green starts E4 only once E3's `spec` session has ended at the open `spec` decision.
- Brown starts E3, then E4's runs 3 and 2, then 1 and 4.
- `proof-team` starts M5-b, E3 and E4 together.

The orchestrating session gets three run orders for one commit. Load beside a three-hour session is
exactly what costs a rerun.

**Resolution:** write one run order in `wave-7/ORDER.md` 1.1. It states:
- the start condition of each proof;
- whether unit builds may run beside them, and how many sessions at once;
- that each run has its own directory, project, plugin copy and double state.

Both plans' 8.2 refer to it.

### WG7-proofs-9 (major): the prompt count can pass at 0 without measuring, and a resumed session's platform copy is counted again

**Plans:** proof-green.

`prompts_wave` adds each session's `len(result.permission_denials)` and `len(PB.refused_step_calls(attempt))`.
`refused_step_calls` reads only `attempt.transcripts`, the `platform/subagents/agent-*.jsonl` that
`_copy_platform` copies from the Claude home. A session folder that was not found, or a workflow agent
whose transcript is missing, adds 0. Against the default limit of 0, E3 then passes the count without
having measured it. Green's 5.1 makes "no `permission_denials` list" not measurable, but not a missing
transcript.

D2 adds a second problem. Every `decide` session resumes the drive session, so each attempt's
`platform/` is the whole cumulative folder. A refusal by a `spec` or `plan` step is counted again in
every later attempt, including the one that ran the waves.

**Resolution:**
- `prompts_wave` is not measurable when any `workflowProgress` agent of the attempt's records has no
  transcript. GC writes its own reader; `_transcript_missing` is an underscore name.
- Count each refusal once across the run, keyed by agent id and tool-use id.
- Attribute refusals to a session by the agents whose `step.recorded` lines fall in it.
- Add a break: a missing transcript reads 0 and passes.

### WG7-proofs-10 (minor): one record, two readers, two refusals

**Plans:** proof-green, proof-brown.

When `proof.json` is absent or is another proof's:
- Green exits 2 with M1 and writes nothing.
- Brown's `main` exits 1, with a report whose `record` check failed.

Brown asks the seam review to choose. Each module also writes its own reader of the same driver file.

**Resolution:**
- Both `main`s exit 2 with their M1 and write or print no report when `run.json` or `proof.json` is
  absent, has no object, or names another proof. Exit 1 is kept for a record of this proof whose
  checks failed or could not measure.
- Brown's `judge` may still return its object with `record` failed.
- `proof.json` gets one reader, named in the contract of WG7-proofs-1: `proof-drivers`', since it owns
  the file.

### WG7-proofs-11 (minor): the `CHECKS` shapes do not fit `PB.run_checks`

**Plans:** proof-green, proof-brown.

`PB.run_checks` calls `getattr(check, "fn", check)` and names a raising check `getattr(check, "name",
fn.__name__)`.
- Green's `CHECKS` is "a tuple of (name, fn) pairs". A plain tuple has no `fn`, so it is called as a
  function, and every check reads "not measurable: TypeError". `gt::clean_world` would catch this, but
  only after a build round.
- Brown's checks are bare functions named `check_<name>`. A raising check is reported as
  `check_baseline_lists_lint`, not `baseline_lists_lint`, so `failed` and `t::table` disagree.

**Resolution:** both modules define their own `namedtuple("Check", "name fn")`, since `PB._Check` is
an underscore name, and list their checks as such. Brown's `checks_for` returns those.

### WG7-proofs-12 (minor): brown's "a driver may count `checks_for(run)`" cannot happen

**Plans:** proof-brown.

Brown's 1.4 row 2 ("A driver's `PR.run_checks(evidence, BC.checks_for(n))`") and D5 offer the checks
to the driver. The driver is built in wave 6 and cannot import a wave-7 module, which is green's D1.

**Resolution:** drop row 2 and D5's clause. If kept, state that no driver imports `BC`.

### WG7-proofs-13 (minor): wrong sources and needs in brown's EARLY CUT

**Plans:** proof-brown.

- `PR.is_survey_payload` is public at the base. `E/probe.py` ends with `is_survey_payload =
  _is_survey_payload`, an `e2e-story` promise. It is not `origin-proof`'s. `t::delta` "skips without
  it" can never skip.
- N8 (`EP/__init__.py` "by code") is not needed. Green 4.4 (a) shows the namespace import works. Asking
  for it invites a builder to create a file of `proof-drivers`.

**Resolution:** cite the base for `is_survey_payload` and drop the skip. Drop N8; neither unit creates
`EP/__init__.py`.

### WG7-proofs-14 (minor): green's stand-in world refuses at its release decision

**Plans:** proof-green.

Test support step (3) calls `DE.decision_open(root, cycle="c-1", kind="release", ..., ref="main")`.
`decision_open` refuses `bad_digest` unless `ref` matches `^refs/[A-Za-z0-9][A-Za-z0-9._/-]*$` and the
digest is 40 or 64 hex. The release decision also reads stale when its `ref` no longer names that
commit.

**Resolution:** `ref="refs/heads/main"` and `digest=` the 40-hex head. Nothing moves the branch before
`settle_decision`.

### WG7-proofs-15 (minor): B2 checks "does not fail any gate" at the last round only

**Plans:** proof-brown.

B2 reads only the last `gate-r<k>` of each wave and verify closure. Two cases pass B2 although the
inherited finding failed a gate:
- an earlier round that failed on the inherited lint finding, then was waived or passed on a later
  round;
- a story's green gate that failed on it, then passed on retry.

That is weaker than the page's "does not fail any gate".

**Resolution:** B2 fails on any recorded failed round, in a wave, a verify, or a story closure's gate
stages, whose findings include a `/lint` key at a sha that does not descend from N3's mark.

### WG7-proofs-16 (minor): B5 passes when one untouched contract of several is uncited

**Plans:** proof-brown.

B5 passes when "one at least" untouched recovered contract stands in no story file. With more than one
untouched contract, a plan-coverage defect that asks for stories for all but one passes.

**Resolution:** use "every untouched recovered contract", or tie B5 to the fixture of the contract
(exactly one untouched, which then makes "one at least" mean "all"). Better still, read the plan gate's
own coverage items if its closure records them.

### WG7-proofs-17 (minor): B11's "one `ingest` run" rests on a hub fact nobody has fixed

**Plans:** proof-brown.

`hub-gates` names units `ingest.<repo>` (workflow `ingest`, subject `<repo>`). If the hub-level
ingest opens a run per member, `RU.runs_list(root, workflow="ingest")` lists more than one, and B11
fails on a correct run. Brown flags this to the hub planners but plans no fallback.

**Resolution:** count only the top-level run (`parent == ""`) with `repository == ""`. Name the fact in
the contract, or in `hub-run`'s promise, by the time `proof-drivers` closes.

### WG7-proofs-18 (minor): the two plans assume different cut points

**Plans:** proof-green.

Green's 8.1 ("Before: N1 to N6 fixed by name") and its EARLY CUT ("from the trunk") plan a cut before
the builder of `proof-drivers` is done. `wave-7/ORDER.md` 1 and 1.1 say both units are cut when that
builder is done and `close-out`'s rounds have landed, and that "no plan assumes" an earlier cut. Brown
plans the right point.

**Resolution:** green's 8.1 states the cut point of `wave-7/ORDER.md`. The early cut stays a question
for the planning close.

### WG7-proofs-19 (minor): the general session checks, and how a proof's verdict is formed

**Plans:** proof-green, proof-brown.

Green runs none of `PB.GENERAL_CHECKS` (`session_ended`, `named_workflow_ran`, `hooks_healthy`,
`tier_applied`, `caps`, `holdout_wall`), and its 1.3 does not hand them to anyone. Brown hands them to
`proof-drivers`.

Neither 8.2 says that a proof run passes only when both of these hold:
- the driver's own report is ok, meaning the general checks and O-DRIVER on every session;
- the checks file exits 0.

Green's exit 0 alone could be read as "E3 passed" with unhealthy hooks or a budget stop. Item 54: a
budget stop can exit 0 as `success`.

**Resolution:**
- Green's 1.3 names `proof-drivers` for the general checks.
- Both 8.2 sections define the proof's pass as the driver's report and the checks' exit 0.
- Green's `origin_driver` check stays, or is dropped as the driver's, by the same rule as brown.

### WG7-proofs-20 (minor): spec edits and paths outside the fence

**Plans:** proof-green, proof-brown.

The fence in `wave-7/ORDER.md` 1 gives each unit its checks file and its test file. Both plans also
write:
- a breaks table: `U/proof_{green,brown}_breaks.json`;
- a cross test: `X/test_proof_drivers__proof_{green,brown}.py`;
- a spec page: `SP/packaging/proof-greenfield.md` for green, `proof-brownfield.md` for brown. Brown's
  page is also written by `proof-drivers` first.

Green's paragraph fixes "above the limit given (0 if none) it fails" into the page while Q2 is open.
The weighing of auto-allow's limit is `close-out`'s, with H6 under `../ORDER.md` 7.

**Resolution:**
- The planning close writes four lines a unit into `paths.txt`, the spec page included.
- Green's sentence on the limit is written after the user answers Q2, or as "the limit the user set;
  0 until then".

### WG7-proofs-21 (minor): rehearsals run without O-DRIVER, and one has no origin evidence

**Plans:** proof-green, proof-brown.

Green's R2 and brown's R1 and R2 are hand-typed `claude -p` lines, not `run_attempt`: no hook capture
and no O-DRIVER. Item 107 is the reason O-DRIVER exists: a session ran a script of its own. Green's R2
"yes" names `workflow.launched` with the manifest's name, which is the origin verdict. Brown's R2 "yes"
names none.

**Resolution:** brown's R2 "yes" adds `workflow.launched` with `workflow: "ingest"`, or the run
record's `script` equal to the plugin's file. Both say the rehearsals carry no O-DRIVER until
`origin-proof` is on the tree.

## What can be built together, and what in order

- **`proof-green` and `proof-brown` can be built at the same time.** Their files are disjoint:
  - green: `EP/green_checks.py`, `U/test_proof_green_checks.py`, `U/proof_green_breaks.json`,
    `X/test_proof_drivers__proof_green.py` and `SP/packaging/proof-greenfield.md`;
  - brown: `EP/brown_checks.py`, `U/test_proof_brown_checks.py`, `U/proof_brown_breaks.json`,
    `X/test_proof_drivers__proof_brown.py` and `SP/packaging/proof-brownfield.md`.

  Neither calls the other's code. Their one common name, the key `proof` of `proof.json`, belongs to
  `proof-drivers`.
- **In order, across waves:**
  - Both come after the builder of `proof-drivers` is done, with `close-out`'s rounds landed. That is
    their After cell in `../ORDER.md` 4 and the cut point of `wave-7/ORDER.md` 1. They read its record,
    and their cross tests run its stand-in. The contract of WG7-proofs-1, and the corrections of
    WG7-proofs-2 to `wave-6/ORDER.md`, must stand before `proof-drivers` is planned, not merely before
    these two are built.
  - `proof-drivers` writes `SP/packaging/proof-brownfield.md` first, and `proof-brown` adds one
    sentence after it.
  - The three proof runs (E3, E4 and `proof-team`'s M5) happen on one commit, after both units and the
    driver have landed, in the single run order of WG7-proofs-8.
