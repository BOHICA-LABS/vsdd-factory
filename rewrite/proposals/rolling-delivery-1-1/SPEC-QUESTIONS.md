# Rolling story delivery (release 1.1): the questions the specification met

Beside `DESIGN.md`, `OPEN-DECISIONS.md` and `SPEC-DELTA.md`. The specification writer does not
redesign. Where the design is silent, or says two things, the question is written here with the
reading the specification chose; the place is marked `[SQ-n]` in `SPEC-DELTA.md`. Each entry says
whether the design is **silent** or **says two things**, what was chosen and why, and what the other
reading would change. None of these changes 1.0. "D 2.4" is a section of `DESIGN.md`.

These are for the designer and the lead. The thirteen decisions that are the owner's are in
`OPEN-DECISIONS.md` and are not repeated here.

| # | Question | Kind | The reading chosen |
|---|---|---|---|
| SQ-1 | The decision's number | silent | D43 |
| SQ-2 | The build packages | silent | RD1 to RD9 (revision 1) |
| SQ-3 | Refusals and answers the design gives no words for | silent | worded here, in the form of 1.0's texts |
| SQ-4 | In place, or a closing section on each page | says two things | a false sentence is replaced where it stands |
| SQ-5 | Who may call `vsdd frontier` | silent | any caller, as the read-only status |
| SQ-6 | What `limits.stories_in_flight` counts and refuses | silent | it counts every story a live run of the clone holds; it never refuses a fix story |
| SQ-7 | `stories_per_run` for the frames other than `deliver` | silent | `limits.stories_per_wave_run` (24) for the exclusive frames, as in 1.0; the number of units answered for `increment` (revision 1; the body below is corrected in revision 2) |
| SQ-8 | Where the cut stands in the `increment` survey | says two things | after `begin`, never in the request step; before the stop for a merge without its record (revision 2) |
| SQ-9 | `pending` in the increment gate's answer | says two things | at first `[]` except on the T-CUT path, with one stop in the script; since revision 1 the stories of a merge without its record in every mode, waited for up to `limits.gate_minutes` (the body below is the first reading; revisions 1 to 3) |
| SQ-10 | T-CUT: a row of its own, and its side in the survey | silent | a row beside T-ROLL; in the survey at first an unmet precondition with no run; since revisions 1 and 2 a `pending` answer, exit 0, after the cut, and since revision 3 for at most `limits.gate_minutes` (the body below is the first reading) |
| SQ-11 | The finding keys and the owner of `P-MODULES` | silent | `P-MODULES:unknown`, `P-MODULES:none`, owner `story-writer` |
| SQ-12 | The order of the route's rows; the plan row; a plan run on a closed plan | says two things, and silent | the amend row keeps its 1.0 place; the plan row gains the stale-schedule clause |
| SQ-13 | A busy `sync.lock` at a story's own end | silent | `pushed: false`, exit 0; the batch's checkpoint pushes |
| SQ-14 | `held_module` and the admission | says two things | the frontier and the batch hold it; the admission does not ask it |
| SQ-15 | The word a `deliver` run ends on; a batch that took nothing | silent | `blocked` over `needs_human`; a survey that took nothing keeps no live run, is no idle run, and its launch is an empty launch (revisions 1 and 2) |
| SQ-16 | The id of an increment at a hub | says two things | numbers are per cycle across members |
| SQ-17 | The six counts of the frontier | silent | `held` is the three held states; `unplanned` is counted in none |
| SQ-18 | The `wait` sentence | says two things | the form of D 10.2 |
| SQ-19 | `evidence.wave_demo` | silent | the key keeps its name |
| SQ-20 | Shapes the design names and does not give | silent | given in part 7 |
| SQ-21 | The name of the story's closing step | silent | `story-close` |
| SQ-22 | The briefing's driver line and its limit | silent | worded here; the limit unchanged |
| SQ-23 | The ids of the checks of `tables/rolling-checks.toml` | silent | `R-READY` to `R-UPGRADE`, twenty-seven rows (revision 2 adds R-MERGE) |
| SQ-24 | What happens to the retired pages | silent | two pages and a schema leave; `workflow:wave` stays as the stub's page |
| SQ-25 | The exit status of each case of `vsdd gate increment` | silent | 2 for a wrong id or a retired option, 1 for a closed increment or a run that does not hold the scope |
| SQ-26 | The loader's words for a limit out of bounds | silent | worded here for the one rule a schema cannot say |
| SQ-27 | The `increment` survey when another clone holds the `cycle` claim | silent | exit 0, `state: "elsewhere"`, no run |
| SQ-28 | What `progress` is for a rolling run | silent | the run record's `progressed` (revision 1) |
| SQ-29 | The route when everything left is in flight in other clones | silent | a `human` line naming each holder, as 1.0's T-WAVE |
| SQ-30 | Who enforces `limits.batch_runs` | silent | the survey as well as the route |

