# Seam review: wave 4, Workflows group

The four plans `wf-wave.md`, `wf-verify.md`, `wf-maintain.md`, `wf-feature.md`, read in full
against each other, against the other groups' plans and resolutions of this wave
(`team-claims.md`, `origin-report.md`, `hub-state.md`, `flags-jobs.md`, `RESOLUTIONS-state.md`,
`RESOLUTIONS-gates.md`), against `../SHARED-FILES.md`, `../ORDER.md` 4 and 6, `ORDER.md` here
(`paths.txt` is not written yet), and against the code: the trunk `1793a9c7` and the stack top
`bed6f074` (`/Users/jmagady/dev2/vsdd-factory-units/plan-base-2`). Paths as `../ORDER.md`; `UT` =
`TW/universal.test.mjs`, `HM` = `TW/harness.mjs`, `PR` = `next/workflow-lib/prelude.js`, `GR` =
`G/gate_release.py`, `FR` = `S/surveys`, `RS` = `RESOLUTIONS-state.md`, `RW` =
`../wave-3/RESOLUTIONS-workflows.md`. A line number is the stack top's.

Where this review cites the unfinished code of a unit in flight (`survey-build`), it does so to show
a risk, never as that unit's promise; the promise is its plan.

## 0. What was checked, and the short answer

The four scripts are the first parents that ever ship: `UT` 13's loop over "the shipped workflows
whose roster row calls story" has never run on a real script (its comment says so), and `UT` 2 and
`UT` 7 have only met `story.js`, which starts no child. Run by hand against the stack's `UT`, `HM`
and `PR`, three of the four plans fail universal tests as written; `wf-wave` alone planned for them
(its D7 and 3.3). That is the main finding of this review (WG4-workflows-1 to -4).

Beyond the universal tests: `wf-verify` reads a survey key no provider promises (-5); the two
measured scripts take opposite rules for a claim on a measured finding (-6) and for `direct` (-7);
three seams with the State group are unplanned (verify at a hub, `repo` for verify and feature, the
team-claims batch in `feature.js`: -8 to -10); two scripts run a gate job beside steps that use the
tree the job resets (-11); and the maintain batch's checkpoint row depends on an order of rows the
provider's promise and its code disagree on (-12).

No two of the four plans write the same non-additive file. They can be built at the same time once
the rulings below are written into them (section 3).

## 1. Findings

| Id | Severity | Plans | One line |
|---|---|---|---|
| WG4-workflows-1 | blocker | wf-feature | `feature.js` cannot pass `UT` 6, 7, 10 or 13 under its own profile |
| WG4-workflows-2 | major | wf-verify, wf-feature | `UT` 13 reads `result.spent - result.agents`; neither result carries them |
| WG4-workflows-3 | major | wf-verify, wf-maintain | `UT` 2: the toy child's phase `Work` lands in the parent's phase list |
| WG4-workflows-4 | major | wf-verify | `UT` 7: D11 ends a run whose child threw `partial`, never `--outcome failed` |
| WG4-workflows-5 | major | wf-verify | The survey's `scope` (full, delta) is promised by no unit for `verify` |
| WG4-workflows-6 | major | wf-verify, wf-wave | A claim on a measured finding: opposite rules in the two scripts, one tool change written twice |
| WG4-workflows-7 | major | wf-verify, wf-wave | `direct` after a cap: wave plans it, verify gives the person's answer no round |
| WG4-workflows-8 | major | wf-verify | `verify` at a hub: the joined release result lacks every key `verify.js` reads |
| WG4-workflows-9 | major | wf-feature, wf-verify | `repo` for feature and verify is refused by hub-state; feature's promise to hub-state contradicts hub-state 3.6 |
| WG4-workflows-10 | major | wf-feature, wf-wave, wf-verify | team-claims' promise names `feature.js`; feature does not keep it; three consumers write no cross test |
| WG4-workflows-11 | major | wf-verify, wf-maintain | A gate job that resets `.worktrees/_integration` runs beside the steps that run the product there |
| WG4-workflows-12 | major | wf-maintain | The batch's checkpoint row reads decisions a row of the same step may open after it; the fallback collides with hub-state in `FR/maintain.py` |
| WG4-workflows-13 | minor | wf-wave, wf-verify | Step-name form: a literal slot takes no hyphen; one interpolated form for both |
| WG4-workflows-14 | minor | wf-wave, wf-verify | `holdoutFindings` options built two ways |
| WG4-workflows-15 | minor | wf-verify, wf-wave | `holder: true` beyond `RW` P3's list; the claim of a walled-path finding |
| WG4-workflows-16 | minor | all four | A bad argument ends `blocked` in wave, `failed` in the other three |
| WG4-workflows-17 | minor | wf-wave, wf-verify | Findings written twice under two ids |
| WG4-workflows-18 | minor | all four | For `paths.txt` and the cut: `GR`'s three editors, `row_maintain.py`'s ground, the base, the bytes |
| WG4-workflows-19 | minor | all four | `origin-refusals`' P5 rules bind every seam test that runs `bin/vsdd`; no plan cites them |
| WG4-workflows-20 | minor | wf-feature | "After `survey-build`" with a cross test "written, not run" |
| WG4-workflows-21 | minor | wf-maintain | Two edges: a run of researcher sweeps alone cannot close; `row_maintain` at a hub reads the hub's root |
| WG4-workflows-22 | minor | wf-maintain | `merge.maintain` is a `merge` decision with no story; no test shows each merge reader passes it by |

