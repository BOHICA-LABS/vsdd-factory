---
kind: artifact
id: idea
package: S6
sources: [state.md#2.5]
---

# Idea
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

Ideas are pursued through the `discover` workflow; the `ideas` decision selects lists of them
([[topic:cycles]], [[topic:computed-status]]). The idea registry is in the class `ideas`, written by code
([[table:path-classes]]): `vsdd idea register` writes `status: proposed` and `decided` as the UTC date
of the registration, with the candidate's summary as the body; a settled `ideas` decision rewrites
`status` by its select lists and `decided` with the settled date, keeping the body and the score as
stored (the state function `registers.apply_selection`). A `score` is the quoted
decimal `f"{score:.2f}"` — the frontmatter reader refuses floats.
The settled date `registers.apply_selection` takes is `YYYY-MM-DD`, the date part of the decision
record's `settled` timestamp: the settle step that calls it cuts the date, and the function refuses
the timestamp whole (`bad_selection`).
