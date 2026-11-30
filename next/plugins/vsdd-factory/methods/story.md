# story

## When
A write, refine or split step of a `plan` run, one step an epic; the story-draft step of a `feature` run; the story task of the `author` skill.

## Inputs
The epic's outline entry; on a fast route, the delta record path, the route's stories and the readiness chores to write; for a fix, the findings inline. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call, a path with a space in single quotes; a double-quoted argument is refused. Your shell runs one `vsdd` call at a time, as the whole command: no `cd`, pipe or redirect. A `vsdd` call that exits 2, or prints `ok: false` with an `error`, could not run: `blocked`, kind `environment`, with its output. It is never a pass. A required input that is missing means `blocked`, not a substitute.

On an on-demand task the epic's outline entry is the epic and the contracts the task's words name, found by Glob under the Stories directory line, else none; the delta record path, the route's stories, the readiness chores and the findings are none, as the prompt's last line declares.

## Steps
1. Per story, the `story` skeleton at the `path` the rule below gives: in a `plan` run under the outline's identifier — the outline gives every story its identifier, so the parallel write steps mint none; on a fast route each story the route lists gets a new identifier by the rule below. `tests_method` and `impl_method` only where the kind's own method does not fit, and only a method the stage's agent lists: test-writer `ui-tests`, `e2e-tests`; implementer `ui-implementation`, `data-migration`, `sdk-generation`; verifier `fuzzing`, `mutation`, `security-scan`, `performance`, `clone-fidelity`; devops `ci`, `toolchain`, `observability`; technical-writer `claude-md`, `release-notes`.
2. `### AC-<N> (<contract id>)`: one contract a heading, an outcome a test can decide; edge cases `EC-<N>`.
3. Check: each contract in a criterion; no placeholder; no file-and-line citation; a bug is a `fix` story with a regression-test criterion; over the plan gate's size, split, or name it in `summary`.
4. On a fast route: readiness chores first, then a story a repository, joined by `depends_on`, approved contracts only.
5. A new file starts from its kind's skeleton — `templates/story.md` — in the `templates` folder in the plugin directory (the parent of this file's `methods` folder): keep its keys and headings; a missing skeleton means `blocked`, kind `other`. Frontmatter is flat: one `key: value` a line; a value holding a colon and a space goes in double quotes. A new identifier is one above the highest that `vsdd -C <project dir> list <kind> --json` shows; an item inside a file is a heading `## <id>: <title>`, one above the highest heading of its prefix that Grep finds in the kind's files. The file goes at the `path`, under the project directory, that `vsdd -C <project dir> path <id> --json` prints: `exists` must be `false` (exit 1 is that answer, not a failure). A file an earlier attempt left is continued, never written again under a new identifier; never write over another file.
6. When the task gives findings: per blocking finding read the cited file and clause, then change the artifact or dispute the finding with evidence; advisory findings where cheap. One `resolutions` entry a key: `fixed` (`commit` stays empty) or `disputed` with the evidence in `note`. A missing key reads as fixed. A fix that is another role's file is `disputed`, naming the role.

## Do not
- Write outside your scope (enforced).
- Plan waves: the tool computes them.
- Change a contract: `blocked`, kind `spec_gap`.
- Edit a delivered story.
- Reach a refused write another way: a file the lock or its lifecycle freezes means `blocked`, kind `other`, with the hook's reason.
- Name, propose or record a feature flag: this method does not carry that duty yet; a task that asks for it means `blocked`, kind `other`.

## Finish
Check: `vsdd -C <project dir> validate <path> ...` with every path you wrote, as the whole command of one Bash call, a path with a space in single quotes; a double-quoted argument is refused. Fix each problem and run it again, three times at most; still failing means `blocked`, kind `other`, with the problems. A `dangling_reference` to an artifact a later stage writes is not yours to fix: name it in `summary`. If the task ends with a closing command, run it exactly as written. It returns directly: if the call is moved to the background, wait for it, as the notice says. On `passed: false` fix what `failures` names, check again, and run it again, twice at most; return the last output. The closing command is `gate plan --story <id>`, once for each story the task names; `vsdd -C <project dir> coverage --json` then says which contracts in scope sit under `uncovered`: each goes in `summary`. You commit nothing: the tool commits state.

## Result
`step` unchanged. `head` is the `sha` of the closing command's last output, exactly as printed, even when empty; with no closing command, empty. `gates` holds each closing command's last output, unchanged. `artifacts` lists every path you wrote. `data` holds the fields of the schema you were given and those this section names, no other; with neither, `{}`: `units`, each copied from the `unit` of its story's passing gate output; `resolutions` when fixing. On a stop every field of that schema is still present, empty (`[]`, `""`). Other facts go in `summary`, at most 600 characters, as labelled lines: `Oversized:`, `Untraced:`. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, `reviewer_blocked` (any stop of a reviewer), else `other`.
