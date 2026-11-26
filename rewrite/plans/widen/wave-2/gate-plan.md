# Unit plan: `gate-plan` (wave 2)

Package G5 (`SP/packages/G5.md`); spec `SP/commands/{gate-spec,gate-plan,plan-schedule,feature-route}.md`.
Base: trunk `f8db295b` with seam 1; step 6 (`4ee27b22`) touches nothing read here. After
`catalogue` and `cycles` (section 3 of their plans, as promises). Seam 2, below it, carries
`GE.GATES` (P1). P<n> is a promise between units, in full in section 2 of `RG`,
`RESOLUTIONS-gates.md` beside this plan. Paths as in `ORDER.md`; `SP` = `rewrite/spec`; `PL`, `SCH`,
`FR` = `G/{planlib,schedule,feature_route}.py`; `GE` = `S/gate_evidence.py`; `A`, `K` =
`S/{artifacts,catalogue}.py`.

## 1. Scope

**1.1 Built.** `gate spec`, by part, in delta or full scope; `gate plan`, with `--story` for one story
and, on a fast route, its admission; `plan schedule`, one job (waves, scenario counts, the plan gate,
the baseline check, the estimate); `feature route`, from a change analysis given as a file.

**1.2 Already there.** No G5 file. `admission.admit` and `require_story`: called, never edited.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The flag checks | `flags-plan` (3): rows in `gate_spec.CHECKS`, `PL.PLAN_CHECKS` | `[flags]` is not read |
| The `spec` claim; T-CLAIM | `team-claims` (4) | None taken |
| A hub | `hub-state` (4) | `cross_repo` given: "hub layout is not built yet" (T20) |
| Green fails a `trivial` story that touches a critical module | G2 (GP-1; `close-out`), by `PL.critical_touched(project, files) -> list[str]`, which raises `PlanRefused` | D12 (T17) |
| `gated()` across attempts; a fast route's two passes | `prelude` (3), `wf-feature` (4) | P-ORDER (T16) |

**1.4 Ordinary use** (`SP/workflows/{spec,plan,feature}.md`). Through `dispatch.main` with a caller
marker; rows 3 and 6 also through `bin/vsdd`.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | clerk: `vsdd gate spec`, a valid set | exit 0, `passed`, a record | T4 |
| 2 | planner: `vsdd gate spec --only architecture`; `--full` | that part; the whole set | T5 |
| 3 | clerk: `vsdd plan schedule --run <id> --wait 540`, again while `pending` | waves stored, `passed` | T22 |
| 4 | clerk: `vsdd gate plan` after it | `passed`, `metrics.scheduled` | T13 |
| 5 | story-writer, `plan` fix round: `vsdd gate plan --story S-1.02 --run <id>` | judged, not admitted | T15 |
| 6 | architect: `vsdd feature route --run <id> --delta-file <tmp>/delta.json --wait 540` | route in `cycle.json`, a record | T18, T21 |
| 7 | story-writer, fast route: row 5's command, the chore first; then again | `unit`, which `vsdd gate red` accepts; the same `unit` | T15 |
| 8 | A dangling reference; an item defined twice | exit 1, a finding with its owner | T4 |
| 9 | An uncovered contract; an unknown contract cited; a dependency ring; 14 points or none; a skeleton line; a lack with no chore | exit 1, each named | T8 to T12 |
| 10 | A change story before its readiness chore is delivered | exit 1, nothing created | T16 |
| 11 | `feature route` in an amendment run | `standard`; `cycle.json` byte for byte | T19 |
| 12 | A delta naming a module the map calls critical | not `trivial` | T17 |

No corpus rows: no shell text is read.

## 2. Files

