# Wave 4 seam review: the Gates group (`release`, `flags-jobs`)

Reviewed 2026-11-29 for the planning close of wave 4. Plans: `release.md`, `flags-jobs.md` (this
directory). Read with them: `../SHARED-FILES.md`, `../ORDER.md` sections 4, 6 and 8, `ORDER.md` here
(sections 1 to 3; `paths.txt` is not written yet), `hub-state.md`, `origin-refusals.md`, and the wave-3
plans and resolutions the two plans cite (`survey-build`, `survey-upkeep`, `flags-story`, `flags-plan`,
`gate-sweep`, `gate-release`, `delivery-governed`, `RESOLUTIONS-{gates,state}.md`, 9.6 of
`../wave-3/ORDER.md`). Code read at the trunk `5f43473b`, at the stack's top
(`vsdd-factory-units/plan-base`, `5e0cf9a3`) and, for `gate-release`, which is closed but not on the
stack's top, at its worktree (`vsdd-factory-units/gate-release`, `b3ea920e`). Paths as `../ORDER.md`.

The group's two units do not meet each other: they share only the additive corpus
`TH/cases/ordinary-commands.toml`, and neither needs the other. Every problem below is between a unit
of this group and another group (`hub-state`, `origin-refusals`), a unit of wave 3 the plans build on,
or the spec. There is no blocker. Four majors must be settled by the close before either unit is cut.

## Findings

### WG4-gates-1 (major): the flags check at a hub. `hub-state` thinks it is per member already; `flags-jobs` thinks it refuses; after `hub-state` it would do neither
Plans: `flags-jobs`, `hub-state`.

`flags-jobs` (1.3, 4 N1, 5.1) does not build the hub form of the check: in a hub it fails
`cannot measure: in a hub` (FJ-7) and names the need, `scope.repo` and `repo=` on every `SCK`
call. `hub-state` (4, "Seams") says the opposite: "`flags-jobs`' rows read `scope.config` and
`scope.tree` alone and are then per member". Neither is right once `hub-state` lands. Its gates run a
member's measurement with `site.config`, and `VH.view` is defined to carry `layout = "single"`
"so code given a view acts as in a single project" (3.1, 3.8). A hub test that reads the
configuration in the scope, the way the base's `GR._no_hub` and `GW._no_hub` read it, then sees
`single`. The check no longer refuses. It measures one member's tree against the hub's whole record
store with `repo=""`. F-USED then refuses a live flag that another member reads. F-REGISTERED passes
a keyed read in `api` whose record belongs to `web`. That second case is a pass on a check that did
not measure what it claims, and the spec rules it out: `TS` F-USED, "In a hub the tree is one
repository's, and the flags expected there are those whose record names that repository". The plans
name no cross test for this seam.

Resolution. Fix it in `ORDER.md` section 6 as a promise. (a) `flags-jobs` decides "in a hub" from
the project's own configuration at `scope.root`, through `config.load(<root>/.factory/factory.toml)`
or `VH.is_hub` once it exists, and from `getattr(scope, "repo", "")`. It never decides from
`scope.config`. The test `r::hub` takes both forms: the root's layout `hub`, and a scope whose
`config` is a single-layout view. (b) `hub-state` adds `treejob.Scope.repo: str = ""`. It already
edits `G/treejob.py`. Each per-member gate run sets `repo` to the member's name. (c) The sentence in
`hub-state` 4 becomes "the `flags` row refuses at a hub until its per-repository form is built (N1,
FJ-7)". (d) The second of the two units writes the cross test `X/test_flags_jobs__hub_state.py`:
`gate wave` at a hub, flags on, run through `GH.sites`, fails the `flags` row loudly.

### WG4-gates-2 (major): one standing `release` baseline for every line. A hotfix release resets the main line's baseline, and a hotfix cycle compares against another line
Plans: `release` (with `survey-upkeep` D3, D6).

D8 keeps one record, `cycles/_standing/units/release.json`. The `baseline` part replaces it at every
release, a hotfix included. The `SOURCES` row `(lambda value: bool(value), "release")` sends every
cycle baseline that is not `ingest` or `import` to that record, whatever release it names. The spec
allows a hotfix cycle to stay open beside the main one (`SP/topics/hotfix-cycle.md`), and
`survey-upkeep`'s `baseline_take` (its D6) takes a `none` part at the record's own `head`. Two
schedules go wrong:
- Main cycle B releases 1.3.0 while hotfix-1.2.1, cut from `v1.2.0`, is open. The record moves to
  R(1.3.0) and its parts reset. The hotfix's next survey takes them at R(1.3.0), so its stories
  compare against the 1.3 line.
