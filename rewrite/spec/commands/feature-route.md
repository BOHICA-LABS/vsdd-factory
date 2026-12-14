---
kind: command
id: feature-route
package: G5
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.4]
---

# `vsdd feature route`

Derives a change request's route from the stored change analysis and writes it into `cycle.json`.

## Syntax

`vsdd feature route --run <id> [--delta-file <path>]` (finding P3SEAM-01). The change analysis is
the file the delta step wrote; the tool validates it — an object of exactly nine keys: `intent`
in the intent list the survey reads (`surveys.feature.INTENTS`, P5), `severity` in the survey's
severity list or `""`, `contracts_changed` (ids of contracts that exist — a contract artifact of
the project defines each), `contracts_added`, `modules`,
`critical_modules` (at most 200 strings of 1 to 120 characters each, the critical ones within
`modules`), `ui` a boolean, `cross_repo` a list of non-empty repository names, `files_estimate` an
integer from 0 — no key may appear twice — and stores it as the `delta` key of the cycle's
`feature` closure (D2). Without `--delta-file` the stored analysis is derived again, to the same
bytes.

## What it does

The delta-and-route stage's closing command: "the tool derives the route from the delta record the step just
wrote, writes it into `cycle.json`, and for the standard route marks the run as an amendment. No clerk
step." The rule, one row per fast route in the order they are tried, the first whose conditions hold
naming the route and the fall-through `standard` ([[table:routes]]):

- `hotfix`: the intent is `bug-fix`, the severity `critical`, and no contract changed or was added.
- `bugfix`: the intent is `bug-fix` and no contract changed or was added.
- `trivial`: the intent is `feature` or `enhancement`, no contract changed or was added,
  `files_estimate` is at most 10 (`STORY_FILES_MAX`), and no critical module is touched (D12).
  Critical modules are the map's — a module `checks.modules.read` gives as `critical`, joined with
  the analysis' `critical_modules` — and every delta module the map gives no row for is a reason
  too: a module with no row is never `trivial` (D12). A module map that cannot be read, or a
  reader that is not on the stack, is a reason in `reasons` and never a trivial route. The
  analysis' `modules` are the map's module names under whose `paths` a file the change touches
  lies, and a file under no module's paths names no module. On a fast route the plan gate holds
  the change's own story to these modules (`P-ROUTE:module`, [[command:gate-plan]]): a story
  that rightly needs a contract of another module is answered by the analysis redone and this
  command run again by the run whose request opened the cycle, which stores the new analysis and
  derives the route once more.

