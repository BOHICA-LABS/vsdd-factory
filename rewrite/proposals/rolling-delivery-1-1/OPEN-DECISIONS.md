# Rolling story delivery (release 1.1): the decisions that are the owner's

Beside `DESIGN.md`. Each decision has the question, the ways, what each costs, and the planner's
recommendation. `DESIGN.md` is written under the recommendation of each, and each entry says what
would change under another ruling. Nothing here changes 1.0.

**What is already ruled, as relayed** (`user-row-114.the-relayed-answer.txt`): rolling delivery is
the first release after 1.0, numbered 1.1, designed and specified in full now and built the moment
1.0 is published; nothing of it enters 1.0. The relayed words are still to be confirmed by the owner
in the lead session; that is the lead's to ask and is not repeated below.

**Not yet answered by the owner:** OD-1 and OD-2, the lead's questions (2) and (3) of the row.
OD-12 is a sentence of the owner's own text ("refresh Ready on the project") that the first draft
of the design read away without asking; it is put here. The others arose in the design. The
relayed answer asks for the design to be documented and specified in full: so every sentence of
the owner's text is either designed (`DESIGN.md` section 1 has the table) or put to the owner
below, and everything the design adds that a person meets and the owner did not ask for is under a
decision (OD-13 collects what stood under none).

Revision 1 (2026-12-07), after the reviews of round 1: OD-2, OD-9, OD-10 and OD-11 are restated
(their first descriptions were wrong or incomplete), and OD-12 and OD-13 are new.

