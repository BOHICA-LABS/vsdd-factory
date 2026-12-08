# Confirmation 1: revision 1 of the design of release 1.1 (rolling story delivery)

An independent confirmer. I wrote neither the documents nor the reviews. Everything below is about
release 1.1; nothing proposes a change to 1.0 before it ships. Where 1.0's pages or code would
change, the change is 1.1's.

`D` is `DESIGN.md`, `OD` is `OPEN-DECISIONS.md`, `S` is `SPEC-DELTA.md`, `B` is `BUILD-PLAN.md`,
`RR` is `REVIEW-RESPONSES.md`. `V/` is `next/plugins/vsdd-factory/py/vsdd/` in the 1.0 tree. A
reference `D 330` is a line of the document as it stands now.

## 0. What I read, what I did not, what I ran

**The tree.** `/Users/jmagady/dev2/vsdd-factory` at head `e5b327222`. `git diff --stat d2e67039256a
HEAD -- next rewrite/spec` prints nothing, so the code is the code the design and the reviews read.

**Read whole.** Both files of the owner's words as relayed. The three reviews of round 1. `RR`.
`OD`. `D` (all 2,232 lines). `B` (all 2,126 lines).

**`S`: read in part.** I did not read its 4,874 lines whole. Read: lines 1 to 1228 (parts 0 to 3.7),
1291 to 1505 (3.9, 3.10), 1623 to 1877 (4.2, 4.3), 2181 to 2340 (4.14), 2485 to 2523 (4.17), 2918
to 3042 and 3075 to 3094 (parts of 5.3 and 5.4), 3270 to 3285, 3560 to 3860 (6.5 to 7.1), 4104 to
4447 (8 and 9), 4471 to 4590 (10.2), 4854 to 4874 (12). For the rest: the lines that searches for
the changed rules gave (`asker`, `at the merge`, `merging`, `unmeasured`, `stories_per_run`,
`target head`, `RD8`, `RD9`, `OD-12`, `driver.json`, `contested`, `hotfix-cycle`, the stale phrases
part 0 of `S` names). `SPEC-QUESTIONS.md`: its summary table and SQ-7 only.

**Code read** (to check the claims the answers rest on): `V/state/locks.py` 88 to 330 (`lock_join`,
`run_begin`), 420 to 545 (`_take_over`, `_belongs`); `V/state/surveys/__init__.py` 36 to 50 and 405
to 416; `V/state/surveys/steps.py` 590 to 602; `V/state/surveys/story.py` 300 to 312;
`V/state/surveys/units.py` 21 to 51 and 88 to 113; `V/state/surveys/row_team_sync.py` (head);
`V/state/admission.py` 105 to 118 and the `unit_site` lines; `V/delivery/pr.py` 590 to 630 and the
trailer lines; `V/delivery/host.py::merge`; `V/delivery/local.py` (the `TRAILER` lines);
`V/config.py::prelude_limits`; `V/state/runs.py` (`RUN_CAP`); `next/workflow-lib/prelude.js`
4417 to 4430; `rewrite/spec/records/workflow-launch.md` 1 to 40. Searches: every Python file of `V/`
holding the string literal `wave` (27, the list of D 4.17 matches it exactly); every schema and
policy file naming `wave`.

**Ran.** Reads, searches, `wc`, `git log -1`, `git diff --stat`. No test, no product command, no
session. "I infer" marks what I concluded and did not see run.

## 1. Verdict

**Not confirmed.** Of round 1's 11 blockers all are closed in the documents. Of its 24 majors, 23
are closed and one is still open (buildable-migratable-provable-1-11: the delta still states the old
reading in one page). The revision itself brings one new blocker and three new majors: the merge
stop that answered three blockers waits for an adoption that the new unmeasured bound or the red
hold can refuse, which deadlocks the build (C1-1); the asker exception covers the frontier's row 3
but not its unmeasured bound (C1-2) nor the `increment` survey's `increment_due` (C1-3); and a set
of sentences that the revision changed in `D` still stand in their old form in `S` or `B` (C1-4).
Each fix is local; none changes the shape of the design.

## 2. Round 1's blockers

