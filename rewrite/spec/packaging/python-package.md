---
kind: packaging
id: python-package
package: B3
sources: [BLUEPRINT.md#4.1, hooks.md#2.4, packaging.md#after-cutover]
---

# The Python package

All shipped Python is one standard-library package, `py/vsdd/`, shared by the hook entry and the `vsdd` command
(decision D5 in [[packaging:packaging-decisions]]). The blueprint's module list is authoritative:

- Shared core: `project.py`, `config.py`, `frontmatter.py`, `events.py`, `schema.py` (a small JSON Schema checker);
  beside them `config_edit.py` (one `factory.toml` key set in the file's text), `globs.py` (the tool's one glob
  semantics, `*` and `?` under `/`), `grounding.py` (grounds a review finding in the tree it reviews, H7's) and
  `scenario_text.py` (the scenario-text check behind decision D10's early read-wall block).
- Sub-packages: `hooks/`, `rules/`, `policy/`, `state/`, `gates/`, `delivery/`, `observe/`, `export/`, `doctor/`,
  `flags/`, `cli/`.

Who owns what:

- `py/vsdd/hooks/` and `py/vsdd/rules/` — the hooks design: the runner, whose modules are listed once, under
  "Layout" in [[topic:hook-runner]], and one module per rule ([[table:rules]]); beside it `workflow_manifest.py`
  and the generated, committed `workflow-scripts.toml` it reads (the workflow manifest,
  [[packaging:workflow-manifest]]).
- `py/vsdd/policy/` — the three policy tables `walls.toml`, `classes.toml`, `artifacts.toml`
  ([[table:walls]], [[table:path-classes]], [[table:artifacts]]).
- `py/vsdd/state/`, `py/vsdd/gates/`, `py/vsdd/delivery/` — the state design: stores, survey, checkpoint, routes,
  status, briefing; gate commands and jobs; story delivery and release.
- `py/vsdd/observe/` and `py/vsdd/export/` — the operator tools behind [[command:events]] and [[command:obs]]
  (`log.py`, `queries.py`, `stack.py`) and behind [[command:export-pdf]] and [[command:render-diagram]]
  (`engine.py`, `markdown.py`).
- `py/vsdd/doctor/` — the checks of [[command:doctor]]: the check table (`table.py`), the report builder
  (`report.py`), the child-process helpers (`proc.py`), the check modules and the terminal shim (`shim.py`).
- `py/vsdd/flags/` — the feature-flag machinery of [[topic:feature-flags]] (package F1): the `[flags]` keys and
  their checks (`settings.py`), the flag record's computed state (`records.py`), the pattern scanner
  (`scanner.py`) and the story checks (`story_checks.py`, F2's).
- `py/vsdd/cli/` — one module per operator subcommand, owned by this design
  ([[command:doctor]], [[command:events]], [[command:obs]], [[command:repos-scan]], [[command:export-pdf]],
  [[command:render-diagram]], [[command:version]]).

Entry files beside the package: `py/hook.py` for hooks (hooks design) and `py/cli.py`, the entry for the `vsdd`
command ([[packaging:cli-entry]]), both started through the one launcher.

Shipped Python imports only standard-library modules and the `vsdd` package, and none of the network modules
(lint L-PY, [[table:lint-checks]]). The `hooks.json` file is generated from `py/vsdd/hooks/registry.py`
([[topic:single-sources]]).