---


## Revision 1 (2026-12-07): the readings the reviews of round 1 settled

The design was revised after three reviews (`reviews/`, `REVIEW-RESPONSES.md`). These questions are
no longer open readings; where the text below still gives the first reading, this section wins.

| # | Settled as | Where |
|---|---|---|
| SQ-2 | Nine packages, RD1 to RD9: RD9 is the switch, the retirement and the upgrade | delta 10.2; build plan section 6 |
| SQ-7 | The exclusive frames keep `limits.stories_per_wave_run` (24) for what they start at once, as 1.0 hands it out; `deliver` and `increment` are sized by the units the survey answers | design 4.14; delta 6.1 |
| SQ-9, SQ-10 | A merge without its record is `pending` in every mode, with team use on or off: at the `increment` survey (exit 0; revision 1 had the survey stop before it cut, and revision 2 put the cut first: SQ-8 in the next table) and at the gate. It is no row of `increment_due`. The run waits and asks again; it ends `partial` only after `limits.gate_minutes` (at the survey too, since revision 3) | design 3.1; delta 3.3, 3.5, 3.9, 6.5, 6.7 (R-RECORD) |
| SQ-14 | The admission does not ask `held_module`, because the take has decided it under the file lock against every live story entry, and the batch's choice against the stories chosen before | design 2.7, 2.8; delta 3.2, 4.14, 6.7 (R-MODULE) |
| SQ-15 | A survey that took nothing keeps no run: it ends the run it began and answers as an unmet `story_takeable`. It is not a run without progress. A run that did upkeep alone ends `done` with `progress: true` | design 2.8; delta 3.4 |
| SQ-22 | The briefing's lines are read from records alone; the unit that builds them measures the time against the hook's ceiling | design 4.11; delta 8.2 |
| SQ-23 | Twenty-six checks, R-READY to R-UPGRADE | delta 6.7 |
| SQ-28 | `progress` of a rolling run is the run record's `progressed` (a stored step, a story's own end that changed a record, upkeep that changed a record, a recorded round, a closed increment), or true when the checkpoint's own assessment changed a record. "As 1.0's checkpoint computes it" would have answered false for every batch | design 2.8, 4.8; delta 3.4, 7.5 |
| SQ-29 | `wait` is answered only while a rolling run of this clone is live or a launch is pending; with nothing here and stories held by other clones the answer is the person's line. A driving session with nothing to take does not spin: `wait` carries `vsdd status --json --wait 100`, which returns when something can be launched | design 2.10; delta 4.3 |
| SQ-30 | `limits.batch_runs` is checked when a `deliver` run is opened, under the lock table's file lock; the route counts live runs and pending launches | design 4.6; delta 6.1, 6.7 (R-MODES) |

## Revision 2 (2026-12-08): the readings the confirmation of revision 1 settled

The design was revised again after `reviews/confirm-1.md`. Where the text below still gives an
earlier reading, this section and the one above win.

