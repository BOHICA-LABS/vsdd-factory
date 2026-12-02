# Seam review: wave 5, group Proof and tooling (`release-tools`, `origin-proof`)

Written 2026-12-02 by the group's seam reviewer. Read in full: `release-tools.md`, `origin-proof.md`,
`../SHARED-FILES.md`, `../ORDER.md` sections 4 and 6, `ORDER.md` (this wave; its planning-groups row for
this group), and the code at the trunk commit `df1669a3` where a seam was in doubt. `paths.txt` does not
exist yet for this wave, so the fence is read from `ORDER.md` 1.1 and its "Closed to all" list. Read
alongside: `../wave-4/e2e-smoke.md` 3.2 to 3.4, `../wave-4/RESOLUTIONS-e2e.md` 3.2 and section 5,
`../wave-4/origin-report.md` 3.1, `SP/packaging/{plugin-release,proof-script-origin,plugin-manifest,
cutover-steps}.md`, `SP/tables/script-origin-proof-checks.toml` (O-DRIVER, O-FACTS), and the ledger entries
both plans claim. Paths are abbreviated as in the plans (`PB`, `RN`, `CO`, `CK`, `RY`, `C` and so on).

**Verdict.** The two plans do not collide on any file, and their split of `D36-20` agrees. The
`TESTED_THROUGH` line and the `C tested` command line also agree. They do not fit together yet. One
blocker means every release would fail at `tested`. Eight majors are behaviour of the joined release
pipeline that neither plan states, or that the base code contradicts. Each has a bounded fix; none needs
the units re-planned from scratch.

## Findings

### WG5-proof-1 (blocker): `C tested` fails every release on origin-proof's own artifacts

*Plans: origin-proof, release-tools.* `C tested` reads "every `run.json` and `report.json` below with a key
`claude_version`" and exits 1 when one "is no `d.d.d`" (origin-proof 3.4). Its own `rn::tested` holds
`""` as 1. The probe and the facts run each session through `PB.run_attempt` (3.2, D2), not through
`run.main`. The first write of a run directory's `run.json` is therefore `PB._run_record`'s default
(`tests/e2e/probe.py:1417-1422` at the base). That default holds `"claude_version": ""`. Only `run.py`'s
`_refusal_problems_early` fills the key (`run.py:322-326`), and the probe never calls it. Nothing in
origin-proof's plan seeds the key. The artifact `e2e-origin-<leg>-<os>` uploads the whole `--dir`, its
`<name>.<try>/` run directories included. The same goes for `e2e-conformance-<os>` on a dispatched
release. So `release.yml`'s `tested` job (release-tools 3.3) downloads at least one `run.json` with an
empty version and exits 1 on every release, however the versions compare. Neither unit's tests can see
this. `rn::tested` builds its trees by hand, and `xo` is described only as "a tree as the download leaves
it".

**Resolution.** origin-proof: the runner writes `claude_version` (the version it measured for the report)
into each run directory's `run.json` before that directory's first session, as `run.py` does. `rn::tested`
gains a case over a directory that a scripted `C probe shipped` wrote itself, with the constant set to the
stand-in's version, and expects 0. release-tools: `xo` builds its tree from a scripted run of the real
runner and a story tier directory laid out as `tier.py` writes it. Do not relax the rule that `""` fails:
an empty version must still fail.

### WG5-proof-2 (major): `C tested` must not inherit the probe's refusals; the `tested` job installs no Claude Code

*Plans: origin-proof, release-tools.* origin-proof 1.4 R1 refuses the command with exit 2 for several
cases: `claude` missing or under the floor, build drift, no `workflows/spike.js`, a non-empty `--dir`, and
no `tmux`. Nothing says these rows are for `probe` and `facts` only. release-tools' `tested` job is "the
sync; download; `C tested`", with no Claude Code installed and no Node. If a builder applies R1 to every
subcommand, `tested` exits 2 on every release. The developer machine where `xo` and `rn::tested` run has
`claude` on its `PATH`, so neither test sees this.

**Resolution.** origin-proof 3.4: `tested` reads only the artifacts and `CO`, and refuses nothing of R1.
It starts no `claude`, no `tools/build.py` and no `node`. `rn::tested` and `xo` run it with a `PATH` that
holds no `claude`.

### WG5-proof-3 (major): the version comparison races the Claude Code that CI installs

