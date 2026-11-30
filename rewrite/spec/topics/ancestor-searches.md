---
kind: topic
id: ancestor-searches
package: H3
sources: [hooks.md#2.11.2, hooks.md#2.10]
---

# The main session's ancestor searches

The main session may not read `holdout`, but it searches from the project root all the time, and
blocking that would be unusable. The state design keeps `holdout` where a recursive search from the
project root does not reach it: the state directory is in `.git/info/exclude` and `Grep` whose
`glob`, where it carries one, cannot match the state directory at one of the readings of
[[rule:read-walls]] skips
it, which the platform probe confirmed. The main session's project-wide searches are therefore
allowed by the D6 measurement — and a `Glob` from above the state directory lists what the exclusion
hides, so it is refused with "narrow the path" (item 75). The proof of the glob reading is a
generated differential against rg, run both ways the tool spawns it, the field split for rg by the
tool's own expression through node, not the production reader: its first assertion is soundness,
its second lists every over-refusal by name, and its canaries pin the rule's exact reading lists — dropping the ordinary-spawn reading, the stripped by-name reading, the unstripped one or a search-root
spelling fails the soundness assertion.
The weekly conformance tier re-checks the platform's behaviour; if it ever changes, D5's measured
allowance changes with it.
