# Review, round 1: nothing weaker than 1.0, and the owner's text whole

Reviewer's lens: for each gate, wall, guard and measure of 1.0 that a story or a wave passes, is there
a world in rolling delivery where a story reaches the target branch, or a release is cut, with that
measure not taken where 1.0 would have taken it; and is every sentence of the owner's relayed text
designed, with nothing designed that the owner did not ask for and that changes what a person meets.

Everything below is a change of 1.1. Nothing here proposes a change to 1.0.

## 0. What I read, and what I did not

**The tree.** `R` = `/Users/jmagady/dev2/vsdd-factory` at head `46bf94526d05`, branch `rewrite/v1`.
`git diff --stat d2e67039256a HEAD -- next rewrite/spec` and the same from `27a1b7740b24` are empty,
so the product and the specification are the ones the design, the delta and the plan read. Short
forms as in the design: `V/` = `R/next/plugins/vsdd-factory/py/vsdd/`.

**Read whole.** Both files of the owner's words as relayed. `DESIGN.md`. `OPEN-DECISIONS.md`.
`BUILD-PLAN.md`. Of `SPEC-DELTA.md`: parts 0 to 4.11 (lines 1 to 1830) whole, and the headings of the
rest; I did not read parts 4.12 to 12 line by line (they lay the same rules into more pages). Of
`SPEC-QUESTIONS.md`: the headings, SQ-5, SQ-6, SQ-7 and SQ-14. The maps: not read (the code was read
instead where it mattered).

**Read in the code** (the functions named in each finding, at the lines given): `V/state/admission.py`
(whole); `V/state/surveys/units.py` (1 to 230); `V/state/surveys/wave.py` (150 to 300);
`V/state/preconditions.py` (160 to 378, 455 to 500); `V/gates/gate_wave.py` (289 to 360, 680 to 760,
1380 to 1440, 1572 to 1690, 1878 to 2040); `V/gates/baseline.py` (1 to 76, 660 to 810, 1184 to 1317);
`V/gates/gatelib.py` (1334 to 1410); `V/gates/gate_release.py` (828 to 845, 1095 to 1140);
`V/delivery/deliver.py` (1 to 60, 299 to 448); `V/delivery/pr.py` (540 to 630, and the trailer lines);
`V/policy/walls.toml` (225 to 314); `V/policy/classes.toml` (20 to 45); `V/state/cmd_status.py`
(194 to 240); `P/workflows/wave.js` (4920 to 4960); `P/workflows/story.js` (4850 to 4880). Searches:
the hook rules for the word `wave` and for `_integration` (no rule keys on either).

**Not read.** The tests, the proofs' judges, `rewrite/history/design-v1`, the rest of `V/`. Nothing was
run: no test, no check, no product command, no session. Where I say "I infer", I did not see it run.

## 1. Verdict

**Not ready to rule on.** Three blockers: in each a measure that 1.0's wave gate takes is not taken in
a world the design allows, and in two of them the design's own equivalence table (3.8) says the
contrary. The fixes are local (a stop restored, a bound applied in one more state, a due rule
corrected) and none changes the shape of the design. Seven majors: four are guards the design claims
to keep and does not quite (the base a story starts from, the module rule, the admission's readiness
check, a lens that joins late), one is a team lag, one is the drive skill ending live runs, one is a
sentence of the owner's text that was ruled on without the owner. One minor.

## 2. Blockers

### nothing-weaker-than-1-0-1-1 (blocker) — a merge on the target without its record is measured as a hand commit, in one clone

