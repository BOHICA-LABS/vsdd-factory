# Wave 3: planning groups and what its planners start from

The third wave of `../ORDER.md` (section 4, the table "Wave 3": 20 units, `spike-walled` among them by
decision D40). Written by the orchestrating session on 2026-11-27 to start the planning; the planning
close of wave 3 (`../ORDER.md` 9.4, the same procedure as waves 1 and 2) rewrites it with the units'
exact paths, the needs inside the wave, the seam if the plans need one, and the stack order, and writes
`paths.txt` beside it. Paths are abbreviated as in `../ORDER.md`.

## 1. What the planners plan against

- **The code** is the trunk commit the launch names. It holds the thin slice, complete (the first real
  story run passed at both tiers on 2026-11-26 and its fix rounds are in), and what has landed of the
  widening: seam 1, `init-detect`, `records-locks`, `catalogue`, `session-rules`, `walls-write`,
  `registers-spikes`, `registers-ideas` and seam 2 of wave 2. No stack stands above the trunk: since the
  hold ended, a closed unit is replayed onto the trunk, checked in full and landed at once.
- **The rest of wave 1** (`gate-guard`, `auto-allow`, `walls-read`, `cycles`, `observe`, `export`,
  `preview`, `ci`) is built or in its last round in a worktree and is not on the trunk. Plan against its
  plan (`../wave-1/<key>.md`, section 3) and `../wave-1/ORDER.md` sections 6 and 9. What the built units
  of wave 1 handed on after their plans were closed is in `../wave-1/LAUNCH-NOTES.md` and in
  `../wave-2/LAUNCH-NOTES.md`, the section "From the builds of wave 1 and the first real run".
- **Wave 2** is being built while wave 3 is planned; of its 29 units only seam 2 is on the trunk. What
  each provides is a promise: `../wave-2/ORDER.md` sections 6 (promises P1 to P30 and P-READY, rows R1
  to R8), 8 (the stack, and the files two units change, in order) and 9 ("Handed to wave 3 and later"),
  and section 3 of its plan `../wave-2/<key>.md`. A wave 3 plan codes against those promises, says which
  one it planned against, lists it under needs, and is corrected for what the unit built before its own
  unit is cut.
- **The findings** a unit takes are its entries of `rewrite/findings/triage/widen-wave3.json`.
- **The fence.** The slice is complete, so the fence of waves 1 and 2 is lifted for the units that own
  those files in this wave: `prelude` the hand-written `workflow-lib/prelude.js`; `story-rest`
  `WF/story.js` and `TW/story*`; each `wf-*` unit its own workflow file and its tests. Still fenced:
  `E/` (the driver, the probe and the fixtures of the real story run, which `e2e-story` and `e2e-smoke`
  take in wave 4). The test project builders keep the rule of `../SHARED-FILES.md` (edited by their owner
  only; a unit builds its own on top). A unit that needs a fenced file changed says in its plan what the
  owner must change, and plans the loud refusal, with its test, that it gives when it meets the case
  meanwhile.
- **The story-path rule from this wave on.** Story-path code is what the story run uses
  (`../SHARED-FILES.md` lists it). The first real run has passed, so the unit that owns such code may
  rewrite it. Three things hold:
  1. A plan lists every statement of story-path code it changes, by file and statement, with the
     story-path test that holds it and passes at the base (section 2 of the plan). The close gathers
     them into this file.
  2. Two units of the wave never change the same statement. Where two change the same file, the plans
     say which is second, and it is cut After the first.
  3. A unit that changes story-path code, a rule, a workflow script or an agent file is run through
     the real story run from its own worktree before it lands (`../ORCHESTRATION.md` 5.3; the
     orchestrating session makes the run). A change that breaks the run is a blocker of the unit.
