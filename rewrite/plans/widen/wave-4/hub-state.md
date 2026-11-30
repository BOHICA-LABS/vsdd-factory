# Unit plan: `hub-state` (wave 4)

Packages S1, S2a, S3, G1, G2, their hub parts: `SP/workflows/multi.md` (the
model), `topics/multi-repo-state.md`, `config/repo.md`. Base: trunk
`5f43473b`; the stack's top (`plan-base`, `5e0cf9a3`) is **read as code** for all that is cited
unmarked. **Promises (P)**, corrected at the cut: `survey-build` (`SB` = `../wave-3/survey-build.md`
3.1 to 3.5), `survey-upkeep` (`create_spike`), `team-sync` (its hunks in `WT`, `S/mount.py`),
`rules-bash` (`R/merge_guard.py`), `spike-walled` (`S/spikes.py`), `gate-release` (`GR`;
`../wave-3/ORDER.md` 6.1, promise 2), `gate-sweep` (`GS`; promise 6), `flags-plan` (FP-6),
`wf-ingest` (its 1.3). `RS` = `RESOLUTIONS-state.md`, section 2 (normative). Paths as
`../ORDER.md`; `VH` = `V/hub.py`, `SH` = `S/hub.py`, `GH` = `G/hubgate.py`, `FR` = `S/surveys`,
`WT` = `S/worktrees.py`, `BL` = `G/baseline.py`; a test `x::n` is `test_<n>` of the file `x`
names in section 2.

## 1. Scope

**1.1 Built by this unit.** The layout `hub`: `vsdd init --hub`;
one home for the member list, a member's view of the configuration and the site of a unit; a
worktree, a lock scope, a closure name and a baseline per member repository; `--repo` in every
survey, the `multi` survey and checkpoint; the route, `status` (with the clone repair) and `doctor`
at a hub; and every hub refusal built so far turned into the behaviour (3.8, 3.9).

**1.2 Already there.** The loader of `[[repo]]` with its five override tables (F4); the run
record's `repository`; the story unit's `repo`; `locks.lock_scope(project, repository="", *,
branch="")`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `story deliver`, `vsdd release`, `story new-fix` at a hub | `hub-run` (5): each takes `SH.unit_site`; `new-fix` writes the run's `repository` as the story's `repo` (HS-6) | `WT` with no `repo` raises `WorktreeError("hub")`, M8: `refused`, no ref moved (`g::deliver_refused`); a story with no `repo`: M2 (`f::refused`) |
| `repos scan` and `split`, the two hub gates, `multi.js`, the due stages; the hunk in `setup` (SC-3) | `hub-run` (5) | `SH.DUE` is empty: row 3 never answers (`r::row3`); `init --hub` is typed as D1 gives it |
| A quick spike's worktree is the hub repository's: no member code | A limit: HS-4 | It reads `repos/<name>/` by path |

