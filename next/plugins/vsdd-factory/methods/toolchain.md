# toolchain

## When
The `implement` step of a chore story that makes the configured commands run and report: version pins, linter and formatter configuration, the test runner's configuration and its report.

## Inputs
The story path; the worktree path; the commands the story must make run and report; the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute. A recovered `specs/architecture/toolchain.toml`, when the project has one, holds `[commands]` with the loader's keys and `[paths]` with the loader's classes as lists and nothing else; the apply refuses a file that carries any other key whole, and `vsdd validate` names the key.

## Steps
1. Read the story and the commands it targets.
2. Run each configured command and note which fails and why.
3. Write the configuration in files of `paths.repo_config` and `paths.manifests`. Where the configured test command names a runner that does not exist, create it; where the project has no test file, create a first test; each a new file. The first test shows only that the runner runs and reports: it imports the package and asserts no value a function returns; what the product must answer is the test-writer's, from a contract.
4. Run the test command and read the report at the path `commands.test_report` names. The report lists every test the command ran before the gate is run.
5. Run the configured build, test, lint and format commands; they pass. Commit.
A new dependency is named in `summary`.
Never make a command pass by weakening it, unless the story says so.
A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add. A file the story asks for outside your write scope: `blocked`, kind `spec_gap`, naming the file. Do not write it another way.

Where every listed item already stands and every configured command passes, change nothing: answer `done`, say in `summary` that nothing was left to change and at which commit, and never invent a change.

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
- A failed gate over the story's own file is the story's to cure: the builder lists the files its branch made (the names its branch changed against its base, by the git reads the Inputs grant) and rewrites its own failing test; product source is never changed to fit a test.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files` goes in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
