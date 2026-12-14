---
kind: command
id: spike-close
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, BLUEPRINT.md#6]
---

# `vsdd spike close`

Records the final finding of a named spike and closes its entry.

## Syntax

`vsdd spike close --name <name> --json-file <path>`

## What it does

"Records the final finding of a named spike and closes the entry." The person's way to end a named,
human-led spike: "spike close <name> records its final finding" ([[topic:named-spikes]]). The worktree's
retention then applies, including the branch rule for a named spike
([[topic:worktrees]], [[config:spikes]]).

A caller marker is required; unlike `open` and `record` it need not carry an agent id, because the closer
opened nothing — the rule for spike-bounds lets a runner with no entry run `spike close`. The finding file
is a whole [[schema:spike-finding]]: the verdict and `recorded` are set here, and only here, for a named
spike ([[artifact:spike-ledger-entry]]). The name matches the `open` grammar.

## Who may call it

`spike-runner` (the spike commands' row: "`spike open`, `spike record [--increment]`, `spike close --name` |
The spike ledger (section 6) | `spike-runner`").

## Writes

The ledger entry: final finding recorded, entry closed ([[artifact:spike-ledger-entry]]).

## Output and failure cases

The closed entry in the reply shape of [[command:spike-open]], `state: closed`,
the finding as stored. For a walled entry a command's reply carries the sealed
entry and no finding, but on `cached`. Failure: no open named entry under that
name (`no_open_named`; a recorded or closed one is the same refusal), a finding
naming another entry (`id_mismatch`), a finding file of the finding form that is
another entry's (`wrong_file`; the message names the path the opening printed), or
the finding file does not validate ([[schema:spike-finding]], `finding_invalid`).
