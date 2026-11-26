# Resolutions of the review of the widening plan

The integrating step of `rewrite/workflows/widen-plan.js` (Fable), 2026-11-25. One line per finding of
`REVIEW.md`. "Fixed" means the documents in this directory now say it; where the fix also needs a
file this step may not write (`rewrite/STATE.md`, the ledger, the registry, `rewrite/tools/`), the
line says so and `ORDER.md` section 9.1 lists the action. "Needs a person" means the documents carry
a default and the question is in `ORDER.md` 9.6.

What changed in shape: `ORDER.md` kept the order and gained sections 6 (needs inside a wave) and 9
(for the orchestrating session); its table of shared files moved to `SHARED-FILES.md`, its table of
the 86 packages to `PACKAGES.md`, and wave 1's detail to `wave-1/ORDER.md` and `wave-1/paths.txt`.
`ORCHESTRATION.md` kept the procedure; the helper's commands and the trials moved to `HELPER.md`, the
script texts to `SCRIPTS.md`. The helper itself is in `proto/`, corrected and run in a scratch clone.
`additive-files.txt` and `HOLD` are written. 89 units in seven waves, then cutover.

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WP-1 | blocker | fixed | One trunk. `ORDER.md` loses the widening line and the merge of slice commits. A stricter hold than proposed: until the slice is complete nothing of the widening lands, not only the six units named, because `records-locks`, `cycles` and `catalogue` also change code the first real run executes; `unit.sh land` refuses while the file `HOLD` exists. So that the hold delays landings and not building, closed units are replayed one on another above the trunk (the stack) and later units are cut from its top; the story run is made from the stack's top before it lands (`ORDER.md` 1, 3; `ORCHESTRATION.md` 5.1 to 5.3). The user is told (9.6) |
| WP-2 | blocker | fixed | `ORCHESTRATION.md` 5.1: a slice commit is made from the main checkout's own tree, never again from a snapshot, from now on and not only after a landing, since a commit of the plans already moves the trunk; a script that ever commits from a snapshot records its HEAD and refuses when HEAD moved. STATE.md "Commits" is the orchestrating session's to amend (9.1) |
| WP-3 | major | fixed | `ORDER.md` section 6, "Needs inside a wave": each need met as a promise with a cross test, a row, or After. Cross tests live in `next/tests/cross/`, written by the consumer, left out of a unit's own run, first run by `unit.sh check full` on the stack (`ORCHESTRATION.md` 6.1; template section 4; seam 1 adds the directory to pytest's `testpaths`). `e2e-story` moves to wave 4 and `release-tools` to wave 5; `hand-commits` to wave 6, no longer below `team-delivery`; `skills-control` now comes after `rules-order`, which moved to wave 2. The configuration schema is written whole by `config-set`, and `hook-core` fingerprints the spec's whole list, so neither needed a seam |
| WP-4 | major | fixed | Template section 6 takes the findings assigned to the unit in `rewrite/findings/triage/widen-wave<N>.json`. Wave 1's assignment is written out in `wave-1/ORDER.md` section 5 (checked against the ledger: every open finding of its packages once); the triage file itself is the orchestrating session's (9.1) |
| WP-5 | major | fixed | `init-detect` writes `tests/unit/_fresh_repo.py` and may only add functions to `_repo.py` (`SHARED-FILES.md`, `wave-1/paths.txt`). The base of wave 1 is the newest trunk commit that passed every check, `0f52e854` or later, never `db0d655c` |
| WP-6 | major | fixed | The unit is `probes-7`, a probe round run from the main checkout outside `unit.sh`, in `rewrite/spike/probes-round-7/`, without the answered item and with the two legs round 6 left (`wave-1/ORDER.md` 2; `SCRIPTS.md` 4). `PR6-1` to `PR6-3` have owners in the ledger now (B8, H7) and go to the packages of decision D36 when they are registered. `PACKAGES.md` has B8's row refreshed |
| WP-7 | major | fixed | `close-out` is a unit of wave 6 in `ORDER.md` section 4 and `PACKAGES.md`: `widen-fix-open` runs for every `left-for-builder` entry whose package has no unit still to come, from a list in STATE.md; the proofs come after it. The checklist names it |
| WP-8 | major | fixed | `ORDER.md` section 8 names the five chains. `rules-order` starts in wave 2 beside `hook-core` (its needs of the hook core are promises `hook-core` builds), `rules-bash` in wave 3, `e2e-smoke` in wave 4, which leaves the rules chain a wave to spare. `rules-bash` is not split: with that wave to spare, a split would add a unit and gain nothing |
| WP-9 | major | fixed | The rolling window is the rule in both files: a unit starts when its After units have landed (during the hold: are on the stack); a wave is a planning batch and a reading point; places go to the critical chains first. The estimate is recomputed from the window (`ORDER.md` 3, 8) |
| WP-10 | major | fixed | `SCRIPTS.md` 3 names `widen-plan-wave.js` (one workflow a group, at most seven Fable planners, an Opus seam review, a Fable integrator) and `widen-plan-close.js` (an Opus review across groups, a Fable integrator writing the wave's `ORDER.md`, `paths.txt` and `RESOLUTIONS.md`). A seam is a `widen-fix-open` run in a `seam-<n>` worktree, checked and stacked like a unit; seam 2 covers `LITERAL_NAMES`, `NON_PRELUDE_SCHEMAS` and `_mapping_problems` (`SHARED-FILES.md`); seam 1's task is in `wave-1/ORDER.md` |
| WP-11 | major | needs-a-person | The question is first in `ORDER.md` 9.6. Template 5.4.1 carries the default meanwhile: an early block that passes what it cannot read, the limit stated in the rule's spec file, and the plan lists what a stricter answer would change |
| WP-12 | major | fixed | Template 1.4 takes the corpus of ordinary commands (`next/tests/hooks/cases/ordinary-commands.toml`, built by seam 1 from the probe rounds' step transcripts and the lists in the slice's rule tests, extended by the first real run); every unit that reads shell text passes it. The checklist counts a block of a corpus command, or of one of its kind, as on the path of ordinary use |
| WP-13 | major | fixed | `ORCHESTRATION.md` 5.5, "Closing a wave": the story run with its tier per wave, its shell, its caps, and a failure as a `widen-fix-open` run landed before the record commit; no unit is cut from a trunk whose close is red. The cost is told to the user (9.6) |
| WP-14 | major | fixed | `unit.sh sync` takes the mark `conflict` when it stops; the confirmer's diff is `conflict..<the fixer's mark>`; `SCRIPTS.md` 2 gives the fixer's text for a stopped replay (empty generated regions; resolve, then `tools/build.py`, then the checks). Tried in a scratch clone: that diff held the resolution alone |
| WP-15 | major | fixed | Exact ownership is `wave-<N>/paths.txt` (own, hunk, any), disjoint within a wave; `unit_scope.py` holds a unit's changed files against it at `seal` and `land`. Wave 1's file is written and checked against the tree: no path has two owners and none is one the slice is writing. The overlaps named are removed (`baseline`, `lint`, `lint-close`), and while the hook core's owner builds, another unit's only hunk in it is its own rule row |
| WP-16 | minor | fixed | In `proto/unit.sh`: `check` writes each command's output to a file, exits 1 on any red, and records a green full check of a sealed tree as `refs/widen/<key>/checked`; `land` refuses unless that names the commit that would land. Tried, with the other guards (`HELPER.md`) |
| WP-17 | minor | fixed | A unit's findings carry `packages` and `on_slice_path`, which from the widening on means "on the path of ordinary use" (`ORCHESTRATION.md` 4; `SCRIPTS.md` 1); after a landing the session checks each open finding shows in its package's list (5.4). The change to `findings.py` and to STATE.md's instruction are the orchestrating session's (9.1) |
| WP-18 | minor | fixed | `ORCHESTRATION.md` 2: with the sandbox on, the units root moves to the scratchpad or the sandbox is turned off; the readings of sandbox and signing are stated; P1 stays for a Sonnet step and P2 records both in STATE.md |
| WP-19 | minor | fixed | During the hold nothing lands, so no record commit is made before the slice is complete; after it, a record commit is made only when the main checkout holds nothing else uncommitted under `rewrite` and `next` (`ORCHESTRATION.md` 5.1) |
| WP-20 | minor | fixed | In part rejected: unit workflows do run while slice builders work in the main checkout, which is what wave 1 is for. The check that works there is `unit.sh slip <key>` before and after each workflow: a unit's own paths, which nobody else writes, modified or untracked in the main checkout (`ORCHESTRATION.md` 7) |
| WP-21 | minor | fixed | The `multi` survey and checkpoint go to `hub-state`; the `{port}` check to `init-detect` and `doctor`; `status --fix` removing a leftover worktree to `status`; the machine lease is M2's claims (`team-claims`). Lock liveness by process and the marker fallback stay the user's open offer, with the heartbeat as the default (9.6) |
| WP-22 | minor | fixed | The sentence is dropped: hook rows are additive and their order carries no meaning (every selected rule runs; a deadline blocks). `lint-close` sorts them into the order of `rules.toml` once and adds the check |
| WP-23 | minor | fixed | `ORDER.md` uses "closed": done as the checklist defines it, and sealed |
| WP-24 | minor | needs-a-person | Put to the user in `ORDER.md` 9.6; the default is to proceed. `ORCHESTRATION.md` 5.1 states it; STATE.md "Commits" takes the answer |
| WP-25 | minor | fixed | The latency test is left out of every unit's run and of `unit.sh check`, and read alone at a wave's close. A failure the base is not known to have is run once more alone; only one that repeats is the unit's; the other is a finding for the test's owner (`ORCHESTRATION.md` 3; the checklist; the template's environment list). `jobs-rest` takes the `env` test |
| WP-26 | minor | fixed | `docs-contrib` moves to wave 6, the wave after `release-tools`, which now follows `e2e-story`. The second half is rejected: `env start` is story-path code, and rewriting it as one loop before the first real run is what the story-path rule forbids; `jobs-rest` starts when that run has passed |
| WP-27 | minor | fixed | `PACKAGES.md`, "Where this departs from the briefs", states both departures with their reasons. Writing them into the registry is the orchestrating session's (9.1) |
| WP-28 | minor | fixed | `ci` builds B7 alone, in a worktree. R0 is `install-check`, run from the main checkout in a scratch clone of the marketplace repository; it opens no pull request, and the question is in 9.6. Later units add their CI jobs as named hunks (`SHARED-FILES.md`) |
| WP-29 | minor | fixed | Kind K16 in the template: for each rule the spec states as a count, a ratio, a threshold or a condition, a table of worked examples from the spec's sentences with the boundaries, each a test (section 7). The checklist's step 10 works them again by hand |

## The planners' open questions

| Question | Where it stands |
|---|---|
| R0's pull request and the marketplace clone | `ORDER.md` 9.6; default: a scratch clone, the pull request waits |
| Fixtures cut from real projects on a public branch | 9.6; default: synthetic fixtures |
| `ORCH-7` | Answered by the user on 2026-11-25: no guard at the ref in 1.0; `doctor` and `skills-control` build the branch-protection check |
| The shipped-script rule | Decision D36 is being designed with its own packages; they get rows in `PACKAGES.md` and units in the first wave not yet planned. Round 6 answered the probe |
| How many unit worktrees the machine holds | Probe P3; 8 until then, 6 while two slice units build |
| A proof against a real GitHub repository | 9.6; default: the `gh` double |
| Signing | Seen to work unattended in a workflow step; P2 records it for the orchestrating session's shell |
| The units root outside the repository | Probe P1; the scratchpad if it fails |
| Is the Bash sandbox off in the orchestrating session | Probe P2; if it is, the session makes the story runs itself |
| A reviewer's commands under the sandbox | Folded into P1 |
| The list of limits before cutover | 9.6; default: shown to the user |
