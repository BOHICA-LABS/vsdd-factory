# Wave 2: review across the five planning groups

Opus reviewer, 2026-11-26. Read whole: the five group returns
(`rewrite/findings/results/widen-plan-wave2-{state,rules,gates,agents,tools}.json`, `result.integrated`
and `result.review`), `RESOLUTIONS-{state,rules,gates,agents,tools}.md`, `wave-2/ORDER.md` (the
planners' start; `paths.txt` does not exist yet), `../SHARED-FILES.md`, `../additive-files.txt`,
`../ORDER.md` (sections 1 to 6), `wave-1/ORDER.md` sections 3 and 9, `rewrite/findings/triage/widen-wave2.json`,
`rewrite/spec/topics/platform-proven-5.md` and `-6.md` (items 67 to 83), `rewrite/spec/decisions-later-2.md`
(D39), the handed findings in `rewrite/findings/pending/outcomes--orchestrator-widen-records-locks.json`
and `rewrite/findings/results/widen-walls-write.json`. Read in part, the sections that carry a crossing
interface: `gate-plan` 1 to 5, `survey-plan` 3 to 5, `baseline` 3, 4 and 5.4, `importer` 3.4 and 4,
`config-set` 3, `hook-core` 2 and 3.1, `team-core` 3.3 and 6, `delivery-pr` 3.4 to 4, `status` 2, 3.3
and 3.5, `schemas` 3, `flags-core` D7 and D8, `artifacts-rule` 4, `spike-bounds` 1.4, 6 and 8,
`rules-secrets` 3.2 and 8, `jobs-rest` 1, 3, 5 and 6, `lint` 1 to 5, `doctor` 3 and 6, `origin-manifest`
2 and 6, `agents-analysis` 4 and D4, `agents-architect` 1.4 and 3.3, `agents-reviewers` R10,
`agents-support` 3, `wave-checks` 3.6 and 5.4, `verdicts-rest` 6. Code read at the trunk (`4ee27b22` on
`77ed400f`): `tools/{build,check}.py` (the name sets and the three schema checks), `S/gate_evidence.py`,
`S/runs.py`, `V/config.py` (`SPECS`, `_COMMAND_KEYS`), `V/policy/{walls,artifacts}.toml`,
`P/methods/demo.md`, `T/lint/test_agent_files.py`, `U/test_policy.py`, `TW/toys/toy-build.js`, the
schema directories under `P/` and `rewrite/spec/`; `ruff` run once over shipped Python and `tools/`.
Nothing was edited but this file.

Paths are abbreviated as in `../ORDER.md`; `X/` is `next/tests/cross/`; `RS`, `RR`, `RG`, `RA`, `RT` are
the five `RESOLUTIONS-<group>.md`; `AF` is `T/lint/test_agent_files.py`.

## Verdict

The five groups fit together once the close writes seam 2's task and settles four interfaces. Every
need one group names of another is met by a plan of this wave or of wave 1 in the same signature, with
the exceptions below. No two plans define one new shared name: the five names that recur across groups
(`Check`, `CHECKS`, `run_checks`, `SECTIONS`, `KEYS`) live in different modules (`G/treejob`,
`G/gate_wave`, `V/doctor/table`, `H/fingerprint`, `S/status_report`, `V/flags/settings`, an agents lint).
The fifteen new commands collide with none at the trunk or in wave 1, and every word they need is
already in the right `[callers]` group of `V/policy/walls.toml` (checked word by word: `status`, `review
show`, `gate`, `gate spec --only`, `gate plan --story`, `feature route`, `plan schedule`, `note`,
`driver`, `review prepare`, `import --dry-run`, `checkpoint brief`, `doctor`; `config set` and `import`
are person-only through `gate-guard`). Units' own files are disjoint across groups; every file two
units change has an order and a division stated, but two (section 2, WC2-6, WC2-17).

**0 blockers, 4 majors, 15 minors.** The four majors:

- Seam 2's task, assembled from what four groups ask of it, would turn its own check red and leave two
  of the design's 51 schema names unlisted (WC2-1). Section 6 is the task.
- `importer` still writes the imported contract ids as a closure key; `baseline` now pages them, and a
  closure is capped at 16,000 bytes, about 2,000 ids short of this repository's own old artifacts (WC2-2).
- `jobs-rest` makes `env start` answer `ok: true, ready: false` for a product that never answered; the
  methods that start the product, `demo` and `agents-reviewers`' R10, treat only `ok: false` as
  `blocked` (WC2-3).
- The story-path rule is applied in three forms across the groups, so it is not settled which of
  `hook-core`, `status`, `survey-plan` and seam 2 wait for the first real run (WC2-4).

## 1. The interfaces that cross the groups

Every line of `provides_other_groups` and `needs_other_groups`, matched with the providing plan's text.

| # | Consumer ← provider | What crosses | How | Cross test | Holds? |
|---|---|---|---|---|---|
| 1 | `survey-plan` ← `gate-plan` | `register_gate("spec", fn)` and `("plan", fn)`, `fn(root, subject, run, wait=, retry=)`, subject ignored; `metrics.estimate = {stories, waves, agents}` on every measured path; `waves` in `closure(cycle, "plan", "")`; `feature route`: `cycle.json.route`, `delta` in `closure(cycle, "feature", "")`, `run_set(amendment=True)` | Promise (`RS` P1 = `RG` P5) | `X/test_gate_plan__survey_plan.py` | Yes (`gate-plan` 3.2 to 3.5) |
| 2 | `gate-plan` ← `survey-plan` | `surveys.feature.INTENTS`, `surveys.plan.plan_scope(root, cycle) -> str` | Promise, imported in a function | in 1 | Yes; `SEVERITIES` and `plan_ready` are promised and not used (WC2-11) |
| 3 | `gate-plan`, `agents-architect` ← `schemas` | `delta-data`: nine keys, `intent` enum = `INTENTS`, `severity` the four values and `""`, all required | Promise | `X/test_schemas__{gate_plan,agents_architect}.py` | Yes (`schemas` 3.1, `gate-plan` 5.4) |
| 4 | `survey-plan` ← `baseline` | `BL.read(project, name) -> Baseline \| None`, `BaselineError`; gate `ingest` called under `""`; a lister of standing closures skips `state: "baseline-page"` | Promise | `X/test_baseline__survey_plan.py` | Yes; `RS` P3 states the page in the old form (WC2-11) |
| 5 | `importer` ← `baseline` | `create(project, name, *, head, release_tag="", contracts=(), replace=False) -> dict`, no git | After | `X/test_baseline__importer.py` | **No**: `importer` 3.4 keeps a closure key `contracts` (WC2-2) |
| 6 | `survey-plan` ← `importer` | `closure(_standing, "import", "")` closed, the standing `spec` approved, requests queued; `tests.unit.importer_layouts` | Promise | `X/test_importer__survey_plan.py` | Yes, once WC2-2 moves the ids |
| 7 | `survey-plan`, `status` ← `team-core` | `commits.push` answers `ok` true, `pushed` false, `state` `"team"` with team use on | Promise; `status` After | `X/test_team_core__survey_plan.py` | Yes |
| 8 | `delivery-pr`, `doctor` ← `team-core` | `remotes.branch_remote(root, branch) -> Choice(branch, status, remote, message)`, `.ok` for `upstream`, `single`; raises `GitError` | Promise (`delivery-pr`), After (`doctor`) | `X/test_team_core__delivery_pr.py`; `doctor`'s `tp:team` | Yes (`team-core` 3.3; one home, `remote_of` dropped) |
| 9 | `doctor` ← `delivery-pr` | `host.plain_run(cwd, *, timeout=20.0)` (+ `environ=None` by `doctor`), `serves(address) -> Repo \| None`, `HostError` codes `missing`, `login`, `failed`, `unreadable`, `timeout`; `remote.address`; `DD/control.fail`, `calls` | After, three hunks | none needed | Yes; `delivery-pr` 1.3's words lag (WC2-12) |
| 10 | `hook-core` ← `config-set` | top-level properties of `config.schema.json` = `SECTIONS` (18) + `NOT_FINGERPRINTED` (9) | Promise | `X/test_config_set__hook_core.py` | Yes: the 23 sections of `tables/config-keys.toml` with `team`, `flags`, `coverage`, `perf` are exactly the 27 |
| 11 | `baseline`, `wave-checks` ← `config-set` | `commands.{lint_report,format_report,scan_report,fidelity}`, strings, `""` | Promise | `X/test_config_set__{baseline,wave_checks}.py` | Yes (`config-set` D8, D9; `mutation`, `ui_check` exist at the trunk) |
| 12 | `flags-core` ↔ `artifacts-rule` | `FROZEN_KINDS["flag"]`, `Kind.stem`, `Kind.id_of`; the two `catalogue.stamp` hunks | After (`flags-core` above) | `X/test_artifacts_rule__flags_core.py` | Yes (`RS` P9 = `RR` WG2-rules-6) |
| 13 | `rules-order` ← `status` | `driver.driver_read(project) -> {state, at, session}`, `StoreCorrupt` | Promise | `X/test_status__rules_order.py` | Yes (`status` 3.5) |
| 14 | `rules-order` ← `verdicts-rest` | `verdicts.is_walled`, `walled_key`, `steps.under_holdout`; `store_step` takes a walled finding | Promise; both after the first run | `X/test_verdicts_rest__rules_order.py` | Yes |
| 15 | `status` → `verdicts-rest`'s file | one branch in `store_step` before the second `run_not_live` raise | sanctioned hunk, `status` first | - | Yes (`RG` WG2-gates-21) |
| 16 | `rules-secrets` ← `jobs-rest` | `gates.jobs.product_ports(root, *, session_id=None) -> set[int]`, kept | the base | - | Yes (`jobs-rest` 3, "Unchanged") |
| 17 | `doctor` ← `jobs-rest` | `env.probe_tool()` for a `machine.curl` line (JR-4) | none | - | **No taker** (WC2-9) |
| 18 | `doctor`, `status` ← `hook-core` | `main.events_dir_of(environ, root)` kept over `events.events_dir_of` | wave 1 promise | - | Yes |
| 19 | `spike-bounds` ↔ `agents-analysis` | the runner's opening: `Read <plugin>/methods/spike.md`; `Write /tmp/vsdd-spike-question-<x>.json`; `vsdd spike open --question-file <path> --json` | Promise | `X/test_spike_bounds__agents_analysis.py` | Yes (`--json` is the dispatcher's); `/tmp` read is a probe (section 8) |
| 20 | `baseline` ← `agents-analysis` | the citation form in `ingest-deepen` | Promise | `X/test_baseline__agents_analysis.py` | **No**: "as git prints it" against "unquoted" (WC2-10) |
| 21 | `agents-product`, `agents-architect` ← `gate-plan` | `gate spec --only <part>`, `gate plan --story <id> --run <id>`, `feature route --run <id> --delta-file <path>` registered | After | - | Yes; the callers' groups are in `walls.toml` |
| 22 | agent units ← `schemas` | `score-data`, `module-map-data`, `delta-data`, `outline-data`, `sweep-data`, every property required | Promise | `X/test_schemas__<unit>.py` | Yes; `result-schemas.md` lacks the sentence `RA` SB needs (WC2-13) |
| 23 | `survey-plan` ← agent units | packet rows read `data.feasibility.issues`, `data.recommended` (no schema types either) | words | - | Yes in words; silent when absent (WC2-16) |
| 24 | `wave-checks`, `gate-plan` ← `agents-architect` | `modules.toml`: `[[module]]` with `name`, `paths` (globs), `criticality` | the `[module-map]` row and G-M | - | Yes (`artifacts.toml` `[module-map]`, `wave-checks` 5.4) |
| 25 | `gate-plan`, `baseline` ← `agents-architect`, `agents-support` | `delta-analysis` ends with `feature route --delta-file`; `toolchain` makes the suite write its report at `commands.test_report` | words | - | Yes |
| 26 | agent units ← `lint` | E3, E4 gone; `grant_parts`, `stamping_sources` public in `RL` | `RA` SA | - | Yes; `lint` D6 loosens a check one agent break relies on (WC2-15) |
| 27 | every unit ← seam 2 | name sets, `GATES`, `AF`'s tables, the gates group's corpus entries | seam | - | Task missing; section 6 (WC2-1) |
| 28 | every unit ← `lint`, `doctor`'s selftest, `observe`'s T14 | whole-tree checks | - | - | Rule needed (WC2-15) |
| 29 | `demo`, `holdout-eval`, `ui-review` ← `jobs-rest` | `env start` gains `ready` and `log`; `ready: false` at exit 0 | changed promise | - | **No**: callers not counted (WC2-3) |
| 30 | `status` ← `hook-core` | HC-3: the briefing and `vsdd status` list each rule with repeated `rule.error` events | finding written for a same-wave unit | - | **No taker** (WC2-7) |
| 31 | `registers-spikes` (1) ← `spike-bounds` | `admissions.asker_types(project, *, session_id, agent_id, now="")` | wave 1 promise | - | Yes (the built call passes the three named arguments) |
| 32 | `doctor` ← `origin-manifest` | the row `Check("origin.install", "origin", "vsdd.doctor.checks_origin:install")` | Row; `origin-manifest` After `doctor` | - | Yes |
| 33 | `origin-manifest` ← `schemas` | `schemas` restamps `WF/*.js`; the manifest is built above it | order | - | Yes while `origin-manifest` waits for the first run |

