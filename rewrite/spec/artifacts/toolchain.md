---
kind: artifact
id: toolchain
package: C2
sources: [state.md#2.5, state.md#2.12, BLUEPRINT.md#4.6]
---

# Toolchain
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

From the blueprint's story kinds: an empty repository has the architect record the toolchain (`[commands]`,
the JUnit report, `[paths]`) in this file, which is part of what the `spec` decision approves. The file
holds `[commands]` with the loader's keys, `[paths]` with the loader's classes as lists, and `[flags]` —
the flag settings and the proposal, which after an ingest always carries `detected = true` or
`detected = false`, the spec gate's check F-CHOICE asking it of an ingested project — and nothing
else; a file that carries any other key is refused whole (D9), by the apply's own check, at the write
(`toolchain_refused`), at `vsdd validate` and at the apply itself, the refusal naming the key and the
keys that exist. In every project's file a `*_report` value holds its report's form — `junit:<path>`
for `test_report`, `sarif:<path>` for the others, the path relative inside the worktree, a bare
directory's `[paths].tests` name matching no file — refused with its own sentence, the report key's
for a command under the key and the path's for a path outside the worktree — and a non-empty `fuzz`
command holds the `{seconds}` hole of `limits.fuzz_seconds`, refused by the loader's own sentence
where the file is read. A `[paths]` value that is an absolute path — a slash, a backslash, a tilde,
or a colon as its second character, a drive letter's form — classes no file, so the file's own check
refuses the file whole (D9), the sentence naming the key, and the `[[repo]]` entry where it is a
member's, never the value. A `[paths]` value that is no list of strings is refused by the shape
check with the kind it holds — a string, a list that holds a list, a table, a number — and never the
value (ORCH-916, D33-21). The kinds widen by one predicate at both seats (ORCH-915 (i)): an empty or
blank value, one led by a blank or a tab, one holding `$`, a tilde anywhere, a scheme (`name://`) or a
`..` segment is refused at the file's check and at the load alike, and a leading `./` is read away so
the applied line is the plain form (ORCH-915 (ii)). At the application, a `[paths].source` line that
would replace the catch-all init wrote is held back while the planned `[paths]` as a whole, with the
precedence of [[table:path-classes]], classes no file of the project `source`: nothing is refused, the
catch-all stands, the plan's `waited` line says that `[paths].source` waits and why — a regular file
the planned globs name that no class above claims, read as the walls read it, is what counts, and
nothing that cannot come about is promised: a file in a nested repository that no `[[repo]]` entry
names, behind a link, or under `.git` or `.factory` is of no class, and at a hub a member that is a
repository of its own without `[paths]` of its own reads the hub's table from its own root (ORCH-1602)
—, a plan that only waits reads current, and the first survey after a file of the class exists applies the line
(ORCH-915 (iii)). The walk behind that question passes every symbolic link over, whatever it names,
never following one, and a start whose path passes through a link, like a start inside `.git`, inside
`.factory` or inside a nested worktree, classes nothing (ORCH-1071, the ruling of 2026-12-07): the
line waits until a regular file of the class exists under the project's root. At a hub the walk
reads a member that is a repository of its own under the hub — the one folder a `.git` of any kind
holds that the `[[repo]]` entry names — and judges the member's files as the read walls judge a
member's file, the member's view of the configuration governing and the path read from the member's
own worktree root; a file of the member's tree (tracked or not, as under the hub's own root) lets
the line apply where a planned glob as written, hub-relative, names it and the judgment answers
`source`, the same gate every file of the hub's own tree is asked; a
nested worktree that is no member's and a member whose folder is a folder of the hub's own tree are
read as before (ORCH-1444, the ruling of 2026-12-07). A backslash in a `[paths]` glob is a
character of a folder's name, matched literally (ORCH-1452).
For an empty repository —
no baseline stands, no standing ingest or import is in progress (its standing closure, written at its
first survey, stands unclosed), no open cycle's record stores a baseline, and `factory.toml` holds no
test command — the file states `[commands].test`,
`[commands].test_report`, a `[paths].tests` glob and `[paths].manifests` with at least one name or
glob — the first manifest the scaffold chore writes —, or the configuration's own
`[paths].manifests` holds one (ORCH-671: the apply leaves a class the configuration holds as it
stands), with `test` and `test_report` together or not
at all; short of that, `vsdd validate`, `vsdd status` and the spec gate's S-VALID report the missing keys
(`toolchain_green_refused`), and the `spec` close is held while the file stands absent. A file that
states no command and no path — every line a comment, or tables with no key, the skeleton `vsdd new`
stamps — is the absent file's case: those keys say nothing of it until a key is written, and the
close is held. A project
outside the scope is not asked the pair. The first
survey after that approval writes those values into the keys of `factory.toml` that are still unset, and the
briefing announces it. `vsdd plan schedule` puts the scaffold chore story alone in the first wave, and its
green gate is the first run of those commands. A project never needs a person to edit `factory.toml`
between `spec` and `wave`.

Missing commands are a state, not an error: the workflows that measure have "[commands] is configured" as a
precondition, and the values arrive by approval of this file ([[topic:project-configuration]]).

## Applying the toolchain

When a `spec` decision is approved, the toolchain file it approves
(`.factory/specs/architecture/toolchain.toml`) may fill the `factory.toml` keys that are still unset.
Read from the toolchain file are `[commands]` — the keys of the project configuration's `[commands]`, and
`env`, a table of strings — and `[paths]`, the keys of the configuration's `[paths]`; `[flags]` belongs to
flags-core and is skipped; any other key is refused. Unset in `factory.toml` means: absent or `""` for a
command, absent or `[]` for a path class, and for an `env` key absent — an env value the person set to
`""` is a set value and is never overwritten, and a `[paths]` value detection filled is set, never
overridden — but for the class `source` alone the catch-all `vsdd init` writes when it finds no source
folder counts as unset: its values are `["**"]` and `["./**"]` — a leading `./` is read away at the load, so
`./**` is the catch-all's own value (ORCH-915 (ii)) — and the toolchain's line replaces it in place and its
planned line says so (D39, answer 2, as amended); while the planned `[paths].source` classes no file of the
project the line waits — nothing is refused, the catch-all stands, and the plan's line and the packet a
person approves by say that it waits and why (ORCH-915 (iii)); a toolchain file that
names no `[paths].source` leaves it, and a
person keeps it on purpose by writing it as a value of their own, `source = ["**/*"]`. The placement follows
the file's grammar: the value replaces an unset line's value; a key
with no line goes after the region's last non-blank line; a missing table is appended. The result is
measured before it is written: the new text parses, equals the old parse with exactly the planned keys
set, passes the project loader and keeps every other old line in order; a measurement that fails writes
nothing and names the keys to set by hand.

## Feature flags (decision D31)

The file has a `[flags]` table, which holds the flag settings the project will run with and the proposal of
a flag system that a `spec` decision approves ([[topic:flag-system-choice]], [[table:flag-config-keys]]).
Its pattern lists need room, so the row's cap is 12,000 bytes.