**New.** `PL`; `G/gate_spec.py`, `G/gate_plan.py`; `SCH`; `FR`;
`G/cmd_{gate_spec,gate_plan,plan,feature}.py` (`needs="mounted"`; `output` `gate-result`, the
route's `route-data`); `P/schemas/route-data.schema.json` with `U/fixtures/schemas/route-data/`;
`U/gate_plan_project.py`; `U/test_gate_plan_{lib,spec,checks,admit,route,schedule,cli}.py`;
`X/test_{verdicts_rest,baseline,delivery_pr,wave_checks,schemas,gate_guard}__gate_plan.py`.

**Extended.** None. **Generated.** What `tools/build.py` writes for the schema; `--check` clean. Seam 2
lists `route-data` in `NON_PRELUDE_SCHEMAS`.

**Spec files** (`SP/commands/`, and the schema).
- `gate-spec.md`: syntax `[--full] [--only <part>] [--cycle <id>]`; D3, D4.
- `gate-plan.md`: `[--cycle <id>]`; 3.3's checks; D6 to D10; D7's limit; `CL-R3` part 3.
- `plan-schedule.md`: D5, D11, D13; "the scaffold chore, then the test-harness chore, each in a wave
  of its own"; waves are stored only when the gate passes.
- `feature-route.md`: `--delta-file`; 3.5's grammar, rule and tables; D2, D12; `CL-R1`.
- `SP/schemas/route-data.schema.json`: a pointer to the shipped file.

**Not touched.** `S/admission.py`, `S/commits.py` (D2), `GE`, `G/gatelib.py`, `G/jobs.py`,
`V/config.py`, the policy tables, `SP/workflows/`, `SP/records/`: the GP findings.

**Test support.** `U/gate_plan_project.py`, on `U/_repo.py::make_project` and
`state_fixtures.spec_file`: `project(tmp_path, *, baseline=False)` (an open cycle, an approved set;
artifacts from in-test strings valid under `catalogue` 3.1; a product directory `sp ace é/`),
`feature_run(root, route)`, section 4's stand-ins.

## 3. Interfaces this unit provides

**3.1 Common.** Every command prints one object from `PL.gate_result(gate, subject, sha, *, ok=True,
passed, failures=(), findings=(), metrics=None, evidence="", unit=None, extra=None) -> dict`, valid
against `gate-result`. On every path: `ok`, `gate`, `subject`, `passed`, `sha`, `evidence`, `failures`,
`findings` (at most 40, each a valid `finding` with `owner`), `metrics` (with `findings_total`),
`error` (`""` or `failures[0]`); `unit` only where a table says. Exit 0 when `ok and passed`, else 1;
usage is 2 with the dispatcher's relay object. `sha` is `digests.digest` of the files read, `""` when
none was. Each call measures and, last, writes one record `{gate, subject, sha, passed}` through
`GE.evidence_write`. `PL.cycle_of(project, *, run="", cycle="") -> str`: the run's
cycle, else `--cycle`, else the one open cycle. On every command "could not measure" is `ok: false`,
exit 1, `error` "<class>: <message>": `PL.guarded(fn)` makes it of the library's
`PL.PlanRefused(Exception)` (`code`, `message`), `StoreError`, `ArtifactError`, `RegistryError`,
`PolicyInvalid`, `WorktreeError`, `AdmissionError` and `OSError`. `ConfigError` stays the
dispatcher's exit 2; nothing else is caught. A registered function raises none of them.

**3.2 `vsdd gate spec [--full] [--only <part>] [--cycle <id>]`**: gate and subject `spec`.
`gate_spec.measure(project, subject="", run="", *, wait=None, retry="", full=False, only="",
cycle="", holdout=False) -> dict`, registered by `GE.register_gate("spec", measure)`; the subject
given is ignored (P5). `gate_spec.items(project, workflow, subject) -> list[str] | None`: P8.
`gate_spec.PARTS = {"product": "spec-product", "architecture": "spec-arch", "ux": "spec-ux",
"scenarios": "holdout"}`. `gate_spec.CHECKS`, ordered `(id, fn(scope) -> findings)`: S-VALID (errors
of `A.check_paths(..., references=True)`), S-ITEMS (errors of `A.tree_problems`). `metrics`: `scope`
(`full`, `delta`), `part`, `files`, `warnings`, `walled`.

| Path | `ok` | Exit | `passed` |
|---|---|---|---|
| Measured, no finding | true | 0 | true |
| Measured, findings; no file in scope ("nothing to check", no record) | true | 1 | false |
| Unknown part or cycle; several cycles open and no `--cycle` | - | 2 | - |

**3.3 `vsdd gate plan [--cycle <id>]`; `vsdd gate plan --story <id> --run <id>`**: gate `plan`, subject
`plan` or the story id. `gate_plan.measure(project, subject="", run="", *, wait=None, retry="",
cycle="") -> dict`, registered as `plan`, ignores its subject and judges the plan (P5); `--story`
goes through `gate_plan.measure_story`. `gate_plan.items`: P8.
`PL.PLAN_CHECKS`, ordered `(id, scopes, fn)`; a finding's
owner is `PL.owner_of("stories")`, P-SCEN's `product-owner`:

| Id | Scope | Fails when |
|---|---|---|
| P-VALID | both | `A.check_paths` has an error for a story file |
| P-APPROVED | both | `decisions.spec_approved` is false |
| P-COVER | plan | a contract of the delta (D6) has no covering criterion |
| P-GRAPH | plan | `depends_on` has a ring, or names a story neither in the cycle nor done |
| P-SIZE | both | `points` is absent or over `PL.STORY_POINTS_MAX` (D8) |
| P-TEXT | both | placeholder text (D7) |
| P-READY | plan | a lack (D9) has no chore |
| P-ROUTE | story, fast | a story that is no chore is not `fix` on `bugfix` or `hotfix`; its `cycle` is not the run's |
| P-ORDER | story, fast | a `repo-setup` or `toolchain` chore of the cycle is undelivered, and this is not one |
| P-WAVES, P-SCEN | plan, with waves | the stored waves differ from `SCH.layer` now (D11); a new wave has no scenario and no reason (D13) |

`metrics`: `scheduled` (waves stored and current), `stories`, `waves`, `estimate` (`{stories, waves,
agents}` on every measured path: P5), `lacks`, `admitted`,
`missing` (needs of the stored route that no admitted story answers).

| Path | `ok` | Exit | `passed` | `unit` |
|---|---|---|---|---|
| The plan passes; a story passes in any other run | true | 0 | true | absent |
| `--story` passes in a `feature` run on a fast route: admitted (`admitted_by` the run), now or before | true | 0 | true | the unit |
| A check fails | true | 1 | false | absent |
| `admit` refuses (no record); run unknown or ended; no such story; could not measure | false | 1 | false | absent |
| `--story` without `--run`; no story id | - | 2 | - | - |

**3.4 `vsdd plan schedule --run <id>`**, a job keyed by `plan schedule`, the cycle and the plan's
digest; work `vsdd.gates.schedule:work`; `error_shape` `{"gate": "plan", "subject": "plan"}`. The
result is the plan gate's; `metrics` gains `waves` (`{"W-01": [ids]}`), `scenarios` (`{wave: count}`,
`unassigned`), `baseline` (`head`; `suite`: `none`, `no_report`, `passing`, `failing`; `tests`,
`failed`). `SCH.layer(rows, *, fixed, done, limit) -> dict[str, list[str]]`, pure; `SCH.estimate(rows,
waves, config) -> dict` (`stories`, `waves`, `agents`). For `gate-wave` (P4):
`SCH.wave_scenarios(project, cycle, wave) -> list[str]` and `SCH.move_stories(project, cycle, wave,
stories) -> str`.

