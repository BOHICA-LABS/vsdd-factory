# Seam review of wave 2, group State

Units: `survey-plan`, `status`, `config-set`, `importer`, `schemas`, `team-core`, `flags-core`. Read in
full: the seven plans in `wave-2/`, with `../SHARED-FILES.md`, `../additive-files.txt`, `../ORDER.md`
sections 1 to 6, `../ORCHESTRATION.md` 5.6 and 6.1, and `wave-2/ORDER.md`. `wave-2/paths.txt` is not
written yet, so "inside another unit's lines" is judged against the Owns column of `../ORDER.md` and the
fence. Read beside them, for the seams across groups: `wave-2/{gate-plan,baseline,hook-core,
artifacts-rule,verdicts-rest,doctor}.md` and `wave-1/{records-locks,cycles,init-detect,
registers-ideas,registers-spikes}.md` with `wave-1/ORDER.md` 9. The code is trunk `f8db295b` with seam 1
(`vsdd-factory-units/seam-1`, `49c010cb`, which holds no closed unit beyond seam 1). Opened there:
`V/config.py`, `S/{survey,checkpoint,decisions,preconditions,mount,detection,runs,locks,steps,
packets,store,gate_evidence,__init__}.py`, `C/dispatch.py`, `H/registry.py`, `H/liveness.py`,
`tools/build.py`, `V/policy/{artifacts,walls}.toml`, the shipped schemas, `U/test_state_facade.py`.
The checkout's one relevant uncommitted file is `V/config.py` (`INT0`, the two `spikes` rows).
`config-set` planned against it and says so. The other six planned against the commit. Paths are
abbreviated as in `../ORDER.md`; `X/` is `next/tests/cross/`.

## Verdict

The seven plans do not fit together as written. There are two blockers:

1. Two writers give the record `cycles/_standing/units/import.json` two different shapes.
   `importer` writes its own `baseline` object, and `baseline` (Gates group) builds the one reader and
   writer of that record in another form. Every imported project would read as a corrupt baseline
   (WG2-state-1).
2. `survey-plan` measures the `spec` and `plan` gates with subject `""`, while `gate-plan` registers
   them with subjects `spec` and `plan`. `survey-plan` also reads `estimate` from the plan closure,
   which `gate-plan` never writes. As planned, no `spec` or `plan` unit can close (WG2-state-2).

There are thirteen majors. Four are tests or messages of one unit that break when another unit of the
group is stacked on it: `config-set`'s parity and settable-key tests (WG2-state-4), `status`'s launcher
tie test (WG2-state-6), the remedy line N1 of `team-core` (WG2-state-10), and the shared story-key count
(WG2-state-13). Five are content seams:
- the feature closure (WG2-state-3);
- `kill_switch_seconds` (WG2-state-5);
- the push result `status` reads (WG2-state-7);
- the import record `survey-plan` reads (WG2-state-8);
- the push while team use is on (WG2-state-9).

Two are seams to the Rules group over the `flag` kind (WG2-state-11, WG2-state-12). Two are ordering
decisions: `survey-plan`'s story-path lines (WG2-state-14) and `flags-core`'s statements in
`V/config.py` (WG2-state-15). There are ten minors.

**What holds** (checked, no finding):
- The facade needs no edit of `S/__init__.py`. It scans each module's literal `__all__`; `status` and
  `briefing` are names of `topics/state-api.md`, and `S/status_report.py` shadows neither.
- The new command families do not collide in `_family_modules`: `status`, `note`, `driver`, `import`,
  `config set` (`cmd_config_set.py`) and `checkpoint brief` (`cmd_checkpoint_brief.py`). The longest
  word match picks `("checkpoint", "brief")` and `("config", "set")`. `needs="none"` is built in
  `_needs_check`.
- `C/dispatch.py`, `P/py/cli.py` and `S/__init__.py` are edited by no plan of the wave.
- `walls.toml` already grants `status` (read), `status --fix`, `note`, `driver`, `checkpoint brief` and
  `import --dry-run` (author).
- `survey.schema.json`, `run-record.schema.json` and `closure-record.schema.json` carry no
  `additionalProperties`. So `survey-plan`'s new `config` members, `status`'s `ended_by` and `push`, and
  `importer`'s `admitted_by: "import"` and `delivery` validate.
