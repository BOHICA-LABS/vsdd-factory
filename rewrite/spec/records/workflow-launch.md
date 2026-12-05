---
kind: record
id: workflow-launch
package: P4
sources: [decisions.md#D36]
---

# Launch record

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D36; the explanation
is [[topic:script-origin]].

`.factory/local/hooks/launches/<session id>.jsonl`. Not tracked. One file for each session, one line for
each `Workflow` call of that session that the tool accepted. It says which text each workflow run was
launched with and whether the plugin shipped that text, noted at the moment a hook sees it: the
`PostToolUse` of the call, before any step of the run makes a call ([[topic:platform-proven-4]], item
62) — or, when that capture was lost, the run's first acceptance call after it, the late line (ORCH-163,
below). Fields in [[schema:workflow-launch]].

```json
{"v":1,"ts":"2026-12-02T09:14:03.118Z","session_id":"3f1c0a7e-…","run":"wf_1a2b3c4d-5e6",
 "digest":"9f2c…e1","bytes":118213,"manifest":"read","workflow":"story",
 "keys":["args","name"],"name":"vsdd-factory:story","resume":false}
```

## What it holds

- **`run`**: the platform's run id, `tool_response.runId`. A resume keeps it (item 65), so a resumed run
  has two or more lines.
- **`digest`**, **`bytes`**: the SHA-256 and the length of `tool_input.script` as UTF-8. For a call by
  name, a `scriptPath` call and a resume the platform has put the resolved text there; for an inline
  call it is the caller's own. The text itself is never stored.
- **`manifest`**: `read`, or `unreadable` when the manifest was missing or did not parse at this launch
  ([[packaging:workflow-manifest]]).
- **`workflow`**: the manifest's name for that digest at this launch, or `""` when the manifest held no
  such digest or could not be read. This field is the judgement "the plugin shipped this text": the
  verdict takes it from the run's first line and looks nothing up again, so a plugin that changes while
  a run is open does not change what the run was launched with.
- **`keys`**: the names of the keys of `tool_input`, sorted, without `script`, which the platform fills
  in itself. Names only, never a value. They say how the launch was made, for the wording of a refusal
  and for nothing else: `scriptPath` among them means a file ran, whatever `name` says (item 63).
- **`name`**: the `name` the caller passed, or `""`. It decides nothing.
- **`resume`**: true when `tool_input.resumeFromRunId` equals `tool_response.runId`.
- **`late`**: present, and true, on the line the rule wrote at the run's first acceptance call because
  the launch's own `PostToolUse` left no line (ORCH-163): the digest is the run's one saved copy's,
  judged against the manifest as a launch by name's is. The recorder's own lines carry no `late`. The
  entry it carries is a launch like any other; the field's one office is the same-launch exception of
  the `launch_conflict` row in [[table:script-origin-codes]].

A launch the recorder could not read gets a line of a second shape, `{"v", "ts", "session_id",
"unread"}`, where `unread` is `run` (the payload had no `runId`), `script` (it had no `script` text),
`both`, or `line` (a launch line the writer refused even cut). A step of that session whose run has no
line then meets `platform_unrecognised`, not `no_launch_record`: the platform's report moved, and the
run was not launched with the hooks off.

A session begun again gets a line of a third shape, `{"v", "ts", "session_id", "began": "clear"}`,
written on the `SessionStart` that follows a `/clear` (decision D39, answer 18). Rows 4 and 8 of the
verdict answer `session_cleared` on it: the factory does not carry a run across a clear, and the line
is why the surviving run's steps are told that and not `platform_unrecognised`.

A line that fails the shipped schema makes the verdict `unreadable` wherever the record is read, never
a skipped line: the record is the launch's one witness, and a line the reader cannot trust is a record
that cannot admit anything (the caps — the record under
[[schema:workflow-launch]]'s three shapes, `MAX_BYTES` a mebibyte, a written line under 4096 bytes, a
digest of 64 lower-case hex digits checked by the writer, the name cut to 200 characters, `keys` to 32
names of 64; a lone surrogate in the name or in a key name is replaced by `?` before the cut, and a
run id that has no UTF-8 form is recorded as the unread line with reason `line`).

## Written by

The rule [[rule:script-origin]], on `PostToolUse` of `Workflow` (O-LAUNCH in
[[table:script-origin-checks]]), and, for a run whose record holds no line, at the run's first
acceptance call, marked `late` (ORCH-163: the recorder does not depend on one capture). Each line is
one `write` on a file opened for appending, as an event line
is, so two launches of one session do not interleave. The file is under the session's own project, the
one the launcher found, whatever directory a later `vsdd -C` call names.

## Read by

- The verdict (O-VERDICT), by session id and run id, from the same place: the session's own project,
  not the one a call's `-C` names. It needs the run's first line to be a launch whose `workflow` is not
  empty and one digest on all the run's lines; what it asks of the lines after the first is the
  same-launch rule that the `launch_conflict` row of [[table:script-origin-codes]] defines. It never
  takes "the newest line": a line added later cannot change what the first one says.
- `vsdd status`, `vsdd doctor` and the session briefing, for the launches of the calling session
  (O-REPORT in [[table:script-origin-proof-checks]]).

Nothing else reads it.

## Its life

A session's file stays when the session ends, because a session can be continued and a stopped run
resumed. Files are deleted at a session's end, in the pass that deletes old event files
([[rule:lifecycle-log]], [[topic:event-log]]), under three conditions that keep a live session's file:

- never the ending session's own;
- only a file whose modification time is older than `hooks.log_retention_days`, and never younger than
  one day, whatever the key says;
- the verdict sets a file's modification time to now when it reads one more than an hour old
  (O-VERDICT), so the time is that of the session's last judged step, not of its last launch. A session
  that still works a run launched long ago keeps its file while another session ends.

A prune of the launch records that a proof refused — no project to read the key from, a configuration
fault — is not silence: the `session.end` line carries `launches_prune_skipped` with its reason, and
`launches_pruned` is then 0.

A run with no line is refused, so deleting a file can only refuse, never admit. What it refuses after
these three is a run whose session judged nothing for the whole period, which then starts again by its
command and continues from what is on disk ([[topic:resume]]).

The directory is the hook runner's own: no tool call may write it ([[rule:write-scopes]], check 4;
[[rule:gate-guard]]). What those rules cannot see is in [[topic:script-origin-limit]].