## 2. Findings

### WC2-1 (major) Seam 2's task, as the groups ask it, would not build

Four groups name what seam 2 carries (`RS` 5 "Seam 2"; `RR` WG2-rules-4 and the rows of `hook-core` and
`spike-bounds`; `RG` P1 and section 5; `RA` SA) and none wrote the task. Put together, five things are
missing or wrong:

1. `tools/check.py::relayed_outputs_require_every_property` reads each relayed schema file by name
   (`read_json(PLUGIN / "schemas" / f"{name}.schema.json")`). The state group asks seam 2 to add
   `release-result` and `repos-split-result` to that tuple, but seam 2 stands below `schemas`, which
   ships them: on seam 2's own tree the check raises on a missing file, and the seam's check is red.
2. The design has 51 schemas (`rewrite/spec/schemas/`), not 50 (`../SHARED-FILES.md`): the 30 shipped,
   the 20 `SHARED-FILES.md` gives owners, and `workflow-launch` (decision D36, package P4), which has no
   owner row there. `work-claim` (`team-claims`) and `workflow-launch` belong to no wave 2 unit, but the
   sets are "edited by nobody after" seam 2, so both must be listed now. Both are records read by Python,
   never by a script: `NON_PRELUDE_SCHEMAS`.
3. `schemas_are_the_single_source` in `tools/check.py` is an exact-set test (`shipped == required`, 30
   names). One-sided per `SHARED-FILES.md`, it needs the list of 51 to stand somewhere in code.
4. `RG` 5 lists eight corpus entries for the gates group's commands with no `caller`, no `where` and
   `<id>` placeholders, which the corpus form of seam 1 (item 4) does not allow.
5. `GATES` replaces the literal tuple in `evidence_write` (`S/gate_evidence.py` line 89): a changed
   statement of story-path code, which the close must accept (WC2-4).

**Resolution.** Section 6 is the task, in the form of `wave-1/ORDER.md` section 3. The close copies it
into `wave-2/ORDER.md` section 3 and gives `SHARED-FILES.md` the count 51 and an owner for
`workflow-launch` (the unit of P4).

### WC2-2 (major) The imported contract ids: a closure key in `importer`, pages in `baseline`

`importer` 3.4: "`BL.create(W, "import", head=..., release_tag=...)` alone writes the closure's
`baseline`. Then `closure_update(W, "_standing", "import", "", ...)` sets `state: "closed"`, `closed:
now`, `proven` and `contracts`, the ids imported as draft." `baseline` 3.1 and 3.2 (`RG` WG2-gates-6):
`create(..., contracts=())` pages the ids into `baseline-page` closures of at most 400 items, because
"this repository's own old artifacts hold about 2,000 contract files ... and a closure is capped at
16,000 bytes". With the plan as written, an import of this repository's own `factory-artifacts` writes
a closure over its cap: the `closure_update` is refused and the import fails at its last write, after
every artifact is written. `RS` WG2-state-1 foresaw it ("passes the ids there when its plan is corrected
for the built `baseline`"), and `RG` marks it for the close; `importer`'s plan has not moved. `RS` P4
(the import closure "with `baseline` (P6), `proven` and `contracts`") and P6 (no `contracts=`) carry the
old form into the text the close will copy into `wave-2/ORDER.md` 6.

**Resolution.** `importer` 3.4: `BL.create(W, "import", head=<the integration branch's commit>,
release_tag=<fact 4, or "">, contracts=<the ids imported as draft>)` writes the baseline and its contract
pages; the `closure_update` sets `state`, `closed` and `proven` only. Its A1 and `X/test_baseline__importer.py`
read the ids through `BL.read(root, "import").contracts`. `RS` P4 and P6 are copied in `baseline` 3.2's
signature. `proven` stays a key; the close checks that the old tree's proven properties fit (they are a
few dozen, not thousands).

### WC2-3 (major) `env start`'s `ready: false` meets methods that block only on `ok: false`

`jobs-rest` 3.1: a launched product that does not answer in `READY_SECONDS`, or a machine without
`curl`, answers `ok: true`, exit 0, `ready: false`; "A start in flight" and "not yet listening" (today's
refusals) go. Its "Changed promises" counts the callers by `grep` at the base: `P/methods/demo.md`, which
"reads `url`". In this wave `agents-reviewers` R10 adds two more readers (`holdout-eval`, `ui-review`):
"`ok` false means `blocked`, with its `error` and `log`". After `jobs-rest` lands, the holdout evaluator
of a slow or broken product gets `ok: true` and goes on against an address that does not answer: it
scores the scenarios as failing, and the wave gate opens fix rounds on a product whose code may be
right. `demo.md` step 1 says nothing of either key. `jobs-rest` waits for the first real run, so the
agent units are built first and cannot see the new key.

