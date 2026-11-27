---
kind: command
id: render-diagram
package: T5
sources: [BLUEPRINT.md#4.9, packaging.md#2.10, BLUEPRINT.md#2.1]
---

# `vsdd render diagram`

Operator tool. `vsdd render diagram <file>` renders a Mermaid file to SVG or PNG through a pinned package run with
`npx`; exports Excalidraw and draw.io files when their command-line tools are installed, and otherwise says the
source file is the deliverable.

## Syntax

`vsdd render diagram <file.mmd|.excalidraw|.drawio> [--format svg|png] [--out <file>] [--replace]`

`needs="initialised"`; direct (`--wait` is accepted and unused). `--format` defaults to `svg`. Relative paths are
taken from the invocation's start directory (`-C` or the working directory). Without `--out` the target is the
source with its suffix replaced by the format, beside the source as named; a symlink is not followed.

## Who may call it

Run by the main session. The tool checks no caller: the `[callers]` table is the hook runner's to enforce.

## The engines

One table from the source's suffix to the engine and its arguments:

- `.mmd`: `npx --no -- @mermaid-js/mermaid-cli@12.2.0 -q -i <source> -o <file>`;
- `.excalidraw`: `excalidraw render <source> --out <file>`;
- `.drawio`: `drawio --export --output <file> <source>`.

The Node floor and the `npx --no -- <pin> ...` rule of [[command:export-pdf]] hold for `.mmd`; its engine missing
is exit 2 with the set-up command, which a person runs once (it downloads about 1.3 GB):

    npx -y @mermaid-js/mermaid-cli@12.2.0 --version

`drawio` and `excalidraw` are found on `PATH` only. When a program of that name is not there, the call answers
`no_exporter` with exit 0: `rendered: false`, the source file the deliverable. The answer comes after the
target's other refusals — suffix, region, managed directories, a missing directory — which are exit 2 whether
the exporter is there or not; only the check that the target already exists is waived, since a call with no
exporter writes nothing. The engine is looked up once: no engine runs past the answer, so the source file is
never written over.

## Where the output goes

The rules of [[command:export-pdf]] ("Where the output goes") hold for this command, with the format's own
suffix: under the project root or the temporary directory, never inside `<root>/.factory`, `.worktrees` or
`.git`; an existing target that is no regular file is refused whatever the flag, with `--out` as the remedy,
and a regular file is replaced only with `--replace`.

## Result

The object of [[command:export-pdf]] ("Result"), with `format` `svg` or `png` and the engine the pin or the
program looked for. A diagram goes to its engine unread: the source is checked — it is a regular file (no FIFO
or device) that exists, is no directory, is not empty, is at most 5,000,000 bytes — and never decoded. An SVG
is whole when it holds `<svg` in its first
4,096 bytes and ends `</svg>`; a PNG, the 8-byte signature and the last 12 bytes the `IEND` chunk (length 0,
the type, and its fixed CRC).

## Limits

A diagram goes to its engine unread. `drawio` and `excalidraw` are found on `PATH` only. An engine has 90
seconds, and a killed call can leave a hidden temporary file beside the target or the call's private directory
in the system's temporary tree, as [[command:export-pdf]] says.

The design behind it is decision D14 ([[doc:decisions]]): keep the diagram renderer as a `vsdd` command, with
Node as an optional prerequisite that `vsdd doctor` checks, and package T5 starts by proving the engines
([[package:T5]]).

Built by package T5.
