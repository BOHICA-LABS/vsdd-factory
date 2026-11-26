# Unit plan: `export` (wave 1, package T5)

Brief `rewrite/spec/packages/T5.md`. Implements `rewrite/spec/commands/export-pdf.md` (EP),
`commands/render-diagram.md` (RD), `packaging/plugin-assets.md` (PA); read with `skills/export-pdf.md`
(SK), `skills/author.md` (AU), `topics/command-conventions.md` (CC). Base commit `6d2ae47e`; no slice
plan built any of T5.

Abbreviations: `ORDER.md`'s; `ENG`, `MD`, `PDF`, `REN` = `V/export/engine.py`,
`V/export/markdown.py`, `C/cmd_export.py`, `C/cmd_render.py`; `eng`, `md`, `pdf`, `ren`, `ast`,
`real`, `sup` = `U/test_export_{engine,markdown,pdf,render,assets,real_engines,support}.py`; `OLD` =
`plugins/vsdd-factory/templates`; `PW` = `playwright@1.65.1`; `MM` =
`@mermaid-js/mermaid-cli@12.2.0`; `CSP` = `<meta http-equiv="Content-Security-Policy"
content="default-src 'none'; style-src 'unsafe-inline'; img-src data: file:">`.

## 1. Scope

**1.1 Built by this unit.** `vsdd export pdf` and `vsdd render diagram`, the engine runner they share,
the tool's own Markdown reader, the 27 files of `P/assets/`, and the proof of the engines (`platform.md`
item 24):
the trial of section 4, then an opt-in test tier that runs the real engines.

**1.2 Already there.** No code of T5; a `.gitkeep` in each directory of `P/assets/`; `export` and
`render` in `[callers].operator`, which only `[main]` holds.

**1.3 Left out, and to whom.**
- Who may call: `[callers]`, enforced by `gate-guard` (H6); the tool checks no caller.
- The skills `export-pdf` (K3b) and `author` (K2); `doctor`'s Node line (T1, XF2); L-TEMPLATE (B6). The
commands under the Bash sandbox and item 24 on Linux: Q1, Q2.
- A render among the specification assets, `.factory/specs/*/assets/`, where the `[asset]` kind of
`artifacts.toml` places `svg` and `png` files: each file there is in the `spec` digest, so one written
after approval makes it stale, and `spec_locked` is `records-locks`'. Until K2 and S2b settle it (XF1,
Q3), R2 refuses it.

**1.4 Ordinary use.** Each row runs through `bin/vsdd`, in `pdf::test_<id>` (W1 to W5, W9, R1, R3 to
R5), `ren::test_<id>` (W5 to W9, R2, R6) or `ast::test_exact_set` (W10).

| | Must work | Cited |
|---|---|---|
| W1 | `vsdd export pdf docs/report.md` writes `docs/report.pdf`, exit 0 | SK |
| W2 | `--css house.css`: the page carries it, not the neutral one | SK |
| W3 | A relative source `my docs/rapport é [v1]*.md`, with `-C` | CC |
| W4 | `--out build/r.pdf`; again with `--replace` | 3.1 |
| W5 | First use: refused with the set-up command; that run, the same call works | 3.5 |
| W6 | `vsdd render diagram a.mmd` writes `a.svg`; `--format png`, `a.png` | AU |
| W7 | `x.excalidraw`, `x.drawio`, the program on `PATH`: rendered | RD |
| W8 | `x.excalidraw`, no program: exit 0, `rendered` false, `deliverable` the source | RD |
| W9 | `--json`: one object with the keys of 3.2; `vsdd --help` lists both | CC |
| W10 | Each asset path a method will cite exists | PA |
| | **Must be refused** | |
| R1 | Either command outside an initialised project: exit 2 | CC |
| R2 | An output inside `.factory/`, `.worktrees/` or `.git/` (a source in `.factory/specs/arch/assets/`): exit 2, nothing written; with `--out docs/a.svg` it works | D5 |
| R3 | The target exists, no `--replace`: exit 2, bytes unchanged; with it, a symlink or directory: the same | D5 |
| R4 | Node below the floor: exit 2 | D2 |
| R5 | `<script>`, `<iframe>`, `<meta http-equiv=refresh>` in the Markdown are text on the page | D3 |
| R6 | The engine fails on the input: exit 1, no new file, an older output unchanged | 3.2 |

