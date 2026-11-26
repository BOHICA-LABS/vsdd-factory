# Review of the widening plan

The review step of `rewrite/workflows/widen-plan.js` (Opus), 2026-11-25. It read `ORDER.md`,
`ORCHESTRATION.md`, `UNIT-TEMPLATE.md` and `REVIEW-CHECKLIST.md` in full, against `rewrite/STATE.md`, the 86
briefs, `rewrite/spec/packaging/build-plan.md`, the step 4 to 6 plans, the ledger and the results of the
slice. It carried the orchestration out in a scratch clone (section 3). Nothing in the repository was
changed but this file; no git command wrote in the repository.

## 1. Verdict

The three documents are each sound in most of what they say, and the git procedure works as written for
the ordinary case: two units with generated-file and additive-row conflicts were cut, built, marked,
sealed, stacked, checked, landed, recorded and dropped in a scratch clone. They cannot be run together as
they stand. Two things must be settled first:

1. **They describe two different trunks** (WP-1). `ORDER.md` has a widening line in its own worktree that
   receives merges of the slice; `ORCHESTRATION.md` and its helper land every unit by fast-forward on
   `rewrite/v1` in the main checkout. Which one is used changes what the first real run contains, when
   wave 2 can land, and whether the helper works at all.
2. **The slice's step-boundary commit loses landed units** (WP-2). The snapshot method that
   `ORCHESTRATION.md` keeps "as today" stages the deletion of every file the snapshot lacks; done after a
   landing, it reverts the landed unit on the trunk. Shown in the scratch clone.

Beyond those: same-wave dependencies the order does not record and the orchestration treats as defects
(WP-3); findings of split packages assigned to nobody in particular (WP-4); a fence that its own table
breaks (WP-5); a wave 1 unit that collides with a probe round that has already run (WP-6); no close-out
unit though the checklist sends leftovers to one (WP-7); a critical path that misses the longest chain
(WP-8); two incompatible capacity rules and an estimate that follows neither (WP-9); seams and wave plans
with no owner or script (WP-10); several rules the template turns into user questions nobody has asked
(WP-11); a definition of ordinary use that would have let the slice's last two rules rounds' defects
through (WP-12); a wave close without the story run (WP-13); a wrong confirmer diff after a conflict
(WP-14); and a landing condition nobody can check mechanically (WP-15). Minors follow.

## 2. Findings

| Id | Severity | In one line |
|---|---|---|
| WP-1 | blocker | `ORDER.md`'s widening line and `ORCHESTRATION.md`'s single trunk contradict each other |
| WP-2 | blocker | The snapshot step-boundary commit reverts units that landed after the snapshot (shown) |
| WP-3 | major | Same-wave dependencies are not recorded; no mechanism for the cross tests the template relies on |
| WP-4 | major | Findings of a package split across units are not assigned to one unit |
| WP-5 | major | Wave 1's fence is broken by `init-detect` owning `tests/unit/_repo.py`; rule units cut before the last rules round |
| WP-6 | major | The `probes-6` unit collides with probe round 6, already run, and is not a worktree build |
| WP-7 | major | No close-out unit, though the checklist routes leftovers to "the close-out unit that ORDER.md names" |
| WP-8 | major | The critical path is wrong: at least five full-length chains, the rules chain the longest |
| WP-9 | major | Batches with no merge between them (ORDER) against a rolling window with early landing (ORCHESTRATION); the estimate fits neither |
| WP-10 | major | Seams 1 and 2 and each wave's unit plans have no owner, model or script |
| WP-11 | major | Template 5.4 makes the shell-reading rules of waves 1 to 4 user questions that nobody has asked |
| WP-12 | major | "Ordinary use" tied to shipped files leaves out the commands agents improvise |
| WP-13 | major | Closing a wave omits the story run that "merged and green" requires; nobody owns it |
| WP-14 | major | After a stopped sync the confirmer is given the wrong diff, and the fixer starts on emptied generated regions (shown) |
| WP-15 | major | The landing condition "changed files within what ORDER.md gives it" cannot be checked: vague and overlapping ownership, no table of sanctioned edits |
| WP-16 | minor | `unit.sh check` exits 0 on a red check; `land` does not require a passing check of the same tree (a red tree was landed in the scratch run) |
| WP-17 | minor | A unit's own findings carry no package, so a left-for-builder remainder appears in no by-package list (shown) |
| WP-18 | minor | The sandbox fallback is wrong; signing was shown to work unattended; STATE.md's sandbox line is contradicted |
| WP-19 | minor | Record commits are generated from the main checkout's uncommitted slice sources |
| WP-20 | minor | An agent's slip into the main checkout cannot be seen while the slice's files are uncommitted there |
| WP-21 | minor | Remainders named nowhere: the `multi` survey and checkpoint, and four smaller items |
| WP-22 | minor | Hook rows "in the order of rules.toml" (ORDER) against "trunk's first" (resolver); nothing checks it |
| WP-23 | minor | "Reported" (ORDER) and "done" (checklist) differ |
| WP-24 | minor | Per-landing commits and agent-made commit objects go beyond "commit at step boundaries" without the user's word |
| WP-25 | minor | Load-sensitive tests in units' full runs, with "every failure is the unit's"; a base test failed under load (shown) |
| WP-26 | minor | Units that could start earlier: `docs-contrib`, the `env start` part of `jobs-rest` |
| WP-27 | minor | Departures from briefs and the build plan not written back (E4 after E3; D2's dependencies) |
| WP-28 | minor | `ci` (R0) writes outside its worktree, and `ci.yml` has one owner for the whole widening |
| WP-29 | minor | The template has no requirement against which a computed rule's arithmetic is checked |

### WP-1 (blocker). Two trunks

`ORDER.md` section 1: "The widening line is the branch the waves are cut from and merged into, in its
own worktree. Each checked commit of the slice line is merged into it, never the other way, until the
slice is complete; then `rewrite/v1` moves to the widening line." Section 3 starts wave 2 at the step 5
boundary, beside step 6 and the first real run.

`ORCHESTRATION.md` has no widening line. A unit is cut from "the trunk's tip", `rewrite/v1`; it lands by
`git -C R merge --ff-only` in the main checkout; "while slice units build in R, nothing lands between step
boundaries". The helper's `land` moves whatever branch R has checked out, and `sync` rebases a unit onto
that branch; neither can serve a second line, and there is no procedure, conflict rule or check for a
merge of a slice commit into anything.

What follows from each reading, and is written nowhere:

- With one trunk, the wave 1 units land in R at the step 4 or step 5 boundary, before step 6 and the first
  real run. The five rule units (`walls-read`, `walls-write`, `gate-guard`, `auto-allow`, `session-rules`)
  are then wired into `hooks.json` for the first real run, and `catalogue` and `init-detect` change the
  `init` that the run's loader calls. `ORDER.md` section 5 means these to go live "only at the merge".
  And wave 2's units can land only at the step 6 boundary, so starting wave 2 beside step 6 buys building
  time but no landings.
- With two lines, the slice's step 6 changes (`config.py`'s spike minimums, the prelude's relay prompt,
  `toy-steps.js` deleted, `story_ready.py`) and the first run's fixes meet wave 2's owners of the same
  files (`config-set`, `prelude` later, `survey-plan`, `baseline`, `delivery-pr`, `hook-core`) in a true
  merge that no document resolves.