**Resolution.** One sentence in the three methods now, harmless before `jobs-rest` lands: "`ok` false, or
`ready` false, means `blocked`, with its `error` or the `log` it names." `agents-reviewers` R10 takes it
for its two methods; `agents-support`'s hunk in `methods/demo.md` (step 2 already) widens to step 1.
`jobs-rest`'s "Changed promises" names the three files as callers and its `cli::` test, or an `agents`
lint, holds the sentence. A slow start then shows as `blocked` with the log's `# not ready:` line, which
says what to fix.

### WC2-4 (major) The story-path rule in three forms

`../SHARED-FILES.md` (story-path code): until the first real run has passed, a unit "adds functions,
modules and rows", and one "whose work is such a rewrite starts only after that run". The groups read it
three ways:

- Rules: a changed statement is marked **(c)** and the close accepts it or holds the unit.
  `hook-core` has five (the call in `emit.finish`, `EventLog.read`, the rebinding of
  `main.events_dir_of`, `MARKER_SCHEMA`, the body of `Ctx.new_content`); WG2-rules-19 leaves it open.
- Gates: added lines and "`def` lines that gain a keyword whose default is today's behaviour" pass
  (`baseline`, `delivery-pr`); a rewritten body waits (`verdicts-rest`, `jobs-rest`).
- State: "additions" without marks. `status` changes the call in `H/liveness.py::_release` (it now passes
  `reason`), gives `run_end` and `lock_release` a keyword and adds a branch to `run_require` and to
  `store_step`; it also edits `P/py/launch.sh`, which every hook call runs. `survey-plan`'s R1 turns the
  `_request_queued` guard of `S/route.py` into `routes.before_rows` (`RS` open question).
- Seam 2 changes line 89 of `S/gate_evidence.py` (WC2-1).

None of these is wrong in itself, but the close cannot decide `hook-core` by one rule and `status` by
another. The choice has reach: holding `hook-core` for the run also holds `artifacts-rule`,
`spike-bounds` and `rules-secrets` (stacked above it), `flags-core` (After `artifacts-rule`) and
`importer` (After `flags-core`).

**Resolution.** One rule in `wave-2/ORDER.md` section 1, the gates group's widened by one clause:
"Before the first real run a unit may add functions, modules, rows and branches, and give a function a
keyword whose default is today's behaviour. A changed statement of story-path code is listed here by
file and statement; each listed one is accepted when a test of the story path that passes at the base
(named beside it) passes unchanged on the unit. Any other rewrite waits for the run." The list: the
five of `hook-core` (held by `TH/test_*` of the three built rules and `T/lint/test_hooks_wiring.py`);
`status`'s `_release` call (`TH/test_liveness.py`); `survey-plan`'s R1 (the story cases of
`U/test_route.py`, of which `survey-plan` changes only `test_unbuilt_state_is_loud`); seam 2's line 89
(`U/test_state_gate_evidence.py`, `TH/test_step_results.py`). The stack is still run through the story
run from its top before it lands (`ORCHESTRATION.md` 5.3).

### WC2-5 (minor) Six units of two groups wait on `observe` through `hook-core`

`hook-core` is After `observe` (`RR` WG2-rules-9) only for its hunk in `U/test_observe_event_types.py`
(the seven OBS-1 rows documented, `KNOWN_UNDOCUMENTED` emptied). It stands below `artifacts-rule`,
`spike-bounds` and `rules-secrets`; `flags-core` is After `artifacts-rule` (`RS` WG2-state-12, for the
order of the two `catalogue.stamp` hunks and for X2 to run on its own stack); `importer` is After
`flags-core` (`RS` WG2-state-13, for a pinned count in `U/test_policy.py`, 23 then 24). So two state
units wait for a wave 1 unit that is not yet cut, through a rule unit, for reasons that are a test hunk
and a number.

**Resolution.** Drop `hook-core`'s After on `observe`: the test hunk goes, as a named hunk in
`paths.txt`, to whichever of `hook-core` and `observe` is cut second (if `observe` is second, its plan
is corrected at the cut: the rows are documented by then). Keep the other two Afters, which are cheap
once `hook-core` is free. The cut order in section 11 then lets `flags-core` and `importer` follow
`artifacts-rule` without `observe`.

### WC2-6 (minor) `S/commits.py` and `U/test_records_locks_push.py` take hunks from two units

Handed since the planners started: WR-records-locks-6, -7 and -C2-1 go to `status`, "a named hunk in
`S/commits.py`" and three tests in `U/test_records_locks_push.py` (`push::config_get_fault`,
`push::tracking_fault`, `push::rc_misshapen`, `push::relist_sandboxed`, and `result['branch']` asserted
in `never_raises`). `team-core` already has hunk H in `push` (the early answer `state: "team"`) and the
`[team]` case of `push_paths` in the same test file. `status` is above `team-core` (`RS` 5).

**Resolution.** `paths.txt`, file owner `records-locks`: `team-core` hunk H in `commits.push` and the
`[team]` case of `push_paths`; `status` the one `except GitError` in `commits._push` after the mount's
head is read (replacing the three `git_fault` calls and `git_fault`), the docstring of
`_rc_push_command`, and the five tests named above. `status`'s plan is 27,978 bytes: the close fits the
three findings by shortening elsewhere, or gives them a `widen-fix-open` run after `status` lands.

### WC2-7 (minor) HC-3 is written for a unit of this wave that does not build it

`hook-core` 6 writes HC-3 for H9 and S2c, `status`'s packages: "`topics/hook-failure.md` has the briefing
and `vsdd status` list each rule with repeated `rule.error` events; nothing does." The spec says so
(`rewrite/spec/topics/hook-failure.md` line 46), and `status`, built at the same time, has no such check
or line. Without it the `rule_error` block's remedy ("restart Claude Code") has nothing that shows the
person which rule keeps failing.

**Resolution.** One module and row of `status`'s section table (`problems` over the event log, which
`status` already reads through `main.events_dir_of`), in `status` if its size allows, else in
`survey-story`'s row of the same table, else a ledger entry for `close-out`. The close names the taker in
the ledger now.

### WC2-8 (minor) `D33-22` part 3 has two takers in words and none in fact

`team-core` 6: "(3) Doctor's own lines: `doctor`. ... remainder for M1: 2; for T1: 3". `doctor` 1.3 and 6
(`RT` WG2-tools-13): every team line, "T1's part 3 too: `team-sync`". The ledger will get two outcomes
that disagree.

**Resolution.** `team-core`'s outcome text: "remainder for M1: 2, 3" (`team-sync` adds every team row of
`doctor`'s table); `doctor`'s `team.pending` line stays the placeholder until then.

### WC2-9 (minor) JR-4, the missing-`curl` line, is handed back and forth

`jobs-rest` 6: "JR-4 (T1): `doctor` reports a missing `curl` (`env.probe_tool()`)". `doctor` 6: "Not here:
... JR-4 (`jobs-rest`)". `RT` WG2-tools-14 leaves the owner to the close ("`machine.curl` (`jobs-rest`,
else `close-out`)"). Until someone builds it, a machine without `curl` learns it only from `env start`'s
log line.

**Resolution.** `jobs-rest` takes it as a Row: a module `V/doctor/checks_jobs.py` with one `Check`
(`machine.curl`, warn when `env.probe_tool()` is `None`) and its line in `doctor`'s table; `jobs-rest`
gains `doctor` in its After, which costs nothing, since it waits for the first run. `jobs-rest`'s files
and `paths.txt` gain both.

### WC2-10 (minor) The citation form: "as git prints it" against the unquoted path

