---
kind: topic
id: artifact-rules
sources: [state.md#2.4]
---

# Rules every artifact follows

## One registry

`<plugin>/py/vsdd/policy/artifacts.toml` ([[table:artifacts]]) is the single copy. The hook rule `artifacts`
reads it before a write, `vsdd validate` reads it for a whole tree, and `vsdd new` reads it to stamp a
skeleton ([[topic:templates]]). This design owns its content: one row per artifact kind, and the kinds are
the files under [[table:artifacts]] — the rows carry their paths, frontmatter keys, writers, caps and
lifecycles. The registry needs one column beyond the hook design's list: `template` (the skeleton file under
`<plugin>/templates/`). Its cells are ones a program checks. `id` is a regular expression the identifier
matches; `mint` is a format ending in `{n}` that renders the next identifier, with `{group}` where the row has
`group`, a regular expression for the group argument; `dir` is the parent directory, derived from the
identifier. `frontmatter` holds one entry per allowed key: `"str"`, `"int"`, `"bool"`, `"date"`,
`"ref:<kind>"` or a `"list[...]"` of one of those, optional with a final `?`; `""` or a string that holds a
space, an untyped optional key checked for presence only; or the list of allowed values, optional when it
holds `""`.
Absent, null and `""` pass an optional list or reference cell alike: `""` is the flat form of an unset list
or reference; an optional str, int, bool or date cell takes null or absence only, besides its own type.
`format` is `toml`, `json` or `raw`, and absent for Markdown with frontmatter: a `toml` or `json` file must
parse, and a `raw` file is checked for its size only. `max_files` is the number of files of the kind one
directory holds before `vsdd validate` warns. An `[[item]]` row (`id`, `pattern`, `in`, `mint`) names an
identified item that a file of kind `in` defines with a heading `## <id>: <title>`. `_outside` lists paths
under the state directory that are no artifact. The story kinds, with whether each has a red gate, are a table in this file
too ([[table:story-kinds]]).

## Flat frontmatter

Every agent-written artifact starts with one `---` block of `key: value` lines. A value is a string, an
integer, `true` or `false`, a date, or a flow list such as `[BC-2.03.007, BC-2.03.008]`. There are no nested
maps and no multi-line values, and a line is at most 200 characters. This is inside the subset the hook
design's reader accepts. Only the keys the registry lists for the kind are allowed. Each refusal carries its
own words: a list-typed key whose value is no list is refused with `<key> is a list: write <key>: [A, B] on
one line, [] for none`; a line of the block that begins with `-` keeps the flat-line refusal, `is not a flat
key: value line (no nested maps, no multi-line values)`, and adds `A list is written on its key's line:
<key>: [A, B].`, the key being that of the nearest `key:` line above with an empty value, or `key` where
there is none; a bare value with an underscore that is no number spelling is refused with
`'<value>' a bare value with an underscore is outside the subset: put it in quotes`.

For a kind with a `template`, a line of the frontmatter block over 200 characters, or starting with a space
or `-`, is `frontmatter_invalid`.

Frontmatter carries an identifier, a title, a status and the links to what the artifact depends on. It
carries nothing else.

## Identifiers

The path of an identified artifact is a function of its identifier. There are no slugs in file names, so
there is no rule about slugs staying fixed when titles change, and a hook can find a referenced artifact
without scanning a directory. The identifier schemes are [[table:identifiers]].

Identifiers are never renumbered and never reused. A retired artifact keeps its file with
`status: retired`, which is what keeps the number occupied. Because there is one state directory
([[topic:state-directory]]), an agent that picks a number already taken is blocked at the write and told the
next free one. `vsdd new <kind>` allocates for callers that have a shell.

## Links point one way

A contract names its capability and subsystem. A property names its contracts. A story names its contracts,
properties and the stories it depends on. An acceptance criterion names one contract in its heading,
`### AC-2 (BC-2.03.007)`. A scenario names its contracts. A decision record names the one it supersedes.
Nothing stores the reverse. "Which stories implement this contract" is a query (`vsdd refs BC-2.03.007`).
This removes the old propagation policies, the five-place contract retirement checklist and the agents that
enforced them.

A story's `contracts` is a flow list, `contracts: [BC-1.01.001, BC-1.01.002]`; a one-string `contracts` is
refused. For the criterion check the string is read at its commas, and a piece made of two or more whole
tokens of a heading's pattern (a letter A to Z or a to z, then letters, digits, `.` and `-`) parted by white
space or semicolons names each of them; any other piece is read whole.

## Size caps

Caps are in bytes and are enforced before the write (hook rule `artifacts`, reason code `size_cap`). A write
that does not make an over-cap file larger is always allowed. Body lines are at most 1,000 characters. A
project may raise a cap in `[caps]` to at most twice the default, and every raised cap is listed in `vsdd status`
([[config:caps]]). The block message says what to do instead, for example: "S-7.03 would be 17,412 bytes;
the cap is 16,000. Split the story."

## Who may write

Two mechanisms, both enforced by the hook runner from data and records.

1. **Path class.** `classes.toml` ([[table:path-classes]]) and the agents-skills design's write-scope table:
   each class has one writer role. A class with `write = "code"` cannot be written by any tool call.
2. **The lock.** The decision and closure records, through `spec_locked` and `artifact_locked`
   ([[topic:spec-lock]]): the specification set is locked as a whole, and individual files are frozen by
   their lifecycle. `vsdd validate` carries the same lock over the files it checks: a file changed since
   the last state commit, where the lock answers, is reported ([[command:validate]], 'The lock').

## Deletion

Identified specification artifacts, stories and scenarios are never deleted; they are retired. Deferred
items and research may be deleted when they are resolved or superseded, because their names are slugs and
git keeps the history. The hook runner blocks every shell deletion inside the state directory, so deletion
goes through one command, `vsdd retire <path>` ([[command:retire]]), which deletes only in the classes
`deferred` and `research` and refuses anywhere else. The main session runs it in the `defer` skill, and for a
research report when the person asks. Inside a workflow nobody has to: a research step returns the paths it superseded in
`data.superseded`, and the checkpoint retires them. Evaluations and demo files are write-once and are
removed only when the cycle closes ([[topic:cycles]]).

## Status values

Which status values an agent may write, and which are computed from records: [[topic:computed-status]].
