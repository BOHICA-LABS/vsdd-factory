---
kind: command
id: new
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.13, state.md#2.4]
---

# `vsdd new`

Stamps an artifact skeleton with the next free identifier.

## Syntax

`vsdd new <kind> [<name>] [<key>=<value> ...]`

`<name>` is the group of a minted kind (a contract's `2.03`, a story's `7`), the path below the kind's
directory for a named kind (`codebase/auth` for an analysis), and is absent for a single file such as the
brief or toolchain. Values are percent-encoded free text, typed by the key's registry cell (a
`list[...]` cell splits on `,`) and rendered to read back: `id` is minted, `status` holds the skeleton's
value, every other required key must be given, and a key that is not given is left out. The composed text
passes the write-time check of the registry or nothing is written.

## What it does

"Stamps a skeleton with the next free identifier." Skeletons live in `<plugin>/templates/<kind>.md`, one
per agent-written kind ([[topic:templates]]), and "`vsdd new <kind>` stamps one with the next free
identifier" ([[artifact:story]] and the other artifact kinds). `new` may stamp into a class its caller may
not otherwise write (D39, answer 5): the main row alone holds the command and the skeleton is the plugin's.

Identifier allocation: "Identifiers are never renumbered and never reused. A retired artifact keeps its
file with `status: retired`, which is what keeps the number occupied. Because there is one state directory,
an agent that picks a number already taken is blocked at the write and told the next free one.
`vsdd new <kind>` allocates for callers that have a shell" ([[table:identifiers]]). The stamp holds
`flush.lock` from the read of the ids to the link, and a minted kind repeats from the first step while the
path it will link is taken, at most twenty times; `new` creates and never replaces.

## Who may call it

Main session (the read/write row of the command table: "`new <kind>`, `note`, `defer add/list`,
`retire <path>`, `driver on/pause/off`, `lock release` | Main session").

## Writes

The new artifact file under the state layout, stamped from the skeleton.

## Failure cases

The unminted file exists is the negative answer (exit 1); every refusal is a usage error (exit 2) that
writes nothing: a kind with no skeleton, `new deferred-item` (its skeleton is stamped by that command,
not here: `vsdd defer add --title <text>`), a minted kind whose row has no id cell (a review report is
stamped by `vsdd review prepare`), `id=` and `status=` and any key for a kind with no frontmatter table,
an unknown kind or key, a name or value outside the grammar, a group that is missing, unwanted or full,
and a state that is busy (`flush.lock` not had). While the specification is locked
([[topic:spec-lock]]), `new` refuses a path under `.factory/specs/`, the brief apart; inside a live
amendment run it stamps. A state-directory write refusal still surfaces as the hook's write block for the
caller's own edit; `new` itself judges only the lock.

## Team use (decision D33; built when the build widens)

"One state directory" is true of one clone. With team use on, an id that more than one claim could mint
is taken inside a sync, and a number an agent picked for itself that another clone also used shows at
the sync as one path added twice ([[table:work-claim-checks]], T-MINT). T-MINT is the stamp's first
branch, before the stamp's `flush.lock`: two of its kinds are stamped here — an epic, and a story of
the standing epic `E-0`. The id is the mint's, and the command answers it only once the remote holds
the file. While the mint runs, the render takes the `flush.lock` for its reads, applies the lock
rule, composes the text as the stamp does and checks it; a refusal of those reaches the caller as
`no id was taken (refused): <the stamp's own text>`: the stamp's text names what a person does, and
no rerun settles it.
Every other failed mint refuses with the mint's answer — `no id was taken (<state>): <error>;
<remedy>` — and nothing is in the mount; `vsdd sync`, or the same command again, is the remedy, and
after a lost push answer the same command returns the same id.