The corpus: the unit reads no shell text; seam 1's holds W1, W4 and W6.

## 2. Files

**New.**
- `V/export/__init__.py`, and `ENG` (a sub-package, as `V/observe/`): the names of 3.4; `TIMEOUT = 90`,
`SETTLE_SECONDS = 2.0`, `MAX_SOURCE_BYTES = 5_000_000`,
`MANAGED_DIRS = (FACTORY_DIR, ".worktrees", ".git")`, `NOT_SET_UP` (5.4); the functions sections 3
and 5 name (`run_engine` takes `timeout`, `clock` and `sleep`); and `deliver`, the one tail of both
commands: private directory, run, the table of 5.2, place, result, clean-up.
- `MD`: `to_html(text: str) -> tuple[str, list[str]]` (body, warnings) (D3).
- `PDF`: the command; `NEUTRAL_CSS` (it sets `@page { margin }`; no `url(`, no `@import`);
`page(body, *, title, css, base) -> str` (D4).
- `REN`: the command; one table from suffix to engine and arguments (D7).
- `P/assets/design-system/`: the 23 files of `OLD/design-system/`, same names, byte for byte, but in
`components/component-registry.yaml` line 2's path is `.factory/specs/ux/design-system/components/`,
`generated_by` is `"vsdd-factory starter"`, and the `implementer` line names no MCP server.
- `P/assets/demo/AC.tape`, from `OLD/demo-tape-template.tape`: one `Output
.factory/local/media/{story}/AC-{k}.gif`; placeholders `{story}`, `{k}`, `{binary}`, `{command}`,
`{expected}`.
- `P/assets/demo/AC.spec.ts`, from `OLD/demo-playwright-template.spec.ts`: `video: 'off'`; address
`{url}`; one screenshot a test, `{demo_dir}/AC-{k}.png`, `fullPage: false`.
- `P/assets/demo/demo-ci.yml`, from `OLD/demo-ci-workflow-template.yaml`, cut to five steps: checkout;
checkout of branch `factory-artifacts` into `.factory`;
`charmbracelet/vhs-action@f6d7db07a432fcd3b06772628d36a57f96d95dcf  # v2.1.1` (`git ls-remote`,
2026-11-25); every `.factory/demo/*/*/AC-*.tape` run; `.factory/local/media/` uploaded by
`actions/upload-artifact@v4`.
- `P/assets/scaffold/justfile`, new: recipes `build`, `test`,
`lint`, `format-check`, `run port`, each a placeholder command under a comment naming its
`[commands]` key (`rewrite/spec/tables/config-keys.toml`).

**Removed:** the three `.gitkeep`. **Extended, generated:** none.

**Spec files.** EP gains the syntax (3.1); "What it reads" (D3 as written); "The page" (D4);
"Where the output goes" (D5); "The engine" (D1, D2, the set-up command); "Result" (3.2); "Limits":
paper is Letter; a stylesheet's remote fonts and images do not load; an engine has 90 seconds; a
killed call can leave a hidden `.tmp` file or an engine running. RD gains the same for D7, with D6,
and two limits: a diagram goes to its engine unread; `drawio` and `excalidraw` are found on `PATH`
only. PA gains the 27 paths and their sources.

**Not touched.** `C/dispatch.py`, `P/py/cli.py`, `P/templates/` (`catalogue`); `V/policy/`,
`P/schemas/`, `tools/`, `next/pyproject.toml`; any other spec file (the findings carry the text).

