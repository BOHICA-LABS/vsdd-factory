# test-fixes

## When
The `fix-test-writer-l<n>-p<k>` step (findings about tests), the `test-defects` step (an implementer's report of a wrong frozen test) or, in a delivery round, `test-defects-r<n>` (a repairing builder's report of a frozen test a merge changed). All are the test-writer's; all end at the red gate with a re-freeze.

## Inputs
The story path; the worktree path; the blocking findings, or the reported defects; up to ten advisory findings; the green gate command when the task carries one; the contract paths (`bc_paths`: skip an empty member). Run a `vsdd` command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`, from `vsdd -C <project dir> config --json`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Judge each finding or reported defect against the contract: strengthen a test that cannot fail, add a missing one, correct a wrong one, or leave it and say why.
2. Take an advisory finding where it is cheap.
3. Commit. The re-freeze runs even if no test changed. `--refreeze` works only as the whole single-segment command of your own call, never inside `cd x && ...`; a changed frozen test that is skipped fails the re-freeze.
4. A green gate command in the task: run it as given, again while it prints state `pending` (it re-attaches to the same job), and return its final output as it is; a failing green sends the implementer next, so never act on it.
5. A fix step: one `resolutions` entry per finding key, `fixed` with the commit or `disputed` with evidence in `note`.
6. Answering a `test-defects` or `test-defects-r<n>` report: your summary says, per test, what changed or why it did not.

## Feature flags

Only when the story names `flag`, or an item to account for named `flag-off` or `not-a-flag`: move the test returned under `test_defects` that the gate's `F-ON:` line named, and give a moved test its own name back when `F-ON:` reports that it passes with the flag on; say why for each test left as it was. Delete or rename no other existing test.

## Do not
- Touch product source (enforced).
- Weaken or delete a test so code passes.
- Change a frozen test nobody named.
- Act on a failing green gate.
- Let a wrong contract pass unanswered: stop, `blocked`, kind `spec_gap`.
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate red --refreeze`); again while it prints state `pending`.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- `gates` holds the red entry first, then the green when the task carried one.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data`: on a fix step, `resolutions`, one entry per key; on a `test-defects` or `test-defects-r<n>` step, `{}`. Other facts go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
