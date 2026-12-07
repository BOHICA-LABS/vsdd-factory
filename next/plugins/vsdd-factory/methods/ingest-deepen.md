# ingest-deepen

## When
The `analyze` step of an `ingest`, and the round of corrections after validation. The pass that reads each module and records how it behaves.

## Inputs
On an on-demand task the codebase path is the project directory line; the scope is the conformed file the task's words name; the module or the targets are the task's words; the paths of the analysis files of the scope are what Glob finds under the project directory line's .factory/analysis/, else none; a correction round's findings are the task's words, else none.

The codebase path; the scope; the module or the targets, verbatim from the workflow; paths of the analysis files of the scope; for a correction round, the findings in the task, each with its key. `<project dir>` is the task's `Project directory:` line, else your working directory. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Per module, record in the module's analysis file: the behaviours (trigger, effect, error cases), the conventions the code follows, the dependencies, and the existing tests with what each covers. Everything cited.
2. The citation form: `<path>:<line>` or `<path>:<first>-<last>` in one pair of backticks, the path relative to the codebase root exactly as `git ls-files -z` gives it, never in git's quoted form, so a space or a non-ASCII letter in a name is kept.
3. Read the skeleton `templates/analysis.md` in the plugin directory (the parent of this file's `methods` folder) with the Read tool (the shell lists nothing outside the project), then write the analysis over it to `<project dir>/.factory/analysis/<scope>/<slug>.md`, `pass: deepen`, with `title`, `pass`. The shell is for read-only commands. Every line the skeleton carries as an HTML comment is a place to fill, and the analysis replaces each and keeps none.
4. Findings in the task make it a correction round: per key, read the cited code, then correct the file or dispute with the citation, and fill `resolutions`, one entry per key. A claim the code contradicts moves under `## Retracted` in the file that made it.
5. Cap: at most 24,000 bytes a file and 40 files a scope — split before the cap, merge before the count.

## Feature flags

Only when the task reads existing code: list every flag mechanism each module uses, with file citations: a flag library or client, and hand-made switches such as environment variables, configuration booleans or a settings table that turn behaviour on and off. For each: the shape of a read and where definitions are kept. Say `none found` when that is the answer.

## Do not
- Run the suite: you analyse, the gates measure.
- Copy a claim unread from an earlier analysis.

## Finish
No closing command. Before you return, check every claim in the files you wrote or corrected carries a citation in the form above, and every finding key is answered in `resolutions`.

## Result
`step` unchanged. `head` is empty: you commit nothing. `gates` is empty. `data` holds `{}`; in a correction round `resolutions`, one entry per key with the correction or the dispute and its citation. `Covered: <n> of <m> files` and `Low confidence:` go in `summary`. On a stop every `data` field is present and empty. `blocked`, `environment`: no codebase path or no source file. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