`agents-analysis` D4: "`` `<path>:<line>` `` or `` `<path>:<first>-<last>` ``, the path relative to the
codebase root as git prints it, in one pair of backticks". `baseline` 4 (N2) and 5.4 (1): a citation is
the text between two backticks "equal to a listed path", the path unquoted as `git ls-files -z` gives it;
its T `space_non_ascii` cites `s p/mó.py` raw. Plain `git ls-files` (the analyzer's own corpus entry)
prints `"s p/m\303\263.py"`. An analyzer that follows its method cites such a file in the quoted form
and `gate ingest` counts it uncited. `RG` WG2-gates-26 hands the fix to the close.

**Resolution.** `agents-analysis` D4: "the path relative to the codebase root exactly as `git ls-files -z`
gives it, never in git's quoted form". Its x2 already has a non-ASCII name, so the cross test holds the
change.

### WC2-11 (minor) Promise texts for `wave-2/ORDER.md` 6 that are not the providers' words

The close copies `RS` 2 and `RG` 2 into `wave-2/ORDER.md` 6. Four places differ from the provider:

1. `RS` P3: "a page is `closure(_standing, <name>, "<part>-<NNN>")`"; `baseline` 3.1: `closure(_standing,
   "baseline-page", "<name>-<part>-<NNN>")`. `survey-plan` skips by state and holds either way.
2. `RS` P6 has no `contracts=`; `baseline` 3.2 does (WC2-2).
3. `RS` P2 promises `SEVERITIES` and `plan_ready` to `gate-plan`. `gate-plan` imports neither: it checks
   `severity` as "a criticality or `""`" from `[story.frontmatter]` (5.4), the same four values, so the
   list has two homes; `plan_ready` has no caller in either group (`RG` 4 (d)).
4. `gate ingest` records its evidence under the subject `ingest` (`baseline` D11); `survey-plan` D8 drops
   the evidence of each non-empty `FR.GATE_SUBJECTS` value, and `ingest`'s is `""`, so nothing ever drops
   it (`RG` 4 (b)).

**Resolution.** Copy P3 and P6 in `baseline`'s words. `gate-plan` 5.4 checks `severity` against
`surveys.feature.SEVERITIES` (imported in the function, as `INTENTS`), so the list has one home; P2 drops
`plan_ready` or names its caller. `survey-plan` D8 drops `ingest` at the `ingest` close, as it drops
`spec` and `plan` (the gate's recorded subject is a constant).

### WC2-12 (minor) `delivery-pr` 1.3 does not state the hunk `doctor` takes in its module

`delivery-pr` 1.3: "`doctor` (2, after this unit): the branch-protection question, one function (3.4) and
one handler row (3.6)". `doctor` (`RT` WG2-tools-3) takes the keyword `environ=None` on `plain_run`, two
functions (`tool_status`, `protection`), one `HANDLERS` row `("api",)` and `control.set_api`. The
provider's own plan should say what another unit will add to its files.

**Resolution.** `delivery-pr` 1.3: "two functions, one keyword, one handler row and one control function";
`paths.txt` the three hunks (`RT`, "For the close" 3).

### WC2-13 (minor) `schemas` lacks the sentence the agent units build on

`RA` SB 1: `data` holds the step schema's fields "and, beside them, only a field a script reads", named
in the method's Result "until a schema types it". `RA` 3 item 4 asks `schemas` to say so in
`SP/topics/result-schemas.md`, which is `schemas`' file this wave. `schemas`' plan has the sentence the
agent units would break ("every property required"), not the exception, and its open question 1 still
names three fields where `RA` SB names five.

**Resolution.** `schemas`' new sentence in `result-schemas.md` gains: "except a field a script reads,
which stays in `data` and is named in the method's Result until a schema types it (`S5P-N2` part 3)";
open question 1 names `superseded`, `feasibility`, `clones_required`, `port_candidates`, `recommended`.

### WC2-14 (minor) `origin-manifest`'s contingent hunk is in the hand-written prelude

On the probe's answer "differ", `origin-manifest` changes "lines 1 and 11 (the dash in comments to `--`),
lines 3486 and 3556 (the middle dot in label strings to `-`)" of `next/workflow-lib/prelude.js`. The
hand-written prelude is inside the fence from wave 2 on, and after step 6 it is `prelude` (3)'s
(`../SHARED-FILES.md`); line numbers move with the generated block that `schemas` grows by seven literals
(they are right at `4ee27b22`).

**Resolution.** The change is the fence owner's, made in the fix round after the probe answers, before
`origin-manifest` is cut; `origin-manifest` keeps `ASCII_ONLY` and returns the need. The plan names the
four places by their text (`// workflow-lib/prelude.js —`, `*.schema.json —`, `` `${subject} · ${name}
#${n}` ``, `` `${subject} · ${name}${n > 1 ...` ``), not by number.

### WC2-15 (minor) Whole-tree checks of one unit meet every other unit's files

Three checks of this wave read files other units write: `lint`'s ruff (`RUFF_KNOWN` is the count at
`lint`'s base, so a finding above `lint` fails), L-DEAD, L-SIZE, L-XREF and D13 (`#!/bin/sh`) over every
shipped file; `doctor`'s `th:selftest`, the real `vsdd hooks selftest` over every registered rule; and
`observe`'s T14 over every event type in shipped Python, strict once `hook-core` empties its exemptions.
`lint` is After `observe`, `preview`, `export` and `ci`, so it will stand above most of the wave. None of
the other plans can run these checks on its base. The rules group settled the selftest case (WG2-rules-10:
"a case another gate blocks first is that unit's finding"); the other two have no such rule. Measured at
the trunk, the ten ruff findings sit in files that six wave 2 units edit (`H/writes.py`,
`R/step_results.py`, `S/{artifacts,decisions,gate_evidence,locks,unit_outcome}.py`, `tools/build.py`).
Related: `lint` D6 makes `vsdd list contract` pass, so `agents-architect`'s L7 break (a span `vsdd list
contract`) no longer fails once `lint` is below (`RT` WG2-tools-20).

**Resolution.** `wave-2/ORDER.md` states for every plan: no new ruff finding in a file it creates or edits
(`REVIEW-CHECKLIST.md` 3); the lint contract of `lint.md` 3.2 with `tests/lint/dead-words.toml`; and "a
failure that `lint`, `doctor`'s selftest or `observe`'s T14 finds in another unit's file, on a stack, is
that unit's fix round; the finding unit reports it and does not edit the file". `agents-architect`'s L7
break names no command.

### WC2-16 (minor) The packet's rows for fields no schema requires

`survey-plan` 3.4: the packet row `issues` reads `data.feasibility.issues`, `recommended` reads
`data.recommended`. Neither field is in a schema (`RA` SB; `schemas` open question 1), so the platform
never refuses a step that leaves them out, and `survey-plan` 5.1 says nothing of an absent key. A packet
built from an `architecture` step that returned no `feasibility` shows no issues, and the person approves
without knowing none were reported. See section 4.

**Resolution.** `survey-plan` 5.1 gains a row: a `data` key the row reads that is absent, or not the
type named, gives the packet line "the <step> step returned no <field>" (never an empty section); T17
holds it.

### WC2-17 (minor) How a later unit adds a row to `status`'s table

`RS` 2 ("rules that hold across the group"): "A row for the survey, the checkpoint or `status` is one new
module, found by the table's owner; nobody edits `FR/__init__.py` or `S/status_report.py` for it."
`status` 3.3: `SR.SECTIONS` stands "between `# >>> sections` and `# <<< sections`" and "a later unit adds
a module and one row", which is an edit of `S/status_report.py`. `survey-story`, WC2-7's row and wave 3's
`team-sync` and `origin-report` need one answer. `../SHARED-FILES.md` (row tables) reads like the
markers form, as `doctor`'s table and `gate_wave.CHECKS` do.

**Resolution.** The markers form: `S/status_report.py` joins `additive-files.txt` (rows between the
markers, unordered); `RS` 2's sentence names only `FR/`, whose rows are found by module.

### WC2-18 (minor) Two readers of a story's method

`gate-plan` 4: "`PL.impl_method(meta)` reads the kind table; T3 ties it to `story_unit.build`;
`rules-order`'s `stage_method` replaces it (GP-7)". `rules-order` 3.4 adds
`story_unit.stage_method(root, story, agent) -> str`. Two homes of one rule, tied by a test, one waiting
for the first run. Acceptable as planned (a gate module may import state code, but `gate-plan` cannot
wait for `rules-order`); GP-7's taker must be named.

**Resolution.** GP-7 in the ledger for `close-out`, with the fold "`PL.impl_method` calls
`story_unit.stage_method` for the stage that implements"; T3 stays until then.

### WC2-19 (minor) Findings claimed against the triage

Section 3 has the list. In short: one finding the triage assigns and no plan claims (`S4R-delivery-C2-1`);
three claimed by two plans (`D33-1`, `D36-14`, `XF2`); two claimed and in no triage entry (`P3BLD-24`,
`S5P-N7`); one part handed to same-wave units that do not claim it (`PR4-2` part 3); seven handed findings
the close adds (section 5).

## 3. Findings claimed against the triage

Computed from `units[].findings_claimed` against `rewrite/findings/triage/widen-wave2.json` (120
entries, no id twice).

| Id | Triage | Claimed by | Resolution |
|---|---|---|---|
| `S4R-delivery-C2-1` | `delivery-pr` | nobody | `RG` WG2-gates-12 defers its one rewritten body (`local.for_record`) to `close-out` after the first run. `delivery-pr` writes the outcome `left-for-builder` with `RG` 5's sentence for `close-out`, so it claims it as "nothing built here" |
| `D33-1` | `team-core` | `team-core` (part 1), `config-set` (parts 2 to 4) | Both partial and disjoint: the triage gains `config-set` |
| `D36-14` | `doctor` | `doctor` and `origin-manifest`, both whole | `origin-manifest` builds the O-INSTALL row and the eight cases (`RT` WG2-tools-1): the triage entry moves to `origin-manifest`; `doctor` drops the id |
| `XF2` | none (wave 1 `export`'s) | `doctor` and `lint`, both whole | XF2 is "T1, B0": `doctor` "XF2 [partial: T1's Node line]", `lint` "XF2 [partial: B0's `repo-layout.md` sentence]"; both join the triage when `export`'s record enters the ledger |
| `P3BLD-24` | none | `agents-product` | In the ledger (A2a, A5, B4a, H7): the triage gains it for `agents-product`, partial, the rest named |
| `S5P-N7` | none | `agents-analysis` (whole) | In the ledger (A3, E2, H8, S6). `spike-bounds` 6 says "its H8 part is this unit" and does not claim it: `agents-analysis` partial (A3), `spike-bounds` partial (H8), remainder `story-rest` |
| `PR4-2` part 3 | `jobs-rest` | `jobs-rest`, which hands part 3 to A4, A5, B6 | Those are `agents-builders`, `agents-support` and `lint`, cut before `jobs-rest` and not claiming it. `agents-support`'s `probes-4-apply-C2-3` builds the re-run sentence and its lint (`L::rerun`): `jobs-rest`'s outcome says "part 3 built by `agents-support`" |
| `RI-2`, `GG-3`, `OBS-5`, `CI-F1`, `CI-F2`, `CI-F4` | none | `survey-plan`; `lint` | Wave 1 units' findings, not yet in the ledger (their records enter it when the units land): cite by id; the triage gains them then |

The rest match: every other triage entry is claimed by its unit, and no other claim names a unit the
triage does not.

## 4. Failures that would be silent

- **`env start`'s `ready: false` at exit 0** (WC2-3): the evaluator goes on against a product that never
  answered, and its scores read as the product failing.
- **An absent `data` field in the packet** (WC2-16): no issues shown reads as none reported.
- **`flags.key_env`** is loaded by `flags-core` and not read by `rules-secrets` until `flags-story`
  (wave 3): `named_secret_variables(ctx)` is `frozenset()`, so a secret the person names there is
  neither blocked nor masked by `hook-core`'s `redact_values` (which reads only `SECRET_NAME_RE`). `RR`
  WG2-rules-20 puts it in the spec ("Until then `flags.key_env` is loaded and not read by the rule").
  Declared, so not a finding; the close lists it among the limits until wave 3.
- **The wave gate before `wave-checks`**: `gate-wave` names `mutation`, `fidelity`, `ui` as `not built
  yet` in `metrics.skipped` while no row stands. Inside the gates group and declared; noted because it
  is the one gate of the wave that passes with a design check unmeasured, between two units.
- Checked and loud: `gate-plan` with no module map or no `ci_required` (not `trivial`, the reason
  given); `wave-checks` with a module map outside G-M (failed); `baseline` on a corrupt record (strict);
  `artifacts-rule` on a `lock` cell nothing answers (`lock_unreadable`); `spike-bounds` on an unreadable
  ledger (`()`, writes blocked); `evidence_write` on a gate not in `GATES` (`schema_invalid`); `doctor`'s
  unknown branch-protection shapes and `team.pending` (`unmeasured`); `survey-plan`'s notify failure
  (`notify.failed`).

## 5. The settled items, as they land in the plans

- **The trunk at `4ee27b22`.** One plan names a step 6 item as absent: `config-set` 4 ("`first-run`:
  `INT0`, with `spikes.per_step` and `per_run` of that kind; on a base without it the plan is corrected"):
  `INT0` and both rows are built (`V/config.py` lines 53, 166 and 167); the sentence names them as
  built. No plan names `toy-steps.js`, the story workflow or `E/` as absent. Every plan's base line
  (`f8db295b`) is the close's to restate.
- **Handed findings, to be taken into the plans** (none is in a plan's `findings_claimed` yet):
  `ORCH-12` to `jobs-rest` (taken; its D8 is the measured form, KILL to the group in every case);
  `WR-records-locks-6`, `-7`, `-C2-1` to `status` (WC2-6 names the hunks); `WB-records-locks-1` to
  `schemas` (`decision-record.schema.json` gains `ref`, `closure-record.schema.json` gains `proven`, both
  open: the two shipped schemas join `schemas`' "Extended" list and its fixtures, and no other unit of
  the wave edits either file); `WR-walls-write-11`, `WR-walls-write-F2-2` and `WB-walls-write-2` to
  `rules-order` (`R/tests_first.py`'s second `_FILE_TOOLS` imports `paths.FILE_TOOLS`; `H/writes.py`'s
  writer table gains `install`, `rsync`, `tar -C`, `curl -o`, `wget -O`, `patch` and `git -C <dir>` on
  the state directory; the `@<method>` grants are its D5 already). All of these files are already the
  taking unit's or carry its named hunk, but `S/commits.py` and `U/test_records_locks_push.py` for
  `status`, `decision-record.schema.json` and `closure-record.schema.json` for `schemas`. Three of the
  plans are within 30 bytes of 28,000 (`status`, `rules-order`, `schemas`): the close pays for the
  additions in the same plan.
- **The suite inside the builder's turn.** No plan tells a builder to start the suite and report while
  it runs; each section 8 runs the whole suite and `tools/check.py` once before reporting.

## 6. Seam 2

One `widen-fix-open` run in the worktree `seam-2`, cut from the stack's top now that step 6 is on the
trunk (`4ee27b22`). It stands below every unit of wave 2: by `../SHARED-FILES.md` below the ten that
add a schema (`status`, `config-set`, `team-core`, `schemas`, `hook-core`, `spike-bounds`, `gate-plan`,
`baseline`, `verdicts-rest`, `jobs-rest`), by `RG` P1 below `gate-wave` too, by `RA` SA below the six
agent units, and in the After lists of `lint` and `origin-manifest`. It waits for no wave 1 unit. Its own check
must be green. Items 1 to 6; nothing else in the named files changes.

1. **The build's name sets.** In `next/tools/build.py`, `LITERAL_NAMES` gains seven entries, with the
   literal names of `schemas` 3.1: `"delta-data.schema.json": "S_DELTA_DATA"`, `"outline-data.schema.json":
   "S_OUTLINE_DATA"`, `"module-map-data.schema.json": "S_MODULE_MAP_DATA"`, `"score-data.schema.json":
   "S_SCORE_DATA"`, `"sweep-data.schema.json": "S_SWEEP_DATA"`, `"release-result.schema.json":
   "S_RELEASE"`, `"repos-split-result.schema.json": "S_REPOS_SPLIT"`. `NON_PRELUDE_SCHEMAS` gains
   fourteen: `baseline`, `clone`, `config`, `config-fingerprint`, `driver-flag`, `env-result`,
   `holdout-evaluation`, `job-record`, `notes`, `route-data`, `spike-admission`, `status`, `work-claim`,
   `workflow-launch` (each `<name>.schema.json`). `_mapping_problems` becomes one-sided: a mapped name
   with no shipped file is no problem; a shipped file in neither set is one, as now; a name in both sets
   is one. `_generate_schemas` already skips an unshipped name. Test, a new
   `next/tests/lint/test_schema_name_sets.py`: the two sets are disjoint and their union is
   `check.DESIGN_SCHEMAS` (item 2); on a copy of the plugin's `schemas/` with a stray `x.schema.json`,
   `_mapping_problems` names it; with every listed file absent but the 30 shipped, it is empty. Break:
   drop `workflow-launch`; make `_mapping_problems` two-sided again.

2. **The check's one list.** In `next/tools/check.py`, `DESIGN_SCHEMAS`, a `frozenset` of the 51 file
   names: the 30 shipped today and the 21 of item 1. `schemas_are_the_single_source` holds `shipped <=
   DESIGN_SCHEMAS` in place of `shipped == required`, naming each extra; a listed name not yet shipped is
   no problem. The rest of the check is unchanged. One test (in the file of item 1) holds
   `DESIGN_SCHEMAS` to the stems of `rewrite/spec/schemas/`, and joins CI-F2's list of tests that read
   the spec; no shipped code reads `rewrite/`. Break: a stray schema in a copy passes.

3. **The relayed outputs.** In `relayed_outputs_require_every_property`, the tuple gains
   `"release-result"` and `"repos-split-result"`, and a relayed name with no shipped file is skipped (on
   this seam's tree both are unshipped, so the check must pass there). Test: a copy that ships
   `release-result` with a property missing from `required` fails the check. Break: drop the skip.

4. **The public gate list.** In `next/plugins/vsdd-factory/py/vsdd/state/gate_evidence.py`, after
   `_LOOKUPS`: `GATES: tuple[str, ...] = ("red", "green", "demo", "spec", "plan", "wave", "release",
   "ingest", "contracts", "integration", "sweep", "review", "route")`. In `evidence_write` the condition
   `gate not in ("red", "green", "demo", "review")` becomes `gate not in GATES`, the same
   `StoreRefused("schema_invalid", ...)`: the one changed statement of story-path code (WC2-4); `_LOOKUPS`
   and `evidence()` are unchanged. In `P/schemas/evidence-record.schema.json` the description of `gate`
   becomes "A name of gate_evidence.GATES: red, green, demo, spec, plan, wave, release, ingest,
   contracts, integration, sweep, review or route." (its spec twin is in the spec pass). Test, a new
   `next/tests/unit/test_gate_list.py` on `U/state_fixtures.py`: each name of `GATES` writes a record
   (subject `S-1.01`, a 40-hex `sha`) that `evidence_read` returns; `"nope"` and `""` are refused with
   `schema_invalid` and nothing is written; `evidence(project, "spec", "S-1.01")` still raises
   `gate_lookup_not_built`. Break: drop `"route"`; accept any non-empty string. `verdicts-rest`, the
   file's owner this wave, keeps `GATES` as it finds it.

5. **The agent tables of `AF`** (`next/tests/lint/test_agent_files.py`), as `RA` SA gives them:
   (a) `AGENT_METHODS: dict[str, list[str]]` is `rewrite/spec/tables/methods.toml` inverted, twenty
   agents (`clerk` with `[]`), 77 methods, compared as sets. (b) The file checks are one-sided and
   replace the exact-set test (`test_ten_agent_files_and_fifteen_methods_exist`) and the exact comparison
   in `agent_file_problems`: every agent file on disk has a row; every method file on disk is in a row;
   an agent file's listed methods are a subset of its row, and the clerk lists none; every listed method
   has a file; a row, or a method of a row, with no file yet is no problem. (c) `AGENT_TOOL_SETS` holds
   the twenty rows of `rewrite/spec/topics/tool-sets.md` ("Who gets what") by set name; `VSDD` expands to
   `Bash`, `DEEP` to its seven tools in both spellings (`MCP_DEEP`), a name that is no set (`Read`, the
   holdout-evaluator's) stands as itself; an agent with no row is a problem naming it, never a
   `KeyError`. (d) `listed_methods` reads `` `([a-z0-9-]+)` `` (today's pattern drops `e2e-tests`). (e)
   `ID_FORM: dict[str, str]`: `path` for product-owner, architect, ux-designer, story-writer,
   codebase-analyzer, spike-runner, test-writer, implementer, verifier, demo-recorder, technical-writer,
   devops, ui-reviewer; `glob` for adversary, security-reviewer; `none` for researcher, code-reviewer,
   scenario-reviewer, holdout-evaluator. A tie test holds it to its sources: `path` exactly when the
   agent's sets hold SHELL or VSDD and its wall row holds the `read` group (no `vsdd` key, or one naming
   `read`); `glob` only when it has no Bash and its `read_deny` names none of `spec-product`, `spec-arch`,
   `spec-ux`; the researcher is the one row set by hand. `method_file_problems` holds a method to its
   owners' forms: `ID_PATH_SENTENCE` when an owner is `path`, `GLOB_SENTENCE` when an owner is `glob`,
   neither when no owner has that form, and `BLOCKED_SENTENCE` in `## Inputs` when every owner is `none`.
   (f) The stop sentence: `M4_REVIEWER_STOP_SENTENCE` when every owner is of the reviewer tier,
   `SPIKE_STOP_SENTENCE` for `spike`, `M4_STOP_SENTENCE` for every other; `REVIEWER_METHODS` stays as a
   name. (g) New public names: `section(text, heading) -> str` (today's `_section`); `ID_FORM`;
   `MCP_DEEP`; `PLUGIN_DIR_PHRASE = "in the plugin directory (the parent of this file's `methods`
   folder)"`; `SPIKE_STOP_SENTENCE = "A stop is a finding: `inconclusive` when the time box ended or
   nothing settled the question, `refused` when the tool refused; never `needs_spike`."` (h) Kept as built:
   `agent_file_problems(agents, methods, listed_by=None)`, `method_file_problems(methods)`,
   `word_problems(paths)`, `subcommand_problems(paths)`, `METHOD_HEADINGS`, `TOOL_SETS`, `MCP_DOCS`,
   `MCP_LOOKUP`, `MCP_BROWSER`, `STORYBOOK`, `JOB_GATE_NAMES`, every sentence constant, and
   `METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`, `COMMITTING_METHODS` with their present rows. Tests:
   the worked cases of SA-i, one per form and stop (`review-story-diff` `glob` and reviewer stop;
   `research` `none`; `holdout-eval` `none` though its agent has Bash, reviewer stop; `arbitrate` `path`;
   `score-ideas` `path` and `glob`; `spike` the spike stop), each passing on its text and failing with
   the one sentence removed; a fixture agent file with no row reported by name. Break, one for each of
   (a) to (f). The ten agent files and fifteen methods at the trunk pass unchanged. `lint` then edits only
   E1 and E2 of this file.

6. **The gates group's corpus entries,** appended to `next/tests/hooks/cases/ordinary-commands.toml` in
   seam 1's form, each `where = "root"`, a literal run id as the file's other entries write one:
   `seam-2-1` `vsdd gate spec --only architecture` (`vsdd-factory:architect`); `seam-2-2` `vsdd plan
   schedule --run r-1 --wait 540` (`vsdd-factory:clerk`); `seam-2-3` `vsdd gate plan --story S-1.02 --run
   r-1` (`vsdd-factory:story-writer`); `seam-2-4` `vsdd feature route --run r-1 --delta-file
   {tmp}/delta.json --wait 540` (`vsdd-factory:architect`); `seam-2-5` `vsdd gate wave --wave W-01 --run
   r-1 --settle --wait 540 --json` (`vsdd-factory:clerk`); `seam-2-6` `vsdd gate ingest --run r-1 --wait
   540` (`vsdd-factory:clerk`); `seam-2-7` `vsdd review show S-9.01` (`""`); `seam-2-8` `vsdd review
   prepare code S-9.01` (`""`). `TH/test_ordinary_commands.py` runs them unchanged; one that the base
   blocks is reported with its tag, not added.

Not seam 2's: the line of `toy-build.js` (section 7, item 1), the per-method rows of the 62 new methods
(they stay in the agent units' own lints until `lint-close`), the corpus entries other units add.

## 7. For `RESOLUTIONS.md`: For the orchestrating session

1. **The fence, `next/tests/workflows/toys/toy-build.js` line 3803** (at `4ee27b22`): `{ phase:
   'Scenarios', method: 'evaluate', data: S_HOLDOUT_DATA })` becomes `{ phase: 'Scenarios', method:
   'holdout-eval', data: S_HOLDOUT_DATA })`. In the fix round after the first real run, on the trunk,
   before any agent unit is stacked (decided). `agents-reviewers` writes the one finding (B5).
2. **`rewrite/tools/unit.sh`** (its check command, line 104) **and `../ORCHESTRATION.md` 3** name
   `tools/check.py static` before `lint` is stacked (`RT` WG2-tools-11); `ORCHESTRATION.md` 3 also gains
   the clone copies of WG2-tools-12, and `REVIEW-CHECKLIST.md` 3 the ruff rule of WG2-tools-5;
   `rewrite/tools/resolve_generated.py` and `proto/` add `H/workflow-scripts.toml` to `WHOLLY_GENERATED`
   (WG2-tools-6).
3. **`../ORDER.md`.** Section 3: `verdicts-rest` and `survey-story` join the units that wait for the
   first real run; the wave 2 row gains "and seam 2 below every agent unit". Section 4, a new row:

   | `survey-story` | S3, S4 | The story-path part of `survey-plan` (`wave-2/RESOLUTIONS-state.md` 4): `amend` and `open-spike` settled, the story held while its request is active; D9 in `survey story`; the story checkpoint's push through `survey-plan`'s checkpoint table; route rows 10, 12, 14's clause and the spike line (R2 to R4); the `spec_stale` row of `status`'s table | Hunks in `S/{decisions,survey,checkpoint,route}.py`; one module and row of `status`'s table | survey-plan, status; the first real run |

   Its paths for `wave-2/paths.txt`: own `S/surveys/push_rows.py` (`FR.push_rows(root, run_id) -> str`;
   neither a frame nor a row, so the frame's loader takes nothing from it), `S/status_spec_stale.py`,
   `U/test_survey_story_{settle,routes,close}.py`; hunks in `S/decisions.py` (the settle hunk of
   `wave-1/ORDER.md` 9), `S/survey.py` (two lines opening `_decision_refusal`, three in the unmet
   return), `S/checkpoint.py` (`_push_gap(root)` at its one call), `S/route.py` (R2 to R4), one row
   between the markers of `S/status_report.py`, the `not_built` cases of `U/test_state_decisions.py` and
   `U/test_cycles_settlement.py`; spec hunks as `RS` 4 lists them. Its findings: `P3OPS-14` parts 1 to 3,
   `P3OPS-10` part 2 (the story) and part 3, `CL-R2` part 3; `survey-plan`'s question 3 (D9) is its.
   The After cells of section 4, from `RS` 5, `RR` WG2-rules-9, `RG` 5, `RA` SD and `RT` "For the close"
   1, with WC2-5's change for `hook-core`; the `hub-state` row gains "one row in `doctor`'s `delivery`
   section"; `prelude` (3) gains `origin-manifest` in its After. Section 6, the wave 2 rows: the
   promises of section 1 above, in the providers' words (WC2-11), each with its cross test.
4. **`../SHARED-FILES.md`.** Schema files: 51 names, the twenty-first `workflow-launch` (the unit of
   P4), and `release-result`, `repos-split-result` relayed. The hook core row: "the carrier of a spike
   runner's ledger worktree" (`RR` WG2-rules-2). `H/shell.py`: "`rules-secrets`' one-level `-c` reading
   and its first-argument git test stand until `rules-bash`" (WG2-rules-8). Generated text: the manifest
   `H/workflow-scripts.toml`. Hand-written `tools/build.py`: `origin-manifest` (2) for its seventh
   product. Row tables: the markers form (WC2-17). The story-path rule: WC2-4's text.
5. **`../additive-files.txt`** gains `next/tests/hooks/cases/ordinary-commands.toml` (after checking that
   `test_ordinary_commands.corpus` reads no order), `next/plugins/vsdd-factory/py/vsdd/doctor/table.py`,
   `next/plugins/vsdd-factory/py/vsdd/state/status_report.py`. `V/policy/{walls,artifacts}.toml` stay
   out: `flags-core` changes cells there, which are named hunks (`RS` WG2-state-23).
6. **The ledger.** The takers `RG` 5 lists (`close-out`: G3-1, `S4R-delivery-C2-1` with its sentence,
   `P3OPS-11` part 3, `P3REQ-04` part 3, GP-1, the briefing line of `P3REQ-03`, `gate-wave`'s G1 finding;
   `gate-release`: BL-1; `survey-build`: `take_job`, red `at`, BL-2; `rules-bash`: `MERGE_ARGV`); the H2
   entry for `rules-bash` (WG2-rules-8); the H3 open list loses "a subshell" (WG2-rules-15); B5, B4a
   (AS-2) and K3b (AA-3) once each (`RA` 3 item 10); GP-7 (WC2-18); HC-3's taker (WC2-7); the outcome
   texts of WC2-8, WC2-9 and section 3.

## 8. For `RESOLUTIONS.md`: Probes owed before a unit is cut (round 9)

Corrected by items 67 to 83 and the round-7 notes, and so narrowed, not dropped: `rules-order` 1 (round
7: the event fires for a typed command and not for a plain prompt), `rules-secrets` P-RS-1 (item 79: the
main session only), `spike-bounds` 2c (item 81: a workflow step only), `gate-wave`'s large result (item
82: 48,500 ASCII bytes), `agents-analysis` Q1 (round 7: an agent body is substituted, and a forked skill
returns, each shown alone).

| # | Question | Waits | Yes | No |
|---|---|---|---|---|
| 1 | Does an `Agent`-tool dispatch with `isolation: worktree` run in a linked worktree of the project under `<project>/.claude/worktrees/`? (item 81 shows it for a workflow step) | `spike-bounds` | As planned | 3.4 needs another proof of the runner's own worktree |
| 2 | Does a sandboxed Bash child read a file the Write tool made under `/tmp`? (item 80: the child's `TMPDIR` is `/tmp/claude-501`) | `agents-analysis`, `agents-architect` | As planned | Both D7s name another directory; `spike open --question-file`, `spike record --json-file` (`registers-spikes`, `spike-bounds`) and `feature route --delta-file` (`gate-plan`) change with them |
| 3 | What do `Edit`, `MultiEdit` and `Write` put on disk: normalised `old_string` matches, `new_string` byte for byte, `file_path` as typed; does `MultiEdit` exist? | `artifacts-rule` | Exactly as 3.1: nothing | A row of `ED.result` |
| 4 | In the default mode, does a hook's `allow` admit a plugin agent's `WebFetch`, `WebSearch` and MCP call with no prompt? | `rules-secrets` | As planned | The rows `web` and `loopback-browser` go; `setup` (K1) writes static rules |
| 5 | Does an agent whose `tools` line is quoted and names an MCP tool get it, in both spellings and as `mcp__storybook__<tool>`, and still call `Read`? The first real run's implementer may show it | `agents-product`, `agents-support` | As planned | The MCP agents drop `tools` (`topics/risks-agents.md`); the quoting rule and the lint's reader change |
| 6 | Is `${CLAUDE_PLUGIN_ROOT}` substituted in the agent body of a forked skill? | `agents-analysis` | As planned | `skills-tools` writes the method's path into the skill body |
| 7 | Does plain standard output of a plugin's `SessionStart` hook reach the model? | `status` | As planned | Both lines become the JSON form of `print_down_briefing` |
| 8 | Does anything but a person's typing fire `UserPromptExpansion` with the command's name (the model's Skill call, a scheduled prompt, another session's message), and does a failing or late hook on it end the prompt? | `rules-order` (after the run) | First: `not_typed` gains the field that tells them apart, or the user is asked | Second: RO-3 blocks K1 |
| 9 | Is `CLAUDE_CODE_EXECPATH` set, ending in the running version, in a Bash child of a main session, a step, a sandboxed call, an npm install? (macOS) | `doctor` | As planned | The session source of D3 goes |
| 10 | Do empty `attribution.commit` and `.pr` remove both trailers, and does the project-local file win? | `doctor` | As planned | D6 and M8 change |
| 11 | D36-16's macOS leg: does a hook get the whole text, with the file's digest, for 110 KB holding `·` and `—`? (`origin-manifest`'s step 1 by `../ORDER.md`; may run here) | `origin-manifest` | As planned | "Differ": `ASCII_ONLY` and WC2-14's change; cut short: O-LAUNCH cannot hold, to the user before P4 is planned |
| 12 | A wave result above 48,500 bytes, and one above 50 KB, through a step (item 82 stops at 48,500 ASCII bytes) | `gate-wave` | As planned | The cap on the result |
| 13 | Does the platform's schema check accept a nested property that is a `oneOf` of `{type: null}` and an object? | `prelude` (3), stage 2 of D7; not `schemas` | The text of `schemas` 6 | "none" becomes `{model: "", effort: ""}`; `_tier_override` and the story script's check change |
| 14 | Is `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0` read as set? (OM-4) | P3's planning (3) | As planned | P3's design |
| 15 | For `e2e-smoke` (4), not before a wave 2 cut: a dispatched runner's `spike open --question-file` finds its admission, two overlapping dispatches included; a dispatched agent's `Agent` call carries its `agent_type` | `e2e-smoke` | As planned | The entrance is designed again; a dispatch with an `agent_id` and no type is refused |

**Recorded as open, not within reach; each unit is built on documentation and answers `unmeasured`
for a shape it does not know.** A scratch GitHub repository with two logins: `doctor` Q1 (D10's
branch-protection shapes) and `delivery-pr` P-GH (the JSON of `pr list`, `pr checks`, `pr merge
--match-head-commit`; a difference changes `host.py`'s tables and the double only). A Linux machine:
`survey-plan` 1 (the detached notify worker outlives a clerk's step; built detached), the Linux legs of
D36-16 and of probe 9. Answered by the root `next.yml` once it runs on Linux (D39, answer 15), so no
probe: `jobs-rest`'s `curl` exit codes (`ready::real_curl`).

## 9. For `RESOLUTIONS.md`: For the user

Each is built on its default; none holds a unit. None repeats a question D39 answers.

| # | Question | Default built | Unit |
|---|---|---|---|
| 1 | A notification by GitHub issue needs an "open an issue" operation the host module lacks | Not built: the channel `github-issue` answers `notify.failed` | `survey-plan`, `delivery-pr` |
| 2 | D9: a `spec` decision approved and then made stale by an edit is opened again (the specification unlocks until decided again), or approval and lock stay and the change is only reported? | Opened again | `survey-story` |
| 3 | The `trivial` route's `verify`: "suite and traceability only" (the design) or "baseline only" (`workflows/verify.md`)? | The design (no plan of wave 2 builds either) | `survey-build` (3) |
| 4 | A second migration line in the briefing, for an unmounted clone, beside D24's one | Built | `status` |
| 5 | `limits.fuzz_seconds` 300; `coverage.min` empty (no floor); `perf.regression_pct` 10 | As listed | `config-set` |
| 6 | A file whose body fails the 1.0 checks: imported as it is and listed, or left at the tag; headings renamed? | Imported and listed; headings renamed by `imports/rules.toml` | `importer` |
| 7 | Old multi-repository state | Not imported | `importer` |
| 8 | Two of the eight old layouts are not where the design says on this machine | Built from the design's description, tried on fixtures only | `importer` |
| 9 | Fingerprint `[evidence]` and `[project]` too? | No | `hook-core` |
| 10 | Keep the configuration digests on the state branch, so a deleted record hides nothing and each clone announces another's change? | Local, as the spec places them | `hook-core` |
| 11 | No unit builds the walled spike (`P3REQ-09` parts 2 to 4): meanwhile an asker that may read `holdout` is refused a spike | Refused; a unit proposed for wave 3 | `spike-bounds` |
| 12 | No key exempts a fixture `*.pem`, `*.key` or `.mcp.json` from `secrets`; only `strength` relaxes | No key | `rules-secrets` |
| 13 | A story at most 13 points; `trivial` at most 10 files | Constants | `gate-plan` |
| 14 | `gate ingest`'s share of cited files | 0.8, no key | `baseline` |
| 15 | Brownfield mutation: a touched module under its rate fails whatever its baseline score | As stated | `wave-checks` |
| 16 | Keep the rebase form of `pr` mode (step 7, forced pushes)? | Built as the spec says | `delivery-pr` |
| 17 | GitHub Enterprise | `github.com` only | `delivery-pr` |
| 18 | Readiness by `curl` only, or a project command `commands.ready`? | `curl`, no key (a yes adds a row to `V/config.py`, a named hunk) | `jobs-rest` |
| 19 | Are the scenario seeds an ingest writes evaluated like any scenario? | Yes: `active`, `must_pass: false` | `agents-product` |
| 20 | Does devops' `observability` mean the product's monitoring configuration or running the plugin's stack? | The product's configuration | `agents-support` |
| 21 | L-SIZE's 3 MB total will be crossed by a workflow unit of wave 3 or 4 | The cap stands; that unit reports | `lint` |
| 22 | `setup` creating the remote and protecting its branches (`P3COV-13`'s other alternative) | Not built: a new capability | `doctor` |

## 10. For `RESOLUTIONS.md`: The spec pass

Texts the plans want in spec files no package of theirs implements, word for word where the plan gives
the words; where it gives only the substance, that is said.

1. `topics/gates.md` (`gate-plan` GP-8): "`vsdd feature route` answers in the gate-result shape under the
   name `route` and writes an evidence record, so that the `step-results` rule can check the relayed
   result. `route` is not a gate: the gate names stay eleven."
2. `schemas/evidence-record.schema.json` (C1; the twin of seam 2 item 4): the `gate` description becomes
   "A name of gate_evidence.GATES: red, green, demo, spec, plan, wave, release, ingest, contracts,
   integration, sweep, review or route."
3. `topics/evidence-lookup.md` (VR-5, `verdicts-rest`; the file is S2a's): "For `red` it returns the
   latest passing record, or re-freeze record, on a commit between the story's base and its head, or one
   whose patch id equals the diff from the base to such a commit: the same change committed again, as
   after an amended message or a clean rebase." (Or a sanctioned hunk of `verdicts-rest`, which then
   claims it `fixed`.)
4. `tables/rules.toml` (`rules-secrets` H1): `[rules.secrets].tools` gains `"WebFetch", "WebSearch", "the
   research tools", "the browser navigation tools"`.
5. `tables/{rules,events}.toml` (`spike-bounds` SB-2), substance only: no `SubagentStart` for
   `spike-bounds`; `Task` named. Its D2 has the sentence: "The rule does not run on `SubagentStart`: a gate
   cannot be wired on an asynchronous hook, and nothing orders it before the runner's first command."
6. `topics/rule-tuning.md` (`hook-core` HC-1): under "Nothing is relaxed silently", the list and the three
   sentences after it become "The runner announces a change to a gate-bearing section once
   ([[record:config-fingerprint]] has the list and the rule)."
7. `topics/{spec-lock,artifact-rules}.md` (`artifacts-rule` F9), substance: both name `validate`'s lock
   check and take D8's wording ("A write that keeps an over-cap file's size passes").
8. `config/coverage.md`, `config/perf.md` and their registry rows (`config-set` CS-F4), substance: worded as
   `config/maintain.md` is.
9. `tables/identifiers.toml` (`flags-core` FC-3): a row "Flag key: any key existing code reads,
   `^[a-z0-9][a-z0-9._-]*$` for a new flag; the stem is D5's; never reused; the encoded form is
   `table:flag-checks`"; in `topics/project-configuration.md` (also `config-set`'s file this wave, so
   applied before it is cut) "the loader rejects it…" becomes "the loader reads it"; the "built when the
   build widens" sentences of `artifacts/{story,toolchain,deferred-item}.md` go.
10. `topics/state-api.md` (`spike-bounds` SB-1), substance: `spike_admit` and `asker_types` are in
    `vsdd.hooks.admissions`; there is no `spike_attach`. (`verdicts-rest` VR-1 adds there: "the step record
    keeps its full form, and `vsdd checkpoint` writes it to the evaluation file".)
11. `tables/environment.toml` (SP-F3, `RS` 6), substance: four rows `VSDD_DECISION_ID`, `_KIND`,
    `_SUMMARY`, `_PACKET`, set for the notify command only (`survey-plan` D, "in its environment").
12. The O-INSTALL lines (`origin-manifest` OM-3), substance: `unreadable`, `empty` and `unmeasured` added,
    and no script line beside a manifest line (its D8).

## 11. What can be built at once, and in what order

**Wave 1 units that gate the most of wave 2**, to cut first among those not yet cut: `export`
(`doctor` and so `origin-manifest`, `lint`, `agents-product` and so `agents-architect` and
`agents-reviewers`, `agents-support`), `observe` (`lint`; `hook-core` unless WC2-5 is taken),
`registers-ideas` (`survey-plan` and so `status` and `survey-story`), `walls-read` (`spike-bounds`,
`rules-secrets`, `agents-architect`); then `ci` and `preview` (`lint` only).

**At the same time, in stages** (a unit starts when its After units are on the stack; a stage is where it
can first start):

- **A, now.** Seam 2 (a `widen-fix-open` run from the stack's top), and `delivery-pr`, which has no After
  and adds no schema.
- **B, seam 2 on the stack.** At once: `schemas`, `baseline`, `agents-builders`. As their wave 1 units
  land: `config-set` (`catalogue`), `team-core` (`init-detect`, `records-locks`), `gate-plan` and
  `gate-wave` (`catalogue`, `cycles`), `survey-plan` (`cycles`, `records-locks`, `catalogue`,
  `registers-ideas`), `agents-analysis` (`registers-spikes`, `catalogue`, `walls-write`, `gate-guard`),
  `agents-support` (`export`), `hook-core` (`session-rules`; `observe` unless WC2-5).
- **C.** `wave-checks` (`gate-wave`); `agents-product` (`gate-plan`; `export`, `gate-guard`);
  `artifacts-rule`, `spike-bounds`, `rules-secrets` (each above `hook-core`; and `walls-write`;
  `registers-spikes` and `walls-read`; `walls-read` and `auto-allow`); `doctor` (`team-core`,
  `delivery-pr`; `export`, `session-rules`, `init-detect`); `lint` (seam 2; `catalogue`, `gate-guard`,
  `ci`, `observe`, `preview`, `export`).
- **D.** `flags-core` (`config-set`, `artifacts-rule`); `status` (`team-core`, `survey-plan`; both
  registers, `session-rules`); `agents-reviewers` (`agents-product`); `agents-architect`
  (`agents-product`, `agents-builders`, `agents-support`, `gate-plan`; `walls-read`).
- **E.** `importer` (`baseline`, `flags-core`).
- **After the first real run passed and its fix round is on the trunk:** `rules-order` (above
  `hook-core`; `status` and `verdicts-rest` by promise), `verdicts-rest`, `jobs-rest`, `origin-manifest`
  (`doctor`), `survey-story` (`survey-plan`, `status`): all five at once once their Afters are stacked.
  The fix round also carries the `toy-build.js` line, and no agent unit is stacked before it, so
  `agents-reviewers` and `agents-architect`, which wait for `agents-product` on the stack, start only then.

**In order, and why.** Seam 2 before every unit of the wave. `gate-wave` → `wave-checks` (the check table
and `treejob`). `hook-core` → `artifacts-rule`, `spike-bounds`, `rules-secrets`, `rules-order` (their
cross tests run above it). `config-set` and `artifacts-rule` → `flags-core` → `importer`, and `baseline` →
`importer`. `team-core` and `survey-plan` → `status` → `survey-story`. `team-core` and `delivery-pr` →
`doctor` → `origin-manifest`. `gate-plan` → `agents-product` → `agents-reviewers`; `agents-product`,
`agents-builders`, `agents-support` and `gate-plan` → `agents-architect`.

**Files two units of a stage change, in stack order** (each a named hunk or an additive row in
`paths.txt`): `H/registry.py` (five rows); `V/config.py` (`config-set`, then `team-core`'s row, then
`flags-core`'s hunk); `TH/cases/ordinary-commands.toml` (seam 2, then seven units' entries);
`U/test_policy.py` (`flags-core` 23, then `importer` 24; `lint` lines 26 to 31 apart); `S/catalogue.py`
(`artifacts-rule`, then `flags-core`); `S/steps.py` (`status`, then `verdicts-rest`); `S/commits.py` and
its push test (`team-core`, then `status`: WC2-6); `D/host.py` and the `gh` double (`delivery-pr`, then
`doctor`); `G/gate_wave.py` (`gate-wave`, then `wave-checks`); `V/doctor/table.py` (`doctor`, then
`origin-manifest`, then `jobs-rest` if WC2-9 is taken); `tools/check.py` and `tools/build.py` (seam 2,
then `lint` and `origin-manifest` outside the name sets); the generated prelude block (`schemas`, by
`tools/build.py`).