**1.4 Ordinary use.** No shell grammar changes: the corpus passes as at the base and gains
`hub-state-1` to `-3` (rows 1, 5 and `git -C repos/api status --short`). Every row through
`bin/vsdd` or the hook runner.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `init --hub --member api=repos/api --member "web=repos/web é"`, a fresh repository | layout `hub`, two entries, the exclude lines | `i::init` |
| 2 | The same on a ready project | nothing written; `hub.block` | `i::ready` |
| 3 | `status`, a member not cloned; `status --fix`; `doctor` | the problem; the clone; `delivery.hub.<name>` | `s::missing`, `::fix`, `::doctor` |
| 4 | `survey story --subject S` (`repo: api`); `gate red`, `gate green` | a worktree of `api`; scope `api:<branch>`; its commands, its baseline | `f::story`; `g::story` |
| 5 | `survey wave --repo api`, `gate wave`, `checkpoint wave`; then `web` | subject `W-01.api`; the wave closed when both parts are | `f::wave`, `g::wave` |
| 6 | `wave --repo api` and `wave --repo web` at once; `survey plan` beside them | two locks; `plan` refused with the holder | `l::scopes` |
| 7 | `survey ingest`, `gate ingest`; later `--repo web` | every member; `ingest.<repo>`; the amendment | `g::ingest` |
| 8 | `survey multi`, `checkpoint multi` | 3.6 | `f::multi` |
| 9 | `survey verify`, `gate release`; `survey maintain --repo api`, `gate sweep` | 3.8 | the cross tests |
| 10 | `status`: `next` | `wave` with `args.repo` | `r::rows` |
| 11 | `feature route`, a `cross_repo` delta; `gate plan --story`; `checkpoint feature` | the route; H-REPO; held while a named repository has no story | `g::route`, `g::cross_hold` |
| 12 | `env start --subject S`; `--subject x --repo api` | the member's `commands.run` and tree | `g::env` |
| 13 | A named spike under a run with a repository; `cycle close`; an approved toolchain | 3.9 | `k::spike`, `::cycle`, `::toolchain` |
| 14 | An edit in a member's story worktree; `git merge` there; the member's `commands.test` | the member's `[paths]` class it; passes; approved | `h::classes`, `::guard`, `::command` |
| 15 | Every row of the base in a single project | unchanged | `U/test_story_ready.py`, `TH/test_ordinary_commands.py` |
| 16 | Refused, first accepted: `--repo` in a single project, of no entry, absent for `wave`, given to `verify`; a story with no or an unknown `repo`; a member not cloned; a `--member` that 3.3 refuses; `--hub` on a team clone; `git merge` on a member's guarded branch | exit 2 or 1, M1 to M10, nothing written | `f::refused`, `i::refused`, `h::guard` |

## 2. Files

About 65 KB shipped: seven modules (51 KB) and hunks (12 KB).

**New.** `VH`, `SH`, `GH`, `S/status_hub.py`, `V/doctor/checks_hub.py`, `FR/multi.py`,
`FR/row_hub.py`; `U/hub_project.py`; `U/test_hub_state_{view,init,trees,locks,frames,route,status,
gates,misc}.py` (`v`, `i`, `t`, `l`, `f`, `r`, `s`, `g`, `k`), `TH/test_hub_state_rules.py` (`h`);
`X/test_{gate_release,gate_sweep,flags_plan,wf_ingest,flags_jobs}__hub_state.py`.

**Story-path statements that change**; beyond them only additions. Where a unit of this wave
changes the same file, this unit is second, After it (`RS` P1); files by stage: `RS` P11.