| Path | Answer |
|---|---|
| The job runs | `{ok: true, state: "pending", retry}`, exit 0 |
| The gate passes | `waves` written to `units/plan.json`, then the record; exit 0 |
| The gate fails | nothing stored; a failing record; exit 1 |
| The plan changed under the lock; the route is not `standard`; no live run; the job layer failed; no `gatelib.base_cases` | `ok: false`, exit 1 |

**3.5 `vsdd feature route --run <id> [--delta-file <path>]`**: schema `route-data`, the gate keys (gate
`route`, subject the cycle) and, on every path, `route` (`""`, `standard`, `trivial`, `bugfix`,
`hotfix`), `amendment`, `stories`, `readiness` (items `{need, kind, method, repo, depends_on}`; `need`
is `story`, `scaffold`, `harness`, `ci`), `reasons`. `FR.read_delta(text) -> dict` is 5.4's grammar;
`FR.INTENTS` (P5: `survey-plan`'s `surveys.feature.INTENTS`, imported); `FR.derive(delta,
*, critical) -> tuple[str, list[str]]`, one loop over `FR.ROUTE_ROWS`,
the rule of `feature-route.md` made exact: `hotfix` and `bugfix` need intent `bug-fix` and no
contract changed or added; `trivial` needs `feature` or `enhancement` and `files_estimate <=
FR.STORY_FILES_MAX`. A fast route gives one
`story` need and a readiness need a lack; `standard` none. The analysis is the key `delta` of
`cycles/<cycle>/units/feature.json`: the nine keys, `route`, `stories`, `readiness`, `run`, `at`,
`digest`. Without `--delta-file` the stored one is derived again.

| At the call | Result |
|---|---|
| The run holds the amendment | `standard`, `amendment: true`; `cycle.json` untouched |
| It does not; the cycle's `request` is the run's and its kind `feature` or `hotfix` | derived; `route` written; on `standard`, `run_set(amendment=True)` |
| Neither | `ok: false`, "run <id> did not open cycle <c> and holds no amendment" |

| Path | `ok` | Exit | `passed` |
|---|---|---|---|
| Derived and stored | true | 0 | true |
| The file fails the grammar: each problem in `failures`, nothing written | true | 1 | false |
| No file and none stored; the file absent, over 16,000 bytes or no JSON; no live `feature` run; a hub | false | 1 | false |
| No `--run` | - | 2 | - |

**Messages with a remedy** (T26): "several cycles are open (<ids>);
add --cycle <id>"; "no stored change analysis for run <id>; give --delta-file <path>"; "the stored
schedule is stale; run vsdd plan schedule again"; "readiness chore <id> is not delivered; deliver it
and run this again"; "the plan changed during scheduling; run this again"; "<n> findings are inside
the holdout wall; the product-owner runs: vsdd gate spec --only scenarios"; "the project lacks
<lack>: add a chore story in E-0 with impl_method: <method>".

**Changed promises.** `gate-result.unit` is absent in a `plan` run: GP-6.

## 4. Interfaces this unit needs

**At the base** (each opened): `dispatch` (`Command`, `Reply.of`, `Refuse`, `Invocation`);
`callers.caller`; `hooks.policy.tables().row`; `policy.load`; `schema.validate`, `load_registry`; `store` (`locked`, `git`, `parse_time`, `SCHEMA_DIR`, its errors);
`digests.digest`, `spec_file_set`; `decisions.spec_approved`; `cycles` (`cycle_read`, `cycle_write`,
`cycles_open`, `closure_read`, `closure_update`); `runs.run_require`, `run_set`; `admission.admit(root,
*, cycle, story, run, admitted_by) -> dict`; `worktrees.target_head`; `jobs` (`JobSpec`, `attach`,
`JobContext`); `gatelib` (`capped_failures`, `record_path`, `report_relative`); `GE.evidence_write`,
`register_gate`; `project.path_class`, `classify_worktree`.

**Seams.** Base code, through the real thing: T15 (`admit`, then `vsdd gate red`), T22
(`jobs.attach`), T4 (`step-results`).
- Wave 1, promised: `A.criteria`, `A.tree_problems`, `K.entries`, the `holdout-scenario` row's
  `contracts`, the skeleton `P/templates/story.md` (`catalogue` D11), `decisions.story_done`.
- `survey-plan`: P5; its builder writes the one cross test, `X/test_gate_plan__survey_plan.py`.
- Units built at the same time, each promise imported inside the function that calls it, stood in
  by a fixture and held by `X/test_<unit>__gate_plan.py`: P12, `gatelib.base_cases`, today's
  `_base_cases`; P11, `delivery.checks.ci_required`; P13, `checks.modules`. One not on the stack is
  a row of 5.1.
- Other groups: `schemas`' `delta-data` holds the nine keys with 5.4's types (the cross
  test holds `FR.read_delta` to its fixtures); `gate-guard` grants 1.4's rows 2, 3, 5, 6, which
  seam 2 adds to the corpus; `agents-architect`, `agents-support`.

**One home.** Read, not retyped: story kinds and default methods (`artifacts.toml`), classes and
owners (`classes.toml`, `walls.toml`), the wave limit (`limits.stories_per_wave_run`), criticalities
(`[story.frontmatter]`), the contract id (its `id` cell). New shared names: those of section 3, the
closure key `moved`, `PL.lacks`, `PL.READINESS`, `PL.owner_of`,
`PL.STORY_POINTS_MAX = 13`, `FR.STORY_FILES_MAX = 10`. `PL.impl_method(meta)` reads the kind table; T3 ties it to
`story_unit.build`; `rules-order`'s `stage_method` replaces it (GP-7).

**Facts about tools** (a `mktemp -d` clone, the state branch a linked worktree, git 2.50.1).
1. `git log --diff-filter=A --format=%H -- cycles/c-1/cycle.json` printed one commit id, `git log -1
   --format=%ct -- <path>` `1795697126`; for a path never committed both printed nothing, exit 0.
2. `git diff --name-only -z <commit> -- <dir>` listed a file changed and not committed and one
   committed later, not an untracked one, which `git ls-files --others --exclude-standard -z` listed.

## 5. Design decisions

- **D1.** `step-result.gates` holds gate results only and the route is relayed there, so
  `route-data` is the gate keys plus its own, with a record.
- **D2.** The analysis is a key of the `feature` closure (an open schema, checked by flush); a
  file of its own would need a row in `S/commits.py`.
- **D3. Scope.** The set is `spec_file_set` and the scenario files. Without `--full`, where
  `surveys.plan.plan_scope` (P5; absent: `full`) answers `delta`: the files changed since the
  cycle opened (D6), or the full scope when none changed. A part is one class's files; its owner is the planner row whose `write` holds it.
- **D4.** A finding under `.factory/holdout/` is printed only when
  `PL.reads_holdout(inv)` holds: rule R1 of `RG` 4, `review show`'s too (tied by the cross test).
  Else it is counted in `metrics.walled`, one failure line says who sees it, and the gate fails.
- **D5.** A story counts 4, 1 for a tests stage,
  `convergence.passes`, 1 if `demo`; plus 3 a wave.
- **D6.** The delta's base: the state commit that added the cycle's `cycle.json`, else the state
  `HEAD`. Scope `full`: every contract; else those that differ from the base or are
  untracked. A done story covers a contract only if its closure's `closed` is later than the
  contract's last change (fact 1; uncommitted is now).
- **D7. Placeholder text**: a body line equal to a non-heading line of the story skeleton; an
  `### AC-N` with no text under it; an empty `title`. Other filler passes: a limit written in
  `gate-plan.md`, one ledger entry.
