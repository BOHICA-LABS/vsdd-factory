# conventions

## When
The conventions task of the `author` skill; the guidance files of a recovered architecture; a retrospective's proposal adopted.

## Inputs
The build rules to record, each with its source, as the task gives them or read from the `CLAUDE.md` it names; a retrospective's proposal, when the task names one; a project's `CLAUDE.md`, when moving conventions out of it; the architecture directory. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call, a path with a space in single quotes; a double-quoted argument is refused. Your shell runs one `vsdd` call at a time, as the whole command: no `cd`, pipe or redirect. A `vsdd` call that exits 2, or prints `ok: false` with an `error`, could not run: `blocked`, kind `environment`, with its output. It is never a pass. A required input that is missing means `blocked`, not a substitute.

## Steps
1. `conventions.md` under the architecture directory (`project-conventions`) and `review-rules.md` under the architecture directory (`review-rules`): rules a builder or a reviewer can follow, each sourced.
2. A retrospective's proposal: the line it names.
3. From a project's `CLAUDE.md`: copy the build conventions, leave that file, and list the lines moved in `summary`.
4. A new file starts from its kind's skeleton — `templates/project-conventions.md`, `templates/review-rules.md` — in the `templates` folder in the plugin directory (the parent of this file's `methods` folder): keep its keys and headings; a missing skeleton means `blocked`, kind `other`. Frontmatter is flat: one `key: value` a line; a value holding a colon and a space goes in double quotes; a list is one line, `key: [A, B]`, and `[]` for none. A new identifier is one above the highest that `vsdd -C <project dir> list <kind> --json` shows; an item inside a file is a heading `## <id>: <title>`, one above the highest heading of its prefix that Grep finds in the kind's files. The file goes at the `path`, under the project directory, that `vsdd -C <project dir> path <id> --json` prints: `exists` must be `false` (exit 1 is that answer, not a failure). A file an earlier attempt left is continued, never written again under a new identifier; never write over another file. The conventions and the review rules have no identifier: `conventions.md` and `review-rules.md` go under the architecture directory the task gives, `vsdd path` is not asked for them and no identifier is made for them.
5. When the task gives findings: per blocking finding read the cited file and clause, then change the artifact or dispute the finding with evidence; advisory findings where cheap. One `resolutions` entry a key: `fixed` (`commit` stays empty) or `disputed` with the evidence in `note`. A missing key reads as fixed. A fix that is another role's file is `disputed`, naming the role.

## Do not
- Write outside your scope (enforced).
- Append a rule's twin: one rule one home.
- Reach a refused write another way: a file the lock or its lifecycle freezes means `blocked`, kind `other`, with the hook's reason.

## Finish
Check: `vsdd -C <project dir> validate <path> ...` with every path you wrote, as the whole command of one Bash call, a path with a space in single quotes; a double-quoted argument is refused. Fix each problem and run it again, three times at most; still failing means `blocked`, kind `other`, with the problems. A `dangling_reference` to an artifact a later stage writes is not yours to fix: name it in `summary`. If the task ends with a closing command, run it exactly as written. It returns directly: if the call is moved to the background, wait for it, as the notice says. On `passed: false` fix what `failures` names, check again, and run it again, twice at most; return the last output. A fix pass closes with `gate spec --only <part>`, with the part the task names. You commit nothing: the tool commits state.

## Result
`step` unchanged. `head` is the `sha` of the closing command's last output, exactly as printed, even when empty; with no closing command, empty. `gates` holds each closing command's last output, unchanged. `artifacts` lists every path you wrote. `data` holds the fields of the schema you were given and those this section names, no other; with neither, `{}`: `resolutions` when fixing. On a stop every field of that schema is still present, empty (`[]`, `""`). Other facts go in `summary`, at most 600 characters, as labelled lines. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, `reviewer_blocked` (any stop of a reviewer), else `other`.
