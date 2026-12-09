---
kind: record
id: decision
package: S2a
sources: [BLUEPRINT.md#4.7, state.md#2.8, BLUEPRINT.md#4.11, state.md#5]
---

# Decision record

`cycles/<cycle>/decisions/<id>.json` and its packet `<id>.md`. Tracked. A decision is a question only a
person can answer, stored as a record and a packet a person can read. Fields in
[[schema:decision-record]]; the nine kinds and their choices are [[table:decision-kinds]]; see also
[[topic:decisions]].

## Written by

`vsdd checkpoint` opens; `vsdd decide` settles; `vsdd import` writes one approved `spec` decision. A decision
is settled only by a person, through the typed `decide` command or in their own terminal.

## How a decision is protected

The record holds `id`, `kind`, `status` (open, approved, revise, rejected, stale), `choice`, `values` (the
`key=value` pairs), `note`, `digest`, `opened`, `settled`, `settled_by` (`session`, `terminal` or `import`),
`settled_by_session`, and for a `blocked` decision its `reason` and, where the blocked step is one the
script may leave out, `skips` (true; the packet lists `skip` only then, and `settle_decision` refuses it
otherwise). A `spec` decision also holds `accepted`
(the ids of the decision records it accepted), and no `files`: the specification set of a mid-sized project
(about sixty files) passes the record's cap, so a `spec` decision carries no file list at any size, the
import's decision the same. A `spec` decision approved on a review the close judged stopped at its
cap also holds `open_findings`, the count of the blocking findings the review left open, the person's waived
ones aside; a plan record holds it too where a capped plan review stands behind the decision, though a
plan's own close opens only on a converged review; absent on every other settlement, and on a settlement
asked because the review could not be read — there the record carries no count. The close
behind the decision is the run of the decision's
cycle that was live when the decision opened, an amendment's close among them; where it cannot be told the
gate reads the review of every workflow whose close could have opened the decision, the approval bare where
none names the cap. The note the approval carried is the person's sentence — a note of blanks,
controls or invisible characters alone is none ([[command:decide]]).
The digest's own file set is the truth for the specification set, and a `spec` decision's staleness is judged
by recomputing the digest over the set as it stands. A record written before the list was dropped may still
hold `files`; nothing reads it. A `merge` decision
holds `dependencies` (the names and versions it approved). A `release` decision holds `ref`, the ref
(`refs/...`) the digest was measured on. In local delivery the ref is the target branch,
`refs/heads/<branch>`; in pull-request delivery it is the remote-tracking ref the verify close fetched the
target to, `refs/remotes/<remote>/<branch>` — the person's own branch is not read and not moved; under
pull-request delivery a hotfix cycle binds the ref its target was read at: the remote-tracking ref, or
its own branch while the remote has no such branch (the remote-tracking ref all the same where an
earlier fetch left one at that very commit); at a hub the branch named, the staleness measured
by the hub head. Outside
a hub, the verify close opens no `release` decision whose `ref` does not name the digest at that moment:
it holds with one line instead. Under pull-request delivery a move of the remote branch after the close
is read at the next fetch, which the release's own survey makes: the decision then reads stale and
verify is named. A `release` decision's summary says whether the cycle is verified at the digest: for
a review loop that did not converge it says NOT verified, with the outcome, the reason and the count of
the findings that block. `vsdd checkpoint` computes the digest of what is
being decided (the specification file set for `spec`, the commit for `release`), over the files exactly as
they are. The survey recomputes the digest, and a decision whose digest no longer matches reads as `stale`
and cannot be settled. See [[topic:digests]].

## Settling changes no artifact

`settle_decision` ([[topic:state-api]]) writes the decision record and nothing else (with one small
exception: for `spec-gap amend` it also writes the amendment request file): it does not promote any file, it
does not run git — but for one `git rev-parse`, which the staleness read of a `release` decision needs — and
it returns in a few milliseconds, which is what lets the hook that captures a typed
decision stay inside its four-second deadline on a specification of any size. It is also the only writer:
the person's `/vsdd-factory:decide` is recorded only through `settle_decision`, so a settled decision cannot
be listed as open. The next survey commits the record.

## Cap and lifetime

Cap 4,000 bytes for the record and 12,000 for the packet. Kept permanently. The schemas for step results,
verdicts and decisions in `<plugin>/schemas/` stay within these caps (a step record of 64 KB, a packet of
12 KB), and a write over a cap is refused.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. Three fields are added: `settled_by_person` (the identity git gives in the
clone that settled), `settled_on` (that clone's id) and, in a decision whose id carries no subject,
`follows` — one past the greatest of its kind in any cycle, the record's place in the kind's order,
project wide ([[table:team-checks]], T-WHO, T-ORDER); a `merge` decision also stores `spec`, the link
of the `spec` decision in force when it was opened. Both are measured over the sibling records that
can be read: a sibling whose record does not read stops no opening, and the opening's answer names the
skipped paths (widen-team-records-r2-C1-1). A settlement counts only once the remote holds it
([[table:work-claim-checks]], T-SETTLE): until then the doors of the store return the record as it was
left open, marked `unpublished`, and nothing is stored differently. The schema stays open, so a record
written before them still validates.
