# Wave 2 plan: `config-set` (package S1, in part)

Brief: `rewrite/spec/packages/S1.md`. Spec (`SP` = `rewrite/spec`):
`commands/config-set.md`, `schemas/config.schema.json`, `tables/{config-keys,limits,flag-config-keys,
team-config-keys}.toml`, `topics/{project-configuration,rule-tuning}.md`, `config/{flags,team}.md`.
Base: trunk `f8db295b` with seam 1 (`49c010cb`). Builds on `rewrite/plans/step-3/state-core.md`.
Promises planned against: `../wave-1/{catalogue,gate-guard,cycles}.md`; inside the wave, `RS` =
`RESOLUTIONS-state.md`, section 2. One exception to the base:
`INT0` and the two `spikes` rows are read from the uncommitted checkout (`step-6/first-run.md`).
Paths as in `../ORDER.md`; `CE` = `V/config_edit.py`, `CS` = `S/cmd_config_set.py`, `SCH` =
`P/schemas/config.schema.json`, `PAR` = `U/config_schema_parity.py`, `FT` =
`<root>/.factory/factory.toml`.

## 1. Scope

**1.1 Built.** `vsdd config set <key> <value>`: a person changes one scalar key of `FT`; the file is
written only when the new text parses to the old content with that one key changed, and loads. The
schema `SCH` with every section of the design, `[team]` and `[flags]` included, held to the loader
both ways by a test. In the loader: the keys of `P3COV-04` and `P3OPS-11`, `attribution` as the
design types it. In the spec: one key list.

**1.2 Already there** (read at the base). `V/config.py`, the loader with `SPECS`; `S/cmd_config.py`
(`config --json`); `C/dispatch.py` (the longest words win); `S/detection.py::render_config`, which
writes every `SPECS` key. No configuration schema ships.

**1.3 Left out, and to whom.**

| What | Whose | Meanwhile |
|---|---|---|
| Loader rows of `[team]`, `[flags]`, `flags` under `[[repo]]`; `config set flags.<key>` | `team-core`, `flags-core` (`RS` P7, P8); `flags-plan` (3) | The loader refuses the section (T9); exit 2 (T19) |
| The checks that read the new keys | `wave-checks`, `baseline`; later waves | The keys load and print |
| `[coverage]`, `[perf]` in the fingerprint; `attribution`'s values | `hook-core`; `rules-bash` (3) | CS-F2, CS-F3 |
| A table or a list of tables set by command | Nobody: one key | Exit 2, "edit `FT` in an editor" (T19) |

**1.4 Ordinary use.** Rows 1 to 7 (`SP/commands/config-set.md`) run `bin/vsdd -C <root> config set
...` with a pseudo-terminal as standard input and no `VSDD_CALLER`, in a root named `pro jé`.

| # | Row (source) | Test |
|---|---|---|
| 1 | `limits.gate_minutes 90` on the file `init` wrote, a comment after the value | T16 |
| 2 | `commands.test "pytest -q"`; `delivery.mode local`; `evidence.wave_demo true`; `holdout.mean_min 0.9`; `paths.tests '["tests/**", "spec/**"]'` | T16 |
| 3 | `hooks.rules.tests-first.strength advise`; `hooks.rules.auto-allow.scope core` (`SP/topics/rule-tuning.md`) | T16 |
| 4 | `caps.story 20000`; `commands.env.SCCACHE_DIR /c` | T16 |
| 5 | A key or a table the file lacks; a value on three lines | T12, T16 |
| 6 | The same value again: `unchanged`, equal bytes. `--json`: one line | T17 |
| 7 | A file invalid in the key being set is repaired | T19 |
| 8 | `vsdd -C <root> config --json`, no terminal, as 12 files of `P/methods/` run it | T22 |
| 9 | Refused: `VSDD_CALLER` set, or no terminal (`V/policy/classes.toml`) | T18 |
| 10 | Blocked through the Bash tool for every caller; `config --json` passes | X1 |
| 11 | Refused: a locked rule's strength; an unknown rule; a bad value; a key that is no scalar key | T19 |