| File: statement | Change | Held by, unchanged |
|---|---|---|
| `WT.create_story`, `remove_story`, `set_integration`, `detached`, `integration_path`, `unit_tree`; (P) `create_spike` | Each gains `repo=""` and, once its path is computed, `root = _git_root(root, repo, path)`; `remove_story` reads `_config` at the hub's root first; `unit_tree` of `W-NN.<repo>` is `_integration/<repo>/`, of a hub-level unit the root | `U/test_worktrees.py`; `TH/test_step_results.py` |
| `S/admission.py::admit`, `require_story`, `_wave_closed` | Below `team-claims`' `admit_claim` line: `site = SH.unit_site(root, "story", story)`; `_config(root)` becomes `site.config`; `branch_exists` and (P) `target_of` take `site.git`; `create_story(..., repo=site.name)`; `_wave_closed` is `SH.wave_closed` | `U/test_admission.py`; `U/test_story_ready.py` |
| `S/preconditions.py::_commands` | Its `load` becomes `SH.subject_config(root, subject)`; `ROWS` gains `layout_hub` | `U/test_preconditions.py` |
| `FR/steps.py::survey_usage`, `survey_begin` (P: as `SB` leaves them, with any hub refusal left in `S/survey.py`) | The hub `Refuse` goes; `scope=` is `ctx.scopes[0]`; `run_begin` and `run_open` get `repository=ctx.site.name`; `FR.Ctx` gains `site`, `scopes`, `site_fault` | `U/test_survey_plan_frame.py`; `U/test_story_ready.py` |
| `S/route.py::next_step` | The keyword `_hub=True`; `if layout == "hub": return _guard()` becomes `if layout == "hub" and _hub: return SH.route(root, config, lambda: next_step(root, _hub=False))` | `U/test_route.py` but its hub case |
| `G/gatelib.py::resolve_story`, `work_context_at`, `_base_cases`, `_baseline_prepare` | `spec["config"]` is the site's, with `spec["repo"]`; both `detached` calls and `_bl.load` pass `repo=spec["repo"]` | `U/test_gate_{red,green}.py`; `U/test_baseline_green.py` |
| `BL`: the six `closure_*(root, STANDING, name, "")` calls, `_baseline_safe_segment`, `load`, `_detached` | `*_unit(name)`: `ingest.<repo>` is workflow `ingest`, subject `<repo>`; `load(project, cycle, *, repo="")`; `_detached` passes the repo. `SOURCES` is `release`'s | `U/test_baseline_{record,compare}.py` |
| `G/env.py::_worktree_dir`, `_launch_locked`; `G/cmd_env.py` | `--repo`; the tree and the configuration are the site's | `U/test_env.py`, `U/test_cmd_env.py` |
| `V/project.py::path_class` | A branch: at a hub the globs are `VH.view(config, VH.repo_of_tree(...))`'s | `U/test_project_paths.py` |
| `H/fingerprint.py` | `"repo"` moves from `NOT_FINGERPRINTED` to `SECTIONS` | `TH/test_hook_core_fingerprint.py` but `test_tf_examples` |
| `R/merge_guard.py::_branch_names`, `_unreadable_place` (P) | At a hub the names are the top level's and every entry's; the `hub_not_built` branch goes | `TH/test_merge_guard.py::test_case_table` |

**Extended, off the story path** (`RS` 3; see 3.5 to 3.9).
`S/locks.py` (`lock_join`), `S/cmd_init.py`, `S/status_report.py` and `V/doctor/table.py` (a row
each; `_waves`), `S/status_checks.py` (`_check_hub` and its id go), `S/status_fix.py`,
`V/doctor/checks_delivery.py::branches`, `G/{gate_wave,treejob,gate_ingest,feature_route,gate_plan,
schedule}.py`, `S/{spikes,cmd_cycle,toolchain,mount}.py`, `FR/ingest.py`, `R/auto_allow.py`. (P)
`FR/{wave,verify,maintain,units}.py`, `GR`, `GS`, `V/flags/plan_checks.py`, `WF/ingest.js`. The
corpus.

**Landed tests edited, one case each:** the hub case, found by `grep -n hub`, of each test file
`RS` 3 lists for this unit (fifteen on the stack, six of (P) units).

**Generated.** None; no schema is edited.

**Spec files.** `commands/init.md` (D1, `hub`), `config/repo.md` (D2, D3, the name),
`commands/{survey,checkpoint}.md` and `tables/preconditions.toml` (3.6; `origin-refusals`'
OR-2), `topics/state-api.md` (its OR-3; 3.5), `tables/routes.toml` (3.7),
`topics/worktrees.md` (3.4), `records/closure.md` (D4), `records/cycle.md` (CL-R1),
`commands/{env-start,gate-red,gate-green}.md` (the view). Others' files: HS-1 to HS-7.

