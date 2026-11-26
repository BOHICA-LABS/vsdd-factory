# Unit plan: `registers-ideas`

Wave 1, state group; package S6, with `registers-spikes`; brief `rewrite/spec/packages/S6.md`. Spec files
implemented (`R` = `rewrite/spec`): `R/commands/{defer-add,defer-list,retire,idea-register,report-debt,
discover-collect}.md`, `R/artifacts/{deferred-item,idea}.md`. Base: trunk `6d2ae47e`; section 4 was
opened there, and no uncommitted file of the checkout is cited. It builds on no slice plan. Paths as
in `ORDER.md`; `REG` = `S/registers.py`; tests `d`, `r`, `g`, `b`, `c`, `l` =
`U/test_registers_ideas_{defer,retire,register,debt,collect,cli}.py`, names without `test_`.

## 1. Scope

**1.1 Built by this unit.** `REG` and five command modules: the deferred-work register (`vsdd defer
add`, `defer list`); deletion in the two classes that allow it (`vsdd retire`); the idea registry (`vsdd
idea register`, and the function that sets idea statuses from a settled `ideas` decision); `vsdd report
debt`; `vsdd discover collect`. Each command wraps a function that later units call.

**1.2 Already there.** Nothing of S6; section 4 lists what the base has.

**1.3 Left out, and to whom.**