### WG4-workflows-1 (blocker): `feature.js` cannot pass the universal tests under its profile

**Problem.** `wf-feature` 7 says universal tests 1 to 13 run on `feature.js` by its profile
`UNIVERSAL = {args: {request: 'r'}, text: 'r', free: 'request'}`, and section 4 says that under the
stubs "`delta` ends `blocked` and `FJ` reaches no review". It never gets to `delta`:

- The profile has no `survey`, so the survey answer's `config` is `HM.surveyConfig()`, which holds
  no `frame` (`HM` 39 to 44). R4 ("outside `amend`, no `config.frame.request` that passes
  `safe()`: `end('blocked')`, M6") fires after the survey, so the run makes two clerk calls and
  nothing else. `UT` 6 fails (`run.calls.some(c => c.agentType !== clerk)`, `UT` 374 to 379, with
  the export message); `UT` 10 fails at "the run stopped at its survey" (`UT` 636), which the
  fourth round of `prelude` does not exempt (its ruling exempts the claim and marker assertions
  "and from no other", `launch/widen-prelude-r4.json`); `UT` 7's thrown-agent half fails, because
  R4 closes `blocked`, not with `--outcome failed` (`UT` 488 to 509).
- `UT` 13 (`UT` 759 to 818) runs every parent with `okStub` and a throwing child and asserts
  `result.spent - result.agents >= 40`. `feature.js` starts no child under any profile: with a
  frame, `delta` is `gated(..., 'route')` and the stub's gate entry is `green` (`UT` 74, 95), so
  `gated()` returns `blocked` after its attempts (`PR` 4062 to 4067); without `delta` in `done`
  (the stubs answer `done: []`, `minimal()`), the route relay's answer is `minimal(ROUTE)`, whose
  `route` is `''`, R6. And the result carries neither `spent` nor `agents` (3.2), so the assertion
  reads `NaN >= 40` (WG4-workflows-2).

**Resolution.** (a) The profile gains `survey: (s) => ({...s, config: {...s.config, frame:
{request: 'CR-1', amendment: false, baseline: ''}}})`, built with `surveyConfig()` as `RW` P1
asks. (b) D3 is widened to its own reason: the survey's live units (admitted in an earlier run of
this cycle) are delivered before `delta` and the route relay, chores first in `READY`'s order, then
the rest; neither needs the route, and the units exist only after an earlier run drafted them. Then
`UT` 13's child runs. (c) The profile names a child (`children: {'vsdd-factory:story': ...}`, made
by `HM.stampedTempWorkflow`) with no `phase()` call whose one step catches its own agent's throw and
returns a delivered story's result, so that under `UT` 7 the run reaches `delta`, whose throw
closes with `--outcome failed` (WG4-workflows-4 gives the reason; the same child serves -3). (d)
The result gains `agents` and `spent` (WG4-workflows-2). If (b) is refused, `UT` 13 needs an
exemption measured as `WB-wf-ingest-1`'s ruling measures test 10's (no child started under the
stubs, and the script's own test file names a test of the child's charge): `UT` is closed this wave
but for `origin-report`'s hunk, so that would be a round of `prelude` cut before `wf-feature`.