**Not touched.** `D/`, `C/dispatch.py` (`--repo` is each command's own option), `V/config.py`, the
prelude. No other unit takes a hunk in `S/survey.py`.

**Test support.** `U/hub_project.py` on `U/_repo.py`, `story_ready.py`, `wave_project.py`,
`baseline_project.py`: a hub with `api` at `repos/api` and `web` at `repos/web é`, each a clone of
a bare remote. Markers come from `story_ready.write_caller` or `U/caller_markers.py` (`RS` P5).

## 3. Interfaces this unit provides

**3.1 `VH`** (no git, no record). `NAME_RE = [a-z0-9][a-z0-9-]{0,39}`; `OVERRIDES` (the five);
`is_hub`, `names(config) -> tuple`; `member_dir(root, entry) -> Path`; `view(config, name) ->
Config`: D2, with `layout` `single` and no entry, so code given a view acts as in a single project;
`repo_of_tree(root, config, tree) -> str` (`""`: the hub's own); `unit_subject(subject, repo)`,
`split_subject(subject)`; `HubError(code, message)`, parent `Exception`, `code` in `CODES =
(not_hub, repo_needed, unknown_repo, bad_name, bad_path, member_missing, not_a_repository,
story_repo)`.

**3.2 `SH`.** `Site(name, root, git, config, branch)`. One builder, `site(root, repo="", *,
config=None) -> Site`:

| Call | Result |
|---|---|
| No `repo`, single or hub | `Site("", root, root, config, <integration>)`: the hub level |
| Single, `repo` | `HubError("not_hub")`, M1 |
| A hub, a member that is cloned | `Site(name, root, <dir>, view, <the view's integration>)` |
| A name outside `NAME_RE`; no entry; a path outside the root or under `.factory`, `.worktrees`, `.git`; no directory; no `.git` directory | `bad_name` M5; `unknown_repo` M6; `bad_path`; `member_missing` M4; `not_a_repository` |

`unit_site(root, workflow, subject)`: a story's `repo` (`story_repo`, M2), a `W-NN.<repo>`, else
the hub level; `subject_config(root, subject)` is its view. `scopes(root, site, *, branch="") ->
tuple` (D5). `head(sites) -> str`: SHA-1 hex of the sorted lines `<name> <head>`. `wave_parts(root,
cycle, wave) -> [(repo, closure | None)]`; `wave_closed`: every member with a story in the wave has
its part closed (none: closed). `members(root, config) -> [{name, path, url, state}]`, `state` in
`present`, `missing`, `not_a_repository`, `bad`. Only `HubError` and `ConfigError` leave these;
`ArtifactError` too from `unit_site`.

**3.3 `vsdd init [--hub [--member [<name>=]<path>]...]`.** Every reply carries `hub`.

| Path | Exit | `hub` |
|---|---|---|
| No `--hub` | as built | `{}` |
| `--hub`, the file is created | 0 | `{members: [{name, path, url, detected}], written: true, block: ""}`; each entry holds what `detect_and_render(<its directory>)` detected of `branches`, `commands`, `paths`, `delivery`; the exclude lines |
| `--hub`, a file is there | 0 | `written: false`, `block`: the text to paste; nothing written |
| `--member` with no `--hub`; a name M5, twice; a path outside the root, no `.git` directory; no remote M7; a file there with `team.enabled` true, M10 | 2 | `Refuse`; nothing written |

**3.4 `WT._git_root(root, repo, path=None)`**: the main checkout of an existing linked worktree at
`path`, which must be the root or a member's directory (else `occupied`); else the member's
directory; else the root in a single project and `WorktreeError("hub")` (M8) at a hub. `CODES` gains
`hub`. Changed promises (`grep`): callers with no `repo` (`D/deliver.py` 270, 292; `D/pr.py` 916)
are refused at a hub (1.3); `BL.load`'s three callers in `gate_wave.py` pass `repo`.

**3.5 `locks.lock_join(project, run, scopes, *, now=None) -> dict`**, under `lock.flock`: `{ok: true,
taken, ended}` or `{ok: false, holder, stale_at}` with nothing written; `StoreRefused("not_holder")`
when `run` holds no entry. Per scope: free, or its run ended, taken; this run's, kept; stale, taken
over and its run ended; live and another's, refused. All are judged before one is written.

**3.6 Surveys and checkpoints at a hub** (`FR/row_hub.py`: rows after `usage`, `marker`, `begin`,
`answer`, and a checkpoint row after `assess`; `RS` P3). After `usage`, `hub_usage` only refuses
arguments (M1, M3, M5, M6, M9: `Refuse`) and sets `ctx.site` and `ctx.scopes`, or keeps the fault
as `ctx.site_fault`; after `marker`, so behind `shipped_script`, `hub_site` makes that fault a
`Stop`, exit 1 (M2, M4).

| Frame | `--repo` | Subject | Scopes | `project_dir`, `head` |
|---|---|---|---|---|
| `story` | the story's; one given must equal it | the story | the member's | the member's directory; its target head |
| `wave`, `maintain` | required (M3) | `W-NN.<repo>`; `""` | the member's | the same |
| `ingest`, `multi`, `spike` | optional | as built | all (D5), or the member's; none for `spike` | the root; `SH.head` |
| the others | refused (M9) | as built | all, where the frame locks | the root; `SH.head` for `verify`, `release` |

`config.frame` gains `repo` and, at the hub level, `repos`. Units are those whose `repo` is the
run's ((P) `FR/units.py::cycle_units`). `ingest`: the inventory rows are `<member path>/<dir>`;
`--repo <r>` is for a member with no baseline, and with the specification approved the run holds the
amendment; (P) `WF/ingest.js`: its prompts cite `<member path>/<file>` and ask one `[[repo]]`
table a member in `toolchain.toml`. `multi`: the precondition `layout_hub`;
`config.frame = {repos: [{name, state, stories, delivered, part}], order, due}`; its checkpoint
closes no unit and returns `next`. A `feature` close is held ((P) `ctx.hold`) while a repository of
the delta's `cross_repo` has no admitted story.

**3.7 The route at a hub.** `SH.route`: a row of `DUE` that holds gives `multi` with `args.stage`;
else the walk as in a single project, then: a `wave` answer gains `args.repo`, the first member in
file order whose part of the open wave is not closed; with no cycle open and the answer `done` or
the brief line, a member with no baseline gives `ingest` (with `args.repo` once another has one).

**3.8 Gates at a hub.** `GH.sites(root, run, *, repo="", every=False) -> [Site]`: `--repo`, else the
run's `repository`, else every member with a story in the cycle when `every`, else `repo_needed`. A
story gate takes `unit_site`. `gate wave`, `gate sweep`: the run's member; `gate ingest`, `gate
release`: `every`. For each site the gate's single measurement runs with `site.git`, `site.config`,
`repo=` and the names of `VH.unit_subject`; `treejob.Scope` gains `repo: str = ""`, the member's
name. `GH.joined(results, head) -> dict` is the one result:
`passed` when all are, `sha` `SH.head`, `metrics.repos`, failures prefixed `<repo>: `. `gate ingest`
counts its share a member. (P) `GR.standing(..., head=)` takes `SH.head`; `verify` closes on it.
`flags-jobs`' row is not made per member: `RS` P9.

**3.9 What each other refusal becomes.** `toolchain`: a `[[repo]]` table of `toolchain.toml`
(`name`, `commands`, `paths`) fills that entry's unset keys, measured as the top level is. `cycle
close`: as in a single project. `spike open --name`: the member of the asking run's `repository`;
none: `repo_needed`. `feature route`: `cross_repo` names members, else a failure; in a single
project M1. `gate plan`: the row `("H-REPO", ("both",), GH.plan_rows)`, last: each story names an
entry and, on a fast route, one of the delta's. `status`: `Section("hub",
"vsdd.state.status_hub")`: the key `hub`, `{members: [{name, path, state}], members_more}` under
1,500 bytes (`RS` P7), the problem `hub_member` for a member not
`present`, `Repair("hub_members", ...)`; `_waves` and `_wave_fixed` read `SH.wave_parts`. `doctor`:
`Check("delivery.hub", "delivery", "vsdd.doctor.checks_hub:members", needs="config")`:
`delivery.hub.<name>`, and `checks_delivery.branches` over the member's view as
`delivery.hub.<name>.<role>`; `delivery.branches.hub` reads `skipped`, naming `delivery.hub`.
`auto-allow`: the entries'
`commands` join the configured ones. (P) F-CHOICE, F-READY, F-FILL: once a member, over `site.git`.

**Messages** (`f::remedies`, `i::remedies` run each remedy as typed). M1 `--repo <x>: this project
is not a hub`. M2 `story <s> names no member: set repo = <a | b> in its frontmatter`. M3 `survey
<wf> at a hub needs --repo <name> (members: a, b)`. M4 `member <n> is not cloned at <path>: run
vsdd status --fix`. M5 `<x> is not a member name (a-z, 0-9, -): --member <name>=<path>`. M6 `--repo
<x> is no [[repo]] entry`. M7 `member <n> has no remote: git -C <path> remote add
origin <url>, then run init again`. M8 `delivery at a hub is not built in this release`. M9
`survey <wf> runs once at the hub: run it without --repo`. M10 `--hub: team use is on in this
clone: vsdd config set team.enabled false in your own terminal, then run init again`.

## 4. Interfaces this unit needs

**In the code at the base** (each opened): what section 2's table names;
`project.{find_project_root, main_checkout, containing_worktree}`; `gitrun.git(cwd, *args,
check=True, timeout=60)`, `GitError.returncode`; `locks.{run_begin(**run_fields), lock_entries,
lock_is_stale, lock_release(run=)}`; `runs.run_open(repository=)`; `artifacts.load_artifact(...)
.frontmatter`; `FR.{Frame, Row, Ctx, Stop}`; `preconditions.ROWS`; `detection.detect_and_render`;
`status_report.Section`, `status_fix.Repair`; `doctor.table.{Check, Line, Env}`;
`gate_plan.PLAN_CHECKS` rows `(id, scopes, fn(ctx))`.

**Seams** (the After units and those met by a cross test, each planned against its plan: `RS`
P1). One test each through the real code of `survey-upkeep`,
`team-sync`, `rules-bash` and `spike-walled`: `t::spike_tree`, `k::state_remotes`, `h::guard`,
`k::spike`. P5's rules hold this unit: no module-level import of `vsdd.rules`; an option does
nothing at parse time. The `wf-*` scripts pass `repo` as `--repo` and read `subject` and
`project_dir`.

**One home for each fact.** New shared names: `VH` and `SH` whole, `GH.{sites, joined}`,
`locks.lock_join`. Read, never retyped: `locks.lock_scope`, `WT.branch_name`, `baseline.NAMES`;
`v::overrides_tie` holds `VH.OVERRIDES` to the loader.

**Facts about tools** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`). F1: `git -C repos/api
worktree add <hub>/.worktrees/S-1.01 story/S-1.01` exits 0; its `.git` reads `gitdir:
<hub>/repos/api/.git/worktrees/S-1.01`; the hub's `git status --porcelain`, with both paths in its
`.git/info/exclude`, prints nothing. F2: `git -C <hub> worktree
add --detach <p> <a member's commit>`: `fatal: invalid reference`. F3:
`find_project_root` of a path in the member and in its worktrees is the hub;
`main_checkout(.worktrees/S-1.01)` is `repos/api`. F4:
`[repo.branches] integration = "trunk"` loads with `release` `main`, the default. F5: `git show-ref
--verify --quiet <ref>` exits 0 held, 1 absent, 128 with `[core]\n\teditor\n` in `.git/config`.

## 5. Design decisions

- **D1** (SC-3). `--hub` takes `--member [<name>=]<path>`, repeated: a directory at or under the
  root with a `.git` directory. The name defaults to the base name; the url is that of the remote
  the member's branch tracks, else of its one remote. No member: a hub with no entry.
- **D2.** An override table replaces its section whole for that member (F4).
- **D3.** A hub that is itself a code repository lists itself, `path = "."`; a story always names
  an entry.
- **D4.** `W-NN.<repo>` is the subject of a wave's part, so its closure, evidence, verdict and
  tree need no second key. A baseline is `ingest.<repo>`.
- **D5.** A run of one member takes that member's scope (`<name>:<its branch>`); a hub-level run
  takes the hub's own and every member's, so two members build at once and nothing runs beside a
  hub-level run. A child's scope is always one its parent holds.
- **D6.** `merge-guard` guards the union of the names: a superset, never a miss.
- **D7.** A hub-level unit's commit is `SH.head`: it changes when any member's head does.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `factory.toml` invalid | the caller's row as built; `status`: its problem | `f::corrupt` |
| A member's path `../x`, absolute, a symlink out; a name `A b`, `é`, `*`, 41 characters | `bad_path`; `bad_name`: exit 2 or 1, nothing written | `v::examples` |
| A member missing or no repository, in a survey, a gate, `env start`; a story file unreadable, `repo` no string | M4, M2 with the cause: exit 1, no lock kept | `f::refused`, `g::missing` |
| git fails in a member | the gate's not-attempted; `WorktreeError("git")` | `g::missing` |
| One member's measurement raises; no member has a story in the cycle | `joined`: `ok` false, the member named; not attempted: never a pass | `g::joined` |
| A clone past its time; a url git refuses | `kept`, the cause; nothing deleted | `s::fix` |
| `state_remotes`: git exits other than 0 or 1 | `GitError`; `init` exits 2 with git's line | `k::state_remotes` |

No broad `except` is added.

**5.2 Kill points and shared state.**

| Operation | Writes, in order | A kill after n | The next run |
|---|---|---|---|
| `init --hub` | 1 the branch with the file (one commit), 2 mount, 3 exclude lines | 1, 2: as built. 3: none | `ready`: the lines are ensured on every run |
| `run_begin`, `lock_join` | 1 the first scope, 2 the others (one write) | 1: one scope held | the same survey re-enters and joins; a holder met there refuses it, and the run is released |
| A clone | 1 `git clone`, 2 the exclude line | 1: a partial directory | `not_a_repository`: the problem names the directory to remove; never deleted |

**5.3 Destructive actions.** A worktree is removed or reset only in `_git_root`: its main checkout
must be the root or a member's directory (`t::proofs`: a stranger repository's worktree at that
path is `occupied`, untouched). A clone writes only where nothing or an empty directory is, inside
the root (`s::proofs`). `.git/info/exclude` gains lines and loses none (`i::exclude`).

