---
kind: record
id: spike-admission
package: H8
sources: [BLUEPRINT.md#4.7, BLUEPRINT.md#6, hooks.md#2.11.6]
---

# Spike admission

`.factory/local/hooks/spikes/<name>.json`. One file a session; not tracked. `<name>` is the session
id when it matches `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`, else `h-` and 40 hex digits of its SHA-256.
The hook's record of who dispatched a spike runner, and of the runners it has seen. Fields in
[[schema:spike-admission]].

Who asked is a fact the hook records, never something the runner says. For a dispatch with the
Agent tool, the hook records an admission (the session and the dispatching caller's agent type,
empty for the main session) when it sees the dispatch, and `vsdd spike open` claims the session's
oldest unclaimed admission itself, so the pairing does not wait for an asynchronous hook
(`spike_admit` and `asker_types` in [[topic:state-api]]; there is no `spike_attach`). If more than
one admission is pending, the runner is given the dispatcher type of the oldest unclaimed one and
of every admission that was unclaimed while that one was, which is the stricter result; a stale
admission only adds walls. `asker_types` raises `StoreRefused` `runners_full` where the pairing
must create the runner's record and the file holds 64 already — in ordinary use unreachable, since
`note_runner` makes the record at the runner's first sight before any `spike open` pairs it.
Inside a workflow there is no dispatch: `spike open` reads the asker
from the stored `needs_spike` step record, and the step journal admission the rule writes at the
runner's first guarded call names the asking step key (`step`) and the vsdd run id the label
carries (`run` — the prelude's `RUN.id`, the same id the opening's `--run` names, which
`spike open` holds the opening against; [[rule:spike-bounds]]).

Written by the `spike-bounds` rule ([[rule:spike-bounds]]) on `PreToolUse` for `Agent` and `Task`,
at the reading of a step journal, and at the runner's first sight. Old session files stay: the
store deletes nothing, and in 1.0 nothing else removes the files of sessions that are over; the
runners' bound bites as the refusal `runners_full`, never as a deletion ([[topic:spikes]]). Every
write holds the session's
one lock and passes the [[schema:spike-admission]] under a write cap sized to the schema's
bounds (the admissions' `maxItems` of 200 and the runners' bound of 64, refused
`runners_full` past it — the schema language of [[schema:spike-admission]] has no
`maxProperties` keyword to state it); a corrupt file stays
until a person deletes it. `--asker-type` on `vsdd spike open` is a cross-check only, and a
mismatch is refused.
