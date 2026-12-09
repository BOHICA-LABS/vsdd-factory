---
kind: workflow
id: feature
package: W6
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.4, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `feature`

Takes a change request for an existing product: analyses the delta, chooses the route, then either
delivers one story or evolves the specification.

Arguments: `request` (required on the first run, unless `amend`), `intent` (`feature`,
`enhancement`, `bug-fix`, `deprecation`, `port`), `severity`, `guidance`, `amend` (run the amendment
the open cycle is waiting for), `cycle`, `repo`. The `guidance` value is the one argument whose
value is prose: it runs to the next named argument or to the end of the line
(`feature guidance=add the tests for the edge case intent=bug-fix`), so a typed sentence is one
direction and its tail is not read as the request. A request typed beside a guidance, on an open
cycle, queues with the refusal naming both (ORCH-636). Preconditions: a baseline exists (a release, an
ingest whose `spec` decision is approved, or an import). With `amend`: a cycle is open and a
`spec-gap` decision was settled `amend` ([[table:preconditions]]).

## Stages in order

### survey

- Step and agent: clerk; the request travels as `--request-uri`, and the arguments `amend`, `intent` and
  `severity` as `--amend`, `--intent <value>` and `--severity <value>` ([[command:survey]]). The request
  text is a `CR` id, the body of a queued or active request, or new; until the hotfix cycle is built, a
  critical request that meets an open cycle is queued and told so.
- Produces: survey — the change request in flight if any, the baseline, and the branch stories are
  delivered to (`hotfix/<version>` for a critical bug, [[topic:worktrees]]).
- Gate: a baseline exists: a release, an ingest whose `spec` decision is approved, or an import. At a
  hub the baseline stands in the members': every member's standing `ingest` closure (`ingest.<name>`)
  closed with its record, or its `import` closure the same way, beside the standing `spec` decision
  approved — the hub holds no hub-level record.
  Every request is recorded once, as `.factory/requests/CR-NNN.md` ([[artifact:change-request]]). If
  another cycle is active and the request is not critical, it stays queued and the run returns.
  Otherwise the survey opens the cycle, whose `cycle.json` names the request. With `amend: true` the
  survey opens nothing: it runs inside the open cycle, takes every `spec-gap` decision settled
  `amend` as its request, and marks the run as holding the amendment.

### delta and route

- Outside a run the survey marks as holding the amendment, before delta and the relay the run
  delivers, in one call, the stories the survey lists as still live: admitted by an earlier run
  under the route stored then, they need no route now (D3). A listed story held elsewhere or
  waiting on a decision drafts nothing: the run ends `partial` naming them.
- Step and agent: architect (planner), method `delta-analysis`. Its closing command is
  `vsdd feature route --run <id>` ([[command:feature-route]]): the tool derives the route from the
  change analysis the step gave as `--delta-file`, stored in the cycle's `feature` closure, whose
  path the story-writer is given, writes it into `cycle.json`, and for the standard route marks the
  run as an amendment. A clerk step reads the route: once `delta` is done, a clerk relays
  `vsdd feature route --run <id> --wait 540 --json` and the run adopts the tool's word, in any run
  but one the survey marks as holding the amendment, which is standard with no call (D1)
  (the survey gives no `readiness`, and a step's gate object does not name the route's keys). A run
  the survey marks as holding the amendment is always on the standard route; `vsdd feature route`
  writes `route` only in the run that opened the cycle (CL-R1). One answer aside: a run the person
  sent with `amend` that the survey did not mark as an amendment — an answer the tool does not
  print — has no change request of its own: the relay decides its route, and its tasks open with
  the amendment's requests; only a run sent without `amend` ends blocked when the survey named no
  change request.
