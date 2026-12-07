# mutation

## When
The `implement` step of a story whose `impl_method` is `mutation`. What the mutation command runs over, and the tests that kill the surviving mutants.

## Inputs
The story path; the worktree path; the property identifiers; the thresholds from project configuration; the surviving mutants the story lists; the harness globs and commands, the harness and tests globs `paths.harness`, `paths.tests`, the mutation command `commands.mutation` and the kill-rate floors `mutation.kill_rate`, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. An id the tool cannot place means `blocked`, kind `spec_gap`, naming the id. A required input that is missing means `blocked`, not a substitute. The harness the story writes is what `commands.mutation` runs.

## Steps
1. Read the story and the modules it names.
2. Under the harness glob, write what the mutation command needs to run over them; nothing left out but generated code and what the story names.
3. Per surviving mutant the story lists, the test that kills it, in the tests glob; one no test can kill is `not_buildable`, with the reason.
4. Run the configured build, test and lint commands; they pass. Commit.
A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add.

## Do not
- Write outside `paths.harness` and `paths.tests` (enforced).
- Run `commands.mutation` yourself: a gate runs it as a job.
- Leave out a module or a mutant to raise the rate.
- Edit product source.
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `harnesses` (property, path) and any `not_buildable` with its reason go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
