# docs

## When
The `implement` step of a docs story. Documentation of the code the story covers, each statement checked.

## Inputs
The story path; the worktree path; the documentation paths of the story's unit; the scope; the conventions file; the commands and globs, from `vsdd -C <project dir> config --json`, that command run as the whole command of its own Bash call; the git writes, `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message. Project commands run as `cd <worktree> && ...`; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

On an on-demand task the story path is what `vsdd -C <project dir> path <story id>` prints for the story id the task's words name, else none; the scope is the code the task's words name; the documentation paths of the story's unit and the conventions file are what the task's words name or Glob finds under the project directory line, else none.

## Steps
1. Read the story, the scope, and the code it covers.
2. Write the files of `paths.docs` for that code, in the project's voice.
3. Check each statement: in the code, or by running it. Note the check your summary keeps.
4. Run the configured build, test and documentation-check commands; they pass. Commit.

## Feature flags

Only when the story's code touches the flag system's documentation: keep the runbook at `flags.runbook` — `Kill switch` (how, how soon, and what a restart during an outage does to a flag that was turned off), `Verify a rollback`, where definitions are applied and how a difference between the repository and the service is found. Write the rollout plan when a story asks for one. It describes; it operates nothing.

## Do not
- Describe plans, hopes or behaviour the code does not have.
- Change source or tests (enforced).

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files`, and `unverified` with what you could not confirm, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