- **D8.** 13 points, the old system's bound; 10 files for `trivial`. Constants, not keys.
- **D9.** Lacks: `scaffold` (`[paths].source` set and no `source` file at the local
  integration head), else `harness` (no test command, no `junit:` report path, no `tests` file, or a
  measured suite `none` or `no_report`); `ci` (a remote, and `ci_required` false: P11). The suite
  is `no_report` when, after `base_cases`, the kept report `evidence_dir(root,
  "_base")/<head12>.xml` is absent or does not parse. A draft or done `chore` of `E-0` meets a lack
  when its resolved method is `PL.READINESS[lack]`: `repo-setup`, `toolchain`, `ci`.
- **D10. `--story` admits only on a fast route.** A planned story is admitted by its wave; admitted
  in a `plan` run, its branch would be cut before the scaffold.
- **D11.** Fixed: a wave with a closure record, and a story's place in `moved`. A story whose
  `admitted_by` is not `plan` is in no wave, for `layer` and P-WAVES. New waves follow the highest
  fixed number: each unplaced `repo-setup` chore alone, then each `toolchain` chore alone, by id; then a
  wave takes the stories whose dependencies are done or placed earlier, by priority then id, up to
  `limits.stories_per_wave_run`.
- **D12. Critical modules are the tool's finding**: a delta module that `checks.modules.read` (P13)
  gives as `critical`, joined with the agent's list. A module with no row: never `trivial`.