Revision 2 (2026-12-08), after the confirmation of revision 1: no decision is added and no
recommendation changes. Three sentences say what the bound counts and what it never holds (OD-2,
OD-11, OD-13), and one line is added to the list at the end ("A story whose delivery has reached
the host..."): a story at the merge is taken again in every state, as 1.0's next wave run takes
it.

Revision 3 (2026-12-08), after the confirmation of revision 2: no decision is added and no
recommendation changes. The confirmation's eight findings were sentences that stood in an older
form in one document, and three rules that were missing; each is answered in
`REVIEW-RESPONSES.md`, "Revision 3", and none touches a decision. Brought level here: one clause
is added to the list at the end ("A story's merge is never measured as a hand commit"): a story
a person descoped is out of the build, as in 1.0, so the measure does not wait for it. The
survey's wait for a merge without its record now ends after `limits.gate_minutes`, which is
1.0's key and no new one, so OD-11's table does not change.

| # | Decision | Recommendation |
|---|---|---|
| OD-1 | Does a plan still name waves? | Yes, as a view computed from the dependencies; it holds no story back. |
| OD-2 | Does a red integration measure stop admissions? | It stops what depends on what is red, made exact; everything else is cut from the last head that converged, under a bound on unmeasured work that holds in every state; a full stop at the cap and while a fix story waits on a person. |
| OD-3 | The names a person types and reads | New names: the measured unit is an increment; `deliver` and `increment` are the workflows; `wave` is retired and says so. |
| OD-4 | A cycle 1.0 planned that is open at the upgrade | It keeps its wave order until it is planned again. |
| OD-5 | Does wave-by-wave stay selectable for a new plan? | No. |
| OD-6 | A story whose dependency is descoped | It is stalled, named, and put to a person; a descope is never read as a delivery. |
| OD-7 | Stories that write the same module | Stories name their modules and the tool never has two that share one in flight together. |
| OD-8 | Team use: when a story's records are pushed | At the story's own end, not at its batch's end. |
| OD-9 | A story that depends on unmeasured work, begun before that work proves red | As 1.0's stuck rule in 1.1: its own decision; a tool remedy only after it is measured. The exposure is new and is limited to such dependents. |
| OD-10 | The release gate's hidden-scenario sample | The release evaluates every scenario due at its head, as its page says. |
| OD-11 | The defaults of the new limits, and "sixteen" read as agents | As designed; revisit after the rolling proof and the platform probes. |
| OD-12 | "refresh Ready on the project": the tool's frontier, or also a host's project board? | The tool's frontier alone in 1.1. |
| OD-13 | Three things a person meets that the owner did not ask for | As designed, each named in what a person sees differently. |

---

## OD-1. Does a plan still name waves, as a grouping a person reads?

1.0 stores the waves in the plan and admits by them. Under rolling no story waits for a wave. The
question is whether the word and the grouping stay for a person.

| Way | What it is | What it costs |
|---|---|---|
| (a) A view | The waves are computed on request from the plan's stories by 1.0's own layering, with nothing fixed. Same plan, same waves, the same `W-NN` 1.0 would give. Not stored. Never a rule. `vsdd status` shows each wave with a derived state; the plan gate's check that every wave has hidden-scenario coverage stays on it; the estimate still counts three agents a wave. | A person who knows 1.0 may read a wave as something that still holds stories back; the pages and the status must say "a view" each time. One function. The judges, the fixtures, `cycle.waves`, `vsdd status --wave` and the user page "Stories and waves" keep their shape. |
| (b) The word leaves the product | The plan shows the dependency graph and its longest chain, no waves. The scenario-coverage check is restated without waves (for example: every story that cites a contract has a scenario citing one of its contracts, or a recorded reason). The estimate needs another unit for the cost of integration. | The widest change: `cycle.waves`, `W-NN`, `--wave`, the driver's `waves=passed`, the fixtures, the user pages and every page that says wave. The restated coverage check is a different measure from 1.0's and must be shown to be no weaker. The estimate stops being comparable with 1.0's figures. |
| (c) The word moves | The plan's view is called layers. "Wave" names what actually landed between two integration measures: the measured unit keeps 1.0's word, and with it the gate's, the perimeter's and the closure's names (see OD-3 (b)). | A word of 1.0 changes its meaning. Fewer renames in code. `W-NN` would be given at measure time, not by the plan. |

**Recommendation: (a).** It is the lead's recommendation and the planner agrees: it changes least
for every reader, it keeps the plan-time coverage check at exactly 1.0's strength, and it keeps the
plan's estimate comparable. The plan also reports the longest chain, which is the figure that now
bounds the build.

**If ruled otherwise.** (b): `DESIGN.md` 2.6 goes; `P-SCEN` and the estimate (4.1) are redesigned;
4.11 and 11.4 lose `cycle.waves`. (c): the names of OD-3 (b) apply and 2.6 is renamed.

---

## OD-2. Does the integration measure stop the next admission while it is red?

1.0's wall, in its own words: a wave whose gate waits on a decision is not closed and no later wave
starts, "because nothing more should be built on an integration head that has failed its gate". In
1.0 nothing later starts either while the gate is merely failing and being fixed, because the wave
is not closed. Under rolling other stories are ready while a measure is red.

| Way | What it is | What it costs |
|---|---|---|
| (a) A full stop | While an increment is red or waits on a person, no planned story is admitted. Only its fix stories run. | Every failed measure stops the whole build for at least the length of one fix story. Where breaks are common the build falls back to the pace of waves. Simplest to state and to build. |
| (b) It stops what depends on what is red | Made exact in `DESIGN.md` 3.5: a story depends on what is red when a story it depends on has landed and is not yet covered by a closed increment. While red such a story waits; every other story is admitted and cut from the last head that passed and converged (in every state, not only while red: `DESIGN.md` 2.5); the red increment's fix stories are cut from the target head, as in 1.0. When the cap is reached, or a fix story of the increment waits on a person, nothing planned is admitted. | A choice of base at the admission and one derived state. Stories already in flight when the measure turns red still land on the red head, and so do stories admitted from the passed head while it is red (risk R2). **(b) is no weaker than 1.0 only with a bound that holds in every state**: the stories landed and not yet covered, together with the stories in flight and the stories at the merge (a delivery the host has queued or a person is asked to merge), never exceed `limits.unmeasured_stories` (24, 1.0's wave size). The bound holds a story that would be added to that count; a story already in it is never held by it, so a story at the merge can always be taken again to finish its delivery, whatever the state (`DESIGN.md` 2.4). The first draft bounded only cuts from the target head, so while red, and for as long as a person took over a fix story, any number of stories could land between two measures. With the bound, a slow measure throttles admissions; that is what 1.0's wave does. |
| (c) No stop | The measure only files fix stories; every admission is cut from the target head. | Stories are built on a head known to have failed, and their own green gates fail on failures that are not theirs. Weaker than 1.0's wall. The planner does not offer it as a choice the binding principles allow. |
| (d) (b), and landings wait too | As (b); and while an increment is red or waits on a person, the delivery of a story that is not its fix story answers `queued`. | One new row in the delivery's list of refusals, where the owner's own list says the delivery stays as in 1.0. Stories pile up finished and then land together. Closest to the letter of 1.0's wall. |

