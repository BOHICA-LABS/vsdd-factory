---
kind: command
id: discover-collect
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.9]
---

# `vsdd discover collect`

Runs each configured feedback source and stores its output under `research/inputs/`.

## Syntax

`vsdd discover collect`

## What it does

The `collect` stage of the `discover` scan mode: "the tool runs each command configured under
`[[discover.source]]` (issue trackers, feedback, analytics exports) and stores the output". It is also the
collection inside [[command:gate-sweep]]'s job ("and the collection of configured feedback sources").

The stored files are the researcher's only input: "Files under `.factory/research/inputs/<source>/`,
which the researcher reads. The researcher has no shell and never holds a credential"
([[config:discover]], [[artifact:research-report]]).

## Who may call it

`clerk` (the `collect` stage; "clerk running `vsdd discover collect`").

## Writes

Files under `.factory/research/inputs/<source>/<UTC date>.txt`.

## Output and failure cases

One JSON object with `ok`, `state`, `files`, `sources` and `error`. `state` is `collected` (exit 0),
`nothing_configured` (exit 0, both lists empty) or `failed` (exit 1, `error` "<k> of <n> sources
failed (<name: note; …>)", each note the source's code, or its remedy for `unsafe_name`:
"[[discover.source]] name <n> cannot be a directory name; use letters, digits, '.', '_', '-',
starting with a letter or digit"). The sources run in configured order, one at a time: `/bin/sh -c <command>` in the project
root, stdin closed, stdout to a nameless temporary file in `.factory/local/tmp/`, stderr discarded (it
could carry a credential into a transcript), the caller's environment, one shared budget (`--wait`
when given, else 100 seconds). Each stored file is
`.factory/research/inputs/<name>/<UTC date>.txt`; a second collect that day replaces it; an empty
output is stored. A source's row is `{name, ok, code, path, bytes}` and its codes are `unsafe_name`
(the name cannot be a directory name; the command never runs), `duplicate_name` (a name given twice,
case-folded), `spawn_failed` (the shell could not be spawned), `exit_<n>`, `timeout` (the source's process group is killed),
`not_run` (the budget spent), `over_cap`, `not_utf8`, `not_owned`, `not_a_file`, `busy` (the write
waits on `flush.lock`), or the registry's own. `INPUT_MAX_BYTES` (256,000) is the only cap on an
input, which has no artifact kind. If `vsdd` itself is killed the source runs on; its output has no
name and never reaches the state.
