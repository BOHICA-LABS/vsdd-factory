# repo-setup

## When
The `implement` step of a chore story. What the story lists, so the configured build, test, lint and format commands run and pass: layout, manifests, first source and test file, CI, repository configuration.

## Inputs
The story path; the worktree path; what the story must set up; the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story and the list of what it must set up.
2. Build it: the layout, the manifests, the first source and test file, the CI, the repository configuration, each item the story lists. The first source file holds no behaviour: the package's own file with its docstring, or exactly the file the story's criterion names, with no module, function or behaviour that a contract states and no public name the interfaces supplement (`.factory/specs/product/supplements/interfaces.md`) does not give; the first test imports the package and asserts nothing of its behaviour. Where the story lists a task runner, start from `assets/scaffold/justfile` in the plugin directory (the parent of this file's `methods` folder). A greenfield project's first manifest is merged without a person's decision when it holds nothing but the keys of `project` that pass unread (`name`, `version`, `description`, `readme`, `requires-python`, `license`, `authors`, `urls`, `scripts`), `build-system.build-backend`, dependencies the approved list holds (the rows of `.factory/specs/architecture/dependencies.toml`; `delivery.dependency_changes` in `vsdd -C <project dir> config --json` says whether the rule applies) and the tool tables that pass unread (`tool.ruff`, `tool.pytest`, `tool.mypy`, `tool.coverage`, and of `tool.uv` `package`, `managed`, `required-version`, `default-groups`, `build-backend`, `cache-keys`, `cache-dir`, `no-cache`, `compile-bytecode`, `link-mode`, `concurrent-downloads`, `concurrent-builds`, `concurrent-installs`, `python-preference`, `python-downloads`, `preview-features`); anything else in it, and any dependency beyond the approved list, asks a person at the delivery: write it only when the story asks for it, and name it in `summary`; a tool the toolchain's own commands need (the test runner, a linter, a build backend) is such a dependency unless the approved list holds its row.
3. Run the configured build, test, lint and format commands; they pass. Commit.
A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add.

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

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files` goes in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
