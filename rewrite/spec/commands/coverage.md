---
kind: command
id: coverage
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.6]
---

# `vsdd coverage`

Derived coverage and traceability view.

## Syntax

`vsdd coverage`

## What it does

Derived view ([[topic:stored-and-derived]]): "Reverse links, traceability matrix, coverage matrix, UI
traceability", formerly "stored in several files and kept in step by policy", are computed by
`vsdd refs <id>` and `vsdd coverage` from the artifacts' references and the closure records.

Wall behaviour as for [[command:refs]]: unless `--include-walled` is given, each file in a class the
`[reveals]` entry `coverage --include-walled` of `walls.toml` names is left out (the holdout scenarios, as
shipped); the hook allows the flag only for a caller whose wall permits the class.

## Who may call it

"Any caller, subject to its wall" (read-only group).

## Output and failure cases

Per contract the stories, criteria (`S-7.03#AC-2`), properties and scenarios that reach it, the
uncovered contracts, and the capabilities and screens with what reaches them; a retired contract is not
listed, a dropped story covers nothing. A file that cannot be read is the negative answer (exit 1, with
the unreadable list), never a guess.