**Test support.** `U/_repo.py::make_project(tmp_path)` builds the project. `sup` (helpers only) adds
`doubles(dir)`, one POSIX `sh` script written as `npx`, `node`, `excalidraw` and `drawio`: it logs
its arguments to `$DOUBLE_LOG`, keeps what `npx -y` installed as marker files in `$DOUBLE_STATE`, and
by `$DOUBLE_MODE` brings about each engine row of 5.1 and 5.2, a second process, and the target
appearing. `launcher_env(tmp)` gives `PATH=<private>:/usr/bin:/bin`, the private directory holding
the doubles and `sh` wrappers that `exec` the real `uv` and `sys.executable` (tried: `bin/vsdd
--version` works so), and a `HOME` that is not the project root. A program that must be absent is
tested in process with `environ={"PATH": <an empty directory>}`: `/usr/bin` may hold it. Fixtures are
strings in the test files; `ast` parses YAML with PyYAML. `real` runs only with
`EXPORT_TEST_ENGINES=1`, its caches under `$EXPORT_TEST_ENGINES_CACHE` or `tmp_path`.

## 3. Interfaces this unit provides

**3.1 Syntax.**
`vsdd export pdf <file.md> [--css <file>] [--out <file.pdf>] [--replace]`
`vsdd render diagram <file.mmd|.excalidraw|.drawio> [--format svg|png] [--out <file>] [--replace]`
Both: `needs="initialised"`; direct (`--wait` is accepted and unused). Relative paths are taken from
`Invocation.start`. Without `--out` the target is the source with its suffix replaced by the format,
beside the source. `--format` defaults to `svg`.

**3.2 The result,** built by `ENG.result()` on every path that returns a `Reply`. Keys, always all:
`ok` bool, `rendered` bool, `source` str (absolute), `output` str, `deliverable` str, `format` (`pdf`,
`svg`, `png`), `engine` str (the pin, or the program looked for), `reason` str, `detail` str,
`warnings` list of str, `bytes` int, `stopped` bool.

| Path | `ok` | Exit | `rendered` | `output` | `deliverable` | `reason` | `stopped` |
|---|---|---|---|---|---|---|---|
| Rendered; the engine exited 0 | true | 0 | true | the file | the file | `""` | false |
| Rendered; the engine stopped by the tool, its file whole (5.2) | true | 0 | true | the file | the file | `""` | true |
| No exporter on `PATH` (`.excalidraw`, `.drawio`) | true | 0 | false | `""` | the source | `no_exporter` | false |
| The engine failed: non-zero exit, or exit 0 and no whole file | false | 1 | false | `""` | `""` | `engine_failed` | false |
| Out of time, no whole file | false | 1 | false | `""` | `""` | `engine_timeout` | true |
| The file could not be put in place | false | 1 | false | `""` | `""` | `write_failed` | either |
| A row of 5.1 marked 2 | | 2 | The dispatcher's `{"ok": false, "error": <message>}`, no other key |

`bytes` is the file's size when rendered, else 0. `detail` is `""` when rendered, else one sentence,
then for `engine_failed` the last 2,000 characters of the engine's standard error. Every call
measures: nothing is cached.

**3.3 `ENG.node_status(environ: Mapping[str, str]) -> dict`,** for both commands and `doctor`. Never
raises. Keys, always all: `ok` bool, `npx` str, `node` str, `version` str, `floor` str (`"22.13.0"`),
`reason` str: `""` with `ok` true; else `npx_missing` (`PATH` unset or empty, or no `npx` on it),
`node_missing`, `version_unreadable` (`node --version` does not start, exits non-zero, takes over
10 s, or prints anything but `v<n>.<n>.<n>`) or `below_floor`.

**3.4 Names.** `ENG.ENGINE_PINS = {"pdf": PW, "mermaid": MM}`; `ENG.NODE_FLOOR = (22, 13, 0)`; `ENG.SETUP_COMMANDS`, built from
the pins: `npx -y PW install --no-remove --only-shell chromium` and `npx -y MM --version`; the asset
paths of section 2.

