# decompose

## When
The outline step of a `plan` run.

## Inputs
The spec paths; the scope: `full` or `delta`; the readiness chores the task names. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call, a path with a space in single quotes; a double-quoted argument is refused. Your shell runs one `vsdd` call at a time, as the whole command: no `cd`, pipe or redirect. A `vsdd` call that exits 2, or prints `ok: false` with an `error`, could not run: `blocked`, kind `environment`, with its output. It is never a pass. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Contracts in scope: all of them on a `full` scope; those the cycle added or changed on a `delta` scope. No contract in scope: `blocked`, kind `spec_gap`.
2. An epic a capability: `epic.md` (`epic`) at the `path` the rule below gives; the readiness chores in `E-0`. A readiness chore is what the task names, built by `devops` (the scaffold, the harness, the CI), and carries no documentation: a README, a guide, any file of `paths.docs` that the spec asks for is a `docs` story of the outline (its green gate runs `docs_check`); beside the runbook's story of the Feature flags paragraph the outline plans no documentation the spec does not ask for. Where `build` is empty (`commands` of `vsdd -C <project dir> config --json`) no chore's title says that the product builds, installs or is published: the scaffold is the layout, the manifest's keys where `paths.manifests` names a manifest (`paths` of the same call), and an import the test command runs; where it names none the scaffold is the layout and an import the test command runs.
3. Per epic its stories: `S-<epic>.<NN>`, each with its title, its contracts, `depends_on`, and one builder pass; a clone is a `facade` story, a port a `port` story; a story with a red gate is behaviour with its own tests (its test-writer writes them at its tests stage), so the outline cuts a contract into no story of tests alone and no story whose only work is the export or the wiring of behaviour another story of the outline delivers: that work rides in the story that delivers the behaviour; a contract is given to more than one story only where each delivers clauses of it the others do not, and each title says which; a bug is one `fix` story.
4. Every contract in scope is in a story; no story waits on a story that waits on it.
5. A new file starts from its kind's skeleton — `templates/epic.md` — in the `templates` folder in the plugin directory (the parent of this file's `methods` folder): keep its keys and headings; a missing skeleton means `blocked`, kind `other`. Frontmatter is flat: one `key: value` a line; a value holding a colon and a space goes in double quotes; a list is one line, `key: [A, B]`, and `[]` for none. A new identifier is one above the highest that `vsdd -C <project dir> list <kind> --json` shows; an item inside a file is a heading `## <id>: <title>`, one above the highest heading of its prefix that Grep finds in the kind's files. The file goes at the `path`, under the project directory, that `vsdd -C <project dir> path <id> --json` prints: `exists` must be `false` (exit 1 is that answer, not a failure). A file an earlier attempt left is continued, never written again under a new identifier; never write over another file.
6. When the task gives findings: per blocking finding read the cited file and clause, then change the artifact or dispute the finding with evidence; advisory findings where cheap. One `resolutions` entry a key: `fixed` (`commit` stays empty) or `disputed` with the evidence in `note`. A missing key reads as fixed. A fix that is another role's file is `disputed`, naming the role.

## Feature flags

Only while the project's flags are on: apply `flags.require` to every story of the outline. Give the stories of one feature one flag, and put a story the setting does not require behind a flag when it merges before its feature is complete; an exemption is `flag_exempt` with the reason. Order a story behind a flag after the interface, the runbook and its flag's owning story, and with the stories that build the flag system plan a `docs` story for the runbook and the stories the record's heading "Existing flag reads" names. For a request to turn a flag on or to remove one, name the flag and write `flag_change`. Whether flags are on, and what they require, is `flags.state` and `flags.require` of `vsdd -C <project dir> status --json`; no `flags` there, the project is not on.
While the flags are not on, name no flag and stop for none; a task that asks for one there is `blocked`, kind `other`.

## Do not
- Write outside your scope (enforced).
- Write a story file.
- Assign waves: the tool computes them.
- Reach a refused write another way: a file the lock or its lifecycle freezes means `blocked`, kind `other`, with the hook's reason.

## Finish
Check: `vsdd -C <project dir> validate <path> ...` with every path you wrote, as the whole command of one Bash call, a path with a space in single quotes; a double-quoted argument is refused. Fix each problem and run it again, three times at most; still failing means `blocked`, kind `other`, with the problems. A `dangling_reference` to an artifact a later stage writes is not yours to fix: name it in `summary`. No closing command: return when the outline is complete and every contract in scope is in a story. You commit nothing: the tool commits state.

## Result
`step` unchanged. `head` is empty: this method has no closing command. `gates` is empty. `data` holds the fields of the schema you were given and those this section names, no other; with neither, `{}`: `epics`, each epic with `id`, `title` and `contracts`, and `stories`, each story with `id`, `title` and `depends_on`; `resolutions` when fixing. On a stop every field of that schema is still present, empty (`[]`, `""`). Other facts go in `summary`, at most 600 characters, as labelled lines. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, `reviewer_blocked` (any stop of a reviewer), else `other`.
