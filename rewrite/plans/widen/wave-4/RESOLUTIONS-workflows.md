# Resolutions: wave 4, Workflows group

What was decided on `REVIEW-workflows.md` and written into the four plans (`wf-wave`, `wf-verify`,
`wf-maintain`, `wf-feature`). The plans cite this file as `RX`: section 2 for the readings the four
scripts share (`RX` P1 to P10, each normative for the builder that cites it), section 3 for
`paths.txt` and the order, section 4 for what the planning close must carry to other groups, to the
spec round and to the user. Only the four plans and this file could be written here. Paths as in
`../ORDER.md`; `UT`, `HM` = `TW/{universal.test,harness}.mjs`; `PR` = `next/workflow-lib/prelude.js`;
`FR` = `S/surveys`; `GR` = `G/gate_release.py`; `X/` = `next/tests/cross/`; `R4` =
`RESOLUTIONS-state.md` (this wave's); `RW` = `../wave-3/RESOLUTIONS-workflows.md`. Every plan is
under 28,000 bytes and keeps its eight sections. Planned against trunk `1793a9c7` and the stack's
top `bed6f074` (`plan-base-2`); what is said of a unit on neither is its plan's promise. Checked in
the code at the stack's top before deciding: `UT` 2, 4 to 7, 10 and 13 and `HM`'s profile, phase
and `stampedTempWorkflow`; `PR`'s `runStories` and `converge`; `FR/steps.py` (`scope`, `_revise`,
the checkpoint steps and `ctx.opened`); `FR/feature.py::units`; `shipped_lint._SLOT`;
`worktrees.set_integration`.