- The hotfix then releases. `RB` is rightly left alone (D6), but the record is replaced at
  R(1.2.1). The next main cycle, whose baseline is 1.3.0, or 1.2.1 by today's `baseline_of`, which
  takes the newest closed cycle, reads a record on the 1.2 line.

In both cases the inherited lists come from the wrong line. Most such mismatches fail loudly. One
does not: a test that fails on 1.2.1 and was fixed on the 1.3 line is listed, so a story that brings
the failure back passes as "inherited". The `contracts` the part records come from
`catalogue.entries(root, "contract")`, the main checkout's index. They do not come from the tree at
`R`, so a hotfix records the main line's contracts.

Resolution. (a) The `baseline` part writes the record only when `V` is the highest released version,
`released(root)[0]` once this release counts. Otherwise it leaves the record and appends a note to
`release.notes`, as D6 does for `RB`. (b) Reading a `release` record checks that its `release_tag`
is the cycle's named baseline: the tag itself, or `release.tag_format` applied to the version. On a
mismatch it raises `BaselineError("no_record", ...)`, which is strict and visible as
`metrics.baseline_error`. That check is a new statement in `BL.load`, after `record = read(...)`, and
`hub-state` changes `load` too. Under story-path rule 2 `hub-state` is second, and the close lists
the statement. (c) The contracts are read at `R`, in the detached tree. (d) Tests: `rl::hotfix_line`
for both schedules, a hotfix cycle reading another line's record staying strict, and
`rl::baseline_next` through the real `baseline_take`.

### WG4-gates-3 (major): `flags-jobs` stands on seven names its providers do not promise (†), and it forbids a second reader
Plans: `flags-jobs` (with `flags-story`, `flags-plan`).

`flags-jobs` 4 builds on names that `flags-story` 3.1 and `flags-plan` 3.1 do not give:
- an item's `path`, `line` and `key`, from `SCK.reads` and `SCK.bypasses`;
- a read's captured fallback, which F-DEFAULT and D11 need;
- a bypass match's `key` group, which F-USED needs for an inherited flag;
- an entry's `path` and captured `value`, which D7's `on` and F-DEFINITION need;
- the value normaliser of `flags-story`'s D6;
- `PC`'s reader of `remove_when` (`flags-plan` D7 gives only the grammar);
- the product of `flags_story_project`.

The plan says "a † item that is not public is reported; no second reader is written", and lists
`SCK` and `PC` under Not touched. If either wave-3 unit is built with these private, F-DEFAULT,
F-USED, F-DEFINITION, F-REMOVE and D7 cannot be built from this plan. Neither provider has been cut,
so fixing the promise now costs nothing.

Resolution. Before `flags-story` and `flags-plan` are cut, the close amends their section 3.1 with
exact public names. Suggested forms: `SCK.Item(path, line, key, fallback)`, with `fallback` `None`
where the pattern has no group `default`; `SCK.Entry(path, line, key, value)`; `SCK.normal(value) ->
str`; `PC.remove_when(text) -> tuple[str, str]` (`date` or `after`, and its operand), raising
`ArtifactError`; and a named product of `U/flags_story_project.py`. `flags-jobs` 4 is then corrected
to cite these names with no †. If a provider has already gone without them, the close sanctions a
named hunk in that provider's file, a public alias, and the plan says which.

### WG4-gates-4 (major): story-path rule 2. Two files are changed by a unit of this group and by `hub-state`, and only one of them has an order
Plans: `release`, `flags-jobs`, `hub-state`.

`../wave-3/ORDER.md` 1, rule 2, which `ORDER.md` 1 here keeps, says: "Where two change the same
file, the plans say which is second, and it is cut After the first." The two files:
- `G/baseline.py`. `release` changes `NAMES`, `SOURCES` and one statement of `create`. `hub-state`
  changes the six `closure_*` calls (two of them in `create`), `_baseline_safe_segment`, `load` and
  `_detached`. `hub-state` says it is second, and `release` leaves it to the close. Consistent, but
  not yet in `ORDER.md` 6.
