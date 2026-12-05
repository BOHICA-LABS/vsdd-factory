---
kind: topic
id: walled-findings
sources: [pipeline.md#2.7, BLUEPRINT.md#4.10, state.md#2.5]
---

# Walled findings

What makes a finding walled, where its full form lives, and what everything outside the holdout wall
is shown. The wall itself is [[topic:information-walls]]; the findings built from scenario scores are
[[topic:holdout-findings]].

A finding returned by the `scenario-reviewer`, or any finding whose location lies under
`.factory/holdout/`, quotes or names a hidden scenario. Such a finding is walled: its full form is
stored only in the `holdout-evaluations` class — the evaluation file
`holdout/evaluations/<cycle>/<unit>-<n>.json`, inside the holdout wall, which also holds
`walled_findings` (the full form of scenario-review findings and of any finding located under
`holdout/`), written by `vsdd checkpoint` from the evaluator's and the scenario-reviewer's step
records ([[record:holdout-evaluation]]).

Its key holds the scenario's path and clause, so everywhere else it is named by its walled key:
`walled:` and the first 12 hex characters of the SHA-256 of the key, which is as stable across passes
and reveals nothing.

Decision packets, closure records, claims and `vsdd review show` ([[command:review-show]]) carry the
walled key and the severity and nothing else for a reader who may not read `holdout`, and a waiver
names the walled key. The closure record, the decision packet and `vsdd review show` keep the walled
key and severity only, with the line "details are inside the holdout wall";
`vsdd review show <unit> --include-walled` prints the full form for a caller whose wall allows
`holdout`, and for a person in a terminal.

The scenario review therefore runs as its own convergence loop ([[workflow:spec]]), with its own
claims, routed only to the `product-owner`. A universal harness test asserts that no prompt sent to
an agent that is denied `holdout` contains text from a walled finding. A policy test asserts that no
record outside the holdout class and `runs` contains a scenario path or a quote from one.

A limit of 1.0 on the walls: a finding whose location lies in the holdout wall and holds a further
`.factory/` segment inside it — `.factory/holdout/<...>/.factory/<...>` or
`holdout/<...>/.factory/<...>` — is placed by the workflows' scripts otherwise than by the tool's
own wall predicate: `walled()` and the spec workflow's `placeOf` cut such a path at its last
`.factory/` segment and the feature workflow's `placeOf` at its first, so the feature workflow holds
the first form and shows the second, while the tool's predicate holds both; every ordinary holdout
path is held.

## A walled spike

Decision D40, answer 11 ([[doc:decisions-later-2]]): built in wave 3 of the widening. When a spike is
walled, and where its ledger entry is kept inside the holdout wall, is in [[topic:spikes]]. Outside its
file a walled spike is known by its id, and a named one by its name, which is its branch and
directory. No reader outside the spike commands is given its question, answer, method, evidence,
artifacts or follow-up. For a walled entry a command's reply carries the sealed entry and no finding,
but on `cached`. A walled entry's frontmatter has no `question` and no `method` line. The index cache
copies frontmatter into the `cache` class inside `local`, which every caller is denied; the copied
frontmatter of a walled entry still carries no `question` and no `method` line.