- **Decisions and platform facts since wave 2 was planned.** D40 (`rewrite/spec/decisions-later-2.md`:
  the user's answers to the 23 questions of wave 2's planning; `spike-walled` is its answer 11). Probe
  round 9 is platform items 84 to 99 (`rewrite/spec/topics/platform-proven-7.md`); where a plan would
  rest on platform behaviour nobody has shown, it says so under open questions as a probe, with what a
  yes and a no change. What the first real runs showed is in the ledger as `E2RUN-1` to `E2RUN-9`: among
  them, a step whose shell does not find `vsdd` ends `blocked`, kind `environment` (`E2RUN-3`), and the
  hook runner puts the plugin's `bin/` first on the path of a `vsdd` call (`E2RUN-9`, built by
  `hook-core`).
- **How units are built here,** which a plan must fit: each in its own git worktree, by a Sonnet builder
  that has only the plan and the files it cites. The machine builds about ten units at once and a
  whole-suite run takes about an hour, so section 7 of a plan names the unit's own test files for the
  builder to run while it works. Cross tests go under `next/tests/cross/` and first run when both units
  are on the trunk. A hook-runner test that is about no rule passes `entries=()`. No builder and no test
  starts a real `claude` session: a stand-in is used, and the orchestrating session makes the real runs.
  The rules of `../wave-2/ORDER.md` section 7 hold for wave 3.

## 2. Planning groups

One planning workflow a group, all at once; the close reads across the groups.

| Group | Units | What its seam review looks at |
|---|---|---|
| State | `survey-build`, `team-sync`, `flags-plan`, `flags-story` | The survey and checkpoint tables of `survey-plan` as each unit adds its rows (the four surveys of `survey-build`, the fetch of `team-sync`, F-FILL of `flags-plan`); the tables of `status` and `doctor` as `team-sync` and `flags-plan` add their lines; `S/commits.py` after `team-core` and `status`; the hunks of `flags-story` in the story gates beside `baseline`'s and in `R/secrets.py` beside `rules-secrets`'; the records `survey-build` shares with `delivery-governed` |
| Gates | `gate-release`, `gate-sweep`, `delivery-governed`, `team-harness` | The check table of `gate-wave` and `G/checks/` as `gate-release` adds to them beside `wave-checks`; the `mutation` row of the baseline; the sweeps against the schemas of `schemas`; the host module and the `gh` double of `delivery-pr` as governed delivery and the two-clone harness use them; the `merge` decision and `awaiting_merge` |
| Rules | `rules-bash`, `origin-verdict`, `spike-walled` | The one reader of shell text and the one reader of a git command (`rules-order`) as `rules-bash` uses them; the rule rows and their order in `H/registry.py` (`script-origin` before `step-results`); the `PostToolUse` wire for `Workflow`; `origin` in the hook context and the caller marker; the walls and the admission store as the walled spike meets `spike-bounds`, `walls-read` and `registers-spikes`; the corpus of ordinary commands |
| Workflows | `prelude`, `story-rest`, `wf-spike-discover`, `wf-spec`, `wf-plan`, `wf-ingest` | The prelude's helpers as every script uses them (`gated()` with `each`, `direct` after a cap, the relay text); stage 2 of `survey.config`; the scenario harness and its stub; what each script asks of the surveys and checkpoints of `survey-plan` and of the agents and methods of wave 2; a spike served inside a run; each new script in the manifest of `origin-manifest` |
| Skills | `skills-control`, `skills-authoring`, `skills-tools` | One frame for every skill file; which commands and workflows each skill starts, and that none starts a workflow on the model's own judgment (platform item 4); the skills' tool lists against the wall table and `auto-allow`; the skill files against the lint checks of `lint` |

Across the groups: the survey rows of `survey-build` against the workflow scripts that call them;
the records of `delivery-governed` against `survey-build` and `story-rest` (`ci_failed`,
`awaiting_merge`); the flag checks against the plan gate, the story gates and the scripts; the list of
run commands of `origin-verdict` against every script and the prelude; the skills against the commands
of `status`, `doctor` and `importer` and against the workflows; every unit that adds a schema, a policy
row, a command, a rule row, a survey row or a workflow script.