**Recommendation: (b).** It is the lead's recommendation with its one unclear phrase made
computable. It keeps the wall in the wall's own words: nothing new is built on the failed head,
because what goes on is cut from the head that passed. It keeps 1.0's full stop at the point where
1.0 states it, a measure that waits on a person, and where 1.0 has it without stating it, a fix
story of the measure that waits on a person. It never lets more than one wave's worth of stories
stand between two converged measures. And a story that starts while a measure is red starts on a
passing tree, so its gates measure the story. What it does not keep is the side effect
that in 1.0 nothing at all moves while a wave's gate is being fixed; (a) keeps that and costs the
throughput the release is for.

**If ruled otherwise.** (a): 3.5's table has one row for `red` and `held`; `frontier.base_for` loses
the covered-head case. (d): one row is added to `delivery/checks.py` and to
`S/commands/story-deliver.md`, and section 5's row on the delivery says so.

---

## OD-3. The names a person types and reads

In 1.0 one word, wave, names the plan's group, the workflow that builds it, the gate that measures
it and the perimeter that reviews it. In 1.1 those are different things.

| Way | What it is | What it costs |
|---|---|---|
| (a) New names | The measured unit is an **increment** (`I-NNN`); the gate is `vsdd gate increment`; the perimeter and its closure are `increment`; the review method is `review-increment`. The workflows are `/vsdd-factory:deliver` (one batch) and `/vsdd-factory:increment` (measure what landed). `/vsdd-factory:wave` is retired and answers with the new commands. | A wide rename, mechanical: the gate's name in its tables and schema, the perimeter's row, the method, the judges' perimeter names. A place keyed by the old name that is missed is a wall that stops applying (risk R15); the lints that hold those names catch a miss. |
| (b) Keep `wave` for what is measured | The gate, the perimeter, the method, the closure and the measuring workflow keep the name wave; only `deliver` is new. A wave is then what landed between two measures. | `/vsdd-factory:wave` would measure where in 1.0 it builds: an old command that does something else. The plan's view cannot also be called waves (OD-1 (c)). Least code change; 1.0's closed wave closures are read with no alias. |
| (c) Other words | The owner's own word for the measured unit and its command. | As (a). |

**Recommendation: (a).** A name that says what the thing is, and an old command that says it is
retired, cost a rename once; a command that keeps its name and changes what it does costs every
person who learned 1.0.

**If ruled otherwise.** (b): 4.5's renames are dropped; ids stay `W-NN`, given at the cut; OD-1 (c)
follows.

---

## OD-4. A cycle that 1.0 planned and that is still open when 1.1 is installed

Its plan passed 1.0's review, which let two stories that write the same module sit in different
waves with no dependency between them: in 1.0 the earlier wave closes first.