*Plans: release-tools, origin-proof.* `prepare` writes `TESTED_THROUGH` from the releaser's local
`claude --version` (release-tools 3.1). Every job of `e2e.yml` installs whatever `install.sh` gives at run
time (`e2e.yml:46`: `curl -fsSL https://claude.ai/install.sh | bash`, no version). origin-proof's jobs copy
those steps. `C tested` demands equality. Claude Code ships often. A release therefore fails at `tested`
whenever a new version lands between `prepare` and the merge's run, or whenever the releaser's local
channel differs from the installer's default. The only remedy is another `prepare` pull request, which
can race again. No remedy is printed either: origin-proof 3.4's remedies cover no tmux, `--dir`, total and
the empty constant, but not exit 1. The spec (`plugin-release.md`, D36 section) only asks that the release
fail when the versions differ. The base already shows the install can be pinned: `ci.yml:95` runs
`install.sh | bash -s "<version>"`.

**Resolution** (a question for the orchestrating session, and for the user if it changes the D36 text).
Option (a): when `e2e.yml` is called, it installs the version the checked-out `TESTED_THROUGH` names, and
keeps the newest on `schedule` and dispatch. This needs one hunk above the marker (`e2e-story`'s file) or
an input of `workflow_call`, sanctioned in `paths.txt`. Option (b): keep the race, and `C tested`'s exit 1
names the remedy: update Claude Code to `<found>`, run `tools/release.py prepare <v>` again, or dispatch
with `skip_e2e`. Under (b), release-tools' `PR` text states the race as a limit.

### WG5-proof-4 (major): a release started by dispatch also runs `conformance` and `smoke-macos`

*Plans: origin-proof, release-tools.* origin-proof gives `conformance` "the `if` of `smoke-macos`", which
is `github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'` (`e2e-smoke.md` 3.4). In
a called workflow `github.event_name` is the caller's. A `release.yml` started by dispatch (the path that
carries `skip_e2e`) therefore also runs `conformance` on both systems and e2e-smoke's `smoke-macos` inside
its `e2e` job. A release started by a push runs neither. A failure in either stops the dispatched release.
That includes a fact the page says "only records" and the unproven `reload`. O-FACTS's `runs`
(`script-origin-proof-checks.toml:91`) is "weekly ... and on demand", not in the release.
`RESOLUTIONS-e2e.md` section 5 handed this exact point to release-tools ("a release started by dispatch
runs it too"), and neither plan answers it. The `e2e-conformance-*` artifacts then also enter `C tested`
(see WG5-proof-1).

**Resolution.** origin-proof: `conformance`'s `if` excludes a call from `release.yml`. In a called
workflow `github.workflow_ref` names the caller, so for example
`(github.event_name == 'schedule' || github.event_name == 'workflow_dispatch') &&
!contains(github.workflow_ref, '/.github/workflows/release.yml@')`. `lw::jobs` holds that `if`, and the
same change to `smoke-macos` is written as a finding for E1. Alternatively the group accepts the behaviour,
and release-tools' `PR` text and `wf::call` state which jobs a dispatched release waits on.

### WG5-proof-5 (major): every release waits on probe legs that have never run in CI

*Plans: origin-proof, release-tools.* The `origin` job has no `if`. Every release runs all nine legs,
including `interactive` on Linux and macOS and `background`, and a failure stops the release. Only
`skip_e2e` gets past it, and that drops the story tier too. Neither plan states this dependency, and
release-tools' open question 4 names only the artifact download. The orchestrating session's runs
(origin-proof section 8) are on this machine, already signed in and set up. CI starts from an empty
`CLAUDE_CONFIG_DIR` with the key in the environment. An interactive session there is likely to show
first-run screens (onboarding, the approval of a key found in the environment) before the trust dialog
that `TRUST_TEXT` and `TRUST_KEYS` answer, so `READY_TEXT` may never come ("a miss fails the leg", 5.4).
Separately, each `origin` job has a 60-minute limit (G1), and `C probe` has no bound in minutes. Legs 6
and 7 take two or three sessions of up to 15 minutes each, with one retry. That can exceed 60 minutes, and
then the job times out before the report is written. The story tier passes `--within 50` for this reason
(RE 3.4). Open question 3 (no `default` permission mode in 2.1.333) would also stop every tier.

**Resolution.** origin-proof:
- Prepare the CI config for the interactive leg, or report the leg "not measurable" with a named cause.
  State one dispatch of `e2e.yml` after X3 and before X5 as the probe that first shows CI's screens.
- Add a total bound (a `--within`) under the job's 60 minutes, and test it in `rn::bounds`.

release-tools: `PR` and `CP`/X5 name the `origin` job among what a release waits on.

### WG5-proof-6 (major): `prepare` of any version after 1.0.0 breaks the static check

*Plan: release-tools.* `tools/check.py:265` (`plugin_manifest`, a registered check) asserts
`manifest["version"] == "1.0.0"`. The spec says the field is "changed only by a release pull request"
(`plugin-manifest.md`, `version`). `prepare 1.0.1` writes `"version": "1.0.1"`. The version pull request's
CI (`static`) and `release.yml`'s `verify` then fail, so no release after 1.0.0 can be made. `CK` is
closed to all, and release-tools neither hands this on (no RT finding) nor proves `prepare` against the
registered checks. `rl` runs on scratch repositories only.

**Resolution.** release-tools writes a finding for `tools/check.py`'s owner (`lint-close`, B6/B1). The
change: `plugin_manifest` holds `version` to `x.y.z`, tied to the changelog's newest heading by L-DOC.
release-tools also adds a test: in `LY`'s tree, run `prepare 1.0.1`, then the check `plugin_manifest`. It
is an expected failure that names the finding until the hunk lands, so the failure stays visible.

### WG5-proof-7 (major): two registered checks skip their spec half silently after X3, so `x3::registry` proves nothing for them

*Plan: release-tools.* `spec_literals_are_the_generated_set` (`tools/check.py:1190`) and
`checkpoint_calls_match_the_signature` (`:1272`) read `NEXT.parent / "rewrite" / "spec"`, not `SPEC_DIR`
or `design_path`. Both skip that source when the directory is absent. As after X3 the spec stands at
`NEXT / "rewrite" / "spec"`, so both checks read nothing of it and still pass. release-tools'
`x3::registry` ("the registered checks pass as after X3") therefore passes for these two without measuring
them. Its `WB-ci-2` outcome says every read moved, but the finding's resolution requires that "nothing is
skipped or weakened". release-tools' readers search covers tests, not the bodies of `CK`'s checks.

**Resolution.** release-tools writes a finding for `lint-close`. The change: both checks read through
`SPEC_DIR`, and before X8 they fail with "cannot measure" when the spec is absent (their form after X8 is
stated). `x3::registry` plants an offending `S_` name and a malformed `vsdd checkpoint` call in the
layout's spec and expects each check to fail. Until the hunk lands, the plan records that this is an
expected failure.

### WG5-proof-8 (major): the stored verdict is written to "the last entry", but e2e-smoke shares one `run.json` between two children

*Plan: origin-proof, against e2e-smoke (wave 4).* origin-proof's `PB` hunk writes `origin` on "the last
entry", re-reading `run.json` after the block `if attempt.records:`, which takes
`record["attempts"][-1]` (`probe.py:330`). Its 5.2 states "`run.json` has one writer at a time". That
holds for the story tier and the probe. It does not hold for e2e-smoke probe 10: `second` shares `first`'s
run directory, and `first` is stopped once `second` has ended (`e2e-smoke.md` 3.2, 3.3; its test
`rn::shared_dir`, "two attempts in one directory"). The two children each append, then read, modify and
write the whole file. The interleaving matters. If `first`'s append lands between `second`'s append and
its `origin` write, `second`'s verdict goes onto `first`'s entry. A whole-file write can also drop the
other child's key. `every_session` then reads `not_stored` and fails probe 10, or judges a session by
another session's verdict.

**Resolution.** origin-proof: choose the entry by its `n` (and `session_id`), not by `[-1]`. Better,
compute the verdict before the entry is appended and write it in the same write. `od::stored` gains two
writers in one directory. Write a finding for E1 about the lost update of the shared `run.json`.

### WG5-proof-9 (major): origin-proof cannot be built without hunks the close has not sanctioned

*Plans: origin-proof (and release-tools).* `ORDER.md` 1.1 opens only a few things to origin-proof:
`E/legs.py::LEGS`, the `conformance` line of `test_tier_refusals`, `SM.runner.EVERY_SESSION`, one
conformance job below `e2e.yml`'s marker, and `TESTED_THROUGH` in `CO`. The other files are closed. The
unit's core sits in hunks outside that list:
- O-DRIVER's one caller in `PB.run_attempt`, the option `extra_argv`, and the public `command` and
  `environment`;
- `LG.probe_for` (changed);
- `RN._print_report` (changed);
- `U/test_origin_manifest_install.py` (changed);
- a second job, `origin`.

The plan lists them as "asked of the close" but plans no fallback. Without them O-DRIVER has no caller,
and `D36-13` cannot be built. `paths.txt` does not exist. In release-tools' report, `next/tools/build.py`
appears under `files_extended`, but it is closed to all (`ORDER.md` 1, the fence); the plan itself treats
it as asked, with a fallback.

**Resolution.** The close writes origin-proof's hunks into `paths.txt` before the cut (file, owner
`e2e-story` or `origin-manifest`, unit, hunk), including WG5-proof-8's change to the same statement, and
amends 1.1 to two jobs. release-tools' two closed hunks (`BD::build`'s guard, `TW/universal.test.mjs` test
`6b.`) are either sanctioned or recorded as "fallback built", and `build.py` comes out of its
`files_extended`.

