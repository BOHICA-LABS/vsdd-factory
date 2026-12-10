---
kind: topic
id: evidence-lookup
package: S2a
sources: [BLUEPRINT.md#4.13, state.md#2.8]
---

# Evidence lookup

`evidence(project, gate, subject)` depends on the gate. For `red` it returns the latest passing record, or
re-freeze record, on a commit between the story's base and its head, or one whose patch id equals the diff
from the base to such a commit: the same change committed again, as after an amended message or a clean
rebase; that record lists the frozen test identities and stays valid as the implementer commits. For
`green` and `demo` it returns the record for the head commit, or one whose patch id equals the head's
after a clean rebase. For `review` it returns the verdict the tool computes from the stored passes, or the
one in the closure record. Not every clean rebase keeps the id ([[record:evidence]]): a target that
changed any byte of the lines a hunk stands on, whitespace among them, put a line among them or took one
away, or changed how many earlier places of the file hold lines equal to a hunk's whole old side, moves it,
and at a head rebased so the gate is asked again. The pull-request delivery's own rebase is judged first
commit by commit by the delivery's second seat in the home's own words, place count and all
([[topic:governed-delivery]]); these lookups judge the rebased head at a later call, where the checks
did not answer within the call that rebased. An id answers only where the place count has measured: a
header of no known form, a body shorter than its header's size, a child that exits non-zero, and a
base blob that no gitlink's section names and git answers missing each refuse with the store's one
`git_failed`; a gitlink's absent commit — the section's own lines naming the 160000 mode — leaves its
hunks uncounted.

The lookup rests on the facts the evidence record carries: one record per gate and commit, each with the
patch id of the subject's diff, what [[record:evidence]] says it is of. A review verdict outlives the run that
produced it, because the tool computes it from the stored passes of any run for that unit; after the
checkpoint it is read from the closure record ([[topic:verdicts]]).

`tests-first` uses the per-gate evidence lookup. When a closure names a gate that passed at the current
commit and the evidence record is missing, the survey measures the gate again before deciding; it does not
send the stage back to an agent. It does so through the gate registry: each gate module registers its
measuring function under its gate name with the evidence store, and the survey calls the registered
function. The survey and checkpoint therefore import no gate package, and a gate that is not built yet is
simply not registered.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. For `red`, a clone with no local record reads the tracked copy of the
story's red record, under the same rule ([[record:evidence]]; [[table:work-claim-checks]], T-HANDOFF).