**Where.** `DESIGN.md` 3.1 ("The members are derived... the stories of the cycle whose `merged_sha`
lies in the span"), 4.5 (the row `gate_wave._pending`: "removed as a stop: the answer's `pending` is
always `[]`... On a team the stop that remains is 6.3's"), 6.3 (T-CUT, team only), R12 ("nothing is
measured with a story hidden"); `SPEC-DELTA.md` 3.9 `commands/gate-increment.md` ("Nothing waits for a
story that is not delivered: such a story is no member"). In 1.0: `V/gates/gate_wave.py::_pending`
(lines 705 to 719) answers every member of the wave whose position is not `delivered`, and the wave gate
measures nothing while it is not empty; `_own_of` (1941 to 1953) builds the suite's `own` from the
members' red records; `V/gates/baseline.py::judge_tests` counts only `own` failures when the tests part
is `none` (1212 to 1220) or excused `exit` (1221 to 1287). The worlds where a merge stands without its
record: `V/delivery/pr.py::_waited_and_merged`, the `queued` answer (615 to 621: "the host accepted the
merge and has not made it... the next delivery asks the host again and adopts the merge"), an open
`merge.<story>` decision while a person merges at the host, and in local mode a worker killed between
`local.move_branch` and `_merged_answer` (`V/delivery/deliver.py::_under_lock`, 410 to 428), which
leaves an intent file and no `merged_sha`.

**The problem.** 1.0 knows a wave's members from the plan, so a member whose merge has landed without
its record holds the gate (`pending`). 1.1 derives members from recorded `merged_sha` alone and keeps a
pending stop only for a story another clone holds. In one clone, team use off, a story whose merge is
on the target and whose record is not becomes a hand commit of the span: its security and UI lenses
are not asked, its deferred story findings are not given, its red tests are not in `own` (so under a
`none` or excused `exit` baseline its own tests may fail at the integration head unseen), the round can
pass and the increment close; the later adoption writes a `merged_sha` that lies inside the closed span,
so `increments.uncovered` is empty and `verify` may start. That story's integration perimeter is never
measured as 1.0 measures it. (The release gate's `own` is the cycle's delivered stories,
`gate_release.py` 1101, so the release suite would still see its tests; I did not read whether the
release perimeter's reviews run the security lens over the whole cycle.)

**World.** Pull-request mode, one clone. S-2.04 (criticality `high`) answers `queued`; its child
returns; its story end gives it back. Ten minutes later the host merges it. Increment I-003's round
fetches the target: the merge is a hand item, S-2.04 is no member, no security reviewer runs, the round
passes and converges, I-003 closes. The next batch adopts S-2.04's merge. In 1.0 the wave gate answers
`pending: [S-2.04]` until the record stands.

**Change proposed (1.1).** Keep 1.0's pending stop, narrowed to what the tool sees locally, in every
mode and not on a team alone: the cut and each round measure nothing and answer `pending`, naming the
story, while (a) a story of the cycle stands in a delivery that has reached the host or the target and
not recorded `merged_sha` (its closure's `queued` answer, an open `merge.<story>` decision, an intent
file under `.factory/local/delivery/`), or (b) the span holds a commit whose message carries the
`Factory-Story` trailer (`local.TRAILER`; `pr.py` hands `checks.trailer_line` to `host.merge`) of a
story with no recorded merge. T-CUT becomes the team case of this one rule, which also removes the
design's dependence on the unread `pr.py`/`host.py` recognition (6.3). Add to `uncovered`: a story
whose `merged_sha` lies in a closed span that did not list it in a round's `stories` is uncovered, so a
measure is due again. State in 3.3 that the suite's `own` is the union of the members' red tests, as
`_own_of` is. Add a test world (queued merge, one clone) and a row to `rolling-checks.toml`.

### nothing-weaker-than-1-0-1-2 (blocker) — while an increment is red, landings are unbounded, and no measure is due while a fix story waits on a person

**Where.** `DESIGN.md` 2.5 (the base table: `red` → `G`, with no bound), 3.1 "When the measure is
due" (an open increment is not due while "a fix story of it is in flight in another run" or "none of
its fix stories waits on a person" fails), 3.5 (the `red` row of the second table; "The number of such
landings is bounded by the stories in flight at that moment"), 3.7 (the bound applies to "a story is
cut from the target head" only), 3.8 (the row "a bound on unmeasured stacking (one wave) →
`limits.unmeasured_stories`, the same number"); `SPEC-DELTA.md` 3.3 `topics/increments.md`, "When a
measure is due" and "The integration state"; `OPEN-DECISIONS.md` OD-2 (b). In 1.0:
`V/state/preconditions.py::_row_earlier_waves_closed` (234 to 262) and
`V/state/surveys/wave.py::close_rule` (184 to 214): no story of a later wave is admitted until the
wave's last round passed at the integration head and converged; while a wave gate is red nothing lands
but its fix stories.

**The problem.** In state `red` the frontier admits, from `G`, every story whose predecessors' merges
lie in `G`, and those stories land on the failed head when they are delivered. The bound of 3.7 is
asked only of a cut from the target head, so in `red` nothing counts the landings since `G`. And while
a fix story of the open increment waits on a person the state stays `red` (`held` is only "a decision
on the open increment"), the measure is not due, and the inflow goes on for as long as the person takes.
So between two integration measures any number of stories reach the target, none measured together.
1.0 lands nothing but fix stories on a red integration head and never more than one wave between two
measures. The design's 3.5 sentence ("bounded by the stories in flight at that moment") is false: it
forgets the stories admitted from `G` during the red state, which also land.

**World.** I-004's round 1 fails the suite; fix story S-0.07 is filed; its own review reaches its cap
and `finding.S-0.07` opens. State `red`, measure not due. For the six hours until the person answers,
every batch takes stories cut from `G` and delivers them onto `9c1e0a7`: forty land. The next round
measures the original failure and forty stories at once.

**Change proposed (1.1).** Count the stories landed since `G` in every state, and apply
`limits.unmeasured_stories` to every admission but the open increment's own fix stories: in `red`, a
story is admitted from `G` only while fewer than that many have landed since `G`. Make a decision on a
fix story of the open increment a `held` state, as 1.0's wave run ends `blocked` on it and no later
wave starts ("no measure while a fix story waits on a person" then also stops the inflow). Correct the
3.5 sentence and the 3.8 row. Under OD-2 (d) the bound is stronger still; say in OD-2 that (b) needs
this bound to be "no weaker".

### nothing-weaker-than-1-0-1-3 (blocker) — a hidden scenario falls due before every story 1.0 evaluates it over has landed, and is never evaluated again

**Where.** `DESIGN.md` 3.3 "The hidden scenarios" ("A scenario is **due** at a commit when every
contract it cites is cited by a story of the cycle delivered at that commit... A round evaluates the
scenarios that are due at its head and were not due at the increment's base"), 3.8 (the row "the hidden
scenarios whose contracts are built → at the increment where each falls due"), section 5 (the holdout
wall row: "The scenarios evaluated over a cycle are the same"); `SPEC-DELTA.md` 3.3 "The hidden
scenarios". In 1.0: `V/gates/schedule.py::scenario_assignment` (321 to 336) and `_first_wave_building`
(339 to 348) give each scenario to the first wave by which its contracts are cited; `wave_scenarios`
(362 to 372) and `V/gates/gate_wave.py::sample` (1592 to 1623) evaluate a wave's own scenarios, at a
gate that measures only when every member is delivered (`_pending`). The release gate draws none:
`V/gates/gate_release.py::_rotation` (834 to 845) asks the rotation with the cycle id as the wave, and
`wave_scenarios` answers the scenarios of that key, which no wave has (I read the three functions and
agree with the design's OD-10 reading; not run).

**The problem.** 1.0 evaluates a scenario after every story of its assigned wave and the waves before
it has landed, so after every story of those waves that cites its contracts. 1.1 makes it due as soon as
each contract has one delivered citer, evaluates it in that increment only, and never again. With
increments cut every four landings, a scenario is evaluated with only the first of several citing
stories in place, and the later citers are never evaluated by it; the release does not evaluate it
either. "The same scenarios over a cycle" holds as a set, not as what each one was measured over.

**World.** S-1.01 and S-1.02 both cite contract C and depend on nothing; the view puts both in W-02.
Must-pass scenario X cites C alone. S-1.02 is slow. S-1.01 lands; four landings cut I-003; X is due at
I-003's head and passes. S-1.02 lands in I-005, where X was already due at the base: not evaluated. The
release draws no scenario. In 1.0, X is evaluated at W-02's gate with S-1.01 and S-1.02 both in.

**Change proposed (1.1).** A scenario is due at a commit when every story of the cycle that cites one
of its contracts and that the view places in the scenario's assigned wave or an earlier one (the
assignment `P-SCEN` judged, `scenario_assignment` over the view) is delivered or descoped; a round
evaluates what fell due since its base. That is 1.0's set at 1.0's moment. Better still, and cheap for
must-pass scenarios: a must-pass scenario is evaluated again in every increment whose members cite one
of its contracts. Add a check to `proof-rolling` (a scenario's evaluation follows the merge of every
citer the view placed with it). Note in OD-10 that its way (a) would also cover this, and that the
design must not rely on it.

## 3. Majors

### nothing-weaker-than-1-0-1-4 (major) — the base a story starts from: 1.0 cuts a planned story from a head that passed and converged; the design says it "keeps the same bound" and it does not

**Where.** `DESIGN.md` 3.7 ("In 1.0 a planned story starts from a head that holds, beyond what passed
and converged, at most its own wave's deliveries"), 3.8 (the bound row), section 5 (the red-gate row),
R3 ("1.0 has the same exposure inside a wave"); `OPEN-DECISIONS.md` OD-9. In 1.0:
`V/state/surveys/wave.py::units` (156 to 175) admits every open unit of the wave in one survey
(`cycle_units` → `admit_units`, `units.py` 109 to 222), and `V/state/admission.py::admit` (141 to 153)
records as base the target head of that moment, which is the head the previous wave closed at
(`close_rule`, line 205: the last round's commit equals the integration head). A re-entered run keeps
the base (`admit` re-cuts only when the base or the branch is missing). Only with team use
(`row_team_claims.the_batch`) is a later part of a wave cut from a head holding its own wave's
deliveries. The green gate's comparison, `V/gates/baseline.py::judge_tests` lines 1301 to 1306: a
failure not in the baseline and present in the base's report is run again and counted new.

**The problem.** With team use off, a planned story of 1.0 never starts from an unmeasured story. In
1.1 (`clear`, `gating`) a story is cut from the target head with up to 23 unmeasured landings in it.
One unmeasured integration break then fails the green gate of every story cut after it (not its own
failure, present at its base, so counted new), each tried twice and then a decision for a person: up
to 23 decisions for one break. That is new, not "the same exposure", and OD-9 asks the owner to rule on
a description that is not right. No measure is escaped (the gates refuse), which is why this is major.

**Change proposed (1.1).** Cut a story from `G` in every state whenever `G` holds the merge of every
predecessor; cut from the target head only a story with a predecessor merged after `G`, under the
bound. This keeps 1.0's property for most stories at the price of more conflicts at delivery (the
delivery's conflict path, unchanged). Correct 3.7, 3.8, R3 and OD-9 to say what 1.0 actually does,
team use on and off.

### nothing-weaker-than-1-0-1-5 (major) — the module rule does not keep two module-sharing stories apart inside one batch, or across two batches taken at once

**Where.** `DESIGN.md` 2.4 row 10 ("a story in flight names a module this story names"), 2.8
"Choosing the batch" ("the ready stories in order; the longest prefix whose width fits"), section 5's
last paragraph ("two stories that name a common module are never in flight together"), 6.2's last
bullet (across clones, given back only "when that story is not begun"); `SPEC-DELTA.md` 3.2 "The
batch" and SQ-14 (the admission does not ask `held_module`); `BUILD-PLAN.md` `rd-modules` (its world
tests only the case where the first story is already in flight).

**The problem.** At batch selection neither story of a pair is in flight, so both are `ready` and both
enter the same batch; two surveys of two sessions that compute their batches before either takes its
locks both take one each, because `take_stories` checks scopes and not modules. The rule that replaces
1.0's wave-order separation therefore does not hold in the commonest case (a fresh plan's first batch).
The delivery's conflict path and the increment still catch the clash, so no measure is escaped; the
design's claim is.

**Change proposed (1.1).** `frontier.batch` adds stories one at a time and treats each taken story as
in flight for the rest of the batch; the lock entry of a story records its `modules`, and
`locks.take_stories` re-checks the rule under `lock.flock` against every live story entry, skipping
and naming a clash. Add worlds for one batch and for two racing surveys; the rolling proof's
`module_serial` will otherwise find it only in the plays.

### nothing-weaker-than-1-0-1-6 (major) — the admission's readiness check asks a function whose first rows answer `in_flight` for the story the asking run has just locked

**Where.** `DESIGN.md` 2.4 (the table, "The first row that fits is the answer"; row 3 `in_flight` "a
live lock entry of this clone holds the story's scope"), 2.7 (step 3 requires the run to hold the story,
step 5 then asks `frontier.state_of` for `blocked`, `held_request`, `stalled`, `held_integration`), 4.3
(the standalone story's `story_admitted` reads `state_of`); `SPEC-DELTA.md` 3.2 and 4.2.

**The problem.** As written, step 5 always meets row 3 first for the run's own story and never sees
rows 4 to 9; it is the one dependency check the design adds on the wave path ("in front of the only
caller of `worktrees.create_story`"), and as written it checks nothing. The same order makes a
standalone story's retry by its own launch unmet (`in_flight`), or, if read loosely, met without the
other rows. Step 7's `base_for` still holds the integration states, which is why this is not a
blocker, but `blocked`, `stalled` and the predecessors are asked only by the batch selection, outside
the lock.

**Change proposed (1.1).** `state_of(root, cycle, story, asking_run="")` skips row 3 for an entry of
the asking run; step 5 names its refusals by state (every state but `ready`, `in_flight` of the asking
run and, per SQ-14, `held_module`), and a `held` answer of `base_for` is the same `not_ready`. A
world: a story's own decision opened between the batch's selection and its admission.

### nothing-weaker-than-1-0-1-7 (major) — on a team the integration state is the measuring clone's until it pushes

**Where.** `DESIGN.md` 3.5, 6.3 ("A clone admits on the tracked round"), 6.4 (what is pushed when:
a story's records at its end; the run's at its checkpoint); `SPEC-DELTA.md` 3.5 (Team use). In 1.0 no
clone starts any story of a later wave while a wave gate is red: the `cycle` claim and
`_row_earlier_waves_closed`.

**The problem.** Nothing says when an increment's round, its `failed` state and its fix stories reach
the remote. By the unchanged T-HANDOFF and T-RELEASE that is the `increment` run's checkpoint, after
its fix stories and later rounds. Until then every other clone reads `gating` and cuts from the target
head, which the measuring clone knows has failed: OD-2's rule ("nothing new is built on a head that
failed its measure") holds in one clone only. The other clones' stories then fail their green gates
(finding 1-4), so no measure is escaped.

**Change proposed (1.1).** Push the increment closure's round (and the fix stories' mint, already a
sync) at the round, by the same short partial sync OD-8 gives a story's end; and on a team, a clone
that does not hold the `cycle` claim cuts from `G` while an increment is open.

### nothing-weaker-than-1-0-1-8 (major) — a lens that first becomes due at a later pass reviews only what landed since that pass

**Where.** `DESIGN.md` 3.3 "What a later pass reviews" ("a later pass of the same run is given the
whole of what landed since the commit it reviewed last"); `SPEC-DELTA.md` 3.7, the `increment.js`
skeleton ("From pass 2 the review task names what landed since the pass before"). In 1.0 the members
of a wave are fixed, so the security and UI lenses due at a wave read its whole range on pass 1
(`wave.js` 4930 to 4950 gives the gate's stories and range).

**The problem.** Members join an open increment between rounds. When the first `critical`, `high`,
`security` or `ui` member arrives at pass k, the security or UI reviewer is new to the increment, but
"the commit it reviewed last" is not defined for it, and the skeleton gives every reviewer the range
since the pass before. A lens 1.0 runs "over the stories together" then reads the newcomer alone,
not how it meets the stories earlier in the span.

**Change proposed (1.1).** A lens that did not review the pass before is given the whole span; the
needs of a pass are those of every member of the span.

### nothing-weaker-than-1-0-1-9 (major) — the drive skill's release rule ends live runs after a compaction

**Where.** `DESIGN.md` 4.10 (the drive skill row: "If `next` is `wait` and no run this session launched
is still running, the skill runs that one line for each run of this session that `next.args.runs`
names"), 8.1 (the third row), 8.4 ("no live holder is ever taken over"), 8.9 ("The lead's session
compacts"), R9 ("No story is taken from a live run to cure it"); `BUILD-PLAN.md` `rd-drive`.

**The problem.** Whether a run "this session launched is still running" is the skill's memory of its
Workflow calls. After a compaction it holds none, `next` is `wait` because the session's batches are
live, and the rule releases every one of them (`vsdd lock release --run` ends the run: `run_ended`).
Their stories are then taken by the next batch while the old agents may still be working in the same
worktrees. This is a takeover of a live holder by the skill's misreading, which the design says never
happens.

**Change proposed (1.1).** Release a run only when the Workflow tool has reported that very launch
ended in this session and the run's `own` stamp is older than `state.lock_stale_minutes`; otherwise
say `suspect` and leave it to the person. Probe 4 of 11.6 decides whether the first half is possible;
without it, the skill never releases.

### nothing-weaker-than-1-0-1-10 (major) — "refresh Ready on the project" was ruled on without the owner

**Where.** `DESIGN.md` section 1, "What is not a goal" ("No mirror of readiness to a host's project
board. 'Ready' is the tool's answer from its records"); `OPEN-DECISIONS.md` (no entry); the owner's
text: "The lead loops: land every task whose pull request is green and reviewed, refresh Ready on the
project, admit whatever just became ready, launch the next batch."

**The problem.** The owner's sentence names a project (in the relayed context, a host's project board
with a Ready column). The design reads it away and decides not to build it, which is a ruling on the
owner's own words; OPEN-DECISIONS says only OD-1 and OD-2 were the owner's questions. "Fully document it
and spec in full" leaves no room for a sentence dropped by the designer.

**Change proposed (1.1).** Add OD-12: (a) "Ready" is the tool's frontier alone (the recommendation, with
its reasons: shipped Python opens no network connection, the frontier is the one home); (b) the main
session's `drive` skill mirrors the frontier's `ready` set onto the host's project board through the
host's own CLI in the person's session, never from shipped Python, as a view that holds nothing back.
Say what each costs and let the owner rule.

## 4. Minor

### nothing-weaker-than-1-0-1-11 (minor) — two changes a person meets are not named as changes

**Where.** `DESIGN.md` section 5 (the row "resume is the same command... Unchanged"), 4.6
(`cmd_lock._release`: the bare form answers exit 1 with several live runs); `BUILD-PLAN.md` 9.4 D-3 (a
standalone story stopped inside a live session no longer resumes by typing the same command; it waits
for `--run` or for staleness). **The problem.** Both change what a person meets, neither is asked by the
owner, and section 5 calls the first unchanged. **Change proposed.** Name both in 9.3 ("What a person
sees differently") and in section 5, with D-3's fallback once probe 4 answers.

## 5. The owner's text, sentence by sentence

| The owner's sentence (as relayed) | Designed? | Where, and what differs |
|---|---|---|
| "The change: rolling, not wave by wave." | Yes | 2.4, 9.4 (OD-5: one mode). |
| "v1 finishes a whole wave before starting the next." | (a statement of 1.0) | Confirmed in the code: `_row_earlier_waves_closed`. |
| "a task should start the moment everything it depends on is merged, whatever its wave." | Yes, with holds the owner did not name | 2.2, 2.4. Added holds: the readiness chores (1.0's own order), `held_integration` (OD-2), `held_module` (OD-7), legacy wave order (OD-4). Each is an open decision or 1.0's own rule; say so beside the sentence. |
| "The critical path is then the longest dependency chain (14 tasks), not 16 waves each waiting on its slowest task." | Yes | `metrics.chain`, `chain_not_waves`, `started_at_the_merge`. |
| "The lead keeps as many tasks in flight as capacity allows." | Yes | `limits.stories_in_flight`, `batch_runs`, `parallel_gates` (10.1). |
| "They run in batches of up to 16 tasks, one workflow per batch, several batches side by side." | Yes, read as agents | 2.8: a batch of two-lens stories holds 8 tasks. The reading follows the owner's own reason ("Sixteen is the workflow tool's own cap on agents"); say it in the decision entry. |
| "Inside a batch each task goes through v1's stages independently, so a slow task never holds up another." | Yes | `runStories` with `after`; the story's own end (4.8). |
| "land every task whose pull request is green and reviewed" | Yes, by the story itself | Each story's child delivers itself, as in 1.0. |
| "refresh Ready on the project" | **No** | Ruled away by the designer (finding 1-10). |
| "admit whatever just became ready, launch the next batch." | Yes | 2.10, the route's `deliver` row, the `wait` kind. |
| "Starting a task is an atomic claim, so several batches, or later several tabs, can never take the same task." | Yes | 2.7 (lock entry in a clone, claim across clones), 8.3. |
| "The integration check on develop runs after each batch of landings; what it finds becomes fix tasks." | Yes, widened | Section 3: the whole perimeter (justified by nothing-weaker), cut every `limits.measure_after` landings rather than per batch; the red hold is OD-2. Findings 1-1, 1-2, 1-3 are in this part. |
| The answer: "a full fast follow after 1.0 is publish. go with A, fully document it and spec in full, then as soon as 1.0 ships, this becomes 1.1 Immediately." | Yes | No page of 1.0 changed; SPEC-DELTA; BUILD-PLAN starts at 1.0's publication. |

**Designed, not asked, and met by a person:** the `modules` key and the `P-MODULES` refusal (OD-7);
`P-GRAPH:descoped` and the stalled decision (OD-6); `/vsdd-factory:wave` retired (OD-3); a legacy cycle
does not roll until re-planned (OD-4); the five limits (OD-11); and, not under any decision, the bare
`vsdd lock release` refusal and D-3 (finding 1-11). Each but the last two is put to the owner.

## 6. What I checked and found no weaker than 1.0

- **A release asked while a batch is in flight.** In one clone `verify` and `release` are exclusive
  runs and refuse beside a shared entry (2.9). `verify_ready` (3.7) asks every plan member and every
  admitted story delivered or descoped, so a story in flight, here or in another clone, holds it; the
  release decision goes `stale` with the head (`preconditions._row_release_approved`). No world found.
- **A dependency that was descoped.** Stricter than 1.0: `stalled`, named, a decision
  (`_dependencies` in 1.0 refuses for ever in silence; the wave path ignores it).
- **A claim taken over from a dead session.** Inside a clone, 1.0's staleness rule, the old run ended
  first, the takeover logged; across clones, no expiry. Kept, but see finding 1-9 for a live run.
- **The story's own gates, review, evidence and delivery.** `story.js`'s own part is unchanged; the
  width rule matches `story.js` lines 4861 to 4862 (the security reviewer beside the adversary for
  `critical`, `high` or `security`); `require_story` gains a holder test.
- **The suite and lint with their baseline at the measure.** The reference is the report at the
  increment's base (`gate_wave._reference_of`), the record and the judge unchanged; a failure entered
  into the baseline at an unmeasured story base is still caught by the reference at `G`
  (`judge_tests` 1291 to 1299). Kept, given finding 1-1's `own`.
- **The write and read walls.** No hook rule keys on the workflow or gate name `wave` or on the path
  `_integration` (searched `V/rules`, `V/hooks`, `V/policy`); `classify_worktree` is the one place the
  new tree must be named, as 3.2 says. The round's `holdout.contracts` carries scenario ids
  (`gate_wave._trim_rounds`, 1386) and `vsdd status` is in every builder's `read` group
  (`walls.toml` 238), but the closure file is class `control` (`classes.toml` 30), readable in 1.0
  too, so `vsdd status --increment` is not weaker; its page should still say it prints counts.
- **Hand commits.** The start rule over increments is 1.0's over waves; kept, given finding 1-1.
