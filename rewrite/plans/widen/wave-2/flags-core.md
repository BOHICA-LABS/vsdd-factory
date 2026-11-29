# Wave 2 plan: `flags-core` (package F1, in part)

Brief: `rewrite/spec/packages/F1.md`. Spec (`SP` = `rewrite/spec`): `SP/artifacts/flag.md`,
`SP/config/flags.md`, `SP/tables/flag-config-keys.toml`; the header of `SP/tables/flag-checks.toml`.
Base: trunk `f8db295b` with seam 1 (`49c010cb`). Planned against that code and against promises, not
code, of two units in flight: `../wave-1/catalogue.md` 3.1, 3.2, D6, D7, D10, D11 (the cells `template`
and `lock`; a value list holding `""` is optional; `Kind.id_of`; "`expected_rel` has one place for
`stem`"; `K.entries`, `K.STATUS_ROWS`, `K.stamp`, `skeleton_problems`) and `../wave-1/records-locks.md`
3.1 (`artifact_locked`, `story_done`). `RS` = `RESOLUTIONS-state.md`; `config-set` and `artifacts-rule` stand below this unit.
Paths as in `../ORDER.md`; `A`, `K` = `S/{artifacts,catalogue}.py`; `F` = `V/flags`; `ST`,
`RC`, `SC` = `F/{settings,records,scanner}.py`.

## 1. Scope

**1.1 Built.** The loader of `[flags]`, `[flags.approved]` and a `[[repo]]` entry's `flags`, with the
three states and `require` (default `high-risk`); the kind `flag` with the `stem` cell, the lock
`removed`, its skeleton and `[reveals]` entry; the four story keys; the widened `[toolchain]` and
`[deferred-item]` rows; a record's computed state; a key's two encodings; the pattern scanner.

**1.2 Already there.** Nothing of F1: at the base `config.loads` refuses `[flags]`, a record's path is
`_unknown`, and the story row's 19 keys are pinned in `U/test_policy.py`.

**1.3 Left out.**

| Item | Taken by | Meanwhile |
|---|---|---|
| F-FILL, the status and briefing lines, F-CHOICE | `flags-plan` (3) | Nothing writes `[flags.approved]`; a hand-written one loads by the same rules (S3) |
| The computed `on` | `flags-jobs` (4), its first reader | `RC.state` answers `planned`, `live`, `removed`; FC-2 |
| Scanning a commit that is not checked out | `flags-plan` (3): a keyword `rev` on `SC.scan` | `scan` reads the working tree and says so |
| Writing `deferred/flag-<stem>.md` | `flags-lifecycle` (5) | The row takes the name (G4) |
**1.4 Ordinary use.** Each row runs `bin/vsdd -C <root>` in a project of `U/flags_project.py`.

| Must work (`SP/config/flags.md`, `SP/artifacts/flag.md`) | # |
|---|---|
| No `[flags]`: `config --json` has `flags.state` `off`, `values.require` `high-risk` | S1 |
| `enabled = true`: `requested`; with `[flags.approved]` naming `decision`: `on`; `require = "all"`; a person's `read_patterns` line wins | S2, S6 |
| `validate`: a record with a tidy key; one with the key `Legacy/Flag X%é` at its stem; a story with the four keys; a `toolchain.toml` of 12,000 bytes | R3, G3, G6 |
| `list flag`: both records by key, with the computed state; `new flag checkout-v2 title=x type=boolean origin=new lifetime=temporary` stamps one; the flush commits records and story | R3, G7 |

| Must be refused | # |
|---|---|
| `require = "sometimes"`; an unknown key; `require` in `[flags.approved]`; `decision` in `[flags]`; a pattern that does not compile; a read pattern with no group `key`: `config` exits 2 naming the key | S3 to S5 |
| A record at a path that is not its stem; `status: live`; `default: false` unquoted; over 2,000 bytes; a story with `flag_change: on`; a toolchain file of 12,001 bytes: `validate` exits 1 | R4, R7, G3, G6 |
| `new flag "A B"`: exit 2, nothing written | G7 |

No corpus: no shell text is read.

## 2. Files

**New.** `F/__init__.py`, `ST`, `RC`, `SC`; `P/templates/flag.md`; `U/flags_project.py`;
`U/test_flags_core_{settings,registry,records,scanner}.py`; the cross tests X1 and X2 of section 4.
`../ORDER.md` names `SC` and the skeleton; the rest is asked for in the return.

**Extended** (each a hunk for `paths.txt`; nothing else in the file is touched).
- `V/policy/artifacts.toml`: the rows of 3.1 after `[change-request]`; four keys at the end of
  `[story.frontmatter]`; `[toolchain]`: `max_bytes = 12000`, its description names `[flags]`;
  `[deferred-item].writer` gains "; vsdd checkpoint, `flag-<stem>.md` for each live temporary flag";
  the header's column list gains `stem` and the lock value `removed`.
- `V/policy/walls.toml`: `"list flag" = ["stories"]` in `[reveals]`.
- `V/policy/classes.toml`, a clause on three `writer` cells: `[config]` (the survey keeps
  `[flags.approved]` and no key of `[flags]`), `[stories]` (the survey, for inherited flag records),
  `[deferred]` (vsdd checkpoint).
- `A`: 3.2. `S/decisions.py` (D8): the row `"flag"` in `FROZEN_KINDS`; a branch first in
  `artifact_locked`. `K`: three rows appended to `STATUS_ROWS` (D7); one branch in `stamp` where
  the id and path are made (D12), not in its lock rule (`artifacts-rule`'s hunk).
  `S/gitrun.py`: one function, `git_bytes(cwd, *args, timeout=60) -> bytes`, with `git`'s
  environment and errors and the output undecoded (D11).
- `V/config.py`, a named hunk, not additive rows (D1): `_FREEFORM_SECTIONS +=
  ("flags",)` under the tuple; `_take_repo_flags(raw) -> list` (takes each `[[repo]]` entry's
  `flags` out, with its `name`); `_flags(raw, repo_tables, data) -> dict` (calls `ST.parse`,
  imported inside); in `loads`, the first before the section loop and `data["flags"] =
  _flags(...)` after it, above `config-set`'s `_check_placeholders(data)`.
- `U/test_policy.py`: `test_nineteen_frontmatter_keys_every_one_typed` counts 23 (`importer`
  makes it 24); `test_story_frontmatter_types_and_optional_keys_are_pinned` gains the three
  `str?` keys and `flag_change`.
- `U/test_catalogue_*.py`: where a test enumerates kinds (`SAMPLES`, a count of id rows or skeletons,
  "every id row has a `mint`") `flag` is added; each edit is returned by name.

**Generated.** None. **Not touched:** `C/dispatch.py`, `P/schemas/`, `U/test_config_keys.py`
(`config-set`); `R/`, `H/`; `S/cmd_path.py` and the fence; `U/_repo.py`.

**Spec files** (F1's three). `SP/artifacts/flag.md`: the row block becomes a pointer at the shipped
row; the `stem` sentence becomes D5's; "is not yet a row" and "Package F1 adds…" go.
`SP/config/flags.md`: under "Patterns" a sentence each for D9, D11 (a renamed file's unchanged lines
are not added) and D4's `key` rule; D3's last clause; D2's order. `SP/tables/flag-config-keys.toml`:
the header names `vsdd.flags.settings.KEYS` as the loader's list; `kill_switch_seconds` "at least
0"; the row `flags.repo.<name>` names its eight keys. Other packages' files: FC-3.

**Test support.** `U/flags_project.py` over `U/_repo.py::make_project`: the text of a record and of a
story as strings, `deliver(root, story)` (`U/state_fixtures.open_cycle`, then `cycles.closure_update`
setting `delivery.merged_sha`), `vsdd(root, *args)` (the launcher as a child). No fixture file.

## 3. Interfaces this unit provides

**3.1 Registry rows.** `[flag]` and `[flag.frontmatter]` as `SP/artifacts/flag.md` gives them, with
`stem = "percent"`. Story keys: `flag`, `flag_exempt`, `flag_irreversible`, each `"str?"`;
`flag_change = ["enable", "remove", "withdraw", ""]`. The skeleton follows `catalogue` D11.

**3.2 `A`** (additions). `Kind.stem: str`; `STEMS = {"percent": percent_stem}`; an unknown `stem` cell
is a `RegistryError` naming the row.
- `percent_stem(key: str) -> str` (D5); `key_of_stem(stem: str) -> str | None`, its inverse, `None`
  for any other text. Neither raises.
- `Kind.expected_rel(ident)`: a stem kind's file name is `STEMS[stem](ident) + ext`; `None` when that
  name is over 255 bytes. `Kind.id_of(rel)`: `key_of_stem` of the file stem.
- `path_for(ident)` skips a stem kind, whose id cell matches any text; `load_artifact(root, rel)`
  takes such a kind's `id` from `id_of`. Changed promises: none; `path_for`'s callers at the base
  (`A.load_artifact`, `S/cmd_path.py:17`, `S/story_unit.py:429`) answer as before (R6).

**3.3 `ST`.** `Key(name, kind, set_by, override, default, choices=(), repo=False)`;
`KEYS: tuple[Key, ...]`, the 22 rows of `SP/tables/flag-config-keys.toml`; `REQUIRE = ("marked",
"high-risk", "existing", "all")`; `PERSON_KEYS: frozenset[str]` (`require` and every `override` key but
`repo`); `REPO_KEYS` (the eight `RS` P8 names). `samples() -> dict[str, object]`: for `PAR`
(`RS` P8), a value the loader takes for each schema path of the three tables, dotted.
- `check(table, role, where) -> dict`, `role` `"person"` or `"approved"`: the table as written, once
  valid. `parse(table, repo_tables, repos, where="[flags]") -> dict`: the value of
  `cfg.data["flags"]`. Both raise `config.ConfigError` and nothing else.
- `state(config) -> str`; `value(config, key, repo="") -> object`; `overrides(config) -> list[str]`;
  `compiled(config, key, repo="") -> tuple[re.Pattern, ...]`; `pattern_problem(key, text) -> str |
  None`, the one test the loader and F-CHOICE apply to a pattern.
- `requires_flag(require, *, kind, criticality, product_exists) -> bool`: the table of
  `SP/config/flags.md`; `ValueError` for a `require` outside `REQUIRE`.

`config.loads`, by path; `data["flags"]` always has exactly these six keys, all plain JSON values:

| Path | Result |
|---|---|
| No `[flags]` | `state: "off"`; `person`, `approved`, `repo`: `{}`; `overrides: []`; `values`: every key of `KEYS` but `repo` at its default (`enabled`: `None`; `require`: `"high-risk"`) |
| Valid tables | `person`, `approved` and `repo` (from `[[repo]]`) as written; `values` by D2; `state` by D3; `overrides` sorted: each key of `person` but `require`, and `repo.<name>.<key>` |
| A row of 5.1 | `ConfigError` naming `<table>.<key>`; `vsdd config` exits 2 |

Messages with a remedy (S3, S5 apply each, then load): "`[flags].<k>` is the survey's, in
`[flags.approved]`; remove the line"; "`require` is a person's key; write it in `[flags]`";
"`<table>.<k>[<i>]` has no named group `key`; write `(?P<key>...)`".

**3.4 `RC`.** `TIDY_RE` (`^[a-z0-9][a-z0-9._-]*$`); `rel_of(key) -> str | None`; `encoded_form(key) ->
str` (the header of `SP/tables/flag-checks.toml`); `behind(frontmatter) -> bool` and
`removes(frontmatter) -> bool`, of a story; `removed(project, key) -> bool`; `state(project,
frontmatter) -> str`, of a record: `planned`, `live` or `removed`; `frozen(project, rel) -> bool`.
The last three raise `StoreCorrupt` (5.1) and nothing else; the others never raise.

**3.5 `SC`.** `FILE_SECONDS = 5.0`, `START_SECONDS = 30.0`. `Match(path, pattern, start, end, line,
groups, added)`: `pattern` an index in `patterns`; `start`, `end` character offsets; `line` that of
`start`, from 1; `groups` each named group, `""` if unmatched; `added: bool`.
`Scan(matches, stopped, unreadable, failed)`, with the property `measured`.
- `scan(tree, files, patterns, *, added=None, limit=FILE_SECONDS) -> Scan`: `files` relative to `tree`;
  `added` the map of `added_lines`. Never raises; `_result` alone builds every answer; matches come by
  file, then `start`, then pattern.
- `added_lines(tree, base, head, files=None) -> dict[str, frozenset[int]]`: per file of `head`, the
  lines it adds to `base`, from 1. Raises `gitrun.GitError`, also for output outside D11's grammar.

| Path | `measured` | `matches` | `stopped` | `unreadable` | `failed` |
|---|---|---|---|---|---|
| Every file scanned; no file; no pattern | True | found, or `()` | `()` | `()` | `""` |
| A file's scan passed `limit` | False | of the other files | that file | `()` | `""` |
| A file is absent, a directory or cannot be read | False | of the other files | `()` | that file | `""` |
| A pattern does not compile; the worker cannot start, ends early, answers out of turn or is not ready in `START_SECONDS` | False | `()` | `()` | `()` | the reason |

## 4. Interfaces this unit needs

**At the base** (opened): `V/config.py` (`loads`, `_FREEFORM_SECTIONS`, `_apply_repo`); `A`
(`Kind.expected_rel`, `_check_identity`, `path_for`, `load_artifact`); `S/gitrun.py::git`;
`S/store.py::StoreCorrupt`; `S/cycles.py::closure_update`; `C/dispatch.py::decode_text`;
`S/cmd_config.py` (it prints `config.data`, so `data["flags"]` holds no compiled pattern);
`G/job_worker.py` (how a child is started).

**Seams.**
- `catalogue` and `records-locks` are in the base at the cut (the promises at the top): R3, R9 and G7
  go through their real code.
- `config-set` (`RS` P8): `config.schema.json` has `flags` with the person's keys and
  `flags.approved`, and a `[[repo]]` item takes `flags`; the parity helper `PAR`. Offered:
  `ST.KEYS`, `ST.PERSON_KEYS`, `ST.samples()`. X1, `X/test_config_set__flags_core.py`: `RS` 3.
- `artifacts-rule` (`RS` P9): the rule judges a write by the row of `V/policy/artifacts.toml`
  and by `decisions.artifact_locked`, and places a kind with a `stem` cell by `Kind.id_of`,
  never by `safe_segment`. X2, `X/test_artifacts_rule__flags_core.py`: `RS` 3.
- Offered to the later flag units: 3.3 to 3.5.

**One home.** Used, not retyped: the `id` cell of `[adr]`; the story kinds and criticalities of the
policy rows (S7 ties `requires_flag`'s two tuples to them); `decisions.story_done`; `K.entries`;
`gatelib.tracked_of_class` (the callers'); `decode_text`. New shared names: `gitrun.git_bytes` and
every name of 3.2 to 3.5, at the home given there.

**Facts about tools** (run under `mktemp -d`; Python 3.11.7, git 2.50.1, macOS).
- `re.compile` raised `re.error` for `(`, `RecursionError` for 2,000 nested groups, `OverflowError`
  for `a{99999999999}`.
- `(a+)+$` on 40 `a` and a `b`, in a child: no answer in 1.00 s; after `kill()`, `wait()` gave `-9`.
  The same search after `signal.alarm(1)` ended with `-14` after 1.03 s.
- `Path.exists()` on a name of 303 bytes raised `OSError` 63. Writing `Foo.md` beside `foo.md` on the
  default macOS volume left one file, listed as `foo.md`, holding the second text.
- `git diff --name-status -z -M --diff-filter=AMR <base> <head>` printed, NUL for `|`:
  `M|keep.txt|R075|old name.txt|new é.txt|`. `git diff --no-color --no-ext-diff -M --text -U0 <base>
  <head> -- <path>` printed `@@ -2 +2 @@ l1`, `@@ -5,0 +6,2 @@ l5` and, for a deletion,
  `@@ -2 +1,0 @@ l1`; with both paths of a rename only its changed lines, with the new one alone
  `@@ -0,0 +1,9 @@`; under `--text` a binary file has hunks; the header quotes a name
  (`"b/new \303\251.txt"`); an unknown commit exits 128. Captured as text, a patch holding the byte
  `\xff` raised `UnicodeDecodeError`; as bytes it gave `b'@@ -1,0 +2 @@ a'`.

## 5. Design decisions

- **D1.** `[flags]` is parsed by `ST`, not by rows of `SPECS`: two tables and an unset `enabled` do
  not fit a leaf table.
- **D2. One value for a key:** `[flags]` where a person wrote it (it takes `PERSON_KEYS`), else
  `[flags.approved]` (every key but `require`), else the default. With `repo`, for a key of
  `REPO_KEYS`: that `[[repo]]` entry's `flags`, then `approved.repo.<name>`, then the project's value.
- **D3. States.** `enabled` (by D2) not true: `off`. True and `approved.decision` not empty: `on`.
  True otherwise: `requested`, also for an approved `enabled` with no decision.
- **D4. Beyond the type the loader checks:** every pattern compiles; a read, test or definition pattern
  has the group `key`; an environment name matches `^[A-Za-z_][A-Za-z0-9_]*$`; `decision` matches the
  adr id cell; `kill_switch_seconds` is at least 0; `contracts` holds only its four names. "Required
  when enabled" stays a check's "cannot measure".
- **D5. The stem** is the key with every character outside `a-z0-9._-` written as `%XX` for each byte
  of its UTF-8 form, upper-case hex. `SP/artifacts/flag.md` says "`/`, `%` and whitespace"; where case
  is folded that gives two keys one file (the fact above), against "a key is never reused". A tidy
  key is still its own stem. The row's sentence and D31-6's text change.
- **D6.** A key whose file name passes 255 bytes has no path: `id_mismatch`; `rel_of` gives `None`.
- **D7. Record state**, from "Computed, not written": `removed` when a delivered story has `flag`
  equal to the key and `removes()`; else `live` when `origin` is `inherited` or the story in `story` is
  delivered; else `planned`. `STATUS_ROWS` gains the three, so `list flag` shows them: a row is
  `(kinds, name, predicate)`, `predicate(root, entry, ctx)`, `ctx` a `catalogue.Context`.
- **D8. The lock** reaches the rule, `validate` and `new` through `artifact_locked`, the one home of
  "individually frozen". First there, before its `safe_segment` rule answers `False`: a path of
  kind `flag` answers `RC.frozen(project, rel)`, imported inside. `FROZEN_KINDS["flag"]`,
  `(project, stem) -> RC.removed(project, A.key_of_stem(stem))`, keeps `records-locks`' tie of
  that table to the `lock` cells.
- **D9. A match** is one of `re.finditer` over the file's text, no flag added, at least one character
  long. The text is the bytes decoded as UTF-8 with `surrogateescape`. A match is added when a line
  from that of `start` to that of `end - 1` is in the file's set; a newline belongs to the line it ends.
- **D10. One child for a call.** It reads the patterns and the file list from standard input, prints
  `{"ready": true}` once they compile, then one JSON line a file, in order. A file's clock runs from
  the answer before it; the files after a stopped one go to a new child. The child arms
  `signal.alarm` per file, so an orphan ends.
- **D11. `added_lines`** takes names and statuses from the first git command of section 4 and each
  file's hunks from the second (for a rename, with both paths), as bytes, reading only lines that
  match `^@@ -\d+(,\d+)? \+(\d+)(,(\d+))? @@`; an absent count is 1.
- **D12.** `stamp`, for a stem kind: `<name>` is the id, held to `RC.TIDY_RE`, and the path is
  `expected_rel(name)`.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | # |
|---|---|---|
| A table that is no table; an unknown key; a wrong type; a value outside its list; a key in the wrong table; a repository table for an undeclared name or with a key outside `REPO_KEYS` | `ConfigError` naming the key; exit 2; never `off` | S3, S4, S8 |
| A pattern: the three exceptions above (one handler, those three classes); no group `key` | `ConfigError` naming key and index | S5 |
| A key with a space, `é`, `*`, `/`, `%`, `..` or a NUL | Placed at its stem; validates; committed | R1 to R3 |
| A key over the name limit; a stem that is not canonical (`a b`, `x%2f`, `%61`); a record in a subdirectory; `foo.md` holding `Foo` | `id_mismatch`, exit 1; no `OSError` | R4, R5 |
| `removed`, `state`, `frozen`: a story file that cannot be read; a closure that does not parse | `StoreCorrupt` naming the file; never `False` | R10 |
| `scan`: 3.5's rows; a file name with a space, `é` or a newline; bytes that are not UTF-8 | As 3.5; scanned | C1, C2, C4, C5 |
| `added_lines`: an unknown commit; no repository; a hunk line outside D11 | `GitError` | C6 |

**5.2 Kill points and shared state.** The unit writes no file, ref or record. `scan` is one loop over:

| State (bound) | The awaited line | The bound passes | End of output, any other line |
|---|---|---|---|
| starting (`START_SECONDS`) | `ready`: scanning the first file | kill; `failed` | kill; `failed` |
| scanning `f` (`limit`) | `f`'s answer: record; the next file, or done | kill; `f` stopped; a new child for the files after `f` | kill; `failed` |

Each new child has fewer files, so the loop ends. A killed `scan` leaves a child its alarm ends (C5).

**5.3 Destructive actions.** One: the kill of the scanner's child, through the `Popen` object this call
made; no process id is read from anywhere. C4 keeps a second process of the test alive across it.

**5.4 Text the unit reads but does not control.** All closed.
1. A flag key decides a path: a grant. Grammar: the id cell, then D5 and D6; all else has no path.
   Second checker (R2): the stem from D5's sentence; 500 seeded keys; both agree, the key comes back,
   no two keys share a stem even with case folded, the path is one segment of kind `flag`.
2. Patterns: Python `re` as compiled; what does not compile is an error, what does not finish is
   `stopped`.
3. Product files: any bytes (D9). git's output: D11. `factory.toml`: the closed table of 3.3.

## 6. Findings

- **D31-1** (`fixed`). (1) The row, its frontmatter, the stem cell and its check, the lock, the
  skeleton: G1, G5, R1 to R5, R9. (2) Four story keys: G2, G6. (3) `[toolchain]` names `[flags]`, cap
  12,000: G3. (4) The `[deferred-item]` writer: G4. (5) The pins: G2. (6) `SP/artifacts/flag.md` to a
  pointer: section 2.
- **D31R-F-15** (`fixed`). (1) Stem and path check: R1 to R5. (2) The lock on a delivered `remove` or
  `withdraw`: R8, R9. (3) The fourth story key, the two reasons: G1, G2. (4) The writer, the name
  `flag-<stem>.md`: G4. (5) The cap: G3. (6) `state-layout.md` writes `<stem>`: there, line 65.
- **D31-2** (`fixed`). (1) The `[reveals]` entry: G1. (2) Three writer texts: G4. (3) No class, wall
  row or grant added: the other pins of `U/test_policy.py` hold.
- **D31-3** (`left-for-builder`). (1) Both tables: types, defaults, `require`, compiled patterns,
  `repo.flags`, `set_by`: S1, S3, S4, S8. (2) Which table takes which key; a person's value wins: S3,
  S6. (3) The states: S2. (4) Accept and reject cases: S3 to S5. (5) Never off on an invalid value:
  S5. (6) Four keys valid when empty: S4. "Built here: the loader, the states, the cases; remainder
  for S1 (`config-set`): `[flags]` in `config.schema.json`, and FC-3."
- **D31-6** (`left-for-builder`). "Built here: the scheme (3.2, `RC.rel_of`, `TIDY_RE`); remainder for
  S1: the row of `SP/tables/identifiers.toml`, in FC-3."

Written by this unit. **FC-1** (H1; `hook-core` takes it): `[flags]` joins the fingerprinted
sections. **FC-6** (F5, `flags-plan`): `config.leaf` answers for a `flags` key of
`PERSON_KEYS` (`RS` 6). **FC-2** (S3,
close-out): `on` needs a home for "the cycle that delivered a story has closed". **FC-3** (S1, C2, S6;
the wave's spec pass): an identifiers row "Flag key: any key existing code reads,
`^[a-z0-9][a-z0-9._-]*$` for a new flag; the stem is D5's; never reused; the encoded form is
`table:flag-checks`'"; in `topics/project-configuration.md` "the loader rejects it…" becomes "the
loader reads it"; the "built when the build
widens" sentences of `artifacts/{story,toolchain,deferred-item}.md`. **FC-4** (H4): where case is
folded, a write to a name that differs only in case from an existing artifact lands in that file;
`validate` refuses it after. **FC-5** (G2): `diffpatch.write_patch` reads the diff as text, so a story
adding a file that is not UTF-8 raises `UnicodeDecodeError` (the fact above); `git_bytes` mends it.

## 7. Tests

`S`, `G`, `R`, `C` are `U/test_flags_core_{settings,registry,records,scanner}.py`; a test is
`test_<id>_` and words of its row. A refusal test first runs the same input accepted.

| # | Proves | Break |
|---|---|---|
| S1 | 3.3's path table: one key set on every path; exit codes; the default `high-risk` | leave `overrides` out with no `[flags]` |
| S2 | D3 by hand from "The three states", as person's `enabled`, approved `enabled`, `decision`: -, -, - `off`; F `off`; T, -, -; T, F, -; -, T, - `requested`; -, T, ADR `on`; -, F, ADR `off`; T, F, ADR `on`; F, T, ADR `off` | read `approved` first |
| S3 | each of the 22 keys in its table or tables, refused in the other; each remedy | take any key in both |
| S4 | one accept and one reject a kind; `require` its four and a fifth; seconds 0 and -1; D31-3 (6): `on` with the four empty | skip the choices |
| S5 | the three exceptions; the group `key` asked of three lists, not of two; `config` exits 2 | drop a bad pattern |
| S6 | D2: the three levels, and the repository's three; `overrides`; `compiled` | approved wins |
| S7 | `requires_flag` by hand from the table: `marked` never; `high-risk`: feature critical with a product T, high T, medium F, critical with none F, fix critical F; `existing`: feature low T, with none F; `all`: feature low with none T, docs F; the policy tie | ignore `product_exists` |
| S8 | repository tables: a hub passes; an undeclared name and a ninth key are refused | skip the name |
| G1 | the cells of `[flag]`, member for member; the `[reveals]` entry; `list flag` exits 0 | drop `repo`; drop the entry |
| G2 | `U/test_policy.py`: 23 keys, the optional set, `flag_change` | make `flag` required |
| G3 | toolchain 12,000 passes, 12,001 fails; `[caps] toolchain` 24,000 loads, 24,001 not | leave 4000 |
| G4 | the four writer texts; `deferred/flag-checkout.v2.md` validates | drop "checkpoint" |
| G5 | `skeleton_problems()` is empty | drop a key of the skeleton |
| G6 | a story with the keys validates and commits; `flag_change: on` refused | drop `withdraw` |
| G7 | 1.4's `new` rows; the stamped file validates | skip `TIDY_RE` |
| R1 | D5 by hand: `checkout-v2` itself; `a/b` `a%2Fb`; `100%` `100%25`; `a b` `a%20b`; `Foo` `%46oo`; `é` `%C3%A9`; `..` itself; NUL `%00`; 252 `a` placed (255 bytes with `.md`), 253 not | leave upper case |
| R2 | 5.4.1 | leave `%` as it is |
| R3 | 1.4: both records validate, list by key with a state, and commit | `id_of` gives the raw stem |
| R4 | 5.1 row 4, each beside the accepted record | compare decoded ids |
| R5 | D6; `foo.md` holding `Foo`; no `OSError` | drop the length guard |
| R6 | `path_for("nope")` is `None`; `load_artifact` by path gives the key | drop the skip |
| R7 | the row's refusals of 1.4 | leave `status` untyped |
| R8 | D7 by hand: owner not delivered `planned`; delivered `live`; inherited `live`; a delivered `remove` or `withdraw` `removed`; a `remove` not delivered `live`; a delivered `enable`, a delivered story behind the flag `live`. `behind`: `flag` alone T, with `flag_change` F | count a story not delivered |
| R9 | `artifact_locked` false, then true once the removing story is delivered, also for the key `a/b` | drop the branch |
| R10 | 5.1 row 5 | skip what cannot be read |
| R11 | `encoded_form` by hand: `Checkout-V2` `checkout_v2`; `a..b__c` `a_b_c`; `_x_` `x`; `a/b c` `a_b_c`; `é` empty | keep a leading `_` |
| C1 | 3.5's path table (absent, a directory, mode 000 when not root); never raises | keep matches when `failed` |
| C2 | groups (`key` empty where not a literal, `default`), a match over three lines, `line`, order, no empty match of `x*`, `^` only at the start, `sp ace é.py`, CRLF, a Latin-1 file | add `re.MULTILINE` |
| C3 | D9 by hand, line 4 of 6 added: a match on 3 F; on 4 T; from 3 to 5 T; ending with the newline of 3 F; starting at the first character of 4 T; no map F; a new file T | test the line of `start` only |
| C4 | `(a+)+$` with `limit` 0.5: that file stopped, the next scanned, back within 20 s, the child gone, the test's other process alive | never kill |
| C5 | an absent interpreter; a worker that exits at once; one that prints another line; alone on a runaway file the worker ends by its alarm | `measured` true at end of output |
| C6 | `added_lines`: changed, new, deletion only, renamed and changed, a file holding `\xff`, `sp ace é.txt`, no final newline; `files=`; an unknown commit and no repository raise | read the `+++` name; decode the patch |
| X1, X2 | section 4; written, not run here | - |

Environment as the template's; C4's bound is 20 s.

## 8. Order of work, and what the builder returns

Before the start: `catalogue`, `records-locks`, `config-set` and `artifacts-rule` on the stack,
and this plan corrected for them. Steps: (1) `A`, the policy rows, the skeleton, the pins (G1 to
G6, R1 to R7); (2) `RC`, the hunk in `S/decisions.py`, the hunks in `K` (R8 to R11, G7); (3) `ST`
and the hunk in `V/config.py` (S1 to S8); (4) `SC` and `git_bytes` (C1 to C6); (5) X1, X2; (6)
the spec files. While working, from `next/`:
`uv run --no-sync python -B -m pytest -q -p no:cacheprovider
tests/unit/test_{flags_core_*,policy,config*,artifacts,catalogue_*}.py`; the whole suite and
`tools/check.py` once before reporting. Not to be touched: the fence; any existing line of a file
section 2 extends, but the cells it names.

Return the seven items of the template's section 8; FC-1 to FC-6 by name; each edit of a
`U/test_catalogue_*.py` test.

**Amended on 2026-11-29** (the orchestrating session, from the builder's ticket WB-flags-core-3): in 5.1, row 4,
a flag record in a subdirectory (`.factory/stories/flags/deep/foo.md`) matches no kind's glob, so the
registry's policy for an unknown path answers `unknown_artifact_path`, exit 1. That is the built behaviour and
it stands; the row's code cell `id_mismatch` is superseded.

