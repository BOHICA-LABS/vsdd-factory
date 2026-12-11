---
kind: command
id: story-new-fix
package: G4b
sources: [BLUEPRINT.md#4.9, state.md#2.16, BLUEPRINT.md#4.6]
---

# `vsdd story new-fix`

Writes fix stories in E-0 from blocking findings and admits each with its worktree.

## Syntax

`vsdd story new-fix --wave <id>`, `--verify` or `--maintain`, `--round <k>`, `--run <id>`

## What it does

"Fix stories in `E-0` from blocking findings, each admitted with its worktree as `gate plan --story` does."
Admission is the tool's, not the script's: "a story that does not come from the plan (the one story of a
fast route, a fix story from a gate, a readiness chore) is admitted by the tool ... check[s] the story,
record[s] it in the run and the cycle, create[s] its branch and worktree under the run's lock, and return[s]
the story unit the child `story` workflow needs" ([[topic:story-admission]], [[table:story-kinds]]).

Modes, from the workflows that call it: in `wave`, the fix round inside the gate loop ("Then
`story` as a child for each fix story"); in `verify`, "Blocking findings become fix stories
(`vsdd story new-fix --verify`, which admits each)"; in `maintain`, "writes fix stories for the fixable
findings, at most ten per run, admits each". "With `--maintain` and no open cycle, a maintenance cycle and
its request" — "the tool opens a maintenance cycle (kind `maintenance`, its request written by code from the
sweep findings)" ([[record:cycle]]).

## How the findings are served

The mode is the run's workflow (D8): `--wave` serves a run whose workflow is `wave` and whose
subject is the wave id; `--verify` a `verify` run; `--maintain` a `maintain` run. `--round` names
the origin the fix stories' titles carry (`wave:<W>:r<k>`, `verify:r<k>`, `maintain`) and selects
nothing. A run that is unknown, ended, `multi`, of another workflow or subject is refused.

One finding, one story (D9): a story records what it answers only in `source`, so one for several
findings is not found again after a restart. The findings are the blocking findings of the unit's
rebuilt verdict (`wave`, `verify`), and, for `maintain`, the fixable findings of the run's last
`done` step records whose data is a valid `sweep-data` record, then of the measured sweeps
([[command:gate-sweep]]; each measured check's sweep data as
`local/evidence/sweep/data/<run>/<check>.json`, a [[schema:sweep-data]] record with `run`, `sha`,
`truncated`; a skipped or crashed check has no file); a source that cannot be read answers `ok` false,
exit 1, and nothing is written. The kind follows the finding's owner through the `[[story-kind]]` rows of the shipped
policy table, read, never retyped: `fix` for a finding of category `holdout` and for an owner the
`fix` row names; else the one row whose `implement_agent` is the owner; else the finding is not
served — `finding <key>: owner <o> builds no story kind: a person decides` — and it stays blocking
in the verdict; when nothing is served the command answers `ok` false. The story's criticality is
the finding's severity; the order is severity, then key. The criterion of a finding that names a
command is `commands.<command>` on the integration head; any other finding's is its `expected`,
else its `title`; the regression-test criterion is written only for a kind whose row has
`red_gate` true (Q10). A finding whose key cannot be carried verbatim on the story's `source` line
is answered by that refusal line, never rewritten. `--maintain` serves at most
`maintain.fixes_per_run` less the stories the run admitted.

The advisory hand-over (`wave`, `verify`; ORCH-2356): every fix story written at a call lists,
after its acceptance criteria, the advisory findings of the round that no earlier fix story of the
judged cycle lists, under the heading `## Advisory, fix where cheap`, one line a finding, `<key>
(<severity>): <title>`, with no criterion and no claim owed. A walled finding's line is its walled
key and its severity with the wall's line (`details are inside the holdout wall`) and nothing of
its own. A round with advisory findings alone writes no story, and `maintain` hands nothing over.
The listing never costs the blocking finding its story: a line the story kind's own checks would
refuse is the key and the severity alone; the block lists the longest opening run of its lines
that fits under the kind's own size cap; and where the kind's write-time check still refuses the
text with the block and passes it without, the story is written without the block. Where findings
stay unlisted, the block's last line says how many (`Advisory findings of this round not listed
here: <n>; they stand in the review's own record.`) and the answer's `error` carries one line
beside `ok` true (`Advisory findings of the round not listed in <id>: <n>; they stand in the
review's own record`). A finding counts as handed over once a story of the cycle lists its key, by
its key and severity alone too; an unlisted one is offered to a later round's story. The limit:
where the whole block is dropped for a cause the first two steps do not reach, the same findings
come back unlisted every round while the cause stands, and the answer says so each time.

The cycle (D10): for `wave` and `verify`, the run's; an open maintenance cycle is joined; another
open cycle refuses — `cycle <id> is open: maintain is report-only until it closes`; none, with a
finding to serve, opens the request (`Maintenance fixes of run <id>`), the cycle of kind
`maintenance`, and the run's cycle, in that order, so a kill between the writes is recovered by
running the command again: one request, one cycle, each story once.

A failing [[command:gate-wave]] carries the fix units in its own output, "so no separate `new-fix` clerk is
needed in that case".

## Who may call it

`clerk`.

## Writes

Fix story files, run-record and closure admission entries, branch and worktree per fix story
([[record:run]], [[record:closure]], [[topic:worktrees]]); with `--maintain`, a maintenance cycle and its
request.

## Output and failure cases

The survey object ([[schema:survey]]): `ok`, `error`, `run_id`, `workflow`, `subject`, `cycle`,
`project_dir`, `plugin_root` and the admitted `units`, each with `fixes`, the finding keys it
answers. Exit 0 with `ok` true, 1 with `ok` false, 2 for a usage defect (no mode or two, a
`--round` that is no positive integer or absent where it is owed, an unsafe id). Units
([[schema:story-unit]]); a reserve check applies: "a fix round that does not fit beside the reserve
for the close returns `partial`."

## Feature flags (decision D31; built when the build widens)

With `--maintain` it also writes the cleanup story for a flag whose removal is due, once a person has
approved the removal where the project's setting asks for that ([[topic:flag-lifecycle]]; F-REMOVE in
[[table:flag-release-checks]]).

## Team use (decision D33; built when the build widens)

Each fix story gets its id inside a sync and is claimed when it is admitted
([[table:work-claim-checks]], T-MINT, T-CLAIM).
