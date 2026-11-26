# Wave 1 plan: `catalogue` (packages S1 and C2, in part)

Briefs: `rewrite/spec/packages/S1.md`, `C2.md`. Spec (`rewrite/spec/`): `commands/{new,list,refs,coverage,
validate}.md`, `topics/{templates,artifact-rules,stored-and-derived,computed-status}.md`. Base:
`6d2ae47e`. Builds on `rewrite/plans/step-3/state-core.md`. Planned against the base commit and
`step-6/first-run.md` (the overlay). Paths as in `../ORDER.md`; `A` is `S/artifacts.py`, `K` is
`S/catalogue.py`, `X` is `next/tests/cross`; `RS` is `RESOLUTIONS-state.md` here: the wave's promises.

## 1. Scope

**1.1 Built.** Every row of `V/policy/artifacts.toml` gets cells a program checks; 25 skeletons; `K`
(the index of artifacts and its cache, computed statuses, reverse links, coverage, stamping); the
commands `new`, `list`, `refs`, `coverage`; in `validate` all but the lock.

**1.2 Already there** (at the base). `A`, `S/cmd_validate.py`, the dispatcher. Of the 32 rows only
`contract` and `story` are checked in earnest: ten identified kinds have no `id`, other keys are
untyped, `dependencies` has no cap. `expected_rel` gives `architecture//SS-03.md` and
`E-7/E-7.md`; a PNG is `unreadable`; flush rejects `research/inputs/**` as `_unknown`.

