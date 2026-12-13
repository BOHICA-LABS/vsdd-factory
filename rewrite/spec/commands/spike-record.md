---
kind: command
id: spike-record
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, BLUEPRINT.md#6, pipeline.md#2.8]
---

# `vsdd spike record`

Validates a spike finding and completes the ledger entry; `--increment` records one session of a named
spike.

## Syntax

`vsdd spike record --id <ledger id> --json-file <path> [--increment]`

## What it does

"Validates the finding against the schema and completes the entry" — the finding schema
([[schema:spike-finding]]). It is the runner's last command: "The runner's last command is `vsdd spike
record`. A hook refuses to let it finish without one: for a workflow step it blocks the result call, and
for an agent dispatched in a session it refuses the stop" ([[rule:spike-bounds]]). The caller is a marker
with the agent id, and the record is the entry's own agent's or one of its named spike's attached
sessions'. The id matches `^SP-(\d{3,})$` and an entry is rewritten only at the path of an id that matched
and exists. On a quick spike a second record repeats the same answer; a different one is refused
`already_recorded`. The reply's shape is [[command:spike-open]]'s; the state is `recorded`, the entry as
stored, the finding as stored. For a walled entry a command's reply carries the sealed entry and no
finding, but on `cached`.

Increment. "`--increment`, for a named spike, records one session's progress without a verdict; the stop
check accepts it." A named spike "spans many sessions, so each session's work ends with
`vsdd spike record --increment`" ([[topic:named-spikes]]). "Its first command is `vsdd spike open --name
<name> --run <id>` and whose last is `vsdd spike record --increment`. No clerk opens the entry." The
increment's file is the finding schema with `required` cut to `answer` and no `verdict`; it replaces the
entry's Answer and Follow-up and adds a session line, replacing the same agent's; the line it writes
carries the mark (the fourth field of the `## Sessions` grammar, [[artifact:spike-ledger-entry]]),
and a named runner's finish is refused `finish_unrecorded` until this agent's line is one it wrote.
An increment on a quick
spike is refused `not_named`; a plain record on a named spike is refused `named_needs_close`, which names
the two commands that do apply.

## Who may call it

`spike-runner`. Like every spike command it takes "a file the runner writes in the temporary directory",
never standard input.

## Writes

The ledger entry: completed with the finding, or advanced by one session's increment
([[artifact:spike-ledger-entry]]).

## Output and failure cases

The completed entry, in the reply shape of [[command:spike-open]]: the state (`recorded`, or `incremented`
for an increment), the entry as stored and the finding as stored — null for an increment, which records a
session's progress, not a verdict; a refusal names its reason and its remedy
instead. Failure: the finding does not validate against the schema (`finding_invalid`), the ledger id is unknown or
unsafe (`unknown_id`), the entry is another agent's (`not_your_entry`), the finding names another entry
(`id_mismatch`), a finding file of the finding form that is another entry's (`wrong_file`,
whose message names the path to write), the entry is already recorded (`already_recorded`), an increment on a quick spike
(`not_named`), a plain record on an open named spike (`named_needs_close`, which names the two commands
that apply), no caller marker (`no_caller`), a held `flush.lock` (`busy`, which says to run the same
command again), or the entry would pass its size cap (`entry_invalid`, whose message says to shorten
the answer, the method or the evidence in the finding file and run the same command again). An input file
that is absent, a directory, over 64,000 bytes or no JSON object is a usage error and exits 2.