- `survey-plan`'s six frames print `config.holdout` through the base's `_holdout`, three thresholds
  always, so `schemas`' typed `holdout` accepts them.
- `render_config` writes only `SPECS` sections, so `importer`'s appended `[caps]` table is not a
  duplicate.
- `team-core`'s `[team]` node equals `config-set`'s rule 2 node for a `BOOL` and a `STR` row, so
  `config-set`'s P1 holds once the row lands.
- `hook-core` fingerprints `[team]` and `[flags]` from the start and ties its list to
  `config.schema.json` (`X/test_config_set__hook_core.py`).
- The person table and the approved table of `[flags]` are the same key sets in `config-set` rule 6
  and in `flags-core` D2.
- Wave 1's calls are cited as `wave-1/cycles.md` 3 and `records-locks.md` 3.1 and 3.4 sign them:
  `cycle_open`, `request_*`, `settlement_*`, `toolchain_*`, `decision_open(accepted=)`, `push`,
  `remote_head`, `story_done`, `proven_properties`, `run_removable`.
- The S2c status sections, survey steps, checkpoint steps and packet sections are the row tables
  `../SHARED-FILES.md` gives `status` and `survey-plan`.

## Findings

### Blockers

**WG2-state-1 (blocker; `importer`, `survey-plan`; across groups `baseline`).** Two writers and two
shapes for one record. `importer` 3.4 writes `closure_update(W, "_standing", "import", "", ...)` with
`baseline = {source: "import", head, release_tag, measured: false, contracts}`. `baseline` 3.1 and 3.2
make `BL` the one reader and writer of `cycles/_standing/units/<ingest|import>.json`. Its record is
`baseline.schema.json`, a `oneOf` of a summary `{kind: "summary", v: 1, source, head, release_tag,
facts, parts}` and pages. It is written by `BL.create(project, "import", head=, release_tag=)`, and
`baseline` N3 says exactly that to `importer`. `importer`'s object has no `kind`, `v`, `facts` or
`parts`, so `BL.read` raises `BaselineError("corrupt")`. Green then runs strict, with
`metrics.baseline_error`: in every imported project each inherited failing test fails the gate as new.
The import-then-feature path that `wf-feature` (4) proves breaks. `importer`'s cross test
`X/test_baseline__importer.py` asserts the opposite of `baseline`'s schema. `survey-plan`'s
`baseline_of` "else `import`" is a third reading of the same record, against "one reader".
*Resolution.* `importer` writes the baseline only through `BL.create(W, "import", head=<integration
head>, release_tag=<tag>)`, which makes `baseline` an After unit of `importer` (`../ORDER.md` 4 and 6).
Every part `none` already means "not measured", so `measured` goes. `proven` and the imported contract
ids stay closure keys beside `baseline`, the first as `records-locks`' `PROVEN_KEY`; or `baseline`'s
summary gains `contracts`, as `records/baseline.md` lists "the recovered or imported contract ids".
`survey-plan`'s `baseline_of` and row 7 read through `BL.read` or `BL.load`. Until `baseline` is below
`survey-plan`, they read through a stand-in built to that promise; `survey-plan` is not After `baseline`,
so it writes `X/test_baseline__survey_plan.py`. Rewrite `importer`'s X1 to read the record with
`BL.read`.

**WG2-state-2 (blocker; `survey-plan`; across groups `gate-plan`).** This is the data shape
`wave-2/ORDER.md` names between the two units, and it does not match in two places.
1. **The subject.** `survey-plan` 4 needs `register_gate("spec", fn)` and `("plan", fn)` "in the base's
   convention, subject `""`", and `FR.done.stages` calls `fn(root, subject, run, ...)` with the frame's
   subject `""`. `gate-plan` 3.2 and 3.3 register `gate_spec.measure(project, subject="spec", ...)` and
   `gate_plan.measure(project, subject="plan", ...)`. The `plan` gate takes the subject as "`plan` or
   the story id", and its evidence record is keyed by the subject. A call with `""` measures a story
   named `""`, or writes evidence under an unsafe segment. Either way it is `ok: false`, so the gated
   stages `checks` and `schedule` are never done and neither unit closes.