**Corrected at the planning close** (`RESOLUTIONS.md`; `ORDER.md` holds wherever this file
differs from it). P5 (a) is reworded: WW-1 and WV-1 are built first, by the round
`fix-measured-verdicts`. P9's last clause is not true of every run: a sweep job that needs no
tree, and a fully served release answer, reset none (WM-4, `ORDER.md` 9.5). P10's "pass it by"
means "take it for no story's": `ORDER.md` 9.3 says what a `merge` decision that names no story
is to each reader. `MR.frame_row` reads `ctx.site` (`ORDER.md` 9.2), so `maintain` at a hub is
no longer left to `hub-run`. Each script also writes `X/test_hub_state__wf_<name>.py`
(`ORDER.md` 9.7). Sections 3 and 4 are decided in `RESOLUTIONS.md`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG4-workflows-1 | fixed | All four parts, no round of `prelude`. (a) `feature`'s profile carries `config.frame` (P1). (b) `wf-feature` D3 is widened: the survey's live units are delivered first, in one `runStories()` call, before `delta` and the relay, outside an amendment run. It is safe because `FR/feature.py::units` lists units only for a cycle whose stored route is fast; nothing is drafted while a listed story is undelivered (R8, M7). (c) The universal child of P1. (d) `agents`, `spent` (P2) |
| WG4-workflows-2 | fixed | One rule for the four results (P2); `wf-verify` 3.2 and `wf-feature` 3.2 gain both keys, and each key test names them |
| WG4-workflows-3 | fixed | Each parent's `UNIVERSAL` names its own stamped, phase-free child (P1); `wf-verify` 3.5, `wf-maintain` 2 and `wf-feature` 7 say so. WW-5 is the one finding for B5 |
| WG4-workflows-4 | fixed | D11 stands. `verify.js`'s universal child catches its own throw (P1), so under `UT` 7 the run reaches `baseline-r1`, whose minimal answer is M4, `failed`; `wf-verify` 7, row U, says so |
| WG4-workflows-5 | fixed | By the first option: the scope is `full` when `config.frame.first_release` is `true`, `delta` when `false`, typed as `required` is (a value that is no boolean ends `failed`, M3); v6 and s1 read it. Nothing is asked of `survey-build` |
| WG4-workflows-6 | fixed | By the second option, which keeps the units independent: both scripts hold the tool's current rule (P5). `wf-verify` D9 is rewritten, its `measured` set and spec sentence (d) are gone, v13 holds "open to the cap", s3 gains the dump `measuredCap`. WW-1 is the one entry for the change (WV-2 withdrawn into it). Whether WW-1 is cut first is the user's question (section 4, item 6) |
| WG4-workflows-7 | fixed | `wf-verify`'s `converge` call passes `direct` as `wf-wave` D6 does (P6), with v10's case; WW-4 is one S3 finding for both frames, and both plans name the meanwhile test |
| WG4-workflows-8 | fixed on this side | By the second option: `verify.js` reads `metrics.repos` in `usable()` and ends `blocked` with M11 instead of M4 (v9); WV-7 hands `hub-run` what `GH.joined` must give a release answer. `hub-state`'s claim of `P3REQ-05` part 7 as built is the close's to reword (section 4, item 1) |
| WG4-workflows-9 | fixed | P8. `verify.js` and `feature.js` keep `repo` only to relay the survey's refusal and give no child a `repo`; `wf-feature`'s line to `hub-state` is rewritten; `args::forms`, v2 and v3 follow |
| WG4-workflows-10 | fixed | P7. `feature.js`'s first `runStories()` call is the promise's; a story held elsewhere, or waiting on a decision, ends the run `partial` (M7) before any step drafts. `wf-wave`, `wf-verify` and `wf-feature` each write `X/test_team_claims__wf_<name>.py` and a `batch` form, as `wf-maintain` did |
| WG4-workflows-11 | fixed | P9, in the scripts: `maintain.js` starts the three tree sweeps among the followers, after the relay; `verify.js` starts the UI reviewer and the evaluators in a second `parallel()`, after `measured-r<k>` returned. The alternative (a hunk of `GR` that leaves a detached tree uncleaned) is not taken: the file is closed and the order costs only waiting |
| WG4-workflows-12 | fixed | P10. Rows, never a hunk: `open_batch` is registered after `closure` if at the cut `child_stories` follows `decide`; a base that admits units before `apply_batch` stops the builder, and a hunk of `FR/maintain.py` then needs a line of `paths.txt` with `hub-state` cut After `wf-maintain`. Which case holds is settled at `survey-build`'s correction (section 4, item 3) |
| WG4-workflows-13 | fixed | P3; `wf-wave` D2 states the form and `lint::names` holds it |
| WG4-workflows-14 | fixed | P4: one reading, `wf-wave` D8's, in the three scripts that call `holdoutFindings` |
| WG4-workflows-15 | fixed | P5 (b): `wf-verify` strips a walled claim as `wf-wave` does and v16 holds it. `RW` P3's list is the spec round's (section 4, item 5) |
| WG4-workflows-16 | fixed | One word, `failed`, in the four path tables (P2); `wf-wave` M0 changed |
| WG4-workflows-17 | fixed | Merged in the plans: WV-2 into WW-1, WV-5 into WW-3 (which gains `review-system`), WW-4 for both frames, WW-5 for the four parents. `wf-verify` keeps WV-1, WV-3, WV-4, WV-6 and adds WV-7 |
| WG4-workflows-18 | needs-a-person | (1), (2): rows of `paths.txt` that only the orchestrating session writes; the plans code against section 3. (3) Each plan's Before list names `prelude`'s fourth round and `origin-manifest-r4`. (4) The bytes are in section 3 |
| WG4-workflows-19 | fixed | Each plan's section 7 names the builder its caller markers come from (`story_ready.write_caller`; `survey_plan_project.caller_key` in `wf-feature`), citing `R4` P5 |
| WG4-workflows-20 | fixed | By the first option: `wf-feature` is After `survey-build`; the test is `U/test_wf_feature_close.py` and runs. The row of `../ORDER.md` 4 is the close's (section 3) |
| WG4-workflows-21 | fixed | (1) The measured relay also runs when the sweeps of a run are the researcher's alone, so the run can close; "say why" was not taken, because the same run would be re-entered and never close. (2) `wf-maintain` 1.3 hands `MR` at a hub to `hub-run`, and `mr::hub` holds the base's refusal |
| WG4-workflows-22 | fixed | `mb::no_story`, through the real survey and checkpoint, over the readers P10 lists |