The unit reads no shell text.

## 2. Files

**New.** `CE` (3.3). `CS` (imports inside `_run` only: the dispatcher imports every `cmd_config*.py`
for `config --json`). `SCH`. `PAR` (3.5). `U/test_config_set_{cmd,edit,schema}.py`.
`U/fixtures/schemas/config/`: `valid_init.json`, `valid_every-section.json`, and four invalid ones
with sidecars: `unknown-key`, `wrong-type`, `no-schema`, `attribution-under-another-rule`
(`$.hooks.rules.tests-first.attribution`). `X/test_gate_guard__config_set.py`.

**Extended.** `V/config.py`, additions only, but one row:
- rows: `_COMMAND_KEYS` gains at its end `fidelity`, `fuzz`, `coverage`, `integration`,
  `lint_report`, `format_report`, `scan_report`; `SPECS["limits"]` gains `fuzz_seconds=(300, INT1)`;
  `SPECS` gains `"coverage": _sec(min=({}, "crit_floors"))` and `"perf": _sec(regression_pct=(10,
  INT1))`. Changed: `_HOOK_RULE_OWN_KEYS["bash-git"]` is `(("attribution", STRENGTH),)`;
- branches: `_check_scalar` takes `STRENGTH = "strength"`, a string among `_HOOK_RULE_STRENGTHS`;
  `_composite_handlers` handles `coverage.min` through the new `_crit_floors(value, where)`: a table
  of `_KILL_RATE_CRITICALITIES` to `UNIT_RATIO`, nothing filled in;
