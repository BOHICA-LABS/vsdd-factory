---
kind: topic
id: team-records
package: M3
sources: [decisions.md#D33]
---

# What the records say on a team

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D33; the capability
from end to end is [[topic:team-use]].

Who acted, how a decision opened on one clone is settled on another, how records are ordered without a
shared clock, and what a hand-off continues from. The rules are rows of [[table:team-checks]] and
[[table:work-claim-checks]]; this file gives the reasons.

## Who

The factory records two things about every act: the **person**, as the identity git stamps on a commit
made in that clone, and the **clone**, by the id and label in its clone record ([[record:clone]]). Where
each act is recorded, and how the identity is read, is T-WHO. The record of who started a run needs no
field of its own: it is the author of the run's first state commit, which is its claim.

It checks no authority. No key lists people or roles, no check compares a name with anything, and any
person may claim, settle, take over, merge and release. Whether the name is true, and whether that person
may approve or merge, is for the repository's own rules, as decision D33 says. The one thing refused is
no identity at all.

## A decision opened on one clone and settled on another

A checkpoint opens a decision and pushes it with the rest of its state. Another clone has it after its
next sync, and its briefing then lists it under "Waiting on you" from the files; the project's
notification channel, where one is set, is what tells a person to look ([[topic:human-stops]]). Nothing
reads that channel, and nothing depends on it.

Any person on any clone may settle it. When two people settle the same decision, the one whose push
arrives first has settled it, and the other is told who did and what each chose. What makes that safe is
that a settlement counts only once the remote holds it: until then every reader on the clone that typed
it sees the decision as open (T-SETTLE). That holds however the settlement is published, at once from a
terminal or a moment later for one typed in a session ([[rule:decisions]]).

The mechanics are the reader's view and the sweep. The store that settles writes the decision's id into
`sync.unpublished` in the clone record, under the lock it settles under and before it writes the record;
both doors that hand a record to a reader — the one read and the one that lists — return a listed
settlement as it was left open, marked `unpublished`, with no `settled` field to act on. Every sync ends
at a finished row that takes an id out when the blob of the record's file at the remote's head is the
file the mount carries — the object equality of [[topic:team-git-facts]], never a field of the record.
A settlement the sync set aside, because another clone's stands first, is the `decision_settled_first`
problem of `vsdd status`: the id, who settled the standing record and on which clone, and both choices,
this clone's read from the file the sync kept. `vsdd status` and the briefing show a listed settlement
as "settled here, not yet published", in the problems slot, and never as waiting for an answer.

## Order without clocks

Two machines' clocks need not agree, so nothing orders two tracked records by their times (T-ORDER).
Where the design says "the latest `spec` decision" or "a `merge` decision newer than it", the later
record stores a link to the earlier one, and the order is read from the links. Times stay in the records
for people to read, each beside the clone that wrote it.

The link of a decision whose id carries no subject is `follows`, an integer written when the record is
opened, with team use on or off: one past the greatest `follows` of its kind in any cycle, its own
earlier record included, `0` with none — a place in the kind's order, project wide, not the id of the
record it follows. A `merge` decision stores `spec`, the link `<id>@<cycle>:<follows>` of the `spec`
decision that was in force when it was opened, `-` without the key. Readers order a kind by the place
and break no tie by a time; a record without the key — one an older clone wrote — orders before every
linked record, by its `opened` stamp. Two records of a kind at the greatest place are the
`decision_order` problem: neither is the latest, the specification reads not approved, and the next
`/vsdd-factory:status` opens the kind again.

## What moves and what stays

What is shared and what belongs to one clone is the table in [[config:team]]. A run does not move
between machines. A unit does: another clone starts a new run on it, from tracked state and the branches
on the remote.

## What a hand-off continues from

From what was pushed, and nothing else (T-HANDOFF). The checkpoint, and `vsdd claim release` for one
story, push the story's branch and the red record. Nothing is pushed more often: a push inside a run
would publish half-written work, and the checkpoint is already the boundary every workflow ends on. A
clone that is lost takes with it what it did after its last checkpoint and whatever it never committed;
the next holder repeats that part. If that proves costly, the remedy is the one [[topic:risks-state]]
names, an extra checkpoint inside a long workflow.

The next holder's survey then places the story as it places any story ([[topic:story-life]]), from the
branch on the remote and these records. If nothing was pushed, the story starts again from its base.

## Is a gate result from another machine trusted?

A unit that a checkpoint closed is trusted on every clone, as tracked state is on one clone. For a unit
in flight, evidence does not travel: green, demo and the wave and release gates are measured again on the
clone that continues, which the survey already does wherever evidence is missing ([[topic:resume]]). The
review's cover comes from the closure's verdict when it covers the head. The red record is the one
exception, because it cannot be measured again once the implementation exists: it travels as a tracked
copy, written by the same command that measured it, with the cap of the record it copies, so a record
that could be written can always travel ([[record:evidence]]).

## Ids

Two clones must not give two files the same id. Inside the `spec` claim, and for the stories of an epic
that one cycle's run owns, that cannot happen. An id that more than one claim could mint is minted
inside a sync, and the command returns it only once the remote has accepted the file (T-MINT). The
mint is one function of the state store, with the request — the digest of what the caller gave for the
new file — and the recovery of a lost answer beside it; its lock order is `local/sync.lock` then
`flush.lock`, so a caller holds no `flush.lock` when it calls the mint, and the mint refuses one that
does.

The five sites that are not the run's own mint share four rulings. The mint is a first branch, outside
the site's own `flush.lock`, and the render the site hands the mint decides again: it takes
`flush.lock` for its own reads, looks once more for what would make the mint needless — a rival file,
a limit reached on the fetched ledger, a text the rules refuse — and raises the site's own refusal;
otherwise it returns the file's path and bytes and writes nothing itself, for the file reaches the
mount with the mint's commit. One file a mint: a batch of three ideas is three mints, each a sync and
a push. The settlement's request is the one site that cannot mint where it stands: the reconcile
writes it, never the settlement (the settle's hook keeps its deadline and makes no network call), and
a request of that decision and settled stamp standing is what makes the mint needless. A review
report's path is minted with the report's skeleton for its bytes: the skeleton is a valid file of the
kind, the reviewer replaces it, and a review that never ends leaves the skeleton. Which sites mint
which kinds is the `runs` cell of T-MINT's row: the stamp mints two of them — an epic, and a story of
`E-0` — and the kinds outside the row keep the writers they had. A run id is local to its clone: with a clone record it carries the clone id's first eight
characters between the minute and the suffix (`r-<date>-<minute>-<clone>-<2>`), so two clones cannot
mint one id in one minute and every tracked field that names a run names the clone with it; where a
run id is written into tracked state it is read together with the clone that wrote it.

## The count that travels

The stuck count ([[record:closure]]) and the review rounds a story has used travel with the unit. The
survey records, on the run record, the `rounds_used` figure it handed the script for each story, and
the verdict's replay asks a recorded run for that figure; `rounds_used` is the recorded figure plus
the run's own passes, so a clone with none of the earlier runs' records never lowers it.
