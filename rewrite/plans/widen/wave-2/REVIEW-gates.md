# Seam review of wave 2, group Gates

Units: `gate-plan`, `baseline`, `gate-wave`, `wave-checks`, `delivery-pr`, `verdicts-rest`, `jobs-rest`.
I read all seven plans in full, together with `SHARED-FILES.md`, `ORDER.md` sections 1 to 4 and 6, and
`wave-2/ORDER.md`. `wave-2/paths.txt` does not exist yet, so each unit's ownership was checked against
the Owns column of `ORDER.md` section 4. For the seams with other groups I read the State plans
(`survey-plan`, `importer`, `config-set`, `schemas`, `team-core`, `status`), `rules-order`, `doctor`,
`agents-analysis`, `agents-architect` and `agents-support` where this group's plans cite them. The code
is the trunk commit `f8db295b`, read with `git show f8db295b:<path>`. `walls.toml` was read on
`widen/seam-1` (`49c010cb`). Nothing uncommitted in the checkout was used as a base. Paths are
abbreviated as in `ORDER.md`.

## Verdict

The seven plans do not fit together as written. There are six blockers:

1. `evidence_write` accepts only the gates `red`, `green`, `demo` and `review`. `gate-plan` and `gate-wave`
   need more gates, and the store's owner, `verdicts-rest`, plans no change (WG2-gates-1).
2. `wave-checks` and `gate-wave` plan two different check-table rows, and nobody adds the three rows to
   the table (WG2-gates-2).
3. `gate-wave` calls `baseline.apply`, which `baseline` does not provide (WG2-gates-3).
4. `gate-wave` calls `schedule.move_stories`, which `gate-plan` does not provide (WG2-gates-4).
5. Across groups, `survey-plan` needs `estimate` stored in the plan closure and gate functions called with
   subject `""`. `gate-plan` stores no estimate and uses the subjects `spec` and `plan` (WG2-gates-5).
6. Across groups, `importer` writes a baseline object that `baseline`'s schema rejects as corrupt
   (WG2-gates-6).

There are ten majors and eleven minors. The units' own files are disjoint. Once the close settles the
findings in `wave-2/ORDER.md` section 6 and `paths.txt`, five units can be built at the same time:
`gate-plan`, `baseline`, `gate-wave`, `delivery-pr` and `verdicts-rest`. `wave-checks` must come after
`gate-wave`. `jobs-rest` waits for the first real run, as it is already listed to. WG2-gates-12 may make
`delivery-pr` and `verdicts-rest` wait too. The order is at the end.

## Findings

### WG2-gates-1 (blocker): the evidence store refuses every gate but four, and nobody widens it
*Plans: gate-plan, gate-wave, verdicts-rest, baseline.*

At the base, `S/gate_evidence.py` line 89 refuses any other gate:
`if gate not in ("red", "green", "demo", "review"): raise StoreRefused("schema_invalid", ...)`.
- `gate-plan` writes records for `spec`, `plan` and `route`. It asks `verdicts-rest` for a public
  `GE.GATES` and answers `ok: false` until that exists.
- `gate-wave` writes a `wave` record on every pass. Its N3 says the change must be below the unit,
  because the write happens in the detached worker, where no test can stand it in.
- `verdicts-rest` owns the file. Its only planned change there is the `red` walk (D5).

So `gate-wave` cannot be built as planned. Every `plan schedule`, `gate plan`, `gate spec` and
`feature route` would answer `ok: false` on the stack. The evidence-record schema is open (`gate` is any
non-empty string), so only this Python check is in the way. `baseline` D11 works around the same check
("the store takes four gates and is fenced") and so writes no `ingest` record; see WG2-gates-7.

**Resolution.** One mechanical change, below every unit that writes a new gate:
- Add a public `GATES` tuple to `S/gate_evidence.py`. It holds the eleven names of `topics/gates.md`,
  plus `review`, plus `route` if WG2-gates-20 keeps it.
- `evidence_write` tests `gate in GATES`. `_LOOKUPS` stays as built.

Seam 2 is the natural carrier because it already sits below `gate-plan`, `baseline`, `verdicts-rest` and
`jobs-rest`. It would then also have to sit below `gate-wave`. Otherwise `verdicts-rest` builds it first
and `gate-wave` and `gate-plan` are cut above it. Either way it is written into `wave-2/ORDER.md`
section 6, and `X/test_verdicts_rest__gate_plan.py` tests it (or is dropped if seam 2 carries it).

### WG2-gates-2 (blocker): two row forms for the wave check table, and the rows are never joined
*Plans: gate-wave, wave-checks.*

**gate-wave (3.3).**
- A row is a line `("<name>", "<module>:<ATTR>")` between `# >>> wave checks` and `# <<< wave checks`
  in `gate_wave.CHECKS`.
