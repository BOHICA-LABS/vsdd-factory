---
kind: command
id: path
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.6]
---

# `vsdd path`

Prints the path of an identified artifact.

## Syntax

`vsdd path <id>`

## What it does

Derived view ([[topic:stored-and-derived]]): resolves one identifier to its file path under the state
layout, where every artifact path is derived from the identifier and the kind's directory rule
([[table:identifiers]]).

Wall behaviour: `vsdd path` prints the path of any identified artifact, a holdout scenario's
included — the command has no `[reveals]` entry ([[table:walls]]), so the caller's row cannot deny
it, which shows only that the artifact exists (the limit [[rule:read-walls]] records). `path` is
not the way to read the file: the caller's own read walls still govern every read of it.

## Who may call it

"Any caller, subject to its wall" (read-only group).

## Output and failure cases

The path; writes nothing. An unknown identifier is the negative answer (exit 1).
