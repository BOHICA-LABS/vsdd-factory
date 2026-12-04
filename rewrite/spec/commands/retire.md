---
kind: command
id: retire
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.4, agents-skills.md#2.12]
---

# `vsdd retire`

Deletes one file in a class that allows deletion (deferred, research) and refuses anywhere else.

## Syntax

`vsdd retire <path>`

## What it does

"Identified specification artifacts, stories and scenarios are never deleted; they are retired. Deferred
items and research may be deleted when they are resolved or superseded, because their names are slugs and
git keeps the history. The hook runner blocks every shell deletion inside the state directory, so deletion
goes through one command, `vsdd retire <path>`, which deletes only in the classes `deferred` and `research`
and refuses anywhere else. The main session runs it in the `defer` skill, and for a research report when the person asks."

Inside a workflow nobody needs it: "a research step returns the paths it superseded in `data.superseded`,
and the checkpoint retires them." The `defer` skill's `resolve` "runs `vsdd retire <path>`, the one command
that deletes a file in a class that allows deletion" — `defer resolve`, `lesson retire` and
`research retire` are one `retire`.

## Who may call it

Main session (the row with `note`, `defer`, `driver`, `lock release`).

## Writes

Deletion of the named file in the `deferred` or `research` class; nothing else.

## Output and failure cases

One path, relative to the start directory (an absolute path works); a relative path whose first
component is `.factory` that the start directory does not hold is read against the project root.
One JSON object with `ok`,
`code`, `path`, `class` and `error`, the codes checked in this order: `not_deletable` (`<path> is in
<classes>; vsdd retire deletes only in deferred and research` — the classes of the literal and the
resolved form of the path, taken together), `not_found`, `not_a_file` (a link or a directory). The
path is also judged in its physical form — every link followed, `..` applied after the links: unless
that form lies in `.factory/<class>/` of the class it was judged in, decided by identity on the disk
(for research, not in its `inputs/`), the answer is `not_deletable` with `<path> resolves through a
link to <physical path>, not the <class> file it was judged as; vsdd retire deletes only in deferred
and research` and nothing is deleted, and the unlink acts on that form's file through directory
handles that follow no link. The
unlink itself runs under `flush.lock` and sets `class` to `deferred` or `research`; the next
[[topic:stored-and-derived]] flush commits the deletion. Exit 1 on every refusal code and on `busy`
(`flush.lock` not had in time); exit 2 when the path is missing from the command line, a policy table
fails to load or the configuration is invalid.