- `treejob.load` resolves each row to a `Check(name, due, commands, judge, fix_group)`.
  - `due(scope) -> str`.
  - `commands(scope) -> Sequence[Cmd]`, where `Cmd.tree` is `SHARED`, or `OWN` for a tree of its own,
    `.worktrees/_tmp-<check>-<key>`.
  - `judge(scope, ran) -> Outcome`.
- The lanes script runs the commands. The table expects `("mutation",
  "vsdd.gates.checks.mutation:CHECK")` and two more rows.

**wave-checks (D1, 3.1 to 3.4, section 4).**
- A row is a plain triple `(name, due(inp), run(inp) -> dict)` in `checks.ROWS`.
- `run` starts its own commands through `inp.run(name, command, cwd) -> (int, str)`.
- `mutation` adds its own `worktrees.detached(..., "_tmp-mutation-<key>")`, the same name pattern that
  `gate-wave` creates and removes for `OWN` trees.
- It expects rows to run "at the same time". `JobContext.run` runs one command at a time, as `jobs-rest`
  keeps it.
- It returns `{check, state, reason, failures, findings, metrics}`. No `mutation.CHECK` exists, and it
  edits no `gate_wave.py`.

Neither plan writes the three row lines. `gate-wave`'s table therefore ships with `build`, `suite` and
`lint` only. A wave with a `ui` story, a facade story or `commands.mutation` set then passes its gate
without those checks. Absent rows appear nowhere in the result, and `metrics.skipped` names only checks
that are present but not due (see WG2-gates-25). There are also two finding builders
(`treejob.finding`, key `integration:<path>:<subject>/<check>`; `checks.finding`, key
`<category>:<path>:<check>.<clause>`) and two result shapes for `metrics.checks.<name>`.

**Resolution.**
- `gate-wave` 3.3 is the promise, because it fits the job layer (one `ctx.run`, one process group).
- `wave-checks` rebuilds its frame to it:
  - `mutation.CHECK`, `fidelity.CHECK` and `ui.CHECK` are `treejob.Check` objects.
  - `mutation.commands()` returns one `Cmd(tree=OWN)` with `{report}` substituted. Drop the unit's own
    `detached` call.
  - `judge()` reads the report and the `Ran` codes. `command_check` becomes a `judge` helper.
- One finding builder: `treejob.finding`, extended by the clause and owner that `wave-checks` 3.5 needs,
  or the reverse. The close names which.
- `wave-checks` is cut after `gate-wave` and adds its three row lines between the markers, as a
  sanctioned hunk of `G/gate_wave.py` in `paths.txt`.
- `X/test_gate_wave__wave_checks.py` uses `gate-wave`'s builder `U/wave_project.py`
  (`make(tmp_path, stories, wave, deps)`, `deliver(ns, story, files)`). Name that builder in section 6.

### WG2-gates-3 (blocker): `gate-wave` calls `baseline.apply`, which `baseline` does not provide
*Plans: gate-wave, baseline.*

`gate-wave` N2 proposes `vsdd.gates.baseline.apply(root, cycle, check, failures, *, cases=None,
output=None, rerun=None) -> (lines, flaky)`. `baseline` provides something else:
- `load(project, cycle)`.
- `judge_tests(part, first, second=None, *, reference=None, own=frozenset())`.
- `judge_findings(part, *, exit_code, now)`.
- `read_sarif(path, tree)`.
- `sarif_relative`.

Its findings work on SARIF identities read from `sarif:<path>` report keys, not on a command's output
file, and its tests need a `reference` report and an `own` set. `ORDER.md` 6 lists the seam as a promise.
The cited promise, `SP/schemas/baseline.schema.json`, is a stub that names no field. So the two plans
coded against two different promises. Neither plan says what `reference` and `own` mean at a wave.

**Resolution.**
- Fix `baseline` 3.2 and 3.3 as the promise. `gate-wave` writes its own private `gate_wave._baseline`
  over `load`, `judge_tests`, `judge_findings` and `read_sarif`, so no `apply` exists.
- State the wave's terms in `gate-wave` D7:
  - `reference` is the wave base's report (`gatelib.base_cases` at the 3.5 base).
  - `own` is the union of the `tests` of the wave's stories' red records.
  - The lint, format and scan parts read the `commands.<part>_report` SARIF in the integration tree.
- `X/test_baseline__gate_wave.py` stays.
- Until the comparison runs, `gate-wave`'s 5.1 row l (every failure counts, said in the result) is the
  safe default.

### WG2-gates-4 (blocker): `gate-wave` calls `schedule.move_stories`, which `gate-plan` does not provide
*Plans: gate-wave, gate-plan.*

