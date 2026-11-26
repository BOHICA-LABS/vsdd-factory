# Wave 2: planning groups and what its planners start from

The second wave of `../ORDER.md` (section 4, the table "Wave 2": 28 units). Written by the orchestrating
session on 2026-11-26 to start the planning; the planning close of wave 2 (`../ORDER.md` 9.4, the same
procedure as wave 1) rewrites it with the units' exact paths, the needs inside the wave, the seam and
the stack order, and writes `paths.txt` beside it. Paths are abbreviated as in `../ORDER.md`.

## 1. What the planners plan against

- **The code** is the trunk commit the launch names, with seam 1 on the stack (`U/seam-1`). The units of
  wave 1 are being built while wave 2 is planned and are not on the stack yet. What each of them
  provides is a promise: `../wave-1/ORDER.md` sections 6 (promises P1 to P15, rows R1 to R6) and 9 ("Handed
  to wave 2 and later"), and section 3 of its plan `../wave-1/<key>.md`. A wave 2 plan codes against
  those promises, says which one it planned against, and is corrected for what the unit built before
  its own unit is cut.
- **The findings** a unit takes are its entries of `rewrite/findings/triage/widen-wave2.json`.
- **The fence** from wave 2 on (`../ORDER.md` section 5): step 6 and the first run own the hand-written
  prelude, `TW/`, `WF/`, `E/`, `U/story_ready.py`, the `spikes` rows of `V/config.py`, and the
  story-path rule (`../SHARED-FILES.md`). Step 6's story workflow script is built; its driver is being
  built, and the first real run has not been made.
- **These units wait for the first real run** whatever else is ready (`../ORDER.md` section 3):
  `rules-order`, `jobs-rest`, `origin-manifest`. Each rewrites story-path code or a file of step 6;
  its plan says so and is corrected after the run.
- **Seam 2** stands below every unit that adds a schema (`../SHARED-FILES.md`); the close writes its
  task from the plans.
- **Decision D39** (`rewrite/spec/decisions-later-2.md`) holds the user's answers to the questions of
  wave 1's planning; probe rounds 7 and 8 are platform items 67 to 83
  (`rewrite/spec/topics/platform-proven-5.md`, `platform-proven-6.md`).

## 2. Planning groups

One planning workflow a group, all at once; the close reads across the groups.

| Group | Units | What its seam review looks at |
|---|---|---|
| State | `survey-plan`, `status`, `config-set`, `importer`, `schemas`, `team-core`, `flags-core` | The per-workflow frame of the survey and what each later survey adds to it; the configuration schema with the `[team]` and `[flags]` sections its two consumers read; the seven schemas and who adds a schema after them (seam 2); the stores of wave 1 as each calls them; `C/dispatch.py` and the commands of the group |
| Rules | `hook-core`, `rules-order`, `artifacts-rule`, `spike-bounds`, `rules-secrets` | What each needs of the hook core and of the wave 1 rule units, as promises; the one git-command reader and the one reader of shell text; the fingerprint over every configuration section; the `flag` kind under the artifact rule; rows in the three policy tables and the corpus of ordinary commands |
| Gates | `gate-plan`, `baseline`, `gate-wave`, `wave-checks`, `delivery-pr`, `verdicts-rest`, `jobs-rest` | The schedule and the baseline record as the wave gate reads them; the check table and who adds a row; the host module of `pr` mode and its `gh` double; the evidence lookup and the perimeters; one job loop |
| Agents | `agents-product`, `agents-analysis`, `agents-architect`, `agents-builders`, `agents-support`, `agents-reviewers` | One shared block and one frame for every agent file; the method files two agents list; the tool lists against the wall table; the roster lint as every file meets it |
| Tools | `doctor`, `lint`, `origin-manifest` | The table of checks of `doctor` and who adds a row to it; the lint checks against what every other unit of the wave writes; the seventh product of `tools/build.py` and its `--check` |

Across the groups: the data shape between `survey-plan` and `gate-plan`; the configuration sections of
`config-set` against the fingerprint of `hook-core`; the `flag` kind (`flags-core`, `artifacts-rule`);
the team lines of `status` and `doctor`; `doctor`'s branch-protection lines after `delivery-pr`; the
agent files against `lint` and against the wall table; every unit that adds a schema, a policy row, a
command or a rule row.