### WG5-proof-10 (minor): the shape of `e2e.yml` that release-tools needs has no cross test

*Plans: release-tools, origin-proof.* release-tools needs two things of origin-proof by name only (4.2,
third row): `e2e.yml`'s jobs below the marker take no input and no secret but `ANTHROPIC_API_KEY`, and
their artifacts are named `e2e-*`. origin-proof's `lw::jobs` holds its own names, and release-tools'
`wf::call` reads only the declared secret. If the artifacts were named outside `e2e-*`, they would drop
out of `C tested` without any error, which would still pass on the story tier's files alone.

**Resolution.** release-tools' `xo`, or a second cross test of its own, reads the joined `e2e.yml`. Every
job below the marker must read only that secret and no input, and every upload that holds a
`claude_version` must be named `e2e-*`.

### WG5-proof-11 (minor): one line form held twice, and no rule against pinning its value

*Plans: release-tools, origin-proof.* release-tools' `TESTED_RE` (3.1) and origin-proof's `lw::line`
(3.5) each define the form `^TESTED_THROUGH = "(\d+\.\d+\.\d+)?"$`. `prepare` changes the value on every
release. origin-proof already needs a light-round hunk for the tests that pin a message with the constant
empty. No rule says that no test pins the value, so the next `prepare` can break whatever test pins the
value the light round set.