`gate-wave` N1 needs two things of `gate-plan`:
- `vsdd.gates.schedule.move_stories(root, cycle, wave, stories) -> str`, a single `closure_update` that
  moves stories to the next wave. `gate-plan`'s `SCH` provides only `layer`, `wave_scenarios`,
  `estimate` and `work`. Without it, `--settle` (D10) cannot be built and every settle answers "the
  schedule is not built".
- `wave_scenarios(root, cycle, wave)` returning the sorted ids of the *active* scenarios.
  `gate-plan`'s D13 does not say that scenarios are filtered by status or sorted.

`gate-plan`'s own checks also clash with what `gate-wave` writes. `P-WAVES` fails `gate plan` when "the
stored waves differ from `SCH.layer` now". After a settle move, or once `gate-wave` admits fix stories in
`E-0` (which are in no wave), the next `gate plan` would call the schedule stale, and `plan schedule`
could lay the waves out again.

**Resolution.**
- `gate-plan` adds `move_stories` to `SCH` with `gate-wave`'s signature and refusal.
- `wave_scenarios` returns sorted ids of `active` scenarios only.
- `P-WAVES` and `layer` treat as fixed: stories placed by a move, and stories admitted by a run
  (`admitted_by` other than `plan`).
- `X/test_gate_plan__gate_wave.py` stays.

### WG2-gates-5 (blocker, across groups): `survey-plan` and `gate-plan` disagree on the plan data
*Plans: gate-plan (and survey-plan, State).*

`ORDER.md` 6 calls this seam "each other's data shape: promise, one cross test". The two plans disagree
on three points:
- **The estimate.** `survey-plan` section 4 says "`plan schedule` writes `waves` and
  `estimate = {stories, waves, agents}` into the `plan` closure". Its plan checkpoint reads
  `estimate.agents` against `stops.plan_ceiling_agents`, and its 5.1 refuses "No `estimate`: `ok` false,
  plan open". `gate-plan` puts the estimate in `metrics` only (3.4) and stores only `waves`. As planned,
  the plan checkpoint never closes the plan.
- **The subject.** `survey-plan` calls the registered `spec` and `plan` functions with subject `""` (the
  run subject of both frames), and the `feature` frame's `checks: spec` with the CR id. `gate-plan`'s
  `measure` defaults to `subject="spec"` or `"plan"`, but its results and records always use `spec` and
  `plan`, and it does not say what a caller's `""` does. `evidence_dir(project, "")` refuses on
  `safe_segment`.
- **The cross tests.** There are two: `X/test_survey_plan__gate_plan.py` from `gate-plan` and
  `X/test_gate_plan__survey_plan.py` from `survey-plan`. `gate-plan` also claims that `survey-plan`
  drops the subjects `plan` and `spec` at its checkpoints, which `survey-plan` does not plan.

**Resolution.** Write the shape once in `wave-2/ORDER.md` section 6:
- `plan schedule` stores `estimate` beside `waves` in the same `closure_update`, under the same
  passing-gate rule.
- The registered `spec` and `plan` functions ignore the subject they are given. They measure the cycle's
  set and always answer and record under subject `spec` or `plan`.
- Either the checkpoint drops those evidence subjects, or nobody does and the claim goes.
- One cross test. Its direction is the close's choice; the other file is removed from its plan.

### WG2-gates-6 (blocker, across groups): `importer` writes a baseline that `baseline` reads as corrupt
*Plans: baseline (and importer, State).*

`importer` 3.4 writes `baseline = {"source": "import", "head", "release_tag", "measured": false,
"contracts": [...]}` itself, into `_standing/units/import.json`. Its seam (a) asks that `baseline`'s schema
accept this object, and its cross test `X/test_baseline__importer.py` reads it through that schema.

`baseline` 3.1 makes the record a `oneOf` of a summary (`kind: "summary"`, `v: 1`, `facts`, `parts`, every
key always) and a page. Its N3 says that `import.json`'s baseline is written by
`BL.create(project, "import", ...)`. Under `baseline`'s reader (`read` raises `BaselineError("corrupt")`
on a schema failure), every story gate after an import is strict with `metrics.baseline_error`. Every
inherited failure then fails, which is the E4 failure P3OPS-11 and P3OPS-12 exist to prevent. The design
baseline also lists "the recovered or imported contract ids", which `baseline`'s summary drops and
`importer` keeps.

**Resolution.**
- `importer` calls `BL.create(project, "import", head=..., release_tag=...)` (a promise, with the cross
  test reading the result through `BL.read`).
- `baseline` adds `contracts` (list of ids) to the summary, so that one shape holds the design's
  content.
- `measured: false` is the summary with every part in mode `none`.

### WG2-gates-7 (major): `gate ingest` writes no evidence and has an empty subject, so `step-results` blocks it
*Plans: baseline, verdicts-rest.*