**3.5 Messages** (exact; each remedy is run by its row's test).
- `the <PDF|Mermaid> engine is not set up on this machine; nothing was written. Run this once (it
downloads about <220|700> MB), then the same command again: <set-up command>`. W5.
- `<target> exists; nothing was written. Run the command again with --replace to replace it`. R3, W4.
- `<target> is inside <dir>, where this command writes nothing. Name a file elsewhere with --out`. R2.
- `<target> is outside the project; nothing was written. Name a file inside it with --out`. 5.1.
- `needs Node.js 22.13.0 or later with npx on PATH (<reason>)`.

**3.6 Errors.** Only `dispatch.Refuse` leaves a command's `run`. `MD.to_html` raises on no `str`.
`run_engine` raises `OSError` only when the program cannot be started; `deliver` makes it a `Refuse`.
No new exception class. No existing promise changes.

## 4. Interfaces this unit needs

**In the code at the base commit.** `C/dispatch.py`: `Command(words, summary, run, configure, needs)`,
`Reply(ok, data, text, code)`, `Refuse` (printed as `{"ok": false, "error"}`, exit 2),
`Invocation.{start, root, environ}`. `G/gate_demo.py`: `SCRIPT_CAP`. `V/frontmatter.py`: `split(text)
-> (dict, str)`, `FrontmatterError`. `V/project.py`: `FACTORY_DIR`. `tools/check.py`: `plugin_layout`
wants a file in each asset directory; `shipped_python_is_offline_stdlib` bans `urllib`, so addresses
come from `Path.as_uri()` (`/tmp/a b/é` gives `file:///tmp/a%20b/%C3%A9`).

**Seams.** The unit needs no code a unit of this wave writes, and writes no cross test. To `ci`: `U/test_export_*.py` need no Node or network. To `preview`:
`ENG.NODE_FLOOR` (`wave-1/ORDER.md` 6), for its cross test `X/test_export__preview.py`. `observe`'s OBS-4 names the
sub-package `export/`.

**One home for each fact.** Reused: `frontmatter.split`, `FACTORY_DIR`, `gate_demo.SCRIPT_CAP`, the
design-system cap of `V/policy/artifacts.toml` (`ast` reads it with `vsdd.policy.load`). `ENG.place`
is new: `S/store.py::write_via_tmp` is for records inside `.factory/`. D5's `tmp`: XF6. New shared
names: 3.3, 3.4.

**Facts about tools.** Run in a `mktemp -d` directory `$T` that held `npm_config_cache`,
`PLAYWRIGHT_BROWSERS_PATH` and `PUPPETEER_CACHE_DIR`; macOS arm64, Node 24.21.0, npm 11.19.0.

| | Command | Printed |
|---|---|---|
| F1 | `npx -y PW pdf file://$T/in.html $T/out.pdf`, no browser | Exit 1, `Executable doesn't exist at <path>` |
| F2 | `npx -y PW install --no-remove --only-shell chromium`, then F1 from a directory `work dir é` | Exit 0, 214 MB. Exit 0: the file begins `%PDF-1.4`, ends `%%EOF`; Letter; margins only from `@page` |
| F3 | `npx --no -- playwright@1.64.0 --version`, not cached | Exit 1, `npx canceled due to missing packages and no YES option`. Cached: it runs |
| F4 | `npx -y MM -q -i d.mmd -o d.svg`; `-o d.png` | Exit 0; first run 80 s, 600 MB (its own Chrome). SVG ends `</svg>`, PNG with the `IEND` chunk. `engines.node`: `>=22.13.0` |
| F5 | A page with a script, an `<iframe>` of a local file and a remote image, printed with `--save-har`, bare and with `CSP` | Bare: the script ran and the file is in the PDF. With `CSP`: neither; the remote request fails `csp`; an image under `<base href>` loads |
| F6 | F5 plus a `<meta http-equiv="refresh">` to a local `secret.txt` | `CSP` or not, the PDF holds only the secret file |
| F7 | `drawio --export --output f.svg f.drawio`; `npx -y @excalidraw/cli@1.1.2 render e.excalidraw --out e.svg` | draw.io writes the whole file and never exits (180 s); killing its group leaves nothing. Excalidraw: exit 0; bad JSON, exit 1, no file |

## 5. Design decisions

- **D1 Pins.** "The pinned Playwright package" is `PW`, a pin of its own: the `@playwright/mcp` of
`.mcp.json` has no `pdf` command. Mermaid is `MM`. One Node floor, the higher of the two.
- **D2 No command downloads an engine.** Every engine call is `npx --no -- <pin> ...` (F3); a missing
package or browser is exit 2 with the set-up command, which a person runs once.
- **D3 The tool reads Markdown itself, by a closed grammar; raw HTML never reaches the page** (F6).
The text is UTF-8; CRLF becomes LF, a tab four spaces, any other control character U+FFFD. Blocks:
(B1) fenced code: three or more backticks or tildes and at most one word of `[A-Za-z0-9_+.-]`, up
to a line of that character at least as many times, or the end; (B2) a heading, one to six `#`, a
space, text; (B3) a rule, a line of three or more `-`, `*` or `_` only; (B4) a quote, consecutive
lines beginning `>`, their rest read as blocks; (B5) a list, consecutive items beginning `- `,
`* `, `+ ` or digits and `. `, the lines indented past the marker read as blocks;
(B6) a table, a line holding `|` followed by a line of cells `:?-+:?`, rows until a line without
`|`; (B7) a paragraph, any other run of non-blank lines, a line ending in two spaces or a backslash
ending in a break. Inline: (I1) code between equal runs of backticks on one line; (I2)
`**strong**`, `*emphasis*`, `~~struck~~`; (I3) `[text](target)`, a link when the target begins
`http://`, `https://`, `mailto:` or `#`, else the text and the target in parentheses; (I4)
`![alt](src)`, an image when `src` has no scheme or begins `data:image/` with `png`, `jpeg`, `gif`
or `svg+xml`, then `;base64,`, else the alt text and a warning; (I5) a backslash before ASCII
punctuation. Everything else is literal text, escaped: HTML tags, underscore emphasis, setext
headings, reference links, footnotes, autolinks, indented code. Tags written: `h1`-`h6 p br hr pre
code blockquote ul ol li table thead tbody tr th td strong em del a img`, with only
`class="language-<word>"` on `code`, `align` on `th` and `td`, `start` on `ol`, `href` on `a`,
`src` and `alt` on `img`. Front matter is cut by `frontmatter.split`; when that raises, the whole
text is rendered and a warning says so.
- **D4 The page is inert.** `page()` writes, in order: the charset, `CSP`, `<base href>` (the source's
directory, `as_uri()` and `/`), `<title>` (front matter `title` when a string, else the file's
stem), `<style>`, the body. `CSP` is the second defence (`real::test_page_is_inert`).
- **D5 Where a file goes.** Under the project root or the temporary directory (the resolved
`gettempdir()` and `/tmp`: `project` and `tmp` of `rules/write-scopes.md`), checked first, and never
inside `<root>/.factory`, `.worktrees` or `.git`; compared after both sides are resolved. `--out` ends
in the format's suffix and its directory exists. An existing target is replaced only with `--replace`, and only a regular
file that is no symlink.
- **D6 `no_exporter` is exit 0:** RD states that answer; `rendered: false` keeps it from reading as a
render.
- **D7 Engines.** `.mmd`: `npx --no -- MM -q -i <source> -o <file>`. `.excalidraw`: `excalidraw render
<source> --out <file>`. `.drawio`: `drawio --export --output <file> <source>`. PDF: `npx --no -- PW
pdf <page address> <file>`.

**5.1 When it cannot measure, and input it does not expect.** "2" is a `Refuse`. R2, R3 and W8 are
rows here too.

| Case | Result | Test |
|---|---|---|
| Source absent, a directory, unreadable, empty, not UTF-8 (Markdown), over `MAX_SOURCE_BYTES`, wrong suffix | 2, naming file and reason | `pdf::test_sources_refused`, `ren::test_sources_refused` |
| `--css` absent, unreadable, not UTF-8, over the cap, holding `</style` | 2 | `pdf::test_css_refused` |
| A target outside the project and the temporary directory (`/opt/vsdd-export-probe/x.pdf`, never created; under `TMPDIR` it works); `--out` of another suffix, in a missing directory, or naming a directory | 2 | `eng::test_target_refused` |
| `PATH` unset or empty; no `npx`; no `node`; version unreadable or below the floor (PDF, `.mmd`); the engine cannot be started (`OSError`) | 2 | `eng::test_node_status_table`, `eng::test_cannot_start` |
| The engine fails, writes no whole file, or runs out of time; its standard error is not UTF-8 (decoded with replacement) | The table of 5.2 | `eng::test_run_table` |
| Placing fails; the target appeared meanwhile | 1 `write_failed`, hidden file removed | `eng::test_place` |
| Front matter outside the subset (one warning); names with a space, `é`, `[`, `*`, a leading `-`; an unclosed fence; a 200,000-character line; NUL | Rendered | `md::test_front_matter`, `pdf::test_w3`, `md::test_never_raises` |

No broad `except`. `node_status` catches `OSError` and `subprocess.TimeoutExpired` only.

**5.2 Kill points and shared state.** One call writes, in order: (a) a private directory,
`tempfile.mkdtemp(prefix="vsdd-export-")`, for the page, the engine's two output streams (files, never
pipes) and the engine's file; (b) a copy, `.<name>.<pid>.<random>.tmp` beside the target, flushed; (c)
the target, by `os.link` without `--replace` (it fails if the target appeared) or `os.replace` with
it; (d) removal of (b), then of (a). Killed before (b): the system's temporary tree holds (a). Between
(b) and (d): one hidden file is left; the target is the old file, absent, or whole. No later call
reads or removes either. SIGINT, SIGTERM and SIGHUP stop the engine's group on the way out; after
SIGKILL the engine runs on, writing only into (a). Two calls for one target: without `--replace` the
second gets `write_failed`, with it the last whole file stands. No record, no lock.

