# failing-tests

## When
The `tests` step of a feature story. It produces the red gate: a failing test for every acceptance criterion, with the stubs the tests need to build.

## Inputs
The story path; the worktree path; the contract paths (`bc_paths`: skip an empty member, one contract id derives to no project file); the test file globs and commands, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, each `AC-<N>`, and its contract. Where a domain file and a contract disagree, the contract is what you follow.
2. Write one or more tests per criterion, in files matching `paths.tests`; each TEST (the function or case, not the file) is named with `ac<N>` followed by a non-digit, and each FILE is named as the existing test files under `paths.tests` are named, the way the runner collects; a test that passes by design carries `green_by_design` or `wiring` in its name. Where a criterion names the place that a manifest's or another file format's own standard reads, the test reads the value at that place.
3. Write the stubs the tests need: a new symbol's signature, a body raising the language's not-implemented error, or a `VSDD-STUB` comment, in the file where the symbol belongs. A stub adds what is missing and never takes out or changes what the story's base holds (a symbol, an export, a test). Existing behaviour does not change.
4. Run the suite: every new test fails on an assertion or the stub's error, none on a build error. Commit the tests and the stubs.

A test that needs a tool the configured test command does not bring is not written with a skip: return `blocked`, kind `environment`, naming the tool, at the tests step.

## Feature flags

Only when the story names `flag`, or an item to account for named `flag-off` or `not-a-flag`: write tests in three states and name each with its state token and a criterion. `on` sets the flag on and asserts the new behaviour; `off` sets it off and asserts the behaviour that exists today; `default` sets nothing, or makes the flag source fail, and asserts the same. Name an `off` or `default` test for the `flag off` criterion and for no other. A test is in a state when its name holds the token `flag_on_<k>`, `flag_off_<k>` or `flag_default_<k>`; a moved test is its own name with `__flag_old_<k>` or `__flag_pending_<k>` added; `<k>` is the key in lower case, each run outside `a-z0-9` one `_`, none at the ends.
Where the on path writes stored data, one `off` test turns the flag on, writes, turns it off and reads. Move an existing test that the on state breaks, and no other, by adding `__` and a token: `old` where a criterion replaces everything it asserts, `pending` where the product must keep what it asserts and the flag's stories do not provide it yet; change nothing else in a moved test — leave its assertions as they are and set no flag in it; split a test the on state breaks only in part, the moved part taking the token. For a story that turns a flag on, one test reads the repository's definitions and asserts that the flag's entry serves it on. For the `startup` contract, one test runs the real source's client against a local address nothing listens on. Set a flag only through the test double the decision record names; never reach the flag service.

## Do not
- Implement behaviour.
- A red test asserts what a criterion of the story and the contract it cites state, on the public names that `supplements/interfaces.md` under the product directory and the architecture's decision records give; a name, a path or a behaviour beyond them is not written to get a red.
- The interfaces supplement stands at `.factory/specs/product/supplements/interfaces.md`, from the project directory.
- A story whose new tests all pass on its base is delivered already: change no source and no existing test to make a test fail. Commit, run the closing command (`gate red`) once to its answer (a state `pending` is the same run); its `no red test` is the record: do not act on that failure and do not run the command a second time. Return `blocked`, kind `conflict`, and say which behaviour stands on the base (the function, the file, what the new tests assert); do not search the history for the story that delivered it and name no story from a guess; where the step took lines out of the base the gate's own removal line names the commit that wrote them and its story; `gates` holds that output.
- Touch product source beyond a stub.
- Leave a file you wrote only to try the runner: remove it before the step's commit.
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. Other facts, as `tests_added`, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