`baseline` D11 writes no evidence record for `ingest` and answers with `subject ""` (3.4). At the base,
`R/step_results.py` line 168 blocks every passing gate entry of a step result whose `gate`, `subject` or
`sha` is empty, and every entry with no matching `evidence_read` record. The clerk's `coverage and
baseline` step returns the `gate ingest` result, and `step-result.gates` items are `gate-result`. So a
passing ingest gate is refused as `gate_result_mismatch` every time. It also contradicts
`topics/gates.md`: "Every gate writes an evidence record, one per gate and commit". D11's reason (the
store is "fenced") is wrong: the store is `verdicts-rest`'s, and WG2-gates-1 widens it.

**Resolution.**
- `gate ingest` answers and records under a non-empty subject (`ingest`). It writes one record
  `{gate: "ingest", subject: "ingest", sha: <integration head>, passed}` through `evidence_write` once
  WG2-gates-1 is below it.
- `GI.measure` ignores the subject the survey passes (`""`), as in WG2-gates-5.
- The summary closure stays the baseline's record. The evidence record is the gate's.

### WG2-gates-8 (major): `verdicts-rest` needs `gate_wave.review_rounds`, and `gate-wave` stores too little to build it
*Plans: verdicts-rest, gate-wave.*

`verdicts-rest` R7 reads measured rounds through `ROUND_SOURCES["wave"] = ("vsdd.gates.gate_wave",
"review_rounds")`. Each round is `{run, round (from 1, per run), sha, passed, findings, needs, batches,
holdout: {seed, contracts}}`. Its cross test is `X/test_gate_wave__verdicts_rest.py`. `gate-wave` plans no
`review_rounds`, and its stored round `stages["gate-r<k>"] = {state, sha, at, run, stories, failed}`
cannot rebuild one:
- It holds no findings. The evidence record holds `failed` and `checks`, not findings.
- `k` counts per wave, not per run.
- "A last gate entry with this `sha` is replaced under its number", so a resumed run that measures the
  same head rewrites the earlier run's round and its `run`.

Until this is built, the wave verdict reads `failed`/`no_result` (`verdicts-rest` 5.1), so no wave can
converge on the tool side.

**Resolution.**
- `gate-wave` adds `review_rounds(project, subject) -> list[dict]` in the promised shape.
- It stores in each round entry the finding objects (capped) and `needs`, and derives `batches` and
  `holdout` from the seed rule D9.
- It keys rounds by run and head, with `round` counted per run, and never rewrites another run's entry.
- Write the promise into section 6, with the cross test.

### WG2-gates-9 (major): the loop-1 item sources of `spec` and `plan` have no owner
*Plans: verdicts-rest, gate-plan.*

`verdicts-rest` N2 needs a row in `ITEM_SOURCES` for the `spec` and `plan` perimeters, from
`survey-plan` or `gate-plan`. Neither plan has one. Until then, every spec and plan verdict is
`failed`/`no_result` with a `problems` line, which the wave 3 units `wf-spec` and `wf-plan` would meet
as non-convergence.

**Resolution.** At the close, assign `plan` to `gate-plan` (items: the cycle's story ids or their
criteria, from `PL`) and `spec` to `survey-plan` or `gate-plan` (items from `gate_spec`'s set). Each row
is a named hunk in `S/verdicts.py`, a row table as `verdicts-rest` declares it. The alternative is to
hand both to `wf-spec` and `wf-plan` (wave 3) with a ledger entry. Either way, write it into section 6.

### WG2-gates-10 (major): VSA-01 and S4B-delivery-1 are resolved in contradictory ways
*Plans: delivery-pr, verdicts-rest.*

The two plans resolve the same lookup question in opposite directions:
- **delivery-pr** (VSA-01 part 2): the patch-id lookup clause is "rejected: a red record's patch id is
  of the diff to the red commit and cannot equal the head's". Instead, delivery writes the red record
  again at the rebased commit, with `carried_from`, and "`evidence` is unchanged". It hands the
  `evidence-lookup.md` sentence to S2a in that sense.
- **verdicts-rest** (D5, S4B-delivery-1, VR-5): changes `evidence(.., "red", ..)` to accept a record whose
  `patch_id` equals the diff from the base to any first-parent commit of `base..head` (up to 30). It
  writes the opposite sentence into `topics/evidence-lookup.md`. Its fact shows `git diff N R'` has the
  patch id of `git diff B R`, so `delivery-pr`'s reason does not hold: the comparison is per commit, not
  against the head.

The code of the two plans does not collide. The record carry finds the record by ancestry before the
walk runs, so each mechanism alone resolves delivery after a clean rebase. But the result would be two
mechanisms, two contradictory spec sentences and two contradictory ledger outcomes.

**Resolution.**
- Keep `verdicts-rest` D5 as the one rule.
- `delivery-pr` drops the red carry, with its tests `tu::carry_cases` and the `carried_from` key. It
  keeps `record_base(N)`, which `verdicts-rest` (f) needs (its N5). VSA-01 part 2 becomes "built by
  verdicts-rest (D5)".
