---
kind: rule
id: decisions
package: H7
sources: [hooks.md#2.10, hooks.md#2.11.5, hooks.md#2.3, BLUEPRINT.md#4.11, BLUEPRINT.md#5.4]
---

# decisions

Together with [[rule:gate-guard]], what makes "a decision is settled only by a person" true: a human
stop is a decision. A decision is opened
only by the tool's checkpoint and settled only by a person.

| Registration | |
|---|---|
| Kind | gate (nothing to refuse except a malformed or stale decision) |
| Runs on | `UserPromptExpansion` with matcher `^vsdd-factory:decide$`, `onFailure: "block"`, timeout 30 s |
| Result | `Block` when the function refuses; `Context` (with `decision.recorded` logged) when it succeeds |
| Fails | closed — "a decision that could not be recorded must not look recorded; the person sees the reason and retypes" |
| Relax | locked (decision D12) |

## The flow

1. A person types `/vsdd-factory:decide <id> <choice> [key=value ...] [-- note]`. `decide` is a
   person-only skill of the roster ([[table:roster]]), so the command is registered. `UserPromptExpansion`
   fires before any model reads the message, with `command_name` and `command_args` in the payload.
2. The rule parses the arguments by one grammar: the id (which may
   be qualified, `release@hotfix-1.2.1`), the choice, then `key=value` pairs, then the note after `--`.
   Every value is named and a key may repeat; nothing is positional and nothing is quoted.
3. The rule calls the state layer's `settle_decision` with the id, the choice, the pairs, the
   note and the session id. That function checks that the decision is open, that the id is not
   ambiguous, that the choice and its keys are valid for the kind, and that the digest of what is being
   approved still matches. Then it writes the decision record, and nothing else: it promotes no file
   and runs no git, so the call takes milliseconds on a specification of any size and stays far inside
   the rule's four-second deadline. The rule's own call then commits the record through a partial
   flush of the settled decision's own record and packet, the subject's unit record, and the
   settle's request file, so that no other uncommitted file rides the call; the cycle's other
   records and everything else beside the settle wait for the next whole flush.
4. If the function refuses (no such decision, an ambiguous id, already settled, stale digest, unknown
   choice or key), the rule blocks. The person sees the reason, with the choices where the id was
   ambiguous, and nothing reaches the model.
5. If it succeeds, the rule returns context for the model: the decision id, the choice, and the next
   command from the status function. A settled, rejected `blocked`, `finding`, `spec-gap` or `merge`
   decision whose unit fits the story grammar carries, after the recorded one, the fixed sentence that
   names no story ([[command:decide]]); a settle that is no descope carries none. If `local/driver.json`
   says the driver is paused at this decision in this session, the context adds: "The driver was paused
   at this decision. Resume the driver loop:
   start the command in `next` with the Workflow tool and continue." That is what lets a person approve
   and walk away without typing `/vsdd-factory:drive` again. It logs `decision.recorded`.

The refusals are in this order, each logged `decision.refused` with the decision, the choice and the
code. A call of another event or another command name is nothing to the rule: it passes untouched. A
call that carries an `agent_id` or an `agent_type`, whose `expansion_type` is not `slash_command`, or
that has no session id, is `not_typed` ("A person types this command; in a terminal: `vsdd decide <id>
<choice>`."). Arguments outside the one grammar are `bad_grammar` ("Type
`/vsdd-factory:decide <id> <choice> [key=value ...] [-- note].`"). A project whose state directory is
not `ready` is `state_unmounted` ("Run `/vsdd-factory:status --fix`."). The store's refusals pass
through with their code and message; `ambiguous` and `bad_choice` add the choices ("Type it again with
one of: …"), `not_open` adds the choice and moment of the earlier settlement, and a settled decision's
refusal carries a remedy of its own: nothing is to be typed, `vsdd status` shows what is open, and a
`stale` decision's says so — the retype is refused the same way, and the step that opened the decision
re-opens it (the finding ORCH-49). `StoreBusy` is `busy`
("Type the command again."), `StoreCorrupt` is `store_corrupt`, another store failure
`store_failed`. After the record nothing refuses: a fault in the next command or the driver flag
leaves the exit at 0 and the context ends "The next command could not be computed (…)." or "The driver
flag could not be read (…)." — the decision stands, and the person is told what could not be computed.

## Why an agent cannot do any of this

The decision store is a code-only path class. [[rule:gate-guard]] refuses every tool call that runs a
subcommand on the `human_only` list (`decide`), whoever the caller is, including the main session's
model. A person can still run it in their own terminal, where no hook applies, through the
`~/.local/bin/vsdd` shim that `setup` installs.

Parser fixtures: `spec approve variant=B topology=split`; `spec revise
stage=contracts -- cover the offline case`; `ideas select pursue=ID-003,ID-007 reject=ID-004`;
`finding.S-7.04 waive key=code:src/auth.rs:lockout key=test:tests/auth.rs:lockout_race -- accepted for
the beta`; `finding.W-02 waive-coverage item=AC-3 -- covered by the manual check`; `blocked.S-7.04
open-spike name=lockout-timing`; `release hold -- wait for the security fix`. A finding key contains
colons and slashes but no spaces and no `=`, so it is a legal value.

## Event choice

The design uses `UserPromptExpansion`, not the platform's `UserPromptSubmit`, for one reason:
the hooks documentation says `UserPromptSubmit` also fires for scheduled tasks, background subagent
reports and messages from other sessions, so it does not prove that a person typed anything.
`UserPromptExpansion` fires when a typed command expands. It requires `decide` to be a registered
plugin command. The platform probe of 2026-11-23 proved this headless: the event fires with
`command_name` and `command_args`, a hook can add context, and a block ends the prompt with no model
turn. The `UserPromptSubmit` fallback is therefore not built.

The decision kinds and their choices are [[table:decision-kinds]]; human stops are explained in
[[topic:human-stops]].

## Team use (decision D33; built when the build widens)

Not on the thin slice path. The rule still settles on the clone and starts no network call of its own;
on a team clone the settle, after the grammar and the record's own refusals have passed, reads the
identity from git — the whole preflight, run with no network (D3), whose identity line and the clone
record's `id` are the settlement's person and clone; it is not one git call, and it is not first.
Settling lists the decision as unpublished in the clone record, under the lock it
settles under, and until the remote holds the settlement every reader treats the decision as open.
A settlement whose record write is refused or faults takes its id back out of the list under the
same lock; the id stays listed only where the store already holds the settlement or cannot be read
at that instant (ORCH-572, co-final-product-48-C1-1; co-final-product-48-C2-1): the take-back is
decided by what the store holds, not by the exception's class — the list names no settlement the
store answers it does not hold (a record that cannot be read keeps its listing, and the sweep and
the next sync decide), a write cut off after the replace keeps its id listed however the write's
return was cut short, and a kill between the two writes still leaves the id listed for the next
sweep to take out.
After it has settled, the rule starts a sync as a detached job of its own, keyed by the decision
([[topic:long-commands]]), and returns; the context it gives the model carries the typed note after the
recorded sentence, and says whether the settlement is published yet — "It is being published; nothing
acts on it until the remote holds it. If status still lists it: vsdd sync." — or, when the job could not
be started, says so and names the fallback ([[table:work-claim-checks]], T-SETTLE). Whether a hook may
leave a detached job behind is not proven. If it may not, the next sync publishes the settlement.
