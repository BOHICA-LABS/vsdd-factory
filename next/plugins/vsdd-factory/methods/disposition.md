# disposition

## When
The `disposition` step of an `ingest` with `as: reference`: the per-capability verdict on what a port takes from the reference repository.

## Inputs
The reference repository's path and name (the scope); the brief of the port and the guidance it names, or the paths to read them from; the `port.md` analysis of the scope. `<project dir>` is the task's `Project directory:` line, else your working directory. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. For each capability of the analysis: dispose of it as `model` (the reference code is the model to rebuild from), `reimplement` (only its behaviour matters), `enhance` (carry it over and improve it) or `leave` (stay out of the port).
2. Give the reason, citing the brief's clause or the guidance, and the reference code in `ingest-deepen`'s citation form.
3. Write `<project dir>/.factory/analysis/<scope>/disposition.md`, `pass: disposition`, from the skeleton `templates/analysis.md` in the plugin directory (the parent of this file's `methods` folder): `title`, `pass`; one entry per capability. The shell is for read-only commands. Every line the skeleton carries as an HTML comment is a place to fill, and the disposition replaces each and keeps none.
4. Cap: at most 24,000 bytes a file and 40 files a scope — split before the cap, merge before the count.

## Do not
- Dispose of a capability neither a brief clause nor a guidance line covers: name it instead.
- Enhance silently: an enhancement is a stated disposition with its reason.

## Finish
No closing command. Before you return, check every capability of the analysis has one disposition, a reason that cites, and a reference citation.

## Result
`step` unchanged. `head` is empty: you commit nothing. `gates` is empty. `data` holds `{}`. `Covered: <n> of <m> files` and `Low confidence:` go in `summary`. On a stop every `data` field is present and empty. `blocked`, `environment`: no codebase path or no source file. Neither the brief nor the guidance reaches you means a stop of `blocked`, kind `environment`. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