| Item | Owner | Meanwhile |
|---|---|---|
| `.factory/research/inputs/**` committed (the base's flush refuses it) | `catalogue`'s `_outside`, a promise of `RS` (`wave-1/RESOLUTIONS-state.md`) | Without it `collect` stores nothing and gives the registry's code (`c::registry_refusal`) |
| The call of `apply_selection` at a settled `ideas` decision | `survey-plan` (2): RI-2 | Ideas stay `proposed`; nothing here runs then |
| The 40-item warning | `validate`, `status` | `defer add` never refuses on it (`d::41st_add`) |
| T-MINT ids; flag debt and items (D31); the D36 refusal | M3; F1, F3; P2 | Room only: one id function, a row table, `defer_add` |
| Who may call; the skills, `discover.js`, `gate sweep` | `gate-guard`; wave 3 | No caller check here; they call section 3 |

**1.4 Ordinary use.** The corpus does not apply: the unit reads no shell text (`collect` runs a
configured command and decides nothing from its text). Row n is the test `l::row_<n>`, through
`bin/vsdd`, in a project whose path holds a space and `é`. Rows 1 to 5 are led to by `R/skills/defer.md`
and `research.md`, 6 to 8 by `R/workflows/discover.md` and `report-debt.md`, 2 by
`R/topics/command-conventions.md`.

| # | Row |
|---|---|
| 1 | `vsdd defer add --title "Rate-limit exports" --target S-7.03 --severity minor` writes `.factory/deferred/rate-limit-exports.md`; `vsdd validate` has no error for it; flush commits it |
| 2 | With `--title 'Caf%C3%A9%20%22quoted%22'` the title reads back as typed |
| 3 | `vsdd defer list`: the entries; exit 1 on an empty register |
| 4 | `vsdd retire .factory/deferred/<slug>.md`; the next flush commits the deletion |
| 5 | `vsdd retire <absolute path>` of the report `2026-11-01-café.md` |
| 6 | `vsdd -C <root> idea register --idea-uri <e> --idea-uri <e> --json` writes `ID-001`, `ID-002`, which flush commits; run again it writes nothing and returns the same ids |
| 7 | `vsdd -C <root> report debt --json`, without and with closures |
| 8 | `vsdd -C <root> discover collect --json`: no source; one source |
| 9 | Refused, exit 1, nothing deleted: `retire` of a contract, a file under `research/inputs/`, a product file, a link in `deferred/` to a spec file |
| 10 | Refused: `defer add` on an existing slug (exit 1, bytes unchanged); a malformed candidate (exit 2, nothing written); a source that exits 3 (exit 1, nothing stored) |
| 11 | Each of the six outside an initialised project: exit 2 |

## 2. Files

**New.** `REG`. `S/cmd_{defer,retire,idea,report,discover}.py`: `COMMANDS`, decoding and `Refuse` only.
`U/test_registers_ideas_support.py`, helpers and no test: `project` (`_repo.make_project(tmp_path /
"pro jét")`, the real `init`); `vsdd` (in process); `launch` (through `bin/vsdd` as
`U/test_init.py::test_init_through_bin_vsdd` does, in the template's environment, with
`HOME=root.parent`: `find_project_root` stops at `HOME`); `closure` (through
`cycles.closure_update`); `hold_flush_lock` (in a child process, as `U/test_state_cmds.py` holds
it); the stand-in of section 4. The six test files. `X/test_catalogue__registers_ideas.py`. No
fixture file. Artifact files the tests write follow `RS`, "Test files".

**Extended.** None. **Generated.** None.

**Spec files,** edited with the code (asked of the close for `paths.txt`, as is the cross test):
`defer-add.md` (3.1, D1); `defer-list.md` (3.2); `retire.md` (3.3; the next flush commits the
deletion); `idea-register.md` (3.4, D4 to D6, in place of "Not specified in the design");
`report-debt.md` (3.5; counts, not finding lists); `discover-collect.md` (D9; `<date>.*` becomes `<UTC
date>.txt`; the codes; the limit of 5.2); `artifacts/idea.md` (`score` is a quoted decimal; D7);
`artifacts/deferred-item.md` (the slug rule; `decided` is the UTC date of the add).

**Not touched.** `V/policy/*.toml`, `S/artifacts.py`, `S/cmd_validate.py` (`catalogue`'s); the other
modules of section 4 and `U/_repo.py` (import only); `S/spikes.py`; `R/conflicts/`, `R/topics/`,
`R/skills/`.

## 3. Interfaces this unit provides

All in `vsdd.state.registers` (`__all__: list[str] = []`; import the submodule); `project` is what
`store.root_of` takes. A function returns the object its command prints (`Reply.of(result)`), built on
every path by its one builder, `_<function>_result`, with every key. A code other than `""` means `ok`
false and exit 1. Exit 2 is `Refuse`: the dispatcher's `{ok: false, error}`, no other key. Every
function that writes also has the code `busy`: `flush.lock` not had within `wait`; error `another vsdd
command is writing state; run the same command again`.

**3.1** `defer_add(project, *, title, target="unscheduled", source="", severity="", body="", slug="",
config, wait=3.0) -> dict`. `vsdd defer add --title <text> [--target <id>] [--source <text>]
[--severity <text>] [--body <text>] [--slug <slug>]`, `needs="mounted"`; each value passes
`decode_text`. Keys `ok`, `code`, `path`, `slug`, `error` (str), `count` (int: the entries now),
`problems` (list of `{code, message}`). Codes: `exists` (error `<path> exists; give
another name with --slug <slug>`); `artifact_invalid` (`problems` = the errors of `check_text`);
`not_owned`, `not_a_file` (5.3). Exit 2 (`StoreRefused` `bad_text`, `no_slug`): text outside 5.4, no
slug, a bad escape.

**3.2** `deferred(project) -> list[dict]`: rows `{path, slug, title, target, source, severity, decided,
problem}`, all str, by slug; a bad entry never raises: `problem` says why, the rest are `""`.
`defer_list(project) -> dict`; `vsdd defer list`, `needs="initialised"`; keys `ok, count, entries,
error`. Exit 1: empty, or no directory (`the deferred-work register is empty`); an entry unreadable
(all are listed).

**3.3** `retire(project, path, *, config, wait=3.0) -> dict`. `vsdd retire <path>`: one path, relative
to the start directory; `needs="mounted"`. Keys `ok, code, path, class, error`. Codes, in the order
checked: `not_deletable` (5.3; error `<path> is in <classes>; vsdd retire
deletes only in deferred and research`); `not_found` (`lexists`); `not_a_file` (a link or a
directory). Then `unlink` under `flush.lock`; `class` is `deferred` or `research`. Exit 2: a policy
table or the configuration does not load; no path.

**3.4** `ideas(project) -> list[dict]`: rows `{id, title, status, score, decided, path}` by id; raises
`StoreCorrupt` naming a bad file (5.1). `register_ideas(project, candidates: list[dict], *, config,
wait=3.0) -> dict`. `vsdd idea register --idea-uri <enc> [--idea-uri <enc> ...]`, `needs="mounted"`;
each value decodes to one JSON object (5.4). Keys `ok, code, ideas, registered, duplicates, cooldown,
problems, error`: `ideas` has one row a candidate, in order, `{title, id, status, outcome, path}`,
`outcome` one of `registered`, `duplicate`, `cooldown`; the three counts are ints. Exit 0 also when
every candidate was removed. Codes: `artifact_invalid` (nothing written, `ideas` `[]`), `not_owned`.
Exit 2, nothing written: a candidate outside the grammar (`StoreRefused` `bad_candidate`); none; a
corrupt registry.

`apply_selection(project, values: Mapping[str, str], decided: str, *, config, wait=3.0) -> dict`:
`values` as a decision record stores them (ids split on commas and spaces), `decided` `YYYY-MM-DD`;
sets `status` by `SELECTION_STATUS`, and `decided`. Keys `ok, code, changed, unchanged, problems,
error`; codes as above. Raises, before any write, `StoreRefused` (`bad_selection`, `duplicate_id`,
`unknown_idea`) or `StoreCorrupt`.

**3.5** `debt_report(project) -> dict`; `vsdd report debt`, `needs="initialised"`; writes nothing. The
builder runs over `DEBT_ROWS: tuple[(key, function(closures) -> list), ...]`, `closures` being
`[(cycle, record)]` of every directory under `.factory/cycles/`. Keys: `ok` true, `units_read`
int, `waivers`, `advisories` `[{cycle, unit, count}]` (count over 0), `flaky` `[{cycle, unit, tests}]`
(non-empty), `baselines` `[{cycle, unit, baseline}]` (non-empty, as stored); `unit` is `workflow` or
`workflow.subject`. Exit 0 also with every list empty; exit 2 as 5.1 says.

**3.6** `collect(project, *, config, environ, budget: float) -> dict`. `vsdd discover collect`,
`needs="mounted"`; budget = `--wait` when given, else `COLLECT_BUDGET`. Keys `ok, state, files,
sources, error`; `sources` rows `{name, ok, code, path, bytes}`. `state`:
`collected` (exit 0); `nothing_configured` (exit 0, both lists empty); `failed` (exit 1; `files` =
those stored; error `<k> of <n> sources failed`). Exit 2: the configuration is invalid. Source codes:
`unsafe_name`, `duplicate_name`, `spawn_failed`, `exit_<n>`, `timeout`, `not_run`, `over_cap`,
`not_utf8`, `not_owned`, `not_a_file`, or the registry's own.

**Errors.** No new class: `store.StoreRefused(code, message)`, `StoreCorrupt`; `StoreBusy` is caught
inside. Those two, `ConfigError`, `hooks.policy.PolicyInvalid` and `artifacts.RegistryError` may leave a
function; each command turns them into `Refuse`.

**Messages with a remedy [K13],** each run in the test of its path: `exists`, and `no_slug` (`no file
name can be made from the title; give --slug <name>`): the call with `--slug` works. `busy`: the same
command once the lock is free. `unsafe_name` (`[[discover.source]] name <n> cannot be a directory name;
use letters, digits, '.', '_', '-'`): renamed, it collects.

**Changed promises.** None: every name is new (`git grep` at the base).

## 4. Interfaces this unit needs

**In the code at the base.** `C/dispatch.py`: `Command`, `Reply.of`, `Refuse`, `decode_text`,
`Invocation.{root, start, config, environ, wait}`; `_load_command` wants `words[0]` to be the module
stem's family. `S/store.py`: `root_of`, `safe_segment`, `now`, `write_via_tmp`, `locked(project,
"flush.lock", wait)`, the error classes. `S/artifacts.py`: `check_text(rel, text, *, config)`,
`kind_of`, `load_artifact`, `ArtifactError`, `RegistryError`, `registry()`. `H/paths.py::classes_of(path,
project)`, given `SimpleNamespace(root=, config=)`. `S/cycles.py`: `cycles_dir`, `closures_list`.
`V/frontmatter.py::split`. `config.get("discover", "source")`. `S/decisions.py::KINDS["ideas"]`.

**Seams.**

- Base code, real in every test: all of the above, flush and the launcher. `records-locks` and
  `walls-write` own three of those files this wave; they add to them and change nothing this unit uses.
- `catalogue`, built at the same time: promises of `RS`. (a) `[idea]` and `[deferred-item]` go on
  accepting this unit's files: `id`, `title`, `status`, `score`, later `decided`; `title`, `target`,
  `decided`, optional `source`, `severity`; strings double-quoted, `decided` a bare date, the id the
  file stem; the `[idea]` `id` cell is `^ID-(\d{3,})$`. (b) `_outside =
  [".factory/research/inputs/**"]`: for such a path `kind_of` gives `None` and `check_text` `[]`,
  and flush commits the file; no kind and no `walls.toml` row is asked for. (c) `vsdd validate`,
  `list idea` and `list deferred-item` read those files. (d) `vsdd new deferred-item` exits 2 naming
  `vsdd defer add`. Stand-in, tests only: `outside_inputs(monkeypatch)` wraps `artifacts.kind_of`
  to give `None` under `.factory/research/inputs/`. Cross test, written here and first run on a
  stack over seam 1 and `catalogue` (`X/test_catalogue__registers_ideas.py`):
  `validate_and_list_read_the_registers`; `inputs_are_committed` (through `bin/vsdd`, one source, a
  flush); `id_cell_tie` (`ID-1000` validates); `new_names_defer_add`.
- The frontmatter writer and the next-number rule stay private this wave (`RS`, section 4).
- Other groups: nothing needed either way; the `[callers]` rows of the six commands exist.

**One home for each fact.** Classes: `classes.toml` through `classes_of`; `REG` tests no path prefix.
Artifact keys, values and caps: the registry through `check_text`; idea statuses are read from its row.
Decoding, atomic write, lock, clock (the UTC date is `now()[:10]`), segment rule: the functions above.
New shared names, all in `REG`: `DELETABLE`, `SELECTION_STATUS`, `COOLDOWN`, `INPUT_MAX_BYTES`
(256,000), `COLLECT_BUDGET` (100), `render_frontmatter(pairs) -> str`. Table ties (`g::table_ties`):
the keys of `SELECTION_STATUS` are those of `KINDS["ideas"]["approved"][0].keys`; its values and
`COOLDOWN` are statuses of the `[idea]` row; `DELETABLE` names classes of `classes.toml`.

**Facts about tools,** run 2026-11-25 on Darwin 25.5 in `mktemp -d` against a `git archive` of the base:

- `Popen(["sh","-c","sleep 30 & echo $! > child.pid; wait"], start_new_session=True)`, then
  `os.killpg(p.pid, SIGKILL)`: `sh exit: -9`, `grandchild gone`; both had the group id `p.pid`.
- `tempfile.TemporaryFile(dir=".")`: `name: 3`, the directory lists `[]`: a kill leaves nothing.
- Outside category Cc, `str.splitlines` breaks only on U+2028 and U+2029. 20,000 seeded strings
  without those, quoted as D3 says: `round-trip failures: 0`.
- `classes_of`: `deferred/a.md` `('deferred',)`; `research/inputs/j/x.txt` `('research-inputs',
  'research')`; a link in `deferred/` to `prd.md` `('deferred', 'spec-product')`; a file under a
  linked directory `('deferred', 'unclassified', 'tmp')`.
- `kind_of(".factory/research/inputs/jira/2026-11-25.json")`: `_unknown`; `check_text` of it:
  `unknown_artifact_path`, and `[]` when `kind_of` is `None`; of the texts of seam (a): `[]`.

## 5. Design decisions

Each is written into the spec file section 2 names.

- **D1.** The values of `defer add` pass `decode_text`: text with no `%` is unchanged, so quoted and
  `enc()` text both work; a literal `%` is `%25`. The slug is `--slug`, else the title through NFKD
  with its non-ASCII characters dropped, lower-cased, every run that is not a letter or digit made
  `-`, trimmed, cut to 60.
- **D2.** One write path, `_write_checked(root, config, rel, text, want, replace)`: the proofs of 5.3,
  the errors of `artifacts.check_text`, then `store.write_via_tmp`, all inside `flush.lock`. Flush
  runs the same check, so it commits what this unit writes, and `REG` retypes no key list and no cap.
- **D3.** Frontmatter: a string is double-quoted with `\\` and `\"`; a date is bare; a rendered line
  over 200 characters is `bad_text`; a score is the string `f"{score:.2f}"` (the reader refuses floats).
- **D4.** `idea register` takes repeated `--idea-uri`, one JSON object each (a script writes no file
  and a clerk has no stdin: `workflow-arguments.md`); every candidate is validated before the lock.
- **D5.** Two titles are one idea when their keys are equal: NFKC, casefolded, every run that is not a
  letter or digit made one space, trimmed. A match with status `rejected` or `deferred` is in
  cool-down; any other is a duplicate. Cool-down does not end: the row says "Permanent, so rejected
  and deferred ideas are not proposed again", and the configuration has no key for a period; a period
  would be a new capability and is not built.
- **D6.** The next id is the highest number among `ID-<digits>.md` plus one, as `ID-{n:03d}` (the
  wave's id rule: never full), under `flush.lock`; a gap is never filled. `_next_idea_number` is the one place T-MINT replaces.
- **D7.** Settling writes the decision record only, and no file says who sets "each idea's own
  status". `apply_selection` does: the class `ideas` is code-only, so the write is S6's; its call is RI-2.
- **D8.** `report debt` reads closed cycles and `_standing` too. Waivers and advisories are the counts
  a closure's `verdict` holds; the baseline is copied as stored until `baseline` (wave 2) shapes it;
  flag debt is one more row. `retire` does not flush.
- **D9.** `collect` runs the sources in configured order, one at a time: `/bin/sh -c <command>` in the
  project root, stdin closed, stdout to a nameless temporary file in `.factory/local/tmp/`, stderr
  discarded (it could carry a credential into a transcript), the caller's environment, one shared
  budget. Exit status 0 is required. The file is `<name>/<UTC date>.txt`; a second collect that day
  replaces it; an empty output is stored. `INPUT_MAX_BYTES` is the only cap on an input, which has
  no kind: `discover-collect.md` states it.

**5.1 When it cannot measure, and input it does not expect.** The code has no broad `except`.

| Where | Input | Result | Test |
|---|---|---|---|
| All six | `factory.toml` invalid; a policy table does not load | exit 2, the loader's message | `l::environment_errors` |
| `register`, `apply_selection` | An idea file unreadable, unparsable, id not its stem, status unknown | exit 2 naming it; nothing written | `g::corrupt_registry` |
| `defer list` | An entry unreadable or unparsable | listed with `problem`; exit 1 | `d::list_paths` |
| `report debt` | A closure unparsable or failing its schema. No `cycles/`; no `verdict` or `flaky`; zero counts; `baseline` `{}` | exit 2 naming it. No row; counted in `units_read` | `b::paths`, `b::examples` |
| `collect` | A name unsafe or given twice (case-folded); `sh` absent; a status not 0, or a signal; the budget spent; over the cap; not UTF-8. No source; an empty output | that source's code, nothing stored for it. `nothing_configured`; stored, `bytes` 0 | `c::names`, `budget`, `bounds`, `examples` |
| `register` | Text outside grammar 2 of 5.4; no candidate; a bad escape | exit 2; nothing written | `g::grammar_differential` |
| Writers | A file over its cap; a body line over 1,000 | `artifact_invalid` | `d::registry_refusal` |
| `defer add` | A title with no ASCII letter or digit; a slug with a capital, `_`, a space, `/` or `..` | `no_slug`; `bad_text` | `d::slug_examples` |
| `retire` | A name with a space, `é`, `[ab]*` | taken literally | `r::class_examples` |

**5.2 Kill points and shared state.** The one lock is `flush.lock`; every write, with the read and
the decision before it, is inside it (`g::reads_under_lock`, and `busy` in each path test).

- `register_ideas`: lock, read the registry, decide, check every new text, then write file by file. A
  kill between two writes leaves whole files and no lock (the kernel frees it); the same command again
  returns them as `duplicate` with their ids and writes the rest (`g::kill_between_writes`).
  `apply_selection` has the same order, and a rerun finishes it (`g::apply_selection`).
- `collect`: one write a source, after its command ended; a `finally` kills a running source's group
  on any exception, Ctrl-C included. If `vsdd` itself is killed the source runs on; its output has no
  name and never reaches the state: a limit stated in `discover-collect.md`.
- `defer_add`, `retire`: one write each. Nothing here has more than two states.

**5.3 Destructive actions.**

Each proof is checked first; its test makes it fail and sees nothing touched.

- `retire` unlinks: `classes_of`, over the literal and the resolved form, is exactly `("deferred",)`
  or `("research",)`; the path exists, is no link and is a regular file (`r::class_examples`).
- `collect` kills a process group: its id is the pid of the child this call started with
  `start_new_session=True` and has not reaped (`c::group_kill`).
- `collect` replaces the day's file, and `apply_selection` rewrites an idea: the class tuple is
  `("research-inputs", "research")` or `("ideas",)`, and no link (`c::not_owned`, `g::apply_selection`).
- `defer add` and `register` never replace a file (`d::add_paths`).

**5.4 Text the unit reads but does not control.** All surfaces are closed; none is open.

1. The path of `retire`: a grant. Grammar: the first proof of 5.3; all else is refused. Second
   checker, from `retire.md`'s sentence: the resolved path is a regular file, not a link, under
   `.factory/deferred/`, or under `.factory/research/` but not its `inputs/` (`r::differential`).
2. A candidate: a grant of a permanent file. Grammar: percent-encoded UTF-8 of one JSON object with
   exactly `title`, `summary`, `score`, no key twice; `title` 1 to 150 characters once trimmed, none of
   category Cc, no U+2028 or U+2029, a letter or digit; `summary` a string; `score` an integer or
   float, finite, not below 0. All else exits 2. Second checker: `g::grammar_differential`.
3. The texts of `defer add` follow the title grammar; `body` is free, bounded by the registry
   (`d::text_grammar`). Of a source's output only status, size and UTF-8 validity are read; its name
   is a `safe_segment`. Files read back parse, or a row of 5.1 applies.

No form outside a grammar is let through, so none is recorded.

## 6. Findings

Assigned: none. `rewrite/findings/triage/widen-wave1.json` gives S6's three wave 1 findings to
`registers-spikes`; all six open ones are about spikes and touch no file of this unit.

Written by this unit; the builder records each with its owner:

- **RI-2** (major; S3, `survey-plan`): the discover survey calls `apply_selection` with the values and
  the settled date of an approved `ideas` decision.
- **RI-4** (minor; spec text): `R/conflicts/commands.md` items 14 and 15 are settled by
  `idea-register.md` and `defer-add.md`.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `d::render_round_trip` | 5,000 seeded texts of the grammar read back equal | Drop the `\\` escape |
| `d::text_grammar` | A plain title passes; a tab, a newline, U+2028, empty, 151 characters: `bad_text` | Drop the U+2028 test |
| `d::slug_examples` | `Rate-limit exports`: `rate-limit-exports`; `Café déjà vu`: `cafe-deja-vu`; `日本語`: `no_slug`, and `--slug nihongo` works; 80 characters: 60, no trailing `-`; the slugs of 5.1 | Skip NFKD |
| `d::add_paths` | 3.1 on every path: keys, types, exit; `exists` leaves the bytes and `--slug other` works; the `busy` remedy | Drop the exists test |
| `d::41st_add` | 41 adds succeed | Refuse at 40 |
| `d::registry_refusal` | A body line of 1,000: written; of 1,001: `artifact_invalid`, no file | Write before the check |
| `d::list_paths` | 3.2, a corrupt entry listed | Skip unparsable entries |
| `r::class_examples` | Deleted: `deferred/a.md`, `deferred/sub/b.md`, `deferred/a b é [ab]*.md`, a report. Refused, nothing changed: a file under `research/inputs/`, an idea, a contract, `factory.toml`, `src/m.py`, a file outside, a link to `prd.md`, a file under a linked directory, `deferred/`, a missing file | Judge by the first class only |
| `r::differential` | 400 seeded paths: `retire` and the second checker agree | Add `research-inputs` to `DELETABLE` |
| `r::paths` | 3.3 on every path | Unlink before the checks |
| `g::rule_examples` | Empty registry: `ID-001`. Held: `Dark mode` (proposed), `SSO` (pursue), `Offline sync` (rejected), `Audit log` (deferred): `dark  MODE!` and `SSO` are duplicates, the other two cooldown, `Dark mode for admins` registered. One key twice in a call: the second is a duplicate with the first's id. `ID-001`, `ID-007` held: `ID-008`; `ID-999`: `ID-1000` | Next id = count + 1 |
| `g::grammar_differential` | 2,000 seeded candidate texts: command and second checker agree | Accept an extra key |
| `g::register_paths` | 3.4 on every path | Leave `cooldown` off `busy` |
| `g::reads_under_lock` | `ideas` is called with `flush.lock` held | Read before `locked` |
| `g::kill_between_writes` | `write_via_tmp` fails on file 2: file 1 is whole; the rerun returns it as `duplicate` with its id and writes the rest | Give a duplicate no id |
| `g::corrupt_registry` | A valid registry registers; with a broken idea file: exit 2 naming it, nothing written | Skip unreadable files |
| `g::apply_selection` | `pursue=ID-001,ID-003 reject=ID-002` sets three statuses and `decided`; a rerun changes nothing, also after a write failed on file 2; an unknown id, an id in two lists, a key `drop`, a linked file: refused, nothing changed | Write before all are validated |
| `g::table_ties` | The ties of section 4 | Rename a key |
| `b::examples` | No `cycles/`: empty, `units_read` 0. `waived` 0, `advisory` 0: no row, `units_read` 1. `waived` 1: one row. `advisory` 3, `waived` 2, `flaky` `["t::a"]`: three rows. No `verdict`: no row. A closed cycle is read. `_standing` `ingest` with a baseline: one row; with `{}`: none | List zero counts |
| `b::paths` | 3.5; a corrupt closure exits 2 naming it; `git status` of the state tree is unchanged | Skip a record failing its schema |
| `c::examples` | 3.6 on every path. `printf 'a\n'`: `<UTC date>.txt` holds `a\n`; an empty output is stored; `exit 3` after output stores nothing; a second run replaces | Store on a non-zero status |
| `c::budget` | Budget 1: `sleep 30` is `timeout` inside a 20 s bound, the next source `not_run`; budget 0: all `not_run` | Drop the deadline |
| `c::group_kill` | The timed-out source's grandchild is gone, as after a `KeyboardInterrupt` in the wait; a process the test started lives | `proc.kill()` for `killpg` |
| `c::bounds` | Cap set to 100: 100 bytes stored, 101 `over_cap`; `printf '\377'` is `not_utf8` | `>=` for `>` |
| `c::names` | `my source`, `a/b`, `..`: `unsafe_name`, the command not run; `Jira` with `jira`: both `duplicate_name`; renamed, it collects | Skip `safe_segment` |
| `c::registry_refusal` | With `outside_inputs`: stored; the check stood in to say `unknown_artifact_path`: that code, no file | Write before the check |
| `c::not_owned` | `inputs/<name>` a link to outside: `not_owned`, nothing written there | Drop the proof |
| `l::row_1` to `row_11`, `l::environment_errors` | The rows of 1.4 (1, 4 and 6 with a flush; 8 through `bin/vsdd` with no source, and in process with `outside_inputs` and one); the first row of 5.1 | Quote `decided`; truncate, not unlink; render the score bare; exit 1 on `ConfigError` |
| The cross test (section 4) | Seams (a) to (d) through both units | Not run here |

Worked examples [K16], each answer taken by hand from the sentence: `g::rule_examples`
(`idea-register.md`: "Duplicates and ideas in cool-down removed; the rest registered"; D5, D6);
`r::class_examples` (`retire.md`: "deletes only in the classes `deferred` and `research`");
`b::examples` (`report-debt.md`: "waivers, advisory findings and flaky inherited tests, all read from
closure records, and the debt a baseline recorded").

Environment: as the template lists; a source command in a test uses shell built-ins or an explicit
`PATH`.

## 8. Order of work, and what the builder returns

The base passes every check first. In order: the support module;
`REG`'s text, rendering and `_write_checked`; then each command with its test file (`d`, `r`, `g`, `b`,
`c`); `l`; the cross test; the eight spec files. While working: `cd next && uv run --no-sync python -m
pytest -q tests/unit/test_registers_ideas_*.py`; once before reporting, the five commands of
`ORCHESTRATION.md` 3. Not to be touched: the list of section 2 and the fence of `wave-1/ORDER.md`.

The builder returns the seven items of the template's section 8. The read-back covers the eight spec
files and a search of `rewrite/spec/` for `<date>.*` and "Not specified"; item 6 is RI-2 and RI-4
with their owners; item 7 is the cross test, not run.
