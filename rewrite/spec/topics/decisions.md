---
kind: topic
id: decisions
package: S4
sources: [BLUEPRINT.md#4.11, state.md#2.8, BLUEPRINT.md#4.8]
---

# Decisions

Decisions as records. The nine kinds, when each opens and the choices each accepts, are [[table:decision-kinds]];
the record and its packet are [[record:decision]]. How a stop works inside a workflow is
[[topic:human-stops]].

## Grammar

`/vsdd-factory:decide <id> <choice> [key=value ...] [-- note]`. Every value is named, a key may repeat, and
free text goes after `--`. There are no positional values and no quoted strings, so the parser built to this
grammar accepts every documented choice.

## How choices map to statuses

`approve` maps to the status `approved`, `revise` and `hold` to `revise`, `drop`, `reject` and `descope` to
`rejected`. Which choices each of the nine kinds accepts is [[table:decision-kinds]], one row per kind.
A packet lists a choice only with the one line of what the choice does to the run — the line lives beside
the verb in the choice table `py/vsdd/state/decisions.py`, which [[table:decision-kinds]]'s note repeats —
and only when its reasons admit the decision's own; `skip` of a
`blocked` decision is listed only where the step is one the script may leave out, and refused with the
packet's own words otherwise. The `direct` of a `blocked` decision runs the unit once more with the note
in every task of the run that follows: the frame from its first stage, the story with every stage it has
delivered kept, and the passes already used still count toward the cap. A `waive` of a `finding` decision
names keys the unit's verdicts still hold open, and a `waive-coverage` its uncovered items — the story's
verdict, and for a judged frame's decision every review loop of the frame whose waivers the decision's
own are (the fixed `scenarios` loop is read with `finding.scenarios`'s waivers): the settle refuses a word
that names nothing open, with the open words named (the first eight and the count of the rest; a walled
finding by its `walled:<12 hex>` word), and leaves the decision open. Where no verdict behind the
decision holds anything open — a `finding` decision with no verdict behind it, such as the maintain
frame's — the settle judges no word. Where a judged frame's finding decision has nothing open of its
own while another review loop of the frame stands at its cap, a waive on it is taken and waives
nothing: the capped finding is settled on the frame's close decision (a named limit of 1.0). A word
settled there stays among the unit's waivers and waives
a finding of that key raised later. Every
decision packet ends with "A person settles this: type
`/vsdd-factory:decide <id> <choice>` in the session, or run `vsdd decide <id> <choice>` in a terminal."

## Qualified identifiers

The identifier and its qualified form are [[doc:conventions]], Identifiers. The store adds: a bare id
means the one open record of that id, else the one record, among the open cycles and `_standing`; more
than one is refused `ambiguous` with the qualified ids ([[command:decide]]).

## What settling writes, and approved dependencies

Settling writes the decision record and nothing else (for `spec-gap amend` and `blocked open-spike`, also
the request file, written after the record; the waiting unit is held while that request is active, and
the request is marked `done` by the step that answers it: a spike request at the reconcile after its
spike's verdict is recorded, an amendment request at the `plan` checkpoint once the cycle's own `spec`
decision is approved — [[command:checkpoint]] D10): no file is promoted
and git is not run — but for one `git rev-parse` on a `release` decision — so it always fits inside the
hook's time limit. The next
survey commits it. Dependencies approved by a `merge` decision are readable from the record:
dependency detection in `vsdd story deliver` reads `dependencies.toml` ([[artifact:dependencies]]) and the
`dependencies` of every approved `merge` decision that is newer than the latest approved `spec` decision.
The next `spec` or amendment run has the architect fold them into `dependencies.toml`.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. Settling gains the person and the clone (`settled_by_person`, `settled_on`),
and "latest" and "newer" are read from a link the later record stores, never from two times: `follows`,
the place in the kind's order, project wide, and, in a `merge` decision, the `spec` decision in force
when it was opened ([[table:team-checks]], T-WHO, T-ORDER; the mechanics in [[topic:team-records]]).
A settlement is published by a sync, counts only once the remote holds it, and of two the first pushed
stands ([[table:work-claim-checks]], T-SETTLE).
