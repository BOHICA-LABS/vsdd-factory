---
kind: record
id: config-fingerprint
package: H1
sources: [BLUEPRINT.md#4.7, hooks.md#2.6, BLUEPRINT.md#5.4]
---

# Configuration fingerprint

`.factory/local/hooks/config-fingerprint.json`. Not tracked. The hook runner's fingerprint of every
gate-bearing configuration section, used to announce a change. Fields in [[schema:config-fingerprint]].

The runner keeps a fingerprint of every section that bears on a gate: `[hooks]`, `[commands]`, `[paths]`,
`[branches]`, `[delivery]`, `[convergence]`, `[holdout]`, `[mutation]`, `[limits]`, `[[component]]`,
`[stops]`, `[release]`, `[spikes]`, `[caps]`, plus `[team]` (D33), `[flags]` (FC-1) and `[coverage]`,
`[perf]` (CS-F2). The list is `fingerprint.SECTIONS` in the hook core; every top-level section of the
configuration is in it or in `fingerprint.NOT_FINGERPRINTED` (`schema`, `project`, `evidence`, `notify`,
`repo`, `discover`, `maintain`, `reference`, `state`) and no other. A change since the previous session is
announced once, to the model and through `systemMessage` to the person, and the briefing announces a change
to any gate-bearing section. `[[component]]` matters most: its commands override `[commands]`, the file
travels with the pushed state branch, and a `test = "true"` arriving from another machine would otherwise
make the green gate pass in silence. A write by code (the toolchain an approval applied, a `repos split`)
is announced the same way.

The digest of a section is the SHA-256 of the section's canonical JSON as `tomllib` parsed it, not of the
loaded configuration: a section is fingerprinted before the loader knows it, and a changed plugin default, a
comment, spacing or key order is no change; an absent section digests to the empty string. The comparison
runs at every session start, and the record is written only after the announcement is printed and flushed
out of the process (the runner's streams are pipes; a record moved before its flush could stand with the
announcement still undelivered). A blocked start loses nothing, and a killed start that received the
announcement loses nothing — the next start announces. Whether the platform reads a hook's buffered output
when it kills the hook at its timeout, after that flush, is not proven: a start killed at its timeout may
lose the announcement, and the next start announces the change in its place. With no record nothing is
announced: every new project and fresh clone starts silent, and deleting the untracked record hides one
change. A record that lacks one of the names of the list — the ordinary case after an upgrade, when a later
unit adds its section — answers as a first session when its other sections are unchanged: the whole record
is rewritten once, an edit of the new section is announced from then on, and a change to a section the
record does hold is announced as usual.

A record that does not parse, fails its schema, or whose directory leads outside the state directory is
announced as incomparable and rewritten inside the state directory, never outside it; an unreadable
`factory.toml` answers through the invalid-configuration notice and the record is kept.

Written by the hook runner. The configuration keys themselves are [[table:config-keys]] and the per-section
files under [[config:project]].
