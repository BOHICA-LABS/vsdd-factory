# tdd

## When
The `implement` step of a feature story. Strict TDD against the tests frozen at the red gate: one failing test at a time, least code, suite, commit.

## Inputs
The story path; the worktree path; the contract paths (`bc_paths`: skip an empty member); the conventions file; the commands and path globs, from `vsdd -C <project dir> config --json`. Run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, the contracts and the conventions; run the suite and see the frozen tests fail. Where a domain file and a contract disagree, the contract is what you follow.
2. Take one failing test: write the least code that passes it honestly, run the suite, commit. Drop the `VSDD-STUB` marker as a stub becomes real. A stub the tests step left for behaviour that another story of the plan delivers is not this story's: do not make it real and do not take out its `VSDD-STUB` marker (the green gate does not pass while the marker remains); stop: `blocked`, kind `conflict`, naming the function, its file and the story that delivers it where the story's own files name one.
3. Refactor on green. Lint and format pass before you commit.

## Feature flags

Only when the story names `flag`, or an item to account for named `flag-off` or `not-a-flag`: read a flag only through the one interface, with the key as a literal and the record's default as the fallback — the interface, the override variable, the definitions and the runbook are the `flags` of `vsdd -C <project dir> config --json`; the test double is the one the decision record names, and `decision` there is that record's identifier. In the flag's owning story write its definition, serving the default in every environment it defines; in a story with `flag_change: enable`, change that flag's entry and nothing else. Put every new behaviour of a story behind a flag behind the read.
Where a bypass pattern matches a line that is not a flag read, mark it `VSDD-NOT-A-FLAG:` with the reason. Where the run of F-ON names a test, change the code only where the code is at fault: the story must keep, with the flag on, what the test asserts; otherwise return `blocked` with the test under `test_defects` and the reason, so that the test-writer moves it or gives it its name back.
In a story that removes a flag delete every read, the definition and the code that only the behaviour that goes reached. Never call the flag service, never write a key.

## Do not
- Edit, skip, delete or re-freeze a test (enforced).
- Leave a `VSDD-STUB` marker behind, but for a stub of another story's behaviour: step 2 stops there.
- Change existing behaviour a test already pins.
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.
A frozen test that is wrong: stop, `blocked`, kind `other`, and list it in `test_defects` (`path`, `test`, `reason`); when none, `test_defects` is `[]`. A contract no code can satisfy: `blocked`, kind `spec_gap`.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, empty when there are none. Other facts go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