**Resolution.** Keep `ORCHESTRATION.md`'s single trunk (the helper exists and was shown to work) and
amend `ORDER.md`: delete "the widening line" and the slice-merge sentence; say that a wave's units land
only at a slice step boundary until the slice is complete; and hold the five rule units and
`init-detect` sealed, not landed, until the first real run has passed, so that the slice's milestone runs
on the code it was planned for. Write the hold into `ORCHESTRATION.md` 5.1. If the user prefers the first
run to carry the wave 1 rules, say so in `STATE.md` and add the rules' ordinary-use rows to the first
run's notes instead.

### WP-2 (blocker). The snapshot step-boundary commit reverts landed units

`ORCHESTRATION.md` 5.1 keeps "the slice's step-boundary commit as today". `STATE.md` ("Commits"): "If
units are in flight, commit the last checked snapshot instead, with `scratchpad/launch/commit_snapshot.sh`
as the model". That script runs `read-tree HEAD`, then `git add -A -- rewrite` and `-- next` with the
extracted archive as the work tree, so every path that HEAD has and the archive lacks is staged as a
deletion. In the widening some unit is always in flight, so this is the method the instruction selects.

Shown in the scratch clone: a snapshot of `rewrite` and `next` taken, then unit `epsilon` landed by
fast-forward, then two commits built from the snapshot exactly as the script builds them. The second
commit's diff against the landed commit: `finding.schema.json`, the three toys, `tools/build.py` and
`prelude.js` back to their old content, and `D rewrite/findings/outcomes/widen-epsilon.json`. The working
tree still holds the unit's files, so nothing looks wrong until a later unit is cut from the trunk
without them; after `unit.sh drop` the branch and its refs are gone too.

**Resolution.** In `ORCHESTRATION.md` 5.1 and `STATE.md` "Commits": once any unit has landed, a
step-boundary commit is made from R's own tree with `git add -A rewrite next` on a quiet tree, never from a
snapshot; and `commit_snapshot.sh` (if kept) records the HEAD the snapshot was taken at and refuses when
HEAD has moved since.

### WP-3 (major). Same-wave dependencies: unrecorded, and nothing to run them

`ORDER.md` section 1: "every unit may be built beside every other unit of its wave"; its "After" column
names only earlier waves. The planner's own decisions allow same-wave data-shape needs ("gate-plan beside
survey-plan, gate-wave beside gate-plan, wave-checks beside gate-wave ... a cross test at the merge"),
but `ORDER.md` does not list them. `ORCHESTRATION.md` 6.1 calls any same-wave need "a planning defect",
to be handled by a deferred part and a continuation run after the provider lands. `UNIT-TEMPLATE.md`
section 4 allows a same-wave seam "only where ORDER.md allows the need" and keeps its cross test "out of
the unit's own run as ORCHESTRATION.md says"; `ORCHESTRATION.md` says nothing about it.

Needs found by reading the briefs against the units (each a dependency of a package's part on a unit of
the same wave):

| Wave | Consumer | Needs, from the same wave | Evidence |
|---|---|---|---|
| 2 | `team-core` (M6) | `[team]` among the fingerprinted sections: the fingerprint is `hook-core`'s; the `[team]` keys in the configuration schema, which `config-set` creates; `status` and `doctor` call M6's preflight | M6 brief; ORDER section 2 (`config`, `config-fingerprint` owners) |
| 2 | `flags-core` (F1) | the `[flags]` keys in the configuration schema (`config-set`); the artifact rule H4 (`artifacts-rule`) | F1 brief: "keys in the loader and the configuration schema"; depends on H4 |
| 2 | `gate-wave`, `wave-checks` (G6a) | G5 (`gate-plan`) and G2's widening (`baseline`) | G6a depends on G2, G5 |
| 2 | `survey-plan` and `gate-plan` | each other's data shape | planner decision |
| 3 | `e2e-story` (E2) | the `pr` run needs W2's `ci_failed` and `awaiting_merge` (`story-rest`) | `step-6/story-workflow.md` "Left for when the build widens" |
| 3 | `release-tools` (R1) | E2 (`e2e-story`) | R1 depends on B7, E2 |
| 3 | `skills-control` (K1) | H7's `decisions` rule (`rules-order`) | K1 depends on H7 |
| 3 | `survey-build` (S3) | descoping, adoption and the `conflict` unit need G4b (`delivery-governed`) | `step-4/survey-2.md` "Left for when the build widens" |
| 3 | `team-sync` (M1) | the fetch before every survey, including the four `survey-build` builds | M1 brief |
| 5 | `hand-commits` (M4) | M3 (`team-records`); the release-perimeter scenario needs `release.js` (`wf-release`) | M4 depends on M2, M3, W7 |

