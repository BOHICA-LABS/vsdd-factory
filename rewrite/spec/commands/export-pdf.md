---
kind: command
id: export-pdf
package: T5
sources: [BLUEPRINT.md#4.9, packaging.md#2.10, BLUEPRINT.md#2.1]
---

# `vsdd export pdf`

Operator tool. `vsdd export pdf <file.md> [--css <path>]` converts a Markdown report to PDF: Markdown to HTML,
then headless Chromium through the pinned Playwright package. Needs Node; `vsdd doctor` reports whether it is
available. It is built for sessions with the Bash sandbox off ([[doc:platform]], item 41). Package T5 proves
the engine first.

## Syntax

`vsdd export pdf <file.md> [--css <file>] [--out <file.pdf>] [--replace]`

`needs="initialised"`; direct (`--wait` is accepted and unused). Relative paths are taken from the invocation's
start directory (`-C` or the working directory). Without `--out` the target is the source with its suffix
replaced by `pdf`, beside the source as named; a symlink is not followed.

## Who may call it

Run by the main session. The tool checks no caller: the `[callers]` table is the hook runner's to enforce.

## What it reads

The source is a regular file (no FIFO or device), checked before it is read. The tool reads the Markdown
itself, by a closed grammar; raw HTML never reaches the page. The text is UTF-8;
CRLF becomes LF, a tab four spaces, any other control character U+FFFD. Blocks: (B1) fenced code, three or more
backticks or tildes and at most one word of `[A-Za-z0-9_+.-]`, up to a line of that character at least as many
times, or the end; (B2) a heading, one to six `#`, a space, text; (B3) a rule, a line of three or more `-`, `*`
or `_` only — one character, not a mixture; (B4) a quote, consecutive lines beginning `>`, their rest read as
blocks; (B5) a list, consecutive items beginning `- `, `* `, `+ ` or digits and `. `, ordered or not as the
first item's marker is (`start` may be 0), the item's text — its first line and the lines indented at least to
the marker's content column, each line after the first stripped of exactly the marker's width — reads as
blocks, a tight item (no blank line among its lines) written without the `<p>` around its one paragraph;
(B6) a table, a line holding `|` followed by a line of
cells `:?-+:?` — at least one dash, colons at the ends at most — rows until a line without `|`; (B7) a
paragraph, any other run of non-blank lines, a line ending in two spaces or a backslash ending in a break.
Inline: (I1)
code between equal runs of backticks on one line, closed only by a run of exactly the opening's length; (I2)
`**strong**`, `*emphasis*`, `~~struck~~` — a single `*` pair takes a non-space character on both inner sides;
(I3)
`[text](target)`, a link when the target begins `http://`, `https://`, `mailto:` or `#`, else the text and the
target in parentheses; (I4) `![alt](src)`, an image when `src` has no scheme or begins `data:image/` with
`png`, `jpeg`, `gif` or `svg+xml`, then `;base64,`, else the alt text and a warning; (I5) a backslash before
ASCII punctuation. Everything else is literal text, escaped — a stated limit of 1.0: inline HTML, underscore
emphasis, setext headings, reference links, footnotes, autolinks, indented code, an asterisk with a space on
each side, and a quoted line without its `>` print as typed, so a person reads the text of the form instead
of what it spells (`<` and `&` among the characters escaped; a `*` pair still emphasizes only when the inner
sides of both are non-space). Tags written: `h1`-`h6 p br hr pre code blockquote ul ol
li table thead tbody tr th td strong em del a img`, with only `class="language-<word>"` on `code`, `align` on
`th` and `td`, `start` on `ol`, `href` on `a`, `src` and `alt` on `img`. Front matter is cut by the shared
reader; when it is outside the subset, the whole text is rendered and a warning says so.

`--css` names a stylesheet the project supplies: UTF-8, at most the design-system cap of
`policy/artifacts.toml` per file, holding no `</style`; anything else is exit 2.

## The page

The page is inert. It is written, in order: the charset, a content security policy (`default-src 'none';
style-src 'unsafe-inline'; img-src data: file:`), `<base href>` (the directory of the file the source names,
a symlink followed), `<title>` (front
matter `title` when a string, else the file's stem), the style, the body. The style is the command's neutral
stylesheet (a `@page` margin and type only), or `--css` names one.

## Where the output goes

Under the project root or the temporary directory (the resolved `gettempdir()` and `/tmp`), checked first, and
never inside `<root>/.factory`, `.worktrees` or `.git`; compared after both sides are resolved. `--out` ends in
the format's suffix and its directory exists. An existing target that is no regular file — a symlink, a
directory — is refused whatever the flag, with `--out` as the remedy; a regular file is replaced only with
`--replace`.

## The engine

Headless Chromium through the pinned Playwright package, `playwright@1.65.1` — the `@playwright/mcp` of
`.mcp.json` has no `pdf` command. One Node floor, the higher of the two export engines': 22.13.0, with `npx` on
`PATH`. No command downloads an engine: every call is `npx --no -- <pin> ...`, and a missing package or browser
is exit 2 with the set-up command, which a person runs once (it downloads about 220 MB):

    npx -y playwright@1.65.1 install --no-remove --only-shell chromium

## Result

With `--json` one object, keys always all: `ok`, `rendered`, `source` (absolute), `output`, `deliverable`,
`format` (`pdf`), `engine` (the pin, or the program looked for), `reason`, `detail`, `warnings`, `bytes`,
`stopped`. Rendered is exit 0. The engine failing — non-zero exit, or exit 0 with no whole file — is exit 1,
`engine_failed`, `detail` one sentence and the last 2,000 characters of the engine's standard error; out of
time, `engine_timeout`, `stopped`; the file not placeable, `write_failed`. A PDF is whole when it begins
`%PDF-` and holds `%%EOF` in its last 1,024 bytes. `bytes` is the file's size when rendered, else 0. Every call
measures: nothing is cached.

## Limits

Paper is Letter. A stylesheet's remote fonts and images do not load. An engine has 90 seconds. A killed call
can leave a hidden `.<name>.<pid>.<random>.tmp` beside the target, or the call's private directory in the
system's temporary tree, or an engine running — after a SIGKILL the engine writes only into that directory;
no later call reads or removes either leftover.

The design behind it is decision D14 ([[doc:decisions]]): two skills needed tools the old plugin never shipped, a
Markdown-to-PDF converter and a diagram renderer; both need Node (`npx`), which the bundled servers already need;
keep both, with Node as an optional prerequisite that `vsdd doctor` checks, and package T5 starts by proving the
engines ([[package:T5]]).

Skill `export-pdf` ([[skill:export-pdf]]) is the model-facing side of this command. Built by package T5.
