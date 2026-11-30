# Unit plan: `hub-gates` (wave 5; cut from `hub-state` at the planning close of wave 4)

Packages G1, G2 and the hub parts of G5, G6a, G6b, G7, F5 and W9: the gates at a hub. This is
stage 2 of `hub-state.md` as the State group planned and reviewed it (`RS` =
`RESOLUTIONS-state.md`: P1, P9, P11), written as a plan of its own at the close (`ORDER.md` 9.1;
`ORDER.md` is `wave-4/ORDER.md`, which holds where `RS` differs). No design was added: the
texts are that plan's, with the corrections of the cross review (WC4-1, -4, -8, -9). Wave 5's
planners take it as their start, read it with `hub-run`'s plan and correct it for what wave 4
built. Base at planning: trunk `5f43473b`, the stack's top `5e0cf9a3`. **Everything it builds on
is a promise (P)** until its After units are on its base: `hub-state` (`HS` = `hub-state.md`),
`team-claims`, `release`, `flags-jobs`; of wave 3 `gate-release` (`../wave-3/ORDER.md` 6.1,
promise 2), `gate-sweep` (promise 6), `flags-plan` (FP-6), `wf-ingest` (its 1.3); the round
`fix-gate-release`. Paths as `../ORDER.md`; `VH`, `SH`, `GH` = `V/hub.py`, `S/hub.py`,
`G/hubgate.py`; `WT` = `S/worktrees.py`; `BL` = `G/baseline.py`; `GW`, `GR`, `GS` =
`G/gate_{wave,release,sweep}.py`; `TJ` = `G/treejob.py`; `RG4` = `RESOLUTIONS-gates.md`; `g::n`
is `test_<n>` of `U/test_hub_gates.py`.

## 1. Scope

**1.1 Built by this unit.** A member's site in every gate: the story gates' configuration,
worktree and baseline; a baseline per member repository; `--repo` in `env start`, `gate wave`,
`gate ingest`, `gate release` and `gate sweep`; `gate wave` and `gate sweep` over the run's
member, `gate ingest` and `gate release` over every member with one joined result; `feature
route` and `gate plan` at a hub; the schedule's wave parts; the flag checks of the plan once a
member; `ingest.js`'s prompts at a hub; `treejob.Scope.repo`. Every hub and `--repo` refusal the
gates still hold after `hub-state` becomes the behaviour.

**1.2 Already there** (once the After units are on the base). All of `HS`: the member list, the
view, the site, the worktrees, locks and surveys per member, `SH.baselined`. Each gate's
single-project measurement, and its refusal at a hub.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The `flags` check per repository (FJ-7) | `hub-run` (5) | At a hub with `[flags]` on each of the three gates fails "cannot measure: in a hub" (`X/test_flags_jobs__hub_gates.py`) |
| What a joined release answer must give `verify.js` (WV-7: the union of `required`; `needs`; one rotation's `holdout` and batches; `base`; a patch a member, or none) | `hub-run` (5) | The joined answer holds `metrics.repos` and none of those keys, on which `verify.js` ends `blocked`, M11 (`g::joined`; `wf-verify`'s v9) |
| `story deliver`, `vsdd release`, `story new-fix` at a hub; the two hub gates, `repos split`, `multi.js` | `hub-run` (5) | M8, as `HS` 1.3 has it |

**1.4 Ordinary use.** Through `bin/vsdd` on the hub of `U/hub_project.py`. No shell grammar
changes and no corpus entry is added.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `gate red`, `gate green` for a story of `api` | the member's commands, its worktree, its baseline `ingest.api` | `g::story` |
| 2 | `gate wave --wave W-01` under `survey wave --repo api`; then `web` | measured in `_integration/api/`; the part's record | `g::wave` |
| 3 | `gate ingest`; later `--repo web` | one run over every member, a baseline each; the later member alone | `g::ingest` |
| 4 | `gate release` under the hub-level `verify` run; `gate sweep` under `maintain --repo api` | every member, joined; the run's member | `g::release`, `g::sweep` |
| 5 | `feature route`, a `cross_repo` delta; `gate plan --story`; `checkpoint feature` | the route; H-REPO; held while a named repository has no story | `g::route`, `g::cross_hold` |
| 6 | `env start --subject S`; `--subject x --repo api` | the member's `commands.run` and tree | `g::env` |
| 7 | Every row of the base in a single project | unchanged | the landed gate tests; `U/test_story_ready.py` |
| 8 | Refused, first accepted: `--repo` in a single project, of no entry; a gate whose run has no repository and that was given none; a member not cloned; a member whose measurement raises | exit 2, or the gate's not-attempted; nothing written, never a pass | `g::refused`, `g::missing`, `g::joined` |

