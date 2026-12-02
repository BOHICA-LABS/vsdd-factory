# Unit plan: `release-tools` (wave 5, group Proof and tooling)

Packages **R1**, **CO1**; briefs `rewrite/spec/packages/{R1,CO1}.md`. Spec (`SP` = `rewrite/spec`):
`SP/packaging/plugin-release.md` (`PR`), `SP/packaging/cutover-projects.md` (`CP`). **Base:**
`df1669a3`, planned against its **code**, and against one **promise**: `C tested` of
`origin-proof` (`OPL` = `origin-proof.md` beside this file, 3.4, 3.5). `RP` =
`RESOLUTIONS-proof.md`, also beside it: a text cited as `RP` n.n is part of this plan.

Paths as `../ORDER.md`; `N` = `next`; `RL`, `CU`, `BD`, `CK` = `N/tools/{release,cutover,build,check}.py`;
`RY` = `N/.github/workflows/release.yml`; `MG` = `N/docs/migrating-from-rc.md`; `DS` = `T/design`;
`FL` = `DS/fill.py`; `CO` = `V/doctor/checks_origin.py`; `RN` = `E/run.py`; `SL` =
`T/lint/shipped_lint.py`; `LY` = `U/release_tools_layout.py`; `IL` = `U/importer_layouts.py`; `DP` =
`design_path`; `SLJ` = a project's `.claude/settings.local.json`. Tests: `rl`, `co`, `dc`, `x3` =
`U/test_release_tools_{release,cutover,docs,x3}.py`; `wf`, `ds` =
`T/lint/test_release_tools_{workflow,design}.py`; `xo` = `X/test_origin_proof__release_tools.py`.

## 1. Scope

**1.1 Built.** `RL` (`prepare`, `status`, `notes`) and `RY`; `CU` (`plan`, `apply`, `--retire`)
and `MG`. CI-F2's remainder: every test that reads `rewrite/spec` reads through `DP`; a tool that
freezes the design's directories under `DS`; the proof in a copy laid out as after cutover steps
X3 and X8. The release half of `D36-20`.