## 2. Promises

**P1. The universal profile and its child.** Each scenario module exports `UNIVERSAL`:

| Script | Profile |
|---|---|
| `wave` | `{args: {wave: 'W-1'}, text: 'W-1', children}` |
| `verify` | `{args: {cycle: 'c-1'}, text: 'cycle=c-1', survey, children}`; `survey` sets `config` to `surveyConfig({frame: {route: 'standard', first_release: false, required: ['baseline', 'adversarial']}})` |
| `maintain` | `{args: {}, text: '', survey, children}`; `survey` adds `frame()` to the common `config` |
| `feature` | `{args: {request: 'r'}, text: 'r', free: 'request', survey, children}`; `survey` sets `config` to `surveyConfig({frame: {request: 'CR-1', amendment: false, baseline: ''}})` |

`children` is `{'vsdd-factory:story': <file>}`. Each module makes its own file when it is loaded,
with `HM.stampedTempWorkflow(dir, name, body)` in a directory of `fs.mkdtempSync`, removed at
process exit; no file is shared, since the four are built at the same time and `HM` is closed. The
body: read the arguments as `toys/toy-story.js` does (`story`, `run_id`, `project_dir`,
`plugin_root`, `tier`, `limits`); one `gated('implementer', 'work', sid, ..., 'green', {method:
'tdd', closing: 'gate green --story <sid>'})` inside a `try` whose `catch` swallows the throw; no
`phase()` call and no clerk call; return `{workflow: 'story', subject: sid, status: 'done',
summary: '', pr: '', merged_sha: 'h1', deferred: [], agents: RUN.agents, spikes: RUN.spikes,
counts: {agents: RUN.agents, spikes: RUN.spikes}}`. Every scenario of a script's own test file
runs the real `story.js`, or a stub it names, never this child.

