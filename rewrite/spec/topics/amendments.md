---
kind: topic
id: amendments
sources: [BLUEPRINT.md#4.11, pipeline.md#2.6, pipeline.md#2.9.4]
---

# Amendments

A specification gap found during a wave: the amendment request, the amendment run and what follows
its approval. The `spec-gap` decision kind itself is in [[topic:human-stops]].

A specification gap is always found while a cycle is open, so the amendment cannot be a queued
request. When a person settles a `spec-gap` decision with `amend`, the settle function writes an
amendment request for the open cycle (`requests/CR-NNN.md` with `cycle` and `amendment = true`,
[[artifact:change-request]]). The stories that wait on the gap stay blocked. When nothing else in the
open wave can run, the route returns `feature` with `amend: true` ([[table:routes]]).

That run is not queued: its survey takes every `spec-gap` decision settled `amend` in the cycle as
its request, so one run covers the wave's gaps, holds the amendment that unlocks the specification
set for the planners, and ends at decision `spec`. In a single project the change analysis the
amendment run gives `vsdd feature route` with `--delta-file` replaces the first request's stored
analysis ([[command:feature-route]]): the run's later stages and the spec decision's packet read
the amendment's. An amendment run that entered no stage — of its
own, and of no run of the cycle begun at or after the request's receipt — opens no `spec` decision
and marks no request done: its checkpoint answers `partial` with the one sentence "the amendment
owed nothing: no stage was entered in this run, so no spec decision is opened". A stage entry the
amendment reopens reads `reopened` until the amendment's run finishes it: it keeps its first stamp
and counts for nothing. The review the amendment owes is one a run entered since the later of the
request's receipt and the newest settled `revise`, `hold` or `direct` of a decision of the cycle's
feature frame — the cycle's `spec` decision, its `blocked.feature`: a person's `revise` of the
amended set owes the review again, and a person's `direct` on its `blocked.feature` does too. When
the amended specification is
approved, `plan` runs in delta scope: where the cycle holds a stored change analysis the plan survey
names it and the script hands its path to the story-writer, who re-traces the stories it names;
where none is stored, the task names none and the story-writer takes the contracts the cycle added
or changed, the plan gate runs again, and the waiting stories are released into the open or a
trailing wave.

Inside the `feature` run with `amend: true`, the survey opens nothing: it runs inside the open cycle,
takes every `spec-gap` decision settled `amend` as its request, and marks the run as holding the
amendment ([[workflow:feature]]). An amendment run unlocks the whole specification set for the
planner roles, and the next `spec` decision approves the amended set. The approved specification set
is locked again from that approval ([[topic:human-stops]]). A person who drops an amendment request
while its run lives ends that run's leave to write the set; the run's next write of a set file is
refused by the lock. The gap's decision stays settled and a dropped request stays dropped: a further
amendment needs a new `spec-gap` decision settled `amend`; otherwise let the run end, and the set
stays locked.

In 1.0 this is a wave's shape only: a fast-route cycle writes no amendment. A specification gap met
there — the feature frame's own or a child story's — is answered by `descope` and the change filed
again with the request corrected, so that the analysis names the contract that changes. The decision
that names a child's gap carries the reason `stuck` — 1.0's blocked reasons have no child's own — and
its packet names the child's stop alone: the frame's own loop lines print only where the frame's stop
names no child.
