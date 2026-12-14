---
kind: command
id: status
package: S2c
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.7, state.md#2.10, packaging.md#2.10]
---

# `vsdd status`

The read-only status report with the exact next command; with `--fix`, the safe repairs and a flush.

## Syntax

`vsdd status [--json] [--wave W]` and `vsdd status --fix`.

## What it does

"The status entry point. Read-only: it computes the report and writes nothing." It "prints the
pipeline status: the same text as the session briefing, plus wave readiness, the lock and its holder ...
computed from the records" — a thin face on the state design's status function
([[topic:status-report]], [[schema:status]]). "With `--json` it gives the same as data."

Three things in order, and it writes nothing:

1. "Checks: the mount; that `factory.toml` and the open closure and decision records parse; `vsdd validate`
   on files changed since the last flush; uncommitted and unpushed state; the run lock and whether its
   holder is alive; jobs left running by an earlier session; spike worktrees against the ledger; raised
   caps and waived files; tracked product files that fall in no path class; a member repository that is not
   cloned."
2. "Reports: the cycle; each unit with its state; the open wave's stories with their positions and computed
   statuses, taken from closure records and evidence; for a cycle that has no plan — a maintenance cycle,
   or a feature cycle on a fast route — its admitted stories, each with its position (`descoped` for a
   descoped closure, finding ORCH-648) and, when its last step is blocked, the step's reason in the
   `--json` row's `reason` key; for a delivery that awaits a merge, the row's `delivery` key reads
   `awaiting_merge` and its `pr` key names the pull request (finding ORCH-600); the text form's line
   names the position alone (finding ORCH-303);
   open decisions with their packets; the lock and its holder; open spikes; problems,
   each with the command that fixes it."
3. "Names the next command."

With `--fix` "it also repairs what is safe to repair, and only then does it write: it remounts the state
directory; releases a lock whose holder is dead; removes spike worktrees past retention and worktrees of
delivered stories; prunes runs, jobs and evidence past retention; clones a member repository that is
missing from the `url` in its `[[repo]]` entry; rebuilds the catalogue cache; and flushes. It never deletes
a tracked file and never changes a decision."

## Who may call it

