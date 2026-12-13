# ci

## When
The `implement` step of a chore story that builds or changes the pipeline.

## Inputs
The story path; the worktree path; the pipeline change the story asks for; the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story and the pipeline change it asks for.
2. In files of `paths.ci`, write the pipeline: it runs the configured build, test, lint and format commands as configured, keeps the test report, and pins every action outside `actions/`, and every image, to a full commit id or digest.
3. Where the story asks for the demo job, start from `assets/demo/demo-ci.yml` in the plugin directory (the parent of this file's `methods` folder).
4. Parse each file written.
5. Run the configured build, test, lint and format commands; they pass. Commit.
A first run of the pipeline on its host is named in `summary` as not run. `summary` also names the line `ci = "required"` of `[delivery]`, for a person to set once the pipeline has run. For a story that carries `repo:`, at a hub that line stands in the delivery table of the member's own `[[repo]]` entry in the hub's `factory.toml`; the hub's own `[delivery]` line reaches a member only where its entry carries no delivery table of its own: the hub's init writes that table for each member it reads, a split of repositories writes none.
A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add. A file the story asks for outside your write scope: `blocked`, kind `spec_gap`, naming the file. Do not write it another way.
No secret value in any file: name the host's secret by reference. Change no setting of the repository on its host.

## Feature flags

Only when the decision record says the project's pipeline applies flag definitions: build that job in a chore story. It reads its key from the pipeline's secret store, and it fails on a dry run that shows the service differs from the repository. It never applies definitions itself.

## Do not
- Change existing source or tests (enforced).
- Push, open a pull request, merge, tag or make a worktree (enforced).
- Edit `factory.toml` (enforced).
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files` goes in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
