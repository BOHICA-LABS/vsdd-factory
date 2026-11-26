# failing-tests

## When
The `tests` step of a feature story. It produces the red gate: a failing test for every acceptance criterion, with the stubs the tests need to build.

## Inputs
The story path; the worktree path; the contract paths (`bc_paths`: skip an empty member, one contract id derives to no project file); the test file globs and commands, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, each `AC-<N>`, and its contract.
2. Write one or more tests per criterion, in files matching `paths.tests`, named with `ac<N>` followed by a non-digit; a test that passes by design carries `green_by_design` or `wiring` in its name.
3. Write the stubs the tests need: a new symbol's signature, a body raising the language's not-implemented error, or a `VSDD-STUB` comment, in the file where the symbol belongs. Existing behaviour does not change.
4. Run the suite: every new test fails on an assertion or the stub's error, none on a build error. Commit the tests and the stubs.

## Do not
- Implement behaviour.
- Touch product source beyond a stub.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. Other facts, as `tests_added`, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
