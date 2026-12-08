# Confirmation 3: revision 3 of the design of release 1.1 (rolling story delivery)

An independent confirmer. I wrote neither the documents nor the reviews nor the earlier
confirmations. Everything below is about release 1.1; nothing here proposes a change to 1.0. Where
1.0's pages or code would change, the change is 1.1's. Written 2026-12-08, 01:48 CST.

`D` is `DESIGN.md`, `OD` is `OPEN-DECISIONS.md`, `S` is `SPEC-DELTA.md`, `B` is `BUILD-PLAN.md`,
`RR` is `REVIEW-RESPONSES.md`, `SQ` is `SPEC-QUESTIONS.md`. `V/` is
`next/plugins/vsdd-factory/py/vsdd/` in the 1.0 tree. "D 866" is a line of the document as it
stands now; "was" lines are of `before-revision-3/`. C2-n are the findings of
`reviews/confirm-2.md`.

## 0. What I read, what I did not, what I ran

**The tree.** `/Users/jmagady/dev2/vsdd-factory` at head `3478e6880`. `git diff --stat
d2e67039256a HEAD -- next rewrite/spec` prints nothing, so the code is the code the design, the
reviews and the two confirmations read.

**Read whole.** `reviews/confirm-2.md`. `RR`, section "Revision 3" (lines 141 to 232). The output
of `diff` between each of the six documents and its copy in `before-revision-3/`, and every changed
passage with the text around it.

**Read in part, beyond the changed passages.** `D`: the head note, 2.4, 2.5, 2.7, 2.8, 2.10, 3.1
whole, 3.3 (hand commits), 3.5, 3.7, the rows of 4.2 to 4.4, 4.10, 4.12 and 4.14 that the search
gave, 5 (the module row), 6.4, 11.2, 11.3 (its world list), Appendix B. `S`: part 0, 3.2 whole, 3.3
whole, 3.5 whole, 3.7 (the skeleton, 1335 to 1390), 3.8 (the counts), 3.9 (1505 to 1600), 3.10
(team use), 4.3 (the header and the rows that replace the wave rows), 4.14 (the take), 5.2 (the
status row), 6.1 and 6.2 (the rows of the limits touched), 6.5 (T-CUT), 6.7 (R-MODULE, R-RECORD,
R-MERGE, R-BOUND, R-VERIFY), 9.5 (the fixture). `B`: the head, and the cards `rd-locks`,
`rd-increments`, `rd-frontier`, `rd-gate`, `rd-admit`, `rd-measure`, `rd-modules`,
`rd-wf-increment`, `rd-tree`, `rd-story-end`, `rd-route`, `rd-team-measure`, `rd-proof-rolling`
(the fixture), `rd-spec` (the read-back); sections 7, 8 (item 4), 9.4 (D-2) and 9.5. `OD`: the
revision 3 note and the closing list. `SQ`: its three tables, the new section "Revision 3", and
the bodies of SQ-9, SQ-10, SQ-14, SQ-15, SQ-17, SQ-28, SQ-29.

**Searched** (with `grep`, over `D`, `S`, `B`, `OD` and `SQ`), for each earlier point, its own
terms: "names no command", "no command", `command: ""`, `args.runs`, `args.pending`, "with the
runs", every mention of the kind `wait` (C2-1); "cuts nothing", "cut nothing", "nothing cut",
"nothing is cut", "cuts no", "before the cut", "after the cut", "after its cut", "measures
nothing", "unmet precondition", "no run" (C2-2); "holds no `merged_sha`", "no `merged_sha`",
"never listed as a hand commit", "never measured as a hand commit", "never a hand commit", "never
among them", "as a hand commit", "unrecorded", "descop" (C2-3); "P3", "priority", "E1" (C2-4);
"unmeasured_stories", "unmeasured count", "delivered and not covered", "landed and not" (C2-5);
"as for any pending", "asks again", "asked again", "the same command again", "pending survey",
"gate_minutes", "first such answer", "--wait" (C2-6); "stories_per_wave_run", "sizes no batch",
"size of a wave" (C2-7); "row 10", "recognised", the SQ-14 and SQ-15 bodies (C2-8).