- `G/env.py::_launch_locked`. `flags-jobs` adds a statement directly after
  `record = _product_record(...)`, which reads the local `config`. `hub-state` changes the same
  function: "the tree and the configuration are the site's" (its section 2 table). `hub-state` does
  not mention `flags-jobs` here. `flags-jobs` says "if `hub-state` edits either, the close orders
  the two", and `hub-state` does.

Resolution. `ORDER.md` 6 gains two After rows. `hub-state` (or its stage 2, if cut as `hub-gates`
as its open question proposes) is After `release` for `G/baseline.py`, and After `flags-jobs` for
`G/env.py`. This matches `hub-state`'s own "second in each file". Its `site.config` then reaches
`flags-jobs`' `_flag_record(root, config, ...)` with nothing more to do. It also keeps both units of
this group off the Hub chain (`../ORDER.md` 8). Add both statements to `ORDER.md` 1.1 with the tests
that hold them: `U/test_baseline_{record,green}.py`, `U/test_story_ready.py`, `U/test_env.py`,
`U/test_cmd_env.py` and `U/test_jobs_rest_{loop,schema}.py`. The row lines of `GW`, `GR` and `GS`
are not story-path code. They stay named hunks of `paths.txt`, `flags-jobs`' rows apart from
`hub-state`'s refusal statements.

### WG4-gates-5 (minor): one landed test function is edited by two units of the wave
Plans: `flags-jobs`, `hub-state`.

`U/test_gate_release_cli.py::test_usage` (`gate-release`'s; lines 141 to 150 at `b3ea920e`) asserts
two things: `--only flags` exits 2, which `flags-jobs` must change, and `--repo hub` exits 2 with
"not built", which `hub-state` changes as its (P) `cli::usage`. The two hunks are one line apart.
`gate-sweep`'s `test_gate_sweep_cli.py` is edited by both too (`cli::only` by `flags-jobs`;
`cli::usage` and `cli::hub_refused` by `hub-state`). Those are separate functions by `gate-sweep`'s
plan, but that unit is not cut. `U/test_gate_wave_cli.py` is edited by both in different functions.
`../SHARED-FILES.md` row 1: "A test file that several units change ... has its places named in the
wave's `ORDER.md`."

Resolution. Name both hunks of each file in `paths.txt` and in `ORDER.md`, by function and the
assertion each changes. The second unit (`hub-state`, by WG4-gates-4) takes the first's version at
its sync.

### WG4-gates-6 (minor): two meanings of "released" in one group
Plans: `flags-jobs`, `release`.

`release` 3.8: `RL.released(root)` is "each closed cycle that has a version". `flags-jobs` D6:
`TC.released(project, story)` is "a cycle directory holds its closure with `delivery.merged_sha`,
and that cycle's record holds `closed`". `cycles.cycle_close` closes a dropped cycle with no version
(D39; `version_required` otherwise). So a story delivered into a cycle that was later dropped counts
as released for `after:<story>` (F-REMOVE) and for D7's `on`. A flag whose feature never shipped
becomes "due". Once `flags-lifecycle` answers `cleanup_ready`, it becomes a fixable removal. The two
modules also export functions of the same name with different signatures and meanings, and
`flags-lifecycle` (5) reads both.

Resolution. `flags-jobs` D6: released needs the cycle record's `version` to be non-empty, the field
`vsdd release` causes `checkpoint release` to write. That is `RL.released`' rule, read from the
cycle record, since `RL` cannot be called (no promise). Add a dropped cycle to `m::released`. Rename
one of the two, for example `TC.story_released`.

### WG4-gates-7 (minor): an open `merge.back` does not stop the route or the checkpoint
Plans: `release` (with `survey-build` 3.2, 3.6).

D7 puts the release in `awaiting_merge`, with `ok: true`, `error: ""` and `merge.back@C` open. In
`survey-build`'s route, row 18 (`release@<c>` approved → `release`) is tried before row 19 (a
decision open → `human`). Its checkpoint is `needs_human` only "while a story of the run has an open
`merge`", and `back` is no story. So the route keeps naming `release`, `checkpoint release` answers
M8 ("run /vsdd-factory:release again"), and nothing points the person at the decision. REL-6 names
only `workflows/release.md`.

