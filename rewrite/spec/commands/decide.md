---
kind: command
id: decide
package: S4
sources: [BLUEPRINT.md#4.9, state.md#2.16, BLUEPRINT.md#4.11, state.md#2.8]
---

# `vsdd decide`

Settles a decision by writing the decision record and nothing else; refused when called from an agent's
tool call.

## Syntax

`vsdd decide <id> <choice> [key=value ...] [-- note]`

## What it does

"Settles a decision: writes the decision record and nothing else. Refused when called from an agent's tool
call." The grammar and the nine kinds are the decisions design's ([[topic:decisions]],
[[table:decision-kinds]]): "Every value is named, a key may repeat, and free text goes after `--`. There
are no positional values and no quoted strings."

Settling: "`settle_decision` writes the decision record and nothing else (with one small exception: for
`spec-gap amend` and `blocked open-spike`, also the request file, written after the record; the survey
holds the waiting unit while that request is active): it does not promote any file, it does not run git — but for one `git rev-parse`
on a `release` decision — and it returns in a few milliseconds, which is what lets the hook that captures a typed decision stay
inside its four-second deadline on a specification of any size. The hook's own call then commits the
record through a partial flush of the settled decision's own record and packet, the subject's unit
record, and the settle's request file, so that no other uncommitted file rides the call; the cycle's
other records and everything else beside the settle wait for the next whole flush."
Choices map to statuses ("`approve` maps to the status `approved`, `revise` and `hold` to `revise`, `drop`,
`reject` and `descope` to `rejected`").

A settle that takes the unit out of the cycle — the `descope` choice of a `blocked`, `finding` or
`spec-gap` decision, a `merge` decision's `reject` — is answered with the stories of the cycle that
named the unit as a dependency: the stories that are neither delivered nor descoped themselves. The
sentence says what then happens and nothing more, and never says that they are admitted — their rows
still owe every other dependency ([[topic:story-admission]]). At the settle, before the wave survey has
taken the unit out, the words are conditional: `S-9.02 and S-9.04 name S-9.01 as a dependency: once the
wave survey has taken S-9.01 out, they no longer wait on it.` The survey's unit step, after it writes
the descope, answers them outright: `S-9.02 and S-9.04 name S-9.01 as a dependency and no longer wait
on it.` Where the person types the decision in the session, the hook that captures the typed command
appends, behind the recorded one, a fixed sentence that names no story: `the stories that named
<story> as a dependency no longer wait on it once the wave survey has taken it out; that survey names
them.` It names no story because the hook reads no catalogue inside its four-second deadline; the wave
survey's unit step names them.

A review a close judges can stop at its cap with findings open — then the packet's summary names the cap and
the count, and the approval is not bare. The close that opens the decision is the run of the decision's cycle
that was live when the decision opened, an amendment's close among them. Where it cannot be told, the gate
reads the review of every workflow whose close could have opened the decision, and asks where one of them
names the cap with one or more findings open — where none does, the approval stays bare. While a second
cycle is open, an approval of a spec or plan decision is asked for the sentence, because the review's close
cannot be told. Such an `approve` is
refused `note_required` until the command carries the person's
sentence — a note of blanks, controls or invisible characters alone is no sentence — which the record keeps:
`<id> approve -- <why the open findings are accepted>`, naming no door. A finding the person waived is not
open, so a capped review whose every open finding was waived
approves bare. The settled record counts the findings the review left open in `open_findings`, and the
command answers `approved with <n> finding open` — `findings` when the count is not one, the refusal's
own noun — beside the note. A converged review's approval with one cycle open — and
`revise` and `drop` in every world — answers as without the rule.

Ambiguity: the identifier and its qualified form are [[doc:conventions]], Identifiers, and the store's
rule — the qualified form and the `ambiguous` refusal among it — is [[topic:decisions]].

## Who may call it

Acts only a person may perform — "the person: through the typed command for `decide`". The hook runner
calls it "when the person types `/vsdd-factory:decide`, or by the person in a terminal; never an agent"
([[rule:decisions]]). The event log records `decision.recorded` and `decision.refused` ("A person typed the
decide command") ([[topic:event-log]]).

## Writes

The decision record and packet — and, for `spec-gap amend` and `blocked open-spike`, also the request
file ([[record:decision]], [[artifact:change-request]]).

## Output and failure cases

The settled record; refusal of an agent call, of an ambiguous bare id, and of an undocumented choice.
A decision whose digest no longer matches "reads as `stale` and cannot be settled" ([[topic:digests]]).
On the feature frame's own `spec-gap.feature` decision of a fast-route cycle (trivial, bugfix,
hotfix), or of a cycle whose route was never written, `amend` is refused `fast_route_amend` with
exit 1 and nothing written — 1.0 keeps amendments out of a fast-route cycle: descope this change,
then /vsdd-factory:feature closes the cycle with no release, then file it again with the request
corrected and the request starts; on a standard route and in a plan run the `amend`
settle answers as before and the amendment request is written.

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. Settling gains one refusal, F-APPROVE of [[table:flag-checks]]: approving a
specification that proposes a flag system needs the value `flags`, and rejecting the removal of a flag
needs `until` ([[topic:flag-system-choice]], [[topic:flag-lifecycle]]).

## Team use (decision D33; built when the build widens)

Not on the thin slice path. In a terminal the command syncs before it settles and after, the closing
sync carrying the record alone, so the answer is on the remote when it returns; it refuses when the
remote already holds the decision settled, and shows by whom. The reply names, beside the record, a
`published` key — true once the remote holds the settlement, false when it is still listed — and
`sync`, the closing sync's state, empty with team use off. A settlement still listed at the closing
sync's end is refused `unpublished` with exit 1: "<id> is settled here and not yet published (<state>):
nothing acts on it until the remote holds it. vsdd sync." A settlement the remote does not hold yet is
acted on nowhere ([[table:work-claim-checks]], T-SETTLE).