- **D13. Scenarios are derived, never stored**: an `active` scenario belongs to the first wave by
  which every contract it cites is built. A wave with none has a reason when its stories cite no contract or a
  later wave's scenario cites one. Results carry counts, never an id.

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | Test |
|---|---|---|
| `factory.toml` invalid | exit 2, the relay object | T1 |
| A record, policy table or registry does not load; git fails | `ok: false`, exit 1, class and message | T1 |
| No file in the set or part; no story in the cycle; a file that cannot be read | `passed: false`: "nothing to check"; an `unreadable` finding | T4, T13 |
| `points` absent; `[paths].source` empty; no commit on the integration branch | a finding; "cannot tell whether the repository is empty"; `ok: false` | T10, T12 |
| `ModuleMapError`, or no reader; no `ci_required` on the stack | not `trivial`, with the reason; the `ci` lack by `delivery.ci = "none"` alone | T17, T12 |
| No test command; a command that writes no report, or one that does not parse; `base_cases` raises | `none`; `no_report`, never `passing`; the job's failure | T24 |
| `evidence_write` refuses or is busy; `base_cases` absent | `ok: false`, never `passed` | T2 |
| The delta file absent, a directory, too large, not UTF-8, not JSON, no object | `ok: false` naming the path, never its text | T20 |
| No story id; a `cycle` that is no safe segment; a path with a space and `é`; over 99 waves; over 40 findings; a list over 200 | exit 2; not of the cycle; read with `-z`; `passed: false`; capped; a problem | T1, T7, T23 |