| Way | What it is | What it costs |
|---|---|---|
| (a) It keeps its wave order | The stored waves are read as order: a story starts when the earlier waves' stories are delivered, descoped or waiting on a person, and measured. The cycle goes on as 1.0 would have built it, with 1.1's commands. A plan run schedules it again under 1.1's rule, and from then on it rolls. | No gain for that cycle until a person runs the plan once. One more source of predecessors in one function. |
| (b) It rolls at once | Only its declared dependencies order it. | Stories its review allowed to rely on wave order may start together. Weaker than what the plan was reviewed for. |
| (c) It stops until planned again | No story is admitted until the plan is scheduled under 1.1. | Every open cycle stops at the upgrade until a person acts. The simplest to explain. |

**Recommendation: (a).** No record is rewritten, nothing stops, nothing is weaker, and one plan run
buys the speed.

**If ruled otherwise.** (b): 2.3's third source and 9.2 go. (c): `schedule_stands` is unmet for a
legacy plan, and the route names `plan`.

---

## OD-5. Does the wave-by-wave way stay selectable for a new plan?

| Way | What it is | What it costs |
|---|---|---|
| (a) No | One delivery mode. Wave order exists only for a plan 1.0 scheduled (OD-4). | A project that wants the old pace has no switch. |
| (b) A configuration key | A new plan may ask for wave order; it is the legacy rule applied to the view. | Two modes: every proof, every wall's test and every page is owed twice, and for those projects the view becomes a rule again. |

**Recommendation: (a).** The owner's words are "rolling, not wave by wave".

---

## OD-6. A story whose dependency is descoped

A descoped story is never delivered. In 1.0 the two paths disagree: a wave run builds the dependent
anyway, because it asks no dependency; the standalone story survey refuses the dependent for ever
and tells nobody.

| Way | What it is | What it costs |
|---|---|---|
| (a) Stalled, named, and put to a person | The dependent has the state `stalled`; the status and the frontier name it with the decision that descoped its dependency; the plan gate fails (`P-GRAPH:descoped`) until the dependency is removed or replaced; the tool opens the dependent's own decision, which a person rejects (the dependent is descoped too) or answers by having the plan amended. | A person acts once for each stalled story, or amends the plan once. Stricter than 1.0's wave path. |
| (b) A descope counts as met | What 1.0's wave path does. | The dependent is built without what it said it needs, and nobody is told. |
| (c) The dependents are descoped with it | One rejection removes the story and everything that depends on it. | A person's one decision removes stories they did not look at. |

**Recommendation: (a).** It is the only way in which nothing is built on a missing piece, nothing is
dropped unseen, and nothing waits without a name.

---

## OD-7. Stories that write the same module

In 1.0 the methods tell the story-writer to declare an order between two stories that write one
module "unless their dependencies already place them in different waves", and the plan review
counts such pairs wave by wave. So two such stories in different waves are never in flight together,
whatever the plan declares. No design that starts a story before an earlier wave has closed can keep
that by accident.

| Way | What it is | What it costs |
|---|---|---|
| (a) Declared order only | The exemption leaves the methods: every two stories that write one module declare `depends_on`. The plan review counts every pair with no dependency path between them. | No new key. The guard rests on the review alone. Plans become more serial than they need be: the second story waits for the first in particular, even when the first is blocked on a person. |
| (b) Stories name their modules | A story's frontmatter names the modules it writes (`modules`, by the module map's names). The tool never has two stories that name a common module in flight together; whichever is ready first goes. The rule is applied when a batch is chosen (also against the stories already chosen for that batch) and again, under the lock table's file lock, when the stories are taken, so it holds inside one batch and between two surveys that ask at once. The plan gate checks the names; the plan review blocks a story that writes a module it does not name. | One frontmatter key, one plan gate row, one clause of the frontier, a tie-break between clones, the method texts. A module a story writes and does not name is not guarded by the tool; the review, the delivery's conflict path and the integration measure catch it. |
| (c) (b), and the gate checks it | As (b); and the integration measure fails a story that touched a module it did not name. | A new row in the gate's check table. The strongest. It can follow later. |