Resolution. Write REL-7 for S3: the `release` frame's checkpoint reads `needs_human` while
`merge.back@<c>` is open, and route row 19 comes before 18 for a cycle with an open decision. Until
then, `rl::merge_back` shows `vsdd status` (the briefing's decisions) listing `merge.back@C`.

### WG4-gates-8 (minor): the hand-off of `governed.measure` is declined without a record, on an argument that covers only part of the release
Plans: `release`.

`delivery-governed` handed `measure` to `release`, and so do `../wave-3/ORDER.md` 9.6 and
`ORDER.md` 3 here. The plan declines it: "a release changes release files alone, which D3's check
holds". D3 holds only the diff from `A` to `R`. `merge_back` lands the hotfix's whole diff since the
tag into `IB`. And the files D3 allows are protected paths by default: `config._refresh_protected_paths`
adds the change log and every version file to `delivery.protected_paths`. So the reason a release
needs no person's `merge` is the `release` decision itself, plus the governed delivery of each
hotfix story to `hotfix/<v>`. D3 is not that reason. Section 6 records no disposition of the
hand-off.

Resolution. Say so in D3 and in `SP/commands/release.md`. Record the hand-off as answered in the
outcome file (or as REL-8 for G4b, if `delivery.merge = "human"` should hold a release).

### WG4-gates-9 (minor): REL-5's hunk is in a fenced file, and the default configuration refuses every `pr`-mode release
Plans: `release`.

`ORDER.md` 1 closes `D/` to every unit of the wave. `release` asks the close for `host.release` in
`D/host.py` (REL-5) and refuses meanwhile with M-HOST. `release.github_release` defaults to `true`
(`V/config.py`), so every `pr`-mode release, the only delivery D33 gives a team, stops at M-HOST
until a person sets it to `false`. That is a loud refusal with a remedy, the form `ORDER.md` 1
prescribes, but it sits on the ordinary path.

Resolution. The close decides now. Either it sanctions the hunk, gated on open question 3's probe,
or it records M-HOST under the default as a limit, with `release` 1.4 row 5 run once with the
default to show the remedy works.

### WG4-gates-10 (minor): the plan predates `gate-release`'s hunks in `G/baseline.py`
Plans: `release`.

`release` planned `BL` against `plan-base`. `gate-release` (closed, `b3ea920e`) added
`PartRow.story_gate`, the `mutation` row appended by reassigning `PARTS` at the module's end,
`story_parts` (now called by `_baseline_prepare`), and the "part newer than this record" reading in
`read`. D8's "Its parts are `none`, taken by `gatelib._baseline_prepare` at a story's base" is wrong
for `mutation`. No story gate takes it, only `gate ingest` and `survey-upkeep`'s `baseline_take`,
at the record's head. Without that take, `release_rows.MUTATION` keeps `wave-checks`' strict
judgement after every release. The pending item WR-gate-release-C1-3 (held for the spec round, "the
page is G7's") rewrites `SP/records/baseline.md`, and this unit edits the same page.

Resolution. Re-anchor section 2's three statements on the `gate-release` text. Correct D8: the parts
are taken by the next locked survey (`baseline_take`) at `R`, and the story parts again by
`_baseline_prepare` at a story's base. `rl::baseline_next` asserts `mutation` taken at `R`. Fold
WR-gate-release-C1-3's sentence into this unit's edit of `records/baseline.md`, and remove it from
the held list.

### WG4-gates-11 (minor): `WT.target_of`'s third argument is the cycle record
Plans: `release`.

`survey-build` (`S/admission.py` row of its section 2) and `gate-release`'s
`_target(root, config, cycle_record)` both call `target_of(root, config, <the cycle record>)`.
`release` 4 and its report name the argument `cycle`, beside `WT.hotfix_branch(id)`, which takes the
id. A builder working from the plan alone may pass the id.

Resolution. Write `WT.target_of(root, config, cycles.cycle_read(root, C)) -> (branch, head)` in
section 4.

### WG4-gates-12 (minor): `origin-refusals` will refuse the run commands both units' tests call
Plans: `release`, `flags-jobs` (with `origin-refusals`).

`origin-refusals` (State group) adds `run_gate` to `dispatch.main`. Any command taking `--run`
(`release --run`, and `gate wave`, `release` and `sweep --run`) is refused with exit 2 unless the
caller marker shows a shipped script. `rc::*`, `rl::remedies`, `g::*` and `v::*` call those commands
through `dispatch.main` or `bin/vsdd`, and neither plan mentions this. Its `lk::switches` covers
`vsdd release` automatically, because it reads the registered `--run` commands.

Resolution. Both plans state that caller markers are written only through the closed builders
(`story_ready.write_caller`, `gate_project._write_caller`, `state_fixtures.caller_marker`), which
`origin-refusals` F1 moves onto `CM.write`. No test writes a marker by hand. Whichever unit lands
after `origin-refusals` runs its measured set again on the stack.

### WG4-gates-13 (minor): "the last release" is the highest version in `release` and the newest closed cycle in `survey-upkeep`
Plans: `release` (with `survey-upkeep` D3).

`release` D4 bases a version on the highest released, and REL-2 asks `baseline_of` to follow it.
`survey-upkeep` D3 opens a hotfix from "the version of the newest closed cycle", and its baseline is
that cycle's tag. After a hotfix on an older line closes last (the second schedule of
WG4-gates-2), the next hotfix is cut from the older line, not from the newest release.

Resolution. Extend REL-2 to `survey-upkeep` D3: the hotfix version and the hotfix cycle's `baseline`
come from the highest version among closed cycles. That is the same rule, read in `FR/feature.py`,
since `RL` is built after it.

### WG4-gates-14 (minor): a `flags` row's `due` must not read the tree
Plans: `flags-jobs`.

`GR.standing`, called by `survey-build`'s verify close and by `wf-verify` outside any job, calls
every row's `due` (`_dues`) over `_scope(...)`. That scope's `tree` is the integration worktree
wherever it stands, and is never set to `sha`. The stamp (D4 of `gate-release`) is built from those
answers. 3.2's table implies a configuration-only `due` (`NOT_ON[state]` or `""`) but does not say
so. A `RUNBOOK.due` that looked at `flags.runbook` in the tree would give stamps that depend on a
stale tree.

Resolution. State in 3.1 that `CHECK.due` and `RUNBOOK.due` read `scope.config` alone. Add a case
to `g::release`: `GR.standing` with flags on and the integration tree at another commit gives the
same stamps.

### WG4-gates-15 (minor): severities other than `high` with the one finding builder
Plans: `flags-jobs`.

`treejob.finding` hard-codes `"severity": "high"` and has no keyword for it. D4 wants `medium` and
`low` for the sweep's non-refusing findings. `G/treejob.py` is `gate-wave`'s file, and `hub-state`
edits it this wave.

Resolution. Say that `TC` sets `severity` on the dict `TJ.finding` returns, from the finding
schema's enum, and edits no line of `G/treejob.py`.

### WG4-gates-16 (minor): paths beyond `ORDER.md`'s ownership
Plans: `release`.

`../ORDER.md` 4 gives `release` `G/{release,cmd_release}.py`. The plan adds `G/release_files.py`
and `G/release_land.py`. `team-delivery` (6) owns `G/release.py` and builds "release ... on a team",
which will be in `G/release_land.py`.

Resolution. `paths.txt` gives both files to `release`. `../ORDER.md` 4's `team-delivery` row names
`G/release{,_land}.py`.

### WG4-gates-17 (minor): the job's time limit in `pr` mode covers one CI wait, and a release has up to three
Plans: `release`.

3.1 uses `story deliver`'s limit: `limits.gate_minutes`, plus `delivery.ci_wait_minutes` once. A
hotfix lands up to three pull requests (`RB`, `IB`, `T`), each polled to `ci_wait_minutes`. The job
is killed at its limit in the middle of a wait. The parts resume on the next call, but `rd::pr`
("merged at `R`" in one call) holds only on the double.

Resolution. Set the limit to `gate_minutes + n × ci_wait_minutes`, where `n` is the number of
landings still due. Or answer a pending CI as `ok` false with "CI pending on <url>; run again", and
test the resume.

### WG4-gates-18 (minor): the head branch deleted after the first merge
Plans: `release`.

Open question 3 asks about "a second pull request from one head branch to another base". It does
not cover a repository that deletes a head branch once its pull request merges, a common host
setting. After `W` → `RB` merges, `W` is gone from the remote: the open `W` → `IB` or `W` → `T`
pull request is closed, and `open_pull` has no head to open from.

Resolution. Add the case to the probe. Before each landing, push `W` again when the remote lacks
it, through the same plain create-only `remote.push` at `R`, and test this on the double.

### WG4-gates-19 (minor): D11 counts keys that captured no fallback; D3 is a second whole-tree rule for the marker
Plans: `flags-jobs` (with `flags-plan` D6).

`TS` F-DEFAULT runs "only where the matching read pattern has the named group `default`". D11 also
counts a key "or the record has none", which, as written, includes a key no read captured. That
gives a fixable sweep finding for every such key when the patterns capture nothing. Separately,
`flags-plan` D6 says "a whole tree has no marked line", while `flags-jobs` D3 leaves marked bypasses
out of the whole-tree count. `gate plan` and the three jobs then report different `bypasses` for one
tree.

Resolution. D11 counts only keys with at least one captured fallback. A key with none goes to
`unmeasured` ("fallback not measured at <n> reads"). Name the difference from `flags-plan` D6 in
FJ-1's spec text, or align the two rules.

## Order of building

- **At the same time:** `release` and `flags-jobs`. They share only `TH/cases/ordinary-commands.toml`,
  an additive file (entries `release-1`, `flags-jobs-1`, `flags-jobs-2`), and neither needs the other.
- **In order, across groups** (rows for `ORDER.md` 6, from WG4-gates-4):
  - `hub-state` (or `hub-gates`) is After `release`: both change `G/baseline.py`, a story-path
    file, and `hub-state` is second. WG4-gates-2(b) adds a statement to `BL.load` on that order.
  - `hub-state` (or `hub-gates`) is After `flags-jobs`: both change `G/env.py::_launch_locked`, a
    story-path function. `flags-jobs`' rows in `GW`, `GR` and `GS` and its hunk in
    `U/test_gate_release_cli.py::test_usage` then come first, and the hub refusal of WG4-gates-1 is
    checked by the later unit's cross test.
- **Already After** in `../ORDER.md` 4, and to stay so: `release` after `delivery-governed`,
  `gate-release`, `survey-build` and `survey-upkeep`; `flags-jobs` after `flags-story`, `flags-plan`,
  `gate-release` and `gate-sweep`. The plans' † names (WG4-gates-3) and the promises of `SB` and
  `SU` are corrected against what those units build, before each unit is cut.

## Checked and found to fit

- Every `D/` name `release` calls exists at `plan-base`, with the cited shapes: `host.{serves, find,
  read, open_pull, checks, merge, job_run}` (`merge` takes the strategy as `--<strategy>`);
  `remote.{address, fetch, push}`; `pr.{chosen_remote_name, CI_POLL}`;
  `checks.{delivery_mode, ci_required}`; `local.{LOCK, lock_wait, hook_git, move_branch, unmerged,
  sandbox_in}`; `deliver.title`. Also `WT.{detached, set_integration, is_ancestor}`,
  `gate_wave.integration_is_ours`, `jobs.JobSpec` (`commit=""` is accepted), `runs.run_require`,
  `cycles.{closure_update, closures_list, cycle_close(version=)}`, `decisions.decision_status`, the
  kind `merge` with `approve` and `reject`, and `packet.open_unit_decision` (id `merge.back`). There
  is no `host.release`, as the plan says.
- `closure-record` and `release-result` are open or complete as the plan says. A pending answer is
  not validated against `release-result`.
- `GR.ROWS` rows are `(check, row, target)` between the markers. `--only flags` is accepted once a
  `flags` row exists (`_ROWFUL`). A row whose `due` gives a reason is recorded passed with it.
  `treejob.load` requires `Check.name` to equal the row name (`flags`, `runbook`).
  `survey-build`'s `required_checks` maps `GR.required` onto `baseline` and `measured` only, so
  `flags` joining `required` changes none of its outputs.
- `newfix._measured` and `_step_findings` serve only keys in `fixable`. `kind_of` maps
  `technical-writer` onto `docs`.
- The job record's product branch is closed (`additionalProperties: false`), so the schema edit
  `flags-jobs` plans is needed. It is that file's only editor this wave.
- `release` takes `--run`, so `origin-verdict`'s `LR::groups` holds and `RUN_COMMANDS` needs no row.
  `merge_guard.GOVERNED` and `walls.toml`'s `pipeline` already name `release`.
- The ledger entries the plans take (`D33-27` parts 1 to 4, `CL-R4`, `D33-18`, `D31-9` parts 4 and 5,
  `FC-2`, `GS-4`, `WC3-15`) are answered by the changes stated, except where the findings above
  narrow them: WG4-gates-6 for `FC-2`, and WG4-gates-9 for the release page of `D33-27`.
