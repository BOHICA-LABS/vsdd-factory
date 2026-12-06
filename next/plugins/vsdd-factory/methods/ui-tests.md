# ui-tests

## When
The `tests` step of a story whose `tests_method` is `ui-tests`. Component tests per acceptance criterion, from the story's screens.

## Inputs
The story path; the worktree path; the contract paths (`bc_paths`: skip an empty member, one contract id derives to no project file); the story's `screens`, each id through `vsdd path`; the test file globs and commands, the tests glob `paths.tests`, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. An id the tool cannot place means `blocked`, kind `spec_gap`, naming the id. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, each `AC-<N>`, its contract, the screens.
2. Call `mcp__storybook__get-storybook-story-instructions` before writing a story file, and `mcp__storybook__list-all-documentation` for the components that exist. With no Storybook tool, read Storybook's `index.json` instead; with neither, work from the screens and the components that exist, and say so in `summary`.
3. Per criterion one component test or more in the tests glob: each state the criterion or its screen names, and what a keyboard or a screen reader meets where the criterion says so; each TEST (the function or case, not the file) is named with `ac<N>` then a non-digit, and each FILE is named as the existing test files the tests glob holds are named, the way the runner collects; one that passes by design carries `green_by_design` or `wiring`.
4. Write the stubs the tests need: a new symbol's signature, a body raising the language's not-implemented error, or a `VSDD-STUB` comment, in the file where the symbol belongs. Existing behaviour does not change.
5. Run the suite: each new test is in the report and fails on an assertion or the stub's error, none on a build error; one the report lacks is a command missing. Commit.
A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add.

## Feature flags

Only when the story names `flag`, or an item to account for named `flag-off` or `not-a-flag`: write tests in the three states `on`, `off` and `default`, each named with its state token and a criterion, and set a flag only through the test double the decision record names; never reach the flag service. A test the on state breaks is moved, never dropped, and an `off` or `default` test is named for the `flag off` criterion alone. A test is in a state when its name holds the token `flag_on_<k>`, `flag_off_<k>` or `flag_default_<k>`; a moved test is its own name with `__flag_old_<k>` or `__flag_pending_<k>` added; `<k>` is the key in lower case, each run outside `a-z0-9` one `_`, none at the ends.

## Do not
- Write outside `paths.tests`, but for a stub in `paths.source` before the red gate (enforced).
- Implement a component.
- Write a test that only records what is rendered.
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. Other facts, as `tests_added`, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
