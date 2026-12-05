---
kind: packaging
id: plugin-release
package: R1
sources: [packaging.md#2.8]
---

# Releasing the plugin

A release has no binaries, no bot commit, no release branch and no back-merge (decision D9 in
[[packaging:packaging-decisions]]). A person does two things: merges a version pull request, and merges the
marketplace pull request.

```
1. uv run python tools/release.py prepare 1.0.1
      edits plugins/vsdd-factory/.claude-plugin/plugin.json  ("version")
      moves the "## [Unreleased]" entries in CHANGELOG.md under "## 1.0.1 — <date>"
      writes the tested-through line of vsdd/doctor/checks_origin.py (TESTED_THROUGH, below)
   Open a normal pull request with those three files. CI must pass. Merge it.            <- decision 1: cut it

2. release.yml runs on every push to the integration branch. Its first step asks:
   does tag vsdd-factory--v<version in plugin.json> exist?  If yes at HEAD, the run publishes
   what is missing (mode finish); if yes at another commit, nothing is tagged again (mode none);
   if no, the release is made (mode full):
      check       tools/release.py status: the mode, the version and the tag
      verify      the notes step, then tools/check.py whole
      e2e         e2e.yml as called, unless the run was started by hand with skip_e2e
      tested      the artifacts compared with TESTED_THROUGH (C tested, below)
      tag         claude plugin tag plugins/vsdd-factory --push   (creates vsdd-factory--v1.0.1)
      release     GitHub Release, notes cut from the CHANGELOG section (tools/release.py notes)
      marketplace pull request on bohica-labs/claude-mp setting, for the vsdd-factory entry:
                    "version": "1.0.1"
                    "source.ref": "vsdd-factory--v1.0.1"
                    "source.sha": "<the tag's 40-character commit>"

3. In bohica-labs/claude-mp the pull request runs install-check (below). Review it and merge it.   <- decision 2: publish
```

Properties:

- The marketplace entry is the only switch. Until it merges, no user can receive the release. Reverting it is the
  rollback, and needs no change here.
- The tag and its commit are pinned together, and a tag is never moved. If a release is bad, the next one has a new
  number.
- Every job is idempotent: an existing tag, release or pull request is detected and skipped. If `verify` fails, the
  fix is a normal pull request, and the push that merges it runs the release again at the new tip.
- The story tier is a model-driven gate and can fail for no good reason. A manual run of `release.yml` accepts
  `skip_e2e: true`. That is a decision by a person and is visible in the run's inputs
  ([[packaging:e2e-story-tier]]).
- Unless it was started by hand with `skip_e2e`, a release waits on `e2e.yml`: the six legs of the story tier
  and the nine legs of the probe ([[packaging:proof-script-origin]]), of which the interactive leg runs on Linux
  and on macOS. A failure of one stops the release; `skip_e2e` passes over all of them and checks nothing of the
  tested version. The conformance facts and the weekly smoke run are not part of a release. The job graph first
  runs at X5; until then the workflow test holds it as text.
- `prepare` refuses, and writes nothing, when the version is not above the newest released changelog heading or
  below the version of `plugin.json` (R1: choose a higher version), when the tag already exists (R2: choose a
  higher version), when the changelog holds neither `## [Unreleased]` nor the version's heading (R3) or holds no
  entry under it (R4: write the entries under `## [Unreleased]`), when the releaser's `claude --version` prints
  no version (R5: pass `--claude <path>`), and when that version is below the roster's `min_claude_code`
  (R6: update Claude Code).
- With `CLAUDE_MP_PAT` empty the job warns, names that command and skips: the release is made and the catalogue
  keeps the previous pin. A token that is present but dead fails its checkout.
- `verify` runs the whole check in one job under a limit of 120 minutes; on 2026-12-04 the check took 55 to 58
  minutes on a hosted Linux runner (the four unit legs 625, 843, 903 and 1,015 seconds, the static job 119, the
  node job 15). Splitting `verify` into the parts the `unit` legs have is a minor for after 1.0.

The install check that guards step 3 is [[packaging:install-check]].

The first release under this procedure is `1.0.0`. There are no pre-releases of 1.0: until cutover, the new plugin
is tried with `--plugin-dir`, which needs no publishing ([[packaging:rewrite-layout]]). After 1.0.0 the version
follows semantic versioning over what a project depends on: the state layout and project configuration, the names of
skills and workflows, and the `vsdd` commands.

Delivered by package R1: `tools/release.py` and `release.yml` ([[package:R1]]).

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. `tools/release.py prepare` also writes the version of Claude Code the
release is tested through: the one line `TESTED_THROUGH` of `vsdd/doctor/checks_origin.py`, taken
from the releaser's own `claude --version`. The runner of the probe measures the version once and
writes it into each run directory's records, and the `tested` job of `release.yml` compares
(`C tested`, [[packaging:proof-script-origin]]): it fails when a record names another version than
the constant, and is skipped, loudly, in the run's summary, when the release was started by hand
with `skip_e2e` ("skip_e2e: a person skipped the end-to-end run; the Claude Code version this
release was tested through was not checked."). The release's end-to-end run installs the newest
Claude Code. When that is not the version `prepare` wrote, the release stops at `tested`: update
Claude Code, run `prepare` again for the same version and merge it, or start `release.yml` by hand
with `skip_e2e`. At every such move the platform's tool list is read again, and
`next/tests/e2e/probe.py::SESSION_TOOLS` and [[topic:platform-proven-9]]'s reading follow it
(ORCH-491). A version with no section in the changelog is stopped before the tag, by the
notes step of `verify`; a tag is never moved.
