---
kind: packaging
id: proof-team-run
package: M5
sources: [decisions.md#D33]
---

# The team proof's run, and its gate

The one run through the platform and the gate of the team proof
([[packaging:proof-team]]): what the run is, what its end shows, and what passing the
proof unlocks. The page was split from the proof's page when it outgrew the size a spec
page is held to; the scenarios and the harness live on [[packaging:proof-team]].

## One run through the platform

One headless run at the story tier ([[packaging:e2e-story-tier]]): three sessions, A and B delivering
two stories of one wave at the same time, the wave session of B last; a wave run holds the cycle and a
standalone story its `story.<id>`, so two wave runs never overlap (D2). *End:* the claims, closures and
merges are those of scenarios 32 and 33, and no refused write to the other's unit stands in a line of a
clone's event log, a tool result of its sessions' transcripts or the `problems` of `vsdd status --json`
run after the run — none of the four codes a refused claim answers with (D8).
It runs on demand and before a release, not on every pull request.

## What it gates

Cutover. Package CO2 waits for this proof, beside E3 and E4, so 1.0 ships with team use proven and
offered (decision D33; [[packaging:cutover-steps]]). The proof has passed when every scenario of
[[packaging:proof-team]] passes in CI and the one run through the platform has ended as its section
says. Passing in CI is the
job `team` of `ci.yml`, both legs (D7); until it is green, two local runs stand in: macOS outside the
sandbox, and the job's steps in a container on a copy without `.git`. It may run beside E3 and E4:
neither depends on the other.

What a person is offered. Team use is offered in the passage of the `setup` skill that shows the line
to add ([[skill:setup]]) and in the user documents. Package M5 writes the first, only when
this proof passes; the documents packages come after M5 and describe team use
([[packaging:build-plan]]). Nothing a person reads names `[team]` before the proof has passed.

Delivered by package M5, which depends on M1 to M4 and M6, B5, K1, the first part of E1 and the story
tier of E2 ([[package:M5]]).
