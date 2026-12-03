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

The writer is the checkpoint row `evaluation` of `vsdd.state.surveys.row_units`:
`evaluations.evaluation_write` for each story of the run and, in a wave run, the wave's subject,
once per content (the row keeps no path — `evaluation_write` stores the record file itself, the
newest when the content stands — and a refusal is the answer's error, the close standing).
