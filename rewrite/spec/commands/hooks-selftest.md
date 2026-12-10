---
kind: command
id: hooks-selftest
package: H9
sources: [BLUEPRINT.md#4.9, hooks.md#2.13, hooks.md#2.14]
---

# `vsdd hooks selftest`

Runs every gate's blocking case through the installed launcher and confirms it blocks.

## Syntax

`vsdd hooks selftest`

## What it does

"Run every gate's blocking case through the installed launcher and confirm exit 2." Used by "`vsdd doctor`,
CI". The launcher cases are each gate's shipped case: the gate module's own `SELFTEST_CASES` — each a
code, a payload and the files of a temporary case project, with `{root}` for the project — or, when
the module defines none, the gate's row of the runner's shipped `SELFTEST` table, which holds the
fenced slice rules' three (`merge-guard`/`commit_on_guarded`, `tests-first`/`no_red_evidence`,
`step-results`/`not_shipped_run`). Each case runs through `sh py/launch.sh hook <mode>`, asserting
on "the exit code, stdout and stderr, which is exactly what Claude Code sees". "`vsdd doctor` ... should run
`vsdd hooks selftest` and the exact launch command, instead of comparing uv version numbers."

"There is no `vsdd hooks canary` and no exit code 3": [[command:doctor]] instead confirms liveness through
its own caller marker ([[topic:caller-identity]]).

## Who may call it

Operator tool (Main session); one of the commands that work outside an initialised project
([[topic:command-conventions]]).

## Output, exit behaviour and failure cases

One `PASS`, `FAIL (status, detail)` or `NONE` line a gate — the `FAIL` line carrying each case's own
detail, so the cause (the emergency switch included) is named in the text. The detail passes through
the event log's redactor and shares its limit ([[topic:event-log]]). Then
`selftest: <n> of <m> gates confirmed`; `--json` carries `launcher`, `cases`
(`{rule, code, status, detail}`) and `uncovered`, beside the two summary keys `confirmed` and
`gates` (integers: how many gates confirmed, of how many the run covered; `selftest()`'s own dict
holds the per-gate statuses under `gates` as a list). Exit 0 when every
case blocks and no gate is uncovered. A case that does not block (`not_blocked` — naming
`VSDD_FACTORY_HOOKS=off` when that is the cause — `wrong_block`, `launch_failed` or `timeout`) is a
failure of the installation, which `vsdd doctor` surfaces; so is a gate with no case (`NONE`,
`uncovered`) and a gate whose module cannot be imported or whose `SELFTEST_CASES` are malformed (one
`launch_failed` case, never a crash of the command). The launcher itself unreadable, no `sh`, or no
temporary directory is a usage error (exit 2). Case projects are `tempfile.TemporaryDirectory`
objects of the call and nothing is left behind.
