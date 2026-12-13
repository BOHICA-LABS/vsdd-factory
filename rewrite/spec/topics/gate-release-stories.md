---
kind: topic
id: gate-release-stories
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.6]
---

# What the release gate asks of the cycle's story units

The paragraph of [[command:gate-release]] on the cycle's story units; the rest of what the build
decides stands on the command's page.

What the gate asks of the cycle's story units: the measurement refuses, before it measures and with
the story's id, while a story unit a run admitted to the cycle stands open and not descoped — the
reader the verification's start asks (`every admitted story of the cycle is delivered or
descoped`), asked again where the gate would otherwise pass. The gate spares a story the asking
live run's own fix round admitted — the story closure's `admitted_by` is the asking run; a story
an earlier run admitted, which the survey handed into the run, is refused for until it is
delivered, a run with `only=` among the forms. A person's descope
(`vsdd decide <kind>.<story> descope`) is the way out on every route but the hotfix kind; the
refusal's line takes one of three
forms by the state of the story's blocking decision — the one the verification's admission
reads, the story closure's `decision` or the first of `spec-gap.<story>`, `blocked.<story>` and
`finding.<story>` that stands open or settled rejected — and of `merge.<story>`: the merge
decision's own two verbs (`vsdd decide merge.<story> approve`, `vsdd decide merge.<story>
reject`) where a merge decision of the story reads open; the blocking decision's own descope
command or the delivery, as the line prints it (`descope it (vsdd decide <kind>.<story> descope)
or deliver it`) where it reads open, of any kind, no `blocked`
decision being opened beside it; and, where the blocking decision reads `rejected` — a person
has answered, and the command alone takes no story out — `run /vsdd-factory:verify: its first
step takes the story out`, or, where no decision of the story stands, or one is settled while
the story still stands open, the step that works at the gate and at the release frame's close,
which open nothing: `run /vsdd-factory:verify: its close asks you about the story`. On a fast
route — `trivial`, `bugfix` or `hotfix`, or kind `maintenance` — the verify survey is refused
at its first row, and every line of these forms that would name the verify step names the
story's own run instead (`run /vsdd-factory:story <story>`) where that run answers: no
decision of the story stands, or its blocking decision is settled with a choice that is no
descope and no reject, and the story waits on no request's hold; where it waits on one — an
amendment's (a spec-gap decision settled `amend` among them) or a spike's — the hold's step
as the story survey words it, no run, whose survey answers the wait. Where the story's blocking decision is settled `descope` — or its merge
decision `reject` — the story's own run takes the story out, and the line names that run and
what its first step does: `run /vsdd-factory:story <story>: its first step takes the story
out`; typed, the run takes the story out through the one rule the verification's admission
uses, and the story closure's `descoped` names the decision. On a cycle whose kind is
`hotfix` no story run is built, and the line says the limit in plain words: the frame's
two roads in words, and no command — `the hotfix cycle is not built yet, and the
feature survey builds the story's unit; where the frame's decision stands, its descope
with the next feature survey takes the stories out and, where none is kept or merged,
closes the cycle with no release`. These words print while the cycle's record holds one of
the routes the feature survey acts on — `trivial`, `bugfix` or `hotfix`, the routes on
which the survey builds the story's unit and reads the frame's descope; on any other route,
and where the record writes no route, the line says instead `the hotfix cycle is not built
yet, and no step of it takes the story out; the story stands where it is`. A failure line of a
gate is cut at 400 characters, its end going first and with no mark of the cut; where the release
gate's line for the open stories is longer, the entry in `failures` ends cut and, in a single
project and at one member asked with `--repo`, the answer's `error` holds the line whole. At a hub
asked with no `--repo` the joined answer holds each member's line behind its name (`<repo>: `) cut
at 400 characters, the answer's `error` the first failing member's line whole or the hub head's
fault, and a list of more
than 20 lines cut once to 19 lines and one count line `and <n> more`, the head fault's line first
and every failing member's first line next, so that every failing member is named while at most 19
fail, 18 under a head fault where the list is cut, and beyond that a person asks each member with
`--repo` and its name. Where a member refused and the joined `error` holds one of the phrases the release command reads
as a caller's fault, the command answers exit 2 with that one line, long or short, as today. The gate
and the release frame's close keep refusing until the story is out of the cycle: on a
standard cycle a typed descope settles the decision and the next verification's first step
takes the story out; on a fast route the story's own run takes a descoped story out; on
a hotfix kind neither the story's own run (refused at its usage) nor the verify survey
(refused at its first row) takes the story out — while no spec or brief decision of the
cycle is settled drop the cycle's own close refuses too: typed with no version it names
the released version, and typed with one it is refused while no release decision is stored
approved, and its line between the person's descope and the next feature survey names the
feature survey with the change request (where one is settled drop, the close closes, with
the version typed or with none); where the frame's decision
`blocked.feature` stands, or at the frame's own gap
`spec-gap.feature`, the person's descope (`vsdd decide <that id> descope`) with the next
feature survey, on the routes `trivial`, `bugfix` and `hotfix` or where no route was ever written,
takes the stories out by
the one rule — on those three routes the feature survey that opened the
cycle builds the story's unit, and the survey takes the feature out and, where none is kept
or merged, closes the cycle with no release. With both decisions of the frame open each is
descoped before the survey takes the stories out: the descope of one leaves the next feature
survey waiting on the other. Whether a person's own run opens
`blocked.feature` there is not shown. The plan's own wave stories
stay the wave gate's police. At a member, that member's stories alone are judged.
