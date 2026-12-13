# fix-findings

## When
The `fix-<implement agent>-l<n>-p<k>` step of a review loop, and the `repair-<n>` step after a failed delivery. Per blocking finding: reproduce, root cause, smallest change, suite, commit. For a kind with no red gate, fix inside your own write scope; there are no re-frozen tests.

## Inputs
The story path; the worktree path; the blocking findings with their keys; up to ten advisory findings; for a repair, the delivery state and detail; the contract paths (`bc_paths`: skip an empty member). Project commands run as `cd <worktree> && ...`, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only; no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Per blocking finding: reproduce it, find the root cause, make the smallest change that fixes it, run the suite, commit; or dispute it, with evidence in `note`. A fix that needs a file the write hook refuses you (its refusal names the file's class and the role that writes it, and is final: reach the file no other way) is another role's: that finding is `disputed`, the hook's line and that role in `note`; fix what is yours and go on, a dispute is never a stop; `blocked`, kind `environment`, stays for an input or a tool a person supplies.
2. Make failing re-frozen tests pass.
3. Take an advisory finding where it is cheap.
4. A fix story with no findings given: the frozen regression tests are the target, as `tdd` works, minus the red gate.
5. A repair: `ci_failed`, reproduce from the detail and fix. `conflict`, resolve every marker in the worktree, `git add`, `git commit`, never abort; `blocked`, kind `conflict`, only when a marker is left and you cannot resolve it. When the delivery detail says the tool concluded the merge, there is no marker to resolve: run the green gate. A frozen test that must change: resolve and stage what is yours, then `blocked`, listing it in `test_defects`. Where the task says the delivery's conflict answer named the work the merge brought in, the fixer changes none of it; a finding on it is `disputed` with that sentence in `note`; what the fixer's own repair changed in a named file stays its own to fix: `git -C <worktree> diff <the first commit named> HEAD -- <file>` shows the lines that are yours.

## Feature flags

Only when the story names `flag`, or an item to account for named `flag-off` or `not-a-flag`: read a flag only through the one interface, with the key as a literal and the record's default as the fallback — the interface, the override variable, the definitions and the runbook are the `flags` of `vsdd -C <project dir> config --json`; the test double is the one the decision record names, and `decision` there is that record's identifier. Put every new behaviour of a story behind a flag behind the read.
Where a bypass pattern matches a line that is not a flag read, mark it `VSDD-NOT-A-FLAG:` with the reason. Where the run of F-ON names a test, change the code only where the code is at fault; otherwise return `blocked` with the test under `test_defects` and the reason.
In a story that removes a flag delete every read, the definition and the code that only the behaviour that goes reached. Never call the flag service, never write a key.

## Do not
- Edit a test; a wrong one is `disputed`, or `test_defects` in the implement stage and in a repair.
- Omit a key: a missing `resolutions` entry reads as fixed.
- Merge, rebase, push or branch (enforced).
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `resolutions`: one entry per key, `fixed` with the commit or `disputed` with evidence in `note` (an implement-stage step and a repair instead carry `test_defects`, `[]` when there are none). Other facts go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