Why, test by test (`UT` at the stack's top; none is edited):

| `UT` | What it asserts of a shipped parent | Held by |
|---|---|---|
| 2 | every recorded phase title is in the parent's `meta.phases`; `HM` records a child's titles as the parent's | the child calls no `phase()` |
| 6, 10 | a call that is neither the clerk's nor a spike runner's; every non-clerk prompt begins with its method line | the child's step; in `maintain` the sweeps; in `feature` also `delta` |
| 7 | with every non-clerk agent throwing, the close carries `--outcome failed` | the child swallows its throw; then `wave`: `integration-r1`'s minimal answer gives `no_result`; `verify`: `baseline-r1`'s is M4; `maintain`: a sweep's thunk comes back `null`; `feature`: `delta` throws |
| 10 | the claim and marker assertions | `prelude`'s fourth round exempts a script that reaches no review and whose test file names a test beginning `walls`: each of the four does |
| 13 | `result.spent - result.agents >= 40`, the child replaced by one that throws | P2, and a first `runStories()` call that starts the common answer's `S-1.01` (P7) |

**P2. Two keys and one word.** On every path, beside `counts`: `agents`, the script's own agent
calls (`RUN.agents` less what its `runStories()` calls added), and `spent`, `RUN.agents`. Each
script's key test names both (`res::keys`, v1, `result::paths`, `result::schema`). An argument
that is given and not usable ends the run `failed`, with no step and no clerk call.

**P3. Step names inside `converge(`.** `shipped_lint.step_name_problems` admits
`review-<w>-l<x>-p${…}`, `fix-<w>-l<x>-p${…}` and `arbitrate-l${…}`; a slot is `[A-Za-z0-9_]+` or
one interpolation, so a literal slot takes no hyphen. `wave.js` and `verify.js` write
`` `review-${lens}-l${LOOP}-p${k}` `` and `` `arbitrate-l${LOOP}` ``, `LOOP` the constant 1, `lens`
an agent's name (`adversary`, `security-reviewer`, `ui-reviewer`) or, built first,
`` `holdout-b${i}` ``. The names a run shows are those of the plans' step tables
(`review-security-reviewer-l1-p2`, `review-holdout-b1-l1-p1`, `arbitrate-l1`). Held by `wf-wave`
`lint::names` and `wf-verify` p2.

**P4. `holdoutFindings` options.** `mean_min`, `must_pass_min` and `stddev_max` are named one by
one from `s.config.holdout`: no spread, no default (the prelude throws without one). `seed` and
`contracts` come from the gate's holdout object: `g.holdout` in `wave.js`, `metrics.holdout` in
`verify.js`; `maintain.js` has none. `symptoms` are the evaluators'. Unit and scope: `W`,
`'integration'`; `''`, `'system'`; `'maintain'`, the default.

**P5. Claims.** (a) Reworded at the planning close, as the orchestrating session ruled WW-1 with
WV-1 (`ORDER.md` 9.6). A claim on a finding that a measured check or a scenario score raised is
decided as the tool decides it (`verdicts._measured_review`, as the round
`fix-measured-verdicts` builds it below both units): for a passed round, each such claim of the
loop gets `{key, outcome}`, `resolved` when the round does not raise the finding again,
`not_resolved` when it does: the measurement is the confirmation. Both scripts add the same
lines in `review()`, for the keys a failed gate round or `holdoutFindings` raised in this loop.
A reviewer's finding is still resolved only by a reviewer's `claim_checks`. The scripts'
verdicts are the tool's rebuild (`wf-wave` `lint::rebuild` with `holdoutFixed` and
`holdoutAgain`; `wf-verify` s3 with `holdoutFixed`, `holdoutAgain` and `measuredFixed`). (b) Both scripts pass `holder: true` on their one loop: a scenario finding is
answered by a fix story, so `fix` must be given it. Every claim goes to the round's reviewers; a
claim whose path is `walled()` goes as `{key, resolution, commit}`; the arbiter is shown only
findings that are not walled. Held by `walls` (`wf-wave`) and v16 (`wf-verify`).

**P6. `direct`.** Both scripts pass `direct: <config.revise.note is a non-empty string>` to
`converge` and put the note in each review prompt. In `verify` a `hold` of `release` arrives the
same way and is read the same way: at the cap the person's text stands for the arbiter and one
more round runs. Needed of `survey-build`, not in its plan (WW-4, S3): while a `direct` on
`finding.<W>` or `finding.verify` stands, `config.revise` is `{stage, note}` with its text and
`rounds_used` is at most the cap less one, as `story_unit.build` does for a story. Until then a
run that starts with `rounds_used` at the cap makes no pass and ends `blocked`, `cap`: `gl::spent`,
and v10's last case.

