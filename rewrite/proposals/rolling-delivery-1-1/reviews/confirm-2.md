# Confirmation 2: revision 2 of the design of release 1.1 (rolling story delivery)

An independent confirmer. I wrote neither the documents nor the reviews. Everything below is about
release 1.1; nothing here proposes a change to 1.0 before it ships. Where 1.0's pages or code would
change, the change is 1.1's.

`D` is `DESIGN.md`, `OD` is `OPEN-DECISIONS.md`, `S` is `SPEC-DELTA.md`, `B` is `BUILD-PLAN.md`,
`RR` is `REVIEW-RESPONSES.md`, `SQ` is `SPEC-QUESTIONS.md`. `V/` is
`next/plugins/vsdd-factory/py/vsdd/` in the 1.0 tree. "D 841" is a line of the document as it stands
now. AC-n, NW-n, BMP-n are the round-1 findings `against-the-code-1-n`,
`nothing-weaker-than-1-0-1-n`, `buildable-migratable-provable-1-n`.

## 0. What I read, what I did not, what I ran

**The tree.** `/Users/jmagady/dev2/vsdd-factory` at head `5fdbcc860`. `git diff --stat d2e67039256a
HEAD -- next rewrite/spec` prints nothing, so the code is the code the design, the reviews and
confirmation 1 read.

**Read whole.** Both files of the owner's words as relayed. The three reviews of round 1 and
`reviews/confirm-1.md`. `RR`. `OD` (346 lines). `D` (2,449 lines). `S` (5,109 lines, in twelve
consecutive parts, every line). `B` (2,277 lines).

**Read in part.** `SQ`: its three tables and the bodies of SQ-7, SQ-14, SQ-15, SQ-22 to SQ-24. The
folders `before-revision-1/` and `before-revision-2/`: searched only, to date when a sentence
changed. The six maps: not read.

