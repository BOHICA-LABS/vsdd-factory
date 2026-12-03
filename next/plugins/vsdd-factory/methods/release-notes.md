# release-notes

## When
The `implement` step of a docs story that asks for the notes of a release; it names the release or the commit range, and the file to write.

## Inputs
The story path; the worktree path; the release or commit range and the file to write; the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, the release or commit range, and the file to write.
2. Read the commits of the range with git's read commands.
3. In a file of `paths.docs`, for a user of the product: first each breaking change with what to do, then new behaviour, then fixes.
4. Check each statement in the code at the head or by running it.
5. Run the configured build, test and documentation-check commands; they pass. Commit.
A story that names no release and no commit range: `blocked`, kind `spec_gap`.
Never edit the change log the tool renders (`release.changelog` of the configuration).

## Feature flags

Only when a release turns a flag on or removes one: say which flags of the release are turned on or removed, and keep the runbook at `flags.runbook` — `Kill switch`, `Verify a rollback` — current for the release. It describes; it operates nothing.

## Do not
- Copy commit subjects as notes.
- Describe plans, hopes or behaviour the code does not have.
- Change source or tests (enforced).

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files`, and `unverified` with what you could not confirm, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
