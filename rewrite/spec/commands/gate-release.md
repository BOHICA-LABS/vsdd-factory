---
kind: command
id: gate-release
package: G6b
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.6]
---

# `vsdd gate release`

Runs the release checks as one job: baseline, formal, perf and ui.

## Syntax

`vsdd gate release [--only <check>] [--repo <name>] --run <id>`. A job command
([[topic:long-commands]]).

## What it does

The `verify` workflow's measured checks as one job. The baseline check ("`vsdd gate release --only
baseline`") "runs every round, first, alone". It blocks when: "The suite, lint or build fails; a
traceability link is missing; a module's mutation score is under its criticality threshold; a scan reports
critical or high; documentation links or references are stale. On a project with a baseline record these
are compared against it: only what is new blocks, and the thresholds apply to modules the cycle touched"
([[record:baseline]]). A contract whose only reaching criterion was a descoped story's is named by the check,
in its row's `descoped` key, and in the release packet under `Contracts no story of the cycle delivered`,
and fails nothing; [[command:coverage]] lists it under `descoped` (ORCH-726). The suite and lint rows are judged against the cycle's baseline by the wave gate's own
reader ([[command:gate-wave]]): the reference is the report at the cycle's base, a cycle's own tests are its
delivered stories' red tests, a part no take has measured is judged without the baseline, a baseline the
registry serves nothing of leaves the rows judged as before with `metrics.baseline_error`, and a served record
that cannot be applied fails the suite row loud and leaves the lint row judged as without the baseline,
`metrics.baseline_error` naming it. The wave gate's judge keeps the command's own exit line where nothing in
the command's report accounts for its non-zero exit (the suite's report names no failed case, the lint part
is in mode ids and its report names no finding, or the part's run ended by a signal — a negative status,
which a runner answers where it exec'd its program, or the shell's own 128 plus the signal's number, 129 up
to 128 + the system's highest signal number, where the lane's shell did not, the reading's limits as the
wave gate's page states them — the suite's part in
a mode other than exit, the lint part in mode ids), as without the baseline; a lint part in mode exit that ran is judged by the wave gate's judge
alone; a lint that did not run fails the row with its own line, `lint did not run`; a part that failed at
the baseline and has no report excuses the suite's exit only while the command exits with the status the
record holds, a record that holds a death by signal in either shape (a negative value, or the shell's
129 up to 128 + the highest signal's number) excusing nothing ([[record:baseline]]); and a lint part
in mode ids whose report cannot be read does not pass. The release gate adds
no rule of its own to the judge's answer.

The measured job "runs every measured check that is due as one job: `formal` (for every verification
property in scope whose module changed), `perf` (when budgets are configured), `ui` (UI products). The
checks run in parallel inside the tool; `--only <check>` selects one." It blocks when: "A proof fails, a
fuzz target crashes, or a property has no harness (fixed by a `harness` story that the verifier builds); a
regression beyond the budget; a UI check fails."

Required checks by the cycle's route: "standard and first release, all that apply; `trivial`, the suite
and traceability (decision D40, answer 3); `bugfix`, baseline, one adversarial pass over the delta,
scenarios for the regression subset, security when the module is critical or high, formal for affected
properties; `hotfix`, baseline and one adversarial pass." "Evidence is tied to the commit, so after a fix
round the tool reports which checks are out of date and only those run again."

## What the build decides (wave 3; decisions D1 to D13, RG3 Q1 to Q5, Q11)

The subject is the run's cycle; the head is the cycle's delivery target's — for a hotfix cycle the
`hotfix/<version>` branch, made at the release tag when absent ([[topic:worktrees]]), read in one place,
`_target`, by `measure` and by `standing`. The base is the `delivery.base` among the cycle's delivered
story closures that is an ancestor of all the others, else the head; two diverged bases are refused.
`--only` names a check, never a row (decision D2). The job runs each route's table: the baseline's rows
(build, suite, lint, traceability, mutation, coverage, scan, docs) first, alone (decision D3) — the rest
only when they passed, the reason in `metrics.skipped`. The rows run in the integration worktree; the
worker measures under the local delivery lock with gate-wave's proof and records the merged check by
check (decision D8) under `gate-release.lock`.

A check *stands* at the head when the record there holds it passed with today's stamp (decision D4): 16
hex digits of the SHA-256 of `<row>⇥<due answer>` over the check's rows, for `formal`, `<id>⇥<method>`
of the formal set, and for `baseline` the served baseline record's line — its name, every part's
mode, exit and digest from the summary (the record's parts the check's rows read among them), and the
digest of the cycle's own red tests. A pass is served while the commit, what is due and the
baseline record are unchanged; a failure never (decision D5). The carry of a pass across a fix round is by commit, never by patch id, though
the record stores the subject's patch id. A full call's `passed` is `standing`'s complete; an `--only` call answers
and records under `<subject>.<check>` and merges into the record the full call reads (RG3 Q4).
`standing` ([[workflow:verify]] closes a verify round on it) answers
`{ok, error, cycle, sha, base, route, required, checks, out_of_date, complete, proven, flaky}` and never
raises; a required check with no entry at the head is `due`, so `complete` waits for every required
check's measurement; `review_rounds` answers the release perimeter's measured rounds, which the command writes into
the cycle's `verify` closure when it answers a measured or served call and a required check is failed or
`standing` is complete (RG3 Q1). A round's entry carries the number of the loop it was measured in
where that is not the first, and `review_rounds` answers the entries of the loop the closure judges
alone; a closure that names no loop is judged at loop 1 and read whole.
Where the caller names the judged cycle (`cycle`) the closure read is that cycle's own; with none named, the one the open cycles hold (ORCH-2311). A failed round stores its findings cut — key, severity, category, scope,
owner, the check that raised it (`check`), the location path, 80 characters of title and, that the verdict's
judge rates a stored finding as the gate raised it, the spec_ref and the repro kept to 512 characters, and
grounded where the finding carries one. A round stores eight findings at most. A later call at the same head
and run replaces the findings of the checks it measured; of each failed check it did not measure the round
keeps the first stored finding in a place of the eight held for it, and the others as far as places are left,
until a call measures that check; findings stored before this rule carry no check and, while a failed check goes
unmeasured, keep one held place together; a call that measures every failed check
keeps none of them. This call's findings stand first, and the kept findings behind them in the order the round stored
them (fix-measured-verdicts-C2-1). The round's own entry carries
`proven` as a list of ids, and freezes nothing — the closure's frozen `proven` key is survey-build's to write (plan 1.3).

What the gate asks of the cycle's story units — the refusal while a story a run admitted stands
open and not descoped, the forms of its line, the cut of a failure line and a hub's joined answer,
and what takes the story out of the cycle on each route — stands on
[[topic:gate-release-stories]].

Coverage is never measured: a floor in `coverage.min` fails the baseline with the remedy to remove it
(decision D10, D40 answer 5). A scan result is severe when its SARIF level is `error`; the baseline's
scan part decides which severe results are new, and a report that cannot be read leaves the exit code
deciding (decision D11). The report's `security-severity` field is not read: the level alone decides, so a
result whose severity is marked only there is judged at its level. The formal set: properties neither withdrawn nor retired, of method `proof`,
`model-check` or `fuzz`, whose module the range touched or cannot be told (decision D12) — a property
has a harness when a tracked `harness`-class file names its id as a whole token, the `harness`
frontmatter key has no reader; `commands.proofs` runs for proof and model-check, `commands.fuzz` for
fuzz with `{seconds}` filled from `limits.fuzz_seconds`; `unit`, `property` and `manual` properties are
listed, never proven. `commands.bench` names `{report}` and writes a JSON array of `name` and `value`,
lower is better (decision D13, RG3 Q5); the reference is the same command at the cycle's base, taken
once per command text and kept beside the base reports; a benchmark fails when
`head × 100 > base × (100 + perf.regression_pct)`, exactly. A benchmark where higher is better is outside
the grammar: a value under 0 is refused with the reader's line, and one that parses is judged as lower is
better.

The baseline's `mutation` part (RG3 Q11, BL-1): the ingest take and the release measure it — one
identity `<module> <detected>/<valid>` per module under its kill rate — and a module whose failing
identity the part holds is inherited at the release, so only what is new blocks a brownfield project
([[record:baseline]]); the green gate never takes it. Findings follow the checks' tables
([[schema:finding]]); a result carries at most 12, the rest counted.

## Who may call it

`clerk` ("baseline-r<k>", "measured-r<k>").

## Writes

Evidence ([[record:evidence]]). The results feed the convergence report the checkpoint writes.

## Output and failure cases

"Gate result" ([[schema:gate-result]]); failing checks are reported with the others, and the fixes route
through [[command:story-new-fix]] (`--verify`).

## Feature flags (decision D31; built when the build widens)

The job gains one check, `flags`, and the baseline check gains F-RUNBOOK: the rows of
[[table:flag-release-checks]] and of [[table:flag-story-checks]] whose `form` names this job.

## Team use (decision D33; built when the build widens)

Where T-NOTICE's `runs` cell has it act ([[table:team-delivery-checks]]), with team use on or off, the
gate lists the hand commits
since the last wave as `metrics.hand_commits`, each with its patch, and fails when it cannot measure that range,
as the wave gate does ([[table:team-delivery-checks]], T-NOTICE).