**P7. The batch of `team-claims`.** Its 3.3: "the first `runStories()` call of `wave.js`,
`verify.js`, `feature.js` and `maintain.js` gets `s.units.filter(starts)` in the survey's order,
with `RUN.limits.stories_per_run` as returned"; `starts(u)` is `u.position !== 'delivered' &&
!(u.blocked && u.blocked.open)`. That call is `wf-wave` 3.5 Stories, `wf-verify` 3.4 Stories,
`wf-maintain` 3.4 stage 1 and `wf-feature` 3.4 "Earlier stories"; no script starts a unit before
it, and none reorders the list. `feature.js` also reads `s.elsewhere` (`[{story, holder, at}]`,
absent with team use off): not empty, the run ends `partial` (M7) once that call is in. The cross
test is the consumer's, `X/test_team_claims__wf_<name>.py`; it skips, naming `team-claims` and the
promise, until `U/fixtures/team_claims/batch.json` is on the tree. It runs `node <scenario module>
batch <that file>`: for each case of the fixture, as that file names its units and limits, the
form runs the script in the harness with a survey that answers them and a child that returns a
delivered result, and prints one JSON array, an entry a case, `{started: [<ids in the order the
first call started them>]}`. The test holds each `started` to the first N units that `starts`.

**P8. `repo`.** `wave.js` and `maintain.js` send `--repo` to their surveys (`hub-state` 3.6:
required at a hub, refused in a single project); `wave.js` also gives `{repo}` to its children,
which equals each story's member. `verify.js` and `feature.js` send `--repo` only when it is given
and only so that the survey's refusal (`hub-state`'s M9 at a hub, M1 in a single project) is the
run's, `blocked`; they give no child a `repo`: a story's frontmatter decides. A release answer
that holds `metrics.repos` ends `verify.js` `blocked` with M11 (WV-7).

**P9. One tree, one user at a time.** The jobs of `gate wave`, `gate release` and `gate sweep`
force `.worktrees/_integration` to the head and clean it (`worktrees.set_integration`), and `env
start` runs every product that is no story's there, under no lock the gate takes. So a step that
runs the product starts only when the round's gate job has returned: `wave.js` asks its gate
first; `verify.js` runs the UI reviewer and the evaluators in a second `parallel()`, after
`measured-r<k>`; `maintain.js` runs `scenario-freshness`, `accessibility` and `design-drift` among
the followers, and the relay runs whenever one of them is due, which also gives them the tree on a
first run.

**P10. The `maintain` batch: rows, and the readers of `merge`.** `FR/maintain.py` is
`survey-build`'s and then `hub-state`'s; `wf-maintain` adds rows in `FR/row_maintain.py` and edits
neither. `open_batch` must run after the stories' `merge.<S>` are opened and before `notify`,
which reads `ctx.opened`: `Row("checkpoint", "decide", ...)` when `child_stories` runs after `run`
(`survey-build`'s promise); `Row("checkpoint", "closure", ...)` if at the cut it runs after
`decide`, since rows of one step run in module-name order. In the second case the pointer a closed
`maintain` closure keeps names a story's own decision, which is still open. `apply_batch`, a row
after `begin`, must run before `admit_units`; if `mb::remedy` shows the base admitting units in
the frame's own `begin`, the builder stops and reports it. `merge.maintain` is a decision of kind
`merge` that names no story: the checkpoint's `needs_human` while a story's merge is open, the
route's row 19, the `merge` branch of `unit_outcome`, the restart of `failed_runs` on a merge
settlement and `delivery-governed`'s check 11b must each pass it by (`mb::no_story`).

## 3. For `paths.txt` and the order

No two of the four write one file outside the additive corpus and the generated manifest.

| File (owner) | Unit: hunk or row |
|---|---|
| `GR::_finish`, new `_review_patch` (`gate-release`, closed on the stack) | `wf-verify`: H1, a sanctioned hunk (`metrics.base`, `diff_patch`). `flags-jobs`' row lines and `hub-state` stage 2's refusals and `standing(head=)` are other statements; no order among the three |
| `FR/row_maintain.py`, `U/wf_maintain_project.py`, `U/test_wf_maintain_{rows,batch,seam}.py` (new; `S/` code, outside "workflow files") | `wf-maintain` |
| `FR/maintain.py` (`survey-build`, then `hub-state`) | none of this group. Only if `apply_batch` cannot be a row (P10): a named hunk of `wf-maintain`, and `hub-state` cut After it |
| `TH/cases/ordinary-commands.toml` (additive) | `wf-wave-1` to `-8`; `wf-verify-1` to `-8`; `wf-maintain-1` to `-5`; `wf-feature-1` to `-5` |
| `H/workflow-scripts.toml` (generated) | one row each: `wave`, `verify`, `maintain`, `feature` |
| `X/test_team_claims__wf_{wave,verify,maintain,feature}.py` (new) | each its unit's |
| `U/test_wf_feature_close.py` (new) | `wf-feature`; it replaces `X/test_survey_build__wf_feature.py` |
| `SP/workflows/{wave,verify,maintain,feature}.md`, `SP/topics/wave-script.md` | one unit each; `wave-script.md` is `wf-wave`'s |

**The order.** No After edge inside the group. All four: After `prelude` with its fourth round,
`origin-manifest-r4`, `story-rest` and `survey-build`. `wf-wave` and `wf-verify`: also
`delivery-governed`, `gate-wave`; `wf-verify`: `gate-release`, `verdicts-rest`. `wf-maintain`:
`gate-sweep`, `delivery-governed`. `wf-feature`: `wf-spec`, `importer`; its edge on `survey-build`
is new in `../ORDER.md` 4. `team-claims`, `origin-report`, `origin-refusals` and `hub-state` wait
for none of the four, and none of the four waits for them: the seams are P7's cross tests, `R4`
P4 (u14, u15) and `R4` P5 (markers).

**Bytes shipped,** for the line on `ORCH-20`: about 139,000, 140,000, 153,000 and 165,000, some
597,000 in all, of which four stamped preludes of 124,337 each; H1 adds about 600 to `GR`.

## 4. What the planning close must carry

1. **`hub-state`** (State group). (a) Its `P3REQ-05` part 7, "`verify` once at the hub", is the
   gate's alone: `verify.js` ends `blocked` with M11 on a joined answer until `GH.joined` gives a
   release answer's `metrics` what WV-7 lists (`hub-run`, wave 5). (b) `hub-state` 3.6 makes
   `maintain`'s `project_dir` the member's and keeps the site on `ctx.site`; `FR/row_maintain.py`
   reads `ctx.root`. Until `hub-run` takes it, `survey maintain --repo <r>` at a hub would list
   the hub root's sweeps: `hub-state`'s cross test over that command names this, or its hunk of
   `FR/maintain.py` sets what `frame_row` reads. (c) P8 is the reading of its 3.6 the four scripts
   hold.
2. **`team-claims`** (State group). P7 is its 3.3 as the four scripts keep it; `feature.js` reads
   `elsewhere`, so its shape (`[{story, holder, at}]`, absent with team use off) is now a promise
   to this group.
3. **`survey-build`** (wave 3), at its correction. WW-4 (P6); which step `child_stories` follows
   and where `admit_units` runs (P10); `config.frame.first_release` a boolean for `verify`
   (WG4-workflows-5: no `scope` function is needed).
4. **Findings for other owners,** written in the plans: WW-1 (G3) with WV-1 (G6b, G6a, S3); WW-2
   (W2, G3, G6a); WW-3 (A6a, A6b); WW-4 (S3); WW-5 (B5); WV-3, WV-4, WV-6, WV-7; WM-1 to WM-6;
   WF-1 to WF-5.
5. **The spec round.** `RW` P3's list gains `verify.js` and words `wave.js`'s case as its one
   loop. `SP/workflows/verify.md`: "measured" runs beside the adversary and the security
   reviewer, and the UI review and the scenarios start when it has returned; `repo` is refused by
   the survey; the scope follows `first_release`. `SP/workflows/maintain.md`: the three sweeps
   that run the product follow the measured job. `SP/workflows/feature.md`: `repo` likewise, and
   D3 as widened. Each is written by its unit.
6. **For the user.** Until WW-1 is built, a wave or a verify in which a must-pass scenario or a
   measured check fails once ends with a person's decision even after the fix. Either that is a
   declared limit of both scripts, or WW-1 and WV-1 are cut and landed first and both plans are
   corrected to add the same lines with a rebuild test.
