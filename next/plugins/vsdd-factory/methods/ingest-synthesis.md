# ingest-synthesis

## When
The close of an `ingest`: the one file that says what the codebase as a whole does, built from the analysis files of the scope.

## Inputs
The codebase path; the scope; the analysis files of the scope. `<project dir>` is the task's `Project directory:` line, else your working directory. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the analysis files of the scope, and the code behind any claim you are about to carry over.
2. Write `<project dir>/.factory/analysis/<scope>/synthesis.md`, `pass: synthesis`, from the skeleton `templates/analysis.md` in the plugin directory (the parent of this file's `methods` folder): `title`, `pass`, and the body — behaviour across modules, the dependency picture, the conventions, and each contradiction settled against the code. The shell is for read-only commands. Every line the skeleton carries as an HTML comment is a place to fill, and the synthesis replaces each and keeps none.
3. Rank the low-confidence areas, the places the analyses disagree or stay silent, worst first.
4. Settle every contradiction against the code, not against the majority of the analyses.
5. Cap: at most 24,000 bytes a file and 40 files a scope — split before the cap, merge before the count.

## Do not
- Carry a claim with no code citation.
- Repeat the module table: the synthesis reads across modules, the inventory under it.

## Finish
No closing command. Before you return, check every claim in `synthesis.md` carries a citation in `ingest-deepen`'s form, and the low-confidence areas are ranked.

## Result
`step` unchanged. `head` is empty: you commit nothing. `gates` is empty. `data` holds `{}`. `Covered: <n> of <m> files` and `Low confidence:` go in `summary`. On a stop every `data` field is present and empty. `blocked`, `environment`: no codebase path or no source file. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
