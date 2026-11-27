# Wave 3 plan: `flags-plan` (package F5; F1, the rest)

Briefs: `SP/packages/{F5,F1}.md` (`SP` = `rewrite/spec`). Spec: `SP/tables/{flag-checks,flag-config-keys}.toml`,
`SP/config/flags.md`, `SP/artifacts/flag.md`, `SP/topics/flag-system-choice.md`. Base: trunk `8e1bbf81`.
Planned against its code (section 4, "at the base") and against promises of the units it comes
after:
`../wave-2/flags-core.md` 3.2 to 3.5, D12; `gate-plan.md` 3.1 to 3.3, D9; `survey-plan.md` 3.4;
`status.md` 3.3; beneath them `config-set.md` 3.2 and `../wave-1/cycles.md` 3.3. A name marked † is not
in the promise: it is read in the built unit when the plan is corrected at the cut.
Paths as `../ORDER.md`; `F` = `V/flags`; `PC`, `FL` = `F/{plan_checks,fill}.py`; `ST`, `RC`, `SC`,
`SCK` = `F/{settings,records,scanner,story_checks}.py`; `PL` = `G/planlib.py`; `FR` = `S/surveys`;
`SR` = `S/status_report.py`; `A`, `K` = `S/{artifacts,catalogue}.py`; `FT` = `.factory/factory.toml`;
`TC` = the toolchain file; "head" = the integration head (D5); "on" = `ST.state` is `on`; `RS` =
`RESOLUTIONS-state.md` here.

## 1. Scope

**1.1 Built.** F-CHOICE as the part `flags` of `vsdd gate spec`; F-RECORD's plan part, F-REQUIRE and
F-READY in `vsdd gate plan`, whole plan and `--story`; `metrics.flags` in both results and their
evidence. F-FILL as a survey row: `[flags.approved]` kept equal to the approved proposal, and the
inherited records. The flag lines of `vsdd status` and the briefing. `vsdd config set flags.<key>`
(FC-6). The scanner reading a commit that is not checked out.

**1.2 Already there.** Nothing of F5; of F1, what `flags-core` promises.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile (test) |
|---|---|---|
| F-APPROVE: `approve flags=<source>` | `flags-lifecycle` (5) | No decision carries `flags`: `[flags.approved]` gets no `enabled` (D11); a person's `enabled = true` turns flags on (f2, l1) |
| The flag lines of the `spec` and `plan` packets | `flags-lifecycle` (5): FP-3 | `metrics.flags`, `vsdd status` |
| A hub | `hub-state` (4): FP-6 | F-CHOICE, F-READY fail "hub layout is not built yet"; F-FILL copies, scans nothing (c7, f5) |
| F-FILL in `survey story` | `survey-build` (3), SP-F4 | Another workflow's survey fills (x1) |

**1.4 Ordinary use.** Each row through `bin/vsdd` in a project of `U/flags_plan_project.py`. Rows 1 to 7
must work; 8 to 10 must be refused.

| # | Row | Test |
|---|---|---|
| 1 | clerk: `vsdd gate spec`, a valid proposal with `enabled = true`; no `[flags]` table and no ingest | c1 |
| 2 | architect, fix round: `vsdd gate spec --only flags` | c8 |
| 3 | clerk: `vsdd gate plan`: flags off and no story names one; on, stories behind flags, one exempt | q1, q2 |
| 4 | story-writer: `vsdd gate plan --story S-1.02 --run <id>` | q4 |
| 5 | `vsdd survey plan` after `spec approve`, twice; where nothing names flags no file changes | f1, f7 |
| 6 | A person: `vsdd config set flags.require all`, `flags.enabled true` | l1 |
| 7 | `vsdd status`, `--json`; the briefing at `SessionStart` | s1 |
| 8 | `gate spec`: an ingested project whose `TC` gives no `detected`; `enabled = true` with no `decision`; each other clause: exit 1, owner `architect` | c2 |
| 9 | `gate plan`: a story with `flag` while not on; on: a required story with neither `flag` nor `flag_exempt`; a new record of `type: unknown`; each other clause: exit 1, owner `story-writer`; `--story` admits nothing | q1, q2, r1, y1, q4 |
| 10 | `vsdd config set flags.decision ADR-001`; `flags.require sometimes`: exit 2 | l1 |

No shell text is read. The corpus gains `flags-plan-1`: `vsdd gate spec --only flags`, `root`,
`vsdd-factory:architect`.

