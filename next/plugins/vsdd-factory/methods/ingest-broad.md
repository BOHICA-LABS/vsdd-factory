# ingest-broad

## When
The `map` step of an `ingest`: the first pass over a codebase, before any analysis. A builder-tier pass, so the steps are mechanical.

## Inputs
The codebase path; the scope (`codebase` or the reference's name); the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. `<project dir>` is the task's `Project directory:` line, else your working directory. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. List the codebase's files with `git ls-files` in the codebase, and read enough of the tree to name the stack, the entry points and the commands a developer runs.
2. Group every source file into modules: each module small enough to be read whole in one step, each file in exactly one module.
3. Read the skeleton `templates/analysis.md` in the plugin directory (the parent of this file's `methods` folder) with the Read tool (the shell lists nothing outside the project), then write the analysis over it: the inventory as `<project dir>/.factory/analysis/<scope>/inventory.md`, `pass: broad`, with `title`, `pass`, and the body — the stack, the entry points, the commands found, the module table, every source file named under its module. The shell is for read-only commands. Every line the skeleton carries as an HTML comment is a place to fill, and the analysis replaces each and keeps none.
4. Count the source files you covered and name what you could not establish. `git -C <codebase path> ls-files | wc -l` counts the tracked files; the source files are those the `[paths]` source globs match.
5. Cap: at most 24,000 bytes a file and 40 files a scope — split before the cap, merge before the count.

## Do not
- Analyse behaviour: this pass maps, it does not explain.
- Return a module you have not bounded.
- Return with no module: a codebase with no source file is `blocked`, `environment`.
- Run anything that builds, installs or starts the code.

## Finish
No closing command. Before you return, check the inventory names every source file exactly once, no module is over one step of reading, and the file is within the cap of its kind.

## Result
`step` unchanged. `head` is empty: you commit nothing. `gates` is empty. `data` holds `modules`: a list of rows, each row's `name`, `language`, `paths` and `files` (`files` an integer), so the module map can be checked as data. `Covered: <n> of <m> files` and `Low confidence:` go in `summary`. On a stop every `data` field is present and empty. `blocked`, `environment`: no codebase path or no source file. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
