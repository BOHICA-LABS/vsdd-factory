---
kind: command
id: gate-integration
package: G7
sources: [pipeline.md#2.9.11, BLUEPRINT.md#4.9]
---

# `vsdd gate integration`

Sets every member's integration tree to its integration head, one after another, and runs the
configured `commands.integration` once over them all. Answer shape: [[schema:gate-result]].

## Syntax

`vsdd gate integration --run <id>`. A job command ([[topic:long-commands]]). No `--only` and no
`--repo`: the gate measures every member ([[topic:multi-repo]]).

## The reviewed tree

The reviewed tree is `<root>/.worktrees/_integration` — member `<name>`'s integration tree at
`<name>/`, each forced to the member's integration head under the hub's one delivery lock, one
member after another, never two at once ([[topic:worktrees]]). The suite runs once at the parent,
where member `<name>` sits at `<name>/`. The gate's `sha` is the hub head (below).

## The hub head

`gate integration`'s `sha` is the one hub head: SHA-1 of the sorted `<name> <head>` lines of every
`[[repo]]` entry's integration branch. The same string is the `head` of a hub-level survey, the
`sha` of the joined `gate release` answer and the `digest` the `verify` close gives the release
decision. `GI.owed` is what a release at a hub owes this gate: the empty string when
`commands.integration` is unset or the gate's evidence holds `passed` at that head, else M12, `the
integration gate has not passed at <sha12>: run /vsdd-factory:multi stage=integrate`.

## Paths

Usage, not a hub, a configuration that does not load: exit 2. No `commands.integration` configured:
M2, `commands.integration is not set: add integration = "<command>" under [commands] in
.factory/factory.toml`, exit 1. The run unknown or ended: `the run cannot be used: <reason>`,
exit 1. A member not cloned: M4's line (`member <name> is not cloned at <directory>: run vsdd
status --fix`, the directory the entry's `path` names),
exit 1. A run whose record names a `repository`: M3, `gate integration measures every member: run
/vsdd-factory:multi without repo`, exit 1 — each nothing written. The job runs: the pending
object, 0; the suite's exit status holds: `true, true, 0`; else one finding (`integration`, owner
`devops`, `repro` the command) and `test_output`, the path of the log. The suite is one, run over
the members' trees at the parent, and its failure names no member — unlike the joined answers of
`gate release` and `gate ingest`, which name the member before every failure line of a member (the
joined ingest answer in `metrics.repos` too) — so the finding grounds no fix story and no review unit in
a member's tree, and placing the fix from the log is a person's work: a named limit of 1.0.

## What the tests hold

The path table, the members and the working directory of the suite, M2 and M3, and the crash
handler: `tests/unit/test_hub_run_gates.py`.
