# Rolling story delivery: the specification of release 1.1, as a delta against 1.0's pages

Status: a specification of the first release after 1.0. It changes nothing in 1.0. No page of
`rewrite/spec` is touched by it: every text below is laid into those pages when 1.0 is published and
the build of 1.1 opens. It specifies `DESIGN.md` beside this file and redesigns nothing. Where the
design is silent or says two things, the question stands in `SPEC-QUESTIONS.md` beside this file and
the reading chosen here is marked `[SQ-n]`. Where a decision of `OPEN-DECISIONS.md` would change a
text, the text is written for the recommended way and marked `[OD-n]`; part 12 names the sentences
the other way would change.

## 0. Reading notes

**Revision 1 (2026-12-07).** This delta follows `DESIGN.md` as revised after the three reviews of
round 1 (`reviews/`; `REVIEW-RESPONSES.md` has each finding and where it is answered). The pages
whose rule changed were rewritten where they stand: parts 3.1 to 3.7 and 3.9, 4.2, 4.3, 4.14, 4.16,
4.17, 5.3 (the admission), 5.7 (the hotfix, the resume page), 6.1, 6.5, 6.7, 7.2 to 7.7, 8.2, 8.3,
9.4 to 9.6, 10 and 12. Where a page of part 4 or 5 that was not rewritten restates one of these
rules in passing, the rewritten page is the rule, and `rd-spec` (the build plan's unit that lays
the pages in) brings the sentence level; a search for "landed since", "target head", "longest
prefix", "two runs", "eleven states" and "since the pass before" finds such sentences. The delta as
it stood is under `before-revision-1/`. Step X3 of 1.0's cutover moves `next/` to the repository's
root before 1.0.0 is released, so every `R/next/...` path named here is at the root on the first
day of 1.1; `rd-spec` writes the paths once.

**Revision 2 (2026-12-08).** This delta follows `DESIGN.md` as revised after the confirmation of
revision 1 (`reviews/confirm-1.md`; `REVIEW-RESPONSES.md`, "Round 2"). Four rules changed and
their pages were rewritten where they stand: a story at the merge, which is counted by the bound
and held by nothing of the measure, with the list `unrecorded` a measure keeps (parts 3.1 to 3.5,
3.8 to 3.10, 4.2, 4.14, 5.3, 5.7, 6.1, 6.2, 6.5, 6.7, 7.1, 7.2, 7.6, 8.1, 8.3, 9.5, 9.7); a story
the asker holds and the bound (3.2, 3.4, 5.3, 6.7); `increments.due` with the asker (3.3, 3.5,
4.2, 4.14, 6.7); a launch whose survey took nothing (3.1, 3.4, 4.3, 6.7, 7.7, 8.3). The check
table gains one row, R-MERGE, and holds twenty-seven. One closed list of a shipped schema is
named (the verdict's `perimeter`: 6.6, 7.8). The risks page (5.7) is brought level with the
design's section 12, which it had not followed since revision 1.

The sentences that revision 1 had changed in the design and left in their old form here were
brought level, each where it stands. The search that finds a sentence of that kind is wider now,
and `rd-spec` runs it as its read-back, over this delta and over the pages as laid in: beside the
six phrases above, "Eleven points", "OD-1 to OD-11", "RD1 to RD8", "eight generated", "seventeen
rows", "twenty-six", "nothing is cut", "next delivery adopts", "opened no run", `stories_per_run`
given as `limits.batch_agents` for an exclusive frame, "scenarios due at the head", "`merged_sha`
lies in the span", `held_module` called row 10, `stalled` called row 7, and `local/driver.json`
outside the sentence that reads 1.0's file. Run over this file as it stands, the search finds
each of these phrases only in this paragraph ("opened no run" once more, in a check of the
rolling proof, where it says what it means).

What was read for this revision, and what was not. Whole, or all but a few lines: parts 0 to
3.5, 3.9, 4.2, 4.14, 4.17, 5.4, 6.1, 6.5, 6.7, 7.4 to 7.8, 8.3, 9.5 to 9.7, and the package
entries of 10.2. In part, at the passages a search for the changed rules gave: 3.6 to 3.8, 3.10,
4.3, 5.3, 5.6 to 5.8, 6.2 to 6.4, 6.6, 7.1 to 7.3, 8.1, 8.2, 11 and 12. Not read again: 3.11,
3.12, 4.1, 4.4 to 4.13, 4.15, 4.16, 4.18, 4.19, 5.1, 5.2, 5.5, 9.1 to 9.4, 10.1, 10.3; they were
searched for the phrases above and for the changed rules (`unmeasured`, `take_stories`,
`increment_due`, `empty_launches`, `nothing_taken`, "at the merge", "adopts", T-CUT), and each
hit was read and, where it stated an old rule, changed. A sentence of those parts that restates
a changed rule in words the search does not hold is the read-back's to find. The delta as it
stood is under `before-revision-2/`.

**Revision 3 (2026-12-08).** This delta follows `DESIGN.md` as revised after the confirmation of
revision 2 (`reviews/confirm-2.md`; `REVIEW-RESPONSES.md`, "Revision 3"). One sentence still
stood in the form it had before revision 1 and is brought level: the status page said that the
`wait` kind of `next` carries no command and left out `args.pending` (part 5.2). Three rules
the design now states are said where this delta speaks of them: the two tests for a merge
without its record skip a descoped story (3.1, 3.3, 3.9, 4.4, 6.7 R-RECORD); the survey's `pending`
for such a merge ends when `limits.gate_minutes` have passed since the run began, and the run
then ends `partial` (3.3, 3.5, 3.7, 5.3, 6.7 R-RECORD, 7.8, 8.3 rows 41 and 54); the rolling
proof's `E1` is `P2` and last in the order (9.5). The worlds of the first two are named in 9.7. The meaning of `limits.stories_per_wave_run`
is given whole in the configuration keys and in the sample (5.4, 6.2). The read-back's list
gains two phrases, "names no command" and "cuts nothing": run over this file as it stands, the
search finds each of the two only in this paragraph. Read for this revision: in every part, the
passages a search for each finding's terms gave; no part was read whole again. The delta as it
stood is under `before-revision-3/`.

**Short forms.** `R/` is the repository of the 1.0 rewrite. `S/` is `R/rewrite/spec/`. `P/` is
`R/next/plugins/vsdd-factory/`. `V/` is `P/py/vsdd/`. A bare `topics/...`, `commands/...`,
`workflows/...`, `tables/...`, `records/...`, `schemas/...`, `packaging/...`, `rules/...` is a page
under `S/`. D-section numbers ("D 2.4") are sections of `DESIGN.md`.

**The tree read.** `R` at head `255f0f1497fc`, branch `rewrite/v1`. `R/rewrite/spec` and `R/next` are
byte for byte what the design and the six maps read at `d66579128a91` (a `git diff --stat` between
the two heads is empty for both folders, and neither holds an uncommitted change). Line numbers are
of that state.

**Read whole.** Both files of the owner's words as relayed; `DESIGN.md`; `OPEN-DECISIONS.md`; the six
maps. Of `S/`: `README.md`; `workflows/wave.md`; `commands/gate-wave.md`, `story-new-fix.md`,
`plan-schedule.md`, `lock-release.md`, `status.md`; `topics/waves.md`, `wave-script.md`,
`run-lock.md`, `status-report.md`, `briefing.md`, `prelude-run-stories.md`, `story-admission.md`,
`team-use.md`; `records/lock.md`, `run.md`, `closure.md`; `skills/drive.md`; `config/limits.md`;
`tables/preconditions.toml`, `routes.toml`, `limits.toml`, `team-delivery-more-checks.toml`.

**Read in part** (the lines named): `workflows/story.md` 1 to 45; `topics/team-claims.md` 20 to 99;
`tables/work-claim-scopes.toml` 30 to 94; `tables/config-keys.toml` 296 to 375; `decisions-later.md`
1 to 80; `registry.d/d33.toml` 1 to 125; `registry.toml` (its head and eleven entries); the heads of
`schemas/lock.schema.json` and `run-record.schema.json`; `packages/M4.md` 1 to 50;
`packaging/proof-team.md` 1 to 24 and 150 to 172; `topics/decisions-built.md` 1 to 40;
`commands/survey.md` 8 to 40; `tables/callers.toml` 1 to 18; and the passages that name a wave in
`topics/verdicts.md`, `convergence.md`, `amendments.md`, `human-stops.md`, `worktrees.md`, `gates.md`,
`computed-status.md`, `stored-and-derived.md`, `workflow-shape.md`; `workflows/verify.md`, `multi.md`,
`plan.md`; `commands/gate-plan.md`, `checkpoint.md`; `tables/identifiers.toml`, `step-methods.toml`,
`methods.toml`; `packaging/proof-team-run.md`, `proof-greenfield.md`, `proof-brownfield.md`;
`rules/tests-first.md`.

**Read at the line a search gave, and no further.** Every other file of `S/` that holds the word
"wave" (162 files hold it; 663 lines): the line itself was read, not the page. For such a page the
quoted text is the line as it stands in the file, and a sentence that runs on to a line this writer
did not read is cut with "…". Whoever lays the text in reads the sentence whole first.

**Not read.** The product code: every statement about a function is the design's or a map's and is
not repeated here as this writer's own. The tests, the proofs' judges and scripts. `rewrite/history`
and the blueprint. The eighteen pages of `S/conflicts/` and `source-index.json`. The bodies of the
schemas other than the two heads named. `tables/walls.toml`, `decision-kinds.toml`, `roster.toml`,
`event-types.toml` beyond the lock lines. Every page of `S/` that does not hold the word "wave": a
page that depends on the rule without naming it is therefore not in this delta. That is the limit of
the method, said once here (part 11.4 names what would find such a page).

**Ran.** Reads and searches only (`grep`, line prints, `wc`, `ls`, `git rev-parse`, `git status`,
`git diff --stat`). No test, no check, no product command, no session.

**How a change is written.** For a page of 1.0 that changes: its path; under **GOES**, each sentence
or table row that leaves, quoted exactly, with its lines; under **STANDS**, the text that takes its
place, in the page's own sections. For a new page: the whole page, with its registry entry. A
refusal or an answer a person or an agent reads is given word for word with its exit status; a text
of 1.0 that 1.1 reuses unchanged is named by its code and not retyped, because this writer did not
read its words in the code. A sentence that becomes false is replaced where it stands; no page gains
a closing section for this decision `[SQ-4]`.

**The words.** As in D 0: delivered, plan member, predecessor, ready, in flight, batch, increment,
integration measure, covered head (`G`), wave (a group of the plan's view), legacy plan, rolling run
(a run of `deliver`, `increment` or the standalone `story`), exclusive run (every other locking run).
The names `deliver`, `increment` and `I-NNN` are written throughout under `[OD-3]`.

**The decision's number.** The last decision in the tree read is D42. This delta writes the new
decision as **D43** `[SQ-1]`.

**The packages.** The registry asks a package of every built thing. The design names none. This
delta cuts nine, `RD1` to `RD9` `[SQ-2]`; part 10 has them.

## 1. Every page, in one list

**New pages (16, and nine generated package pages).**

| Kind and id | File | Part |
|---|---|---|
| `topic:rolling-delivery` | `topics/rolling-delivery.md` | 3.1 |
| `topic:frontier` | `topics/frontier.md` | 3.2 |
| `topic:increments` | `topics/increments.md` | 3.3 |
| `workflow:deliver` | `workflows/deliver.md` | 3.4 |
| `workflow:increment` | `workflows/increment.md` | 3.5 |
| `topic:deliver-script` | `topics/deliver-script.md` | 3.6 |
| `topic:increment-script` | `topics/increment-script.md` | 3.7 |
| `command:frontier` | `commands/frontier.md` | 3.8 |
| `command:gate-increment` | `commands/gate-increment.md` | 3.9 |
| `command:story-checkpoint` | `commands/story-checkpoint.md` | 3.10 |
| `schema:increment-gate-data` | `schemas/increment-gate-data.schema.json` | 7.1 |
| `schema:frontier` | `schemas/frontier.schema.json` | 7.2 |
| `schema:story-checkpoint-result` | `schemas/story-checkpoint-result.schema.json` | 7.3 |
| `table:rolling-checks` | `tables/rolling-checks.toml` | 6.7 |
| `topic:risks-rolling` | `topics/risks-rolling.md` | 5.7 |
| `packaging:proof-rolling` | `packaging/proof-rolling.md` | 9.5 |
| `packages/RD1.md` to `RD9.md` (generated from the registry file) | `registry.d/d43.toml` | 10 |

**Pages that leave (3).** `commands/gate-wave.md` (its text moves to `commands/gate-increment.md`),
`topics/wave-script.md` (the stub needs no skeleton page), `schemas/wave-gate-data.schema.json`
(renamed). Their registry entries leave with them (part 10) `[SQ-24]`.

**Pages rewritten whole (3).** `workflows/wave.md` (the retired stub), `topics/waves.md` (the view),
`tables/team-delivery-more-checks.toml` row T-WAVE (replaced by T-ROLL and T-CUT).

**Pages that state the rule "a wave closes before the next opens" (map proofs-pages-and-methods
1.11): 22 files.** Part 4, one by one; part 11.2 lists them again with what each says in 1.1.

**Pages that depend on the rule or use the wave as a unit (the same map, 1.12).** Part 5, by group,
every file and every line.

**Pages that hold the word and do not change.** The lines that name a wave of the rewrite's own
build ("plan widen/wave-<n>", "wave 3 of the widening", the finding ids `WB-gate-wave-5` and
`WB-wf-wave-3`): `commands/survey.md` 95 and 128, `commands/checkpoint.md` 66, 123 and 130,
`commands/checkpoint-brief.md` 25, `commands/gate-release.md` 49, `commands/doctor.md` 42,
`commands/env-start.md` 71, `commands/status.md` 67, `topics/verdicts.md` 90, `topics/worktrees.md`
99 and 105, `topics/status-report.md` 72, `topics/survey-at-a-hub.md` 8 and 24,
`topics/information-walls.md` 77, `topics/spikes.md` 85, `topics/walled-findings.md` 47,
`rules/auto-allow.md` 18, 203 and 204, `tables/decision-kinds.toml` 46, `packaging/tests-python.md`
33 and 35, the three `topics/platform-proven*.md` pages, and all of `decisions-later-2.md`'s wave
lines. The lines that name the old plugin's wave files (`topics/importer.md` 51, 160 and 165,
`topics/templates.md` 38, `topics/compaction-and-cold-start.md` 67, `topics/stored-and-derived.md`
23 "old:" half, `topics/seams-state.md` 71 "old" half, `rules/tests-first.md` 116 "The old …"
half). The eighteen pages of `conflicts/` and `source-index.json`, which record and index and are
not rewritten. The text of a decision as the owner gave it (`decisions.md` D4 line 59, D9 line 105,
D19 line 192; `decisions-later.md` D33 line 70): a dated line is added under each (part 2.2), the
words stay.

## 2. The decision

### 2.1 The entry (new text; appended to `decisions-later-2.md` after D42)

```
### D43

- **Question.** Should stories be delivered rolling, each one starting the moment every story it
  depends on is delivered, in place of wave by wave, where a whole wave finishes before the next
  starts?
- **Decided.** Yes, as relayed on 2026-12-07, for the first release after 1.0, in the owner's words "it needs
  to be a full fast follow after 1.0 is publish. go with A, fully document it and spec in full, then
  as soon as 1.0 ships, this becomes 1.1 Immediately." In eight clauses.
  1. A story starts when every story it depends on is delivered, whatever wave the plan gave it, in the
     owner's words "a task should start the moment everything it depends on is merged, whatever its
     wave. The critical path is then the longest dependency chain (14 tasks), not 16 waves each
     waiting on its slowest task."
  2. "The lead keeps as many tasks in flight as capacity allows. They run in batches of up to 16
     tasks, one workflow per batch, several batches side by side. Sixteen is the workflow tool's own
     cap on agents running at once." A batch is sized by the agents it runs at once, children
     included, and is never wider than sixteen.
  3. "Inside a batch each task goes through v1's stages independently, so a slow task never holds up
     another."
  4. "The lead loops: land every task whose pull request is green and reviewed, refresh Ready on the
     project, admit whatever just became ready, launch the next batch."
  5. "Starting a task is an atomic claim, so several batches, or later several tabs, can never take
     the same task."
  6. "The integration check on develop runs after each batch of landings; what it finds becomes fix
     tasks."
  7. What stays as in 1.0: the stages of a story, the red gate and the green gate, the review to
     convergence, the evidence, the delivery at the reviewed head, every wall. Nothing 1.0 measures,
     reviews, records or refuses is weaker.
  8. Nothing of it enters 1.0. It is release 1.1, and its build starts when 1.0 is published.
- **Written under a recommendation until the owner rules.** Thirteen points are the owner's and are written under
  the recommendation given for each: whether a plan still names waves (as a view that holds nothing
  back); what a red integration measure stops (what depends on what is red; everything else is cut
  from the last head that converged; at the cap, a full stop); the names (`deliver`, `increment`); a
  cycle 1.0 planned (it keeps its wave order until planned again); no wave-by-wave switch for a new
  plan; a story whose dependency is descoped (stalled, named, put to a person); stories that write
  one module (they name their modules and are never in flight together); when a story's records are
  pushed on a team (at the story's own end); a story begun on a head that later proves red (its own
  decision, as in 1.0); the release gate's hidden-scenario sample; the defaults of the five new
  limits, with "sixteen" read as agents; whether "refresh Ready on the project" is the tool's
  frontier alone or also a host's project board (the frontier alone); and three things a person
  meets that follow from several batches being live at once (the bare lock release asks for a
  run, a batch that died in a live session holds its stories until it is released, a story the
  host is merging is asked again at intervals). Each is answered under this decision with its
  date.
- **What the answer changes.** Without it a cycle is built as 1.0 builds it: its length is the number
  of waves, each as long as its slowest story. With it the length is the longest dependency chain
  and the capacity. It adds two workflows (`deliver`, `increment`), retires one (`wave`), adds two
  commands (`vsdd frontier`, `vsdd story checkpoint`), puts one gate in place of another
  (`increment` for `wave`: the names stay eleven), and adds one measured unit (the increment,
  `I-NNN`), five limits, one story key (`modules`) and nine build packages, RD1 to RD9. The whole of it is [[topic:rolling-delivery]].
```

The sentence "as relayed on 2026-12-07" stands until the owner has said in the lead session that the
relayed words are theirs; the entry then carries the date of that word, as every decision carries its
date. 1.0's decision pages address the owner as "you" ("in your words"); this entry says "the
owner" and is put in the page's form when it is laid in.

### 2.2 Lines added under earlier decisions

A decision's own words are not rewritten (`decisions-later.md`, lines 10 to 12: "A later answer to a
point a decision left open is added under that decision, with its date"). Added, each as the last
bullet of its entry:

- `decisions.md`, D4: "- **Changed by D43 (release 1.1).** The measure of prompts is taken over one
  build of rolling batches, not over one wave ([[packaging:proof-greenfield]])."
- `decisions.md`, D9: "- **Changed by D43 (release 1.1).** The middle perimeter is the increment:
  what landed between two integration measures. The three looks at every change stand
  ([[topic:convergence]], [[topic:increments]])."
- `decisions.md`, D19: "- **Changed by D43 (release 1.1).** Gaps are batched at the stall, not once
  per wave: one amendment run covers every open gap when no rolling run is live and no story is
  ready ([[topic:amendments]])."
- `decisions-later.md`, D33: "- **Changed by D43 (release 1.1).** Clause 4's 'story, wave or
  specification change' reads 'story, integration measure or specification change': a batch takes
  story claims only, and the clone that measures holds the `cycle` claim ([[topic:team-claims]])."

### 2.3 `topics/decisions-built.md` (a new section after "## D36")

```
## D43

Rolling delivery, release 1.1: [[topic:rolling-delivery]] end to end. The ready rule and the atomic
admission are [[topic:frontier]] (packages [[package:RD1]], [[package:RD2]]); the integration measure
is [[topic:increments]] and [[command:gate-increment]] ([[package:RD3]]); the two workflows are
[[workflow:deliver]] and [[workflow:increment]] ([[package:RD4]], [[package:RD5]]); what a person
reads is [[topic:status-report]] and [[command:frontier]] ([[package:RD6]]); a team and a hub are
[[topic:team-claims]] and [[workflow:multi]] ([[package:RD7]]); the proofs are
[[packaging:proof-rolling]] and the three proofs of 1.0 played again ([[package:RD8]]); the switch
from the wave path, its retirement and the upgrade of a project 1.0 drove are [[workflow:wave]],
[[command:checkpoint]] and the migration test ([[package:RD9]]). The checks are
[[table:rolling-checks]].
```

## 3. The new pages, whole

Each page is given as it is laid into `S/`. Its registry entry is in part 10.

### 3.1 `topics/rolling-delivery.md` (D 1, 2.1, 2.9, 2.10, 5, 9, 10.1)

```
---
kind: topic
id: rolling-delivery
sources: [decisions.md#D43]
---

# Rolling delivery

Decision D43 ([[doc:decisions-later-2]]): a story starts when every story it depends on is delivered,
whatever wave the plan's view gives it. The time a cycle takes to build is bounded by its longest
chain of dependencies and by capacity, not by the number of waves and the slowest story of each.
Nothing 1.0 measures, reviews, records or refuses is weaker. This file links the parts and gives the
reason for each choice; each fact is in the file the table names, and nowhere else.

It adds two workflows and retires one, adds two commands, puts one gate in place of another (the
names stay eleven), adds five limits and one story key. It adds no agent, skill, hook rule or
decision kind, and it changes no line of the story's own playbook ([[workflow:story]]).

| Part | Defined in | Built by |
|---|---|---|
| Predecessors, the plan's view, the longest chain, the schedule's witness | [[command:plan-schedule]], [[command:gate-plan]], [[topic:waves]] | [[package:RD1]] |
| When a story is ready, its base, the batch, the atomic admission | [[topic:frontier]], [[topic:story-admission]], [[topic:run-lock]], [[record:lock]], [[command:frontier]] | [[package:RD2]] |
| The integration measure: the increment, its tree, its rounds, its close | [[topic:increments]], [[command:gate-increment]], [[record:closure]] | [[package:RD3]] |
| The surveys, the story's own end, the route | [[command:survey]], [[command:story-checkpoint]], [[table:preconditions]], [[table:routes]] | [[package:RD4]] |
| The two scripts and the loop | [[workflow:deliver]], [[workflow:increment]], [[skill:drive]] | [[package:RD5]] |
| What a person reads | [[topic:status-report]], [[topic:briefing]], [[command:status]] | [[package:RD6]] |
| A team and a hub | [[topic:team-claims]], [[table:team-delivery-more-checks]], [[workflow:multi]] | [[package:RD7]] |
| The proofs | [[packaging:proof-rolling]], [[packaging:proof-greenfield]], [[packaging:proof-brownfield]], [[packaging:proof-team]] | [[package:RD8]] |
| The switch from the wave path, its retirement, the upgrade | [[workflow:wave]], [[command:checkpoint]], "A project that 1.0 drove" below | [[package:RD9]] |

## What is new, and why nothing existing could carry it

- **The frontier.** 1.0 asks "is the story in the open wave". A story of a later wave whose
  dependencies have landed has no wave to be in. One function answers, for every story, whether it is
  ready and, if not, what it waits on ([[topic:frontier]]).
- **A lock entry for a story.** 1.0's run lock gives one branch to one run, so one run admits at a
  time. Several batches share a branch, so each story is held by an entry of its own
  ([[topic:run-lock]]).
- **The increment.** 1.0 measures a planned wave when all its stories are in. Under rolling there is
  no moment when "the wave is in". The measured unit is what landed since the last measure converged
  ([[topic:increments]]).
- **`deliver` and `increment`.** 1.0's `wave` builds and then measures in one run. A batch must end
  when its stories end, and a measure must run while other batches land, so they are two runs
  ([[workflow:deliver]], [[workflow:increment]]). `wave` is retired and says so ([[workflow:wave]]).
- **`vsdd story checkpoint`.** In 1.0 a story's closure is written and its decision opened when its
  whole batch has returned. A dependent must not wait for the slowest story of somebody else's batch
  ([[command:story-checkpoint]]).
- **`modules` on a story.** In 1.0 two stories that write one module and sit in different waves are
  never in flight together, by accident of the wave order. The tool now holds that by rule
  ([[artifact:story]], [[topic:frontier]]).

Everything else is reused: the story's stages and gates, the delivery, the checkpoint, `converge()`,
the verdict the tool rebuilds, the evidence record, the work claim, the job layer.

## The loop

Land, recompute what is ready, admit, launch. The loop has no state of its own:

- **Land** is each story's own delivery inside its batch ([[command:story-deliver]]).
- **Recompute** is the frontier, asked by `vsdd status` and by every survey.
- **Admit** is the `deliver` survey: it takes a batch and admits it.
- **Launch** is one Workflow call for the workflow `vsdd status --json` names in `next`.

A workflow nests one level and a batch calls `story` children, so no workflow can call a batch. The
loop is therefore the main session's, in [[skill:drive]]. The skill keeps nothing in the
conversation that the loop depends on.

- **The lead does not wait for a run to end.** A batch ends with its slowest story; a lead that asked
  the status only at run ends would start a dependent one slowest-story wait after its dependency
  merged. The lead waits in a command: `vsdd status --json --wait 100` answers at once when `next`
  is anything but `wait`; while it is `wait` the command reads the route again every two seconds,
  from records alone, and answers when `next` changes, when a decision opens, or when the seconds
  have passed ([[command:status]]). A landing writes the story's closure; within two seconds the
  route names `deliver` for its dependent.
- **A launch is counted before its survey.** A launched script holds nothing until its survey has
  begun its run. A launch line of workflow `deliver` or `increment` ([[record:workflow-launch]]) that
  no run record carries as `launch` and that is younger than `state.launch_pending_seconds` is a
  pending launch. The route counts it as a live batch and, while one is pending for a target, does
  not name the same workflow for that target again: it answers `wait`. So launches follow one
  another: launch, the survey takes its stories, and what is still ready and fits is the next
  launch.
- **The stop for no progress is the tool's.** The status carries, for the calling session,
  `driver.idle_runs`: how many of its rolling runs ended last, one after the other, with no progress,
  counted in the order they ended back to the first that progressed or to the moment the driver flag
  was set; and `driver.empty_launches`: how many of its last launches of `deliver` or `increment`,
  one after the other and older than the pending window, began no work: no run record carries the
  launch, or the run that does was ended by its survey with `nothing_taken`. A launch whose run
  took a story sets that count back. At two idle runs, or three empty launches, `next` is a
  person's line that names them. A survey that took nothing keeps no live run and is no idle run;
  its launch is an empty launch, so a route that kept naming `deliver` for stories the take then
  refused would be stopped at the third ([[workflow:deliver]]).
- **One driver flag a session** ([[record:driver-flag]]), so two sessions that drive one clone do
  not turn each other off, and each finds its own driver line after a compaction.

A person can drive by hand: `/vsdd-factory:deliver` starts one batch, `/vsdd-factory:increment`
measures what landed, `vsdd frontier` says what is ready and why the rest is not. Several sessions
may each drive or do so on one clone: the story locks keep the stories apart and every session's
launches are counted by each.

The unit of resumption is the story, not the batch. A killed batch is not started again: its stories
are taken, when they are free, by whatever batch comes next, each at its true position
([[topic:resume]]).

## What runs side by side, and what is put in a row

| At the same time, in one clone | Why it is safe |
|---|---|
| Several `deliver` runs and standalone `story` runs on one target branch | Each story has one holder: its own lock entry ([[topic:run-lock]]) |
| One `increment` run beside them | It measures a named commit in a tree of its own ([[topic:increments]]) |
| Deliveries of several batches | One at a time under `deliver.lock`; the target moves only from the head read ([[command:story-deliver]]) |
| A hotfix run beside all of them | Its own branch scope, as in 1.0; the route judges the hotfix's rows against that scope and goes on launching product batches while the hotfix's run is live ([[topic:hotfix-cycle]]) |

Put in a row: one measure a target at a time; one delivery a clone at a time; and every exclusive run
(`plan`, `spec`, `feature`, `verify`, `maintain`, `multi`, `ingest`, `release`), which starts only
when no rolling run is live on its branch, and while it is live no rolling run starts. Every take of
a scope judges every entry on it ([[topic:run-lock]]).

| What bounds a clone | Number | Whose |
|---|---|---|
| Agents at once in one run, children included | 16 | the platform's |
| The width of a batch | `limits.batch_agents`, 16 | 1.1's |
| Batches live | `limits.batch_runs`, 8 | 1.1's |
| Stories in flight | `limits.stories_in_flight`, 32 | 1.1's |
| Gate and delivery jobs at once | `limits.parallel_gates`, 4 | 1.0's |
| Stories landed and not yet covered, plus stories in flight and at the merge, on one target | at most `limits.unmeasured_stories`, 24 | 1.0's bound (one wave), kept |
| Unmeasured stories in a new story's base | none, unless the story depends on one | 1.0's, with team use off |

What bounds throughput in practice is the gate slots: every story needs its red gate, its green gate
and its delivery, each a job that holds a slot. `limits.parallel_gates` is the number to raise on a
machine with the cores for it ([[table:limits]]).

## What was decided, and why

- **Ready means delivered.** A dependency is met when its closure holds `delivery.merged_sha`: not
  green, not reviewed, not awaiting a merge. ([[topic:frontier]])
- **The check is in the tool, on every path.** The admission itself asks the predecessors, so a fast
  route, a fix round and a batch all meet it. In 1.0 a wave run asked none. ([[topic:story-admission]])
- **The readiness chores stay first, and are measured first.** The tool supplies the order; no story
  declares a dependency on a chore; the implied edge is met when the chore is covered or descoped.
  ([[topic:frontier]])
- **A story starts from the last head that passed.** Unless it depends on work that has landed and
  is not yet measured: then it starts from that work's merge. ([[topic:frontier]])
- **A story's merge is never measured as a hand commit.** While a merge stands on the target without
  its record the measure waits and names the story. A descoped story is out of the build, as in
  1.0: the measure does not wait for it, and its merge, should one stand, is a hand commit.
  ([[topic:increments]])
- **A story at the merge is taken again in every state.** Its work is over and its delivery is the
  only writer of the merge's record, so no hold of the measure and no module hold stands before
  the batch that finishes it; it stays in the bound's count meanwhile. 1.0's next wave run admits
  such a member with no hold. ([[topic:frontier]], [[topic:increments]])
- **Waves stay, as a view.** Computed on request by 1.0's own layering, never stored, never a rule.
  The plan gate's hidden-scenario coverage and the estimate stay on it. ([[topic:waves]])
- **The measure is the whole perimeter every time.** The measured checks, the reviews at the measured
  commit, the hidden scenarios, convergence with the cap and the person's decision. ([[topic:increments]])
- **A red measure stops what depends on what is red.** A story whose predecessors are all covered is
  cut from the last head that converged; a story with a predecessor that landed later waits; at the
  cap, and while a fix story of the measure waits on a person, nothing planned is admitted. A story
  in flight is never stopped. In every state the stories landed and unmeasured, with those in
  flight and at the merge, stay within one wave's number. ([[topic:increments]])
- **No claim expires between clones.** Inside a clone a story is taken over only under 1.0's own
  staleness rule, and the takeover is recorded. ([[topic:run-lock]], [[topic:team-claims]])
- **One delivery mode.** Wave order survives only for a plan 1.0 scheduled, until it is planned
  again. ([[topic:frontier]], "A plan that 1.0 scheduled")

## A project that 1.0 drove

No record is rewritten. A plan closure with `waves` and no `schedule` is a legacy plan and keeps its
wave order; `/vsdd-factory:plan` schedules it again and from then on it rolls. A closed wave closure
is read as a closed increment of its cycle. An open wave closure is not written again and not lost:
the first increment is cut at the same base and stores `continues: <W-NN>`, through which the cap
counts the wave's recorded rounds, a waiver or `direct` given under `W-NN` applies, and an open
`finding.W-NN` is the increment's open decision ([[record:closure]]). The upgrade is made when no
run is live, and the tool holds that: while the lock table holds an entry of a `wave` run, every
rolling survey answers exit 1, "a wave run of 1.0 is still open (run <id>): it ends through vsdd
checkpoint wave --run <id>"; that one form of `vsdd checkpoint wave` is kept and settles, flushes
and releases the run ([[command:checkpoint]]). `/vsdd-factory:plan` on a legacy plan with
deliveries edits no delivered story's file ([[workflow:plan]]). On a team every clone moves to 1.1
before any of them rolls ([[config:team]], the plugin floor). A project that 1.1 has scheduled cannot be driven by
1.0 again without scheduling the plan again.

## What nothing here measures

Each check states its own limit in its `unmeasured` cell ([[table:rolling-checks]]). The widest: a
module a story writes and does not name (the plan review, the delivery's conflict path and the
measure catch it, the tool does not); what the host's CI ran on a pull request (it is a row of the
delivery and no evidence of the merged head); and how often a story that depends on unmeasured
work, begun before that work proves red, fails its own green gate (recorded by the rolling proof,
decided on that figure).

## Where each clause of D43 ends

| Clause | Ends as |
|---|---|
| 1. A story starts when its dependencies are delivered | R-READY, R-BASE; `chain_not_waves` and `started_at_the_merge` of [[packaging:proof-rolling]] |
| 2. Batches of at most sixteen agents, several side by side | R-BATCH, R-MODES; `limits.batch_agents`, `limits.batch_runs`, `limits.stories_in_flight`; `two_batches` |
| 3. Each story independently | [[workflow:story]], unchanged; the story's own end ([[command:story-checkpoint]]) |
| 4. The lead's loop | [[skill:drive]]; the rows of [[table:routes]]; the `wait` kind of `next` |
| 5. An atomic claim | R-HOLD, R-TAKEOVER; T-ROLL on a team; `race_one_holder`, `each_story_once` |
| 6. The integration check after each batch of landings; fix stories | R-SPAN, R-RECORD, R-MERGE, R-RED, R-BOUND, R-VERIFY; [[command:gate-increment]]; `red_and_fix`, `every_landing_measured` |
| 7. What stays as in 1.0 | [[workflow:story]] byte for byte; the delivery's rows; the walls; the three proofs of 1.0 played again |
| 8. Release 1.1, after 1.0 | No page of 1.0 changed before its cut; packages RD1 to RD9 |
```

### 3.2 `topics/frontier.md` (D 2.2 to 2.8, 7.7, 9.2)

```
---
kind: topic
id: frontier
package: RD2
sources: [decisions.md#D43]
---

# The frontier: when a story is ready

One function answers, for every story of a cycle, its state and the reason: `frontier.state_of`.
`frontier.standing` answers every story that is not delivered and not descoped, each with its state,
in the order priority class then natural id. The survey's precondition, the route's "could run" test,
the status report and `vsdd frontier` ([[command:frontier]]) all read it, so the route never names a
survey that would refuse. The same plan and the same records give the same answer in every session
and every clone. Nothing here is stored: every value is derived from the story files, the closures,
the decisions, the requests, the lock entries, the claims and the integration state.

**Records alone.** No state of the frontier asks git, a subprocess or the host. "Is this story
measured" is "is it covered", and covered is read from the increments' rounds
([[topic:increments]]). So `vsdd status`, the briefing and the route stay what they are in 1.0: file
reads. Git is asked by a survey, an admission, a gate and `vsdd frontier` (for a fix story's base).
`frontier.standing` answers states and reasons and no base; the base of a `ready` story is
`frontier.base_for`'s, which `vsdd frontier`, a survey and an admission call and the status and
the route never do. So the status object carries no base.

**The asker.** A caller that acts for a run passes it: `state_of(root, cycle, story, asker)`, where
the asker is a run id or the launch id of the calling clerk ([[topic:run-lock]]). A lock entry whose
run is the asker's, or whose run record carries the asker's launch, is the asker's own hold. For a
story the asker holds: row 3 does not fit; the reason `unmeasured` of row 10 does not fit, because
the bound holds a story that would be added to the unmeasured count and this one is in it already,
put there by the take under the file lock; and row 11 is not judged, because the take decided it.
Every other row is judged. So a run that took the last place under the bound admits what it took,
and a clerk's second call at the bound gets the same stories back. `vsdd status`, `vsdd frontier`
and the route pass no asker.

**At the merge.** A story is at the merge when it is admitted and not delivered and its reviewed
head is with the host, with a person or on the target. Four signs, each a record: its remembered
delivery answer is `queued` (the closure's `delivery.state`; [[command:story-deliver]]); its
`merge.<id>` decision is open, or was approved and no merge is recorded since; the delivery's
intent file stands for it (`.factory/local/delivery/<id>.json`, local mode); or the open
increment's closure names it in `unrecorded` (a measure found its merge on the target:
[[topic:increments]]). One function reads them: `frontier.at_the_merge`. Such a story has no work
left but the record of its merge, and the only writer of that record is the story's own delivery
([[workflow:story]], unchanged), so it must be taken once more. **Rows 8 to 11 are not judged for
it**: it is `in_flight` while a run holds it, `blocked` while its `merge.<id>` decision or its own
decision is open, `merging` inside the poll window, `held_request` under a request, and otherwise
`ready`, in every integration state and at the bound. It keeps its recorded base. It is counted
in the unmeasured count for as long as it is at the merge, so the place it left is not given to
another story. In 1.0 the same story is a unit of the open wave, which the next wave run admits
with no hold.

## Delivered

A dependency is met when a `story` closure of any cycle, or of `_standing`, holds
`delivery.merged_sha` ([[record:closure]]). It is not "green", not "reviewed", not "awaiting merge",
not the closure's `position`, not a pull request's state. A story delivered in an earlier cycle meets
a dependency. A story adopted as merged without its reviews meets it too; it is a member of the
increment that covers it, and its commit is read there as a hand item is ([[topic:increments]]). The
merge is recorded before any checkpoint, so a dependent can be ready while the batch that delivered
its dependency still runs; the lead's waiting call returns when it is ([[skill:drive]]).

## Predecessors

The stories that must be delivered before a story starts, from three sources read by one function
(`schedule.predecessors`), so that the frontier, the plan's view, the plan gate and the chain agree:

1. **Declared.** The story's `depends_on` ([[artifact:story]]).
2. **The readiness chores.** A `repo-setup` chore has every `repo-setup` chore of smaller id as
   predecessor; a `toolchain` chore has every `repo-setup` chore and every `toolchain` chore of
   smaller id; every other story of the cycle, plan member or not, has every `repo-setup` and every
   `toolchain` chore of the cycle. A chore's own `depends_on` is not asked. No story declares a
   dependency on a readiness chore: the tool supplies it. This implied edge is met when the chore is
   **covered** (delivered, and inside a closed increment) **or descoped**: every other story starts
   from a scaffold that was measured, as in 1.0, where each chore's wave passes its gate before the
   next opens; and a chore a person descoped holds nothing back, as in 1.0, where its wave closes
   without it. A descoped chore stalls no story and opens no decision.
3. **Legacy wave order**, for a plan 1.0 scheduled (below).

A predecessor in another member of a hub is met by its delivery alone: its merge is in no history of
this member's repository, so no rule below that asks whether a predecessor is covered, and no
ancestry check, is asked of it ([[workflow:multi]]).

## The states

The first row that fits is the answer.

| # | State | When | What is said |
|---|---|---|---|
| 1 | `delivered` | the closure holds `merged_sha` | not listed |
| 2 | `descoped` | the closure says `descoped` | not listed |
| 3 | `in_flight` | a live lock entry of this clone holds the story's scope and is not the asker's own, or a live exclusive run admitted it; or, with team use on, another clone holds its claim | the run and session, or the clone |
| 4 | `blocked` | the story's own blocking decision is open, or stored `rejected` and the story not yet descoped; or its `merge.<id>` decision is open | the decision id |
| 5 | `merging` | its remembered delivery answer is `queued` ([[command:story-deliver]]) and younger than `delivery.queue_poll_minutes`, and the open increment does not name the story in `unrecorded` | "<id>: the host is merging its pull request; the story is asked again at <time>." |
| 6 | `held_request` | an active spike or amendment request holds it | the request |
| 7 | `unplanned` | no closure with `admitted_by`, and the story is no member of a plan whose schedule stands | "the story is in no scheduled plan" |
| 8 | `stalled` | a declared predecessor is descoped | "<id> depends on <dep>, which was descoped by <decision>: amend the plan (/vsdd-factory:plan) or reject blocked.<id>." |
| 9 | `waiting` | a predecessor is not met: not delivered, or, for a readiness chore's implied edge, delivered and not yet covered | "<id> waits on <dep> (<its state>) and <dep> (<its state>)."; for a chore: "<id> waits: the readiness chore <dep> is delivered and is being measured (<I>)." |
| 10 | `held_integration` | the integration state holds it: `held`, `red`, or `unmeasured` (the story is not in the unmeasured count and the count has reached `limits.unmeasured_stories`) ([[topic:increments]]); for a legacy plan also `wave_order`. Never a story at the merge | the increment and the reason |
| 11 | `held_module` | a story in flight, or a story already chosen for the batch being built, names a module this story names. Never a story at the merge | "<id> waits: <other> is in flight and writes the module <module> too." |
| 12 | `ready` | none of the above | in `vsdd frontier` and a survey's answer, the base it would be cut from; in the status, nothing more |

Rules that follow:

- **Priority orders, it never holds.** When more stories are ready than capacity takes, the first in
  order are taken; a story of lower priority is taken whenever capacity is left. A fix story is `P0`.
- **A story that waits on a person holds only what depends on it.** It is `blocked`; its dependents
  are `waiting` and name it; every other story goes on. Nothing is moved: there is no wave to move
  it out of.
- **Never an endless wait.** A ring or a dangling dependency is the plan gate's finding before any
  story starts (`P-GRAPH`). A declared dependency that can no longer be delivered is `stalled`: the
  status names it, the plan gate fails with `P-GRAPH:descoped`, and the tool opens the story's own
  `blocked` decision with the reason `dependency_descoped`, whose packet gives the two ways on:
  reject it (the story is descoped too, and what depends on it stalls in turn) or have the plan
  amended. A descoped declared dependency is never read as met.
- **A story the host is merging is asked again at intervals.** While it is `merging` no batch takes
  it; after `delivery.queue_poll_minutes` it is `ready` again, in every integration state and at
  the bound (it is at the merge), and the batch that takes it runs its delivery step, which adopts
  the merge or answers `queued` again ([[workflow:story]], unchanged). Once a measure has named
  the story in `unrecorded` the window is not waited out.
- **The module rule is applied twice.** Row 11 holds a story against the stories in flight and
  against the stories chosen earlier for the same batch; the take repeats it under the file lock
  against every live story entry ([[topic:run-lock]]). A story that was given back no longer holds
  the modules it names. The admission does not ask row 11 again: the take has decided it
  ([[topic:story-admission]]). The rule is not asked of a story at the merge: it writes nothing
  more unless the host refuses its merge, and a story that started while it was at the merge
  either holds its change in its base or meets it at its own delivery.
- **A story file that is lost or does not load** is listed as a fault with the file named; the other
  stories go on.

## The base a story is cut from

`frontier.base_for` answers the target branch and a commit, or "held". The target is the hotfix
branch for a hotfix cycle, else the integration branch, as in 1.0 ([[topic:worktrees]]). `G` is the
covered head ([[topic:increments]]). A story is cut from the lowest commit of the target that holds
everything it depends on, and never from a commit known to have failed.

| The story | The integration state | The base |
|---|---|---|
| every predecessor in the same repository is covered, or it has none there | `clear`, `gating` or `red` | `G` |
| a predecessor in the same repository is delivered in this cycle and not covered | `clear` or `gating` | the merge commit of the predecessor that landed last |
| the same | `red` | held (`red`) |
| a fix story of the open increment | `gating` or `red` | the target head now (the fetched remote head in pull-request mode) |
| a story at the merge | any state, and at the bound | its recorded base, kept; never held |
| any other story but a fix story of the open increment | `held` | held: nothing is admitted but what the person's decision allows |
| any other story but a fix story of the open increment, when it is not yet in the unmeasured count | the unmeasured count has reached `limits.unmeasured_stories` | held (`unmeasured`) |

A story cut from `G` starts from a head that passed and converged, as a planned story does in 1.0;
it meets what landed since at its delivery, by the delivery's conflict path. Only a story that
depends on unmeasured work starts from it.

The base must contain the merge commit of every predecessor delivered in this cycle in the same
repository; if it does not, the admission writes nothing and answers `not_ready` ("the target branch
does not yet hold the merge of <id>") and the next turn of the loop asks again. A story that is begun
(its branch holds a commit beyond its recorded base) keeps its recorded base. A story that is not
begun is cut again at the base the rule gives now, when that base descends from the recorded one
and the story's worktree is clean (`git status --porcelain` prints nothing); a worktree that holds
uncommitted work keeps the recorded base. Under `red`, a story whose recorded base is neither `G`
nor contained in `G` is held, unless it is at the merge. So no story begins work on a head known
to have failed.
`delivery.base` and `delivery.branch` have one writer, as in 1.0 ([[topic:story-admission]]).

## The batch

A batch is the set of stories one `deliver` run starts ([[workflow:deliver]]). It is sized by agents.

- The **width** of a story is the agents it runs at once at its widest: 2 when its criticality is
  `critical` or `high` or `security` is true (a review pass runs the security reviewer beside the
  adversary), else 1.
- The width of a batch is the sum of its stories' widths, at most `limits.batch_agents`.
- `frontier.batch` walks the standing frontier in order, the stories at the merge first (a measure
  may be waiting for their record), and adds one story at a time: a story that
  is `ready` for the asker, that names no module a story already added names, and that fits: the
  batch's width within `limits.batch_agents`, the clone's count within `limits.stories_in_flight`,
  the unmeasured count within `limits.unmeasured_stories` (a story at the merge is in the count
  already and never raises it), and the run's agent budget,
  `(agents - used - CLOSE_RESERVE) // (story_agents + 1)` (one closing clerk a story). A story that
  does not fit by width is passed over and the walk goes on.
- What `batch` answers is what the survey asks for. What the run holds is what the take gave it
  under the file lock, which repeats the module rule and the counts against the lock table as it
  then stands ([[topic:run-lock]]). The script does no arithmetic: the survey answers the units and
  sets `limits.stories_per_run` to their number ([[topic:prelude-run-stories]]).
- `limits.stories_in_flight` counts the stories a live run of this clone holds. It stops a batch
  from taking more; it never refuses a fix story of an increment or a story at the merge.

## A plan that 1.0 scheduled

A plan closure that holds `waves` and no `schedule` is a legacy plan. Its review allowed order by
wave alone, so it keeps that order: a story of stored wave `W-n` has as predecessors the stories of
every earlier stored wave that are not delivered, not descoped and not waiting on a person; and it is
`held_integration` with the reason `wave_order` while a delivered story of an earlier wave is covered
by no closed increment and no closed wave. `vsdd status` and `vsdd frontier` say: "this plan was
scheduled by 1.0 and is built in its wave order; /vsdd-factory:plan schedules it again to roll." A
plan run reviews the plan under 1.1's rule and stores `schedule`; from then on the stored `waves` are
not read ([[workflow:plan]] says what that run does to a plan with deliveries). There is no switch
that makes a new plan wave by wave.
```

`[SQ-14]` marks the reading of row 11 against the admission; `[OD-4]`, `[OD-5]`, `[OD-6]` and
`[OD-7]` mark the last section, its last sentence, row 8 and row 11; `[OD-9]` the second row of the
base table; `[OD-13]` row 5; `[OD-2]` the paragraph "At the merge" (under way (a) of OD-2, a full
stop, a story at the merge is still taken: it is no new admission).

### 3.3 `topics/increments.md` (D 3.1 to 3.8)

```
---
kind: topic
id: increments
package: RD3
sources: [decisions.md#D43]
---

# Where an increment lives

An increment is what landed on a target branch between two integration measures: the unit the
`increment` gate measures and the `increment` perimeter reviews. It takes the place a planned wave
has in 1.0 as a measured unit. The measure is the whole perimeter every time: the measured checks,
the reviews at the measured commit, the hidden scenarios, convergence with its cap and the person's
decision ([[workflow:increment]], [[command:gate-increment]]).

- **The record** is the increment's closure, `cycles/<cycle>/units/increment.<I-NNN>.json`
  ([[record:closure]]); at a hub `increment.<I-NNN>.<repo>.json`, a member's own. It is the one thing
  rolling delivery stores that a build cannot derive.
- **The id** is `I-NNN`, three digits, per cycle ([[table:identifiers]]). It is allocated at the cut:
  the next number above the cycle's highest increment closure, chosen and written under `flush.lock`
  in one step. A thousandth is refused: "the cycle holds 999 increments; split the cycle". It is the
  subject of the rounds, the verdict, the evidence, the decisions, the fix stories' origin and the
  hand-commit span.
- **The span** is the commits of the target branch in `(base, head]`. `base` is the covered head `G`
  at the cut: the commit of the highest-numbered `done` round of the last closed increment; with
  none, the cycle baseline's head; with none, the cycle's earliest story base. `head` is the target
  head each round reads. The span grows from round to round while the increment is open and ends at
  the head it converges on; the next increment starts there. The spans of a cycle are contiguous,
  ordered and never overlap, and every commit of the cycle lies in exactly one.
- **Covered.** A delivered story is covered when a `done` round of a closed increment lists it in its
  `stories` (in a cycle 1.0 began, a `done` round of a closed wave), or when it was delivered in an
  earlier cycle. It is read from the closures alone. The frontier, the route, the status and the
  bound ask "covered", never whether a commit lies in a span.
- **The members** of a round are derived, never planned: the delivered stories of the cycle (of the
  member, at a hub) that are not covered and whose `merged_sha` is the round's head or an ancestor
  of it, the increment's own fix stories among them; and the hand commits of the span. A story whose
  record arrived after the span that holds its merge had closed is a **late member** of the next
  increment: its merge commit is given to the reviewers by name, and its needs and its red tests are
  counted. Each round records the stories it covered.
- **One open increment a target.** What lands while one is open joins its span at its next round, or
  the next increment.

## A merge is never measured without its record

After a round's head is read, the `increment` survey and every round look for a story of the cycle
that is not descoped, whose merge the span holds and whose closure holds no `merged_sha`:

- by **the trailer**: a commit of the span whose message carries the `Factory-Story` trailer of such
  a story (the local merge writes it; the delivery hands it to the host's merge);
- by **the host**: for each story that is at the merge by its own records (its remembered delivery
  answer is `queued`, or its `merge.<id>` decision is open, or that decision was approved and no
  merge is recorded since), the question the delivery itself asks first: the pull requests of the
  story's branch against the target (`host.find`), made through the runner for a caller outside a
  job (`host.plain_run`), as the survey's branch adoption already asks it in 1.0. A pull request
  in state `merged` whose merge commit is the round's head or an ancestor of it names the story.
  It is asked here and by no status call.

While either names a story, or the host cannot be asked, the answer is `pending`: the stories are
named, each with who holds it, and nothing is measured. The run waits and asks again
([[workflow:increment]]). A story the host has not merged is not in the span and the measure goes
on without it. So the merge of a story that is not descoped is never listed as a hand commit, in
one clone as on a team; 1.0's wave gate waits for such a member in the same way.

A descoped story is skipped by both tests. Its merge, should one stand in the span, is a hand
commit of the span, as in 1.0, whose wave gate measures a wave without a descoped member. No
batch can take a descoped story (it is listed nowhere, and its delivery is refused), so a measure
that waited for its record would wait for nothing. A story descoped after a measure named it
leaves `unrecorded` at the measure's next ask.

The wait has one bound, at the survey as at the gate: `limits.gate_minutes`. At the gate the
script counts it from the first such answer. At the survey the tool counts it, because a clerk
repeats a `pending` survey with no bound of its own ([[topic:prelude]]): once
`limits.gate_minutes` have passed since the run began (the run record's `start`), the survey no
longer answers `pending` for a merge without its record. It answers exit 0 with its run, takes
no fix story, and `config.frame.pending` still names the stories; the run then ends `partial`
without asking the gate ([[workflow:increment]]). The increment stays open with its `unrecorded`
list, and a later `increment` run takes it up with a wait of its own.

**What the measure found is recorded.** The stories named are written to the increment's closure
as `unrecorded` (`[{story, sha, by}]`; `by` is `trailer` or `host`), by the measuring run,
whenever the set changes, and emptied when none is left ([[record:closure]]); with team use the
closure is pushed at that write, as a round is. A story named there is at the merge
([[topic:frontier]]).

**How the wait ends.** A story at the merge is `ready` in every integration state and at the
bound, and the next batch takes it before any other story. That batch's `story` child runs the
story's delivery, which adopts the merge and writes the record, and the measure's next ask finds
the story a member. Nothing of the measure stands before that batch: not the bound (the story
stayed in the unmeasured count while it was at the merge, so its place was not given away), not
`red` or `held` (the story starts no work), not the module rule. Who is named as the holder in
the `pending` answer: the live run that still holds the story; the decision, when `merge.<id>`
or the story's own decision waits on a person; with team use the clone that holds its claim,
which adopts the merge at its next `deliver` survey (T-CUT,
[[table:team-delivery-more-checks]]); otherwise "the next batch takes it". 1.0 has the same path:
the next wave run admits the member with no hold and its delivery adopts the merge.

## When a measure is due

One function, `increments.due(root, cycle, repo, asker)`, for the route and the survey's
precondition; it reads records alone. The asker is the frontier's ([[topic:frontier]]): the
survey's precondition passes the calling clerk's launch, the route passes none.

- With an increment open: no `increment` run but the asker's own is live, no fix story of it is in
  flight in a run that is not the asker's, and the state is not `held`. So the survey of an open
  increment that answered `pending` and is asked again by the same clerk is not refused by the
  run its first call began: it gets that run back ([[topic:run-lock]], R-LAUNCH).
- With none open: at least `limits.measure_after` stories are delivered and not covered; or at least
  one is, and nothing is in flight or nothing is ready (the tail; a readiness chore that has just
  landed; the moment the bound stops admissions).

So measures follow one another while stories land, each covering what landed during the one before.

## The cut

The `increment` survey's act, once its run holds the target's increment scope
([[topic:run-lock]]). Under `deliver.lock`, held for the read
only, it reads the target head, allocates the id and writes the closure with `state: open`,
`delivery.base` and `delivery.branch`. With an increment already open the survey takes that one up
and cuts none. The stop for a merge without its record is asked after the cut: the closure must
stand for `unrecorded` to be written in it. An increment that is open with no round is `gating`
and holds nothing back; the cut measures nothing.

## The tree and its lock

A round reads the target head once, keys its job by that commit and writes it as the round's `sha`.
The increment is measured and reviewed in a detached worktree of its own, `.worktrees/_increment`
(at a hub `_increment/<repo>`), forced to the round's commit, under `.factory/local/increment.lock`,
which the worker holds from before the tree is forced to its last write ([[topic:worktrees]]). A
delivery never touches this tree, so a delivery never interleaves with a measurement and the
reviewed tree stands still for the whole round. The walls treat it as they treat the integration
worktree: no agent writes there. A product started for an increment
(`vsdd env start --subject <I> --head <sha>`) runs from this tree under the same lock.

## The integration state

`increments.state` answers one word for a target, derived from records:

| State | When |
|---|---|
| `clear` | no increment is open |
| `gating` | an increment is open and nothing is known to be wrong: its last recorded round, if any, passed; no fix story of it is open; no decision on it is open |
| `red` | an increment is open and its last recorded round failed, or a fix story of it is neither delivered nor descoped; and the state is not `held` |
| `held` | a decision on the open increment is open (`finding.<I>`, `blocked.<I>`, `spec-gap.<I>`: the cap was reached and a person is asked), or a fix story of the open increment waits on a person (its own blocking decision is open) |

In every state the unmeasured bound (below) applies to every story that would be added to the
count: not to the open increment's own fix stories, which are not counted, and not to a story at
the merge, which is counted already.

| State | A story whose predecessors are all covered | A story with a predecessor delivered and not covered | A fix story of the open increment | Stories already in flight, or at the merge |
|---|---|---|---|---|
| `clear`, `gating` | admitted, cut from `G` | admitted, cut from the merge of its last predecessor | — | go on, and land |
| `red` | admitted, cut from `G` | held: "<id> depends on <dep>, which landed after <G>, and <I> is red" | admitted, cut from the target head | go on, and land; a story at the merge is taken again for its delivery |
| `held` | held | held | one that exists goes on when its own decision is settled; none is filed until the increment's decision is settled | go on, and land; a story at the merge is taken again for its delivery |

Nothing new is built on a head that failed its measure; only that head's fix stories are, as in 1.0.
A story that starts while a measure is red starts from a tree whose suite passed. A story in flight
when the state turns red still lands, and so does a story admitted from `G` while it is red; their
merges join the open increment's span and are measured by its next round. Their number is bounded
in every state by the unmeasured count.

## Fix stories

- Filed by the tool, once: a failed round gives one story of kind `fix` a fix group, `priority: P0`,
  its `source` the first finding's key verbatim, found again by its source and never written twice;
  a review finding gives one story a finding ([[command:story-new-fix]]). The origin in the title is
  `increment:<I>:r<k>`. A fix story written from findings with a location names, in `modules`, the
  modules of those paths.
- Admitted by the tool under the measuring run, `admitted_by` the run id. The tool takes the story's
  lock entry for that run, then admits.
- Never a plan member: a story file that carries a `source` is not scheduled by a plan run, and a
  fix story's file that was written and not yet admitted (a kill, a busy claim) is `unplanned`,
  moves no digest and stalls no survey. The next `increment` run finds it by its `source` and admits
  it.
- The measuring run is its first taker: it runs its fix stories as `story` children at once and
  measures again when they are delivered. If that run ends or dies first, its fix stories are free
  like any story: the next batch takes them first, and the measure is due again when none is in
  flight.
- "The fix stories of increment I" are the stories admitted by a run of `increment` with subject I,
  or, where that run's record does not stand in this clone, by a run a recorded round of I's closure
  names. An open fix story holds its increment's close and makes the state `red`.
- No measure runs, and no planned story is admitted, while a fix story waits on a person: the state
  is `held`.

## The close, the bound, and `verify`

- An increment closes when every fix story of it is delivered at or before the commit of its last
  passed round, or descoped; its last recorded round passed; and the tool's verdict for it is
  `converged` at that round's commit. What lands after that commit is in the next increment.
- **The unmeasured count** is a number of stories of the cycle on the target, each counted once:
  the stories delivered and not covered; the stories in flight (a live story entry of this clone;
  on a team also a story another clone has claimed, as of the survey's opening sync); and the
  stories at the merge ([[topic:frontier]]). The fix stories of the open increment are not
  counted. The bound holds a story that would be **added** to the count while the count has
  reached `limits.unmeasured_stories`; a story that is in it already (a story at the merge, a
  story the asking run holds) is never held by it. The test is made when the batch is chosen and
  again, whole, under the file lock when it is taken: the take reads the two parts that are not
  in the lock table (delivered and not covered; at the merge) under that lock
  ([[topic:run-lock]]). A landing, and a story that goes to the merge, move a story from one part
  to another and leave the sum. The sum falls when an increment closes, and when a story in
  flight is given back undelivered and not at the merge (it blocked, or its run died): it is no
  unmeasured work until a run takes it again, and then it needs a place. So in no state are more
  than `limits.unmeasured_stories` stories landed and unmeasured: 1.0's bound, one wave (24),
  between two converged measures. Outside that sentence, each said in the check's `unmeasured`
  cell (R-BOUND): two clones admitting at the same moment, and a merge that left no record of any
  kind until a measure names it. At the bound the status says: "24 stories are landed and not yet
  measured, at the merge, or in flight: no other story is admitted until an increment has
  closed."
- `verify` starts only when the plan is closed; every plan member and every story a run admitted in
  the cycle is delivered or descoped; no increment is open; and no delivered story of the cycle is
  uncovered. Hand commits after the last increment, and the fix stories a `verify` run admits, are
  the release perimeter's ([[workflow:verify]]).

## The hidden scenarios

The plan gate assigns each scenario to a wave of the view: the first by which every contract it
cites is cited by a story ([[topic:waves]]). Its **citers** are the plan members the view places in
that wave or an earlier one that cite one of its contracts. A scenario is **due** in a round when
every citer is delivered or descoped, each delivered one covered or a member of the round, and at
least one is a member of the round. A scenario with no citer is due in the cycle's first increment.
This is the moment 1.0 evaluates it: after every story of its wave and the waves before. A
**must-pass** scenario is evaluated again in every later increment one of whose members cites one of
its contracts. A round evaluates the scenarios due in it. The seed is the first 16 hex of SHA-256 of
the increment id, a newline and the head; must-pass scenarios are never rotated out; the others are
sampled at `holdout.rotation` in batches of `holdout.batch`; no batch is drawn only when an earlier
passed round of this increment scored the whole sample and no source file changed since
([[artifact:holdout-scenario]]). The suite's own tests, for the baseline's comparison, are the union
of the members' red tests.

## Another clone's measure

The closure is tracked; the evidence is local to the clone that measured. A recorded round is pushed
when it is recorded, so the other clones read `red` from their next opening sync. A clone admits on
the tracked round and does not measure again. Only the holder of the `cycle` claim measures
([[topic:team-claims]]).
```

`[SQ-16]` marks the id at a hub; `[SQ-3]` the words of the thousandth increment's refusal; `[OD-2]`
the second table and the bound.

### 3.4 `workflows/deliver.md` (D 2.8, 2.10, 4.3, 4.10, 4.12, 8.1)

```
---
kind: workflow
id: deliver
package: RD5
sources: [decisions.md#D43]
---

# `deliver`

Starts one batch: the stories that are ready now, as many as fit, each delivered through `story`.

Arguments: `repo` (the member, at a hub). There is no subject: the tool chooses the batch.
Preconditions: the specification is approved; the plan is ready; the schedule stands; `[commands]`
is configured; a story can be taken, or upkeep is owed ([[table:preconditions]]). Script skeleton:
[[topic:deliver-script]]. Several `deliver` runs may be live on one target branch at once, in one
session or in several ([[topic:run-lock]]).

## Stages in order

### survey

- Step and agent: `survey`, clerk, running `vsdd survey deliver [--repo <r>] --wait 540 --json`
  ([[command:survey]]).
- Given: the member, or none.
- Returns: survey; the units are the stories the tool took for this run and admitted, each with its
  position, worktree, criticality and flags; `limits.stories_per_run` is their number;
  `config.frame` is `{repo, batch, took_over, elsewhere, held, waiting}` (`held`: each story the
  take skipped, with `held`, `held_module` or `no_room`).
- Gate: preconditions, judged with the calling clerk's launch as the asker
  ([[topic:frontier]]). An unmet one returns `blocked` with the rows and opens no run.
- Asked twice by one clerk (a lost answer, or `state: "pending"` while a re-measure runs): the second
  call carries the same launch, gets the same run back, keeps the stories the run holds, takes no
  more, and answers the same run and the same stories ([[topic:run-lock]], R-LAUNCH). That holds
  at the bound: the stories the run holds are in the unmeasured count already and the bound does
  not refuse them ([[topic:frontier]], "The asker").
- A survey that took nothing keeps no run: when, after the take and the claims, the run holds no
  story and the upkeep changed no record, the survey ends the run it began
  (`ended_by: "nothing_taken"`), removes its entries and answers exit 1 with `story_takeable` unmet,
  the reasons, and no run id. The script returns `blocked` with no run and no checkpoint. The
  ended run's record stays and carries the launch: the status counts it as an empty launch, never
  as an idle run ([[skill:drive]]).

### stories

- Step and agent: `story` as a child through `runStories()` ([[topic:prelude-run-stories]]), one per
  unit that is not delivered and not waiting on an open decision, all in parallel. A unit whose
  `blocked.kind` is `waiting` (it was not ready at its admission) is listed and not started.
- Then, for each child as it returns: `story-close`, clerk, running
  `vsdd story checkpoint --story <id> --run <run> --json` ([[command:story-checkpoint]]). It writes
  the story's closure, opens the decision if one is owed and gives the story back. So a blocked
  story is known to a person when it blocks, not when the slowest story of its batch has ended.
- Given: the unit from the survey.
- Returns: story result; the story checkpoint's answer.
- Gate: none here. The batch was sized by the tool, so `runStories()` skips nothing in a correct
  run; a unit it does skip is given back at the close and the run ends `partial`.

### close

- Step and agent: `close`, clerk, running `vsdd checkpoint deliver --run <id>` ([[command:checkpoint]])
  (`close-2` only when it printed nothing once; a close that refuses with an error of its own is an
  answer: the run ends `failed` with the checkpoint's reason kept whole after the summary).
- Given: run id.
- Returns: close.
- Gate: none. The checkpoint settles any story the per-story step did not reach, flushes and
  releases the run.

## Details

- A `deliver` run measures nothing and reviews nothing beyond what each `story` child does. The
  integration measure is [[workflow:increment]]'s.
- A batch is not a unit: it has no closure, no decision and no id of its own. It is a run, and it
  writes story closures only.
- Before it takes a batch the survey does the upkeep the build owes: it descopes each story whose
  blocking decision is stored `rejected` and that nobody holds; it closes the closure of each story
  that was delivered in a run that never reached its checkpoint; it opens the `blocked` decision of
  each stalled story ([[topic:frontier]]). A run that finds only upkeep to do starts no story and
  ends `done`.
- A batch takes the stories at the merge first, in every integration state and at the bound: each
  runs its delivery step alone, which adopts the merge the host or a person made, or delivers the
  reviewed head a person approved ([[topic:frontier]], "At the merge"). An integration measure
  that waits for such a story's record waits for this batch ([[topic:increments]]).
- In a multi-repository project a batch is one member's ([[topic:multi-repo]]).
- **Progress.** A batch has no closure to close, and each story is assessed at its own end, before
  the batch's checkpoint. So the run record carries `progressed`, set once to true when a step
  record is stored for the run or a child of it, when a story's own end changed a closure or opened
  a decision, or when the upkeep changed a record. The checkpoint's `progress` is that value, or
  true when its own assessment changed a record; it is stored in the run record
  ([[record:run]], [[command:checkpoint]]). A batch every story of which was assessed at its own
  end, and a batch that did upkeep alone, both answer `progress: true`.

## Starting again

There is nothing to start again. A batch that was killed is not resumed: its stories are free once
its lock entries are released or stale ([[topic:run-lock]]), and the next `deliver` run takes them
when they are ready, each at its computed position, with the gates whose evidence is gone measured
again. The same command typed again starts a new batch from what the records say.

## Ends

`done` (every story of the batch is delivered or descoped; `next` is the route's: `deliver`,
`increment`, `wait` or `verify`); `needs_human` (only merge decisions opened); `blocked` (another
decision of a story opened; or a precondition was unmet, and then no run was opened); `partial`
(a story is left undelivered with no decision: the next batch takes it); `failed`. The return value
is a workflow result ([[schema:workflow-result]]); its `subject` is the empty string.

## Team use (decision D33)

After it holds its stories' lock entries the survey makes one `take` whose optional scopes are those
stories; a story another clone won first is listed in `elsewhere`, its lock entry is given back, and
no claim code is printed ([[table:team-delivery-more-checks]], T-ROLL). A batch takes no `cycle`
claim. A story's records are pushed at the story's own end ([[command:story-checkpoint]]).
```

`[SQ-15]` fixes which word wins when a merge decision and another decision both opened; what a
batch that took nothing ends on is settled above (no run is kept), and what `progress` is
(`[SQ-28]`) is settled in "Progress"; `[SQ-21]` names the step `story-close`.

### 3.5 `workflows/increment.md` (D 3, 4.3, 4.10, 4.12, 8.5, 8.7)

```
---
kind: workflow
id: increment
package: RD5
sources: [decisions.md#D43, pipeline.md#2.9.2]
---

# `increment`

Measures what landed since the last measure converged: the checks on a named commit of the target
branch, the reviews at that commit, and fix stories to convergence.

Arguments: `repo` (the member, at a hub). There is no subject: the survey takes up the open
increment, or cuts one. Preconditions: the specification is approved; the plan is ready; the
schedule stands; `[commands]` is configured; a measure is due ([[table:preconditions]]). Script
skeleton: [[topic:increment-script]]. One `increment` run a target at a time; batches run beside it.

## Stages in order

### survey

- Step and agent: `survey`, clerk, running `vsdd survey increment [--repo <r>] --wait 540 --json`.
- Given: the member, or none.
- Returns: survey; `subject` is the increment (`I-NNN`, at a member `I-NNN.<repo>`); the units are
  the increment's open fix stories, each locked and admitted into this run; `rounds_used`, `waived`;
  `config.frame` is `{increment, repo, fix_stories, pending}`; `limits.stories_per_run` is the
  number of units, as many fix stories as fit `limits.batch_agents` by width.
- Gate: preconditions, judged with the calling clerk's launch as the asker
  ([[topic:increments]], "When a measure is due"). An unmet one returns `blocked` with the rows
  and opens no run.
- `state: "pending"`, exit 0, while a merge stands on the target without its record
  ([[topic:increments]], "A merge is never measured without its record"): `config.frame.pending`
  names each story and who holds it, and the increment's closure lists them in `unrecorded`. The
  increment is open by then: the cut comes before the stop. The clerk asks again, as for any
  pending survey; the same launch gets the same run back, because the run its first call began is
  the asker's own and does not make the measure "not due".
- The survey's wait is bounded by the tool, because the clerk repeats a `pending` survey with no
  bound of its own: once `limits.gate_minutes` have passed since the run began, the survey no
  longer answers `pending` for a merge without its record. It answers exit 0 with its run, no
  unit, and `config.frame.pending` still filled. The run then starts no fix story and asks no
  gate: it ends `partial`, with the summary of "A gate that answers `pending`" below.

### fix stories of earlier rounds

- Step and agent: `story` as a child through `runStories()`, one per open fix story that does not
  wait on a decision.
- A fix story of this increment's own rounds that waits on a person (named in
  `config.frame.fix_stories`, its unit's `blocked.open` true) leaves the gate nothing to measure:
  the run asks no gate, records no round and ends `blocked`, the decision in its `decisions`, the
  summary "Increment <I> measured nothing: the fix story <id> waits on <decision>."

### gate

- Step and agent: `integration-r<k>`: clerk running
  `vsdd gate increment --increment <I> --run <run> --wait 540 --json` ([[command:gate-increment]]).
  Then in parallel: `review-adversary-l1-p<k>`, adversary (reviewer), method `review-increment`;
  `review-security-reviewer-l1-p<k>`, security-reviewer, when a member is critical, high or flagged
  security; `review-holdout-b<i>-l1-p<k>`, holdout-evaluator, one per batch of up to
  `holdout.batch` (12) scenarios; `review-ui-reviewer-l1-p<k>`, ui-reviewer, when a member has `ui`.
  The review loop is loop 1: the pass is the only number that moves.
- Given: the increment's tree, the commit range of the increment, the member story ids, the gate's
  `diff_patch`, the findings the story reviews deferred, the claims. The deferred findings are keys
  to account for, each member's unit carrying its own; for one that is not walled the lenses are
  also given the owner and the title it came with; a finding that is still there keeps that owner
  (the increment's fix story is of the kind the owner builds).
- Returns: increment gate data; review data; holdout data.
- Gate: `converge()` at the `increment` perimeter returns `converged` ([[topic:convergence]]).

### fix (inside the gate loop)

- Step and agent: `new-fix-r<k>`: clerk running
  `vsdd story new-fix --increment <I> --round <k> --run <run>` ([[command:story-new-fix]]), which
  writes the fix stories and admits each. Then `story` as a child for each fix story, through
  `runStories()` and its reserve check.
- Given: the round number.
- Returns: units; story results.
- Gate: every open finding is claimed fixed; the commit is the delivered fix story's `merged_sha`,
  and empty when its fix story was not delivered.
- A fix story's dispute has no channel at this gate: the script claims every open finding fixed with
  the delivered story's commit, so the arbiter rules on what the reviewers still uphold and can
  dismiss nothing as disputed; a finding upheld at the cap goes to a person.

### close

- Step and agent: `close`, clerk, running `vsdd checkpoint increment --run <id>` (`close-2` as in
  [[workflow:deliver]]).
- Given: run id.
- Returns: close.
- Gate: the command closes the increment only if the evidence supports it ([[topic:increments]],
  "The close").

## Details

- What `vsdd gate increment` measures and what a failed gate carries are [[command:gate-increment]].
  When the measured gate fails, its output already carries the fix units, so no separate `new-fix`
  clerk is needed in that case.
- **What a later pass reviews.** Other stories may land between two rounds, and they are in the
  increment's span. A reviewer that reviewed the pass before is given the whole of what landed since
  the commit it reviewed last (`<reviewed>...<sha>`): the fix stories and every other story merged
  in between, by id, and the hand commits. A reviewer that did not review the pass before is given
  the whole span: every reviewer of a new run's first pass, and a lens that only now became due
  because a `critical`, `high`, `security` or `ui` story joined the span between two rounds. The
  lenses a pass needs are those of every member of the span, not of the newcomers. Together the
  passes cover every commit of the span, each lens from the span's base. A late member's merge
  commit is given by name. Scenarios are evaluated again only if what landed changed product source,
  or a member cites a must-pass scenario's contract ([[topic:increments]]).
- **A gate that answers `pending`** (a merge without its record) is no end of the run. The clerk asks
  again, as it does for a job that still runs, until `limits.gate_minutes` have passed since the
  first such answer; only then the run ends `partial`, its summary "Increment <I> measured nothing:
  the merge of <ids> is on <branch> and is not recorded. /vsdd-factory:deliver adopts it." That
  line is true in every state: the story is at the merge, so a batch takes it though the measure
  is red or the bound is reached ([[topic:frontier]]). In a driven build the route names
  `deliver` for it while this run waits, and the wait is the time to launch one batch. The
  survey's wait for the same cause has the same bound, counted by the tool from the run's start:
  a survey answer that is not `pending` and still carries a filled `config.frame.pending` ends
  the run `partial` with the same summary, before any fix story or gate.
- **Progress.** The run's `progressed` is set when a round is recorded, when the increment closes,
  and as for a batch when one of its fix stories moves ([[workflow:deliver]], "Progress").
- Scenario scores become findings as [[topic:holdout-findings]] fixes them.
- A demo at the increment gate is not part of the gate. It can be switched on in project
  configuration (`evidence.wave_demo`).
- In a multi-repository project the increment, its rounds and its tree are a member's
  ([[topic:multi-repo]]).

## Starting again and limits

Where a re-entered run starts is the survey's answer alone: the survey takes up the open increment,
lists its open fix stories, and the gate loop counts the survey's `rounds_used` against the cap,
counted across runs. While a person's `direct` on `finding.<I>` stands, the survey answers
`config.revise` with the note and `rounds_used` at most the cap less one; the note reaches every
review, and the pass it buys skips the arbiter. Until then a run that starts with `rounds_used` at
the cap makes no pass and ends `blocked`, `cap`. A fix round that delivered nothing leaves the head
of the fixes where it was: the run ends `partial`, its summary naming the round and a child's
summary, and the same command typed again asks the survey, which reads the stored round.

- A fix round that did not fit beside the close reserve ends the run `partial` ("A fix round for
  <I> did not fit in this run."); the agent budget spent in a review ends it `partial` ("The agent
  budget of this run is spent."). Each remedy is the same command typed again.
- If the measuring run ends or dies before its fix stories are delivered, they are free like any
  story: the next batch takes them first, and the measure is due again when none is in flight. The
  new run's first pass reviews the whole span afresh, and a finding still there is raised again.
- On a team, a merge without its record that another clone holds (T-CUT) is waited for in the same
  way and for the same time; a run that outlasts it ends `partial`: "A merge without its
  record: <ids>." with each story's holder. The holding clone adopts the merge at its next
  `deliver` survey, in every state.

## An increment and open decisions

One rule, written here, in the route table ([[table:routes]]) and in [[topic:human-stops]].

- A story that waits on its own decision holds only what depends on it ([[topic:frontier]]). It is
  no member of any increment until it is delivered.
- An increment whose own gate waits on a decision (`finding.<I>`, opened when the gate loop reached
  its cap) is not closed, and no planned story is admitted until the decision is settled, because
  nothing more should be built on an integration head that has failed its gate and waits on a
  person. Stories in flight go on and land. While the increment is merely red and being fixed, a
  story is admitted only from the last head that converged ([[topic:increments]]).

The survey precondition "a measure is due" and the route's "could run" test are one function. A
scenario test holds the second case: an increment gate at its cap gives a route of "human" with that
decision on the first try, once nothing is in flight.

## Ends

`done` (the increment closed; `next` is the route's); `needs_human` (its decision at the cap);
`blocked` (a fix story waits on a person: the state is `held` and no planned story is admitted
until it is settled; or nothing is due, and then no run was opened); `partial`; `failed`. The return value is a workflow result ([[schema:workflow-result]]); the last step is a
clerk running `vsdd checkpoint increment --run <id>` ([[command:checkpoint]]).

## Feature flags (decision D31)

`vsdd gate increment` runs one more check, `flags` ([[command:gate-increment]]), and the product the
reviewers and the evaluator are given is started with the live temporary flags on
([[topic:flag-lifecycle]]).

## Team use (decision D33)

The run takes the `cycle` claim, so one clone at a time measures a cycle; the other clones' batches
go on meanwhile. A `cycle` claim another clone holds is an answer, not a refusal: the survey says
`state: "elsewhere"`, the script ends with no run kept, and no claim code is printed. A recorded
round, passed or failed, is pushed when it is recorded, by a partial sync of the increment's
closure, before the gate command answers; a push that fails is listed `not_pushed` and tried again
at the next round and at the checkpoint. So the other clones read `red` from their next opening
sync and not from this run's checkpoint. The gate's review accounts for each hand commit in the
increment's span ([[table:team-delivery-more-checks]], T-ROLL, T-CUT;
[[table:team-delivery-checks]], T-ITEMS).
```

### 3.6 `topics/deliver-script.md` (D 4.10)

````
---
kind: topic
id: deliver-script
package: RD5
sources: [decisions.md#D43, pipeline.md#2.11.3]
---

# deliver.js skeleton

The playbook it implements is [[workflow:deliver]]; the prelude stamped at its head is
[[topic:prelude]].

```js
export const meta = {
  name: 'deliver',
  description: 'Start one batch: deliver the stories that are ready now',
  whenToUse: 'Run after the plan is ready, as often as stories are ready. It takes no argument but repo.',
  phases: [{ title: 'Survey' }, { title: 'Stories' }, { title: 'Close' }],
}

// >>> prelude … <<< prelude   (the stamped prelude, [[topic:prelude]], stamped here)
```

The block below names the shape of `plugins/vsdd-factory/workflows/deliver.js`'s hand-written part.
The file is the one home of the code, and the file wins where the two differ.

```js
RUN.wf = 'deliver'
const a = parseArgs(args, '', ['repo'])

const out = {
  workflow: 'deliver', subject: '', status: '', summary: '', progress: false, decisions: [], next: { kind: '' },
  counts: { agents: RUN.agents, spikes: RUN.spikes }, agents: 0, spent: 0, spikes: 0, verdicts: [],
}
// end(word, why) is the one way out once a run id is known: the checkpoint's word is the run's.
// A close that printed nothing is asked once more; a close that refuses is an answer: the run ends
// failed with its reason kept whole after the summary; a close silent twice ends failed with the
// lock sentence.
// Arguments: a repo that fails safe() ends the run failed before any step.
// Survey: `vsdd survey deliver [--repo <r>] --wait 540 --json`, asked once more when the answer
// names no workflow, unless the tool was missing; a `pending` answer is asked again by the same
// clerk (the prelude's relay rule) and gives the same run and the same units back. ok false or an
// unmet precondition, and no run_id (a survey that took nothing answers so too): return blocked
// with the survey's error or the unmet rows and the survey's next; no lock is held and no
// checkpoint runs. A yes answer must carry config.frame.batch (an array); a lost key
// is asked for once more, then the run fails: "The clerk's relay lost <key>." applyLimits(s.limits)
// as everywhere: limits.stories_per_run is the number of units the tool took.
// Stories: the units to start are those not `delivered` whose blocked.open is not true, in survey
// order. runStories(units, extra, after): `after(u, r)` runs one clerk, step `story-close`, subject
// the story id: `vsdd story checkpoint --story <id> --run <run> --json`; its answer is kept beside
// the child's result and never changes it. skipped not empty: partial, "<d> of <n> stories of the
// batch delivered; <m> are left for the next batch."
// Close: `vsdd checkpoint deliver --run <id> [--outcome failed] --json`. There is no gate stage and
// no converge(). Every error lands in the one catch, which closes failed through the checkpoint.
// The summary of a launch whose survey took nothing (no run): "Nothing was left to take." with the
// survey's reasons. The summary of a run that did upkeep alone: "No story was ready; <n> records
// were settled."; its checkpoint answers progress true.
```

A batch of sixteen one-agent stories fills the sixteen slots of the run; the survey's clerk runs
before the children and the closing clerk after, and each story's `story-close` clerk runs when its
child has returned. The agent budget of a full batch is `16 x (40 + 1) + 30 = 686` of the run's 900.
````

### 3.7 `topics/increment-script.md` (D 4.10, 3.3, 3.6)

````
---
kind: topic
id: increment-script
package: RD5
sources: [decisions.md#D43, pipeline.md#2.11.3, pipeline.md#2.11]
---

# increment.js skeleton

The playbook it implements is [[workflow:increment]]; the prelude stamped at its head is
[[topic:prelude]]. It is 1.0's wave script from the fix story's stop on, with the changes named.

```js
export const meta = {
  name: 'increment',
  description: 'Measure what landed: run the increment gate and its reviews to convergence',
  whenToUse: 'Run when stories have landed since the last measure. It takes no argument but repo.',
  phases: [{ title: 'Survey' }, { title: 'Fix' }, { title: 'Gate' }, { title: 'Close' }],
}

// >>> prelude … <<< prelude
```

```js
RUN.wf = 'increment'
const a = parseArgs(args, '', ['repo'])
// out, refresh(), end(word, why): as wave.js had them; the converged-but-not-closed sentence reads
// "The gate loop converged, but the checkpoint answered <status>: the increment is not closed."
// Survey: `vsdd survey increment [--repo <r>] --wait 540 --json`. ok false or an unmet
// precondition, and no run_id: blocked, no checkpoint. state "elsewhere" (team use): return
// partial, "Increment <I> is being measured by <holder>'s clone.", next a person's, no run kept.
// A yes answer must carry config.frame.increment (safe()) and config.frame.fix_stories (an array);
// a key lost twice ends the run failed: "The clerk's relay lost <key>."
// A yes answer whose config.frame.pending is not empty: the survey's wait for a merge without its
// record outlasted limits.gate_minutes (the tool counts it from the run's start, because the
// clerk's relay repeats a pending answer with no bound of its own). No fix story starts and no
// gate is asked: end('partial', 'Increment <I> measured nothing: the merge of <ids> is on <branch>
// and is not recorded. /vsdd-factory:deliver adopts it.').
// I is the survey's subject; GI, the id the gate is asked for, is config.frame.increment.
// Fix stories of earlier rounds: the units that start run through runStories(units, extra) (no
// `after`: the run's checkpoint assesses its own children). A fix story of config.frame.fix_stories
// whose unit has blocked.open leads to no gate and no round: end('blocked', 'Increment <I> measured
// nothing: the fix story <id> waits on <decision>.').
// Gate: `integration-r<k>` runs `vsdd gate increment --increment <GI> --run <run> --wait 540
// --json`. There is no --settle. converge({ perimeter: 'increment', subject: I, cap:
// RUN.limits.rounds, used: s.rounds_used, waived: s.waived, holder: true, direct: <a revise note
// stands>, review, fix, arbitrate }).
// review(k, claims): the gate is asked; ok false: an unmeasured pass with the cause named. pending
// not empty (a merge without its record, in any mode): no pass and no stop: the same clerk asks
// the gate again, as for a job still running, until RUN.limits.gate_minutes have passed since the
// first such answer; then end('partial', 'Increment <I> measured nothing: the merge of <ids> is on
// <branch> and is not recorded. /vsdd-factory:deliver adopts it.'). Not passed: the
// round's findings are the pass; with none, the pass fails. Passed: the review steps of the gate
// stage of [[workflow:increment]] in one parallel(); a reviewer whose data.reviewed_sha is not the
// gate's sha, or an evaluator whose head is neither empty nor the sha, measured nothing. The
// reviewers of a pass are g.needs, the needs of every member of the span. A reviewer that reviewed
// the pass before is given what landed since: "<reviewedSha>...<g.sha>: the fix stories <ids>, the
// stories <ids> that landed meanwhile, and the hand commits <ids>." A reviewer that did not (pass
// 1 of a run, or a lens that became due at this pass) is given the whole span, "<base>...<g.sha>",
// and each late member's merge commit by name. The script keeps, per lens, the sha it reviewed."
// fix(open, advisory, k): the units are g.fix_units, else `vsdd story new-fix --increment <I>
// --round <k> --run <run> --json`'s; none: "No fix story could be written for round <k>: <error>."
// The children run; a skipped round is "A fix round for <I> did not fit in this run."; no child
// delivered: "No fix story of round <k> was delivered (<a child's summary>); this result's
// decisions say what waits." Else one claim per open finding, resolution `fixed`, commit the
// delivered story's merged_sha whose unit lists the key in fixes, else ''.
// arbitrate, the stops and the one catch: as wave.js had them.
// Close: `vsdd checkpoint increment --run <id> [--outcome failed] --json`.
```

1.0's simulation counted five agents for a wave's own stage with a clean gate; an increment's stage
is that stage, and costs more with the security and UI lenses and with fix stories. There are more
increments in a cycle than waves in its view, so the plan's estimate, which counts three agents a
wave of the view, is a floor.
````

### 3.8 `commands/frontier.md` (D 4.12, 10.2)

````
---
kind: command
id: frontier
package: RD2
sources: [decisions.md#D43]
---

# `vsdd frontier`

Read-only: every story of the cycle that is not delivered and not descoped, with its state and the
reason, in the order they would be taken.

## Syntax

`vsdd frontier [--cycle <id>] [--repo <name>] [--json]`. At a hub `--repo <name>` keeps the answer to
one member's stories; a name that is no `[[repo]]` entry is refused, exit 2. In a single project
`--repo` is refused, exit 2, `--repo <name>: this project is not a hub`.

## What it does

It prints what [[topic:frontier]] computes and writes nothing: no lock is taken, no run is opened,
no story is admitted. The cycle is `--cycle`, else the open cycle that is no hotfix, else the open
hotfix. The text form is one line a story, the stories in flight first, then ready, then blocked
(each with the number of stories that wait on it), then waiting and held:

```
Cycle auth-sso. Integration: I-004 red at 9c1e0a7; covered head 3f2a91c; 6 stories landed since.
Longest chain: 4 stories (S-1.01 <- S-1.02 <- S-1.03 <- S-1.07).
in flight  S-1.04  run r-20261207-1402-ab (session 3f1c…, last call 14:02, stale at 14:22)
ready      S-2.04  at the merge: its delivery records 9c1e0a7  P1  W-02
ready      S-2.01  from 3f2a91c  P1  W-03
blocked    S-2.03  finding.S-2.03; 5 stories wait on it
waiting    S-3.02  waits on S-3.01 (in flight in run r-20261207-1402-ab) and S-2.07 (blocked on finding.S-2.07)
held       S-4.02  waits: S-4.01 is in flight and writes the module parser too
stalled    S-4.03  depends on S-3.09, which was descoped by blocked.S-3.09
```

A legacy plan adds the line "this plan was scheduled by 1.0 and is built in its wave order;
/vsdd-factory:plan schedules it again to roll."

## Who may call it

Any caller, subject to its wall, as the read-only form of [[command:status]]. It prints no file
content and nothing of the holdout class.

## Writes

Nothing.

## Output and failure cases

With `--json`, the object of [[schema:frontier]]: `ok`, `cycle`, `repo`, `integration`
(`state`, `increment`, `covered`, `landed`, `unmeasured`), `counts` (`ready`, `in_flight`,
`waiting`, `blocked`, `held`, `stalled`), `chain` (`length`, `stories`), `stories` (each `id`,
`state`, `why`, `on`, `holder`, `base`, `priority`, `wave`, `merge`) and `error`. `merge` is true
for a story at the merge; such a story is listed first among the ready. `base` is the one value
that may ask git (a ready fix story's base is the target head now); `vsdd status` carries none. `held` counts the states `held_request`,
`held_integration` and `held_module`; a story that is `unplanned` is listed and counted in none.

| Exit | When | What is printed |
|---|---|---|
| 0 | an answer, also with no story left | the object, `ok: true` |
| 0 | no cycle is open | `ok: true`, `cycle: ""`, `stories: []`, `error: "no cycle is open"` |
| 1 | a record cannot be read | `ok: false`, `error: "<file>: <the reader's reason>"`; the stories that could be read are listed |
| 2 | usage | `--repo` in a single project; a name that is no member; `--cycle <id>` that names no cycle: `no cycle <id>` |
````

`[SQ-5]` (who may call it) and `[SQ-17]` (the six counts) mark the readings chosen.

### 3.9 `commands/gate-increment.md` (D 3.2 to 3.4, 4.5, 4.12, 6.3)

The page is `commands/gate-wave.md` with its subject changed. Its "Mutation, clone fidelity and the
UI check" section moves over with the words "the wave's range" read "the increment's range" and "a
story of the wave" read "a member of the increment"; its sentences on the mutation report, the kill
rate and the three due rules are otherwise 1.0's, word for word, and are not retyped here.

```
---
kind: command
id: gate-increment
package: RD3
sources: [decisions.md#D43, BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.2]
---

# `vsdd gate increment`

Runs every due increment check on a named commit of the target branch as one job: suite, lint,
build, mutation, clone fidelity and UI.

## Syntax

`vsdd gate increment --increment <I> [--repo <name>] --run <id>`. A job command
([[topic:long-commands]]). There is no `--only`: its whole check table runs. There is no `--settle`.
At a hub `--repo <name>` names the member whose increment the gate measures, else the run's
repository; a name that is no `[[repo]]` entry is refused, exit 2. In a single project `--repo` is
refused, exit 2, `--repo <name>: this project is not a hub`.

## What it does

It runs the suite, lint and build on the target head, read once and named in the answer as `sha`, in
a worktree the tool owns (`.worktrees/_increment/`), so the person's own checkout is never switched
and no delivery waits for the measure. It also runs mutation testing over the modules the
increment's range touched and the fidelity check for service clones a member touched. The checks run
in parallel inside the tool — checks in different trees run at once, and one tree's commands run in
table order — and a check whose tree is its own runs in a detached worktree beside the increment's;
the check list is in [[topic:gates]]. The worker holds `increment.lock` from before the increment's
worktree is forced to its last write, so the measured tree stands still, and a delivery, which never
touches that tree, cannot interleave with a measurement. While its job runs it prints the pending
output.

The increment must exist, be open, and the calling run must hold the target's increment scope
([[topic:run-lock]]). The members are the delivered stories of the cycle that are not covered and
whose merge is the head or an ancestor of it, read under `deliver.lock`, held for the read only
([[topic:increments]]). A story that is not delivered is no member and nothing waits for its
delivery; `metrics.in_flight` says how many stories are in flight. But **a merge is never measured
without its record**: after the head is read the gate looks for a story of the cycle that is not
descoped, whose merge the span holds and whose closure holds no `merged_sha`, by the
`Factory-Story` trailer of the span's commits and, for each story at the merge by its own records,
by the delivery's own question to the host (the pull requests of the story's branch, `host.find`,
through `host.plain_run`). A descoped story is skipped: its merge, should one stand in the span,
is a hand commit, as in 1.0 ([[topic:increments]]). While
one is found, or the host cannot be asked, the gate measures nothing: it answers exit 0 with
`pending` naming each story, its holder and the reason, starts no job and writes no evidence and no
round. It writes one thing: the increment's closure lists the stories found in `unrecorded`,
replaced when the set changed and emptied when none is left, and with team use the closure is
pushed at that write. A story listed there is at the merge, and the next batch takes it in every
state ([[topic:increments]], [[topic:frontier]]). This holds in every delivery mode and with team
use off; it is what 1.0's wave gate does for a member that is not delivered. The suite's own tests are the union of the members' red tests. The
base is the closure's stored `delivery.base`, written at the cut; the head must descend from it.

When the measured gate fails, its output already carries the fix units, so no separate `new-fix`
clerk is needed in that case; the command writes one fix story per fix group, at a location that
exists, takes its lock entry for the calling run and admits it under that run. The story's `source`
is the first finding's key, carried verbatim, by the rule 1.0's wave gate has for it; a group whose
key cannot be carried is answered as a line, never as a rewritten source.

A round is one head measured by one run: the result is cached per increment and head — a passing
record whose check table is today's is served without measuring again — and each measurement writes
one gate round, `gate-r<k>`, into the increment's closure, with the round counting per run and the
stories it covered. A failed round stores its findings cut as 1.0's wave gate cuts them. Past rounds
shrink oldest-first so the closure stays under its cap; about 36 rounds fit one increment, and a
round the store refuses even trimmed is answered as a failed gate (`the increment round was
refused: <code>`), never a crash. The rotation seed is drawn from the increment and the head; which
scenarios are due and how they are sampled is [[topic:increments]]. `.worktrees/_increment` is the
tool's while it is absent or a registered worktree of this repository on a detached head; anything
else is named, with the remedy for a person: a directory git does not register is moved out of
`.worktrees/`, a registered worktree is removed with `git worktree remove --force`.

The increment's fix rounds come through [[command:story-new-fix]]; a finding counts as fixed when
its fix story was delivered. In a multi-repository project the gate, its rounds and its tree are a
member's ([[topic:multi-repo]]).

## Mutation, clone fidelity and the UI check

(1.0's section of `commands/gate-wave.md`, with the two readings named above this page.)

## Who may call it

`clerk` ("integration-r<k>: clerk running `vsdd gate increment`").

## Writes

Evidence (`.factory/local/evidence/<I>/increment.<sha12>.json`, the log and the report beside it);
the increment's worktree (per member at a hub); the rounds of the increment's closure and its
`unrecorded` list ([[record:evidence]], [[record:closure]]). The increment gate data feeds the convergence loop's
`increment` perimeter ([[schema:increment-gate-data]]).

## Output and failure cases

Gate result; increment gate data ([[schema:gate-result]], [[schema:increment-gate-data]]): the 23
keys 1.0's wave gate data has, with `metrics.moved` gone and `metrics.in_flight` added. Measured
checks fail only on what the baseline does not list ([[record:baseline]]); the reference is the
suite's report at the increment's base, and a baseline that cannot be applied fails loud.

| Exit | When | `ok`, `passed`, `error` |
|---|---|---|
| 0 | the gate passed | `true`, `true`, `""` |
| 0 | the job still runs | the pending output of [[topic:long-commands]] |
| 0 | a merge without its record, in any mode (on a team: T-CUT) | `true`, `false`, "a merge without its record: <ids>"; `pending` holds `{story, holder, why}` for each (`why`: `trailer`, `host_merged` or `host_unreachable`), `metrics.elsewhere` each holder that is another clone; no job, no record, no round |
| 1 | a check failed | `true`, `false`, the failure; `findings` and `fix_units` carried |
| 1 | the increment is closed | `false`, `false`, "the increment <I> is not open (it closed at <sha12>)" |
| 1 | another increment is the open one | `false`, `false`, "the increment <I> is not open (the open increment is <X>)" |
| 1 | the run does not hold the increment scope | `false`, `false`, "run <id> does not hold the increment scope of <target>; run vsdd survey increment again" |
| 1 | the tree's lock is busy | `false`, `false`, "a measure or a started product holds .worktrees/_increment; run the same command again" |
| 1 | the span's history was rewritten or cannot be measured | `false`, `false`, `history_rewritten` or `history_unmeasured`, in 1.0's words |
| 1 | the run is unknown or ended | `false`, `false`, `run_unknown` or `run_ended`, in 1.0's words |
| 2 | `--increment` names no increment of the cycle, or is no `I-NNN` | "no increment <I> in cycle <cycle>" |
| 2 | `--settle` | "--settle is retired in 1.1: a story that waits on a person holds only what depends on it" |
| 2 | `--wave` | "--wave is retired in 1.1: vsdd gate increment --increment <I> --run <id> measures what landed" |

The retired command `vsdd gate wave`, in any form, answers exit 2: "gate wave is retired in 1.1:
vsdd gate increment --increment <I> --run <id> measures what landed".

An increment whose own gate waits on a decision is not closed, and no planned story is admitted
until it is settled ([[workflow:increment]]).

## Feature flags (decision D31)

The job gains one check, `flags`: the rows of [[table:flag-story-checks]] whose `form` names this job.

## Team use (decision D33)

Where T-NOTICE's `runs` cell has it act ([[table:team-delivery-checks]]), with team use on or off,
the gate lists the hand commits in the increment's span as `metrics.hand_commits`, each with its
patch. With team use on it is asked only by the clone that holds the `cycle` claim, and it measures
nothing while the span holds the merge of a story another clone holds whose record has not arrived
([[table:team-delivery-more-checks]], T-ROLL, T-CUT).
```

`[SQ-3]` marks the texts this page words itself (the design gives each case and its status, not the
words); `[SQ-25]` the exit status of each case; `[SQ-9]` the reading of `pending`.

### 3.10 `commands/story-checkpoint.md` (D 2.8, 4.8, 6.4)

```
---
kind: command
id: story-checkpoint
package: RD4
sources: [decisions.md#D43]
---

# `vsdd story checkpoint`

A story's own end inside a rolling run: writes the story's closure, opens the decision if one is
owed, and gives the story back.

## Syntax

`vsdd story checkpoint --story <id> --run <id>`.

## What it does

It does for one story what the checkpoint's `child_stories` row does for every story of a run
([[command:checkpoint]]): it stops the story's product, assesses the story from the run's step
records, the evidence and the tool's verdict, opens at most one decision for it (`spec-gap`,
`blocked`, `finding`, or `merge.<story>` for a delivery that awaits a merge), and writes the story's
closure: the position, the stage entries with their commits, the verdict and, for a delivered story,
`state: closed`. Then it flushes the story's own paths (the `covers_paths` of its claim scope,
[[table:work-claim-scopes]]) and releases the story's lock entry ([[topic:run-lock]]). The run stays
live and keeps its other stories. From that moment the story is nobody's: delivered, or waiting on
its decision, or free for the next batch. When the assessment changed the closure or opened a
decision, the command sets the run's `progressed` ([[record:run]]). The entry is released under
the lock table's file lock and after the story's records are written, so a take that counts the
unmeasured stories finds the story in the records or in the table and never in neither. A story
whose delivery answered `queued`, or that awaits a person's merge, is given back like any other:
it is at the merge, it stays in the unmeasured count, and the next batch takes it first
([[topic:frontier]], "At the merge").

It is idempotent: a closed closure is assessed no more, and a story the run no longer holds answers
`released: false` and changes nothing. The stuck rule is unchanged: it counts runs, and a story's own
end and its batch's checkpoint are one run.

A story that was delivered in a run that never reached its checkpoint, and that no live run holds,
is closed the same way by the next rolling survey of the clone, with the run id the closure's
`delivery.run` names ([[workflow:deliver]], "Details").

## Who may call it

`clerk` (the step `story-close` of [[workflow:deliver]]).

## Writes

The story's closure and decision records ([[record:closure]], [[record:decision]]); the lock table
([[record:lock]]).

## Output and failure cases

The object of [[schema:story-checkpoint-result]]: `ok`, `story`, `position`, `state` (the closure's:
`open` or `closed`), `decision` (the id opened or standing, else `""`), `released`, `pushed`,
`error`.

| Exit | When | What is printed |
|---|---|---|
| 0 | the story was settled, also when nothing was left to do | `ok: true` |
| 1 | the run is unknown or ended | `ok: false`, `run_unknown` or `run_ended`, in 1.0's words |
| 1 | the story is not in the run | `ok: false`, `story_not_in_run`, in 1.0's words |
| 1 | the store is busy | `ok: false`, "a flush is running; run the same command again" |
| 2 | usage | an unsafe id; `--story` or `--run` missing |

## Team use (decision D33)

After the flush it syncs the story's paths alone: its closure, its red copy, its decisions; its
claim's removal when the story is delivered or descoped; its hand-off (the branch pushed under its
own name, the pushed head recorded) when it is undelivered and begun. Nothing of another story
travels in that sync, and no target branch is moved. `pushed` says whether the remote took it; a
busy `sync.lock` is `pushed: false` with exit 0, and the batch's checkpoint pushes what is left
([[table:work-claim-checks]], T-HANDOFF, T-RELEASE).
```

`[SQ-13]` marks the reading of a busy `sync.lock` at a story's own end. `[OD-8]`: under the other
way the "Team use" section reads "The story's own end writes locally and frees the story in the
clone; the push waits for the batch's checkpoint, as in 1.0", and `pushed` is always `false`.

### 3.11 `workflows/wave.md`, rewritten whole (D 4.10, 9.3)

GOES: the whole page (148 lines; its text moves to `workflows/deliver.md` and
`workflows/increment.md`, and its section "Waves and open decisions" to "An increment and open
decisions" of the second).

STANDS:

```
---
kind: workflow
id: wave
package: RD9
sources: [decisions.md#D43]
---

# `wave`

Retired in 1.1. It starts nothing and says what took its place.

Arguments: any, read by nothing. Preconditions: none. It runs no survey, opens no run and takes no
lock.

## What it does

The script returns at once, before any step:

- `status`: `blocked`
- `summary`: "wave is retired in 1.1: /vsdd-factory:drive runs the build; /vsdd-factory:deliver
  starts one batch; /vsdd-factory:increment measures what landed."
- `next`: `{ "kind": "human", "command": "", "args": {} }`
- `progress`: `false`

Its `meta`: name `wave`; description "Retired in 1.1: use drive, deliver or increment"; one phase,
`Retired`. It holds no `workflow()` call and no step; the roster row is `wave = { calls = [] }`.

## Why it is kept

A person who learned 1.0 types `/vsdd-factory:wave`. A command that is gone answers with the
platform's "unknown workflow"; a command that stays and says where the work went costs one script of
a few lines. The route never names it.

## Ends

`blocked`, always. The return value is a workflow result ([[schema:workflow-result]]).
```

### 3.12 `topics/waves.md`, rewritten whole (D 2.6, 4.1, 4.11)

GOES: the whole page (38 lines).

STANDS `[OD-1]`:

```
---
kind: topic
id: waves
sources: [decisions.md#D43, state.md#2.5, pipeline.md#2.9.5]
---

# What a wave is: a view of the plan

A wave is a group of the plan's stories that a person reads. It is a view: computed on request, not
stored, and it holds no story back. A story starts when every story it depends on is delivered,
whatever wave the view gives it ([[topic:frontier]]). What is measured is not a wave but an increment
([[topic:increments]]).

- **How it is computed.** By the layering 1.0 scheduled with, with nothing fixed and nothing done but
  the stories delivered in earlier cycles: each `repo-setup` chore alone, then each `toolchain` chore
  alone, by id; then a wave takes the stories whose dependencies are placed earlier, by priority
  then id, up to `limits.stories_per_wave_run` ([[command:plan-schedule]]). So the same plan gives
  the same waves on every call, the ids are the `W-NN` 1.0 would have given the same plan, and the
  view does not move as stories land.
- **Who reads it.** `vsdd plan schedule` answers it in `metrics.waves`; the plan review is given it;
  the plan gate's `P-SCEN` judges hidden-scenario coverage on it ([[command:gate-plan]]); the
  estimate counts its waves ("3 a wave"); `vsdd status` shows each wave with a derived state, and
  `vsdd status --wave W` lists its stories ([[topic:status-report]]).
- **The derived state of a wave.** `passed` when every story of it is delivered or descoped and
  every delivered one is covered by a closed increment; `gating` when every story is delivered or
  descoped and one is not yet covered; `open` otherwise. All waves `passed` is the fact it was in
  1.0: every planned story delivered, every landing measured and converged.

The wave identifier is `W-NN`, computed per cycle by the view ([[table:identifiers]]).

Beside the view the plan gate answers the longest chain of dependencies (`metrics.chain`: its length
and its stories), which is the figure that bounds the build.

## What the schedule step computes

The schedule-and-readiness step of the `plan` workflow runs `vsdd plan schedule` as one job. It
produces the baseline check; the view; the assignment of each hidden scenario to the earliest wave
of the view that covers its contracts, for the plan gate alone ([[artifact:holdout-scenario]]); the
plan gate result; the longest chain; an estimate of stories, waves and agents; and, on a pass, the
`schedule` object of the plan's closure, the witness that the gate passed for this plan
([[record:closure]]).

A story's closure record holds `admitted_by` and its gate evidence identities ([[record:closure]]).
Whether a story is in progress is derived: it is admitted and not done ([[topic:stored-and-derived]]).

## A plan that 1.0 scheduled

Its closure holds a stored `waves` map and no `schedule`. The map is read as order until the plan is
scheduled again ([[topic:frontier]]); it is never written again.
```

## 4. The pages that state the rule, one by one

The 22 files the map proofs-pages-and-methods lists in its 1.11. "GOES" quotes the page as it
stands; "STANDS" is the text in its place.

### 4.1 `workflows/wave.md`

Rewritten whole: part 3.11. Every sentence that stated the rule goes: lines 12 to 14
("Preconditions: the plan is ready; the baseline check passed; every earlier wave is closed;
`[commands]` is configured"), 24 to 25, 116 to 123 and 125 to 127. What stands for each is in
`workflows/deliver.md` (the preconditions), in `workflows/increment.md`, "An increment and open
decisions" (the two bullets and the one-function sentence), and in `topics/frontier.md` (a story that
waits on a person).

### 4.2 `tables/preconditions.toml` (D 4.3)

GOES (lines 23 to 25):

```
[[precondition]]
workflow = "wave"
beyond_common = "The plan is ready; the baseline check passed; every earlier wave is closed; [commands] is configured"
```

STANDS:

```
[[precondition]]
workflow = "deliver"
beyond_common = "The plan is ready; the schedule stands; [commands] is configured; a story can be taken for a new batch (a story at the merge in every integration state), or upkeep is owed (a rejected story to descope, a delivered story whose closure is not closed, a stalled story without its decision)"

[[precondition]]
workflow = "increment"
beyond_common = "The plan is ready; the schedule stands; [commands] is configured; a measure is due ([[topic:increments]])"
```

GOES (lines 27 to 30):

```
[[precondition]]
workflow = "story"
beyond_common = "The specification is approved; the story is admitted (it is in an open wave, or a fast route or a fix round admitted it); its dependencies are delivered; [commands] is configured"
note = "standalone"
```

STANDS:

```
[[precondition]]
workflow = "story"
beyond_common = "The specification is approved; the story is ready (every story it must follow is delivered and nothing holds it: [[topic:frontier]]); [commands] is configured"
note = "standalone"
```

GOES (line 34, the clause): "every wave is closed, or the cycle has no plan (its route is trivial,
bugfix or hotfix, or its kind is maintenance) and every story admitted to it is delivered"

STANDS: "in a cycle with a plan, the plan is closed, every plan member and every story a run
admitted in the cycle is delivered or descoped, no increment is open, and no delivered story of the
cycle is uncovered (each is listed in a `done` round of a closed increment); or the cycle has no plan (its route is trivial, bugfix or
hotfix, or its kind is maintenance) and every story admitted to it is delivered"

GOES (lines 74 to 79, inside the comment on the named rows): "`story_admitted` (the story is in the
open wave, or its closure carries `admitted_by`)", "`baseline_check` (the plan closure carries
`waves`)", "`earlier_waves_closed` (each key of `waves` sorting before the subject's wave is closed)".

STANDS, in the same comment:

```
# `story_admitted` (the story's state in the frontier, asked with the caller's launch as the asker,
# is `ready`; an unmet row says the state's words: [[topic:frontier]]), `dependencies_delivered`
# (every `depends_on` story holds `delivery.merged_sha`), `commands_configured` (`[commands]` names
# `test` and `test_report`), `plan_ready` (the plan unit is closed and no `plan` decision is open),
# `schedule_stands` (the plan closure carries `schedule` and its `order` equals the order digest,
# computed now, of the stories `schedule.members` lists; a story file that is no member never moves
# it; for a plan 1.0 scheduled, `waves` is not empty), `no_legacy_run` (the lock table holds no
# entry of a run whose workflow is `wave`), `story_takeable` (the caller's launch already has a
# live run that holds a story; or the frontier's batch for a new run holds a story, a story at the
# merge among them whatever the integration state and the unmeasured count; or upkeep is
# owed; nothing is written and no lock is taken on an unmet row), `increment_due`
# (`increments.due`, records alone, asked with the caller's launch as the asker, so that the run
# this clerk's first call began does not make the measure "not due" for its second:
# [[topic:increments]]), `verify_ready` (the verify row's clause
# above, read through the frontier and the increments, with the release decision absent, stale or
# revise)
```

The unmet rows' words (exit 1 from the survey, every unmet row listed, nothing written):

| Row | Words |
|---|---|
| `schedule_stands`, a plan that changed | "the plan changed since it was scheduled: run /vsdd-factory:plan" |
| `schedule_stands`, a plan never scheduled | "the plan is not scheduled: run /vsdd-factory:plan" |
| `story_takeable` | "nothing can be taken now: <n> stories are in flight; <m> wait on stories not yet delivered; <I> is <state> and holds <k>." The clauses with a count of zero are left out; where a limit stops it the sentence ends "; the limit of <n> stories in flight is reached." or "; the limit of <n> batches is reached." |
| `increment_due`, nothing landed | "no measure is due: no story has landed since <sha12>" |
| `increment_due`, fewer than `limits.measure_after` landed and work goes on | "no measure is due: <n> stories have landed since <sha12> and <m> are in flight (a measure is cut at <limits.measure_after>)" |
| `increment_due`, a run of another launch measures | "increment <I> is being measured by run <id> (stale at <time>)" |
| `increment_due`, a fix story in flight in a run that is not the asker's | "increment <I> waits for its fix story <id>, in flight in run <id>" |
| `increment_due`, a fix story waits on a person | "increment <I> waits: its fix story <id> waits on <decision>; no planned story is admitted until it is settled" |
| `increment_due`, its own decision is open | "increment <I> waits on <decision>: no planned story is admitted until it is settled." |
| the `increment` survey, a merge without its record (no row of `increment_due`: exit 0, `state: "pending"`; the increment is open and lists the story in `unrecorded`) | "a merge without its record: <id> is on <branch> and is not recorded (<holder>)", the holder being "run <id> holds <id>", "<id> waits on <decision>", or "the next batch takes <id> and its delivery records it"; on a team: "<id> was merged at the host by <holder> and its record has not arrived; the measure waits for that clone's next sync" |
| `no_legacy_run` | "a wave run of 1.0 is still open (run <id>): it ends through vsdd checkpoint wave --run <id>" |
| `story_admitted` | the frontier's words for the state ([[topic:frontier]]) |
| `verify_ready` | "<id> is not delivered", "increment <I> is open", or "<n> stories landed after the last measure: run /vsdd-factory:increment" |

The row of `plan` (lines 19 to 21) is unchanged: it asks nothing of the plan unit, so a plan run
typed on a closed plan whose schedule is stale, or on a legacy plan, passes it `[SQ-12]`.

### 4.3 `tables/routes.toml` (D 2.10, 4.4, 7.5)

GOES (header, lines 19 to 20): "A story waiting on its own decision does not stop later waves; a
wave whose gate is waiting on a decision does ([[workflow:wave]])."

STANDS: "A story waiting on its own decision holds only what depends on it; an increment whose gate
is waiting on a decision stops every admission of a planned story ([[workflow:increment]])."

GOES (header, lines 29 to 30): ""The plan is ready", the precondition of `wave`, means that unit is
closed and no `plan` decision is open."

STANDS: ""The plan is ready", the precondition of `deliver` and `increment`, means that unit is
closed and no `plan` decision is open."

GOES (header, lines 39 to 40 and 41 to 42, the mode summary): "`brief` -> stop `brief` -> `spec` ->
`plan` -> `wave` -> `verify` -> stop `release`" and "feature standard `feature` -> stop `spec` ->
`plan` -> `wave` -> `verify` -> `release`".

STANDS: "`brief` -> stop `brief` -> `spec` -> `plan` -> `deliver` and `increment`, as often as the
frontier and the measure ask -> `verify` -> stop `release`" and "feature standard `feature` -> stop
`spec` -> `plan` -> `deliver` and `increment` -> `verify` -> `release`".

ADDED to the header, after the "Could run" paragraph:

```
# Rolling runs. `deliver`, `increment` and the standalone `story` are rolling runs: several may be
# live on one branch ([[topic:run-lock]]). The lock row answers the person's "wait" line for a live
# exclusive run only. While a rolling run is live, or a launch of one is pending, on the branch
# scope a row's exclusive workflow would take, that row (`plan`, `spec`, `feature`, `verify`,
# `release`, `maintain`, `multi`) answers `wait` in its place. A hotfix's rows are judged against
# the hotfix branch's scope, where no batch runs; and while the hotfix's own run is live the walk
# goes on to the product cycle's `increment`, `deliver` and `wait` rows, and to no other row of it
# ([[topic:hotfix-cycle]]). The frontier, the settlement holds, the integration state, the live
# rolling runs and the pending launches are computed once a walk, from records alone: no row asks
# git or the host. A pending launch is a line of [[record:workflow-launch]], of any session of the
# project, whose workflow is `deliver` or `increment`, that is no resume, that no run record
# carries as `launch`, and that is younger than `state.launch_pending_seconds`. `wait` is a kind
# of `next`: {kind: "wait", command: "vsdd status --json --wait 100", args: {runs: [<run ids>],
# pending: [<launch ids>], reason}}.
# The stop for no progress is the first row for a session whose driver flag is on
# ([[record:driver-flag]]): when its last two rolling runs, in the order they ended, ended with
# `progressed` false, or its last three launches of `deliver` or `increment`, one after the other,
# began no work (no run record carries the launch, or the run that does was ended by its survey
# with `nothing_taken`), `next` is "human: two runs in a row made no progress: <run>, <run>.
# /vsdd-factory:drive starts again." (or "three launches in a row found nothing to take: <launch>,
# <launch>, <launch>. /vsdd-factory:drive starts again."). A launch whose run took a story sets
# the second count back; a run ended `nothing_taken` is no idle run.
```

GOES (lines 64 to 66):

```
[[row]]
condition = "A run lock is held by a live run"
next = "human: wait, or inspect the run; a run that stopped in this session continues when its command is run again, and vsdd lock release frees its lock"
```

STANDS:

```
[[row]]
condition = "A run lock is held by a live exclusive run"
next = "human: wait, or inspect the run; a run that stopped in this session continues when its command is run again, and vsdd lock release frees its lock"
```

GOES (lines 100 to 102):

```
[[row]]
condition = "A cycle is open: a spec-gap decision was settled amend and nothing else in the open wave can run"
next = "feature with amend"
```

STANDS (at the same place in the table `[SQ-12]`):

```
[[row]]
condition = "A cycle is open: an amendment request is open (a spec-gap decision was settled amend), no rolling run is live, no story is ready and no measure is due"
next = "feature with amend"
```

GOES (line 135, the plan row's condition, its last sentence): "Or, in any open cycle, an amendment
was approved and the plan has not been re-traced"

STANDS: "Or, in any open cycle, an amendment was approved and the plan has not been re-traced. Or
the plan is closed and its schedule is stale: the order digest of the stories `schedule.members`
lists is not the stored one (a member's `depends_on`, `priority`, `kind`, `impl_method`, `repo`,
`modules` or `status` changed, or a member's file is gone). A story file that is no member (a fix
story the tool filed and has not yet admitted, a story a person added) does not make the schedule
stale". The row answers `wait` while a rolling run is live or a launch is pending on the plan's
branch scope.

GOES (lines 138 to 164, four rows and the hub comment):

```
[[row]]
condition = "A cycle is open: every unit of the open wave that could run is held by its active settlement request (the spike request or amendment request a settled amend or open-spike owes; nothing else can run)"
next = "human: the stories wait on their settlement requests, each named with its spike or amendment (args.spikes lists the spike names and amendment request ids)"

[[row]]
condition = "A cycle is open: every unit that could run waits on an open decision"
next = "human: the list of decisions"

[[row]]
condition = "A cycle is open: a wave is open, or a later wave has runnable stories"
next = "wave"
```

(with the comment of lines 149 to 160, "At a hub the wave answer names the member: … `ingest`, with
`args.repo` once another member's baseline stands.") and

```
[[row]]
condition = "A cycle is open: all waves closed (or, in a cycle with no plan, which is one whose route is trivial, bugfix or hotfix or whose kind is maintenance, a story admitted and every admitted one delivered or descoped), the release decision is absent, stale or revise, and verify has not converged on the current commit"
next = "verify"
```

STANDS, in this order:

```
[[row]]
condition = "A cycle is open with a ready plan: a measure is due, no increment run is live and no increment launch is pending (with team use on: and no other clone holds the cycle claim)"
next = "increment"

[[row]]
condition = "A cycle is open with a ready plan: a story can be taken or upkeep is owed (the survey's row story_takeable, for a new run), fewer than limits.batch_runs deliver runs are live or pending, and no deliver launch is pending for the target"
next = "deliver"
# At a hub `args.repo` is the first member, in the configuration's order, that has a ready story
# (for `deliver`) or a due measure (for `increment`), passed over while an open decision on its
# increment makes its survey wait. With no cycle open and the walk answered done or the brief
# line, a member without its baseline (its standing `ingest` closure) answers `ingest`, with
# `args.repo` once another member's baseline stands.

[[row]]
condition = "A cycle is open: a rolling run of this clone is live or a launch is pending, and nothing more can be launched"
next = "wait: <n> batches and <k> measure are running; <m> stories are in flight; nothing more can be taken now. (args.runs lists the live rolling runs, args.pending the pending launches; with only a launch pending: a batch launched at <time> has not begun yet.)"

[[row]]
condition = "A cycle is open, team use is on: no rolling run is live in this clone, nothing can be taken here, and stories of the cycle are in flight in other clones"
next = "human: the stories left are held by other clones, each named with its holder (<id> is held by <holder>); nothing waits inside a run: run /vsdd-factory:drive again when they have landed"

[[row]]
condition = "A cycle is open: nothing is in flight, nothing is ready, and every story that is not delivered is held by its active settlement request (the spike request or amendment request a settled amend or open-spike owes)"
next = "human: the stories wait on their settlement requests, each named with its spike or amendment (args.spikes lists the spike names and amendment request ids)"

[[row]]
condition = "A cycle is open: nothing is in flight, nothing is ready, and a decision is open (a story's own, or the open increment's), or a story is stalled"
next = "human: the list of decisions; for a stalled story its line: <id> depends on <dep>, which was descoped by <decision>: amend the plan (/vsdd-factory:plan) or reject blocked.<id>."

[[row]]
condition = """A cycle is open: the build is complete and measured - the plan is closed, every plan member and every story a run admitted is delivered or descoped, no increment is open and no delivered story of the cycle is uncovered \
(or, in a cycle with no plan, which is one whose route is trivial, bugfix or hotfix or whose kind is maintenance, a story admitted and every admitted one delivered or descoped) - \
the release decision is absent, stale or revise, and verify has not converged on the current commit"""
next = "verify"
```

The row for stories held by other clones carries 1.0's T-WAVE answer over (a `human` line naming
each holder) `[SQ-29]`. The `wait` sentence is written "<n> batch is" for one batch, "and <k> measure" is left out when no
`increment` run is live, and "1 story is in flight" for one `[SQ-18]`. The fixture the page names
"a wave gate at its cap" (`packaging/tests-python.md` line 64) becomes "an increment gate at its cap
gives human with that decision on the first try, once nothing is in flight".

### 4.4 `commands/gate-wave.md`

The page leaves; `commands/gate-increment.md` (part 3.9) takes its place. The sentences that stated
the rule:

| GOES | STANDS (in `commands/gate-increment.md`) |
|---|---|
| "Nothing is measured while a story of the wave is pending: the pending stories are named, and the measurement waits for them. A story the wave's survey has descoped is not pending: the gate measures the wave without it." (30 to 32) | "A story that is not delivered is no member and nothing waits for its delivery; `metrics.in_flight` says how many stories are in flight. But a merge is never measured without its record: while the span holds the merge of a story that is not descoped and whose closure holds no `merged_sha`, the gate measures nothing and names the story in `pending`. A descoped story is skipped: its merge, should one stand in the span, is a hand commit, as in 1.0." |
| ""With `--settle` it first moves stories that wait on a person to a later wave, together with their dependents, when no delivered story depends on them, creating a trailing wave if this is the last one; it reports any story that still blocks the gate in `pending`." Only the wave that is open is measured; a wave emptied by `--settle` is measured with the integration head as its base." (34 to 37) | "There is no `--settle`." and "The increment must exist, be open, and the calling run must hold the target's increment scope." |
| ""When everything left in the wave waits on decisions the run returns `needs_human` and the route names them"; a wave whose own gate waits on a decision is not closed, and no later wave starts." (99 to 101) | "An increment whose own gate waits on a decision is not closed, and no planned story is admitted until it is settled." |
| "The worker holds the local delivery lock from before the integration worktree is forced to its last write, so a delivery cannot interleave with a measurement." (28 to 29) | "The worker holds `increment.lock` from before the increment's worktree is forced to its last write, so the measured tree stands still, and a delivery, which never touches that tree, cannot interleave with a measurement." |

### 4.5 `topics/human-stops.md` (D 2.4, 3.5, 7.5)

GOES (lines 76 to 78): "These are queued, not blocking: the blocked unit waits, and the route
continues with every other unit that does not depend on it. The one exception is a wave whose own
gate waits on a decision, which holds the waves after it ([[workflow:wave]])."

STANDS: "These are queued, not blocking: the blocked unit waits, and the route continues with every
other unit that does not depend on it. The one exception is an increment whose own gate waits on a
decision: until it is settled no planned story is admitted, and the stories in flight go on and land
([[workflow:increment]], [[topic:increments]])."

GOES (lines 176 to 178): "Specification gaps found during a wave are batched: the stories wait, the
wave finishes, and one amendment run covers them all, inside the open cycle ([[topic:amendments]])."

STANDS: "Specification gaps found during a build are batched: the stories that wait on a gap are
held, every other story goes on, and when no rolling run is live and no story is ready one amendment
run covers every open gap, inside the open cycle ([[topic:amendments]])."

### 4.6 `workflows/verify.md` (D 3.7, 7.4)

GOES (lines 21 to 23): "Preconditions: a cycle is open; every wave is closed, or the cycle has no
plan (its route is `trivial`, `bugfix` or `hotfix`, or its kind is `maintenance`) and every story
admitted to it is delivered ([[table:preconditions]])."

STANDS: "Preconditions: a cycle is open; in a cycle with a plan, the plan is closed, every plan
member and every story a run admitted in the cycle is delivered or descoped, no increment is open,
and no delivered story of the cycle is uncovered (each is listed in a `done` round of a closed
increment); or the cycle has no plan (its
route is `trivial`, `bugfix` or `hotfix`, or its kind is `maintenance`) and every story admitted to
it is delivered ([[table:preconditions]]). `verify` is an exclusive run: it starts when no rolling
run is live on its branch, and nothing lands beside it but its own fix stories, which are the
release perimeter's and are not counted as landings no increment covers ([[topic:increments]])."

GOES (line 119, the clause): "whose reserve check applies here as it does in `wave`"

STANDS: "whose reserve check applies here as it does in every workflow that runs child stories"

The page's sentence that every passed round of the release gate "evaluates the whole rotation sample
again" stands as written `[OD-10]`; part 5.3 gives what the release gate's sample is.

### 4.7 `workflows/story.md` (D 2.7, 4.3)

GOES (lines 14 to 15): "Nesting rule: `wave`, `feature`, `verify`, `maintain` and `multi` may call
`story`."

STANDS: "Nesting rule: `deliver`, `increment`, `feature`, `verify`, `maintain` and `multi` may call
`story`."

GOES (lines 19 to 21): "Preconditions (standalone): the specification is approved; the story is
admitted (it is in an open wave, or a fast route or a fix round admitted it); its dependencies are
delivered; `[commands]` is configured. See [[table:preconditions]]."

STANDS: "Preconditions (standalone): the specification is approved; the story is ready — every
story it must follow is delivered and nothing holds it ([[topic:frontier]]); `[commands]` is
configured. See [[table:preconditions]]. A standalone `story` run is a rolling run: it holds its
story's lock entry and may run beside batches ([[topic:run-lock]])."

GOES (lines 26 to 27): "and `vsdd story new-fix` (or the `fix_units` of a failing `vsdd gate wave`)
for fix stories."

STANDS: "and `vsdd story new-fix` (or the `fix_units` of a failing `vsdd gate increment`) for fix
stories."

GOES (lines 27 to 29): "Admission checks the story, records it in the run and in the cycle's closure
records, creates the branch `story/<id>` from its base ([[topic:worktrees]]) and the worktree, all
under the parent's lock, and returns the full story unit of [[schema:story-unit]]."

STANDS: "Admission checks the story, that the run holds it and that it is ready, records it in the
run and in the cycle's closure records, creates the branch `story/<id>` from its base
([[topic:frontier]], [[topic:worktrees]]) and the worktree, all under the story's lock entry, and
returns the full story unit of [[schema:story-unit]]."

The stages of the page, its gates, its review, its evidence and its delivery are unchanged, and
`story.js` is byte for byte 1.0's.

### 4.8 `workflows/multi.md` (D 6.7)

GOES (lines 66 to 67): "and a wave of the cycle is closed or the verification readiness holds."

STANDS: "and an increment of the cycle is closed in a member or the verification readiness holds."

GOES (lines 96 to 101): "Waves are project-wide (the plan's wave map covers every story), but a wave
is built and gated repository by repository, since each `wave` run takes the lock of one repository
and branch. The wave's closure record, its gate rounds and its integration worktree are therefore
per repository: `cycles/<cycle>/units/wave.<W-NN>.<repo>.json` and `.worktrees/_integration/<repo>/`.
A wave is closed when every repository that has stories in it has closed its part, and the survey's
"every earlier wave is closed" reads that."

STANDS: "The plan and its view are project-wide, but the build is a member's: a `deliver` run takes
the stories of one member (`repo=`), under that member's branch scope and story scopes, and an
increment is a member's own, `cycles/<cycle>/units/increment.<I-NNN>.<repo>.json`, measured in
`.worktrees/_increment/<repo>/` in the member's repository with the member's view of the
configuration. No increment spans two members. A dependency may cross members: a story of one
member that depends on a story of another waits for that story's delivery, read from the hub's one
store. Two members' batches run side by side in one clone. A hub-level run (`multi`) takes every
member's branch scope exclusively, all or nothing, so it runs only when no member has a rolling run
live. There is one `deliver.lock` and one `increment.lock` for the hub: two members' increment trees
are never forced at the same time. Team use at a hub stays refused, so the story lock entries are
the only claim there."

### 4.9 `topics/team-use.md` (D 6.1 to 6.4)

GOES (line 25, the table's first cell): "Work claims: scopes, taking, releasing, taking over; a wave
on a team"

STANDS: "Work claims: scopes, taking, releasing, taking over; a build on a team"

GOES (lines 58 to 59): "5. **Checkpoint.** It pushes state and the branches of stories in flight,
and gives up the run's claims (T-RELEASE, T-HANDOFF)."

STANDS `[OD-8]`: "5. **A story's end, and the checkpoint.** A story's records and, when it is
undelivered and begun, its branch are pushed at the story's own end; the run's checkpoint pushes
what is left and gives up the run's claims (T-RELEASE, T-HANDOFF)."

GOES (lines 65 to 66): "9. **Close the wave and release.** Whoever holds the cycle claim runs the
gate. Commits made by hand in the range are listed and must be reviewed (T-NOTICE, T-ITEMS)."

STANDS: "9. **Measure and release.** The clone that holds the cycle claim measures what landed; the
other clones' batches go on meanwhile. Commits made by hand in the span are listed and must be
reviewed (T-NOTICE, T-ITEMS)."

GOES (lines 72 to 73, two table rows): "| Different stories, of one wave or of different ones | Each
is one `story.<id>` claim, one branch and one closure record |" and "| A story being built while
another clone drives its wave, plans, verifies or amends the specification | A standalone `story`
run takes no `cycle` claim |"

STANDS: "| Different stories, in batches or one by one | Each is one `story.<id>` claim, one branch
and one closure record |" and "| Batches on several clones while one clone measures an increment |
A `deliver` run and a standalone `story` run take no `cycle` claim |"

GOES (lines 78 to 82): "One thing is put in a row: the cycle-level runs of one cycle (`spec`, `plan`,
`feature`, `wave`, `verify`, `release`), which all take that cycle's `cycle` claim. That is a choice,
and it costs no parallel work: the pipeline's own preconditions already let only one of them run at a
time in a cycle, since each wave needs the one before it closed and `verify` needs them all. The
claim only makes sure that the one that runs is on one clone."

STANDS: "One thing is put in a row: the runs that write a cycle's shared records (`spec`, `plan`,
`feature`, `increment`, `verify`, `release`), which all take that cycle's `cycle` claim. That is a
choice, and it costs no parallel work, because a batch does not take it: stories are built and
delivered on every clone while one clone plans, measures, verifies or releases. Of the runs that do
take it only one can run at a time in a clone anyway: the exclusive ones exclude each other and
every rolling run, and one `increment` run measures a target at a time. The claim only makes sure
that the one that runs is on one clone."

GOES (line 141, the cell): "The scopes of [[table:work-claim-scopes]]; one file per record;
T-COMBINE; T-WAVE; the table above"

STANDS: "The scopes of [[table:work-claim-scopes]]; one file per record; T-COMBINE; T-ROLL; the
table above"

### 4.10 `tables/work-claim-scopes.toml` (D 4.7, 6.2, 6.3)

GOES (line 43): `workflows = ["story", "wave", "feature", "verify", "maintain", "multi"]`

STANDS: `workflows = ["story", "deliver", "increment", "feature", "verify", "maintain", "multi"]`

GOES (lines 44 to 54, the `when` of `story.<id>`): "A standalone `story` takes its story. A workflow
that runs child stories takes the free ones in the batch its first call of `runStories()` will start
([[topic:prelude-run-stories]]): the first N of the units that call would start, in the order the
survey returns them. N is the smaller of `limits.stories_per_run`, as the survey object carries it,
and the number that fits the agent budget, which the survey works out with the formula and the
reserve `runStories()` uses, counting its own `limits.step_attempts` agents as spent. The survey
returns N to the script as the limit `stories_per_run`, so the script starts no story outside the
batch, and a test runs both on a table of limits and unit lists and asserts that the stories the
script starts are the ones claimed or already held. The free stories after those stay free for
another clone. `vsdd gate plan --story` and `vsdd story new-fix` take the story they admit."

STANDS: "A standalone `story` takes its story. A `deliver` run takes, in one take, the stories whose
lock entries it has just taken: the batch the tool chose ([[topic:frontier]]). An `increment` run
takes its fix stories. Every other workflow that runs child stories takes the stories its survey
admits. The survey returns the number of units as the limit `stories_per_run`, so the script starts
no story outside the batch, and a test asserts that the stories the script starts are the ones
admitted, and that each is claimed or already held. A story another clone won first gives its lock
entry back and is listed in `elsewhere`; no claim code is printed for it. The stories not taken stay
free for another clone. `vsdd gate plan --story` and `vsdd story new-fix` take the story they admit."

GOES (line 69): `workflows = ["spec", "plan", "feature", "wave", "verify", "release", "multi", "ingest", "maintain"]`

STANDS: `workflows = ["spec", "plan", "feature", "increment", "verify", "release", "multi", "ingest", "maintain"]`
(`deliver` is not in this row: a batch takes story claims only.)

GOES (lines 72 to 77, the `why` of `cycle`): "These runs write the cycle's shared records, and
everything they produce is in tracked state when their checkpoint ends, so the next run can be
anybody's. One at a time in a cycle means one clone drives a wave and its gate, one writes the plan,
one verifies, one releases. The pipeline's own preconditions already order these runs one after
another within a cycle, so the claim takes no parallel work away ([[topic:team-use]])"

STANDS: "These runs write the cycle's shared records, and everything they produce is in tracked
state when their checkpoint ends, so the next run can be anybody's. One at a time in a cycle means
one clone measures an increment and writes its closure, one writes the plan, one verifies, one
releases. The claim takes no parallel work away, because a batch does not take it: stories are
delivered on every clone while one clone holds it ([[topic:team-use]])"

The `covers_paths` of `cycle` (`cycles/<cycle>/units/*.json` less the story, spike and discover
closures) cover the increment closures as they stand; `holdout/evaluations/<cycle>/*.json` less the
story ones covers `increment.<I>-<n>.json`. Nothing in those rows changes.

### 4.11 `topics/team-claims.md` (D 6.2, 6.3)

GOES (lines 26 to 27): "a wave and a release are the `cycle` claim, whose record names the workflow
and the wave;"

STANDS: "an integration measure and a release are the `cycle` claim, whose record names the workflow
and the increment;"

GOES (lines 29 to 30): "The run lock is unchanged and stays on the clone ([[topic:run-lock]]). It
keeps one clone to one run; the claim is what two clones see of each other."

STANDS: "The run lock stays on the clone ([[topic:run-lock]]). It gives each story of a clone one
holder among that clone's runs; the claim is what two clones see of each other. A story is held
first by its lock entry, which needs no network, and then by its claim."

GOES (lines 83 to 94, the section "## A wave on a team", whole): "The stories of one wave can be
claimed by different people: a standalone `story` run takes one story, and a `wave` run takes the
batch it will start, which [[table:work-claim-scopes]] defines, and leaves the others free, so that
it holds no story it does not work on. The claim precedes the admission: the batch is the first N
units, in `cycle_units`' order, that start and are not held elsewhere, and the limit the wave's
script reads falls to the first of them this clone does not hold — one blocked by an adoption
conflict after the claim, or one lost in a race, starts nothing — so a wave starts no story that is
not claimed. A story left free is a unit of the survey and is not admitted. One clone at a time
drives the wave, because the `wave` run holds the cycle claim; the gate is run by whichever clone
holds it once every story is delivered, descoped or moved (T-WAVE in
[[table:team-delivery-more-checks]]). Nothing waits inside a run: the next `wave` run looks again."

STANDS:

```
## A build on a team

Two clones that drive one cycle take from one frontier, so they race for the same stories as a
matter of course. A `deliver` run takes its batch's lock entries first, which decides the clone's
own winner without the network; then one `take` claims those stories, one commit and one push for
them all ([[table:work-claim-scopes]]). The claim precedes the admission, no story starts
unclaimed, and the set the script starts is the set admitted. A story another clone won first is a
normal outcome: it is listed in `elsewhere` with its holder, its lock entry is given back, the run
goes on with the rest, and none of the four claim codes is printed (T-ROLL in
[[table:team-delivery-more-checks]]). A claim names the run that entered it; when a story passes to
a later batch, that run's one take enters it again with its other claims. No claim expires
(T-TAKEOVER).

A batch takes no `cycle` claim, so batches run on every clone at once. One clone at a time measures:
the `increment` run takes the `cycle` claim, and the route names `increment` in no clone while
another holds it. If two start one at the same moment, the loser's survey answers `elsewhere` and
its script ends with no run kept. A clone reads another clone's measure from the increment's tracked
closure and admits on it; it does not measure again. A merge whose record has not arrived makes the
measure wait (T-CUT).

Two stories that name a common module, claimed by two clones at the same moment: the run whose take
landed second sees the first one's claim in its closing sync and gives its own story back, the claim
removed in its next push and the lock entry released, when that story is not begun.

A story's records are pushed at the story's own end, so a dependent in another clone is ready when
its dependency lands ([[command:story-checkpoint]]). A claim a run left behind without a checkpoint
is removed at any sync of the four full reasons, in a commit that carries the paths the claim
covers; a rolling clone always has a run live, so the removal no longer waits for a sync with no
other run live. The whole flush of a full sync keeps that test (T-RELEASE).
```

`[OD-7]` is the third paragraph; `[OD-8]` is the first sentence of the fourth.

### 4.12 `packaging/proof-team-run.md` (D 11.1)

GOES (lines 17 to 19): "One headless run at the story tier ([[packaging:e2e-story-tier]]): three
sessions, A and B delivering two stories of one wave at the same time, the wave session of B last; a
wave run holds the cycle and a standalone story its `story.<id>`, so two wave runs never overlap
(D2)."

STANDS: "One headless run at the story tier ([[packaging:e2e-story-tier]]): two clones, A and B,
each typing `/vsdd-factory:drive` at the same time over a plan with more stories than one batch
takes; a batch holds its stories' claims and no `cycle` claim, so the two clones' batches overlap,
and the clone that holds the `cycle` claim measures."

The page's *End* sentence gains, after "the claims, closures and merges are those of scenarios 32
and 33": "every story is delivered exactly once and each claim was added by one clone
(`each_story_once`); every round of every increment names a run of the clone that held the `cycle`
claim then (`one_measurer`); every run record of a session is the shipped script byte for byte and
completed, and there is at least one (`named_workflow_ran`); for two stories held by different
clones, each claim was added before the other's was removed (`runs_overlapped`)". Its sentence on
the four claim codes (`no_refused_write`) stands unchanged.

### 4.13 `rules/tests-first.md` (D 5)

GOES (lines 114 to 120): "## Wave order needs no hook of its own" and "The old
`validate-wave-gate-prerequisite` blocked a dispatch for a later wave while an earlier wave's gate
was pending. In 1.0 the tool creates a story's worktree only when the story is ready (in the survey,
or when it admits a story written after the survey), a builder can write project code only inside a
story worktree (`story_only`), and the tool refuses to close a wave without its evidence. An agent
started out of order has nowhere to write."

STANDS: "## Story order needs no hook of its own" and "The old `validate-wave-gate-prerequisite`
blocked a dispatch for a later wave while an earlier wave's gate was pending. The tool creates a
story's worktree only when the story is ready — every story it must follow is delivered and nothing
holds it, asked inside the admission on every path ([[topic:frontier]]) — a builder can write
project code only inside a story worktree (`story_only`), and the tool refuses to close an increment
without its evidence. An agent started out of order has nowhere to write."

### 4.14 `topics/run-lock.md` and `records/lock.md` (D 2.7, 2.9, 4.6, 8.3, 8.4)

**`topics/run-lock.md`.**

GOES (line 12, the example): `"workflow": "wave", "subject": "W-02",`

STANDS: the example holds four entries. The `increment` run holds a shared entry on the branch
scope beside its increment scope: without it nothing would stop `plan`, `verify` or `release` from
starting while a measure runs, because an exclusive take is refused only by an entry on its own
scope.

```json
{ "locks": [
  { "scope": "acme-api:develop", "mode": "shared", "run": "r-20261207-1402-7q", "workflow": "deliver", "subject": "",
    "session": "0c1d…", "taken": "2026-12-07T14:02:00Z", "seen": "2026-12-07T14:31:10Z", "own": "2026-12-07T14:31:10Z" },
  { "scope": "acme-api:story/S-2.03", "mode": "exclusive", "run": "r-20261207-1402-7q", "workflow": "deliver", "subject": "",
    "session": "0c1d…", "taken": "2026-12-07T14:02:01Z", "seen": "2026-12-07T14:31:10Z", "own": "2026-12-07T14:31:10Z",
    "story": "S-2.03", "width": 2, "modules": ["parser"], "fix": false },
  { "scope": "acme-api:develop", "mode": "shared", "run": "r-20261207-1410-b3", "workflow": "increment", "subject": "I-004",
    "session": "0c1d…", "taken": "2026-12-07T14:10:00Z", "seen": "2026-12-07T14:30:02Z", "own": "2026-12-07T14:30:02Z" },
  { "scope": "acme-api:develop/increment", "mode": "exclusive", "run": "r-20261207-1410-b3", "workflow": "increment", "subject": "I-004",
    "session": "0c1d…", "taken": "2026-12-07T14:10:00Z", "seen": "2026-12-07T14:30:02Z", "own": "2026-12-07T14:30:02Z" } ] }
```

GOES (lines 21 to 26): "Every run that can merge into the integration branch takes the same scope, so
a standalone `story` run and its wave exclude each other, and a hotfix run beside a live integration
run takes a scope of its own. A second run on the same scope gets `ok: false` with the holder, and
`stale_at`, the moment the holder goes stale: `seen` plus `state.lock_stale_minutes`, not the
last-seen time itself. The take is atomic: a file lock on `local/lock.flock` is held around the
read, the check and the write."

STANDS:

```
  Every run that can merge into the integration branch takes the same branch scope, in one of two
  modes. An **exclusive** entry is 1.0's entry: `plan`, `spec`, `feature`, `verify`, `maintain`,
  `multi`, `ingest`, `release`. It is taken only when no live entry of any mode stands on the scope.
  A **shared** entry is a rolling run's: `deliver`, `increment`, the standalone `story`. It is
  taken unless a live exclusive entry stands, and several shared entries stand together. A hotfix
  run beside a live integration run takes a scope of its own. A run that is refused gets
  `ok: false` with the holder, and `stale_at`, the moment the holder goes stale: `seen` plus
  `state.lock_stale_minutes`, not the last-seen time itself. The take is atomic: a file lock on
  `local/lock.flock` is held around the read, the check and the write.
- **Every take judges every entry on its scope.** With shared entries a scope has several entries,
  and a dead batch's stale entry beside a live batch's entry is the ordinary case. An exclusive
  take, by the survey's `run_begin` or by the hub-level run's all-or-nothing join
  ([[workflow:multi]]), is refused while any entry on the scope is live, whatever its mode, and
  takes over only when every entry there is stale or its run has ended. A takeover removes the
  ended run's other entries from the table the taker holds in memory, and the taker writes that
  table once, so a removed entry does not come back with the write.
- What a rolling run holds alone, it holds by an exclusive entry of a finer scope. A **story** is
  held by an entry on `<repository>:<the story's branch>` (`acme-api:story/S-2.03`): one lock per
  repository and branch a run can write, as before. A story's entry carries the story's id, its
  width, the modules it names and whether it is a fix story of the open increment. The take of a
  batch's stories is one act under the file lock: for each story in the order given, a scope this
  run holds is kept; a scope a live run holds is skipped and named (`held`); a scope whose holder
  is stale is taken over; a story that names a module which a live story entry, or a story taken
  earlier in the same call, names is skipped (`held_module`), which is not asked of a story at the
  merge; a story that would put the run over `limits.batch_agents`, the clone over
  `limits.stories_in_flight`, or the unmeasured count over `limits.unmeasured_stories` is skipped
  (`no_room`), a fix story of the open increment and a story at the merge being refused by the
  run's width alone; otherwise the scope is taken. The unmeasured count is judged whole under the
  file lock: the take calls, under that lock, the reader the survey gave it, which answers from
  records alone the ids of the stories delivered and not covered and of the stories at the merge
  ([[topic:frontier]]), and counts the distinct ids among them and the live story entries that
  are not fix stories. A story's own end writes its record before its entry is given back, and
  the entry is given back under the same file lock, so a story is never missing from both parts
  and one that is in both is counted once. Of two runs that ask at the same instant exactly one
  holds a story, two writers of one module are never both taken, and the clone's counts cannot be
  overshot, by two surveys or by a landing between a survey's read and its take. `limits.batch_runs` is
  checked the same way when a `deliver` run is opened. The **increment** of a target is held by an
  entry on `<repository>:<integration branch>/increment`, which names no real branch, so one run at
  a time measures a target; the same run holds a shared entry on the branch scope.
- The story's lock entry is given back at the story's own end ([[command:story-checkpoint]]); what
  is left goes at the run's checkpoint.
```

GOES (lines 34 to 37): "- Re-entry. A survey from the session that holds the lock, for the same
workflow and subject, is not refused. When the holding run has no step record, the survey returns
that same run, so a clerk's retry after a lost answer changes nothing. Otherwise the holding run was
interrupted: the survey ends it and takes the lock for a new run, which continues from what is on
disk."

STANDS:

```
- Re-entry. For an exclusive run, a survey from the session that holds the lock, for the same
  workflow and subject, is not refused. When the holding run has no step record, the survey returns
  that same run, so a clerk's retry after a lost answer changes nothing. Otherwise the holding run
  was interrupted: the survey ends it and takes the lock for a new run, which continues from what
  is on disk. A rolling run is tied to its launch instead: every survey's caller marker carries the
  platform's run id of the Workflow launch the calling clerk belongs to, and the run record stores
  it as `launch` ([[record:run]], [[record:workflow-launch]]). A survey from the same launch gets
  its run back, whatever the run has recorded since: a clerk's retry, and the survey's own second
  call after `state: "pending"`; the run keeps the stories it holds and takes no more, and its
  preconditions are judged with the launch as the asker, so neither the frontier nor
  `increment_due` reads the run's own hold as somebody else's ([[topic:frontier]],
  [[topic:increments]]). A `deliver`
  survey from another launch always opens a new run and never ends another's, so two batches of one
  session are never read as one batch interrupted. A standalone `story` or an `increment` survey
  from another launch of the same session, with the same subject, ends the first run and opens a
  new one, so the same command typed again resumes the story or the measure as in 1.0; from another
  session it is refused with the holder named.
```

KEPT (lines 45 to 53, the liveness bullet's list of calls, from "Four kinds of call belong to it:"
to "goes stale like any other."). ADDED after it:

```
- `seen` is refreshed exactly as above, the session clause included, so a live run is never taken
  over sooner than in 1.0. A second stamp, `own`, is refreshed only by a call that is the run's
  own: it names the run, works in the worktree of a story whose lock entry the run holds now (not
  of a story it gave back) or in its increment tree, or carries its launch. A run whose `own` is older than `state.lock_stale_minutes` while its `seen`
  is fresh is shown as `suspect` by `vsdd status`: "run <id> has made no call of its own since
  <hh:mm>; if its workflow has ended: vsdd lock release --run <id>". No takeover rule reads `own`:
  a `suspect` run is released by a person, or by the `drive` skill only when the Workflow tool has
  reported in the conversation that the run's launch ended ([[skill:drive]]).
- The session clause, the release at the session's end and `vsdd lock release --run` being limited
  to the caller's own session rest on a workflow's agents, its children's included, carrying the
  main session's id; 1.0 rests on the same for `seen` (a probe is owed,
  [[packaging:platform-probes]]).
- A takeover ends the old run before the new one holds anything, removes every other entry of the
  ended run, stores `ended_by: "taken_over"` on it, and is logged as `lock.taken_over` with the
  scope, the ended run and its session, its last `seen`, and the taking run. The survey's answer
  names it ("took <story> over from run <id>: no call since <hh:mm>."). Until an entry is stale the
  story reads `in_flight` with the holder and the time it becomes stale: "<story> is held by run
  <id> (session <8 hex>…, last call <hh:mm>, stale at <hh:mm>)."
```

GOES (lines 124 to 125, Team use): "Not on the thin slice path. The lock stays on the clone and keeps
one clone to one run; nothing in it changes."

STANDS: "The lock stays on the clone and gives each story and each target's measure one holder among
the clone's runs."

ADDED, a table after the bullets of "Taking and releasing" (what the single lock of 1.0 guarded, and
its guard now):

| What one lock guarded in 1.0 | Its guard |
|---|---|
| one admission of a story at a time | the story's lock entry; the claim across clones |
| the target moves only from the head that was read, one delivery at a time | `deliver.lock` and the guarded move of the branch, unchanged |
| a quiet tree for the measure and its reviewers | the increment's own worktree and `increment.lock` |
| the close rule's equality of round, verdict and head | the increment's close rule ([[topic:increments]]) |
| one writer of the cycle's shared records | the `increment` run's exclusive scope; the `cycle` claim on a team; exclusive runs as before |
| no plan, verify or release beside a build | exclusive entries refuse while a shared one is live, and the reverse, on every path that takes a scope |
| one checkpoint flushing at a time | `flush.lock`, unchanged |

**`records/lock.md`.**

GOES (line 10): "One lock per repository and branch a run can write."

STANDS: "One entry per repository and branch a run can write, and per story and per target's
measure a rolling run holds; an entry is `exclusive` or `shared`."

GOES (line 14, the example): as in `topics/run-lock.md`; the same four entries stand.

GOES (lines 22 to 23): "Every run that can merge into the integration branch takes the same scope,
so a standalone `story` run and its wave exclude each other. A second run on the same scope gets
`ok: false` with the holder."

STANDS: "Every run that can merge into the integration branch takes the same branch scope: an
exclusive run alone, rolling runs (`deliver`, `increment`, the standalone `story`) together. A
rolling run holds each of its stories, and the `increment` run its target's measure, by an exclusive
entry of a finer scope ([[topic:run-lock]]). A run that is refused gets `ok: false` with the holder."

GOES (line 46, Team use): "Not on the thin slice path. The lock is unchanged."

STANDS: "The lock stays local to the clone."

### 4.15 `topics/workflow-shape.md` (D 2.9, 2.10)

GOES (lines 104 to 106): "`wave`, `verify`, `feature`, `maintain` and `multi` all start child stories
through one stamped prelude function, `runStories()` ([[topic:prelude-run-stories]]), which enforces
the agent budget and reserve."

STANDS: "`deliver`, `increment`, `verify`, `feature`, `maintain` and `multi` all start child stories
through one stamped prelude function, `runStories()` ([[topic:prelude-run-stories]]), which enforces
the agent budget and reserve."

GOES (lines 109 to 113): "Once preconditions pass, the survey takes a lock scoped to the repository
and branch the run writes ([[topic:run-lock]]). A second run that would write the same branch is
refused. `discover`, `maintain` with `report_only` and `spike` take no lock: a spike writes only its
own worktree and the ledger, so one can start while a wave runs."

STANDS: "Once preconditions pass, the survey takes a lock scoped to the repository and branch the
run writes ([[topic:run-lock]]). An exclusive run (`plan`, `spec`, `feature`, `verify`, `maintain`,
`multi`, `ingest`, `release`) has the branch to itself: a second run that would write the same
branch is refused. Rolling runs (`deliver`, `increment`, the standalone `story`) share the branch,
and each holds its stories, or its target's measure, alone. `discover`, `maintain` with
`report_only` and `spike` take no lock: a spike writes only its own worktree and the ledger, so one
can start while a build runs."

Lines 11, 14 and 18 name the workflow in lists ("[[workflow:wave]] files show the shape twice over",
"`plan`, `wave`, `story`, …", "merging, closing a wave and publishing"): they read
"[[workflow:increment]]", "`plan`, `deliver`, `increment`, `story`, …" and "merging, closing an
increment and publishing".

### 4.16 `commands/plan-schedule.md`, `workflows/plan.md`, `artifacts/toolchain.md` (D 2.3, 2.6, 4.1)

**`commands/plan-schedule.md`.**

GOES (line 10): "Computes waves, assigns scenarios, runs the plan gate, records the baseline check
and estimates."

STANDS: "Measures the baseline, computes the plan's view and its longest chain, runs the plan gate
on them, stores the schedule's witness and estimates."

GOES (lines 18 to 23): ""One job: computes waves from dependencies and limits and stores them in the
plan's closure record, assigns scenarios, runs the plan gate, records the baseline check, and
estimates." The `schedule and readiness` stage produces: "The wave schedule by topological layering
with priority and the stories-per-wave limit, the assignment of each hidden scenario to the earliest
wave that covers its contracts, the plan gate result, the baseline check, and an estimate of
stories, waves and agents. …""

STANDS: "One job: it measures the baseline, computes the view of the plan ([[topic:waves]]) and the
longest chain of dependencies, assigns each hidden scenario to the earliest wave of the view that
covers its contracts, runs the plan gate over that view, and on a pass stores the witness
`schedule` in the plan's closure record. It stores no waves: the view is computed again whenever it
is asked for, and it holds no story back. The baseline check records the suite on the integration
branch; for an empty repository it records 'no suite yet' and requires the scaffold story."

GOES (lines 25 to 28): "`vsdd plan schedule` puts the scaffold story alone in the first wave, so
every other story starts after the build and test commands exist." The wave map is stored once, in
the plan's closure record ([[topic:stored-and-derived]], [[record:closure]]) — and only when the
gate passes."

STANDS: "The readiness chores are delivered before every other story: every story of the cycle has
every `repo-setup` and every `toolchain` chore as predecessor, a rule the tool holds and no story
declares ([[topic:frontier]]), so every other story starts after the build and test commands exist.
The view still shows each such chore alone in a wave. The witness is stored once, in the plan's
closure record ([[record:closure]]) — and only when the gate passes."

GOES (lines 36 to 43): "The layering (D11) copies every wave with a closure record and every story's
place in `moved`, then puts each unplaced `repo-setup` chore alone, then each `toolchain` chore
alone, by id; then a wave takes the stories whose dependencies are done or placed earlier, by
priority then id, up to `limits.stories_per_wave_run`. So the scaffold chore, then the test-harness
chore where the plan carries one, each in a wave of its own. … and its first feature wave is the
second (ORCH-684)."

STANDS: "The view's layering (D11) fixes nothing and copies nothing: it puts each `repo-setup` chore
alone, then each `toolchain` chore alone, by id; then a wave takes the stories whose dependencies
are delivered in an earlier cycle or placed earlier, by priority then id, up to
`limits.stories_per_wave_run`. So the same plan gives the same view on every call. … and its first
feature wave is the second (ORCH-684)."

GOES (lines 48 to 53): "The job is keyed by the plan's digest: a plan edited while the job runs is
named inside the closure's write, and nothing is stored … The write layers the plan again before it
stores: the digest covers the story files, not the layering's other inputs — `moved`, the stored
waves, the wave closures, `admitted_by`, the deliveries, `limits.stories_per_wave_run` — and a
layout other than the judged one refuses (`plan_moved`) (fix-plan-schedule-C1-3)."

STANDS: "The job is keyed by the plan's digest: a plan edited while the job runs is named inside the
closure's write, and nothing is stored. The write computes the view again before it stores and
refuses a view other than the judged one (`plan_moved`). What it stores is `schedule`: `digest` (the
plan digest the job judged), `members` (the ids of the plan members the job judged: the cycle's
story files that are not dropped and carry no `source`; a fix story the tool filed is never a plan
member), `order` (SHA-256 over those members' `id`, `status`, `kind`, `impl_method`, `depends_on`,
`priority`, `repo` and `modules`, in natural id order: what the frontier reads), `baseline`
(`head`, `suite`, `tests`, `failed`) and `at`. A change of any key of `order` in a member makes the
schedule stale, and no story is admitted until the plan is scheduled again; a story file that is no
member changes nothing."

ADDED to `workflows/plan.md`, a section in the page's form (D 9.2): "## A plan that 1.0 scheduled,
planned again. `/vsdd-factory:plan` on a legacy plan in a cycle with deliveries is how the cycle
starts to roll. It is an exclusive run: it starts when no rolling run is live, so no story is in
flight while the plan is read and written. It runs in the scope a closed plan has, `delta`: the
review and the schedule, and no new decomposition unless a person asked for one. A delivered
story's file is not touched: `P-MODULES:none` and the review's blocking finding 'a story that
writes a module it does not name' apply to members that are not yet delivered; for those, begun or
not, the story-writer adds `modules` and, where the review asks, `depends_on`, and nothing else of
a begun story's file changes. `schedule.members` holds every plan member of the cycle, the
delivered ones included. The run's refusals are the plan gate's, and it ends `blocked` on them as
any plan run does. From the pass on the stored `waves` are not read." The path is held by the
migration test ([[packaging:tests-python]]) and shown by no real play."

GOES (line 61): "The plan's closure record with `waves`, the map from wave to stories; the plan gate
result and the baseline check into evidence; the scenario assignment."

STANDS: "The plan's closure record with `schedule`; the plan gate result and the baseline check into
evidence."

ADDED to "Output and failure cases": "`metrics.waves` is the view as a map from wave to story ids;
`metrics.chain` is `{length, stories}`, the longest chain of predecessors; `metrics.scheduled` is
true when the gate passed and the witness is stored. The refusals `not_standard`, `plan_moved`,
`no_integration_head` and `base_cases_failed` are 1.0's."

**`workflows/plan.md`.**

| GOES | STANDS |
|---|---|
| "Decomposes the approved specification into stories, schedules waves, assigns hidden scenarios and" (10) | "Decomposes the approved specification into stories, schedules the plan, assigns hidden scenarios and" |
| "- Produces: the wave schedule, the scenario assignment, the plan gate result, the baseline check and the estimate, as [[command:plan-schedule]] defines them." (56 to 57) | "- Produces: the baseline check, the plan's view and longest chain, the scenario assignment, the plan gate result, the schedule's witness and the estimate, as [[command:plan-schedule]] defines them." |
| "`P-SCEN:uncovered`, a wave with no hidden scenario" (60 to 61) | "`P-SCEN:uncovered`, a wave of the view with no hidden scenario" |
| "- Gate: `gate.passed`. A pass names `sha` and, in `metrics.waves`, the story ids of every wave; a pass without a usable sha or waves is unusable and the run ends `failed`, never reviewed." (97 to 98) | unchanged in words; "every wave" reads "every wave of the view" |
| "The review task of every pass ends with the waves of the measure before it, `Waves as scheduled: <wave>: <ids>; …` in the schedule answer's own order, renewed after a fix's re-measure. After a review fix the plan is measured again, and a changed dependency moves the waves." (106 to 108) | "The review task of every pass ends with the view of the measure before it, `Waves as scheduled (a view: a wave holds no story back): <wave>: <ids>; …` in the schedule answer's own order, and `Longest chain: <n> stories`, both renewed after a fix's re-measure. After a review fix the plan is measured again, and a changed dependency changes the view." |
| "- Produces: `next` is `wave`." (122) | "- Produces: `next` is the route's, `deliver` when a story is ready." |
| "`vsdd plan schedule` puts the scaffold story alone in the first wave, so every other story starts after the build and test commands exist." (145 to 146) | "The readiness chores are delivered before every other story, by a rule the tool holds ([[topic:frontier]]), so every other story starts after the build and test commands exist." |
| "Normally nothing to decide; `next` is `wave`." (169) | "Normally nothing to decide; `next` is `deliver`." |

ADDED to the close stage: "The summary reads: `The plan is scheduled and reviewed. <N> stories,
longest chain <K>, <M> waves in the view, about <A> agents.`" (1.0's summary, which this writer did
not read in the page, is "The plan is scheduled and reviewed. N stories in M waves, about A agents.",
by the map schedule-and-plan 1.9.)

**`artifacts/toolchain.md`.**

GOES (lines 55 to 57): "`vsdd plan schedule` puts the scaffold chore story alone in the first wave,
and its green gate is the first run of those commands. A project never needs a person to edit
`factory.toml` between `spec` and `wave`."

STANDS: "The scaffold chore story is delivered before every other story ([[topic:frontier]]), and
its green gate is the first run of those commands. A project never needs a person to edit
`factory.toml` between `spec` and the first batch."

### 4.17 `skills/drive.md` (D 2.10, 4.10)

GOES (line 19): `description: "Runs the factory pipeline from where it stands, one workflow after another, until a person is needed."`

STANDS: `description: "Runs the factory pipeline from where it stands, starting each workflow the route names, several batches side by side, until a person is needed."`

GOES (lines 25 to 27): "Instructs the main session to run `vsdd driver on` ([[command:driver-on]]),
read `next` from `vsdd status --json` ([[command:status]]), start that workflow with the Workflow
tool, read `next` from its result and repeat."

STANDS: "Instructs the main session to run `vsdd driver on` ([[command:driver-on]]) and then, each
time, to read `next` from `vsdd status --json` ([[command:status]]). A `next` of kind `workflow` is
started with the Workflow tool; the session does not wait for the run's end: it runs
`vsdd status --json --wait 100`, which answers when the route has something else to say. A `next` of
kind `wait` starts nothing: the session runs the waiting status again. So a dependent is started
when its dependency lands, not when a batch ends, and while stories are ready and capacity is left a
second and a third batch start beside the first, one launch after the other. It starts nothing
`next` did not name."

GOES (lines 34 to 35): "Two runs in a row whose result does not say `progress: true` turn it off
too: a missing `progress` counts as none."

STANDS: "The skill counts nothing and remembers no run. The stop for no progress is the route's: when
the status's `driver.idle_runs` is two, or `driver.empty_launches` is three, `next` is a person's
line naming the runs or the launches, and the skill turns the driver off as for any such line. A decision the status
newly lists while `next` is a workflow or `wait` is told to the person in a line, and the skill
carries on. The skill runs `vsdd lock release --run <run id>` for one case only: the status marks
that run `suspect`, and the Workflow tool has reported, in the conversation as it stands, that the
launch the status names for that run ended. After a compaction, or where the platform does not
report a run's end, it releases nothing and tells the person the status's line
([[command:lock-release]])."

The skill's command block gains two lines, `vsdd status --json --wait 100` and
`vsdd lock release --run <run id>`. The sentences "It lives in the main session because a workflow
may nest only one level" and "three human actions after the brief conversation" stand. The line
"After a compaction, follow the briefing's driver line" stands: the line is read from this session's
own flag ([[record:driver-flag]]).

### 4.18 `packaging/proof-greenfield.md` (D 11.1)

| GOES | STANDS |
|---|---|
| "`/vsdd-factory:drive`: brief, `spec`, `plan`, the waves, `verify`, `release`." (14) | "`/vsdd-factory:drive`: brief, `spec`, `plan`, the batches and the measures, `verify`, `release`." |
| "- the scaffold story runs alone in the first wave;" (30) | "- every readiness chore is delivered before any other story's first recorded step, and the view's first wave holds the scaffold chore alone (`chores_first`);" |
| "- the driver resumes after each decision without being typed again;" (31) | the same, and: "after each taken merge decision the next launch is `deliver` or `increment`, by the drive session, not a resume (`driver_resumed`);" |
| "- the prompt count for a wave in the default permission mode ([[doc:platform]], item 7);" (40) | "- the prompt count for a build in the default permission mode ([[doc:platform]], item 7);" |
| "The prompt count is that of the session that ran the waves, started with no pre-allowed tool at the scope `extended`: its own denied calls and the refused calls of the steps of `wave` and `story`." (51 to 53) | "The prompt count is that of the one session that launched the `deliver` and `increment` runs, started with no pre-allowed tool at the scope `extended`: its own denied calls and the refused calls of the steps of `deliver`, `increment` and `story`, one figure over that session and every run it launched (`prompts_build`). Exactly one session launched them; otherwise the figure is not measurable and fails." |
| "The escape rate is the share of reviewers' findings first raised at the wave or release perimeter whose scope an earlier perimeter reaches;" (55 to 57) | "The escape rate is the share of reviewers' findings first raised at the increment or release perimeter whose scope an earlier perimeter reaches; it is not measurable, and fails, without a review record of each of the three perimeters `story`, `increment` and `release`;" |

ADDED to the checks: "`agent_starts` (not counted) is a figure per increment and per batch run."
The checks `sessions`, `three_decisions`, `route_done`, `record` and `caps` are unchanged; the
script `green.toml` names no wave and its digest does not move.

### 4.19 `packaging/proof-brownfield.md` (D 11.1)

| GOES | STANDS |
|---|---|
| "the wave gate of the feature fails on it and passes once it is fixed." (18) | "the increment gate of the feature fails on it and passes once it is fixed: a closure of workflow `increment` holds a failed round with a `/lint` finding at the marked commit and a later `done` round (`new_lint_fails`)." |
| "- the cross-repository change yields one story per repository and the wave closes when both repositories' parts close." (39 to 40) | "- the cross-repository change yields one story per repository; each cross member has a closed increment whose rounds hold its cross story, and each cross story is delivered (`hub_wave_closes_with_both` keeps its name and reads the members' increments)." |
| "no holdout evaluation at a wave's gate or at verify: a product with nothing to start has no evaluated hidden scenario in 1.0." (55 to 56) | "no holdout evaluation at an increment's gate or at verify: a product with nothing to start has no evaluated hidden scenario." |

ADDED: "`readiness_scheduled`: the chore is a member of the scheduled plan (the plan closure carries
`schedule`), or admitted, or named by its readiness stage." The four scripts name no wave and their
digests do not move.

## 5. The pages that depend on the rule, by group

The files of the map's 1.12. Each row gives the page and line, the words that go (as they stand on
that line; "…" cuts what the line holds beside them) and the words that stand. Where one rule of
renaming serves many lines it is said once and every line is still listed:

- **R-a.** "the wave gate", "`vsdd gate wave`", "a wave gate" read "the increment gate",
  "`vsdd gate increment`", "an increment gate"; the link `[[command:gate-wave]]` reads
  `[[command:gate-increment]]`; `[[schema:wave-gate-data]]` reads `[[schema:increment-gate-data]]`.
- **R-b.** The perimeter `wave` reads the perimeter `increment`; "the wave review" reads "the
  increment review"; the method `review-wave` reads `review-increment`.
- **R-c.** The workflow `wave` in a list of workflows that deliver or call `story` reads `deliver`,
  `increment`; `[[workflow:wave]]` reads `[[workflow:deliver]]` where the sentence is about building
  stories and `[[workflow:increment]]` where it is about the gate.

### 5.1 The wave as a stored thing

**`records/closure.md`** (D 4.13)

| Lines | GOES | STANDS |
|---|---|---|
| 10 | "for example `spec.json`, `plan.json`, `wave.W-02.json`," | "for example `spec.json`, `plan.json`, `increment.I-004.json`," |
| 17 | "`vsdd checkpoint`, `vsdd story deliver`, `vsdd plan schedule`, `vsdd gate plan --story` and `vsdd story new-fix` (admission), `vsdd import`" | the same list, with "`vsdd story checkpoint`, `vsdd survey increment` (the cut) and `vsdd gate increment` (the rounds)" added |
| 25 to 28 | "- The plan's closure record also holds `waves`, the map from wave to stories that `vsdd plan schedule` computed. A wave the map holds with no story is the footprint of a move, not staleness: the plan gate compares the stored map with the fresh layering after dropping the empty waves of both ([[command:gate-plan]])." | "- The plan's closure record also holds `schedule`, the witness `vsdd plan schedule` stores when the plan gate passes: `digest`, `order`, `baseline` and `at` ([[command:plan-schedule]]). The plan gate compares `schedule.order` with the order digest of the plan members now ([[command:gate-plan]]). A plan closure 1.0 wrote holds `waves`, `moved` and `digest` instead: they are read ([[topic:frontier]], 'A plan that 1.0 scheduled') and never written again." |
| 29 to 34 | "- A wave's record holds its gate rounds, `stages.gate-r<k>`, each with its stories (ids), its failed checks, `needs` and the cut findings of a failed round. In a hub there is one wave closure record per repository with stories in the wave, under the subject `W-NN.<repo>` (D4, typed once in the hub's subject grammar, `unit_subject`; a member's standing `ingest` closure — the member's baseline — carries the member's name as its subject), and the wave is closed when every member with a story in the wave has its part closed." | "- An increment's record (`increment.<I-NNN>.json`) holds `delivery.base` and `delivery.branch`, the base of its span and the target branch, written at the cut, and its gate rounds, `stages.gate-r<k>`, each with `state`, `sha`, `at`, `run`, `round`, its stories (ids), its failed checks, `needs`, the cut findings of a failed round, `holdout` and `batches`. One record an increment, so the cap bounds one increment's rounds (about 36). In a hub an increment is a member's own, under the subject `I-NNN.<repo>` (typed once in the hub's subject grammar, `unit_subject`; a member's standing `ingest` closure — the member's baseline — carries the member's name as its subject); no increment spans two members. A closed wave record 1.0 wrote is read as a closed increment of its cycle, before the increments, in wave order; an open one is neither continued nor written ([[topic:increments]])." |
| 47 | "- A story's record, a wave's record and `verify.json` also hold `flaky`," | "- A story's record, an increment's record and `verify.json` also hold `flaky`," |
| 49 to 50 | "A story's `admitted_by` says how it became ready: `plan`, or the run that admitted it through `vsdd gate plan --story` or `vsdd story new-fix`." | "A story's `admitted_by` says how it was admitted: `plan` for a plan member, whichever run admitted it, or the run that admitted it through `vsdd gate plan --story`, `vsdd story new-fix` or a failed increment gate. Whether it is ready is the frontier's answer, not this field's ([[topic:frontier]])." |

**Schemas** (the fields are in part 7): `schemas/closure-record.schema.json` lines 108 to 110
(`waves`), 116 and 137; `schemas/evidence-record.schema.json` lines 8, 50, 55, 67, 82 and 87;
`schemas/wave-gate-data.schema.json` (renamed).

**`records/evidence.md`** (D 3.4)

| Lines | GOES | STANDS |
|---|---|---|
| 25 to 26 | "The wave record carries `base`, the base the wave measured from — the stories' delivery base that is an ancestor of all the others," … | "The increment record carries `base`, the base of the increment's span: the closure's stored `delivery.base`, written at the cut ([[topic:increments]])." (the rest of the sentence, on the fields, stands) |
| 29 | "`failed`, its capped failure lines ([[command:gate-wave]])." | "`failed`, its capped failure lines ([[command:gate-increment]])." |

ADDED: "An increment's record is `.factory/local/evidence/<I>/increment.<sha12>.json`. The gate name
`wave` stays readable in a record a continued cycle holds."

**`records/holdout-evaluation.md`**

| Lines | GOES | STANDS |
|---|---|---|
| 22 | "for each story of the run and, in a wave run, the wave's subject," | "for each story of the run and, in an `increment` run, the increment's subject," |
| 26 to 27 | "`wave.W-01-1.json` for a wave, so a story's evaluation is under its story's claim and a wave's under the cycle's)" | "`increment.I-001-1.json` for an increment, so a story's evaluation is under its story's claim and an increment's under the cycle's)" |

**`records/baseline.md`** (R-a): line 59 "The green, wave and release gates compare against it" →
"The green, increment and release gates compare against it"; line 60 "[[command:gate-wave]]" →
"[[command:gate-increment]]"; line 81 "gate and the wave gate's suite hand the status" → "gate and
the increment gate's suite hand the status"; line 86 "at the wave gate the refusal names no step —
the wave gate measures no part again" → "at the increment gate the refusal names no step — the
increment gate measures no part again"; line 124 "The green, wave and release gates read it" → "The
green, increment and release gates read it".

**`records/run.md`** (D 2.9, 4.13). ADDED after the first paragraph: "`launch` is the platform's run
id of the Workflow launch that began the run, taken from the survey's caller marker; empty for a run
no launch began. A rolling run is found again by it ([[topic:run-lock]]). A run a takeover ended
carries `ended_by: "taken_over"`." The cap stays 2,000 bytes: a batch holds at most sixteen stories.
GOES (lines 32 to 34): "Nothing shipped calls one in 1.0 (child stories share the parent's run id);
the store builds it for the workflows that will." STANDS: "Nothing shipped calls one: child stories
share the parent's run id, and a batch is a run of its own, not a child run."

**`tables/identifiers.toml`** (D 3.1)

GOES (lines 154 to 158):

```
[[identifier]]
artifact = "Wave"
pattern = "W-NN"
example = "W-02"
allocation = "Per cycle, by vsdd plan schedule"
```

STANDS:

```
[[identifier]]
artifact = "Wave"
pattern = "W-NN"
example = "W-02"
allocation = "Per cycle, computed by the plan's view; never stored"

[[identifier]]
artifact = "Increment"
pattern = "I-NNN"
example = "I-004"
allocation = "Per cycle, by vsdd survey increment at the cut; at a hub the subject is I-NNN.<repo>"
```

**`conventions.md`**: line 71 "`.worktrees/_integration/` for wave and release gates" →
"`.worktrees/_integration/` for local delivery and the release gate, `.worktrees/_increment/` for
the increment gate"; line 145 "`W-NN` for a wave," → "`W-NN` for a wave of the plan's view, `I-NNN`
for an increment,".

**`topics/stored-and-derived.md`**

| Lines | GOES | STANDS |
|---|---|---|
| 24 to 25 | "1.0: computed by `vsdd plan schedule` ([[command:plan-schedule]]) from dependencies and limits; stored once in the plan's closure record ([[topic:waves]], [[record:closure]])." | "Now: a view, computed on request from dependencies and limits and never stored ([[topic:waves]]); what `vsdd plan schedule` stores is the witness that the plan gate passed ([[record:closure]])." |
| 26 to 27 | "1.0: derived — its wave is open and it is not done." | "Now: derived — it is admitted and not done." |

ADDED entries: "**Whether a story is ready, and what it waits on** — derived by the frontier from
the story files, the closures, the decisions, the requests, the lock entries, the claims and the
integration state ([[topic:frontier]])." and "**The integration measure** — stored: the increment's
closure with its rounds, the one thing rolling delivery stores that cannot be derived
([[topic:increments]])."

**`topics/computed-status.md`**: line 21 "| A story is `ready`, then `done` | The plan's closure
places it in a wave, or a run's closure records its admission; its delivery closure exists |" →
"| A story is `ready`, then `done` | It is a member of a plan whose schedule stands, or a run's
closure records its admission; its delivery closure exists |". The row `in-progress` reads "admitted
and not done".

**`topics/state-api.md`**: lines 72 to 74 "The story's wave is in `cycles/<cycle>/units/plan.json`,
and a wave's gate status is in its closure record, `units/wave.<W-NN>.json`." → "A story's wave is
computed by the plan's view ([[topic:waves]]), and an increment's gate status is in its closure
record, `units/increment.<I-NNN>.json`."

**`artifacts/story.md`** (D 4.13, 4.15) `[OD-7]`

GOES (lines 20 to 22): "The wave is the one fact not in the story file: `vsdd plan schedule` computes
it and stores it in the plan's closure record ([[topic:waves]])."

STANDS: "No wave is in the story file, and none is stored: the plan's view computes it
([[topic:waves]])."

ADDED to the frontmatter keys: "`modules` — `list[str]?` — the modules the story writes, by the
module map's names ([[artifact:module-map]]). The story-writer writes it. The tool never has two
stories that name a common module in flight together ([[topic:frontier]]); the plan gate checks the
names (`P-MODULES`, [[command:gate-plan]])."

**`commands/list.md`**: lines 44 to 45 "… waves place, and that no `admitted_by` mark admits," —
the clause on a story "the plan's waves place" reads "a story of a plan whose schedule stands".

### 5.2 The status, the briefing and the route

**`topics/status-report.md`** (D 4.11, 4.13, 10.2)

GOES (lines 29 to 31, in the example):

```
    "units": { "spec": "closed", "plan": "closed", "verify": "open" },
    "waves": { "W-01": "passed", "W-02": "open" },
    "wave": { "id": "W-02", "stories": 5, "delivered": 3, "blocked": 1 }
```

STANDS:

```
    "units": { "spec": "closed", "plan": "closed", "verify": "open" },
    "waves": { "W-01": "passed", "W-02": "gating", "W-03": "open" },
    "wave": { "id": "W-02", "stories": 5, "delivered": 5, "blocked": 0 },
    "increments": { "I-003": "passed", "I-004": "gating" },
    "frontier": { "ready": 3, "in_flight": 9, "waiting": 12, "blocked": 1, "held": 0, "stalled": 0 },
    "chain": 4
```

GOES (line 41): `"next": { "kind": "workflow", "command": "wave", "args": {} },`

STANDS: `"next": { "kind": "workflow", "command": "deliver", "args": {} },` and, beside `driver`:
`"runs": [ { "run": "r-20261207-1402-7q", "workflow": "deliver", "launch": "wf_01H…", "stories": ["S-2.03", "S-2.04"], "started": "2026-12-07T14:02:00Z", "session": "0c1d…", "seen": "2026-12-07T14:31:10Z", "own": "2026-12-07T14:31:10Z", "suspect": false } ],`

GOES (the table rows of lines 51, 52, 59 and 61):

- "| `cycle.waves` | Gate status of each wave: `open`, `gating`, `passed`. A wave is `passed` when its wave closure is closed, `gating` while that closure stands open, `open` with none yet; `passed` is the only passing value. | 60 waves |"
- "| `cycle.wave` | Counts for the open wave: a blocked story counts as delivered. A fix story the open wave admitted and delivered is counted only where this clone holds the admitting wave run's record (run records are local) | |"
- "| `running` | The live run the first non-stale lock entry holds: run, workflow, subject, started, session; `null` with none | One |"
- "| `stories` | The open wave's stories with their positions from the story ladder | 30 listed, then a count |"

STANDS:

- "| `cycle.waves` | The plan's view, each wave with a derived state: `open`, `gating`, `passed`. A wave is `passed` when every story of it is delivered or descoped and every delivered one is covered by a closed increment; `gating` when every story is delivered or descoped and one is not yet covered; `open` otherwise; `passed` is the only passing value ([[topic:waves]]). | 60 waves |"
- "| `cycle.wave` | Counts for the first wave of the view that is not `passed`: a blocked story counts as delivered | |"
- "| `cycle.increments` | Each increment of the cycle with its state: `gating`, `red`, `held`, `passed` ([[topic:increments]]) | 60 increments, the newest kept |"
- "| `cycle.frontier` | Counts by state: `ready`, `in_flight`, `waiting`, `blocked`, `held`, `stalled` ([[topic:frontier]]) | |"
- "| `cycle.chain` | The length of the longest chain of predecessors among the plan members | |"
- "| `running` | The live run the first non-stale lock entry holds: run, workflow, subject, started, session; `null` with none | One |" (unchanged)
- "| `runs` | Every live run: run, workflow, launch, stories, started, session, `seen`, `own`, `suspect` | 16 listed, then `runs_more` |"
- "| `stories` | The stories in flight with their positions from the story ladder, then the ready ones, then the blocked ones (each with how many stories wait on it), then the waiting ones | 30 listed, then a count |"

GOES (line 64, in the `next` row): "`kind` is `workflow`, `human` or `done`."

STANDS: "`kind` is `workflow`, `human`, `wait` or `done`. `wait` names the command
`vsdd status --json --wait 100`; `args.runs` lists the live rolling runs, `args.pending` the
pending launches, and `args.reason` says why nothing more can be launched."

GOES (line 73): "the keys the command adds (`error`, `repairs`, `wave`)" → STANDS: "the keys the
command adds (`error`, `repairs`, `wave`, `increment`)".

GOES (line 124): "| A story merges, a wave gate is measured | `vsdd story deliver`, `vsdd gate wave`
| The story's or the wave's closure record | A clerk step |"

STANDS: "| A story merges, a story ends, an increment is cut or measured | `vsdd story deliver`,
`vsdd story checkpoint`, `vsdd survey increment`, `vsdd gate increment` | The story's or the
increment's closure record | A clerk step |"

GOES (line 132): "The pipeline design runs one cycle at a time;" stands. ADDED after it: "Inside a
cycle several runs are live at once; `runs` lists them."

The fitting rule (lines 67 to 74) gains `runs` among the counted lists with its counter `runs_more`.

**`commands/status.md`**

| Lines | GOES | STANDS |
|---|---|---|
| 14 | "`vsdd status [--json] [--wave W]` and `vsdd status --fix`." | "`vsdd status [--json] [--wave W] [--increment I]` and `vsdd status --fix`." |
| 19 | "plus wave readiness, the lock and its holder ..." | "plus the frontier, the increments, the live runs and their holders ..." |
| 30 | "the open wave's stories with their positions and computed statuses," | "the stories in flight, ready, blocked and waiting, with their positions and computed statuses," |
| 57 | "on `--fix` with `--wave`, or on a bad option." | "on `--fix` with `--wave` or `--increment`, or on a bad option." |

ADDED to "What it does": "`--wave W` lists a wave of the plan's view: its id, its derived state and
every story of it with its position. `--increment I` adds the key `increment`: the increment's id,
state, base and head, its rounds (`round`, `state`, `sha`, `run`, `stories`), its members and its
fix stories (`id`, `state`, `decision`). An id that names no increment of the cycle exits 2: `no
increment <I> in cycle <cycle>`." The text form prints the lines of part 8.

**`topics/briefing.md`**: part 8.2 gives the sample and the driver line whole. The lines that go:
24 ("Build: wave W-02, 3 of 5 stories delivered, 1 blocked. Specification and plan are closed."), 27
("Running: wave W-02, started 14:02 in this session. Do not start it again."), 28 (the driver line),
29 ("Next: /vsdd-factory:wave"), and in "The driver lines" the two quoted instructions of lines 56
to 61.

**`rules/session-briefing.md`**: line 44 "… its own about other stories or the wave (ORCH-670);" →
"… its own about other stories, the batches or the increment (ORCH-670);".

### 5.3 The gate, the perimeter and the fix round

**`topics/gates.md`** (D 4.5)

| Lines | GOES | STANDS |
|---|---|---|
| 18 to 19 | ""The gate names are eleven: `red`, `green`, `demo`, `spec`, `plan`, `wave`, `release`, `ingest`, `contracts`, `integration`, `sweep`."" | "The gate names are eleven: `red`, `green`, `demo`, `spec`, `plan`, `increment`, `release`, `ingest`, `contracts`, `integration`, `sweep`. `increment` took the place of `wave` in 1.1; `wave` stays readable in a stored evidence record." |
| 22 | "[[command:gate-wave]]" | "[[command:gate-increment]]" |
| 27 | ""`wave`, `release`, `ingest` and `sweep` each run every check that is due as one job" | "`increment`, `release`, `ingest` and `sweep` each run every check that is due as one job" |
| 30 | "they are checks inside `wave`, `release`, `ingest` and `sweep`, selectable with `--only`."" | "they are checks inside `increment`, `release`, `ingest` and `sweep`, selectable with `--only` where the gate has it." |
| 32 | "What each job runs: "`wave` (suite, lint, build, mutation, clone fidelity, UI)," | "What each job runs: `increment` (suite, lint, build, mutation, clone fidelity, UI)," |
| 70 | "in `wave`, `release` and `sweep` they are one check, `flags`." | "in `increment`, `release` and `sweep` they are one check, `flags`." |
| 74 | "The gate names stay eleven. The wave and release gates gain the list of hand commits" | "The gate names stay eleven. The increment and release gates gain the list of hand commits" |

**`topics/verdicts.md`** (D 4.5)

GOES (line 33): "| wave | wave | `review-wave` adversary; `security-review` security-reviewer;
`ui-review` ui-reviewer | architect | `rounds` | implicit |"

STANDS: "| increment | increment, wave | `review-increment` adversary; `security-review`
security-reviewer; `ui-review` ui-reviewer | architect | `rounds` | implicit |" with the note under
the table: "The workflow `wave` stands in the row so that the stored step records of a cycle 1.0
began still read; no run of 1.1 has it."

GOES (line 34): "| release | verify, multi | `review-system` adversary; the wave row's other two |" →
STANDS: "… the increment row's other two |".

GOES (lines 36 to 37): "A wave and a release are **measured** rows: their passes carry the
rotation's holdout scores ([[topic:holdout-findings]]) and their rounds come from the wave and
release gates." → STANDS: "An increment and a release are **measured** rows: their passes carry the
rotation's holdout scores ([[topic:holdout-findings]]) and their rounds come from the increment and
release gates."

Line 52 "a wave and a release fix **implicitly**" → "an increment and a release fix **implicitly**";
line 94 "(rounds, for a wave or a release; 2 at plan and ingest)" → "(rounds, for an increment or a
release; 2 at plan and ingest)". The verdict is rebuilt from the stored records as for a wave: the
loops of every run of the increment, the cap counted across them.

**`topics/convergence.md`** (R-b)

| Lines | GOES | STANDS |
|---|---|---|
| 28 to 29 | "A story review reaches `unit` findings. A wave reaches `unit` and `integration`. Release reaches those and `system`." | "A story review reaches `unit` findings. An increment reaches `unit` and `integration`. Release reaches those and `system`." |
| 75 | "(three passes at story and specification, three rounds at wave and release," | "(three passes at story and specification, three rounds at increment and release," |
| 93 to 95 | "the story review against its contracts, the wave review of how stories fit together, and the system review in `verify`." | "the story review against its contracts, the increment review of how the stories that landed fit together, and the system review in `verify`. Every landing lies in exactly one increment's span, and `verify` starts only when the last one has closed, so no change misses the middle look ([[topic:increments]])." |
| 109 | "At the wave and release perimeters a round also contains measured checks" | "At the increment and release perimeters a round also contains measured checks" |

**Other pages of the perimeter's name.** `topics/prelude-converge.md` line 26 "story: ['unit'], wave:
['unit', 'integration'], release: ['unit', 'integration', 'system']," → "story: ['unit'], increment:
['unit', 'integration'], release: ['unit', 'integration', 'system'],". `topics/glossary.md` line 89
"At the wave and release perimeters a round is one run of every check that is due." → "At the
increment and release perimeters …"; line 94 "**Perimeter.** A perimeter is the scope of a review:
story, wave or release." → "… story, increment or release."; line 134 "**Unit.** A unit is the thing
a workflow works on: a story, a wave (a group of stories built in parallel), the specification set,
a release candidate." → "… a story, an increment (what landed between two integration measures), the
specification set, a release candidate."; ADDED entries: "**Batch.** The stories one `deliver` run
starts, sized by the agents it runs at once. See [[topic:frontier]]." "**Frontier.** Every story of
a cycle with its state: ready, or what it waits on. See [[topic:frontier]]." "**Increment.** See
[[topic:increments]]." "**Wave.** A group of the plan's view; it holds no story back. See
[[topic:waves]]." `overview.md` line 33 "three widening perimeters (story, wave, release)" →
"(story, increment, release)"; line 61 "[[workflow:wave]]" → "[[workflow:deliver]],
[[workflow:increment]]"; line 88 "At every point of no return (merge, closing a wave, opening a
decision, publishing)" → "(merge, closing an increment, opening a decision, publishing)".
`topics/trust-layers.md` line 38 "At the point of no return (merge, wave …" → "(merge, increment …".

**`commands/story-new-fix.md`** (D 3.6, 4.5)

| Lines | GOES | STANDS |
|---|---|---|
| 14 | "`vsdd story new-fix --wave <id>`, `--verify` or `--maintain`, `--round <k>`, `--run <id>`" | "`vsdd story new-fix --increment <I>`, `--verify` or `--maintain`, `--round <k>`, `--run <id>`" |
| 24 to 25 | "Modes, from the workflows that call it: in `wave`, the fix round inside the gate loop ("Then `story` as a child for each fix story");" | "Modes, from the workflows that call it: in `increment`, the fix round inside the gate loop ("Then `story` as a child for each fix story");" |
| 33 to 36 | "The mode is the run's workflow (D8): `--wave` serves a run whose workflow is `wave` and whose subject is the wave id; `--verify` a `verify` run; `--maintain` a `maintain` run. `--round` names the origin the fix stories' titles carry (`wave:<W>:r<k>`, `verify:r<k>`, `maintain`) and selects nothing." | "The mode is the run's workflow (D8): `--increment` serves a run whose workflow is `increment` and whose subject is the increment; `--verify` a `verify` run; `--maintain` a `maintain` run. `--round` names the origin the fix stories' titles carry (`increment:<I>:r<k>`, `verify:r<k>`, `maintain`) and selects nothing." |
| 39 to 40 | "the blocking findings of the unit's rebuilt verdict (`wave`, `verify`)," | "the blocking findings of the unit's rebuilt verdict (`increment`, `verify`)," |
| 57 | "The cycle (D10): for `wave` and `verify`, the run's;" | "The cycle (D10): for `increment` and `verify`, the run's;" |
| 63 | "A failing [[command:gate-wave]] carries the fix units in its own output," | "A failing [[command:gate-increment]] carries the fix units in its own output," |

ADDED to "How the findings are served": "Before it admits a fix story the command takes the story's
lock entry for the calling run ([[topic:run-lock]]). A fix story written from findings with a
location names, in `modules`, the modules of those paths." ADDED to "Output and failure cases": "The
retired form `--wave` answers exit 2: `--wave is retired in 1.1: vsdd story new-fix --increment <I>
--round <k> --run <id>`."

**`commands/gate-release.md`** (D 3.8, 4.5) `[OD-10]`

| Lines | GOES | STANDS |
|---|---|---|
| 24 to 25 | "by the wave gate's own reader ([[command:gate-wave]])" | "by the increment gate's own reader ([[command:gate-increment]])" |
| 32 | "judged by the wave gate's judge alone" | "judged by the increment gate's judge alone" |
| 58 | "with gate-wave's proof" | "with the increment gate's proof that the worktree is the tool's" |
| 122 to 123 | "the gate lists the hand commits since the last wave as `metrics.hand_commits`, each with its patch, and fails when it cannot measure that range, as the wave gate does" | "the gate lists the hand commits since the last closed increment's last passed round as `metrics.hand_commits`, each with its patch, and fails when it cannot measure that range, as the increment gate does" |

ADDED: "The release gate's hidden-scenario sample is drawn from every scenario due at its head: every
scenario whose contracts the cycle's delivered stories cite, by the rule of [[topic:increments]],
with the cycle id as the seed's subject. 1.1 leans on it for no scenario: each is evaluated at the
increment where it falls due." The release gate goes on forcing `.worktrees/_integration` under
`deliver.lock`; it runs when no story lands.

**`commands/gate-plan.md`** (D 4.1, 7.7) `[OD-6]`, `[OD-7]`

| Lines | GOES | STANDS |
|---|---|---|
| 22 | "every wave has scenarios or a recorded reason."" | "every wave of the plan's view has scenarios or a recorded reason."" |
| 63 to 67 | "P-WAVES and P-SCEN (the stored waves are current, D11, and every wave has scenarios or a reason, D13: the P-SCEN:uncovered finding names a wave with no hidden scenario — no scenario covers the wave and no later wave's scenario cites one of its contracts — and its repair is the scenario the product-owner writes for the wave's uncovered contracts, named by id in the finding)." | "P-WAVES and P-SCEN (the schedule stands, D11, and every wave of the view has scenarios or a reason, D13). `P-WAVES` keeps its id and means that the stored witness is current: `P-WAVES:stale`, "the stored schedule is stale; run vsdd plan schedule again", when `schedule.order` is not the order digest of the plan members now; `P-WAVES:layers` when the plan does not layer. For a plan 1.0 scheduled it passes while the stored `waves` is not empty. `P-SCEN` is judged on the view (on the stored map for a plan 1.0 scheduled): the `P-SCEN:uncovered` finding names a wave of the view with no hidden scenario — no scenario covers the wave and no later wave's scenario cites one of its contracts — and its repair is the scenario the product-owner writes for the wave's uncovered contracts, named by id in the finding." |

ADDED to the list of checks: "`P-GRAPH` gains `P-GRAPH:descoped`: a `depends_on` names a story of
the cycle that is descoped; owner `story-writer`; it stands until the dependency is removed or
replaced, or the story is itself descoped. `P-MODULES`: each name in a story's `modules` is a module
of the module map, where a map exists (`P-MODULES:unknown`, naming the story and the name), and a
plan member of kind `feature`, `port` or `facade` names at least one (`P-MODULES:none`); owner
`story-writer`. `P-ORDER` is unchanged for `--story` on a fast route; the order it asks now holds on
every route, inside the admission. The metrics gain `chain`, `{length, stories}`; `metrics.waves`
of a plain `vsdd gate plan` stays a count, the view's." `[SQ-11]`

**`commands/checkpoint.md`** (D 4.8)

GOES (lines 21 to 23): "called by the `child_stories` row for every frame whose run admits stories
— `story`, `wave`, `maintain`, `feature` on a fast route and `verify` —"

STANDS: "called by the `child_stories` row for every frame whose run admits stories — `story`,
`deliver`, `increment`, `maintain`, `feature` on a fast route and `verify` — and, for one story of a
live rolling run, by `vsdd story checkpoint` ([[command:story-checkpoint]]). At a rolling run's
checkpoint the row assesses each story the run still holds: a story the run gave back at its own
end may be another run's by then."

GOES (line 34): "assessment and the wave's and verify's close rules judge the" → STANDS: "assessment
and the increment's and verify's close rules judge the".

ADDED to "Frames": "`vsdd checkpoint deliver --run <id> [--outcome failed]` has no unit closure and
no decision of its own: it settles the run's remaining stories, flushes and releases every entry of
the run. Its word: `failed` with `--outcome failed`; `done` when every story of the run is delivered
or descoped; `blocked` when a decision of a story other than a merge opened in the run;
`needs_human` when only merge decisions opened; else `partial`. `vsdd checkpoint increment --run
<id> [--outcome failed]` closes the increment when its close rule holds ([[topic:increments]]),
stores the verdict, drops the increment's evidence and writes the holdout evaluation under the unit
key `increment.<I>`; at the cap it opens `finding.<I>@<cycle>`. A rolling run's `progress` is the
run record's `progressed`, or true when this checkpoint's own assessment changed a record; the
final value is stored in the run record ([[record:run]]). A checkpoint given a run of another
workflow answers exit 2: `run <id> is a run of <workflow>: vsdd checkpoint <workflow> --run <id>`.
`vsdd checkpoint wave` is retired and answers exit 2: `checkpoint wave is retired in 1.1: vsdd
checkpoint deliver --run <id> or vsdd checkpoint increment --run <id>`, with one form kept: for a
run record whose workflow is `wave`, begun by 1.0 and still open at the upgrade, it settles the
run's stories, flushes and releases, measures nothing and closes no wave, so that such a run ends
through its checkpoint." `[SQ-15]`

**`commands/survey.md`** (D 4.3). ADDED to "Frames": the two frames of parts 3.4 and 3.5, with:

```
`deliver` and `increment` are rolling frames ([[topic:run-lock]]): their run takes a shared entry on
the branch scope. Neither takes `--subject`: `survey deliver --subject <x>` and `survey increment
--subject <x>` answer exit 2, `survey <frame> takes no subject: the tool chooses`. `deliver` has no
unit closure. After `begin` it does the upkeep, takes the batch's story lock entries, makes the
claim's one take where team use is on, admits each story it holds and measures again what a resumed
story needs; a story that is not ready at its admission (`not_ready`) is no fault: it is listed as a
unit with `blocked: {kind: "waiting", decision: "", open: true}` and not admitted. Its answer
carries `config.frame = {repo, batch, took_over, elsewhere, held, waiting}` (`held`: each story the
take skipped, with `held`, `held_module` or `no_room`) and `limits.stories_per_run`
set to the number of units. A batch takes the stories at the merge first ([[topic:frontier]]).
`increment` takes, after `begin`, the target's increment scope and,
where team use is on, the `cycle` claim; only then it takes up the open increment or cuts one, so an
unmet precondition writes nothing. After the cut it asks whether a merge stands on the target
without its record; if one does it stores the stories in the closure's `unrecorded` and answers
`state: "pending"` ([[topic:increments]]), for at most `limits.gate_minutes` since the run began:
after that it answers with its run, no unit, and `config.frame.pending` still filled, and the run
ends `partial` ([[workflow:increment]]). Its units are the increment's open fix stories. Its answer
carries `subject`, `rounds_used`, `waived` and `config.frame = {increment, repo, fix_stories,
pending}` (`pending`: each story whose merge stands without its record, with its holder). The
preconditions of both frames are judged with the calling clerk's launch as the asker.
The standalone `story` frame is a rolling frame too. The retired `vsdd survey wave` answers exit 2:
`survey wave is retired in 1.1: vsdd survey deliver starts a batch; vsdd survey increment measures
what landed`.
```

`[SQ-8]` (where the cut stands), `[SQ-20]` (the shapes of `config.frame`), `[SQ-7]` (what
`stories_per_run` is for the other frames).

**`commands/lock-release.md`** (D 4.6, 10.2)

GOES (line 14): "`vsdd lock release [--force]`" → STANDS: "`vsdd lock release [--run <id>] [--force]`".

GOES (lines 28 to 30): "- `vsdd lock release` releases a lock that the caller's own session holds
(the session is read from the caller marker, [[topic:caller-identity]]) and a lock that is stale.
It refuses any other lock with `ok: false` and the holder."

STANDS: "- `vsdd lock release --run <id>` releases the entries of one run — its branch entry, its
stories' entries, its increment entry — when the run is of the caller's own session (the session is
read from the caller marker, [[topic:caller-identity]]) or is stale, and ends that run. It refuses
any other run with `ok: false` and the holder.
- `vsdd lock release`, the bare form, releases every entry of the caller's own session when that
  session holds one live run or none, and every stale entry. When the caller's session holds more
  than one live run it releases the stale entries only and answers exit 1, naming each live run
  with its line: `this session holds <n> live runs; name the one to end:` and, a run a line,
  `vsdd lock release --run <id>   (<workflow>, started <hh:mm>, <k> stories)`. The bare form never
  ends a run the person did not name when more than one is live."

The page's exit statuses: 0 when nothing live of another holder remains; 1 with the holders named,
or with the list above; 2 for usage (`--run` with `--force`; an unsafe id; `--run <id>` that names
no run: `no run <id>`).

**The rest of the group**, each line by R-a, R-b or R-c:

| Page, line | GOES | STANDS |
|---|---|---|
| `commands/gate-demo.md` 24 to 25 | "A wave-level demo is not part of the wave gate; it "can be switched on in project configuration" (`evidence.wave_demo`, `evidence.final_demo`)." | "A demo at the increment gate is not part of the increment gate; it "can be switched on in project configuration" (`evidence.wave_demo`, `evidence.final_demo`)." |
| `commands/gate-contracts.md` 11 | "Answer shape: [[schema:wave-gate-data]]." | "Answer shape: [[schema:increment-gate-data]]." |
| `commands/gate-contracts.md` 27 | "its fix story by the wave gate's fix story cutter with" | "its fix story by the increment gate's fix story cutter with" |
| `config/component.md` 14 to 15 | "The keys are the wave gate's `commands.mutation`, `commands.fidelity` and `commands.ui_check` ([[command:gate-wave]]);" | "The keys are the increment gate's `commands.mutation`, `commands.fidelity` and `commands.ui_check` ([[command:gate-increment]]);" |
| `topics/holdout-findings.md` 20 | "scope `integration` at a wave and `system` at release," | "scope `integration` at an increment and `system` at release," |
| `topics/holdout-findings.md` 29 | "at a wave or a release the finding is answered by a fix story," | "at an increment or a release the finding is answered by a fix story," |
| `topics/holdout-findings.md` 32 to 34 | "the output of `vsdd gate wave` and `vsdd gate release` carries `holdout`, … ([[schema:wave-gate-data]])." | "the output of `vsdd gate increment` and `vsdd gate release` carries `holdout`, … ([[schema:increment-gate-data]])." |
| `artifacts/holdout-scenario.md` 18 | "`nothing to start` for every wave, and the wave gate, `verify` and the maintain survey's scenario-freshness sweep run no holdout batch." | "`nothing to start` for every wave of the view, and the increment gate, `verify` and the maintain survey's scenario-freshness sweep run no holdout batch." ADDED: "A scenario is evaluated at the increment where it falls due ([[topic:increments]])." |
| `topics/worktrees.md` 22 | "- `.worktrees/_integration/` for wave and release gates (`.worktrees/_integration/<repo>/` in a hub)" | "- `.worktrees/_integration/` for local delivery, the release gate and the sweep (`.worktrees/_integration/<repo>/` in a hub)" and a new line "- `.worktrees/_increment/` for the increment gate, its reviewers and a product started for an increment (`.worktrees/_increment/<repo>/` in a hub)" |
| `topics/worktrees.md` 82 | "(the wave and release gates, and local delivery in [[command:story-deliver]])" | "(the release gate, the sweep, and local delivery in [[command:story-deliver]])". ADDED: "`.worktrees/_increment/` is always on a detached head too; only the increment gate's worker and `vsdd env start --subject <I>` force it, under `increment.lock`, after proving it is the tool's. It classifies as the integration worktree does: no agent writes there, and a reviewer's finding is grounded there." |
| `topics/worktrees.md` 100 | "for `wave`, `verify` and `release`, the integration worktree;" | "for `increment`, the increment's worktree; for `verify` and `release`, the integration worktree;". ADDED: "A story that is admitted and not begun is cut again at the base the frontier gives now, when that base descends from the recorded one and the story's worktree is clean: the branch and the worktree move only when the branch holds no commit beyond the recorded base and `git status --porcelain` prints nothing in the worktree; a worktree that holds uncommitted work keeps the recorded base ([[topic:frontier]])." |
| `topics/long-commands.md` 51 | "[[command:gate-wave]]," | "[[command:gate-increment]]," |
| `topics/prelude-steps.md` 106 | "'gate wave'," (in `JOB_COMMANDS`) | "'gate increment'," |
| `tables/step-methods.toml` 67 to 70 | "workflow = "wave"" and "methods = ["review-wave", "security-review", "holdout-eval", "ui-review", "arbitrate"]" | "workflow = "increment"" and "methods = ["review-increment", "security-review", "holdout-eval", "ui-review", "arbitrate"]" |
| `tables/step-methods.toml` 178 | "the product-owner writes the hidden scenario a wave lacks" | "the product-owner writes the hidden scenario a wave of the view lacks" |
| `tables/methods.toml` 311 | "name = "review-wave"" | "name = "review-increment"" |
| `tables/methods.toml` 387 | "of vsdd gate release and vsdd gate wave, run by a clerk)" | "of vsdd gate release and vsdd gate increment, run by a clerk)" |
| `tables/methods.toml` 392 | "the ui check inside vsdd gate wave and vsdd gate release" | "the ui check inside vsdd gate increment and vsdd gate release" |
| `topics/agent-file.md` 147, `agents/adversary.md` 50 | "`review-wave`," | "`review-increment`," |
| `topics/flag-lifecycle.md` 32 | "For a wave or a release (hidden scenarios, a UI review)" | "For an increment or a release (hidden scenarios, a UI review)" |
| `topics/flag-lifecycle.md` 38 | "every green gate, every wave gate and the release baseline check." | "every green gate, every increment gate and the release baseline check." |
| `tables/flag-checks.toml` 25; `flag-story-checks.toml` 2, 7, 9; `flag-release-checks.toml` 6, 15 | "the wave, release and sweep jobs", "`vsdd gate wave`", "the wave and sweep results" | "the increment, release and sweep jobs", "`vsdd gate increment`", "the increment and sweep results" |
| `topics/script-origin-limit.md` 92 | "the wave gate, `verify` or the release gate," | "the increment gate, `verify` or the release gate," |
| `topics/script-origin-limit.md` 97 | "it can refuse to close a wave, a verification or a release" | "it can refuse to close an increment, a verification or a release" |
| `topics/story-life.md` 69 to 71 | "A story inside a wave travels the same way from step 4, with the unit made by the wave's survey. The wave then runs its own gate (the suite on the integration head, an integration review, the hidden scenarios) before it closes." | "A story inside a batch travels the same way from step 4, with the unit made by the batch's survey, and ends with its own checkpoint ([[command:story-checkpoint]]). What landed is then measured by an increment (the suite on a named commit of the target, an integration review, the hidden scenarios that fell due), which closes when it converges ([[topic:increments]])." |
| `workflows/feature.md` 110 | "assesses each child as the wave's are (ORCH-600):" | "assesses each child as a batch's are (ORCH-600):". ADDED (D 7.3): "On a fast route the admission asks the predecessors: a story whose predecessor is not delivered is listed and not started, the run ends `partial`, and the same command delivers it next." |
| `workflows/spec.md` 211 | "as a `direct` does at the wave:" | "as a `direct` does at the increment:" |
| `workflows/ingest.md` 185 | "the green gate, the wave gate and the release gate fail only on" | "the green gate, the increment gate and the release gate fail only on" |
| `topics/result-schemas.md` 18 | "[[schema:wave-gate-data]]" | "[[schema:increment-gate-data]]" |
| `topics/seams-pipeline.md` 36 to 37 | "`wave`, `release`, `ingest`, `contracts`, `integration`, `sweep`. `wave`, `release`, `ingest` and `sweep` run every due check as one job;" | "`increment`, `release`, `ingest`, `contracts`, `integration`, `sweep`. `increment`, `release`, `ingest` and `sweep` run every due check as one job;" |
| `topics/seams-pipeline.md` 83 | "the tool can read from a story — id, wave, dependencies," | "the tool can read from a story — id, dependencies, modules," |
| `topics/seams-agents.md` 127 | "and a wave reviewer receives the findings that story reviews deferred" | "and an increment reviewer receives the findings that story reviews deferred" |
| `topics/state-directory.md` 47 | "(the gate sweep, the wave gate, the release gate and `env start`)" | "(the gate sweep, the release gate and `env start` for a subject that is no increment)". ADDED: "`increment.lock` for the increment's worktree: the increment gate's worker and `env start --subject <I>` hold it." |
| `topics/team-records.md` 91 | "green, demo and the wave and release gates are measured again" | "green, demo and the release gate are measured again; an increment's tracked round is trusted and not measured again" |
| `topics/story-script.md` 18 | "Normally started by the wave, feature, verify, maintain or multi workflows.'" | unchanged in the shipped script, which is byte for byte 1.0's; the page adds under the block: "In 1.1 the parents are `deliver`, `increment`, `feature`, `verify`, `maintain` and `multi`; the script's `whenToUse` text is not changed for it." |
| `topics/story-admission.md` 16 to 24 | "check the story, record it in the run and the cycle, create its branch and worktree under the run's lock," | "check the story, that the run holds it and that it is ready, record it in the run and the cycle, create its branch and worktree under the story's lock entry,". ADDED: the nine steps of the admission, below. |

**`topics/story-admission.md`**, ADDED section "What an admission demands" (D 2.7):

```
In order, and nothing is written before the first seven hold:

1. the story file is a draft story of a known kind;
2. the run is live;
3. the run holds the story: a lock entry of this run on the story's scope, or a lock entry of this
   run that holds the story's target branch exclusively; else `not_holder`, "run <id> does not hold
   story <id>; run the survey again";
4. the story is not delivered, or it only joins the run;
5. the story is ready for this run: the frontier, asked with this run as the asker, answers
   `ready` ([[topic:frontier]]). With the asker given the run's own hold is not `in_flight`, so the
   rows that refuse are judged: every predecessor is met, and the story is not `blocked`,
   `merging`, `held_request`, `unplanned`, `stalled` or `held_integration`. Two things the take
   decided under the file lock are not asked again, because for a story the asker holds they
   cannot fit: `held_module`, and the reason `unmeasured` of `held_integration` (the story is in
   the unmeasured count the bound is judged on). So a run that took the last place under the bound
   admits what it took, and a clerk's second call at the bound admits the same stories. A story at
   the merge is judged by rows 1 to 7 of the frontier alone. Any other answer is `not_ready`, with
   the state's words. A fix story of the open increment, admitted by the run that filed it, is
   judged by checks 1 to 4 alone;
6. the claim, where team use is on;
7. the base ([[topic:frontier]]); a "held" answer is the same `not_ready`, and is never the answer
   for a story at the merge, which keeps its recorded base. The base must hold the
   merge of every predecessor delivered in this cycle in the story's own repository; a predecessor
   in another member of a hub is met by its delivery alone. Then the closure — `admitted_by` is
   written once, and the test that none stands is made inside the closure's own write — then the
   recorded base and branch;
8. the branch and the worktree, each made only when absent;
9. the run's membership.

It is idempotent and completing: whatever a killed call left, the next call completes, and run again
it changes nothing but the run's membership. Every gate and the delivery repeat checks 2 and 3: a run
that no longer holds the story measures and delivers nothing for it. `admitted_by` keeps its two
meanings: `plan` for a plan member, whichever run admits it, and a run id for a story a run admitted.
```

### 5.4 The plan, the limits and the budgets

**`agents/story-writer.md`** (D 4.15) `[OD-7]`

| Lines | GOES | STANDS |
|---|---|---|
| 10 to 11 | "Waves are computed by `vsdd plan schedule`." | "The order of delivery is computed by the tool from `depends_on`; the waves a person reads are a view." |
| 30 to 31 | "It writes `depends_on` and `priority`; it writes no wave plan, because `vsdd plan schedule` computes the waves." | "It writes `depends_on`, `priority` and `modules`; it writes no wave plan, because the tool computes the order and the view." |
| 51 to 52 | "There is no `wave-plan`: the story-writer writes `depends_on` and `priority`, and `vsdd plan schedule` computes the waves." | "There is no `wave-plan`: the story-writer writes `depends_on`, `priority` and `modules`, and the tool computes the order and the view." |

The methods the agent reads are shipped files, not pages of `S/`; what each says in 1.1 is D 4.15 and
is laid into `tables/methods.toml` only by the rename of `review-wave`.

**`tables/limits.toml`** and **`tables/config-keys.toml`**: part 6.1 and 6.2.
**`schemas/config.schema.json`**: part 7.

**`topics/project-configuration.md`**

| Lines | GOES | STANDS |
|---|---|---|
| 55 | "measure (`wave`, `story`, `verify`, `maintain`) refuse to start," | "measure (`deliver`, `increment`, `story`, `verify`, `maintain`) refuse to start," |
| 60 | "between `spec` and `wave`." | "between `spec` and the first batch." |
| 138 | "rounds = 3                           # review rounds at the wave and release perimeters" | "rounds = 3                           # review rounds at the increment and release perimeters" |
| 143 | "stories_per_wave_run = 24" | "stories_per_wave_run = 24            # the size of a wave of the plan's view; what an exclusive run starts at once" and five lines after it: "batch_agents = 16", "stories_in_flight = 32", "batch_runs = 8", "unmeasured_stories = 24", "measure_after = 4" |
| 180 | "wave_demo = false                    # a demo at the wave gate" | "wave_demo = false                    # a demo at the increment gate" |
| 257 | "`evidence.{wave_demo, final_demo}`;" | unchanged `[SQ-19]` |

**`topics/prelude-run-stories.md`** (D 4.10)

| Lines | GOES | STANDS |
|---|---|---|
| 11 to 12 | "The workflows that call it: [[workflow:wave]], [[workflow:verify]], [[workflow:feature]], [[workflow:maintain]] and [[workflow:multi]]," | "The workflows that call it: [[workflow:deliver]], [[workflow:increment]], [[workflow:verify]], [[workflow:feature]], [[workflow:maintain]] and [[workflow:multi]]," |
| 25 | "// Start child stories (wave, verify, feature, maintain, multi)." | "// Start child stories (deliver, increment, verify, feature, maintain, multi)." |
| 28 | "async function runStories(units, extra = {}) {" | "async function runStories(units, extra = {}, after = null) {" and, in the thunk, the child's result `r` is awaited, then `if (after) await after(u, r)`, then `r` is returned |
| 50 to 51 | "`verify`, `feature`, `maintain` and `multi` treat the `skipped` list the same way `wave` does," | "`deliver`, `increment`, `verify`, `feature`, `maintain` and `multi` treat the `skipped` list the same way," |

ADDED: "`after` is given by `deliver` alone: it runs the story's closing clerk
([[command:story-checkpoint]]) when the child has returned, inside the child's own chain, so one
story's end never waits for another's. `verify`, `feature`, `maintain`, `multi` and `increment` pass
none and behave as before. A `deliver` run's batch is sized by the tool with one closing clerk a
story, `(agents - used - CLOSE_RESERVE) // (story_agents + 1)`, and the survey sets
`limits.stories_per_run` to the number of units, so the script's own `fit` never cuts it. An
`increment` run's fix round is sized the same way, by the units its survey answers. For every
other frame (`verify`, `feature`, `maintain`, `multi`) the survey returns
`limits.stories_per_run` as `limits.stories_per_wave_run` (24), as in 1.0 `[SQ-7]`. The
prelude's hand-written part stays inside its 400 lines; `LIMIT_KEYS` is unchanged."

**Other pages of the group**

| Page, line | GOES | STANDS |
|---|---|---|
| `topics/risks-pipeline.md` 30 | "defects reach the wave or release perimeter, or users." | "defects reach the increment or release perimeter, or users." |
| `topics/risks-pipeline.md` 49 | "- Effect: a large wave cannot finish in one run, and a long run dies with its session." | "- Effect: a build cannot finish in one run, and a long run dies with its session. A batch is at most sixteen agents wide and short-lived; a killed batch's stories are taken by the next ([[topic:rolling-delivery]])." |
| `topics/risks-pipeline.md` 65 to 66 | "The wave gate runs the full suite on the integration head, and breakage found there is fixed forward as stories." | "The increment gate runs the full suite on the target head after each batch of landings, and breakage found there is fixed forward as stories; while it is red, new stories are cut from the last head that converged." |
| `topics/risks-pipeline.md` 80 to 84 | "## R11. Auto-deferral of blocked stories changes the wave plan without a person" … "and deferrals are listed in the wave result." | "## R11. A blocked story is passed over without a person" … "nothing is dropped and nothing is moved: a blocked story holds only what depends on it, the status lists it with the number of stories that wait on it, and `verify` starts only when every planned story is delivered or descoped by a person." |
| `topics/risks-pipeline.md` 89 | "and a six-story wave 70 to 90," | "and a six-story batch with its increment 70 to 90," |
| `topics/risks-state.md` 27 | "a wave run checkpoints per wave," | "a batch checkpoints each story at its own end and the run at its close," |
| `topics/state-commits.md` 23 | "per wave. Nothing is lost in between: the files are on disk." | "per story's end and per run. Nothing is lost in between: the files are on disk." ADDED to the table of callers: "`vsdd story checkpoint` — a partial flush of the story's own paths." |
| `platform.md` 29 | "wave count is E3's" | "the build's count is E3's" |
| `platform.md` 146 | "A six-story wave is not measured yet" | "A six-story batch is not measured yet". ADDED: the five probes of part 9.6 as open items. |
| `topics/compaction-and-cold-start.md` 42 | "**The session dies in the middle of a wave.**" | "**The session dies in the middle of a batch.**" ADDED: "Its `SessionEnd` releases its entries; after a crash they go stale. The next `deliver` run takes the freed stories ([[workflow:deliver]], 'Starting again')." |
| `rules/auto-allow.md` 209 | "With `core` alone a wave in the default permission mode" | "With `core` alone a build in the default permission mode" |
| `rules/auto-allow.md` 213, `topics/tool-call-approval.md` 60 | "and the greenfield proof counts them for a wave;" | "and the greenfield proof counts them for a build;" |
| `rules/write-scopes.md` 146 | "because the first wave of every greenfield project" | "because the first story of every greenfield project" |
| `skills/retro.md` 17 | "argument-hint: "[last run or wave N or release]"" | "argument-hint: "[last run or increment N or release]"" |
| `workflows/discover.md` 72, `commands/checkpoint-brief.md` 22 | "`spec`, `plan`, `wave`, `verify` and `release` have a cycle directory" | "`spec`, `plan`, `deliver`, `increment`, `verify` and `release` have a cycle directory" |
| `topics/brownfield.md` 25 | "a specification amendment, `plan` and waves." | "a specification amendment, `plan` and the build." |
| `topics/seams-state.md` 71 to 72 | "the wave is in the plan's closure record ([[topic:waves]])" | "no wave is stored: the plan's view computes it ([[topic:waves]])" |
| `topics/seams-state.md` 75 | "unit and wave state are read from the closure records," | "unit and increment state are read from the closure records," |
| `topics/seams-state.md` 80 to 81 | "it writes `depends_on` and `priority`; `vsdd plan schedule` computes the waves ([[topic:waves]])." | "it writes `depends_on`, `priority` and `modules`; the tool computes the order and the view ([[topic:frontier]], [[topic:waves]])." |
| `topics/multi-repo-state.md` 14 to 15 | "It follows from story dependencies, as waves do ([[topic:waves]])." | "It follows from story dependencies, as the order of delivery does ([[topic:frontier]])." |
| `topics/multi-repo-state.md` 23, `topics/multi-repo.md` 11 | "the waves per repository", "per-repository waves and gates" | "the batches and increments per repository", "per-repository batches, increments and gates" |
| `topics/survey-at-a-hub.md` 11 | "required by `survey wave` and `survey maintain` at a hub" | "required by `survey deliver`, `survey increment` and `survey maintain` at a hub" |
| `topics/survey-at-a-hub.md` 25 | "for story, wave and maintain;" | "for story, deliver, increment and maintain;" |

**`topics/amendments.md`** (D 7.5)

| Lines | GOES | STANDS |
|---|---|---|
| 9 | "A specification gap found during a wave:" | "A specification gap found during a build:" |
| 15 to 16 | "The stories that wait on the gap stay blocked. When nothing else in the open wave can run, the route returns `feature` with `amend: true` ([[table:routes]])." | "The stories that wait on the gap are held by the request, and every other story goes on. When an amendment request is open, no rolling run is live and no story is ready, the route returns `feature` with `amend: true` ([[table:routes]])." |
| 18 to 19 | "so one run covers the wave's gaps," | "so one run covers every open gap," |
| 21 to 22 | "the plan gate runs again, and the waiting stories are released into the open or a trailing wave." | "the plan gate runs again and the schedule is stored again; the waiting stories are ready when their predecessors are delivered, and the stories admitted before the amendment stay admitted: work that has begun is not reshuffled." |
| 30 | "In 1.0 this is a wave's shape only: a fast-route cycle writes no amendment." | "This is a planned cycle's shape only: a fast-route cycle writes no amendment." |

### 5.5 A team and a hub

`tables/team-delivery-more-checks.toml` (T-WAVE) is part 6.5. `topics/team-use.md`,
`topics/team-claims.md`, `tables/work-claim-scopes.toml` and `packaging/proof-team-run.md` are parts
4.9 to 4.12.

**`tables/team-delivery-checks.toml`** (R-a, R-b; D 6.3)

| Line | GOES | STANDS |
|---|---|---|
| 5 | "The checks of delivery on a team, of commits made by hand, and of a wave whose stories several clones" … | "The checks of delivery on a team, of commits made by hand, and of a build whose stories several clones" … |
| 17 | "The never rules of the delivery and worktree libraries and the wave's held-story check, split" … | "The never rules of the delivery and worktree libraries and the checks of rolling on a team, split" … |
| 42 | "and T-NOTICE counts what landed as a hand commit, so the wave's review" … | "and T-NOTICE counts what landed as a hand commit, so the increment's review" … |
| 47 | "form = "A step of `vsdd survey` (a report), and a part of `vsdd gate wave` and `vsdd gate release` (binding)"" | "form = "A step of `vsdd survey` (a report), and a part of `vsdd gate increment` and `vsdd gate release` (binding)"" |
| 48 | "in the wave and release gates on the head they measure"" | "in the increment and release gates on the head they measure"" |
| 53 | "that member's stories, wave closures and baseline," | "that member's stories, increment closures and baseline," |
| 65 | "and print them in the wave's and the" … | "and print them in the increment's and the" … |
| 74 | "so the next green or wave gate fails on it as on any new failure;" | "so the next green or increment gate fails on it as on any new failure;" |
| 90 | "at the wave and release perimeters, in each round whose range holds the commit"" | "at the increment and release perimeters, in each round whose span holds the commit"" |
| 91 | "`hand_commits` of the wave or release gate result;" | "`hand_commits` of the increment or release gate result;" |
| 93 | "A converged verdict, and so a delivery, a closed wave or a release decision, while an item" … | "A converged verdict, and so a delivery, a closed increment or a release decision, while an item" … |
| 97 | "At a wave's cap an item still open is an uncovered item, which opens" … | "At an increment's cap an item still open is an uncovered item, which opens" … |

The start of a hand-commit range is the highest-numbered `done` round of the last closed increment
(a closed wave of a continued cycle counting as one), else the baseline's head, else the cycle's
earliest story base: the rule is 1.0's, read over increments.

**`topics/team-delivery.md`**

| Lines | GOES | STANDS |
|---|---|---|
| 56 to 57 | "- the merged result is measured by the project's CI on the pull request and, for the whole wave, by the wave gate on the integration head ([[command:gate-wave]])." | "- the merged result is measured by the project's CI on the pull request and, for everything that landed since the last measure, by the increment gate on a named commit of the target ([[command:gate-increment]]). The host's CI stays a row of the delivery and is no evidence of the merged head: the tool does not know what the host ran, or against which state of the target." |
| 67 to 68 | "Every survey lists hand commits; the wave gate and the release gate make the list binding for the range they cover." | "Every survey lists hand commits; the increment gate and the release gate make the list binding for the span they cover." |
| 71 | "so the next green or wave gate fails on it," | "so the next green or increment gate fails on it," |
| 73 | "Each hand commit is an item the wave's review, or the release's, must mark as checked" | "Each hand commit is an item the increment's review, or the release's, must mark as checked" |
| 104 to 106 | "The wave gate puts a story another clone holds in `pending` with its holder and never moves it with `--settle`; the wave run checkpoints and answers" … | "The increment gate waits for no story another clone holds: such a story is no member until it lands. It measures nothing only while the span holds the merge of a story another clone holds whose record has not arrived (T-CUT); the `increment` run then checkpoints and answers" … |

**Other pages.** `tables/team-checks.toml` line 138 "A decision whose id carries a subject (a story
or a wave) stores no `follows`:" → "(a story or an increment)". `schemas/work-claim.schema.json`
line 14 "for example the wave a cycle claim is driving;" → "for example the increment a cycle claim
is measuring;". `packages/M2.md`, `M4.md`, `M5.md` and `registry.d/d33.toml` lines 66, 74, 88, 111,
207 and 219 are generated from or are the registry's summaries: part 10.3.

**`packaging/proof-team.md`** (D 11.1)

GOES (lines 153 to 156): "33. *A wave on a team.* With four free stories and a limit of two, A's
wave run claims two and B takes the others; with the agent budget set so that one story fits, A
claims one and starts that one; a run with nothing left but stories held elsewhere returns `partial`
and names the holder; the clone that holds the cycle claim when all are in runs the gate [T-WAVE]."

STANDS: "33. *A build on a team.* With four ready stories and `limits.batch_agents` of two, A's
batch takes two lock entries and claims those two, and B's batch, surveyed at the same moment, lists
them in `elsewhere` and takes the other two; with the agent budget set so that one story fits, A
claims one and starts that one; a batch that finds only stories held elsewhere is refused at its
survey with no run opened and names each holder; neither clone prints a claim code; the clone that
holds the `cycle` claim measures the increment while the other's batch goes on, and the other
clone's `increment` survey answers `elsewhere`; a story B merged whose record has not reached A
makes A's measure wait, named with B's holder, until B syncs [T-ROLL, T-CUT]."

GOES (lines 157 to 158): "34. *A hand commit on the integration branch.* C pushes one that breaks a
test. The wave gate lists it, fails on the new failure and offers a fix unit that names it;" →
STANDS: "… The increment gate lists it, fails on the new failure and offers a fix unit that names
it;" (the rest of the scenario stands).

GOES (lines 167 to 169): "37. *Merged outside the tool.* The same patch is adopted; a different one
closes the story `unreviewed` and becomes a `hand:` item of the wave;" → STANDS: "… and becomes a
`hand:` item of the increment that covers it;".

### 5.6 The proofs and the test layers

`packaging/proof-greenfield.md` and `proof-brownfield.md` are parts 4.18 and 4.19; the new proof is
part 9.5.

| Page, line | GOES | STANDS |
|---|---|---|
| `packaging/tests-e2e.md` 82 | "The count over a whole wave is taken in the greenfield proof" | "The count over a whole build is taken in the greenfield proof" |
| `packaging/e2e-story-tier.md` 82 | "and 70 to 90 for a six-story wave;" | "and 70 to 90 for a six-story batch with its increment;" |
| `packaging/tests-workflows.md` 58 to 63 | "and three wave cases (clean gate, one integration finding fixed through a fix story, a" … "wave whose children receive `story_agents`;" | "three `increment` cases (clean gate, one integration finding fixed through a fix story, a" … ") and three `deliver` cases (a batch delivered with each story's own checkpoint, a child that blocks and is given back while the others go on, an unmet survey that opens no run); a batch whose children receive `story_agents`; `runStories` with `after`; the retired `wave` stub's one result;" The cases 1.0 names for the wave script ("pt::limit", "pt::resume", "fx::short", "res::keys", "cmd::forms") are carried to the script each belongs to. |
| `packaging/tests-workflows.md` 116 | "so a wave whose children overspend is caught here." | "so a batch whose children overspend is caught here." |
| `packaging/tests-conformance.md` 44 to 45 | "| A wave round that failed |" and "| A wave round that passed |" | "| An increment round that failed |" and "| An increment round that passed |" |
| `packaging/tests-python.md` 64 | "a wave gate at its cap gives "human" with that decision on" … | "an increment gate at its cap gives "human" with that decision on" … ADDED to the named fixtures: "two surveys of one session from two launches open two runs; a story two runs ask for at the same instant is held by one; a plan edited while stories are in flight gives `wait`, then `plan`." |
| `packaging/sample-project.md` 80 | "the cycle (`c-1`, a title) and the plan's waves" | "the cycle (`c-1`, a title) and the plan's schedule" |
| `packaging/sample-project.md` 102 to 103 | "and the plan closure set `closed` with the waves. `make_ready(root, *, cycle, title, waves, session="", flush=True)` is the one recipe" | "and the plan closure set `closed` with its `schedule`. `make_ready(root, *, cycle, title, session="", flush=True, waves=None)` is the one recipe: it writes `schedule` from the story files; an overlay that keeps `[plan.waves]` passes `waves` and makes a plan as 1.0 scheduled it, which the migration test uses" |
| `packaging/documentation.md` 19 | "the specification chain, stories and waves, tests before" … | unchanged: the user page's heading "Stories and waves" is held by a lint and stays; the page under it is rewritten (D 4.15): a story starts when what it depends on is delivered; waves are the plan's view; the checks run on the integration head after each batch of landings. |
| `packaging/build-plan.md` 50, 60 to 61 | "F6 the wave, release and sweep jobs;" and "the wave and release gates, the release command, the reviewers and the `story`, `wave` and `verify` workflows;" | These lines record how 1.0 was built and stand. ADDED, a section "Release 1.1": the nine packages RD1 to RD9 in the order RD1, RD2, RD3, RD4, RD5, RD6, RD7, RD9, RD8 (part 10.2: the proofs, RD8, depend on the switch and the retirement, RD9, and come last). |
| `packaging/workflow-manifest.md` 22 | "wave = { sha256 = "41b0…7a", bytes = 121990 }" | three rows: "deliver = { sha256 = "…", bytes = … }", "increment = { sha256 = "…", bytes = … }", "wave = { sha256 = "…", bytes = … }" (the stub); every script's stamp moves, because the prelude is stamped into all. The roster's rows: `deliver = { calls = ["story"] }`, `increment = { calls = ["story"] }`, `wave = { calls = [] }`. |

### 5.7 Failure and resume, the other cycles, and the risks

**`topics/resume.md`** (not read past its title; D 8). The page's rule stands: there is one way to
resume, the same command again; the script never reads state; the platform's own resume is refused.
ADDED, a section in the page's form:

```
## Rolling runs

The loop has no memory. What is delivered, who holds what, and which increment is open are read
from the store each time. A kill loses the steps that left no commit and no record, and nothing
else. The unit of resumption is the story: a killed batch is not started again.

What stands on disk after a batch is killed: the story branches and worktrees with their commits;
the gate evidence; the step records of the steps that ended; for a story already delivered, its
closure with `merged_sha`; the run's lock entries; on a team its claims.

| How the batch died | What frees its stories | When |
|---|---|---|
| Its session ended (closed, cleared) | The `SessionEnd` duty releases the session's entries and ends its runs | At once |
| The machine or the session crashed | The entries go stale `state.lock_stale_minutes` after the last call; the next run that wants a story takes it over, ending the dead run first | After the window |
| The workflow run stopped while its session lives on with other runs | The session's other agents keep `seen` fresh, so it is not stale. Once its `own` stamp is older than `state.lock_stale_minutes`, `vsdd status` marks it `suspect` and prints `vsdd lock release --run <id>`. Nothing takes it over. A person types the line; the `drive` skill runs it only when the status marks the run `suspect` and the Workflow tool has reported, in the conversation as it stands, that the run's launch ended; after a compaction it never does | When a person or the skill acts; until then its stories read `in_flight`, held by a `suspect` run |

Then, in every case, the next `deliver` survey takes the freed stories when they are ready, in
order. Each is admitted again into the new run, the gates whose evidence is gone are measured again,
an unrestorable red stops the story, and the story starts at its computed position. A story that was
delivered in the killed run is no unit of any batch; its dependents were ready from the merge on;
its closure is closed by the next rolling survey's upkeep. A story killed during its delivery is
never merged twice: the intent file and the adoption by the `Factory-Story` trailer are the
delivery's own. Where the kill fell between the merge and its record, the story is at the merge
(by its intent file in local mode; in pull-request mode from the moment a measure names it in
`unrecorded`), and the next batch takes it first, whatever the integration state and at the
bound; its delivery adopts the merge ([[topic:frontier]], "At the merge").

A kill inside an admission, and what completes it:

| Killed after | What is left | What completes it |
|---|---|---|
| the story's lock entry, before the claim | an entry of a run with no script | released at the session's end, by staleness, or by `--run` |
| the claim, before the closure | a claim naming a run that is not live, story not begun | removed at the next sync |
| the closure, before the branch | `admitted_by` and no branch | the next admission reads the target again and cuts the branch |
| the branch, before the worktree | a branch at the base | the next admission adds the worktree |
| the worktree, before the run's membership | everything but the run's `stories` entry | the next admission adds the story to its run |

The measuring run killed. During the cut: the closure stands open with no round, and the next
`increment` survey takes it up. During a measurement: the worker is detached and may finish; it
writes the evidence and the round under the dead run's id and admits nothing; the next run is
served a passing record at that head, or measures again. During its fix stories: they are free and
the next batch takes them first. During the reviews: the review records that reached the store
count, and the next run's first pass reviews the whole span.

A session killed between a landing and the next admission leaves nothing half-done: the landing was
recorded by the delivery's own job. A new session types `/vsdd-factory:drive`.

The same command again. `/vsdd-factory:story <id>` and `/vsdd-factory:increment` typed again in the
same session end the interrupted run and go on, as in 1.0. `/vsdd-factory:deliver` typed again
starts another batch: a batch has no "same command", and the stories of a dead batch are resumed by
whichever batch takes them once they are free. A clerk that asks its survey twice (a lost answer,
or `state: "pending"`) gets the same run and the same stories back, at the bound and with an
increment open as anywhere: its preconditions are judged with its launch as the asker.

A compaction of the driving session loses nothing the loop needs: the live runs, the pending
launches and the count of runs without progress are in `vsdd status`; the driver line of the
briefing is read from the session's own flag.
```

**`topics/hotfix-cycle.md`** (not read; D 7.1). ADDED: "A hotfix cycle has no plan, no view and no
increment: it is measured at the release gate with the route's narrowed table, as in 1.0. Its run is
a `feature` run on the route `hotfix`, exclusive on the scope of the hotfix branch, so it runs
beside the product's rolling runs. The admission asks the predecessors on this path too.

Beside a rolling build. The route judges the hotfix's rows against the hotfix branch's scope: its
`feature`, `verify` and `release` are named while product batches are live on the integration
branch, because no rolling run stands on the hotfix's branch. While the hotfix's own run is live
the route goes on to the product cycle's `increment`, `deliver` and `wait` rows, so a driving
session keeps launching batches beside it; it reaches no other row of the product cycle. The
hotfix's merge-back onto the integration branch is a commit no delivery record of the product
cycle holds: it is a hand commit of the increment whose span it lands in, listed for that
increment's reviewers, and it makes no story a member ([[topic:increments]])." Three worlds hold
this in the route's scenario tests: a hotfix opened during a rolling build, its release, and its
merge-back inside an open increment.

**`workflows/maintain.md`** (not read; D 7.2). Nothing changes: report-only while a product cycle is
open, taking no lock; in a maintenance cycle an exclusive run that admits its fix stories with
`vsdd story new-fix --maintain`; no increment. **`workflows/spike.md` and `topics/spikes.md`** (D
7.8): nothing changes; a story a spike request holds is `held_request`. **Feature flags** (D 7.6):
the `flags` check is a row of the increment gate (part 3.9); the plan check that a flag's owning
story is reached over `depends_on` (`F-REQUIRE`) is unchanged, and it is what makes a story that
needs a flag start after the story that ships it is delivered.

**`topics/risks-rolling.md`** (new, whole; D 12)

```
---
kind: topic
id: risks-rolling
sources: [decisions.md#D43]
---

# Risks of rolling delivery

The risks decision D43 brings, each with what bounds it. The pipeline's own risks are
[[topic:risks-pipeline]].

| # | Risk | What bounds it |
|---|---|---|
| RR1 | An open increment converges slowly: its span grows while stories land, each later pass reviews new material, and the cap may be reached more often than a wave's | While it is red only stories cut from the covered head are admitted, so the inflow thins; `limits.measure_after` keeps increments small; at the cap a person decides. The rolling proof reports rounds per increment |
| RR2 | Stories land on a red head: those in flight when it turned red, those admitted from the covered head while it is red, and a story at the merge that finishes its delivery. The failure's cause is harder to tell | Their number, with what had landed, never exceeds `limits.unmeasured_stories` in any state; the next round measures the whole head |
| RR3 | A story that depends on unmeasured work is begun on it, and the work proves red: it fails its own green gate on a failure that is not its own, and after two failed runs opens its `blocked` decision. This exposure is new: 1.0, with team use off, starts no planned story from an unmeasured story | Only stories that depend on unmeasured work carry it; every other story is cut from the covered head. The window is one measure long; while red such dependents are held and not started; the decision's packet names the increment and its fix story |
| RR4 | A story writes a module it did not name, and clashes with a story in flight | The plan review (a blocking finding); the delivery's conflict path; the increment's measure |
| RR5 | Cost: each increment is a whole perimeter, and there are more increments than waves; the plan's estimate is a floor | One measure at a time; `limits.measure_after`; the status reports what was spent |
| RR6 | The gate slots saturate and more stories in flight add nothing | `limits.parallel_gates` is the number to raise; `limits.stories_in_flight` stops the pile |
| RR7 | A second worktree and its build output, per repository | One a repository, removed and made again by the tool like the first; the first measure in it builds cold |
| RR8 | The platform is other than read: the cap with children, several runs in a session, the launch id | The probes of [[doc:platform]], each with its fallback; several sessions serve where one cannot |
| RR9 | A dead batch in a live session holds its stories | `suspect` in the status with the line to type; the session's end; the skill's release only when the status marks the run `suspect` and the Workflow tool reported that launch's end in the conversation as it stands. No story is taken from a run that may be live, and the skill never releases on its memory |
| RR10 | Two lock modes: a reader that still means "the one run" lets an exclusive run start beside batches, or the reverse | One rule judges every take, on every entry of the scope; a test for each pair of classes |
| RR11 | Team: a sync at every story's end contends for `sync.lock` with the surveys' takes | Each is partial and short; a busy lock is `pending` and the clerk asks again |
| RR12 | A merge without its record keeps the measure `pending`, in one clone and on a team | The answer names the story and its holder. The story is at the merge, so the next batch takes it in every state and at the bound, and its delivery writes the record; on a team the holding clone does the same at its next `deliver` survey. Nothing is measured with a story hidden. What can still hold it is named: a person's open decision on the story, a live run that holds it, a clone that is not running, a host that cannot be asked |
| RR13 | A cycle 1.0 planned gains nothing until it is planned again | One plan run |
| RR14 | An edit of a plan member's order keys stops admissions until the plan is scheduled again; a tool that wrote one of those keys during a build would trip it | The keys are the ones the frontier reads and no other; that is meant |
| RR15 | A rename misses a place keyed by a name, and a wall stops applying | The places are listed, the closed list of the verdict schema among them; the roster, the gate-name count, the when-step lint, the scopes table's test and the four searches each fail on a miss |
| RR16 | A person reads the view's waves as a rule | The words "a view" wherever a wave is printed; the status shows what actually holds a story |
| RR17 | `vsdd status` grows slower: the frontier is computed on each call, and the waiting status calls it every two seconds | Records alone: no git, no subprocess, no host; linear in stories and edges. The unit that builds it measures a plan of 200 stories against the briefing's ceiling of 2,000 ms and states the figure |
| RR18 | A low-priority story waits long when capacity is always full of higher ones | Named in the status; priority only orders |
| RR19 | Places the design named from its maps and did not read | Each is read whole by whoever builds the part ([[packaging:build-plan]], "Release 1.1") |
| RR20 | The lead's wait is a call the platform must allow: a main session in a 100-second command while its runs are live | A probe ([[doc:platform]]); a shorter wait changes nothing but the number of calls |
| RR21 | More conflicts at delivery: stories cut from the covered head meet everything that landed since | The delivery's conflict path, unchanged; it is what the later stories of a wave meet in 1.0. `limits.measure_after` keeps the covered head close to the target |
| RR22 | The unmeasured bound throttles a build whose measures are slow | It is the bound 1.0 has (one wave between two measures). `limits.unmeasured_stories` is a number a person can raise, knowing what it buys |
| RR23 | A host that merges late or cannot be asked holds measures | Named in the answer; the poll window bounds how often it is asked; a merge a measure has found is taken without that wait |
| RR24 | The rule for a story at the merge is wider than the measure needs: a story with a stale intent file, or whose merge decision a person approved, is taken while the increment is red or held, and its merge then lands on that head | It is one of the stories in flight that are let land in every state; it was counted by the bound throughout; it starts no new work. A stale intent is dropped by the story's first delivery, after which the story is an ordinary one |
```

### 5.8 Shipped files the pages point at (not pages of `S/`; D 4.15)

The methods, the agent files, the skills and the user pages are shipped files under `P/` and
`R/next/docs`; `S/` names them in `tables/methods.toml` and `packaging/documentation.md` and does not
hold their text. What each says in 1.1 is fixed by D 4.15 and repeated here so that nothing a person
or an agent reads is left to the build:

| File | The sentence in 1.1 |
|---|---|
| `methods/decompose.md` steps 2 and 3, `methods/story.md` step 1 | "The readiness chores are delivered before every other story: the tool holds that order, and no story declares a dependency on one." "Name in `modules` every module the story writes. Declare `depends_on` where a story needs what another delivers; two stories are ordered by a dependency path and by nothing else." The clause "unless their dependencies already place them in different waves" leaves. "The tool computes the waves" stays: they are a view. |
| `methods/review-stories.md` Inputs, steps 3 and 5 | Counted story by story, not wave by wave: one `coverage` entry a story, its `item` the story's id, its `note` the stories it is not ordered against that write a module it names or a file it will write, or the key of the finding. Blocking: a story that writes a module it does not name; a criterion that needs what a story it does not depend on is to deliver. The waves are given as a view. |
| `methods/review-wave.md` | Renamed `review-increment.md`: "the stories of the increment"; "a reviewer that reviewed the round before reads what landed since that round; a reviewer that did not (the first round of a run, or a lens that has just become due) reads the whole span; a late member's merge commit is named". |
| `methods/review-story-diff.md` line 14, `holdout-eval.md` lines 4 and 11, `security-review.md` line 4, `ui-review.md` lines 4 and 12, `holdout-scenarios.md` line 4 | "of an `increment` gate"; "hands the rest to the increment"; "when the plan gate names a wave of the view with no hidden scenario". |
| `agents/story-writer.md` line 19, `agents/holdout-evaluator.md` line 3 | "You write `depends_on`, `priority` and `modules`, never a wave plan"; "the holdout rounds of an increment gate and a verify". |
| `skills/retro/SKILL.md` | The scope is `last run`, `increment <N>` or `release`. |
| `skills/drive/SKILL.md` | The loop of part 4.17. |
| `docs/concepts.md` "Stories and waves" (the heading is held by a lint and stays), `architecture.md`, `running-the-pipeline.md`, `README.md` | A story starts when what it depends on is delivered; waves are the plan's view; the checks run on the integration head after each batch of landings. `/vsdd-factory:wave` is described as retired; `/vsdd-factory:deliver` and `/vsdd-factory:increment` take its place. The reference pages regenerate. |

## 6. The tables

`tables/preconditions.toml` is part 4.2, `tables/routes.toml` part 4.3, `tables/work-claim-scopes.toml`
part 4.10, `tables/identifiers.toml` part 5.1, `tables/step-methods.toml` and `tables/methods.toml`
part 5.3.

### 6.1 `tables/limits.toml` (D 4.14, 10.1) `[OD-11]`

GOES (lines 22 to 27):

```
[[limit]]
name = "stories_per_run"
key = "limits.stories_per_wave_run"
limit = "Stories per wave run"
enforced_by = "Script"
at_the_limit = "partial"
```

STANDS:

```
[[limit]]
name = "stories_per_run"
limit = "Stories one run starts"
enforced_by = "Tool, then script: the survey answers it — for a `deliver` run the number of stories it took; for an `increment` run the number of fix stories it answers, as many as fit limits.batch_agents by width; for every exclusive frame (`verify`, `feature`, `maintain`, `multi`) limits.stories_per_wave_run, as in 1.0"
at_the_limit = "partial"

[[limit]]
key = "limits.stories_per_wave_run"
limit = "Stories in one wave of the plan's view; and, as in 1.0, the stories an exclusive parent run starts at once"
enforced_by = "Tool"
at_the_limit = "The view opens another wave, and no story is held back by it; an exclusive run starts no more at once (partial)"

[[limit]]
key = "limits.batch_agents"
limit = "The width of a batch: agents at once, children included"
enforced_by = "Tool: the batch the deliver survey takes"
at_the_limit = "The batch takes no more; the stories left are for the next batch"

[[limit]]
key = "limits.stories_in_flight"
limit = "Stories a clone holds in flight, over all its runs"
enforced_by = "Tool: the take of a batch's stories, under the lock table's file lock; the route reads the same count"
at_the_limit = "No batch takes more; next is wait. A fix story of an increment and a story at the merge are never refused by it"

[[limit]]
key = "limits.batch_runs"
limit = "deliver runs live at once in a clone"
enforced_by = "Tool: the opening of a deliver run, under the lock table's file lock; the route counts live runs and pending launches"
at_the_limit = "No further batch starts; next is wait"

[[limit]]
key = "limits.unmeasured_stories"
limit = "Stories delivered and not yet covered by a closed increment, plus stories in flight and stories at the merge, on one target, each counted once; the open increment's own fix stories apart"
enforced_by = "Tool: the frontier, and again the take under the lock table's file lock, where the count is read whole, in every integration state"
at_the_limit = "No story that would be added to the count is admitted until an increment has closed. A fix story of the open increment is not counted; a story at the merge and a story the asking run holds are counted already and are not held"

[[limit]]
key = "limits.measure_after"
limit = "Landings after which an increment is cut while stories are still in flight"
enforced_by = "Tool: the route and the increment survey"
at_the_limit = "The measure is due"
```

GOES (line 47): `limit = "Review rounds: wave, verify"` → STANDS: `limit = "Review rounds: increment, verify"`.

The five new keys carry no `name`: the script reads none of them. The tool does the arithmetic and
the survey hands the script `stories_per_run` alone, so the prelude's list of limit names does not
change and no run fails on an unknown key. `[SQ-6]`, `[SQ-30]`. `[SQ-7]` is settled by the design's
4.14 (revision 1): the exclusive frames keep `limits.stories_per_wave_run` (24) for what they start
at once, exactly as 1.0's `prelude_limits` hands it out, so the book's rows for `verify`, `feature`,
`maintain` and `multi` stand; only `deliver` and `increment` are sized by the units the survey
answers. In a single project `limits.unmeasured_stories` (24) is reached before
`limits.stories_in_flight` (32).

Two keys that are times and not limits are added to `tables/config-keys.toml` (part 6.2):
`state.launch_pending_seconds` (integer, 10 to 600, default 120: how long a launch with no run yet
counts as a batch about to begin) and `delivery.queue_poll_minutes` (integer, 1 to 60, default 5:
how long after a `queued` answer a story is `merging` before a batch asks the host again).

### 6.2 `tables/config-keys.toml` and `schemas/config.schema.json` (D 4.14)

GOES (lines 339 to 343):

```
[[config_key]]
key = "limits.stories_per_wave_run"
type = "integer"
default = "24"
owner = "pipeline"
```

STANDS:

```
[[config_key]]
key = "limits.stories_per_wave_run"
type = "integer (at least 1)"
default = "24"
owner = "pipeline"
meaning = "The size of a wave of the plan's view, and, as in 1.0, the stories an exclusive parent run (`verify`, `feature`, `maintain`, `multi`) starts at once. It sizes no batch and holds no story back."

[[config_key]]
key = "limits.batch_agents"
type = "integer (1 to 16)"
default = "16"
owner = "pipeline"
meaning = "The widest a batch may be, in agents running at once, children included. The platform runs at most sixteen agents of one run at a time."

[[config_key]]
key = "limits.stories_in_flight"
type = "integer (at least 1)"
default = "32"
owner = "pipeline"
meaning = "The most stories a clone holds in flight, over all its runs."

[[config_key]]
key = "limits.batch_runs"
type = "integer (at least 1)"
default = "8"
owner = "pipeline"
meaning = "The most deliver runs live at once in a clone."

[[config_key]]
key = "limits.unmeasured_stories"
type = "integer (at least 1)"
default = "24"
owner = "pipeline"
meaning = "The most stories that may be delivered and not yet covered by a closed increment, in flight, or at the merge, on one target at one time, each counted once; the open increment's own fix stories are not counted. It holds in every integration state, and it never holds a story that is in the count already."

[[config_key]]
key = "limits.measure_after"
type = "integer (at least 1, at most limits.unmeasured_stories)"
default = "4"
owner = "pipeline"
meaning = "The landings after which a new increment is cut while stories are still in flight."
```

| Line | GOES | STANDS |
|---|---|---|
| 162 | "The clone-fidelity harness the wave gate's fidelity check and the maintain sweep run," | "The clone-fidelity harness the increment gate's fidelity check and the maintain sweep run," |
| 168 | "The fuzz target the wave gate runs." | "The fuzz target the increment gate runs." |
| 323 | "Review rounds at the wave and release perimeters." | "Review rounds at the increment and release perimeters." |
| 369 | "Jobs that run at once." | "Jobs that run at once. Under rolling delivery this is the number that bounds a clone's throughput: every story's red gate, green gate and delivery, and every increment's suite, hold a slot." |
| 475 to 479 | `key = "evidence.wave_demo"` … "A demo at the wave gate." | the key keeps its name `[SQ-19]`; "A demo at the increment gate." |

`schemas/config.schema.json`, line 69: `"stories_per_wave_run": {"type": "integer", "minimum": 1},`
stays, and beside it stand:

```json
"batch_agents": {"type": "integer", "minimum": 1, "maximum": 16},
"stories_in_flight": {"type": "integer", "minimum": 1},
"batch_runs": {"type": "integer", "minimum": 1},
"unmeasured_stories": {"type": "integer", "minimum": 1},
"measure_after": {"type": "integer", "minimum": 1},
```

A schema cannot say "at most another key": the loader refuses it, as a configuration fault
(`config.invalid`), with "limits.measure_after is <n>: it must be at most limits.unmeasured_stories
(<m>)"; a `batch_agents` out of its range is refused by the schema, in the loader's own words for a
value out of range `[SQ-26]`. `config/limits.md` is a pointer and does not change; its registry
summary does (part 10.3).

### 6.3 `tables/event-types.toml` (D 4.6, 4.13, 8.4)

ADDED, after the `lock.released` row (line 22):

```
"lock.taken_over" = "a lock entry of a stale run was taken over and that run ended (extra: scope, run, session, seen, by)"
```

The `lock.released` row gains "or by `vsdd lock release --run`" in its text. The events
`step.recorded` and `workflow.launched` carry the workflow names `deliver` and `increment` where
they carried `wave`.

### 6.4 The decisions of an increment (D 3.4, 3.5, 7.7)

`tables/decision-kinds.toml` was not read past one line. What 1.1 needs of it, to be laid into its
rows in their own form: the unit kinds `finding`, `blocked` and `spec-gap` take an increment as
their subject (`finding.I-004@<cycle>`, at a hub `finding.I-004.<repo>@<cycle>`) where they took a
wave; `blocked.<story>` gains the reason `dependency_descoped`, whose packet reads: "<id> depends on
<dep>, which was descoped by <decision>. Reject this decision: <id> is descoped too, and what
depends on it stalls in turn. Or have the plan amended (/vsdd-factory:plan): the dependency is
removed or replaced and <id> is ready when what is left is delivered." The packet of a story's
`blocked` decision with the reason `stuck`, where the story's base lies after the covered head of a
red increment, names that increment and its fix story `[OD-9]`.

### 6.5 `tables/team-delivery-more-checks.toml` (D 6.3, 6.5)

GOES (line 2): "# The never rules of the delivery and worktree libraries, and the wave's held-story
check, of" → STANDS: "# The never rules of the delivery and worktree libraries, and the checks of
rolling on a team, of".

GOES (lines 32 to 45): the row `[T-WAVE]`, whole:

```
[T-WAVE]
form = "A step of the `wave` survey, and a refusal of `vsdd gate wave`"
runs = "In every `wave` run while team use is on"
reads = "The wave's stories; their claims and closures after the opening sync; the limits the survey returns"
refuses = """
The survey returns as units the wave's stories that are free or that this clone holds, lists the rest
in `elsewhere`, and claims the free ones in the batch the run's first call of `runStories()` will
start, which [[table:work-claim-scopes]] defines; it claims no story the run will not start.
`vsdd gate wave` puts a story that another clone holds and has not delivered in `pending` with its
holder, never moves it with `--settle`, and does not measure while one is pending. A run with nothing
left but stories held elsewhere checkpoints and returns `partial`; its `next` is of kind `human` and
names each story with its holder. The wave's gate is run by whichever clone holds the `cycle` claim
when every story of the wave is delivered, descoped or moved."""
unmeasured = "When the holder of a pending story will finish. Nothing waits inside a run; the next `wave` run looks again. And agents that a script other than `wave` spends between its survey and its first batch: they can lower the fit, and a story claimed and not started then stays claimed until that run's checkpoint removes it (T-RELEASE)"
```

STANDS:

```
[T-ROLL]
form = "A part of `vsdd survey deliver`, `vsdd survey increment`, `vsdd gate increment` and the rolling runs' checkpoints"
runs = "In every `deliver` and `increment` run while team use is on"
reads = "The claims in the mount after the opening sync; the lock table; the frontier"
refuses = """
Nothing by a claim code: a lost race is an answer. A batch claims exactly the stories it will start,
after it holds their lock entries, in one take; it claims none it will not start. A story another
clone holds is listed in `elsewhere` with its holder, its lock entry is given back, and it is never
admitted. A story that names a module which a story another clone claimed first also names is given
back when it is not begun (the claim removed in the next push); a begun one keeps its claim. A
`take` that finds `sync.lock` busy is the survey's `pending` answer with the retry line, not a
fault. The branches the survey fetches and brings in (T-BRANCH's survey row) are those of the run's
own units and of no other run's stories; the checkpoint's held row reads the run's own stories. The
measure is asked by the clone that holds the `cycle` claim; an `increment` survey that finds the
claim held by another clone answers `ok: true`, `state: "elsewhere"` with the holder, no unit, and
keeps no run. A recorded round is pushed when it is recorded, by a partial sync of the increment's
closure; a failed push is `not_pushed` and is tried again at the next round and the checkpoint. A
clone admits on another clone's tracked round and does not measure again. With nothing left here
but stories in flight in other clones, `next` is of kind `human` and names each story with its
holder."""
unmeasured = "A hub (team use is refused there). When the holder of a story will finish. Nothing waits inside a run; the next run looks again. The seconds between a round's record and its push, in which another clone can still admit a dependent. The unmeasured count across clones is as of each clone's opening sync, so two clones admitting at one moment can pass the bound by one batch"

[T-CUT]
form = "The team case of R-RECORD: a step of `vsdd survey increment` after its opening sync, and a part of `vsdd gate increment`. It is no row of `increment_due`: the route and `vsdd status` never ask git or the host for it"
runs = "At the cut and in every round, while team use is on"
reads = "The fetched span of the open increment, or the commits since the covered head: their `Factory-Story` trailers; the claims; the story closures"
refuses = """
A measure while the span holds the merge of a story another clone holds whose
`delivery.merged_sha` has not arrived here. In that window this clone would read the merge as a hand
commit and would not count the story's needs. The survey answers exit 0, `state: "pending"`, after
its cut: `a merge without its record: <id> was merged at the host by <holder> and its record
has not arrived; the measure waits for that clone's next sync`. The gate answers `ok: true`,
`passed: false`, the stories in `pending`, each holder in `metrics.elsewhere`, `a merge without its
record: <ids>`, starts no job and writes no evidence and no round. Both store the stories in the
increment's `unrecorded` and push the closure at that write, as a round is pushed. The run waits
and asks again ([[workflow:increment]]). Where the holding clone has not recorded the merge
either, it adopts it at its next `deliver` survey, in every integration state and at the bound:
the story is at the merge there by its own records (a `queued` answer, its merge decision, an
intent file) or, where those say nothing, by the `unrecorded` list its opening sync brought
(R-MERGE)."""
unmeasured = "A merge made outside the tool that carries no trailer and belongs to no story at the merge: it is a hand commit, as in 1.0 (T-NOTICE). When the other clone will sync, or run a batch: a clone that is not running holds the measure, and the answer names it"
```

`[SQ-9]`, `[SQ-10]`. The recognition is no longer left open: a merge the tool or the host made for
it carries the story's trailer, which is read from the fetched commits; the host is asked only for a
story at the merge, by the delivery's own query (R-RECORD, part 6.7). That query is named by the
design as revised (D 3.1): the pull requests of the story's branch against the target,
`host.find`, made through `host.plain_run`, the runner for a caller outside a job; a pull request
in state `merged` whose merge commit is the round's head or an ancestor of it names the story.
The design read those functions for its second revision; this writer did not read the code.

### 6.6 What a hook rule or a wall keys by name (D 4.5, appendix B)

`tables/walls.toml`, `tables/callers.toml` beyond its head, `tables/roster.toml`,
`rules/gate-guard.md` and `rules/write-scopes.md` were not read for their rows. The rule the rows
keep, to be laid in when they are read: every row keyed by the gate `wave` is keyed by `increment`;
every row keyed by the workflow `wave` is keyed by `deliver` where it concerns child stories and by
`increment` where it concerns the gate, its reviewers and its evaluators; `vsdd survey deliver`,
`vsdd survey increment`, `vsdd story checkpoint`, `vsdd checkpoint deliver`, `vsdd checkpoint
increment` and `vsdd gate increment` are a clerk's; `vsdd frontier` is in the read group every
caller holds; `vsdd lock release --run` is in the main session's row beside `vsdd lock release`;
`.worktrees/_increment` is judged as `.worktrees/_integration` is by every rule that judges a call
by its place. `HUMAN_ONLY` and `GOVERNED` (`tables/callers.toml`, lines 17 and 18) do not change. A
row that is missed is a wall that stops applying: the roster, the gate-name count, the when-step
lint and the scopes table's test each fail on a miss, and none of them is relaxed.

**The pages and tables keyed by the gate's name outside those lists (D 4.17).** The design's first
draft said "a place not named here does not change"; its revision lists every place, and two of
them are walls that would stop applying in silence:

| Page or table | GOES | STANDS |
|---|---|---|
| `tables/flag-story-checks.toml`, the rows F-REGISTERED, F-USED and F-DEFINITION (the forms that run on the whole tree) | `form` names the jobs "wave, release and sweep" | `form` names the jobs "increment, release and sweep". The check `flags` of `vsdd gate increment` runs these rows; left under the old name they would not run at the integration measure and nothing would say so |
| `topics/flag-lifecycle.md`, where a flag's lifecycle reads the gate (not read whole) | "the wave gate" | "the increment gate" |
| `tables/perimeters.toml` or the page that states the reach of each perimeter (`topics/convergence.md`; not read) | the row `wave`: reach `unit`, `integration` | the row `increment`, the same reach |
| `records/evidence.md` | `gate`: … `wave` … | `gate` gains `increment`; `wave` stays readable in a record 1.0 wrote |
| `topics/hand-commits.md` or the page that states it (not read): "a gate's noted refusal becomes the run's `blocked` decision for `wave` and `verify`" | `wave` and `verify` | `increment` and `verify`. Left alone, an increment whose history was refused would end with no decision for a person |
| `schemas/verdict.schema.json`, the `perimeter` enum (line 6 of the shipped file) | `["spec", "plan", "story", "wave", "release"]` | `["spec", "plan", "story", "wave", "increment", "release"]`: `increment` is added and `wave` stays readable for a verdict a continued 1.0 cycle stored. This is a value of a closed list, not a field, so "every schema is open to a new field" (part 7) does not cover it. Left alone, the verdict of every increment would fail the validation the conformance tests and the store make |

The build runs four searches again on the tree as it then stands and fails on a hit that is
neither changed nor on a list of places that keep the word on purpose (the view, a legacy plan's
reader, the stub, the configuration keys `limits.stories_per_wave_run` and `evidence.wave_demo`):
the string literal `wave` in the shipped Python; the word `wave` in every shipped schema, table
and policy file; every reader of the plan's `waves`; and every reader of the lock table
(R-UPGRADE's unit holds the lint).

### 6.7 `tables/rolling-checks.toml` (new, whole) `[SQ-23]`

```
# sources: decisions.md#D43
# The checks of rolling delivery (release 1.1): when a story may start, who holds it, and how what
# landed is measured. Each row is a rule the tool holds in code, with the test layer that holds the
# rule. The explanation is [[topic:rolling-delivery]]; the team rows are T-ROLL and T-CUT in
# [[table:team-delivery-more-checks]]. `refuses` gives the code and the words; a refusal writes
# nothing. Twenty-seven rows.

[R-READY]
form = "A check inside the admission, and the rows `story_admitted` and `story_takeable` of the surveys"
runs = "At every admission, on every path: a batch, a standalone story, a fast route's `vsdd gate plan --story`, a fix round"
reads = "The story files' `depends_on`; the readiness chores of the cycle; the closures' `delivery.merged_sha`; the increments' rounds (covered); the story's decisions and requests; the integration state: records alone"
refuses = "`not_ready`, with the frontier's words for the state: `<id> waits on <dep> (<state>) and <dep> (<state>).`; a story of a batch that is not ready is listed as a unit that does not start, never admitted"
unmeasured = "An order a story needs and no `depends_on` declares: the plan review's finding"

[R-ASKER]
form = "A parameter of the frontier's one function and of `increments.due`, passed by every caller that acts for a run"
runs = "At the admission (the run), and at the preconditions of a rolling survey (the caller's launch): `story_takeable`, `story_admitted`, `increment_due`"
reads = "The lock entries; the run records' `launch`"
refuses = "Reading the asking run's own hold as somebody else's. In the frontier: a story the asker holds is not `in_flight`, so the rows after it are judged and the story is still refused when it is blocked, merging, held by a request, unplanned, stalled, waiting, or held because the increment is `held` or `red`; it is not refused by the bound (it is in the unmeasured count already, put there by the take) and not by the module rule (the take decided it). So a take that filled the count to exactly the limit admits every story it took, and a clerk's second call at the bound gets the same stories back. In `increments.due`: the asker's own `increment` run, and a fix story it holds, do not make the measure not due, so the survey of an open increment that answered `pending` is not refused when the same clerk asks again"
unmeasured = "Nothing"

[R-CHORE]
form = "A source of predecessors"
runs = "At every reading of the frontier"
reads = "The readiness chores' closures; the increments' rounds"
refuses = "A story that is no readiness chore while a `repo-setup` or `toolchain` chore of the cycle is neither covered nor descoped: `<id> waits: the readiness chore <dep> is delivered and is being measured (<I>).` A descoped chore stalls nothing and opens no decision"
unmeasured = "Nothing"

[R-BASE]
form = "A check inside the admission"
runs = "Whenever a branch is cut, or cut again for a story that is not begun and whose worktree is clean"
reads = "The covered head; the recorded merge of every predecessor of the story's own repository; for a fix story the target head"
refuses = "`not_ready`: `the target branch does not yet hold the merge of <id>`. Under a red increment a story with a predecessor delivered and not covered: `<id> depends on <dep>, which landed after <sha12>, and <I> is red`. Cutting from a head that holds unmeasured work a story does not depend on: the base is the covered head, or the merge of its last predecessor"
unmeasured = "A predecessor in another member of a hub: its merge is in no history of this repository; it is met by its delivery alone"

[R-HOLD]
form = "The take of a story's lock entry, and a check of the admission, every gate and the delivery"
runs = "In every rolling run"
reads = "`.factory/local/lock.json` under `lock.flock`"
refuses = "A story a live run holds is skipped and named: `<id> is held by run <run> (session <8 hex>…, last call <hh:mm>, stale at <hh:mm>).` A run that does not hold the story: `not_holder`, `run <run> does not hold story <id>; run the survey again`"
unmeasured = "Another clone: the claim's (T-ROLL)"

[R-TAKEOVER]
form = "A rule of the lock library, in each function that takes a scope: `run_begin`, the hub's join, the take of stories"
runs = "When a run asks for a scope whose holder is stale"
reads = "Every entry on the scope: its `seen`, its run's record, and `state.lock_stale_minutes`"
refuses = "Taking a live holder over; taking a scope over while another entry on it is live. A stale one is ended first, every other entry of its run removed from the table the taker writes once, `ended_by: \"taken_over\"` stored and `lock.taken_over` logged: `took <id> over from run <run>: no call since <hh:mm>.`"
unmeasured = "A run that died inside a session that lives on: its `seen` stays fresh; it is `suspect` and a person releases it by `--run`, or the drive skill when the Workflow tool reported that launch's end in the conversation"

[R-MODES]
form = "A rule of the lock library, in `run_begin` and in the hub-level run's join of every member's branch scope"
runs = "At every take of a branch scope"
reads = "Every entry on the scope, each with its `mode` and liveness; never only the first"
refuses = "An exclusive run while any live entry stands; a rolling run while a live exclusive entry stands: 1.0's words, `the lock is held by a live run: workflow …, subject …, run …, session …, seen … (stale at …)`. A second `increment` run on a target: `increment <I> is being measured by run <run> (stale at <time>)`. A `deliver` run beyond `limits.batch_runs`: `batch_runs`, `the limit of <n> batches is reached`, no run opened"
unmeasured = "Nothing"

[R-LAUNCH]
form = "A rule of the lock library"
runs = "At a rolling run's survey"
reads = "The caller marker's launch; the run records' `launch`"
refuses = "Reading a second survey as the first run interrupted: a `deliver` survey from another launch opens a new run and ends none. Reading a retry as a second survey: a survey from the same launch gets its run back with the stories it holds, whatever the run recorded since, and takes no more; its preconditions are judged with the launch as the asker (R-ASKER), at the bound and with an increment open as anywhere. A `story` or `increment` survey from another launch of the same session with the same subject ends the first run and opens a new one"
unmeasured = "A caller whose marker carries no launch (a probe decides whether one exists): then a session holds one `deliver` run at a time under 1.0's same-session rule, and more batches need more sessions"

[R-BATCH]
form = "A step of `vsdd survey deliver`"
runs = "After the run is begun"
reads = "The frontier; the lock table under `lock.flock`; `limits.batch_agents`, `limits.stories_in_flight`, `limits.batch_runs`, `limits.unmeasured_stories`; the run's agent budget"
refuses = "A batch wider than `limits.batch_agents`; a story beyond `limits.stories_in_flight` or beyond the unmeasured bound, judged again under the file lock (`no_room`). With nothing to take the survey's row is unmet and no run opens: `nothing can be taken now: …`; a run that took nothing after its take is ended by the survey (`nothing_taken`) and keeps no live run; its launch is an empty launch (R-DRIVER). The stories at the merge are taken first"
unmeasured = "The platform's cap on a machine with few cores: calls beyond it queue and all complete"

[R-MODULE]
form = "A state of the frontier, a rule of the batch's choice, a rule of the take under the file lock, and the plan gate's row `P-MODULES`"
runs = "When a batch is chosen, when its stories are taken, and at a standalone story's survey"
reads = "The `modules` of the story, of every story chosen earlier for the same batch, and of every live story entry of the lock table"
refuses = "`<id> waits: <other> is in flight and writes the module <module> too.` Two stories that name one module are in no batch together and are never both taken, whichever of two surveys asked first"
unmeasured = "A module a story writes and does not name: the plan review, the delivery's conflict path and the increment's measure catch it. Across clones the rule is asked after the claim and gives back only a story that is not begun. A story at the merge: the rule is not asked of it (R-MERGE); it writes again only if the host refuses its merge"

[R-STALL]
form = "A state of the frontier, the plan gate's finding `P-GRAPH:descoped`, and a decision the tool opens"
runs = "At every reading of the frontier; the decision at the next `deliver` survey"
reads = "The declared predecessors' closures"
refuses = "Reading a descoped declared dependency as met: `<id> depends on <dep>, which was descoped by <decision>: amend the plan (/vsdd-factory:plan) or reject blocked.<id>.`"
unmeasured = "Nothing"

[R-END]
form = "The command `vsdd story checkpoint`, and the upkeep of `vsdd survey deliver`"
runs = "When a story's child returns in a batch; at the next rolling survey for a story delivered in a run that never reached its checkpoint"
reads = "The run's step records of the story; its evidence; the tool's verdict"
refuses = "`run_ended`, `story_not_in_run`, a busy store"
unmeasured = "A batch killed before a story's own end: the story's decision opens at the next run that takes it"

[R-PROGRESS]
form = "A field of the run record and a rule of the rolling runs' checkpoints"
runs = "At a stored step, at a story's own end, at the survey's upkeep, at a recorded round, at the checkpoint"
reads = "The run record's `progressed`"
refuses = "Answering `progress: false` for a batch whose stories were all assessed at their own ends, or that did upkeep alone. A survey that took nothing keeps no live run and is no idle run; its launch is counted as an empty launch (R-DRIVER)"
unmeasured = "Nothing"

[R-PENDING]
form = "A rule of the route"
runs = "At every walk"
reads = "The launch records of every session of the project; the run records' `launch`; `state.launch_pending_seconds`"
refuses = "Naming `deliver` or `increment` for a target again while a launch of it has not begun its run: `wait`, `a batch launched at <time> has not begun yet`"
unmeasured = "A launch whose survey was refused stays pending until the window ends; a window shorter than the platform's start lets a surplus launch through, which takes nothing and keeps no run; three such in a row are R-DRIVER's stop, which is how a window set too short is seen"

[R-DRIVER]
form = "A row of the route for a session whose driver flag is on, and the driver flag's file"
runs = "At every walk"
reads = "The calling session's flag; its rolling runs' `ended`, `ended_by` and `progressed`; its launch lines"
refuses = "Going on after two runs in a row without progress, counted in the order the runs ended (a run its survey ended `nothing_taken` is not among them): `two runs in a row made no progress: <run>, <run>. /vsdd-factory:drive starts again.` Going on after three launches of `deliver` or `increment` in a row, older than the pending window, that began no work (no run record carries the launch, or the run that does ended `nothing_taken`), with no launch between whose run took a story: `three launches in a row found nothing to take: <launch>, <launch>, <launch>. /vsdd-factory:drive starts again.` So a route that names a workflow whose survey then takes nothing cannot launch without end. One session's `driver off` turning another session's driving off: the flag is one file a session"
unmeasured = "Nothing: the count is read from records and survives a compaction"

[R-SPAN]
form = "A rule of the increment's cut and of `vsdd gate increment`"
runs = "At the cut and in every round"
reads = "The increment closures in id order (a continued cycle's closed wave closures before them); the story closures; git ancestry"
refuses = "A second open increment on a target; a head that does not descend from the increment's base; a span whose history was rewritten or cannot be measured (`history_rewritten`, `history_unmeasured`)"
unmeasured = "Nothing: the spans are contiguous by construction, each starting where the one before converged"

[R-RECORD]
form = "A step of `vsdd survey increment` and a part of `vsdd gate increment`, in every delivery mode, with team use on or off"
runs = "After the round's head is read, before anything is measured"
reads = "The `Factory-Story` trailers of the span's commits; for each story at the merge by its own records (a remembered `queued` answer, an open `merge.<id>` decision, or one approved with no merge recorded since) the delivery's own question to the host (the pull requests of the story's branch, through the runner for a caller outside a job); the story closures (a descoped story is skipped by both tests); the run record's `start` and `limits.gate_minutes`, for the bound of the survey's wait"
refuses = "Measuring while the span holds a story's merge without its record: `a merge without its record: <ids>`, the stories in `pending` with their holders, no job, no evidence, no round. The stories found are stored in the increment's `unrecorded`, replaced when the set changes and emptied when none is left. The merge of a story that is not descoped is never listed as a hand commit. A story recorded after its span closed is a late member of the next increment. Waiting without a bound: the wait ends when `limits.gate_minutes` have passed, at the gate (the script counts from the first such answer) and at the survey (the tool counts from the run's `start`; the survey then answers with its run, no unit and `config.frame.pending` still filled), and the run ends `partial`"
unmeasured = "A merge made outside the tool that carries no trailer and belongs to no story at the merge: a hand commit, as in 1.0. The merge of a descoped story: both tests skip a descoped story, and its merge, should one stand in the span, is a hand commit, as in 1.0"

[R-MERGE]
form = "A rule of the frontier's one function (`frontier.at_the_merge`), of the batch's choice, of the take under the file lock and of the admission"
runs = "At every reading of the frontier, in every integration state"
reads = "The story closure's `delivery.state` (`queued`); its `merge.<id>` decision; the delivery's intent file; the open increment's `unrecorded`: records alone"
refuses = "Holding a story at the merge by anything of the measure: `held_integration` (`held`, `red`, `unmeasured`, `wave_order`), `held_module`, `stalled` and `waiting` are not judged for it, and its recorded base is kept. Giving its place under the bound to another story: it is in the unmeasured count for as long as it is at the merge. Waiting out the poll window for a merge a measure has named. A batch takes the stories at the merge first, and each one's own delivery writes the record. So a measure that answers `pending` for a merge without its record is never left waiting for a batch that the bound or a red increment refuses"
unmeasured = "A story whose `merge.<id>` decision or own decision is open: a person's act comes first, and the measure names the decision. A story a live run still holds: that run's delivery writes the record. A merge that left no record of any kind (a worker killed between the host's merge and the record): it is at the merge, and counted, only from the moment a measure names it. A stale intent file (its commit is not on the target): the story is taken as at the merge once, and its delivery drops the intent and delivers"

[R-TREE]
form = "A rule of `vsdd gate increment`'s worker and of the review steps"
runs = "In every round"
reads = "The round's commit; `.worktrees/_increment`; `increment.lock`"
refuses = "A measurement in a tree that is not the tool's; a review whose `reviewed_sha` is not the gate's `sha`: it measured nothing"
unmeasured = "Nothing"

[R-LENS]
form = "A rule of the increment's review stage"
runs = "At every pass after a passed measurement"
reads = "The needs of every member of the span; per lens, the commit it reviewed last in this run"
refuses = "Giving a lens that did not review the pass before only what landed since that pass: it is given the whole span. Taking a pass's needs from the newcomers alone"
unmeasured = "Nothing"

[R-SCEN]
form = "A rule of the increment gate's sample"
runs = "At every passed round"
reads = "The plan gate's assignment of scenarios to the view's waves; the story files' contracts; the round's members; the covered stories"
refuses = "Evaluating a scenario before every citer the view places with it is delivered or descoped: it is due in the round where the last of them lands. A must-pass scenario is evaluated again in every later increment one of whose members cites one of its contracts"
unmeasured = "What the release gate samples (OD-10)"

[R-RED]
form = "A state of the frontier"
runs = "While an increment is open"
reads = "The open increment's last round, its fix stories and their decisions, its own decisions; the covered stories"
refuses = "While red: a story with a predecessor delivered and not covered. While a decision on the increment is open, or a fix story of it waits on a person: every planned story, `increment <I> waits on <decision>: no planned story is admitted until it is settled.`"
unmeasured = "A story in flight when the state turns red still lands, and so does a story admitted from the covered head while it is red; a story at the merge is taken again and finishes its delivery (R-MERGE); R-BOUND bounds them all"

[R-BOUND]
form = "A state of the frontier, and a rule of the take under the file lock"
runs = "At every admission of a story that would be added to the unmeasured count, in every integration state: not a fix story of the open increment (never counted), not a story at the merge and not a story the asking run holds (both counted already)"
reads = "The unmeasured count, each story once: the stories delivered and not covered; the live story entries that are no fix story (on a team, the other clones' claims as of the opening sync); the stories at the merge. At the take the two parts that are not in the lock table are read under the file lock. `limits.unmeasured_stories`"
refuses = "`<n> stories are landed and not yet measured, at the merge, or in flight: no other story is admitted until an increment has closed.`"
unmeasured = "On a team two clones that admit at one moment can pass the bound by one batch. A merge that left no record of any kind is counted from the moment a measure names it; until then the count is short by that story"

[R-FIX]
form = "A part of `vsdd gate increment` and of `vsdd story new-fix --increment`"
runs = "On a failed round and on a review's blocking findings"
reads = "The findings; the cycle's story files' `source`"
refuses = "Writing a fix story twice: one with the same `source` is admitted again. Reading a fix story's file as a plan member: it is in no `schedule.members` and moves no digest. A measure while a fix story waits on a person: `Increment <I> measured nothing: the fix story <id> waits on <decision>.`"
unmeasured = "Nothing"

[R-VERIFY]
form = "The row `verify_ready`"
runs = "At the `verify` survey and in the route"
reads = "The plan closure; the frontier; the increment closures; the story closures: records alone"
refuses = "`<id> is not delivered`; `increment <I> is open`; `<n> stories landed after the last measure: run /vsdd-factory:increment`"
unmeasured = "Hand commits after the last increment and a `verify` run's own fix stories: the release perimeter's, as in 1.0"

[R-LEGACY]
form = "A source of predecessors and a state of the frontier"
runs = "For a plan closure that holds `waves` and no `schedule`"
reads = "The stored `waves`; the closed wave closures; the increment closures"
refuses = "A story of a later stored wave while an earlier wave's story is undelivered, or delivered and not yet measured: `this plan was scheduled by 1.0 and is built in its wave order; /vsdd-factory:plan schedules it again to roll.`"
unmeasured = "Nothing: no record 1.0 wrote is rewritten, which a test holds by comparing the files' bytes"

[R-UPGRADE]
form = "The row `no_legacy_run` of every rolling survey, the kept form of `vsdd checkpoint wave`, and the key `continues` of an increment's closure"
runs = "In a project 1.0 drove"
reads = "The lock table (an entry whose workflow is `wave`); an open wave closure at the first increment's base"
refuses = "A rolling survey beside a wave run of 1.0: `a wave run of 1.0 is still open (run <id>): it ends through vsdd checkpoint wave --run <id>`. Asking a person a second time, or starting the cap again, for an open wave whose increment continues it"
unmeasured = "Nothing"
```

Every row is tested at the layer that owns it (part 9.7), with one failing and one passing case per
refusal, as 1.0's check tables are.

## 7. The schemas: every new field, with its type

Every schema named here is open in 1.0 (none sets `additionalProperties` on its record), so a record
with a new field is read by 1.0's readers and a record without it by 1.1's (D 4.13). That covers
fields. One schema holds the word as a value of a closed list, the verdict's `perimeter`, and is
changed by name (part 7.8, part 6.6). The spec's
schema files that are pointers to a shipped schema stay pointers; the fields below are what the
shipped schema gains.

### 7.1 `schemas/increment-gate-data.schema.json` (renamed from `wave-gate-data.schema.json`)

GOES: the file `schemas/wave-gate-data.schema.json`, whose two lines read `"$id":
"wave-gate-data.schema.json"` and "Pointer. The schema is delivered built by C1: its single source is
next/plugins/vsdd-factory/schemas/wave-gate-data.schema.json in the repository, …".

STANDS: the same pointer with `increment-gate-data` in the three places. The shipped schema keeps
the 23 required keys on every path: `ok`, `gate` (now the constant `"increment"`), `subject` (the
increment id, at a member `I-NNN.<repo>`), `passed`, `sha`, `evidence`, `diff_patch`, `test_output`,
`worktree` (the increment's tree), `base`, `stories` (the members at this head), `needs`, `pending`,
`holdout_batches`, `holdout`, `findings`, `fix_units`, `flaky`, `failures`, `error`, `metrics`,
`unit`, `changed_files`. What changes:

| Key | Type | Change |
|---|---|---|
| `pending` | `array` of `{story, holder, why}` | `[]` unless a merge stands in the span without its record, in any delivery mode, with team use on or off (R-RECORD; on a team also T-CUT); then each such story, who holds it, and `why`: `trailer`, `host_merged` or `host_unreachable` `[SQ-9]` |
| `metrics.moved` | — | leaves |
| `metrics.in_flight` | `integer`, minimum 0 | new: the stories in flight in this clone at the head read |
| `metrics.elsewhere` | `object`, story id to holder | on the T-CUT path only (a `pending` story another clone holds) |
| `metrics.span` | `object` `{base: string, head: string, landed: integer}` | new: the span the round measured |

The answer shape of `commands/gate-contracts.md` and every page that linked
`[[schema:wave-gate-data]]` link the new name (part 5.3).

### 7.2 `schemas/frontier.schema.json` (new, whole)

The file has this one name in every document: `frontier.schema.json` (the build plan's
`rd-frontier` owns it; an earlier `frontier-data.schema.json` there named the same file).

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "frontier.schema.json",
  "type": "object",
  "description": "The answer of vsdd frontier --json: every story of a cycle that is not delivered and not descoped, with its state. Computed, never stored.",
  "required": ["ok", "cycle", "repo", "integration", "counts", "chain", "stories", "error"],
  "properties": {
    "ok": {"type": "boolean"},
    "cycle": {"type": "string", "description": "Empty when no cycle is open."},
    "repo": {"type": "string", "description": "The member, at a hub; else empty."},
    "integration": {
      "type": "object",
      "required": ["state", "increment", "covered", "landed", "unmeasured"],
      "properties": {
        "state": {"enum": ["clear", "gating", "red", "held"]},
        "increment": {"type": "string", "description": "The open increment's id, else empty."},
        "covered": {"type": "string", "description": "The covered head: the commit at which the last closed increment converged."},
        "landed": {"type": "integer", "minimum": 0, "description": "Stories delivered and not covered by a closed increment."},
        "unmeasured": {"type": "integer", "minimum": 0, "description": "The unmeasured count, each story once: landed, plus the stories in flight that are no fix stories of the open increment, plus the stories at the merge. Bounded by limits.unmeasured_stories."}
      }
    },
    "counts": {
      "type": "object",
      "required": ["ready", "in_flight", "waiting", "blocked", "held", "stalled"],
      "properties": {
        "ready": {"type": "integer", "minimum": 0}, "in_flight": {"type": "integer", "minimum": 0},
        "waiting": {"type": "integer", "minimum": 0}, "blocked": {"type": "integer", "minimum": 0, "description": "blocked and merging together."},
        "held": {"type": "integer", "minimum": 0, "description": "held_request, held_integration and held_module together."},
        "stalled": {"type": "integer", "minimum": 0}
      }
    },
    "chain": {
      "type": "object",
      "required": ["length", "stories"],
      "properties": {"length": {"type": "integer", "minimum": 0}, "stories": {"type": "array", "items": {"type": "string"}}}
    },
    "legacy": {"type": "boolean", "description": "True for a plan 1.0 scheduled: it is built in its wave order."},
    "stories": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "state", "why", "on", "holder", "base", "priority", "wave", "merge"],
        "properties": {
          "id": {"type": "string"},
          "state": {"enum": ["in_flight", "blocked", "merging", "held_request", "unplanned", "stalled", "waiting", "held_integration", "held_module", "ready", "fault"]},
          "why": {"type": "string", "description": "The state's words, as a person reads them."},
          "on": {"type": "array", "items": {"type": "string"}, "description": "What it waits on: story ids, a decision id, a request, an increment id."},
          "holder": {"type": "object", "description": "For in_flight: {run, session, seen, stale_at}, or {clone, label, person} for another clone; else empty."},
          "base": {"type": "string", "description": "For ready: the commit it would be cut from (the covered head, or the merge of its last predecessor; for a fix story the target head; for a story at the merge its recorded base); else empty. The one value of this answer that may ask git; the status object carries none."},
          "merge": {"type": "boolean", "description": "True for a story at the merge: its delivery answered queued, its merge decision is open or approved with no merge recorded, a delivery's intent file stands for it, or the open increment lists it in unrecorded. Such a story is never held_integration, held_module, stalled or waiting."},
          "priority": {"enum": ["P0", "P1", "P2"]},
          "wave": {"type": "string", "description": "The wave of the plan's view, W-NN; empty for a story no plan holds."}
        }
      }
    },
    "stories_more": {"type": "integer", "minimum": 0},
    "error": {"type": "string"}
  }
}
```

### 7.3 `schemas/story-checkpoint-result.schema.json` (new, whole)

Owned by the unit that builds the story's own end (`rd-story-end` in the build plan).

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "story-checkpoint-result.schema.json",
  "type": "object",
  "description": "The answer of vsdd story checkpoint: one story of a live rolling run, settled at its own end.",
  "required": ["ok", "story", "position", "state", "decision", "released", "pushed", "error"],
  "properties": {
    "ok": {"type": "boolean"},
    "story": {"type": "string"},
    "position": {"enum": ["ready", "red", "green", "reviewed", "evidenced", "delivered", "descoped", ""]},
    "state": {"enum": ["open", "closed", ""], "description": "The story closure's state after the call."},
    "decision": {"type": "string", "description": "The decision opened or standing for the story, qualified; else empty."},
    "released": {"type": "boolean", "description": "Whether this call gave the story's lock entry back."},
    "pushed": {"type": "boolean", "description": "Team use: whether the remote took the story's records in this call. False with team use off."},
    "error": {"type": "string"}
  }
}
```

### 7.4 `schemas/lock.schema.json` (D 4.6, 4.13)

ADDED to the entry's `properties`:

```json
"mode": {"enum": ["exclusive", "shared"], "description": "Absent reads exclusive. A rolling run's branch entry is shared; every other entry is exclusive."},
"own": {"type": "string", "description": "ISO timestamp of the last call that was the run's own: it named the run, worked in the worktree of a story whose lock entry the run holds now or in its increment tree, or carried its launch. Read by the status report alone."},
"story": {"type": "string", "description": "On a story's entry: the story's id."},
"width": {"type": "integer", "minimum": 1, "maximum": 2, "description": "On a story's entry: the agents the story runs at once at its widest."},
"modules": {"type": "array", "items": {"type": "string"}, "description": "On a story's entry: the modules the story names. Read by the take, under the file lock, for the module rule."},
"fix": {"type": "boolean", "description": "On a story's entry: true for a fix story of the open increment, which the unmeasured bound does not count."}
```

The description of `scope` gains: "or a story's branch, e.g. acme-api:story/S-2.03, or a target's
measure, e.g. acme-api:develop/increment".

### 7.5 `schemas/run-record.schema.json` (D 2.9, 4.13)

ADDED:

```json
"launch": {"type": "string", "description": "The platform's run id of the Workflow launch that began the run; empty for a run no launch began."},
"progressed": {"type": "boolean", "description": "True once the run changed a record that counts as progress: a step stored for it or a child, a story's own end that changed a closure or opened a decision, upkeep that changed a record, a recorded round, a closed increment. The checkpoint stores its final progress here. Absent reads false. Read by the status report for the driver's count."},
"ended_by": {"type": "string", "description": "clear; taken_over when a takeover of a stale entry ended the run; nothing_taken when a deliver survey ended the run it began because it took no story; absent otherwise."}
```

(`ended_by: "clear"` is written by 1.0; this writer did not read whether 1.0's schema lists the key.)

### 7.6 `schemas/closure-record.schema.json` (D 4.13)

GOES (lines 108 to 110): the property `waves`, described "In the plan's closure record: the map from
wave to story ids that vsdd plan schedule computed."

STANDS: `waves` stays in `properties` with the description "In a plan closure 1.0 wrote: the map
from wave to story ids. Read as order until the plan is scheduled again; never written by 1.1.", and
beside it:

```json
"schedule": {
  "type": "object",
  "description": "In the plan's closure record: the witness that the plan gate passed for this plan and the baseline was measured. Written by vsdd plan schedule on a pass.",
  "required": ["digest", "members", "order", "baseline", "at"],
  "properties": {
    "digest": {"type": "string", "description": "The plan digest the job judged."},
    "members": {"type": "array", "items": {"type": "string"}, "description": "The ids of the plan members the job judged, in natural id order: the cycle's story files that are not dropped and carry no source. Fixed until the plan is scheduled again; a story file written later is no member."},
    "order": {"type": "string", "description": "SHA-256 over the id, status, kind, impl_method, depends_on, priority, repo and modules of the stories members lists, in that order. A story file that is no member does not enter it."},
    "baseline": {
      "type": "object",
      "required": ["head", "suite", "tests", "failed"],
      "properties": {
        "head": {"type": "string"},
        "suite": {"enum": ["none", "no_report", "passing", "failing"]},
        "tests": {"type": "integer", "minimum": 0},
        "failed": {"type": "integer", "minimum": 0}
      }
    },
    "at": {"type": "string", "description": "ISO 8601, UTC."}
  }
}
```

Line 116, "In a story's record, a wave's record and verify.json:" → "In a story's record, an
increment's record and verify.json:". Line 137, "the plan's closure record also holds waves; a wave's
record holds its stories and its gate rounds;" → "the plan's closure record also holds schedule; an
increment's record holds its base, its target branch and its gate rounds, each with the stories it
covered;". An increment's closure has `workflow: "increment"`, `subject: "I-NNN"` (or
`I-NNN.<repo>`), `state`, `stages.gate-r<k>` (`state`, `sha`, `at`, `run`, `round`, `stories`,
`failed`, `needs`, `findings`, `holdout`, `batches`), `delivery.base`, `delivery.branch`, `verdict`,
`flaky`, `closed`: every field is one the wave's closure had. One field is new and optional:
`"continues": {"type": "string", "description": "On the first increment of a cycle 1.0 began, when an open wave closure stands at the same base: that wave's id. Its recorded rounds, waivers, direct and open decision count for this increment."}`.
A second is new and optional, on an open increment:
`"unrecorded": {"type": "array", "items": {"type": "object", "required": ["story", "sha", "by"], "properties": {"story": {"type": "string"}, "sha": {"type": "string", "description": "The merge commit found, or empty when the host could not name it."}, "by": {"enum": ["trailer", "host"]}}}, "description": "The stories whose merge the last ask of the increment survey or the increment gate found in the span without their record. Written by the measuring run when the set changes; empty or absent when none. A story listed is at the merge for the frontier."}`.
A story's closure gains no field.

**`schemas/driver-flag.schema.json`** (D 2.10, 4.6): the fields do not change. The record's page
says where it lives: one file a session, `.factory/local/drivers/<session id>.json`; a
`local/driver.json` 1.0 wrote is read as the flag of the session it names until that session writes
its own.

### 7.7 `schemas/status.schema.json` (D 4.11, 4.13)

| Lines | GOES | STANDS |
|---|---|---|
| 40 to 41 | `"waves"`: "Gate status of each wave: open, gating, passed. A wave is passed when its wave closure is closed, gating while that closure stands open, open with none yet; passed is the only passing value. Up to 60 waves." | `"waves"`: "The plan's view, each wave with a derived state: open, gating, passed. A wave is passed when every story of it is delivered or descoped and every delivered one is covered by a closed increment; gating when every story is delivered or descoped and one is not yet covered; open otherwise; passed is the only passing value. Up to 60 waves." |
| 43 to 44 | `"wave"`: "Counts for the open wave: id, stories, delivered, blocked. A blocked story counts as delivered." | `"wave"`: "Counts for the first wave of the view that is not passed: id, stories, delivered, blocked. A blocked story counts as delivered." |
| 140 | "The open wave's stories with their positions; 30 listed, then a count." | "The stories in flight, then ready, then blocked (each with how many stories wait on it), then waiting, with their positions and states; 30 listed, then a count." |
| 466 | "Wave stories past the 30 listed." | "Stories past the 30 listed." |
| 472 to 473 | `"wave"`: "The wave named by vsdd status --wave W, straight from the plan closure: id, state, and every story of the wave with its position. An empty object when no --wave was named." | `"wave"`: "The wave named by vsdd status --wave W, from the plan's view: id, state, and every story of the wave with its position. An empty object when no --wave was named." |

ADDED:

```json
"increments": {"type": "object", "additionalProperties": {"enum": ["gating", "red", "held", "passed"]}, "description": "In cycle: increment id to state. Up to 60, the newest kept."},
"frontier": {"type": "object", "description": "In cycle: counts by state.", "properties": {"ready": {"type": "integer"}, "in_flight": {"type": "integer"}, "waiting": {"type": "integer"}, "blocked": {"type": "integer"}, "held": {"type": "integer"}, "stalled": {"type": "integer"}}},
"chain": {"type": "integer", "minimum": 0, "description": "In cycle: the length of the longest chain of predecessors among the plan members."},
"runs": {"type": "array", "description": "Every live run, and every pending launch (pending true, run empty); 16 listed.", "items": {"type": "object", "properties": {
  "run": {"type": "string"}, "workflow": {"type": "string"}, "launch": {"type": "string"}, "pending": {"type": "boolean"},
  "stories": {"type": "array", "items": {"type": "string"}}, "started": {"type": "string"}, "session": {"type": "string"},
  "seen": {"type": "string"}, "own": {"type": "string"}, "suspect": {"type": "boolean"}}}},
"runs_more": {"type": "integer", "minimum": 0},
"driver": {"type": "object", "description": "For the calling session: its driver flag and its count of runs without progress.", "properties": {
  "state": {"enum": ["on", "paused", "off"]},
  "idle_runs": {"type": "integer", "minimum": 0, "description": "How many of the session's rolling runs ended last, one after the other, with progressed false, in the order they ended, back to the first that progressed or to the moment the flag was set."},
  "idle": {"type": "array", "items": {"type": "string"}, "description": "Those runs' ids."},
  "empty_launches": {"type": "integer", "minimum": 0, "description": "How many of the session's last launches of deliver or increment, one after the other and older than the pending window, began no work: no run record carries the launch, or the run that does was ended by its survey with nothing_taken. A launch whose run took a story sets it back."},
  "empty": {"type": "array", "items": {"type": "string"}, "description": "Those launches' ids."}}},
"increment": {"type": "object", "description": "The increment named by vsdd status --increment I: id, state, base, head, rounds (round, state, sha, run, stories), members, fix_stories (id, state, decision). An empty object when no --increment was named."}
```

and in `next`, `kind` is `{"enum": ["workflow", "human", "wait", "done"]}`. `[SQ-20]`

### 7.8 The survey answer, the story unit and the evidence record

**The survey answer** (`schemas/survey.schema.json`, not read; D 4.13): `config.frame` is an object
whose keys depend on the frame.

| Frame | Key | Type | Meaning |
|---|---|---|---|
| `deliver` | `repo` | `string` | the member, else empty |
| | `batch` | `array` of story ids | the stories this run took: the units |
| | `took_over` | `array` of `{story, run, session, seen}` | each story taken over from a stale run |
| | `elsewhere` | `array` of `{story, holder}` | team use: stories another clone won first |
| | `held` | `array` of `{story, reason, by}` | each story the take skipped under the file lock, with `held` (a live run holds it), `held_module` or `no_room` |
| | `waiting` | `array` of `{id, state, why}`, at most 16, and `waiting_more: integer` | the first stories of the frontier's order this run did not take |
| `increment` | `increment` | `string` | the increment id the gate is asked for |
| | `repo` | `string` | the member, else empty |
| | `fix_stories` | `array` of `{id, decision}` | each open story a run of this increment admitted, with the decision it waits on or the empty string |
| | `pending` | `array` of `{story, holder, why}` | each story whose merge stands on the target without its record; `[]` when none; with one the answer's `state` is `pending` until `limits.gate_minutes` have passed since the run began; after that the answer is no longer `pending`, carries the run and no unit, and still names them here, and the script ends the run `partial` |

The answer of an `increment` survey that found the `cycle` claim held by another clone: `ok: true`,
`state: "elsewhere"`, `elsewhere: [{scope: "cycle", holder}]`, `units: []`, no `run_id`; exit 0
`[SQ-27]`. `limits.stories_per_run` is an integer of at least 0.

**The verdict** (`schemas/verdict.schema.json`, line 6 of the shipped file): the enum of
`perimeter` is `["spec", "plan", "story", "wave", "release"]` in 1.0. It gains `increment`; `wave`
stays, for a verdict a continued 1.0 cycle stored. A value of a closed list is not a new field:
part 7's opening sentence on open schemas does not cover it, and without the change the verdict of
every increment fails validation (part 6.6).

**The story unit** (`schemas/story-unit.schema.json`): `blocked.kind` gains the value `waiting`: the
story is listed, not admitted, with `open: true` and `decision: ""`. Every parent script already
skips a unit whose `blocked.open` is true.

**The evidence record** (`schemas/evidence-record.schema.json`): line 8, the list of gate names,
reads "red, green, demo, spec, plan, increment, release, ingest, contracts, integration, sweep,
review or route; wave in a record 1.0 wrote". Lines 50, 55, 67, 82 and 87: "Wave records:" reads
"Increment records:" and line 50's description reads "the base of the increment's span: the commit
at which the increment before it converged, else the baseline's head, else the cycle's earliest
story base."

**The story file** (`P/policy/artifacts.toml`, a shipped table, and `artifacts/story.md`):
`modules`, `list[str]?` `[OD-7]`.

## 8. What a person and an agent read

### 8.1 `vsdd status`, the text form (D 4.11, 10.2)

After the briefing's lines, the status prints, for a cycle with a plan:

```
Build: 14 of 40 stories delivered; 9 in flight in 2 batches; 3 ready; 12 waiting; 1 blocked (S-2.03 on finding.S-2.03; 5 stories wait on it).
Measured: I-003 passed at 3f2a91c; I-004 gating (6 stories).
Longest chain: 4 stories. Waves of the plan (a view: a wave holds no story back): W-01 passed, W-02 gating, W-03 open.
Runs:
  r-20261207-1402-7q  deliver    started 14:02 in this session   S-2.03 S-2.04 S-2.05
  r-20261207-1405-k2  deliver    started 14:05 in session 9a3f…  S-3.01
  r-20261207-1410-b3  increment  started 14:10 in this session   I-004
```

and, when they hold, these lines, each the tool's own and each exactly as written:

| When | The line |
|---|---|
| a run looks dead in a live session | "run <id> has made no call of its own since <hh:mm>; if its workflow has ended: vsdd lock release --run <id>" |
| the state is `red` | "increment <I> is red at <sha7>: <the failed check's line> (<n> new failures); fix story <id> filed. Stories that depend on what landed after <sha7> wait; the others are cut from <sha7>." While the fix story runs: "…; fix story <id> is in flight. …" |
| the state is `held` | "increment <I> waits on <decision>: no planned story is admitted until it is settled." For a fix story's decision: "increment <I> waits on <decision>, the decision of its fix story: no planned story is admitted until it is settled." |
| the bound is reached | "<n> stories are landed and not yet measured, at the merge, or in flight: no other story is admitted until an increment has closed." |
| a measure waits for a record | "increment <I> measures nothing yet: the merge of <id> is on <branch> and is not recorded (the next batch takes <id> and its delivery records it)." With a holder, the bracket reads "(run <run> holds <id>)", "(<id> waits on <decision>)" or "(clone <label> holds <id>)". |
| the driver stopped for no progress | "two runs in a row made no progress: <run>, <run>. /vsdd-factory:drive starts again." Or: "three launches in a row found nothing to take: <launch>, <launch>, <launch>. /vsdd-factory:drive starts again." |
| the schedule is stale | "the plan changed since it was scheduled: run /vsdd-factory:plan" |
| the plan is a legacy plan | "this plan was scheduled by 1.0 and is built in its wave order; /vsdd-factory:plan schedules it again to roll." |
| a story is stalled | "<id> depends on <dep>, which was descoped by <decision>: amend the plan (/vsdd-factory:plan) or reject blocked.<id>." |
| team use: stories are held by other clones | "Elsewhere: <id> (<person>, <label>), …" and "I-004 is being measured by <person>'s clone." |

`next` of kind `wait` is rendered "Next: wait: 2 batches and 1 measure are running; 9 stories are in
flight; nothing more can be taken now."

### 8.2 The briefing (`topics/briefing.md`; D 4.11) `[SQ-22]`

GOES (lines 22 to 33, the sample):

```
vsdd-factory: acme-api. Cycle auth-sso (feature).
Build: wave W-02, 3 of 5 stories delivered, 1 blocked. Specification and plan are closed.
Waiting on you (1): finding.S-7.04  Waive or direct: lockout counter race
  Read .factory/cycles/auth-sso/decisions/finding.S-7.04.md, then /vsdd-factory:decide finding.S-7.04 <choice>
Running: wave W-02, started 14:02 in this session. Do not start it again.
The driver is active. When the running workflow returns, start the command in `next` with the Workflow tool and repeat; at a decision for a person run `vsdd driver pause <id>` and stop; at done, or after two runs with no progress, run `vsdd driver off`.
Next: /vsdd-factory:wave
Named spikes open: uv-startup
Note: PR 41 needs the staging secret before it can merge.
Full report: /vsdd-factory:status
```

STANDS:

```
vsdd-factory: acme-api. Cycle auth-sso (feature).
Build: 14 of 40 stories delivered; 9 in flight in 2 batches; 3 ready; 12 waiting; 1 blocked. Specification and plan are closed.
Measured: I-003 passed; I-004 gating.
Waiting on you (1): finding.S-7.04  Waive or direct: lockout counter race
  Read .factory/cycles/auth-sso/decisions/finding.S-7.04.md, then /vsdd-factory:decide finding.S-7.04 <choice>
Running: 2 batches and 1 measure, started in this session. Do not start them again.
The driver is active. Run `vsdd status --json` and start the command in `next` with the Workflow tool; after a start, and at `wait`, run `vsdd status --json --wait 100`; at a decision for a person run `vsdd driver pause <id>` and stop; at any other line for a person, or at done, run `vsdd driver off` and stop. Release no run.
Next: /vsdd-factory:deliver
Named spikes open: uv-startup
Note: PR 41 needs the staging secret before it can merge.
Full report: /vsdd-factory:status
```

The table of lines gains one row and changes two:

| Line | Shown when | Source |
|---|---|---|
| Position ("Build:") | A cycle is open | The cycle's closure records and the frontier's counts |
| Measured | The cycle holds an increment | The increment closures: the last closed one and the open one, each with its state |
| Running | A run is live. It says how many batches and measures run, whether they belong to this session ("started in this session", "1 of them in another session"), and whether the driver is active or paused | `local/lock.json`, the run records, the briefed session's own driver flag (`local/drivers/<session id>.json`; [[record:driver-flag]]) |

GOES ("The driver lines", lines 56 to 61): "With a live run it begins "The driver is active. When
the running workflow returns,"; with none, "Start the command in `next`" — and the rest of the
instruction is the same. When the driver is on: "The driver is active. When the running workflow
returns, start the command in `next` with the Workflow tool and repeat; at a decision for a person
run `vsdd driver pause <id>` and stop; at done, or after two runs with no progress, run `vsdd driver
off`.""

STANDS: "The driver line is the same with or without a live run, because the loop asks the status
each time: "The driver is active. Run `vsdd status --json` and start the command in `next` with the
Workflow tool; after a start, and at `wait`, run `vsdd status --json --wait 100`; at a decision for
a person run `vsdd driver pause <id>` and stop; at any other line for a person, or at done, run
`vsdd driver off` and stop. Release no run."" The line is shown to the session whose own flag is on
([[record:driver-flag]]: one file a session). The stop for runs without progress is one of the
lines for a person: the route answers it from the records.

The limit stays 1,200 characters and 12 lines; lines still drop from the bottom. After a compaction
the "Running" line and `vsdd status` (`runs`, `driver`) say what is running, what was launched and
has not begun, and how many runs made no progress; the skill starts none of it again and releases
none of it. Every source of these lines is a record: the briefing asks no git and no host, and the
unit that builds it measures the time over a plan of 200 stories against the hook's ceiling of
2,000 ms and states the figure `[SQ-22]`.

### 8.3 Every refusal and every answer, in one list

The words are the tool's. "D" marks a text the design gives word for word (D 10.2, 4.10, 8.3); "S"
marks a text this specification words because the design gives the case and its status and not the
words `[SQ-3]`; "1.0" marks a text of 1.0 that is reused unchanged and was not read in the code.

| # | Where it is printed | Exit | The words | From |
|---|---|---|---|---|
| 1 | `/vsdd-factory:wave` (the stub's result, status `blocked`) | — | "wave is retired in 1.1: /vsdd-factory:drive runs the build; /vsdd-factory:deliver starts one batch; /vsdd-factory:increment measures what landed." | D |
| 2 | `vsdd gate wave` | 2 | "gate wave is retired in 1.1: vsdd gate increment --increment <I> --run <id> measures what landed" | S |
| 3 | `vsdd survey wave` | 2 | "survey wave is retired in 1.1: vsdd survey deliver starts a batch; vsdd survey increment measures what landed" | S |
| 4 | `vsdd checkpoint wave`, for any run but one 1.0 began | 2 | "checkpoint wave is retired in 1.1: vsdd checkpoint deliver --run <id> or vsdd checkpoint increment --run <id>". For a run record whose workflow is `wave` the command still settles, flushes and releases (exit 0, the checkpoint answer) | S |
| 5 | `vsdd story new-fix --wave` | 2 | "--wave is retired in 1.1: vsdd story new-fix --increment <I> --round <k> --run <id>" | S |
| 6 | `vsdd gate increment --settle` | 2 | "--settle is retired in 1.1: a story that waits on a person holds only what depends on it" | S |
| 7 | `vsdd survey deliver` or `increment` with `--subject` | 2 | "survey <frame> takes no subject: the tool chooses" | S |
| 8 | `vsdd survey deliver`, row `story_takeable` unmet | 1 | "nothing can be taken now: 9 stories are in flight; 12 wait on stories not yet delivered; I-004 is red and holds 2." | D |
| 9 | the same, at a limit | 1 | the sentence of 8 ending "; the limit of <n> stories in flight is reached." or "; the limit of <n> batches is reached." | S |
| 10 | any rolling survey, row `schedule_stands` unmet | 1 | "the plan changed since it was scheduled: run /vsdd-factory:plan" | D |
| 11 | the same, a plan never scheduled | 1 | "the plan is not scheduled: run /vsdd-factory:plan" | S |
| 12 | `vsdd survey deliver`, a re-measure runs | 0 | `{"ok": true, "state": "pending", "retry": …}`; the same command again, which gives the same run and the same stories back | 1.0 |
| 13 | `vsdd survey deliver`, team use, `sync.lock` busy | 0 | `{"ok": true, "state": "pending", "retry": …}` | S |
| 14 | `vsdd survey deliver`, a story a live run holds (in `config.frame.waiting`, state `in_flight`) | 0 | "S-1.04 is held by run r-20261207-1402-ab (session 3f1c..., last call 14:02, stale at 14:22)." | D |
| 15 | `vsdd survey deliver`, a takeover (in `config.notes`; the event `lock.taken_over`) | 0 | "took S-1.04 over from run r-20261207-1402-ab: no call since 14:02." | D |
| 16 | the admission, `not_ready`, a predecessor open | 0 from a batch's survey (the unit is listed, `blocked.kind: "waiting"`); 1 from `vsdd survey story` | "S-3.02 waits on S-3.01 (in flight in run r-...) and S-2.07 (blocked on finding.S-2.07)." | D |
| 17 | the admission, `not_ready`, the base lacks a merge | as 16 | "the target branch does not yet hold the merge of <id>" | D |
| 18 | the admission, every gate and the delivery, `not_holder` | 1 | "run <id> does not hold story <id>; run the survey again" | S |
| 19 | the frontier, the status: a module held | 0 | "S-4.02 waits: S-4.01 is in flight and writes the module parser too." | D |
| 20 | the frontier, the status, the decision's packet: a stalled story | 0 | "S-4.03 depends on S-3.09, which was descoped by blocked.S-3.09: amend the plan (/vsdd-factory:plan) or reject blocked.S-4.03." | D |
| 21 | the frontier: a story of no scheduled plan | 0 | "the story is in no scheduled plan" | D |
| 22 | the frontier, the status: red, a dependent held | 0 | "S-3.02 depends on S-3.01, which landed after 3f2a91c, and I-004 is red" | D |
| 23 | the status: the state `red` | 0 | "increment I-004 is red at 9c1e0a7: the suite failed (3 new failures); fix story S-0.07 filed. Stories that depend on what landed after 3f2a91c wait; the others are cut from 3f2a91c." | D |
| 24 | the status, the `increment` survey: the state `held` | 0; 1 from the survey | "increment I-004 waits on finding.I-004: no planned story is admitted until it is settled." Or, for a fix story's decision: "increment I-004 waits on finding.S-0.07, the decision of its fix story: no planned story is admitted until it is settled." | D |
| 25 | the status, the frontier: the bound | 0 | "24 stories are landed and not yet measured, at the merge, or in flight: no other story is admitted until an increment has closed." | D |
| 26 | the status, the frontier: a legacy plan | 0 | "this plan was scheduled by 1.0 and is built in its wave order; /vsdd-factory:plan schedules it again to roll." | D |
| 27 | the status: a run that looks dead in a live session | 0 | "run r-20261207-1402-ab has made no call of its own since 14:02; if its workflow has ended: vsdd lock release --run r-20261207-1402-ab" | D |
| 28 | `next`, kind `wait` | 0 | "2 batches and 1 measure are running; 9 stories are in flight; nothing more can be taken now." Or: "a batch launched at 14:02:11 has not begun yet." | D |
| 29 | `vsdd survey increment`, a run of another launch already measures (the same launch gets its own run back, exit 0) | 1 | "increment I-004 is being measured by run <id> (stale at <time>)" | D |
| 30 | `vsdd survey increment`, row `increment_due` unmet | 1 | the sentences of part 4.2 | S |
| 31 | `vsdd survey increment`, team use, the `cycle` claim elsewhere | 0 | `{"ok": true, "state": "elsewhere", …}`; the script's summary "Increment <I> is being measured by <holder>'s clone." | S |
| 32 | `vsdd survey increment`, a thousandth increment | 1 | "the cycle holds 999 increments; split the cycle" | S |
| 33 | `vsdd gate increment` | 0, 1, 2 | the table of part 3.9 | S |
| 34 | `vsdd story checkpoint` | 0, 1, 2 | the table of part 3.10 | 1.0, S |
| 35 | `vsdd frontier` | 0, 1, 2 | the table of part 3.8 | S |
| 36 | `vsdd lock release`, several live runs of the session | 1 | "this session holds <n> live runs; name the one to end:" and, a run a line, "vsdd lock release --run <id>   (<workflow>, started <hh:mm>, <k> stories)" | S |
| 37 | `vsdd lock release --run <id>`, a live run of another session | 1 | `ok: false` with the holder | 1.0 |
| 38 | `vsdd status --increment <I>`, no such increment | 2 | "no increment <I> in cycle <cycle>" | S |
| 39 | `vsdd survey verify`, row `verify_ready` unmet | 1 | "S-3.02 is not delivered", "increment I-005 is open", or "2 stories landed after the last measure: run /vsdd-factory:increment" | D |
| 40 | `/vsdd-factory:increment`, a fix story waits (status `blocked`) | — | "Increment <I> measured nothing: the fix story <id> waits on <decision>." | S (1.0's sentence, the unit renamed) |
| 41 | `/vsdd-factory:increment`, a merge without its record that outlasted `limits.gate_minutes` at the survey or at the gate (status `partial`), in any mode | — | "Increment <I> measured nothing: the merge of <ids> is on <branch> and is not recorded. /vsdd-factory:deliver adopts it." The advice holds in every state: a story at the merge is taken at the bound and while the increment is red or held (R-MERGE) | S |
| 42 | `/vsdd-factory:deliver`, a unit left over (status `partial`) | — | "<d> of <n> stories of the batch delivered; <m> are left for the next batch." | S |
| 43 | the plan gate | 1 | `P-WAVES:stale`: "the stored schedule is stale; run vsdd plan schedule again". `P-GRAPH:descoped`: "<id> depends on <dep>, which is descoped (<decision>): remove or replace the dependency, or descope <id>". `P-MODULES:unknown`: "<id> names the module <name>, which the module map does not hold". `P-MODULES:none`: "<id> is a <kind> story that is not delivered and names no module: add modules to its frontmatter" | 1.0, S |
| 44 | the plan run's summary | — | "The plan is scheduled and reviewed. <N> stories, longest chain <K>, <M> waves in the view, about <A> agents." | D |
| 45 | the plan's review task, its last lines | — | "Waves as scheduled (a view: a wave holds no story back): <wave>: <ids>; …" and "Longest chain: <n> stories" | D |
| 46 | the loader, `limits.measure_after` over its bound | the loader's | "limits.measure_after is <n>: it must be at most limits.unmeasured_stories (<m>)" | S |
| 47 | route, team use, stories held by other clones | 0 | "the stories left are held by other clones: <id> is held by <holder>; …" | S |
| 48 | any rolling survey, row `no_legacy_run` unmet | 1 | "a wave run of 1.0 is still open (run <id>): it ends through vsdd checkpoint wave --run <id>" | D |
| 49 | `vsdd survey deliver`, the limit of batches (`batch_runs`) | 1 | "the limit of <n> batches is reached: <run>, <run>, … are live"; no run opened | S |
| 50 | `vsdd survey deliver`, a run that took nothing | 1 | the sentence of 8, with `story_takeable` unmet and no `run_id`; the run the survey began is ended (`nothing_taken`); its launch is an empty launch (57) | D |
| 51 | `vsdd survey deliver` or `vsdd survey increment` with `--repo` in a project that is no hub | 2 | "--repo names a member of a hub; this project has one repository" | S |
| 52 | the same two surveys at a hub with no `--repo` | 2 | "a hub's <frame> run is one member's: pass --repo <member> (<the members>)" | S |
| 53 | `vsdd checkpoint deliver` given a run of another workflow, or `vsdd checkpoint increment` likewise | 2 | "run <id> is a run of <workflow>: vsdd checkpoint <workflow> --run <id>" | S |
| 54 | `vsdd survey increment`, `vsdd gate increment`: a merge without its record | 0 | "a merge without its record: <id> is on <branch> and is not recorded (<holder>)", the holder being "run <id> holds <id>", "<id> waits on <decision>", "clone <label> holds <id>" or "the next batch takes <id> and its delivery records it"; `state: "pending"`, or `pending` in the gate's answer; the increment's closure lists the story in `unrecorded`; the wait ends after `limits.gate_minutes` (row 41) | D |
| 55 | the frontier, the status: a story the host is merging | 0 | "S-2.04: the host is merging its pull request; the story is asked again at 14:07." | D |
| 56 | the frontier, the status: a story that waits for a chore's measure | 0 | "S-1.02 waits: the readiness chore S-0.01 is delivered and is being measured (I-001)." | D |
| 57 | `next`, the stop for no progress (kind `human`, no decision ids) | 0 | "two runs in a row made no progress: <run>, <run>. /vsdd-factory:drive starts again." Or, for three launches in a row that began no work (no run, or a run its survey ended `nothing_taken`): "three launches in a row found nothing to take: <launch>, <launch>, <launch>. /vsdd-factory:drive starts again." | D |
| 58 | `vsdd status --wait <s>` without `--json`, or `<s>` outside 1 to 540 | 2 | "--wait takes 1 to 540 seconds and needs --json" | S |

Every line that names a command names one that does what the line says and nothing else: `vsdd lock
release --run <id>` releases that run alone, and the bare form never ends a run the person did not
name when more than one is live (D 10.2).

## 9. The proofs 1.1 owes (D 11)

### 9.1 to 9.3 The three proofs of 1.0, played again

All three, because in each the workflow that builds stories is a new one. The greenfield and the four
brownfield scripts name no wave, are played as they stand, and their digests do not move. The pages:
`packaging/proof-greenfield.md` (part 4.18), `packaging/proof-brownfield.md` (part 4.19),
`packaging/proof-team.md` and `proof-team-run.md` (parts 5.5 and 4.12). The checks, with what each
becomes and what its judge reads, are the table of D 11.1; a check that cannot read what it needs
answers not measurable and fails, and every changed check moves its break rows.

### 9.4 The migration test, and the driver's grammar (D 11.4, 11.5)

Laid into `packaging/tests-python.md` and `packaging/sample-project.md`:

- **The migration test** (package RD9). A project made by 1.0's fixtures in the middle of a cycle (a
  plan closure with `waves`, one closed wave closure, one story in flight) is driven by 1.1: no
  record of 1.0 is rewritten (the files' bytes are compared); the cycle is built in its wave order;
  after a plan run it rolls. Four more cases, each on a fixture 1.0's code writes: a wave run live
  at the upgrade (every rolling survey answers `no_legacy_run`; `vsdd checkpoint wave --run <id>`
  settles, flushes and releases it; the surveys then pass); an open wave closure with two recorded
  rounds, a waiver and an open `finding.W-NN` (the first increment stores `continues`, its cap
  counts the two rounds, the waiver applies, the decision is the increment's `held`); the re-plan
  that makes the cycle roll, driven through the plan workflow's own commands on a plan with
  delivered and begun stories (refused while a rolling run is live; no delivered story's file
  changes; `P-MODULES:none` names undelivered members only); a `local/driver.json` 1.0 wrote, read
  as its session's flag. The re-plan and the live wave run are shown by this test and by no real
  play, and the proof pages say so.
- **The driver's grammar** keeps `waves=passed` with its meaning and gains `increments=passed` (the
  status object's `cycle.increments` is not empty and every state is `passed`). Its no-progress
  fingerprint adds `cycle.increments` and `cycle.frontier`, which move when rolling makes progress
  with `next` unchanged. When a snapshot's `next` is `wait`, the driver takes another snapshot
  later, within the script's caps.
- **What the judges read**: the view (`status.cycle.waves`, or the view over the story files) and
  the plan closure's `schedule` as the witness, where they read the stored `waves`; closures of
  workflow `increment` with the same stage shape, where they read closures of workflow `wave`; the
  events `step.recorded` and `workflow.launched` with `deliver` and `increment`; the perimeter row
  `increment`; the member's increments at a hub, where they read a wave's parts.

### 9.5 `packaging/proof-rolling.md` (new, whole; D 11.2)

```
---
kind: packaging
id: proof-rolling
package: RD8
sources: [decisions.md#D43]
---

# The rolling proof (RD8)

Decision D43: the build follows the longest chain of dependencies, not the waves, and nothing 1.0
measures is weaker. The capability is [[topic:rolling-delivery]]. A fourth proof beside
[[packaging:proof-greenfield]], [[packaging:proof-brownfield]] and [[packaging:proof-team]], with a
script, a judge, break rows and a digest tie in their form.

## The project

Scripted so that every claim has something to show, and fixed to the script so that each hold is
seen to act:

- the scaffold chore;
- a chain of three stories, `A1 <- A2 <- A3`;
- five stories with no dependency, `F1` to `F5`; `F1` and `F2` name the same module;
- the planted integration break: `B1` and `B2`, in different modules and not ordered, each adds one
  file to a directory that a suite test counts (the test passes with one more file and fails with
  two more). They edit no common file, so they merge without a conflict; each is green alone, and
  the test fails at the increment and nowhere before it;
- `H1`, a story that writes a path the fixture's configuration protects, so its delivery waits for a
  person's merge decision ([[command:story-deliver]]);
- `D1`, which depends on `B1` and on `H1`;
- `E1`, which depends on nothing, with its own `blocked.E1` decision planted open by the fixture;
- priorities: `A1`, `B1`, `B2`, `H1`, `D1` are `P1`; `F1` to `F5` and `E1` are `P2`;
- the order: `E1` stands last in the frontier's order (priority class, then natural id), which is
  also the order in which the view fills its waves. The fixture gives it the highest story id of
  the plan, after `F5`'s, so within `P2`, the last class, it comes last (`A1` to `H1` are this
  page's names for the fixture's stories; their ids have the form of [[table:identifiers]]). A
  story's priority is `P0`, `P1` or `P2` and no other value;
- `limits.batch_agents = 4`, `limits.stories_in_flight = 8`, `limits.measure_after = 2`,
  `limits.stories_per_wave_run = 2` (so the view has six waves or more while the longest chain is
  four), `state.lock_stale_minutes` at its lowest allowed value.

## What the script plays

Each act at a trigger the driver reads from `vsdd status --json`. The recipe starts from the
fixture, whose plan is ready and scheduled. The answers approve `release` when it opens.
`merge.H1` and `blocked.E1` are answered by act 4's trigger and not at once: a `merge.H1`
approved when it opened would leave act 4 nothing to take.

1. One drive session. The scaffold lands and is measured alone.
2. When the drive session's first survey that takes more than one story is recorded: a second
   session in the same clone types `/vsdd-factory:story <the first story of that batch>` (refused:
   the story is held), then `/vsdd-factory:deliver` (it takes other stories).
3. At the first landing of a story that is no chore, while another story of the same run has
   recorded its `tests` step and is not delivered: the drive session is killed, and a new drive
   session is started.
4. When the status shows an increment `red`: the scripted person takes `merge.H1` and approves
   `blocked.E1`; the script keeps one `vsdd frontier --json` answer taken after `H1`'s merge is
   recorded.
5. If the platform lets a script stop one workflow run while its session lives on
   ([[packaging:platform-probes]]): one batch is stopped so; the script waits for `suspect` in the
   status and types `vsdd lock release --run <id>`.
6. The drive session goes on to the release.

## The checks, each counted

| Check | What it requires | What the judge reads |
|---|---|---|
| `chain_not_waves` | the view has more waves than the longest chain is long; every story's first recorded step follows the merge of each of its predecessors; and at least one story of a later wave of the view took its first step before a story of an earlier wave was delivered | the story files, the view, `step.recorded`, `pr.merged` |
| `started_at_the_merge` | for each link of the chain: when the dependent took its first step, a story that was in flight at the predecessor's merge was still not delivered. A link at whose merge nothing else was in flight is not counted; at least one link is counted | the run records, the closures (`delivery.at`), `step.recorded`, `pr.merged` |
| `two_batches` | two `deliver` runs of one session were live at the same time, each the shipped script, each completed; the second was launched after the first's survey had begun | the run records, `workflow.launched`, `step.recorded` |
| `race_one_holder` | the second session's `story` survey for the held story was refused with the holder's run named, opened no run, and no step of that story is recorded under a run of the second session; the story is in one live run's stories at a time and is delivered once | the kept survey answers, the run records, the step records |
| `kill_and_resume` | the kill came while a story of the killed run was past `tests` and not delivered; after it, the delivered story's dependent started without waiting for the killed run's entries; each story in flight at the kill was taken by a later run only after a `lock.released` or a `lock.taken_over` line for it; its gates were measured again or served at its head; it is delivered once | the event log, the evidence and step records, the target branch |
| `red_and_fix` | the six requirements listed under this table | the increment closure, the story closures (`delivery.base`, `delivery.at`), the kept frontier answer, the fix story's file |
| `module_serial` | `F1` and `F2` were never in flight together, and a kept survey answer lists one of them as `held_module` | the run records, the lock events, the kept survey answers |
| `scenario_after_its_stories` | every scenario's first evaluation is in a round whose `stories`, with the stories covered before it, hold every citer the view placed with it | the increment closures, the story files, the holdout records |
| `every_landing_measured` | every delivered story is listed in a `done` round of exactly one closed increment; the spans are contiguous from the baseline's head; `verify` was launched after the last one closed, and no story landed between | the increment closures, the story closures, `workflow.launched` |
| `dead_batch_released` | when act 5 was played: the stopped run was marked `suspect` before it was released; its stories were taken by a later run only after the release; none has a step recorded under two live runs. Where the platform does not let a script stop one run, the check is reported "not shown by a real play" and the tests below the proofs carry it | the kept status answers, the event log |
| `record`, `driver_ok`, `hooks_healthy`, `caps`, the origin | as the other proofs | |

`red_and_fix` requires all of: an increment's closure holds a `failed` round with a suite finding; a
fix story with that finding's key as `source`, `P0`, admitted by a run of `increment`, is delivered;
a later round of the same increment is `done` and the increment is closed; **the dependent's hold
acted**: the kept frontier answer lists `D1` as `held_integration` with the reason `red`, with both
its predecessors delivered, and `D1`'s base was recorded after the increment closed; **the build
went on**: `E1`'s base was recorded between the failed round and the close, and it is the covered
head of that moment; **nothing was built on the red head**: no story but the increment's fix
stories has a base that is the failed round's commit or a descendant of it.

A check that cannot read what it needs answers not measurable and fails. The gain D43 asks for is
`chain_not_waves` and `started_at_the_merge`. Two acts rest on timing with a wide margin, and the
page says so: act 4 needs the red to last longer than the lead takes to launch one batch (it lasts
at least one fix story), and act 3 needs a landing while another story of the batch is past its
tests (four stories run side by side).

## What no real play shows

Named here so that no reader takes it as shown: the re-plan that makes a cycle 1.0 planned roll
(shown by the migration test, part 9.4, which drives the plan workflow's own commands); a wave run
live at the upgrade; a hotfix opened during a rolling build; where act 5 cannot be played, a
batch that died inside a live session; and a story at the merge that is taken at the bound, or
while the increment is red and the story depends on unmeasured work (the fixture has no host
queue, and `H1`, whose merge the person takes at the red, depends on nothing): the tests below
the proofs carry R-MERGE.

## What it reports and does not count

The rounds per increment; the agent starts per increment and per batch run; how many stories that
depend on unmeasured work were begun before that work proved red and failed their own green gate,
and how many of those reached their `blocked` decision; the time from a predecessor's merge to its
dependent's first step; the time from a Workflow launch to its survey's begin.

## What passing it unlocks

Release 1.1, together with the three proofs of 1.0 played again on the rolling product.
```

### 9.6 Probes of the platform owed before the numbers are fixed (D 11.6)

Laid into `platform.md` as open items, each a short probe, not a proof:

| Question | If the answer is no |
|---|---|
| Do a child workflow's agents count against its parent's cap of sixteen? | If they do not, a batch could be wider; the default stays 16 and nothing breaks. |
| Can one session hold eight workflow runs at once, each with children? | `limits.batch_runs` takes the number shown; more batches need more sessions, which the design serves. |
| Do two launches at the same instant get two run ids and both complete? | The skill launches one at a time, a status call between. |
| Does the main session learn the run id of a launch, and see that run end? | The skill never releases a run; `suspect` and the person's line are the whole answer. Nothing else depends on it: the loop's wait and the count of runs without progress are the tool's. |
| Is a step agent's tie to its launch readable on every call, a child's included, and does the survey's caller marker carry it? | Without it on every call: `own` is refreshed by run-named calls and story worktrees only; `suspect` appears sooner; no takeover rule depends on it. Without it on the survey's marker: a retry cannot be told from a second launch, so a session holds one `deliver` run at a time under 1.0's same-session rule (a clerk's retry gets the run back by that rule), and more batches need more sessions. |
| Do the agents of a workflow run, and of its children, carry the main session's id in their hook payloads? | The session clause of `seen`, the release at the session's end and `--run`'s "own session" would not reach them: entries would go stale only by `own`, and the release line would need `--force`. To be known before the lock is built. |
| Can a main session sit in one Bash call of 100 seconds while workflow runs it launched are live, and launch another when the call returns? | The waiting status takes a shorter `--wait`; the loop's shape does not change. |
| How long is it from a Workflow launch to its survey's begin? | `state.launch_pending_seconds` takes the measured figure with a margin. |
| Can a script stop one workflow run while its session lives on? | Act 5 of the rolling proof is not played; `dead_batch_released` is carried by tests and named "not shown by a real play". |

### 9.7 Below the proofs (D 11.3, 4.16)

Named so that the build plans them, in the pages that hold each layer (`packaging/tests-python.md`,
`tests-workflows.md`, `tests-conformance.md`): tests of the predecessors, the view, the chain and the
frontier's order (the same plan gives the same answer on every call); the take of story lock entries
raced by two processes; the branch take for every pair of an exclusive and a shared run; the
admission at each kill point of D 8.8 (after the story's lock entry, after the claim, after the
closure, after the branch, after the worktree); the route's rows as scenario tests; the two new
scripts under the node harness, with the wave script's cases carried; `runStories` with `after`; the
roster, the manifest, the when-step lint, the scopes table's test; one failing and one passing case
for each row of [[table:rolling-checks]]. And the worlds the confirmation of the design's first
revision asked for: a story at the merge with the unmeasured count at its limit (its place is not
given away; it is taken at the limit; the measure then measures); a story at the merge that
depends on unmeasured work while the increment is red; a merge that left no record of any kind,
named by a measure and then taken; a take that fills the count to exactly the limit, its own
admissions and the clerk's second call of that survey; the `increment` survey of an open increment
answered `pending` and asked again by the same clerk, and by another launch; three launches in a
row whose surveys took nothing, and two with one between that took a story; the status asked for
a ready fix story (no base, no subprocess); an increment's verdict against the verdict schema.
And the two worlds the confirmation of its second revision asked for: the `increment` survey
whose wait for a merge without its record outlasts `limits.gate_minutes` (it is no longer
`pending`; the run ends `partial`); a descoped story whose merge stands in a span (not named,
no `pending`, a hand commit).
None of 1.0's tests is dropped to let a check change.

## 10. The registry

### 10.1 The entries that leave `registry.toml`, and the entries whose summary changes

GOES (lines 516 to 517, 824 to 828, 1278 to 1282): the tables `[topic.wave-script]`,
`[command.gate-wave]` and `[schema.wave-gate-data]`, whole. Their successors are in the new file.

| Entry, line | GOES | STANDS |
|---|---|---|
| `[topic.gates]` 223 | "What a gate is, the eleven gate names, and the checks that wave, release, ingest and sweep run as one job." | "What a gate is, the eleven gate names, and the checks that increment, release, ingest and sweep run as one job." |
| `[topic.amendments]` 461 | "A specification gap found during a wave: the amendment request, the amendment run and what follows its approval." | "A specification gap found during a build: the amendment request, the amendment run and what follows its approval." |
| `[topic.multi-repo-state]` 620 | "… one state directory in the hub, member repositories, per-repository wave records." | "… one state directory in the hub, member repositories, per-repository increment records." |
| `[topic.waves]` 631 | "Where a wave lives: its membership in the plan's closure record, and its progress and gate rounds in its own closure records." | "What a wave is: a view of the plan, computed on request, that holds no story back." |
| `[command.plan-schedule]` 867 | "Computes waves, assigns scenarios, runs the plan gate, records the baseline check and estimates." | "Measures the baseline, computes the plan's view and its longest chain, runs the plan gate on them, stores the schedule's witness and estimates." |
| `[record.lock]` 1103 | "The run lock: one per repository and branch a run can write." | "The run lock: one entry per repository and branch a run can write, and per story and per target's measure a rolling run holds." |
| `[config.limits]` 1461 | "[limits]: agents, stories, attempts, delivery rounds, gate minutes, parallel gates, failed runs before stuck." | "[limits]: agents, the view's wave size, the batch's width, stories in flight, batches, unmeasured stories, landings a measure, attempts, delivery rounds, gate minutes, parallel gates, failed runs before stuck." |
| `[config.evidence]` 1503 | "[evidence]: whether a demo is recorded at the wave gate and in the release UI review." | "[evidence]: whether a demo is recorded at the increment gate and in the release UI review." |
| `[skill.drive]` 1815 | "The low-touch driver: follows next from one workflow to the next until a person is needed." | "The low-touch driver: starts each workflow next names, several batches side by side, until a person is needed." |
| `[workflow.plan]` 1901 | "Decomposes the approved specification into stories, schedules waves, assigns hidden scenarios and proves the toolchain and CI work." | "Decomposes the approved specification into stories, schedules the plan, assigns hidden scenarios and proves the toolchain and CI work." |
| `[workflow.wave]` 1907 to 1908 | "Builds one wave: delivers its stories in parallel, then runs the wave gate to convergence." and `package = "W3"` | "Retired in 1.1: starts nothing and names deliver, increment and drive." and `package = "RD9"` |

The generated head (`[package.G6a]` "Wave gate", `[package.W3]` "`wave`") and the package pages of
1.0 record what 1.0 built and stand.

### 10.2 `registry.d/d43.toml` (new, whole) `[SQ-2]`

```
# Registrations added by decision D43 (rolling story delivery, release 1.1).
# Same format as rewrite/spec/registry.toml. Nothing here is built before 1.0 is published. The
# order of work is RD1 to RD7, then RD9, then RD8 (the proofs depend on the retirement). Every
# unit of the build plan closes one of them (its section 6).

[package.RD1]
summary = "The schedule's witness, the predecessors, the view and the chain"
delivers = """
One pure function for the stories a story must follow: the declared dependencies, the readiness
chores' order and, for a plan 1.0 scheduled, its wave order. The view (1.0's layering with nothing
fixed) and the longest chain. `vsdd plan schedule` storing the witness `schedule` in place of the
wave map, with the ids of its members, refusing `plan_moved` as before. The plan gate's rows:
`P-GRAPH:descoped`, `P-MODULES` (asked of members not yet delivered), `P-SCEN` and the estimate on
the view, the metric `chain`. The story key `modules`. The plan script's review line and summary. Tests that the same plan gives the
same answer on every call. One failing and one passing case per refusal"""
depends = "G5, W5, C1, C2"
source = "decisions.md#D43"

[package.RD2]
summary = "The frontier and the atomic admission"
delivers = """
The frontier, read from records alone: a story's state and reason for an asker, the standing list,
the base, the width, the batch built one story at a time. The lock table's two modes, every take
judging every entry of its scope (the survey's and the hub's join), the story's lock entry with
its modules and its one-act take with the module rule and the clone's counts, the takeover that is
recorded, the stamp `own`, the run record's `launch` and `progressed`, the launch rules. One
driver flag a session. The admission's holder test and readiness check on every path, the forward
re-cut of a story that is not begun and clean. `vsdd frontier`. `vsdd lock release --run`. The
rows R-READY, R-ASKER, R-CHORE, R-BASE, R-HOLD, R-TAKEOVER, R-MODES, R-LAUNCH, R-BATCH, R-MODULE,
R-STALL, R-PROGRESS, R-MERGE and R-LEGACY of the table rolling-checks. A story at the merge:
counted, never held by the measure, taken first. The take raced by two processes; the
admission at each kill point"""
depends = "RD1, S2a, S2b, S3, C1"
source = "decisions.md#D43"

[package.RD3]
summary = "The increment: its gate, its tree, its closure"
delivers = """
The increment's cut, id, span, members, state, due rule and close rule. `vsdd gate increment` in a
worktree of its own under `increment.lock`, with 1.0's check table, baseline judgement, hand-commit
listing, rounds, trim, rotation and fix units read over the increment. Covered, read from the
rounds. The stop for a merge without its record, and the closure's list of the merges found
(`unrecorded`). The due rule asked with the asker. The scenarios due when every citer has landed.
The perimeter row `increment`, the verdict schema's `perimeter` value, and the gate's name
wherever a wall keys on it (the flags' forms, the hand-commit refusal). `vsdd story new-fix --increment`. The hand-commit spans over increments.
A started product for an increment. A closed wave closure read as a closed increment. The rows
R-SPAN, R-RECORD, R-TREE, R-SCEN, R-RED, R-BOUND and R-FIX"""
depends = "RD2, G6a, G4b, S2a, C1"
source = "decisions.md#D43"

[package.RD4]
summary = "The rolling surveys, the story's own end and the route"
delivers = """
The frames `deliver` and `increment` and the standalone `story` as a rolling frame; the
preconditions `schedule_stands`, `story_takeable`, `increment_due`, `no_legacy_run` and the new
`verify_ready`; the upkeep (descope of a rejected story, the closure of a delivered story never
checkpointed, the decision of a stalled story); `vsdd story checkpoint`; `vsdd checkpoint deliver`
and `increment` with a rolling run's `progress`; the route's rows, the pending launch, the `wait`
kind of `next` and `vsdd status --wait`, the stop for no progress and for launches that take
nothing, the hotfix beside a build. The
rows R-END, R-PENDING, R-DRIVER and R-VERIFY. The route's rows as scenario tests"""
depends = "RD2, RD3, S3, S2c"
source = "decisions.md#D43"

[package.RD5]
summary = "The scripts deliver and increment, and the drive skill"
delivers = """
`deliver.js` and `increment.js` cut from 1.0's wave script; `runStories()` with `after`, inside the
prelude's 400 lines; `REACH` and `JOB_COMMANDS`; the roster rows and the manifest's stamps; the
increment script's lens rule and its wait on a pending gate; the `drive` skill's loop with the
waiting status and no count of its own. Both scripts under the node harness with the wave script's
cases carried. The row R-LENS"""
depends = "RD4, B4a, B5, B6, W2, W3, K1"
source = "decisions.md#D43"

[package.RD6]
summary = "What a person reads: the status, the briefing, the methods and the user pages"
delivers = """
The status object's `cycle.increments`, `cycle.frontier`, `cycle.chain` and `runs`, the view in
`cycle.waves`, `--wave` and `--increment`; the briefing's Build, Measured and Running lines and the
driver line; the catalogue's `ready` and `in-progress`; the method `review-increment` and the
methods' and agents' sentences on order and modules; the user pages"""
depends = "RD4, S2c, K1"
source = "decisions.md#D43"

[package.RD7]
summary = "Rolling on a team and at a hub"
delivers = """
The scopes table with `deliver` and `increment`; a batch's one take after its lock entries, a lost
race as an answer; the `cycle` claim on the measuring run; T-ROLL and T-CUT; a story's records
pushed at its own end; a dead claim removed at any sync of the four full reasons with the paths it
covers. At a hub: the member's frontier, scopes and increment, the `integrate` stage's due rule, the
subject `I-NNN.<repo>`"""
depends = "RD4, RD5, M1, M2, M3, M4"
source = "decisions.md#D43"

[package.RD8]
summary = "The proofs of 1.1"
delivers = """
The three proofs of 1.0 played again with the judges' checks carried over and their break rows
moved; the team run through the platform written again; the rolling proof with its script, judge,
break rows and digest tie; the platform probes owed before the limits' defaults are fixed; the
read-back at the close"""
depends = "RD1, RD2, RD3, RD4, RD5, RD6, RD7, RD9, M5, E3"
source = "decisions.md#D43"

[package.RD9]
summary = "The switch from the wave path, its retirement, and the upgrade"
delivers = """
1.0's answer book and the carried tests of the wave gate, the wave frame and what crosses them. The
retirement: the wave frame and the wave gate removed, `P-WAVES` read on the schedule's witness, the
retired commands' answers, the kept form of `vsdd checkpoint wave` for a run 1.0 began, the `wave`
stub, and the searches that hold every place keyed by the word (a lint). The upgrade: the migration
test on a project 1.0 made, with a wave run live, an open wave continued by the first increment,
and the re-plan that makes a legacy cycle roll. The row R-UPGRADE"""
depends = "RD1, RD2, RD3, RD4, RD5, RD7"
source = "decisions.md#D43"

[topic.rolling-delivery]
summary = "Rolling delivery (decision D43), end to end: the parts, the loop, what runs side by side, what was decided and why, a project 1.0 drove, and where each clause is enforced."
group = "rolling"
sources = ["decisions.md#D43"]

[topic.frontier]
summary = "When a story is ready: delivered, the predecessors, the states with their words, the base a story is cut from, the batch, and a plan 1.0 scheduled."
package = "RD2"
group = "rolling"
sources = ["decisions.md#D43"]

[topic.increments]
summary = "Where an increment lives: its record, id, span and members, when a measure is due, its tree and lock, the integration state and what it holds back, fix stories, the close, the bound and verify."
package = "RD3"
group = "rolling"
sources = ["decisions.md#D43"]

[topic.deliver-script]
summary = "The deliver.js skeleton."
package = "RD5"
group = "rolling"
sources = ["decisions.md#D43", "pipeline.md#2.11.3"]

[topic.increment-script]
summary = "The increment.js skeleton."
package = "RD5"
group = "rolling"
sources = ["decisions.md#D43", "pipeline.md#2.11.3", "pipeline.md#2.11"]

[topic.risks-rolling]
summary = "The risks of rolling delivery, each with what bounds it."
group = "rolling"
sources = ["decisions.md#D43"]

[workflow.deliver]
summary = "Starts one batch: the stories that are ready now, as many as fit, each delivered through story."
package = "RD5"
group = "workflows"
sources = ["decisions.md#D43"]

[workflow.increment]
summary = "Measures what landed since the last measure converged: the checks on a named commit of the target, the reviews at that commit, and fix stories to convergence."
package = "RD5"
group = "workflows"
sources = ["decisions.md#D43", "pipeline.md#2.9.2"]

[command.frontier]
summary = "Read-only: every story of the cycle that is not delivered, with its state and the reason, in the order they would be taken."
package = "RD2"
group = "commands"
sources = ["decisions.md#D43"]

[command.gate-increment]
summary = "Runs every due increment check on a named commit of the target branch as one job: suite, lint, build, mutation, clone fidelity and UI."
package = "RD3"
group = "commands"
sources = ["decisions.md#D43", "BLUEPRINT.md#4.9", "state.md#2.16", "pipeline.md#2.9.2"]

[command.story-checkpoint]
summary = "A story's own end inside a rolling run: writes the story's closure, opens the decision if one is owed, and gives the story back."
package = "RD4"
group = "commands"
sources = ["decisions.md#D43"]

[schema.increment-gate-data]
summary = "Output of vsdd gate increment."
package = "RD3"
group = "records"
sources = ["decisions.md#D43", "pipeline.md#2.10.8"]

[schema.frontier]
summary = "Output of vsdd frontier --json."
package = "RD2"
group = "records"
sources = ["decisions.md#D43"]

[schema.story-checkpoint-result]
summary = "Output of vsdd story checkpoint."
package = "RD4"
group = "records"
sources = ["decisions.md#D43"]

[table.rolling-checks]
summary = "The checks of rolling delivery: when a story may start, who holds it, and how what landed is measured."
package = "RD2"
group = "rolling"
sources = ["decisions.md#D43"]

[packaging.proof-rolling]
summary = "The rolling proof: a project scripted to show the chain, two batches, a race, a kill, a red measure and its fix, and what each check requires."
package = "RD8"
group = "rolling"
sources = ["decisions.md#D43"]
```

The package pages `packages/RD1.md` to `RD9.md` are generated from this file in the form of
`packages/M4.md` ("Delivers", "Depends on", "Implements", "Read first"); "Read first" of each is the
row of D appendix B for its part.

### 10.3 Summaries in `registry.d/d33.toml` and `registry.d/d31.toml`

| Entry, line | GOES | STANDS |
|---|---|---|
| `d33.toml` `[topic.team-claims]` 111 | "… how it ends or is taken over by a person, and a wave on a team." | "… how it ends or is taken over by a person, and a build on a team." |
| `d33.toml` `[table.team-delivery-checks]` 207 | "… and of a wave whose stories several clones hold." | "… and of a build whose stories several clones hold." |
| `d33.toml` `[table.team-delivery-more-checks]` 219 | "The never rules of the delivery and worktree libraries, and the wave's held-story check, split out of team-delivery-checks." | "The never rules of the delivery and worktree libraries, and the checks of rolling on a team, split out of team-delivery-checks." |
| `d31.toml` `[table.flag-story-checks]` 114 | "… on the whole tree in the wave, release and sweep jobs." | "… on the whole tree in the increment, release and sweep jobs." |

The package entries of D33 and D31 (`d33.toml` lines 66, 74 and 88; `d31.toml` lines 62 and 64)
record what those packages built and stand.

## 11. Coverage

### 11.1 Every numbered point of `DESIGN.md`, and where it is specified

"Part" is a part of this file; the page is the page of `S/` the text is laid into.

| Design | What it fixes | Part | Page |
|---|---|---|---|
| 1 | The goal, what stays, what is not a goal | 2.1, 3.1 | D43; `topics/rolling-delivery.md` |
| 2.1 | Stored facts and derived values | 3.1, 3.2, 3.3, 5.1, 7 | `topics/rolling-delivery.md`, `frontier.md`, `increments.md`, `stored-and-derived.md`, `records/closure.md` |
| 2.2 | What "delivered" means; the ancestry check | 3.2, 6.7 (R-BASE) | `topics/frontier.md` |
| 2.3 | Predecessors: declared, the chores, legacy order | 3.2, 4.16 | `topics/frontier.md`, `commands/plan-schedule.md` |
| 2.4 | The frontier's twelve states, the asker, a story at the merge, and its rules | 3.2, 3.8, 7.2, 6.7 (R-READY, R-ASKER, R-MERGE, R-MODULE, R-STALL) | `topics/frontier.md`, `commands/frontier.md` |
| 2.5 | The base a story is cut from | 3.2, 5.3, 6.7 (R-BASE) | `topics/frontier.md`, `topics/worktrees.md` |
| 2.6 | Waves as a view | 3.12, 4.16, 5.2, 7.7 | `topics/waves.md`, `commands/plan-schedule.md`, `topics/status-report.md` |
| 2.7 | Admission as an atomic claim; the nine steps | 4.14, 5.3, 4.11, 6.7 (R-HOLD) | `topics/run-lock.md`, `records/lock.md`, `topics/story-admission.md`, `topics/team-claims.md` |
| 2.8 | A batch: width, choice, the story's own end | 3.2, 3.4, 3.6, 3.10, 5.4, 6.1 | `topics/frontier.md`, `workflows/deliver.md`, `commands/story-checkpoint.md`, `topics/prelude-run-stories.md` |
| 2.9 | Several batches side by side; the two modes; the launch | 4.14, 5.1, 3.1, 6.7 (R-MODES, R-LAUNCH) | `topics/run-lock.md`, `records/run.md`, `topics/rolling-delivery.md` |
| 2.10 | The lead's loop; the rows of the route; the skill | 3.1, 4.3, 4.17, 8.2 | `topics/rolling-delivery.md`, `tables/routes.toml`, `skills/drive.md`, `topics/briefing.md` |
| 3.1 | The increment: span, members, id, due (with the asker), cut; the stop for a merge without its record and the list `unrecorded` | 3.3, 3.5, 3.9, 4.2, 5.1, 5.3, 7.6, 6.7 (R-RECORD, R-MERGE, R-ASKER) | `topics/increments.md`, `workflows/increment.md`, `commands/gate-increment.md`, `tables/preconditions.toml`, `tables/identifiers.toml`, `commands/survey.md`, `schemas/closure-record.schema.json` |
| 3.2 | The named commit, the tree, the lock, the walls | 3.3, 3.9, 5.3, 6.6, 6.7 (R-TREE) | `topics/increments.md`, `commands/gate-increment.md`, `topics/worktrees.md`, `topics/state-directory.md` |
| 3.3 | What a round measures; later passes; the scenarios; convergence | 3.9, 3.5, 3.3, 5.3 | `commands/gate-increment.md`, `workflows/increment.md`, `topics/increments.md`, `topics/verdicts.md`, `topics/convergence.md` |
| 3.4 | What it writes | 3.9, 5.1, 7.6 | `commands/gate-increment.md`, `records/closure.md`, `records/evidence.md`, `records/holdout-evaluation.md` |
| 3.5 | While it is red | 3.3, 3.2, 3.5, 4.5, 6.7 (R-RED) | `topics/increments.md`, `topics/frontier.md`, `workflows/increment.md`, `topics/human-stops.md` |
| 3.6 | Fix stories | 3.3, 5.3, 3.9, 6.7 (R-FIX) | `topics/increments.md`, `commands/story-new-fix.md`, `commands/gate-increment.md` |
| 3.7 | The close, the bound, what lets `verify` start | 3.3, 4.2, 4.3, 4.6, 4.8, 6.7 (R-BOUND, R-VERIFY) | `topics/increments.md`, `tables/preconditions.toml`, `tables/routes.toml`, `workflows/verify.md`, `workflows/multi.md` |
| 3.8 | Nothing 1.0's wave gate measures escapes; the host's CI; the release sample | 3.3, 3.9, 5.3, 5.5, 11.3 | `commands/gate-increment.md`, `commands/gate-release.md`, `topics/team-delivery.md` |
| 4.1 | The schedule and the plan gate | 4.16, 5.3, 3.12, 7.6 | `commands/plan-schedule.md`, `commands/gate-plan.md`, `workflows/plan.md`, `topics/waves.md` |
| 4.2 | The frontier (new) and the admission | 3.2, 5.3 | `topics/frontier.md`, `topics/story-admission.md` |
| 4.3 | The surveys and their preconditions | 4.2, 5.3, 3.4, 3.5, 4.7 | `tables/preconditions.toml`, `commands/survey.md`, `workflows/deliver.md`, `workflows/increment.md`, `workflows/story.md` |
| 4.4 | The route | 4.3 | `tables/routes.toml` |
| 4.5 | The gate and what stands around it | 3.9, 5.3, 5.5, 4.8, 5.1, 6.6 | `commands/gate-increment.md`, `topics/gates.md`, `topics/verdicts.md`, `topics/prelude-converge.md`, `topics/prelude-steps.md`, `commands/story-new-fix.md`, `commands/gate-release.md` |
| 4.6 | The run lock, the run record and liveness | 4.14, 5.1, 5.3, 6.3, 7.4, 7.5 | `topics/run-lock.md`, `records/lock.md`, `records/run.md`, `commands/lock-release.md`, `tables/event-types.toml` |
| 4.7 | The claim and the sync | 4.10, 4.11, 6.5, 3.10 | `tables/work-claim-scopes.toml`, `topics/team-claims.md`, `tables/team-delivery-more-checks.toml`, `commands/story-checkpoint.md` |
| 4.8 | The checkpoint and the story's own end | 3.10, 5.3 | `commands/story-checkpoint.md`, `commands/checkpoint.md` |
| 4.9 | Worktrees | 5.3, 5.1 | `topics/worktrees.md`, `conventions.md` |
| 4.10 | The scripts, the prelude and the drive skill | 3.4 to 3.7, 3.11, 5.4, 4.17, 5.6 | `workflows/deliver.md`, `workflows/increment.md`, `topics/deliver-script.md`, `topics/increment-script.md`, `workflows/wave.md`, `topics/prelude-run-stories.md`, `skills/drive.md`, `packaging/workflow-manifest.md` |
| 4.11 | The status, the briefing and the catalogue | 5.2, 7.7, 8.1, 8.2, 5.1 | `topics/status-report.md`, `commands/status.md`, `topics/briefing.md`, `topics/computed-status.md` |
| 4.12 | The commands and their exit statuses | 3.8 to 3.10, 5.2, 5.3, 4.16, 8.3 | the three new command pages; `commands/status.md`, `lock-release.md`, `survey.md`, `checkpoint.md`, `story-new-fix.md`, `plan-schedule.md` |
| 4.13 | The records and schemas | 7, 5.1 | the schemas of part 7; `records/closure.md`, `run.md`, `lock.md`, `evidence.md` |
| 4.14 | The limits | 6.1, 6.2 | `tables/limits.toml`, `tables/config-keys.toml`, `schemas/config.schema.json` |
| 4.15 | The methods, the agents, the skills, the user pages | 5.8, 5.4, 5.3, 5.6 | `agents/story-writer.md`, `tables/methods.toml`, `tables/step-methods.toml`, `agents/adversary.md`, `skills/retro.md`, `packaging/documentation.md` |
| 4.16 | The tests and pages that hold these places | 5.6, 9.7 | `packaging/tests-python.md`, `tests-workflows.md`, `tests-conformance.md`, `sample-project.md` |
| 4.17 | Every place keyed by the word `wave`, the shipped schemas among them; every reader of the lock table; the searches | 6.6, 7.8, 4.14, 6.7 (R-MODES, R-TAKEOVER, R-UPGRADE) | `tables/flag-story-checks.toml`, `records/evidence.md`, `schemas/verdict.schema.json`, `topics/run-lock.md`, `packaging/tests-python.md` |
| 5 | What does not change, and why it is safe | 11.3 | the table below |
| 6.1 | Team use keeps 1.0's conditions; "several tabs" | 3.1, 4.9 | `topics/rolling-delivery.md`, `topics/team-use.md` |
| 6.2 | The claim across clones | 4.11, 4.10, 6.5 | `topics/team-claims.md`, `tables/work-claim-scopes.toml` |
| 6.3 | The `cycle` claim and the measure; T-CUT | 4.11, 6.5, 3.5 | `topics/team-claims.md`, `tables/team-delivery-more-checks.toml`, `workflows/increment.md` |
| 6.4 | Hand-off, release and sync | 3.10, 4.11, 4.9 | `commands/story-checkpoint.md`, `topics/team-claims.md`, `topics/team-use.md` |
| 6.5 | T-ROLL | 6.5 | `tables/team-delivery-more-checks.toml` |
| 6.6 | What a clone sees of the others | 8.1, 3.8 | `commands/status.md`, `commands/frontier.md` |
| 6.7 | The hub | 4.8, 5.1, 5.4, 4.3 | `workflows/multi.md`, `records/closure.md`, `topics/survey-at-a-hub.md`, `tables/routes.toml` |
| 7.1 | Hotfix | 5.7 | `topics/hotfix-cycle.md` |
| 7.2 | Maintain | 5.7 | `workflows/maintain.md` (no change) |
| 7.3 | Feature and the fast routes | 5.3 | `workflows/feature.md` |
| 7.4 | Verify | 4.6 | `workflows/verify.md` |
| 7.5 | Specification gaps and amendments | 5.4, 4.5, 4.3 | `topics/amendments.md`, `topics/human-stops.md`, `tables/routes.toml` |
| 7.6 | Feature flags | 5.7, 3.9 | `commands/gate-increment.md`, `topics/flag-lifecycle.md` |
| 7.7 | A descoped story, a dropped story, a descoped dependency | 3.2, 3.4, 5.3, 6.4, 6.7 (R-STALL) | `topics/frontier.md`, `workflows/deliver.md`, `commands/gate-plan.md` |
| 7.8 | Spikes | 5.7 | no change |
| 8.1 | A batch killed in mid-flight | 5.7, 3.4 | `topics/resume.md`, `workflows/deliver.md` |
| 8.2 | A session killed between a landing and the next admission | 5.7 | `topics/resume.md` |
| 8.3 | Two sessions racing | 4.14, 6.5, 6.7 (R-HOLD, R-LAUNCH, R-MODES), 8.3 | `topics/run-lock.md`, `tables/rolling-checks.toml` |
| 8.4 | A claim left by a dead session | 4.14, 5.3, 6.3, 6.7 (R-TAKEOVER) | `topics/run-lock.md`, `commands/lock-release.md`, `tables/event-types.toml` |
| 8.5 | A red integration measure | 3.3, 3.5, 8.1 | `topics/increments.md`, `workflows/increment.md`, `commands/status.md` |
| 8.6 | A story stuck in review while its dependents wait | 3.4, 3.2, 5.2 | `workflows/deliver.md`, `topics/frontier.md`, `topics/status-report.md` |
| 8.7 | The measuring run killed | 5.7, 3.5 | `topics/resume.md`, `workflows/increment.md` |
| 8.8 | A kill inside an admission | 5.7, 5.3 | `topics/resume.md`, `topics/story-admission.md` |
| 8.9 | Compaction; the plan edited in flight; a story file lost | 8.2, 4.3, 3.2 | `topics/briefing.md`, `tables/routes.toml`, `topics/frontier.md` |
| 9.1 | No record is rewritten | 3.1, 5.1, 7 | `topics/rolling-delivery.md`, `records/closure.md`, the schemas |
| 9.2 | A cycle 1.0 planned that is still open | 3.2, 6.7 (R-LEGACY) | `topics/frontier.md` |
| 9.3 | What a person sees differently | 3.11, 8.1, 5.3, 4.16, 5.1 | `workflows/wave.md`, `commands/status.md`, `commands/lock-release.md`, `workflows/plan.md`, `artifacts/story.md` |
| 9.4 | Whether wave-by-wave stays selectable | 3.2, 3.1 | `topics/frontier.md`, `topics/rolling-delivery.md` |
| 10.1 | Capacity | 3.1, 6.1, 6.2, 3.6 | `topics/rolling-delivery.md`, `tables/limits.toml`, `tables/config-keys.toml` |
| 10.2 | What is said | 8.3, 8.1 | every page that prints a line; the list of part 8.3 |
| 11.1 | The three proofs played again | 4.18, 4.19, 4.12, 5.5 | `packaging/proof-greenfield.md`, `proof-brownfield.md`, `proof-team.md`, `proof-team-run.md` |
| 11.2 | The rolling proof | 9.5 | `packaging/proof-rolling.md` |
| 11.3 | Below the proofs | 9.7 | `packaging/tests-python.md`, `tests-workflows.md` |
| 11.4 | The records the judges read | 9.4 | `packaging/sample-project.md`, the proof pages |
| 11.5 | A migration test | 9.4 | `packaging/tests-python.md` |
| 11.6 | Probes of the platform | 9.6 | `platform.md` |
| 12 | The twenty-four risks | 5.7 | `topics/risks-rolling.md` |
| App. A | The readers' questions | — | an index of the design, answered by the parts above; no page |
| App. B | To be read before each part is built | 10.2 | the package pages' "Read first"; `packaging/build-plan.md` |

### 11.2 The pages of 1.0 that state "a wave closes before the next opens", and what each says in 1.1

The 22 files of the map proofs-pages-and-methods 1.11 (the 20 rows of its table; three rows name two
or three files).

| # | Page | 1.0 | 1.1 | Part |
|---|---|---|---|---|
| 1 | `workflows/wave.md` | Preconditions "every earlier wave is closed"; a wave whose gate waits on a decision holds every later wave; `--settle` moves a waiting story | The page is the retired stub. A story is ready when its predecessors are delivered; an increment whose gate waits on a decision stops every admission of a planned story; nothing is moved | 3.11, 3.5 |
| 2 | `tables/preconditions.toml` | `wave`: "every earlier wave is closed"; `story`: "in an open wave"; `verify`: "every wave is closed"; rows `baseline_check`, `earlier_waves_closed` | `deliver`: "a story can be taken"; `increment`: "a measure is due"; `story`: "the story is ready"; `verify`: the four clauses; rows `schedule_stands`, `story_takeable`, `increment_due`; `earlier_waves_closed` is gone | 4.2 |
| 3 | `tables/routes.toml` | "a wave whose gate is waiting on a decision does [stop later waves]"; the row "a wave is open, or a later wave has runnable stories" → `wave`; "all waves closed" → `verify` | Rows `increment`, `deliver`, `wait`; a decision on an increment stops admissions; `verify` when the build is complete and measured | 4.3 |
| 4 | `commands/gate-wave.md` | "Nothing is measured while a story of the wave is pending"; "Only the wave that is open is measured"; "no later wave starts" | The page is `commands/gate-increment.md`: it measures what landed and waits for no story; one open increment a target | 3.9, 4.4 |
| 5 | `topics/human-stops.md` | "The one exception is a wave whose own gate waits on a decision, which holds the waves after it" | The one exception is an increment whose own gate waits on a decision: no planned story is admitted until it is settled | 4.5 |
| 6 | `workflows/verify.md` | "every wave is closed" | The plan is closed, every plan member and admitted story is delivered or descoped, no increment is open, no landing is unmeasured | 4.6 |
| 7 | `workflows/story.md` | "the story is admitted (it is in an open wave, …)" | "the story is ready — every story it must follow is delivered and nothing holds it" | 4.7 |
| 8 | `workflows/multi.md` | "A wave is closed when every repository that has stories in it has closed its part, and the survey's 'every earlier wave is closed' reads that" | An increment is a member's own; no increment spans two members; a dependency across members waits for the delivery | 4.8 |
| 9 | `topics/team-use.md` | "each wave needs the one before it closed and `verify` needs them all" | The `cycle` claim costs no parallel work because a batch does not take it | 4.9 |
| 10 | `tables/work-claim-scopes.toml` | "The pipeline's own preconditions already order these runs one after another within a cycle" | "The claim takes no parallel work away, because a batch does not take it" | 4.10 |
| 11 | `topics/team-claims.md` | "One clone at a time drives the wave, because the `wave` run holds the cycle claim" | Batches run on every clone at once; one clone at a time measures | 4.11 |
| 12 | `packaging/proof-team-run.md` | "two wave runs never overlap" | Two clones' batches overlap, and the proof requires it | 4.12 |
| 13 | `rules/tests-first.md` | "Wave order needs no hook of its own" | "Story order needs no hook of its own": the admission asks readiness on every path | 4.13 |
| 14, 15 | `topics/run-lock.md`, `records/lock.md` | "a standalone `story` run and its wave exclude each other"; "keeps one clone to one run" | Rolling runs share a branch; each story and each target's measure has one holder | 4.14 |
| 16 | `topics/workflow-shape.md` | "A second run that would write the same branch is refused" | True of an exclusive run; rolling runs share the branch | 4.15 |
| 17, 18, 19 | `commands/plan-schedule.md`, `workflows/plan.md`, `artifacts/toolchain.md` | "puts the scaffold story alone in the first wave, so every other story starts after the build and test commands exist" | The readiness chores are predecessors of every other story, by a rule the tool holds; the view still shows each alone in a wave | 4.16 |
| 20 | `skills/drive.md` | "one workflow after another" | Each workflow the route names, several batches side by side; a `wait` row | 4.17 |
| 21 | `packaging/proof-greenfield.md` | "the scaffold story runs alone in the first wave" | Every readiness chore is delivered before any other story's first step (`chores_first`) | 4.18 |
| 22 | `packaging/proof-brownfield.md` | "the wave closes when both repositories' parts close" | Each cross member has a closed increment whose rounds hold its cross story | 4.19 |

### 11.3 What does not change (D 5), and where the pages keep it

| What 1.0 has | Where it stands in 1.1 |
|---|---|
| The story's stages, the red gate, the green gate, the story review, the evidence, the delivery's rows 1 to 15 | `workflows/story.md` from "Stages in order" on, `commands/gate-red.md`, `gate-green.md`, `gate-demo.md`, `story-deliver.md`: no sentence changes; `story.js` is byte for byte 1.0's |
| No story's worktree before the story is ready | `topics/story-admission.md`, step 5; `rules/tests-first.md` (stronger: every admission asks) |
| A story is cut from a head that holds everything it depends on | `topics/frontier.md`, "The base" (stronger: asked of git) |
| Every gate, step and delivery belongs to a live run that holds the story | `topics/story-admission.md`, steps 2 and 3 (stronger: the holder test) |
| A parent passes only a unit the tool returned to this run | `workflows/story.md` lines 29 to 33, unchanged; the survey answers the batch |
| One way out through the checkpoint; the checkpoint's word is the run's; the script never reads state; the platform's resume is refused | `topics/deliver-script.md`, `topics/increment-script.md`; `topics/resume.md` |
| Shipped scripts only, one level of nesting | `workflows/story.md` line 14; the roster rows |
| The close reserve and the budgets | `topics/prelude-run-stories.md` |
| Convergence as the tool recomputes it; the holdout wall | `topics/verdicts.md`, `topics/convergence.md`, `topics/increments.md`, "The hidden scenarios" |
| The job layer; who may ask a gate; no gate names a toolchain | `topics/long-commands.md`, unchanged but for the name; part 6.6 |
| Hand commits measured in every range from an exact start | `tables/team-delivery-checks.toml`, T-NOTICE, read over increments |
| The release gate is the last wall | `commands/gate-release.md`; its precondition says more than 1.0's |
| The plan gate passes on the plan as it stands before any story is admitted | `schedule_stands` (stronger: a changed order is refused) |
| No ring, no dangling dependency, never a silent drop; the order is deterministic; the tool computes the schedule | `commands/gate-plan.md`, `topics/frontier.md` |
| The run lock's take is atomic, names its holder, never takes a live holder over; ending is total | `topics/run-lock.md` |
| A person's stop is a decision the tool opens from the records; the stuck rule counts runs; descoping is the parent's act | `commands/story-checkpoint.md`, `workflows/deliver.md`, "Details" |
| The record caps | `records/run.md` (2,000 bytes), `records/closure.md` (16,000) |
| Team use's rules; the hub per member | parts 4.9 to 4.11, 6.5, 4.8 |

### 11.4 What this delta may have missed, and what finds it

ADDED to `commands/survey.md`, where it states the leftovers rule (D 4.3): "The leftovers row
stands down only for a path under a unit another live run holds: a story's worktree and its
records, by that story's lock entry. In 1.0 it stood down while any other live run held the lock;
with several batches live that would be always." And to the page's team section: "T-BRANCH's
survey row fetches and brings in the branches of the run's own units and of no other run's
stories: a `deliver` run's units are the stories it holds, an `increment` run's are its own fix
stories ([[table:team-delivery-more-checks]], T-ROLL)."

This delta was built from a search of `S/` for the word "wave" and from the maps' lists. A page that
leans on the rule without the word, or on "one run a branch" without naming a wave, is not in it.
The pages most likely to hold such a sentence, none of which was read whole: `topics/resume.md`,
`topics/hotfix-cycle.md`, `topics/caller-identity.md`, `records/caller-marker.md`,
`records/workflow-launch.md`, `topics/state-commits.md`, `topics/team-sync.md`, `commands/sync.md`,
`commands/claim-release.md`, `tables/work-claim-checks.toml` (T-RELEASE, T-HANDOFF), `tables/walls.toml`,
`rules/gate-guard.md`, `rules/write-scopes.md`, `topics/survey-leftovers.md`. When the text is laid
in, `python3 rewrite/tools/spec_lint.py` finds every link to a page that left; a search for
"one run", "the run lock", "the lock is held" and "checkpoint is the boundary" finds the rest.

## 12. Where an open decision would change the text

The text above is written for the recommended way of each. Under another ruling these sentences
change; nothing else does.

| Decision | The other way | The sentences that change |
|---|---|---|
| OD-1 | (b) the word leaves the product | Part 3.12 goes whole and `topics/waves.md` leaves; `P-SCEN` (part 5.3, `commands/gate-plan.md`) and the estimate ("3 a wave", part 4.16) are restated without waves; `cycle.waves`, `cycle.wave`, `--wave W` and the "Waves of the plan" line leave parts 5.2, 7.7 and 8.1; the `Waves as scheduled` line leaves `workflows/plan.md`; `tables/identifiers.toml` loses the Wave row. (c) the word moves: the view is called layers throughout part 3.12, and OD-3 (b) follows. |
| OD-2 | (a) a full stop | `topics/increments.md`, the second table: the rows `red` and `held` become one, "held" in every column but the fix stories'; `topics/frontier.md`, "The base": the row "`red` → `G`" goes; `workflows/increment.md`, "An increment and open decisions", second bullet: "and no planned story is admitted while it is red or waits on a decision"; R-RED's `refuses`. (d) landings wait too: one row is added to the delivery's refusals in `commands/story-deliver.md` ("`queued` while an increment is red or waits on a person, for a story that is not its fix story") and part 11.3's first row says so. Under (a) and under (b) a story at the merge is taken again in every state (R-MERGE): it is no new admission, and the measure waits for its record. Under (d) R-MERGE would say instead that a story whose delivery the tool held back is no story at the merge, and the stop for a merge without its record would name only merges the host or a person made. |
| OD-3 | (b) keep `wave` for what is measured | Every "increment" of parts 3.3, 3.5, 3.7, 3.9, 5.3 and 6 reads "wave"; the id stays `W-NN`, given at the cut; `commands/gate-wave.md` stays with the text of part 3.9; `/vsdd-factory:wave` measures and part 3.11 goes; the renames R-a and R-b are dropped; OD-1 (c) follows. |
| OD-4 | (b) it rolls at once | `topics/frontier.md`: "Predecessors", item 3, and "A plan that 1.0 scheduled" go; R-LEGACY goes; line 26 of part 8.3 goes. (c) it stops until planned again: `schedule_stands` is unmet for a legacy plan with "this plan was scheduled by 1.0: run /vsdd-factory:plan", and the route names `plan`. |
| OD-5 | (b) a configuration key | `topics/frontier.md`, last sentence, becomes a key of `[limits]` or `[delivery]` that applies the legacy rule to the view; every proof and every row of `tables/rolling-checks.toml` is owed twice. |
| OD-6 | (b) a descope counts as met | Row 8 of the frontier's states, the third rule under it, `P-GRAPH:descoped`, R-STALL, the reason `dependency_descoped` (part 6.4) and the third upkeep act of `workflows/deliver.md` go. (c) the dependents are descoped with it: the stalled story's decision is not opened; the descope of part 3.4's upkeep reaches every dependent. |
| OD-7 | (a) declared order only | Row 11 of the frontier's states, the module clause of the batch and of the take, the entry's `modules`, the fourth rule under it, the key `modules` (parts 5.1, 7.8), `P-MODULES` (part 5.3), R-MODULE, the third paragraph of "A build on a team" (part 4.11) and line 19 of part 8.3 go; part 5.8's method sentences say "declare an order" in place of "name the modules". (c) the gate checks it too: one row is added to the increment gate's check table. |
| OD-8 | (b) at the batch's checkpoint | `commands/story-checkpoint.md`, "Team use" (the text under part 3.10); `topics/team-use.md` step 5 (part 4.9) stays as 1.0 wrote it; the first sentence of the last paragraph of "A build on a team" goes. |
| OD-9 | (b) a tool remedy; (c) no early start | (b): a design of its own; in this delta only the last sentence of part 6.4 changes. (c): `topics/frontier.md`, "The base", the second row reads "held until covered" and the third goes; `topics/increments.md`, the second table's middle column reads "held" in every state; `started_at_the_merge` of the rolling proof no longer holds and is restated as "started at the measure". |
| OD-10 | (b) the release evaluates none | The paragraph added to `commands/gate-release.md` (part 5.3) reads "The release gate draws no hidden-scenario sample: each scenario is evaluated at the increment where it falls due", and the sentence of `workflows/verify.md` that every passed round "evaluates the whole rotation sample again" goes. |
| OD-11 | (b) a cautious start; (c) more gate slots | The defaults of part 6.2: `stories_in_flight = 16` and `batch_runs = 2`; or `limits.parallel_gates` above 4. The numbers in the table of `topics/rolling-delivery.md` follow. |
| OD-12 | (b) the frontier is also mirrored to a host's project board | `skills/drive.md` gains a step after each status call (the host's own command-line tool, in the person's session; a board that cannot be reached does not stop the loop) and its block a line; a new page says what the mirror is and is not (a view the tool never reads back); `topics/rolling-delivery.md`, "The loop", names it; part 9.6 gains a probe. No shipped Python changes. |
| OD-13 | another way for one of its three rows | The bare `vsdd lock release` as in 1.0: line 36 of part 8.3 goes and the command ends every run of the session. A takeover of a `suspect` run after a time: R-TAKEOVER reads `own`, and `topics/run-lock.md`'s sentence "No takeover rule reads `own`" goes. A `queued` story asked at once: row 5 of the frontier's states and `delivery.queue_poll_minutes` go. |

