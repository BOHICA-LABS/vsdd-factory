---
kind: rule
id: session-briefing
package: H9
sources: [hooks.md#2.10, hooks.md#2.11.8, hooks.md#2.6]
---

# session-briefing

Composes and prints the session briefing at session start.

| Registration | |
|---|---|
| Kind | recorder (it owns how the briefing is produced and delivered) |
| Runs on | `SessionStart`, every source: startup, resume, clear, compact and fork (mode `brief`, timeout 15 s) |
| Result | `Context` (`additionalContext`); logs `session.start` |
| Fails | open, announced — "blocking a session start helps nobody; the fallback text says the briefing failed" |
| Relax | locked (decision D12) |

The spike proved that `additionalContext` reaches the model for startup, resume and compact.

## Ownership split

The state design owns what the briefing says and its length limit, and `packaging.md` asks that the
same function back `vsdd status` (its need S5). This rule calls the state design's briefing function
(need S4), which computes the status from the records (there is no stored status record) and returns
the briefing lines: phase, what is in flight, open decisions and named spikes, the exact next command,
and whether the driver is active or paused. See [[topic:briefing]].

## What this rule adds

After a compaction it adds nothing of its own about what was running. The briefing's "Running" line
names the live workflow from the lock and the run record, and the survey reports worktrees with
uncommitted work when the workflow continues.

It adds two standing lines and four runner lines of its own, the four each only when there is
something to say (decision D6; the rest of this design's earlier list stays the hook core's
session-start notices):

- the standing line, at every start: the session does no step's work by hand, changes nothing of
  the plugin and commits nothing for a story under way; it tells the person;
- the second standing line, at every start: when a run ends, the session tells the person what the
  run's result says and names the next command the result names, and adds no count and no claim of
  its own about other stories or the wave (ORCH-670);
- the `auto-allow` scope, when it is configured and not `off`;
- another session whose `session.start` is under 30 minutes old with no `session.end` after it, its
  id shown bound to its first 40 characters and marked as cut, while the comparison that finds the
  session reads the id whole (ORCH-1234);
- a `compaction.flush_failed` after this session's last `compaction.start`, with the fix — its error
  bound to its first 200 characters and marked as cut, the cut's words saying the error is whole in
  the event log, which holds it whole where no command of the product prints it (ORCH-1241), so the
  longest world the rule joins (the briefing at its cap, every D6 line) stays under the ceiling and
  the cut from the bottom takes no line it did not take before (co-final-product-198-C1-1);
- "the event log is not writable" when logging the `session.start` event returns false.

When all is normal it adds the two standing lines alone.

It enforces the state design's length limit, and a hard ceiling of 2,000 characters of its own, cut on a
line boundary. It logs `session.start` (with the source), and for source `compact` also
`compaction.done` with the trigger of the session's newest `compaction.start`.

In a project with no configuration file none of this runs (see [[topic:hooks-inert]]).

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. One more line, a problem of the status object (`origin_refused`), when there is something to say: three or more calls
refused with one code of decision D36 in the two newest daily event files, with the code, the count
and what to do, from the function that backs the same lines of `vsdd status` (O-REPORT in
[[table:script-origin-proof-checks]]).
