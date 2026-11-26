# equivalence-tests

## When
The `tests` step of a port story. It freezes the reference's behaviour as fixtures and writes the tests the port must pass to be its equal.

## Inputs
The story path; the worktree path; the reference's path, as the story file gives it (none given: `blocked`, kind `environment`); the contract paths (`bc_paths`: skip an empty member); the test file globs and commands, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, each `AC-<N>`, and the reference.
2. Per criterion, keep the reference's behaviour as fixtures: recorded inputs and outputs, checked into the tests directory.
3. Write the test that the port equals the reference for that criterion, in a file of `paths.tests`, named with `ac<N>` followed by a non-digit.
4. Write the stubs for the port's entry points: signatures, not-implemented bodies, `VSDD-STUB` comments.
5. Run the suite: every new test fails on the stub's error or an assertion, none on a build error. Commit.

## Do not
- Change the reference or its fixtures to suit the port.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. Other facts go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
