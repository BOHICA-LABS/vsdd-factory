---
kind: topic
id: verdicts
package: G3
sources: [pipeline.md#2.10.3, state.md#2.8, BLUEPRINT.md#4.10, BLUEPRINT.md#4.13, hooks.md#2.11.7]
---

# Verdicts

How the tool computes a verdict from the stored passes.

The script computes the verdict with `converge()`; the tool computes the same object from the stored passes,
as a function that `vsdd gate demo`, `vsdd story deliver`, the survey and the checkpoint call. It is not a
command and it is not stored as a record of its own: after the checkpoint the verdict is in the unit's
closure record, which is what a fresh clone reads. The tool's result is the one guards read. There is no
stored verdict record: a stored verdict would be a second copy of a verdict that could disagree with the
first. The schema is [[schema:verdict]].

## Which records are passes

Every step record carries the identity its step was given ([[schema:step-result]]): the `method`, and for a
review, fix or arbitrate step the `loop` and the `pass`. The tool reads those fields. It parses a step name
only to take a review record's reviewer from it, the prelude naming a retry `<name>-retry<n>`; a scores
record's key holds the name whole. Which records are passes is one
table of five **perimeters**, each with its workflows, its review methods and owners, its arbiter, its cap and
its fix kind:

| Perimeter | Workflows | Review methods (owner; `*` accounts for items) | Arbiter | Cap | Fix |
|---|---|---|---|---|---|
| story | story | `review-story-diff`* adversary; `security-review` security-reviewer | architect | `passes` | gated |
| spec | spec, feature, ingest | `review-specs`* adversary; `ui-review` ui-reviewer; `review-scenarios`* scenario-reviewer | none | `passes`; ingest 2 | plain |
| plan | plan | `review-stories`* adversary | architect | 2 | plain |
| wave | wave | `review-wave` adversary; `security-review` security-reviewer; `ui-review` ui-reviewer | architect | `rounds` | implicit |
| release | verify, multi | `review-system` adversary; the wave row's other two | architect | `rounds` | implicit |

A wave and a release are **measured** rows: their passes carry the rotation's holdout scores
([[topic:holdout-findings]]) and their rounds come from the wave and release gates. The caller names the
workflow and the table gives the perimeter (a method cannot: `security-review` serves four perimeters, and
a failed round has no review record). Loops are read by workflow and subject: two loops that must not share
claims carry different subjects.

The story's reviewer also reads the tests of the story's base: where the diff deletes, renames, moves or
skips one, the reviewer says so as a finding. Behind the red gate's first freeze ([[command:gate-red]]
refuses a removal by the tests step) the reviewer is asked, no gate is, and a review that misses the
removal is stopped by nothing.

- A **review record** is a `done` record that carries a `pass`, whose `method` is a review method of the
  row and whose stored `agent_type` is that owner. A record that fails either is not a review record, so a
  builder that returns a clean review, under its own method or a reviewer's, changes nothing. Per run, loop,
  pass, method and reviewer — the reviewer being the step's name as the workflow first gave it, the prelude
  naming a retry `<name>-retry<n>` — a reviewer's records rank by the retry first and the attempt second: a
  retry ranks above the bare name, and the highest attempt of one name above its lower ones. The hook
  runner stores the calling agent's type with every record ([[record:step]]); the stored type is also what
  `vsdd spike open` reads as the asker of a `needs_spike` result.
- A **fix record** is a `done` record that carries a `pass`, is not a review record and holds fix data
  ([[schema:fix-data]]). At the story the fix is **gated** (a green gate at its head besides the data); at
  spec and plan it is **plain** (the data alone); a wave and a release fix **implicitly** — a pass
  followed by another of its loop has `{ok: true, resolutions: []}`, the last has none, because the script
  claims every open finding fixed. An **arbitration record** is a `done` record with the arbiter's method
  from the agent that owns it; its identity carries the pass the script arbitrated at.
- A **scores record** is a `done` record of the measured row's evaluator method and owner holding valid
  holdout data; per run, loop, pass and step name the highest attempt counts.
- The tool validates each record against its schema and honours the stored grounding mark before it
  counts the record: a finding stored with ``grounded: false`` is counted as the mark says, and no
  grounding check runs at count time (see Grounding below).
- What the store takes and what the tool judges are one judgement: the store refuses a `done` review
  record whose data fails `review-data` (rules/step-results.md), and a hold line that says the
  verdict is `failed (no_result)` names the record of the run that did not count and why — the
  rebuild's skipped entries and invalid winners give it (ORCH-256).

## What the tool rebuilds

