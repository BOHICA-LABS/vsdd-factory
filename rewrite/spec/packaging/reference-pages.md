---
kind: packaging
id: reference-pages
package: D2
sources: [packaging.md#2.5, packaging.md#2.11]
---

# Generated reference pages

`tools/gen_reference.py` writes `docs/reference/*.md` from the shipped files themselves. `--check` fails on drift.
This replaces six hand-maintained reference pages whose counts were all stale.

It reads agent and skill frontmatter, workflow `meta`, the rule registry, the `vsdd` argument parser and the
configuration schema. The generated pages:

- `docs/reference/agents.md`
- `docs/reference/skills.md`
- `docs/reference/workflows.md`
- `docs/reference/rules.md`
- `docs/reference/cli.md`
- `docs/reference/configuration-keys.md`

Lint L-DOC checks that generated reference pages are current ([[table:lint-checks]]). Contributors never edit
`docs/reference/` by hand; the replacement `CLAUDE.md` says to run the generator instead
([[packaging:repo-claude-md]]).

The generator is one command, `python -B tools/gen_reference.py [--check]`, which reads the tree its own file
stands in. One function, `main(argv=None) -> int`, builds every exit: a write that changed something exits 0 with
`wrote docs/reference/<page>` a page in the pages' order; a write that changed nothing, and `--check` on a current
tree, are silent; `--check` on a drifted tree exits 1 naming `drift: <path> line <n>`, `missing: <path>` and
`stray: <path>`, sorted, and then the remedy `run: uv run --no-sync python tools/gen_reference.py`; a source it
cannot read or a target it will not overwrite exits 2; so does an unknown argument. One predicate decides what may
stand at the reference directory, at a page and at a page's temporary file: `--check` reports each misplacement as
a `stray:` line naming why and offers the remedy only when a write would clear every complaint, and the write
refuses where the remedy is withheld. Options come from the argparse
actions, never from formatted help, which changes with `COLUMNS`; the defaults are read from the configuration
loader, which the schema alone does not carry; and the `team` section is withheld from the generated pages until
the team proof has passed. An option row is rendered by the action's kind: a flag stands alone; an action that
takes a value carries its metavar or its destination in angle brackets, its `nargs` in words, and its choices
whether a metavar stands or not; the head and its placeholder stand in one code span, so the placeholder is never
read as a raw HTML tag; requiredness is read from fields that do not change with the Python version.
The configuration page's walk is recursive: a row a leaf; an object whose `properties` name the keys is walked
into; a map (`additionalProperties` is a schema) gains one `<id>` row for the free keys, the named properties of
that shape walked beneath it; the items of an array of objects stand at the array's own prefix, behind one row
that names the array itself (`release.version_files`: array of objects), so a member's key is not read as a
section's. The pages hold no
count, no version but the roster's floor and no absolute path; everything a page carries outside a code span
passes through one escaper (`&`, `<`, `|`, newline), a piece set in a code span (an option head, the usage line,
an argument hint, a default) holds its text literally, the fence grown past any backtick the text holds, no line
of a page ends in whitespace, and the first line of every page names the generator.

Built by package D2 ([[package:D2]]).