2. **The estimate.** `survey-plan` D8 opens the `plan` decision on `estimate.agents` read from the
   plan closure. Its 5.1 answers "no `estimate`: `ok` false, plan open". `gate-plan` 3.4 writes only
   `waves` into `units/plan.json`. `estimate` is a key of the gate result's `metrics`, never of the
   closure. So every `checkpoint plan` exits 1.

*Resolution.* The close fixes in `wave-2/ORDER.md` 6 that the state side calls
`registered_gate("spec")(root, "spec", run, ...)` and `registered_gate("plan")(root, "plan", run, ...)`.
`ingest` keeps subject `""`, as `baseline`'s `GL.result` gives it. `survey-plan` reads
`metrics.estimate` from the plan gate's result, which D2 already measures at the checkpoint, and drops
the closure key from its needs and from `SP/commands/plan-schedule.md`. Both sides go into
`X/test_gate_plan__survey_plan.py`.

### Majors

**WG2-state-3 (major; `survey-plan`; across groups `gate-plan`).** The feature unit has two closure
files. `survey-plan` D4 runs `feature` under its `CR` id, and `CL-R5`'s row 11 reads the closure
`feature.<CR>`. `gate-plan` 3.5 stores the change analysis as the key `delta` of
`cycles/<cycle>/units/feature.json`, which has subject `""`. Three things follow:
- D3's clearing on `revise` or `hold` never reaches the stored `delta`;
- `feature route` without `--delta-file` derives from a file the survey does not consider the unit's;
- `status`'s `cycle.units` shows a `feature` unit that never closes.

*Resolution.* One closure. `gate-plan` writes `delta` into `closure(cycle, "feature", <the run's
request id>)`, or `survey-plan` runs the feature unit under subject `""` with the `CR` id in
`config.frame.request`. Fix it in `wave-2/ORDER.md` 6 and in the cross test.

**WG2-state-4 (major; `config-set`, `team-core`, `flags-core`).** Several of `config-set`'s own tests
assert states that the consumers change, and fail once they are stacked above it:
- T9 asserts that `pending()` "is the three paths". After `team-core` it is two, after `flags-core`
  none.
- T4 and T19 assert, through 5.1's key row, that `team.enabled` "is not a key that can be set". Once
  `team-core` adds `SPECS["team"]`, D1's first form answers for it, which is right: `config/team.md`
  says a person writes the key.
- T8 runs P2 "every path". Once `flags-core` loads `[flags]`, P2 builds a valid document from the
  schema alone, and the loader refuses it: `flags.approved.decision` must match the `adr` id cell, and
  the read, test and definition pattern lists need the group `key` (`flags-core` D4). The schema can
  express neither.

The consumers also write different cross tests from the ones `config-set` 3.5 announces. `team-core`
compares keys and kinds over six files, and `flags-core`'s X1 compares names and types against `ST.KEYS`.
Neither calls `PAR.problems([...]) == []`.
*Resolution.* T9 asserts `set(pending()) <= PENDING` and that each pending path is refused as unknown.
T4 and T19 use keys that stay unsettable (`flags.approved.enabled`, `repo.name`, `mutation.kill_rate`).
`team.enabled` moves to the settable list, guarded by `"team" in SPECS`. P2 takes the samples of a
section it does not own from its owner: `flags-core` gives `ST.KEYS` samples to
`PAR.problems(["flags"], samples=...)` in its X1, and `config-set`'s T8 runs P2 on `SPECS` sections and
`team` only. The close writes the one form of both consumers' cross tests into `wave-2/ORDER.md` 6.

**WG2-state-5 (major; `config-set`, `flags-core`).** The two plans give `flags.kill_switch_seconds`
different floors. `config-set` 3.4 rule 6 types it "an integer of at least 1". `flags-core` D4 checks
"at least 0" and rewrites `SP/tables/flag-config-keys.toml` to say so. `flags-core` S4 accepts 0, and
its X1 requires every accept case to validate against the schema, so X1 fails on 0. The repository
node is unsettled too. The spec names "the four pattern lists", but `[flags]` has five
(`read_patterns`, `bypass_patterns`, `test_patterns`, `definition_patterns`, `key_patterns`).
`config-set` assumes the first four. `flags-core` says "the eight of the row" without naming them.
*Resolution.* One answer, written in `flag-config-keys.toml` by `flags-core`, the owner of F1's spec.
The spec says only "integer", and 0 ("takes effect at once") is a meaningful value, so the floor is 0
and `config-set` follows it. Its rule 6 is generated from `ST.KEYS`, or at least tied to it by
`flags-core`'s X1. The eight repository keys are named in the table's `flags.repo.<name>` row.

