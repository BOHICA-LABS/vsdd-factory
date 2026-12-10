---
kind: workflow
id: ingest
package: W9
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.8, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `ingest`

Reads an existing codebase and records what it is: module map, recovered contracts, architecture,
conventions, the dependency list, the toolchain, security and verification gaps, and a measured
baseline — ending at the spec decision on the recovered baseline.

Arguments: `guidance` is the main argument: the text typed after the command. `source` is given
only with `as: reference` and is the name of a clone under `.reference/` ([[command:survey]],
`reference_present`). `as` is `project` or `reference`, `project` when absent; with `project` a
`source` is refused, and with `reference` the `source` name becomes `--subject`. `repo` passes the
repository through to the survey, and a `repo` that is not a repository name — letters, digits,
dot, underscore, hyphen and slash, a letter or digit first, no `..` — is refused at the door with
no call made. Preconditions: none beyond the common one ([[table:preconditions]]). The codebase root of a
run is the survey frame's `source` when it is an absolute path; for a reference run whose frame
does not name one, it is the clone under `.reference/<source>` in the project directory (a
departure from plan D2's `blocked`, which kept the run from deriving the root); for a project run
it is the project directory, and a project survey that answers no project directory and no frame
source stops the run `blocked` before any step.

## At a hub

At a hub the prompts of the hub-level run cite each source file as `<member path>/<file>` — the member's
directory under the project root, then the file's path inside it — and the architecture step's toolchain
prompt asks one `[[repo]]` table a member in `.factory/specs/architecture/toolchain.toml`; a single
project's prompts stand without the citation sentence and the toolchain ask. The one
hub-level run closes each member's standing ingest closure whose baseline it took: its checkpoint's
close closes it where the member's baseline record stands, reads whole by the record's own reader and
was taken at the member's present head, and a member whose record does not stand stays open and is
named. The script's only other change at a hub is the member of a member's own run: a step record of a
run framed with a member carries the member's name, as the next paragraph says, and the member's run's
prompts scope the member's folder — the codebase root is that member's folder, its modules are the
member's files alone, and the script names the run's analysis files apart from the hub-level map's by
the member (`inventory-<member>.md`, `module-<member>.<slug>.md`, `synthesis-<member>.md`,
`security-<member>.md`): the map's task names its inventory file, the contracts row reads it, and the
module's file carries the member's mark whatever the map names the module.

A member's own ingest is a run opened by `--repo <member>`, for a member that is not yet baselined: the
survey frames it as that member's project run, and the script stamps the member's name on every step
record of the run. It runs the project pipeline and closes by the project rule at the hub's one `spec`
decision, never by the two reference stages. With the specification approved the run holds the
amendment: the ingest gate measures it, the decision opens again, and the next approval approves the
amended set ([[command:gate-ingest]]). Before any agent starts the survey refuses a member's run that
cannot end — a member whose baseline stands, a member the hub's file does not name, and a run that
would hold no amendment where one is owed — with the sentence that says which.

## Stages in order

### survey

- Step and agent: clerk.
- Produces: survey with a file inventory by directory and language.

### map

- Step and agent: codebase-analyzer, method `ingest-broad`, on the builder tier by the roster's
  `[overrides]` ([[table:roster]]).
- Produces: the module map (module-map data), which the script fans out over.
- Gate: the script's own: 1 to 30 modules, each with a name, a list of paths and a slug that is
  neither empty nor shared; one retry with the gate's reason, then the run stops `blocked`.

### analyze

- Step and agent: codebase-analyzer, method `ingest-deepen`, on the builder tier by the same
  override, one per module, as a pipeline.
- Produces: per-module analysis — behaviours with file citations, conventions, dependencies, existing
  tests.

### validate

- Step and agent: adversary (reviewer), method `review-extraction`, the second pipeline stage for
  each module; corrections by codebase-analyzer (planner tier, method `ingest-deepen`), at most 2
  rounds.
- The chain is one converge loop at the `spec` perimeter, cap 3, no arbiter: the analysis step,
  then at most three passes of the extraction review and two corrections. The loop's steps
  carry no pass identity, so the tool's rebuild never joins them to a review's passes; validation
  starts at pass 1 in every run, since a `done` review record does not say it was clean. A module
  whose extraction is still contradicted after the third pass stops the run `blocked`, naming the
  modules; a chain whose analysis or correction failed stops it `failed`; one that was blocked, or
  refused by the budget, blocks it. The stop names the step
  that stopped the chain and its cause: blocked or not run to done (with the step's summary), a
  review that accounts to a commit other than the head, still contradicted at the cap, or an error
  thrown by the chain; a chain that throws fails the run, and the chains behind it still run.
- Produces: confirmed or corrected analysis.
- Gate: no claim contradicts the code.

### coverage and baseline

- Step and agent: clerk running `vsdd gate ingest` ([[command:gate-ingest]]) as one job; a second
  analyze round over the files no analysis cited, at most 2 rounds.
- The relay runs at most three times a run; between two measures, the first 200 uncited paths
  travel, as JSON in one analyzer prompt, in chunks of 40 through the chains of the validate stage,
  and a chain that failed or stayed contradicted stops the run, as in the validate stage. With the
  share unmet after the third measure, the run closes `blocked` with the share. A run resumed past
  the gap rounds — the synthesis stage is done — with a gate that no longer passes stops `blocked`
  with the share and the remedy, and never measures on. The remedy is worded, not implied: the
  stop names the count of uncited files and the first three, the analysis directory to cite them
  in, and the command to run after — `/vsdd-factory:ingest` again, which measures the gate and
  closes the run.
- Produces: coverage evidence, and the measured baseline — the suite result with the identities of
  the tests that fail today, lint and format findings, the mutation score per module, scanner
  findings in existing dependencies, and whether a suite, a JUnit report and CI exist.
- Gate: cited source files at or over the configured share.

### synthesize

- First codebase-analyzer, method `ingest-synthesis` (`analysis/<scope>/synthesis.md`). Then
  architect, method `architecture`, alone — the recovered contracts cite the subsystems it writes
  and read its module map (recovered architecture, module
  criticality, `conventions.md`, `review-rules.md`, `dependencies.toml` with the current dependencies
  as the approved list, and `toolchain.toml` with the commands the project uses or, where it has
  none, the ones a harness story will provide). Then, in parallel: architect, method
  `verification-assessment` (the verification gap analysis, an assessment of kind `verification`,
  given the measured baseline); product-owner, method `recover-contracts` (recovered contracts
  marked `origin: recovered`, scenario seeds; its task names the product spec directory
  `.factory/specs/product` and the module map `specs/architecture/modules.toml`);
  security-reviewer, method `security-review` (security and dependency audit, written once to
  `analysis/<scope>/security.md`). Last product-owner (project context, method `domain-spec`; its
  task names the product spec directory and the recovered contracts under it).
- Produces: the baseline that `feature` and `spec` build on.
- Gate: every step `done`; each method validates what it wrote.

### review

- Step and agent: adversary (reviewer), method `review-specs`; fixes by the owning planner.
- One adversary a pass, at the `spec` perimeter with a cap of 2 over the survey's used rounds
  ([[topic:convergence]]). The review's task names the analysis, the architecture and the product
  spec directories. The fixer of a finding is its owner among codebase-analyzer (method
  `ingest-deepen`), product-owner (method `recover-contracts`) and architect (method
  `architecture`), asked in that order; a `coverage` finding is routed by its item; any other
  owner is disputed by the script, with no step. A walled finding reaches no fixer
  ([[topic:walled-findings]]). At the cap the run goes on to the close. The loops' fix rounds hand
  over as [[workflow:spec]]'s do: every fix task of the review loop carries the changer's duty, a
  later fixer of the review loop is told the paths the round's earlier fix steps wrote, a claim the
  review hears carries the paths its fix wrote and no path inside the holdout wall is ever named
  among them, and the loop's last fix round - the chain's counted by its cap of three, the review's
  by its cap of two, whose first fix round is therefore its last - hands the fixers no advisory
  finding: with its cap of two the review loop never hands one at all.
- Produces: review data, the review records carrying `loop: 1` and the pass.
- Gate: `converge()` at the `spec` perimeter, cap 2; converged, or open at the cap, goes on.

### close

- Step and agent: clerk.
- Produces: the baseline closure record in `cycles/_standing/`, and decision `spec` on the recovered
  baseline. The packet is the ingest report, in the frame's own declared sections: low-confidence areas
  and any critical security finding first, then the recovered contract set (the count and the ids), the
  measured baseline's parts — a part of mode `none` naming the `[commands]` key it was not measured by,
  a finding part measured `exit` by a failing status with its report key unset naming the gates its
  excuse holds at and when it ends, or that no gate excuses it, and the tests part measured `exit` by
  a failing status saying in words of its own what that record
  does at the gates ([[record:baseline]]) —
  the toolchain lines the approval will write, and the review line: the tool's verdict of the review,
  and where the review stopped at its cap of 2 the packet's summary says so for the recovered baseline
  and how many findings are open, each printed with its key, severity and title (a walled finding as
  its walled key and severity), and the unit's closure stores the verdict (ORCH-686). A
  `toolchain.toml` line for a key the configuration lacks prints above the choices, under "Set these
  before you approve: the baseline is taken again at the next survey of a cycle.", one `vsdd config set commands.<name>` line each; a
  recovered `toolchain.toml` the apply would refuse prints the refusal in the packet instead ("the recovered
  toolchain would be refused at its application: …") and no line to set — a file refused whole names no key
  to set (D9) — and a toolchain file with no line to write keeps the frame's declared line, "the recovered
  toolchain holds no command the configuration lacks". The
  packet closes with "After approve: start work with /vsdd-factory:feature <what you want>." and the
  who-settles sentence every decision packet ends with ([[topic:decisions]]).

### Step names

The stages name their steps: `survey`, `map` (with `map-retry1`), `analyze-<id>` and the chain's
`review-<id>-l1-p<k>` and `fix-<id>-l1-p<k>` of one chain per module or gap chunk (`<id>` is
`m-<slug>` of the module's name, or `g-r<r>-c<c>` of a gap chunk), `coverage`, `coverage-2`,
`coverage-3`, `synthesis`,
`architecture`, `verification`, `contracts`, `security`, `synthesize`,
`review-adversary-l1-p<k>`, `fix-<owner>-l1-p<k>`, `disposition`, `port-analysis`, `close`. A
stage's own name reaches `done` from the step that closes it — for `coverage`, a relay, the name
reaches `done` from the gate measured now, never from a step; the script names no step `review`,
`analyze` or `validate` — those names reach `done` only from the tool, which judges the review
stage by its verdict.

## `as: reference`

With `as: "reference"` the map, analyze and validate stages run, followed by two stages of their own,
in this order: first `port-analysis` (codebase-analyzer, method `port-analysis`) writes
`analysis/<ref>/port.md`, then `disposition` (codebase-analyzer, method `disposition`, judged
against the approved brief or the `guidance` argument, on the port analysis the run wrote) writes
`analysis/<ref>/disposition.md`. The run stays open while either stage is owed, and a run resumed
between them runs only the one that is owed. The assessments stage of `spec` and the delta step of
a `feature` with intent `port` read both. The run asks no gate — its survey and checkpoint measure
none for a reference whose clone, at a hub, stands under the hub's own `.reference/`, or outside
the hub and its members reached from there, and in no member's folder, while an entry under
`.reference/` that leads into the hub's own tree or to a member's folder asks the gate; at a
single project, every git work tree reached from `.reference/<subject>` (V8) — for the ingest gate
measures the calling project and the `coverage` stage is a project row —
so it starts on a project whose specification is approved, while at a hub a `source` that names a
member is that member's project run — and stays one while it is open, save the one world the rule
leaves on purpose: a run opened by `--subject <member>` whose entry leaves the hub's file while a
work tree stands under `.reference/<member>` reads as a reference still — and asks its gate as
any project run's.

## What the baseline is for

Ends: with `as: project`, decision `spec` on the recovered baseline; with `as: reference`, a report.
Recovered contracts describe what the code does. Approving the baseline makes them the approved,
locked specification, so "the specification is approved" has a meaning for every later `feature`, and
applies the toolchain file to any `[commands]` and `[paths]` keys that are still unset
([[topic:brownfield]]).

Every later cycle on this project is a delta against the baseline. The measured gates compare against
the baseline record: the green gate, the wave gate and the release gate fail only on a test failure,
lint finding, format finding or scanner finding that the baseline does not list, and on a frozen test
that fails; mutation and coverage thresholds apply to modules the cycle touched. The flaky rule for an
inherited test is the one [[record:baseline]] states; the gate result lists such a test in `flaky`,
the evidence carries it to the unit's closure record, and `vsdd report debt` reads it there
([[command:report-debt]]). A test the cycle added or changed gets no second run. What the project
inherited is listed by `vsdd report debt` and paid down through `maintain`. Plan coverage and
traceability apply to the contracts a cycle adds or changes, so approving several hundred recovered
contracts does not demand a story for each. A project imported from the old plugin has the same kind
of baseline, written by the importer, with the measurements taken by the first survey that needs them.

## Feature flags (decision D31; built when the build widens)

The analyze stage says whether each module uses feature flags. In the synthesize stage the architect
writes `flags.detected` and, where a flag system was found, proposes keeping it; the `spec` decision on
the recovered baseline confirms it ([[topic:flag-system-choice]], [[table:flag-duties]]).

## Team use (decision D33; built when the build widens)

With `as: project` the run takes the `spec` claim ([[table:work-claim-scopes]]).