- functions: `_check_placeholders(data)`, called on one new line directly before `return
  Config(data, path)` (D8; `flags-core`'s line goes above it); `Leaf`, `leaf`, `TEXT_KINDS`
  (3.2), added to `__all__`.

`U/test_config_keys.py`: T1 to T4 are added; in `test_hook_rule_keys_closed_per_rule` both
`attribution = true` become `attribution = "block"`, and the assertion `{"attribution": "block"}`.

**Owned, no edit planned.** `C/dispatch.py` (`empty_of`'s null rule is `prelude`'s, wave 3:
`RS` 6), `P/py/cli.py`, `S/__init__.py`, `S/cmd_config.py`.
**Generated.** None.

**Spec files.**
- `SP/commands/config-set.md`: D1 to D6, and 3.1's keys and exit codes.
- `SP/schemas/config.schema.json`: replaced by `SCH`, byte for byte.
- `SP/tables/config-keys.toml`. Header: "This table, with [[table:flag-config-keys]] and
  [[table:team-config-keys]], is the one key list. `default` is what the loader takes when the key
  is absent; `init = "detected"` marks a key `vsdd init` detects." Every `default` becomes the value
  `config.loads("schema = 1\n")` gives: so `delivery.mode` `"pr"`, `delivery.ci` `"required"`, the
  `auto-allow` scope `"off"`. `attribution`: `string (block | advise | off)`, default `block`;
  `allow_pr_close`: default `false`. Ten new rows (D8, D9). `state.push` (`D33-1`): "With team
  use off, state is pushed by `vsdd checkpoint`; with it on, by the sync."
- `SP/tables/limits.toml`: a row for `limits.fuzz_seconds`, with no `name`. In a row with a `key`,
  `default` keeps only what the key table lacks.
- `SP/topics/project-configuration.md`: the heading "The whole key list, as an annotated example"
  becomes "An annotated example", and its two sentences: "The example shows a Rust project's
  sections with their defaults. The one key list is [[table:config-keys]]." The example gains
  `[team]` with its two defaults (`D33-1`).

**Not touched.** `U/test_config.py` and the `spikes` rows (`first-run`); `S/detection.py`,
`S/cmd_init.py`, `S/toolchain.py`; `tools/`; `E/sample-project/`; any other spec file (CS-F2 to
CS-F5). **Test support.** `U/_repo.py::make_project` (the real `init`); `TH/runner_helpers` for
X1. Fixtures are tracked files.

## 3. Interfaces this unit provides

**3.1 `vsdd config set <key> <value> [--json]`** (`CS`; words `("config", "set")`; `needs`
`"initialised"`). A value that begins with `-` goes after `--` (F6).

| Path | `ok`, exit | `state` | Other keys |
|---|---|---|---|
| Written | true, 0 | `set` | `key`; `value` (by the key's kind); `previous` (the file's own value, or `null`); `changed: true`; `path` (`FT`, absolute); `error: ""` |
| The file holds exactly that value | true, 0 | `unchanged` | the same; `changed: false` |
| `flush.lock` not had in 3 s | false, 1 | `busy` | the same; `previous: null`; `changed: false`; `error: "state is busy; run the same command again"` |
| Refused (5.1; usage) | false, 2 | absent | the dispatcher's object alone: `ok`, `error` |

One function, `_reply(state, key, value, previous, path, error="")`, builds the first three.
**Errors.** Only `Refuse` leaves `_run`: `EditRefused`, `ConfigError`, `OSError`,
`UnicodeDecodeError` and `TOMLDecodeError` become it, `StoreBusy` the busy row. **Remedy.** Only
the busy message names a command; T17 runs it again and sees `set`.

**3.2 `vsdd.config`.**
- `Leaf`, a frozen dataclass: `key: str`, `table: tuple[str, ...]`, `name: str`, `kind: str`,
  `choices: tuple[str, ...] | None`. `leaf(key: str) -> Leaf | None` (D1); it never raises.
- `TEXT_KINDS = (STR, STRENGTH)`: kinds whose value is the argument as typed.
- The keys of D8 and D9 in `Config.data`; `coverage.min` is a dict.

**Changed promises.** `hook_rules()["bash-git"]["attribution"]` is a string, was a boolean: `grep`
finds no reader in `P/` and one test. `SPECS` grows: `render_config`, its one reader of every row,
writes the new keys; the `init` tests compare against `SPECS` and hold. `prelude_limits()` keeps
its names.

**3.3 `vsdd.config_edit`.** `set_key_text(text: str, table: tuple[str, ...], name: str, value:
object) -> str`: pure; 5.4. `toml_value(value) -> str`: a bool, an int, a float, a string
(`json.dumps(s, ensure_ascii=False)`) or a list of those. `EditRefused(ValueError)` with `code`:
`not_toml`, `bad_value`, `not_placed`. Nothing else leaves either.

**3.4 `SCH`: the promise to `team-core` and `flags-core`.** In the subset of `V/schema.py` (no
`$ref`, no `x-` keyword). Every object with named properties has `additionalProperties: false`.
1. Root: `required: ["schema"]`; `schema` an integer with `enum: [1]`.
2. Each `SPECS` section: a property a key, by kind: `STR` string; `INT` integer; `INT0`,
   `INT1` integer with `minimum` 0, 1; `FLOAT` number; `UNIT_RATIO` number 0 to 1; `BOOL` boolean;
   `STR_LIST` array of strings; `STRENGTH` string of the three values. Choices are `enum`.
3. Composites, as the loader reads them: `commands.env` (any key, a string); `mutation.kill_rate`
   and `coverage.min` (four criticalities, 0 to 1); `release.version_files` (`path` required,
   `minLength` 1; `key`); `hooks.rules`: `auto-allow` (`scope`), a node for each rule of
   `_HOOK_RULE_OWN_KEYS` (`strength` and its keys), and for any other key a node with `strength`.
   No list of rule ids: the runner checks them.
4. `caps`: `waived`; any other key an integer of at least 1. `discover.source`, `component`,
   `reference`, `repo`: `required` and `minLength` 1 where the loader wants a non-empty string.
   `component.commands` is `commands` without `env`; each of the five overrides of `repo` is a copy
   of its section.
5. `team`: `enabled` boolean, `min_plugin` string (`RS` P7).
6. `flags`, `flags.approved`, the repo-flags node and `flags` in a `[[repo]]` item: word for
   word as `RS` P8 gives them from `SP/tables/flag-config-keys.toml` (`kill_switch_seconds` at
   least 0; eight repository keys).

**3.5 `PAR`.** `problems(sections=None, *, kinds=None, samples=None, context=None) -> list[str]`:
empty when `SCH` and the loader agree on those top-level sections (all, for `None`).
- P1: each `SPECS` key that `_composite_handlers` does not handle is a property with exactly rule
  2's node, and the section has no other property but the handled keys.
- P2: for each property path of `SCH`, three documents built from `SCH` alone. The loader accepts
  the valid one with no hook problem; it refuses the wrong type and, where the parent is closed,
  an unknown sibling (a `ConfigError`; under `hooks.rules` a hook problem). A loaded path
  under `OWNER_SAMPLED = (("flags",), ("repo", "flags"))` is checked only with its owner's
  `samples`: there the loader asks more than a schema says.
- P3: a path whose valid document the loader refuses as unknown is not loaded, and lies under
  `PENDING`: `("team",)`, `("flags",)`, `("repo", "flags")`. `pending() -> list[str]` gives those
  not loaded now, dotted.

The three keyword arguments add rows to the helper's tables: kind to node; a sample, dotted
path to value, where the loader is stricter than the subset (`commands.fuzz`: `"f {seconds}"`;
a cap's key: `story`; a rule's: `zz-rule`); a context (`repo` needs a hub layout).
**The consumers' cross tests** (`RS` P7, P8): `PAR.problems(["team"]) == []`;
`PAR.problems(["flags", "repo"], samples=ST.samples()) == []`; no path of theirs in
`PAR.pending()`.

## 4. Interfaces this unit needs

**At the base** (each opened). `C/dispatch.py`: `Command`, `Reply(ok, data, text, code)`,
`Refuse`, `Invocation.{root, require_person}`. `S/store.py`:
`locked(project, name="flush.lock", wait=3.0)` (`StoreBusy`); `write_via_tmp(path, data: bytes) ->
int` (a file in `.factory/local/tmp/`, then `os.replace`). `V/schema.py`: `load_registry`,
`validate`. `H/registry.py`: `RULES`, each with `.id`.

**Seams.** In the base: `render_config` through the real `init` (T11); `S/store.py` (T17, T21); the
caps of the artifact registry (T19). Promised, not in the base, each a need:
- `gate-guard`: `HUMAN_ONLY` holds `"config set"`, matched on the longest subcommand; the tag
  `gate-guard/person_only`; `config --json` granted. Cross test X1.
- Seam 2: `config.schema.json` in the name list of `tools/check.py` and in `NON_PRELUDE_SCHEMAS` of
  `tools/build.py`.
- `first-run`: `INT0`, with `spikes.per_step` and `per_run` of that kind; on a base without it
  the plan is corrected before the unit is cut.

Nothing is needed of a unit of wave 2.

**One home.** The lock and the atomic write: `S/store.py`. What a value may be: `config.loads` over
the whole new text; no second validator. Rule ids: `registry.RULES`. Cap names: `_artifact_caps`.
New shared names: `config.{leaf, Leaf, TEXT_KINDS, STRENGTH}`;
`config_edit.{set_key_text, toml_value, EditRefused}`; `PAR.{problems, pending}`.

**Facts about tools** (Python 3.11.7, each run in a `mktemp -d` directory).
- F1. `tomllib.loads('a = 60  # c\n')` gives `{'a': 60}`; `'t = [\n'` raises; `'t = [\n "a",\n]\n'`
  parses. The shortest run of lines that parses is a statement.
- F2. `'[hooks.rules."a-b"]  # x\n'` gives `{'hooks': {'rules': {'a-b': {}}}}`; `'[[repo]]\n'`
  gives `{'repo': [{}]}`.
- F3. A header after dotted keys or an inline table of that table: "Cannot declare ... twice".
  CRLF parses; a byte-order mark does not.
- F4. `json.dumps(s, ensure_ascii=False)` is a TOML string for a quote, a backslash, a newline and
  U+1F600, not for U+007F; with `ensure_ascii=True` U+1F600 is refused.
- F5. `tomllib.loads('v = 1\nw = 2')` gives two keys; `'v = 1979-05-27'` a `date`.
- F6. `argparse`, two positionals: `["k", "-1"]` gives `-1`; `["k", "--", "--x"]` gives `--x`.
- F7. A child whose standard input is the second descriptor of `pty.openpty()` sees a terminal.

## 5. Design decisions

- **D1. Settable keys.** `leaf` answers for four forms. `<section>.<name>`: a `SPECS` row that
  `_composite_handlers` does not handle. `hooks.rules.<rule>.<name>`: the rule fully matches
  `[a-z][a-z0-9-]*`; the name is `scope` for `auto-allow`, else `strength` or an own key of the
  rule. `caps.waived`, and `caps.<kind>` for a kind of `_artifact_caps()`. `commands.env.<NAME>`,
  NAME fully matching `[A-Za-z_][A-Za-z0-9_]*`. Anything else is `None`: `schema`, a table, a list
  of tables, a handled key. So `team.enabled` is a leaf once `SPECS` has `team`; a `flags.*`
  key is `None` until `flags-plan` (3) adds a fifth form (`RS` 6).
- **D2. The value.** For a kind of `TEXT_KINDS`, the argument as typed. Otherwise the one value of
  `tomllib.loads("v = " + argument)`, whose parse must hold `v` alone (F5).
- **D3. The file.** Only measured text is written (5.4). A one-line value keeps its comment. A value
  on several lines becomes one line, unless a line of it holds `#`: a comment would be lost, so it
  is refused.
- **D4. The result must load.** `config.loads(new_text)` must not raise, and for a key under
  `hooks.rules.<rule>` that rule must have no hook problem. So a locked rule's strength is refused in
  the loader's words, and a file invalid only in the key being set is repaired.
- **D5. Rule ids.** `auto-allow`, or an id of `registry.RULES`: the runner calls any other an invalid
  configuration.
- **D6. No commit, no event.** The next flush commits the file like a hand edit; the fingerprint
  announces it. Busy exits 1; every refusal 2.
- **D7. The schema is a description.** At run time the loader decides. `SCH` is written by hand to
  3.4 and held to the loader by P1 to P3; it is not generated, because `tools/build.py` is fenced
  and two sections have no loader yet.
- **D8. `P3COV-04`.** The loader hosts the keys; the checks are other units'.
  `commands.{fidelity,fuzz,coverage,integration}`: strings, empty by default.
  `limits.fuzz_seconds`: 300, the old system's five minutes a target. `coverage.min`: empty,
  no floor until a person writes one: the design states no number.
  `perf.regression_pct`: 10, the old system's figure. A `fuzz` command that is not empty, in
  `[commands]`, a component or a repo, must hold `{seconds}`, else `ConfigError`: an unbounded run
  never ends. The numbers are open question 1.
- **D9. `P3OPS-11`.** `commands.{lint_report,format_report,scan_report}`: strings, empty; `baseline`
  owns their grammar. `SCH` has one editor a wave, so a further key a unit of the wave needs is a
  row here, named at the planning close.
- **D10. `attribution`.** The design shows `attribution = "block"` (`topics/rule-tuning.md`); the
  base types it boolean, so the shown line costs the rule its settings. It becomes a strength.

**5.1 When it cannot measure, and input it does not expect.** Every row but the last: exit 2, `FT`
byte for byte as before, a sentence naming the key or the file. Test T19 unless named.

| Input | Message |
|---|---|
| `FT` a symbolic link or no regular file; unreadable; not UTF-8; not TOML (a byte-order mark) | the file and the fault |
| Key: empty, `a..b`, `limits`, with a space, `é`, `*`, 600 characters; rule `../x`; env name `1X`; `schema`, `mutation.kill_rate`, `repo.name`, `flags.approved.enabled` | `<key> is not a key that can be set`; for a table, "edit `<FT>` in an editor" (T4) |
| Value: `yes` for a boolean; `1 2`; a second line; a date; `[1` | "is not one TOML value" |
| The result does not load: `limits.gate_minutes 0`, `delivery.mode prx`, `caps.nonsuch 5`, `commands.fuzz f`; a locked rule's strength; `FT` invalid in another key | the loader's sentence |
| A rule id the registry lacks | `unknown rule <id>` |
| Placement: an inline table; dotted keys; a value on several lines with `#`; a line like a header inside a multi-line string; U+007F in the value | "edit `<FT>` in an editor" (T13) |
| The write fails (`OSError`) | the file; the old one stays (T20) |
| The lock is busy | exit 1, `busy` (T17) |

No broad `except`.

**5.2 Kill points and shared state.** One write, `store.write_via_tmp(FT, bytes)`. The read, the
placing, the measuring, the load and the write happen inside `store.locked(root)`, the lock the
survey's toolchain write holds (T21). A kill before the replace leaves the old file whole and a
temporary file named as every record's is; the next run undoes nothing (T20).

**5.3 Destructive actions.** One: `FT`, a person's file, is replaced. Proof first: the caller is a
person; `FT` is a regular file and no link; the bytes replaced are those read under the lock; the
new text is measured. T13, T18 and T19 fail each part and compare bytes.

**5.4 Text the unit reads but does not control.** One surface, the text of `FT`; a grant rests on
it, the write.
1. Grammar. Lines keep their ends; the newline is the first line's. A header is a line that parses
   by itself and begins, after spaces, with `[`; its path is the chain of keys of its parse (F2); a
   parse holding a list only ends a region. A table's region runs from its header to the next header
   or the end. In it, skipping blank and `#` lines, a statement is the shortest run of lines that
   parses (F1). The target is the statement whose parse has `name` as its only key. It becomes one
   line: its indentation, the key, ` = `, `toml_value`, a one-line statement's comment (from the
   first `#` before which the text parses to the same value), the newline. With no such statement
   the line goes after the region's last non-blank line; with no header, a blank line, `[<path>]`
   and the line go at the end. A key or path part is bare when it fully matches `[A-Za-z0-9_-]+`,
   else quoted.