**WG2-state-6 (major; `status`, `team-core`).** The launcher and `detect` disagree once both land.
`status` 3.7 prints the unmounted line when the start directory holds `refs/heads/factory-artifacts` or
`refs/remotes/origin/factory-artifacts`. `tl::line` asserts that "another remote" prints nothing, and
`tl::agrees` ties the launcher to `detect` over seven fixtures. `team-core` 3.4 makes `detect` answer
`unmounted` for any configured remote holding the branch (`r:detect`). So whichever of the two is
stacked second fails `tl::agrees`. A clone of a remote named `shared` would also start ungated and
silent, which is the case `P3OPS-23` exists for.
*Resolution.* `team-core` goes below `status`. `find_unmounted` reads the remote names from the
`[remote "<name>"]` headers of `$d/.git/config`, in `team-core`'s grammar S1 written with shell
built-ins, then their loose and packed refs. `tl::line` changes "another remote: nothing" to
"another remote: the line", and `tl::agrees` gains a fixture with a remote that is not `origin`.

**WG2-state-7 (major; `status`, `survey-plan`).** `status` reads a push result that nobody writes.
`status` builds the briefing's push line from the `push` key of the newest run record. It changes
`topics/briefing.md` to say so, and adds `run_set(..., push=None)` in `S/runs.py`. It needs
`survey-plan`'s checkpoint to call `runs.run_set(root, run, push={"state", "error"})` and to write
`X/test_status__survey_plan.py`. `survey-plan`'s plan has neither the call nor the test (3.2, section
2). Since `push=` exists only once `status` is below, `survey-plan` cannot make the call while the two
are built at the same time. As planned, a failed state push never reaches the briefing.
*Resolution.* `survey-plan` 3.2 gains, after `_push(root)`, the call `runs.run_set(root, run_id,
push={"state": r["state"], "error": r["error"]})`, its test and the cross test, and `status` goes below
`survey-plan` (`../ORDER.md` 6, After). Otherwise `status` takes a sanctioned hunk in `S/checkpoint.py`
above `survey-plan`.

**WG2-state-8 (major; `survey-plan`, `importer`).** `importer` 4(b) says `survey-plan` reads 3.4 for
route rows 4, 7 and 9, takes the baseline's measurements, and writes `X/test_importer__survey_plan.py`
on 3.6. `survey-plan` names none of this. Its `baseline_of` says "else `import`" without naming the
closure. Row 7 ("no baseline (no ingest, import or release) … ingest") has no imported-project fixture
in T12 or T13. No test of its own covers it either. `records/baseline.md` says "for an import, the
first survey that needs the measurements takes them". `baseline` hands the call `take_job` to
`survey-plan` (its 1.3 row, with green taking the parts meanwhile), and `survey-plan`'s 1.3 does not
list it.
*Resolution.* `survey-plan` 3.5 names the import record (the `_standing` closure `import`, `closed`,
read through `BL` per WG2-state-1). It adds a T12 fixture "imported project with a queued request:
`feature CR-001`" and one "imported, no request: `done`", and writes `X/test_importer__survey_plan.py`
on `importer_layouts`. Its 1.3 states that taking the parts is green's meanwhile (`baseline` O4) and
`survey-build`'s later.

**WG2-state-9 (major; `team-core`, `survey-plan`).** While team use is on, every checkpoint fails.
`team-core`'s hunk H makes `commits.push` answer `refused` (`ok: false`) while `team.enabled` is true.
`survey-plan` 3.2 now pushes in every checkpoint, the story checkpoint included, and makes any failed
push `ok: false`, exit 1. Together, every checkpoint of a team-on clone exits 1 until `team-sync`
(3), and neither plan mentions the other. The design says the checkpoint does not push at all with
team use on: `D33-1` part 4, "with it on, by the sync".
*Resolution.* The checkpoint skips the push when `team.enabled` is true. `survey-plan`'s `_push` reads
the key, or hunk H answers an `ok` state (`team`, `pushed: false`) that `survey-plan` reports as a
notice, not an error. Fix one of the two in `wave-2/ORDER.md` 6 with a test in each plan
(`team-core`'s `c:push_refused`, a team-on checkpoint in `survey-plan`'s T19).

