---
kind: command
id: defer-add
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, agents-skills.md#2.12]
---

# `vsdd defer add`

Adds an entry to the deferred-work register.

## Syntax

`vsdd defer add --title <text> [--target <id>] [--source <text>] [--severity <text>] [--body <text>]
[--slug <slug>]`, `needs="mounted"`; each value passes `decode_text`, so quoted text and `enc()` text
both work and a literal `%` travels as `%25`; a `%` followed by two hex digits decodes silently
(`%41` is `A`), and a malformed percent escape is exit 2 with the remedy "write a literal % as %25,
or pass the value through enc()". The four texts `title`, `target`, `source` and `severity` follow
the title grammar (1 to 150 characters once trimmed, no control characters, no U+2028 or U+2029, a
letter or digit; `target` may not be empty), and the trimmed text is what is stored — a control
character at either edge does not ride in with the untrimmed value; `body` is free, bounded by
the artifact registry.

## What it does

"The deferred-work register" — the add half of the row "`vsdd defer add`, `list`". The `defer` skill
"instructs the main session: `add` runs `vsdd defer add` and writes the entry" ([[artifact:deferred-item]]).
Register limits are one of the things [[command:validate]] reports, "always as warnings with exit 0, so a
41st deferred item never turns a project's CI red". An entry is closed by deletion through
[[command:retire]] or by the resolve form of the skill.

## Who may call it

Main session (the command table's row "`new <kind>`, `note`, `defer add/list`, `retire <path>`, `driver
on/pause/off`, `lock release` | Main session"); the person reaches it through the `defer` skill, which is
person-invoked.

## Writes

One entry in the deferred-work register ([[artifact:deferred-item]]).

## Output and failure cases

One JSON object with `ok`, `code`, `path`, `slug`, `error`, `count` (the entries now) and `problems`.
The slug is `--slug`, else the title through the slug rule of [[artifact:deferred-item]]. A code
other than `""` means `ok` false and exit 1: `exists` (`<path>
exists; give another name with --slug <slug>`), `artifact_invalid` (`problems` holds the errors of
the artifact check), `not_owned`, `not_a_file`, and `busy` — `flush.lock` not had within `--wait`,
with the error "another vsdd command is writing state; run the same command again". Exit 2: text
outside the title grammar (named key: `title`, `target`, `source` or `severity`), no slug derivable
from the title, a slug with a capital, `_`, a space, `/`
or `..`, or a malformed percent escape. The add never replaces a file and never refuses on the
register's 40-entry warning; [[command:validate]] reports that as a warning.