**Recommendation: (b).** It is the one way in which the tool, and not only a reviewer, keeps two
writers of one module apart, as the wave partition did in 1.0; and it costs less throughput than
(a), because neither story has to wait for the other in particular. (c) is worth adding if the
rolling proof or the first builds show clashes on modules that were not named.

**If ruled otherwise.** (a): the frontier's row 11, the module clause of the batch's choice and of
the take, the lock entry's `modules`, the key, `P-MODULES` and 6.2's last bullet go;
4.15's method texts say "declare an order" in place of "name the modules".

---

## OD-8. Team use: when a story's records are pushed

In 1.0 nothing is pushed in the middle of a run: a run's checkpoint is the boundary, "a push inside
a run would publish half-written work". Under rolling a batch ends when its slowest story ends.

| Way | What it is | What it costs |
|---|---|---|
| (a) At the story's own end | When a story's child has returned, its records are pushed: its closure, its decisions, its claim's removal if it is delivered, its hand-off if it is not. Nothing of another story travels. | The boundary of one team rule (T-HANDOFF) moves from the run to the story. One short sync a story's end, which shares the clone's sync lock with the surveys. |
| (b) At the batch's checkpoint, as in 1.0 | The story's own end still writes locally and frees the story in the clone; the push waits for the batch. | A story in another clone that depends on a delivered story waits for the end of the slowest story of the batch that delivered it. Across clones, part of the gain is lost. |

**Recommendation: (a).** The reason of the rule is kept: the story's work in that run is over, so
nothing half-written is published.

---

## OD-9. A story that depends on unmeasured work, begun before that work proves red

