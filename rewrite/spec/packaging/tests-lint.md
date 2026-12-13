---
kind: packaging
id: tests-lint
package: B6
sources: [packaging.md#layer-3-lint-over-every-shipped-file-pytest-test, BLUEPRINT.md#5.5]
---

# Test layer 3: lint over every shipped file

Lint is ordinary pytest (`tests/lint/`) so that there is one runner and one report format. A file that fails a check
cannot merge.

The checks, by id and what each verifies, are the lint-checks table [[table:lint-checks]]: L-MAN, L-MCP, L-HOOK,
L-AGENT, L-METHOD, L-TEMPLATE, L-KIND, L-POLICY, L-SKILL, L-ROSTER, L-BUDGET, L-XREF, L-DEAD, L-PY, L-SH, L-SIZE,
L-DOC and L-OBS. Where each check lives is `tests/lint/checks.toml`, and no half of a check waits: every `open`
cell of that table is empty, and every check holds both ways, a name, command, schema or row a unit adds on one
side only failing at its sync; nothing waits for the generated reference pages either, which
`tools/gen_reference.py --check` holds current ([[packaging:reference-pages]]).

## What the Markdown readers read

The mention, path, citation and link checks read Markdown by one grammar, stated here; the readers are
`tests/lint/shipped_lint.py`'s `inline_spans` and `link_targets`. Blocks, in order: tabs expand to 4-column
stops; a list item's content column is stripped and the content is read as blocks of its own, to any depth, by
a loop, and a block quote's every leading `>` is stripped from its line in one pass (a quote nested k deep
costs one pass, not k); an ATX heading is a block; a fence opens indented at most 3 and closes on a
run of its own character, at least as long, indented at most 3; indented code is 4 columns inside its container
and never interrupts a paragraph; an HTML comment block is taken out. Inline, a block at a time: the first
backtick run opens a span, literal to the next run of equal length, with one leading and trailing space
stripped; a reference definition is read only at a paragraph's start; link text balances brackets, and an
inline link's destination is the angle form or a bare run with balanced parentheses and an optional title.
A command written outside a backticked span is not read, and inside one only the command's own words are:
what follows the command's words stays unread (D7). Nothing else is read that the grammar does not reach: an
anchor target, an absolute or a schemed destination (`https:`, `mailto:`), a table cell, an entity, a setext
heading and a lazy continuation line pass unread (the open list is finding LC-3). A construct outside this
list is not read: a command named there is not checked.

## The roster

`tests/lint/roster.toml` is the roster the lint compares against ([[table:roster]]): `[platform]` (the Claude Code
floor and the Python floor), `[tiers]`, `[agents]`, `[skills]`, `[workflows]`, `[overrides]` (the only steps that
run off their agent's tier; lint rejects any other) and `[budgets]`.

It is an expectation, not a registry: nothing reads it at run time, and it changes only when the roster changes.
Its job is to make the user's model policy and the context budget into failing tests. It is the one place where the
packaging design asks for a hand-kept list: each agent that starts pays for every listed skill.

The roster is the single source for the generated `TIER`, `ROLE` and `OVERRIDE` tables in the prelude and for agent
frontmatter ([[topic:single-sources]], [[topic:model-tiers]]).

Delivered by package B6, including the rule that every story kind's implement agent can write what its method
produces — L-KIND ([[package:B6]]).
