# vsdd-factory

A Claude Code plugin. The plugin is `plugins/vsdd-factory/`. Everything else in this repository builds,
tests, documents or releases it.

## Check your work
    uv run --no-sync python tools/check.py        # static checks, unit tests, workflow tests; long: run it in the background
    uv run --no-sync python tools/check.py static  # the quick tier: run it as you work
Run the end-to-end tests only when asked. They start real model sessions and cost money.
The first time, run `uv sync --frozen`.

## Where things are
| Path | What |
|---|---|
| `plugins/vsdd-factory/` | the plugin: `agents/`, `skills/`, `methods/`, `workflows/`, `schemas/`, `hooks/`, `py/`, `bin/`, `templates/`, `assets/`, `observability/` |
| `workflow-lib/` | `prelude.js`: shared workflow code, stamped into every workflow |
| `tests/` | `unit/`, `hooks/`, `lint/`, `cross/` (pytest); `conformance/` (pytest and node --test); `workflows/` (node --test); `e2e/` |
| `tools/` | `build.py`, `check.py`, `gen_reference.py`, `release.py` |
| `docs/` | documentation; `reference/` is generated |


## Rules the checks enforce
- Shipped Python uses the standard library only and never opens a network connection.
- Do not edit between the two `stamped:prelude` marker comments of a workflow file. Edit
  `workflow-lib/prelude.js`, then run `uv run --no-sync python tools/build.py`.
- Do not edit `docs/reference/`. Run `uv run --no-sync python tools/gen_reference.py`.
- Adding or removing an agent, skill or workflow also means editing `tests/lint/roster.toml`.
- A hook timeout is in seconds. A gate blocks with exit code 2 and its reason on stderr.
- A workflow script cannot import, read files, run commands, or call Date.now() or Math.random().

## Git
Commit or push only when asked. No AI attribution in commit messages. Never use --no-verify.
Never force-push main. Never move a release tag.

## Releasing
See RELEASING.md.

## What this repository is not
It is not itself a factory project. There is no pipeline state here to update after a change.