2. Measurement, inside `set_key_text`: `tomllib.loads(new)` equals a deep copy of the old parse
   with the value set at `table`, `name`. Else `not_placed`; nothing is returned.
3. Everything else is refused (5.1).
4. Second checker, T14: the test builds the expected parse from the old parse with dictionary
   operations, never from the editor, over at least 300 generated files (fixed seed) that mix, in
   any order, the forms of T12, those of 5.1's placement row, a quoted header and `[[component]]`
   blocks. Each result equals the expected parse and keeps every old line outside the replaced
   run, or is a refusal; for what `init` writes, with comments, a refusal fails.
5. Forms outside the grammar: none recorded.

The two arguments are read by D1 and D2. No surface is open.

## 6. Findings

**`P3COV-04`.** 1, `commands.fidelity`; 2, `commands.fuzz` with `{seconds}` and
`limits.fuzz_seconds`; 3, `commands.coverage` and `coverage.min` by criticality; 4, `[perf]
regression_pct`; 5, `commands.integration`: built, hosted (T1 to T3). 6, the key rows: spec text
(section 2). 7, who records the real service's behaviour, and the sweep recording it again: another
unit. Outcome `left-for-builder`: "Built here: parts 1 to 6, the keys hosted and validated;
remainder for G6a (`wave-checks`: `commands.fidelity`, part 7's text), G7 (`baseline`: coverage;
`gate-sweep`: the record made again; `hub-run`: `commands.integration`), G6b (`gate-release`: fuzz,
perf, the budget file as an artifact kind)."