- `evidence-lookup.md` gets VR-5's sentence only.
- If the close prefers to keep the carry as well, then `delivery-pr`'s text and VSA-01's outcome must
  name D5 and stop saying the lookup is unchanged.

### WG2-gates-11 (major): ORCH-12 is assigned to `jobs-rest`, and its plan leaves it out
*Plans: jobs-rest, gate-wave.*

`findings/triage/widen-wave2.json` assigns `ORCH-12` to `jobs-rest`. That finding is about the deadline
branch of `JobContext.run`: TERM to the group, a poll that reaps the leader, and KILL skipped, so a
member that ignores TERM survives. The plan does not name it, and 3.2 says `JobContext.run` is
unchanged except for the log cut. Every gate command depends on this branch at its limit, above all
`gate-wave`'s lanes, which run several toolchains under one `ctx.run`. A timed-out wave gate would leave
test, build or mutation processes holding ports and files for the next attempt (`gate-wave` 5.2 first
row relies on "attach kills the group").

**Resolution.**
- `jobs-rest` takes ORCH-12 as proposed: observe the leader without reaping it (`os.waitid(P_PID, pid,
  WEXITED | WNOWAIT)`), then KILL the group whatever the leader did.
- Add a test with a TERM-ignoring grandchild, cut after one second, that leaves none alive.
- It is story-path code, and `jobs-rest` already waits for the first real run.

### WG2-gates-12 (major): three units change story-path code without waiting for the first real run
*Plans: delivery-pr, verdicts-rest, baseline.*

`SHARED-FILES.md` (story-path code) says that until the first real run, no unit rewrites code the story
run uses. Units may add functions, modules and rows. A unit whose plan finds it must rewrite such code
joins the wait list (`ORDER.md` 3). Three plans do it with After `-` or `records-locks` only:
- `delivery-pr` changes:
  - the body of `local.for_record` (D11, "the one changed body");
  - a branch in `deliver._after_run`;
  - keywords on `_events_and_flush`, `_cleaned`, `_remember_merged` and `_merged_answer`;
  - the expected rows of two tests in `U/test_delivery_checks.py`.
- `verdicts-rest` changes:
  - `store_step`'s refusal is deleted, with its helper;
  - `_classify` gets a new parameter and test;
  - `rebuilt` answers through `_result`;
  - the arbitration entry keeps its `pass`.
- `baseline` inserts branches inside `gatelib.measure`, `_green` and `_green_commands`, and gives
  `gate_red.measure` and `GL.measure` a new keyword. These are insertions and no existing line changes,
  but they sit inside the bodies of the story gates.

**Resolution.** The close decides, unit by unit:
- `delivery-pr`: move D11 and the test changes to `close-out` or a post-run hunk. Or put the unit on the
  wait list. The `pr` branch in `_after_run` is reached only in `pr` mode, and the first run is local.
- `verdicts-rest`: put it on the wait list, or keep `store_step`'s refusal until after the run. The rule
  still blocks first, so the deletion buys nothing before `rules-order`, which itself waits.
- `baseline`: accept its insertion-only hunks explicitly as "added code" in `paths.txt`, with the
  no-baseline tests (`grn::no_baseline_unchanged`) as the guard. Or put it on the wait list.

### WG2-gates-13 (major): `delivery-pr` writes a second reader of T-REMOTE and an unowned hunk
*Plans: delivery-pr (and team-core, doctor).*

`delivery-pr` D10 asks for `worktrees.remote_of(root, branch) -> str` in `S/worktrees.py`, a file no wave 2
unit owns, with a tie test to `_remote_head` and the fold handed to S3. `team-core` 3.3 builds
`vsdd.state.remotes.branch_remote(root, branch) -> Choice`, "the home of T-REMOTE's choice", and writes
the same fold finding for S3 (its (b)). `doctor`, cut after `delivery-pr`, plans against `remote_of`.
The result would be two homes for one fact in the same wave.

**Resolution.**
- Drop the `S/worktrees.py` hunk. `delivery-pr` calls `remotes.branch_remote(root, target)` and refuses
  P4b with its `message` when the choice is not `.ok`.
- This is either a promise with the cross test `X/test_team_core__delivery_pr.py`, or After `team-core`.
- `doctor` is corrected to the same function. The S3 fold finding is written once.

### WG2-gates-14 (major): P3REQ-03's readiness half is not built, and "the project has CI" has three homes
*Plans: gate-plan, delivery-pr, baseline.*