**WG2-state-10 (major; `team-core`, `config-set`).** `team-core`'s remedy N1 would break the file.
`team-core` 3.1 makes `render_config` write `[team]` with `enabled = false` into every new
`factory.toml`. N1 then tells the person to "add enabled = true under [team]". In the file `init`
wrote, that is a second `enabled` key: `tomllib` refuses the file and every command and hook reads an
invalid configuration. The natural remedy, `vsdd config set team.enabled true`, is the very key
`config-set` refuses (WG2-state-4).
*Resolution.* N1 reads "set enabled = true under [team] in its .factory/factory.toml (vsdd config set
team.enabled true in your own terminal there)". `j:notice` runs the remedy on a file the real `init`
wrote. `config-set`'s `leaf` answers `team.*` once the row exists. The setup passage (`skills-control`,
3) shows the same line.

**WG2-state-11 (major; `flags-core`; across groups `artifacts-rule`, `records-locks`).** The `flag`
kind's lock does not reach the predicates.
- `records-locks` 3.1 promises that `artifact_locked` answers `False` for "an unsafe stem", and a
  percent-encoded flag stem (`a%2Fb`, `Legacy%2FFlag%20X%25%C3%A9`) is not a `store.safe_segment`.
  Unless `flags-core`'s branch (D8) runs before that rule, a removed flag with such a key reads as
  unlocked in `validate`, a silent pass.
- `artifacts-rule` D4 needs every kind with a `lock` cell other than `spec` to be a key of
  `DEC.FROZEN_KINDS`, with a `safe_segment` stem; otherwise it raises `LockUnmeasured` and blocks.
  `flags-core` adds no row to `FROZEN_KINDS`. So every `Write` of a flag record is blocked, against
  `flags-core`'s X2 ("a `Write` of a record at its stem passes") and its 1.4 rows.
- Through `artifacts-rule`'s hunk in `stamp`, `vsdd new flag ...` is blocked too.

*Resolution.* `flags-core` adds `flag` to `FROZEN_KINDS` (a named hunk in `S/decisions.py`). Its
branch goes first in `artifact_locked` and places a stem kind by `Kind.id_of` / `key_of_stem`, never by
`safe_segment`. `artifacts-rule` D4 takes a stem kind's identity from `Kind.id_of`. X2 gains a
percent-encoded record. Written into `wave-2/ORDER.md` 6 as a promise of `flags-core` to
`artifacts-rule`.

**WG2-state-12 (major; `flags-core`; across groups `artifacts-rule`).** Two units edit one function in
the same wave. `flags-core` D12 adds a branch to `catalogue.stamp` for a stem kind. `artifacts-rule`
(its † hunk) replaces `stamp`'s lock rule with `AL.write_lock(root, rel)`. `S/catalogue.py` is
`catalogue`'s (wave 1), and neither plan names the other.
*Resolution.* Name both hunks in `paths.txt` and order the two units on this file: `artifacts-rule`
first, then `flags-core`'s branch, built to `write_lock` and covered by WG2-state-11. Or one unit makes
both edits.

**WG2-state-13 (major; `importer`, `flags-core`).** Both units append to the end of
`[story.frontmatter]` in `V/policy/artifacts.toml`, `importer` with `aliases` and `flags-core` with
four keys. Both change the same pinned count in `U/test_policy.py`, to 20 and to 23 respectively, and
`importer` believes `flags-core` adds two. The tree that holds both needs 24, and the second unit to
land fails the first unit's assertion. `V/policy/*.toml` is not on the additive list, and `lint` also
edits `U/test_policy.py` (lines 26 to 31).
*Resolution.* Build the two one after the other, in either order; the second sets the count to 24 and
pins both sets. Or the close names in `wave-2/ORDER.md` the one place in `U/test_policy.py` each unit
edits (`../SHARED-FILES.md`, first row), with the count asserted as 19 plus each unit's own keys.

**WG2-state-14 (major; `survey-plan`).** `survey-plan` changes the story path while it is fenced. Its
section 2 changes lines of the story run's own code:
- `S/checkpoint.py`: `_push_gap(root)` becomes a network push in the story checkpoint;
- `S/survey.py`: `_decision_refusal` gains D10's hold, and the unmet-precondition return gains D9's
  reopening, which writes a decision on a path that writes nothing at the base;