**`AU-T2-13`.** 1, the two keys legal under every rule: `SCH` rule 3 and the fixture
`attribution-under-another-rule` (T6). 2, one list, the schema reduced to structure: D7 (T7 to
T10). 3, five config files restate meanings: confirmed built; `config/{holdout,commands,state,
evidence,maintain}.md` at the base link to the table and state no default. Outcome `fixed`.

**`AU-S2-03`.** 1, two lists each "the one list", and 2, the three defaults: spec text (section 2);
T1 holds the loader's side. 3, the schema as a third list: D7. 4, `limits.toml` repeats defaults:
spec text. Outcome `fixed`.

**`D33-1`**, handed by `team-core`: parts 2 to 4, spec text (section 2); with its part 1,
`fixed`.

Written by this unit. **CS-F1** (`close-out`; S3, S1): fold `S/detection.py::_toml_value` and the
editor of `S/toolchain.py` into `config_edit`. **CS-F2** (H1): `[coverage]` and `[perf]` join the
fingerprinted sections of `records/config-fingerprint.md`. **CS-F3** (H2): `rules/bash-git.md`
confirms the three values of `attribution`. **CS-F4** (the spec pass): registry rows and files
`config/coverage.md`, `config/perf.md`, worded as `config/maintain.md` is. **CS-F5** (G7):
`commands/gate-ingest.md` passes at "the configured share", and no key holds that share.

