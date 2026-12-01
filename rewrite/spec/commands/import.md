---
kind: command
id: import
package: S5
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.15]
---

# `vsdd import`

Converts pre-1.0 state in place and writes what `feature` needs to start; the real import is person only.
The steps, the conversion table and the caps rule live in [[topic:importer]].

## Syntax

`vsdd import [--dry-run] [--auto-allow <scope>]`

`needs="none"`; the root is the invocation's start directory, which must hold a `.git` directory.
Without `--dry-run`, the person check comes first: `VSDD_CALLER` set or no terminal is a refusal
([[topic:command-conventions]] exit 2). `--auto-allow` defaults to `off`, as in [[command:init]].

## Answers

Every printed object carries `state`, `root`, `tag`, `tip`, `commit`, `report`, `dry_run`, the
`counts` of every list, the lists themselves cut to fifty (`converted`, `left_out`, `nonconforming`,
`waived`, `renamed`, `requests`, `defaults`, `worktrees`, `uncommitted`, `not_imported`), `config`
(the detection's answers) and `next`. The object is printed as it stands; no other rendering exists.

| Path | `ok`, exit | `state` |
|---|---|---|
| Dry run | true, 0 | `planned`; `commit` and each request's `id` empty; `action` `would_remove` or `kept` |
| Imported; the run began at `legacy` | true, 0 | `imported` |
| A killed import finished | true, 0 | `finished` |
| Imported earlier, nothing to do | true, 0 | `already`; the stored report's lists, or empty |
| Uncommitted work in the old state or a story worktree | false, 1 | `blocked`; `uncommitted` set |
| Any other refusal; git failed | exit 2 | the dispatcher's `{ok: false, error}` alone |

Pending, cached: none. The report file `local/import-report.json` holds the whole lists.

## Who may call it

"Main session in `setup` for `init` and `import --dry-run`; `init --fresh` and the real `import` are run by
the person" — in their own terminal, through the shim.

## Writes

`factory.toml` ([[topic:project-configuration]]), the baseline closure record
([[record:closure]] in `cycles/_standing/units/import.json`, carrying [[record:baseline]]), one approved
`spec` decision ([[record:decision]]), queued change requests ([[artifact:change-request]]), the
converted artifacts, and the report.

## Failure cases

Uncommitted old state or story worktree (exit 1, `blocked`); every other refusal with its remedy exits 2
—the old state not pre-1.0, the state branch not mounted (a printed command only for a row of the closed
table of [[topic:importer]], the one general refusal for every other combination of facts), no committer
identity, the archive tag misplaced, the work directory not the import's, the flush lock held. A file
over its cap is no refusal: [[topic:importer]] owns the caps rule.