`run_engine` is one loop over this table. "Whole" is `complete()`; "settled" is whole with size and
modification time unchanged for `SETTLE_SECONDS` (F7).

| Engine | File | Then | Outcome |
|---|---|---|---|
| Exited 0 | whole | | rendered |
| Exited 0 | not whole | | 1 `engine_failed` |
| Exited non-zero | any | | a `NOT_SET_UP` phrase: 2; else 1 `engine_failed` |
| Running | settled | stop the group | rendered, `stopped` |
| Running at the deadline | whole | stop the group | rendered, `stopped` |
| Running at the deadline | not whole | stop the group | 1 `engine_timeout` |

**5.3 Destructive actions.**
- Replacing a target. Proof: `--replace` on this call, and `os.lstat` shows a regular file, checked
again at placement. `pdf::test_r3`: no flag; a symlink; a directory; nothing touched.
- Stopping an engine: SIGTERM to its group, SIGKILL after 2 s. Proof: the group is this call's own
(`start_new_session=True`) and the child is not yet reaped. `eng::test_no_signal_after_exit`,
`eng::test_stop_spares_bystander`.
- Removing (a) and (b). Proof: paths this call made, never built from input.
`eng::test_cleanup_spares_siblings`: the test's own `vsdd-export-other` and `.x.pdf.1.zz.tmp` stay.