**Not read.** The rest of `D`, `S` and `B`; the six maps; the round-1 reviews and
`reviews/confirm-1.md` (not read again); `before-revision-1/` and `before-revision-2/` except one
search, to date the `rd-route` break row of C3-2.

**Code read** (1.0, to check the claims revision 3 rests on): `V/state/surveys/units.py` 215 to
262 (`descope`); `V/delivery/governed.py` 70 to 95 (line 82: `checks.descope_refusal`);
`V/delivery/checks.py` 50 to 53; `V/gates/gate_wave.py` 289 to 329 (`hand_of`);
`V/state/handcommits.py` 995 to 1035 (`_recorded_ids`: only `merged_sha` and `landed` count as
recorded, so a descoped story's merge is a hand commit in 1.0); `V/gates/planlib.py` 300 to 323
(`natural`, `priority`); `V/state/catalogue.py` 54 to 55; `V/policy/artifacts.toml` 95 to 109;
`V/state/artifacts.py` 780 to 816, 860 to 868 and 1338 to 1346 (an enum without `""` is required,
and a value outside it is refused); `V/delivery/local.py` 248 to 253; `V/delivery/pr.py` 604 to 609;
`next/workflow-lib/prelude.js` 4390 to 4414 (`relay`) and 4302 to 4312 (`step`'s budget check);
`V/state/surveys/steps.py` 370 to 385; `V/gates/jobs.py` 93, 98, 612 to 636 and 680 to 686; `V/config.py`
197 and 202 (`agents_per_run` 900, `gate_minutes` 60); the keys of
`P/schemas/survey.schema.json` and the `start` key of `run-record.schema.json`. The spec pages
`rewrite/spec/topics/prelude.md` and `prelude-steps.md`, searched for the relay's rule.

**Ran.** `date`, reads, `grep`, `sed`, `awk`, `diff`, `git log -1` and `git diff --stat` (both
read-only), and one `python3 -I -c` line that printed the property names of `survey.schema.json`
(no file written). No test, no build, no product command, no session. "I infer" marks what I
concluded and did not see run.

## 1. Verdict

**Confirmed.** Both majors of confirmation 2 (C2-1, C2-2) are closed in every document that speaks
of them, and so are the six minors (C2-3 to C2-8). Every claim about 1.0 that revision 3 rests on
held where I read the code. The revision changed nothing that no point asked for, beyond the
record notes and the same rule restated where the search found it. Of the ten rules the earlier
confirmations found restated most often, `S` and `B` say nine as `D` does; the tenth (what is held
back while the measure waits on a person) has one break row of `B` in a form older than revision 2
(C3-2, minor). Five new minors follow (C3-1 to C3-5); none needs the design's shape to change, and
none lets through anything 1.0 holds.

## 2. Confirmation 2's points

### C2-1 (major): the status page said the `wait` kind names no command — closed

`S` 5.2 now reads: "`wait` names the command `vsdd status --json --wait 100`; `args.runs` lists the
live rolling runs, `args.pending` the pending launches, and `args.reason` says why nothing more can
be launched" (S 2947 to 2949). It agrees with `D` 2.10 row 5 (D 752 to 754), `D` 4.4 (D 1311),
`S` 4.3's header (S 1947 to 1949) and its `wait` row (S 2045 to 2046), and the status schema's
enum (S 4327). `B` `rd-route` W2 now asserts the command and `args` with the pending launches
(B 1138 to 1141). The search finds "names no command" only in the two read-back lists (S 68,
B 1979); `command: ""` stands only in the retired `wave` stub's answer of kind `human` (S 1728),
which is right. No other sentence of any document gives the older form.

### C2-2 (major): the team-measure card had the survey cut nothing — closed

`B` `rd-team-measure` W1 now has the survey cut, store `unrecorded`, push the closure and answer
`pending` (exit 0), and a second survey of the same launch get the same run and cut nothing more
(B 1206 to 1211). That is `D` 3.1 "The cut" (D 958 to 965), `S` 3.3 "The cut" (S 817 to 825),
`S` 3.5 (S 1097 to 1102), T-CUT (S 3834 to 3839) and `B` `rd-measure` W11 and its break row
(B 689 to 691, 704). The search finds "cuts nothing" in `B` at 667 (`rd-measure` W1: a survey asked
again takes the open increment up) and 2281 (an unmet precondition), both right, and in the two
read-back lists. `SQ`'s three sentences of the older reading are marked: the revision 1 row
(SQ 57), the summary row of SQ-10 (SQ 23) and the body of SQ-10 (SQ 214 to 221). `D` 961 ("nothing
is cut" when an increment is open) and 963 (the history) are right.

### C2-3 (minor): the trailer test could name a descoped story — closed

The two tests now look for "a story of the cycle that is not descoped" in every place that states
them: `D` 3.1 (D 865 to 867, and the paragraph 884 to 893), `S` 3.3 (S 749 to 750, 768 to 772),
`S` 3.9 (S 1519 to 1524), `S` 4.4 (S 2080), R-RECORD (S 4016 to 4018). The flat sentences now carry
the exception: `D` 3.3 (D 1005 to 1008), `S` 3.1 (S 436 to 439), `S` 3.3 (S 765 to 766), `OD`'s
closing list (OD 343 to 347). `B` builds it (`rd-gate` W9 and its break row, B 570 to 573, 584 to
585; `rd-tree` W7, B 917). Places that name `unrecorded` without restating the tests point to
3.1 (`D` 4.2 row, D 1272; `D` 4.5 `_pending`, D 1324: "every story whose merge the span holds
without its record (3.1)"); I accept them as pointers. Against the code: `governed.py` line 82
refuses a story whose merge decision is stored `rejected`; `descope` closes the pull request
first and keeps the story when it cannot; and in 1.0 a merge that no closure records is a hand
commit (`_recorded_ids`), so "a hand commit, as in 1.0" holds.

### C2-4 (minor): the rolling proof's `E1` had a priority 1.0 refuses — closed

`E1` is `P2` with the highest story id in `D` 11.2 (D 2274 to 2282), `S` 9.5 (S 4611 to 4616) and
`B` `rd-proof-rolling` (B 1803 to 1807). "P3" stands only in the two sentences that say what the
first form was (D 2279, B 1805). `planlib.priority` and the enum read as the documents say. See
C3-4 for a neighbouring gap the planner saw.

### C2-5 (minor): two tables of D stated the count without the stories at the merge — closed

`D` 4.14 (D 1523) and `D` 10.1 (D 2171) now count the stories at the merge. Every other statement
of the count in `D`, `S`, `OD` and `B` names them, or states what follows from the bound (OD 229,
`D` R2 at D 2418).

### C2-6 (minor): the survey's `pending` had no time bound — closed as asked; see C3-1

The rule is written once (`D` 3.1, D 894 to 910) and said where the pages speak of the survey's
wait: `D` 4.3 (D 1285), 4.10 (D 1410), 4.12 (D 1450); `S` 3.3 (S 774 to 781), 3.5 (S 1103 to 1107,
1179 to 1182), 3.7 (S 1358 to 1362), 5.3 (S 3151 to 3153), R-RECORD (S 4016 to 4017), 7.8 (S 4345),
8.3 rows 41 and 54 (S 4516, 4529); `B` `rd-measure` W12 and its break row (B 692 to 701),
`rd-wf-increment` (B 850 to 853, 869 to 872, 877 to 878), section 7 (B 2083 to 2093), D-2 (B 2259),
9.5 (B 2282). No document states the survey's wait without the bound (S 1100 to 1101 keeps "the
clerk asks again, as for any pending survey" and the next bullet bounds it). The reasons hold in
the code: the relay repeats a `pending` answer "until it does not" (`prelude.js` 4401); 1.0's
survey `pending` is a job's (`steps.py` 381), and a job ends at `limits.gate_minutes`
(`jobs.py` 624 and 686); the run record has `start`. The rule needs no key, field or schema. What
it does not say is how often the survey is asked while it waits: C3-1.

### C2-7 (minor): the configuration page gave half the meaning of `stories_per_wave_run` — closed

`S` 6.2 (S 3690) and the configuration sample of 5.4 (S 3290) give both halves, as `D` 4.14
(D 1525), `S` 6.1 (S 3614, 3618 to 3621) and `SQ` do.

### C2-8 (minor): stale sentences outside the rules — closed

The bodies of SQ-14 and SQ-15 are marked superseded where they stand, with what stands (SQ 264 to
271, 283 to 290), and `SQ` has a revision 3 table (SQ 82 to 94). The SQ-14 note agrees with `D` 2.4
(row 11 is `held_module`, row 8 `stalled`, row 10 `held_integration`: D 343 to 346). The SQ-15 note
agrees with `D` 2.8 (D 610 to 617) and R-DRIVER. `B` section 8 item 4 drops the clause
(B 2187 to 2190), and `D` Appendix B drops the same clause (D 2509).

### The observation of confirmation 2 (the module rule lifted at the merge)

Not changed, with a reason. The reason is true against the documents: the exception is named in
`D` 2.4 (D 359 to 362), `D` 5 (D 1645 to 1647) and R-MODULE's `unmeasured` (S 3969).

## 3. What the planner saw and did not change

- **`A2` and `A3` have no priority in the fixture.** True that no point named it. The gap is real
  (C3-4).
- **The bodies of SQ-17 and SQ-28.** For SQ-28 the reason holds: the revision 1 table settles it
  (SQ 62). For SQ-17 it does not: no row of any revision table names SQ-17. Its stale "eleven
  states" (SQ 312) is harmless in itself, but its reading predates the state `merging`, which the
  counts it chose do not place (C3-5).
- **The team summary of S 3.5.** True that no point named it. It disagrees with S 8.3 row 41 and
  the skeleton, and revision 3 widened the disagreement to the survey's end (C3-3).

## 4. Did the revision break anything

Each document against `before-revision-3/`: `D` 85 changed lines, `S` 103, `B` 101, `OD` 13, `SQ`
49, `RR` 93 (a section appended; nothing earlier changed). I read every changed passage.

- **Asked for, and level with the rest.** The changes listed in section 2. Each new sentence about
  the descoped story, the survey's bound and `E1` agrees with the sentence of `D` 3.1 or 11.2 it
  restates and with the code.
- **Not asked for by name, and of the same rule.** `B` `rd-route` W2; `SQ`'s rows and notes; `S`
  3.1, 3.9, 4.4 and the configuration sample; `OD`'s closing list; `D` Appendix B; the record notes
  in each head (D 21 to 32, D 109 to 120, S 58 to 71, B 28 to 41, OD 29 to 37, SQ 82 to 94). The
  `OD` clause adds no decision and changes no recommendation; it records a 1.0 behaviour in the
  owner's list of principles, which the owner can overrule as the list says (OD 328 to 330).
- **Disagreements a changed sentence makes.** One: `S` 3.5's survey bullet now ends the run "with
  the summary of 'A gate that answers `pending`'" (S 1107), which on a team meets the team
  bullet's other summary (C3-3). None with a decision of `OD` or a rule elsewhere in `D`.
- **No unit, edge, level or estimate moved** (`B` 3.1 to 3.4 have no changed line).

## 5. The ten rules, once more

| Rule | `D` | `S` | `B` | Agree? |
|---|---|---|---|---|
| The frontier's readiness rule | 2.4 (D 309 to 368) | 3.2 (S 525 to 549, 582 to 625) | `rd-frontier` W1, W8, W10, W11 (B 457 to 472, 485 to 486) | Yes |
| The base a story is cut from | 2.5 (D 404 to 449) | 3.2 (S 629 to 659) | `rd-frontier` W3 (B 474 to 479); `rd-admit` W5 and its row (B 628 to 629, 1430) | Yes |
| What an increment is, when one is cut | 3.1 (D 833 to 965) | 3.3 (S 728 to 825) | `rd-increments` (B 392 to 428); `rd-measure` W1, W4, W11, W12 (B 666 to 699); `rd-gate` W2 (B 557 to 560) | Yes |
| What is held back while red (and held) | 3.5 (D 1076 to 1117) | 3.3 (S 838 to 863); R-MERGE (S 4024) | `rd-frontier` W3, W10 (B 474 to 477, 466 to 468); `rd-route` break rows (B 1174) | No: C3-2 |
| The bound and what it counts | 0 (D 142); 2.7 step 5 (D 497 to 501); 3.7 (D 1162 to 1189); 4.14 (D 1523) | 3.3 (S 893 to 911); 6.1, 6.2 (S 3642 to 3645, 3714 to 3718); R-BOUND (S 4055 to 4059) | `rd-frontier` break rows (B 497 to 502); `rd-locks` W9 (B 335 to 339) | Yes |
| The atomic claim | 2.7 (D 476 to 531) | 4.14 (S 2431 to 2450) | `rd-locks` (B 286 to 292, W8 and W9 at 334 to 339) | Yes |
| The status answer's kinds, `wait` among them | 2.10 (D 742 to 760); 4.4 (D 1311); 4.13 (D 1497) | 4.3 (S 1935 to 1958, 2045 to 2046); 5.2 (S 2947 to 2949); 7.8 (S 4327) | `rd-route` W2, W4, W12 (B 1138 to 1144, 1155 to 1156) | Yes |
| When a story's records are pushed on a team | 6.4 (D 1731 to 1738); 4.7 (D 1380); 3.1 (D 914) | 3.10 (S 1686 to 1691); T-CUT (S 3838 to 3839) | `rd-story-end` W6 (B 1110 to 1113); `rd-team-measure` W1, W6 (B 1206 to 1216) | Yes |
| What the module rule holds | 2.4 row 11 and rules (D 346, 390 to 396); 2.7 step 4 (D 494 to 496); 5 (D 1640 to 1647) | 3.2 (S 598, 619 to 625); R-MODULE (S 3964 to 3969) | `rd-modules` (B 765 to 771); `rd-locks` W9 (B 338 to 339); `rd-frontier` W4 (B 480 to 484) | Yes |
| What lets `verify` start | 3.7 (D 1190 to 1196) | 3.3 (S 912 to 915); the routes' `verify` row (S 2061 to 2065); R-VERIFY (S 4069 to 4073) | `rd-measure` W6 (B 675 to 677); `rd-route` W7 (B 1148) | Yes |

The one disagreement is C3-2.

## 6. Nothing weaker than 1.0

No change of revision 3 lets through anything that 1.0's gates, walls or guards hold today. The
descoped story's merge becomes a hand commit of the span, measured by the round and listed for the
reviewers to account for, which is exactly what 1.0 does with a merge no closure records
(`_recorded_ids`; `hand_of`), and a story that is not descoped still makes the measure wait. The
survey's time bound ends a run `partial` with nothing measured: the increment stays open, its
`unrecorded` list stands, no story becomes covered, and `verify` cannot start while an increment
is open (D 3.7), so the bound shortens a wait and passes nothing. The bound uses 1.0's own
`limits.gate_minutes`, adds no key, and changes no wall or guard. `E1`'s priority, the counts of
4.14 and 10.1, the configuration text and the stale sentences are words and a fixture, not rules
of the tool.

## 7. New findings

### C3-1 (minor): the wait for a merge without its record has a bound but no pace

**Where.** `D` 3.1 (D 894 to 910) and 4.10 (D 1410: the gate "asked again, as it does for a job
still running"); `S` 3.3 (S 774 to 781), 3.5 (S 1100 to 1107, 1173 to 1176), 3.7 (S 1372 to 1376),
3.9 (S 1524 to 1527: the gate "answers exit 0 with `pending` ... starts no job"); `B` `rd-measure`
W12 (B 692 to 699) and section 7 (B 2083 to 2093).

**Problem.** Nothing says that a call which finds a merge without its record waits before it
answers. A running job's call does: `steps.py` 370 passes `clamp_wait(ctx.inv.wait)` (the call's
`--wait`, at most 540 seconds, 100 when none is given: `jobs.py` 93, 98, 630 to 636) before it
prints `pending`, so the clerk asks a running job a few times an hour. The survey's `pending` for a merge without its record is no job, so I infer that it
answers at once, and the clerk, told to "repeat until it does not" (`prelude.js` 4401), asks again
back to back, in one agent, for `limits.gate_minutes` (60). At the gate each new ask is a new
clerk relay of the script. **Failure, I infer.** In the first slice (B section 7) a merge stands
without its record; the survey's clerk calls the survey hundreds of times in one context; its own
limits end it before the hour; the relay returns `ok: false` twice; the skeleton returns `blocked`
with no checkpoint (S 1353 to 1354), and the run that the first call began keeps the increment
scope until it goes stale: the case revision 3 meant to remove (D 908 to 910).

**Change (1.1).** In `D` 3.1, and where `S` 3.3, 3.5 and 3.9 and `B` `rd-measure` W12 restate the
wait: while a merge stands without its record, the survey call and the gate call re-read the story
closures for their `--wait` seconds and answer `pending` only at the end of that window, as a
running job's call does; the host is asked once a call.

### C3-2 (minor): a break row of `rd-route` forbids a batch that `D` requires under `held`

**Where.** `B` `rd-route`, break rows (B 1174): "A batch named while the increment waits on a
person." Unchanged since the first draft (`before-revision-1/BUILD-PLAN.md` 984).

**Against.** Revision 2 has a story at the merge taken in every state: `D` 3.5, the `held` row
(D 1093: "a story at the merge is taken again for its delivery"); `D` 4.3 `story_takeable`
(D 1293: "in every integration state"), so route row 4 names `deliver` (D 749 to 751); `S` 3.3
(S 857); R-MERGE (S 4024); `S` 8.3 row 41 (S 4516: "taken ... while the increment is red or
held"); `B` `rd-frontier` W10 (B 467 to 468: "The same in `held`"). Upkeep, too, makes
`story_takeable` hold in any state (D 1293).

**Problem.** Read as written, the row makes a route that names `deliver` while the increment is
`held` a fault, and `rd-route` has no world with a story at the merge under `held`. A builder who
guards the route by the state would hold the story's record back until a person acts, which
R-MERGE forbids.

**Change (1.1).** Write the row "A batch named for a planned story while the increment waits on a
person (a story at the merge, and owed upkeep, are still named: 3.5, 4.3)", and give the card one
world: `held`, a story at the merge, `next` is `deliver`.

### C3-3 (minor): two summaries for a measure whose wait ran out on a team

**Where.** `S` 3.5's team bullet (S 1208 to 1211): a run that outlasts the wait for a merge
another clone holds ends `partial` with "A merge without its record: <ids>." and each holder.
Against: `S` 8.3 row 41 (S 4516: "in any mode", the sentence "Increment <I> measured nothing: the
merge of <ids> is on <branch> and is not recorded. /vsdd-factory:deliver adopts it."); the
skeleton's two ends, which have no team form (S 1358 to 1362, 1372 to 1376); `S` 3.5's survey
bullet, which since revision 3 ends "with the summary of 'A gate that answers `pending`'" (S 1107);
`B` `rd-wf-increment`'s red-first world (B 869 to 871).

**Problem.** Two pages laid in from `S` give two summaries for one end, and the script follows one
of them. The row-41 advice is also untrue in this clone for a story another clone holds: such a
story is `in_flight` here (D 2.4 row 3, D 338) and the holding clone adopts the merge (T-CUT,
S 3840 to 3844).

**Change (1.1).** Give row 41 and the skeleton's two ends the team form of `S` 3.5 for a story
another clone holds (its holder named, and "that clone's next sync" as the advice), so that the
table, the page and the script say one thing.

### C3-4 (minor): the rolling proof's fixture names no priority for three stories

**Where.** `D` 11.2 (D 2262 to 2274), `S` 9.5 (S 4600 to 4611), `B` `rd-proof-rolling`
(B 1799 to 1804): priorities are given for `A1`, `B1`, `B2`, `H1`, `D1`, `F1` to `F5` and `E1`; not
for `A2`, `A3` or the scaffold chore.

**Problem.** 1.0 refuses a story file without a priority: the value list of
`V/policy/artifacts.toml` line 107 holds no `""`, so `_required_key_missing` makes it required
and the check answers "priority is required" (`V/state/artifacts.py` 862 to 868, 1338 to 1342). A
chore is a story kind (line 100). The fixture as written does not load. `E1`'s place is not at
risk: it has the highest id, so it is last whatever the other three are given.

**Change (1.1).** Name their priority (for example `P1`, as `A1`) in the three documents.

### C3-5 (minor): the frontier's counts do not place the state `merging`

**Where.** `S` 3.8 (S 1454 to 1461): six counts; "`held` counts the states `held_request`,
`held_integration` and `held_module`; a story that is `unplanned` is listed and counted in none";
the schema (S 4311); `D` 4.12 (D 1441); SQ-17 (SQ 310 to 314, written when `D` 2.4 had eleven
rows). `D` 2.4 row 5 (D 340) added `merging` in revision 1.

**Problem.** A `merging` story is in no count and no sentence says so, so `rd-status`'s world "the
counts by state against the frontier's" (B 731) has no answer to test against for it.

**Change (1.1).** Say in `S` 3.8, the schema's description and SQ-17 where `merging` is counted (in
`held`, or in none, as `unplanned`).

### Observations, not findings

- After the survey's bound ends a run `partial`, the measure is still due, so the route names
  `increment` again. When the story waits on a person's `merge.<id>`, I infer that the driver
  stops after two such runs with "two runs in a row made no progress" (about two hours at the
  default), and names the runs and not the decision, which the skill told the person when it
  opened (D 790 to 791). Bounded, and of the same kind as 1.0's stop; the planner may weigh it.
- The bold headings of `S` 3.1 (S 436) and `OD`'s closing list (OD 343) still say "never measured
  as a hand commit" and the body now gives the exception. A reader is not misled, because the
  next sentence says it.

## 8. Still open, in one list

- C3-1 (minor): no pace for the wait on a merge without its record (D 3.1, 4.10; S 3.3, 3.5, 3.9;
  B `rd-measure` W12, section 7).
- C3-2 (minor): `B` `rd-route`'s break row "A batch named while the increment waits on a person"
  against D 3.5, D 4.3 and R-MERGE.
- C3-3 (minor): `S` 3.5's team summary against `S` 8.3 row 41 and the skeleton.
- C3-4 (minor): no priority for `A2`, `A3` and the scaffold chore in the rolling proof's fixture.
- C3-5 (minor): the state `merging` counted nowhere in the frontier's counts.

No blocker and no major is open.
