---
kind: record
id: holdout-evaluation
package: S3
sources: [BLUEPRINT.md#4.7, state.md#2.5]
---

# Holdout evaluation

Tracked. Written inside the holdout wall: the evaluation file is in the `holdout-evaluations` path class,
which only code writes. The machine row - path, content fields, writer, cap and lifetime - is the
`[holdout-evaluation]` row of [[table:artifacts]]; walled findings keep their full form here
([[topic:walled-findings]]). Closing a cycle removes `demo/<cycle>/` from the tree the same way it removes
`holdout/evaluations/<cycle>/` ([[table:artifacts]], the `[demo-evidence]` and `[holdout-evaluation]` rows).

The evaluation file holds at most 24,000 bytes (`EVALUATION_CAP` of `vsdd.state.evaluations`): a unit whose
walled findings push the evaluation over the cap is refused `over_cap`. The checkpoint's row raises nothing
then: the refusal is the code in the answer's error and the close stands, the step records keep the findings'
full form, and the tool's verdict stays whole.

The writer is the checkpoint row `evaluation` of `vsdd.state.surveys.row_units`:
`evaluations.evaluation_write` for each story of the run and, in a wave run, the wave's subject,
once per content (the row keeps no path — `evaluation_write` stores the record file itself, the
newest when the content stands — and a refusal is the answer's error, the close standing).
The file is named by the unit's key, as [[table:identifiers]] and [[table:work-claim-scopes]] name it
(`holdout/evaluations/<cycle>/story.S-1.01-1.json` for a story, `wave.W-01-1.json` for a wave, so a story's
evaluation is under its story's claim and a wave's under the cycle's), and a file an earlier version wrote under
the bare subject (`S-1.01-1.json`) is left where it stands, neither read as the newest nor counted, until the
cycle's close removes the folder.
