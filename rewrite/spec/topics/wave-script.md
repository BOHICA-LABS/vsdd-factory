---
kind: topic
id: wave-script
package: W3
sources: [pipeline.md#2.11.3, pipeline.md#2.11]
---

# wave.js skeleton

The wave.js skeleton. The playbook it implements is [[workflow:wave]]; the prelude stamped at its
head is [[topic:prelude]].

```js
export const meta = {
  name: 'wave',
  description: 'Build one wave: deliver its stories in parallel, then run the wave gate to convergence',
  whenToUse: 'Run after the plan is ready. With no argument it takes the next open wave.',
  phases: [{ title: 'Survey' }, { title: 'Stories' }, { title: 'Gate' }, { title: 'Fix' }, { title: 'Close' }],
}

// >>> prelude … <<< prelude   (the stamped prelude, [[topic:prelude]], stamped here)
```

The block below is a reading of `plugins/vsdd-factory/workflows/wave.js`'s hand-written part,
condensed: the file is the one home of the code, and this page names its shape. No check keeps
the block and the file equal, and the file wins where the two differ.

```js
RUN.wf = 'wave'
const a = parseArgs(args, 'wave', ['repo'])

const out = {
  workflow: 'wave', subject: '', status: '', summary: '', progress: false, decisions: [], next: { kind: '' },
  counts: { agents: RUN.agents, spikes: RUN.spikes }, agents: 0, spent: 0, spikes: 0, verdicts: [],
}
// What the children charge (runStories adds their counts to RUN.agents); the result separates
// the script's own steps (agents) from the whole run's (spent), which the universal test 13 reads.
let childSpent = 0
const refresh = () => { /* out.counts, out.spent = RUN.agents, out.agents = RUN.agents - childSpent */ }
refresh()
const again = () => ` Run /vsdd-factory:wave ${out.subject || 'the wave'} again.`

// end(word, why) is the one way out once a run id is known: the checkpoint's word is the run's,
// and a converged loop the checkpoint does not confirm adds "The gate loop converged, but the
// checkpoint answered <status>: the wave is not closed." (D5). A close that printed
// nothing is asked once more; a close that refuses with an error of its own is an answer: the
// run ends failed with its reason kept whole after the summary; a close silent twice ends
// failed with the lock sentence. The one exception is the fix story's stop below, where blocked
// stands over the checkpoint's partial.
// Arguments: a wave id or repo that fails safe() ends the run failed before any step: "The
// <wave id> is not usable: give it as the plan names it."
// Survey: asked once more when the answer names no workflow, unless the tool was missing; a yes
// answer whose config.frame.fix_stories is no array is asked for once more; and a yes answer
// whose subject carries a part (W-NN.<repo>) owes the frame's wave and repo as the subject's
// own — the wave, a dot and the repo composed, equal to the subject, compared and never cut
// from it; a key that is missing, or that no word safe() speaks, is asked for in the same one
// second ask and named alone; where both keys are words safe() speaks yet the wave, a dot and
// the repo do not compose to the subject, both keys are named; a key lost twice ends the run
// failed: "The clerk's relay lost <key>." (both keys, joined by "and", where both are named);
// where the subject carries no part the frame is not taken at all and the subject stands, so nothing
// is asked and no line moves; the
// answer is classified before anything is adopted; the relay's schema holds `config.tier_override`
// to null or {model, effort}, and the script adopts it; applyLimits(s.limits) as everywhere.
// Stories: the units to start are those not `delivered` whose blocked.open is not true, in survey
// order (a unit's `deferred` is a list of findings, never a mark on the story: the script starts
// every unit that is not `delivered` and not waiting on an open decision — SB-F3). runStories() is
// in the prelude: each child gets story_agents, and a batch starts only if it fits beside the
// reserve. verify, feature, maintain and multi
// call the same runStories() and treat its skipped list the same way. What runStories adds to
// RUN.agents is summed apart and returned as `spent`; the script's own steps are `agents`.
// skipped not empty: partial, "<d> of <n> open stories delivered; <m> are left."
// A fix story of the wave's own rounds (the survey's config.frame.fix_stories, one {id, decision})
// whose unit has blocked.open leads to no gate and no round: the run goes through
// end('blocked', 'Wave <W> measured nothing: the fix story <id> waits on <decision>.'), blocked
// stands over the checkpoint's partial there, and every such decision joins decisions beside the
// checkpoint's own, the lot capped at eight.
// Gate: the gate's --wave is the frame's wave where the subject carries a part and the frame
// composes to it (taken through safe()), and the run's subject everywhere else; every other line
// carries the subject, and the start line
// the UI review and the evaluators dictate names the member beside it at a hub
// (`env start … --subject <subject> --head <commit> --repo <config.frame.repo>` — the tool's
// rule for a start that is no story's) and names none in a single project. `integration-r1`
// with --settle, then converge({ perimeter: 'wave', subject: W, cap:
// RUN.limits.rounds, used: s.rounds_used, waived: s.waived, holder: true,
// direct: <a revise note stands>, review, fix, arbitrate }).
// review(k, claims): from pass 2 the gate is asked again (never --settle); pending not empty:
// stop, "Stories not yet delivered: <ids>." Not passed: the round's findings are the pass; with
// none, the pass fails. Passed: the review steps of the gate stage of [[workflow:wave]] in one
// parallel(); a reviewer whose data.reviewed_sha is not the gate's sha, or an evaluator whose
// head is neither empty nor the sha, measured nothing. The holdout thresholds are named one by
// one from the survey's config.holdout (D8): no key of g.holdout can replace one, and none has
// a default. A claim on
// a finding a failed round or holdoutFindings raised in this loop gains {key, outcome} resolved
// or not_resolved by this round's measurement, on the tool's own scoring rule (D10): the
// measurement's checks are laid first and the reviewers' last, and last wins, so a reviewer's
// own claim check keeps the reviewer's word, not_resolved included.
// fix(open, advisory, k): the units are g.fix_units, else `story new-fix`'s; none: "No fix story
// could be written for round <k>: <error>." The
// children run; a skipped round is "A fix round for <wave> did not fit in this run."; no child
// delivered: "No fix story of round <k> was delivered (<a child's summary>); this result's
// decisions say what waits." (the round has no further round for
// the tool to answer, so the run ends partial). Else one claim per open finding, resolution
// `fixed`, commit the delivered story's merged_sha whose unit lists the key in fixes, else ''
// (claimOf is the one place a later row extends — WW-2).
// arbitrate(open, k, notes): nothing the arbiter may see: null, no step. Else the plain findings
// and the dispute notes, never a walled one.
// Stops: one variable, read after converge(); a stop's word is partial and its summary is the
// stop's own. Beside them the fix story's stop of this page ends the run blocked before the
// gate. A child result carries subject, status, summary, merged_sha, deferred
// (each by a type test; a child's `deferred` is an array, else []). Every error lands in the
// one catch, which closes failed through the checkpoint.
```

Agent counts from the simulation, for scale: a story with a clean first review used 4 agents as a
child (tests, implement, review, deliver) and 6 standalone; with one finding fixed, 6 and 8. A
two-story wave with a clean gate used 13 agents, and 21 with one integration finding fixed through a
fix story. Those are the floor, with every step succeeding first time. The planning figure for a
realistic story, with a second lens, a fix round and an evidence step, is 8 to 12 agent starts, and 70
to 90 for a six-story wave; the end-to-end tests budget 12 per story until they have measured it.
