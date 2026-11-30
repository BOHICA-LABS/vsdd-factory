# Unit plan: `wf-verify` (wave 4, package W7, the `verify` half)

Brief `SP/packages/W7.md`; spec `SP/workflows/verify.md`. Base: trunk
`1793a9c7`, stack top `bed6f074`. Paths as `../ORDER.md`; `SP` =
`rewrite/spec`; `VJ` = `WF/verify.js`; `SC` = `TW/verify_scenario.mjs`; `VT` = `TW/verify.test.mjs`;
`SS` = `WF/story.js`; `PR` = `next/workflow-lib/prelude.js`; `GR` = `G/gate_release.py`; `W3` =
`../wave-3`; `SB` = `W3/survey-build.md`; `RW`, `RS` = `W3/RESOLUTIONS-{workflows,state}.md`; `O3` =
`W3/ORDER.md`.

**Planned against.** Code, at the stack top: section 4's first paragraph, `SS`, the harness.
Promises: `survey-build` (`SB` 3.1 to 3.3, 3.5, 3.7; `RS` P2; `O3` 9.4); `story-rest` 3.1;
`prelude`'s fourth round (test 10 exempts a script that reaches no review and names a test
`walls…`); in this wave `team-claims.md` 3.3, `hub-state.md` 3.6 and 3.8. `RX` =
`RESOLUTIONS-workflows.md` here: its P1 to P9 are part of this plan; `R4` = `RESOLUTIONS-state.md`.

## 1. Scope

**1.1 Built.** `VJ` whole: survey; the cycle's open fix stories; rounds of the release gate, the
reviews and the hidden scenarios, converged with fix stories and arbitration; `only`; close. Its
tests, eight corpus entries, `verify.md`. One hunk in `GR`.

**1.2 Already there.** Nothing of W7.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `release.js`; `CL-R4` part 2 | `wf-release` (5); `release` (4) | - |
| A hub (`P3REQ-05`) | `hub-state` (4); `hub-run` (5): WV-7 | `--repo` only relays the survey's refusal, `blocked` (v3); a joined gate answer (`metrics.repos`): `blocked`, M11 (v9) |
| The delta's patch in the gate's result | G6b: H1, this unit's hunk | M5, `blocked` (v7) |
| Fix stories for a failed gate round; a claim on a measured finding | G6b: WV-1; G3: WW-1 | M6, `blocked` (v9); open to the cap (v13) |
| One review a subsystem in full scope | S3, G3: WV-4 | one review of the whole tree (v6) |

