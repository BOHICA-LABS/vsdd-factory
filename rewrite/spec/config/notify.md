---
kind: config
id: notify
package: S1
sources: [state.md#2.12]
---
# [notify]

Channel and command. Keys and defaults belong to the pipeline design: when a decision opens, the tool
notifies through this channel, and the session briefing lists open decisions. Keys, types and defaults:
[[table:config-keys]].

## What each channel does

The checkpoint that opens a decision sends one notification for it ([[command:checkpoint]]).

- `none`, the default: nothing is sent.
- `command`: `notify.command` runs under `/bin/sh -c` in a detached worker process, so the checkpoint
  does not wait for it. The worker gives the command 60 seconds. The decision reaches the command in its
  environment and never in the command text: `VSDD_DECISION_ID`, `VSDD_DECISION_KIND`,
  `VSDD_DECISION_SUMMARY` and `VSDD_DECISION_PACKET`, which exist in the worker's process and nowhere
  else. So that it can log, the worker also holds `VSDD_EVENTS_DIR`, the event log directory the
  checkpoint resolved before it started the worker, and `VSDD_NOTIFY_SESSION`, the session to log under
  ([[table:environment]]).
- `github-issue`: not built yet.

A notification never fails in silence and never fails the checkpoint. An empty `notify.command`, a
worker that cannot start, a command that cannot start, exits non-zero or runs past the 60 seconds, and a
channel that is not built are each one `notify.failed` event ([[table:event-types]]). A notification that
was delivered writes no event.