What 1.0 does, said exactly (the first draft of this entry said "1.0 has the same exposure inside a
wave", which is wrong for the common case). With team use off, 1.0 cuts every planned story of a
wave from the head the wave before converged at: no story starts from an unmeasured story. Only
with team use on is a later part of a wave cut from a head that holds its own wave's earlier
deliveries.

What 1.1 does. A story whose dependencies are all measured is cut from the last head that passed
and converged, as in 1.0. A story that depends on a story which has landed and is not yet measured
may start at once, from that story's merge: that is the gain. If the unmeasured work then proves
red, the dependent runs the whole suite at its own green gate on a base that holds the failure;
the failure is in its base's report, so it is counted as new, and the story fails on a failure
that is not its own. This exposure is new in 1.1. It is limited to stories that depend on
unmeasured work and were begun before the measure failed (once it is red, such stories are held),
and their number is below `limits.unmeasured_stories`.

| Way | What it is | What it costs |
|---|---|---|
| (a) The stuck rule, as 1.0 has it | The story fails its gate, is tried once more by a later batch, and then opens its own decision. The decision's packet names the red increment and its fix story. A person decides. | A person's attention for each such story. Their number is bounded by the dependents of unmeasured work admitted in the length of one measure. |
| (b) A tool remedy | When the increment is green again, the tool brings the target into the story's branch (as the delivery does on a conflict), and the story's gates and a scoped review run again. | It changes what happens to a story between its stages, which the owner's list says stay as in 1.0. A design of its own. |
| (c) No early start | A story that depends on unmeasured work waits until that work is covered. | No new exposure at all. The critical path is then the chain **plus one measure a link**: most of the gain the owner asked for is given back. |

**Recommendation: (a) for 1.1.** The rolling proof and the first builds measure how often it
happens; (b) is decided on that figure, for a later release. (c) is the way that is exactly 1.0's
strength on this point, and it is named so that the owner can choose it knowingly: under it
`DESIGN.md` 2.5's second row becomes "held until covered".

---

## OD-10. The release gate's hidden-scenario sample

Not a question of rolling, but 1.1 rewrites the function the release gate calls, so it has to say
what the call becomes. Two readers, the gates map's and the planner, read the same three functions
and conclude that in 1.0 as built the release gate draws no scenario at all, while
`rewrite/spec/workflows/verify.md` says every passed round of the release gate "evaluates the whole
rotation sample again". This is inferred from reading and was not run.

| Way | What it is | What it costs |
|---|---|---|
| (a) The release evaluates every scenario due at its head | What the page says. | Evaluator agents at each passed round of the release gate; a behaviour 1.0 as built may not have. |
| (b) The release evaluates none | What 1.0 as built appears to do; the page is corrected. | The release perimeter has no hidden-scenario look of its own. Each scenario is still evaluated once, at its increment. |

**Recommendation: (a)**, after one test that shows what 1.0 does (the test changes nothing in 1.0).
Whatever is ruled, 1.1 does not lean on the release gate for any scenario. Each is evaluated in
the increment in which the last story that 1.0 would have evaluated it over lands (every story the
plan's view places in the scenario's wave or an earlier one that cites one of its contracts), and
a must-pass scenario again in every later increment whose stories cite its contracts
(`DESIGN.md` 3.3). The first draft made a scenario due as soon as each contract had one delivered
citer and never evaluated it again: with (b) ruled, later citers would have been evaluated by
nothing. Way (a) would add a second look; it is not what makes the first one complete.

---

## OD-11. The defaults of the new limits

| Limit | Default | Why |
|---|---|---|
| `limits.batch_agents` | 16 | The tool's cap on agents at once in a run. The owner's text says "batches of up to 16 tasks" and gives the reason, "the workflow tool's own cap on agents running at once". A story that runs two reviewers at once needs two of the sixteen, so the design counts agents: a batch holds sixteen ordinary stories, or eight of those. Counting tasks would queue calls at the cap; it would break nothing. |
| `limits.stories_in_flight` | 32 | Two full batches; enough to keep the four gate slots busy. |
| `limits.batch_runs` | 8 | So that single stories that become ready behind a long batch still start. |
| `limits.unmeasured_stories` | 24 | 1.0's bound: a wave's size. It counts the stories landed and not covered together with those in flight and those at the merge, so in a single project it is reached before `stories_in_flight`. |
| `limits.measure_after` | 4 | A measure is a whole perimeter; four landings a measure keeps it from being run for each story. |
| `limits.parallel_gates` | 4, unchanged | 1.0's. It is the number that bounds a clone's throughput under rolling. |

| Way | What it costs |
|---|---|
| (a) As designed | Up to 32 stories and 8 runs at once in a clone on the first day of 1.1. |
| (b) A cautious start: 16 stories in flight, 2 batches | Half the throughput; the same design. |
| (c) Raise `limits.parallel_gates` by default | More commands of the project at once on the person's machine; a number that depends on its cores. |

**Recommendation: (a)**, to be looked at again with the rolling proof's figures and the platform
probes of `DESIGN.md` 11.6, which may lower `batch_runs`. Two time keys come with the design and
are not limits: `state.launch_pending_seconds` (120) and `delivery.queue_poll_minutes` (5).

---

## OD-12. "refresh Ready on the project"

The owner's text: "The lead loops: land every task whose pull request is green and reviewed, refresh
Ready on the project, admit whatever just became ready, launch the next batch." In the context the
text was written in, "the project" may be a host's project board with a Ready column. The first
draft of the design read the phrase as the tool recomputing what is ready, and listed a board
mirror under "not a goal" without asking. That was a ruling on the owner's words.

| Way | What it is | What it costs |
|---|---|---|
| (a) "Ready" is the tool's frontier alone | What is ready is computed from the tool's records on every call (`vsdd status`, `vsdd frontier`, every survey). Nothing is written to a host's board. | A person who watches a host's board does not see readiness there. Nothing else. |
| (b) The frontier is also mirrored to a host's project board | After each status call the main session's `drive` skill moves the host's cards to match the frontier's `ready`, `in_flight` and `delivered` sets, through the host's own command-line tool in the person's session; never from shipped Python, which opens no network connection. The board is a view: the tool never reads it back and it holds nothing. | A new line of the skill and a new page; it needs a host with a project board and the person's own sign-in; a board that cannot be reached must not stop the loop; one more thing the proofs do not show. The mapping from stories to cards has to be designed (it is not in this design). |

**Recommendation: (a) for 1.1.** The frontier is the one home of "ready", and the tool's rule that
shipped Python opens no network connection stays whole. (b) can follow as a skill's addition
without touching the tool, if the owner wants the board.

**If ruled otherwise.** (b): `DESIGN.md` section 1's non-goal goes; 2.10 and 4.10 gain the skill's
mirror step; a page and a probe (the host's tool in a driving session) are added.

---

## OD-13. Three things a person meets that the owner did not ask for

Each follows from several batches being live at once. None is in the owner's text; each is named in
`DESIGN.md` 9.3.

| What | Why it is so | The other way |
|---|---|---|
| The bare `vsdd lock release`, typed when the session holds several live runs, releases only stale entries and asks for `--run`. In 1.0 it ends every run of the session. | With several batches the 1.0 behaviour would end work the person did not mean to end. | Keep 1.0's behaviour: one line ends every batch of the session. |
| A batch that died while its session lives on holds its stories until `vsdd lock release --run` is typed, or the session ends. The status marks it `suspect` and prints the line. | No program can be sure the batch is dead, and a story is never taken from a holder that may be live. A story or a measure started by name still resumes when the same command is typed again, as in 1.0. | A rule that takes such a batch over after a time without calls of its own: faster, and able to take a story from a live agent. |
| A story the host is still merging is asked again after `delivery.queue_poll_minutes`, not at once. When an integration measure has found its merge on the target, the wait is dropped and the next batch takes it. | Asking at once would launch batch after batch that only ask the host; once the merge is known to be there, one batch is enough. | Ask at once, as 1.0's wave does at its own pace. |

**Recommendation: as designed, all three.**

---

## Decided by the binding principles, said here so that the owner can overrule

These are not open in the design. Each follows from "never weaker than 1.0" or from the owner's
relayed words.

- **The integration measure is the whole perimeter every time**: the measured checks, the reviews at
  the measured commit, the hidden scenarios, convergence with the cap and the person's decision.
  The owner's text says "the integration check"; a measure of the commands alone would drop the
  review of how stories fit together and the hidden scenarios, which 1.0's wave gate has.
- **No claim expires between clones**, and no program decides that a clone is dead. Inside a clone a
  story is taken over only under 1.0's own staleness rule, and the takeover is recorded.
- **A red measure never stops a story that is already in flight.** It stops admissions.
- **The readiness chores are measured before any other story starts.** 1.0 gives each chore a wave
  of its own, whose gate passes before the next wave opens; 1.1 says it as a rule (the implied edge
  is met when the chore is covered). A chore a person descoped holds nothing back, as in 1.0.
- **A story's merge is never measured as a hand commit.** While a merge stands on the target
  without its record, the measure waits and names the story, in one clone as on a team; 1.0's wave
  gate waits for such a member. A story a person descoped is out of the build, as in 1.0: the
  measure does not wait for it, and its merge, should one stand on the target, is a hand commit
  (`DESIGN.md` 3.1).
- **A story whose delivery has reached the host, a person or the target is taken again in every
  state.** No hold of the measure (red, held, the bound) and no module hold stands before the run
  that finishes its delivery, and it stays in the bound's count meanwhile. 1.0's next wave run
  admits such a member with no hold; without this a measure that waits for the merge's record
  would wait for a batch that the measure's own holds refuse.
- **A hidden scenario is evaluated only when every story 1.0 evaluates it over has landed.**
- **Team use keeps 1.0's conditions** (pull-request mode, CI required, no hub). Several sessions in
  one clone need no team use.
- **The story's playbook is untouched**: `story.js` is byte for byte 1.0's.
- **The loop lives in the main session**, in the `drive` skill, because a workflow nests one level.