**Code read** (to check the claims the answers rest on): `V/delivery/checks.py` 110 to 160
(`closure_in_open_cycle`, `story_in_run`, `admission`) and 455 to 479 (`queued`);
`V/delivery/adopt.py` whole; `V/delivery/deliver.py` 150 to 220 (`_deliver` rows 1 and 2,
`_after_run`) and 482 to 520 (`_remembered`), and the lines a search for the intent gave;
`V/delivery/pr.py` 50 to 175 (`deliver`, `_deliver_rows`, `_sequence`) and line 485;
`V/delivery/host.py` the heads of `job_run`, `plain_run`, `find` (393), `read` (419), `merge` (512);
`V/state/adoption.py` 290 to 320 (`_pull_facts`); `V/state/story_unit.py` 159 to 247 (`ladder`,
`position`); `V/state/surveys/units.py` 18 to 117 (`cycle_units`, `_wave_unit`, `_open_unit`) and
the docstring of `descope` (225 to 234); `V/gates/planlib.py` 317 to 322 (`priority`);
`V/policy/artifacts.toml` 95 to 115 (`[story.frontmatter]`); `V/state/artifacts.py` 804 to 808
(the enum check); `V/config.py` 199 and 895 to 901 (`prelude_limits`);
`next/plugins/vsdd-factory/schemas/verdict.schema.json` line 6;
`next/workflow-lib/prelude.js` lines 4252 and 4401 (the relay's rule for `pending`).

**Not read.** The rest of `V/`, the tests, the judges, `rewrite/spec` pages. Where a finding of round
1 was confirmed against code by confirmation 1 and revision 2 did not touch the rule, I did not read
that code again and say so.

**Ran.** Reads, searches (`/usr/bin/grep`), `git log -1`, `git diff --stat`, and one Python script
(standard library, `python3 -I`, in a folder of my own from `mktemp -d`, removed after) that parsed
the graph of B 3.2 and computed the levels and the longest chain. No test, no product command, no
session. "I infer" marks what I concluded and did not see run.

## 1. Verdict

**Not confirmed, by two majors of agreement between the documents.** Every blocker and every major
of round 1 (11 and 24) and of confirmation 1 (C1-1 to C1-4, and BMP-11) is closed in the documents,
and every claim about 1.0 that a closing answer rests on held where I read the code. Two sentences
that a revision changed in the design still stand in their old form elsewhere: the status page of
the delta says the `wait` kind names no command (D changed that in revision 1: C2-1), and the build
plan's team-measure card still has the `increment` survey "cut nothing" when a merge stands without
its record (D and S changed that in revision 2: C2-2). Each is one sentence to bring level. Seven
minors follow; none needs the design's shape to change.

## 2. Round 1's blockers

| Finding | Closed? | Why |
|---|---|---|
| AC-1 (the asking run's own hold read as `in_flight`) | Closed | D 2.4 "The asker" and row 3 (D 294 to 299), widened in revision 2 to rows 10 and 11 (D 301 to 308); 2.7 step 5 (D 516 to 529); 4.3's frames judged with the launch (D 1230 to 1232). S 3.2 "The asker" (S 508 to 516), 5.3 step 5 (S 3190 to 3200), R-ASKER. B `rd-frontier` W8, W11; `rd-batch` W10. Confirmation 1 read `surveys/__init__.py` (preconditions before `begin`); revision 2 does not touch it, and I did not read it again. |
| AC-2 (a batch never reports progress) | Closed | D 2.8 "Whether a batch made progress" (D 594 to 603), 4.8, 4.13 (`progressed`); S 3.4 "Progress", 3.10 now says the story checkpoint sets `progressed` (S 3598 to 3599, confirmation 1's side note), R-PROGRESS; B `rd-batch` W11, `rd-story-end`. |
| AC-3 (a merge without its record measured as a hand commit) | Closed | D 3.1 "A merge is never measured without its record" with the two tests now named (D 833 to 858) and the list `unrecorded` (D 859 to 881); S 3.3 (S 730 to 767), 3.9, R-RECORD, R-MERGE; B `rd-gate` W9, `rd-tree` W7 to W9. Residue: C2-3 and C2-6 (minors). |
| AC-4 (`lock_join` reads one entry a scope) | Closed | D 2.9 "Every take judges every entry" (D 625 to 632), 4.6 (D 1295 to 1300); S 4.14, R-MODES, R-TAKEOVER; B `rd-locks`, `rd-hub`. Unchanged by revision 2; confirmation 1 checked `locks.py`. |
| AC-5 (the module rule neither in one batch nor under the lock) | Closed | D 2.4 row 11, 2.7 step 4, 2.8 "Choosing the batch"; S 3.2, 4.14, R-MODULE; B `rd-locks`, `rd-modules` (row 11 now named right), `rd-batch` W13. Revision 2 lifts the rule for a story at the merge and names it (D 1591 to 1593, R-MODULE `unmeasured`). |
| NW-1 (the same stop, one clone) | Closed | As AC-3; the suite's own tests are the members' red tests (D 963 to 965); covered is read from the rounds' `stories`, so a late member is measured (D 817 to 832). |
| NW-2 (landings unbounded while red) | Closed | The bound in every state, now counting the stories at the merge and judged whole under the file lock (D 0 "unmeasured count", 2.7 D 480 to 490, 3.5 D 1031 to 1063, 3.7 D 1108 to 1135); a fix story waiting on a person makes the state `held` (D 1029); S 3.3 (S 861 to 879), R-BOUND, 6.1, 6.2; OD-2. The two cases outside the bound are named (D 1130 to 1135). Residue: C2-5 (minor wording in D 4.14 and 10.1). |
| NW-3 (a scenario due before its citers land) | Closed | D 3.3 "The hidden scenarios" (D 977 to 995), 4.1 `scenarios_due`; S 3.3 (S 885 to 899), R-SCEN; B `rd-gate` W4, now stating the citers' rule (B 548 to 552), with a break row for the old one (B 564). |
| BMP-1 (the loop never reacts to a landing) | Closed, by another mechanism | The waiting status (D 689 to 699; S 3.1 S 346 to 352, 4.17; B `rd-route`, `rd-drive`). The declined `--more` clerk's reasons were checked by confirmation 1 in `prelude.js` and `runs.py`; not re-read. It rests on probe 7, with its fallback named. |
| BMP-2 (launch and `wait` rules turn the driver off, spin, release live batches) | Closed | Pending launches (D 701 to 716; S 4.3 header, R-PENDING); empty launches (revision 2, D 743 to 753; S R-DRIVER; B `rd-route` W13); the second driving session waits (D 786 to 788); the skill never releases on memory (D 768 to 770; S 4.17). Residue: C2-1 (a sentence of the status page left from before revision 1). |
| BMP-3 (the rolling proof cannot show the race, the kill, the red hold) | Closed | D 11.2, S 9.5, B `rd-proof-rolling`; confirmation 1's item 10 is brought level (S 4569 to 4571). Residue: C2-4 (minor: `E1`'s priority). |

## 3. Round 1's majors

| Finding | Closed? | Why |
|---|---|---|
| AC-6 (a descoped chore stalls the cycle) | Closed | D 2.3 (D 268 to 276), 7.7; S 3.2 item 2, R-CHORE. |
| AC-7 (cross-member ancestry) | Closed | D 2.2 (D 245 to 249), 6.7; S 3.2 "Predecessors", 5.3 step 7. |
| AC-8 (plan membership not stable) | Closed | `schedule.members` (D 4.1, 4.13, 3.6 last bullet); S 4.16, 7.6, R-FIX. |
| AC-9 (launches the route cannot see) | Closed | As BMP-2. |
| AC-10 (one driver flag a clone) | Closed | D 2.10 "One driver flag a session", 4.6 `driver.py`; S 7.6 (driver flag), 8.2 (the briefing's source now the session's own flag, S 4394); B `rd-driver`. |
| AC-11 ("a place not named here does not change") | Closed | D 4.17 lists the 27 Python files, the lock readers and now the twelve schema files; S 6.6; B `rd-retire`'s lint with four searches. |
| NW-4 (the base: 1.0 cuts from a converged head) | Closed | D 2.5 (D 380 to 425), 3.7, R3, OD-9; S 3.2 "The base". Revision 2 adds a row for a story at the merge (its recorded base kept), in D and S alike. |
| NW-5 (module rule) | Closed | As AC-5. |
| NW-6 (the admission's readiness check void) | Closed | As AC-1; revision 2 also lifts the bound for the asker's own stories (C1-2). |
| NW-7 (team: the red state is the measuring clone's) | Closed, half declined | The round is pushed at its record (D 4.7, 6.3; S 3.5 "Team use", T-ROLL; B `rd-team-measure` W5, W6). The declined half rests on every survey opening with a sync, which confirmation 1 read in `row_team_sync.py`; not re-read. |
| NW-8 (a lens new at a later pass) | Closed | D 3.3 (D 966 to 976); S 3.5, 3.7, R-LENS; B `rd-wf-increment`. |
| NW-9 (the skill ends live runs after a compaction) | Closed | D 2.10, 8.1 third row, 8.9; S 4.17, 5.7; B `rd-drive`. |
| NW-10 ("refresh Ready on the project" ruled away) | Closed | OD-12; D section 1; S 2.1 now counts thirteen points and names OD-12 and OD-13 (S 209 to 223); S 12; B 9.1. |
| BMP-4 (first-row rule) | Closed | As AC-1. |
| BMP-5 (module rule) | Closed | As AC-5. |
| BMP-6 (an open wave run at the upgrade) | Closed | `no_legacy_run`, the kept `vsdd checkpoint wave --run`, `continues` (D 9.1; S 3.1, R-UPGRADE, 8.3 row 4 and 48; B `rd-migrate` W3, W10). |
| BMP-7 (the re-plan unspecified) | Closed | D 9.2 (D 2053 to 2073); S 4.16 (the section added to `workflows/plan.md`); B `rd-migrate` W5. |
| BMP-8 (the order not buildable as levelled) | Closed | I parsed B 3.2 by script: the levels are those of B 3.1 (`rd-driver` at 2, every other unit where the table puts it) and the longest chain is twelve (`rd-book` to `rd-methods`, through `rd-stalled`, `rd-team`, `rd-team-measure`, `rd-hub`, `rd-retire`). |
| BMP-9 (status and briefing would need git) | Closed | D 2.1 "Who asks git" (D 210 to 218), 4.11; S 3.2 "Records alone" (S 500 to 506), 3.8; B `rd-status`, `rd-frontier` W9. |
| BMP-10 (team rows never read; `_contested`) | Closed | D 4.3 (`cycle_units`' two branches, `row_team_delivery.py`, `_contested`); S 6.5 T-ROLL, 11.4; B `rd-team`. |
| BMP-11 (three answers for what an exclusive frame starts) | Closed | S 5.4 now hands the exclusive frames `limits.stories_per_wave_run` (24) (S 3259 to 3261); S 6.1; SQ-7's body corrected; B D-11 says what was wrong. Code: `V/config.py::prelude_limits` line 901, `"stories_per_run": limits["stories_per_wave_run"]` (read). Residue: C2-7 (minor). |
| BMP-12 (packages against units) | Closed | S 1 ("nine generated package pages", S 124), 2.3 (RD9 named, S 266 to 268), 5.6 (the order RD1 to RD7, RD9, RD8, S 3386), 10.2; B section 6, each unit in one package. |
| BMP-13 (the estimate and the proofs' hours) | Closed | B 4 and 8: every leg listed, the early play at level 6, the plays' row named as unmeasured with its two assumptions. |
| BMP-14 (a hotfix beside a rolling build) | Closed | D 7.1, 2.10 row 2, 4.4 `second_cycle`; S 4.3 header, 5.7 `topics/hotfix-cycle.md`; B `rd-route` revision-1 row. |

## 4. Confirmation 1's blocker and majors

### C1-1 (blocker): the merge stop and the bound or the red hold deadlock the build — closed

**In the documents.** A story at the merge is defined once, with four signs, each a record (D 0 words,
D 112; D 2.1 table; S 3.2 "At the merge", S 518 to 532). Rows 8 to 11 are not judged for it (D 2.4
table rows 10 and 11, and "A story at the merge is judged by rows 1 to 7 alone", D 325 to 344;
S 3.2 rows 10 and 11, S 580 to 581). It keeps its recorded base (D 2.5 table, D 393; S 3.2, S 625).
It stays in the unmeasured count and the take refuses it by the run's width alone (D 2.7 steps 4 and
5, D 470 to 477; "The count is judged whole under the lock", D 480 to 490; S 4.14, S 2389 to 2403;
R-BOUND). A batch takes the stories at the merge first (D 2.8, D 562 to 568; S 3.2, 3.4, 5.3
`commands/survey.md`, R-BATCH). A measure that finds such a merge records it in `unrecorded`, so the
frontier, which reads records alone, lists the story `ready` (D 3.1, D 859 to 881; S 3.3, 3.9, 7.6;
`rd-increments`, `rd-gate` W9); for that the cut comes before the stop (D 906 to 913; S 3.3, 3.5,
5.3, 6.5). Both worlds of confirmation 1 are walked (D 8.9, D 1985 to 1999) and are worlds of the
build (B `rd-frontier` W10, `rd-tree` W8 and W9, `rd-route` W14, the revision-2 table). OD-2, OD-11,
OD-13 and the closing list of OD say the same. The plays do not show it, and S 9.5 and D 11.2 say so.

**Against the code.** The planner declined the first way (the survey, gate or upkeep adopting the
merge themselves) because adoption is written only inside the story's own delivery, which wants a
live run the story is a member of. True where I read: `vsdd story deliver`'s rows 1 and 2 are
`checks.closure_in_open_cycle` and `checks.story_in_run`, the latter `run_require(root, run,
story=story)` (`V/delivery/deliver.py` 154 to 159; `V/delivery/checks.py` 127 to 135); row 3 is
`checks.admission`, which calls `require_story` (`checks.py` 141 to 152); the local intent is adopted
by `deliver.py::_adopt` inside `_after_run` and dropped when it does not adopt (`deliver.py` 196 to
201); in pull-request mode `pr.py::_sequence` reaches `_opened`, whose first host call is
`host.find(runner, repo, branch, target)` (`pr.py` 149 to 152 and 485), and the merged pull request
is recorded through `adopt.landed` (`adopt.py` 80 to 121). The second way rests on 1.0's own path:
`checks.queued` says "the next delivery asks the host again ... and adopts the merge" (`checks.py`
459 to 469), and in 1.0 the next wave run admits such a member with no hold (`surveys/units.py::
cycle_units`, the wave branch, 50 to 77, and `_wave_unit`, 88 to 96: a wave unit is any story of the
wave without `merged_sha` that is not descoped). The `queued` answer is the closure's
`delivery.state`, stamped `delivery.at` (`deliver.py::_remembered`, 496 to 503). That a re-taken
story goes straight to its delivery step I infer from `story_unit.position` (159 to 247), which reads
the position from the gate evidence; a story whose evidence is gone is measured again first, as in
1.0. The two signs of `host.find` and `host.read` are as the answer says (`host.py` 393 and 419), and
`adoption.py::_pull_facts` already asks `find` through `plain_run` from a survey (`adoption.py` 310
to 317).

### C1-2 (major): the asker's own story entries counted at its own admissions — closed

The bound holds a story that would be added to the count; a story the asker holds is in it, so the
reason `unmeasured` cannot fit and row 11 is not judged (D 301 to 308, 2.7 step 5 D 516 to 524, 3.7
D 1120 to 1122; S 3.2 S 508 to 516, 5.3 step 5, R-ASKER, R-BOUND, 6.1). The take keeps a scope the run
holds before it judges room (D 2.7 step 1), so the clerk's retry gets the same stories. The break row
says which way is right (B `rd-frontier`, B 484 to 487); the worlds are B `rd-frontier` W11,
`rd-locks` W9, the revision-2 rows of `rd-admit` and `rd-batch`.

### C1-3 (major): `increment_due` refuses the `increment` survey's own retry — closed

`increments.due(root, cycle, repo, asker=None)`: with an increment open, the asker's own `increment`
run and a fix story it holds do not make the measure not due (D 3.1, D 891 to 901; D 4.3 `increment`
row, `increment_due` row; S 3.3 "When a measure is due", 4.2 the row's comment and words, 4.14
"Re-entry", R-ASKER). Built and tested: B `rd-increments` (its break row "`due` blind to the asker"),
`rd-measure` W10 and W11.

### C1-4 (major): ten sentences of S and B in their pre-revision form — closed, all ten

Each was found at its place: (1) S 209 "Thirteen points", OD-12 and OD-13 in the list; B 1922 "OD-1
to OD-13". (2) S 124 "nine generated package pages". (3) S 266 to 268, RD9 named. (4) S 3386, the
order RD1 to RD7, RD9, RD8, and the registry's comment (S 4706 to 4708). (5) B 1926 "twenty-seven
rows". (6) B `rd-gate` W2 (B 543 to 546) and W4 (B 548 to 552), with break rows for the old rules.
(7) B `rd-modules` "row 11" (B 724); `rd-stalled` "row 8" (B 948); 9.1's OD-6 row "row 8" (B 2164).
(8) S 3096 to 3105, `config.frame` with `held` and with `pending`; also S 7.8. (9) S 3152, the clean
worktree clause; S 4394, the briefed session's own flag. (10) S 4569 to 4571, `merge.H1` and
`blocked.E1` answered at act 4. The search the confirmation asked for is in S part 0 and in
`rd-spec`'s read-back (B 1929 to 1939). The same kind of search, made wider by me, found two more
sentences of the same kind: C2-1 and C2-2 below.

### BMP-11 — closed: section 3.

### Confirmation 1's minors (C1-5 to C1-9)

All five are taken where they stand: the verdict schema's `perimeter` value (D 4.5 D 1281, 4.13,
4.17 D 1529 to 1534; S 6.6, 7.8; B `rd-gate`; the shipped line 6 reads `["spec", "plan", "story",
"wave", "release"]`, read); the file edges of B 3.3 (my script agrees with B 3.1); the status carries
no base (D 214 to 218; S 503 to 506; B `rd-status`); the host test named (D 846 to 855; S 737 to 743);
an empty launch counted (D 2.8, 2.10; S R-DRIVER, 8.3 rows 50 and 57; B `rd-route` W13).

## 5. New findings

### C2-1 (major, by this confirmation's rule): the status page still says the `wait` kind names no command

**Where.** S 5.2, the text laid into `topics/status-report.md`, the `next` row (S 2898 to 2901):
"`kind` is `workflow`, `human`, `wait` or `done`. `wait` names no command: `args.runs` lists the
live rolling runs and `args.reason` says why nothing more can be launched."

**Against.** D 2.10 row 5 (D 728 to 730) and D 4.4 (D 1257): `{kind: "wait", command: "vsdd status
--json --wait 100", args: {runs, pending, reason}}`; the same in S 4.3, the header of
`tables/routes.toml` (S 1900 to 1902) and its `wait` row (S 1999, which also names `args.pending`).
The design changed the form in revision 1: `before-revision-1/DESIGN.md` line 754 has `command: ""`
and no `pending`; `before-revision-1/SPEC-DELTA.md` line 2468 holds the same sentence as now. So
the sentence predates revision 1 and was carried through both revisions.

**Problem.** Two pages laid in from S give two forms of one key of the status object: a unit (`rd-route`
or `rd-status`) that builds or tests `next` from `topics/status-report.md` asserts an empty command
and no `pending`, and one that reads `tables/routes.toml` asserts the waiting command. One of their
tests fails, or the lint that ties a page to code holds the wrong one.

**Change (1.1).** In S 5.2 write: "`wait` names the command `vsdd status --json --wait 100`;
`args.runs` lists the live rolling runs, `args.pending` the pending launches, and `args.reason` says
why nothing more can be launched." Add "names no command" to the read-back list of S part 0 and of
`rd-spec`.

### C2-2 (major, by this confirmation's rule): the team-measure card still has the survey cut nothing

**Where.** B `rd-team-measure`, Red first, W1 (B 1170 to 1173): "clone B's story is merged at the
host and B has not synced its record. A's survey answers `pending` (exit 0), names the story and B,
and cuts nothing".

**Against.** Revision 2 moved the stop after the cut: D 3.1 "The cut" (D 906 to 913: "The stop for a
merge without its record is asked **after** the cut ... the closure must stand for `unrecorded` to
be written in it"); S 3.3 "The cut" (S 791 to 793); S 3.5 (S 1065 to 1070, "The increment is open by
then: the cut comes before the stop"); S 5.3 `commands/survey.md` (S 3101 to 3103); and T-CUT itself,
whose words revision 2 changed from "cuts nothing" (`before-revision-2/SPEC-DELTA.md` line 3599) to
"after its cut" (S 3784 to 3785). B's own `rd-measure` W11 (B 670 to 672) and its break row "The stop
asked before the cut" (B 677) say the same. The W1 sentence is unchanged from
`before-revision-2/BUILD-PLAN.md` line 1071; revision 2 did not re-read this card (B 22 to 26 lists
the cards it read).

**Problem.** A unit built from the card writes a red-first test that the team survey cuts no
increment while a merge stands without its record; `rd-measure`'s break row makes the same behaviour
a failure. The T-CUT survey would also have no closure to write `unrecorded` into, so the holding
clone's adoption "in every state" (S 3790 to 3794) would lose the one record that tells it the
story is at the merge after a kill.

**Change (1.1).** In W1 write: "A's survey cuts the increment, stores the story in `unrecorded`,
pushes the closure, and answers `pending` (exit 0) naming the story and B; a second survey from the
same launch gets the same run back and cuts no second increment." Add "cuts nothing" to the
read-back list.

### C2-3 (minor): the trailer test can name a descoped story, which no batch can take

D 3.1 (D 841 to 845) and R-RECORD look for "a story of the cycle whose merge the span holds and whose
closure holds no `merged_sha`"; a descoped story qualifies by the letter. Named in `unrecorded`, it is
at the merge (sign 4), but row 2 (`descoped`) fits it first, so the frontier lists it nowhere and no
batch takes it (and the governed delivery refuses a story its merge decision descoped:
`checks.descope_refusal`, `V/delivery/governed.py` line 82), so the measure would answer `pending` until
`limits.gate_minutes` and then again at every new run, with the false line "the next batch takes
it". 1.0 measures a wave without a descoped member and reads such a merge as a hand commit. The
window is narrow, because 1.0's descope closes the story's pull request first and keeps the story
when it cannot (`V/state/surveys/units.py::descope`, docstring 225 to 234: `close_pull`; "a pull
request the tool cannot close keeps the story"), so I infer it opens only in a race between that
close and a host's queue, or by a person's hand. **Change (1.1):** tests (a) and (b) skip a story
that is descoped; its merge is a hand commit of the span, as in 1.0. One clause in D 3.1, S 3.3,
R-RECORD.

### C2-4 (minor): the rolling proof's `E1` has a priority 1.0 refuses

D 2220, S 4561 and B 1766 give `E1` priority `P3`. 1.0's story frontmatter allows `P0`, `P1`, `P2`
alone (`V/policy/artifacts.toml` line 107, enforced by `V/state/artifacts.py` line 808: "<key> must
be one of …"), and `planlib.priority` maps any other value to class 0, first in order (`planlib.py`
line 321). The fixture as written does not load, or, loaded around the check, puts `E1` first.
**Change (1.1):** `E1` at `P2` with an id after `F5` (its place last in the order is what the script
needs), in all three documents.

### C2-5 (minor): two tables of D still state the unmeasured count without the stories at the merge

D 4.14's row of `limits.unmeasured_stories` (D 1469: "delivered and not covered, or in flight") and
D 10.1's row (D 2117: "stories landed and not yet covered, plus stories in flight"). D 0, 2.4, 2.7,
3.5 and 3.7 and every page of S (S 403, 3593, 3668) count the stories at the merge. A sentence of the
design left in its revision-1 form inside the design; the rule stands correctly where it is stated.
**Change (1.1):** add "or at the merge" to both rows.

### C2-6 (minor): the `increment` survey's `pending` has no time bound, and the first slice cannot end it

The gate's `pending` is asked again until `limits.gate_minutes` and then ends the run `partial`
(D 4.10, D 1356; S 3.5, 3.7). The survey's `pending` for a merge without its record, which revision 2
makes the common case at the cut, is asked again "as for any pending survey" (S 3.5, S 1068 to 1070),
and the prelude's relay repeats "until it does not" (`prelude.js` line 4401), with no bound of its
own. In a driven build the route names `deliver` meanwhile, so it ends. In the first slice
(B section 7, D-9) the `increment` frame is exclusive, so no batch can start beside the measuring
run and the clerk asks until its agent's own limits end it; B section 7 lists what the slice does not
do for speed but not this. **Change (1.1):** give the survey's `pending` the gate's bound (then
`partial`, with the line of S 8.3 row 41), and name the slice's case in B section 7.

### C2-7 (minor): the configuration page's meaning of `limits.stories_per_wave_run` is half the rule

S 6.2 (S 3640): "The size of a wave of the plan's view. It sizes no batch and holds no story back."
S 6.1 (S 3564 to 3571) and D 4.14 (D 1471) also give it as what an exclusive parent run starts at
once. Not a contradiction of the number, so minor; it is BMP-11's last trace. **Change (1.1):** add
"and, as in 1.0, the stories an exclusive parent run (`verify`, `feature`, `maintain`, `multi`)
starts at once".

### C2-8 (minor): stale sentences outside the rules

The body of SQ-14 still calls `held_module` row 10 (SQ lines 237 to 244) and the body of SQ-15 still
has a batch that took nothing end `done` and count toward the stop (SQ 247 to 253); both are
superseded by SQ's own revision tables (SQ 58, 59, 76, 77), but S cites `[SQ-14]` for row 11 (S 680).
B 8, "What would lengthen it", item 4 still names "how a merged pull request is recognised
(`rd-team-measure`)" as unread, which D 3.1 and `rd-tree` W7 now settle. **Change:** mark the two
bodies as superseded, as SQ-7's was, and drop the clause of B 8.

### An observation, not a finding

The lifted module rule for a story at the merge (D 5, D 1591 to 1593; R-MODULE `unmeasured`) means
that, when the host refuses a queued merge, that story writes again while another writer of its
module may be in flight. The documents name it; it is the same kind of exception as a story given
back (D 2.4, "A story that was given back ... no longer holds the modules it names"). Holding the
module rule for a story at the merge would not bring C1-1 back, I infer, because the story in flight
that holds the module never waits on the measure; the planner may weigh that.

## 6. Still open, in one list

- C2-1 (major): S 5.2 says the `wait` kind names no command and omits `args.pending`, against D 2.10,
  D 4.4 and S 4.3.
- C2-2 (major): B `rd-team-measure` W1 has the survey cut nothing, against D 3.1, S 3.3, 3.5, 6.5
  (T-CUT) and B `rd-measure` W11.
- Minors C2-3 to C2-8.