- `S/route.py`: R1 to R4.

It also changes four story-path tests. `../SHARED-FILES.md` (story-path code) and `../ORDER.md` 3 say
such a unit waits for the first real run. The plan asks the question (Q5) instead of joining the list.
*Resolution.* Either `survey-plan` joins `rules-order`, `jobs-rest` and `origin-manifest` in waiting
for the first real run, or the close splits it. In the split, the frame, the six workflows,
`checkpoint brief` and the notification (new modules, and the one `if workflow in FRAMES` branch at the
top of each body) build now. The push, D9 and D10 in the story survey, and R2 to R4 become a small unit
cut after the run. The second is better for the critical chain to `survey-build` and the `wf-*` units.
`schemas` changes no hand-written story-path line: its edits of `WF/*.js` and `TW/toys/*.js` are
generated regions, through `tools/build.py`. It needs the `* any` lines it asks for.

**WG2-state-15 (major; `flags-core`, `config-set`).** `flags-core` adds more than loader rows to
`V/config.py`. `../SHARED-FILES.md` says `flags-core` and `team-core` add "only the loader rows of
`[flags]` and `[team]`", and the additive merge (`ORCHESTRATION.md` 5.6) is for files where "both sides
only added rows". `flags-core` D1 adds a statement after `_FREEFORM_SECTIONS`, two functions, a call
before the section loop of `loads`, and `data["flags"] = _flags(...)` after it. That last line is at
the place where `config-set` adds `_check_placeholders(data)` before `return Config(data, path)`.
`config-set` itself changes an existing row (`_HOOK_RULE_OWN_KEYS["bash-git"]`) and adds branches to
`_check_scalar` and `_composite_handlers`. A stack replay that meets both is an ordinary conflict, not
a union.
*Resolution.* The close sanctions `flags-core`'s four statements by name in `paths.txt` and puts
`flags-core` above `config-set` (`../ORDER.md` 6, After). `config-set`'s parity helper is then there
for `flags-core`'s X1 (WG2-state-4). `team-core`'s one `SPECS` row stays additive.

### Minors

**WG2-state-16 (minor; `survey-plan`, `schemas`; across groups `gate-plan`).** The feature intents
have three homes: `FR.feature.INTENTS` and `SEVERITIES` (`S/surveys/feature.py`), `gate-plan`'s
`FR.INTENTS` (`G/feature_route.py`) and the `intent` enum of `schemas`' `delta-data`. The scope rule
has two: `survey-plan`'s `plan_scope` ("delta with a baseline or a plan closed before") and `gate spec`'s
D3 (a cycle with a baseline). *Resolution.* One home in `S/` (state code imports no gate module), which
`gate-plan` imports, tied to `delta-data` by a test. `gate spec` reads `plan_scope`, or both cite one
sentence.

**WG2-state-17 (minor; `survey-plan`; across groups `gate-plan`, `status`).** `gate-plan` 4 says
`survey-plan` "drops the subjects `plan` and `spec` at their checkpoints". `survey-plan` drops no
evidence, and `status`'s `evidence` repair removes only subjects that `story_done` answers for, so
`plan` and `spec` evidence accumulates for good. *Resolution.* `survey-plan`'s close rule for `spec`
and `plan` calls `gate_evidence.evidence_drop(root, "spec" | "plan")` after the decision, with a test.

**WG2-state-18 (minor; `schemas`, `survey-plan`, `config-set`).** Stage 2 of `survey.config` (handed
to `prelude`, wave 3) asks S1 to change `dispatch.empty_of`. `../SHARED-FILES.md` gives `C/dispatch.py`
to `config-set` in wave 2 and nobody after. Stage 2 also requires `tier_override`, `review_rules` and
`holdout`, while `survey-plan`'s queued path prints `config: {"queued": <id>}`; and `schemas`'
description says `config` is "empty when the survey refused". *Resolution.* `config-set` builds the
`empty_of` rule now (a `null` branch gives `None`; nothing changes before stage 2), or the close names
an owner of `C/dispatch.py` in wave 3. The handed text names `survey-plan`'s queued path. The queued id
goes to `config.frame.queued`, with the three members printed.