## 7. Tests

`KT` = `U/test_config_keys.py`; `ST`, `ET`, `CT` = `U/test_config_set_{schema,edit,cmd}.py`.

| # | Test | Proves | Break |
|---|---|---|---|
| T1 | `KT::test_new_keys` | The ten keys and `delivery.mode` `pr`, `ci` `required` from `loads("schema = 1\n")`; `prelude_limits` keeps its 12 names | Drop a row |
| T2 | `KT::test_threshold_examples` | The table below | `fuzz_seconds` as `INT` |
| T3 | `KT::test_fuzz_needs_seconds` | D8 in `[commands]`, a component, a repo | Drop `_check_placeholders` |
| T4 | `KT::test_leaf_table` | 24 keys to `(table, name, kind)` or `None`, 5.1's among them; `team.enabled` a leaf exactly when `SPECS` has `team` | Answer for a handled key |
| T5 | `KT::test_hook_rule_keys_closed_per_rule` | The three strengths load; `true` and `"blok"` are a hook problem | The kind back to `BOOL` |
| T6 | `ST::test_schema_loads` | `load_registry` takes `SCH`; each invalid fixture gives its sidecar's line | Add `"x-notes"` |
| T7 | `ST::test_rows_are_properties` | P1, every loaded section | Remove a property; add one |
| T8 | `ST::test_paths_against_the_loader` | P2, every path outside `OWNER_SAMPLED` | `limits.gate_minutes` a string in `SCH` |
| T9 | `ST::test_pending_paths` | `pending()` lies within `PENDING`, and the loader refuses each as unknown. With `SPECS["team"]` set to the promised rows `problems(["team"])` is empty; with `min_plugin` an `INT`, not | Add a section `xx` to `SCH` |
| T10 | `ST::test_copies_equal` | The five overrides; `component.commands`; both repo-flags nodes | Change one copy |
| T11 | `ST::test_written_files_validate` | The file the real `init` writes, and the sample project's, validate | Remove `fidelity` from `SCH` |
| T12 | `ET::test_forms` | Twelve before and after texts: comment kept, indentation, CRLF, no final newline, three lines to one, key added, table appended | Drop the comment |
| T13 | `ET::test_refusals` | Each code of 3.3; first the same call on a plain file passes | Remove the measurement |
| T14 | `ET::test_differential` | 5.4, item 4 | Insert after the first header found |
| T15 | `ET::test_toml_value` | F4's values come back from `tomllib`; U+007F and a date are `bad_value` | `ensure_ascii=True` |
| T16 | `CT::test_ordinary_rows` | Rows 1 to 5: exit 0, `config.load` gives the value, the file validates against `SCH`, other lines kept | Take every value as text |
| T17 | `CT::test_path_table` | Keys, types and exit code of each row of 3.1; busy while the test holds the lock, then `set` | Another shape for `unchanged` |
| T18 | `CT::test_person_only` | Passes with a terminal and no caller; with `VSDD_CALLER` or no terminal, exit 2, equal bytes | Remove `require_person` |
| T19 | `CT::test_refusals_leave_the_file` | The rows of 5.1, each beside its valid twin; row 7 of 1.4, and another faulty key still refuses | Remove D4's hook-problem check |
| T20 | `CT::test_failed_replace` | `os.replace` raising: exit 2, old bytes; the next run sets | Write with `write_text` |
| T21 | `CT::test_one_lock` | A second thread finds the lock held at the read and at the write | Read before the lock |
| T22 | `CT::test_config_json` | Row 8; the new keys shown | Raise at the import of `CS` |
| X1 | `X/test_gate_guard__config_set.py::test_blocked` | Row 10: main and an implementer through `run_hook`, the whole registry | Not run here |

