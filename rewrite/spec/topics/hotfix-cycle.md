---
kind: topic
id: hotfix-cycle
sources: [BLUEPRINT.md#4.11, BLUEPRINT.md#4.5, pipeline.md#2.4, pipeline.md#2.5, pipeline.md#2.6]
---

# Hotfix cycle

A critical bug fix as a second cycle beside the main one: its branch, its lock, its next and the
merge back.

A critical bug fix may open a second cycle while the main one is open. Its `next` carries `cycle` in
`args`, and `verify`, `release` and `feature` accept `cycle`. Where both cycles hold a decision with
the same identifier, each is written `<id>@<cycle>` (for example `release@hotfix-1.2.1`) — the
qualified form whose rule is [[doc:conventions]], Identifiers; the
briefing prints that form, and a bare identifier that is ambiguous is refused with the list of
choices ([[topic:decisions]]).

Its stories are cut from the release tag and delivered to the branch `hotfix/<version>`: the first
story from the tag's commit, any story cut after that delivery from the branch's moved head — the
remote's under pull-request delivery, which no local read may stand in for (ORCH-672); under
pull-request delivery a commit made on the local `hotfix/<version>` beside the remote is no
delivery, so the remote's head is the target even where the local branch holds commits the remote
lacks. When it is
released, the merge back into the integration branch waits for the integration lock; a conflict opens
a `merge` decision.

Concurrency: a critical bug fix takes a separate lock because it works from the release tag, on the
branch `hotfix/<version>` ([[topic:run-lock]]). The route table row for a second cycle that has work
that can run names that cycle's next workflow, with `cycle` in `args` ([[table:routes]]). Required
`verify` checks for the `hotfix` route: baseline and one adversarial pass ([[workflow:verify]]).

A limit of 1.0 on an ingested project: a recovered contract states what the code does today, a defect
as the code behaves, so a bug report about recorded behaviour changes a contract, and a change that
changes a contract takes the standard route with its amendment ([[command:feature-route]],
[[topic:amendments]]). A critical bug in recorded behaviour therefore takes no `hotfix` route:
`vsdd feature route` derives `standard`, the run holding the amendment that keeps the recovered
contract true. Beside an open cycle of another kind, on a single project with a released version
and no hotfix cycle open, the survey still opens the hotfix cycle for a new or queued request on its
`--severity critical` before any route is derived, and the route written into that cycle is
`standard`; at a hub no hotfix cycle is built and the critical request is queued
([[command:release]]) (ORCH-958).