`delivery-pr` builds `checks.ci_required(root, config)`, in which a delivered `ci` chore of any cycle
counts. It hands "readiness lists no CI chore when `ci_required`" to G5 and S3, and "the briefing line"
to S2c. No plan takes either:
- `gate-plan`'s D9 has its own CI lack: "`delivery.ci = "none"` and a remote", met by a draft or done
  chore. As written that chore must be in the cycle (T7 keeps the checks to the cycle's stories).
  So a later feature cycle schedules another CI chore, which is the defect P3REQ-03 describes.
- `status` does not read `ci_required`.
- `baseline` gives `facts.ci` a third definition ("`delivery.ci` is not `none`").

**Resolution.**
- `gate-plan` D9's `ci` lack becomes `not checks.ci_required(root, config)` and a remote, as a promise
  with `X/test_delivery_pr__gate_plan.py`.
- `baseline`'s `facts.ci` is `ci_required` at the time of the take.
- The briefing line gets an owner at the close (`status`, or `close-out` with a ledger entry).

### WG2-gates-15 (major): the plan schedule cannot tell "no JUnit report" from a passing empty report
*Plans: gate-plan, baseline.*

`gate-plan` measures the suite through `gatelib.base_cases(ctx, spec, report_rel, outputs)`, made public by
`baseline` h1. It derives `suite: none | no_report | passing | failing`. D9 counts `no_report` as the
`harness` lack, which P3OPS-12 part 2 needs. At the base, `_base_cases` returns `{}` in three cases:
- the command wrote no report (line 619: "no report at the base; the base set is empty", nothing kept);
- the report did not parse (`_read_or_empty`);
- the report holds no case.

The plan says only "No test command; no readable report; `base_cases` raises → `none`; `no_report`; the
job's failure". So a project whose test command writes no JUnit report would read as `passing`, with 0
tests, and no harness chore would be required. The readiness check would pass because it could not
measure.

**Resolution.**
- `gate-plan` tells the cases apart without changing `_base_cases`: `no_report` when
  `evidence_dir(root, "_base")/<head12>.xml` is absent after the call. That file is kept only when a
  report was written, as the function's own docstring says.
- Add a test with a test command that writes nothing.
- Alternatively, read `baseline`'s `take` facts (`junit`).

### WG2-gates-16 (major): the baseline's mutation score is left by each unit to the other
*Plans: baseline, wave-checks.*

`commands/gate-ingest.md` and `workflows/ingest.md` put "the mutation score per module" in the baseline.
The two plans hand it to each other:
- `baseline` 1.3 says `wave-checks` adds a `mutation` row to `BL.PARTS`, and expects
  `X/test_baseline__wave_checks.py`.
- `wave-checks` reads no baseline (D3), edits no `baseline.py`, writes no such cross test, and says the
  reverse: "`gate ingest` needs `mutation.scores`".

So no unit builds the part. `wave-checks`' open question 1 (compare against baseline scores) depends
on it.

**Resolution.** Assign it at the close:
- `gate-release` (wave 3) is After both units and is the first gate that compares a cycle. It adds the
  `PARTS` row, whose `measure` calls `mutation.scores` (after WG2-gates-2 makes `inp` a `treejob.Scope`).
- Or `wave-checks` comes after `baseline` and adds the row as a hunk.

Either way: record the remainder in the ledger, remove the `X/test_baseline__wave_checks.py` expectation
from `baseline`, and keep `metrics.baseline.unmeasured` naming `mutation` until the row exists.

### WG2-gates-17 (minor): baseline pages sit among the ingest units, and the readers who must skip them are not told
*Plans: baseline (and survey-plan, status, State).*

Pages are closure records `_standing/units/ingest.<part>-<NNN>.json` (workflow `ingest`, subject
`tests-001`, state `baseline-page`). So `closures_list` and `closure_find` return them among the ingest
units. `baseline` N3 asks "any lister of `_standing` closures" to skip them, and asks `survey-plan` to
call `take_job` for an import (P3REQ-04 remainder for S3). Neither `survey-plan` nor `status` plans
either.

**Resolution.**
- Name the skip in section 6 as a promise to `survey-plan` and `status`, or give pages their own
  workflow name (for example `baseline-page`, so `units/baseline-page.<name>-<part>-<NNN>.json`) that
  no unit lister reads.
- Assign `take_job`'s caller explicitly (`survey-build`, wave 3) in the ledger.

### WG2-gates-18 (minor): two readers of the module map with different grammars
*Plans: gate-plan, wave-checks.*

`gate-plan` reads `modules.toml` with `PL.module_rows`, needing `name` and `criticality` (D12, 5.4 item 4).
`wave-checks` builds `K/modules.py`, "the first reader of the module map", needing non-empty `paths` and a
`criticality` among the `kill_rate` keys. So one map can be valid for the route and refused by the
mutation check.

**Resolution.** One reader. `gate-plan` imports `vsdd.gates.checks.modules.read` (a promise, with a cross
test), or the close moves the reader to a neutral module both import. Each consumer adds only its own
refusals.

### WG2-gates-19 (minor): two rules for who may see holdout text
*Plans: gate-plan, verdicts-rest.*

Both plans write their own test of the same rule: shown to a person in a terminal, or to a caller whose
wall row does not deny `holdout`.
- `gate-plan` D4 has `PL.reads_holdout(inv)`.
- `verdicts-rest` D6 and 3.5 build it again in `review show`, adding spike rows and `PolicyInvalid`.

**Resolution.** One function, in `verdicts-rest` (`S/verdicts.py` or `S/cmd_review.py`), promised to
`gate-plan`. Or `gate-plan` keeps its own and the close writes a tie test.

### WG2-gates-20 (minor): `route` becomes an evidence gate, against "the gate names stay eleven"
*Plans: gate-plan.*

`gate-plan` D1 makes `feature route` answer with gate `route` and record evidence under it, so that the
route can be relayed in `step-result.gates`. `topics/gates.md` gives eleven gate names and says twice
that they "stay eleven".

**Resolution.** The close decides between two options:
- Keep `route` as a relayed result with evidence. Then add one sentence to `topics/gates.md` (a result
  checked like a gate that is not one of the eleven), and add `route` to WG2-gates-1's list.
- Drop the evidence record and relay the route in the step's `data` instead.

### WG2-gates-21 (minor): `store_step` is changed by two units, and `verdicts-rest` knows of only one
*Plans: verdicts-rest (and status, State).*

`status` (section 2) takes a sanctioned hunk in `S/steps.py`, "in `store_step`, the same branch before the
second `run_not_live` raise". `verdicts-rest` owns the file, removes the holdout refusal in the same
function, and says it touches nothing else of `S/`.

**Resolution.** List both hunks in `paths.txt`, with their order. Tell `verdicts-rest` that `status`'s
branch exists, so that its builder neither removes it nor depends on its absence.

### WG2-gates-22 (minor): cross tests that test nothing, and one that is missing
*Plans: gate-plan, gate-wave, wave-checks, baseline, verdicts-rest.*

- `X/test_verdicts_rest__gate_plan.py` (`gate-plan`) tests `GE.GATES`, which `verdicts-rest` does not
  build (WG2-gates-1).
- `X/test_gate_wave__verdicts_rest.py` (`verdicts-rest`) tests `review_rounds`, which `gate-wave` does
  not build (WG2-gates-8).
- `baseline` expects `X/test_baseline__wave_checks.py`, which nobody writes (WG2-gates-16).
- `survey-plan` and `gate-plan` write one cross test each for one seam (WG2-gates-5).
- `wave-checks` x1 needs `gate-wave`'s builder, which is not named in section 6 (WG2-gates-2).

**Resolution.** Section 6 lists each cross test once, with the promise it tests, as the findings above
settle them.

### WG2-gates-23 (minor): handed-on remainders that the named unit does not take
*Plans: delivery-pr, baseline, gate-plan, gate-wave.*

Each of these remainders names a unit whose plan does not take it:
- `delivery-pr`:
  - `rules-order`'s `merge-guard` reads `host.MERGE_ARGV`. But `rules-order` leaves `gh` to
    `rules-bash` (3), so `th::tool_named_once`'s exemption of `R/merge_guard.py` must say
    `rules-bash`.
  - G3-1 goes to `verdicts-rest` or `close-out`, and `verdicts-rest` does not take it.
- `survey-plan`'s `github-issue` channel needs an issue operation in the host module (D33-18). The host
  module has none.
- `baseline`:
  - P3OPS-11 part 3 (a readiness chore for exit-only lint) goes to G5. `gate-plan` has no lint lack.
  - P3REQ-04 part 3 (readiness read from `facts`) goes to G5. `gate-plan` measures readiness itself.
- `gate-plan`: GP-1 (green refuses a `trivial` story that touches a critical module, through
  `PL.critical_touched`) goes to G2. `baseline` is G2's unit in this wave and is not told.
- `gate-wave`: the G1 finding (a product running in `.worktrees/_integration` while a gate round or local
  delivery resets it) goes to G1. `jobs-rest` does not plan it.

**Resolution.** At the close, give each remainder a taker in this wave or a later one, written into the
ledger outcome. None of them blocks a unit of this wave.

### WG2-gates-24 (minor): how long `plan schedule`'s worker holds `flush.lock` is unclear
*Plans: gate-plan.*

5.2 says that "`feature route` and the worker hold it from the read to the last write". The worker also
runs the project's test command through `base_cases`. Every `evidence_write` waits only 2 s for
`flush.lock` (`EVIDENCE_LOCK_WAIT`), so holding the lock across a suite run would make other gates in the
project fail `StoreBusy`. Point (1) of 5.2 suggests the digest is re-checked inside `closure_update`,
which makes the long hold unnecessary.

**Resolution.** State that the suite is measured outside `flush.lock`. The lock is taken only around the
digest re-check, the `waves` and `estimate` write and the record.

### WG2-gates-25 (minor): the wave gate is silent about design checks that are not built
*Plans: gate-wave.*

The wave job's checks are "suite, lint, build, mutation, clone fidelity, UI" (`topics/gates.md`). Until
`wave-checks`' rows are joined (WG2-gates-2), and for `flags` until `flags-jobs` (4), a wave gate passes
with no word about the missing checks. `metrics.skipped` names only rows that are present but not due.

**Resolution.** `gate-wave` keeps a list of the design's check names. For every name with no loaded
row, `metrics.skipped` says `not built yet`. A test holds that list to `topics/gates.md`.

### WG2-gates-26 (minor): the citation form may not match the paths `gate ingest` lists
*Plans: baseline (and agents-analysis, Agents).*

`baseline` 5.4 item 1 counts a citation only when it equals a path of `git ls-tree -r -z` at the head.
`agents-analysis` D4 tells the analyzer to write the path "as git prints it". By default git quotes a name
with non-ASCII bytes (`core.quotePath`), so a file like `s p/mó.py`, cited as git prints it, would count
as uncited. That fails coverage falsely, in the safe direction.

**Resolution.** `agents-analysis` D4 says "the path as it is, unquoted (`git ls-files -z` or
`git -c core.quotePath=false`)". `X/test_baseline__agents_analysis.py` already covers a non-ASCII name;
it must use the agent's own form.