**5.4 Text the unit reads but does not control.** All closed. A `--member` value and an entry's
`name` and `path`: `NAME_RE`; a relative path with no `..` that stays in the root. A story's `repo`:
equality with an entry. A member's remote url: copied, later one argv word after `--`. Shell text:
the grammars of `merge-guard` and `auto-allow` are theirs, unchanged; the one grant, `auto-allow`'s
configured command, gains the entries' strings alone (`h::command`, with a twin no entry holds).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3REQ-05` | 1 one `ingest` run over every member, 4 one `spec` decision, 5 a later member by `--repo` under the amendment (`g::ingest`); 2 a baseline a member, read by its stories' gates (`g::story`); 3 `toolchain.toml` per member (`k::toolchain`); 6 the route's row (`r::rows`); 7 `verify` once at the hub (`X/test_gate_release__hub_state.py`); 8 spec text: `tables/routes.toml` here, the rest HS-1 to HS-3; 9 E4's run 4 | `left-for-builder`: "Built here: 1 to 7, 8 for `routes.toml`; remainder for G7, W9, W12: HS-1 to HS-3; E4: 9" |
| `fix-team-core-C1-3` | `state_remotes` reads the exit of `show-ref --verify --quiet` (F5) | `fixed` (`k::state_remotes`) |
| `CL-R1` (`wf-feature` holds it) | `records/cycle.md`: "`vsdd feature route` writes `route` only in the run that opened the cycle; an amendment run leaves it" | This unit's outcome file: "Built here: that sentence" |
| `D36-8`, `D36-10` (`origin-refusals`) | Its OR-2, OR-3: the spec files of 2 | This unit's outcome file |