**5.4 Text the unit reads but does not control.** None is a grant or a block. Five surfaces, all
closed: what rests on it, the grammar, the rest.
1. The Markdown file: what the browser is given. D3; else literal text. `md::test_examples`,
`md::test_only_listed_tags`. The forms D3 names as literal are T5's one open-list entry, written
with the findings of section 6.
2. The stylesheet: the same. Any text without `</style`; else refused. `pdf::test_css_refused`.
3. The engine's standard error: exit 2 with a remedy, or 1. `NOT_SET_UP = ("npx canceled due to
missing packages", "Executable doesn't exist at")` (F3, F1); else `engine_failed`.
`eng::test_run_table`.
4. The engine's file: `rendered`. PDF: begins `%PDF-`, `%%EOF` in the last 1,024 bytes. SVG: `<svg`
in the first 4,096, ends `</svg>` after trailing space. PNG: the 8-byte signature, the last 12
bytes the `IEND` chunk. Else not whole. `eng::test_complete_examples`.
5. `node --version`: run or refuse. `v<n>.<n>.<n>`; else `version_unreadable`.
`eng::test_node_floor_examples`.

## 6. Findings

None is assigned (`widen-wave1.json`). `S5R-agents-2` (open, no unit) repeats `P3BLD-24`'s move of the
assets to A5 and A2a; `ORDER.md` gives `P/assets/` to this unit: not planned here.

