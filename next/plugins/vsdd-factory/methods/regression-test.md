# regression-test

## When
The `tests` step of a fix story. It writes the test that reproduces the defect the story answers, so the fix has something to pass.

## Inputs
The story path; the worktree path; the contract paths (`bc_paths`: skip an empty member); the test file globs and commands, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story and the defect it answers; reproduce the defect once by hand to know it.
2. Write the test that reproduces the defect and fails for that reason, in a file of `paths.tests`; the TEST (the function or case, not the file) is named with `ac<N>` for the criterion it carries, and the FILE is named as the existing test files under `paths.tests` are named, the way the runner collects.
3. Write a stub for a new symbol only: the signature, a not-implemented body, a `VSDD-STUB` comment. A stub adds what is missing and never takes out or changes what the story's base holds (a symbol, an export, a test).
4. Run the suite: the new test fails on the defect, none on a build error. Commit.

A test that needs a tool the configured test command does not bring is not written with a skip: return `blocked`, kind `environment`, naming the tool, at the tests step.

## Feature flags

Only when the story names `flag` with `flag_change: remove` or `flag_change: withdraw`: a removal leaves no test that sets the key. With `remove`, the tests that go are the flag's `off`, `default` and `old` tests: delete the tests of the behaviour that goes and the test of the flag's definition, take the flag setting out of every other test, and write the regression test that shows the behaviour that stays with no flag set. With `withdraw`, the tests that go are the flag's `on` tests and every other test that turns the flag on: give each moved test its own name back, take the token out of the names of the `off` and `default` tests, and write no failing test.

## Do not
- Fix the defect.
- A story whose new tests all pass on its base is delivered already: change no source and no existing test to make a test fail. Commit, run the closing command (`gate red`) once to its answer (a state `pending` is the same run); its `no red test` is the record: do not act on that failure and do not run the command a second time. Return `blocked`, kind `conflict`, and say which behaviour stands on the base (the function, the file, what the new tests assert); do not search the history for the story that delivered it and name no story from a guess; where the step took lines out of the base the gate's own removal line names the commit that wrote them and its story; `gates` holds that output.
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. Other facts go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
