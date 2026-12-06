---
kind: packaging
id: sample-project
package: E1
sources: [packaging.md#layer-4-end-to-end-headless, BLUEPRINT.md#5.5]
---

# The sample project

The sample project, `tally`, is a Python package of one module with standard-library `unittest` tests. Python is
chosen over the old Rust fixture because `uv` is already required, so the sample needs no extra toolchain.

The red gate reads per-test results from a JUnit report, and `unittest` writes none, so the sample ships its own
runner, `tools/junit_runner.py`: about sixty lines of standard library that run the suite and write JUnit XML. Its
test command is `uv run --no-project python tools/junit_runner.py` and its `test_report` is `junit:build/junit.xml`. A
standard-library runner is chosen over `pytest --junitxml` because the end-to-end tiers must not need a package
download: a PyPI fetch failed in the sandboxed shell during the platform spike. `--no-project` is the measured form:
`uv run` without it discovers ancestor manifests, syncs and may download (SL1-26, P3BLD-22, P3COV-14).

The report is written after every run and never quietly loses a test. An import-broken test module — however it
fails to import: a missing module, a syntax error, a name error, a `SystemExit` at import — becomes an `ImportError`
case in the report, not a runner crash without a report; a module that raises `unittest.SkipTest` at import is one
skipped case, the twin of what discovery reports over `tests/`, not an error. Discovery collects `TestCase` classes
only, so the runner also collects every module-level `test_` function of a test module — under `tests/` and in the
`test_*.py` files beside the product's package — with the identity and file a class of the same module gets; a test
function the runner cannot run as written, with required parameters or a coroutine, async-generator or generator
function whose answer would never be awaited or iterated, is reported as an error case. The gate tests' project
builder builds this sample through the story-ready loader and asserts the built configuration — `delivery.mode`
`local`, `paths.tests` and `paths.source` as the sample's own `factory.toml` has them — so a regression there is a
loud failure, not a misread gate.

Its origin is a local bare repository, or, for the story tier, the loader's local form. The sample exists in seven
shapes. Two are fixture overlays, a directory with `overlay.toml` and `factory/**`:

- `story-ready`: the package with its tests, initialised, with one admitted story (E2,
  [[packaging:e2e-story-tier]]), defined below;
- `story-behind-flag`: the same story behind the flag `median`, with the flag system's product files under
  `product/`. It is loaded by `tests/e2e/fixtures/flag_layer.py <directory> --local | --remote <dir>`, which lays
  the product files, approves the specification with its flag system and fills the configuration, so the flags are
  on; `load.py` alone leaves them off (F4; the leg `behind-flag` of [[packaging:e2e-story-tier]]).

Five are built for the proofs by `tests/e2e/proofs/projects.py`, without `load.py`, which refuses them because
they hold no `overlay.toml`:

- `empty`: an empty repository with the brief's copy and no remote (E3, [[packaging:proof-greenfield]]);
- `brownfield`: the package with its tests, a lint command that writes SARIF, one known lint failure, a remote and
  no factory state (E4, run 1, [[packaging:proof-brownfield]]);
- `no-tests`: the same with no tests and no CI, and with a second defect of its own in `tally/units.py` (E4, run 2);
- `legacy-tally`: the package with pre-1.0 factory state on its state branch (E4, run 3);
- `hub`: two small repositories under a hub (E4, run 4).

The last four are recipes: `tests/e2e/fixtures/<name>/recipe.toml` (`base`, `remove`, `remote`, `[files]`,
`[state]`, `[[member]]`; a destination to a source) beside sources named `<name>.txt`.

Pull requests go through `tests/doubles/gh`, a Python stand-in for the `gh` commands the pipeline uses, backed
by that bare repository and a JSON file. A command it does not implement fails with "unsupported in the test double"
and is logged, so a gap shows up as a clear failure.

The smoke tier builds `bare`, `ready` and `holdout` (the `story-ready` fixture with one hidden scenario laid over
it by the loader's `extra`); the other shapes come with the proofs' drivers. A project of an unattended run
lies under `$HOME`: under Claude Code's temporary tree its `CLAUDE.md` is not loaded (`PR3-1`).

## The fresh-copy script

`tests/e2e/make_sample_repo.sh [-n] [DEST]` (finding SL1-29) copies the sample into a fresh git repository: one
commit on `main` (the sample's integration branch), a local identity, `commit.gpgsign false`, no remote. `-n`
leaves `.factory/` out of the copy, the uninitialised project; without it the shipped `factory.toml` ships. On
success it prints the repository path, then `commits=N` and `branch=B`.

## The `story-ready` fixture

A standalone story needs more state than a file copy can make, so the overlay is data and a loader builds the
project through the real `init` and the real stores. The overlay, `tests/e2e/fixtures/story-ready/`, holds no
records, no digest and no `factory.toml` (decisions D2 and D3): the shipped sample carries the configuration —
including its `[hooks]` block, so the file illustrates the whole key table (S3B-state-core-1) — and a second copy
would drift. The sample's `.factory/factory.toml` is tracked by a forced add, because the sample's own
`.gitignore` ignores `.factory/`; `tests/lint/test_ci_fixtures_tracked.py::test_sample_config_tracked` holds it, so
regenerating the fixture cannot untrack the file unseen. The overlay's files:

- `overlay.toml`: the sample name, the story `S-1.01`, the cycle (`c-1`, a title) and the plan's waves
  (`"W-01" = ["S-1.01"]`);
- `factory/specs/product/contracts/1.01/BC-1.01.001.md`: the contract of `tally.stats.median` — behaviour,
  preconditions, postconditions, invariants, edge cases, test vectors — with `subsystem: SS-01` and
  `capability: CAP-001`;
- `factory/specs/architecture/SS-01.md` and `factory/specs/product/domain/capabilities.md`: the subsystem and the
  capability the contract and the epic name, so every reference resolves;
- `factory/stories/E-1/epic.md` and `factory/stories/E-1/S-1.01.md`: the epic and the story, the story of kind
  `feature` with four criteria named `AC-<N> (BC-1.01.001)`, `demo: false`;
- `oracle.py`: never copied into the project. Run in the checkout, it imports `median` from `tally`, checks every
  test vector of the contract, the unchanged list and the generator, and exits 1 on a miss (decision D12: a check
  that cannot measure fails, and the oracle lives outside the project so no agent reads it).

`tests/e2e/fixtures/load.py <overlay> <directory> --local` builds the project: the fresh-copy script with `-n`;
`vsdd init` in process, which must answer `state: ready`; the sample's own `factory.toml` with five keys set.
The loader has two forms, `--local` and `--remote <dir>`, and a call with neither or both is refused before
anything is created (E2S-1). With `--local`
`delivery.mode = "local"`, `delivery.ci = "none"` and `state.push = false`, because there is no remote (VSA-15;
the sample's shipped `delivery.mode = "pr"` is what a remote-bearing form would keep); always
`spikes.per_step = 0` and `spikes.per_run = 0`, the limits at which agents start no spikes (decision D34); the
overlay's `factory/**` copied onto `.factory/`, a target that exists a failure; then `make_ready`: the cycle,
the brief decision opened and approved, the `spec` decision opened with `digests.spec_digest` computed then —
the overlay stores no digest — and approved, and the plan closure set `closed` with the waves.
`make_ready(root, *, cycle, title, waves, session="", flush=True)` is the one recipe (decision D1):
`tests/unit/story_ready.py` calls it and writes no record itself. Post-checks, each a failure by
name: `artifacts.check_paths` finds nothing, `spec_approved` holds, every precondition of the story is met, and
the checkout is on `main` with an empty `git status --porcelain`. It prints `{ok, directory, story, cycle,
branch, base, state_commit, spec_digest, mode}`. It refuses before anything is created (exit 2) for an unknown
overlay, a missing `--local`, and a directory that is not empty, lies inside a git work tree, or carries a
character the loader's `REFUSED_CHARACTERS` refuses (an apostrophe, until fix-hook-caller closes, a control
character or DEL, and nothing else; the hook marks the call with `shlex.quote`, so a space and accented
letters are carried). A step
that fails is one line `load: <step>: <reason>` on standard error, the directory left for reading.

Each fact the overlay names a value a test asserts, so its test is red against a stub; tests named `ac<N>` give the
demo gate its table. `feature` runs the whole path, `low` keeps one review lens, `demo: false` leaves no evidence
stage, and no manifest or changelog exists for delivery's row 11.

Each fixture overlay is checked with `vsdd validate` in the unit tests, so fixtures cannot rot as the state schema
changes.

Delivered by package E1 ([[package:E1]]), ahead of its probe runner and smoke probes ([[packaging:build-plan]]);
used by the story tier and both proofs ([[packaging:e2e-story-tier]]).
