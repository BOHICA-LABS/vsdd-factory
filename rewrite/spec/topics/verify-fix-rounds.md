---
kind: topic
id: verify-fix-rounds
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.6, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# The fix rounds of `verify`

The fix rounds of [[workflow:verify]]: how blocking findings become fix stories, what a fix round
claims and hands on, and what a fix story that a run admitted and did not deliver does on each
route. Which checks each route asks stands on the workflow's page.

Blocking findings become fix stories (`vsdd story new-fix --verify`, which admits each) delivered
through `story` by `runStories()`, whose reserve check applies here as it does in `wave`: a fix round
that does not fit beside the reserve for the close returns `partial`, and a round in which no fix
story is delivered ends the run `partial`. A round starts only when the cycle's open fix stories are
all delivered and no unit is left blocked: a round over a tree that lacks an admitted fix finds it
again. Evidence is tied to the commit, so after a fix round the tool reports which checks are out of
date and only those run again; a round whose head did not move after the fix round ends the run
`partial`.

A fix story's dispute has no channel at this gate in 1.0: the script claims only the keys of a fix
story that was delivered fixed, with the commit that moved the head — a claim is made only with a
commit — and every other open key stays open for the round: the keys of a story that ended without
its delivery and the keys no fix story was written for are handed on as open, so the pass that
follows judges them as open; the run's end names each story the last fix round left undelivered
(`Not delivered: <ids>.`) and each key no story was written for (`No fix story for: <keys>.`). A claim
check that says `resolved` for a claim that carries no commit is not taken as resolved: the key
stays open until its story delivers or a reviewer withdraws the finding; the whole-sample holdout
claims (`holdout:<subject>:mean`, `:spread`) resolve by their measurement alone where no fix story
was written for them: a whole-sample holdout claim carries its fix story's commit where a story
was written and delivered. The gate's
open-story refusal, met at a round's baseline while the run owes a fix round over the undelivered
story, is that round's fix order and no stop — the refusal is that round's fix order only where
every story it names stands in the run's own undelivered list, and a refusal that names another
run's story stops the run, whole, as its end: the pass runs its fix round over the open findings
again, and the cap's stop for a person ends the route. The arbiter rules on what the reviewers
still uphold and can dismiss nothing as disputed; a finding upheld at the cap goes to a person.

The survey's answer carries the cycle's story units a run admitted that are neither delivered nor
descoped, in a standard product or feature cycle, each admitted into the run the survey opens (as
`maintain`'s are), so a fix story an ended verify run admitted and did not deliver is delivered
first by the next run: a new run with a
clean verdict runs no fix round, and without the admission no command of the script would take the
story up ([[topic:convergence]]). A story whose blocking decision is stored `rejected` is taken out
instead of admitted, and the taking-out's answer names, in the survey's notes, the stories of the
cycle that name the taken-out one as a dependency; where a taking-out is kept, the survey stops
with the kept answer's own sentence and its answer carries, in its `errors`, what the same
survey's earlier takings-out named. The verification's close refuses, with the story's id and the
person's way out, while a story unit a run admitted to the cycle stands open and not descoped:
the close reads the story's blocking decision, the one the admission reads, so an open decision
of any kind is handed with its own descope command, a decision stored `rejected` opens nothing
and the way out names the verification's first step, which takes the story out, and otherwise
the story's `blocked` decision is opened and asked. One limit stands: where the story closure's
`decision` names a decision settled with another choice, the person's descope of the `blocked`
decision is read by no survey — the pointer's decision is settled, and answering it again
answers `not_open`; the next verification hands the story into its run again and its close
asks nothing, and the gate and the release frame's close keep refusing until the story is
delivered. On
the other routes of 1.0 — a cycle whose route is bugfix, hotfix or trivial, or whose kind is
maintenance — an undelivered fix story stops the verification at its first row, `verify_ready`:
the refusal names the story and, where no decision of the story stands, the step that works
there — `/vsdd-factory:story <id>`, whose survey hands the unit; where a decision of the story
stands to be settled, the refusal names that decision's own commands and no story run, which
waits on the decision — a blocked, finding or spec-gap decision its descope
(`vsdd decide <kind>.<story> descope`), which the story's own run then makes true, a merge
decision its two verbs; where the story waits on a request's hold — an amendment's or a
spike's — the hold's step as the story survey words it; where the story's blocking decision
is settled `descope` — or its merge
decision `reject` — the story's own run takes the story out, and the refusal names that run
and what its first step does, `/vsdd-factory:story <id>: its first step takes the story out`;
the run typed again answers the same sentence and writes nothing again — no run begun, no
lock taken, no closure rewritten, the host not asked — for a story the closure already reads
descoped by that decision has left the cycle at its first typing; where the first typing
could not remove the story's worktree, the run typed again takes the story out again and
says what it could not do;
on a cycle whose kind is `hotfix` no story run is built, and the refusal says the limit in
plain words: the frame's two roads in words, and no command — `the hotfix cycle is not
built yet, and the feature survey builds the story's unit; where the frame's decision
stands, its descope with the next feature survey takes the stories out and, where none is
kept or merged, closes the cycle with no release`; and no verify survey
begins on those routes while the story stands. These words print while the cycle's record
holds one of the routes the feature survey acts on — `trivial`, `bugfix` or `hotfix`, the
routes on which the survey builds the story's unit and reads the frame's descope; on any
other route, and where the record writes no route, the refusal says instead `the hotfix
cycle is not built yet, and no step of it takes the story out; the story stands where it
is`. On a hotfix kind, while no spec or brief decision of the cycle is settled drop, the
cycle's own close refuses too: typed with no version it names the released version, and
typed with one it is refused while no release decision is stored approved, and the close's
line between the person's descope and the next feature survey names the feature survey with
the change request; where one is settled drop, the close closes, with the version typed or
with none. On a hotfix kind neither
the story's own run
(refused at its usage) nor the verify survey (refused at its first row) takes the story out;
where the frame's decision `blocked.feature` stands, or at the frame's own gap
`spec-gap.feature`, the person's descope (`vsdd decide <that id> descope`) with the next
feature survey, on the routes `trivial`, `bugfix` and `hotfix` or where no route was ever
written, takes the stories out by
the one rule and, where none is kept or merged,
closes the cycle with no release; with both decisions of the frame open each is descoped before
the survey takes the stories out, the descope of one leaving the next feature survey waiting on
the other;
whether a person's own run opens `blocked.feature` there is not shown.