| # | Settled as | Where |
|---|---|---|
| SQ-7 | As revision 1 ruled, now said in every page: the exclusive frames (`verify`, `feature`, `maintain`, `multi`) are handed `limits.stories_per_wave_run` (24) as `stories_per_run`; `deliver` and `increment` are sized by the units their survey answers. The sentence of the delta's `topics/prelude-run-stories.md` that still said `limits.batch_agents` is corrected, and so is the body of SQ-7 below | design 4.14; delta 5.4, 6.1 |
| SQ-8 | The cut comes before the stop for a merge without its record: the increment must be open for its closure to list the stories found (`unrecorded`). An open increment with no round is `gating` | design 3.1; delta 3.3, 3.5, 5.3 (`commands/survey.md`) |
| SQ-9, SQ-10 | The stories a survey or a round finds merged without their record are stored in the increment's closure (`unrecorded`). A story listed there, or at the merge by its own records, is `ready` in every integration state and at the bound, and stays in the unmeasured count: the next batch takes it and its delivery writes the record. The measure no longer waits for a batch its own holds refuse | design 2.4, 3.1, 3.7; delta 3.2, 3.3, 6.7 (R-MERGE, R-RECORD, R-BOUND) |
| SQ-6, SQ-14 | `limits.stories_in_flight` never refuses a fix story or a story at the merge. For a story the asking run holds, the admission asks neither `held_module` nor the bound: the take decided both under the file lock, where the unmeasured count is now read whole | design 2.4, 2.7; delta 3.2, 4.14, 5.3, 6.7 (R-ASKER) |
| SQ-15 | A launch whose survey took nothing is an empty launch: three in a row, with no launch between that took a story, are the driver's stop | design 2.8, 2.10; delta 3.1, 4.3, 6.7 (R-DRIVER) |
| SQ-23 | Twenty-seven checks, R-READY to R-UPGRADE: R-MERGE is new | delta 6.7 |
| (new) | `increments.due` takes the asker, as the frontier does: the calling clerk's own `increment` run does not make the measure "not due" for its second call | design 3.1; delta 3.3, 4.2, 6.7 (R-ASKER) |
| (new) | The verdict schema's `perimeter` is a closed list and gains `increment` by name; "every schema is open" covers fields, not values | design 4.5, 4.13, 4.17; delta 6.6, 7.8 |

## Revision 3 (2026-12-08): the readings the confirmation of revision 2 settled

The design was revised a third time after `reviews/confirm-2.md`. Where the text below still
gives an earlier reading, this section and the two above win. The bodies of SQ-9, SQ-10, SQ-14
and SQ-15 are now marked as superseded where they stand, as the body of SQ-7 was in revision 2.

| # | Settled as | Where |
|---|---|---|
| SQ-9, SQ-10 | The survey's `pending` for a merge without its record has the gate's bound. The gate's wait is counted by the script; the survey's is counted by the tool, because a clerk repeats a `pending` survey with no bound of its own: once `limits.gate_minutes` have passed since the run began the survey answers with its run, no unit and `config.frame.pending` still filled, and the script ends the run `partial` | design 3.1, 4.3, 4.10, 4.12; delta 3.3, 3.5, 3.7, 5.3, 6.7 (R-RECORD), 7.8, 8.3 (41, 54) |
| SQ-9, SQ-10 | The two tests for a merge without its record skip a descoped story: its merge, should one stand in the span, is a hand commit, as in 1.0 | design 3.1, 3.3; delta 3.3, 3.9, 4.4, 6.7 (R-RECORD) |
| SQ-14 | The body below numbers `held_module` as it was numbered before revision 1; it is row 11 of the frontier's table (`stalled` is row 8) | design 2.4; delta 3.2 |
| SQ-15 | The body's last sentence is withdrawn: a survey that took nothing keeps no run, so no run ends `done` with nothing taken, and such a launch is an empty launch, three of which in a row stop the driver | design 2.8, 2.10; delta 3.4, 6.7 (R-DRIVER) |

## SQ-1. The decision's number

D appendix A, item 14, says "a decision entry after D42". The last decision in the tree read is D42.
**Chosen:** D43, used in every `sources:` line and every closing reference. If another decision takes
the number before 1.1's pages are laid in, every "D43" in `SPEC-DELTA.md` moves with it; nothing else
does. The entry also says "as relayed on 2026-12-07": the relayed words are still to be confirmed by
the owner in the lead session, and the entry then carries the date of that word.

## SQ-2. The build packages