## 2. Files

**New.** `PC`, `FL`; `FR/row_flags_fill.py`; `S/status_flags.py`; `U/flags_plan_project.py`;
`U/test_flags_plan_{choice,record,require,ready,fill,status,scan,leaf}.py`;
`X/test_{survey_build,team_sync}__flags_plan.py`.

**Extended** (each a named hunk).
- `G/gate_spec.py` (`gate-plan`): the row `("F-CHOICE", …)` last in `CHECKS`; `--only flags` accepted,
  running that row alone over 3.1's files, and no class part runs it; one statement of its own,
  after `metrics` is built (the dict literal is not edited; `wf-spec`: `metrics["items"]`),
  sets `metrics["flags"]`, and its `PC.evidence_form` in the evidence record.
- `PL`, `G/gate_plan.py`: three rows last in `PLAN_CHECKS`, both scopes; the same statement in
  `measure` and `measure_story`.
- `SC`, `S/gitrun.py`: 3.3 (appended: `git()`, which `team-sync` rewrites first, is not
  changed). `K.stamp`: the keyword `tidy` (3.4). `A`: `headings = _headings`, a public name.
  `V/config.py`: a fifth form in `leaf` (3.5). Orders: `ORDER.md` 8.
- Additive: `Section("flags", "vsdd.state.status_flags")` between `SR`'s markers; the corpus entry.
- Other units' tests that change, each returned by name: `gate-plan`'s exact `metrics` key
  sets and `--only` parts; `config-set`'s `KT::test_leaf_table` for a `flags.*` key.

**Story-path statements changed.** None: modules, rows and keywords with today's default.

**Generated.** None; no schema is added or edited (`RS` P7, P8).

**Spec files.** `SP/tables/flag-checks.toml`: the header's "Built when…" lines name the two modules,
and it gains the table of `metrics.flags` for each gate (`RS` P7);
F-CHOICE: D1 to D3, D5 ("the local branch `[branches].integration`, not fetched"), D6; F-FILL: D11,
D12, D14 ("the briefing and `vsdd status` announce each for a day"), D15; F-RECORD: D7, D8; F-REQUIRE:
D8, D9; F-READY: D10. `SP/config/flags.md`: "`vsdd config set flags.<key>` writes a person's key".
`SP/artifacts/flag.md`: "(F-FILL)" gains "for any key the `id` cell takes".

**Not touched.** `S/survey.py`, `S/checkpoint.py`, `FR/__init__.py`; `P/schemas/`; `ST`, `RC`;
`flags-story`'s files; other units' project builders. **Test support.** `U/flags_plan_project.py` on
`U/{flags_project,gate_plan_project,survey_plan_project}.py`: `proposal(root, **keys)` (a valid `TC` with
`[flags]`, its decision record and four contracts), `approve(root, flags="")`,
`product(root, files)` (a commit on the integration branch; one path is `sp ace/é.py`).

## 3. Interfaces this unit provides

**3.1 `PC`.** `Outcome(findings: tuple[dict, ...], metrics: dict)`; `choice(project) -> Outcome`;
`plan(project, cycle, *, story="") -> Outcome`; `departures(project, cycle) -> list[dict]`, each
`{story, departs, flag, reason}`: `exempt`, a story `flags.require` asks for with `flag_exempt`;
`flagged`, one it does not ask for behind a flag; `[]` unless on. `CHOICE_REQUIRED`, the eleven
keys of F-CHOICE's "missing or empty" list; `required_empty(config, keys) -> list[str]`; `HEADINGS`,
rows `(heading, when)`; `integration_head(project, config) -> str`. Only `ConfigError` of `FT` leaves
them. `_metrics` builds nine keys on every path: `state`; `ran` (check ids); `head`; `counts` (`null` or
`{keyed, unkeyed, bypasses}`); `would_require` (ids); `exempt` (`{story, reason}`); `permanent` (`{key,
permanent_because, default_because}`); `unmeasured`; `more`
(entries past `LIST_MAX = 40` a list; a text is cut at 200). `evidence_form(metrics) -> dict` (`RS` P7):
what the evidence record holds, counts and ids only. A finding has the `key`
`<check>:<code>:<subject>`, its owner and `location.path`, from `gate-plan`'s builder†.

