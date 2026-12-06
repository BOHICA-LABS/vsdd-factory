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
`waived`, `renamed`, `requests`, `defaults`, `worktrees`, `uncommitted`, `not_imported`, `dangling`),
`config` (the detection's answers) and `next`. A dry run plans no write, so its `dangling` is empty
and counted 0; the list is read on the written state. The object is printed as it stands; no other
rendering exists.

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
(fix-import-titles-C1-1): a new path that keeps the old basename carries the old name's words. One
path escapes those digests: the import writes each over-cap file's new path, whole, into
`[caps] waived` of `factory.toml`, which is configuration ([[topic:project-configuration]]) every
wall row that reads configuration may read, so the file's name -- never its contents -- can be read
by a role denied the file's own class. That is a named limit of 1.0 (fix-import-unkeyed-C2-1). The
printed object keeps the old paths, cut to fifty, for a person's own call -- the person's route is the
tool's own check (`Invocation.require_person`): no caller key and a terminal on standard input
(ORCH-195). Every other call is not provably a person's. A call that carries a caller key -- read the
dispatcher's way, `caller(inv.caller_key, project=inv.root)`; a key set whose marker cannot be read is
fail closed -- is judged by its row, every printed entry that carries a path walked by one rule: a
converted entry whose new place the row is denied withholds the old and the new name together, the
class and the digests printed in their place, and every entry that stays an old file, whose class the
old layout alone knows, printed as the class and the digest, the printed lists `defaults`,
`nonconforming` and `waived` beside the four, so a list added later is covered by construction
(co-importer-r2-C1-1). A call with no key and no terminal -- a session of a pre-1.0 project, where the
hooks write no marker without an initialised factory.toml (D24), a pipe, a script -- gets the
fail-closed reader: every old name withheld, whatever its class, the counts whole, `next` counting the
withheld path names, old and new together, and saying where they show, the state branch's tip for a dry
run -- the tag stands only after the import -- and the archive tag's tree after it, where a NEW name's
digest hashes `.factory/` before the path `git -C .factory ls-tree -r --name-only HEAD` lists; before
the import a NEW name shows in the person's terminal alone (co-importer-r2-C1-1).

The blocked answer names its remedy, and the remedy works as printed (widen-importer-r6-C2-2): when every
uncommitted record of the mount loses nothing to a restore -- a deletion of an unedited tracked file, or
an unedited staged rename, with a deleted `STATE.md` among them, whose committed deletion is the one
change that takes the file the pre-1.0 judgement reads out of the tip's tree -- the answer tells the
person to restore them all (`git -C .factory restore --staged --worktree .`); an edited record (RM, MD,
an edited rename) reads as dirt of another kind: a deleted `STATE.md` beside it is restored by name, from
the index when a staged edit of the gone file would otherwise be discarded; the rest is committed as M1
says, and to a call that is not a person's own terminal -- keyed or not -- M1 gives the count and where
the names show, never the paths.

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
