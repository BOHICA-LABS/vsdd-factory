# Contributing to vsdd-factory

## Set up
You need `uv`, git, and Node at the major `.nvmrc` names; Python comes at the floor that
`tests/lint/roster.toml` names under `[platform]`. Run `uv sync --frozen` once, from the
repository root. `claude --plugin-dir plugins/vsdd-factory` tries the plugin.

## Layout
| Path | What |
|---|---|
| `plugins/vsdd-factory/` | the plugin, as the table in CLAUDE.md lays it out |
| `plugins/vsdd-factory/py/vsdd/` | the shipped Python, standard library only |
| `workflow-lib/` | `prelude.js`, stamped into every workflow |
| `tests/` | `unit/`, `hooks/`, `lint/`, `cross/` (pytest); `conformance/` (pytest and node --test); `workflows/` (node --test); `e2e/` |
| `tools/` | `build.py`, `check.py`, `gen_reference.py`, `release.py` |
| `docs/` | documentation; `reference/` is generated |
| `.github/workflows/` | the CI workflows |

## The check command
    uv run --no-sync python tools/check.py            # the tiers, one after another
    uv run --no-sync python tools/check.py static     # the check registry, ruff, the lint suite, gen_reference --check
    uv run --no-sync python tools/check.py e2e-smoke  # real model sessions; needs credentials

One command runs everything that does not cost money; with no word it runs the static tier, the
unit tier and the workflow tier. A ruff finding outside the table of tolerated findings in
`tools/check.py` fails the static tier, with the remedy printed. The exits: `0` all passed; `1` a
failure; `2` usage, or the smoke runner absent or refusing; `130` a smoke run interrupted.
`tools/build.py` writes the generated files, and its `--check` holds them to what is written.

## The four test layers
1. pytest: `tests/unit/`, `tests/hooks/` (a rule in process, and through the real launcher),
   `tests/conformance/`, `tests/cross/`; `uv run --no-sync pytest -q tests/unit/test_dispatch.py`
   reads one file.
2. node: `node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs`;
   `tests/workflows/` runs through `tests/workflows/harness.mjs`, and `tests/conformance/` holds
   the conformance fixtures.
3. Lint: `tests/lint/`, with `tests/lint/roster.toml` tying every name to its home.
4. End to end, only when asked: real sessions in a copy of `tests/e2e/sample-project/`; the smoke
   tier is `tools/check.py e2e-smoke`, the full tier `tests/e2e/tier.py` in
   `.github/workflows/e2e.yml`.

## Adding an agent
An agent is `plugins/vsdd-factory/agents/<name>.md`. It takes its rows in `tests/lint/roster.toml`
and in `plugins/vsdd-factory/py/vsdd/policy/walls.toml`, and its methods live in
`plugins/vsdd-factory/methods/`. The build stamps the block of `workflow-lib/agent-shared.md`.

## Adding a skill
A skill is `plugins/vsdd-factory/skills/<name>/SKILL.md`, with its roster row in
`tests/lint/roster.toml`.

## Adding a workflow
A workflow is `plugins/vsdd-factory/workflows/<name>.js` with the two marker comments of a shipped
script, its roster row in `tests/lint/roster.toml`, and its tests: `tests/workflows/<name>.test.mjs`,
`tests/workflows/<name>_scenario.mjs` and `tests/lint/test_<name>_workflow.py`. The build stamps
the prelude and writes `plugins/vsdd-factory/py/vsdd/hooks/workflow-scripts.toml`.

## Adding a rule
A rule is `plugins/vsdd-factory/py/vsdd/rules/<id with underscores>.py` exposing `check`, with one
row of `RULES` in `plugins/vsdd-factory/py/vsdd/hooks/registry.py`, where the lint that keeps the
rows in order says. The build writes `plugins/vsdd-factory/hooks/hooks.json`. Its cases stand in
`tests/hooks/cases/<rule>.toml`, as `tests/hooks/cases/README.md` gives them, and
`tests/hooks/cases/ordinary-commands.toml` still passes.

## Adding a subcommand
A subcommand is a module `cmd_<family>.py` or `cmd_<family>_<x>.py` holding `COMMANDS`, in
`plugins/vsdd-factory/py/vsdd/state/`, `plugins/vsdd-factory/py/vsdd/gates/`,
`plugins/vsdd-factory/py/vsdd/delivery/` or `plugins/vsdd-factory/py/vsdd/cli/`;
`plugins/vsdd-factory/py/vsdd/cli/dispatch.py` finds it. Its tests stand in `tests/unit/`, where
`tests/unit/test_index_wall_markers.py` walks every command.

Run the check after any of these: it names what else must follow. The design tables the tests
compare with are read through `tests/design/`.

## Changelog
A change a user can notice gets a line under `## [Unreleased]`, the first heading of CHANGELOG.md,
which is added when absent. `tools/release.py prepare` alone writes a version's heading. The one
exception: until the tag `vsdd-factory--v1.0.0` exists, an entry goes under `## 1.0.0`.

## Git and pull requests
The rules of CLAUDE.md's `## Git` hold, and the jobs of `.github/workflows/ci.yml` pass.
