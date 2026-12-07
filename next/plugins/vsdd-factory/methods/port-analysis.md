# port-analysis

## When
The `port-analysis` step of an `ingest` with `as: reference`: what a reference repository can give a port, before anyone decides what to carry over.

## Inputs
The reference repository's path and name (the scope); the capability or targets to analyse, verbatim from the workflow; paths of the analysis files of the scope. `<project dir>` is the task's `Project directory:` line, else your working directory. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. For each behaviour of the reference code in scope: state it language-neutrally, so a story can carry it to another language, and cite the code that shows it in `ingest-deepen`'s citation form.
2. Name the reference tests that are each behaviour's oracle: the test a ported implementation must pass to prove the same behaviour.
3. Record the idioms of the source language that do not translate, and the file formats that must stay byte for byte on the other side.
4. Write `<project dir>/.factory/analysis/<scope>/port.md`, `pass: port`, from the skeleton `templates/analysis.md` in the plugin directory (the parent of this file's `methods` folder): `title`, `pass`. The shell is for read-only commands. Every line the skeleton carries as an HTML comment is a place to fill, and the analysis replaces each and keeps none.
5. Cap: at most 24,000 bytes a file and 40 files a scope — split before the cap, merge before the count.

## Do not
- Decide what is carried over: the disposition pass does.
- Translate code: state behaviour a port can be held to.

## Finish
No closing command. Before you return, check each behaviour carries its oracle test and its citation, and the byte-for-byte formats are listed.

## Result
`step` unchanged. `head` is empty: you commit nothing. `gates` is empty. `data` holds `{}`. `Covered: <n> of <m> files` and `Low confidence:` go in `summary`. On a stop every `data` field is present and empty. `blocked`, `environment`: no codebase path or no source file. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
