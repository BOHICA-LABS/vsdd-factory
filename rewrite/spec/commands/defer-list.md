---
kind: command
id: defer-list
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, agents-skills.md#2.12]
---

# `vsdd defer list`

Lists the deferred-work register.

## Syntax

`vsdd defer list`

## What it does

The list half of the row "`vsdd defer add`, `list`" — the deferred-work register
([[artifact:deferred-item]]). The `defer` skill: "`list` runs `vsdd defer list`" ([[skill:defer]]).

## Who may call it

Main session; person-invoked through the `defer` skill.

## Output and failure cases

One JSON object with `ok`, `count`, `entries` and `error`. Each entry is a row of strings
`{path, slug, title, target, source, severity, decided, problem}`, by slug; an entry that cannot be
read or parsed is listed with `problem` saying why, the other cells `""`, and the list still exits 1
naming the first broken entry. Read-only; an empty register, or no register directory, is the
negative answer: exit 1 with the error "the deferred-work register is empty".