| Ends | `findings` | `ran` | `counts` |
|---|---|---|---|
| `choice`: no `[flags]` in `TC`, no ingest closure | none | `[]` | `null` |
| The table says no, or gives no `enabled` | none | F-CHOICE | `null` |
| `enabled = true`, the head scanned | none, or one a clause | F-CHOICE | three integers |
| A clause fails before the scan; a row of 5.1 | one a clause; `unmeasured` | F-CHOICE | `null` |
| `plan`: not on | one a story key set (M1); `would_require` listed | F-REQUIRE | `null` |
| On | none, or one a clause; `exempt`, `permanent` listed | the three | `null` |
| A row of 5.1 | `unmeasured`, naming the key or file | as far as it ran | `null` |

In the gates (`gate-plan` 3.2, 3.3): exit 0 with no finding, else 1 with `passed: false`; `--only flags`
with `ran` empty is that gate's "nothing to check". The part's files, for `sha`: `TC`, the decision
record, the four contracts.

**3.2 `FL`.** `fill(root, *, now=None) -> dict`, never raises; `_result` builds eight keys: `state`,
`approved` (keys changed), `recorded`, `disagree`, `skipped` (`{key, reason}`), `scanned`, `head`, `error`.
`FR/row_flags_fill.py`: `ROWS = (FR.Row("survey", "settle", "flags_fill", step),)`. `step(ctx)`
calls `fill(ctx.root)` only in a run that holds the lock (`RS` P12), raises nothing, and adds a
`refused` answer's `error` to `config.notes`†. `MEMORY = "local/flags.json"`: `{schema: 1, head, patterns, disagree, refused: null | {at,
error}, announce: {at, approved, recorded, recorded_more}}`, cap 4,000; `memory(root) -> dict`.

| Path | `state` | Written |
|---|---|---|
| Not on, and no approved spec or the table equal | `none`, `current` | nothing |
| The table differs | `filled` | `FT`, the memory |
| On: head or patterns new; both as remembered | `filled` or `current`, `scanned: true`; `current`, `scanned: false` | a record a new key, the memory; nothing |
| A row of 5.1 | `refused`, `error`; the lists hold what was done | what was done before it; the memory's `refused` |

**3.3 `SC`.** `scan(…, rev="")`: with `rev`, `tree` is any work tree of the repository and a file's bytes
are the blob `rev:<file>`; a path that is no regular blob there is `unreadable`. The files are mapped
to blob ids by one `ls-tree` (fact 1; modes 100644 and 100755) and the child reads each by id from one
`cat-file --batch` (fact 2). `files_at(tree, rev) -> list[str]`: the regular files of `rev`, raw names;
`[]` for `rev == ""`; raises `GitError`. `gitrun.cat_file_batch(cwd) -> subprocess.Popen`, with
`git_bytes`'s environment†.

**3.4 `K.stamp(root, kind, name="", values=None, *, config, tidy=True)`.** `tidy=False` holds a stem
kind's name to the row's `id` cell in place of `RC.TIDY_RE`.

**3.5 `config.leaf("flags.<k>")`**, `k` in `ST.PERSON_KEYS`: `Leaf(key, ("flags",), k, kind, choices)`,
by `ST.KEYS`†; any other `flags.*` key stays `None`.

**3.6 `S/status_flags.py`.** `collect` adds the key `flags`: `null` when off with no `fill`, else `{state, require,
decision, overrides, key_env_set, stories, stories_more, fill}` (`stories`: 20 of `departures` at
most; `fill`: the memory's `announce` and `disagree` while `announce.at` is under 24 hours old, else
`null`). `FLAGS_BYTES = 1500` bounds the key (`RS` P8). `problems`: `flags_requested` ("flags
requested, flag system not chosen"); `flag_key_in_session`, naming each variable of
`flags.key_env` set and not empty in the process's environment, never its value;
`flag_defaults_disagree`; `flags_fill_refused` (`RS` P12). `brief`: three lines at most, slot
`problems`, each cut at 160 characters. `report`: the state, the overrides, one line a story.

**Messages with a remedy** (m1 applies each, then the check passes). M1 "<story>: `<key>` is set, but
flags are <state> here; remove the key". M2 "<story> must ship behind a flag (`flags.require`
is <value>): name one in `flag`, or give `flag_exempt: <reason>`". M3 "`flags.<key>` is empty, so <check>
cannot measure: an approved proposal sets it, or a person writes it under `[flags]`". M4 "this project
was ingested: the toolchain file needs `[flags]` with `detected = true` or `false`". M5 (`fill`)
"`[flags.approved]` is not a table of its own; remove the `approved` lines from `[flags]`".

**Changed promises.** `gate-result.metrics` and the evidence of `spec` and `plan` gain `flags`; `leaf`
answers for more keys. Callers by `grep` at the cut: section 2's tests.

## 4. Interfaces this unit needs

**At the base** (each opened): `gitrun.{git, GitError}`; `store.{locked, write_via_tmp, write_record,
read_record, StoreError}`; `config.{load, loads, ConfigError}`; `project.path_class(path, *, root,
config)` (a dict serves as config); `globs.glob_regex`; `K.{entries, stamp}`; `A.{load_artifact,
ArtifactError, _headings}`; `decisions.{spec_approved, decisions_list, story_done}`;
`digests.spec_file_set`; `cycles.{cycle_read, closure_read}`; `story_unit.kind_has_red_gate`;
`locks.lock_entries`; the `finding` schema.

**Promised, in the base at the cut.** `flags-core`: 3.3 to
3.5, `gitrun.git_bytes`, the stem branch of `stamp`. `gate-plan`: `gate_spec.CHECKS` rows `(id,
fn(scope))`, `PL.PLAN_CHECKS` rows `(id, scopes, fn)`, `PL.owner_of`, and †: the finding builder, the
lister of a cycle's stories, D9's reader of the local head, the place the record is written.
`survey-plan`: `FR.Row`, `FR.Ctx.{root, run_id}`, the step `settle`, which applies the
toolchain (T21). `status`: `SR.SECTIONS`, the verbs, `BRIEF_SLOTS`. `config-set`: `leaf`, `Leaf`.
`cycles`: `toolchain.TOOLCHAIN_REL`, `STANDING`.

**Same wave** (`RS` 2, 3). `flags-story`, cut before this unit (P6): `SCK.{criteria_texts,
names_flag_off, reads, bypasses}` are read, never built again. `survey-build`: the story survey
runs the rows of the `survey` table (SP-F4): x1. `team-sync` (P8): x2.

**One home.** Read, not retyped: `ST.KEYS`; the story kinds and `red_gate`; the registry's id cells;
the encoded and the tidy form (`RC`); `requires_flag`. New shared names: those of section 3. The
headings are typed in `PC.HEADINGS`; c5 holds them against the topic file.

**Facts about tools** (`mktemp -d`; git 2.50.1, Python 3.11.7, macOS).
1. `git ls-tree -r -z HEAD`, NUL shown as `|`: `120000 blob 67d2…\tsrc/link.py|100644 blob
   587b…\tsrc/new⏎line.py|100644 blob a3cb…\tsrc/sp ace/é.py|`. An unknown commit: "fatal: Not a valid
   object name nosuch", 128.
2. `git cat-file --batch`, fed an id: `a3cb… blob 10⏎`, ten bytes, `⏎`; an absent id: `0000…0001
   missing⏎`.
3. `git rev-parse --verify --quiet 'refs/heads/<b>^{commit}'`: the id, exit 0; nothing and exit 1 for
   an absent branch and for an unborn one.
4. `tomllib` read `[flags.approved]` with the sub-tables `contracts` and `repo."my repo"`, its strings
   from `json.dumps(s, ensure_ascii=False)`, back to the same values; `\x7f` in a string raised "Illegal
   character"; `[flags.approved]` after `approved.enabled = true` raised "Cannot declare … twice".

## 5. Design decisions

- **D1.** F-CHOICE first applies `ST.check(table, "approved", …)`: its `ConfigError` is the one finding
  `invalid`, whatever `enabled` says. The rest
  of the list after "With `enabled = true`" applies only then.
- **D2.** After an ingest (`closure_read(project, STANDING, "ingest")` exists) a `TC` with no `[flags]`
  table is refused as one with no `detected` (M4).
- **D3. A glob is in a class** when it is relative with no `..` segment and no `\`; its sample (each `**`,
  `*`, `?` written `x`) has that class; and so has every file of the head it matches. The class is
  `path_class` under the paths in force: `FT`'s `[paths]`, an empty class list taken from `TC`'s.
- **D4. A heading is present** when `A.headings(body)` holds its text, compared without case, and a line
  that is neither blank nor a heading stands before the next heading of its level or above.
- **D5. The head** is `gate-plan`'s D9 reading†, the local branch `[branches].integration`, never
  fetched (fact 3); an absent or unborn branch is an empty tree, `""`.
- **D6. Counts,** over the head's `source` files: `keyed` and `unkeyed` are `SCK.reads`',
  `bypasses` `SCK.bypasses`', each with `rev` the head. A whole tree has no marked line.
- **D7.** A `default` parses as `boolean` (`true`, `false`), `number` (`float()` takes it), `structure`
  (`json.loads` gives an object or a list) or `string` (any text). `remove_when` is `date:` and a day
  `date.fromisoformat` takes, as `\d{4}-\d{2}-\d{2}`, or `after:` and a `[story]` or `[epic]` id.
- **D8. Judged:** the cycle's stories† neither `dropped`, delivered nor descoped (`RS` P11), and
  the records `active` and not `removed`; with `--story`, that story and the records it owns or
  names; so too `departures`.
- **D9.** "The product exists" is a non-empty `baseline` in the cycle record.
- **D10. The chain** of a story is every story reached over `depends_on`, itself and dropped stories
  left out, a ring walked once.
- **D11. `enabled` in `[flags.approved]`.** False when the proposal says false. Else, among the `spec`
  decisions stored `approved` whose `accepted` holds the proposal's `decision` and whose `values` hold
  `flags`, the one settled last decides: true when the value is the proposal's `source`, false for
  `decline`. Otherwise the key is left out. Every other key is copied as written.
- **D12.** The row runs in every frame whose run holds its lock (3.2), after the toolchain is
  applied and so after both first preconditions (D36). `fill` reads, decides and writes `FT` and the memory under `flush.lock` (3 s);
  the scan runs outside it.
- **D13. The edit.** The region is each header line `[flags.approved]` or `[flags.approved.…]` with
  the lines down to the next header that is neither. The new block replaces the first region, or is
  appended; later regions go. It is the header, a comment naming the survey, the scalar and list keys
  in `ST.KEYS` order, then a sub-table for `contracts` and each `repo.<name>`.
- **D14.** The memory holds the last scan's head and a digest of the read and bypass patterns and the
  `interface` globs. A run that changes something merges into `announce` and stamps `at`; the lines
  show for 24 hours.
- **D15. An inherited record:** `stamp(root, "flag", key, {title: key, type: "unknown", origin:
  "inherited", lifetime: "unknown"[, default]}, tidy=False)`, for each key a read pattern, or a bypass
  pattern with `key`, captured not empty and no record has. `default` when the captured fallbacks are
  one value; two distinct ones put the key in `disagree`. A key `stamp` refuses goes to `skipped`.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `TC` absent after an ingest; not TOML; `[flags]` no table | `no_detected` (M4); `unmeasured` naming the file | c7 |
| The decision record or a contract unreadable; `K.entries` raises; git fails; a scan not `measured` | `unmeasured` naming the file or the reason; never a pass, never counts | c7, q3 |
| On, and a key of `CHOICE_REQUIRED` the check reads is empty; a story that does not parse; a hub | `unmeasured` (M3; the file; "hub layout is not built yet") | q3, c7 |
| A glob with `..`, a leading `/`, a `\`; a head file `sp ace/é.py`, one with a newline, a link | refused; scanned; the link is no file | c6, n1 |
| `fill`: `FT` invalid; the lock busy; the new text not measured (5.3); a scan not measured; a hub | `refused` with `error` (a note, the memory, a status problem: `RS` P12); `FT` untouched; the next survey tries again; `plan` is `unmeasured` meanwhile | f5, q3 |
| `fill`: a key with a newline or outer white space, or over the name limit; `a/b`, `Legacy Flag é`; 300 new keys | `skipped`; recorded at its stem; all recorded, `recorded_more` | f4 |
| `status_flags`: `FT` invalid; the memory corrupt; a story unreadable | `status`'s own `unreadable`; no `fill`; that story left out | s2 |
| `files_at`, `scan(rev=)`: an unknown commit, no repository; a blob gone | `GitError`, `failed`; that file `unreadable` | n2 |

One `except` each in `PC` and `FL`, for `GitError`, `StoreError`, `ArtifactError`, `ConfigError` (of the
proposal), `OSError`, `ValueError`: it makes `unmeasured`, in `FL` `refused`. None broad.

**5.2 Kill points and shared state.** `fill` writes (1) `FT`, by `write_via_tmp`, under the lock; (2)
each record, by `stamp`, which links into place and never replaces; (3) the memory. A kill after 1: the
next survey finds the table equal and scans. During 2: it scans again and stamps the rest. Before 3:
the next run announces only its own work. `FT` and the memory have one lock, `flush.lock`; the
comparison and the write are both under it (f6).

**5.3 Destructive actions.** One: rewriting `FT`, a person's file. The proof, on the bytes read under
the lock: the new text parses; its parse is the old one but for `flags.approved`, which is the target;
`config.loads` takes it; every old line outside the region is there, in order. If not, nothing is
written and M5 or the parse error is the `error` (f3).

**5.4 Text the unit reads but does not control.** All closed.
1. `TC`'s `[flags]`: a grant. Grammar: `ST.check`, then the clause table; all else is a finding. c3: a
   second checker written from the `refuses` cell, 300 seeded tables.
2. The decision record's headings: D4. c5: a second reader by regular expression, 200 bodies.
3. Globs, `remove_when`, `default`: D3, D7. `flag off` in a criterion (`SCK`'s): an early block;
   the red gate measures the off state (F-STATES).
4. `FT`'s text: D13, measured by 5.3. f3 builds the expected parse from the old parse and the target
   over generated files (comments, CRLF, the region first, last, twice, a quoted repository name,
   dotted and inline `approved`).

## 6. Findings

No triage entry names this unit (F1's five are `flags-core`'s). Handed on with no ledger entry
(`../wave-2/ORDER.md` 9):
- **FC-6** (`fixed`). (1) `leaf` answers for a person's key, and (2) `config set` writes it and the
  loader takes it: l1. (3) Any other `flags.*` key is refused: l2.
- **The `rev` keyword** (`fixed`): n1, n2.

Written here. **FP-1** (S1): `topics/state-layout.md` lists `local/flags.json`, F-FILL's
memory. **FP-2** (S2c): `topics/briefing.md` and `status-report.md` gain 3.6's lines. **FP-3** (F3):
the `plan` packet prints `PC.departures`, the `spec` packet `metrics.flags.counts`.
**FP-4**: withdrawn. **FP-5** (G5): `commands/gate-spec.md`: "`--only
flags` runs F-CHOICE alone; a class part does not run it". **FP-6** (`hub-state`): 1.3's row.

## 7. Tests

`c`, `r`, `q`, `y`, `f`, `s`, `n`, `l`: the eight test files of section 2, in order; a test is
`test_<id>_` and words of its row. "By clause": a failing and a passing case for each clause of the
check's `refuses` cell. A refusal test first runs the same input accepted.

| # | Proves | Break |
|---|---|---|
| c1 | 3.1's table, 1.4 row 1: nine keys on every path, exit codes; the evidence record at the maxima is written | drop `counts` when not scanned; record the lists whole |
| c2 | F-CHOICE by clause; D2; `kill_switch_seconds = 0` is a value; a missing contract is `product-owner`'s | drop a key of `CHOICE_REQUIRED` |
| c3, c5 | 5.4.1, 5.4.2; D4 by hand: absent; a blank line under it; a sub-heading alone, and with text; in a fence; lower case; a conditional heading only in its case | count a heading as text |
| c4 | D6 by hand: `flag("a")`, `flag(name)`, `flag("a", true)`: 2 keyed, 1 unkeyed; a bypass in an interface file 0, elsewhere 1; an empty tree all 0 | count a bypass in the interface |
| c6 | D3 by hand: `src/flags/**/*.py` under `source = ["src/**"]` passes; `lib/*.py` fails; a matched head file classed `tests` fails; `[paths]` set only in `TC` passes; `../x`; the runbook in and out of `docs` | test the sample only |
| c7, q3 | 5.1 rows 1 to 3, for each check; the memory's `refused` | pass on a stopped scan; pass with `runbook` empty; pass after a refused fill |
| c8 | 1.4 row 2: that row alone; `--only architecture` leaves it out; no table: "nothing to check" | run it under a class part |
| r1 | F-RECORD by clause; `Foo`; `a.b` beside `a_b`; an inherited `unknown` passes; `permanent` at 40 and 41 (`more` 1), a reason of 201 characters cut | judge inherited as new |
| r2 | D7 by hand: `date:2027-01-31` passes, `date:2027-02-30`, `date:27-1-1` fail; `after:` a story, a dropped one, an epic with one live story, one all dropped, an unknown id; `maybe`, `1e3`, `{}`, `x` by type | accept any `after:` |
| q1 | not on (off, requested): each of the four keys refused; `would_require` by hand for each `require`, with and without a baseline; 1.4 row 3 | list only when on |
| q2 | F-REQUIRE by clause; by hand: required with neither, with `flag_exempt` (listed), with both; not required with a flag passes; an owner off the chain and not delivered, then delivered, then two steps up the chain; a descoped story is not judged; the criterion clause answers as `flags-story`'s s4 over 200 generated bodies | a reader of its own; judge the descoped |
| q4 | 1.4 rows 4, 9: that story and its records only; a failing flag check admits nothing | judge the whole plan |
| y1 | F-READY by clause; D10 by hand: no chain; a chain story citing `fallback`; the story itself citing it; a ring; the interface at the head; `kill_switch` cited by a `docs` and by a `feature` story | let the story itself count |
| f1 | 3.2's table, 1.4 row 5: the table equal to the proposal; the second run writes nothing | drop `skipped` on `none` |
| f2 | D11 by hand: false; true with no accepting decision; one without `flags`; `named` for `named`; `existing` for `named`; `decline`; `decline` then `named`, and reversed; a value on a decision accepting another record; one stored `revise`; the state after each, with and without a person's `enabled` | take the first decision |
| f3 | 5.3, 5.4.4: the differential; the proof failing, `FT` is byte for byte the same; a pattern with `\x7f` | skip the line test |
| f4 | D15, 5.1's key row: fallbacks equal, two distinct, none; a recorded key is left; a bypass with and without `key` | take the first fallback |
| f5, f6 | 5.1's `fill` row; a run holding no lock: no call; 5.2: a raise after each write, then the next run; two processes leave one valid table | write outside the lock; fill in `discover` |
| f7 | nothing names flags: no file changes; D14: the same head skips the scan, a new commit or pattern scans | key the memory on the head alone |
| s1 | 3.6, 1.4 row 7, also through the `session-briefing` row: silent when off; requested; on with overrides, an exempt story, one flagged, a delivered one not; `fill` at 23 and 25 hours | show the lines while off |
| s2 | 5.1's status row; a variable of `key_env` set, empty, unset: named, not, not, its value nowhere; 20 and 21 stories; the key at its maxima under `FLAGS_BYTES` | print the value; no cut |
| n1, n2 | `scan(rev=)` gives what a checkout of that commit gives, over fact 1's names and a `\xff` file; a changed work tree file is read as committed; 5.1's last row | read the work tree |
| l1, l2 | 1.4 rows 6, 10; each key of `PERSON_KEYS` set to its `ST.samples()` value, then loaded; a proposal's key is `None` | answer for `decision` |
| m1 | M1 to M5: each remedy applied, then the check passes | name a key the story lacks |
| x1, x2 | section 4, written, not run. x1: `bin/vsdd survey story` calls the row. x2: `RS` P8 | - |

Environment: the template's and `ORDER.md` 6.4; a scan test waits at most 20 s. While working, from `next/`: `uv run
--no-sync python -m pytest -q tests/unit/test_flags_plan_*.py
tests/unit/test_{flags_core,flags_story,gate_plan,status}_*.py tests/hooks/test_ordinary_commands.py`.

## 8. Order of work, and what the builder returns

Before the start: `flags-core`, `gate-plan`, `survey-plan`, `status`, `flags-story` and `team-sync`
on the trunk, and this plan corrected for each † and for the place of the toolchain step.
Steps: (1) `SC`, `gitrun`; (2) `PC.choice`, the hunk of `gate_spec`; (3) the plan checks, their hunk;
(4) `stamp`'s keyword, `FL`, the row; (5) `status_flags`, its row; (6) `leaf`; (7) m1, x1, the corpus
entry; (8) the spec files, then `python3 -B rewrite/tools/spec_lint.py`. The whole suite and
`tools/check.py static` once before reporting. Not to be touched: section 2's list; any existing
statement of a file section 2 extends.

Return the template's seven items; FP-1 to FP-6, in `extra-widen-flags-plan.json`; each test of
another unit that was changed; each † as resolved.

**Open question** (probe P10-7). Does a variable set only by the Bash tool's shell start-up reach
a hook process? No: the briefing's key warning is a lower bound; a sentence in `SP/config/flags.md`.
