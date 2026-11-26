# Resolutions: wave 2, State group

What was decided on `REVIEW-state.md` and written into the seven plans (`survey-plan`, `status`,
`config-set`, `importer`, `schemas`, `team-core`, `flags-core`). The plans cite this file as `RS`:
section 2 for the promises between units built at the same time, section 3 for their cross tests,
section 4 for the story-path part cut out of `survey-plan`, section 5 for the order and the paths,
section 6 for what is handed on. The planning close copies section 2 into `wave-2/ORDER.md` 6 and
applies sections 4 to 6; that could not be done here, where only the seven plans and this file may
be written. Paths as in `../ORDER.md`; `X/` is `next/tests/cross/`; `FR` = `S/surveys`; `BL` =
`vsdd.gates.baseline` (`G/baseline.py`); `PAR` = `U/config_schema_parity.py`; `ST` =
`V/flags/settings.py`. Every plan is under 28,000 bytes and keeps its eight sections.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG2-state-1 | fixed | One writer. `importer` 3.4 writes the baseline only through `BL.create(W, "import", head=, release_tag=)` (P6); `measured` is gone (every part `none` says it); `proven` and `contracts` are closure keys set by the `closure_update` that closes the record; its X1 reads with `BL.read`; `importer` is After `baseline` (section 5). `survey-plan`'s `baseline_of` and route row 7 read `BL.read` (P3), stood in by a fixture until `baseline` is below, with `X/test_baseline__survey_plan.py`. If `baseline`'s summary gains `contracts` (WG2-gates-6), `importer` passes the ids there when its plan is corrected for the built `baseline`, and drops its key |
| WG2-state-2 | fixed | P1. `survey-plan` calls a gate under `FR.GATE_SUBJECTS[g]` (`spec`, `plan`; `""` for `ingest`) and never compares the answer's `subject`, so it holds whether a gate uses or ignores what it is given (WG2-gates-5, -7). D8 reads `metrics.estimate.agents` from the `plan` gate's answer measured at the checkpoint; the closure key left its needs and 5.1. One cross test, `X/test_gate_plan__survey_plan.py`; `gate-plan`'s `X/test_survey_plan__gate_plan.py` goes |
| WG2-state-3 | fixed | One closure, `closure(cycle, "feature", "")`: `survey-plan` D4 runs `feature` under subject `""` with the `CR` id in `run.request` and `config.frame.request`; `--subject CR-NNN` only names the request. `gate-plan` stays as written (`delta` in `units/feature.json`); `CL-R5`'s row 11 reads that closure; the cross test covers it |
| WG2-state-4 | fixed | `config-set`: T9 asserts `pending()` within `PENDING` and each refused as unknown; T4 has `team.enabled` a leaf exactly when `SPECS` has `team`, and 5.1 no longer lists it; P2 skips a loaded path under `OWNER_SAMPLED` unless its owner passes `samples`; T8 runs P2 outside those. One form of both consumers' cross tests: P7, P8 and section 3 |
| WG2-state-5 | fixed | `kill_switch_seconds` is an integer of at least 0 in `flag-config-keys.toml` (`flags-core`'s file) and in the schema (P8). The eight repository keys are named in P8, in `ST.REPO_KEYS` and in the table's row `flags.repo.<name>`; `key_patterns` stays the project's |
| WG2-state-6 | fixed | `team-core` goes below `status`. `status` 3.7: `find_unmounted` reads the names of the `[remote "<name>"]` headers of `$d/.git/config` (grammar S1 less its escapes: a name with `\` is skipped, silently) and then their loose and packed refs; `tl::line` expects the line for a remote `shared`; `tl::agrees` runs over eight fixtures |
| WG2-state-7 | fixed | By the review's alternative, with the order reversed for the Hub chain: `status` goes above `survey-plan` and stores the push answer through one row of the checkpoint table, `FR/row_push_record.py` (`FR.Row("checkpoint", "push", "push_record", fn)`, `fn(ctx)` calling `runs.run_set(push=...)` from `ctx.push`). `survey-plan` 3.4 gives a step `fn(ctx)` and `FR.Ctx.push`; it needs no keyword of `status`. `tr::push` runs a real checkpoint. The story checkpoint stores it once section 4 is built |
| WG2-state-8 | fixed | `survey-plan` 3.5 names the import record (the standing closure `import`, `closed`, the standing `spec` decision approved, read through `BL.read`); T12 gains the two imported fixtures; `X/test_importer__survey_plan.py` on `importer_layouts`; 1.3 says green takes the parts meanwhile (`baseline` O4) and `survey-build` calls `take_job` |
| WG2-state-9 | fixed | P5: `team-core`'s hunk H answers `ok` true, `state` `team`, `pushed` false, `error` `""` and makes no git call; a checkpoint reads only `ok`, so a team-on clone's checkpoints pass. Tests: `c:push_team`; a `team` answer in `survey-plan` T19; `X/test_team_core__survey_plan.py` |
| WG2-state-10 | fixed | N1 reads "set enabled = true under [team] in its .factory/factory.toml (vsdd config set team.enabled true, in your own terminal there)"; `c:rows` makes that edit in a file the real `init` wrote; the command is run in `X/test_config_set__team_core.py`; `config-set`'s `leaf` answers `team.*` once the row is in `SPECS` |
| WG2-state-11 | needs-a-person | State side done: `flags-core` adds the row `"flag"` to `FROZEN_KINDS` and a branch first in `artifact_locked`, before the `safe_segment` rule (D8); X2 has the key `a/b`. The close must change `artifacts-rule` D4 (Rules group) as P9 words it: a kind with a `stem` cell is placed by `Kind.id_of`, never by `safe_segment` |
| WG2-state-12 | fixed | `flags-core` is After `artifacts-rule` on `S/catalogue.py`; its branch in `stamp` is where the id and the path are made and leaves the lock rule, which `artifacts-rule` replaces, alone. Both hunks are in section 5 for `paths.txt` |
| WG2-state-13 | fixed | In order: `flags-core` sets the pinned count to 23, `importer`, above it, to 24 and pins `aliases`. Section 5 names both places in `U/test_policy.py`; `lint`'s lines 26 to 31 there are the Tools group's |
| WG2-state-14 | fixed | Split. `survey-plan` now changes, of the story path, only the two `if workflow in FRAMES` branches, the branch in `_notify_channel` and route R1 (the `_request_queued` guard, which `wave-1` handed to it; `None` for a story-ready project). Everything else that rewrites story-path code is section 4, a small unit cut after the first real run: the close adds its row to `../ORDER.md` or gives it to `survey-build`. If the close holds R1 to the rule too, it moves to section 4 with rows 4, 6 to 9 and 11 |
| WG2-state-15 | fixed | `flags-core` is After `config-set`; its four statements in `V/config.py` are a named hunk, not additive rows, and `data["flags"] = _flags(...)` goes above `_check_placeholders(data)`. `team-core`'s one `SPECS` row stays additive |
| WG2-state-16 | needs-a-person | One home, P2: `S/surveys/feature.py` holds `INTENTS` and `SEVERITIES`, `S/surveys/plan.py` `plan_scope`; `schemas` names them as what `delta-data` enumerates. The close must make `gate-plan` (Gates group) import them in place of its own `FR.INTENTS` and read or cite `plan_scope` in `gate spec` D3; its `X/test_schemas__gate_plan.py` then ties the three |
| WG2-state-17 | fixed | `survey-plan` D8: a close drops, after the decision, the evidence of each non-empty `GATE_SUBJECTS` value the frame measured (`gate_evidence.evidence_drop`); T17 holds it, kept on `partial` |
| WG2-state-18 | fixed | `C/dispatch.py` gets a wave 3 owner for one hunk: `prelude` changes `dispatch.empty_of` in the commit that makes stage 2 of `survey.config` (section 6); `config-set` 2 and `schemas` section 6 say so. The handed text names `survey-plan`'s queued path, which prints `config` whole with the id in `config.frame.queued` (its path C); the schema's description says it |
| WG2-state-19 | fixed | Each remainder has a taker. `D33-1` parts 2 to 4: `config-set`'s spec files. `P3OPS-10` part 3 and SP-F1: not `status` (its plan is at its size), each a row of `status`'s section table for the unit that finishes the finding (sections 4 and 6). CS-F2: `hook-core`'s `SECTIONS`, asked in section 6. `P3REQ-13` part 3 (S1), SP-F3 (H1) and FC-1 (taken by `hook-core`) stay findings with owners |
| WG2-state-20 | fixed | `survey-plan` 3.5 and `importer` 3.4 write the head `packets.render` writes (`# <id>`, a blank line, one summary line); `VSDD_DECISION_SUMMARY` is that line |
| WG2-state-21 | fixed | The After units are in section 5 for `../ORDER.md` 4; each plan's section 8 names them. `importer` 1.2 cites `gate-guard`'s promise for `HUMAN_ONLY` |
| WG2-state-22 | fixed | `config.section_names()` is dropped: nothing calls it. `config set flags.<person key>` is in 1.0 and built in wave 3: `flags-plan` adds a fifth form to `config.leaf` over `ST.PERSON_KEYS` (FC-6 of `flags-core`); until then the key is refused with "edit the file" |
| WG2-state-23 | needs-a-person | The plans name every row and hunk (section 5), but the additive list and `paths.txt` are the close's and four groups write these tables. Proposed: `V/policy/walls.toml`, `V/policy/artifacts.toml` and `TH/cases/ordinary-commands.toml` join `additive-files.txt` for rows; `flags-core`'s changed cells (`[toolchain].max_bytes`, `[deferred-item].writer`, three `writer` cells of `classes.toml`) and both hunks of `store_step` are named in `paths.txt` |
| WG2-state-24 | fixed | `survey-plan` 3.4: the package imports each module of `FR/` once and takes its `FRAME` and its `ROWS`, so a later frame or row is one new module and no edit; a frame names its precondition rows and `COMMON` names those of every frame. The story survey and checkpoint join the tables in `survey-build` (SP-F4); until then a row meant for them too names its hunk there (section 6) |
| WG2-state-25 | fixed | `team-core` names `U/test_records_locks_push.py::push_paths`; hunk H's answer is `ok` and carries no message; `__all__ = []` is stated for the new `S/` modules of `team-core` and of `status` (all but `S/status_report.py`) |

## 2. Promises (for `wave-2/ORDER.md`, section 6)

The consumer codes against the signature, stands it in in its own tests, and writes the cross
test. P6 to P9 also bind a unit that is built above its provider: there the cross test runs on
the unit's own stack.

| | Provider | Consumer | Signature |
|---|---|---|---|
| P1 | `gate-plan` | `survey-plan` | `register_gate("spec", fn)` and `("plan", fn)`. The survey and the checkpoint call `registered_gate(g)(root, FR.GATE_SUBJECTS[g], run, wait=, retry=)` with `GATE_SUBJECTS = {"spec": "spec", "plan": "plan", "ingest": ""}`, also for the `feature` frame's stage `checks`; they read `ok`, `passed`, `state`, `error` and `metrics`, never `subject`. A passing `plan` answer has `metrics.estimate = {stories: int, waves: int, agents: int}`. `plan schedule` writes `waves` into `closure(cycle, "plan", "")`. `feature route --run <id>` (a `feature` run: subject `""`, `request` the `CR` id) writes `cycle.json.route`, the key `delta` of `closure(cycle, "feature", "")`, and `run_set(amendment=True)` on `standard`. `gate plan --story <id> --run <id>` admits through `admission.admit`. The checkpoint, not a gate, drops the evidence subjects `spec` and `plan` at the unit's close |
| P2 | `survey-plan` | `gate-plan`, `schemas` | `S/surveys/feature.py`: `INTENTS = ("feature", "enhancement", "bug-fix", "deprecation", "port")`, `SEVERITIES = ("critical", "high", "medium", "low")`, the one home; `delta-data`'s `intent` enum equals the first, its `severity` enum the second and `""`. `S/surveys/plan.py`: `plan_scope(root, cycle) -> str` (`delta` with a baseline or a plan closed before, else `full`), `plan_ready(root, cycle) -> bool`. A gate module imports them inside a function |
| P3 | `baseline` | `survey-plan` | `BL.read(project, name) -> Baseline \| None` (`None`: no closure, or `baseline` absent or `{}`), raising `BaselineError`; `register_gate("ingest", fn)`, called under `""`, which records its evidence under `ingest`; a page is `closure(_standing, "baseline-page", "<name>-<part>-<NNN>")` with `state: "baseline-page"`, which a lister of standing closures skips (corrected at the close, WC2-11: `baseline` 3.1's form). Nothing of wave 2 calls `take_job`: green takes the parts (`baseline` O4) |
| P4 | `importer` | `survey-plan` | After `vsdd import`: `closure(_standing, "import", "")` is `closed`, with `baseline` (P6) and `proven`, and no key `contracts` (the ids are `BL.read(root, "import").contracts`: WC2-2); `spec@_standing` is approved, `settled_by` `import`; a `story` closure a done story; one queued request an epic in flight (`requests.requests_queued`). Test support `tests.unit.importer_layouts` (`LAYOUTS`, `legacy_project`, `run_import`) |
| P5 | `team-core` | every caller of `commits.push` (`survey-plan`, `status`) | With `team.enabled` true `push` makes no git call and returns `_push_result` with `ok` true, `pushed` false, `state` `"team"`, `error` `""` |
| P6 | `baseline` | `importer` | `BL.create(project, name, *, head, release_tag="", contracts=(), replace=False) -> dict`, called `BL.create(W, "import", head=<the integration head>, release_tag=<the tag or "">, contracts=<the ids imported as draft>)` on a project `W` that holds `.factory/` with its `factory.toml` and no git repository; it alone writes the closure's `baseline`, every part `none`, and pages the ids. `BL.read(project, "import")` reads it back, the ids as `.contracts` (corrected at the close, WC2-2) |
| P7 | `config-set` | `team-core` | In `P/schemas/config.schema.json`, `properties.team` is an object of exactly `enabled` (`boolean`) and `min_plugin` (`string`), `additionalProperties` false. `PAR.problems(["team"]) == []` and `"team"` not in `PAR.pending()` once `SPECS` has the row. `config.leaf("team.enabled")` is then a leaf, so `vsdd config set team.enabled true` works |
| P8 | `config-set` | `flags-core` | The schema's `flags`, from `SP/tables/flag-config-keys.toml`: the rows with `set_by = "person"` or `override = true`, but `flags.repo.<name>`, plus `approved`, whose properties are the rows with `set_by = "proposal"`. By the `type` cell: boolean; string; `string (a \| b)` an `enum`; any array an array of strings; `kill_switch_seconds` an integer with `minimum` 0; `contracts` an object of the strings `fallback`, `startup`, `kill_switch`, `offline`; `repo` any key, each the repo-flags node: `interface`, `read_patterns`, `bypass_patterns`, `test_patterns`, `definition_patterns`, `definitions`, `definitions_check`, `runbook`, typed as their `[flags]` rows. That node is also `flags` in a `[[repo]]` item. Every object with named properties is closed. `PAR.problems(sections, *, samples=...)`: `samples` maps a dotted schema path to a value the loader takes; `flags-core` gives `ST.samples()` |
| P9 | `flags-core`, `artifacts-rule` | each other | `flags-core`: the row `[flag]` with `stem = "percent"` and `lock = "removed"`; `FROZEN_KINDS["flag"]`; `artifact_locked` answers for a flag record at any stem, percent-encoded ones included. `artifacts-rule`: the rule judges a write by the row and by `artifact_locked`, and its D4 places a kind with a `stem` cell by `Kind.id_of(rel)` (not `None`), never by `safe_segment`; its hunk in `catalogue.stamp` replaces the lock rule and nothing else |

Rules that hold across the group:
- **A cross test has one writer,** the consumer; a unit built above its provider still writes it
  under `X/`, where it runs on the stack.
- **A decision packet opens** `# <id>`, a blank line, one summary line; `status` shows that line
  and the notification carries it.
- **A new module of `S/`** whose names are not state-API names has `__all__ = []`.
- **A row for the survey or the checkpoint** is one new module of `FR/`, found by the package;
  nobody edits `FR/__init__.py` for it. A row of `status`'s table is one new module and one line
  between the markers of `S/status_report.py`, which is on the additive list (WC2-17).

## 3. The cross tests

Each goes through both units' real entry points and is left out of a unit's own runs.

- **`X/test_gate_plan__survey_plan.py`** (`survey-plan`). `survey plan`, `plan schedule --run`,
  `checkpoint plan --run`: the plan closed, `next` `wave`; with the real `metrics.estimate.agents`
  above `stops.plan_ceiling_agents` the `plan` decision opens. `survey feature --request-uri`,
  `feature route --run --delta-file`, `checkpoint feature --run`: one `feature` closure, holding
  `delta`. After a close no evidence stands under `spec` or `plan`.
- **`X/test_baseline__survey_plan.py`** (`survey-plan`). An ingest closed through the real `gate
  ingest`: `baseline_of` is `ingest` once its `spec` decision is approved, and row 7 no longer
  answers; a record that fails its schema: path H and a `human` route line naming it; page
  closures are no units.
- **`X/test_importer__survey_plan.py`** (`survey-plan`). `legacy_project` and `run_import`:
  `baseline_of` is `import`; layout `in-flight`: `next_step` gives `feature` with the oldest
  request and `survey feature --subject <CR>` starts it; a layout with no story in flight: `done`.
- **`X/test_team_core__survey_plan.py`** (`survey-plan`). A project with a remote and
  `team.enabled = true`: `checkpoint spec --run` exits 0, the remote unmoved.
- **`X/test_baseline__importer.py`** (`importer`, its X1). After a real import `BL.read(root,
  "import")` has the integration head, the release tag, every part `none` and, as `.contracts`,
  the ids imported as draft; `closure_read` shows `closed` and `proven` beside it and no key
  `contracts` (WC2-2).
- **`X/test_config_set__team_core.py`** (`team-core`). `PAR.problems(["team"]) == []`; `"team"`
  not in `PAR.pending()`; six `factory.toml` texts valid for the schema and the loader, or for
  neither; N1's command, `vsdd config set team.enabled true`, run with a terminal on the file the
  real `init` wrote: `config.load` then gives `team.enabled` true.
- **`X/test_config_set__flags_core.py`** (`flags-core`, its X1). `PAR.problems(["flags", "repo"],
  samples=ST.samples()) == []`; no `flags` path in `PAR.pending()`; the accept cases of its S1 to
  S6 load and validate; the schema's properties under `flags` and `flags.approved` are `ST.KEYS`
  by name and JSON type, no extra on either side; its `require` enum is `ST.REQUIRE`;
  `kill_switch_seconds` 0 passes both and -1 neither; S4's type cases are refused by both.
- **`X/test_artifacts_rule__flags_core.py`** (`flags-core`, its X2). Through `run_hook` with the
  `artifacts` row, for the keys `checkout-v2` and `a/b` (`a%2Fb.md`): a `Write` of the record at
  its stem passes; elsewhere `artifacts/id_mismatch`; an `Edit` of a removed flag's record
  `artifacts/artifact_frozen`; `flag_change: on` `artifacts/frontmatter_invalid`.
- Unchanged: `X/test_hook_core__team_core.py` (`team-core`), `X/test_gate_guard__config_set.py`
  (`config-set`). Other groups write `X/test_config_set__hook_core.py`,
  `X/test_config_set__baseline.py` and `X/test_schemas__gate_plan.py`.

## 4. The story-path part of `survey-plan`

Cut out of `wave-2/survey-plan.md` (WG2-state-14): each item rewrites code the story run uses, so
it is built only after the first real run. The close made it the unit `survey-story` (packages S3
and S4; After `survey-plan` and `status`): its plan is `wave-2/survey-story.md`, which holds what
follows and is the text a builder reads. Until then the story path is as the slice left it.

**Hunks.**
- `S/decisions.py`, the hunk `wave-1` named for `survey-plan`: `built=False` leaves `amend` and
  `open-spike`; `requests.settlement_wants(kind, choice, stored_values)` before the record is
  written, `settlement_sync(project, cycle, record)` after it. A `StoreError` from the sync
  (`except StoreError`, nothing logged) leaves the record standing; the next `requests_reconcile`
  writes or raises. `settle_decision` then settles both choices and refuses `bad_name`. The
  `not_built` cases of `U/test_state_decisions.py` and `U/test_cycles_settlement.py` change.
- `S/survey.py`: two lines opening `_decision_refusal`, the hold: a story is held while an
  `active` request of its cycle names `blocked.<s>` or `spec-gap.<s>`, `requests_reconcile` run
  first (`FR.settle.hold(root, cycle, story) -> dict | None`). Three lines in the
  unmet-precondition return: a latest `spec` decision stored `approved` that reads `stale` is
  opened again (the plan's D9 and its proof in 5.3).
- `S/checkpoint.py`: `_push_gap(root)` at its one call becomes `surveys.push_rows(root, run_id)`.
  `FR.push_rows(root, run_id) -> str` runs the step `push` and every row placed after it
  (`status`'s `push_record`) and gives the error or `""`.
- `S/route.py`. R2: the kind test becomes `kind in ("product", "feature") and route ==
  "standard"`. R3: row 12 reads `_brief_approved(root) and cycles.own_spec_status(root, id) in
  ("", "revise")` (`CL-R2`). R4: `routes.wave_rows(...)` before rows 15 and 16: row 10, `feature`
  with `{amend: true}`; row 14 also when an amendment is approved after the plan's `closed` stamp;
  the spike line, `human` with `args.spikes`.
- `status`'s section table: one module and one row (`status` 3.3) with the problem `spec_stale`,
  when the latest `spec` decision is stored `approved` and reads `stale`: "the specification
  changed after decision <id> approved it; the next survey opens that decision again, or undo the
  change" (`P3OPS-10` part 3).

**Message with a remedy.** M3 "story <s> waits on spike <name>: /vsdd-factory:spike open <name>
-- <first body line>"; its test runs the remedy as the refused caller.

**Ordinary use.** `decide blocked.<s> open-spike name=x`, then `survey story`: a spike request;
refused with M3; released by a closed spike. `decide spec-gap.<s> amend`, then `survey feature
--amend`, the spec approved, `checkpoint plan`: the story runs again. A story checkpoint with
`state.push` on and a remote: pushed, the answer in the run record.

**Tests** (in `U/test_survey_plan_{settle,routes,close}.py`, numbered as the plan's): T11 (the two
choices settle; the hold and its release; `bad_name`; a `StoreError` in the sync; break: sync
before the write); in T12 row 10 and the fixtures of `routes.toml` that R2 to R4 serve; in T13
R3, the spike line, row 14's clause either side of the stamp; in T16 the reopening by `survey
story`; in T19 the story checkpoint through `push_rows`, with a row after `push`; in T23 M3; in
T14 a `feature` cycle past row 11 no longer meets the guard.

**Spec files.** `SP/topics/decisions.md`, `commands/decide.md`, `tables/decision-kinds.toml`:
"until the survey holds the waiting unit, both refuse `not_built`" goes. `SP/tables/routes.toml`:
the spike line. `SP/commands/survey.md`: the hold. `SP/commands/checkpoint.md`: the story push.

**Findings.** `P3OPS-14` parts 1 to 3; `P3OPS-10` part 2 for the story survey and part 3;
`CL-R2` part 3. `survey-plan` records each `left-for-builder` with the remainder for S3.

## 5. Order, After units and paths (for `../ORDER.md` 4 and `wave-2/paths.txt`)

**After units to add.** `survey-plan`: `registers-ideas`. `status`: `team-core`, `survey-plan`
(and `cycles`, `records-locks`, `catalogue`, `init-detect`, whose code it calls). `team-core`:
`records-locks`. `flags-core`: `records-locks`, `config-set`, `artifacts-rule`. `importer`:
`records-locks`, `baseline`, `flags-core`. `schemas` and `config-set`: unchanged.

**Order inside the group.** At the same time, once their wave 1 units are on the stack:
`schemas`, `config-set`, `team-core`, `survey-plan`; they share no file but `V/config.py`, where
`team-core` adds one additive row. Then `flags-core` (above `config-set` and `artifacts-rule`),
`importer` (above `baseline` and `flags-core`) and `status` (above `team-core` and
`survey-plan`). The review's "status before survey-plan" is reversed (WG2-state-7): nothing of
`survey-plan` waits for `status`. Section 4's unit comes after the first real run.

**Sanctioned edits in another unit's file** (file; owner; unit; hunk).
- `S/survey.py`, `S/checkpoint.py`; the slice; `survey-plan`; one `if workflow in FRAMES` branch
  at the top of each body; in the second a branch in `_notify_channel` and the alias
  `notify_channel`.
- `S/route.py`; the slice; `survey-plan`; R1, the `_request_queued` guard.
- `S/preconditions.py`, `S/cmd_survey.py`, `S/unit_outcome.py`; the slice; `survey-plan`;
  additions (`ROWS`, `COMMON`, one `elif`; three options; `blocked_row`).
- `S/surveys/row_push_record.py`; a path of `status` in `survey-plan`'s directory.
- `S/runs.py`, `S/locks.py`, `H/liveness.py`, `P/schemas/run-record.schema.json`,
  `P/py/find-root.sh`, `P/py/launch.sh`, `H/registry.py`; as `status` section 2; `status`.
- `S/steps.py`; `verdicts-rest`; `status`; one branch in `store_step` before the second
  `run_not_live` raise. `verdicts-rest`'s own hunk there removes the holdout refusal.
- `V/config.py`; `config-set`; `team-core`: one `SPECS` row (additive). `flags-core`: the named
  hunk of four statements, `data["flags"]` above `_check_placeholders(data)`.
- `S/mount.py`, `S/cmd_init.py`; `init-detect`; `team-core`; `remote_holders`, `track_remote`,
  one operand in `detect`; the insertions t1 to t8; `U/test_init.py::other_remote`.
- `S/commits.py`; `records-locks`; `team-core`; hunk H, with the `[team]` case of
  `U/test_records_locks_push.py::push_paths`.
- `S/decisions.py`; `records-locks`; `flags-core`; the row `"flag"` in `FROZEN_KINDS` and a
  branch first in `artifact_locked`. (Section 4's unit: the settle hunk.)
- `S/catalogue.py`; `catalogue`; `flags-core`: three rows in `STATUS_ROWS`, one branch in
  `stamp` where the id and the path are made. `artifacts-rule`: the lock rule of `stamp`.
- `S/artifacts.py`, `S/gitrun.py`; `catalogue`, the slice; `flags-core`; `Kind.stem`, `STEMS`,
  `percent_stem`, `key_of_stem`, the stem branches; `git_bytes`.
- `V/policy/artifacts.toml`; `catalogue`; `flags-core`: the `[flag]` rows, four story keys,
  `[toolchain].max_bytes`, the `[deferred-item]` writer, the header. `importer`: `aliases`, after
  them.
- `V/policy/walls.toml`, `V/policy/classes.toml`; `walls-read`, `walls-write`; `flags-core`; one
  `[reveals]` row; a clause on three `writer` cells.
- `U/test_policy.py`: `flags-core`, the count in `test_nineteen_frontmatter_keys_every_one_typed`
  (23) and the pins of its four keys; `importer`, above it, the same count (24) and the pin of
  `aliases`. `U/test_catalogue_*.py`: `flags-core`, `flag` where a test enumerates kinds.
- `TH/cases/ordinary-commands.toml`; seam 1; `importer`; the entry `vsdd import --dry-run`.
- `U/test_config_keys.py`; `config-set` owns it this wave.

**Seam 2.** `config`, `status`, `notes`, `driver-flag`, `clone` in `NON_PRELUDE_SCHEMAS`; the
seven of `schemas` in `LITERAL_NAMES`; `relayed` in `tools/check.py` gains `release-result` and
`repos-split-result` (`schemas` N1).

## 6. Handed on

**After the first real run.** Section 4's unit, with the stale-specification row of `status`'s
table (`P3OPS-10` part 3).

**Wave 3.**
- `survey-build`: the story survey and checkpoint join `survey-plan`'s row tables (SP-F4); the
  survey's call of `BL.take_job` for an import; a repair row in `status`'s table that ends a
  lock-free run no lock entry names and whose `started` is older than `state.retain_runs_days`
  (SP-F1; `status`'s `runs` repair removes it a retention later).
- `team-sync`: its fetch is a row of `survey-plan`'s survey table, and until the story survey is
  in the tables it names its hunk in `S/survey.py`; hunk H (P5) becomes the sync.
- `prelude`: stage 2 of `survey.config` with, as hunks named in wave 3's `paths.txt`,
  `dispatch.empty_of` (a required property whose schema is a `oneOf` with a `null` branch gets
  `None`) and `S/survey.py::_empty`; `survey-plan`'s queued path keeps printing the three members
  (`schemas` section 6 has the text).
- `flags-plan`: a fifth form of `config.leaf`, `flags.<k>` for `k` in `ST.PERSON_KEYS`, table
  `flags` (FC-6).
- `origin-refusals` (4): its precondition `shipped_script` is a name in `preconditions.COMMON`
  and, for the story, a hunk in `S/survey.py` unless `survey-build` has moved it into the tables.

**Other groups, this wave.**
- Gates, `gate-plan`: P1 as written (its text already calls the gates `spec` and `plan` and
  stores `delta` in `units/feature.json`); drop `X/test_survey_plan__gate_plan.py`; import
  `INTENTS`, `SEVERITIES` and `plan_scope` (P2). `baseline`: P3 and P6; `importer` and
  `survey-plan` are its consumers; `survey-plan` does not call `take_job`.
- Rules, `artifacts-rule`: P9. `hook-core`: `SECTIONS` gains `coverage` and `perf` (CS-F2 of
  `config-set`; its `X/test_config_set__hook_core.py` ties the list to the schema); SP-F3, four
  `VSDD_DECISION_*` rows of `tables/environment.toml`, stays a finding for H1.
- Tools, `lint`: its lines in `U/test_policy.py` are apart from the story-key count.

**Findings that stay with their owners.** `P3REQ-13` part 3 and `D33-12` part 5 (S1's
`topics/hooks-inert.md`, `topics/state-directory.md`, `commands/init.md`); `schemas` open question
1 (`data.feasibility`, `data.recommended`, `data.superseded` are in no schema).

**Questions for a person,** unchanged in the plans: `survey-plan` 1 to 4, `status` 1 and 2,
`config-set` 1, `importer` Q1 to Q3, `schemas` 1 and 2.