### WG4-workflows-2 (major): `UT` 13 reads two keys only two of the four results carry

**Problem.** `UT` 13 asserts, for each shipped parent, `shippedParent.result.spent -
shippedParent.result.agents >= 40` (`UT` 813 to 816), the convention of `toys/toy-build.js` 4382
(`outcome.spent = RUN.agents`, `outcome.agents` the script's own). `wf-wave` 3.3 and `wf-maintain`
3.2 carry both (`agents` the script's own steps, `spent` `RUN.agents`). `wf-verify` 3.2 ("on every
path `workflow`, `subject`, `status`, `summary`, `progress`, `decisions`, `next`, `counts`,
`verdicts`") and `wf-feature` 3.2 (`{workflow, subject, status, summary, route, stories,
verdicts, counts}`) carry neither, and their `res::keys`-style tests would pin the shape without
them. `wf-wave`'s report even lists this as a same-wave need of the other three.

**Resolution.** One rule for the four parents, written into each plan's result section: `agents`
is the script's own agent calls, `spent` is `RUN.agents` (children's charge included), both on
every path, beside `counts`. `wf-verify` 3.2 and `wf-feature` 3.2 gain the two keys, and each
plan's key test names them.

### WG4-workflows-3 (major): `UT` 2 and the toy child's phases

**Problem.** `HM`'s `sandbox.phase` pushes every `phase()` title into one shared list, a child's
included, and `UT` 2 asserts every recorded title is in the parent's `meta.phases` (`UT` 244 to
246). The child there is `toys/toy-story.js` unless the profile names one (`UT` 241), and the toy
calls `phase('Work')` and `phase('Close')` (`toy-story.js` 4298, 4318). `verify.js` (phases Survey,
Stories, Gate, Review, Fix, Close) and `maintain.js` (Survey, Resume, Sweeps, Fixes, Close) both
start the survey's unit `S-1.01` (the common answer, `UT` 44 to 47; neither profile drops it) and
neither profile names a child, so `Work` is recorded and `UT` 2 fails for both. `wf-wave` saw it
(D7: a stamped temporary child with no `phase()` call; WW-5 asks `HM` to keep a child's phases
apart); `wf-feature` passes only because it starts no child (WG4-workflows-1).

**Resolution.** Each parent's `UNIVERSAL` names its own stamped, phase-free child, made by
`HM.stampedTempWorkflow` under `fs.mkdtempSync` and removed at exit, as `wf-wave` 3.7 describes;
the plans of `wf-verify` (3.5) and `wf-maintain` (2, the scenario module) say so. WW-5 stays the
one finding for B5.

### WG4-workflows-4 (major): `UT` 7 against `wf-verify` D11

**Problem.** `UT` 7's second half runs every shipped script with every non-clerk agent throwing and
asserts the close carries `--outcome failed` (`UT` 488 to 509). In `verify.js` the first non-clerk
work is the child: whether the toy or a `wf-wave`-style child (one gated step), its agent throws,
`workflow()` rethrows (`HM` 358 to 366), `runStories` returns it `lost`, `failed` (`PR` 4109 to
4127), and 3.4 ("a result not `done` ... `partial`, M8; no gate call") with D11 ("a child that
failed leaves `partial`") closes without the flag. `wf-wave` passes because it goes on to the gate
after a failed child, and `wf-maintain` because its sweeps follow.

**Resolution.** Keep D11, and give `verify.js` the child of WG4-workflows-1 (c): its one step
catches its own agent's throw and returns a delivered result, so under `UT` 7 the run reaches the
baseline relay, whose `minimal()` answer (`passed` false, no finding) is M4, `failed`. The same
child answers `UT` 2 (-3), and `UT` 13 replaces it with its own throwing child, so the charge is
still measured. Say in `wf-verify` 7 that `UT` 7 is held this way.

### WG4-workflows-5 (major): `verify.js` reads a `scope` no unit promises

**Problem.** `wf-verify` reads `scope` (`full` or `delta`) from the survey and, with a review due,
ends `failed`, M3 for anything else (3.4; tests v6, s1). On the stack the survey's `scope` is the
frame module's `scope(ctx)`, else `""` (`FR/steps.py` 295 to 296). `survey-build`'s promise for
`verify` (its 3.1 table; `../wave-3/RESOLUTIONS-state.md` P2) is `config.frame = {route,
first_release, required}` and names no `scope` function; no other plan gives one. So every verify
run that launches a review would end `failed`, M3, once `survey-build` is in the base, and s1 fails
at the cut.

**Resolution.** Read the scope from what is promised: `config.frame.first_release` true is `full`,
false is `delta` (the delta needs a patch only after a first release), typed as the plan types
`required`; v6 and s1 read that key. Or, if the scope must be the survey's, `survey-build`'s
correction adds `scope(ctx)` to `FR/verify.py` with its test, and `wf-verify` 4 cites that promise.

### WG4-workflows-6 (major): a claim on a measured finding, ruled two ways

**Problem.** The tool resolves no claim on a finding raised by a measured check or a scenario score
(`S/verdicts.py::_measured_review`: claim checks come only from the reviewers' records). `wf-wave`
keeps the script to that (its 1.3, `gl::holdout_cap`: such a finding stays open to the cap; WW-1
asks the tool and then the script for the rule). `wf-verify` D9 builds the rule in the script now
(a claim in `measured` is `resolved` when the next passed round does not raise it), and its spec
edit (d) writes it into `verify.md`, while WV-2 asks the tool for it. So: the script's verdict and
the tool's rebuild differ in exactly that case (the checkpoint keeps `verify` open; the run says
M2), the seam test s3 dumps `clean`, `reviewFixed` and `holdoutCap` and leaves that case out,
`wave.md` and `verify.md` would state opposite rules for one function, and WW-1 and WV-2 are one
change of `_measured_review` under two ids. The wave-4 `ORDER.md` row for this group asks for one
reading of what each gate result means.

**Resolution.** One rule and one finding. Either the tool's half (one ledger entry, owner G3, the
text of WV-2, with WV-1's `_cut_findings` keeping `repro` in both gates) is cut and landed before
`wf-verify`, and both scripts add the same lines, each with a test that `verdicts.rebuild` agrees;
or `wf-verify` holds to the tool's current rule as `wf-wave` does (D9's line and spec sentence (d)
go; its v13 becomes "stays open to the cap") until that entry is built. The second keeps the units
independent; the open question for the user in `wf-wave` 8 then covers both.

### WG4-workflows-7 (major): `direct` after a cap

**Problem.** Decision kind `finding` opens at a capped loop and its `direct` "means exactly one more
round with the guidance" (`SP/tables/decision-kinds.toml`). `PR`'s `converge` grants that extra
round only inside the run that reaches the cap: with `used` already at the cap the `while` never
runs and the verdict is `blocked`, `cap` at once (`PR` 4184). `wf-wave` passes `direct` (D6) and
asks `survey-build` to hold `rounds_used` at the cap less one while a `direct` stands (WW-4, "wanted,
not in `SB`"), as `story_unit.build` does for a story (`RW` P4). `wf-verify` reads
`config.revise.note` into the prompts but passes no `direct` and asks nothing, so after `decide
finding... direct -- <text>` the next verify run reviews nothing and reopens the same decision.

**Resolution.** `wf-verify`'s `converge` call gains `direct: <a revise note of a finding decision
stands>`, as `wf-wave` D6; WW-4 becomes one finding for both frames (S3: `rounds_used` for `wave`
and `verify` held to the cap less one while a `direct` stands); a v-test like `gl::direct`. Until
WW-4 is built both plans name the same meanwhile test (`gl::spent`).

### WG4-workflows-8 (major): `verify` at a hub

**Problem.** The cross-group list of `ORDER.md` 2 names "`verify` run once at a hub (`P3REQ-05`)
against `wf-verify`'s `verify.js`". `hub-state` 3.8 runs `gate release` over `every` member and
answers `GH.joined(results, head)`: `passed` when all are, `sha` `SH.head`, `metrics.repos`,
failures prefixed. `verify.js`'s `usable()` needs `gate: release` and `metrics.required` an array,
and reads `metrics.needs`, `holdout_batches`, `holdout`, `base` and (H1) `diff_patch`; none is in
the joined answer, so every hub verify ends `failed`, M4 at its first gate call. `hub-state` claims
`P3REQ-05` part 7 ("`verify` once at the hub") as built; `wf-verify` says "no code crosses, no
cross test"; its tree line `<dir>/.worktrees/_integration` is one member's at a hub.

**Resolution.** `hub-state` 3.8 states what `joined` gives a release answer's `metrics` (the union
of `required`; `needs` true where any member's is; one rotation's `holdout` and batches; `base`,
and a patch per member or none) and `wf-verify` writes `X/test_hub_state__wf_verify.py` over it;
or, if that is `hub-run`'s (5), `verify.js` refuses a hub answer (`metrics.repos` present) with a
named message instead of M4, and `hub-state`'s part 7 is recorded as the gate's alone.

### WG4-workflows-9 (major): `repo` for feature and verify against hub-state 3.6

**Problem.** `hub-state` 3.6: `--repo` is required for `wave` and `maintain`, optional for
`ingest`, `multi` and `spike`, and refused (M9, "runs once at the hub") for every other frame,
`feature` and `verify` included; in a single project it is M1; and a story's `repo` is the story's
own, "one given must equal it". `wf-verify` sends `--repo` when given (row 2, v2, v3) and
`wf-feature` promises hub-state "`--repo <r>` rides on the survey command and `repo` in each child's
arguments" (its 3.6 "For other groups", tests `args::forms`). After `hub-state` both arguments can
only produce a refusal, and a feature change whose stories sit in two members would have every
child given one member's name.

**Resolution.** `feature.js` and `verify.js` drop `repo` (or keep it only to relay M9's text, said
so), pass no `repo` to children (a story's frontmatter decides, as `hub-state` 3.6 says), and
`wf-feature`'s line to hub-state is rewritten. `wave.js` and `maintain.js` keep sending `--repo` to
their surveys; `wave.js`'s `{repo}` to children equals the stories' member and may stay.

### WG4-workflows-10 (major): team-claims' batch in `feature.js`, and the missing cross tests

**Problem.** `team-claims` 3.3 promises the Workflows group that "the first `runStories()` call of
`wave.js`, `verify.js`, `feature.js` and `maintain.js` gets `s.units.filter(starts)` in the
survey's order, with `RUN.limits.stories_per_run` as returned", and says the cross test is the
consumer's, `X/test_team_claims__wf_<name>.py`, over `batch.json`. `wf-feature` lists no wave-4 need
and starts chores one row at a time in `READY`'s order, then the rest. Its answer row also takes a
story held `elsewhere` out of `units`: a chore held by another clone, its readiness step already in
`done`, leaves no live chore for its row, so `feature.js` passes to the next row and delivers the
change's own stories while that chore is undelivered, which is the order D2 exists to keep
(`P3REQ-02`). `wf-wave` and `wf-verify` keep the promise but write no cross test ("no code crosses,
no cross test"); only `wf-maintain` writes one.

**Resolution.** `wf-feature` takes the promise: its first `runStories()` call, or a statement that
its batches are a subsequence of the claimed first N in the survey's order, with the cross test;
and a run whose `elsewhere` holds a chore of a need ends `partial` naming it instead of passing the
row. `wf-wave` and `wf-verify` each write `X/test_team_claims__wf_<name>.py` over `batch.json`, as
`wf-maintain` does.

### WG4-workflows-11 (major): the gate job and the product share one tree

**Problem.** `gate release`'s job (`GR._measured`, 723 to 734) and `gate sweep`'s
(`../wave-3/gate-sweep.md` 3.1 (4)) call `worktrees.set_integration(root, H)`: `git checkout
--force --detach H` and `git clean -fd` in `.worktrees/_integration` (`S/worktrees.py` 346 to 356).
`env start` runs every product that is not a story's in that same tree (`G/env.py` 121 to 130) and
takes no lock the gate takes. `wf-verify` runs `measured-r<k>` in the same `parallel()` as the
evaluators and the UI reviewer, which start the product there (D5, as `verify.md` says);
`wf-maintain` runs `gate sweep` in the same `parallel()` as `scenario-freshness`, `accessibility`
and `design-drift`, which do the same (3.4, step 2), and on a first run that tree does not exist
until `gate sweep` makes it (its WM-4). A product can start while the tree is forced and cleaned,
or lose the untracked files it wrote. `wave.js` asks its gate first and reviews after.

**Resolution.** `wf-maintain`: the three product sweeps join the followers' `parallel()`, after the
relay; that also answers WM-4 whenever a tree row is due (the relay made the tree), and leaves WM-4
for a run with no such row. `wf-verify`: the evaluators and the UI reviewer start after
`measured-r<k>` returns (the adversary and security reviewer may stay beside it), which is a change
to `verify.md`'s "beside the reviewers" for those two; or the gate leaves a tree already detached at
`H` uncleaned, which is a hunk of `GR` (G6b) to name in `paths.txt`.

### WG4-workflows-12 (major): the maintain batch and the order of checkpoint rows

**Problem.** `open_batch` is `Row("checkpoint", "decide", ...)` and reads the waiting stories' open
`merge.<S>` decisions. `survey-build`'s promise opens them in its row `child_stories` "after `run`"
(its 3.2), which comes before `decide` (`FR/__init__.py` 46 to 49): that works. The unfinished code
of `survey-build` registers `child_stories` after `decide` (`row_units.py`), and `FR._load` runs the
rows of one step in module-name order (`FR/__init__.py` 125 to 150), so `row_maintain` would run
first and find nothing to batch. `wf-maintain` D3 foresees this and then moves the two calls into
`FR/maintain.py`'s step hooks; `hub-state` stage 1 has a hunk in `FR/maintain.py` too (`RS` 3,
P11), and neither plan nor `paths.txt` orders the two. The same holds for `apply_batch` (survey,
after `begin`) if the frame admits its units in its own `begin`.

**Resolution.** Settle at `survey-build`'s correction which step `child_stories` follows and where
`admit_units` runs. If `child_stories` is after `decide`, give `open_batch` the step `closure`
(after `decide`, before `notify`, which still reads `ctx.opened`), so `FR/maintain.py` stays
`hub-state`'s alone; only if no row can serve, name both hunks of `FR/maintain.py` in `paths.txt`,
`hub-state`'s second and cut After `wf-maintain`.

### WG4-workflows-13 (minor): one form for the step names inside `converge(`

`shipped_lint._SLOT` is `([A-Za-z0-9_]+|\$\{[^}]*\})` (1037): a literal slot takes no hyphen and
the `p` slot must interpolate. So the literals `review-security-reviewer-l1-p${k}`,
`review-ui-reviewer-l1-p${k}`, `review-holdout-b${i}-l1-p${k}` and `arbitrate-l1` fail
`step_name_problems`; they pass only as `` `review-${lens}-l${LOOP}-p${k}` `` and
`` `arbitrate-l${LOOP}` ``, the form `wf-verify` D2 writes. `wf-wave` 3.4 and D2 list the expanded
names without the form. Resolution: `wf-wave` D2 states `wf-verify`'s form, the lens or the batch
(`` `holdout-b${i}` ``) in one interpolation, with the lint test named.

### WG4-workflows-14 (minor): `holdoutFindings` options

`wf-wave` D8 names the three thresholds from `s.config.holdout` and forbids spreading `g.holdout`
(its break "Spread `g.holdout` last"); `wf-verify` passes `{...s.config.holdout, ...metrics.holdout,
scope: 'system', symptoms}`; the tool spreads the round's `holdout` over the configuration
(`_measured_review`: `opts.update(round_entry.get("holdout"))`). The value is the same while a
round's `holdout` holds only `seed` and `contracts`. Resolution: one reading, written once (D8's,
which the throw of `holdoutFindings` already backs), and `wf-verify`'s call names the three
thresholds and `seed`, `contracts` as `wf-wave` 3.5 does.

### WG4-workflows-15 (minor): `holder: true` and the claim of a walled-path finding

`RW` P3 names who passes `holder: true` ("`wave.js` for its holdout loop (wave 4). Nobody else");
`wf-verify` D6 passes it too, and `wf-wave` passes it on its one loop, every reviewer's. With
`holder`, `converge` gives a walled-path finding a claim carrying its location (`PR` 4238),
so a path under `.factory/holdout/` reaches the next reviewer. `wf-wave` 3.4 strips such a claim to
`{key, resolution, commit}`; `wf-verify` does not say. Resolution: `wf-verify` takes `wf-wave`'s
sentence and `walls` test case; `RW` P3's list gains `verify.js` and reads "the wave's loop" in the
spec round.

### WG4-workflows-16 (minor): the word for a bad argument

A bad argument ends `blocked` with no step in `wf-wave` (M0) and `failed` in `wf-verify` (M7),
`wf-maintain` (A) and `wf-feature` (R1). The main session reads the word. Resolution: one word for
the four (`failed`, which three use and `story.js`'s nearest path gives), written in each path table.

### WG4-workflows-17 (minor): findings written twice

WW-3 and WV-5 are one edit: the `When` lines of `methods/{security-review,ui-review,holdout-eval}.md`
plus `review-wave` and `review-system`, owner A6a, A6b. WW-1 and WV-2 are one change
(WG4-workflows-6); WW-4 and WG4-workflows-7's request one finding of S3; WW-5 and
WG4-workflows-3 one change of `HM` (B5). Resolution: the close merges each pair under one id before
the builders write their outcome files.

### WG4-workflows-18 (minor): for `paths.txt`, the cut and the size cap

- `GR` has three editors this wave: `flags-jobs` (its row lines), `hub-state` stage 2 (the hub and
  `--repo` refusals, `standing(head=)`), and `wf-verify`'s H1 in `_finish` (`metrics.base`,
  `diff_patch`, `_review_patch`). The statements are disjoint; `paths.txt` names H1 as a sanctioned
  hunk of `wf-verify` (the plan's first option: `gate-release` is closed on the stack, and a round
  cut before `wf-verify` would put it in order behind that round). `diffpatch.write_patch(project,
  subject, base, head, *, tree)` exists as H1 calls it.
- `FR/row_maintain.py` and its three test files are `S/` code, outside "workflow files" (`../ORDER.md`
  4); `paths.txt` gives them to `wf-maintain` (its open question 2), and `FR/maintain.py` follows
  WG4-workflows-12.
- The base the four are cut from must hold `prelude`'s fourth round and `origin-manifest-r4`
  (`STACK-origin-manifest-1`: at `bed6f074` `test_origin_manifest_build.py` expects the one script
  `story`, and a doctor case used the name `wave`); no plan's "Before" list names the second.
- Bytes: about 139,000, 140,000, 153,000 and 165,000, some 597,000 in all (four stamped preludes of
  124,337), for the close's line on `ORCH-20`.

### WG4-workflows-19 (minor): `origin-refusals`' P5 rules and the seam tests

Once `origin-refusals` is below them, `dispatch.main` refuses a run command whose caller's marker
is not judged shipped (exit 2, `RS` P5 rule 2; `RESOLUTIONS-gates.md` Q7), and markers come only
from `CM.write` or the closed builders. Every seam test of the four (`seam::commands`, s1 to s5,
`seam::run`, `mb::remedy`, `seam::route`, `IT`) runs `bin/vsdd` or `dispatch.main` as the clerk;
none cites P5. They pass if they take their caller from `survey_plan_project.caller_key` or
`story_ready.write_caller`. Resolution: each plan's section 7 names the builder its caller comes
from; a unit cut before `origin-refusals` lands meets the refusal at the stack's replay otherwise.

### WG4-workflows-20 (minor): `wf-feature`'s need of `survey-build`

N1 is "Asked: After `survey-build`" and the plan writes `X/test_survey_build__wf_feature.py`,
"written, not run". After makes it a test the builder runs in its own tree, not a cross test, and
`../ORDER.md` 4 lists no `survey-build` among `wf-feature`'s After units. Resolution: the close adds
`survey-build` to that row and the test moves to `U/` and runs (or the need stays a promise and the
cross test is named in `ORDER.md` 6).

### WG4-workflows-21 (minor): two edges of the maintain frame

(1) `survey-build` closes `maintain` on a done `sweep-data` record or `GS.sweep_data` (its 3.2). A
run asked for `risks-and-assumptions` alone starts no relay (it needs nothing of it) and its
researcher returns no sweep data (WM-5), so nothing closes the cycle; `wf-maintain` 5.1 has no row
for it. Either such a run also runs the relay, or the result says the run cannot close and why.
(2) `row_maintain.frame_row` reads `ctx.root` (catalogue, tree, `factory.toml`); at a hub,
`hub-state` 3.6 makes `maintain`'s `project_dir` the member's and keeps the site on `ctx.site`. A
line in `wf-maintain` 1.3 hands that to `hub-run`, with a test that a hub frame is refused or read
from the site.

### WG4-workflows-22 (minor): `merge.maintain` among the `merge` readers

`merge.maintain` is a decision of kind `merge` whose subject names no story. `survey-build`'s
readers (the checkpoint's `needs_human` while a story's merge is open, the route's row 19, the
`merge` branch of `unit_outcome`, the restart of `failed_runs` on a merge settlement) and
`delivery-governed`'s check 11b read merge decisions; the unfinished code reads them by
`merge.<story>`, which would pass the batch by, but no test says so. Resolution: `mb::faults` or a
seam test asserts, through the real survey and checkpoint, that the batch is listed once among the
open decisions and is read as no story's.

## 2. What the plans' open questions turn on, from the seam

- `wf-verify`, H1: a sanctioned hunk of `paths.txt` (WG4-workflows-18). Measured findings:
  WG4-workflows-6. Scope of a full review and `only`: no seam objection.
- `wf-wave`, WW-1: the same question as WG4-workflows-6; WW-2's taker needs `WF/story.js`, which
  `team-delivery` (6) owns by `../ORDER.md` 4, so the remainder of `P3OPS-22` waits for it.
- `wf-maintain`, the frame keys and WM-4: WG4-workflows-18 and -11.
- `wf-feature`, the probe of `config.frame` through a relay: no probe is needed for the harness
  (an open object keeps its keys, platform items 37 and 103, and `spec.js`'s profile already rides
  `config.frame`); the universal profile must carry it (WG4-workflows-1).

## 3. Building the four together

No two of the four write the same file outside the additive corpus
`TH/cases/ordinary-commands.toml` (entry names disjoint) and the generated
`H/workflow-scripts.toml` (one row each, rebuilt by every sync). Inside the group there is no After
edge: each reads the others only through the shared rulings above. So all four can be built at the
same time, each from its corrected plan, once:

1. the rulings of WG4-workflows-1 to -4, -6, -7, -13, -14 and -16 are written into every plan they
   touch, because each is one reading the four scripts must share;
2. the base holds `prelude`'s fourth round and `origin-manifest-r4`.

The order that remains comes from outside the group:

- `wf-wave` and `wf-verify` after `story-rest`, `survey-build` (corrected for WG4-workflows-5 or
  with `wf-verify` reading `first_release`), `delivery-governed` and `gate-wave`; `wf-verify` also
  after `gate-release`, and after a `fix-gate-release` round only if H1 is made there.
- `wf-maintain` after `gate-sweep` and `survey-build`; if WG4-workflows-12 ends in a hunk of
  `FR/maintain.py`, `hub-state` is cut After it.
- `wf-feature` after `wf-spec`, `story-rest`, `prelude`, `importer` and, by its own N1,
  `survey-build` (WG4-workflows-20).
- If the tool's half of WG4-workflows-6 is chosen, that G3 entry lands before `wf-verify`.
- `team-claims`, `origin-report` and `hub-state` are not After any of the four; the cross tests of
  WG4-workflows-8 and -10 run when both sides are on one tree.