## 2. Files

About 10 KB shipped, of the 65 KB `hub-state` planned for both stages: `GH` and the hunks. No
file is shortened to fit a cap.

**New.** `GH`; `U/test_hub_gates.py` (`g`); `X/test_{gate_release,gate_sweep,flags_plan,
wf_ingest,flags_jobs}__hub_gates.py`. The five are direct tests and never skip: every provider
is on the base at the cut (`RS` P11).

**Story-path statements that change**; beyond them only additions. This unit is second in each
file, After the unit named (`ORDER.md` 1.1).

| File: statement | Change | Held by, unchanged |
|---|---|---|
| `G/gatelib.py::resolve_story`, `work_context_at`, `_base_cases`, `_baseline_prepare` | `spec["config"]` is the site's, with `spec["repo"]`; both `detached` calls and `_bl.load` pass `repo=spec["repo"]` | `U/test_gate_{red,green}.py`; `U/test_baseline_green.py` |
| `BL`: the six `closure_*(root, STANDING, name, "")` calls, `_baseline_safe_segment`, `load`, `_detached` (After `release`) | `*_unit(name)`: `ingest.<repo>` is workflow `ingest`, subject `<repo>`, split by `VH.split_subject`; `load(project, cycle, *, repo="")`; `_detached` passes the repo. `release`'s four statements stand as built (`NAMES`, the third row of `SOURCES`, `create`'s `if name != "release"`, `load`'s `_other_line` statement): the cycle record `_other_line` reads is the hub's own | `U/test_baseline_{record,compare}.py` |
| `G/env.py::_worktree_dir`, `_launch_locked`; `G/cmd_env.py` (After `flags-jobs`) | `--repo`; the tree and the configuration are the site's; the names passed on reach `flags-jobs`' `_flag_record` unchanged, and its statement after `record = _product_record(...)` stands | `U/test_env.py`, `U/test_cmd_env.py` |