The builder writes these in `extra-widen-export.json`:
- **XF1** (K2, A2b, S2b): `author diagram` must say where a render goes; one in
`.factory/specs/*/assets/`, where the `[asset]` kind expects it, needs `spec_locked` in `REN` and a
spec sentence that the main session may add a derived asset.
- **XF2** (T1, B0; for `preview` too): `doctor`'s one Node line calls `ENG.node_status` (the higher
floor) and names what needs Node: the `npx` servers, the export engines, the preview server.
`packaging/repo-layout.md`, "Node is used only to run tests/workflows": also by these three, at run
time. `packaging/sandbox-needs.md` needs a row for the npm cache and the two browser caches, after Q1.
- **XF3** (the spec pass): `platform.md` item 24 becomes "Proven on macOS | `npx` runs `PW pdf` and `MM`; Linux
open".
- **XF4** (A5): `demo-ci.yml` is new in substance (evidence is on the state branch): confirm it when
a method cites it.
- **XF5** (B1; for `preview` too): `packaging/plugin-manifest.md`, the row of `registry.npmjs.org`: add
the engines' set-up commands and "`npm ci` for the preview server's packages, at the first `preview
start`". The set-up commands also download browsers from two hosts (in the trial's output) that
`network.hosts` lacks: name them, or say set-up runs outside the sandbox; the list is `lint`'s
(`MANIFEST_HOSTS`).
- **XF6** (H3, `hook-core`): a public `tmp_roots()` in `H/paths.py`, the one home of the temporary
directory, which `walls-write` D6 (private there), D5 here and `preview`'s `lib/paths.mjs` each
define today.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| The W and R tests of 1.4 | Their rows; each R first accepted with the reason absent; the doubles' log shows `--no` on every engine call | W1: leave the file in the private directory. W5: `npx -y`. R2: drop `.worktrees`. R3: always `os.replace`. R4: compare version strings. R5: emit a raw `<`. R6: place whatever the exit |
| `pdf::test_page_shape`, `test_paths`; `ren::test_paths` | D4's order and parts; 3.2 on every path: key set, types, exit code; on exit 2 exactly `ok`, `error` | `<base>` before `CSP`; leave `deliverable` out of one path |
| `pdf::test_sources_refused`, `test_css_refused`; `ren::test_sources_refused`; `eng::test_target_refused`, `test_cannot_start` | 5.1; 5,000,000 bytes accepted, 5,000,001 refused; an empty file refused, one byte accepted; the outside message's remedy works | Drop one check (the region's too); `>=` for `>` |
| `eng::test_node_status_table`, `test_node_floor_examples` | 3.3 on every path; 22.12.9, 21.9.0 below; 22.13.0, 23.0.0 not; `v22`, `22.13.0`, empty unreadable | Compare majors only |
| `eng::test_complete_examples` | Each format: whole; cut short; head only; tail only; empty; another format's bytes | Check the head only |
| `eng::test_run_table`, `test_settle_boundary` | Each row of 5.2's table, doubles and a driven clock: unchanged 1.9 s goes on, 2.0 s stops | Skip `complete()` at the deadline; settle at 0 s |
| `eng::test_no_signal_after_exit`, `test_stop_spares_bystander`, `test_stop_takes_child`, `test_sigterm_stops_engine` | 5.3; an engine's second process goes with it; SIGTERM to a process running `dispatch.main` ends its engine within 30 s | Signal the pid, not the group; remove the handler |
| `eng::test_place`, `test_kill_between_copy_and_place`, `test_cleanup_spares_siblings` | 5.2: a raise after (b) leaves the target as it was and the next call works; a target that appears gives `write_failed` | `open(target, "wb")` for the link |
| `eng::test_registered`, `test_pins_exact` | `dispatch.commands()` holds both commands; each pin is `name@n.n.n` and in its set-up command | Register `("export",)`; pin `@latest` |
| `md::test_examples` | One example a rule, B1 to B7, I1 to I5, and each "else" of D3: input to exact HTML, citing the rule | Read `_x_` as emphasis; pass a tag through |
| `md::test_only_listed_tags`, `test_never_raises` | A second checker, `html.parser`, over 2,000 seeded texts of Markdown marks and HTML: every tag, attribute and scheme is D3's; nothing raises | Allow `javascript:` in I3 |
| `md::test_front_matter` | Front matter cut; left in, with a warning | Let `FrontmatterError` out |
| `ast::test_exact_set`, `test_parse_and_caps`, `test_state_paths_known` | Exactly the 27 paths; JSON and YAML parse; the design-system cap of `artifacts.toml` and `gate_demo.SCRIPT_CAP`; each `.factory/` path in an asset begins `.factory/specs/ux/design-system/`, `.factory/demo/` or `.factory/local/media/`; no `@latest`; in `demo-ci.yml` every `uses` outside `actions/` ends `@<40 hex>` | Restore a `.gitkeep`; restore `OLD`'s line 2; `vhs-action@v2` |
| `real::test_trial_pdf`, `test_trial_mermaid`, `test_setup_remedy`, `test_page_is_inert`, `test_exporters` | Item 24 through the commands; each set-up command from an empty cache; F5 by `--save-har` on `page()` given a hostile body; `excalidraw`, `drawio` when on `PATH` | Remove `CSP` from `page()` |