- Every non-clerk task of the delta, drafting and evolve stages opens with the change request
  (`Change request <CR>.` whenever the survey's frame names one), and, after `delta`, with the
  change analysis's path in the cycle's `feature` closure — on the fast routes too, together with
  the specification directories and the review rules, so the architect and the story-writer read
  the same opening on either route. The tasks of the review loop open the same way, the change
  request at the path the task gives: a reviewer of an amended specification judges it against
  what was asked. In a run the survey marks as holding
  the amendment, or one sent with `amend`, the amendment's requests sentence stands beside the
  request's, never in its place, worded so an empty set is no surprise: "Amendment requests, if
  any, are the change requests under `.factory/requests` whose frontmatter holds `amendment:
  true`, `cycle: <cycle>` and `status: active`."; a run with neither a request nor an amendment
  keeps M6 and the relay's decision. The opener names the brief when the survey's `config.frame.brief`
  gives its path; when it gives the empty string the opener says so in one sentence and names what
  stands in its place — "This project has no brief: its specification was recovered from the code.
  The change request and the change analysis are what the specification is judged against." — and
  the amendment's sentence reads "change what the request and the direction ask"; a frame without
  the `brief` key reads as the empty string.
- Produces: delta record and delta data — intent, severity, contracts changed and added, modules,
  whether any is critical, UI, cross-repository, estimated files. The route and its `readiness` are
  [[command:feature-route]]; the readiness rows are the chore stories the project still needs, in
  the tool's own order.
- Gate: the run refuses a route answer it cannot use (`ok` false, `passed` false, no route word, no
  `readiness` array, a `need` the tool does not list) and ends blocked with its reason. On a fast
  route the specification stays locked, so no contract can change; what the plan gate refuses and
  admits is [[command:gate-plan]], and the green gate fails a `trivial`-route story whose diff
  touches a critical module.

### story-draft (fast routes)

- Step and agent: one step per readiness item of the route — `readiness-<need>` where the item
  carries no member, `readiness-<need>-<repo>` at a hub, the repo named in the story-writer's task
  (`repo: <repo>`) — in the tool's order, each a
  story-writer (planner), method `story`, its closing command `vsdd gate plan --story <id>
  --run <id>`; the chore is delivered alone before the next pass is drafted. The change's own
  stories are written last, one `story-draft` step, a story-writer with the closing command once
  for each story; at most 2 attempts. No clerk step.
- Produces: the readiness chore stories the route listed, then one story per repository touched.
  For a bug the story must include a regression test criterion. When a story passes, the same
  command admits it and returns its unit in the gate result's `unit`, and run again for a story
  already admitted it returns the same unit; the step returns the units as `data.units`.
- Gate: the readiness passes close with no `each`; the story-draft step closes through `gated()`
  with `each`: every story's `plan` entry passed, and the unit whose `id` is that entry's `subject`
  is in `data.units`. A story that fails is named in the retry note; if one still fails after the
  last attempt the step is blocked with kind `gate`, and no story is delivered while one is
  missing. What the plan gate refuses and admits is [[command:gate-plan]]. Each sentence of a
  passing `plan` entry's `metrics.route_warnings` in the story-draft step (what the gate could not
  check of a story's contracts) becomes a line of the run's `notes`, once, after the survey's, and
  the summary of a delivered change says that the notes hold it; a failing entry's sentences and a
  readiness pass's are not taken.

### deliver (fast routes)

- Step and agent: `story` as a child through `runStories()`, readiness stories first.
- Produces: story result.
- Gate: every child `done`; a child that is not `done` ends the run, for every later pass builds
  on it (D4).
- Assessment: the checkpoint's `child_stories` row assesses each child as the wave's are (ORCH-600):
  a delivery that waits for a person opens `merge.<story>` with the delivery's patch id,
  dependencies and pull request, and a delivered child's own closure closes with its stages; a
  child whose step would open its own stop's decision stays the frame's one decision
  ([[command:checkpoint]], [[topic:governed-delivery]]).

### evolve (standard route)

- Step and agent: the product-owner's `evolve` step first (planner, method `spec-delta`); then one
  parallel pass of three thunks — the architect in turn `evolve-architecture` (architecture),
  `evolve-properties` (verification-properties), `evolve-clones` (clone-assessment) and
  `evolve-port` (port-assessment); the product-owner `evolve-scenarios` (holdout-scenarios); the
  ux-designer `evolve-ux` (ux-spec) for UI. The first evolve step is named `evolve`, so
  `revise stage=evolve` clears it and the later ones (D9). Each of the six later tasks is told
  that, if the change analysis shows nothing of its part changes, it writes nothing.
- Skip rules: `evolve-properties` and `evolve-scenarios` run only when this run's delta data does
  not hold `contracts_changed` and `contracts_added` as arrays of length 0; `evolve-ux` only when
  the delta's `ui` is not false; `evolve-clones` and `evolve-port` are the assessments, over this
  run's `evolve-architecture` data — whose two lists the step's data schema requires always, an
  empty list where the delta brings none (ORCH-204). The step ran in an earlier run: the lists
  are read from the frame's stored architecture data (`config.frame.architecture`), and a record
  that holds none is told to the step as something to establish from the architecture and the
  brief — or, on a project without a brief, the change request — never as a missing input; the
  step runs.
- Produces: contract, architecture, verification-property and UX deltas; new hidden scenarios;
  assessments again if a new external service or reference implementation appears.
- Gate: none — the evolve steps close with no gate (D5): in delta scope
  `gate spec --only <part>` fails a part the change does not touch, and the check judges the set.

### checks, review (standard route)

- Step and agent: as `spec`, in delta scope; the scenario check is its own `scenarios-check` step,
  a `step()` closing with `gate spec --only scenarios`. Its last `spec` entry is read three ways
  (D6): `passed` at the step's `head` with `metrics.items.scenarios` an array — the scenario loop
  runs on it; not `passed` with `metrics.files` 0 — no loop, logged; otherwise the run ends on the
  entry's `failures`. A pass accounts for the items the gate prints: the whole specification, as
  `gate_spec.items`, reads the full scope for every workflow (D7).
- Gate: as `spec`.

### close

- Step and agent: two clerk steps, `close` and, when the first printed nothing, `close-2`.
- Produces: fast routes — `next` is `verify`. Standard route: decision `spec` with the delta packet.

The standard route's packet names the tool's verdict of both review loops as [[workflow:spec]]'s does
(a review stopped at its cap in the summary with its count, each open finding with key, severity and
title, a walled one as its walled key and severity), and the feature closure stores the verdict
(ORCH-755). The specification loop's fix rounds hand the fixers over as [[workflow:spec]]'s do, and
no path inside the holdout wall is ever named among them. The scenario loop's last fix round hands
the fixer no advisory finding either.

A deprecation is a standard-route feature whose delta removes contracts. A port from a reference
implementation is a standard-route feature whose stories have kind `port`. A market assessment is not
part of this workflow by default; `discover` in `assess` mode can be run on the request first.

## Where it stops for a person, and what it returns

Ends: on a fast route a child's governed delivery is the stop — a delivery that waits for a person
holds the open `merge.<story>`, the survey names it and nothing runs until it is settled
([[topic:governed-delivery]]) — else fast routes end with nothing to decide; the standard route
ends at decision `spec`
([[topic:human-stops]], [[topic:amendments]]). A person's `descope` on the frame's `blocked.feature`
decision, stored `rejected`, takes the cycle's undelivered stories out by the story rule on a fast
route, or where the route was never written; a cycle with no story left that is neither merged nor
descoped, and none merged, is closed by the survey itself with no release — decision D39's close,
the next queued request named in the answer ([[topic:cycles]], [[command:cycle-close]]).
The close is judged by the tool's verdict, never by
the step names, and the result's summary is the script's own when the review did not converge. At
the stop of that close with no release, when a descoped story's worktree could not be removed
because it holds files, git's own words from the removal stand in the survey answer's `errors` key,
and the script reads the stop's sentence, which states their substance.
A close the checkpoint refuses is an answer: the run ends `failed` and the summary keeps the
checkpoint's reason whole, naming the run's work finished when it is. A close the checkpoint
holds returns the checkpoint's status with its reason after the summary. A
person's answer that sends the unit back to its review buys exactly one more pass, as
[[workflow:spec]], Where it stops for a person, rules: the survey clamps `rounds_used` and the
scenario loop's count while the settled `revise` on the unit's `spec` decision or the settled
`direct` on its `blocked` decision stands unspent; `retry` grants no pass, and the at-cap run's
close opens the decision the tool's verdict names — `spec` for a blocked cap, the unit's
`blocked` decision again for a reviewer's blocked last pass, the stuck rule's `blocked` for a
failed verdict (ORCH-256). The feature close judges the scenario loop as the specification's does:
every review loop of the frame ends converged or at its cap, and a scenario loop that is owed its
end and ended any other way holds the close and opens the decision its verdict names, whatever
`--outcome` the script named ([[workflow:spec]], Where it stops for a person).
A `config.tier_override` the survey answers unusable is refused at the agent call by the survey's
typed schema, so the script codes no tier half of its own. The return value is a workflow result
([[schema:workflow-result]]).

## Feature flags (decision D31; built when the build widens)

A request for the product's flag system adds contracts, so it takes the standard route and ends at
decision `spec` ([[topic:flag-system-choice]]). A request to turn a flag on, or to remove one, is a story
with `flag_change` ([[topic:flag-lifecycle]]). The plan gate of the story-draft stage applies
F-REQUIRE, F-RECORD and F-READY ([[table:flag-checks]]).

## Team use (decision D33; built when the build widens)

The survey opens a cycle under the `open` claim, `vsdd feature route` takes the `spec` claim on the
standard route, and a change request gets its id inside a sync ([[table:work-claim-scopes]];
[[table:work-claim-checks]], T-MINT). The request a settlement owes is written by the next survey or
checkpoint that reconciles the cycle's requests, never by the settlement itself: the settle runs in
a hook, with its deadline and no network, inside the `flush.lock`. The reconcile mints it after its
own `flush.lock` block has ended, outside it, one mint an owed decision; a reconcile that cannot
complete answers the refusal, and the request stays owed. A settlement this clone has not published
is not owed.
