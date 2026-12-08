---
kind: command
id: gate-plan
package: G5
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.5, pipeline.md#2.9.4, BLUEPRINT.md#4.6]
---

# `vsdd gate plan`

Checks the plan; with `--story` checks one story and, when it passes, admits it to the run.

## Syntax

`vsdd gate plan [--cycle <id>]` measures the whole plan; `vsdd gate plan --story <id> --run <id>`
measures one story of the cycle and, when it passes on a fast route of a `feature` run, admits it.

## What it does

The plan gate, "checked in code": "every contract the cycle added or changed is covered by a story
criterion (on a first release that is every contract; on a project with a baseline it is the cycle's delta,
so recovered or already-built contracts need no new story), every criterion traces to a clause, the graph
has no cycle, no story is over the size limit, no placeholder text, every wave has scenarios or a recorded
reason." The checks, in `vsdd.gates.gate_plan.PLAN_CHECKS`: P-VALID (a story file's own validity),
P-APPROVED (the specification set's approval), P-COVER (every contract of the delta — in full scope
every contract of the project, in delta scope exactly those that differ from the base —
the commit the cycle opened on, the first parent of the commit that added the cycle's `cycle.json`,
not the commit that first holds the record — or are untracked, D6, with no fallback to the whole set
when none differ — is covered by a story criterion;
a done story covers only what
it closed after, and a done story whose closure carries no readable `closed` stamp covers nothing; when a
story of the cycle lists the uncovered contract in its `contracts`, the finding's title names the listing
story, its file and the form that cures it — the key, the location, the owner and the category stay),
P-STORY (a cycle on the standard route that holds no story does not pass — the cycle has no story: outline it;
a pass with zero stories cannot stand, for the frame would call the stage `schedule`
done and the plan workflow would skip the outline; a route that plans no story is no finding),
P-CITE (a criterion cites a contract no contract of the project defines; both scopes, so the
fast-route `--story` measure refuses it too; a piece of a criterion heading's parenthesis that is no
contract id answers `P-CITE:not_an_id`, never unknown_contract; the parenthesis holds contract ids
alone, and a criterion that traces to none is headed `### AC-<N>` alone; and the story scope alone refuses
`P-CITE:no_criterion` — a story of a kind with a tests stage that holds no `### AC-<N>` heading at all —
while the whole plan's measure gains no failure by that key), P-GRAPH (no ring in `depends_on`, no dependency
neither in the cycle nor done), P-SIZE
(`points` present and at most 13, the gate's constant `STORY_POINTS_MAX` of `gates.planlib` — the size
the `story` method's step 3 calls the plan gate's size; no configuration key holds it, D8), P-TEXT
(no placeholder text: a body line equal to a
non-heading line of the story skeleton, an `### AC-N` with nothing under it, an empty title, D7),
P-DEMO (a story marked `demo: true` in a project whose `commands.run` is empty — the approved
toolchain file the plan's survey applied included — is a finding for the story-writer: write
`demo: false` or have `commands.run` set first, ORCH-421; both scopes, so the fast-route
`--story` measure refuses it too), P-READY (a readiness lack with no chore story in E-0 meeting
it, D9; at a hub the lack is measured once a `[[repo]]` entry, the chore that meets it carrying
`repo:` with the member's name, and a member the measure cannot read is `P-READY:unmeasurable`
naming it), P-ROUTE and P-ORDER (one
story on a fast route: a `fix` or `chore` kind on `bugfix` and `hotfix`, the story's cycle the
run's, the cycle's `repo-setup` and `toolchain` chores delivered first; and every contract the
change's own story lists belongs to a module the stored change analysis names in `modules`, a
contract's modules being the map's rows whose `subsystem` is the contract's: a contract none of
whose modules is named is one `P-ROUTE:module` finding at the story, its subject the contract,
naming the analysis' file, the contract with its subsystem, the module not named and the ways on
— the analysis redone and the route derived again, the contract out of the story, or the fast
route left; a readiness chore is not judged, nor a story measured in a run that holds the
amendment, whose route command stores no analysis; of two modules that share a subsystem one named
is enough, for the check cannot tell them apart), P-WAVES and P-SCEN (the
stored waves are current, D11, and every wave has scenarios or a reason, D13: the P-SCEN:uncovered
finding names a wave with no hidden scenario — no scenario covers the wave and no later wave's
scenario cites one of its contracts — and its repair is the scenario the product-owner writes for
the wave's uncovered contracts, named by id in the finding). On a fast route it
refuses "a story whose criteria cite a contract outside the approved set", and the green gate fails
a `trivial`-route story whose diff touches a critical module.

The listing story P-COVER names is one that can still cover the contract — not a done story whose
closure closed no later than the contract's last change, and not a story the cycle descoped, whose
file no title names — and where the stories that list the uncovered contract cannot still cover
it, the title names no story's file and says that a draft story of the cycle must cite the
contract. The cover check's titles stay within 160 characters; the form `### AC-<N> (<id>)` stands
whole in them for contract ids of up to twelve characters, and with a longer id that bound can cut
the form, which stands whole in the finding's `observed`. A contract of the cover set whose only cover by the
gate's own rule is the criterion of a story the cycle descoped draws no finding and is named under
`metrics.descoped`
(the key stands only where a name stands): the rule is the gate's own, so the gate names such a
contract also where a delivered story that closed before the contract's last change cites it and
where the contract is retired in its file, which the coverage view does not.

A contract of the delta that the baseline holds is asked a story like every other, whatever the
edit: 1.0 takes no editorial claim, and a specification loop that corrects a delivered contract
with no change of behaviour still owes a story that cites it — a limit of 1.0.

Admission ([[topic:story-admission]]). "With `--story` and a pass it admits the story: records it in the
run record and in a closure (`admitted_by` this run), creates `story/<id>` [...] and the
worktree with the worktree library, under the run's lock. Run again for a story it has admitted, it measures
the gate again, admits nothing new, and returns the same unit when the story still passes" ([[record:run]],
[[record:closure]]; CL-R3 part 3). The result's `metrics.missing` lists the needs of the stored route that
no admitted story answers, a member's need at a hub in the form the readiness item carries
(`<member>: <need>`); a passing gate plan carries the key in both forms — the whole plan's
measure and `--story` after its admission — an empty list when nothing is left. The `--story` result's
`metrics.plan_findings` lists the whole plan's findings that still stand, save what the holdout
wall holds from the story's fixer, each as its key and title,
at most 20; advisory, for the story's pass is its own. What `P-ROUTE:module` cannot decide is
never a refusal: a module map the gate cannot read, and a listed contract whose subsystem no
module of the map carries, each leave one sentence in the `--story` result's
`metrics.route_warnings`, a key that stands only where a sentence does, and the story is admitted
as without it; on a project without a module map the check holds nothing. The commit the branch
is cut from,
and where it is recorded, is the base of [[topic:worktrees]]. A parent may
pass only a unit the tool returned to this run: "every gate and `vsdd story deliver` check that the story is
recorded in the run they are given, that its worktree exists at the recorded path and that its branch
descends from the recorded base, and refuse otherwise."

## Who may call it

"`clerk`; the `story-writer` for `--story`." On a fast route the story-writer's closing command is
`vsdd gate plan --story <id> --run <id>` for each story it wrote, at most 2 attempts.

## Writes

Evidence; with `--story` and a pass, the run record, the admission closure, the branch `story/<id>` and
the worktree.

## Output and failure cases

"Gate result whose findings carry `owner`; with `--story`, also `unit` when it passes"
([[schema:gate-result]], the unit of the story — [[schema:story-unit]]). "A story that fails is named in the
retry note; if one still fails after the last attempt the step is blocked with kind `gate`, and no story is
delivered while one is missing."

## Feature flags (decision D31; built when the build widens)

The gate also applies F-REQUIRE, F-RECORD and F-READY of [[table:flag-checks]], for the whole plan and
with `--story`, so a story cannot be admitted against the project's flag setting.

## Team use (decision D33; built when the build widens)

With `--story`, admission also claims the story ([[table:work-claim-checks]], T-CLAIM).
