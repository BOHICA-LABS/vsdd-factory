# docs-drift

## When
The docs-drift sweep of `maintain`.

## Inputs
The sweep name; the tree root; the documentation paths to compare; the source paths in scope; the commands, from `vsdd -C <project dir> config --json`, run as the whole command of its own Bash call. A command that reads runs as `cd <tree root> && ...`. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Per documentation file, list what can be checked: commands, flags, paths, names, defaults, outputs, examples.
2. Check each in the code or by a command that only reads; one that would build or write is not run, and `summary` names the statement as unverified.
3. Each statement the code contradicts is one finding: `category` `docs`, `owner` `technical-writer`, `scope` `system`; `title` one line naming the statement; `severity` `medium` where a reader who follows the statement gets a wrong result, else `low`; `key` `docs:<path>:<symbol or clause>`; `location` the documentation file, relative to the tree root, with the line and a `quote` copied from it; `observed` what it says, `expected` what the code does, `repro` the command or the code line, `spec_ref` empty.
4. A finding is fixable when the code alone decides the corrected text (a renamed command, flag, path or default), not when a person must decide what to say. `fixable` holds only keys of `findings`.
Write nothing: no file, no commit.

## Do not

## Finish
- A path that is missing or unreadable, or a comparison that did not run, means `blocked`, never `done` with an empty `findings` list.
- No drift is `done` with both lists empty; `summary` says how many statements you checked.

## Result
`step` unchanged. `head` is the commit of the tree root. `gates` is empty. `data` holds `sweep`, as given, and the two lists `findings` and `fixable`, all three on every path, the lists empty when the sweep did not compare. `summary` names what stayed unverified. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