The registry asks a package of every command, record, rule, agent, skill, workflow, artifact and
config page (`S/README.md`, "Frontmatter"). The design names no package. **Chosen:** at first eight, RD1 to
RD8, cut along the design's own parts (D 4.1; 4.2 and 4.6; 3 and 4.5; 4.3, 4.4 and 4.8; 4.10; 4.11
and 4.15; 6; 11); since revision 1 nine, with RD9 for the switch from the wave path, its
retirement and the upgrade (D 9, 4.17). The order of work is RD1 to RD7, then RD9, then RD8: the
proofs depend on the retirement. The prefix `RD` is free in the tree read (`R0`
and `R1` exist; `CO1` and `CO2` show a two-letter prefix). The `depends` lists name only the 1.0
packages whose registry line the writer read (G5, G6a, G4b, S2a, S2b, S2c, S3, W2, W3, W5, B4a, B5,
B6, C1, C2, K1, M1 to M5, E3); the packages of the brownfield proof and of the hooks were not read
and are not named. Whoever plans the build confirms the cut and the lists.

## SQ-3. Refusals and answers the design gives no words for

The task asks every refusal word for word. D 10.2 gives eighteen lines; D 4.10 and 8.3 give two more.
For the cases below the design gives the case and the exit status and not the words. **Chosen:** the
words in part 8.3 of `SPEC-DELTA.md` marked "S", each modelled on the 1.0 text nearest to it:

- the four retired commands (D 4.12: "Each answers exit 2 with the new command's name");
- `--settle` and `--wave` on `vsdd gate increment`; `--subject` on the two surveys;
- `story_takeable` at a limit; a plan never scheduled; the sentences of `increment_due`;
- `not_holder` for a story ("run <id> does not hold story <id>; run the survey again", after 1.0's
  "run R holds no lock; run the survey again");
- the cases of `vsdd gate increment` ("the increment <I> is not open (the open increment is <X>)",
  after 1.0's "the wave <W> is not open (the open wave is <X>)"; "a measure or a started product
  holds .worktrees/_increment; run the same command again", after 1.0's "a delivery holds
  .worktrees/_integration; run the same command again");
- the thousandth increment ("the cycle holds 999 increments; split the cycle", after 1.0's "the plan
  layers into more than 99 waves; split it"; D 3.1 gives only "split the cycle");
- the bare `vsdd lock release` with several live runs; `vsdd status --increment` with no such id;
- the scripts' summaries for an increment (1.0's wave sentences with the unit renamed).

The designer or the lead may reword any of them; the build then uses the reworded text, and the
tests hold whatever the page says.

## SQ-4. In place, or a closing section on each page

**The design says two things.** D appendix A, item 14, asks for "a closing section on each page of
the map's lists 1.11 and 1.12", the form 1.0 used for D31 and D33. The task asks, for every page that
changes, "each sentence or table row that goes (quoted exactly), and the text that stands in its
place". D31 and D33 added to the pages; D43 makes sentences of the pages false, and a page that says
"every earlier wave is closed" in its body and the opposite in a closing section breaks the first
rule of `S/README.md` (one fact, one place) and its sixth (no history here). **Chosen:** a sentence
that becomes false is replaced where it stands. The existing closing sections ("Team use (decision
D33; …)") are edited in place where they name a wave. No page gains a section titled for D43; the
capability's own account is `topics/rolling-delivery.md`. If the closing-section form is wanted
after all, every STANDS text of parts 4 and 5 moves under a heading "## Rolling delivery (decision
D43; release 1.1)" on its page and the page's body keeps 1.0's sentence with a pointer to it.

## SQ-5. Who may call `vsdd frontier`

D 4.12 lists it under "A person types" and calls it read-only. **Chosen:** any caller, subject to its
wall, as the read-only form of `vsdd status`: it prints no file content and nothing of the holdout
class. If it is to be a person's and the main session's alone, one sentence of
`commands/frontier.md` changes and the callers table gains a row.

## SQ-6. What `limits.stories_in_flight` counts and refuses