### WG2-gates-27 (minor): files beyond the `ORDER.md` rows, and the order changes they imply
*Plans: all seven.*

`paths.txt` is not written. The plans ask for files beyond their rows:
- `gate-plan`: `G/planlib.py`, `G/feature_route.py`, `G/cmd_plan.py`, `G/cmd_feature.py`.
- `baseline`: `G/cmd_gate_ingest.py`, its schema and fixtures, `U/fixtures/sarif/`.
- `gate-wave`: `G/treejob_lanes.py`, `G/fixstories.py`.
- `verdicts-rest`: `S/evaluations.py`, the schema and fixtures, and two existing test hunks.
- `jobs-rest`: two schemas, fixtures, and edits of `U/test_env.py` and `U/test_cmd_env.py`.
- `delivery-pr`: the `S/worktrees.py` hunk, dropped by WG2-gates-13.

`gate-wave` adds After `catalogue` (`next_id`, `load_artifact`), which its `ORDER.md` row lacks.
`gate-plan`'s corpus rows (four calls in `TH/cases/ordinary-commands.toml`) have no named owner in this
wave. The grants themselves are already in `walls.toml` on seam 1: clerk `measure`, `route` and
`pipeline`; architect `spec-check` and `route`; story-writer `admit`.

**Resolution.** Write these lines into `paths.txt`, add the After to the `gate-wave` row, and name the
unit that adds corpus rows for the commands of this group.

