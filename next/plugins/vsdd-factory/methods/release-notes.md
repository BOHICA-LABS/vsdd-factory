# release-notes

## When
The `implement` step of a docs story that asks for the notes of a release; it names the release or the commit range, and the file to write.

## Inputs
The story path; the worktree path; the release or commit range and the file to write; the commands and globs, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, `restore` and read commands only, with no attribution line in a commit message; a write refused with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` (the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by `rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; `clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read at `extended`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the story, the release or commit range, and the file to write.
2. The range a story names is read in HEAD's own history and in HEAD forms. First read HEAD's own log with its decorations, by the first-parent listing: `git -C <worktree> log --oneline --decorate --first-parent -<n>`, `-50` and, for a wide release, `-200`; `--decorate` prints each commit's short id beside the tags and branches that name it, as `(tag: v0.2.0)`. In that listing a commit's HEAD form is `HEAD~<k>`, with `<k>` the number of lines above it in the first-parent listing; counted in the plain listing, the number is wrong wherever a side branch was merged. A listing that prints fewer lines than its count has reached the history's first commit; where a listing's last line is not the history's first commit and the name stands in no line of it, read on before answering anything, with `git -C <worktree> log --oneline --decorate --first-parent --skip=<n> -<n>`, a line's `<k>` there being its number of lines above it plus `<n>`; the plain listing and a side listing are read on the same way, with `--skip=<n>` behind their own spellings, and the plain listing may instead be asked with a larger count, `-200` or `-1000`.
   Read beside the first-parent listing the plain listing, `git -C <worktree> log --format='%h %p%d %s' -<n>`: each line holds the commit's short id, then the short ids of its parents, then its decorations and its subject, and the commits of a merged side branch stand in it with the tags and branches that name them. A line that holds two parent ids is a merge, and the second of them is the tip of the side branch it merged.
   A commit that the first-parent listing does not hold lies on a merged side branch: its name stands in the plain listing, and the merge that holds it is the one whose side listing shows the name; `<a>` is the number of lines above the merge's own id in the first-parent listing, `<b>` is the number of lines above the name in `git -C <worktree> log --oneline --decorate --first-parent HEAD~<a>^2 -<n>`, and the commit is read as `HEAD~<a>^2~<b>`. A name that no side listing of a merge of the first-parent listing shows lies on a branch merged into a side branch, and the step is taken again from the side listing that holds its merge, read as `HEAD~<a>^2~<b>^2~<c>`.
   Find the release tag, the version's tag, the commit id or the branch the story names in these listings, and read the range as `HEAD~<k>..HEAD`, or as `HEAD~<a>..HEAD~<b>` where the story names both ends, by `git -C <worktree> log --oneline HEAD~<a>..HEAD~<b>`, `git -C <worktree> log --stat HEAD~<a>..HEAD~<b>` or `git -C <worktree> diff --stat HEAD~<a>..HEAD~<b>`; a range is read in no spelling that names a tag, an id or a branch inside it.
3. In a file of `paths.docs`, for a user of the product: first each breaking change with what to do, then new behaviour, then fixes.
4. Check each statement in the code at the head or by running it.
5. Run the configured build, test and documentation-check commands; they pass. Commit.
A story that names no release and no commit range: `blocked`, kind `spec_gap`.
A range one of whose ends stands neither in step 2's first-parent listing nor in its plain listing, each read to the history's first commit, is not in the worktree's history: `blocked`, naming the range and that it is not in the worktree's history.
Never edit the change log the tool renders (`release.changelog` of the configuration).

## Feature flags

Only when a release turns a flag on or removes one: say which flags of the release are turned on or removed, and keep the runbook at `flags.runbook` — `Kill switch`, `Verify a rollback` — current for the release. It describes; it operates nothing.

## Do not
- Copy commit subjects as notes.
- Describe plans, hopes or behaviour the code does not have.
- Change source or tests (enforced).
- Make a folder with `mkdir`, check something with an interpreter one-liner (`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is made by writing a file into it, a quick check is a test run by the configured command, and a scratch file goes under the temporary directory.

## Finish
- Commit everything: a story gate measures a clean worktree at its head.
- Run the closing command as given (`gate green`); again while it prints state `pending`.
- If the call is moved to the background, run the same command again: it re-attaches to the job already running and is not a second copy; do not wait for or read the background task.
- On `passed: false` act on `failures`, commit and run again, twice at most; return the last output.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` holds `test_defects`, `[]`. `files`, and `unverified` with what you could not confirm, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