D 4.14: "The most stories a clone holds in flight, over all its runs." D 2.4 calls a story another
clone holds `in_flight` too, and D 3.6 has the tool take a fix story's lock entry and admit it with
no limit named. **Chosen:** the limit counts the stories a live run of this clone holds (a batch's,
a standalone story's, an increment's fix stories, an exclusive run's); it does not count other
clones'; it stops a batch from taking more and stops the route from naming `deliver`; it never
refuses a fix story of an increment or a story an exclusive run admits. Otherwise a full clone could
not fix a red increment.

## SQ-7. `stories_per_run` for the frames other than `deliver`

D 4.14: `limits.stories_per_wave_run` "no longer sizes a batch". D 2.8 and 4.7 set
`limits.stories_per_run` to the number of units for a `deliver` run. The design does not say what the
prelude's `stories_per_run` is for `increment` (its fix rounds), `verify`, `feature`, `maintain` and
`multi`, which in 1.0 receive 24. **Chosen (as ruled in revision 1 and corrected here in revision
2):** the exclusive frames `verify`, `feature`, `maintain` and `multi` keep 1.0's value: the survey
hands them `limits.stories_per_wave_run` (24) as `stories_per_run`, which is what 1.0's
`prelude_limits` hands out; an `increment` run's fix round is sized, like a `deliver` batch, by the
units its survey answers, which `limits.batch_agents` bounds by width. The design says so in 4.14
since its first revision. The reading first chosen here, `limits.batch_agents` (16) for every
other frame, is withdrawn: it would have changed what an exclusive run starts at once, which the
design does not ask for.

## SQ-8. Where the cut stands in the `increment` survey

**The design says two things.** D 4.3 puts it in the frame's `survey_request` ("the open increment,
else the cut"). The frame machine runs `request` before `preconditions` and before `begin` (map
survey-and-admission 1.4), and D 3.1 rests the cut's atomicity on the run holding the target's
increment scope and, on a team, the `cycle` claim; 1.0's rule is that an unmet precondition writes
nothing. **Chosen:** the request step only names the open increment, or that none is open; the cut
is a row after `begin`, when the run holds the scope and the claim. An unmet precondition therefore
writes no closure and allocates no id.

## SQ-9. `pending` in the increment gate's answer

**Superseded (marked in revision 3).** What follows is the first reading, kept as the record of
the question. What stands is in the revision tables above: `pending` holds the stories of a
merge without its record in every delivery mode, with team use on or off; the script does not
end the run at once but asks again until `limits.gate_minutes` have passed, and only then ends
it `partial`; the gate stores the stories in the increment's `unrecorded`.

**The design says two things.** D 4.5 and 4.13: "the answer's `pending` is always `[]`". D 6.3: on a
team "the cut and each round answer `pending`, name the story and its holder, and measure nothing"
(T-CUT). D 4.10: `increment.js` has "no `pending` stop". **Chosen:** the key stays in the shape; it is
`[]` in a single clone and with team use off; with team use on it holds the stories of T-CUT alone,
their holders in `metrics.elsewhere`, on 1.0's pending path (`ok: true`, `passed: false`, no job, no
record, no round, exit 0). The script keeps one stop that reads a non-empty `pending` and ends the
run `partial` ("A merge without its record: <ids>."); "no `pending` stop" is read as "no stop for a
story that is not delivered". Without that stop a T-CUT answer would reach the script as a gate that
did not pass with no finding, and the run would end `failed`.

## SQ-10. T-CUT: a row of its own, and its side in the survey

**Superseded in its second half (marked in revision 3).** The two rows stand as chosen. The
survey's side does not: what follows made T-CUT an unmet precondition (exit 1, no run), so that
the survey cut no increment. What stands is in the revision tables above: a merge without its
record is no row of `increment_due`; the survey cuts the increment first, stores the stories in
`unrecorded` and answers `pending` with exit 0, in every mode; the same launch gets the same
run back; and the wait ends when `limits.gate_minutes` have passed since the run began, so the
clerk does not ask for as long as another clone stays away.

D 6.3 names the rule "(T-CUT)"; D 6.5 defines one row, T-ROLL, whose `runs` cell ends "a merge
without its record makes the measure `pending`". **Chosen:** two rows in
`tables/team-delivery-more-checks.toml`, T-ROLL as D 6.5 has it and T-CUT with its own `form`,
`reads`, `refuses` and `unmeasured`. For the cut: D 6.3 says the cut "answers `pending`"; 1.0's
principle is "Nothing waits inside a run; the next run looks again", and a survey that answered
`state: "pending"` would have its clerk ask again for as long as another clone stays away. **Chosen:**
at the survey T-CUT is a case of the unmet precondition `increment_due` (exit 1, no run), with the
story and its holder named; in a round it is the gate's answer of SQ-9.

