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

## The verdicts, in order

For a search from above, the rule answers one ordered ladder of verdicts, the same
for `Grep` and `Glob`, `spike_walls_unbuilt` judged first for a spike row. In order:
check 5; E denied; for a row that denies a product class, E above the project, or on one line of
ancestry with a configured glob of such a class, is an `ancestor_search` (containment read on
the resolved text and, where that says outside, by file identity — the nearest self-or-ancestor
that is `os.path.samefile` the resolved other side); the containing worktree is looked up at
the root's own spelling of E, read by that same identity, and when no worktree contains E the
globs are judged beside the project root at every worktree root under `.worktrees` that E
reaches, an unreadable listing refusing (findings fix-walls-identity-C1-2,
fix-walls-identity-C1-3); for a row that denies
a class with shipped globs, the climb refusal; then, for E above a denied class with shipped
globs, the call is an
`ancestor_search` when E is the state directory or under it, or the rest of the pattern holds
`.factory` in any case, or the platform's `Glob` would list the state directory from above
(item 75: a `Glob` from above lists what the exclusion hides from `Grep` — judged only when some
brace expansion of the rest holds `**` or reaches as deep as the
shortest denied-class prefix below E), or — a `Grep` that carries a `glob`, ripgrep's whitelist
ahead of the ignore files and the hidden filter ([[topic:hook-platform-facts]]) —
the field is split and judged as [[topic:grep-glob-readings]] states: the split, the gitignore reading of every piece, the spelling of the
state directory each of the two rg spawns matches a piece at, read by ripgrep's own strip,
the fail-closed rule where no working directory is given, and the confinement of a search to
a glob's literal stem. A glob that can match the state directory at one of those readings is
an `ancestor_search` ("a Grep glob overrides the exclusion"; the fix narrows the path or
names the files; measured, ripgrep 15.2.0, [[topic:hook-platform-facts]]); so is any call above a
denied class for which the measured allowance (D6) fails. D6: `<project root>/.git/info/exclude` holds a line `.factory/`,
`.factory`, `/.factory/` or `/.factory`. The main session's project-wide `Grep` passes
while its `glob`, where it carries one, cannot match the state directory at those readings —
a glob that can,
`*.*` as much as `**`, is refused — its root `Glob` only when
the pattern can reach it.