Environment: the template's. Clock tests are driven, not waited on; the one that waits (SIGTERM) is
bounded at 30 s.

## 8. Order of work, and what the builder returns

1. The trial: F1 to F4 again in a `mktemp -d` directory holding the three caches. On a failure stop
and report: dropping a skill (spec D14) is the user's.
2. `ENG` and `eng`; `MD` and `md`; `PDF`, `REN` and `pdf`, `ren`; the assets and `ast`; `real` once,
with `EXPORT_TEST_ENGINES=1`; the three spec files and `spec_lint.py`.
3. While working, `uv run --no-sync python -m pytest -q tests/unit/test_export_*.py`; before
reporting, the commands of `ORCHESTRATION.md` section 3, the whole suite once.

Not to be touched: section 2's list; anything outside the unit's lines in `paths.txt`. Nothing is
installed on the machine: every download goes under a temporary directory. The return: the template's
seven items, item 5 with what the trial and `real` printed.

**Open questions.** Q1 (probe P8-8, with `preview`'s): with the Bash sandbox on, may
a Bash call run `npx` and write the npm cache and the two browser caches? Q2 (P8-14): item 24 on Linux,
when there is a Linux machine (XF3). Q3 (user): a derived render in `.factory/specs/*/assets/` after
approval? Default: no (R2).
