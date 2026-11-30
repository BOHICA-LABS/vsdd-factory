# Resolutions: wave 4, gates group

What was decided on `REVIEW-gates.md` and written into the two plans (`release`, `flags-jobs`). The
plans cite this file as `RG4`: section 2 for the promises between units (Q1 to Q8), section 3 for
what the planning close must write and what crosses to other groups, section 4 for the ledger
entries the two builders write, sections 5 and 6 for text moved out of the two plans unchanged. A
builder reads what its plan cites here with the plan: where a plan had no room, the full text is
here, as waves 2 and 3 did (`../wave-3/RESOLUTIONS-gates.md`). Only the two plans and this file
could be written: `ORDER.md`, `../ORDER.md`, `paths.txt`, the plans of other groups and of wave 3,
the spec and the ledger are the close's. Both plans are under 28,000 bytes (27,964 and 27,974), in
their eight sections. Paths are abbreviated as in `../ORDER.md`; `SP` = `rewrite/spec`; `BL` =
`G/baseline.py`; `GW`, `GR`, `GS` = `G/gate_{wave,release,sweep}.py`; `TJ` = `G/treejob.py`; `TC`,
`SCK`, `PC` = `V/flags/{tree_checks,story_checks,plan_checks}.py`; `RL`, `RF`, `RD` =
`G/release{,_files,_land}.py`; `WT` = `S/worktrees.py`; `C` a cycle, `V` its version, `R` its
release commit, `T` its target branch, `IB` the integration branch, `W` the branch `release-<V>`.

"Fixed" means the two plans and this file now say it. Where another group's plan, a plan of wave
3 or the close must also write something, the line says "carried:" and section 3 holds the text.