**1.2 Already there.** Nothing of R1 or CO1; of CI-F2, `CK.{DP,DESIGN_DIRS}` (both layouts).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| Comparing the end-to-end run's Claude Code with the constant | `origin-proof`: `C tested` | `RY` names the command; `xo` skips until it stands |
| Filling `DS` in the real tree | CO2, at X8: RT-F2 | `FL --check` answers `unfilled` (`ds::real`) |
| `BD`'s marker guard, which scans `rewrite/` and `DS` once they lie under the root; test `6b.` of `TW/universal.test.mjs` (both closed) | Asked of the cut (section 2); else B4a, B4b: RT-F1, RT-F6 | `x3::registry` then asserts that `build_is_current` alone fails, on those paths only; `x3::node` leaves that file out by name |
| Tests that resolve `NEXT.parent / "next/..."` (the break tables' own tests) | CO2 or `close-out`: RT-F5 | Not selected by `x3`; section 8's whole check lists them |
| In `CK` (closed): `plugin_manifest` pins `1.0.0`; two checks read the spec past `SPEC_DIR` and skip it when absent | `lint-close`: RT-F7, RT-F8 | `x3::after_prepare`, `x3::spec_checks` keep both in sight |
| X3's `git mv next/* .`, which leaves the dot-entries | CO2: RT-F9 | `LY` copies every tracked file |
| `RELEASING.md`; the `## 1.0.0` heading | `docs-contrib` (6) | R3 of 3.1 |

**1.4 Ordinary use.**

| Must work (source) | Test |
|---|---|
| `uv run python tools/release.py prepare <x.y.z>` (`PR` step 1); again; after a kill | `rl::prepare`, `rl::kill` |
| `RY`, and its lines `status --github-output F`, `notes --out F` | `wf::*`, `rl::status`, `rl::notes` |
| `uv run python tools/cutover.py plan [--json]` (`CP`): nothing changed | `co::plan` |
| `apply <project>`; again; after a kill; `--force`; `--retire` | `co::apply`, `co::kill`, `co::retire` |
| `MG`'s steps in order on a pre-1.0 project; `vsdd init` on a bare one | `dc::steps` |
| `tests/design/fill.py --write`, `--check`; the registered checks and every design-reading test, as after X3 and X8 | `ds::fill`, `ds::real`, `x3::*` |

| Must be refused, nothing changed | Test |
|---|---|
| `prepare`: R1 to R6 of 3.1; `status` in a shallow clone | `rl::refusals`, `rl::cannot` |
| `apply` over uncommitted old state or story worktree; for no install; after an update that recorded no final version | `co::blocked`, `unknown`, `confirm` |
| `FL --write` with a listed directory absent; a test that reads `rewrite/spec` by path, in the layout | `ds::refusals`, `x3::direct` |

**The corpus.** No shell text is read and no `vsdd` command registered: unchanged.

## 2. Files

**New** (`own` lines): `next/tools/release.py`, `next/tools/cutover.py`,
`next/.github/workflows/release.yml`, `next/docs/migrating-from-rc.md`, `next/tests/design/*`
(`__init__.py`: `DP` and `CheckError` from `CK`, loaded once by path; `design_path.mjs`;
`MANIFEST.toml`: `dirs = ["tables", "schemas", "commands", "topics", "packaging", "workflows"]`;
`fill.py`), `next/tests/doubles/claude_plugin/*` (an executable `claude` in Python: `--version`;
`plugin update|uninstall`, which rewrites or drops the caller's entry of the installs record
under `$CLAUDE_CONFIG_DIR`; calls logged),
`next/tests/unit/{test_,}release_tools_*`, `next/tests/lint/test_release_tools_*.py`,
`next/tests/cross/test_origin_proof__release_tools.py`; `PR`, `CP` (`hunk`). `MG`, for a person on a
release candidate elsewhere, in `CP`'s words: finish or drop in-flight work; take `agent` out of
`SLJ`; the update line; `/vsdd-factory:setup`, then `vsdd import` typed by the person (`vsdd
init` where there is no state); what is seen once; leaving (uninstall, both keys).

**Extended: the read alone** (a `hunk` line a file). The path built from `rewrite/spec` becomes
`DP("<dir>/<file>")`: `from tests.design import design_path` under `U/` and `TH/`; under
`T/lint/` the module's own handle (`_shipped_lint._check`, `check_mod`), or one made as
`test_lint_homes.py` makes `CK`. No assertion changes. The files, by test or constant, in `TH/`,
`U/`, `T/lint/` and `TW/ingest.test.mjs`: `RP` 6.1, whole.

**Closed files, asked of the cut** (`RP` 3.3); neither is a file this unit extends unless its line
is given. `TW/universal.test.mjs`, test `6b.`: `designPath('tables/methods.toml')`. `BD::build`,
the guard's statement that skips `.venv` and the caches: it also skips a path under `NEXT /
"rewrite"` or `NEXT / "tests" / "design"`; no test of `T/lint/test_build.py` changes. A line not
given: 1.3's row is built, recorded "fallback built".

**Generated.** None; `DS/<dir>/` is `FL`'s, at cutover.

**Spec files.** `PR` and `CP`, by the sentences of `RP` 6.4, whole; for `PR` also what a release
waits on and which Claude Code its run installs (`RP` 2.2, 2.3).

**Not touched.** `CO` and its tests; `e2e.yml`, `E/`; `CK`; `ci.yml`; the root documents;
`S/imports/` (no private name imported); other packages' pages.

**Test support.** `IL.legacy_project`; `LY`; scratch release repositories under `tmp_path` with
the real `CO` and `plugin.json`; the double, tracked. **Bytes shipped (D42):** none.

## 3. Interfaces this unit provides

**3.1 `RL prepare <x.y.z> [--claude BIN] [--date YYYY-MM-DD] [--root DIR]`.** `prepare(root,
version, *, claude="claude", date=None) -> dict`, one JSON object that `_result` builds on every
path: `ok`, `state`, `version`, `tag`, `date`, `tested_through`, `files` (`plugin_json`,
`changelog`, `tested_through`: `written`, `already` or `unchanged`), `problems`.

| Path | `ok`, exit, `state` |
|---|---|
| A file written; all three hold the version | true, 0, `prepared`; `already` |
| R1 not above the newest released heading, or below `plugin.json`'s; R2 the tag exists; R3 neither `## [Unreleased]` nor `## <v>`; R4 `## [Unreleased]` holds no entry; R5 no version from `<BIN> --version`; R6 below `RN.MIN_CLAUDE_CODE` | false, 1, `refused`; every file `unchanged` |
| A file absent or unreadable; not exactly one version line or `TESTED_THROUGH` line; no work tree | false, 2, `unmeasured` |
| A version that is not `\d+\.\d+\.\d+` | 2, the usage line, no object |

The edits: the one line `"version": "<v>"` of `plugin.json`; `## <v> — <date>` put under the line
`## [Unreleased]`, whose entries then stand under it; `CO`'s one line matching `TESTED_RE` =
`(?m)^TESTED_THROUGH = "(\d+\.\d+\.\d+)?"$`, the form's one home (`RP` 2.5), from
`RN.claude_version(BIN)`. Run again for a version whose tag does not exist, `prepare` rewrites that
line alone when the Claude Code differs (`prepared`; the other two `already`): the remedy of `C
tested`'s exit 1 (`RP` 2.3). Remedies: R1, R2 "choose a higher version"; R3, R4 "write the entries
under `## [Unreleased]`"; R5 "pass --claude <path>"; R6 "update Claude Code".

**3.2 `RL status [--github-output FILE]`; `notes [<x.y.z>] [--out FILE]`; each `--root`.** `status(root) -> dict`:
`ok`, `mode`, `version`, `tag`, `head`, `tag_commit`; the option appends `mode=`, `version=` and
`tag=` lines to `FILE`.

| Path | `ok`, exit, `mode` |
|---|---|
| `refs/tags/<tag>` absent; names `HEAD`; names another commit | true, 0, `full`; `finish`; `none` |
| A shallow clone ("fetch with fetch-depth: 0: git fetch --tags --unshallow"); no work tree; `plugin.json` unreadable or its version no `x.y.z` | false, 2, `unmeasured`; `FILE` untouched |

`notes`: the text between `## <v>` and the next `## `, 0; none, 1 ("run tools/release.py prepare
<v>"); unreadable, 2. Also `tag_name(version)` (`vsdd-factory--v<version>`), `main(argv=None)`.
**Errors:** `ReleaseError(Exception)` with `code` and `message`, raised inside; `main` never
raises (`rl::corrupt`).

**3.3 `RY`.** `on`: `push` to `main` and `develop`, `workflow_dispatch` with the
boolean `skip_e2e`; `permissions: contents: read`; `concurrency: release`, never cancelled. Every
job but `e2e` keeps G1 to G7 of `general_problems`. `mode` = `needs.check.outputs.mode`; `F` =
`mode == 'full'`; `OK` = `!cancelled() && !failure()`; `ok(j)` = `needs.j.result == 'success'`.

| Job | `needs`; `if` | Does |
|---|---|---|
| `check` | - | Checkout with `fetch-depth: 0`; `python3 -B tools/release.py status --github-output "$GITHUB_OUTPUT"` |
| `verify` | `check`; `F` | The set-up of `ci.yml`'s `static` (the pinned `setup-uv`, `setup-node` from `.nvmrc`, `uv sync --frozen`); `uv run --no-sync python tools/check.py` |
| `e2e` | `check`; `F && !inputs.skip_e2e` | `uses: ./.github/workflows/e2e.yml`, the secret `ANTHROPIC_API_KEY`, no `with`: the six `story` legs and the ten `origin` jobs (`RP` 2.2) |
| `tested` | `check`, `e2e`; as `e2e` | uv and the sync, no Claude Code, no Node; `actions/download-artifact@v4`, `pattern: e2e-*`, `path: e2e-artifacts`; `uv run --no-sync python -B tests/e2e/origin/run.py tested --artifacts e2e-artifacts` |
| `untested` | `check`; `F && inputs.skip_e2e` | To `$GITHUB_STEP_SUMMARY`: "skip_e2e: a person skipped the end-to-end run; the Claude Code version this release was tested through was not checked." |
| `tag` | `check`, `verify`, `tested`, `untested`; `OK && F && ok(verify) && (ok(tested) \|\| ok(untested))`; `contents: write` | Claude Code installed as `ci.yml`'s `validate` does; `git config user.name "github-actions[bot]"`, `user.email "41898282+github-actions[bot]@users.noreply.github.com"` (the tag is annotated: fact 1); `claude plugin tag plugins/vsdd-factory --push` |
| `release` | `check`, `tag`; `OK && (ok(tag) \|\| mode == 'finish')`; `contents: write` | `notes --out`; `gh release view "$TAG"`, else `gh release create "$TAG" --verify-tag --notes-file ...` |
| `marketplace`, named "Pin claude-mp to this release" | `check`, `release`; `!cancelled() && ok(release)` | `CLAUDE_MP_PAT` empty: two `::warning::` lines (not pinned to `<tag>`; by hand, the command below in a clone of `BOHICA-LABS/claude-mp`, then a pull request), the rest skipped. Else that repository at `main` with the token; `python3 tools/catalog-pin.py --name vsdd-factory --tag "$TAG" --audience public --write`; a pull request, unless no diff or the branch `pin-vsdd-factory-<tag>` stands |

**3.4 `CU plan [--json]`; `apply <project> [--force] [--retire] [--claude BIN]`.** Installs are the
entries of `vsdd-factory@claude-mp` in `${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/installed_plugins.json`;
`<project>` is a path or folder name among them. `row(install)`, every key on every row:
`project`, `version`, `scope`, `state` (`vsdd.state.detect`), `branch`, `state_md_bytes`,
`uncommitted`, `unpushed`, `worktrees` (`clean`, `dirty`), `agent`, `residue` (`terms`, `hooks`,
`servers`, `old_key`), `done`, `problems`. `plan` exits 1 when a row has `problems`. `apply(install,
*, force, retire, claude)`, built by `_reply`: `ok`, `state`, `project`, `steps`, `blocked`,
`residue`, `next`, `problems`.

| Path | `ok`, exit, `state` |
|---|---|
| `SLJ` backed up (`.pre-1.0`), `agent` out; `UPDATE_ARGV` = `claude plugin update vsdd-factory@claude-mp --scope project`, in the project; the record read back | true, 0, `applied`; `next` = `/vsdd-factory:setup` |
| A final version recorded and no old `agent` | true, 0, `already`; no child started |
| Uncommitted old state or story worktree, no `--force` | false, 1, `blocked`: "commit or discard these on rc.25, then run apply again; --force goes on over them" |
| The update fails or records no final version ("merge the marketplace pull request, then run apply again"); `SLJ` is no JSON object | false, 1, `failed`; finished by running again |
| `--retire`: uninstall, `OLD_KEYS` (`agent`, `vsdd-factory`) out, the old state left | true, 0, `retired` or `already` |
| No such install, or two of that name ("tools/cutover.py plan lists them"); the record unreadable or of another shape | false, 2, `refused` |

`CutoverError(Exception)` as `ReleaseError`; `old_terms(text, words)` gives the residue's terms.

**3.5 The design's home.** `tests.design.design_path(rel) -> Path` is `CK`'s. `designPath(rel)`
of `DS/design_path.mjs` looks in `tests/design`, `../rewrite/spec` and `rewrite/spec`, from
`next/`, and throws `CK`'s "cannot measure" sentence. `FL --write | --check [--from DIR]
[--to DIR]`; `fill(source, dest)`, `check(source, dest) -> dict`: `state`, `dirs`, `problems`.

| Path | Exit, `state` |
|---|---|
| `--write`: every listed directory copied whole, flat, byte for byte; a copy the source lost removed | 0, `filled` |
| `--check`: no listed directory under `DS`; each equal to the spec's, or the spec gone and each present | 0, `unfilled`; `filled` |
| `--check`: some present, or a file differing, missing or extra | 1, `partial`: "run: uv run --no-sync python -B tests/design/fill.py --write" |
| A listed directory not in the spec, or holding a directory; `--write` with no spec | 2, `unmeasured`, nothing written |

**Changed promises.** `_spec_dir` goes: four callers by `grep`, all moved.

## 4. Interfaces this unit needs

**4.1 At the base** (opened). `CK.{design_path,DESIGN_DIRS,CheckError,_run_registry}`;
`RN.claude_version(binary) -> str | None`, `RN.MIN_CLAUDE_CODE`; `vsdd.state.detect(root) -> str`;
`IL.legacy_project(tmp_path, layout, *, worktrees, dirty)`, `IL.run_import`;
`SL.{dead_word_problems,changelog_problems}`; `T/lint/test_ci_workflow.py::{load_ci,
general_problems}`; `e2e.yml`'s `workflow_call`.

**4.2 EARLY CUT.**

| Unit | Needed, by name | Fixed in; at the base | Code or name | Redo if its review changes it |
|---|---|---|---|---|
| `origin-proof` | `CO`'s line, once, at column 0: `TESTED_THROUGH = "<v>"`, `<v>` empty or `d.d.d` (`RP` 2.5); its light round sets the value once, `prepare` alone after; its lint's `lw.LINE` | `OPL` 3.5; stands, with `""` | Code: `rl::tested_line` edits a copy of the real file; `xo::line` | `TESTED_RE` |
| `origin-proof` | `uv run --no-sync python -B tests/e2e/origin/run.py tested --artifacts DIR` (`RP` 2.1, whole): 0 all equal the constant; 1 one differs; 2 none found or the constant empty; no `claude` needed | `OPL` 3.4; not at the base | Name: `RY`'s step is text. `xo` skips, naming the unit and `OPL` 3.4, until the file exists; owed at the meeting | The step's line |
| `origin-proof` | `e2e.yml` as called (`RP` 2.2): no input, no secret but `ANTHROPIC_API_KEY`; a release runs `story` and `origin`, whose artifacts are named `e2e-*` | `OPL` 3.5; at the base `story`, `e2e-story-<leg>` | Name: `xo::shape` | The pattern |
| `origin-proof` | `W.probe_tree(dest, *, version)`, `W` = `U/origin_proof_world.py`: the real `C probe shipped --dir dest` on the stand-in | `OPL` 2; not at the base | Name: `xo::tested` | `xo` |

Met in one statement each (section 2): `hub-gates` in `TW/ingest.test.mjs`; `team-records` and
`flags-approve` in `U/test_state_decisions.py`. Earliest cut: now, from the trunk once the
stack has landed (`df1669a3` and the round above it) or from the stack's top: it waits for
nothing unbuilt.

**Seams,** through built code: `e2e.yml` (`wf::call`), `CO` (`rl::tested_line`), the
importer (`co::tie`, `dc::steps`), `CK` (`ds::tie`), L-DOC (`rl::heading_tie`). To other groups:
`tests.design.design_path` for a later test that reads a design file; `FL`, `CU` for `cutover`.

**One home.** The Claude Code version and floor: `RN`. A project's condition:
`vsdd.state.detect`. Old terms: `dead-words.toml`. Bundled servers: `P/.mcp.json`'s keys. A
design file's homes: `CK.DESIGN_DIRS`. Old state's dirt: `CU` reads git itself, since `import
--dry-run` writes a report and `plan` changes nothing (`co::tie`). **New shared names:**
`tests.design.design_path`, `designPath`, `DS/MANIFEST.toml`, `RL.tag_name`.

**Facts about tools:** `RP` 6.2, unchanged: (1) `claude plugin tag`; (2) `git rev-parse` for an
absent tag and a shallow clone; (3) the installs record; (4) the registered checks as after X3.

## 5. Design decisions

- **D1. The copy is made at cutover, not committed now.** The reads need six directories, 1.6 MB.
  A second home beside a living spec makes every unit that edits a spec page fail until it copies
  again, in files outside its lines, and fact 4 fails the build check on it. So the unit ships
  the tool, the manifest and the proof; `FL --check` holds a copy to its source while both exist;
  CO2 runs `FL --write` at X8.
- **D2. Whole directories.** A directory under `DS` is always the spec's, so a glob over it
  answers as before; a read under an unlisted directory fails loudly (`ds::static`).
- **D3.** `status` reads local refs and refuses a shallow clone; `finish` lets a run made again
  at the tagged commit publish what is missing; nothing forces or moves a tag.
- **D4.** "The two settings" (`CP`) are the keys `agent` and `vsdd-factory` of `SLJ`;
  `agent` goes only when its value starts `vsdd-factory:`; another is reported.
- **D5.** "1.0.0 is recorded", and `done`: a final `x.y.z` of 1.0.0 or later, and no old `agent`.
  `1.0.0`: done; `1.0.0-rc.25`, `0.9.0`: not; `1.0.0` with the old agent: not; with `my:agent`:
  done; `1.2.3`: done (`co::done`).
- **D6. The changelog rule.** Released `1.0.0`: `1.0.1` over one entry: written; with `## 1.0.1`
  there: `already`; no entry: R4; neither heading: R3; `1.0.0`, `0.9.9`: R1; `1.0.10` over
  `1.0.9`: written; `1.0.0`, nothing released, one entry: written, `plugin_json` `already`
  (`rl::changelog`).

**5.1 Cannot measure; unexpected input.** The `unmeasured` rows of 3.1, 3.2 and 3.5
(`rl::cannot`, `rl::corrupt`, `ds::refusals`). The installs record absent, no JSON, `version` not
2, or an entry without `projectPath`: exit 2 (`co::shape`). A project folder gone or no
repository, `SLJ` no JSON object, git output of another form: the row's `problems`, `plan` 1,
`apply` `failed` (`co::problems`). A worktree or file named `with space é`, or with `*`: listed
whole (`co::names`). A `DP` argument that is no literal, or `.parent` of its result: `ds::static`
names file and line. Node absent fails `x3::node`. One broad `except` a tool, in `main`.

**5.2 Kill points.** `prepare`: every refusal first, then three writes, each a temporary name
beside the file and a rename; a kill between two is finished by the same command (`rl::kill`).
`apply` is one loop over `STEPS` (`RETIRE_STEPS`), each `(name, needed, do)`: backup (once, never
overwritten), settings, update, read-back; a kill at any gap is finished by running again
(`co::kill`). `FL --write`: a kill leaves `partial`. No record has two writers.

**5.3 Destructive actions.** Each proof first; in the test it fails and nothing changes. The
rewrite of `SLJ`: a listed install, a JSON object, the backup standing, a value that names the old
plugin (`co::proof`, `co::backup`). `claude plugin update`, `uninstall`: a listed install, a fixed
argv (`co::unknown`). `FL`'s removal of a stale copy: it lies in `DS/<listed dir>/` (`ds::own`).
The tag: no `--force`, no delete (`wf::no_force`).

**5.4 Text the unit reads but does not control.** `RP` 6.3, whole; all closed: the installs record
(a grant; `co::shape`), git's two NUL listings (an early block; `co::tie`), the changelog's headings
with the version line and `CO`'s, and `DP`'s arguments in tests.

## 6. Findings

- **`WB-ci-2`.** (1) A home looked for first: `DP` (at the base); the manifest and `FL`
  here. (2) Every read moved, none skipped: `x3::readers`. (3) The proof: `x3`. (4) The copy made:
  CO2. `left-for-builder`: "Built here: 1 to 3; remainder for CO2: RT-F2; for B4a: RT-F1, unless
  the hunk was given; for `lint-close`: RT-F8, two checks of `tools/check.py` that still skip".
- **`WB-auto-allow-7`**; **`WR-agents-analysis-C2-1`** (`x3::absent`); **`fix-size-cap-C1-1`**
  (`packaging` is listed): `fixed`.
- **`P3REQ-14`.** Parts 1 to 4 confirmed built (`test_a7_clean_worktrees_removed_dirty_kept`;
  `SP/topics/importer.md`); part 5: `CP`'s sentence, `co::plan`. `fixed`.
- **`D36-20`** (held by `origin-proof`). Part 2: `rl::tested_line`; 3: `wf::tested`, `xo`; 4:
  `wf::untested`. In this unit's outcome file: "Built here: parts 2 to 4, 3 through `C tested`".
- **Written here.** RT-F1 (major; B4a): `BD`'s guard fails `build_is_current` once `rewrite/` or
  `DS` lies under the root. RT-F2 (CO2): `cutover-steps.md`, X8: "first `uv run --no-sync python
  -B tests/design/fill.py --write`, then delete `rewrite/`, in one commit". RT-F3 (B6):
  `SL.version_tagged` reads `v<version>`, not `vsdd-factory--v<version>`. RT-F4 (B0):
  `repo-layout.md` names `tests/design/`. RT-F5 (major; CO2, `close-out`): 1.3's row, with the
  files a `grep` for `NEXT.parent` and `parents[3]` gives. RT-F6 (B4b): `6b.`, if not given. With
  their texts in `RP` 4: RT-F7 (major; `lint-close`): `CK.plugin_manifest` pins `"1.0.0"`, so no
  later version passes. RT-F8 (major; `lint-close`): two checks of `CK` read the spec past
  `SPEC_DIR` and skip it as after X3. RT-F9 (CO2): X3's dot-entries; what X5 waits on.

## 7. Tests

Breaks: `U/release_tools_breaks.json`, `{id, file, old, new, tests, why}`, an entry a break
below; one at least for `RL`, `CU`, `FL`, `design_path.mjs` and `RY`.

| Test | Proves | Break |
|---|---|---|
| `rl::prepare`, `changelog`, `tested_line`, `heading_tie` | 3.1's keys on every path; D6; the real `CO`, rewritten, imports the new value; a written heading passes `SL.changelog_problems` | The heading above `## [Unreleased]`; `count=0` in the line's replace |
| `rl::refusals`, `kill`, `cannot`, `corrupt` | R1 to R6, each accepted with the reason absent, its remedy then run; 5.2; the `unmeasured` rows | The tag test dropped; a write without the rename |
| `rl::status`, `notes` | `full`; a scratch tag at `HEAD`: `finish`; a commit more: `none`; the shallow remedy run | `none` answered `finish` |
| `wf::general`, `graph`, `call`, `tested`, `untested`, `secrets`, `pin`, `no_force` | G1 to G7 without `e2e`; 3.3's `needs` and `if`; `verify`'s set-up is `static`'s; `tag` sets the identity before it tags; `tested` installs no Claude Code; `e2e.yml` declares the secret passed, and `e2e` passes no `with`; the two lines; no third secret; the warning's command is the step's | `tested` out of `tag`'s `needs`; `--force`; the identity after the tag |
| `co::plan`, `names`, `problems`, `shape`, `tie`, `terms_tie` | The row's keys; nothing written; 5.1; the dirt is the importer's `uncommitted`; `old_terms` names what L-DEAD names | A clean worktree counted dirty; `-uall` dropped |
| `co::apply`, `kill`, `backup`, `proof`, `confirm`, `done`, `blocked`, `unknown`, `retire` | 3.4's paths through the double; each gap; D5; blocked, then accepted after a commit and with `--force` | The backup overwritten; `agent` out whatever it names; an `rc` version taken |
| `dc::steps` | `MG`'s fenced `vsdd` lines, run in order on `IL.legacy_project`, end `ready`; its update line is `UPDATE_ARGV` | A command misspelled |
| `ds::static`, `tie`, `fill`, `own`, `refusals`, `real` | Every `DP` and `designPath` argument under `tests/` and `tools/` starts with a listed directory (worked: literal, f-string, a name, `.parent`, explicit homes); both readers name one file; 3.5 | A directory unlisted; the homes swapped; only `*.toml` copied |
| `x3::registry`, `readers`, `node`, `direct`, `absent` | In `LY`'s tree the registered checks pass as after X3, and after `FL --write` with `rewrite/` removed; every reader and reading `.mjs` passes; a planted direct read fails; with `tables/step-methods.toml` gone the tie names it | The guard's skip out; a moved read put back |
| `x3::after_prepare`, `spec_checks` | In a second tree of `LY`'s: an entry under `## [Unreleased]`, `prepare <the next patch>` with the double, then the registry: its one failure is `plugin_manifest`'s pin (RT-F7, whose hunk makes it none; `build_is_current` too under 1.3's fallback). An `S_NOT_GENERATED` in a fenced block and a `vsdd checkpoint` call with an unknown option, planted in the layout's spec: each of the two checks fails, `xfail(strict=True)` naming RT-F8 | A second line of `plugin.json` rewritten; after RT-F8, the read put back |
| `xo::tested`, `remedy`, `shape`, `line` | `RP` 2.1: `RY`'s line over a tree as the download leaves it (`W.probe_tree`; `build_scripted_run`, as `tier.py` lays a leg out), no `claude` on `PATH`: equal, 0; one `run.json` changed, 1; the remedy through `prepare`, 0. `RP` 2.2: the joined `e2e.yml`. `lw.LINE` is `TESTED_RE`'s pattern | (at the meeting) |

`LY`: `lay_out(dest)` copies `git ls-files -z --cached --others --exclude-standard` of `N` to
`dest`'s root, dot-entries too (its docstring: X3 as RT-F9 words it), and the spec to
`dest/rewrite/spec`, and commits; `readers(root)` gives the node ids
of every test that holds, in its body or through a name its module binds, a call of `DP` or a
string constant `rewrite` or `rewrite/spec`, `x3` left out. One tree a session; a child is
`sys.executable -B -m pytest -q -p no:cacheprovider <ids>`; no bound in seconds. Every test
keeps the template's environment.

## 8. Order of work, and what the builder returns

Nothing must land first. Steps: `DS`, `ds`; the moved reads, each file's own tests after; the
closed hunks if given; `LY`, `x3`; `RL`, `rl`; `RY`, `wf`; the double, `CU`, `co`; `MG`, `dc`; `xo`;
`PR`, `CP`; the breaks table; `tools/check.py static`; the own set once, through the queue. The
builder pushes and tags nothing outside `tmp_path`, runs neither tool on the repository or a
person's project, and starts no `claude`.

**The return:** the template's seven items; each hunk asked for and not given, recorded "fallback
built"; the RT findings.
**Then the orchestrating session:** `tools/check.py` whole in `LY`'s tree, as after X3 and X8
(`python -B tests/unit/release_tools_layout.py <dir>` lays it out), each failure a finding for
its owner; `tools/cutover.py plan` on this machine, which changes nothing.

**Open questions** (3 to 5 in full: `RP` 6.5).
1. The user. Does 1.0 keep the job that pins the catalogue? Built kept, skipping with a warning.
2. The user. The release's end-to-end run reads `ANTHROPIC_API_KEY`, which the repository's
   `CLAUDE.md` does not record: without it a release fails at `e2e` unless `skip_e2e`.
3. The orchestrating session. D1 departs from "the copy in `T/design/`"; the two closed hunks.
4. Probe, at X5: the caller's download of what a called workflow uploaded; the tags with
   `fetch-depth: 0`; `tag` with the bot's identity; `verify`'s set-up; the ten `origin` jobs on a
   runner; `github.workflow_ref` in a called workflow.
5. The orchestrating session, and the user if (a): which Claude Code the release's run installs.
   Built: (b), the newest, with the remedy; worded: (a), the version `prepare` wrote (`RP` 2.3).
