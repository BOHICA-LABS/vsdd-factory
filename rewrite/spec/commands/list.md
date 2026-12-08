---
kind: command
id: list
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.6]
---

# `vsdd list`

Derived catalogue of one artifact kind, showing computed statuses.

## Syntax

`vsdd list <kind>`

## What it does

Derived view ([[topic:stored-and-derived]]): the catalogue of one artifact kind, "from a cache keyed by
path, size and modification time" — the cache is `.factory/local/index.json`, keyed by path, size and
modification time, proved on every read (no lock), and its absence or corruption is never an error.
"`<kind>` is an artifact kind from `artifacts.toml` (`contract`, `story`, `scenario`, `property` and the
rest)" ([[table:artifacts]]). "Whether a contract is implemented, an epic done, a decision record
superseded" and a story in progress are computed, not stored: "`list` shows computed statuses"
([[topic:computed-status]]). A story whose closure carries the descope mark and no recorded merge is
computed `descoped`, in a closed cycle and in an open one ([[topic:computed-status]]).

Wall behaviour. `list` takes no `--include-walled`: its rows come from the classes the `[reveals]` entry
of `walls.toml` gives the kind, and the hook judges the command. As in the design, an unknown kind is
refused for any caller with a wall, as if it revealed every walled class.

## Who may call it

"Any caller, subject to its wall" (read-only group).

## Output and failure cases

One row per file: id, path, title, status, written, whether the file could be read, and its problem. The
negative answer (exit 1) is a file that cannot be read or parsed, whose row is shown with its problem.
It also covers the dependency case: a file a computed status of the listed kind reads and could not — a
story behind a contract's implemented or an epic's done status, an ADR behind another ADR's superseded
status — is named in `unreadable` with exit 1 though no row of the kind is unreadable; a file no status
of the kind reads is not, so an undecodable story leaves `list brief`, `list subsystem` and `list adr`
at exit 0 with `unreadable` empty. An unknown kind is a usage error (exit 2). A configuration that does
not load is answered as a sound one by every kind whose statuses read only the store and its records
(`list contract`, `list subsystem` and the rest); the in-progress status of a story that no
`admitted_by` mark admits, in a cycle whose plan holds a wave that its closure does not mark closed
(whether or not that wave lists the story), reads the configuration to learn whether the project is a
hub, so `list story` there answers the configuration's own error, exit 2; `vsdd status` is the
command that names such a configuration. A configuration that is absent is refused by the dispatcher as
for every command that needs an initialised project, exit 2 (`this is not an initialised vsdd-factory
project`). A record of the factory's store that a computed status reads (a story closure, the cycle's
unit plan, a decision record) and that cannot be read, does not parse or fails its schema is refused by
name, as [[command:coverage]] answers: exit 1, with `ok` false, `error` (the fault's text, naming the
file) and `remedy`; it carries no `unreadable` list.
Without `--json`, `list` prints `id  status  title`.