**Resolution.** Give the form one home (`release.TESTED_RE`, with `xo` tying `lw::line` to it once both
units are on one tree). `lw::line` also fails when a file under `tests/` spells the constant's current
value.

### WG5-proof-12 (minor): `D36-13` is recorded `fixed` while part of it is handed on

*Plan: origin-proof.* The ledger's resolution says the attempt passes only when O-DRIVER passes, for the
story tier, the proofs and the probe. origin-proof does not count O-DRIVER in the default leg (D3) and
hands that to E2 as OP-2. The proofs' drivers belong to `proof-drivers` (wave 6).

**Resolution.** Record the outcome as `left-for-builder`: "Built here: parts 1 to 7 for the six legs, the
smoke tier and the probe; remainder: OP-2 (E2), the proofs' drivers (`proof-drivers`)".

### WG5-proof-13 (minor): two jobs of `release.yml` lack setup that the hosted runner needs

*Plan: release-tools.*
- `tag`: `claude plugin tag ... --push` makes an annotated tag (fact 1), which needs a git identity.
  GitHub-hosted runners configure none. Fact 1 was run on a machine that has one.
- `verify`: it runs `uv run --no-sync python tools/check.py` whole, which includes the `node --test`
  workflows tier (`check.py:1642`). Its steps name no `setup-uv` and no `setup-node` from `.nvmrc` (24).
  `ci.yml`'s `static` job sets both up.

**Resolution.** `tag` sets `git config user.name` and `user.email` (the Actions bot) before tagging, and
`wf::graph` holds that. `verify`'s steps are `ci.yml` `static`'s. Add both to open question 4's X5 probe.

### WG5-proof-14 (minor): origin-proof's new fixtures must not trip `build.py`'s marker guard

*Plan: origin-proof.* `BD::build` scans every `.js`, `.json`, `.md` and `.py` file under `next/` for the
stamped prelude markers (`build.py:868-896`). Some new files may be saved copies of a shipped, stamped
script: the evidence fixtures `U/fixtures/origin_proof/**` (saved copies of items 63 and 65) and the
facts plugin's files. Any such copy fails `build_is_current`. The plan says nothing about it.

**Resolution.** State that no fixture holds a stamped marker: a saved copy of a shipped script is cut
with its stamped region replaced, as `TW/harness.mjs` strips it. `lw` or `pf` greps the new fixtures.

### WG5-proof-15 (minor): the X3 layout that release-tools proves is not the one the written step makes