Every refused fast route leaves its reason in `reasons` ("not a hotfix: the intent is …", "not
trivial: 11 files, over the 10 a trivial change touches", …). Until hub-state, a non-empty
`cross_repo` answers `ok: false` with "hub layout is not built yet" and writes nothing.

The writes, in 5.2's order (a kill in a gap is finished by the next call): the analysis as the
`delta` key of the cycle's `feature` closure, the route into `cycle.json`, the run's amendment
flag, the record. Each write repeats to the same bytes. A run that holds the amendment answers
`standard` and leaves `cycle.json` untouched, and in a single project the analysis given with
`--delta-file` replaces the first request's stored analysis in a standard-route cycle, the only
one a feature run holds the amendment in (at a hub the call answers as before and stores
nothing; and the call replaces a stored analysis only while none of it names a repository — a
stored `cross_repo` is never replaced by the call, whatever the layout reads at the call): the
cycle's `feature` closure holds it when the call answers, and the run's later
stages, each handed the closure's file, and the spec packet's analysis lines read it (without
`--delta-file` the stored analysis is derived again, to the same bytes); the run whose request
opened the cycle derives the route and writes it, and on `standard` marks the run as holding
the amendment (CL-R1):

| At the call | Result |
|---|---|
| The run holds the amendment | `standard`, `amendment: true`; in a single project the analysis given with `--delta-file` replaces the stored one as the closure's `delta` in a standard-route cycle, the only one a feature run holds the amendment in — at a hub the call stores nothing, and a stored analysis that names a repository is never replaced; `cycle.json` untouched |
| It does not; the cycle's `request` is the run's and its kind `feature` or `hotfix` | derived; `route` written; on `standard`, the run marked as holding the amendment |
| Neither | `ok: false`, "run \<id\> did not open cycle \<c\> and holds no amendment" |

The first row is the amendment's alone: the survey marks a run only while the cycle has no approved
`spec` decision of its own (P3REQ-08), so every run of the cycle's own request that holds no
amendment derives the route again and writes it, a fall from `standard` among them.

Writing the route into `cycle.json` is what makes it readable anywhere: "The `route` field of the cycle's
`cycle.json`, which is tracked, so the route table and the `verify` survey can read it in any clone; the
amendment flag in the run record. `vsdd feature route` writes `route` only in the run that opened the
cycle" ([[record:cycle]]).

"The route result also lists `readiness`: the chore stories the project still needs — a `scaffold`,
`harness` and `ci` need per readiness lack (a source file at the integration head; a test command, a
JUnit report path, a `tests` file and a measured suite, and while the scaffold is lacking a test command,
a JUnit report path and a suite not measured `no_report`, the first test and a suite of `none` being
the scaffold chore's to give, except that a configured build, lint or format-check command keeps the
harness lack a missing `tests` file or a suite of `none` finds and never adds one (ORCH-684); the
lift standing only where a scaffold chore can still run for the measured root: at a hub's member,
and where a chore of the scaffold's method stands done in any cycle or descoped, the harness
lack is the first clause's (a test command, a JUnit report path, a `tests` file and a measured
suite), and a test command of blanks alone is no command (ORCH-742, ORCH-743); a limit of 1.0:
a hub's member is measured in its own checkout, which holds none of the hub's stories and cycles,
so a hub's empty member is asked its scaffold chore and its harness chore both; CI
when a remote exists and CI is not arranged, `delivery.ci = "none"` alone while delivery-pr is not
on the stack), each met by a chore whose resolved method the lack's; and one `story` need of the kind
the route tells the story-writer to write: `fix` on `bugfix` and `hotfix`, `feature` on `trivial`. `standard` lists no readiness. At
a hub the readiness lacks are measured once a `[[repo]]` entry: the item's `need` carries the bare
lack and its `repo` names the member, so the chore that meets the lack carries `repo:` with the
member's name."

At a hub a member's `ci` lack ends once that member's own CI chore is delivered: a chore of the
standing epic E-0, not dropped, of method `ci`, that carries `repo:` with the member's name; another
member's chore ends nothing.

A limit of 1.0: no route names a story of kind `docs`. A change whose whole deliverable is
documentation is therefore not delivered by the feature workflow: its fast route writes a `feature`
or `fix` story, whose implement step is the implementer's, and the implementer may not write a file
of the `docs` class ([[rule:write-scopes]]), so the story stops `blocked` and no choice of that stop
delivers the change; `descope` leaves the cycle ([[workflow:feature]]). A `docs` story is written by
a plan (ORCH-959).

On a project with a baseline, a part measured there only as an exit status, and that failed there,
is announced by the measured gates: the notes of the gate's result say that it cannot fail the gate
([[topic:brownfield]]).

## Who may call it

"`architect`, `clerk`" — the architect, "as the last act of its delta step".

## Output and failure cases

The `route-data` shape: the `gate-result` keys (`ok`, `gate` `route`, `subject` the cycle, `passed`,
`sha`, `evidence`, `failures`, `findings`, `metrics`, `error`) plus `route`, `amendment`, `stories`,
`readiness` and `reasons`, with a record written last. Refusals (`ok: false`, exit 1): a run that is
no feature run or that neither opened the cycle nor holds the amendment; a change analysis that is
absent, not a file, over 16,000 bytes, not UTF-8, not JSON, or no JSON object; no stored analysis
and no `--delta-file`
("no stored change analysis for run \<id\>; give --delta-file \<path\>"); a `cross_repo`
change before hub-state. The file failing its grammar is `passed: false` with each problem a failure
line, nothing written.

The items of `readiness` and `stories` are typed by the shipped [[schema:route-data]], not as story
units, because the route is derived before any story exists: a readiness item is
`{need, kind, method, repo, depends_on}`, a cross-repository story descriptor `{repo, depends_on}`.

## Team use (decision D33; built when the build widens)

On the standard route the command takes the `spec` claim, and answers `ok: false` with the holder when
another clone has it ([[table:work-claim-scopes]]).
