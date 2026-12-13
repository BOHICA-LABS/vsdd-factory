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
owner, the location path, 80 characters of title and, that the verdict's judge rates a stored finding as
the gate raised it, the spec_ref and the repro kept to 512 characters, and grounded where the finding
carries one. The round's own entry carries
`proven` as a list of ids, and freezes nothing — the closure's frozen `proven` key is survey-build's to write (plan 1.3).

What the gate asks of the cycle's story units: the measurement refuses, before it measures and with
the story's id, while a story unit a run admitted to the cycle stands open and not descoped — the
reader the verification's start asks (`every admitted story of the cycle is delivered or
descoped`), asked again where the gate would otherwise pass. The gate spares a story the asking
live run's own fix round admitted — the story closure's `admitted_by` is the asking run; a story
an earlier run admitted, which the survey handed into the run, is refused for until it is
delivered, a run with `only=` among the forms. A person's descope
(`vsdd decide <kind>.<story> descope`) is the way out on every route but the hotfix kind; the
refusal's line takes one of three
forms by the state of the story's blocking decision — the one the verification's admission
reads, the story closure's `decision` or the first of `spec-gap.<story>`, `blocked.<story>` and
`finding.<story>` that stands open or settled rejected — and of `merge.<story>`: the merge
decision's own two verbs (`vsdd decide merge.<story> approve`, `vsdd decide merge.<story>
reject`) where a merge decision of the story reads open; the blocking decision's own descope
command or the delivery, as the line prints it (`descope it (vsdd decide <kind>.<story> descope)
or deliver it`) where it reads open, of any kind, no `blocked`
decision being opened beside it; and, where the blocking decision reads `rejected` — a person
has answered, and the command alone takes no story out — `run /vsdd-factory:verify: its first
step takes the story out`, or, where no decision of the story stands, or one is settled while
the story still stands open, the step that works at the gate and at the release frame's close,
which open nothing: `run /vsdd-factory:verify: its close asks you about the story`. On a fast
route — `trivial`, `bugfix` or `hotfix`, or kind `maintenance` — the verify survey is refused
at its first row, and every line of these forms that would name the verify step names the
story's own run instead (`run /vsdd-factory:story <story>`) where that run answers: no
decision of the story stands, or its blocking decision is settled with a choice that is no
descope and no reject, and the story waits on no request's hold; where it waits on one — an
amendment's (a spec-gap decision settled `amend` among them) or a spike's — the hold's step
as the story survey words it, no run, whose survey answers the wait. Where the story's blocking decision is settled `descope` — or its merge
decision `reject` — the story's own run takes the story out, and the line names that run and
what its first step does: `run /vsdd-factory:story <story>: its first step takes the story
out`; typed, the run takes the story out through the one rule the verification's admission
uses, and the story closure's `descoped` names the decision. On a cycle whose kind is
`hotfix` no story run is built, and the line says the limit in plain words: the frame's
two roads in words, and no command — `the hotfix cycle is not built yet, and the
feature survey builds the story's unit; where the frame's decision stands, its descope
with the next feature survey takes the stories out and, where none is kept or merged,
closes the cycle with no release`. These words print while the cycle's record holds one of
the routes the feature survey acts on — `trivial`, `bugfix` or `hotfix`, the routes on
which the survey builds the story's unit and reads the frame's descope; on any other route,
and where the record writes no route, the line says instead `the hotfix cycle is not built
yet, and no step of it takes the story out; the story stands where it is`. A failure line of a
gate is cut at 400 characters, its end going first and with no mark of the cut; where the release
gate's line for the open stories is longer, the entry in `failures` ends cut and, in a single
project and at one member asked with `--repo`, the answer's `error` holds the line whole. At a hub
asked with no `--repo` the joined answer holds each member's line behind its name (`<repo>: `) cut
at 400 characters, the answer's `error` the first failing member's line whole or the hub head's
fault, and a list of more
than 20 lines cut once to 19 lines and one count line `and <n> more`, the head fault's line first
and every failing member's first line next, so that every failing member is named while at most 19
fail, 18 under a head fault where the list is cut, and beyond that a person asks each member with
`--repo` and its name. Where the joined `error` holds one of the phrases the release command reads
as a caller's fault, the command answers exit 2 with that one line, long or short, as today. The gate
and the release frame's close keep refusing until the story is out of the cycle: on a
standard cycle a typed descope settles the decision and the next verification's first step
takes the story out; on a fast route the story's own run takes a descoped story out; on
a hotfix kind neither the story's own run (refused at its usage) nor the verify survey
(refused at its first row) takes the story out — while no spec or brief decision of the
cycle is settled drop the cycle's own close refuses too: typed with no version it names
the released version, and typed with one it is refused while no release decision is stored
approved, and its line between the person's descope and the next feature survey names the
feature survey with the change request (where one is settled drop, the close closes, with
the version typed or with none); where the frame's decision
`blocked.feature` stands, or at the frame's own gap
`spec-gap.feature`, the person's descope (`vsdd decide <that id> descope`) with the next
feature survey, on the routes `trivial`, `bugfix` and `hotfix` or where no route was ever written,
takes the stories out by
the one rule — on those three routes the feature survey that opened the
cycle builds the story's unit, and the survey takes the feature out and, where none is kept
or merged, closes the cycle with no release. With both decisions of the frame open each is
descoped before the survey takes the stories out: the descope of one leaves the next feature
survey waiting on the other. Whether a person's own run opens
`blocked.feature` there is not shown. The plan's own wave stories
stay the wave gate's police. At a member, that member's stories alone are judged.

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
