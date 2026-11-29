---
name: export-pdf
description: Converts a Markdown report to PDF with a neutral stylesheet, or one the project supplies.
argument-hint: "<file.md> [--css path]"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

Run one line of this block, with the Bash tool's `timeout` at 180000. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

```sh
vsdd export pdf '<markdown file>' --json
vsdd export pdf '<markdown file>' --css '<css file>' --json
vsdd export pdf '<markdown file>' --out '<pdf file>' --json
```

1. No file in the arguments: run nothing; say The command is /vsdd-factory:export-pdf <file.md> [--css path].
2. Paths are the person's, in their single quotes. Each option the person typed is passed before `--json`, in this order: `--css`, then `--out`. `--replace` goes on the command only when the person typed it, or after step 4's yes. Nothing else is added, so an existing target is overwritten only by the person's word.
3. Exit 0: give `output`, `bytes` and each line of `warnings`. Exit 1: nothing was written; show `reason` and `detail` and stop.
4. Exit 2: show `error`. Two errors have a next step, each only after the person's yes. The engine `is not set up on this machine`: run exactly the set-up command the message ends with, `timeout` 600000, then the first command again. The target `exists; nothing was written`: run the command again with `--replace`.
5. Never convert the file another way, and never write the PDF yourself.
6. For an author: Write the file in plain Markdown. These are printed as typed, not formatted: inline HTML, underscore emphasis, setext headings, reference links, footnotes, autolinks, indented code, an asterisk with a space on each side, a quoted line without its `>`.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
