# Unit plan: `origin-manifest` (wave 2, package P1)

Brief: `rewrite/spec/packages/P1.md`. Implements `rewrite/spec/packaging/workflow-manifest.md`
(`WM`); read with it O-MANIFEST and O-INSTALL (`tables/script-origin{,-proof}-checks.toml`)
and `commands/doctor.md`. Base: trunk `f8db295b`
with seam 1 (`49c010cb`); `WF/story.js` is built and stamped (trunk `4ee27b22`). **The unit waits for the first real run** (`../ORDER.md` 3). Paths: `N` =
`next`; `P` = `N/plugins/vsdd-factory`; `H` = `P/py/vsdd/hooks`; `WF` = `P/workflows`; `B` =
`N/tools/build.py`; `M` = `H/workflow_manifest.py`; `MF` = `H/workflow-scripts.toml`; `T` =
`N/tests`. Commands run from `N/`.

## 1. Scope

**1.1 Built by this unit.** First the probe of `D36-16` (step 1), unless probe round 9 ran it;
on "differ", `ASCII_ONLY` (the prelude in ASCII is the fence owner's: section 2). Then `M`, a shipped module that only reads: a script's name, digest and text rules, the
manifest's text and reader, the function behind O-INSTALL. In `B` the seventh product: `MF`, the
refusals, the drift check, git's answer for the `text` attribute. `N/.gitattributes`. O-INSTALL's
row in `doctor`'s table, its module and `D36-14`'s eight cases (3.3).

**1.2 Already there.** Nothing of P1. `B.build(*, check_only) -> (drifted, problems)` makes six
products. `WF/` holds `story.js`; `N/` has no `.gitattributes`. The prelude holds `—` in two
comments (`// workflow-lib/prelude.js —`, `*.schema.json —`) and `·` in two step labels
(`` `${subject} · ${name} #${n}` ``, `` `${subject} · ${name}${n > 1 ...` ``).

**1.3 Left out, and to whom.** Both to `origin-proof` (5). The probe's Linux leg and its
conformance row (Q1): meanwhile macOS sets `ASCII_ONLY` and `D36-16` stays `left-for-builder`.
`TESTED_THROUGH` (`D36-20`): meanwhile the row passes `""`: `claude-code: unmeasured` (T19).

**1.4 Ordinary use.**

| # | Must work | Test |
|---|---|---|
| U1 | `tools/build.py` after a script changed writes `MF`, exits 0; a second run writes nothing; so after `differs` the command of `FIX` gives `matches` | T9, T15 |
| U2 | `tools/build.py --check` and `tools/check.py` pass on the committed tree, and `read(<plugin>)` gives every script of `WF/` | T14; 8 step 7 |
| U3 | A workflow unit adds `WF/<name>.js`, builds, commits both | T9, T10 |
| U4 | After a merge that left `MF` behind, `--check` names `MF` and the script; the build repairs it | T10 |
| U5 | A clone converted to CRLF: the build names the script and a remedy that works | T12 |
| U6 | `vsdd doctor` on a sound install: `matches` per script, exit status untouched | T23, T24 |

Must be refused: R1, a script not UTF-8, with a byte-order mark, a carriage return or a NUL
(T6, T11, T15); R2, two scripts with the same bytes, a name that is no key (T7, T11); R3,
`MF` that differs, is absent or damaged (T10); R4, a script
for which git does not answer `unset` (T13); R5, a missing, damaged or empty `MF` read as a
manifest (T1, T2).

**The corpus.** None: the unit reads no shell text.

## 2. Files

**New.**
- `M`: 3.1. Standard library only; it opens no file for writing.
- `V/doctor/checks_origin.py`: `TESTED_THROUGH = ""` and `install(env)`, the row's function (3.3).
- `N/.gitattributes`: the line `plugins/vsdd-factory/workflows/*.js -text`.
- `T/unit/origin_manifest_tree.py`: `make_tree(tmp, scripts: dict[str, bytes]) -> (next_root,
  plugin)`, a `next/`-shaped tree; `git(root, *args)` in section 7's environment; `repo(tmp,
  autocrlf=False)`. The existing builders make factory projects.
- `T/unit/test_origin_manifest_reader.py` (`UR`), `T/unit/test_origin_manifest_install.py`
  (`UI`), `T/lint/test_origin_manifest_build.py` (`LB`). No fixture file: each test writes
  its scripts. None holds the stamped marker strings, which the build's guard scans for.

**Extended** (hunks: `paths.txt`).
- `B`, hand-written: the functions of 3.2, three statements in `build()`, item 6 of the
  docstring. Nothing is renamed, moved or reformatted. `prelude` (3), the file's next writer,
  comes After this unit. No existing
  test changes: `T/lint/test_build.py` and `test_hooks_wiring.py::test_current_and_drift`
  build in copies outside a work tree, where `MF` travels with the scripts.
- `V/doctor/table.py` (`doctor`'s): one row (3.3).
- Not `N/workflow-lib/prelude.js`: it is fenced. On "differ" its owner changes 1.2's four places
  (`—` to `--`, ` · ` to ` - `) in a fix round before this unit is cut; if the probe ran only
  in step 1, the unit sets `ASCII_ONLY` and returns that need.

**Generated.** `MF`, by `tools/build.py`; committed.

**Spec files.** `WM` only. Added: D3 to D8, the reader's reasons and cap. Changed: what `git
status` and `git checkout -- <path>` do after a late `-text` line "depends on the age of the
index entry; deleting the file and checking it out again restores the committed bytes either
way" (4.4 c). "So package P1 begins with one probe…" gains the result, its date and version.

**Not touched.** `N/workflow-lib/`, `WF/*.js` by hand, `V/doctor/` but the two
files, `tools/check.py`, `T/lint/test_build.py`, `H/__init__.py`, the hook core, `H/policy.py`,
`rewrite/` but `WM`.

## 3. Interfaces this unit provides

### 3.1 `vsdd.hooks.workflow_manifest`

```python
MANIFEST_REL = "py/vsdd/hooks/workflow-scripts.toml"; SCRIPTS_REL = "workflows"
NAME_RE = re.compile(r"[a-z][a-z0-9-]{0,63}")  # fullmatch
MAX_BYTES = 65536; ASCII_ONLY = False  # step 1 sets it
HEADER = ...  # WM's comment line, and "\n"
FIX = "Reinstall the plugin, or in the plugin's source repository run: uv run python tools/build.py"
@dataclass(frozen=True) class Entry: sha256: str; size: int  # `bytes` in the file
@dataclass(frozen=True) class Manifest: scripts: Mapping[str, Entry]
    def name_of(self, digest: str) -> str  # the name with that sha256, else ""
class ManifestUnreadable(Exception)  # .reason, .path, .detail: str
class InstallLine(NamedTuple): subject: str; state: str; text: str
def digest_of(data: bytes) -> str  # SHA-256, lowercase hex
def text_digest(text: str) -> tuple[str, int]  # of text.encode("utf-8", "surrogatepass")
def script_files(plugin_root: Path) -> dict[str, Path]  # stem -> `*.js` directly in workflows/
def text_problems(data: bytes) -> list[str]
def entries_for(scripts: Mapping[str, bytes]) -> tuple[dict[str, Entry], list[str]]
def render(entries: Mapping[str, Entry]) -> str
def parse(text: str, path: str = "") -> Manifest
def read(plugin_root: Path) -> Manifest
def script_state(plugin_root: Path, name: str, manifest: Manifest) -> str
def install_report(plugin_root: Path, *, claude_version: str, tested_through: str,
                   environ: Mapping[str, str]) -> list[InstallLine]
```

- `text_problems`: in this order, each once: `not-utf8` (nothing else is then tested), `bom`
  (begins EF BB BF), `carriage-return` (any 0D), `nul` (any 00), `non-ascii` (a byte from 80
  up; only when `ASCII_ONLY`).
- `entries_for`: problems `"<name>: <word>"`, `"<name>: bad-name"` (fails `NAME_RE`),
  `"<a>, <b>: same-bytes"`; entries for the sound scripts only. Never raises.
- `render`: `HEADER`, `[scripts]`, then sorted `<name> = { sha256 = "<hex>", bytes = <n> }`;
  line feeds. `script_files` gives `{}` where there is no directory.
- `script_state` never raises: `matches` (digest and length equal the entry's), `differs`,
  `missing` (an entry, no file), `not in the manifest`, `unreadable`.

**`parse`, `read`.** Only `ManifestUnreadable` (parent `Exception`) leaves either; `detail` is
one line and holds nothing of the file's content. `reason`:

| Path | Result |
|---|---|
| The shape holds, with an entry | a `Manifest` |
| No file (`read`) | `missing` |
| `OSError`; no regular file; over `MAX_BYTES` | `unreadable` |
| Not UTF-8; `tomllib` refuses it | `unparseable` |
| A key beside `scripts`; `scripts` or an entry no table; an entry's keys not exactly `sha256` (64 lowercase hex digits) and `bytes` (an `int` of 0 or more, no `bool`); a key failing `NAME_RE`; two names with one `sha256` | `invalid`; `detail` names the key |
| No `scripts` table, or an empty one | `empty` |

**`install_report`** never raises; lines in this order. No text holds a digest, or "shipped" but
as "judged shipped".

| `subject` | `state` | When | `text` |
|---|---|---|---|
| `manifest` | the reason | `read` raised; no script line follows | `workflow manifest: <reason>: no run can be judged shipped. <FIX>` |
| `script:<name>`, each name of `MF` or `WF/`, sorted | `matches` | | `workflow <name>: matches the manifest` |
| | `differs`, `missing`, `not in the manifest` | | `workflow <name>: <state>: a run of it will be refused. <FIX>` |
| | `unreadable` | | `workflow <name>: could not be read` |
| `wire` | `absent` | No `PostToolUse` entry of `<plugin>/hooks/hooks.json` has handlers and a `matcher` that is absent, `""` or `"*"` (every tool) or passes `registry.matches(m, "Workflow")` | `hooks: no PostToolUse wire for Workflow: launches are not recorded. <FIX>` |
| | `unreadable` | No file, not JSON, another shape | `hooks: hooks/hooks.json could not be read. <FIX>` |
| `claude-code` | `newer` | Running above tested | `Claude Code <running> is newer than <tested>, which this plugin was tested through: factory runs may be refused until a plugin version follows` |
| | `unmeasured` | `tested_through == ""`; running holds no version | `Claude Code: not compared: <this plugin names no tested version \| the running version could not be read>` |
| `session-records` | `off` | `environ` holds a non-empty `CLAUDE_CODE_SKIP_PROMPT_HISTORY` | `CLAUDE_CODE_SKIP_PROMPT_HISTORY is set: every factory run is refused while it is. Unset it` |

A version is the first run of `\d+(\.\d+)*`, as integers, the shorter padded with zeros.

### 3.2 The product in `B`

```python
MANIFEST_TMP = ".workflow-scripts.toml.tmp"
def workflow_manifest_product(plugin: Path, next_root: Path, *, check_only: bool,
        environ: Mapping[str, str] | None = None) -> tuple[list[str], list[str]]  # drifted, problems
```

`build()` gains three statements: before the workflow loop `skip =
_undecodable_workflows(problems)` (it reports a toy; the product reports a script of `WF/`);
first in the loop `if path in skip: continue`; after the `hooks.json` block the product's
lists join `drifted` and `problems`. The product reads bytes from disk, after the stamping,
and imports `M` inside itself. `main` keeps its exit codes.

| Path | `drifted` | `problems` | `MF` |
|---|---|---|---|
| Current | - | - | untouched |
| Differs or absent | `MF`'s path; under `--check` with ` (<name>: changed\|added\|removed, …)` or ` (unreadable: <reason>)` | - | replaced (5.2); untouched under `--check` |
| A script fault; `WF` no directory | - | `<script>: <word>` each; `<path>: not a directory` | untouched |
| An answer other than `unset` | as above | `<script>: git answers '<answer>' for the text attribute. <ATTR_FIX>` | as above |
| git cannot answer | as above | `git could not answer for the text attribute: <why>` | as above |
| `MANIFEST_TMP` there, `--check` | as above | `<path>: left by an interrupted build; run tools/build.py` | untouched |

A fault's word is one of 3.1's, or `unreadable` for an `OSError`; ` (line <n>)` follows
`carriage-return`, `nul` and `non-ascii`, and `. <CR_FIX>` a `carriage-return`.
`CR_FIX = "Remove any line for *.js from .git/info/attributes, then in the directory that holds
tools/ run: rm plugins/vsdd-factory/workflows/*.js && git checkout -- plugins/vsdd-factory/workflows/"`.
`ATTR_FIX = "Restore 'plugins/vsdd-factory/workflows/*.js -text' in .gitattributes; remove any
line for *.js from .git/info/attributes"`.

**The asking.** `git -C <next_root> rev-parse --is-inside-work-tree`, then `git -C <next_root>
check-attr -z text -- <paths>`, with `LC_ALL=C` added to `environ` (default `os.environ`), a
closed standard input and 30 s. Exit 128 with `not a git repository`, or the answer `false`,
is "not a work tree": nothing is asked. The output is NUL-separated triples `path`, `text`,
answer; anything else is "cannot answer".

**Changed promises.** None: the callers of `build` at the base (`tools/check.py:765`,
`T/lint/test_build.py`, `test_hooks_wiring.py:31,110`) run unchanged.

### 3.3 The row for `doctor`, and later units

One row of `V/doctor/table.py`, in `doctor.md` 3.2's form: `Check("origin.install", "origin",
"vsdd.doctor.checks_origin:install")`. `install(env)` calls `install_report(env.plugin_root,
claude_version=checks_machine.claude_version(env.environ)["version"],
tested_through=TESTED_THROUGH, environ=env.environ)` and gives one `Line` per `InstallLine`: `id`
`origin.install.<subject>` with `:` as `.` (`origin.install.script` alone when the name fails
`NAME_RE`); `status` `ok` for the state `matches`, `unmeasured` for `unmeasured` and
`unreadable`, else `warn`; `summary` the text; `fix` `""`; `data` `{subject,
state}`. It never raises: the exit status is left alone.

Later: `origin-verdict` takes `read`, `name_of`, `text_digest`, and wires `PostToolUse` with a
matcher the `wire` line reads; `origin-refusals` `script_state`; `origin-proof` `render` and
`entries_for`, and sets `TESTED_THROUGH`. A unit that changes `WF/` builds and commits `MF`.

## 4. Interfaces this unit needs

**4.1 In the code at the base.** `B`: `build`, `main`, `NEXT`, `PLUGIN`, `_workflow_files()`,
`PRELUDE_MARKERS`. Its line 452, `path.read_text()`: a workflow that is not UTF-8 is a
traceback today, and universal newlines hide a CRLF script from the stamping (hence bytes). `H/registry.py::matches(atom, tool) -> bool`. `P/hooks/hooks.json`:
`{"hooks": {<event>: [{"matcher"?, "hooks": [...]}]}}`.
`T/lint/test_build.py::in_sandbox(original, temp)`.

**4.2 Seams.** Base code: T14 and T15 go through the real `build()` and `main()`. `doctor`
(After, asked of the close): **Row** on its table, through its real
code (T24), by `doctor.md` 3.2, 3.3: `Check`, `Line`, an id the row's or `<row id>.<x>`, `x`
matching `[a-z0-9][a-z0-9.-]*`, `Env.plugin_root`, `Env.environ`,
`checks_machine.claude_version(environ) -> dict` with `version`. No cross test. `hook-core`:
nothing (D2).

**4.3 One home for each fact.** Used: `registry.matches`. New shared names: every name of 3.1,
home `M`; `workflow_manifest_product` and `MANIFEST_TMP`, home `B`; `TESTED_THROUGH` and
`install`, home `V/doctor/checks_origin.py`.

**4.4 Facts about tools.** Run in `mktemp -d` directories; git 2.50.1, Python 3.11.7;
`GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 LC_ALL=C`.
- (a) `git -C <dir> rev-parse --is-inside-work-tree` outside a repository: `fatal: not a git
  repository (or any of the parent directories): .git`, exit 128; in a work tree `true`; in
  `.git` or a bare repository `false`, exit 0.
- (b) With the line in `next/.gitattributes`, `git -C next check-attr -z text --
  plugins/vsdd-factory/workflows/story.js` prints `…story.js\0text\0unset\0`: the file governs
  paths relative to itself, before and after cutover. `sub/deep.js` and a path with no line:
  `unspecified`; a line `… text`: `set`; `*.js text eol=crlf` in `.git/info/attributes` wins:
  `set`. `-z` prints a name with a space and `é` raw.
- (c) A clone made with `core.autocrlf=true` before the line holds `one\r\ntwo\r\n`. After the
  line is pulled, `git status` shows ` M` and `git checkout -- <path>` restores line feeds
  when run in the same second; with an index entry two seconds old `status` is clean and
  `checkout` changes nothing. `rm`, then `git checkout -- <dir>/`, restores the bytes in
  both, once any such override is removed.
- (d) `tomllib` raises `ValueError` subclasses for a duplicate key and for bytes that are not
  UTF-8, and loads `bytes = true` as `bool`. `"\ud800".encode("utf-8")` raises; with
  `surrogatepass` it gives `ED A0 80`, which no valid UTF-8 file holds.
- (e) Items 62 and 64 of `topics/platform-proven-4.md`: a hook is given the launched text; a
  plugin workflow runs as loaded. Not shown: text beyond ASCII, 100 KB of it, Linux (step 1).

## 5. Design decisions

- **D1.** Every rule of the manifest is in `M`, which only reads; `B` holds the writing and
  the git call.
- **D2.** The plugin's root is an argument everywhere: its one home is `hook-core`'s
  (`gate-guard` GG-5).
- **D3.** A key is the file's stem and matches `NAME_RE`; the build refuses another name.
- **D4.** With no script the build writes an empty table. The reader calls it `empty` and raises on every failure: nothing reads as "no
  script matched" (`WM`: "never an empty list").
- **D5.** A differing `MF` is a drift, like the other six products; under `--check` the line
  names the scripts. It is compared with the bytes on disk.
- **D6.** A script fault stops the writing of `MF`: a stale manifest refuses, never admits. The
  attribute is asked in both modes and does not stop the writing.
- **D7.** Only git's own "not a repository" skips the asking; any other failure is a problem.
- **D8.** O-INSTALL's lines as 3.1: `unreadable`, `empty` and `unmeasured` are added, and no
  script line stands beside a manifest line (OM-3). `MF` is written to `MANIFEST_TMP` beside
  it, then renamed (5.2).

**5.1 When it cannot measure, and unexpected input.** Any failure of `MF` (3.1's table):
`ManifestUnreadable`; in `install_report` the one `manifest` line (T1, T2, T19). A script fault; a
directory named `x.js`; a name with a space, `é`, `*`, a capital; two scripts with the same bytes;
`WF` absent: a problem each, `MF` untouched (T6, T7, T11). No script: an empty table (T10). `git`
missing, failing otherwise, timing out or answering outside the triples: a problem; not a work
tree: not asked (O-MANIFEST, `unmeasured`; T13). `install_report` never raises (T19 to T21): its
one broad `except`, around each read, turns `OSError` and `ValueError` into that subject's
`unreadable` line.

**5.2 Kill points and shared state.** A write build writes the prelude, the workflows, the
agent files, `hooks.json`, `MANIFEST_TMP`, then renames it. A kill before the rename leaves
`MF` as it was: `--check` reports the drift and the temporary file, the next build repairs
both (T16), and a session on such a tree is refused, never admitted. No lock: a second build
at once can only leave a manifest `--check` names.

**5.3 Destructive actions.** Nothing is deleted. `MF` and `MANIFEST_TMP` are overwritten at
fixed paths in the plugin's own package; a hand edit of `MF` is lost by design (T9). The `rm`
of `CR_FIX` is a person's (T12).

**5.4 Text the unit reads but does not control.** Every surface is closed. (1) `MF`: a grant
rests on it, the recorder's "shipped"; grammar: the shape of 3.1, all else raises; T2, and T4, the
second reader, from `WM`'s sentences, with the differential test. (2) Script bytes: an early
block, measured at the launch, where digests are compared (O-LAUNCH, P4); UTF-8 with no BOM, CR
or NUL, all else refused; T6. (3) git's answers: 4.4 (a) and the triples, all else a problem; T13.
(4) `hooks.json`, a version, the variable: reports only; grammar in 3.1, all else `unreadable` or
`unmeasured`; outside it, one ledger entry for P3 (OM-4): the values of the variable that Claude
Code reads as "off".

## 6. Findings

**`D36-5`.** (1) The product: T9. (2) A reader apart from the policy loader: T1, T17. (3) The
four refusals, equal scripts, the remedy: T6, T7, T11, T12. (4) `--check` on a differing
manifest and on the attribute: T10, T13. (5) The `.gitattributes` line: T14. (6)
Two sentences of `packaging/build-step.md`: B4a's file, OM-1. Outcome `left-for-builder`:
"Built here: parts 1 to 5; remainder for B4a: OM-1".

**`D36-16`.** (1) The probe on macOS: step 1. (2) On Linux: Q1; by default P3. (3), (4) The
build's half of either result: `ASCII_ONLY`, T18; the prelude's half: its owner's (section 2).
(5) The report: return item 5. (6) The conformance row: P3. Outcome `left-for-builder`:
"Built here: the macOS probe, its report and the switch; remainder for P3: the Linux leg and
the conformance row; for the orchestrating session: the item of the platform record".

**`D36-14`** (this unit's; `doctor` built the table: `doctor.md` 6). Built here: O-INSTALL's row (3.3) and
the eight cases through `vsdd doctor` (T24). Outcome `left-for-builder`: "Built here: the
O-INSTALL row and its cases; remainder for P5: O-REPORT".

The builder writes, in `extra-widen-origin-manifest.json`:
- **OM-1** (B4a). `build-step.md`: "six things" becomes "seven things"; "The build generates
  nothing for the hook runner from the workflows:" becomes "From the workflows the build
  generates the workflow manifest for the hook runner ([[packaging:workflow-manifest]]), and
  no step names:"; the table gains the row.
- **OM-2** (B3). `python-package.md`: the runner's files gain `workflow_manifest.py` and the
  generated `workflow-scripts.toml`.
- **OM-3** (the spec pass). O-INSTALL: the additions of D8. **OM-4** (P3): 5.4, item 4.

## 7. Tests

The builder's own run: pytest over `tests/unit/test_origin_manifest_*.py` and
`tests/lint/test_{origin_manifest_build,build,hooks_wiring}.py`.

| # | Test | Proves | Break |
|---|---|---|---|
| T1 | `UR::test_read_paths` | 3.1's `reason` table, row by row; nothing else leaves | `read` gives `Manifest({})` for no file |
| T2 | `UR::test_shape_rows` | Each wrong shape: `invalid`; without the fault it parses | Drop the `bool` test |
| T3 | `UR::test_round_trip` | `parse(render(e)).scripts == e`; sorted; line feeds | Render unsorted |
| T4 | `UR::test_second_reader` | 2,000 generated and mutated texts (seed 36): `parse` raises or equals the second reader | Keep the first of two names with one digest |
| T5 | `UR::test_digests` | `name_of`: hit, miss, one digit off; `text_digest("·—")`: `C2 B7 E2 80 94`, 5; a lone surrogate | `name_of` matches a prefix |
| T6 | `UR::test_text_examples` | By hand from `WM`: `b""`, `·—\n`: none; `FF`: `not-utf8`; BOM first: `bom`, later: none; `\r\n`, lone `\r`: `carriage-return`; `\0`: `nul`; all three, in order | Test `\r\n` only |
| T7 | `UR::test_entries_for` | 0, 1, 2 distinct, 2 equal scripts; names `my script`, `café`, `a*`, `Story`, `""` | Skip `same-bytes` |
| T8 | `UR::test_script_state` | `script_files`: direct children only; the five states; same length, other bytes: `differs` | Compare lengths only |
| T9 | `LB::test_write_then_check` | A write gives `render(...)`; `--check` clean; a second write: nothing; a hand edit replaced | No write |
| T10 | `LB::test_drift_rows` | Changed, added, removed, a merge, `MF` absent, garbage, no script: each line; `--check` writes nothing | Compare names only |
| T11 | `LB::test_refusals` | Each fault of 5.1: its line, `MF` unchanged; without the fault it builds | Write `MF` anyway |
| T12 | `LB::test_cr_remedy` | The clone of 4.4 (c), index aged: refused with `CR_FIX`; its command makes the build pass, with the override only once that is removed | Remedy without `rm` |
| T13 | `LB::test_attribute_rows` | In a directory with a space and `é`: the line; none; `text`; the override; no work tree; no `git`; a stub `git`: another exit 128, no triples | Every exit 128 is "no work tree" |
| T14 | `LB::test_real_tree` | The real `build(check_only=True)`: clean; `read(PLUGIN)` names exactly `WF/*.js`; each answers `unset` | Remove the `.gitattributes` line |
| T15 | `LB::test_pipeline_in_copy` | `in_sandbox` copy: a script not UTF-8 is a problem, no traceback, `main(["--check"])` 1; an edited script `differs`; `python tools/build.py`: 0, then `matches` | Remove the `skip` branch |
| T16 | `LB::test_interrupted_write` | `os.replace` raising: `MF` unchanged, `--check` names both; the next write clears both | Write in place |
| T17 | `LB::test_policy_apart` | Child process, a copy of `P/py` with `MF` corrupt: `policy.tables()` loads, `read` raises | `tables()` reads `MF` |
| T18 | `LB::test_ascii_switch` | `ASCII_ONLY` true: `·` refused with its line; false: builds | Ignore the switch |
| T19 | `UI::test_lines` | Each row of 3.1's table, whole; matchers `^Workflow$`, `Workflow`, none, `""`, `*`: a wire; `Bash`: `absent`; the variable set, empty, absent | Script lines beside a manifest line |
| T20 | `UI::test_never_raises` | 5.1's `install_report` inputs | Drop the `except` |
| T21 | `UI::test_versions` | By hand from O-INSTALL, running/tested: equal: none; `2.1.333`/`2.1.332`: `newer`; `2.1.331`: none; `2.10.0`/`2.9.9`: `newer`; `2.1.332 (Claude Code)`: none; `x`, tested `""`: `unmeasured` | Compare strings |
| T22 | `UI::test_wording` | "shipped" only after "judged"; a fix line ends in `FIX` | Write "not shipped" |
| T23 | `UI::test_real_plugin` | The shipped tree: every script `matches` | Stale `MF` |
| T24 | `UI::test_doctor_row` | `D36-14`'s eight cases, each through `bin/vsdd doctor --json` on a plugin copy, ids and statuses as 3.3 (no `MF`: `doctor` runs to its end; `newer`: the copy's `TESTED_THROUGH` below a `claude` stand-in's version); the exit status is the sound copy's each time | A `warn` line made `fail` |

Environment: the template's list; T13's `PATH` is the test's own directory; nothing sleeps
(T12 uses `os.utime`).

## 8. Order of work, and what the builder returns

Before the cut: the first real run is committed (`WF/story.js` on the base); seams 1 and 2 and
`doctor` below; `MF` is in `WHOLLY_GENERATED` of `rewrite/tools/resolve_generated.py` and in
`../SHARED-FILES.md`'s "Generated text" row (the orchestrating session's: else every sync of
two units that touch a script stops on `MF`).

1. **The probe**, before any file is written, from a shell outside the Bash sandbox, in
   `S=$(mktemp -d "$HOME/.vsdd-probes/p1.XXXXXX")` (`PR3-1`). As round 6
   (`rewrite/spike/probes-round-6/COMMANDS.md`, "Session template"; `plugin-files/`): a plugin
   `p1` with that `agents/worker.md` and `hooks/run.sh`, and that project.
   `plugin/workflows/uni.js`: a `meta` literal named `uni`, the lines of
   `B.PRELUDE_MARKERS` around the bytes of `N/workflow-lib/prelude.js`, then `named.js`'s body
   cut to one step of `p1:worker`: both characters as a shipped script has them, at its
   size. `hooks.json` wires `PreToolUse` and `PostToolUse` for `Workflow`; the runner logs,
   per payload, the event, `sorted(tool_input)` and, on `PostToolUse`, `runId`, the SHA-256
   and length of `script` as UTF-8, those of the file, and the code points above 127. Prompt
   `/p1:uni`. A session counts when its `PreToolUse` keys are within `name`, `args`
   (`PR7-6`); at most three sessions for two that count. **Agree** (digests and lengths
   equal, code points 183 and 8212): `ASCII_ONLY = False`. **Differ,** the text whole but for
   those two characters: `ASCII_ONLY = True` and the need of section 2. **`script`
   absent, cut short or differing elsewhere:** return `blocked` with the evidence: O-LAUNCH
   cannot then hold at this size, which goes to the user before P4 is planned. **Cannot run:**
   return; the orchestrating session runs this recipe.
2. `M` with `UR`. 3. The hunks of `B`, `N/.gitattributes`, `LB`. 4. `uv run --no-sync python
   tools/build.py` writes `MF`; then `--check`. 5. `install_report`, `UI`; `checks_origin.py`, the
   row, T24. 6. `WM`; the findings file. 7. Section 7's run; `uv run --no-sync python
   tools/check.py static`; the full run with `--ignore-glob='tests/cross/*'`; `ruff check
   --no-cache` on the unit's files: no new finding; `lint.md` 3.2 once `lint` is below.

Return the template's seven items; with (4), a search of `rewrite/spec/` for `workflow-scripts`
and `six things`; with (5), the probe's `claude --version`, `uname -sr`, log, `is_error`, cost and
files, for the platform record.

**Open questions.** Q1 (the user): the Linux leg needs a Linux machine with Claude Code logged
in (a container here with your credentials, or a CI secret); none is in reach (D39, answer 15).
Default: macOS sets `ASCII_ONLY`, Linux waits for `origin-proof`, and a genuine run there could
meanwhile be refused, never wrongly admitted. Probes: step 1; OM-4 (P3's).
