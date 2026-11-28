---
kind: record
id: caller-marker
package: H1
sources: [BLUEPRINT.md#4.7, BLUEPRINT.md#4.9, hooks.md#2.11.10]
---

# Caller marker

`.factory/local/hooks/calls/<key>.json`. Not tracked. The one-time marker the hook runner writes for each
`vsdd` call, so the tool knows which session and agent called. Fields in [[schema:caller-marker]].

Written by the hook runner, before the call is judged for permission (the runner adds the prefix after every
rule has judged the command as the caller typed it). The tool reads the marker back with `caller(key)`
([[topic:state-api]]); a marker is deleted when the tool reads it, and unread markers older than ten minutes
are pruned. The lifetime of the record is the session's call.

Why a marker per call, and what rests on it: [[topic:caller-identity]].

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. The marker of an acceptance call gains the field `origin`, written by the
runner from the verdict of [[rule:script-origin]] and returned by `caller(key)` with the other fields.
The marker of any other `vsdd` call has none, and so has a marker written while that rule did not run.
A reader that needs the verdict reads a marker without it as "not judged" and refuses
([[table:script-origin-checks]], O-OPEN and O-RUN).
