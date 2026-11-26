---
kind: command
id: rules
package: H9
sources: [BLUEPRINT.md#4.9, hooks.md#2.13]
---

# `vsdd rules`

Prints the rule table with each rule's current strength in this project.

## Syntax

`vsdd rules [--json]`

## What it does

"The rule table: id, events, tools, kind, one-line summary, current strength in this project"
([[table:rules]]). The current strength reflects how a project tuned a rule or turned it off
([[topic:rule-tuning]]); the reference pages and the meta-test are generated from the same table
(packaging H6).

## Who may call it

"People; reference generation and the meta-test" use it; the read-only row of the command table puts it
with the views "any caller, subject to its wall".

## Output and failure cases

One line a rule — id, events and tools, kind, fail, strength, summary — then the configuration
problems; `--json` carries `rules`, one object per row in row order (`id`, `events`, `tools`, `kind`,
`fail`, `summary`, `strength`) and `problems`, a list of strings. The `strength` is `locked` for a
locked rule, `fixed` for one whose row sets `tunable=False` ("Relax: No"),
`scope:<off|core|extended>` for `auto-allow`, else `block`, `advise` or `off`. The `problems` are the
loader's `hook_problems` as `[<rule>] <text>`, `unknown rule <id>`, and `[<id>] takes no strength` —
the same faulty rule ids the session-start notice names. Writes nothing. An invalid configuration or
no project is exit 2.