**1.4 Ordinary use.** Rows 1 to 8 through the harness on the shipped `VJ`; row 9 through the real
hook runner. The unit reads no shell text.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:verify`, every wave closed | baseline; measured beside the adversary; the product reviews after; converged | v1 |
| 2 | `/vsdd-factory:verify cycle=c-2`, typed or an object | one survey command | v2 |
| 3 | Fix stories an earlier run left; the command after a kill | delivered first; round 1 with `used` | v4, v10 |
| 4 | A reviewer's finding; a failing check; a scenario under its floor | a fix story, the gate again, the claim checked | v9, v10, v13 |
| 5 | Each route; each scope; a `hold` note; a `direct` | the round's reviews; the scope's inputs; the note; one more round | v8, v6, v5, v10 |
| 6 | A reviewer asks for an experiment | a spike, then the step again | v12 |
| 7 | `/vsdd-factory:verify only=perf,ui` | measured and reported; no review | v14 |
| 8 | Refused: an unread word; a refused survey (`repo=` too); the cap; a fix round that does not fit or delivers nothing | `failed`, M7; `blocked`; never closed as done | v2, v3, v10, v11 |
| 9 | The clerk's commands; `env start` of two reviewers | pass | `wf-verify-1` to `-8` |

## 2. Files

**New.** `VJ`; `SC` (3.5; `RW` P1); `VT` (v1 to v16); `T/lint/test_verify_workflow.py` (p1, p2);
`U/test_wf_verify_seam.py` (s1 to s5); `X/test_team_claims__wf_verify.py`. No `.mjs` file holds a
prelude marker string.

**Extended.** `TH/cases/ordinary-commands.toml` (`where = "root"`; each `vsdd -C {root}
...`): `wf-verify-1` to `-6`, as the clerk, 3.3's commands with `c-1`, `r-1` and round 1, the close
with and without `--outcome failed`; `-7`, `-8`, `env start --subject c-1 --json` as the
holdout-evaluator and the ui-reviewer. One the base blocks is reported.
**H1, this unit's hunk** in `GR`, by a line of `paths.txt`: in `_finish`, after
`metrics["proven"]`, `output["metrics"]["base"] = base` and
`output["diff_patch"] = _review_patch(root, cycle, base, head)`; the new `_review_patch` returns
`diffpatch.write_patch(root, cycle, base, head, tree=worktrees.integration_path(root))`, or `""`
when git or the store refuses. **Story-path statements changed.** None.

**Generated** (`tools/build.py`): the stamped region of `VJ`; its row of `H/workflow-scripts.toml`.
**Bytes shipped:** about 140,000: 124,337 of stamped prelude, about 15,000 of its own, 115 in the
manifest, 600 for H1.

**Spec files.** `SP/workflows/verify.md`: (a) 3.3's steps by name, and a part "arbitration"; (b)
"adversarial": "One review a round: of the whole tree in full scope, of the delta otherwise. One a
subsystem waits for the survey to name them."; (c) Arguments: D10, "any other word is refused",
"`repo` is refused by the survey"; (d) under "Checks in each round": D8, D4 and `RX` P6 as
sentences, and D5: measured runs "beside the adversary and the security reviewer; the UI review and the
scenarios start when it has returned"; (e) "Fix rounds": 3.3's command, and "a round in which no
fix story is delivered ends the run `partial`"; (f) "Required checks": after "all that apply", ";
a maintenance cycle (no route), all that apply, in delta scope" (`CL-R4`); the paragraph is the
home of each route's verify (`AU-P2-05`); `trivial` is the spec round's; (g) the "Blocking when"
bullets of `baseline` and `measured` become "Blocking when: as [[command:gate-release]] defines
it." (`AU-S2-01` part 5); (h) "Ends": M2.

**Not touched.** `workflow-lib/*`, the harness, the universal tests, the toys, `SS`, `tools/*`,
agent and method files, every `.py` but H1. **Test support.** The
harness; `U/{survey_build_project,release_project,delivery_governed_fixtures,
verdicts_rest_fixtures}.py`; one project path holds a space and `é`.

## 3. Interfaces this unit provides

**3.1 Starting a run.** `/vsdd-factory:verify [only=<a,b>] [cycle=<id>] [repo=<name>]`, or
`Workflow` with `name: "vsdd-factory:verify"` and that text or an object. `parseArgs(args, 'rest',
['only', 'cycle', 'repo'])`; `cycle`, `repo`: `safe()`; `only`: an array or a comma list of 1 to 8
distinct names, each `safe()`. `repo` only relays the survey's refusal (1.3): no child is given
one.

**3.2 Result.** One object built by `out` and `end()` (as `SS`); on every path `workflow: "verify"`,
`subject: ""`, `status`, `summary` (600 characters at most, no finding's text), `progress`,
`decisions`, `next`, `counts`, `agents` and `spent` (`RX` P2), `verdicts`: `[]` or the one entry
`{loop: 1, outcome, reason, passes, rounds_used, head, coverage_missing}`. Valid against
`workflow-result`. Once a run is open the status is the checkpoint's.

| Path | Script's word | `summary` |
|---|---|---|
| Bad arguments (no step) | `failed` | M7 |
| The survey refuses, names no `workflow` or lacks the tool; a run id with `ok` false; an unknown limit key; an unusable tier | as `SS` answers each | as `SS`; M1 |
| `only` | `partial` | M10 |
| Open stories not all delivered; a batch that did not fit | `partial` | M8 |
| A stop of 3.4 | its word; `--outcome failed` only for `failed` | M1, M3 to M6, M9, M11 |
| Converged | `done` | "Verify of `<cycle>` converged at `<sha12>` after `<n>` round(s)."; M2 when the checkpoint answers neither `done` nor `needs_human` |
| Not converged | `failed` for `no_result`, else `needs_human` | "Verify of `<cycle>` did not converge (`<reason>`): `<k>` finding(s) open." |
| A throw; the close silent twice | `failed` | as `SS` |

**3.3 The steps.** Subject `""` everywhere (D1). `GATE` = `vsdd gate release --run <id> --wait 540
--json`, with ` --only <x>` after `release`. `W` = "Verify of cycle `<cycle>`; scope: `<scope>`.",
then, with `config.revise.note`, "The person's direction: `<note>`." The scope is `full` when
`config.frame.first_release` is `true`, `delta` when `false`. `T` = "Tree root:
`<dir>/.worktrees/_integration`. Commit reviewed: `<sha>`." `E` = `safe(s.cycle)`.

| Step: agent, method | Task | Schema; identity | Read |
|---|---|---|---|
| `survey`: clerk | `vsdd survey verify [--cycle <c>] [--repo <r>] --wait 540 --json` | `S_SURVEY` | as `SS`, and `cycle`, `rounds_used`, `waived`, `config.{holdout, review_rules, revise.note, frame.required, frame.first_release}` |
| a child a unit | `runStories(todo)` | - | `status`, `subject`, `merged_sha` |
| `baseline-r<k>`; `measured-r<k>`: clerk | `GATE --only baseline`; `GATE` | `S_GATE` | `ok`, `error`, `gate`, `passed`, `sha`, `findings`, `diff_patch`, `test_output`, `evidence`, `metrics.{required, needs, holdout_batches, holdout, base, repos}` |
| `review-adversary-l1-p<k>`: adversary, `review-system` | `W`; `T`; full: "Scope: the whole system. Architecture: `<dir>/.factory/specs/architecture`."; delta: "Scope: the delta. Diff patch: `<p>` (range `<base>...<sha>`)."; "Review rules: `<path or none>`. Account for each of: nothing."; the claims shown | `S_REVIEW_DATA`; `loop: 1`, `pass: k` | `data.{reviewed_sha, findings, claim_checks}` |
| `review-security-reviewer-l1-p<k>`: security-reviewer, `security-review` | the same, and "Scanner and test output: `<test_output or none>`; evidence: `<evidence>`." | the same | the same |
| `review-ui-reviewer-l1-p<k>`: ui-reviewer, `ui-review` | `W`; "Lens: ui. Subject: `<E>`. UX files: `<dir>/.factory/specs/ux`. With evidence.final_demo set, review the final demo too; its findings name the owner demo-recorder."; the claims shown | the same | the same |
| `review-holdout-b<i>-l1-p<k>`: holdout-evaluator, `holdout-eval` | "Evaluate the hidden scenarios `<ids>` against the running product. Scenario directory: `<dir>/.factory/holdout`. Subject: `<E>`." alone | `S_HOLDOUT_DATA`; the same | `data.{scores, symptoms}` |
| `new-fix-r<k>`: clerk | `vsdd story new-fix --verify --round <k> --run <id> --json` | `S_SURVEY` | `ok`, `error`, `units[].{id, fixes}` |
| `arbitrate-l1`: architect, `arbitrate` | `W`; `T`; the open findings that are not walled; `SS`'s dispute sentence | `S_RULING_DATA`; the same | `data.rulings` |
| `only-<name>`; `close`, `close-2`: clerk | `GATE --only <name>`; `vsdd checkpoint verify --run <id> [--outcome failed] --json` | `S_GATE`; `S_CLOSE` | `ok`, `error`, `passed`, `failures`; every field |

**3.4 The flow.** The opening is `SS`'s: the survey asked twice, classified before adopted, the tier
check, `applyLimits`, the body in `try`, `end()` asking the close twice. `frame.required` no list,
or `frame.first_release` no boolean: `failed`, M3. Then:

- **`only`.** One `only-<name>` relay a name, in the order given; no child, review or fix; M10.
- **Stories.** `todo` = `s.units.filter(starts)`: `position` not `delivered`, no `blocked.open`.
  Not empty: `runStories(todo)`, the run's first call. A skipped unit, a result not `done`, or a
  unit left `blocked.open`: `partial`, M8; no gate call.
- **Rounds.** `converge({perimeter: 'release', subject: '', cap: RUN.limits.rounds, used:
  s.rounds_used || 0, waived: s.waived || [], holder: true, direct: <a revise note stands>, review,
  fix, arbitrate})`, the three written inside the call; `direct` by `RX` P6, for a `hold` or a
  `direct` on `finding.verify`. A stop keeps `{word, why}`, returns `{ok: false}` and ends the run.
- **`review(k, claims)`.** `b` = `baseline-r<k>`, through `usable()`: the missing tool (`blocked`,
  M1); `ok` false (`blocked`, its `error`); `metrics.repos` present (`blocked`, M11); `gate` not
  `release`, a `sha` failing `safe()`, `metrics.required` no array (`failed`, M4); from round 2,
  the `sha` of the round before (`partial`, M9). Not `passed`: with no finding `failed`, M4; else
  the pass is `{ok: true, head: sha, findings, claim_checks: [], coverage_missing: []}`. Passed:
  `more` = `metrics.required` holds a check other than `baseline`; `due` = `frame.required` holds
  `adversarial`. With `due`: `E` empty: `failed`, M3; `delta` with no `diff_patch`: `blocked`, M5.
  A first `parallel()`: `measured-r<k>` when `more`; when `due`, the adversary, and the security
  reviewer when `needs.security`. The measured answer `g` (else `b`) goes through `usable()`; a
  `sha` other than `b`'s, or other `needs` or batches: `failed`, M4; not `passed`: the failed pass
  above, the reviews dropped. Then, when `due`, a second `parallel()`: the UI reviewer when
  `needs.ui`, one evaluator a batch (D5). A reviewer `blocked`: `{ok: false, blocked: true}`; not
  `done`, or another `reviewed_sha`: `{ok: false}`. Findings: the reviews', then
  `holdoutFindings('', scores, ...)` with `RX` P4's options, `scope: 'system'`. Every claim is
  shown, a walled one stripped (`RX` P5); `claim_checks` are the reviews' alone (D9).
- **`fix(open, advisory, k)`.** `new-fix-r<k>`: `ok` false, or no unit: `blocked`, M6 (the missing
  tool: M1). `runStories(units)`: a skipped unit: `partial`, M8; no result `done`: `partial`, M9.
  Resolutions: every open key `fixed`, `commit` the `merged_sha` of the done story whose `fixes`
  holds it, else `""`.
- **`arbitrate(open, k, notes)`.** The findings for which `walled()` is false; none: `null`. One
  architect step; not `done`: `null`; else its rulings for the keys shown.

**3.5 For later units.** `SC` exports `UNIVERSAL` (`{args: {cycle: 'c-1'}, text: 'cycle=c-1',
survey, children}`: the survey adds a `standard` route's `config.frame`; the child is `RX` P1's),
`SCENARIOS`, `runVerify`, `contract(run)` and the forms `dump <name>` and `batch <file>` (`RX` P7).

**Messages.** M1: `NOT_ON_PATH_SUMMARY`. M2: "Verify converged in this run, but the checkpoint answered
"<status>": it is not closed." M3, M4: "The survey's answer is unusable:
<why>."; "The release gate's answer is unusable: <why>." M5: "The release gate named no diff patch
for <sha12>: the delta cannot be reviewed without it." M6: "Round <k> left <n> finding(s) open and
no fix story was written for them<: error>." M7: "verify reads only=<checks>, cycle=<id> and
repo=<name>: <what is wrong>." M8: "<n> of <m> open stories were delivered; not delivered: <ids>.";
in a fix round, "A fix round did not fit in this run." M9: "The head is still <sha12> after the
fix round of round <k>." M10: "Measured only: <name> <passed, failed or its error>; ... No review
ran." M11: "The release gate answered for a hub: verify there is not built." None names a
command. **Changed promises.** H1 adds two keys to a release result; nothing else reads them.

## 4. Interfaces this unit needs

**At the base** (each opened). `PR`: the names 3.4 calls; `relay` (`gate release` is a job);
`converge` with `holder` and `direct`; `holdoutFindings` (it throws without a threshold). `GR`:
`result()` and `_finish` give 3.3's keys but H1's; a round is written when a required check
failed or all stand; `_served` answers `out_of_date: []` whatever is due, so `more` reads
`required`. `D/newfix.py`: the survey shape;
`ok` true with no unit when the verdict blocks nothing. `S/verdicts.py`: a pass is keyed `(run,
loop, pass, method)`; a passed round wants `review-system`, the two others by its `needs`, and
`batches` score records, each keyed by its step name.

**Seams.** After, through the real code, in the unit's own runs (s1 to s5): `survey-build` (the
`verify` survey and checkpoint; `config.frame.first_release`, a boolean; `unit_tree(root,
"verify", "")` is the integration worktree; a new run lists the admitted, undelivered stories;
wanted: WW-4, here for `finding.verify`, until then v10's last case); `gate-release` with H1;
`delivery-governed`; `verdicts-rest`; `prelude`; `story-rest`. Same wave. `team-claims` 3.3, as
`RX` P7 quotes it: 3.4's Stories is that first call; `X/test_team_claims__wf_verify.py`, through
`node SC batch`. `hub-state` 3.6 refuses `--repo` for `verify`; its 3.8 answer holds
`metrics.repos` and none of 3.3's `metrics` keys (M11, WV-7). No code crossing: `flags-jobs` (a
`flags` row reaches `VJ` as a name in `metrics.required`); `origin-report` (tests 14 and 15: a
refused survey ends `blocked`; `VJ` holds no `workflow(`); `origin-refusals` (`R4` P5: section 7).

**One home.** Read, never retyped: the tiers, `safe`, the relay text, the check names, the
thresholds. Tied by test (p1): 3.3's four paths to `worktrees.integration_path` and
`artifacts.registry()`; its agents and methods to `verdicts.PERIMETERS["release"]`. New shared
names: 3.3's step names; `diff_patch` and `metrics.base` of a release result (`GR`).

**Facts about tools.** F1: WV-1's first sentence, run on the stack's modules. F2: `env start`
takes `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`; a cycle id has at most 40.

## 5. Design decisions

- **D1. Every step's subject is `""`,** the run's (`SB` 3.1; `GR.review_rounds(project, "")`), as
  is the unit of `holdoutFindings`, whose keys then equal the tool's. `env start` gets the cycle.
- **D2. Review steps carry the lint's names** (`RX` P3): `` `review-${lens}-l${LOOP}-p${k}` `` and
  `` `arbitrate-l${LOOP}` ``, `LOOP` 1. The tool reads no name; `verify.md` takes them (WW-3).
- **D3. One system review a round, in both scopes:** the survey names no subsystem and the tool
  counts one record a method a pass (WV-4).
- **D4. A round's reviews are the ones its gate result asks** (`needs`, `holdout_batches`), as the
  verdict does; a route with no `adversarial` step launches none (`O3` 9.4).
- **D5. Measured beside the reviews that only read** (`RX` P9): the UI reviewer and the evaluators
  run the product in the tree the gate's job resets, so they start when it has returned. A failed
  measured check drops the round's reviews, as the tool reads a failed round.
- **D6. `holder: true`.** A scenario finding is answered by a fix story the tool writes, so `fix`
  must run when only walled findings are open; `VJ` shows the arbiter none, takes no ruling for a
  key it did not show, and puts no finding's text in a command or summary.
- **D7. A fix round counts only if a story was delivered,** and no round measures the commit of
  the round before: the tool numbers rounds by run and commit.
- **D8. Fix stories the cycle still holds are delivered first, and no round starts while one is
  open:** a round over a tree that lacks an admitted fix finds it again.
- **D9. A claim on a measured finding is decided as the tool decides it** (`RX` P5), by the
  reviewers' `claim_checks` alone: one no reviewer confirms stays open to the cap (WW-1).
- **D10. `only` measures.** Its names go to the gate as `--only`; the gate refuses an unknown one
  and M10 quotes it. No review runs: outside a measured round it counts for nothing.
- **D11. The word `failed`:** a step of `VJ`'s own without a usable result, an unusable answer, a
  throw. A child that failed leaves `partial`.
- **D12. A delta review needs the patch** (the adversary has no shell): H1, never a substitute.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A word outside the three names; `cycle=../x`; `only=a,,b`; nine names; a name twice | `failed`, M7, no step | v2 |
| `units` no array; `config` or `frame` no object; `required` no list; `first_release` no boolean; with a review due, `cycle` empty | nothing started; `failed`, M3 | v3, v6 |
| A gate answer `usable()` refuses; `needs` or `holdout_batches` absent or mistyped; a delta with no patch | 3.4's word, never a pass; no such step; `blocked`, M5 | v9, v8, v7 |
| A reviewer `blocked`; dead twice; another `reviewed_sha`; the agent limit; no threshold | `needs_human`; `failed`; `failed`; `needs_human`; the throw, `failed` | v12, v15 |
| A unit of `new-fix` with no `fixes`; the arbiter not `done`, or ruling a key not shown; the close silent twice | a claim with `commit` `""`; every finding upheld; `failed` | v11, v10, v15 |

No broad `except`: the one `catch` wraps the body after the run id and calls `end('failed', ...)`.

**5.2 Kill points and shared state.** `VJ` writes nothing and holds no lock. A kill leaves: in a
child or after `new-fix`, stories the next survey lists; in a gate, its job,
re-attached by the same command; in a review, step records, the next run starting at round 1 with
`used` as surveyed (v4, v10). A throw closes with `--outcome failed` (v15).

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** Each an early decision; none grants. Closed: the
person's text (3.1's grammar, else refused: v2); the survey's answer (`adversarial` in
`frame.required`, two words of a unit: v3, v4); a relayed gate result (`usable()`: v9); `new-fix`'s
units (v11); the checkpoint measures each again. Review and score data decide the script's
verdict, which the tool rebuilds whole (s3).

## 6. Findings

- **`CL-R4`.** Part 1 (`verify.md`, an empty route): 2 (f); the survey and the gate read it so
  already (`RS` P2; `GR.ROUTES`); v8. Part 2 (the version): `release`. Outcome `left-for-builder`:
  "Built here: part 1; remainder for G7: part 2."
- **`AU-P2-05`.** Parts 1 and 2: `survey-plan` built them. Part 3 (the home): 2 (f). `fixed`.
- **`AU-S2-01` part 5 for `verify.md`** (`O3` 9.6; the entry stays `story-rest`'s): 2 (g), recorded
  in this unit's outcome file. **GR-1, SB-F8:** the spec round's. **`P3OPS-22`:** `wf-wave`'s; `VJ`
  has the same `fix`, claims every key `fixed` (v10) and takes its line after.
- Written here:
  - **WV-1** (G6b, G6a, S3). `gate_release._cut_findings` stores `repro: ""`, so
    `convergence.judge` counts a failed gate's finding advisory and `new_fix` serves no unit for
    a failed round. It keeps `repro`, cut to 120 characters, in both gates (gate-wave's
    `job::round_cap` pins `""`); the verify close also asks `GR.standing(...).complete`. With WW-1.
  - **WW-1, WW-3, WW-4, WW-5** (`wf-wave` writes them) cover `VJ`; WV-2 and WV-5 are withdrawn
    into WW-1 and WW-3.
  - **WV-7** (`hub-run`; G6b). `GH.joined` of `gate release` gives the `metrics` 3.3 reads: the
    union of `required`; `needs` true where a member's is; one rotation's `holdout` and batches;
    `base`; a patch a member, or none.
  - **WV-3** (G6b). `_finish` draws the rotation on every route, and `_covered_by_scores` reads
    `wave` steps under the cycle id: every passed round asks every batch.
  - **WV-4** (S3, G3). `config.frame.subsystems`, and a pass that counts each record of a method.
  - **WV-6** (B6). `step_name_problems` reads nothing declared outside `converge(`.

## 7. Tests

v: `VT`, on the shipped `VJ`; each ends with `contract(run)` empty and the result valid. A refusal
test first shows the input accepted.

| | Proves | Break |
|---|---|---|
| v1 | Row 1: the calls on their rows of 3.3; D5's two `parallel()` calls, the second after measured returned; 3.2's keys | an evaluator beside measured |
| v2 | Row 2; 5.1's first row, each beside its accepted twin | drop `safe()` on `cycle` |
| v3 | 3.2's row 2, each case, with one clerk step where the refusal names its `workflow`; `--repo` only when given, `repo` to no child | adopt the run id before classifying |
| v4 | A story ready and one `blocked.open` (no gate call, M8); all delivered (rounds); a small `agents` limit (M8); none | start a round with a story open |
| v5 | The `hold` note in every review and the arbiter's task, in no command; absent, no sentence | drop it |
| v6 | `first_release` true: the architecture path, no patch; false: patch and range; a string: M3 | the full task in a delta |
| v7 | A delta with and without `diff_patch` | review without it |
| v8 | By hand (`verify.md`, `RS` P2): `standard`, both needs, two batches (measured, five steps); `bugfix`, no need, one batch (measured, two); `hotfix` (the adversary alone; with a batch, and one evaluator); `trivial` (no step; converged in one round); a route `""` (as `standard`); `metrics.required` with `flags` (measured) | take the reviews from `frame.required` |
| v9 | Each case of `usable()`, M11 among them; a failed baseline (no measured, no review; `new-fix-r1`, children, round 2); a failed measured (reviews dropped, no evaluator); M6 | read `ok` false as a failed round |
| v10 | "Three rounds", by hand: a reviewer's finding open after round 1 (converged in 2), 2 (in 3), 3 (the arbiter: `defect`, a fourth round; `spec_gap`); `rounds_used` 2 (the arbiter after round 1; with a note, no arbiter and a second round), 3 (no round, a note or none: WW-4); claims `fixed` with the story's commit and no text | cap 2; every ruling taken; arbitrate under `direct` |
| v11 | 3.4's `fix`: `ok` false or no unit (M6); none delivered (M9); one of two (goes on); none fits (M8) | go on when none was delivered |
| v12 | Row 6: the runner isolated, its label the step key and no question; a `blocked` evaluator; a reviewer dead twice | a label with the question |
| v13 | D9 by hand: a failed baseline, then a passed round; a scenario under its floor, then over: the claim is shown, no reviewer confirms it, the finding is open to the cap (`blocked`, `cap`); a reviewer's `resolved` closes it. M2 | resolve by the measurement |
| v14 | Row 7; an unknown name (the gate's error quoted); a plain close | start the loop after |
| v15 | 5.1's reviewer and close rows; a tier override on every step after the survey | return before the close on a throw |
| v16 | Named `walls: ...`. A planted `holdout` finding, one located under `.factory/specs/../holdout/`, a marked symptom and spike question of the evaluator: the marker is in no prompt or label outside `HOLDERS` but that spike's runner, and in no summary; the walled path's claim has no location | show the arbiter `open` |
| U | Universal tests 1 to 13 on `VJ` by its profile (`RX` P1): 10 by its exemption; 7 by the child, whose caught throw lets the run reach `baseline-r1`, where the minimal answer is M4, `failed` | a second `const safe` |
| p1 | 4's ties, over the dumped `clean` and `theCap` | `.factory/ux` |
| p2 | `step_name_problems(VJ)` is empty; `VJ` holds `review-${` and `arbitrate-l${` inside `converge(`, and no `workflow(` | declare `review` above the call |
| s1 | Real `survey verify` through `bin/vsdd`: every key 3.3 reads, typed, `first_release` a boolean; `cycle` fits F2 | read `s.scope` |
| s2 | Real `gate release`, `--only baseline`, whole, then again (served): 3.3's keys on each; H1: `diff_patch` holds `git diff <base> <sha>` | `more` from `out_of_date` |
| s3 | The dumped `clean`, `reviewFixed`, `holdoutCap` and `measuredCap` records through `store_step` (under `steps/verify/_/`) and real rounds: `verdicts.verdict(root, "", workflow="verify")` is the script's: outcome, reason, passes, head, blocking keys | the cycle as `holdoutFindings`' unit |
| s4 | Real `story new-fix --verify` over a stored reviewer finding: `units[0].fixes` is its key | read `source` |
| s5 | A located finding of `review-adversary-l1-p1` through `run_hook` (`O3` 6.4) is stored, after its blocked twin | subject `c-1` |

Environment: the template's; `O3` 6.4 for s1, s2, s4, s5, their caller markers from
`story_ready.write_caller` (`R4` P5); no real session.

## 8. Order of work, and what the builder returns

**Before.** On the base and passing: `prelude` with its fourth round, `origin-manifest-r4`,
`story-rest`, `survey-build`, `gate-wave`, `gate-release`, `delivery-governed`, `verdicts-rest`;
name any signature that differs from section 4. **Trap:** universal test 1 refuses `require`,
`process`, `fetch` or `module` before `.` or `(` anywhere in `VJ`'s own part, comments too.

**Steps.** (1) H1, with s2. (2) `VJ`: the meta object (`name: 'verify'`; the phases Survey,
Stories, Gate, Review, Fix, Close), 3.2 to 3.4; `tools/build.py`. (3) `SC`, then v1 to v16. (4) p1,
p2. (5) The corpus entries. (6) s1, s3 to s5, the cross test. (7) `verify.md`; `spec_lint.py`.
While working: `node --test` on `VT` and the universal tests; `pytest` on section 2's test files,
`T/lint/test_{roster_lint,lint_steps,build}.py` and `TH/test_ordinary_commands.py`. The real
story run before the landing is the orchestrating session's.

**Returns:** the template's seven; the bytes `VJ` ships; WV-1, -3, -4, -6, -7 as findings; each
test of section 7 that holds only with a need unmet (WV-1, WW-1, WW-4), by name, with the need.
