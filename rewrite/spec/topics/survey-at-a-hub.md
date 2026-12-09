---
kind: topic
id: survey-at-a-hub
package: S3
sources: [BLUEPRINT.md#4.9, state.md#2.16]
---

# Survey at a hub (built by the widening; plan widen/wave-4/hub-state.md 3.6)

`--repo <name>` names the member the survey runs in, judged by the hub rows before anything is read:
required by `survey wave` and `survey maintain` at a hub (M3, the members listed), refused in a single
project (M1), refused for the once frames (`verify`, `release`, `spec`, `plan`, `feature`, `discover`;
M9), taken for `multi` at the member's site and scope, and for `ingest` accepted only for a member whose
baseline does not stand yet — the run
is then that member's baseline and its inventory rows are the member's, prefixed with its path. Where
the member's standing `ingest` closure reads closed with no record behind it — the one reader names
the member — the take reopens that closure once the run is open, before its record is written, so that
only the member's own close baselines it. Before
any agent starts the survey refuses a member's run that cannot end, with the sentence that says which:
a member whose baseline stands — where the specification is approved, that refusal names the members
that hold no baseline for their own runs, not the hub-level run —, a member the hub's file does not
name, and a run that would hold no amendment where one is owed. At a hub whose specification is
approved the hub-level ingest survey is refused before a run is opened, and the heal stands before the
refusal: the survey first closes each member's open closure whose baseline record a hub-level run took
— the record stands whole at the member's present head and no run record of the member's own stands
behind it; the record names no run, so a record laid by hand at the member's head is read as one the
hub-level run took; a member whose own run failed, was abandoned or stands open keeps its own run —
and names the members it closed, a member the heal declines named in its `error` (`the member <name>
stays open: its own run stands behind its record; run survey ingest --repo <name>`), the way a member
whose record does not stand is named; a hub it healed answers ok false at exit 1, the sentence as its
error, no run opened, and the route's next in `next` — the route's next stage. The refusal's sentence names
`vsdd survey ingest --repo <member>` for each member that holds no baseline. Those three refusals —
the hub-level ingest at an approved hub, and the survey, hub-level or member's, whose approved state
cannot be read, where a run would hold no amendment where one is owed — stop before a run is opened,
exit 1, with nothing opened. The
hub-level run (no `--repo`) is the one ingest over every member (P3REQ-05): at each of its checkpoints
where the hub's own `ingest` unit reads closed the members' standing `ingest` closures are closed, and
any member left open is named. The close is the ordinary one whatever the checkpoint reads: every
member whose baseline record stands whole at the member's present head is closed beside the hub,
ungated alike where the checkpoint's own close is what closed the hub's unit and where the hub's unit
read closed before — a death between the writes, or the run typed again after the specification was
dropped. A member whose record does not stand stays open and is named. A checkpoint that
closes a member an earlier checkpoint of the hub's closed unit left open — the heal — says so in its
answer, in `notes` beside `ok` true (`the members <names> are baselined by the records this run
took`), so the healing checkpoint does not read as a failed run; a hub's first close holds no `notes`.
A member whose own run took its record stays open at the survey's heal, a member added after the run
is
not counted baselined, and its own
`survey ingest --repo <it>` is accepted. A story
survey runs in the member its story file names (`repo: <name>` in the front matter, M2 when it names
none); a `--repo` given must equal it. A refused survey is the dispatcher's usage error, exit 2, with the
M-text in `error`; a member not cloned or a story unreadable stops after the marker, exit 1 (M2, M4). A
hub-level survey whose member is not cloned stops after the marker too. The option `--stage` is refused
for a frame whose options lack it.
At a hub the baseline of record is the members': the reader the walk and the feature frame share asks
every member — the member's standing `ingest` closure (`ingest.<name>`) closed with its baseline record,
or its `import` closure the same way — beside the standing `spec` decision approved, and answers only
when every member holds one. The hub-level standing closure (no subject) is never read for it: a hub
never holds one. A member without its baseline answers no at the walk and at the feature's precondition,
the members that lack one named by the reader's `members_without_baseline`.
The run's lock scope is the member's (`<name>:<branch>`); a hub-level run takes the hub's own scope and
every member's, joined under the run ([[topic:state-api]]). At a member, the maintain survey makes the
member's integration worktree at the member's integration head when it is absent, before its frame row
reads it (wave-4 ORDER.md 9.2; [[topic:worktrees]]). `project_dir` and `head` are the member's
directory and its target head for story, wave and maintain; every other frame, `--repo` or not, answers
the root and `SH.head` (D7) — at a hub the one hub head: the SHA-1 of the sorted `<name> <head>` lines
of every member, the head of its integration branch read as `git rev-parse <branch>` in the member's
directory, the hub's own repository not in the set and a checkout's `HEAD` not read, so the string moves
when a member's head moves and only then; a hub with no member answers the SHA-1 of the empty text. That
one string is what the gates at a hub record. The `verify` close at a hub holds its verdict to that
string as the commit it is counted at, and writes it as the digest of the release decision it opens.
`survey multi` is the hub's own
frame: its precondition is `layout_hub`, its answer's `config.frame` holds `{repos: [{name, state,
stories, delivered, part}], order, due}`, and its checkpoint closes no unit. Of the due stages the
frame's answer names, `synthesize` is not due while the latest standing `spec` decision is settled
`revise` or `rejected` — a revise or a drop of the specification sends the hub back to its `ingest`,
the walk's own answer, as at a single project — and the members' closures keep their closed meaning
(the single project's closure rule), so the hub's route reads them baselined from then on.
A hotfix opening is held at a hub: a `--severity critical` request beside an open cycle of another
kind stays queued and the survey stops with 'a hotfix cycle at a hub is not built in this release:
<CR> is queued: /vsdd-factory:feature <CR>' (HR-8, [[command:release]]).