Worked examples (T2, T17), from D8 and 3.1:

| Sentence | Examples |
|---|---|
| `limits.fuzz_seconds` and `perf.regression_pct` are at least 1 | absent 300 and 10; 1 passes; 0 refused |
| `coverage.min`: a ratio for each criticality named | `{}` stays `{}`; `critical = 0`, `= 1` pass; `1.01`, `-0.1`, `urgent = 0.5` refused |
| A `fuzz` command that is not empty holds `{seconds}` | `""`, `"f {seconds}"` pass; `"f"` refused |
| `unchanged` only when the file holds the value | file 60, set 60: `unchanged`; key absent, set 60: `set` |

Environment: the template's list. T16 to T19 and T22 run `bin/vsdd`, with `PATH` as
`U/test_init.py::test_init_through_bin_vsdd` takes it; T20 and T21 run `dispatch.main` in process
with `stdin_tty=True`. The busy test's bound is 20 s; the unreadable-file row is skipped for user 0.

## 8. Order of work, and what the builder returns

**Before the start.** `catalogue` on the stack; seam 2 below; the base holds `INT0` (section 4).

**Steps.** 1, the loader. 2, `SCH`, fixtures, `PAR`; then `tools/build.py --check`, which stays
clean. 3, `CE`. 4, `CS`. 5, X1. 6, the spec files. While working:
`cd next && uv run --no-sync python -m pytest -q -p no:cacheprovider tests/unit/test_config*.py
tests/unit/test_schema_fixtures.py tests/unit/test_init.py`. At the end `tools/check.py` and the
whole suite with `--ignore-glob='tests/cross/*'`. Not to touch: section 2's list; in `V/config.py`
nothing is renamed, moved or reformatted.

**The return:** the template's seven items. Under 4 also: `SP/schemas/config.schema.json` equals
`SCH`, and every `default` of the key table equals `config.loads("schema = 1\n")`.

**Open questions.** 1, the user: D8's defaults (300 seconds; no coverage floor; 10 percent). Another
answer changes numbers in `SPECS` and the key table only.
