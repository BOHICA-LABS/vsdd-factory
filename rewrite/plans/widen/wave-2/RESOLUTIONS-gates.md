# Resolutions: wave 2, gates group

What was decided on `REVIEW-gates.md` and written into the seven plans (`gate-plan`, `baseline`,
`gate-wave`, `wave-checks`, `delivery-pr`, `verdicts-rest`, `jobs-rest`). The plans cite this file as
`RG`: section 2 for the promises between units (P1 to P13; `delivery-pr` writes them G9 to G11,
because P<n> there is a row of its refusal table), section 3 for the cross tests, section 4 for the
rule that holds across the group and for what crosses to other groups, section 5 for what the
planning close must write. Only the seven plans and this file could be written here: `ORDER.md`,
`paths.txt`, the seam 2 task and the ledger are the close's. Every plan is under 28,000 bytes, in
its eight sections. Paths are abbreviated as in `../ORDER.md`; `X/` is `next/tests/cross/`.

"Fixed" means the seven plans now say it. Where the close must also write something, the line says
"close:" and section 5 holds the text.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG2-gates-1 | fixed; close: seam 2 | Seam 2 carries the public gate list (P1): it already stands below four of the units, and `verdicts-rest` now waits for the first real run (WG2-gates-12), so it cannot be the carrier. `gate-plan`, `gate-wave` and `baseline` are cut above seam 2 and say so; `verdicts-rest`, the file's owner, keeps `GATES` as it finds it. `X/test_verdicts_rest__gate_plan.py` no longer tests the list: it ties rule R1 (WG2-gates-19) |
| WG2-gates-2 | fixed | `gate-wave` 3.3 is the promise (P2). `wave-checks` is rebuilt to it: `mutation.CHECK`, `fidelity.CHECK` and `ui.CHECK` are `treejob.Check` objects; mutation is one `Cmd(tree=OWN)` whose `commands` deletes the old report and whose `judge` reads the report and the `Ran` codes; `command_row` replaces `command_check`; its own row triples, `outcome`, `finding` and `detached` call are gone. One finding builder, `treejob.finding`, which `gate-wave` extends by `clause`, `category`, `level`, `owner`, `expected`, `suggestion` (its key is `<category>:<path>:<subject>/<check>[.<clause>]`). `wave-checks` comes After `gate-wave`, adds its three row lines as a sanctioned hunk of `G/gate_wave.py`, builds its tests on `U/wave_project.py`, and its former cross test is its own T26 through `bin/vsdd gate wave`. `metrics.checks.<name>` is the frame's three keys with the row's `Outcome.metrics` |
| WG2-gates-3 | fixed | `baseline` 3.2 and 3.3 are the promise (P3); there is no `apply`. `gate-wave` N2 codes its private `_baseline` against it, with the terms of a wave written into P3. Its 5.1 row l (every failure counts, said in the result) stays for a stack without `baseline`; `X/test_baseline__gate_wave.py` stays |
| WG2-gates-4 | fixed | P4. `gate-plan` 3.4 adds `SCH.move_stories` and states `wave_scenarios` as the sorted ids of `active` scenarios; a move is noted in the plan closure's `moved`; D11 and P-WAVES hold a moved story in its place and take a story admitted by a run (`admitted_by` other than `plan`) as in no wave; tests T13, T14, T23. `X/test_gate_plan__gate_wave.py` stays |
| WG2-gates-5 | fixed | P5. The registered `spec` and `plan` functions ignore the subject given and answer and record as `spec` and `plan` (`--story` goes through `gate_plan.measure_story`). The estimate: the State group's corrected `survey-plan` reads `metrics.estimate` in the `plan` answer (its `RS` P1), so `gate-plan` 3.3 promises `metrics.estimate = {stories, waves, agents}` on every measured path and the closure keeps `waves` alone. `gate-plan` no longer claims what the checkpoint drops (`survey-plan` D8 now drops the evidence subjects itself). One cross test, `X/test_gate_plan__survey_plan.py`, `survey-plan`'s; `gate-plan`'s second file is gone. As the State group asked (its WG2-state-16), `FR.INTENTS` is `survey-plan`'s `surveys.feature.INTENTS`, and `gate-plan` D3 and D6 take "delta or full" from its `surveys.plan.plan_scope` |
| WG2-gates-6 | fixed; close: `importer`'s text | P6. The importer writes its baseline by `BL.create` (the State group's corrected plan does, and comes After `baseline`); `create` and `read` run no git, since the import workspace holds `.factory` and no repository. "Not measured" is every part in mode `none`. The summary gains `contracts: {count, pages, digest}`, the ids in pages like every other list, given to `create(..., contracts=)` (`rec::contracts`). A plain list would not do: this repository's own old artifacts hold about 2,000 contract files (counted on `origin/factory-artifacts`), and a closure is capped at 16,000 bytes. BL-2 records that nobody gives `create` the ids an ingest recovers after its gate. Close: `importer` 3.4 still sets a closure key `contracts`; its `RS` line WG2-state-1 says it passes the ids to `create` once the summary has them, and it now has |
| WG2-gates-7 | fixed | `baseline` 3.4 and D11: `gate ingest` answers and records under the subject `ingest`, whatever subject the survey passes, and ends each measured call by writing `{gate: "ingest", subject: "ingest", sha, passed}` through `evidence_write` (P1). `ing::relayed` goes through the real `step-results` |
| WG2-gates-8 | fixed | P7. `gate-wave` 3.5: a round entry holds `run`, `round` (counted per run), `needs` and the cut findings of a failed round; an entry is replaced only for the same run and head; `review_rounds` returns the promised shape (`job::review_rounds`). `verdicts-rest` N1 cites P7 and keeps `X/test_gate_wave__verdicts_rest.py` |
| WG2-gates-9 | fixed | P8. `gate-plan` provides `gate_spec.items` and `gate_plan.items` ("the items its gate names", `topics/verdicts.md`); `verdicts-rest` ships the two `ITEM_SOURCES` rows by name, imported when read, so no unit takes a hunk in `S/verdicts.py`. `X/test_gate_plan__verdicts_rest.py` |
| WG2-gates-10 | fixed | `verdicts-rest` D5 is the one rule (P9). `delivery-pr` dropped the red carry, `carried_from` and `tu::carry_cases`, keeps `record_base(N)`, and names D5 in D8, in `VSA-01` part 2 ("built by `verdicts-rest`") and in its sentence for `story-deliver.md`. `topics/evidence-lookup.md` gets VR-5 alone. `X/test_verdicts_rest__delivery_pr.py` runs the clean rebase through both units |
| WG2-gates-11 | fixed | `jobs-rest` takes `ORCH-12`: D8, fact 5, `kill::term_ignored`, `kill::grace_ends_early`, and the sentence in `long-commands.md`. One correction to the ledger's proposal, measured here: `os.waitid` does not exist on macOS under Python 3.11.7 and 3.12.10 (it does under 3.13 and 3.14), so the leader is left unreaped through the grace, which is cut short only where `waitid` exists, and KILL goes to the group in every case. `(trap '' TERM; sh -c 'sleep 20') & sleep 30` cut after one second: as built, two survivors; so changed, none. JR-5 (S1): `init-detect`'s own kill becomes redundant |
| WG2-gates-12 | fixed; close: `ORDER.md` 3, `paths.txt` | `verdicts-rest` joins the units that wait for the first real run: it rewrites bodies of `S/verdicts.py` and `S/steps.py`, and no unit of this wave needs it sooner. `delivery-pr` does not wait: D11 (`for_record`, the one rewritten body) is deferred to `close-out`, so `S4R-delivery-C2-1` ends `left-for-builder`; what is left in `D/` are added lines, `def` lines that gain a keyword with today's default, and two existing tests of the `pr` refusal, which must change when `pr` is built. `baseline` does not wait: its hunks are insertions, guarded by `grn::no_baseline_unchanged` and the unchanged `U/test_gate_*.py` |
| WG2-gates-13 | fixed | P10. `delivery-pr` dropped `worktrees.remote_of`, the `S/worktrees.py` hunk, `tu::remote_tie` and finding S3-1; it calls `remotes.branch_remote` and builds P4a and P4b from the `Choice`. `X/test_team_core__delivery_pr.py`. The fold of `_remote_head` is `team-core`'s finding alone; `doctor` already reads `branch_remote` |
| WG2-gates-14 | fixed; close: the briefing line | P11. `gate-plan` D9: the `ci` lack is "a remote, and `ci_required` false", so a delivered `ci` chore of any cycle ends it (T12; `X/test_delivery_pr__gate_plan.py`). `baseline` D2: `facts.ci` is `ci_required` when the summary is written. The briefing line goes to `close-out` unless the close gives it to `status` |
| WG2-gates-15 | fixed | `gate-plan` D9, 5.1, T24: the suite is `no_report` when, after `base_cases`, the kept report is absent or does not parse; a test command that writes no report is tested, and never reads as `passing` |
| WG2-gates-16 | fixed | `gate-release` (3) adds the `mutation` row of `baseline.PARTS`, its measure over `mutation.scores` (`baseline`'s finding BL-1, for G6b). `baseline` no longer expects `X/test_baseline__wave_checks.py`; `wave-checks` says it reads no baseline; `metrics.baseline.unmeasured` names `mutation` meanwhile |
| WG2-gates-17 | fixed | A page is a closure of workflow `baseline-page`, subject `<name>-<part>-<NNN>`, state `baseline-page`: no lister by workflow meets it, and `survey-plan`'s skip by state (its `RS` P3) still holds. The caller of `take_job` is `survey-build` (3), in `baseline`'s outcomes |
| WG2-gates-18 | fixed | P13. One reader, `wave-checks`' `checks.modules`; `gate-plan` D12, 5.1 and 5.4 read the map through it (`PL.module_rows` is gone; without the reader no route is `trivial`). `X/test_wave_checks__gate_plan.py` |
| WG2-gates-19 | fixed | Both functions stay, tied: state code may not import a gate module, and `verdicts-rest` now waits for the first real run, so one home there would leave `gate spec` unable to show the product-owner its findings. R1 (section 4) is the one statement, both plans cite it, and `X/test_verdicts_rest__gate_plan.py` holds `PL.reads_holdout` and `review show` to the same answers |
| WG2-gates-20 | fixed; close: one spec sentence | `route` stays a relayed result with an evidence record: `workflows/feature.md` has the script use the route "in the gate result the step returned", and `step-results` checks a passing entry against the store. `route` is in `GATES` (P1); `gate-plan` writes GP-8 with the sentence for `topics/gates.md` (section 5) |
| WG2-gates-21 | fixed | `verdicts-rest` section 2 names `status`'s branch in `store_step` and keeps it. Both hunks are in section 5 for `paths.txt`; `status` lands first, since `verdicts-rest` waits |
| WG2-gates-22 | fixed | Section 3 lists each cross test once, with its promise and its writer |
| WG2-gates-23 | fixed; close: the ledger | Each remainder has a taker (section 5). `MERGE_ARGV`: `rules-bash` (3), and `th::tool_named_once` exempts `R/merge_guard.py` until then. G3-1, `P3OPS-11` part 3, `P3REQ-04` part 3, GP-1 and `gate-wave`'s G1 finding: `close-out`. The issue operation of the host module is `survey-plan`'s question to the user |
| WG2-gates-24 | fixed | `gate-plan` 5.2: nothing holds `flush.lock` across calls; the suite is measured outside it; the digest is compared inside the `closure_update` that writes `waves` |
| WG2-gates-25 | fixed | `gate-wave` 3.3: `gate_wave.DESIGN_CHECKS`; `metrics.skipped` says `not built yet` for a name with no row; `tree::design_checks` holds the list to `topics/gates.md` |
| WG2-gates-26 | fixed here; close: the Agents plan | `baseline` N2 and 5.4 (1): a citation is the path unquoted, as `git ls-files -z` gives it. `agents-analysis` D4 still says "as git prints it" |
| WG2-gates-27 | close: `paths.txt`, `ORDER.md` | The plans no longer ask in prose; section 5 has each unit's files, the sanctioned hunks, the After changes, and seam 2 as the unit that adds this group's corpus entries |

## 2. Promises

Each is coded against by the consumer, imported inside the function that calls it, stood in by a
fixture in the consumer's own tests, and held by the cross test of section 3.

- **P1, seam 2 to every gate unit.** In `S/gate_evidence.py`: `GATES: tuple[str, ...] = ("red",
  "green", "demo", "spec", "plan", "wave", "release", "ingest", "contracts", "integration", "sweep",
  "review", "route")`. `evidence_write` raises `StoreRefused("schema_invalid", ...)` for a gate not in
  `GATES`: the one changed line. `_LOOKUPS` stays.
- **P2, `gate-wave` to `wave-checks`** (After). `vsdd.gates.treejob`, as `gate-wave` 3.3 gives it:
  `SHARED`, `OWN`, `Cmd(name, shell, tree=SHARED)`, `Ran(code, seconds, output, cwd)`, `Scope(root,
  gate, subject, cycle, base, head, tree, config, stories, key, run)`, `Check(name, due, commands,
  judge, fix_group="")`, `Outcome(failures, findings, flaky, metrics)`, `load(rows)`, `run_checks(ctx,
  scope, checks, *, only="")`, `finding(scope, check, *, title, observed, repro, path="", clause="",
  category="integration", level="integration", owner="implementer", expected="", suggestion="")`. A
  row is the line `("<name>", "<module>:<ATTR>"),` between `# >>> wave checks` and `# <<< wave
  checks` in `gate_wave.CHECKS`. The test builder is `U/wave_project.py`: `make(tmp_path, stories,
  wave="W-01", deps=None)`, `deliver(ns, story, files)`, `job_context`.
- **P3, `baseline` to `gate-wave`.** `vsdd.gates.baseline`: `load(project, cycle) -> Baseline | None`
  (`BaselineError`); `Baseline.parts[<name>]` a `Part`; `judge_tests(part, first, second=None, *,
  reference=None, own=frozenset()) -> TestVerdict(new, flaky, inherited, fixed, rerun, note)`;
  `judge_findings(part, *, exit_code, now) -> FindingVerdict(failed, new, note)`; `read_sarif(path,
  tree)`; `sarif_relative(config, key)`; and `gatelib.base_cases(ctx, spec, report_rel, outputs)`.
  The terms of a wave: `suite` is judged by `parts["tests"]`, with `reference` the report of the
  wave's base (`base_cases` at the base of `gate-wave` 3.5), `own` the union of the `tests` of the
  wave's stories' red records, and a `rerun` that is not empty answered by one more run of the suite
  through `scope.run`, given as `second`; `lint` by `parts["lint"]`, with `now` the identities of the
  SARIF file `commands.lint_report` names in the measured tree, `None` without one. Only `new`, or
  `failed`, leaves a check failing; `flaky` joins the result's; `BaselineError` is strict, with
  `metrics.baseline_error`.
- **P4, `gate-plan` to `gate-wave`.** `vsdd.gates.schedule.move_stories(project, cycle, wave,
  stories) -> str`: one `closure_update` of the plan closure that moves the stories from `wave` to
  the next wave in id order (a new last wave after the last), notes each in the closure's `moved`
  (`{story id: wave id}`) and returns that wave's id; `StoreRefused("not_in_wave")`, nothing written,
  for a story not in `wave`. `wave_scenarios(project, cycle, wave) -> list[str]`: the sorted ids of
  the `active` scenarios that belong to the wave by the stored `waves`, which stays `{wave id:
  [story ids]}`.
- **P5, `gate-plan` and `survey-plan`.** From `gate-plan`: `register_gate("spec", ...)` and
  `("plan", ...)`, called `fn(root, subject, run, wait=, retry=)`, the subject ignored, the answer and
  the record under `spec` and `plan`; `metrics.estimate = {stories, waves, agents}` in every measured
  `plan` answer; `waves` in the `plan` closure, written only when the gate passes; from `feature
  route`, `cycle.json`'s `route`, the key `delta` of `closure(cycle, "feature", "")`, and
  `run_set(amendment=True)` on `standard`; admission by `gate plan --story`. From `survey-plan`: a
  `feature` run with `request` set; `amendment` true before the delta step of an `amend` run; a
  change-request cycle opened with `route: ""`; `surveys.feature.INTENTS`, the one list of intents,
  and `surveys.plan.plan_scope(root, cycle) -> str` (`delta` or `full`), each imported inside a
  function; the evidence subjects `spec` and `plan` dropped at a close.
- **P6, `baseline` to `importer`.** `baseline.create(project, "import", *, head, release_tag="",
  contracts=()) -> dict` and `read(project, "import") -> Baseline | None`; neither runs git, so
  `project` may be the import workspace. Every part is `none` until a gate or a survey takes it;
  `contracts` are the ids imported, paged by `create`.
- **P7, `gate-wave` to `verdicts-rest`.** `vsdd.gates.gate_wave.review_rounds(project, subject) ->
  list[dict]`: the wave closure's round entries in order, each `{run: str, round: int (from 1, per
  run), sha: str, passed: bool, findings: [finding], needs: {security: bool, ui: bool}, batches: int,
  holdout: {seed: str, contracts: {<HS id>: [str]}}}`; `batches` and `holdout` by the rotation rule
  as the command gave them for that round; `[]` without the closure. A stored finding is the first
  eight of a failed round, each cut to its `key`, `severity`, `category`, `scope`, `owner`,
  `location.path` and 80 characters of `title`, its other required strings `""`; when the record
  would pass its cap the oldest entries' findings are emptied first.
- **P8, `gate-plan` to `verdicts-rest`.** `gate_spec.items(project, workflow, subject) -> list[str] |
  None`: the sorted state-relative paths of the files in `gate spec`'s scope now; a `subject` that is
  a key of `gate_spec.PARTS` gives that part, any other every part but `scenarios`; `None` when a
  list cannot be read. `gate_plan.items(project, workflow, subject) -> list[str] | None`: the sorted
  ids of the cycle's stories; `None` when no one cycle is open.
- **P9, `verdicts-rest` to `delivery-pr`.** `evidence(project, "red", story)` also returns the
  latest passing or re-freeze record whose `patch_id` equals `patch_id(tree, base, c)` for a commit
  `c` of `git rev-list --first-parent base..head` (at most 30), `base` the recorded one: after a kept
  rebase, once `record_base(N)` is written, the red record is found and nothing is written again.
- **P10, `team-core` to `delivery-pr`.** `vsdd.state.remotes.branch_remote(root, branch) ->
  Choice(branch, status, remote, message)`, `.ok` for `upstream` and `single`; raises `GitError`.
  `none` is `delivery-pr`'s P4a; any other answer that is not `.ok` is P4b with `message`.
- **P11, `delivery-pr` to `gate-plan` and `baseline`.** `vsdd.delivery.checks.ci_required(root,
  config) -> bool`: `delivery.ci` is `required`, or a story closure of any cycle holds
  `delivery.merged_sha` and its story is a `chore` with `impl_method: ci`. Not on the stack:
  `delivery.ci` alone.
- **P12, `baseline` to `gate-plan`.** `gatelib.base_cases(ctx, spec, report_rel, outputs) -> dict`,
  today's `_base_cases`: it keeps `evidence_dir(root, "_base")/<base12>.xml` only when the command
  wrote a report.
- **P13, `wave-checks` to `gate-plan`.** `vsdd.gates.checks.modules`: `read(root) -> tuple[Module,
  ...]`, `Module(name, paths, criticality)`, `module_of(mods, rel) -> Module | None`,
  `ModuleMapError(ValueError)`, by the grammar G-M and G-F of `wave-checks` 5.4.

## 3. Cross tests

| File | Written by | Holds |
|---|---|---|
| `X/test_gate_plan__gate_wave.py` | `gate-wave` | P4 |
| `X/test_baseline__gate_wave.py` | `gate-wave` | P3 |
| `X/test_gate_wave__verdicts_rest.py` | `verdicts-rest` | P7 |
| `X/test_gate_plan__verdicts_rest.py` | `verdicts-rest` | P8 |
| `X/test_verdicts_rest__gate_plan.py` | `gate-plan` | R1 |
| `X/test_baseline__gate_plan.py` | `gate-plan` | P12 |
| `X/test_delivery_pr__gate_plan.py` | `gate-plan` | P11 |
| `X/test_wave_checks__gate_plan.py` | `gate-plan` | P13 |
| `X/test_schemas__gate_plan.py`, `X/test_gate_guard__gate_plan.py` | `gate-plan` | `delta-data`; the four grants |
| `X/test_verdicts_rest__delivery_pr.py` | `delivery-pr` | P9 |
| `X/test_team_core__delivery_pr.py` | `delivery-pr` | P10 |
| `X/test_config_set__baseline.py`, `X/test_config_set__wave_checks.py` | `baseline`, `wave-checks` | The `commands` keys |
| `X/test_gate_plan__survey_plan.py`, `X/test_baseline__importer.py`, `X/test_baseline__agents_analysis.py`, `X/test_verdicts_rest__rules_order.py` | The other group's unit | P5; P6; the citation form; walled findings |

Gone: `X/test_survey_plan__gate_plan.py`, `X/test_gate_wave__wave_checks.py` (now `wave-checks`'
own T26), `X/test_baseline__wave_checks.py`.

## 4. One rule, and what crosses to other groups

**R1, who may see text from inside the holdout wall.** It is shown when the call has no caller key
and standard input is a terminal, or when `callers.caller` names an agent type whose row of
`hooks.policy.tables()` is no spike row and has no `holdout` in `read_deny`. No marker, or
`PolicyInvalid`, is denied. `gate-plan`'s `PL.reads_holdout(inv)` and `verdicts-rest`'s `review
show --include-walled` both follow it.

**Needed of other groups.** `config-set`: `commands.{lint_report,format_report,scan_report}` and
`commands.fidelity`, strings, default `""` (a report key holds `sarif:<path>`). `agents-analysis`:
`ingest-deepen` cites a path unquoted. `agents-architect`: `delta-analysis` ends with `vsdd feature
route --run <id> --delta-file <path>`. `agents-support`: `toolchain` builds the test harness and its
JUnit report. `schemas`: `delta-data` requires the nine keys. `gate-guard`: the grants of
`gate-plan` 1.4, rows 2, 3, 5, 6. `status`: its branch in `store_step`. `importer`: its contract
ids given to `create`. `survey-plan`: `surveys.feature.INTENTS`, `surveys.plan.plan_scope`.

**Provided to other groups.** To `survey-plan`: P5; the gate `ingest`; `baseline.read`. To
`importer`: P6. To `survey-build`: `baseline.take_job`, `gate_red.measure(..., at=<sha>)`,
`evaluations.evaluation_write`. To `rules-order`: `steps.under_holdout(path) -> bool`,
`verdicts.is_walled(agent_type, finding) -> bool`, `walled_key(key) -> str`. To `doctor`:
`host.serves`, `plain_run`, `HostError`, `remote.address`, the double; `env.probe_tool()`. To
`rules-bash`: `host.MERGE_ARGV`. To `status` and `survey-build`: a wave's gate rounds
(`gate-wave` 3.5).

**Relied on as built.** `covering(project, subject, head=c)` returns a converged verdict whose head
is `c` whatever `delivery.base` is; `JobSpec.limit_seconds` stays. `verdicts-rest` and `jobs-rest`
change neither.

**For the close to settle across groups.** (a) The State group's `RS` P3 gives a baseline page as
`closure(_standing, <name>, "<part>-<NNN>")`; it is `closure(_standing, "baseline-page",
"<name>-<part>-<NNN>")` now. Its skip by `state: "baseline-page"` holds for both. (b) The evidence
subject `ingest` is dropped by nobody (`survey-plan` calls that gate under `""`). (c) `doctor` takes
a hunk in `D/host.py` (`plain_run(..., environ=None)` and two functions): `delivery-pr` is told
here, and `doctor` is After it. (d) `survey-plan`'s `plan_ready` has no caller in this group.

## 5. For the planning close

**Order.** `verdicts-rest` joins `rules-order`, `jobs-rest` and `origin-manifest` among the units
that wait for the first real run (`../ORDER.md` 3; `ORDER.md` 1). `gate-wave`: After `catalogue`.
`wave-checks`: After `gate-wave`. Seam 2 stands below `gate-plan`, `baseline`, `gate-wave`,
`verdicts-rest` and `jobs-rest`. Built at the same time, by the promises of section 2:
`gate-plan`, `baseline`, `gate-wave`, `delivery-pr`. Other groups' plans add: `importer` After
`baseline`; `doctor` After `delivery-pr` and `team-core`.

**Seam 2 also carries.** P1, with a test that each name is taken and another refused. The corpus
entries of this group's commands in `TH/cases/ordinary-commands.toml`: `vsdd gate spec --only
architecture`, `vsdd plan schedule --run <id> --wait 540`, `vsdd gate plan --story S-1.02 --run
<id>`, `vsdd feature route --run <id> --delta-file {tmp}/delta.json --wait 540`, `vsdd gate wave
--wave W-01 --run <id> --settle --wait 540 --json`, `vsdd gate ingest --run <id> --wait 540`, `vsdd
review show S-9.01`, `vsdd review prepare code S-9.01`. The schema names `route-data`, `baseline`,
`holdout-evaluation`, `job-record`, `env-result`, each outside the prelude.

**`paths.txt`.** Beyond the rows of `../ORDER.md`: `gate-plan` `G/{planlib,feature_route,cmd_plan,
cmd_feature}.py`; `baseline` `G/cmd_gate_ingest.py`, `U/fixtures/sarif/`; `gate-wave`
`G/{treejob_lanes,fixstories}.py`, `U/wave_project.py`; `verdicts-rest` `S/evaluations.py`;
`delivery-pr` `T/doubles/__init__.py`; each unit its schema, fixtures, `U/test_<key>_*.py` and the
cross tests of section 3. Sanctioned hunks: `wave-checks` in `G/gate_wave.py` (three row lines
between the markers) and one section of `SP/commands/gate-wave.md`; `status` in `S/steps.py`
(`store_step`, before the second `run_not_live` raise); `doctor` in `D/host.py`; `verdicts-rest` in
`U/test_state_steps.py` (lines 72 to 88) and `U/test_verdicts.py` (one test); `jobs-rest` in
`U/test_env.py` and `U/test_cmd_env.py`; `delivery-pr` in `U/test_delivery_checks.py` (two tests).
Story-path code accepted as added lines only: `baseline` in `G/{gatelib,gate_red,gate_demo}.py`
(guard: `grn::no_baseline_unchanged` and the unchanged `U/test_gate_*.py`); `delivery-pr` in
`D/{deliver,checks,cmd_story_deliver}.py` (added lines, and `def` lines that gain a keyword whose
default is today's behaviour). `delivery-pr` takes no hunk in `S/worktrees.py`.

**Spec pass.** `topics/gates.md` (GP-8): "`vsdd feature route` answers in the gate-result shape
under the name `route` and writes an evidence record, so that the `step-results` rule can check the
relayed result. `route` is not a gate: the gate names stay eleven." `topics/evidence-lookup.md`:
VR-5 alone (`verdicts-rest` section 6). The description of `gate` in the evidence record schema
names four gates (C1).

**Ledger, the takers of what these plans hand on.** `close-out`: G3-1 (a verdict about
`delivery.rebased.from` should cover `.to`); `S4R-delivery-C2-1`, after the first real run, with
this sentence for `local.for_record`: "after `without_root`, each path of `git worktree list
--porcelain` outside the project, as listed and resolved, longest first, becomes `a checkout outside
the project (<basename>)`; any other absolute token, `a path outside the project (<basename>)`";
`P3OPS-11` part 3 (a readiness chore when lint has only an exit status); `P3REQ-04` part 3
(`feature route` reads no measurement of the suite; `plan schedule` measures it itself); GP-1 (green
refuses a `trivial` story that touches a critical module, through `PL.critical_touched`); the
briefing line of `P3REQ-03`; `gate-wave`'s finding for G1 (a product started under the subject of a
wave runs in `.worktrees/_integration`, which a gate round and local delivery set again under it).
`gate-release` (3): the `mutation` row of `baseline.PARTS` (BL-1). `survey-build` (3): the calls of
`take_job` and of red `at`; the contract ids of an ingest (BL-2). `rules-bash` (3):
`host.MERGE_ARGV` in `merge-guard`. The user, through `survey-plan`'s question: an issue as a
notification, which the host module does not offer.

**Open questions the plans return.** For the user: the size limits of `gate-plan` (13 points, 10
files); the share of `gate ingest` (0.8, or a key); `wave-checks`' brownfield rule (a touched module
under its rate fails whatever its baseline score); `delivery-pr`'s rebase form and GitHub
Enterprise; `jobs-rest`'s `commands.ready`. Probes: `delivery-pr` P-GH on a scratch GitHub
repository; `gate-wave`, a wave result over 48,500 bytes; `jobs-rest`, the exit codes of `curl` on
Linux.