Read-only form: "Any caller, subject to its wall." "Because it releases locks and removes worktrees,
`status --fix` is not in the read group that every agent holds: the main session and the clerk may run it."
`/vsdd-factory:status [--fix]` is the `status` skill; it "tells the main session to run `vsdd status
[--fix]` and relay the output".

## Messages and failure cases

It answers in all five conditions (P3REQ-13): `legacy` and `unmounted` name `/vsdd-factory:setup` and exit 1; it
exits 2 only outside any project (`none`), on `--fix` with `--wave`, or on a bad option. `--fix` never forces
and mounts nothing in an `unmounted` clone (`init` does); a mount on another branch is a `failed` repair,
with the terminal remedy (D11). The checks are the section table's core rows, 10 s each: `mount`, `records`,
`validate`, `uncommitted`, `unpushed`, `lock`, `jobs`, `spikes`, `caps` (a record file past the byte limit its
`[caps]` row sets), `unclassed`, `counts` (the deferred register, warned past the deferred-item row's `max_files` (40)), `commands`, `toolchain`, `release` (a `release` decision of an open cycle that reads stale, named only
where the status's own next step is the verify workflow — with two cycles open the walk serves the hotfix
first, and the line is then that cycle's alone, its step spelled `run /vsdd-factory:verify cycle=<id>`,
the bare command taking the cycle that is no hotfix (ORCH-2260): the problem
names the commit the cycle was verified at and, at a hub, the hub head the decision is measured by
(RESOLUTIONS-hub.md P2), or, single project, the record's `ref` and the commit the ref names now; its
remedy is `run /vsdd-factory:verify`, which takes an open cycle, so a closed cycle's decision is named
never, and at a hub whose head cannot be measured the check is silent, ORCH-1362) and `hub`
(member repositories are not checked yet); each is silent when clean, and one that cannot measure answers
`check_failed` naming itself — where the error's text names a place at or under the holdout, a caller the
wall does not admit reads `check_failed` with the gate's refusal line, the error's class and the folder
alone, and the remedy that gives the folder its read and search permission again
([[topic:walled-findings]]). The repairs, in order — `mount` first, a mount that cannot be repaired leaves
the rest `skipped` — are `lock`, `story_worktrees`, `spike_worktrees`, `runs`, `jobs`, `evidence`, `tmp`,
`catalogue`, then the flush; every repair observes, then acts, and a proof that fails gives `kept` with the
reason. Later units add a section row apiece: the table is the one extension point. The `survey_build`
section (wave 3) adds the repairs `dead_runs` — it ends a live run older than `state.retain_runs_days`
that no lock entry names, the run itself nor its parent, reading the lock's own record — and
`descoped_worktrees` — it removes the worktree a killed descope left, never forced; its problem
`dead_run` names the run a person may look at. Its `proven` row marks a verification property a
`verify` closure lists under `proven` (survey-upkeep 3.7).

A mount whose pointer `.factory/.git` alone is gone is repaired by `--fix` (the repair `mount` answers `done`
and the condition is `ready` again); with the pointer and the worktree's administrative entry
(`.git/worktrees/-factory`) both gone nothing is left to repair from, and `--fix` answers `failed` with the
terminal remedy `mv .factory .factory.old && git worktree prune && vsdd init`, then copy
`.factory.old/local` to `.factory/local` to keep this machine's run records, which a person runs: the
tool never moves a person's state directory by itself.

On the `partial` condition (broken mount) the briefing names `/vsdd-factory:status --fix`, which remounts,
keeping and reporting the old directory's uncommitted files. It reports "commands not configured" when
`[commands]` keys are unset — every unset key a recovered toolchain line exists for, as its
`vsdd config set commands.<name>` command; "a gate with no command still never reads as a pass". A toolchain file the apply would refuse is `toolchain_refused`: reason (the key and the keys that exist, the file refused whole, D9), file, and the valid
lines' `vsdd config set` commands; in an empty repository (the
minimum's own scoping, [[artifact:toolchain]]) a file short of the minimum's four keys is its own problem,
`toolchain_green_refused`, which `vsdd validate` and
the spec gate's S-VALID carry too; a file that states no command and no path is the absent file's case,
silent here. It reports a waived
cap file count and each missing member repository. A section (`readiness_class_empty`) names
a path class a readiness
chore's method writes in while it holds no glob: the CI chore's `ci`
class where a remote stands and CI is not arranged, and the scaffold's `manifests` class where the
specification is approved and the minimum's scoping holds — before
the approval the minimum names `[paths].manifests`. The `tests` class is named where the
specification is approved, in a single project (ORCH-523): a test file of the project is of the
class source there, the red gate freezes nothing, and the plan lacks the harness until a glob
stands. At a hub the row is silent — a member's class is its `[[repo]]` entry's own `paths` table
(a limit: the harm stands there). A member whose entry carries a `paths` table with no `tests`
glob, as `vsdd init --hub` writes one for a member with no tests folder, is told nothing there,
by this row, by the route or by the surveys of story and wave: its first test file is of the
class source and its red gate freezes nothing. A `[paths].tests` line at the hub's root does
not reach it; that line reaches only a member whose entry carries no `paths` table, as `vsdd
repos split` writes an entry. What reaches it is the `paths` table of its own `[[repo]]` entry,
a person's edit ([[command:config-set]]) (ORCH-2675). While the toolchain file's plan holds the
`[paths].source` line back, a row (`readiness_source_waits`) says so in the plan's own words, where
the project's `[paths].ci` holds a glob as where it is empty (ORCH-997). A class the configuration or the plan
supplies counts as held — a check of the command, not the object. The row starts no network call and
writes nothing: the file reads come first; where neither can stand it asks nothing more; where one
can, the plan's facts over the integration branch's locally tracked files, never fetched.
Its text names the class and why a chore's write is refused there; the fix is the
person's line, `vsdd config set paths.ci '[".github/**"]'`, naming a manifest only where the ecosystem
is known, else the ask to
name the file. The tests row's fix names a glob where a witness stands — a word of the test
command, a trailing slash stripped and a leading `./` read away, naming a folder strictly inside
the root whose compiled glob classes a standing file of it and none outside; a command that names
the folder the source lies in gives that folder's glob, the line the person's to read before it is
typed — else the ask to name the globs. Where the tree holds more than 10,000 files outside
`.git`, `.factory` and `.worktrees`, the fix is the ask, whatever the test command names. After a hard
crash it names `/vsdd-factory:status --fix` (for a terminal, `vsdd lock release`); the lock lapses
after 20 minutes.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. The report gains: every work claim with its person, clone and label, and
which are this clone's (`work_claims`); the outcome of the last sync, with what is unpublished, unknown,
settled after a lost answer and set aside (`sync`); decisions settled here and not yet published, shown apart from those waiting
for an answer; a claim this clone lost, or a story it had begun that another clone holds, or whose
claim names no holder, since the switch or the join — [[record:work-claim]] says which losses the
flush row keeps; the hand commits noticed on the target branch; the lines of the preflight; and a
plugin older than the one that last wrote state. All of it is read from files
([[record:clone]], [[record:work-claim]]). With team use on, `--fix` also runs the sync
([[command:sync]]).

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. The report gains the calls refused because their run was not judged
shipped, by code, with the newest in full and the command to run instead; the launches that could not
be read; and this session's launches (O-REPORT in [[table:script-origin-proof-checks]]).