Under `ORCHESTRATION.md` each is an extra continuation run after the provider lands, on chains that
`ORDER.md` says cannot lose a wave (team, flags).

**Resolution.** In `ORDER.md`, a table "Needs inside a wave" with provider, consumer, the promise (cited
spec file), the cross test, who writes it and when it runs. Remove what can be removed: put the
configuration schema's section skeleton and the fingerprint's section list into seam 2 (mechanical, like
the schema names), so `team-core` and `flags-core` add rows; move `e2e-story`'s `pr` run and
`release-tools` to wave 4; move `skills-control` to wave 4 or give the `decide` skill only what H7 has at
the base; move `hand-commits` to wave 6 beside `team-delivery`. In `ORCHESTRATION.md`, give the cross
tests a home: `next/tests/cross/test_<provider>__<consumer>.py`, written by the consumer's continuation
run (or by a short round after both land), run by `unit.sh check full` once both units are below it on a
stack, never in either unit's own run.

### WP-4 (major). Findings of a split package are not assigned

Packages built by several units: S1 (five units, 18 findings), S2a (four, 10), S3 (four, 27), G7 (four, 6),
C2 (three, 5), H1, S2b, S4, G1, G2, F1, M4, M5, M6, E3, E4, B6. `UNIT-TEMPLATE.md` section 6: "Every
finding in the by-package lists of the unit's packages". So `catalogue` and `init-detect` (both S1, both
wave 1), `records-locks` and `cycles` (S2a, wave 1), `config-set` and `artifacts-rule` (S1, wave 2),
`catalogue` and `walls-read` (C2, wave 1) each plan the same findings and each records an outcome for
them. Outcomes apply in `ORDER` order and the later wins, so one unit's `left-for-builder` can overwrite
another's `fixed`, or the reverse. Only a few assignments are named in `ORDER.md` ("the key-table
findings" to `config-set`, `P3SEAM-01` to `gate-plan`).

**Resolution.** Before a wave's plans are written, the orchestrating session (or the wave's planning
integrator) writes `rewrite/findings/triage/widen-wave<N>.json` assigning every open and left-for-builder
finding of a split package to exactly one unit key; the template's section 6 reads "the findings
assigned to this unit in `triage/widen-wave<N>.json`, and the ids ORDER.md names for it".

### WP-5 (major). Wave 1's fence

`ORDER.md` section 5 fences "the test project builders of the story path". `init-detect` owns
`tests/unit/_repo.py`, the base builder of that path: `story_ready.py` imports `make_project` and
`set_keys` from it, and 33 test modules under `next/tests` reference it, `gate_project.py` and
`state_fixtures.py` among them. Step 6's `first-run` rewrites `story_ready.py`'s record functions on top
of it. A change to `make_project` (which `init --fresh` and detection invite) moves every story-path test.

Second: the wave 1 base is "db0d655c today, or step 4's stage B commit". During this review the trunk
moved to `0f52e854` ("build the second survey unit and close the rules unit's parser gaps"), which
changes `hooks/shell.py` by 333 lines, `hooks/writes.py` by 158 and `merge_guard.py` by 420. The five
rule units of wave 1 read that parser and `Ctx`; cut at `db0d655c` they would be built on a reader that
has since changed.

**Resolution.** `init-detect` adds its own builder (`tests/unit/_fresh_repo.py`) and edits `_repo.py`
only by adding functions, listed as a named hunk, under the story-path rule. The wave 1 base is the
newest trunk commit that passed every check on a quiet tree, `0f52e854` or later, never `db0d655c`;
say so in `ORDER.md` section 3.

### WP-6 (major). `probes-6` collides with probe round 6

Probe round 6 (`rewrite/workflows/slice-probes-6.js`, launched 12:21) has run: `rewrite/spike/probes-round-6/`
holds `COMMANDS.md`, `RESULTS.md`, legs A to E3 and `plugin-files/`, and
`rewrite/findings/sources/extra-probes-6.json` holds `PR6-1` (major), `PR6-2` (major) and `PR6-3` (minor),
all open and with no package. `ORDER.md`'s wave 1 unit `probes-6` owns the same folder and lists "which
script a step belongs to", which that round answered. `ORDER.md` was written against `STATE.md` of 10:38.

A probe round is also not a worktree build: it runs headless `claude -p` sessions from a shell outside the
Bash sandbox, against a scratch project and the probe plugin, with a Sonnet prober and an Opus checker
(`slice-probes-*.js`), and its output is under `rewrite/spike/`, which `ORDER.md` section 2 and
`ORCHESTRATION.md` section 4 forbid a unit to write.

**Resolution.** Rename the unit `probes-7`, own `rewrite/spike/probes-round-7/`, drop the answered item,
and run it from R with the probe script model, outside `unit.sh`. Give `PR6-1` to `PR6-3` owners now (B8,
and the package the shipped-script decision D36 will get). Refresh `ORDER.md`'s B8 row.

### WP-7 (major). No close-out unit

`REVIEW-CHECKLIST.md`, "Where the rest goes": the owning package if a unit of it is still to be built;
"else the package whose check or proof would catch it ...; else the close-out unit that ORDER.md names".
`ORDER.md` names none. Many packages finish early (S6 and the walls in wave 1; G5, B0 to B2, the agents in
wave 2; H5 in wave 3), so a leftover found later against them has no unit, and the user's rule is that
nothing is dropped.

**Resolution.** Add `close-out` to wave 6 (after `lint-close`, before the proofs), owning nothing in
advance: it takes every `left-for-builder` entry whose package has no later unit, from a list the
orchestrating session keeps in `STATE.md`. Add its row to `ORDER.md` sections 4 and 6.

### WP-8 (major). The critical path

`ORDER.md` section 8 names two chains (team, flags) and says the gates chain "ends a wave earlier". It does
not: `proof-drivers` (wave 6) is After `wf-release` (5), so gate-wave (2), gate-release (3), release (4),
wf-release (5), proof-drivers (6), the proofs (7) is full length. So are:

- hub: survey-plan (2), survey-build (3), hub-state (4), hub-run (5), proof-drivers (6), proof-brown (7);
- **rules: session-rules (1), hook-core (2), rules-order (3), rules-bash (4), e2e-smoke (5),
  proof-drivers (6), the proofs (7)**, seven waves long, made by the rule of one hook-core owner per wave
  and by the single git reader.

The rules chain runs through the kind of unit that took the slice longest: the step 4 `rules` unit had a
build and five rounds (`step4-rules.json` to `step4-rules-fix-5`), about 4 plus 5 × 3 hours. That chain,
not team or flags, sets the end date.

**Resolution.** Name all five chains in section 8. Shorten the rules chain: let `rules-order` start in
wave 2 with the hook core as named hunks (the core stays `hook-core`'s), `rules-bash` in wave 3,
`e2e-smoke` in wave 4; or split `rules-bash` so that the command-family table and the non-git
`bash-destructive` cases do not wait for the git reader. Re-time the estimate (WP-9).

### WP-9 (major). Capacity, the wave rule and the estimate

`ORDER.md` section 3: a wave starts when the one before is "merged and green"; if the machine holds fewer
worktrees, "the wave is launched in batches in table order; nothing merges between batches"; the planner
assumes up to 26 at once. `ORCHESTRATION.md`: "Up to 8 units are in flight at once (6 while two slice
units still build in R)"; a wider wave "runs as a rolling window"; "Landing early is a stack of one,
whenever R is free"; "A unit whose dependencies have landed may be cut before the wave closes". These are
two different schedulers.

`ORDER.md`'s estimate, "a wave with its merge is of the order of eight to twelve hours", assumes a whole
wave at once. At 8 in flight, wave 2 (26 units) is at least four rounds of a build, a review and a fix
round of two passes (the slice's "about four hours ... and three more for each further fix round"), so
about 30 to 40 hours; the widening's 87 units are about eleven such rounds. The machine's load average
was 160 to 380 during this review, and one full check of a fresh worktree took the time recorded in
section 3.

**Resolution.** Adopt the rolling window in `ORDER.md`: a unit starts when its After units have landed;
a wave is a planning batch and a quiet-check point, not a barrier. Fill places in the window by the
critical chains first (WP-8). Replace the estimate with one computed from the window.

### WP-10 (major). Seams and plans have no owner

`ORDER.md` defines seam 1 (before wave 1: `test_shape` computes the matcher and the wired events from the
rows) and seam 2 (before wave 2: all 50 schema names, one-sided, in `tools/check.py` and `tools/build.py`;
the method table of `test_agent_files.py`). `ORCHESTRATION.md` never mentions a seam: no script, model,
worktree or check. Seam 1 edits `tests/lint/test_hooks_wiring.py`, which `session-rules` owns in wave 1;
seam 2 edits files step 5 changes, and `tools/build.py`'s `LITERAL_NAMES`/`NON_PRELUDE_SCHEMAS` and its
`_mapping_problems` check would also need the one-sided treatment, which seam 2's row does not mention.

The wave plans: `ORDER.md` says they are "written while wave N builds"; the template assumes "a planning
workflow on the model of `slice-step-4-plan.js`"; `ORCHESTRATION.md` names only `widen-build-unit.js` and
`widen-fix-open.js`. Wave 1 has 16 units and wave 2 26: under ten agents a workflow, that is two or three
planning workflows a wave, and a seam review of 26 plans of up to 28 KB (about 730 KB) is more than one
reviewing agent reads well.

**Resolution.** Name `widen-plan-wave.js` with `{wave, units, batch}`: up to seven Fable planners per
workflow; one Opus seam-review workflow that reads the plans grouped by shared surface (hook rows and the
hook core; the state stores; the gates; the agents and methods; configuration and schemas); one Fable
integrator writing `rewrite/plans/widen/wave-<N>/ORDER.md` with exact owned paths and the sanctioned
edits (WP-15). Make each seam a `widen-fix-open` run in a `seam-<n>` worktree, checked and landed like a
unit, before the wave's base is cut; seam 2 covers both files' name sets and the mapping check.

### WP-11 (major). Template 5.4 creates user questions nobody has asked

`UNIT-TEMPLATE.md` 5.4.1: "A block with no measured backstop is an open question for the user, not a
design." The rules that decide from shell text are `read-walls` and `write-scopes` (their Bash halves),
`secrets`, `bash-destructive`, `bash-git` and `merge-guard`; none has a measured backstop in the design
(for `merge-guard` that is `ORCH-7`). So the plans of `walls-read`, `walls-write`, `rules-secrets`,
`rules-bash` and `rules-order` cannot be completed under the template, while `ORDER.md` schedules three
of them in wave 1 "now" and says `rules-order` "finishes merge-guard on the default of no guard".
`STATE.md` "Waiting on the user" holds only `ORCH-7`.

**Resolution.** Mirror one question to the user before wave 1's plans: for a rule that reads shell text
and has no measured backstop, is an early block that passes what it cannot read, with the limit written
in the rule's spec file, right for 1.0, as `ORCH-8` made it for `tests-first`? Meanwhile write that
default into template 5.4.1, so the plans can proceed and the answer can only tighten them.

### WP-12 (major). Ordinary use leaves out improvised commands

`REVIEW-CHECKLIST.md`: a finding is on the path of ordinary use when it fails a row of the plan or "when
you cite the shipped file that leads a person or an agent to it"; it is not when it needs "a spelling no
shipped file uses". Agents improvise read-only shell that no shipped file names. The slice's last two
`rules` rounds were exactly that: `step4-rules-fix-4-C2-4` "Ordinary commands blocked" (any argument
holding `;`, `|`, `&&` or a backtick read as a command), and the fix-5 round's four (arguments of `grep`,
`rg`, `echo`, `python3 -c` read as commands; `#` inside a word; here-strings). `STATE.md` treated them as
blocking the story; under the checklist they would be minor, assigned onward, and found by the story run
or a proof.