**Corrected at the planning close** (`RESOLUTIONS.md`; `ORDER.md` holds wherever this file
differs from it). Stage 2 of `hub-state` is cut as the unit `hub-gates` of wave 5: in Q1, Q4
and section 3, where this file names `hub-state` as the unit that is second in `G/baseline.py`,
`G/env.py` and the three test files, that adds `TJ.Scope.repo`, or that writes the cross test,
read `hub-gates`; the test is `X/test_flags_jobs__hub_gates.py`, a direct one. Q1's row reads
`getattr(scope, "repo", "")` before it loads the root's file. `release` is cut After
`gate-sweep` and its local landing enters `gatelib`'s home (`ORDER.md` 9.4). REL-7 is asked of
`survey-build` at its correction, with the reading of a `merge` decision that names no story
(`ORDER.md` 9.3). Section 3's items are decided in `RESOLUTIONS.md`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG4-gates-1 | fixed here; carried: `hub-state`, `ORDER.md` 6 | Q1. `flags-jobs` (N1, 5.1, `r::hub`) decides "in a hub" from the root's own `factory.toml` and from `getattr(scope, "repo", "")`, never from `scope.config`, and fails `cannot measure: in a hub` in both forms. Carried: `hub-state` adds `TJ.Scope.repo`, sets it on each member's run, corrects its sentence about these rows and writes `X/test_flags_jobs__hub_state.py`; FJ-7 needs a named taker (3.1, 3.6) |
| WG4-gates-2 | fixed, in a narrower form for (b); (c) rejected; one limit is needs-a-person | Q2. (a) The `baseline` part of `release` writes the standing record only for the highest release; a release on an older line leaves it and writes one note. (b) `BL.load` gains one statement: a hotfix cycle is served the `release` record only when the record is of the release it was cut from; a cycle that is no hotfix is always served, because every release reaches its line (the review's form, a name test for every cycle, would have made the open main cycle strict after each ordinary hotfix: Q2 says why). (c) Rejected: contracts are artifacts of the state tree (`.factory/specs/product/contracts/`), one set a project; no tree at `R` holds them and `catalogue.entries(root, "contract")` is their one reader. (d) `rl::hotfix_line` works three schedules by hand; `rl::baseline_next` runs the real `baseline_take`. Open question 1 (section 7): a hotfix on an older line than the record is strict until it closes |
| WG4-gates-3 | fixed here; carried: `flags-story` 3.1, `flags-plan` 3.1 | Q3. `flags-jobs` 4 names five exact public names with no dagger and codes against them. Carried: the close writes them into the two wave-3 plans before either is cut (3.5); a provider cut without one gives a public alias, one assignment, as a hunk `flags-jobs` makes in the provider's file, sanctioned in `paths.txt`. No second reader is written in either case |
| WG4-gates-4 | fixed here; carried: `ORDER.md` 6 and 1.1, `hub-state` | Q4. Both plans say which unit is second in each story-path file: `hub-state` (or `hub-gates`) After `release` for `G/baseline.py` and After `flags-jobs` for `G/env.py`. `release` now adds a fourth statement, in `BL.load`, which `hub-state` must not rewrite. Carried: the two After rows, the statements with their holding tests in `ORDER.md` 1.1, and `hub-state`'s plan naming `flags-jobs` (3.1, 3.2, 3.6) |
| WG4-gates-5 | fixed here; carried: `paths.txt`, `ORDER.md` | Q4. Each unit's hunk in the three test files both edit is named by function and assertion; `hub-state` is second and takes the first's version at its sync |
| WG4-gates-6 | fixed | `flags-jobs` 3.5, D6, D7: the reader is `TC.story_released(project, story)`, and a story is released only when its cycle's record holds `closed` and a `version` that is not empty, so a dropped cycle (closed with none, D39) releases nothing. `m::released` gains the dropped cycle and the break "closed for released". `RL.released` keeps its name: the two no longer share one |
| WG4-gates-7 | fixed | Q5. REL-7 (S3) is written by `release`; meanwhile `rl::merge_back` shows `vsdd status` listing `merge.back@C`, and `release` 1.3 names both |
| WG4-gates-8 | fixed | Q6. `release` D3 and its spec edit give the real reason no `merge` decision is asked; the hand-off of `governed.measure` is recorded as answered in the unit's outcome file. No REL-8: a release never lacks a person's decision, so `delivery.merge = "human"` has nothing more to hold |
| WG4-gates-9 | fixed (the limit); the hunk is not asked for in this wave | `D/` stays closed. `release` 1.3 and its spec edit record M-HOST under the default `release.github_release = true` as a limit of `pr` mode; 1.4 row 5 (`rd::pr`, `::pr_hotfix`) now starts from the default configuration, meets M-HOST and applies its remedy. REL-5 (`host.release`) goes to `team-delivery` (6); open question 3 of the plan (the probe) decides whether it can be built |
| WG4-gates-10 | fixed | Q8. `release` plans `BL` against `gate-release`'s text (`b3ea920e`): its `story_gate`, `story_parts` and reassigned `PARTS` are not touched. D8 is corrected: the parts are taken at `R` by `survey-upkeep`'s `baseline_take`, `mutation` too, and the story parts by `_baseline_prepare` at a story's base; `rl::baseline_next` asserts `mutation` taken at `R`. WR-gate-release-C1-3 is folded into this unit's edit of `SP/records/baseline.md`. Carried: the held list (3.7) |
| WG4-gates-11 | fixed | `release` 4: `WT.target_of(root, config, cycles.cycle_read(root, C)) -> (branch, head)`, "the record, not the id" |
| WG4-gates-12 | fixed here; carried: the landing order | Q7. Both plans state that their tests write caller markers only through the three closed builders. Carried: the unit that lands after `origin-refusals`, or `origin-refusals` if it lands after them, runs its measured set again on the stack (3.8) |
| WG4-gates-13 | fixed | Q2, REL-2 (S3), extended: `baseline_of` and `survey-upkeep` D3 take the highest version among closed cycles, not the newest closed cycle. Until S3 builds it a hotfix opened after an older line closed last is cut from that line and is strict, loudly |
| WG4-gates-14 | fixed | `flags-jobs` 3.1: both `due` functions read `scope.config` alone, never the tree. `g::release` gains the case: `GR.standing`, flags on, the integration tree at another commit, the same stamps; break: a `due` that reads the tree |
| WG4-gates-15 | fixed | `flags-jobs` 3.3: `TC` sets `severity` on the dict `TJ.finding` returns (the builder writes `high`); no line of `TJ` is edited |
| WG4-gates-16 | fixed here; carried: `paths.txt`, `../ORDER.md` 4 | `release` owns `RF` and `RD` beside the two paths of `../ORDER.md` 4. Carried: the lines of `paths.txt`, and `G/release{,_land}.py` in `team-delivery`'s row (3.3, 3.4) |
| WG4-gates-17 | fixed | `release` 3.1: the job's limit is `limits.gate_minutes` plus, in `pr` mode, `delivery.ci_wait_minutes` for each landing the cycle has (2; a hotfix 3). `rd::pr_resume`: CI pending at the limit is `ok` false with the check's link, and the next call merges; break: one wait for a hotfix |
| WG4-gates-18 | fixed; the probe stays open | `release` 3.6: before each landing in `pr` mode `W` is pushed again at `R`, by D3's plain create-only push, when the remote lacks it. `rd::pr_resume` runs it on the `gh` double. The case joins open question 3 of the plan (the probe) |
| WG4-gates-19 | fixed | `flags-jobs` D11: only a key with a captured fallback is judged; reads that captured none are `unmeasured` (`fallback not measured at <n> reads`), never a finding; `r::examples` gains the case and the break. D3 stands, because `TS` F-INTERFACE counts "unmarked matches" in the three jobs; the difference from `gate plan`'s count (`flags-plan` D6, every match) is named in D3 and written to the spec by FJ-1 |

## 2. The promises between units

**Q1. The `flags` check at a hub** (WG4-gates-1; `flags-jobs` N1, 5.1; a promise for `ORDER.md` 6).
- `flags-jobs` builds no hub form. Its rows decide "in a hub" in `TC.measure`, from two facts,
  read in this order: `getattr(scope, "repo", "")` is not empty; or the project's own
  configuration, `config.load(<scope.root>/.factory/factory.toml)`, reads layout `hub`. It never
  decides from `scope.config`: once `hub-gates` lands, a member's gate runs with
  `VH.view(config, name)`, whose layout is `single`.
  Either fact fails the check: `flags: <row>: cannot measure: in a hub`, one finding, as 5.1. A
  `ConfigError` from that read is 5.1's third row. With flags not on the row is skipped as
  anywhere. `r::hub` takes both forms: the root's layout `hub`; a scope whose `config` is a
  single-layout view, with `repo` set.
- `hub-state` (State group) adds the field `repo: str = ""` to `treejob.Scope`, last, and sets it
  to the member's name (`site.name`) in each per-member run of `gate wave`, `gate release` and
  `gate sweep`. `scope.root` stays the hub's root. It is second in every file both units touch
  (Q4).
- The sentence of `hub-state` 4, "`flags-jobs`' rows read `scope.config` and `scope.tree` alone
  and are then per member", becomes "the `flags` row refuses at a hub until its per-repository
  form is built (FJ-7)".
- `hub-state` writes `X/test_flags_jobs__hub_state.py` (the consumer owns a cross test): `gate
  wave` at a hub, flags on, run through `GH.sites`; the `flags` row fails with `in a hub` and the
  gate does not pass. It skips, naming `flags-jobs` and this promise, until both are on one tree.
- The limit meanwhile: a hub with flags on passes none of the three gates. FJ-7 is the form that
  ends it: every `SCK` call takes `repo=`; F-USED expects the records whose `repo` is that
  repository and those a delivered story of that repository names (`TS` F-USED, last sentence).

**Q2. The release baseline** (WG4-gates-2, -10, -13; `release` section 2, 3.2, D8, 5.3, REL-2).
- One standing record, `cycles/_standing/units/release.json`, of the highest release. The
  `baseline` part is done when `BL.read(root, "release").head` is `R`; or when `RL.released(root)`
  holds a version above `V` (an older line) and `release.notes` of `closure(C, "release")` holds
  the note. Else it calls `BL.create(root, "release", head=R, release_tag=<the tag>,
  contracts=<ids>, replace=True)`, or, on an older line, appends the one note. Versions compare as
  tuples of their numbers.
- `SOURCES`' third row sends every `baseline` that is neither `ingest` nor `import` to that record.
  `load` gains one statement, before `return record`: `if name == "release" and
  _other_line(root, cycle, named, record): raise BaselineError("no_record", ...)`; `_other_line`
  is true when the cycle's `kind` is `hotfix` and `named` (the tag `survey-upkeep` 3.1 writes) is
  not `record.release_tag`. The gates then run strict and say so in `metrics.baseline_error`.
- Why only a hotfix is tested. A cycle that is no hotfix works on `IB`, and every release reaches
  `IB`: a main release moves it to `R`, a hotfix's `merge_back` lands `R` in it. The record of the
  highest release is therefore on that cycle's line whatever name `cycle.json` holds. A name test
  for every cycle would make the open main cycle strict each time a hotfix on the newest line is
  released, which is the ordinary hotfix (`survey-upkeep` 3.1: a `critical` request beside an
  open cycle); in a project whose baseline lists inherited failures that cycle could not go green
  again.
- The three schedules `rl::hotfix_line` works by hand (`release.tag_format = "v{version}"`):
  1. *The ordinary hotfix.* Released 1.3.0; the record at R(1.3.0), `v1.3.0`. Cycle D (a feature,
     `baseline` `1.3.0`) is open; `hotfix-1.3.1` (`baseline` `v1.3.0`) opens and is served. It
     releases 1.3.1: nothing released is above, the record is replaced at R(1.3.1), `v1.3.1`,
     parts `none`. D's next locked survey takes the parts at R(1.3.1); D's next gate is served,
     not strict.
  2. *The main line releases beside an open hotfix.* Released 1.2.0; cycle B and `hotfix-1.2.1`
     (`baseline` `v1.2.0`) are open. B releases 1.3.0: the record moves to R(1.3.0). The hotfix's
     next gate: `v1.2.0` is not `v1.3.0`, so it is strict, `metrics.baseline_error` naming both.
     The hotfix releases 1.2.1: 1.3.0 is above, the record stays, `release.notes` gains one line
     and a second call adds none; `RB` is left too (D6).
  3. *The cycle after 2.* `baseline_of` today names `1.2.1`, the newest closed cycle. The cycle is
     no hotfix: it is served the record at R(1.3.0), its own line. (With the record replaced at
     every release it would have read R(1.2.1): a test failing on 1.2.1 and fixed on the 1.3 line
     would be listed, and a story bringing the failure back would pass as inherited.)
- Limits, written in `SP/commands/release.md` and `SP/records/baseline.md` with D8. A hotfix on
  another line than the record's (schedule 2) is strict until it closes: open question 1 of
  section 7. A hotfix release whose `merge.back` is rejected leaves the record on a release `IB`
  does not hold; the lists then differ from the line by the hotfix's own changes, and what the
  hotfix fixed counts as new there, loudly.
- The parts. `create` writes every part `none`. `survey-upkeep`'s `baseline_take` (its D6) takes
  each at the record's head, `R`, `mutation` among them (a row no story gate takes:
  `gate-release`'s `story_gate`); `gatelib._baseline_prepare` takes the story parts again at a
  story's base. `rl::baseline_next` runs the real `baseline_take` and asserts `mutation` taken at
  `R`, then a green gate that is not strict.
- The contracts are `[entry.id for entry in catalogue.entries(root, "contract")]`: the state
  tree's, one set a project.

**Q3. The names `flags-jobs` codes against** (WG4-gates-3; `flags-jobs` 4). Public, with these
exact forms, in the modules of `flags-story` and `flags-plan`:
- `SCK.Item(path: str, line: int, key: str, fallback: str | None)`, the element of
  `Found.items` that `SCK.reads` and `SCK.bypasses` return. A read: `key` is the group `key`, `""`
  for an unkeyed read; `fallback` is the text the group `default` captured, `None` where the
  matching pattern has no such group. A bypass: `key` is the pattern's group `key`, `""` with
  none; `fallback` is `None`.
- `SCK.Entry(path: str, line: int, key: str, value: str | None)`, the values of
  `Entries.by_key`; `value` is what a definition pattern's group `value` captured, `None` with
  none.
- `SCK.normal(value: str) -> str`: the comparison form of `flags-story` D6 (casefolded, one pair of
  quotes stripped).
- `PC.remove_when(text: str) -> tuple[str, str]`: `("date", "<yyyy-mm-dd>")` or `("after",
  "<id>")` by `flags-plan` D7's grammar; any other text raises `ArtifactError`. Whether the id
  names a story or an epic is the caller's question.
- `flags_story_project.product`, in `U/flags_story_project.py`: the callable that file hands to
  `story_ready.make_project(product=)` (the tally sample with an interface module, a definitions
  file and a suite setup reading the override variable).

If a provider is cut without one of them, `flags-jobs` adds a public alias, one assignment a name,
in the provider's file, as a hunk the close sanctions in `paths.txt`; the builder reports each. It
copies no reader.

**Q4. Order with `hub-state`, and the hunks in files both edit** (WG4-gates-4, -5).
- `G/baseline.py`, story-path code. First, `release`: `NAMES` gains `"release"`; `SOURCES` gains
  its third row; in `create`, `_refuse_approved(root)` becomes `if name != "release":
  _refuse_approved(root)`; in `load`, Q2's statement is added before `return record`. Held,
  unedited, by `U/test_baseline_record.py::{test_bad_name,test_approved_never_replaced}`,
  `U/test_baseline_green.py::test_tag_is_strict` and `U/test_story_ready.py`. Second,
  `hub-state`: the six `closure_*` calls, `_baseline_safe_segment`, `load`'s signature and its
  `read` call, `_detached`; it leaves `release`'s four statements as they are (the cycle record
  `_other_line` reads is the hub's own).
- `G/env.py::_launch_locked`, story-path code. First, `flags-jobs`: one statement added directly
  after `record = _product_record(...)`: `record.update(_flag_record(root, config, subject,
  worktree))`. Held, unedited, by `U/test_env.py`, `U/test_cmd_env.py` and
  `U/test_jobs_rest_{loop,schema}.py`. Second, `hub-state`: the tree and the configuration become
  the site's; the names it passes on reach `_flag_record` unchanged.
- The row lines of `GW`, `GR` and `GS` are not story-path code: `flags-jobs`' four lines and
  `hub-state`'s refusal statements are different statements, each a named hunk.
- Landed tests `flags-jobs` edits (moved here from its section 2, unchanged): In `U/`, `"flags":
  "not built yet"` becomes `TC.NOT_ON["off"]`, a pinned `record["table"]` the names of
  `GW.CHECKS`, in `test_gate_wave_cli.py::test_cached_keeps_skipped_reasons`,
  `test_gate_wave_job.py::test_pass_records_everything` and
  `test_wave_checks_gate.py::test_through_the_command`; `test_wave_checks_rows.py::test_rows` reads
  `names[-3:]` from `names.index("mutation")`. `gate-release`'s, in its worktree: `rows::test_table`,
  `::test_route_examples`, `cli::test_usage`, `job` line 52, `serve` lines 53, 54 (its rows, the
  counts 8, 11, 13, `required`, `--only flags`). `gate-sweep`'s, by its plan: `rows::table`,
  `cli::only`, `job::worked_examples`.
- The three of those files `hub-state` edits too, each unit's hunk:

| File | `flags-jobs`, first | `hub-state`, second |
|---|---|---|
| `U/test_gate_release_cli.py::test_usage` (at `b3ea920e`) | The three lines of `--only flags` (`_run(ns, "--only", "flags", "--run", ns.run)`, `assert code == 2`, `assert "is not a check of the release gate" in err`): the call is no longer a usage error, `code != 2`; the docstring's sentence about `--only flags` goes | The block below them, `dispatch.main([... "--repo", "hub", "--json"])` with `assert code == 2` and `assert "not built" in e.getvalue()` |
| `U/test_gate_wave_cli.py` | `test_cached_keeps_skipped_reasons`: the pinned `"flags": "not built yet"` | `test_hub_refused`, and what `test_usage_refusals` asserts of `--repo` |
| `U/test_gate_sweep_cli.py` (`gate-sweep`'s, not cut) | `cli::only`: `--only flags` | `cli::usage`, `cli::hub_refused` |

**Q5. An open `merge.back`** (WG4-gates-7; `release` 1.3, D7, REL-7). `release` answers
`awaiting_merge` with `ok` true while `merge.back@C` is open. `survey-build`'s route tries row 18
(`release@<c>` approved, so `release`) before row 19 (a decision open, so `human`), and its
checkpoint is `needs_human` only for a story's `merge`; so the route keeps naming `release` and
nothing points at the decision. REL-7, for S3: the `release` frame's checkpoint reads
`needs_human` while `merge.back@<c>` is open, and row 19 comes before row 18 for a cycle with an
open decision. Meanwhile `rl::merge_back` asserts that `vsdd status` lists `merge.back@C` among
its decisions.

**Q6. `governed.measure`** (WG4-gates-8; `release` D3, 4). Handed to `release` by
`delivery-governed`, `../wave-3/ORDER.md` 9.6 and `ORDER.md` 3. It is not called, and no `merge`
decision is asked for a release. The reason is not D3's check, which only holds the diff from the
approved commit to `R` to the release files (protected paths by default:
`config._refresh_protected_paths`). The reason is that a release is never without a person's word:
the `release` decision approves the commit and its release, and what a hotfix's `merge_back`
lands in `IB` was governed story by story when each was delivered to `hotfix/<v>`. D3 and
`SP/commands/release.md` say so. The builder records in its outcome file, under no ledger id:
"`governed.measure` (handed by `delivery-governed`): not called; a release is approved by its
`release` decision and a hotfix's stories were governed on delivery".

**Q7. Caller markers under `origin-refusals`** (WG4-gates-12). `origin-refusals` (State group)
adds `origin_refusal.run_gate` to `dispatch.main`: a command that takes `--run` (`release`, `gate
wave`, `gate release`, `gate sweep`) exits 2 unless the caller's marker shows a shipped script.
The tests of both units write a caller marker only through the closed builders
`story_ready.write_caller`, `gate_project._write_caller` and `state_fixtures.caller_marker`, which
`origin-refusals` F1 moves onto `CM.write`; no test writes a marker file by hand, and none edits
those builders. A test that would need another marker shape is reported, not worked around.

**Q8. `SP/records/baseline.md`** (WG4-gates-10; WR-gate-release-C1-3, held for the spec round as
"the page is G7's"). `release` writes, with its own edit of the page: (1) `mutation` named among
today's parts, in place of "a later release adds `mutation`"; (2) "A summary written before a
part that no story gate takes reads that part as `none`; the next take measures it."

## 3. What the planning close must write, and what crosses to other groups

1. **`ORDER.md` 6**: Q1 as a promise between `flags-jobs` and `hub-state`; `hub-state` (or its
   stage 2, `hub-gates`) After `release` (`G/baseline.py`) and After `flags-jobs` (`G/env.py`,
   the three test files of Q4, the cross test of Q1). `release` and `flags-jobs` can be built at
   the same time: they share only the additive `TH/cases/ordinary-commands.toml` (`release-1`;
   `flags-jobs-1`, `-2`). Their Afters in `../ORDER.md` 4 stand.
2. **`ORDER.md` 1.1**: the story-path statements of Q4 with their holding tests.
3. **`paths.txt`**: `release` owns `G/{release,release_files,release_land,cmd_release}.py`,
   `U/release_cmd_project.py`, `U/release_oracle.py`, `U/test_release_{work,files,land,cmd}.py`;
   hunks in `G/baseline.py` (four statements), the corpus, `SP/commands/release.md`,
   `SP/records/baseline.md`. `flags-jobs` owns `V/flags/tree_checks.py`, `U/flags_jobs_project.py`,
   `U/test_flags_jobs_{r,b,m,e,g,v}.py`, the two `job-record` fixtures with the `.expect.txt`;
   hunks: the row lines of `GW`, `GR` (two) and `GS`, `G/env.py`, `P/schemas/job-record.schema.json`,
   the corpus, the eleven landed test files of Q4 by function, `SP/tables/flag-release-checks.toml`.
4. **`../ORDER.md` 4**: `release`'s row names the four modules; `team-delivery`'s row names
   `G/release{,_land}.py`, and takes REL-5 (`host.release` in `D/host.py`).
5. **`../wave-3/flags-story.md` 3.1 and its test support, `../wave-3/flags-plan.md` 3.1**: Q3's
   five names, before either unit is cut.
6. **`hub-state.md`**: Q1 (the field, the sentence, the cross test in its section 2); Q4 (its row
   for `G/env.py` names `flags-jobs` as first; its row for `BL` leaves `load`'s new statement).
   The taker of FJ-7, a hub unit: `hub-run` (5) by this group's reading, with `flags-lifecycle`.
7. **The held list of `rewrite/STATE.md`**: WR-gate-release-C1-3 leaves it when `release` lands.
8. **Landing**: whichever of `release`, `flags-jobs` and `origin-refusals` lands later runs its
   measured set again on the stack (Q7).

Provided to other groups. `release`: its 3.2 (`RL.PARTS`, rows between markers) to
`team-delivery`; `RF.SECTIONS` to `flags-lifecycle`; the result of 3.3 and the closure of 3.4 to
`wf-release`, `hub-run` and `hand-commits`; the top-level `version` and `tag` to `survey-build`'s
`release` checkpoint. `flags-jobs`: the `flags` row of the three gates and its changed promises
(`GR.required` and `standing` gain `flags`) to `wf-wave`, `wf-verify`, `wf-maintain` and
`release`; `TC`'s readers of 3.5 to `flags-lifecycle`.

## 4. Ledger entries the builders write

**`release`** (`extra-widen-release.json`).
- **REL-1** (S3): `release_approved` and route row 18 read the computed status; both hold when
  `RL.approval(root, c).ok`.
- **REL-2** (S3): `baseline_of` returns the newest closed cycle's `version` where the record says a
  tag, and `survey-upkeep` D3 takes a hotfix's version and its cycle's `baseline` from the newest
  closed cycle. Both take the highest version among closed cycles (`RL.released`' rule, read in
  `FR/feature.py`, since `RL` is built after it) and that cycle's `tag`. Until then a hotfix
  opened after an older line closed last is cut from that line and is strict (Q2).
- **REL-3** (G4a): `move_branch`'s `dirty` text names a story; a keyword `what=`.
- **REL-4** (G7's open list): a publish command may run twice; YAML, `setup.py`, a workspace
  version and pre-release versions are refused.
- **REL-5** (G4a, M4; `team-delivery`): `host.release(run, repo, tag, title, notes_file) -> str`, a
  part after `tag`. It ends M-HOST, which until then stops every `pr`-mode release under the
  default `release.github_release = true`.
- **REL-6** (W7, S2a): `workflows/release.md` names `awaiting_merge`; `records/closure.md`, 3.4's
  keys.
- **REL-7** (S3): Q5.

**`D33-27`**, in five parts (moved from `release` section 6, unchanged). 1 each move a pull request
through the host module: `rd::pr`, `::pr_hotfix`. 2 the commit and pull request in the closure:
`rd::landed`. 3 the `merge` decision on a conflict: `rl::merge_back`, `rd::pr_conflict`. 4 local
mode merges in the integration worktree: `rd::local_merge`. 5 T-NOTICE's reading and the scenario:
M4.

**`flags-jobs`** (`extra-widen-flags-jobs.json`).
- **FJ-1** (F2, `TS`): `metrics.flags.bypasses` and `.defaults` become "`bypasses` (`defaults`) of
  the check's evidence ([[table:flag-release-checks]])"; "the first fifty places" gains "that the
  evidence holds"; F-INTERFACE gains "`vsdd gate plan` counts every match under `counts.bypasses`,
  marked lines included; the three jobs count the unmarked ones".
- **FJ-2** (F5, `flag-checks.toml`): the header's table gains the three jobs' row
  (`TC.evidence()`, 3.4's keys, while flags are on); F-CHOICE's form: "a finding of the sweep's
  `spec` check, never fixable".
- **FJ-3** (G1, `records/job.md`): a product started while flags are on carries `flags` (3.6).
- **FJ-4** (S1, `topics/state-layout.md`): `local/flags-checks.json`.
- **FJ-5** (G6a, G6b, G7): a pass served at the same head (`GR`'s stamp, `GW`'s cache) does not see
  a flag record changed since; the command pages gain "skipped with its reason while flags are
  not on" and D9.
- **FJ-6** (F3, `topics/flag-lifecycle.md`): 3.5.
- **FJ-7** (G7, a hub unit): the per-repository form of the `flags` check (Q1, last item). Until
  it is built a hub with flags on passes none of the three gates.

## 5. Text moved out of `release.md`, unchanged

**Facts about tools** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`). F1 `git update-ref
refs/heads/x <R> ""` creates; again: 128; beside a branch `release`, `refs/heads/release/1.3.0`
fails: `W` has no slash. F2 `update-ref -d refs/heads/x <other>`: 1; with `R`: 0. F3 `git tag -a
-m m v1 <R>` again: 128. F4 `git push up refs/tags/v1:refs/tags/v1`: 0; again 0; the tag
elsewhere: 1, `! [rejected]`; `ls-remote --exit-code up 'refs/tags/v1^{}'` prints `R`; absent: 2.
F5 Python 3.11: over `[package] version = "1.2.0"` beside `y = { version = "1.2.0" }`, replacing
the first quoted `1.2.0` parses equal to the old document but for the key; the second does not.

**Six messages of 3.7.** M-TAG `tag <tag> is at <h12>, not at the release commit <r12>: remove it
(git tag -d <tag>) if it is no release`. M-BRANCH `<W> holds commits this release did not make:
remove it (git branch -D <W>)`. M-DIRTY `the checkout that holds <b> has changes the release would
overwrite: commit or stash them`. M-CONFLICT `release <V> does not merge into <b>: merge it by hand
(git merge <W>, or the pull request <url>)`. M-PUBLISH `publish command <n> failed (exit <k>):
<text>; log: <log>`. M-FILE `<path>: <why>: set release.version_files`. Each ends, as 3.7 says,
`; then run /vsdd-factory:release again`.

**`rl::version_examples`**, by hand from D4 (released; the file at `A`; kind, route):

| Given | `V` |
|---|---|
| none; none, or `0.1.0` with no baseline; product, `standard` | `0.1.0` |
| none; `2.3.1`; feature, baseline `ingest`: `standard`; `bugfix` | `2.4.0`; `2.3.2` |
| `1.2.0`; `9.9.9`; `standard` | `1.3.0` |
| `1.2.0`, `1.3.0`, `1.2.1` closed last; `trivial` | `1.3.1` |
| `1.2.0`: maintenance, no route; the cycle `hotfix-1.2.1` | `1.2.1` |
| `1.2.9`, `bugfix`; `1.2`, `standard`; `1`, `standard` | `1.2.10`; `1.3`; `2` |
| a route `weird`; the file holds `1.2.0-rc1` and none is released | refused |

## 6. Text moved out of `flags-jobs.md`, unchanged

**Facts about tools.**
- `TJ._judge_all` spreads a row's `Outcome.metrics` into `metrics.checks.<name>`; `GW._measured` puts
  that object in the evidence record (8,000 bytes whole, else a refusal); the closed `GR._collect`
  keeps one word a row. `fixstories` refuses a key `TJ.carried` does not hold.
- Python 3.11.7, under `mktemp -d`: `date.fromisoformat("20270131")` gave `2027-01-31`;
  `"2027-02-30"` raised `ValueError`. At planning the local day was 2026-11-29 and `date -u` printed
  2026-11-30.

**While working**, from `next/`: `uv run --no-sync python -m pytest -q
tests/unit/test_flags_jobs_*.py tests/unit/test_gate_{wave,release,sweep}_*.py
tests/unit/test_wave_checks_*.py tests/unit/test_flags_story_env.py
tests/unit/test_{env,cmd_env,jobs_rest_schema,story_ready,e2e_fixture}.py
tests/hooks/test_{step_results,ordinary_commands}.py tests/lint`.

The list of landed tests that pin a list is in Q4.

## 7. Open questions, and what was cut to stay under 28,000 bytes

**For a person.**
1. (WG4-gates-2.) A hotfix on an older line than the `release` record, which happens when the
   main line releases while the hotfix is open, compares strictly until it closes; in a project
   whose baseline lists inherited failures its stories then fail on them, loudly, with no remedy
   but fixing them. One record for each release line would lift it and is a change of design
   (more standing records, a rule for which one a cycle reads). Built as Q2 unless a person asks
   for the other.
2. `release`, its questions 1 and 2: the version rule of D4 (no major release, no version a
   person names); what `approve` and `reject` of `merge.back` mean (D7).
3. `flags-jobs`, its questions 1 and 2: F-CHOICE in the sweep, "advisory" or failing; a
   definition entry no code reads.

**For a probe** (`release`, question 3, with P-GH of `delivery-pr`): the host's release call; its
merge by `merge` where only squash is allowed; a second pull request of one head; a head branch
deleted on merge, with what becomes of its open pull requests and of 3.6's second push.

**What was cut.** Each plan was within 50 bytes of the limit before the corrections, so each
addition was paid for in the same plan. No command line, statement, message, test or break was
removed; where a case was added to a test it has its break. `release`: the facts about tools, six
of the eight message texts, the seven version examples and the part list of `D33-27` moved to
sections 4 and 5 unchanged; the texts of REL-1 to REL-7 are in section 4 and the plan keeps one
clause each; 1.1 cites 3.2 for the eight parts; the provided seams are listed in section 3;
continuation lines of lists lost their indentation. `flags-jobs`: the facts about tools and the
`pytest` line moved to section 6 unchanged, the list of landed tests to Q4 unchanged; the texts of
FJ-1 to FJ-7 are in section 4 and the plan keeps one clause each; the dagger notes went (Q3 gives
the names); continuation lines of lists lost their indentation.
