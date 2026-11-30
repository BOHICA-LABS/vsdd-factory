---
kind: topic
id: grep-glob-readings
sources: [hooks.md#2.10, hooks.md#2.11.2]
---

# The reading of a Grep glob

How [[rule:read-walls]] reads the `glob` field of a `Grep`: the split of the field, the
gitignore reading of every piece, the spelling of the state directory each of ripgrep's two
spawns matches a piece at, the readings kept beside that rule, and the confinement of a search
to a glob's literal stem. The measured allowance the reading protects is D6 of the rule: the
state directory in `.git/info/exclude`.

## The split of the field and the match of a piece

The field is split exactly as the Grep tool splits it (runs of whitespace, a `{`/`}` piece kept
whole, every other piece at `,`, each piece its own `--glob`), every piece judged: some brace
expansion of the piece, escapes removed and read as a gitignore glob — read once
as written, the case-sensitive globset reading, once without case, and once in the NFC form, a
component typed in the other Unicode form matched by the form the disk carries (finding
fix-walls-identity-C1-1, 2026-11-29) — any of the
three refusing (a glob
without `/` matches its name at any depth, `**` any number of components, and `*` and `?` a leading
`.` too; a wildcard, a class, a brace group and any construct the reader does not model — an
unclosed `[`, a POSIX class — are taken to match whatever would let the piece reach the state
directory, so every doubt refuses).

## Where rg matches a glob: ripgrep's own strip

The piece is matched against the spelling of the state directory rg
walks, by ripgrep's own strip ([[topic:hook-platform-facts]]): inside the search
directory with target `.`, rg matches at the state directory's parts below it; by name on
PATH, from the session's directory with the absolute path, at the walked path — the search
root's spelling joined with the state directory's parts below it — with rg's working
directory removed as a byte prefix where it begins it, one leading `/` removed,
split at `/`, a `.` kept beside the drop (rg drops only a leading `./` of the candidate
path, so a `.` the strip leaves in the remainder stays in the path the glob is matched
at), the walked path read whole wherever any strip base fails to strip, and where the
on-disk spelling cannot be read (each a strip base: rg's `getcwd` — whose answer is the
working directory's on-disk spelling, not its real path, the two differing on a
case-insensitive file system, where a case variant of the payload's spelling is no strip
for rg — the on-disk spelling of that real path, and its `PWD` fallback text; the walked
path kept whole beside them, so an unreadable on-disk spelling refuses), failing
closed — a cwd text
spelled through a symlink strips beside the real path's failure, and the walked path is kept
whole there. Every spelling
the tool may give rg is read by that one rule — the `path` as typed (not normalized), the
working directory joined with a relative `path`, raw and normalized, and the real path; the
strip read against the working directory's real path, its on-disk spelling and its text,
which rg's PWD fallback
can use; by bytes, not components, a byte-prefix sibling leaves `-project/.factory`
standing. The bare name, the working-directory relative path and the typed components stay
as over-approximations. Without a working directory the rule fails closed: the by-name
anchor is unknown — any byte offset of the walked text may be the strip the unknown working
directory removes — so both absolute spellings, lexical and physical, are read wherever the
state directory lies below E, and each absolute spelling's walked text is read stripped at
every byte offset, one leading `/` removed, split at `/`, a `.` kept beside the drop. The
state directory's parts below the search root are read on the resolved text and, where the
text says outside, by file identity — the parts of the resolved state directory below its
nearest self-or-ancestor that is `os.path.samefile` the resolved search root — so a search
root spelled the way the resolver does not spell it (a case variant, the macOS Data volume,
the other Unicode form of a name, `/.vol/<device>/<inode>`) is contained where the file
system calls the two the same directory. A canonical E at or below the
working directory strips to the state directory's path relative to the working directory
(its own name when E is the working directory) — `**/src/**` beside a project under a
directory `src` an ordinary search the tool cannot leak (measured, ripgrep 15.2.0,
[[topic:hook-platform-facts]]). A glob that can match the state directory at any one spelling
of those readings refuses.

## The confinement to a glob's stem

A `Grep` whose `glob` field splits to one piece that holds `/`, is not
negated, whose E is the working directory itself — `realpath(E)` is `realpath(cwd)` — and whose
literal stem, the path the glob's prefix spells, is at or below E reads only under the stem: the
product-ancestry branch is judged at the stem, every other branch keeps E. Several pieces, a
negated piece, a glob without `/`, a search root strictly below the working directory and a
climbing stem keep E, fail closed.
