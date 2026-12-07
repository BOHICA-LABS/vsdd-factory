---
kind: command
id: refs
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.4, state.md#2.15]
---

# `vsdd refs`

Derived reverse links for one identifier.

## Syntax

`vsdd refs <id>`

## What it does

Derived view ([[topic:stored-and-derived]]). Nothing stores reverse links: "'Which stories implement this
contract' is a query (`vsdd refs BC-2.03.007`)." Forward references live in the artifacts; this command
computes the reverse. A link from a file to an id is the id standing as a whole value or list item of a
frontmatter key other than `id`, `title` and `aliases`, or the id standing in an acceptance criterion's
parentheses (`S-7.03#AC-2`); prose is not scanned. A target is the file with that id, an item defined with
it by a heading, or a file listing it in `aliases`. Aliases resolve too: an imported identifier that did
not fit goes into `aliases`, "so references in code and commit messages still resolve through `vsdd refs`".

## Who may call it

"Any caller, subject to its wall" (read-only group). Wall behaviour: unless `--include-walled` is given,
each file in a class the `[reveals]` entry `refs --include-walled` of `walls.toml` names is left out, and
an id whose own file is left out reads as unknown; the hook allows the flag only for a caller whose wall
permits the class.

## Output and failure cases

The reverse links of the identifier; writes nothing. An unknown identifier returns the negative answer
(exit 1), a wall-refusal is the read of the classes the read reveals. A record of the factory's store
that a computed status reads (a story closure, the cycle's unit plan, a decision record) and that cannot
be read, does not parse or fails its schema is refused by name, as [[command:list]] and
[[command:coverage]] answer: exit 1, with `ok` false, `error` (the fault's text, naming the file) and
`remedy`; it carries no links.
