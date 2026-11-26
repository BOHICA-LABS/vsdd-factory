# The widening: the workflow scripts

What the orchestrating session writes in `rewrite/workflows/` for the widening, as arguments and as
the text that changes from the slice's scripts. It was section 7 of `ORCHESTRATION.md`; what the
session does before and after a unit's workflow stayed there (section 7). Every step of every script
names its model and effort: Fable plans and integrates, Sonnet builds and fixes, Opus reviews, checks
and confirms, all at extra-high effort. No workflow has ten agents.

`WT` is `args.worktree`, `ROOT` is the main checkout, `KEY` the unit's key.

## 1. `widen-build-unit.js`, from `slice-build-unit.js`

**Arguments.** Required: `key`, `title`, `packages`, `worktree`, `base`, `plan`. Optional: `order`
(default `rewrite/plans/widen/ORDER.md`; the wave's `ORDER.md` and `paths.txt` are named beside it),
`in_flight` (other units and what each owns), `landed_since`, `base_checks`, `outside` (what
`unit.sh scope` printed), `notes`, `start_at` (`build`, `review`, or `fix` with `findings`). The script
refuses a `worktree` that is not `U/<key>`. `UNIT` is `widen-<key>`; finding ids are `WB-<key>-<n>`
(builder), `WR-<key>-<n>` (review), `WR-<key>-C<round>-<n>` (confirmation).

**Text that changes:**

- `WHERE` opens: "You work in one directory: WT. It is a git worktree of the vsdd-factory repository on
  its own branch, widen/KEY, cut from commit BASE, and it holds the whole repository. Nobody else
  writes in it. Every path in this task, your plan, the spec and CLAUDE.md means that path under WT.
  ROOT is another checkout with other people's unfinished work: never read, search, write or run
  anything there. Your shell starts in ROOT on every call, so every command begins `cd WT/next &&` or
  `cd WT &&`, and every Read, Write, Edit, Grep and Glob call names a path that starts with WT/.
  Report paths relative to WT."
- `WHERE` on git: "You may read git (`git -C WT --no-optional-locks status`, `diff`, `log`, `show`). You
  never run a git command that writes: no add, commit, stash, checkout, restore, reset, clean, merge,
  rebase, branch, worktree or push. Your work is uncommitted until the orchestrating session commits
  it, so nothing you delete can be brought back. The one exception is the mark command."
- `SHARED_TREE` becomes: "Other units are being built at the same time, each in its own worktree:
  IN_FLIGHT. You cannot see their work. The checks passed on your base commit (BASE_CHECKS), so a
  failure you see is your own, with one exception: a test that fails in a full run and passes when you
  run it once more by itself failed under the machine's load; report it as a finding for the package
  that owns the test and go on." Then `ORCHESTRATION.md` 6.1 and 6.2 in the second person.
  `foreign_failures` and the sentences about waiting and running again go.
- `CHECKS`: the commands of `ORCHESTRATION.md` section 3 with WT, the rule about `uv`, when to run
  `tools/build.py`, and "Do not run `rewrite/tools/findings.py`, `gen_packages.py` or
  `sections.py --write-index`. Your pytest line leaves out `tests/cross/` and the latency test; a cross
  test you write is read by the reviewer and first run when your unit is stacked on the other."
- `RECORDS`: the same two files under WT. Each finding also carries `packages` (the package that must
  settle it) and `on_slice_path` (true when it is on the path of ordinary use, as the checklist defines
  it). In place of the ledger build: "Check that both files parse:
  `cd WT && python3 -B -c 'import json,sys; [json.load(open(p)) for p in sys.argv[1:]]'` and the paths."
- New, for builder and fixer: "When your work is on disk and your checks have run:
  `cd WT && sh rewrite/tools/unit.sh mark KEY <label>` (`built`, `fix-1`, `fix-2`). Return the commit
  it prints as `mark`. If it fails, return an empty mark and say why; try no other git command."
- Reviewer, added: "What the unit changed is `git -C WT diff BASE <built.mark>`. A changed file outside
  the unit's lines in its wave's `paths.txt` (OUTSIDE lists what the helper found), and any sign that
  an agent read or wrote under ROOT, is a finding." With an empty mark it is told
  `git -C WT status --short` and `git -C WT diff BASE`. Its scratch copy is made as in
  `ORCHESTRATION.md` section 3; its steps come from `REVIEW-CHECKLIST.md`. With `start_at: review` the
  builder's account is "not available; rely on the diff".
- Confirmer, added: "What this round's fixer changed is exactly `git -C WT diff <previous mark>
  <fixed.mark>`. Read all of it, not only the lines the findings name."

**Returns,** added to today's: the builder's `mark`, `needs` (`{from_unit, what, blocking}`),
`foreign_defects` (`{id, file, package, blocking}`), `cross_tests` (the files written, not run) and
`blocked`; the fixer's `mark`; and from the script `worktree`, `base`, `marks`, and
`record_files.outcomes` in written order.

## 2. `widen-fix-open.js`, from `slice-fix-open.js`

**Arguments.** Required: `name`, `about`, `key`, `worktree`, `base`, `findings`. Optional:
`landed_since`, `notes`, `stopped_sync` (`{onto}`). `WHERE`, `CHECKS`, the mark (`<name>-1`,
`<name>-2`) and the scratch copy change as in section 1. The sentence about step 3's `ORDER.md`
becomes "Change only the files the findings concern, their tests, and files the wave's `paths.txt`
gives unit KEY; for a file another unit owns, mark the finding not-fixed and say what its owner must
do." The first confirmer's diff starts at HEAD, because the orchestrating session sealed before the
launch. It also returns `marks` and `record_files`.

**For a stopped replay** (`stopped_sync`) the fixer is told: "A replay of this unit onto ONTO stopped
on conflicts. `git -C WT diff --name-only --diff-filter=U` lists the files that hold markers. The
generated regions of `workflow-lib/prelude.js`, of the workflow and toy files and of the agent files
are empty and staged, so `tools/build.py --check`, `tools/check.py` and the node tests fail until
`tools/build.py` has run, and it cannot run while a file it reads holds markers. So: first resolve
the hand-written conflicts, keeping the behaviour of both units (each finding names both plans);
then run `tools/build.py`; then the checks. Never run a git command that continues or ends the
rebase." Its first confirmer's diff is `git -C WT diff refs/widen/KEY/conflict <fixed.mark>`: the
resolution and nothing else. Neither the mark before the replay nor HEAD gives that (seen: the one
shows the unit below as the fixer's work, the other the unit's whole change).

It serves: a further round on a unit before it is stacked; a red level of a stack; a stopped replay
(afterwards `unit.sh continue`); a foreign defect in landed code and a failure of a wave's close (in
a new worktree `fix-<name>`); a seam (in `seam-<n>`, with the seam's text as its findings); the
runs of `close-out`. Its args are saved under `launch/` too; after it, save the result,
`unit.sh seal`, triage.

## 3. Planning: `widen-plan-wave.js` and `widen-plan-close.js`

On the model of `slice-step-4-plan.js`. A wave has more plans than one workflow may have agents, and
more text than one reviewer reads well (26 plans of up to 28 KB), so a wave is planned in groups cut
by shared surface: the state stores; hook rows and the hook core; the gates; agents and methods;
configuration and schemas; workflows; operator tools.

- **`widen-plan-wave.js`** `{wave, group, units, read_first}`, one workflow a group, all groups at
  once. At most seven Fable planners, one a unit, each writing
  `rewrite/plans/widen/wave-<N>/<key>.md` to `UNIT-TEMPLATE.md` from `ORDER.md`, `SHARED-FILES.md`,
  the wave's `ORDER.md` and `paths.txt` as far as they exist, and the findings assigned to the unit
  in `rewrite/findings/triage/widen-wave<N>.json`. Then one Opus seam reviewer reads the group's
  plans in full, against each other, the shared-file rules and the code at the base. Then one Fable
  integrator corrects the plans and returns, in under 4 KB: each unit's files, the interfaces the
  group provides to and needs of other groups with their signatures, its new shared names, its needs
  inside the wave, and its open questions.
- **`widen-plan-close.js`** `{wave, groups}`, once the groups have returned. One Opus reviewer reads
  the groups' returns and, in the plans, the sections 3 and 4 that meet across groups. One Fable
  integrator corrects the plans and writes the wave's `ORDER.md` (the units, each need inside the
  wave with its exact promise, the text of the wave's seam), `paths.txt` (exact, disjoint, with the
  sanctioned hunks and each unit's spec files), `RESOLUTIONS.md`, and the assignments for the next
  wave's triage file. It changes `ORDER.md` itself only to move a unit, and says so.

The planners plan from the code on the trunk and the stack's top, and are told which units of the
wave before are still in flight; their plans are corrected for what those built before a unit is cut.

## 4. Work that is not a worktree build

A probe round (`probes-7`, `widen-probes-7.js`) and the install check (`widen-install-check.js`) run
from the main checkout on the model of `slice-probes-6.js`: a Sonnet prober or builder, then an Opus
check that reruns what matters and corrects the account. They start headless sessions from a shell
outside the Bash sandbox, work in a scratch directory outside the repository, and write only their
own folder under `rewrite/spike/`, which a worktree unit may not. Their findings enter the ledger as
a probe round's do, and their corrections to the platform record go through `spec-fix-open.js`.
`widen-install-check.js` clones the marketplace repository into its scratch directory, builds the
workflow file there, runs its commands with a clean `CLAUDE_CONFIG_DIR`, and leaves a patch and the
record of the trial; it pushes nothing and opens no pull request.
