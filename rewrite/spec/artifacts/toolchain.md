---
kind: artifact
id: toolchain
package: C2
sources: [state.md#2.5, state.md#2.12, BLUEPRINT.md#4.6]
---

# Toolchain
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

From the blueprint's story kinds: an empty repository has the architect record the toolchain (`[commands]`,
the JUnit report, `[paths]`) in this file, which is part of what the `spec` decision approves. The first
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
overridden. The placement follows the file's grammar: the value replaces an unset line's value; a key
with no line goes after the region's last non-blank line; a missing table is appended. The result is
measured before it is written: the new text parses, equals the old parse with exactly the planned keys
set, passes the project loader and keeps every other old line in order; a measurement that fails writes
nothing and names the keys to set by hand.

## Feature flags (decision D31)

The file has a `[flags]` table, which holds the flag settings the project will run with and the proposal of
a flag system that a `spec` decision approves ([[topic:flag-system-choice]], [[table:flag-config-keys]]).
Its pattern lists need room, so the row's cap is 12,000 bytes.