Loops are numbered within a run: loop 1 reviews the unit's whole diff, and each later loop reviews only the
commits added since the loop before it converged (the story's review after a delivery repair). The tool
takes the unit's records from every run, ordered by the start of the run, then `loop`, then `pass`, and
replays `converge()` ([[topic:prelude-converge]]) over each loop; where a cycle is judged, the records
read are those of runs whose run record names that cycle, and a record whose run record names no cycle
or cannot be read is read as before only while no run record names another cycle, else it holds the
verdict and the hold names it (ORCH-1906); its waivers are those settled in that cycle, in a closed
cycle or in `_standing`, never in another open one, and the release row's measured rounds and the hand
items of a wave's or the cycle's listing are read from that cycle's own closure, the wave row's rounds
and the story row's hand items from the one closure the open cycles and `_standing` hold (ORCH-2311),
with these inputs:

- **A pass** is the review records that share a run, a loop and a pass number. Its findings, claim checks
  and coverage are theirs joined in the row's method order; its head is their `reviewed_sha`, which must be
  one commit. At a measured row a pass takes the round with its run and number: none answers not ok; a
  failed round gives the pass the round's findings and head and skips the pass's own reviewer records, and
  one that stores no finding answers not ok; a
  passed round is ok only with the row's first review method, the `security-review` and `ui-review` records
  the round's `needs` ask for, and the round's `batches` scores records, none blocked or invalid, each at
  the round's head — the findings then are the review records' in row order, then the holdout findings
  built from the scores at the row's thresholds and the round's seed and contracts. A failed round of the
  release gate that stores no finding — one a second run at the same head, the cut within one whole call or
  an earlier tree left so — reads `failed`, `no_result` with nothing blocking and nothing for the fix loop:
  the release gate is run whole again, which measures the failed check and stores its findings.
- **Items to account for.** In the first loop, the items the perimeter's sources name, joined in order
  (the story's acceptance criteria; at spec and plan what the gates name), `[]` at a measured row; a
  source that is missing, fails or answers nothing makes the loop's passes not ok. In a later loop, the
  files changed between the commit the loop before it converged on and the head it reviewed.
- **Disputes and claims** come from the `resolutions` of the fix records of the same loop and pass.
- **Rulings** come from the arbitration record of the loop.
- **Waivers** are the keys and coverage items of settled `finding` decisions for the unit
  ([[record:decision]]); a waiver word `walled:<12 hex>` also waives every walled finding key of the unit
  that hashes to it. The settle takes a waiver's word only where a verdict the unit's settled waivers
  act on holds it open — the story's own verdict, and for a judged frame's decision every review loop
  of the frame whose waivers the decision's own are (the fixed `scenarios` loop is read with
  `finding.scenarios`'s waivers). A key not among the blocking findings, or an item not among the uncovered
  ones, refuses the settle with the open words named — the first eight and the count of the rest, a
  walled finding by its `walled:<12 hex>` word — and nothing is written ([[topic:decisions]]). Where no
  verdict behind the decision holds anything open — a `finding` decision with no verdict behind it, the
  maintain frame's, among them — the settle judges no word. A word settled there stays among the
  unit's waivers and waives a finding of that key raised later. A run of one of the judged frames — `spec`, `plan`, `ingest`, `feature` (plan
  widen/wave-3/survey-build.md 3.8) — is a project run under subject `''`: the tool reads its verdict and
  its counter at the subject the run's own records carry, and the waivers that count are the ones the
  person settles on `finding.<workflow>` (WR-wf-ingest-C2-3); the stages row, the review verdict and the
  counters row take both from the one subject rule. The coverage word of a settled `waive-coverage` is
  formed at the subject the verdict is read at — the one home of the key's form,
  `py/vsdd/state/verdicts.py` — so an item the person waives on `finding.<workflow>` waives the project
  run's own uncovered item, whose coverage key carries the empty subject (finding
  co-final-product-161-C2-3). At a hub a member's own ingest is a project run
  under the member's name (ORCH-903): the tool reads its verdict and its counter there, and its waivers
  are the ones settled on `finding.<member>` (`row_stages._judge_subject`); the hub-level run keeps the
  subject `''` and `finding.<workflow>`.
- **The cap** is `convergence.passes` (rounds, for a wave or a release; 2 at plan and ingest) for a loop 1
  and 2 for a later loop. `used` is the number of loop-1 passes recorded for the unit in earlier runs;
  when the loop has an arbitration record at pass `p` it is `max(0, cap - p)`, the figure the script was
  given, because the script arbitrates at the first pass with `used + pass` at the cap and the
  arbitration step's identity carries that pass; and 0 for a later loop.

The replay does not stop at the first pass with nothing open: the verdict of a loop is the one its last
recorded pass gives. A unit's verdict is the verdict of the last loop in that order. It covers a head when,
counting back from that loop to the nearest loop 1, every loop converged in the recorded order, and the last
one's head is that head or a commit with the same patch id ([[topic:evidence-lookup]]). The loops are
tied to one another by their recorded order and subject alone: no review pass stores the commit the loop
before it converged on, so no covering condition reads one. A unit's `rounds_used` is the largest of its
distinct loop-1 `(run, pass)` pairs, the closure's stored count and each loop-1 verdict's own
`rounds_used`, so a capped arbitration tells its extra pass and a clone with no run records never lowers
it. The conformance fixtures hold one case for each input above, and one in which
a builder echoes a reviewer's method ([[packaging:tests-conformance]]).

## Grounding

The grounding check is applied when the step result is stored: the path must exist in the unit's worktree,
the line range must lie inside the file, and the quote must occur within three lines of that range. A
finding of category `holdout` is exempt: it is built by the tool from scenario scores and has no location.
See [[topic:holdout-findings]] and [[topic:walled-findings]].

A finding that still fails the check on a step's second return is stored with `grounded: false`
([[rule:step-results]]). `judge()` and the tool's copy treat such a finding as advisory whatever its
severity. The script judges the copy its step returned, so the two verdicts agree only when that copy
carries the mark; how it gets there is in [[rule:step-results]]. Where they disagree the tool's verdict
stands: the checkpoint records the stage from it, and the next run continues from `reviewed`.

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. For a story that names a feature flag, or that builds the product's flag
system, the tool adds items to those a review must account for, and for those items only `checked`
counts: F-ITEMS in [[table:flag-story-checks]].

## Team use (decision D33; built when the build widens)

Not on the thin slice path. Each hand commit in a perimeter's range is one more item a review must
account for, `hand:<12 hex>`, given with the path of its patch, and only `checked` counts for it:
T-ITEMS in [[table:team-delivery-checks]]. Where the commit's patch deletes, renames, moves or skips
a test, the reviewer says so as a finding. A commit made by hand outside a story meets no red gate:
the reviewer is asked, no gate is, and a review that misses the removal is stopped by nothing.