*Plan: release-tools (finding for CO2).* `cutover-steps.md` X3 says `git mv next/* .`. A `*` glob does
not match dot-entries, so `next/.github/` (with `release.yml`, `e2e.yml` and `ci.yml`), `next/.nvmrc` and
other dotfiles would stay under `next/`. The old root workflows are deleted with the old tree. `LY`
copies every tracked file of `next/` to the root. So `x3` proves a layout the written step does not
produce, and `RY` would not be the root's `release.yml` at X4 and X5.

**Resolution.** release-tools writes a finding for CO2: X3 moves the dot-entries too, or names them.
`LY` keeps its copy, and its docstring names the step it models.

### WG5-proof-16 (minor): open question 3 of release-tools would couple the two units

*Plans: release-tools, origin-proof.* Today D1 (fill at X8) keeps the units independent. If the
orchestrating session instead commits the copy now, every unit that edits a page in the six listed
directories must run `fill.py --write`, outside its own lines. origin-proof edits
`packaging/proof-script-origin.md`, which is one of those pages, and its plan has no such step.

**Resolution.** If option 3 is taken, `paths.txt` gives every spec-editing unit of the wave the line
`* any next/tests/design/*`, and origin-proof's section 8 gains the fill step after its `PSO` edit.

## What fits

- **Files.** No file is written by both units. release-tools touches nothing of origin-proof's: not `CO`,
  not `e2e.yml`, not `E/`. Its read moves (about twenty test files) do not overlap origin-proof's landed
  files. Its read list matches a search of the base for paths built from `rewrite/spec`.
- **`D36-20`.** origin-proof: the constant, its form, the comparison `C tested` and the report's version.
  release-tools: `prepare`'s step, `release.yml`'s `tested` step and the `untested` line. Only
  `origin-proof` compares versions, so the seam keeps one comparison.
- **The command.** release-tools calls `uv run --no-sync python -B tests/e2e/origin/run.py tested
  --artifacts e2e-artifacts`, which is origin-proof's form. Both use exit codes 0, 1 and 2 with the same
  meanings.
- **The line.** Both state the line `TESTED_THROUGH = "<v>"` with the same regex. origin-proof's comment
  hunk adds no second matching line. The `__all__` line and `install()` do not match at column 0.
- **The story artifacts.** `e2e-story-<leg>` holds `<leg>-<n>/run.json`, whose `claude_version` the
  driver fills (`run.py:322-326`). Its `attempt-*/report.json` has no such key, so it is skipped.
- **Interfaces at the base.** Those origin-proof reads as built all exist at `df1669a3`:
  `probe.run_record`, `is_survey_payload`, `project_slug`, `run.claude_version`, `build_drift`,
  `plugin_source`, `MIN_CLAUDE_CODE`, `launches.read`, `workflow_manifest.{read,text_digest,entries_for,
  render,install_report,SKIP_VARIABLE}`, `events.events_dir_for`, `runs.runs_list`, `spikes.spikes_list`,
  `story.SPIKE_TOOLS`. Those release-tools reads also exist: `CK.{design_path,DESIGN_DIRS,CheckError,
  _run_registry}`, `importer_layouts.{legacy_project,run_import}`, `state.mount.detect`,
  `shipped_lint.{dead_word_problems,changelog_problems}`, `test_ci_workflow.{load_ci,general_problems}`.
- **origin-report's promise.** `origin_report(root, *, events_dir, session_id="")` with `refused`,
  `codes[].code`, `newest.start` and `launches.judged_shipped` matches `origin-report.md` 3.1.
- **Lint for jobs below the marker.** `T/lint/test_e2e_story_workflow.py` at the base allows them
  (`"story" in jobs`, not a pinned set).

## Building them

- **In parallel:** `release-tools` and `origin-proof`. They write disjoint files, and neither calls the
  other's code. release-tools can be cut now. origin-proof is cut when its After units of other waves are
  built (`e2e-smoke`, `origin-report`, `wf-spike-discover`), from a join of their trees.
- **In order:** none within the group.
  - The cross test `X/test_origin_proof__release_tools.py` first runs on the tree that holds both. If
    release-tools lands first, as its plan expects, that is origin-proof's landing. Build `xo` as
    WG5-proof-1 and WG5-proof-2 ask, so the joined failure shows there, not at X5.
  - origin-proof's light round `fix-tested-through` comes after origin-proof lands. A real `prepare` comes
    only at cutover (X5), after both.
  - WG5-proof-9 must be settled in `paths.txt` before origin-proof is cut.
