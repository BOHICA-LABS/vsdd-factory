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
listed, a dropped story covers nothing. A story whose own cycle's story closure holds `descoped` and no
recorded merge (`delivery.merged_sha`) is listed apart under `descoped` in each contract's row, for
every contract it lists or cites, and never counts as cover; a descoped story whose merge is recorded
is read as any delivered story and counts as cover — a merged delivery wins, the change log's own
reading of the pair. A contract no other story's
criterion reaches is listed under the view's top key
`descoped` and its line reads `descoped with its story <ids>`. `uncovered` is unchanged by a descope: a
contract is uncovered when no criterion of any story that is not dropped reaches it, a descoped story's
included. A story closure that cannot be read says nothing of a descope: the view reads that story as it
would without the rule. A file that cannot be read is the negative answer (exit 1, with
the unreadable list), never a guess. A record of the factory's store that the view reads through a status
(a story closure, the cycle's unit plan, a decision record) and that cannot be read, does not parse or
fails its schema is answered by the command itself, refused by name: exit 1, with `ok` false, `error`
(the fault's text, naming the file) and `remedy`; it carries no `unreadable` list.