**WG2-state-19 (minor; several).** Remainders are handed to a same-wave unit whose plan does not take
them, so each falls to `close-out` unless the close moves it now:
- `P3OPS-10` part 3, the briefing's stale-specification line (`survey-plan` to `status`);
- SP-F1, ending lock-free runs of dead sessions (`survey-plan` to `status`; `status`'s `runs` repair
  needs `ended`, and `lock_release` at `/clear` ends only locked runs);
- `D33-1` parts 2 to 4, including `state.push` reworded (`team-core` to `config-set`);
- `P3REQ-13` part 3 (`status` to S1);
- SP-F3, the `VSDD_DECISION_*` rows (`survey-plan` to `hook-core`);
- CS-F2, `[coverage]` and `[perf]` in the fingerprint (`config-set` to `hook-core`, whose list is built
  in this wave);
- FC-1 (taken by `hook-core`).

*Resolution.* Add the first two to `status`, the third to `config-set`'s spec files, CS-F2's two names
to `hook-core`'s `SECTIONS`; leave the rest as findings with owners.

**WG2-state-20 (minor; `status`, `survey-plan`, `importer`).** `status` D12 takes a decision's question
from the packet's third line, in the form of `packets.render` (`# <id>`, a blank line, the summary). That
renderer is story-centred. `survey-plan`'s `open_unit_decision` and `importer`'s `spec` packet ("the
counts") do not say they write that head, so their decisions would show "see the packet".
*Resolution.* Both plans state the head, and the notify summary (`VSDD_DECISION_SUMMARY`) is that
line.

**WG2-state-21 (minor; After lists).** Units call wave 1 code that their After lists in `../ORDER.md` 4
do not name:
- `survey-plan` calls `registers-ideas`' `apply_selection`;
- `team-core` calls `records-locks`' `remote_head` and `push`;
- `flags-core` calls `records-locks`' `artifact_locked` and `story_done` (its section 8 asks for
  `records-locks` on the stack; its After is `catalogue` only);
- `importer` needs `baseline` (WG2-state-1).

`importer` 1.2 says `HUMAN_ONLY` "holds `import`" at the base, but that is `gate-guard`'s wave 1
promise: the base has no `R/gate_guard.py`. *Resolution.* `../ORDER.md` 4 gains these After units, and
`importer` cites the promise.

**WG2-state-22 (minor; `config-set`, `flags-core`, `hook-core`).** `config.section_names()` is offered
"for `hook-core`'s fingerprint list", but `hook-core` keeps its own `SECTIONS`, tied to the schema, and
does not call it. `config-set` does not say whether it includes `_FREEFORM_SECTIONS`, so whether
`flags` appears once `flags-core` lands is undefined. `flags-core` offers `ST.PERSON_KEYS` as "what
`config set` may write", and `config-set`'s `leaf` answers `None` for every `flags.*` key.
*Resolution.* Define `section_names()` as `sorted(SPECS ∪ _FREEFORM_SECTIONS)`, or drop it. Decide
whether `config set flags.<person key>` is in 1.0. If it is, `leaf` gains a fifth form from
`ST.PERSON_KEYS`, built by `flags-core` as a hunk after `config-set`. If not, `flags-core` stops
offering it.

**WG2-state-23 (minor; `flags-core`, `importer`, and the wave).** Several wave 2 units add rows to
files that `additive-files.txt` does not list:
- `V/policy/walls.toml`, `V/policy/artifacts.toml` and `V/policy/classes.toml`, which `flags-core`,
  `importer` and units of the Gates, Agents and Rules groups write;
- `TH/cases/ordinary-commands.toml`, which `importer`, `rules-order`, `rules-secrets` and
  `agents-analysis` write.

`status` also edits `store_step` in `S/steps.py`, where `verdicts-rest` (Gates) removes a raise, and
`verdicts-rest`'s plan does not name `status`'s branch. *Resolution.* The close adds the four tables to
the additive list, or orders their writers. It names both `store_step` hunks in `paths.txt`.

