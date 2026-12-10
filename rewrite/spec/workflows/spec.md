---
kind: workflow
id: spec
package: W4
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.3, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `spec`

Turns an approved brief into the specification set and reviews it to convergence.

Arguments: `sources` (paths of existing documents to take in), `guidance`, `variant`, `only` (stage
names), `repo`. Preconditions: a cycle is open; decision `brief` is approved
([[table:preconditions]]). Stages run in the order listed, except that assessments, scenarios and ux
run in parallel once the architecture is settled.

## Stages in order

### survey

- Step and agent: clerk.
- Produces: survey; preconditions: a cycle is open and decision `brief` is approved. When the latest
  `spec` decision is approved (an earlier cycle's, an ingest's or an import's), the survey marks the
  run as holding an amendment, as `vsdd feature route` does for the standard route, so the planners
  can write the set that approval locks.

### intake (only with `sources`)

- Step and agent: product-owner, and architect for architecture documents (planner), method `intake`.
- Produces: existing documents named by the `sources` argument, converted into registry artifacts.
  The step returns `data.covers`, the names of the later stages whose output it filled.
- Done when: artifacts valid. The checkpoint, and within the run the survey's done test, record each
  stage in `covers` as done once its artifacts validate, so those stages are skipped and nothing that
  was converted is regenerated.

- Step names: the product-owner's step is `intake` and the architect's `intake-retry1`; both read
  as the stage, so a resume restarts the stage whole. `covers` is accepted only over the claiming
  agent's scope - from the product-owner `domain`, `contracts` and `scenarios`; from the architect
  `architecture` (which covers the verification properties with it) and `assessments`; any other
  name, or a value that is not a string, is logged and ignored. With `only`, the named stages run
  done or not; naming `review` runs `checks` first.

Intake of existing documents. A person who has a requirements document or an architecture document
elsewhere passes its path in the `sources` argument, and the `intake` stage converts it into registry
artifacts and reports which later stages it covered. Documents a person has placed by hand in the 1.0
layout are not picked up silently: nothing records them as done, so they are passed through `sources`
like any other document, and `intake` validates them where they sit. What `vsdd gate spec`
checks, and when, is [[command:gate-spec]]; a draft is not held to it, so contracts may name
subsystems that the architecture stage has yet to write. CI setup, toolchain preflight and
service-clone creation move to `plan` and to ordinary stories.

### domain

- Step and agent: product-owner (planner), method `domain-spec`.
- Produces: domain specification — capabilities, entities, invariants, edge cases, assumptions,
  risks, failure modes.
- Done when: artifacts valid.

### contracts

- Step and agent: product-owner (planner).
- Produces: requirements document and behavioural contracts, non-functional requirements, error
  taxonomy.
- Done when: as above.

### architecture

- Step and agent: architect (planner), two steps: `architecture`, then `properties`.
- Produces: architecture, decision records, the dependency list, the toolchain file
  `specs/architecture/toolchain.toml` (the `[commands]`, test report and `[paths]` lines the project
  will use; for an empty repository this is where they are chosen), purity boundary map, module
  criticality, verification tooling, deployment topology, and `data.feasibility` (`ok`, `issues`);
  then the verification properties.
- Done when: as above, and feasibility settled.

### feasibility

- Step and agent: product-owner then architect (planner), at most 2 rounds, only when
  `feasibility.ok` is false.
- Produces: revised contracts.
- Done when: `feasibility.ok`, or the open issues are recorded for the packet.

- The architect's judging steps are named `feasibility` and then `feasibility-retry<k>`; the
  product-owner's revisions `feasibility-contracts-r<n>`. Feasibility is settled in the run that
  wrote the architecture, unless a person names the stage by `only` or by `revise stage=` (D8): a
  judgement in hand that is not ok opens the rounds; none in hand - a fresh run, a wrongly typed
  one, or a person naming the stage - sends the architect to judge first, and no judgement after
  that stops the run (`blocked`). A judgement in hand that is ok, and no naming, skips the stage.

### assessments

- Step and agent: architect (planner).
- Produces: service-clone assessment, reference-implementation assessment.
- Done when: artifacts valid. The architecture's data schema requires `data.clones_required`
  and `data.port_candidates` always — an empty list is an answer, the product having no
  service to clone and no reference implementation to port from — so the lists are always
  in hand: the run that wrote the architecture reads them from its step result, and a run
  that resumes after the architecture stage reads them from the frame, which carries the
  stored data of the newest done architecture record (`config.frame.architecture`; the
  not-established `false` for a record written before then). The steps run when the list
  in hand is not an empty array; a list absent all the same is told to the step as
  something to establish from the architecture and the brief, never as a missing input;
  the last step that runs is named `assessments`, so the stage closes under its own name.

### scenarios

- Step and agent: product-owner (planner).
- Produces: hidden scenarios, each citing the contracts it exercises.
- Done when: artifacts valid. Only product-owner, scenario-reviewer and holdout-evaluator can read
  them.

### ux (UI products)

- Step and agent: ux-designer (planner).
- Produces: UX specification, design system (bootstrapped, or extracted after an ingest), two or
  three variants for complex screens with a scored recommendation.
- Done when: artifacts valid.

### checks

- Step and agent: one clerk running the cross-set `vsdd gate spec` ([[command:gate-spec]]). Fixes by
  the owning planner, at most 2 rounds; each fix step ends with `vsdd gate spec --only <part>`, run
  by the planner itself, so a failed check is another turn of the agent that has the context.
- Produces: gate result whose findings carry the owning role.
- Done when: `gate.passed`. The clerk runs at most three times; between them the findings are
  routed to the owning planner (the method that wrote the file), at most two rounds, and each fix
  step closes with its own `vsdd gate spec --only <part>`. The result's `metrics.items` is the
  review's item list. A check that neither passes nor names a finding, a failure or a walled count
  is refused (`blocked`), never adopted. The walled findings the clerk may not see reach it as
  `metrics.walled` and one failure line; their fix is the first routing row's - the
  product-owner's `holdout-scenarios` step, told the count and the wall line, inside the same
  two-round bound.

### review

- Step and agent: two separate loops. The specification loop: adversary once per review unit, and
  ui-reviewer on the UX specification (reviewer); fixes by the planner each finding names in `owner`.
  The scenario loop: scenario-reviewer on the hidden scenarios; its findings and claims go only to
  the product-owner and never into the specification loop.
- Produces: review data.
- Done when: `converge()` at the `spec` perimeter, cap 3, once for each loop
  ([[topic:convergence]]). At the cap, open findings go to the packet; a walled finding appears there
  as its walled key and severity ([[topic:walled-findings]]). The packet's summary then says that the
  review stopped at its cap and how many findings are open, each printed with its key, severity and
  title, and the unit's closure stores the verdict (ORCH-686). The packet reads both loops, each in a
  line of its own with its outcome, reason, passes and rounds used (the scenario loop's as "the
  scenario review", a loop with no counted pass said so), each loop's findings masked by its own
  walled set; the count is of the blocking findings of every loop stopped at its cap, and the
  closure's verdict is the specification loop's. Where a loop's verdict holds an advisory finding of
  severity critical or high, the loop's line also names the advisory findings' count and their
  highest severity, each such finding is named after the open findings with its key, severity and
  title, and a converged summary says how many findings were taken as advisory and where they are
  listed (ORCH-722). A finding whose key the loop's waivers hold the person waived is not among
  the findings taken as advisory: it is neither counted in the count and the summary nor listed,
  and lifts no highest severity (ORCH-2313). The packet also names two things beside the open
  findings: the advisory findings the verdict leaves open in a domain file of the product part,
  under one sentence that says that where a domain file and a contract disagree, the contract is
  what a builder follows — a block a specification's decision carries, at the `spec` and `ingest`
  frames and at the stacked `feature` frame, never at the plan's (ORCH-828); the tool names every
  advisory finding left open in a domain file, which never misses one the term means; and a finding
  whose rating fell from the pass before is named
  with both ratings and the reviewer's sentence, wherever it stands. That a rate of capped loops
  stays near one in twenty is an estimate until three legs stopped before the plan have measured
  it.

- The specification loop runs under the run's subject, the scenario loop second under the subject
  `scenarios`, never beside it. A specification loop stopped at its cap goes on to the scenario
  loop; the run's ends are read after both, so a cap closes the run like a convergence (R10).
  A pass's review is one `parallel()`: an adversary for each part whose items the passing check
  printed (steps `review-<part>-l1-p<k>`, method `review-specs`), and the ui-reviewer with the
  `heuristics` lens (`review-ui-l1-p<k>`) when the ux items are not empty. The review items travel
  as the gate's `metrics.items` prints them, under `.factory/` - a coverage row accounts for its
  item by the same string, and the tool's rebuild reads the two together (a departure from the
  plan's "paths relative to `<dir>/.factory`", plan 3.5). An item is missing unless an adversary's
  row marks it `checked` or `not_checkable`; the ui-reviewer's rows account for nothing. Each
  reviewer hears only the claims of findings it raised; a held finding's claim rides its raiser's
  prompt alone - the raiser already saw the finding - and no other reviewer's (a departure from
  the plan's "its claim to no reviewer of the specification loop", plan 3.5). The fixes are routed
  by the finding's place and `owner` under the method that wrote the file
  (`fix-<method>-l1-p<k>`, the method's part closing `vsdd gate spec --only <part>`), followed by
  the whole-set check `checks-l1-p<k>`; a passing check replaces the review's commit and items.
  In the loop's fix rounds the groups run in the order of what decides what - `requirements`,
  `domain-spec`, `architecture`, `verification-properties`, `port-assessment`,
  `clone-assessment`, `design-system`, `ux-spec`, and the held row's `holdout-scenarios` last.
  The loop's last fix round - the one after which only the cap's last pass can run, where the
  rounds the loop used before this run plus the pass plus one meets the cap - hands the fixers
  no advisory finding, and a row whose findings of that pass are all advisory gets no fixer in
  that round. Every fix task carries the changer's duty: a fix that changes a rule other files
  restate is followed through every file of the fixer's own role that restates it and each file
  of another role is named on the summary's `Requests:` line; every later fixer of a round is
  told, as paths only, what the round's earlier fix steps wrote. A claim the reviewers hear
  carries `files`, the paths its fix wrote; a held claim carries none. The two whole-set check
  relays (the check before the review and the check after a fix round) relay on the gate's own
  schema; a check that passes without `metrics.items` in its answer is asked again under the
  same step name, held to the items schema, with the relay's own one retry; when that answer
  too lacks them the run ends with the lost key's name; an answer the gate refused or failed is
  taken on its first ask, with its own error or failure line.
  The scenario loop's fixer is the product-owner (`fix-scenarios-l1-p<k>`, method
  `holdout-scenarios`), its reviewer the scenario-reviewer (`review-scenarios-l1-p<k>`), and its
  items and commit come from the passing `vsdd gate spec --only scenarios` of the scenarios step -
  only such a caller reads `holdout`; the passing entry of a fix round replaces both. The result's
  verdicts carry counts, never finding text, so the result reaches a session denied `holdout`.

### close

- Step and agent: clerk.
- Produces: decision `spec` with the packet — summary, digest, open issues, recommended variant and
  topology, and the toolchain lines that approval will write where `[commands]` or `[paths]` are
  unset.

## Where it stops for a person, and what it returns

Ends: decision `spec` — a routine human stop ([[topic:human-stops]]). The checkpoint opens the
decision and returns the workflow result ([[schema:workflow-result]]); the next survey commits the
settled record. `revise [stage=<name>]` runs `spec` again from that stage (by default from the review
stage) with the guidance. A person's answer that sends a unit judged at the specification perimeter
back to its review buys exactly one more pass, as a `direct` does at the wave: while a settled
`revise` on the unit's `spec` decision or a settled `direct` on its `blocked` decision stands, the
survey answers `rounds_used` (and the scenario loop's count) at most the cap less one, and it stands
until a run other than the granted one has started since the answer was settled (ORCH-256).
`retry` grants no pass: a run that starts with the count at the cap makes no pass and ends
`blocked`, `cap`, and its close opens the decision the tool's verdict names — the `spec` decision,
with the open issues, for a blocked cap; the unit's `blocked` decision again for a reviewer's
blocked last pass; the stuck rule's `blocked` for a failed verdict — where `revise` on the one or
`direct` on the other is the person's way to one more pass (ORCH-256).

The close is judged by every review loop of the frame, the specification's own and the scenario
loop: the unit closes when each loop ended converged or at its cap. The scenario loop is owed its
end when a counted pass of its records stands or, with none, when the specification holds hidden
scenarios for it to review; a scenario loop that is owed its end and ended any other way holds the
close whatever `--outcome` the script named, and opens what its verdict names by the same table as
the specification's own — `blocked` for a reviewer's blocked pass, `spec-gap` for a specification
gap, and, for a failed verdict, nothing the first time: the close holds with the loop's verdict in
the answer, and the next run retries the scenario review. The stuck packet names the scenario
loop's counts and the keys its last pass left open, every key as its walled key
([[topic:walled-findings]]).

## Feature flags (decision D31; built when the build widens)

The architecture stage is where the architect may propose the product's flag system; the checks stage
checks the proposal (F-CHOICE in [[table:flag-checks]]); and the `spec` packet shows the flag lines a
person confirms ([[topic:flag-system-choice]]).