**Resolution.** Template 1.4 gets a fixed corpus of improvised commands, taken from the step transcripts
of the probe rounds (`rewrite/spike/probes-round-5/step-transcripts/`) and, once it exists, the first real
run; every rule that reads shell text must pass every command of it, and the checklist counts a block of
any command in the corpus as on the path.

### WP-13 (major). Closing a wave without the story run

`ORDER.md` section 1, "Merged and green": every check, the cross tests, "and the story run
(`tests/e2e/run.py story`, cheap tier) passed on the merged tree; from wave 3 also its pull-request form,
from wave 5 the smoke tier"; section 7, the roster tier before the proofs. `ORCHESTRATION.md` 5.2,
"Closing a wave": every check, the latency test, the generators, the snapshot, `STATE.md`, the record
commit; no story run. The run needs a shell outside the Bash sandbox, costs money under the caps of
`STATE.md` (6 dollars a session, 12 over all attempts at the cheap tier), and its failures need an owner
before the next units are cut.

**Resolution.** Add the story run to "Closing a wave" with the tier per wave, the shell it runs in, the
cap, and the rule that a failure becomes a `widen-fix-open` run on the owning package in a `fix-<name>`
worktree, landed before the record commit.

### WP-14 (major). After a stopped sync: the wrong diff, and emptied regions