## Which units can be built at the same time, and which in order

**At the same time.** Once the close settles the findings above, these five touch no file in common:
`gate-plan`, `baseline`, `gate-wave`, `delivery-pr` and `verdicts-rest`. Their seams are promises with
cross tests (WG2-gates-3, 4, 5, 8, 9, 14, 18, 19).
- `G/` is split by module: `gate-plan`'s planning modules; `baseline`'s story-gate hunks and
  `baseline.py`/`gate_ingest.py`; `gate-wave`'s `gate_wave`, `treejob` and `fixstories`.
- `D/` and `T/doubles/` are `delivery-pr`'s.
- `verdicts-rest`'s files are in `S/` and `T/conformance/`, with `status`'s hunk in `S/steps.py`
  (WG2-gates-21).

`jobs-rest` (`G/jobs.py`, `env.py`) is disjoint from all of them but waits for the first real run.

**In order.**
1. Seam 2 comes before `gate-plan`, `baseline`, `verdicts-rest` and `jobs-rest` (new schemas). If the
   evidence gate list of WG2-gates-1 goes into seam 2, it comes before `gate-wave` too. Otherwise
   `verdicts-rest` comes before `gate-wave` (a hard After: the worker writes the record) and before
   `gate-plan`.
2. `gate-wave` comes before `wave-checks`. `wave-checks` builds to `gate-wave`'s row form and adds its
   three rows between the markers (WG2-gates-2).
3. `catalogue` and `cycles` (wave 1) come before `gate-plan`, and `catalogue` before `gate-wave`.
4. The first real run comes before `jobs-rest`, as listed. It also comes before `delivery-pr` and
   `verdicts-rest`, and possibly `baseline`, unless WG2-gates-12 is settled by deferring their changes to
   story-path bodies.
5. `delivery-pr` comes before `doctor`, as listed. It comes after `team-core` if WG2-gates-13 is settled
   as an After rather than a promise.
