# ui-tests

## When
The `tests` step of a story whose `tests_method` is `ui-tests`. Component tests per acceptance criterion, from the story's screens.

## Inputs
The story path; the worktree path; the contract paths (`bc_paths`: skip an empty member, one contract id derives to no project file); the story's `screens`, each id through `vsdd path`; the test file globs and commands, the tests glob `paths.tests`, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. An id the tool cannot place means `blocked`, kind `spec_gap`, naming the id. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, each `AC-<N>`, its contract, the screens.
2. Call `mcp__storybook__get-storybook-story-instructions` before writing a story file, and `mcp__storybook__list-all-documentation` for the components that exist. With no Storybook tool, read Storybook's `index.json` instead; with neither, work from the screens and the components that exist, and say so in `summary`.
3. Per criterion one component test or more in the tests glob, named with `ac<N>` then a non-digit: each state the criterion or its screen names, and what a keyboard or a screen reader meets where the criterion says so; one that passes by design carries `green_by_design` or `wiring`.
4. Write the stubs the tests need: a new symbol's signature, a body raising the language's not-implemented error, or a `VSDD-STUB` comment, in the file where the symbol belongs. Existing behaviour does not change.
5. Run the suite: each new test is in the report and fails on an assertion or the stub's error, none on a build error; one the report lacks is a command missing. Commit.
A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add.

## Do not
- Write outside `paths.tests`, but for a stub in `paths.source` before the red gate (enforced).
- Implement a component.
- Write a test that only records what is rendered.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. Other facts, as `tests_added`, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