Written here: HS-1 (G7) `records/baseline.md`, `commands/gate-ingest.md`. HS-2
(W9) `workflows/ingest.md`. HS-3 (W12) `topics/multi-repo*.md`: D2, D3, D5. HS-4 (S6) the quick
spike. HS-5 (H5, H6, H1) `rules/{merge-guard,auto-allow}.md`, `records/config-fingerprint.md`.
HS-6 (G4a) `D/` (1.3). HS-7 (T1) `commands/doctor.md`: 3.9's ids.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `v::view`, `::examples`, `::overrides_tie`, `::tree` | 3.1; D2 by hand (no table; one; a key left out); names at 40 and 41; paths; `repo_of_tree` | Merge key by key; accept `..` |
| `i::init`, `::ready`, `::refused`, `::remedies`, `::exclude`, `::keys` | Rows 1, 2, 16; 3.3 on every path; M5, M7, M10 | Write on `ready`; drop a person's exclude line |
| `t::story`, `::proofs`, `::spike_tree`, `::hub_refused` | 3.4: the branch and worktree are the member's (F1); 5.3; M8, at stage 1 from the story gates too (`RS` P11) | Run git at the root |
| `l::scopes`, `::join`, `::kill` | Row 6; 3.5's states, none, one, all; 5.2 | Write before judging all; take only the hub's scope |
| `f::story`, `::wave`, `::multi`, `::refused`, `::remedies`, `::corrupt`, `::paths` | Rows 4, 5, 8, 11, 16; 3.6 on every path against the schemas; `order`: none, a to b, a cycle; `RS` P3's cases | Admit the other member's stories; no suffix; stop in `hub_usage` |
| `r::rows`, `::row3`, `::single` | 3.7 by hand: no part; one closed; both; no baseline for one, for all; a stand-in in `DUE` by `monkeypatch` | Name a closed part |
| `s::missing`, `::fix`, `::proofs`, `::doctor` | Row 3; M4's remedy; 5.1 | Clone over a directory |
| `g::story`, `::wave`, `::ingest`, `::joined`, `::route`, `::cross_hold`, `::env`, `::missing`, `::deliver_refused` | Rows 4, 5, 7, 11, 12; 3.8; 1.3 | Load the top-level configuration; pass when one member fails |
| `k::spike`, `::cycle`, `::toolchain`, `::state_remotes` | Row 13; `fix-team-core-C1-3` | Read `show-ref`'s output |
| `h::classes`, `::guard`, `::command`, `::fingerprint` | Row 14, each with its blocked twin, `entries=` the rule's rows | The top level's `[paths]`; drop the entries' names |
| The five cross tests | Row 9; FP-6; the script's hunk; P9 | Measure one member; pass the `flags` row |

The environment is the template's and `../wave-3/ORDER.md` 6.4.

## 8. Order of work, and what the builder returns

Before the start: the After units of 4 on the base, this plan corrected for them. Two stages with
disjoint product files (`RS` P11): the close may cut the second as a unit. (1) All but the gates:
`v`, `i`, `t`, `l`, `f`, `r`, `s`, `k`, `h`. (2) The gates: `g` and the cross tests; then the spec
files and `python3 -B rewrite/tools/spec_lint.py`. While working: the new test files and the test
files of 2; once, the whole suite (`--ignore-glob='tests/cross/*'`) and `tools/check.py static`.
The real story run is made from the worktree before the unit lands. Return: the template's seven
items; every landed test edited; each hunk of a (P) file with the statement as built; the median
of `TH/test_latency.py` with and without the `path_class` branch.

**Open questions.** None for the user; no probe. For the close: `RS` 4.
