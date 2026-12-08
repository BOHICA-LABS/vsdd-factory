---
kind: command
id: gate-spec
package: G5
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.3]
---

# `vsdd gate spec`

Checks the specification set, or one part of it with `--only`.

## Syntax

`vsdd gate spec [--full] [--only <part>] [--cycle <id>]`. Without `--full` the scope is the delta
where `surveys.plan.plan_scope` answers `delta` (D3): the files changed since the cycle opened —
against the state commit the cycle opened on, the first parent of the commit that added the
cycle's `cycle.json`, whose own diff may hold the record and the cycle's first files together;
the state `HEAD` while the record is not committed; the empty tree when the record sits in the
state branch's first commit — plus the untracked;
a part is one class's files, and its findings' owner is the planner row whose `write` holds it.
A finding under `.factory/holdout/` is printed only to a caller rule R1 admits (D4); the others
are counted in `metrics.walled`, one failure line names who sees them, and the gate fails. At
the close (`vsdd checkpoint spec`) a refusal of the measure is folded the same way: the close
names the holdout folder alone to every caller, and an admitted caller reads the scenario
file's name from `vsdd gate spec --only scenarios`.
Several open cycles need `--cycle`; an unknown part or cycle is a usage error (exit 2).

## What it does

The cross-set check of the specification: one clerk runs `vsdd gate spec` over the whole set, and "fixes by
the owning planner, at most 2 rounds; each fix step ends with `vsdd gate spec --only <part>`, run by the
planner itself, so a failed check is another turn of the agent that has the context". "References between
artifacts are checked for existence by `vsdd gate spec` and at approval, not when a draft is written, so
contracts may name subsystems that the architecture stage has yet to write."

The same cross-set check reappears as the `spec coherence` check inside [[command:gate-sweep]].

The checks are S-VALID (the artifacts library's file checks over the scope, references included)
and S-ITEMS (the tree problems: an item defined twice, a register over its limit); they return
every problem, of every severity. S-METHOD judges every verification property whose method is
`fuzz`, `model-check` or `proof` where its `[commands].fuzz` or `[commands].proofs` or
`[paths].harness` is unset, on the property's own file, and its finding is the architect's.
A problem whose severity is not `error` is a warning: it counts
in `metrics.warnings` and does not fail the gate. With no file in scope the gate answers
"nothing to check" and writes no record. A folder of the scope that exists and cannot be
listed or entered is an S-ITEMS error naming the folder's path and nothing inside it, the flag part
and the parts it cannot hide excluded, and the spec gate's item list then answers that it
cannot be read. A symbolic link in the place of `.factory/specs`, of one of the three spec
folders or of `.factory/holdout` is the same error, named by that folder's path, and its remedy
is to put the folder itself in the link's place; the link's target is not followed, and
`.factory` itself is followed. A link inside one of those folders is read as a link — a link to
a file where it points, a link to a folder never entered — so the files behind a folder link are
no part of the specification set and a scenario behind one gets no review (a limit of 1.0).
A scope that holds no link answers as before.

## Who may call it

"`clerk` for the cross-set check; the owning planner for `--only <part>` after its own fix."

## Writes

"Evidence" ([[record:evidence]]).

## Output and failure cases

"Gate result whose findings carry `owner`" ([[schema:gate-result]]) — the owning role each fix is routed to,
so a failed check returns to the agent that has the context.

## Feature flags (decision D31; built when the build widens)

One more part, `flags`, checks a proposed flag system: F-CHOICE in [[table:flag-checks]].