`ORCHESTRATION.md` 7.1: the confirmer is told "What this round's fixer changed is exactly `git -C WT diff
<previous mark> <fixed.mark>`"; 7.3: "The first confirmer's diff starts at HEAD". Shown in the scratch
clone with `delta` landed and `epsilon` stopped on a real conflict in `tools/build.py` and a schema: the
previous mark was taken before the rebase, so `diff built..fix-1` listed `widen-delta.json` and the rest
of `delta`'s landed change as the fixer's; `diff HEAD..fix-1` listed the whole of `epsilon`'s change.
Neither shows the resolution.

The stopped sync also leaves the resolver's output staged: `prelude.js` and the three toys with their
generated regions empty, and the conflicted files with markers. Until someone runs `tools/build.py` (which
cannot run while `tools/build.py` itself holds markers), `build.py --check`, `check.py` and the node
harness fail in that worktree. `widen-fix-open`'s text as planned does not say so.

**Resolution.** `unit.sh sync` takes a mark `conflict` when it stops (the worktree as left, markers and
all); the confirmer's diff for that round is `conflict..fix-1`. `widen-fix-open`, for a stopped sync,
tells the fixer that generated regions are empty and staged, to resolve the hand-written conflicts first
and then run `tools/build.py` before any check.

### WP-15 (major). The landing condition cannot be checked

`ORCHESTRATION.md` 5.2 lands a unit only when "its changed files are within what ORDER.md gives it", and
section 10 assumes "a table of sanctioned edits". `ORDER.md` gives owned files in forms a script cannot
compare with `git diff --name-only`: "The same", "Those files", "Workflow files", "Four skill folders",
"rows", "the hook core", "The hub paths of S/ and G/", "The survey and checkpoint modules of S/". Inside
one wave the owned sets overlap: in wave 2 `baseline`'s `G/{gate_*,...}` covers `gate-plan`'s
`G/gate_spec.py` and `G/gate_plan.py` and `gate-wave`'s `G/gate_wave.py`, and `lint`'s `T/lint/` covers
`hook-core`'s `T/lint/test_hooks_wiring.py`; in wave 6 `lint-close`'s `T/lint/` covers `flags-duties`'
`T/lint/test_flag_duties.py`. The sanctioned hunks are scattered in prose (`Ctx.new_content`, the
main-session switch, a spike's own worktree, "one hunk in `S/cmd_init.py`", "one field in `G/jobs.py`",
"the pull-request body"), and a named hunk in a file another unit of the same wave restructures (the hook
core in wave 1) is a hand-written conflict at every landing, which the resolver sends to a fix round.

**Resolution.** Each wave's `ORDER.md` (WP-10) lists, per unit, exact paths or globs that do not overlap
inside the wave, and a table of sanctioned edits (file, owner, unit, hunk). `seal` compares
`git diff --name-only <onto>` with the two and prints what falls outside, as a finding for the fix round.

### WP-16 (minor). `check` and `land`

The prototype's `check` pipes each command into `tail`, so its exit status is that of `tail`. In the
scratch run `unit.sh check beta quick` printed `29/30 checks passed (1 failed)` and exited 0, the stack
landed, and every later unit then failed the same check on the trunk; `check gamma full` exited 0 with a
failed pytest test. The planner noted the exit status
("To finish when installing"); `land` also needs a guard.

**Resolution.** `check` writes each command's output to a file, exits non-zero on any failure, and on
success records the tree id it checked as `refs/widen/<key>/checked`; `land` refuses unless the unit's
`HEAD^{tree}` equals that tree.

### WP-17 (minor). A unit's findings reach no package list

`findings.py` lists a finding under a package only through a triage file's `packages` or through spec
files the finding's `where` names. A unit's finding whose `where` names `next/` paths maps to no spec file:
in the scratch run `WB-alpha-1` landed with no packages and no spec files. A `left-for-builder` remainder
written by a unit is then in no `by-package` list, so the package that must take it never sees it. The
loader of `extra-*.json` also drops every key but the listed ones, so a `packages` key in the unit's file
would be ignored. Also: `STATE.md`'s "When any workflow reports: ... run `findings.py build`, and read
`still_open`" no longer works for a unit, whose records are in its worktree until it lands.

**Resolution.** After each landing the orchestrating session writes `triage/widen-<key>.json` for every
finding of the unit that is not fixed or rejected (not only `still_open`), or `findings.py` reads
`packages` from `extra-*.json` entries. Decide whether `on_slice_path` carries "on the path of ordinary
use" (the template assumes it). Amend the `STATE.md` instruction.

### WP-18 (minor). The sandbox and signing

`ORCHESTRATION.md` section 2: "If the sandbox is on after all ... Agents are unaffected: their only git
write is the mark". Item 41 (`topics/platform-proven-2.md`) shows the sandbox refusing "a write to `$HOME`";
U (`/Users/jmagady/dev2/vsdd-factory-units`) is under `$HOME`, so with the sandbox on an agent's Bash could
not run `tools/build.py`, write a test's cache or regenerate anything in U. The fallback is the scratchpad
(under `/private/tmp`) or the sandbox off, not "unaffected".

Shown from this Opus workflow step: Bash, Write and Edit wrote in a `mktemp -d` directory beside R
(`/Users/jmagady/dev2/.widen-review-probe.*`, removed) with no prompt; neither the user's nor the
project's settings has a `sandbox` key; the shell's `HTTPS_PROXY` is `127.0.0.1:8095` with a mitmproxy CA,
which explains `uv`'s certificate failures. That contradicts `STATE.md`'s "The assistant's own shell runs
sandboxed". Signing: in the scratch clone a plain `git commit` with `commit.gpgsign=true` signed (`%G?` is
`G`) with no prompt, and so did `seal` and the rebases of `sync`; gpg-agent reports the signing key's
keygrip as unprotected. So `UNIT_NOSIGN` is not needed here, and the stated reason for agents not
committing ("can prompt or fail in a background step") did not hold in this step; the trailer reason does.

**Resolution.** Correct section 2's fallback; record the sandbox and signing readings in `STATE.md`; P1
still has to show a Sonnet step writing under U.

### WP-19 (minor). Record commits built over uncommitted slice sources

`ORCHESTRATION.md` 5.3 runs `findings.py build`, `gen_packages.py` and `sections.py coverage
--write-index` in R and commits the ledger, the briefs and the index. While the slice works in R, R holds
uncommitted sources, outcomes and spec edits (115 status entries at the start of this review, 67 at its
end, with step 5's agent and method files among them). The record commit then carries a ledger, briefs and an index generated from files the commit
does not contain, and `outcomes/ORDER` names outcome files that are not in it; `findings.py` silently
drops those names when the commit is checked out and rebuilt (it keeps only names present on disk).

**Resolution.** Until the slice is complete, make record commits only right after a step-boundary commit,
when R's `rewrite/` is committed; or commit the unit's own record lines and leave the generated files to
the next step-boundary commit.

### WP-20 (minor). Slips into R are invisible while R is dirty

Agents start every Bash call in R, and R's `CLAUDE.md` says `cd next && uv run --no-sync python
tools/check.py`; a builder that slips and runs `tools/build.py` there rewrites R's generated files under
the slice builders. `ORCHESTRATION.md` 7.2 looks for this in `git -C R status --short`, which listed 115
entries of slice work at the start of this review and 67 at its end.

**Resolution.** Before each unit workflow the session records a listing of R's files under `next/` and
`rewrite/` with their modification times (`find ... -newer <stamp>` after the run); a unit workflow does
not run while slice builders work in R, which WP-1's hold makes true for most of the slice.

### WP-21 (minor). Remainders named nowhere

From the slice plans' "Left for when the build widens": the `multi` workflow's survey and checkpoint (the
"other eleven surveys" of `step-3/survey.md` include it; `survey-plan` has six and `survey-build` four);
the `{port}` check in `init` and `doctor` (`step-3/jobs.md`); lock liveness by process and the marker
fallback by argument hash (`step-3/records.md`, items 27 and 29; the blueprint's offer 11.2 is still
open); a machine lease (`step-3/records.md`); `status --fix` removing a delivered story's leftover
worktree (`step-4/delivery.md`).

**Resolution.** Name a unit for each in `ORDER.md` section 4 (the `multi` survey to `hub-state`, the port
check to `init-detect` and `doctor`), or a user item for the liveness offer.

### WP-22 (minor). The order of hook rows

`ORDER.md` section 2: rule units add rows "in the order of `rewrite/spec/tables/rules.toml`; the merge
unites them in that order". The resolver keeps "the trunk's first", which is landing order. `select()`
returns rules "in table order", the registry's, and no check ties that order to `rules.toml`.

**Resolution.** Either drop the sentence (order carries no meaning, as `ORCHESTRATION.md`'s additive list
requires) or add the check to `tools/check.py`, and then hook rows are not additive.

### WP-23 (minor). "Reported" and "done"

`ORDER.md` section 1: reported means "no blocker or major open". `REVIEW-CHECKLIST.md`: done means no
blocker and no major on the path of ordinary use, the rest assigned. Use the checklist's.

### WP-24 (minor). Commits beyond step boundaries

The user allowed local commits "at each step boundary". `ORCHESTRATION.md` adds a seal per unit on its
branch, a commit per landing and a record commit per landing on `rewrite/v1`, and commit objects made by
agents (the marks) under `refs/widen/`. None carries attribution, which holds the rule; whether a
landing is a step boundary in the user's sense is the user's to say.

**Resolution.** Mirror it once ("in the widening a unit's landing is a step boundary; agents make
unsigned checkpoint commits under `refs/widen/`, never on a branch") and record the answer in `STATE.md`
"Commits".

### WP-25 (minor). Load-sensitive tests in units' runs

`ORCHESTRATION.md` runs `tests/hooks/test_latency.py` alone at a wave's close, but each unit's builder,
reviewer and confirmer run the whole suite with up to eight suites at once, and both the template and the
checklist say every failure is the unit's own or a defect of the base. Shown: the full suite in a fresh
worktree at the base, under this machine's load, failed
`tests/unit/test_env.py::test_start_retries_on_the_next_port`, which then passed alone three times. Under
the checklist that is a finding against whichever unit sees it, and a round.

**Resolution.** Deselect the latency test in a unit's full run and in `unit.sh check`; run a failure the
base is not known to have once more alone, and only a failure that repeats is the unit's; record a test
that fails under load and passes alone as a finding for its owner (here G1, `jobs-rest`); say so in
section 3 and in the checklist.

### WP-26 (minor). Units that could start earlier

`docs-contrib` (D3) depends only on B7 (`ci`, wave 1) and R1 (`release-tools`, wave 3): wave 4, not 7. The
`env start` loop of `jobs-rest` needs no schema; only its two schemas keep it out of wave 1.

### WP-27 (minor). Departures not written back

`ORDER.md` runs E4 beside E3; E4's brief has `depends_on: [E3, W9, W12, S5]` and the build plan's rule is
that a package is built after what it depends on. D2's brief has `depends_on: []`, while `ORDER.md` gives
"The A, K, W, H, T packages, M5". Record each as a triage or registry change, so a cold reader of the
briefs is not misled.

### WP-28 (minor). `ci`

`ci` builds R0's install check "in a scratch clone of the marketplace repository", outside its worktree,
which section 2 forbids; the pull request there waits for the user (the planner's question). `ci.yml` is
owned by `ci` alone for the whole widening, but B6's ten new lints (wave 2), the conformance and team
suites and the e2e collection all change what CI runs. Give later units `ci.yml` jobs as named hunks.

### WP-29 (minor). No check of computed rules

Three of the eleven `gates` majors were arithmetic or scope errors in a rule the spec states:
`S4R-gates-7` (exempt tests counted as red), `S4R-gates-4` (criteria never read, so `uncovered` always
empty), `S4R-gates-8` (the re-freeze judges unchanged tests). None of K1 to K15 asks for them; a review
finds them only by step 10. Add to the template's section 7 a table of worked examples for each rule the
spec states as a count, a ratio or a condition, with boundary cases, each derived from the spec's
sentences.

## 3. The procedure, carried out

In `git clone --depth 1 file:///Users/jmagady/dev2/vsdd-factory` at `db0d655c` under a `mktemp -d`
directory (removed afterwards), git 2.50.1,
uv 0.12.23, node 24, with the prototype helper from the session scratchpad installed as
`rewrite/tools/unit.sh` and `resolve_generated.py`, `UNIT_REPO` and `UNIT_ROOT` pointing at the clone and a
sibling units folder, and `additive-files.txt` listing `hooks/registry.py` and `config.py`.