**WG2-state-24 (minor; `survey-plan`, for later units).** The frame covers only the six workflows in
`FRAMES`. The story survey stays in `S/survey.py`, outside the row tables, so a row added later does
not run before `survey story`. That affects `team-sync`'s fetch (`../ORDER.md` 6, wave 3: "one row of
the survey frame") and `origin-refusals`' `shipped_script` precondition (wave 4). A later frame or
precondition also edits `FR/__init__.py` (`FRAMES`) and `preconditions.WORKFLOWS`, not "one module and
one row". *Resolution.* `survey-plan` 3.4 states how a frame is added (a `FR/<name>.py` with `FRAME`,
collected like the `row_*.py` modules), and how a precondition row reaches every workflow, the story
included. It records that the story survey joins the tables in `survey-build`, or that each later row
names its story hunk.

**WG2-state-25 (minor; `team-core`, `status`).** `team-core` names `records-locks`' push test as "not
known from its plan", but it is `U/test_records_locks_push.py::push_paths` (`wave-1/records-locks.md`
section 2). Hunk H's message names no command, as the template asks. `team-core`'s new modules and
`status`'s `notes.py` and `driver.py` do not say that their `__all__` stays `[]`. Their names are not
state-API names, so listing them fails `U/test_state_facade.py::test_flat_names_are_state_api_names`.
*Resolution.* Correct the test name. Give hunk H a remedy, or none if WG2-state-9 removes it. State
`__all__ = []` in each new module but `S/status_report.py`.

## Which units can be built at the same time, and which in order

Files are disjoint between `schemas` and every other unit of the group. `schemas` edits
`survey.schema.json`, which only it edits, and the generated regions, which only it changes this wave:
the other new schemas are not prelude literals. `survey-plan`, `status`, `importer` and `team-core`
share no file. `survey-plan` and `flags-core` share only `S/decisions.py`, in disjoint functions
(`settle_decision`, `artifact_locked`), which `paths.txt` names as two hunks. `team-core` adds one
additive row to `V/config.py`.

**At the same time** (once the listed findings are corrected in the plans):
- `schemas`, `config-set`, `importer`, `team-core`: no shared file. `importer` comes once `baseline` is
  below it (WG2-state-1). `team-core` comes after `config-set`'s tests are corrected (WG2-state-4).
- `survey-plan` (its frame part) beside all of them but `status`; see the order below.
- `flags-core` beside `schemas`, `team-core`, `status` and `survey-plan`.

**In order:**
1. `config-set` before `flags-core`. `flags-core`'s statements in `loads` are not additive rows and
   sit where `config-set` adds its own line. `config-set`'s parity helper must exist for `flags-core`'s
   cross test (WG2-state-15, WG2-state-4).
2. `team-core` before `status`. `status`'s launcher line and `tl::agrees` must follow `team-core`'s
   `detect`, which answers `unmounted` for any remote holding the state branch (WG2-state-6).
3. `status` before `survey-plan`, for `run_set(push=...)` (WG2-state-7). The story-path part of
   `survey-plan` comes after the first real run, or the whole unit does (WG2-state-14).
4. `flags-core` and `importer` one after the other, in either order. Both append to
   `[story.frontmatter]` and change one pinned count in `U/test_policy.py` (WG2-state-13).
5. Across groups: `baseline` before `importer` (WG2-state-1). `artifacts-rule` before `flags-core` on
   `catalogue.stamp` (WG2-state-12). `records-locks` below `team-core` and `flags-core`.
   `registers-ideas` below `survey-plan` (WG2-state-21).

## The questions put to the orchestrating session

- `survey-plan` Q5: yes. R1 to R4 and the lines in `S/survey.py` and `S/checkpoint.py` are story-path
  rewrites. Split them out, or wait (WG2-state-14). The After list gains `registers-ideas`.
- `team-core`: `records-locks` as an After unit, yes (WG2-state-21).
- `schemas` Q1: the default (not built here; `wf-spec` and `survey-build` find another source, or a
  `widen-fix-open` run adds two schemas below them) does not touch this group's seams. Note that
  `survey-plan`'s packet sections `issues` and `recommended` read `data.feasibility.issues` and
  `data.recommended`, which no schema declares, so the same question covers them.
- `config-set` Q2: answered for the group by WG2-state-5 (`kill_switch_seconds` at least 0; the eight
  repository keys named in the table) and WG2-state-10 (`init` writes `[team]`; `[flags]` is not a
  `SPECS` section, so it is not rendered). D9's three report keys and CS-F5 are `baseline`'s, which takes
  `commands.lint_report`, `format_report` and `scan_report` as `config-set` names them (its N1).
