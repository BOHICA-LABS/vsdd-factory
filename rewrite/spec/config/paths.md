---
kind: config
id: paths
package: S1
sources: [state.md#2.12, BLUEPRINT.md#4.12, BLUEPRINT.md#4.7]
---
# [paths]

Owned by the state design. Globs relative to a worktree root. Seven classes cover the product tree; a path
that matches more than one belongs to the first in the precedence of [[table:path-classes]].
A `[paths]` value is refused whole when the file is loaded (ORCH-847, the ruling of 2026-12-06) unless it is a
glob relative to the project's root: an absolute path — a slash, a backslash or a drive letter at its start —, a
path that begins with a tilde, an empty or blank value, one led by a blank or a tab, one holding `$`, one
holding a tilde anywhere, a scheme (`name://`) or a `..` segment, the sentence naming every `[paths]` key at
fault, each with its kind in the tables' own order, and the remedy, never the value (ORCH-999); a leading `./`
is read away at the load (ORCH-915 (ii)) and every kind is asked of the value after that reading, so a value
that is `./` alone is refused as the empty value (ORCH-996); the named limit
of ORCH-915 (X4) stands in the ruling's words: a well-formed `[paths].source` that classes no file of the
project opens the source wall of the holdout-evaluator and the scenario-reviewer where no application passes —
a value a person typed into their own `factory.toml` or into a hub member's entry, and a class an application
once set whose files were later moved or deleted.
`vsdd init` detects the globs, `vsdd doctor` lists tracked files that fall in
no class, and a write to such a file is blocked with the line to add under `[paths]`. Once the
toolchain's source line is applied, a tracked file that falls in no class is readable to the
holdout-evaluator and the scenario-reviewer — the read walls deny classes, and a file of no class
is denied to no one (ORCH-1345). Keys, types and
defaults: [[table:config-keys]].