| Step (document) | What was run | Result |
|---|---|---|
| Regenerate before the first cut (4) | `sections.py coverage --write-index`, `findings.py build` | `source-index.json` and `ledger.json` changed, as the planner said |
| Commit plans and helper (2) | `git add` of those paths, plain `git commit` | Signed (`G`), no prompt |
| `new alpha`, `new beta`, `new gamma` (2) | `worktree add -b`, `uv sync --frozen --offline`, `onto` ref | About 4 s each; `.venv` made |
| Checks at the base (3) | `unit.sh check gamma full` | See below |
| alpha: a property added to `finding.schema.json`, a `[flags]` section added to `config.py`'s `SPECS`, its own `outcomes/widen-alpha.json` and `sources/extra-widen-alpha.json`, a stray `findings.py build` | `tools/build.py` | `prelude.js` and three toys regenerated; ledger, `ORDER` changed |
| The checks as section 3 gives them, in alpha | build `--check`, `check.py`, node, `spec_lint.py` | Clean, 30 of 30, 53 of 53, 0 problems |
| beta: a property added to `gate-result.schema.json`, a `[team]` section in `SPECS`, its own two files, a stray build | as alpha | as alpha |
| `mark` as an agent would | temporary index, `commit-tree`, `update-ref` | Worked; worktree status unchanged |
| `seal alpha`, `seal beta` | | Signed commits; ledger, `ORDER` and by-package restored |
| Stack: `sync alpha`, `sync beta widen/alpha` | | `config.py` resolved as additive (both sections kept whole); `prelude.js` and the toys merged by git and regenerated; `build --check` clean |
| `check beta quick` | | `29/30 checks passed (1 failed)` (`composed_schemas_match_their_sources`, a toy effect), **exit 0** (WP-16) |
| `land beta` with `STATE.md` dirty in R | `merge --ff-only` | Landed both levels; trunk tree equals the checked tree |
| Record (5.3) | `unit.sh order widen-alpha.json widen-beta.json`, `gen_packages.py`, `sections.py --write-index`, `spec_lint.py`, commit of named paths | `ORDER` gained both names in that order; both findings `fixed`; `WB-alpha-1` has no package and no spec file (WP-17) |
| `drop beta`, `drop alpha` | | Worktrees (with `.venv`) removed, branches and refs deleted |
| A real conflict: delta and epsilon each add a line in `tools/build.py` and a property to `finding.schema.json` | `sync delta`, `land delta`, `sync epsilon` | Resolver cleared `prelude.js` and three toys (regions emptied), left `build.py` and the schema; exit 1, rebase left in progress |
| Fixer's resolution and mark | both sides kept, `tools/build.py`, `mark epsilon fix-1` | Mark's diff against the previous mark includes `delta`'s landed files (WP-14) |
| `continue epsilon` | | Finished the rebase; `build --check` clean |
| Step-boundary snapshot commit after a landing | `commit_snapshot.sh`'s method on a snapshot taken before `land epsilon` | Reverted `epsilon` on the trunk (WP-2) |

The full check at the base, `unit.sh check gamma full`, ran during a load average of 160 to 380 and took
15 minutes 41 seconds: `build --check` clean, 30 of 30 checks, node 53 of 53, spec lint clean, and pytest
`1 failed, 1325 passed, 1 skipped in 938.48s`. The failure,
`tests/unit/test_env.py::test_start_retries_on_the_next_port`, passed alone three times in a row; the
helper exited 0 all the same (WP-16, WP-25).

