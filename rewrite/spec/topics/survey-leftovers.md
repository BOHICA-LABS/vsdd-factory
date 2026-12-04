---
kind: topic
id: survey-leftovers
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.5]
---

# The survey's set-aside of leftovers

The `leftovers` key of the survey object ([[schema:survey]]) and the guarantee the whole flushes
give the opening survey's row, named in [[command:survey]] and [[rule:step-results]].

Its `leftovers` key lists the unrecorded files of an earlier attempt the row after `waits` set
aside under `.factory/local/leftovers/<survey stamp>/` before the opening flush: under
`.factory/analysis`, every untracked file no stored step record of a done stage names in
`artifacts`, and elsewhere an untracked file of an artifact kind some agent's wall row grants
`:create` whose writer is a workflow stage — `analysis` alone until a table of the stages'
task paths exists; the on-demand review skill's `reviews` reports stay put; never a tracked
or ignored file, never a person's new file under `.factory/specs` (ORCH-182). The row stands down
while a live run contests the new run — none but the caller's own session's run of the
workflow and subject holding step records, and no stale holder it takes over, its run judged with it;
a frame without a lock — discover, spike — while any run is live, a locking survey else only by a live
run whose parent is a non-stale entry's run — and when the store cannot be read. What stands,
every whole flush leaves out of its commit, so the file stays untracked for the next survey's row.
A file that cannot be moved refuses the survey, nothing half moved; a walls table that does not
load moves nothing; the hooks name the fault.
