---
kind: rule
id: lifecycle-log
package: H9
sources: [hooks.md#2.10, hooks.md#2.11.10, BLUEPRINT.md#5.4]
---

# lifecycle-log

Records agent and session lifecycle, and stops products an agent left running. It records no commit
or pull-request event: the tool writes those. The run lock's liveness is not this rule's: it stayed
with the hook core, wired with no rule (decision D1).

| Registration | |
|---|---|
| Kind | recorder |
| Runs on | `SubagentStart`, `SubagentStop`, `SessionEnd` |
| Result | records only (event log; `Record` in the rule table) |
| Fails | open — recording only |
| Relax | no ("Relax: No": `tunable=False`; a strength set for it is ignored and announced — decision D2) |

## What it does

- It records `agent.start` and `agent.stop` for factory agents and workflow steps, and `session.end`.
- On `SubagentStop` it stops any product process that agent started with `vsdd env start` and left
  running; the checkpoint stops whatever is left. With a `Block` already standing among the call's
  outcomes — a gate refused the stop — it does no stop work and records nothing (decision D10: a
  refused stop is not recorded as one, and a refused agent's products run on; the agent's next stop
  writes the record). A stop whose own work raises is logged as `rule.error`, the stop is still
  recorded, and the call exits 0. The `agent.stop` record goes out before the stop, with the live
  products of this session and agent counted at it, so a stop cut off part-way is still on the
  record.
- On `SessionEnd` it also deletes event files older than the retention period. Claude Code gives plugin
  `SessionEnd` hooks 1.5 seconds, which a directory listing fits easily.
- It records no commit or pull-request event: the tool writes `pr.created` and `pr.merged` when it
  delivers a story, and the story gates (red, green, re-freeze) write `commit.made` once for a head
  of a story they measure, with the head, the branch and the story and no url.

The run lock and liveness are the core's, not the rule's (decision D1: the lock duties stay wired in
the hook core with no rule, `main._liveness`); who is calling is [[topic:caller-identity]].

### Destructive actions, and when they are skipped

The prune deletes only under two proofs (5.3): the configuration loaded, and the resolved event
directory sits inside the governing project's `.factory/local/`. An event directory the environment
override points anywhere else — or an invalid configuration — deletes nothing and is recorded as
`prune_skipped` in the `session.end` event. The product stop is bounded by the same proofs: a
non-empty `agent_id`, the record carrying this session and agent, and the stop running under the
job store's own lock.

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. The pass that deletes old event files at `SessionEnd` also deletes old
launch files, under the three conditions of [[record:workflow-launch]], "Its life".