Conflicts the rules did not resolve: two units adding properties to one JSON schema (by design not
additive; `ORDER.md`'s "a shipped schema is edited by one unit per wave" prevents it); two units adding
to `LITERAL_NAMES` in `tools/build.py` (what seam 2 is for, if seam 2 also covers `build.py`); an
add/add conflict is reported by the resolver as "added or deleted on one side", which misnames it.

Not shown: anything from a Sonnet step; anything under the planned units root; more than one full
suite at once (by this review).

## 4. The template and the checklist against the record

For each major (and blocker) of `step3-survey`, `step4-gates` and `step4-rules`: would a plan written to
the template have prevented it, and would a review run to the checklist have found it.

| Finding | Kind | Prevented by the plan | Found by the review |
|---|---|---|---|
| S3R-survey-1 lock held after an exception | K10 | Yes, 5.2 (exceptions beside kills) | Step 9 |
| S3R-survey-2 hotfix and hub not refused | K4, 1.3 | Yes, 1.3's loud refusal | Steps 6, 9 |
| S3R-survey-3 worktree removed outside git | K10, K11 | Partly (a person's delete is not a kill) | Step 9 |
| S3R-survey-4 sandbox guessed from message text | K5 (a tool's output) | Yes, 5.4 | Step 13 |
| S3R-survey-5 six outcomes fixed in part | K2 | Yes, section 6 parts | Step 8 |
| S3R-survey-6 membership check untested | K1 | Yes, breaks | Step 7 |
| S4R-gates-1 (blocker) demo signature | K3 | Yes, section 4 at the base commit | Step 5 |
| S4R-gates-2, -3, -10, -11, -12 result shapes and records | K3 | Yes, path table and one builder | Step 5 |
| S4R-gates-4, -7, -8 criteria, half rule, re-freeze scope | none | No | Step 10, if the reviewer reads the arithmetic (WP-29) |
| S4R-gates-5, -6 kill between writes, in-place write | K10, K4 | Yes, 5.2, 5.1 | Step 9 |
| S4R-gates-9 crash on legal input | K15 | Yes, 5.1 input rows | Step 9 |
| S4B-rules-4, S4R-rules-12 the builder's account | K12 | Yes, section 8 | Steps 2, 3 |
| S4R-rules-1, -3, -6, -7 and the fix-3, fix-4 tail | K5 | Classified (early block, open list) | Step 13, capped; ends the rounds |
| S4R-rules-2, -5, -C1-2 paths and git facts | K11, K6 | Yes, section 4 facts, 7 environment | Step 12 |
| S4R-rules-4 two project-root finders | K8 | Yes | Step 10 |
| S4R-rules-8, -10 cannot measure | K4 | Yes | Step 9 |
| S4R-rules-11, -14 tests that cannot fail | K1, K2 | Yes | Steps 7, 8 |
| S4R-rules-13, -15 spec text, briefs not edited | K9 | Partly: a brief or registry edit is outside the unit's files, and no one is named to apply a finding's replacement text | Step 11 |
| S4R-rules-16 remedy that fails | K13 | Yes | Step 5 |
| S4R-rules-C1-1, fix-3/4 regressions | K7 | Yes, the fixer's rules | Confirmer step 3 |
| fix-4-C2-4 and fix-5: ordinary commands blocked | K5 | No (WP-12) | Found, but rated minor |

Would still get through: blocks of commands agents improvise (WP-12); arithmetic and scope errors in a
computed rule (WP-29); seams between units of one wave, which neither unit's review can see and for which
no cross test has a home (WP-3); load-induced failures treated as the unit's (WP-25); what only the real
platform or the story run shows, which the checklist never runs (WP-13); spec-text findings against
another package's files, which nobody is named to apply. The stop rule would have ended the rules unit's
rounds after two passes for `tests-first`, and would have left `merge-guard` waiting on a user question
(WP-11).

## 5. The order: what was checked

- The 86 packages of the registry (74 in `registry.toml`, 6 in each of `registry.d/d31.toml` and
  `d33.toml`) each appear once in section 6, with no extra; every package but B3 and B4b (built whole,
  nothing left) is in a unit of section 4; 87 unit keys, waves of 16, 26, 20, 9, 6, 4, 5 and one at the end.
  Section 4 and section 6 agree on every package's units.
- Every brief's `depends_on` was compared with the waves of the units that build the dependency. Apart
  from the intended partial builds (a package finished in a later wave by its hub, lint or proof part), the
  departures are the same-wave needs of WP-3.
- The open findings per package match `ORDER.md`'s counts where it gives them, but for S3 (27 now). Open
  blockers: `P3SEAM-01`, given to `gate-plan`. `PR6-1` to `PR6-3` have no owner (WP-6).
- The user's condition on feature flags ("as long as we can change the default and then do overrides"):
  `flags-core` builds the `[flags]` keys with `require` and the story keys `flag` and `flag_exempt`;
  `flags-plan` shows each override in `vsdd status`. Both rest on the configuration schema that
  `config-set` creates in the same wave (WP-3).

## 6. Against the user's rules

| Rule | Where the plan stands |
|---|---|
| Fable plans, Sonnet builds, Opus reviews, at extra-high effort, set on every step | Kept for units and conflict rounds; not stated for seams, probes or wave planning (WP-6, WP-10). The scripts should pass model and effort explicitly |
| Under ten agents a workflow | Each unit six; wave planning needs several workflows (WP-10) |
| Commit at step boundaries, push when asked, no attribution, no `--no-verify` | Attribution and `--no-verify` kept; per-landing commits and marks go beyond the user's word (WP-24); a step-boundary commit can lose work (WP-2) |
| Every finding has an outcome | Not met for split packages (WP-4), unit findings with no package (WP-17), leftovers with no later unit (WP-7), `PR6-1` to `PR6-3` (WP-6) |
| Survive a cold start | Section 8 of `ORCHESTRATION.md` is good; the prototypes are in the scratchpad until installed; launch args in the repository |
| Mirror before a new capability | Kept for D36 and `ORCH-7`; the template's 5.4 creates questions not yet mirrored (WP-11) |
| E3, E4 and M5 gate cutover | Kept: `cutover` After the three proofs, each push and tag on the user's word |
| Speed: plan the next stage while this one builds | Kept in intent; the barrier waves and the missed chain cost it (WP-8, WP-9) |

## 7. Platform assumptions

Shown by this review: an Opus workflow step writes with Bash, Write and Edit in a new directory beside
the repository with no prompt; a signed commit, a rebase and an amend need no prompt; no `sandbox` key is
set in user or project settings. Not shown: the same from a Sonnet step (P1); writing under the planned
units root itself; the full suite in eight worktrees at once on this machine (P3); a hook command or a
detached job worker writing under `.git/worktrees/` with the sandbox on.