| Finding | Closed? | Why |
|---|---|---|
| against-the-code-1-1 (the asking run's own hold read as `in_flight`) | Closed | D 263 to 268 and row 3 (D 274), step 5 (D 435 to 444), D 4.3's deliver and story rows; S 456 to 460, row 3 (S 501), `story_takeable` (S 1685 to 1687), R-ASKER; B `rd-frontier` W8, `rd-batch` W10, break row "The asker ignored". Code: `SURVEY_STEPS` puts `preconditions` before `begin` (`surveys/__init__.py` 42 to 45), so the precondition is where the shadow fell, as the review said. What is not covered by this fix is C1-2 and C1-3 below. |
| against-the-code-1-2 (a batch never reports progress) | Closed | D 504 to 513, 4.8, 4.13 (`progressed`); S 872 to 878, R-PROGRESS; B `rd-batch` W11, `rd-story-end`. Code: the only writers of `progress` are `steps.py` 599 (the frame's closure closed) and `story.py` 308; the default is `False` (`__init__.py` 412). Confirmed. (Minor: S 3.10, `commands/story-checkpoint.md`, does not say that the command sets `progressed`; D 4.8 does.) |
| against-the-code-1-3 (a merge without its record measured as a hand commit) | Closed | D 730 to 752, 3.3 (hand commits), 3.8 row, 4.5 (`_pending`); S 649 to 667, 1336 to 1342, R-RECORD, T-CUT; B `rd-gate`, `rd-tree`, `rd-increments` rows of the revision table. Code: the local merge writes the trailer (`local.py` 251); pull-request mode passes `checks.trailer_line(story)` as the body of `gh pr merge` (`pr.py` 603 to 607, `host.merge`), and rebase is refused (`pr.py` 91), so a merge the tool asks for carries the trailer; a `queued` answer is remembered with no record (`pr.py` 612 to 620). The host test's form is still "to be fixed" (D 751); `host.read`, which `host.merge` already calls, exists, so this is a minor (C1-8). But the stop opens C1-1. |
| against-the-code-1-4 (`lock_join` reads one entry a scope) | Closed | D 535 to 542, 4.6 (`run_begin`, `lock_join`, `_take_over` on the caller's table); S 2224 to 2230, R-MODES, R-TAKEOVER; B `rd-locks`, `rd-hub`. Code: `lock_join` and `run_begin` take `next(...)` of the scope (`locks.py` 114 to 115, 259); `_take_over` takes no table (427 to 437); both callers write their own copy once (`_write_entries`). Confirmed. |
| against-the-code-1-5 (the module rule neither in one batch nor under the lock) | Closed | Row 11 (D 282), the batch walk (D 476 to 488), the take's step 4 (D 403 to 404), D 1413 to 1426; S 509, 528 to 532, 574 to 582, 2237 to 2238, R-MODULE; B `rd-locks`, `rd-modules`, `rd-batch` W13. |
| nothing-weaker-than-1-0-1-1 (the same stop) | Closed | As against-the-code-1-3; also the suite's own tests are the members' red tests (D 822 to 824, S 781 to 782) and "covered" is read from the rounds' `stories` (D 714 to 720, S 636 to 639), so a late member is measured. |
| nothing-weaker-than-1-0-1-2 (landings unbounded while red) | Closed | The bound in every state (D 890 to 891, 913 to 919, 964 to 980; S 711 to 712, 754 to 762, R-BOUND); a fix story's decision makes the state `held` (D 888, S 709); OD-2 (b) says it needs the bound; B `rd-increments`, `rd-frontier` W3 and W4, `rd-locks`. The new bound is what C1-1 and C1-2 meet. |
| nothing-weaker-than-1-0-1-3 (a scenario due before its citers land) | Closed in D and S | D 836 to 854, 4.1 (`scenarios_due`), 11.2; S 768 to 782, R-SCEN; OD-10. B's card `rd-gate` W4 still tests the old rule (C1-4). |
| buildable-migratable-provable-1-1 (the loop never reacts to a landing) | Closed, by another mechanism | The proposed `--more` clerk is declined; its reasons hold in the code as far as I read (`runStories` takes a fixed list of units, `prelude.js` 4417 to 4420; `RUN_CAP` is 2,000 bytes, `runs.py` 28). The waiting status (D 595 to 605; S 305 to 311, 2495 to 2502; B `rd-route`, `rd-drive`) closes the finding as stated: a dependent is launched within two seconds of a merge's record. It rests on probe 7; the fallback is a shorter wait. `started_at_the_merge` is restated (D 2043, S 4374). |
| buildable-migratable-provable-1-2 (launch and `wait` rules turn the driver off, spin, release live batches) | Closed | Pending launches (D 607 to 620, S 312 to 318, R-PENDING; the launch record is written at the call's `PostToolUse` with the platform's `runId`, `records/workflow-launch.md` 12 to 25); a second driving session sits in the waiting call (D 683 to 685); the skill never releases on memory (D 663 to 667, 1683; S 2507 to 2515). |
| buildable-migratable-provable-1-3 (the rolling proof cannot show the race, the kill, the red hold) | Closed | D 1995 to 2058, S 4311 to 4417, B `rd-proof-rolling`: triggers fixed to the fixture, small limits, the planted pair as two files, each hold seen to act. One sentence of S disagrees with B on when `merge.H1` is answered (C1-4, item 10). |

## 3. Round 1's majors

| Finding | Closed? | Why |
|---|---|---|
| against-the-code-1-6 (a descoped chore stalls the cycle) | Closed | D 237 to 252, row 9, 7.7; S 482 to 486, R-CHORE; OD "Decided by the binding principles". Code: `_wave_unit` treats a descoped story as no unit (`units.py` 88 to 96), so in 1.0 its wave can close; the rest of the 1.0 path is the review's inference, marked so in D. |
| against-the-code-1-7 (cross-member ancestry) | Closed | D 206 to 218, 2.5 table "in the same repository", 6.7; S 489 to 491, 545 to 546, 556 to 557, R-BASE; B `rd-admit`, `rd-hub`. Code: `admit` reads `SH.unit_site(root, "story", story)` (`admission.py` 126). |
| against-the-code-1-8 (plan membership not stable) | Closed | `schedule.members` (D 83, 1045, 1265 to 1266), `schedule_stands` over members (D 1081, S 1682 to 1684), 3.6's last bullet; S 735 to 738, R-FIX; B `rd-sched`. |
| against-the-code-1-9 (launches the route cannot see) | Closed | As buildable-migratable-provable-1-2; the interleaved count is the tool's (D 642 to 653, R-DRIVER). See minor C1-9. |
| against-the-code-1-10 (one driver flag a clone) | Closed | D 669 to 677, 4.6 (`driver.py`); S 4034 to 4036 (the record); B `rd-driver`. One stale source cell in S 4177 (C1-4, item 9). |
| against-the-code-1-11 ("a place not named here does not change") | Closed | D 4.17: the 27 files hold the literal `wave` exactly as my search gives; the two walls named; S 6.6's table; B `rd-gate`, `rd-retire`'s lint. One keyed place lies outside the Python search: C1-5 (minor). |
| nothing-weaker-than-1-0-1-4 (the base: 1.0 cuts from a converged head) | Closed | D 316 to 356, 3.7, 3.8, R3; OD-9 restated with way (c); S 536 to 563, R-BASE; B `rd-frontier` W3. |
| nothing-weaker-than-1-0-1-5 (module rule) | Closed | As against-the-code-1-5. |
| nothing-weaker-than-1-0-1-6 (the admission's readiness check void) | Closed for row 3 | D 435 to 447, S 3020 to 3028, B `rd-admit`. The same shadow on the bound is C1-2. |
| nothing-weaker-than-1-0-1-7 (team: the red state is the measuring clone's) | Closed, half declined | The round is pushed at its record (D 1481 to 1490, 4.7; S 1072 to 1076, T-ROLL; B `rd-team-measure` W5, W6). The declined half rests on "every survey opens with a sync": true in the code, `surveys/row_team_sync.py` places the opening sync after `marker` and before every frame's preconditions. With the base rule of 2.5 the remaining window is the seconds before the push, as the planner says. |
| nothing-weaker-than-1-0-1-8 (a lens new at a later pass) | Closed | D 825 to 835; S 997 to 1006, 1201 to 1205, R-LENS; B `rd-wf-increment`. |
| nothing-weaker-than-1-0-1-9 (the skill ends live runs after a compaction) | Closed | D 1683, 1733, 8.9; S 2511 to 2515, 2282 to 2286; B `rd-drive`. |
| nothing-weaker-than-1-0-1-10 ("refresh Ready on the project" ruled away) | Closed in OD, D and B | OD-12, D 133 to 135 and 148, B 9.1; S part 12. S's decision entry still lists eleven points and not OD-12 or OD-13 (C1-4, item 1). |
| buildable-migratable-provable-1-4 (first-row rule) | Closed | As against-the-code-1-1. |
| buildable-migratable-provable-1-5 (module rule) | Closed | As against-the-code-1-5. |
| buildable-migratable-provable-1-6 (an open wave run at the upgrade) | Closed | `no_legacy_run`, the kept `vsdd checkpoint wave --run`, `continues` (D 1819, 1824 to 1831; S 394 to 403, R-UPGRADE; B `rd-migrate` W3, W10). That 1.0's wave script reaches its checkpoint when `vsdd gate wave` answers exit 2 is inferred in D 1828 to 1830 and not run; I infer the same from the single catch the design describes. |
| buildable-migratable-provable-1-7 (the re-plan unspecified) | Closed | D 1855 to 1875; S 2433 (the plan page's new section); B `rd-migrate` W5. Appendix B still owes "that a plan run may be typed on a closed plan"; named, not hidden. |
| buildable-migratable-provable-1-8 (the order not buildable as levelled) | Closed | B 3.1, 3.2, 3.4: I recomputed every level from 3.2; they match, and the chain is twelve. Residual: C1-6 (minor). |
| buildable-migratable-provable-1-9 (status and briefing would need git) | Closed | D 183 to 187, 261, 1213; S 451 to 454, 1746 to 1748, 4197 to 4199; T-CUT out of `due` (S 3592); B `rd-status`. Residual: C1-7 (minor). |
| buildable-migratable-provable-1-10 (team rows never read; `_contested`) | Closed | D 1078, 1091 to 1092; S 3580 to 3581 (T-ROLL), S 4836 to 4838 (`_contested`); B `rd-team`. |
| buildable-migratable-provable-1-11 (three answers for what an exclusive frame starts) | **Still open** | D 1311 and S 3378, 3421 to 3423 now say 24 under `limits.stories_per_wave_run` for the exclusive frames, which is what 1.0 hands out (`config.py::prelude_limits`: `"stories_per_run": limits["stories_per_wave_run"]`). But S part 5.4, the text added to `topics/prelude-run-stories.md` (S 3083 to 3084), still reads: "For every other frame the survey returns `limits.stories_per_run` as `limits.batch_agents` `[SQ-7]`." B D-11 says "The three documents now say the same"; they do not. A builder laying in 5.4 writes 16 where 6.1 writes 24. (SQ-7's own body, `SPEC-QUESTIONS.md` 144, also keeps the old "Chosen".) |
| buildable-migratable-provable-1-12 (packages against units) | Closed in B and in S 10.2 | B section 6 puts each of the 39 units in exactly one package (I counted); S 10.2 has RD9 with the moved deliveries. Three sentences of S still count eight packages (C1-4, items 2 to 4). |
| buildable-migratable-provable-1-13 (the estimate and the proofs' hours) | Closed | B 4 (every leg listed, the early play at level 6), 8 (the plays' row named unmeasured, the form of the figure fixed); D 11.2 (`dead_batch_released`), 11.6 probe 9. That no hours are given is said with its reason, which is true of the record the plan cites. |
| buildable-migratable-provable-1-14 (a hotfix beside a rolling build) | Closed | D 7.1, 2.10 row 2, 4.4 (`second_cycle`); S 1741 to 1746, 3274 to 3285; B `rd-route`'s revision row. |

## 4. New findings

### C1-1 (blocker): the merge stop waits for an adoption that the bound or the red hold refuses: the build deadlocks

**Where.** D 748 to 750 ("The wait ends when the story's next delivery adopts the merge: a batch
takes a story at the merge as soon as it is ready again"); S 663 to 665; R-RECORD. The holds that
then apply to that batch's admission: the bound (D 330, 970 to 976; S 550, 754 to 760; R-BOUND,
whose `reads` is "the stories delivered and not covered; the live story entries"), and the red hold
(D 327 and 355 to 356; S 547, 562 to 563; R-RED). The unmeasured count leaves out a story at the
merge: it is not delivered (no `merged_sha`) and not in flight (its own end gives its lock entry
back, D 491 to 495, S 1455 to 1457).

**World A, the bound.** Pull-request mode with a host merge queue, one clone, more ready stories
than the bound. D 1926 to 1928 says the bound, not the slots, is what holds admissions in a single
project, so the count stands at 24. S-2.04, a planned story, answers `queued`; its own end gives it
back; the count is 23; the route's next batch takes another ready story while S-2.04 is `merging`
for five minutes (row 5): the count is 24 again. The host merges S-2.04. Every `increment` survey
and every round now answers `pending` on S-2.04 (R-RECORD), so no increment is cut or closed; only a
closed increment lowers the count (D 975 to 976). S-2.04, ready again, is `held_integration`
`unmeasured` (row 10), and no batch can take it (`story_takeable` unmet). The `increment` run ends
`partial` after `limits.gate_minutes` with "/vsdd-factory:deliver adopts it" (S 1009 to 1010, 8.3
row 41), which is false in this world; two such runs stop the driver with "two runs in a row made no
progress". Nothing the tool names cures it but raising `limits.unmeasured_stories`.

**World B, the red hold.** S-3.02 depends on S-3.01, delivered and not covered, so S-3.02 was cut
from S-3.01's merge and is begun. Increment I-004, whose span holds S-3.01, fails a round: `red`.
S-3.02's delivery answers `queued` (or ends `awaiting_merge` and a person merges at the host and
takes `merge.S-3.02`); the host merges it into I-004's span. I-004's next round answers `pending` on
S-3.02. S-3.02's adoption needs an admission, which answers `held (red)` (D 327; also D 355: its
recorded base is not contained in `G`). I-004 can neither measure nor close, so it stays red for
ever. In 1.0 the queued member is a unit of the open wave and the next wave run admits it with no
such hold (I infer from `cycle_units`' wave branch, `units.py` 50 onward, and the review's reading
of `_pending`).

**Change proposed (1.1).** Let the adoption of a story at the merge not pass through the readiness
holds: its work is over and adoption only writes the record. Either the `increment` survey and gate
(or the `deliver` survey's upkeep) adopt the merge of a story at the merge that no live run holds,
through the delivery's own adoption code; or a story at the merge counts in the unmeasured count
while it is at the merge and is exempt, like a fix story, from R-BOUND, R-RED and the `held` rows.
Add both worlds to `rd-frontier`, `rd-gate` and `rd-tree`, and say in D 3.1 which way is taken.

### C1-2 (major): the asker's own story entries still count toward the bound at its own admissions

**Where.** The asker exception is for row 3 alone (D 263 to 268; S 456 to 460); step 5 of the
admission asks the whole frontier with the run as asker and exempts only `held_module` (D 435 to
440; S 3020 to 3025). Row 10 holds a story when the count "has reached"
`limits.unmeasured_stories` (D 330; S 550), and the count's in-flight part is "counted from the
table" (D 407) or "the live story entries" (R-BOUND). The take admits a story while it would not put
the count over the bound (D 405 to 408; S 2238 to 2240), so a take can bring the count to exactly
24.

**Problem.** After such a take, each of the run's own admissions sees a count of 24 that includes
its own entries: row 10 answers `unmeasured`, step 5 answers `not_ready` for every story of that
batch, the units are listed as waiting and not started (S 8.3 row 16), the run ends having started
nothing, its entries go, and the next batch does the same. With the build at the bound (D 1926 to
1928) this repeats until the driver's stop. Separately, the clerk's retry after `pending` re-admits
stories the first call admitted; at a count of 24 they are refused, so the retry does not answer
"the same run and the same stories" (D 569 to 570, R-LAUNCH). By the letter of the documents this
is the shadow of against-the-code-1-1 moved from row 3 to row 10. The break row "The bound off by
one" (B `rd-frontier`) does not say which way is right.

**Change proposed (1.1).** With an asker given, the asker's own story entries are not counted by
row 10's `unmeasured`; or step 5 does not ask `unmeasured`, because the take has decided it under
the file lock, as it does not ask `held_module`. Add a world at exactly the bound, first call and
retry.

### C1-3 (major): `increment_due` refuses the `increment` survey's own retry when an increment is open

**Where.** `increments.due`: "With an increment open: no `increment` run is live" (D 763; S 673),
worded "increment <I> is being measured by run <id>" (S 1702). D 4.3's `increment` row lists
`increment_due` among its preconditions without saying it is judged with the caller's launch (the
`deliver` row says so); R-ASKER is a parameter of the frontier only, and `due` is not the frontier.
Preconditions run before `begin` (`surveys/__init__.py` 42 to 45).

**Problem.** With an increment open, the survey admits the increment's open fix stories with the
re-measure (D 1076, 1079), which can answer `pending`; on a team a busy `sync.lock` is `pending` too
(D 1166). The clerk then asks again with the same launch (S 938 to 941 promises "the same launch
gets the same run back"), but its own first run is live, so `increment_due` is unmet and the survey
exits 1 before `begin` can give the run back. The script ends `blocked` with no run; the first run
stays live (the session clause keeps its `seen` fresh, `locks._belongs` 524 to 525) with the
increment scope and its fix stories' entries, so no measure is due and the fix stories read
`in_flight` until the run is marked `suspect` and released. (With no increment open the "none open"
branch of `due` does not look at live runs, so the cut's own `pending` retry passes.)

**Change proposed (1.1).** `increments.due` takes the asker: a live `increment` run of the asker's
launch does not make the measure "not due". Add the world to `rd-measure`.

### C1-4 (major, by this confirmation's rule): sentences the revision changed in D stand in their old form in S or B

Each is a sentence a unit would build or lay in as written.

1. S 176 to 185 (the decision entry D43): "Eleven points are the owner's"; the list stops at OD-11.
   OD now has thirteen, and OD-12 is the sentence of the owner's text that
   nothing-weaker-than-1-0-1-10 put to the owner. B 1783 to 1784 (`rd-spec`): "with the rulings on
   OD-1 to OD-11", against B 1941 and 2003 ("thirteen").
2. S 91: "eight generated package pages", against S 87 and 111 (RD1 to RD9).
3. S 223 to 229 (`topics/decisions-built.md`, D43): names RD1 to RD8; RD9 is absent.
4. S 3209 (`packaging/build-plan.md`, the section "Release 1.1"): "the order RD1, …, RD8".
5. B 1787 (`rd-spec`): `tables/rolling-checks.toml`, "seventeen rows by SQ-23", against B 2080 and
   S 6.7 (twenty-six).
6. B 503 (`rd-gate` W4): "scenarios due at the head and not at the base": the rule
   nothing-weaker-than-1-0-1-3 replaced (D 841 to 844). B 500 (`rd-gate` W2): "the members are
   exactly the stories whose `merged_sha` lies in the span", against D 721 to 727 (not covered and
   merged at or before the head; late members).
7. B 658, 665, 679 (`rd-modules`): `held_module` is "row 10"; it is row 11 (D 282), row 10 is
   `held_integration`. B 865 (`rd-stalled`) and B 2013 (9.1, OD-6): `stalled` is "row 7"; it is row
   8, row 7 is `unplanned`.
8. S 2932 and 2936 (the text added to `commands/survey.md`): `config.frame` of `deliver` lacks
   `held`, and of `increment` lacks `pending`, against D 1293 and S 824 to 825, 935.
9. S 2982 (`topics/worktrees.md` line 100, ADDED): the forward re-cut without "and the worktree is
   clean", against D 349 to 356 and 1191 (against-the-code-1-14). S 4177 (the briefing's "Running"
   source): `local/driver.json`, against the one-file-a-session flag (D 673; S 4034 to 4036).
10. S 4351 to 4352: "The answers approve `brief`, `spec`, `plan`, `release` and `merge`", against
    B 1629 to 1630 ("`merge.H1` and `blocked.E1` are answered by a trigger, not at once") and act 4.
    If `merge.H1` is approved at once, act 4's trigger has nothing to take.

**Change proposed.** Bring each sentence level with D, and add these phrases to part 0's search list
of S and to `rd-spec`'s read-back.

### C1-5 (minor): a schema enum keyed by `wave` is outside every list

`next/plugins/vsdd-factory/schemas/verdict.schema.json` line 6:
`"perimeter": {"enum": ["spec", "plan", "story", "wave", "release"]}`. The verdict of the
`increment` perimeter (D 1126) would not validate, and `tests/conformance/test_conformance.py` (lines
91, 236) validates verdicts against it. D 4.13 and S 7 say every schema is open to new fields; this
is a value, not a field, and the searches of D 4.17 read Python only. The conformance test would
catch it at build time, hence minor. Add the schema to D 4.13, S 7 and `rd-gate`, and the schemas to
the searches of 4.17.

### C1-6 (minor): B 3.3's closing sentence is not true for four pairs

B 1441 to 1442: "Every other pair of this table is an edge of 3.2." Not for `V/hooks/liveness.py`
(`rd-locks`, `rd-driver`: both level 1, no edge), `V/state/worktrees.py` (`rd-admit`, `rd-tree`),
`V/state/surveys/increment.py` (`rd-tree`, `rd-team`), `TL/roster.toml` (`rd-wf-increment`,
`rd-wf-deliver`). With those edges `rd-driver` is level 2; I recomputed: no other level and not the
chain of twelve moves.

### C1-7 (minor): a ready fix story's base in the status

`standing` is the status's function (D 310 to 312); row 12 says "the base it would be cut from";
`base_for` asks git for a fix story's target head (D 1062). D 185 says `vsdd status` never asks git.
Say that the status's answer carries no base (or the stored base only), as S 454 implies for
`vsdd frontier`.

### C1-8 (minor): the host test's form

D 751 and S 3609 to 3611 leave "how test (b) is asked" to the build. `host.merge` already answers
`read(run, repo, number)` (`host.py` 512 to 522), the read the test needs; name it.

### C1-9 (minor, I infer): a launch whose survey takes nothing is counted by neither stop

A survey that took nothing ends its run with `ended_by: "nothing_taken"` and keeps the record (B 273),
so its launch is carried by a run record (no empty launch) and the run is no idle run (R-PROGRESS).
A persistent disagreement between `frontier.batch` outside the lock and `take_stories` under it
would therefore relaunch without end. I found no such disagreement in the documents; say which stop
catches it, or count such launches as empty.

## 5. What I checked in the code and found as the documents say

The first-entry readers (`locks.py` 114 to 115, 259); `_take_over` with no table (427); the
same-session rule with `run_has_steps` (`locks.py` 296 to 321); the session clause (`_belongs`
524 to 525); the step order with `preconditions` before `begin`; the two writers of `progress`; the
team survey's opening sync before the preconditions; the trailer on the tool's merges in both modes
and rebase refused; `admit`'s holder test "any lock entry" (`admission.py` 113) and its site;
`prelude_limits` handing `stories_per_wave_run` to every frame; the 27 files of D 4.17; the launch
record's `runId` at `PostToolUse` before any step.

## 6. Still open, in one list

- C1-1 (blocker): the merge stop and the bound or the red hold deadlock the build.
- C1-2 (major): the asker's own entries count toward the bound at its admissions and retry.
- C1-3 (major): `increment_due` refuses the `increment` survey's own retry.
- C1-4 (major): ten sentences of S and B left in their pre-revision form.
- buildable-migratable-provable-1-11 (major): S 3083 to 3084 still sizes the exclusive frames by
  `limits.batch_agents`.
- Minors C1-5 to C1-9.