**1.3 Left out.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The lock (`artifact_frozen`) in `validate` and `new` | `artifacts-rule` (2) | `new` refuses a path under `.factory/specs/`, the brief apart, while `decisions.spec_locked` holds (#31) |
| Status `proven` | `survey-build` (3) appends to `K.STATUS_ROWS` | No verify closure exists before it |
| Kind `flag`, the `stem` cell, lock `removed` (`D31-1`) | `flags-core` (2) | Its path is `_unknown`, as today; `expected_rel` has one place for `stem` |
| Minting inside a sync (`D33-16`) | `team-records` (5) | `next_id` takes the tree |
| Stamping a review report | `verdicts-rest` (2), with `next_id` | `new review-report` exits 2 (#30) |

**1.4 Ordinary use.** `#n` is a test of section 7; each row runs through `bin/vsdd -C <root>`.

| Must work (source) | # |
|---|---|
| `list <kind>` for each of the 32 kinds; none gives `count: 0` (`commands/list.md`) | 20 |
| `list story`, `contract`, `epic`, `adr`: computed statuses (`topics/computed-status.md`) | 21, 22 |
| `refs BC-2.03.007`, `refs CAP-001`, `refs <alias>` (`topics/artifact-rules.md`, `importer.md`) | 24 |
| `coverage` (`topics/stored-and-derived.md`); with `--include-walled`, as `refs`, scenarios appear | 25, 26 |
| `new contract 2.03 title=.. subsystem=SS-01 capability=CAP-001 origin=new`; likewise a story, an adr, the brief; `new analysis codebase/auth ..`; `new toolchain` (`commands/new.md`) | 28 |
| `validate`, `--changed`, `PATH`: a valid file of every kind, a PNG, names with a space and `é`: exit 0; a 41st deferred item: a warning, exit 0 (`commands/validate.md`) | 10, 16 |
| Flush commits a valid file of every kind and `research/inputs/x/2026-11-25.json` | 11 |
| `list`, `refs` from a story worktree; `--help` names the four | 23 |

| Must be refused | # |
|---|---|
| `list nope`, `new nope` (the kinds listed); `new idea`, `new asset`, `new review-report`; `new deferred-item`, which names `vsdd defer add`: exit 2 | 20, 30 |
| `new contract` with no group; `new adr x`; `new story 7` with no `title`: exit 2, saying what to give | 29 |
| `new analysis ../x`, `/abs`, `a b`, `a*`, `é`: exit 2, nothing written | 32 |
| `new brief` when the brief exists: exit 1, the file unchanged | 33 |
| `validate`: an absent subsystem or capability; unparsable TOML; a 201-character frontmatter line; a nested map; `dependencies.toml` over its cap; an item defined twice: exit 1 | 12 to 15, 17 |
| `refs`, `coverage` without the flag show no scenario; `refs HS-001` answers as unknown, exit 1 | 25 |

No corpus: the unit reads no shell text.

## 2. Files

**New.** `S/catalogue.py`, `X/test_records_locks__catalogue.py`;
`S/cmd_{new,list,refs,coverage}.py`, one `Command` each; 25 files in `P/templates/` (D11; `.gitkeep`
goes); `U/test_catalogue_{registry,validate,views,new,templates}.py`.

**Extended.**
- `V/policy/artifacts.toml`: 3.1. No existing cell changes in `[contract]`, `[story]`,
  `[story.frontmatter]`, `[[story-kind]]`, `[_unknown]`, nor `glob`, `max_bytes`, `cap_note` of
  `[demo-evidence]` (`G/gate_demo.py` reads them), nor any `glob`. The header paragraph "Slice depth"
  becomes the cell grammar.
- `A`, additions only: a `Kind` field per new cell,
  `Kind.id_of(rel)`, `Registry.items` and `.outside`; branches in `registry`, `expected_rel` (an empty
  `dir` adds no segment; a file part with no wildcard is the file name, and the id is then the
  directory's name), `kind_of`, `load_artifact`, `_required_key_missing`, `_type_problem`,
  `_ref_pattern`, `_check_references`, `check_text` (`items=None`), `check_paths` (reads bytes; decodes
  unless `raw`); the functions of 3.2.
- `S/cmd_validate.py`: adds `tree_problems` to `problems`; keys and exit rule unchanged.
- `U/test_policy.py` (hunk): class `TestEveryKindRow` (#1 to #3), at the end of the file. No
  existing test changes.

**Owned, no edit planned:** `C/dispatch.py`, `P/py/cli.py`, `S/__init__.py`, their two test files.
**Generated:** none. **Not touched:** `S/cmd_path.py` (fenced; `path_for` gives it the new ids);
`walls.toml`, `classes.toml` (read); `V/config.py`; the builders in `U/`.

**Spec files.** `commands/new.md` (the syntax `vsdd new <kind> [<name>] [<key>=<value> ...]`, D7;
"surface as the hook's write block" goes); `list.md`, `refs.md`, `coverage.md` (3.3, D8 to D10; `list`
loses `--include-walled`); `validate.md` (`register_limit`, D4, D6, D12); `topics/templates.md` (D11);
`tables/identifiers.toml` (its header gains the id rule).

**Test support.** `U/_repo.py::make_project`; records through the real stores; samples are strings
in the test (`SAMPLES`, one per kind): no fixture file. `locks`, an autouse fixture of the `views`
and `new` files, sets section 4's three functions on `S/decisions.py` (`raising=False`); they answer
from sets the test fills.

## 3. Interfaces this unit provides

### 3.1 The registry cells

- **`id`, `mint`, `group`.** `mint` is a format ending in `{n}`, with `{group}` where `group` (a regex
  for the group argument) is set. The wave's id rule: a sequence whose width the base does not pin
  is open-ended, `id = '^<P>-(\d{3,})$'`, `mint = "<P>-{n:03d}"`, never full: adr `ADR`, verification-property `VP`, flow `FLOW`, holdout-scenario `HS`, idea `ID`,
  spike-ledger-entry `SP`, change-request `CR`. Pinned by the base's `_CONSTANT_REF_PATTERNS`, and so
  capped: subsystem `^SS-(\d{2})$`, screen `^SCR-(\d{3})$`. epic: `^E-(\d+)$`, `dir = "E-{1}"`, `E-{n}`.
  Added to pinned rows: contract `BC-{group}.{n:03d}`, group `\d+\.\d{2}`; story `S-{group}.{n:02d}`,
  group `\d+`. review-report (no `id`; the stem counts): `{group}-{n}`, group
  `\d{4}-\d{2}-\d{2}-[a-z][a-z0-9]*`.
- **`frontmatter`.** `id` becomes `"str"` where the row has an `id` cell; `title` and review-report's
  `commit` become `"str"`. subsystem `depends_on`, adr `subsystems`: `list[ref:subsystem]?`; adr
  `supersedes`: `ref:adr?`; verification-property and holdout-scenario `contracts`:
  `list[ref:contract]`; verification-property `replaced_by`: `ref:verification-property?`; flow
  `screens`: `list[ref:screen]?`; epic `capabilities`: `list[ref:capability]?`, `cycle`: `"str"`;
  holdout-scenario `must_pass`: `"bool?"`. spike-ledger-entry `verdict` gains a last value `""`: a
  value list holding `""` is optional. change-request gains `decision` and `spike`, both `"str?"`.
  Every other cell stays as shipped.
- **`format`**: `toml` (module-map, toolchain, dependencies), `json` (holdout-evaluation), `raw`
  (design-system, asset, demo-evidence); absent: Markdown with frontmatter.
- **`max_bytes`**: dependencies `16000`, as module-map. **`max_files`**, per directory: deferred-item
  40, review-report 50, analysis 40. **`lock`**: adr `"accepted"`, verification-property `"proven"`.
- **`template`**: none for the `raw` and `json` kinds, idea, spike-ledger-entry, change-request;
  `review.md` for review-report; `<kind>.toml` for the `toml` kinds; `<kind>.md` for the other 21.
- **`[[item]]`** (`id`, `pattern`, `in`, `mint`): capability `CAP-\d{3}` (the base's constant), and
  entity `ENT`, invariant `DI`, event `EVT`, edge-case `DEC`, assumption `ASM`, risk `R`, failure-mode
  `FM`, each `<P>-\d{3,}`, in `domain-spec`; nfr `NFR-\d{3,}` and error-code `E-[A-Z]+-\d{3,}`
  (`E-{group}-{n:03d}`, group `[A-Z]+`) in `supplement`. An item is defined by a level-2 heading `## <id>: <title>` in a file of kind `in`.
- **`_outside = [".factory/research/inputs/**"]`**, a top-level array: paths that are no artifact.
- `RegistryError`, naming the row: a `mint` that renders no `id`; an unknown `format`; a `max_files`
  that is no positive integer; an incomplete item row.

### 3.2 Library

`A` (`ArtifactError`, `RegistryError`: both of `Exception`, as built):
- `next_id(tree, kind, group="") -> str`. `tree` holds `.factory/`; `kind` is a kind or an item id. The
  ids present are the kind's files (`Kind.id_of`) or the item headings; the answer is `mint` with the
  group's highest `n` plus one, 1 when none. `ArtifactError`: unknown kind; no `mint`; a group
  missing, unwanted or not matching; the next id does not match `id` (a capped group is full).
- `criteria(body) -> list[tuple[str, tuple[str, ...]]]`: each `### AC-N (...)` with the identifiers in
  its parentheses, read with this module's `_headings` and `_AC_HEADING_RE`. Never raises.
- `defined_items(text, kind) -> list[tuple[str, str]]`. `tree_problems(root, rels=None, *, config) ->
  list[Problem]`: `register_limit` warnings, always; an item defined twice (`id_mismatch`, naming
  both files and the next free id) in the whole tree, or among the files of `rels`.
- `check_text`, `check_paths`: plus D4, D6, D12. `kind_of`: `None` for `_outside`. `path_for`,
  `load_artifact`: also the ten new id shapes.

`K` (`__all__ = []`). `Entry`, a frozen dataclass: `rel, kind, id, title, written, frontmatter,
criteria, items, readable, problem`.
- `index(root) -> dict[str, Entry]`: every file whose `kind_of` is a kind. One function, `_entry`,
  builds an entry with or without the cache. Never raises for a bad file or a bad cache.
- `entries(root, kind) -> list[Entry]`: by id in natural order, then path. `ArtifactError`: unknown kind.
- `status(root, entry) -> str` (D10); `STATUS_ROWS`, a list of `(kinds, status, predicate)` a later
  unit appends to. Raises `StoreError`, `ConfigError`. *As built (finding `WR-catalogue-C1-6`,
  2026-11-26):* `predicate(root, entry, ctx) -> bool`, `ctx` being the call's `Context`, whose
  `story_done(id)`, `accepted()`, `spec_files()` and `spec_approved()` read the record stores once a
  call; a predicate raises `StoreError` or `ConfigError` for a record it cannot read.
- `links(root, ident, *, include_walled=False)`, `coverage(root, *, include_walled=False)`: the
  objects of 3.3 without `ok`. A non-empty `unreadable` means "could not measure".
- `stamp(root, kind, name="", values=None, *, config) -> dict` (`kind, id, path, created`):
  `ArtifactError` for each refusal, `StoreBusy` from the lock.
- `skeleton_problems(templates_dir=None) -> list[str]`: empty when skeletons and rows agree (D11);
  for `lint` (2).

### 3.3 Commands

`new` needs `mounted`, the others `initialised`. Exit 2 prints the dispatcher's object alone. One
function per command builds every other path, with every key below.

| Command | Keys | Paths: ok, exit |
|---|---|---|
| `list <kind>` | `kind`; `count`; `rows` of `{id, path, title, status, written, readable, problem}`; `unreadable` (paths) | Read, cached or not, or no file: true, 0. A file cannot be read or parsed (`readable: false`): false, 1. Unknown kind, a corrupt record or configuration: 2 |
| `refs <id> [--include-walled]` | `id`; `targets` of `{kind, id, path, title, status}`; `links` of `{kind, id, path, via}`; `walled` (`omitted`, `included`); `unreadable` | Found: true, 0. Nothing has the id, or only left-out files do (both lists empty): false, 1. `unreadable` not empty: false, 1 |
| `coverage [--include-walled]` | `contracts` of `{id, path, status, stories, criteria, properties, scenarios}`; `uncovered`; `capabilities` of `{id, path, contracts, epics}`; `screens` of `{id, path, stories, flows}`; `walled`; `unreadable` | Measured: true, 0. `unreadable` not empty: false, 1 |
| `new <kind> [<name>] [k=v ...]` | `kind`, `id`, `path`, `created` | Stamped: true, 0. The unminted file exists (`created: false`): false, 1. Refused: 2 |

`validate` is as built, with `register_limit` rows in `problems` and `warnings`. Without `--json`,
`list` prints `id  status  title`, `refs` `path  via`, `new` the path. `via` is a frontmatter key or
`AC-N`; a `criteria` item is `S-7.03#AC-2`.

**Messages with a remedy** (#29, #34 run it): `give <key>=<value> for: <keys>`; `<kind> needs its
group as the second word (<regex>)`; `state is busy; run the same command again`; `add a deferred
item with: vsdd defer add --title <text>` (run in `registers-ideas`' cross test). The lock refusal
names no command: `the specification is approved and locked; it changes in an amendment run`.

**Changed promises.** `check_text` gains the optional `items`; none of its seven callers at the base
is affected. `V/config.py::_artifact_caps` gains the name `dependencies`.

## 4. Interfaces this unit needs

**At the base.** `C/dispatch.py`: `Command`, `Reply`, `Refuse`, `decode_text`, `Invocation.config`.
`V/policy.load`, `V/globs.glob_regex`, `V/frontmatter.split`. `S/store.py`: `locked(project,
"flush.lock")`, `write_via_tmp`, `safe_segment`, `StoreBusy`, `StoreError`. `S/cycles.py`:
`closure_read(project, cycle, workflow, subject="")`. `S/decisions.py`: `spec_approved(project)`,
`decision_status`. `S/digests.py`: `spec_file_set(project)`. `S/admission.py`: `admissible(root,
cycle, story) -> tuple[bool, str]`.

**Seams.** Base code: #11 runs `S/commits.py::flush`, #21 the stores and `admissible`. Same wave, by
the promises of `RS`:
- Needed, of `records-locks`, the one home of three facts: `decisions.story_done(project, story) ->
  bool`, `decisions.accepted_records(project) -> frozenset[str]` and `decisions.spec_locked(project)
  -> bool`, as its 3.1 defines them (any cycle; the stored status); each raises only `StoreCorrupt`.
  Rows 1 and 5 of D10 and the lock rule of `new` call them, imported inside the function. The cross
  test (#39) is written here and first run on a stack over seam 1 and `records-locks`.
- Provided (`RS`, P3 to P5): to `cycles` the change-request keys; to `registers-spikes` the optional
  `verdict`; to `registers-ideas` `_outside`, the `idea` and `deferred-item` rows and #30's message;
  to all three their id cells. They write those cross tests and mint their own numbers.
- `walls-read`: the two `--include-walled` entries of `[reveals]` are read here as lists of class
  names; no kind is added, so `[reveals]` needs no entry.
- The fence: the overlay of `step-6/first-run.md` 3.2 holds `SS-01.md` and `capabilities.md`
  (WG1-state-11, done): its loader's check passes on this unit.

**One home.** Used as built: the names above, `A`'s criterion reader, and `classes.toml` and
`walls.toml`, read and never retyped. New shared names: the functions of 3.2 and the cells of 3.1.
Table ties: #4 (`criteria`, `story_unit.acs`), #5 (`_CONSTANT_REF_PATTERNS`, the rows), #31 (the
three classes' globs).

**Facts about tools.** `os.link(tmp, final)` raises `FileExistsError` and leaves `final` when it
exists (run in a `mktemp -d` directory, Python 3.11.7, macOS: "link onto existing: FileExistsError
17"). There, 3,000 contracts took 2.9 s to read, 0.014 s to `stat`: hence the cache.

## 5. Design decisions

- **D1. Cells, not code tables:** a later kind is a row. A key is typed where the design states a
  type or names an artifact; else it stays `""`.
- **D2. `lock` names the individual freeze** (`done`, `accepted`, `proven`); `"spec"` stays on two
  rows, read by no code: the specification lock is by path class.
- **D3. Items are rows,** so `ref:capability` is checked like any reference; `_outside` lets
  collected inputs commit.
- **D4. Formats.** `toml`, `json`: the text must parse, else `frontmatter_invalid`; size and line
  limits apply. `raw`: only the size of the bytes. No new error code.
- **D5. `new` consults no wall:** the main row alone holds `author`, and the body is the plugin's.
  The user's question: may it stamp into a class its caller may not `Write` (`spec-*`, the main
  wall on)? Built: yes.
- **D6. Flat frontmatter** (`topics/artifact-rules.md`), for a row with a `template`: a line of the
  block over 200 characters, or starting with a space or `-` (a nested map, a multi-line value), is
  `frontmatter_invalid`.
- **D7. `new` writes only a valid artifact.** `<name>` is the group of a minted kind, the path below
  the kind's directory for a named one, absent for a single file. Values are `decode_text`-decoded,
  typed by the key's cell (a list splits on `,`) and rendered to read back. `id` is minted, `status`
  is the skeleton's, every other required key must be given, a key not given is left out. The text
  passes `check_text` or nothing is written.
- **D8. Walls.** `list` takes no `--include-walled`: its rows come from the classes `[reveals]` gives
  the kind, and the hook judges the command. `refs` and `coverage` leave out, unless flagged, each
  file in a class their `[reveals]` entry names (by the globs of `classes.toml`); an id whose own
  file is left out is unknown.
- **D9. A link** from a file to an id: the id is a whole value or list item of a frontmatter key other
  than `id`, `title`, `aliases`, or stands in a criterion's parentheses; prose is not scanned. A
  target is a file with that id, an item with it, or a file listing it in `aliases`.
- **D10. Status.** A written `retired`, `dropped`, `withdrawn`, `rejected` or `stale` is shown. Else
  the first row that holds: (1) story `done`: `decisions.story_done(root, id)`; (2) story
  `in-progress`: `admissible`; (3) story `ready`: the plan closure's `waves` lists it; (4) contract
  `implemented`: a `done` story lists it; (5) adr `accepted`: its id is in
  `decisions.accepted_records(root)`; `superseded`: an accepted adr names it; (6) epic `done`: it has
  a story, and each is `done` or `dropped`; (7) with `spec_approved`: verification-property `active`,
  any other file of `spec_file_set` `approved`; brief `approved` by its decision. Else as written. A
  `cycle` that is no safe segment reads no record.
- **D11. Skeletons.** The block lists every key of the row in order; `status` holds the first allowed
  value, every other key is empty; then each required heading with one line under it, or one line
  saying what the file holds; at most 40 lines. A TOML skeleton is comments naming the tables.
  `skeleton_problems` checks this, and rows against files.
- **D12. Every reference is checked for existence** when `references` is given.
- **D13. The cache** is `.factory/local/index.json`: `schema`, `registry` (SHA-256 of the table file),
  `written_ns`, and per path `size`, `mtime_ns`, the entry. An entry is used only if schema and
  registry match, size and `mtime_ns` equal the file's, and `mtime_ns + 2 s <= written_ns`
  (`written_ns` is taken before the files are read). No lock: every read proves each entry.

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | # |
|---|---|---|
| A registry cell outside the grammar; a skeleton missing or unreadable | `RegistryError`, every command exits 2; `new` exits 2 naming the file, and `skeleton_problems` lists it | 6, 38 |
| `index.json` absent, not JSON, not an object, of another schema or registry; it cannot be written (`OSError`, the one handler) | Ignored, the files read, it is rewritten; the answer is returned, nothing logged | 19 |
| A file unreadable, undecodable or with bad frontmatter | In `unreadable`; exit 1; `list` shows its row | 20 |
| A closure, a decision or `factory.toml` corrupt while a status is computed | Exit 2 naming it | 22 |
| `refs ../x`, `a b`, `*`, `é` | Exit 1; no path is built from the text | 24 |
| `new`: the refusals of 1.4; a `<name>` whose path `kind_of` does not give the kind; an unknown key, no `=`, a bad escape, a value of the wrong type or one the reader misreads; a full group; `flush.lock` not had | Exit 2 naming the cause; nothing written | 27, 29, 32, 34, 36 |
| `validate`: TOML or JSON that does not parse; a `raw` file that is no text | `frontmatter_invalid`; size only | 13, 10 |

**5.2 Kill points and shared state.** `stamp` holds `flush.lock` from the read of the ids to the link:
(1) `next_id`, or the existence test; (2) render, `check_text`; (3) write a temporary file in
`.factory/local/tmp/`; (4) `os.link` it to the final path; (5) unlink it, also in `finally`. A kill
after 3 leaves one untracked file where flush never looks; after 4 the artifact is whole.
`FileExistsError` at 4: a minted kind repeats from 1, at most 20
times; another answers `created: false`. The cache: D13, written with `write_via_tmp`.

**5.3 Destructive actions.** `new` creates and never replaces: `os.link` refuses (#33, #35). The one
overwrite is `.factory/local/index.json`, a constant path in the tool's own `local/`; a directory
planted there is left alone (#19).

**5.4 Text the unit reads but does not control.**
1. `<name>` and the values of `new` decide a path and a file's text: a grant. Grammar: segments
   `[a-z0-9][a-z0-9-]*` joined by `/`; `<key>=<percent-encoded value>`, the key a cell of the row. All
   else: exit 2. Second checker (#32), over generated inputs: either exit 2 and an unchanged tree, or
   one new file whose resolved path is under the kind's directory, whose `kind_of` is the kind, which
   `check_paths` passes and whose frontmatter reads back the values given.
2. Artifact text decides the views and `validate`'s answer: no grant. What cannot be read is
   `unreadable` or an error, never a guess.
3. `index.json`: D13. All three are closed.

## 6. Findings

**`S3B-state-core-2`** (C2): `fixed`. (1) Real `id` cells: 3.1, #1. (2) Real frontmatter cells: typed
keys; a string cell only with a `format` that is checked: #2, #13. (3) A cap on every row;
`dependencies.toml` over 16,000 bytes fails: #3, #12. (4) `test_policy` pins the real cells, not the
waiver: `TestEveryKindRow`. (5) The spec's "Size caps" paragraph: unchanged, and now true.

Written by this unit: (b) S1, close-out: `A._headings` does not
close a `~~~` fence, `story_unit.acs` does; `acs` should call `A.criteria`. (c) H3: `vsdd path HS-014`
shows that a scenario exists; `[reveals]` has no `path` entry: `walls-read` takes it, as a limit. (d) S3, close-out: "delivered" is
also stated in `checkpoint`, `preconditions` and `admission`; its home is `decisions.story_done`.
(e) S1, close-out: fold the wave's private frontmatter emitters and number allocators, as `RS`
gives it (WG1-state-19). (f) The spec pass (`wave-1/RESOLUTIONS.md`): `conventions.md` gains the id
rule; `topics/artifact-rules.md`, no package's, 3.1's cell grammar and D6's sentence.

## 7. Tests

A test is `test_n<#>_` and words of its row, in the file of its letter: `R`, `V`, `W`, `N`, `T` are
`U/test_catalogue_{registry,validate,views,new,templates}.py`, `P` is `test_policy.py`, `X` the
cross test. Commands run `bin/vsdd` in the template's environment; a refusal test first runs the
same input accepted.

| # | | Proves | Break |
|---|---|---|---|
| 1 | P | the 12 `id` rows; `mint` renders an id | drop one `id` |
| 2 | P | no string cell without a checked `format` | drop a `format` |
| 3 | P | a cap on every row | drop a `max_bytes` |
| 4 | R | `criteria` ties `story_unit.acs`: six bodies, both readers | change `_AC_HEADING_RE` |
| 5 | R | the constants equal their rows | change `CAP-\d{3}` once |
| 6 | R | 5.1 row 1, four bad cells | skip the `mint` check |
| 7 | R | `expected_rel`: `SS-03`, `E-7`, `BC-2.03.007`; back by path | drop the empty-`dir` branch |
| 8 | R | `next_id`. None: 001; 001, 002: 003; 001, 005: 006; `SP-999`: `SP-1000`, which validates; another group ignored; a retired file counts; items | return the first gap |
| 9 | R | `kind_of` of an `_outside` path is `None` | drop `_outside` |
| 10 | V | `SAMPLES` has every kind and validates; a PNG; a space and `é` | type a shipped key wrongly |
| 11 | V | flush commits the samples | decode `raw` kinds |
| 12 | V | `dependencies.toml`: 16,000 passes, 16,001 fails | drop the cell |
| 13 | V | TOML and JSON: sound text passes, broken fails | skip the parse |
| 14 | V | flat frontmatter: 200 passes, 201 fails; a body line of 201 passes; nested map; block list; a code-written kind exempt | compare with `>=` |
| 15 | V | dangling subsystem, capability, screen: present none, absent one each | skip the item branch |
| 16 | V | deferred items 0, 40: none; 41: one warning, exit 0; 50, 51 reviews; 40 and 40 in two scopes: none | count across directories |
| 17 | V | an item once: none; twice: both files and the next id | skip `tree_problems` |
| 18 | V | an optional value list: absent, null pass with `""` listed, fail without | drop the branch |
| 19 | W | the cache: equal keys cached and not; re-read when size or `mtime_ns` differs, `mtime_ns` is within 2 s of `written_ns`, the registry differs; 5.1 rows 2, 3; 5.3 | trust size alone |
| 20 | W | 1.4; the paths of `list` | hide the unreadable row |
| 21 | W | a story with none: `draft`; a later wave: `ready`; admissible: `in-progress`; in `locks`: `done`; `dropped` and in `locks`: `dropped`; `cycle: ../x`: written; `implemented` only by a done story | test `waves` first |
| 22 | W | epic: no story, one done, done and draft, done and dropped; adr accepted (`locks`), superseded; `approved` falls when a spec file changes; a corrupt closure | a bare `all()` |
| 23 | W | 1.4: a story worktree; `--help` | drop a `COMMANDS` tuple |
| 24 | W | `refs`, its paths: key, list item, criterion, alias, item; a title is no link; unsafe ids | match substrings |
| 25 | W | 1.4: walled files; classes from `walls.toml` | ignore the flag |
| 26 | W | no contract: `[]`; no story, or in `contracts` with no criterion, or a dropped story only: uncovered; a criterion: covered; retired: not listed; an unreadable story: exit 1 | read `contracts` |
| 27 | N | a full group: `BC-2.03.999` exists, exit 2 | wrap to 1000 |
| 28 | N | 1.4; the paths of `new`; each file passes `validate` | skip `check_text` |
| 29 | N | usage refused; the remedy named then works | drop the key message |
| 30 | N | no skeleton: the 8 kinds; `deferred-item`, the message naming `vsdd defer add`; `new nope` | allow `idea` |
| 31 | N | unlocked (`locks`): stamped; locked: exit 2, brief stamped; the three classes' globs start `.factory/specs/` | drop the branch |
| 32 | N | 5.4.1, 300 seeded inputs | allow `.` in a segment |
| 33 | N | an existing brief: bytes equal; exit 1 | use `os.replace` |
| 34 | N | a child holds the lock: exit 2; then stamped | ignore `StoreBusy` |
| 35 | N | a raise after 3, after 4, then a run; a file planted at the minted path: the next number | drop the retry |
| 36 | N | titles with `: `, `#`, quotes, `é` read back or are refused | write values bare |
| 37 | N | unmounted: exit 2 | `needs="initialised"` |
| 38 | T | D11; the 25 skeletons | delete a skeleton key |
| 39 | X | not run here; its cases are `RS`, section 3 | read the story's own cycle only |
| 40 | R | built behaviour held: a text artifact that is no UTF-8 is `unreadable`; each `_unknown` case of `U/test_artifacts.py` | decode with `errors="replace"` |

## 8. Order of work, and what the builder returns

Nothing must land first. Steps: the cells and `A` (#1 to #9, #40); `SAMPLES` and the checks (#10 to
#18); the skeletons (#38); `K` and the views (#19 to #26); `stamp` and `new` (#27 to #37); #39; the
spec files. While working, run `U/test_catalogue_*.py`, `test_artifacts.py`, `test_policy.py`,
`test_state_commits.py`; the whole suite and `tools/check.py` once before reporting. Not to be
touched: the fence, `walls.toml`, `classes.toml`, any existing line of the pinned rows.

Return the seven items of the template's section 8, and by name the five findings.