## SQ-11. The finding keys and the owner of `P-MODULES`

D 4.1 gives the row's two rules and no key. **Chosen:** `P-MODULES:unknown` (a name that is no module
of the module map, where a map exists) and `P-MODULES:none` (a plan member of kind `feature`, `port`
or `facade` that names no module), owner `story-writer`, as `P-GRAPH:descoped` has (D 4.1).

## SQ-12. The order of the route's rows; the plan row; a plan run on a closed plan

**The design says two things about order.** D 2.10 lists the amendment row sixth, after `wait`. In
`tables/routes.toml` it stands eleventh, above the row "a change request is in flight, its feature
unit is not closed" (line 105), which answers a plain `feature`. Moved below that row, an open
amendment request could be answered by it first. **Chosen:** the amendment row keeps its place in the
table with the condition D 7.5 gives ("an amendment request is open, no rolling run is live and no
story is ready", and no measure is due); the condition makes the two orders give the same answer.

**Silent:** D 8.9 says an edited plan gives "`wait`, then `plan`", and D 9.2 has a person run
`/vsdd-factory:plan` on a legacy plan, but the route's plan row (line 135) matches only a plan unit
that is not closed, or an approved amendment. **Chosen:** the plan row gains "or the plan is closed
and its schedule is stale". The precondition row of `plan` (lines 19 to 21 of
`tables/preconditions.toml`) asks nothing of the plan unit, so a plan run typed on a closed plan
passes it as the table stands; D appendix B asks that this be confirmed in the frame's code, which
the specification writer did not read.

## SQ-13. A busy `sync.lock` at a story's own end

D 6.4 and R11 say a busy lock at a survey is `pending` and the clerk asks again. For the sync inside
`vsdd story checkpoint` the design gives the key `pushed` and no rule. **Chosen:** the story is
settled and released locally whatever the sync does; a busy `sync.lock` answers `pushed: false` with
exit 0, and the batch's checkpoint pushes what is left. A story's own end therefore never blocks on
another survey's take.

## SQ-14. `held_module` and the admission

**Superseded in its numbering and its reason (marked in revision 3).** What follows is the first
reading, written when `held_module` was the tenth row of D 2.4. It is row 11 now (`stalled` is
row 8, `held_integration` row 10), and "row 10" below means `held_module`. The reading itself
stands, with the reason the revisions give: the admission does not ask `held_module` of a story
the asking run holds, because the take has decided the module rule under the lock table's file
lock against every live story entry, and the batch's choice against the stories chosen before
it (D 2.7, 2.8; the revision tables above).

**The design says two things.** D 2.4, row 10: a story that names a module a story in flight names is
`held_module`. D 2.7, step 5, lists the states that make the admission answer `not_ready`:
`blocked`, `held_request`, `stalled`, `held_integration` — not `held_module`. D 3.6 has the measuring
run take a fix story's lock entry and admit it "at once". **Chosen:** as written. Row 10 keeps a
story out of a batch (`frontier.batch` takes `ready` stories only) and out of a standalone `story`
run (its row reads the state); the admission itself does not ask it, so a fix story admitted by the
run that raised it is never held by a module. A fix story that was given back and is taken by a
later batch is held by row 10 like any story. If step 5 is meant to include `held_module`, a red
increment's fix can wait for the length of an unrelated story.

## SQ-15. The word a `deliver` run ends on; a batch that took nothing

**Superseded in its last sentence (marked in revision 3).** The order of the five words stands.
The last sentence below does not: a survey that took nothing keeps no run (it ends the run it
began, `ended_by: "nothing_taken"`, and answers as an unmet `story_takeable`), so no run ends
`done` with `progress: false` for having taken nothing, and such a run is no run without
progress. Its launch is an empty launch, and three empty launches in a row stop the driver; two
runs in a row that ended without progress stop it by the other count (D 2.8, 2.10; the revision
tables above).