**The integration worktree under the delivery lock** (`ORDER.md` 9.4). It has one home: the
context manager `gate-sweep` adds to `G/gatelib.py`, onto which the round `fix-gate-release`
moves `GW` and `GR`, and which `release`'s landing enters. This unit is cut After that round and
writes none of those lines again. Its hunk in the home is additions only: the keyword
`repo=""`, passed to the proof, to `set_integration` and to `integration_path`. Callers changed
to pass the site's name: the home's users in `GW`, `GR` and `GS`; `GR._review_patch`
(`wf-verify`'s H1, which calls `integration_path(root)`); `G/env.py::_worktree_dir`; `RD.land`
(`release`) is not changed: a release at a hub is `hub-run`'s. A gate the round has not moved
onto the home by the cut gets the keyword in its own lines, and the return names them.

**Extended, off the story path.** `GW`, `GR`, `GS`: the hub and `--repo` refusals become 3.1's
runs, statements other than `flags-jobs`' row lines, `wf-verify`'s H1 and the `_cut_findings`
of the round `fix-measured-verdicts`; `BL.load`'s three callers in `GW` pass `repo`. `TJ`:
`Scope` gains `repo: str = ""`, last. `G/gate_ingest.py`: one run over every member.
`G/feature_route.py::_measure` (After `team-claims`, below its `spec` claim): the two hub
refusals go, `cross_repo` names members. `G/gate_plan.py`: the row H-REPO.
`G/schedule.py::_wave_fixed` reads `SH.wave_parts`. `V/flags/plan_checks.py`: F-CHOICE, F-READY
and F-FILL once a member, over `site.git`. `WF/ingest.js`: 3.3.

**Landed tests edited, one case each,** the hub case (`grep -n hub`). On the stack:
`U/test_{gate_plan_route,gate_wave_cli,baseline_ingest}.py`;
`U/test_jobs_rest_cli.py::test_repo_refused` (`origin-refusals`' marker hunk in that file comes
first). Of the After units: `gate-release`'s `cli::usage`, `gate-sweep`'s `cli::usage` and
`cli::hub_refused`, `flags-plan`'s c7 and f5, `wf-ingest`'s `open::survey`, and the story-gate
half of `hub-state`'s `t::hub_refused`, which becomes `g::story`. In three files `flags-jobs`
is first (`RG4` Q4) and this unit takes its version: in
`U/test_gate_release_cli.py::test_usage` the block `dispatch.main([... "--repo", "hub",
"--json"])` with its two assertions, below `flags-jobs`' three lines; in
`U/test_gate_wave_cli.py`, `test_hub_refused` and what `test_usage_refusals` asserts of
`--repo`; in `U/test_gate_sweep_cli.py`, `cli::usage` and `cli::hub_refused`.

**Generated.** By `tools/build.py` after the edit of `WF/ingest.js`: its stamped region and the
row `ingest` of `H/workflow-scripts.toml`; `--check` clean. No schema is edited.

**Spec files.** `commands/{env-start,gate-red,gate-green}.md` (the view). Others' files: HS-1,
HS-2 (section 6).

**Not touched.** `S/` and `V/hub.py` (`hub-state`'s: called, never edited), `D/`,
`C/dispatch.py` (`--repo` is each command's own option), `V/flags/tree_checks.py`, the prelude,
`TW/harness.mjs`.

**Test support.** `hub-state`'s `U/hub_project.py` (a hub with `api` at `repos/api` and `web` at
`repos/web é`), on `story_ready.py`, `wave_project.py`, `baseline_project.py`,
`release_project.py` and `sweep_project.py`. The gate tests run with `[flags]` off (`RS` P9).
Markers come from `story_ready.write_caller` or `gate_project._write_caller` (`ORDER.md` 1.2).

## 3. Interfaces this unit provides

**3.1 Gates at a hub.** `GH.sites(root, run, *, repo="", every=False) -> [Site]`: `--repo`, else
the run's `repository`, else every member with a story in the cycle when `every`, else
`HubError("repo_needed")`. A story gate takes `SH.unit_site`. `gate wave`, `gate sweep`: the
run's member; `gate ingest`, `gate release`: `every`. For each site the gate's single
measurement runs with `site.git`, `site.config`, `repo=` and the names of `VH.unit_subject`.
`TJ.Scope.repo` is the member's name, `""` in a single project and at the hub level; in a
member's run `scope.root` stays the hub's root, and `scope.config` is the member's view, whose
`layout` reads `single`. `GH.joined(results, head) -> dict` is the one result: `passed` when
all are, `sha` `SH.head`, `metrics.repos`, failures prefixed `<repo>: `. `gate ingest` counts
its share a member. (P) `GR.standing(..., head=)` takes `SH.head`; the `verify` close reads it.
No `flags` row is made per member (4, the first promise).

**3.2 The plan at a hub.** `feature route`: `cross_repo` names members, else a failure; in a
single project M1. `gate plan`: the row `("H-REPO", ("both",), GH.plan_rows)`, last: each story
names an entry and, on a fast route, one of the delta's. `schedule._wave_fixed` reads
`SH.wave_parts`. (P) F-CHOICE, F-READY, F-FILL: once a member, over `site.git`.

**3.3 `ingest.js` at a hub** ((P) `wf-ingest`). Its prompts cite `<member path>/<file>` and ask
one `[[repo]]` table a member in `toolchain.toml`; nothing else of the script changes.

**Messages.** None new. `HS`'s M1, M4, M6 and M8 are `HubError`'s and `WorktreeError`'s own
texts, printed by the gate that met them. `repo_needed` from a gate is M3's form, which names
`survey <wf>`: its words for a gate are fixed when wave 5's planning corrects this plan, and
`g::refused` holds that the text names the command that was run and the members.

**Changed promises** (callers by `grep` at the cut). `BL.load(project, cycle, *, repo="")`: its
callers in `gatelib` and `GW` pass `repo`; `surveys.feature._baseline_record` is unchanged.
`TJ.Scope` has one more field, last, with a default. A gate at a hub answers `GH.joined`'s
object where it refused. `HS` 3.4's refusal of a gate caller with no `repo` ends here.

## 4. Interfaces this unit needs

**In the code at the base, once cut** (each opened then; a name that differs is named in the
return). `HS` 3.8's list: `SH.{site, unit_site, subject_config, scopes, head, wave_parts,
baselined}`, `VH.{view, unit_subject, split_subject, names, HubError}`, the `repo` keyword of
`WT`'s functions. `TJ.{Scope, Check}`; the jobs of `GW`, `GR`, `GS` and `G/gate_ingest.py`;
`gatelib`'s home; `BL.{load, create, read, NAMES}`; `gate_plan.PLAN_CHECKS` rows `(id, scopes,
fn(ctx))`; `G/feature_route.py::_measure`; `V/flags/plan_checks.py`; `WF/ingest.js`.

**Promises it is cut After, each with its direct test.**
- `flags-jobs` (`ORDER.md` 6.1, row 5; `RG4` Q1; `RS` P9), in these words: the `flags` row
  tests `getattr(scope, "repo", "")` before it loads the root's own file,
  `<scope.root>/.factory/factory.toml`, never `scope.config`, and at a hub fails "cannot
  measure: in a hub". This unit makes no `flags` row per member, sets `Scope.repo` to the
  member's name in each per-member run of `gate wave`, `gate release` and `gate sweep`, and
  keeps `scope.root` the hub's root. `X/test_flags_jobs__hub_gates.py`: at a hub with `[flags]`
  on, each of the three gates, run through `GH.sites`, fails with that failure and none passes.
- `release`: first in `BL` (2). `flags-jobs`: first in `G/env.py::_launch_locked` and in the
  three test files of `RG4` Q4.
- `gate-release`: `X/test_gate_release__hub_gates.py`: `gate release` once at the hub, every
  member, joined; `standing` at `SH.head`. `gate-sweep`: `X/test_gate_sweep__hub_gates.py`: the
  sweep over the run's member. `flags-plan` (FP-6): `X/test_flags_plan__hub_gates.py`: the three
  flag checks once a member. `wf-ingest`: `X/test_wf_ingest__hub_gates.py`: 3.3.
- `wf-verify`: its H1 in `GR` (`_review_patch`), which this unit changes in one argument (2).
- `ORDER.md` 1.2's four rules hold this unit.

**To later units.** `hub-run` (5): `GH.sites`, `GH.joined`, `Scope.repo`; it takes FJ-7 and
WV-7. `proof-drivers` (6): the hub through every gate.

**One home for each fact.** New shared names: `GH.{sites, joined, plan_rows}`,
`TJ.Scope.repo`. Read, never retyped: `BL.NAMES`, `locks.lock_scope`, D1's name through
`VH.unit_subject`, the members through `VH.names`.

**Facts about tools.** `HS`'s F1 and F2 (`ORDER.md` 9.1): a member's worktree under the hub; a
member's commit is an invalid reference in the hub's own repository.

## 5. Design decisions

- **D1** (`HS` D4). `W-NN.<repo>` is the subject of a wave's part, so its closure, evidence,
  verdict and tree need no second key. A baseline is `ingest.<repo>`.
- **D2** (`HS` D7). A hub-level unit's commit is `SH.head`: it changes when any member's head
  does.
- **D3.** A member's measurement is the single-project gate given the member's view, so every
  row of every gate acts as in a single project. What joins is one function, `GH.joined`.
- **D4.** No `flags` row per member: the per-repository form is FJ-7's, and until it is built a
  hub with flags on passes none of the three gates, loudly (`RS` P9).

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A member missing or no repository, in a gate or `env start` | M4 with the cause: exit 1, no lock kept | `g::missing` |
| git fails in a member | the gate's not-attempted; `WorktreeError("git")` | `g::missing` |
| One member's measurement raises; no member has a story in the cycle | `joined`: `ok` false, the member named; not attempted: never a pass | `g::joined` |
| `--repo` of no entry, or in a single project; no `--repo` and no repository in the run | exit 2: M6, M1, `repo_needed` | `g::refused` |
| A delta whose `cross_repo` names no entry; a story naming no entry | a failure of the route; H-REPO | `g::route` |

No broad `except` is added.

**5.2 Kill points and shared state.** The unit adds no write of its own: each member's
measurement makes the single-project gate's writes, under the names of `VH.unit_subject`.
`gate ingest` and `gate release` measure the members one after another, in `GH.sites`' order;
a kill between two leaves the earlier members' records, and the same command again answers for
each member as the single-project command does when it is run again (`g::ingest`).

**5.3 Destructive actions.** `set_integration` (a forced checkout and `clean -fd`) on a
member's integration worktree, only through the home of section 2 with `repo`: `gate-wave`'s
proof that the worktree is the tool's, and `WT._git_root`'s (`HS` 5.3) that its main checkout
is the member's directory. `g::proofs`: a stranger repository's worktree at that path is
`occupied`, untouched.

**5.4 Text the unit reads but does not control.** All closed, and none new: a `--repo` value is
`VH.NAME_RE` and an entry (`HS` 5.4); a delta's `cross_repo` names and a story's `repo` are
compared for equality with an entry.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3REQ-05` (`hub-state` holds it in wave 4's triage and records its own parts; this unit in wave 5's) | 2 a baseline a member, read by its stories' gates (`g::story`); the gate halves of 1 and 5 (`gate ingest` over every member, a later member by `--repo`: `g::ingest`) and of 7 (`gate release` once at the hub, every member, joined: `X/test_gate_release__hub_gates.py`) | `left-for-builder`: "Built here: 2 and the gate halves of 1, 5, 7; remainder for `hub-run`: WV-7's keys; G7, W9, W12: HS-1 to HS-3; E4: 9" |

Written here: HS-1 (G7) `records/baseline.md`, `commands/gate-ingest.md`: a baseline a member,
`ingest.<repo>`; one run over every member. HS-2 (W9) `workflows/ingest.md`: 3.3. FJ-7 and WV-7
are entries of `flags-jobs` and `wf-verify`, both for `hub-run`.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `g::story` | Row 1: a story of `api` runs the member's commands in its worktree and reads `ingest.api`, a story of `web` its own; nothing of the top level | Load the top-level configuration |
| `g::wave`, `::sweep`, `::scope` | Rows 2, 4: the run's member, its tree, the names of `VH.unit_subject`; in each per-member run `Scope.repo` is the member's name and `Scope.root` the hub's root; in a single project `Scope.repo` is `""` | The root as `site.git`; no `repo` on the scope |
| `g::ingest` | Row 3; `SH.baselined` true for each member after; 5.2 | Measure one member |
| `g::release`, `::joined` | Row 4; 3.1's joined result by hand: all passed; one failed; one raising; no member with a story; `metrics.repos`, and none of WV-7's keys | Pass when one member fails |
| `g::route`, `::cross_hold` | Row 5 through the real `feature route --delta-file` and `gate plan --story`; H-REPO by hand: a story naming no entry; on a fast route one naming an entry outside the delta's; `hub-state`'s hold through the real route | Accept a repository that is no entry |
| `g::env` | Row 6 | The hub's `commands.run` |
| `g::missing`, `::refused`, `::proofs` | 5.1; row 8, each beside its accepted twin; 5.3 | Reset a worktree of another repository |
| The five direct tests | 4's promises; FP-6; 3.3 | Measure one member; pass the `flags` row |

The environment is the template's and `../wave-3/ORDER.md` 6.4.

## 8. Order of work, and what the builder returns

Before the start: the After units of the header on the base, `fix-gate-release` among them; this
plan corrected for what each built (wave 5's planning does it first, the cut again). Order:
`TJ.Scope.repo` and `GH` (`g::scope`, `::joined`); the story gates, `BL` and `gatelib`
(`g::story`); `GW`, `GS`, `GR` through the home (`g::wave`, `::sweep`, `::release`); `gate
ingest` (`g::ingest`); `G/env.py` (`g::env`); the route, the plan gate and the schedule
(`g::route`, `::cross_hold`); the flag checks and `ingest.js`, `tools/build.py`; the five direct
tests; the spec files and `python3 -B rewrite/tools/spec_lint.py`. While working: `g`, the
direct tests and the test files of section 2; once, the whole suite and `tools/check.py
static`. The unit changes story-path code: the real story run is made from the worktree before
it lands. Return: the template's seven items; every landed test edited; each hunk of a (P) file
with the statement as built.

**Open questions.** None for the user; no probe. For wave 5's planning: whether `hub-run` or
this unit builds FJ-7 and WV-7's keys, both of which change files this unit edits first.