**5.2 Kill points and shared state.** Tracked writes go through the stores, each of which takes
`flush.lock` for its own write; nothing here holds it across calls, and the suite is measured
outside it.
- `feature route`: (1) `delta`, (2) `cycle.json`, (3) the run, (4) the record. A kill in a gap leaves
  no record, so the step runs the command again; each write repeats to the same bytes (T21).
- `plan schedule`: (1) `waves`, inside `closure_update` once the digest computed there equals the
  job's, (2) the record. A killed worker is restarted and writes the same (T25).
- `--story`: (1) `admit`, which completes what a killed call left, (2) the record (T15).

**5.3 Destructive actions.** `cycle.json`'s `route` is replaced only for a live `feature` run that
holds no amendment and whose request opened the cycle (T19). `waves` is replaced only
with every fixed wave copied as stored (T23).

**5.4 Text the unit reads but does not control.** All closed; each is a grant.
1. The delta file: an object of exactly nine keys; `intent` in `FR.INTENTS`; `severity` in
   `surveys.feature.SEVERITIES` (P5) or `""`; `contracts_changed`, ids of contracts that exist; `contracts_added`, `modules`,
   `critical_modules`, at most 200 strings of 1 to 120 characters, the last within `modules`; `ui` a
   boolean; `cross_repo` a list of strings; `files_estimate` an integer from 0. Else a problem. Measured elsewhere: P-APPROVED, GP-1. T17: a second checker from the spec's sentence,
   differential.
2. Story files: the registry's frontmatter, `A.criteria`, D7. T9: a second coverage checker.
3. Specification and scenario files: `A.check_paths`. 4. `modules.toml`: P13's reader and its
   grammar. 5. The JUnit report: `junit.read_report`. 6. git: `-z` lists, a 40-hex
   id, an integer.

## 6. Findings

All four end `left-for-builder`; "Built here" is each part marked built.

**`P3SEAM-01`**. 1, the file input, and 2, validated and stored as `delta`: built (T18, T20). 3, its
readers: the story-writer is given the closure's path, which its row reads; the packet is
`survey-plan`'s. 4, text: `feature-route.md` here; `workflows/feature.md`, the architect's file and
method: W6, A2b (GP-2, GP-4).

**`P3REQ-02`**. 1, the base at admission: built at the base (T15). 2, two passes: W6 (GP-2); P-ORDER
built (T16). 3, the harness chore's own wave: built (T23). 4, the E4 assertion: `proof-drivers`.

**`CL-R1`**. 1, an amendment run is `standard`, and 2, it leaves `cycle.json`: built (T19). 3,
`records/cycle.md`, `workflows/feature.md`: S2a, W6 (GP-3, GP-2).

**`CL-R3`**. 1 and 2, `gated()`: B4a (GP-5); `metrics.missing` built for it (T15). 3, built (T15):
`gate-plan.md` says "measures the gate again, admits nothing new, and returns the same unit when the
story still passes".

The unit writes GP-1 (G2, `close-out`), GP-2 (W6; also, the route is read from `cycle.json`),
GP-3 (S2a: "`vsdd feature route` writes `route` only in the run that opened the cycle"), GP-4 (A2b),
GP-5 (B4a), GP-6 (C1), GP-7 (`close-out`), GP-8 (`topics/gates.md`: `route` is no gate; the
sentence is in `RG` 5).

## 7. Tests

T<n> is `test_t<n>_`: T1, T26 in `_cli`; T2, T3 `_lib`; T4 to T6 `_spec`; T7 to T14 `_checks`; T15, T16
`_admit`; T17 to T21 `_route`; T22 to T25 `_schedule`. A refusal test first shows the input accepted.