D 4.12 gives the five words and one case each; D 4.3 gives the close ("every story of the run is
delivered or descoped"). **Chosen**, in this order: `failed` with `--outcome failed`; `done` when
every story of the run is delivered or descoped; `blocked` when a decision of a story other than a
merge opened in the run; `needs_human` when only merge decisions opened; else `partial`. A run whose
batch is empty because another run took every ready story between its precondition check and its
take ends `done` with `progress: false` and the summary "Nothing was left to take."; two such in a
row stop the driver by its own rule.

## SQ-16. The id of an increment at a hub

**The design says two things.** D 3.1: the id is "per cycle", "the next number above the cycle's
highest increment closure", and atomic "because one `increment` run at a time holds the target's
increment scope". At a hub two members' `increment` runs hold two scopes and can cut at once.
**Chosen:** numbers are per cycle across members (`I-003.api`, `I-004.web`), chosen and written under
`flush.lock` in one step, which is what makes two members' cuts atomic; the scope makes it atomic
for one member alone. Numbering per member (`I-001.api`, `I-001.web`) is the other reading; it
changes one sentence of `topics/increments.md` and nothing else.

## SQ-17. The six counts of the frontier

D 4.12 gives `counts: {ready, in_flight, waiting, blocked, held, stalled}`; D 2.4 has eleven states.
**Chosen:** `held` is `held_request`, `held_integration` and `held_module` together; a story that is
`unplanned` is listed and counted in none; `delivered` and `descoped` are not listed.

## SQ-18. The `wait` sentence

**The design says two things.** D 4.4: "<n> batches are running; <m> stories in flight; nothing more
can be taken now". D 10.2: "2 batches and 1 measure are running; 9 stories are in flight; nothing
more can be taken now." **Chosen:** the second, with the measure left out when no `increment` run is
live and the singular forms written out.

## SQ-19. `evidence.wave_demo`

The design does not name the key. `schemas/config.schema.json` (line 83) sets
`additionalProperties: false` for `evidence`, so a renamed key would refuse a project's existing
`factory.toml`. **Chosen:** the key keeps its name and its meaning reads "a demo at the increment
gate".

## SQ-20. Shapes the design names and does not give

D 4.3 and 4.13 name `config.frame = {repo, batch, took_over, elsewhere, waiting}`; D 4.11 names
`runs` and the key `--increment I` adds. **Chosen:** `batch` is the story ids; `took_over` is
`[{story, run, session, seen}]`; `elsewhere` is `[{story, holder}]`; `waiting` is at most sixteen
`{id, state, why}` with a counter `waiting_more`; a `runs` entry is `{run, workflow, launch, stories,
started, session, seen, own, suspect}` (D 4.11's list); the key `increment` is `{id, state, base,
head, rounds, members, fix_stories}`; the gate's `metrics.span` is `{base, head, landed}`. Past sixty
increments the status keeps the newest (D 4.13 says "Up to 60").

## SQ-21. The name of the story's closing step

D 2.8: "the batch script runs one clerk for that story". **Chosen:** the step `story-close`, its
subject the story id. The when-step lint harvests step names from the scripts, so the name is fixed
when the script is.

## SQ-22. The briefing's driver line and its limit

D 2.10 gives the skill's behaviour and D 4.11 three sample lines; the briefing's driver line (1.0:
"When the running workflow returns, start the command in `next` …") is not reworded by the design.
**Chosen:** the line of part 8.2, the same with or without a live run. The limit stays 1,200
characters and 12 lines; the sample of part 8.2 holds eleven lines.

## SQ-23. The ids of the checks of `tables/rolling-checks.toml`

D appendix A, item 14, asks for "a check table"; D 6.5 gives T-ROLL alone. **Chosen:** at first
seventeen rows,
`R-READY`, `R-BASE`, `R-HOLD`, `R-TAKEOVER`, `R-MODES`, `R-LAUNCH`, `R-BATCH`, `R-MODULE`, `R-STALL`,
`R-END`, `R-SPAN`, `R-TREE`, `R-RED`, `R-BOUND`, `R-FIX`, `R-VERIFY`, `R-LEGACY`; revision 1 added
`R-ASKER`, `R-CHORE`, `R-PROGRESS`, `R-PENDING`, `R-DRIVER`, `R-RECORD`, `R-LENS`, `R-SCEN` and
`R-UPGRADE` (twenty-six), and revision 2 adds `R-MERGE` (twenty-seven, the count the delta's part
6.7 holds). Each is a rule the
design states, in the form of 1.0's check tables. The cut into rows and the names are the
specification's.

## SQ-24. What happens to the retired pages

D 4.5 renames the gate; D 4.10 keeps `wave.js` as a stub. The design does not say what the pages
become. **Chosen:** `commands/gate-wave.md` leaves and `commands/gate-increment.md` holds its text;
`topics/wave-script.md` leaves (a stub of a few lines needs no skeleton page);
`schemas/wave-gate-data.schema.json` is renamed; `workflows/wave.md` stays, rewritten for the stub,
because the roster holds a row for every shipped workflow; `topics/waves.md` stays, rewritten for
the view. Every link to a page that left is repointed in parts 4 and 5.

## SQ-25. The exit status of each case of `vsdd gate increment`

D 4.12: "Exit 0 for `passed` and for a job still running; 1 otherwise; 2 for what the caller
caused." **Chosen:** an id that is no `I-NNN` or names no increment of the cycle, and the retired
options, are the caller's (2); a closed increment, another open increment, a run that does not hold
the scope, a busy tree, a failed check are 1; the T-CUT path is 0, as 1.0's pending path was.

## SQ-26. The loader's words for a limit out of bounds

D 4.14 gives the bounds. The loader's refusal form was not read. **Chosen:** the schema carries the
ranges it can say; the one rule it cannot (`measure_after` at most `unmeasured_stories`) is the
loader's, worded "limits.measure_after is <n>: it must be at most limits.unmeasured_stories (<m>)".

## SQ-27. The `increment` survey when another clone holds the `cycle` claim

D 4.7: "an answer (`ok: true`, `state: "elsewhere"`, no unit), not a refusal". D 6.3: "its script
ends with no run kept". **Chosen:** exit 0, no `run_id` in the answer (the run opened at `begin` is
released before the answer), the holder in `elsewhere`; the script returns `partial` with a person's
`next` and runs no checkpoint.

## SQ-28. What `progress` is for a rolling run

The drive skill stops after two runs that ended without `progress: true`. The design keeps the rule
and does not say what makes a `deliver` or an `increment` run progress. **Chosen:** nothing is
restated: `progress` is the checkpoint's, computed as 1.0 computes it for a frame whose run admits
stories. The specification writer did not read that rule. If it reads "a stage entry was added", a
batch that only did upkeep (a descope, a closure closed) must count as progress, or two upkeep-only
batches stop the driver.

## SQ-29. The route when everything left is in flight in other clones

D 2.10, row 5, gives `wait` "when a rolling run is live and nothing more can be launched". On a team
a clone can have no run of its own live while every story left is held by other clones; no row of D
2.10 matches, and the skill's rule for `wait` with no run of its own would ask the status for ever.
**Chosen:** a `human` line that names each story with its holder, which is what 1.0's T-WAVE does
for "a run with nothing left but stories held elsewhere".

## SQ-30. Who enforces `limits.batch_runs`

D 2.10 has the route name `deliver` only while "fewer than `limits.batch_runs` batches are live". D
4.3's `story_takeable` and D 2.8's `frontier.batch` do not name the limit, so a ninth batch typed by
hand, or by a second session, would be admitted. **Chosen:** the survey's row asks it too and refuses
with "…; the limit of <n> batches is reached." A limit only the route read would bind the driver and
not a person.

---

## Not questions, but said so that nobody assumes more

- The specification was built from a search of `rewrite/spec` for the word "wave" and from the maps'
  lists. A page that depends on the rule without the word is not in it (`SPEC-DELTA.md`, part 11.4).
- Four pages gain text without having been read: `topics/resume.md`, `topics/hotfix-cycle.md`,
  `tables/decision-kinds.toml` and the wall and caller tables (parts 5.7, 6.4 and 6.6). Each is read
  whole by whoever lays the text in.
- The methods, agent files, skills and user pages are shipped files, not pages of `rewrite/spec`;
  their sentences are repeated from D 4.15 in part 5.8 and not specified further.
- No statement about 1.0's code in `SPEC-DELTA.md` is the specification writer's own: each is the
  design's or a map's.
