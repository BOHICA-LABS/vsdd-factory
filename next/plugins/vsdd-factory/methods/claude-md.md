# claude-md

## When
The `implement` step of a docs story about the project's `CLAUDE.md`, a file of `paths.docs`.

## Inputs
The story path; the worktree path; the facts the story asks `CLAUDE.md` to state; the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, the file as it is, and the conventions file.
2. Write each fact once: what the project is, its layout by the configured globs, how to build, test, lint and run it with the configured commands, and where the conventions file is.
3. Run the configured build, test and documentation-check commands; they pass. Commit.
Keep what a person wrote that is still true; name each removal in `summary`.

## Do not
- Describe the factory's process, gates or agents.
- A build convention belongs in the conventions file, which is not yours: name it in `summary`.
- Describe plans, hopes or behaviour the code does not have.
- Change source or tests (enforced).

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files`, and `unverified` with what you could not confirm, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
