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

Pending, cached: none. The report file `local/import-report.json` holds the whole lists, every path of
the conversion as its digest -- a converted entry under `from_digest` and `to_digest`, a left-out or
not-imported one under `path_digest`, and the path of a `defaults`, `nonconforming` or `waived` entry
likewise -- so the record names a file by nothing its name can carry, old name or new
(fix-import-titles-C1-1): a new path that keeps the old basename carries the old name's words. The
printed object keeps the old paths, cut to fifty, for a person's own call; a call that carries a caller
marker -- read the dispatcher's way, `caller(inv.caller_key, project=inv.root)`, and a key set whose
marker cannot be read withholds every name -- has a converted entry whose new place the row is denied
withhold the old and the new name together, the class and the digests printed in their place, and every
entry that stays an old file, whose class the old layout alone knows, printed as the class and the
digest; `next` counts the withheld names and says where they show, the state branch's tip for a dry run
-- the tag stands only after the import -- and the archive tag's tree after it.

The blocked answer names its remedy, and the remedy works as printed (widen-importer-r6-C2-2): when every
uncommitted record of the mount is a deletion or a rename of a tracked file -- a deleted `STATE.md`
among them, whose committed deletion is the one change that takes the file the pre-1.0 judgement reads out
of the tip's tree -- the answer tells the person to restore them all
(`git -C .factory restore --staged --worktree .`); a deleted `STATE.md` beside dirt of another kind is
restored by name, from the index when a staged edit of the gone file would otherwise be discarded; the
rest is committed as M1 says, and to a caller that carries a marker M1 gives the count and where the
names show, never the paths.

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
