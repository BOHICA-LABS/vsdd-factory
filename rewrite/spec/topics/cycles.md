---
kind: topic
id: cycles
sources: [state.md#2.5, state.md#2.8, BLUEPRINT.md#5.2, BLUEPRINT.md#4.7]
---

# Cycles

A cycle is one pass of the pipeline over a body of work, from a brief or a change request to a release: the
first build of a product, one feature, one bug fix.

## The cycle record

The cycle record is `cycles/<cycle>/cycle.json` ([[record:cycle]]). The cycle identifier is a slug of 2 to 40
lower-case characters — it fully matches `[a-z0-9][a-z0-9.-]{1,39}` and holds no `..` — chosen when the
cycle opens and never reused. It holds:

- `id`, `kind` (`product`, `feature`, `hotfix`, `maintenance`), `title`;
- `route` (`standard` from the opening when a brief opens the cycle; written by `vsdd feature route`
  ([[command:feature-route]]) when a change request opened it; empty for a maintenance cycle);
- `opened`;
- `baseline` (a release tag, an ingest or an import; empty for a first release
  — [[record:baseline]]);
- `request` (`brief`, or the id of the one request file, `CR-<NNN>` — [[artifact:change-request]]);
- and once closed: `closed`, `version`, `archive_commit`.

There is no separate request copy and no summary file: totals and pass counts are derived from the closure
records ([[topic:status-report]]).

## Who opens and closes a cycle

Cycle openers: `vsdd checkpoint brief` ([[command:checkpoint-brief]]), the `discover` assess checkpoint (the
same code), the `feature` survey ([[command:survey]]), and `vsdd story new-fix --maintain`
([[command:story-new-fix]]) when it delivers fixes. A `product` cycle opens with the brief; every other
kind opens with the id of its change request ([[artifact:change-request]]), which the opening makes
`active`. At most one hotfix and one cycle of another kind are open at a time: a second is refused
`cycle_already_open`, naming the open ids. The `release` checkpoint closes the cycle (a person can
also run `vsdd cycle close` [[command:cycle-close]] in a terminal to repair one). An amendment request
belongs to the open cycle and runs inside it ([[topic:amendments]]). A second cycle beside the main one is a
critical fix only ([[topic:hotfix-cycle]]): the `feature` survey opens it, on a single project,
when a `--severity critical` request stands beside an open cycle of another kind (at a hub the
request is queued: [[topic:hotfix-cycle]]) — `hotfix-<version>`, the version the newest release's
with its last dot-separated part, all digits, raised by one; a version whose cycle id stands closed
with no version (a hotfix cycle descoped, which releases nothing) is passed over and the next is
reserved, its branch `hotfix/<that version>` (ORCH-747, ruled (A)); an id is still never reused —
the `baseline` the release tag's name.

## The standing cycle

`cycles/_standing/` has the same shape, for work outside a product cycle: ingest, discover, maintain and
spikes, and the ingest or import baseline. It never closes; it keeps the latest closure per workflow and
subject, the baseline, the latest `spec` decision, and other settled decisions for 90 days.

## What closing a cycle does

The `release` checkpoint closes the cycle. It adds to `cycles/<cycle>/cycle.json` the close date, the
release version and the commit of the state branch just before pruning (totals and pass counts are derived
from the closure records, so there is no separate summary file), then removes `demo/<cycle>/` and
`holdout/evaluations/<cycle>/` from the tree and the cycle's runs and evidence from the local store. The
removed files stay in the state branch's history at the recorded commit. The living tree therefore holds
full detail for the open cycle only, and its size is bounded by the size of the specification, not by how
long the project has run. `state.prune_closed_cycles = false` keeps the detail ([[config:state]]).

When the person descopes the change out of a fast-route cycle of the feature workflow, kind
`feature` or `hotfix` — the frame's `blocked.feature`
decision stored `rejected` — the feature survey closes the cycle itself when no story is left that is
neither merged nor descoped and none is merged, with no version: the close fields carry an empty
`version`, and the request the record names reads `dropped`, not `done` (a request that was not
delivered; ORCH-504).

A version the person types at such a close stands in the record and settles its request `done`; a close
with no version alone settles it `dropped`.

The person's own close reaches a maintenance cycle whose batch was descoped out the same way
(ORCH-853): a cycle of kind `maintenance` that holds at least one story closure, whose every story
closure is descoped and none of whose stories is merged, closes with no version through `vsdd cycle
close` ([[command:cycle-close]]), and the request its record names reads `dropped`, not `done` (a
request that was not delivered). A cycle with a delivered story, with a story neither delivered nor
descoped, or with no story closure at all is not dropped by this clause. The clause is a close with no
version's alone: a version typed at the close is never taken by it (ORCH-1130) — the close is then
refused with no approved release decision, and with one the release row closes the cycle and the
request reads `done`. A route never closes a cycle
by itself: the status's answer names the close, it does not run it ([[table:routes]]).

The merged stories of a dropped cycle stay delivered for a later cycle's dependencies: the plan gate,
the schedule and the story survey's row `dependencies_delivered` read one predicate
(`story_done`), and a story whose closure holds `delivery.merged_sha` answers it whichever cycle it
belonged to and whatever became of that cycle, because its commits stand in the delivery branch; what
a dropped cycle lacks is a release.

When the cycle closes the route starts `feature` with the oldest queued change request
([[artifact:change-request]]).

Closing (decision D5) runs under the state lock in one order: the opening flush is committed and its
`HEAD` is the `archive_commit`; where this clone's own sync has reported a claim of the cycle lost, the
close then asks the claim guard for `cycle.json`, forgets those losses and runs one more flush, and that
flush's `HEAD` is the `archive_commit`; then the close fields of `cycle.json`; then the requests — the
request `cycle.json` names becomes `done` and any other active one of the cycle `dropped` (decision D7);
then the prunes of the working tree, the local runs and the evidence; then a last flush that commits the
deletions. A kill in the middle leaves the cycle listed as unfinished and the next close finishes it.
A close of a cycle already closed forgets the cycle's losses where team use holds an entry of the cycle
in the flush row's lost list, and its last flush commits the record the lost-claim selection held back,
which the next sync publishes.

The standing cycle never closes. Its decision records and packets are pruned (decision D8) when the
decision settled more than 90 days ago, the kind is not `spec`, and both files are committed and
unchanged — the packet first, so a kill leaves a record that still qualifies. The prunes of a closing
cycle each carry their proof before anything is removed; a failing proof leaves the target in place and
is reported in the close's `kept` list with its reason.