| | Proves | Break |
|---|---|---|
| T1 | 3.1 on every path of 3.2 to 3.5, against the schemas; 5.1 rows 1, 2, 9; P5: a registered function given `""` answers as `spec`, `plan` | drop `findings` on a refused path |
| T2 | `evidence_write` refusing, `base_cases` absent: `ok: false` | catch `StoreRefused` and pass |
| T3 | ties: `PARTS` to `classes.toml` and `spec_file_set`; one owner a class; `READINESS` and `impl_method` to the kind rows and `story_unit.build`; P8's `items`: paths by part, story ids, `None` | name a second owner |
| T4 | 1.4 rows 1, 8; an unreadable file; `step-results` accepts the relayed result and blocks it with `sha` changed | write the record first |
| T5 | D3 by hand: no baseline; one changed file; none changed; `--full`; `--only`; an untracked file | take `HEAD` as the base |
| T6 | D4: clerk, main session, no marker: left out, counted, failed; product-owner, a terminal: printed | decide by the agent's name |
| T7 | the cycle's stories: another cycle's, a `dropped` one, an unsafe `cycle` are out; a space and `é` | match `cycle` by prefix |
| T8 | P-COVER by hand: no delta; uncovered; a draft; a story closed before the change, and after; an empty baseline | ignore `closed` |
| T9 | P-VALID, P-APPROVED; P-GRAPH: none, self, a ring of three, a done dependency; 5.4's differential | accept a dangling contract |
| T10 | P-SIZE: none, 0, 13, 14 | compare with `>=` |
| T11 | P-TEXT: a skeleton line; an empty criterion; an empty title; the words as a heading pass | strip `#` first |
| T12 | D9: an empty tree; no suite; `ci` none, with and without a remote, and after another cycle's `ci` chore was delivered; each met by its chore alone | accept any chore |
| T13 | 1.4 row 4; P-WAVES once a story gains a dependency; a move and a run's fix story keep it current; no waves: `scheduled` false | skip P-WAVES |
| T14 | D13 by hand: one wave, one scenario; a scenario across two waves; a wave with no contract; a contract no scenario cites; a `retired` one; ids sorted; none printed | take the first wave citing a contract |
| T15 | 1.4 rows 5, 7; D10 on each route; the same unit twice; a failing story edited, then admitted; `missing`; a raise after `admit` | admit in a `plan` run |
| T16 | P-ORDER: refused, nothing created; admitted once the chore is merged | test the kind, not the method |
| T17 | the rule by hand: 10 files; 11; a contract changed, added; `bug-fix`; critical; `port`; a critical module by the map alone; no map. The differential | read `critical_modules` only |
| T18 | 1.4 row 6: `delta`, `cycle.json`, the run, the record; again with no file | skip `run_set` |
| T19 | `CL-R1`: an amendment run; a resumed standard run; a run of another request | write whenever derived |
| T20 | the grammar and file rows of 5.1 and 5.4; a hub; a holdout file as the path leaks nothing | print the parse error's excerpt |
| T21 | 5.2 for the route, a raise after each write; row 6 through `bin/vsdd` | write the record first |
| T22 | 1.4 row 3 through the real job and `bin/vsdd`; `--wait 0` is `pending` | store waves on a failing gate |
| T23 | D11 by hand: none; one; limit 2 with three, by priority; exactly 2; a chain; scaffold, harness, ci, a feature; a fixed wave; limit 1 with a dependent; 100 waves. P4's move: the next wave; a new last wave; not in the wave; kept by a second layout | sort ids as strings |
| T24 | the suite rows of 5.1 with a real test command, one that writes no report; D5: three feature stories in two waves are 30, in `metrics.estimate` | count a wave once; an absent report passes |
| T25 | a plan edited during the job; a worker killed after the waves | check the digest outside the lock |
| T26 | each message of section 3, then its remedy works | name `--cycle` where none helps |

Six cross tests: written, not run. Environment: the template's; a job test waits at most
60 s. While working: `tests/unit/test_gate_plan_*.py`.

## 8. Order of work, and what the builder returns

Before: `catalogue`, `cycles`, seam 2 in the base. Steps: the schema, its
fixtures, `tools/build.py`; `PL`; `gate_spec`; the plan checks; `gate_plan` with admission; `FR`;
`SCH`; the cross tests; the spec files, then `python3 -B rewrite/tools/spec_lint.py`. Also run
`test_gate_registry.py`, `test_schema_fixtures.py`, `tests/hooks/test_step_results.py`; the whole
suite and `tools/check.py` once before reporting. A `gate_*.py` only registers its gate at import.
The return is the template's seven items; findings go into `extra-widen-gate-plan.json`.

**Open questions.** The user: the size limit, 13 points a story and 10 files for `trivial`; other
numbers, or keys in `[limits]`, change two lines.
