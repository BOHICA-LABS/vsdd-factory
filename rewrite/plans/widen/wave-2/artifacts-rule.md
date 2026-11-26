# Wave 2 plan: `artifacts-rule` (package H4; of S1, the lock check of `validate`)

Briefs: `rewrite/spec/packages/{H4,S1}.md`. Spec (`SP` = `rewrite/spec`): `rules/artifacts.md`,
`commands/validate.md`, `topics/{spec-lock,state-api,artifact-rules,rule-model,digests,state-commits}.md`.
Base: trunk `f8db295b` with seam 1 (`49c010cb`); no uncommitted file is planned against. Wave 1 is
planned against as promises: `../wave-1/ORDER.md` 6 and 9, and section 3 of
`../wave-1/{records-locks,catalogue,walls-write,session-rules,gate-guard}.md`. Paths as in
`../ORDER.md`; `RA` = `R/artifacts.py`, `ED` = `H/edits.py`, `AL` = `S/artifact_lock.py`, `A` =
`S/artifacts.py`, `DEC` = `S/decisions.py`. Tests: `e::`, `l::`, `v::` are
`U/test_artifacts_rule_{edits,lock,validate}.py`; `r::` is `TH/test_artifacts_rule_rule.py`; `c` is
`TH/cases/artifacts.toml`; `x::` is `X/test_hook_core__artifacts_rule.py`.

## 1. Scope

**1.1 Built.** `ED`: the text a `Write`, `Edit` or `MultiEdit` leaves. `AL`: which lock is in force for
a state path, at a write and over a tree. `RA`: the rule `artifacts` and its registry row. The lock in
`vsdd validate`; `vsdd new` asks `AL`.

**1.2 Already there.** `A` holds every check but the lock; `S/cmd_validate.py`
and `flush` call it; `Ctx.new_content` raises `ContextUnavailable`; `RULES` has no `artifacts` row.

**1.3 Left out.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The property `Ctx.new_content` | `hook-core` (section 4) | The rule calls `ED.result` (D1) |
| Kind `flag`, lock `removed` | `flags-core`: its row, and its entry in `DEC.FROZEN_KINDS` | A `lock` cell nothing answers for: `lock_unreadable` (`l::unplaced`) |
| `flush` refusing a frozen file | S2b (F1) | `vsdd validate` reports it, exit 1 (`v::tree`) |
| `NotebookEdit` into the state directory; a frozen file deleted | F2, F3 | `flush` commits no unknown path (`U/test_state_commits.py`) |

**1.4 Ordinary use.** Rule rows run through `run_hook(payload, "gate", entries=<the artifacts row>)`;
command rows through `bin/vsdd -C <root> ... --json`.

| | Must pass (source) | Test |
|---|---|---|
| a1 | demo-recorder `Write` of `AC-1.sh`, `AC-1.txt`, `report.md` in `.factory/demo/c-1/S-9.01/` (`P/methods/demo.md`, step 2) | `r::demo` |
| a2 | `Write` of a valid new file of every kind with a text sample, nothing locked (the registry's `writer` cells) | `r::kinds` |
| a3 | `Edit`, `Edit` with `replace_all`, `MultiEdit` of a story that stays valid | `r::edits` |
| a4 | A write that does not grow an over-cap file | `r::sizes` |
| a5 | Amendment live: `prd.md`, a new contract, an unaccepted ADR. Locked: the brief. No cycle open: `conventions.md` | `r::locks` |
| a6 | A write outside the state directory, or to `.factory/local/x`: no outcome here | `r::silent` |
| a7 | `[hooks.rules.artifacts] strength = "advise"` (exit 0, `rule.would_block`), `"off"`; a `vsdd-factory:spike-runner` | `r::relaxed` |
| a8 | `vsdd validate`, `--changed`, `PATH` on a locked tree nobody changed: exit 0. `vsdd new adr title=x` under an amendment; `vsdd new review-rules` with no cycle open | `v::clean`, `v::new` |
| a9 | The whole registry: a story-writer's `Write` of a valid new story | `c` |

| | Must block | Code | Test |
|---|---|---|---|
| b1 | `.factory/stories/notes.txt` | `unknown_artifact_path` | `r::unknown` |
| b2 | Locked: `prd.md`, a new contract, an asset, an unaccepted ADR; a cycle open: `conventions.md`; amendment live: an accepted ADR, a proven property, a done story | `artifact_frozen` | `r::locks`, `c` |
| b3 | No frontmatter; an unknown key; a required key absent; `status: approved`; a nested map; a 201-character line | `frontmatter_invalid` | `r::content` |
| b4 | `id` not the file name; the wrong directory; an item heading a neighbour defines | `id_mismatch` | `r::content`, `r::taken` |
| b5 | `contracts: [BC-1]`; no `## Acceptance criteria`; `src/a.py:12` in a story; a ragged table; `### AC-1 (x)`; a byte over the cap | each its own code (`SP/rules/artifacts.md`) | `r::content` |
| b6 | An `Edit` or `MultiEdit` that removes the required heading | `heading_missing` | `r::edits_bad` |
| b7 | An `Edit` whose `old_string` is absent, occurs twice, is empty; of no file | `edit_unmeasured` | `r::unmeasured` |
| b8 | `validate`: a frozen file changed since the last state commit; the set changed after approval. `vsdd new project-conventions` with a cycle open | exit 1; exit 2 | `v::tree`, `v::new` |

No corpus: the unit reads no shell text.

## 2. Files

**New.** `ED`, `AL`, `RA`; the six test files of the header; `TH/artifacts_rule_support.py`,
`TH/payloads/PreToolUse/artifacts-rule-{write,story}.json`. **Beyond `../ORDER.md`'s row** (`paths.txt`):
`AL`, the test and fixture files, the two hunks marked †.

**Extended.**
- `H/registry.py` †: one row before `# <<< rules`: `id="artifacts"`, `on=(("PreToolUse", ("Edit",
  "Write", "MultiEdit")),)`, `kind="gate"`, `fail="closed"`, `spike_exempt=True`, `summary` the
  `checks` cell of `[rules.artifacts]` in `SP/tables/rules.toml`, word for word.
- `S/cmd_validate.py`: after the built checks, `problems` gains `AL.tree_problems(root, rels,
  condition=inv.condition)`, `rels` being `None` when neither `--changed` nor a path was given. No
  existing test changes.
- `S/catalogue.py` † (`stamp`, `catalogue`'s): its lock rule becomes `lock = AL.write_lock(root,
  rel)`; not `None`: `ArtifactError(AL.reason(lock))`. `flags-core`, cut After this unit, adds
  its branch (D12: a stem kind's id and path) above this lock line and leaves it alone. Refused: F4.

**Generated.** `P/hooks/hooks.json` by `tools/build.py`.

**Spec files.**
- `SP/rules/artifacts.md`. "Validates `ctx.new_content`" gains "as `vsdd.hooks.edits.result` computes
  it; a call it cannot compute is blocked `edit_unmeasured`". The table gains `edit_unmeasured`,
  `lock_unreadable`, `criterion_contract`; `id_mismatch`: "taken: an item heading another file of
  the directory defines"; `unreadable`: "at a write, only such a neighbour". The lock paragraph
  gains D4 and "a path the predicate cannot place is refused, never taken as unlocked". New: D3, the
  cap of five blocks, the limit of 5.4; "Backstop" names `validate`'s lock. The last
  paragraph lists "a bare ISO date" (`SL1-18`) and gains "An artifact's own frontmatter is narrower:
  flat lines of at most 200 characters ([[topic:artifact-rules]]), which the registry check holds"
  (`SL1-17`). "Makes the file smaller" becomes "does not make an over-cap file larger" (D8).
- `SP/commands/validate.md`: a paragraph "The lock", D5 and D6 in full.

**Not touched.** The hook core; `A`, `DEC`, `S/commits.py`, `H/paths.py`, the policy tables; the
builders `TH/rule_projects.py`, `U/story_ready.py`, `U/state_fixtures.py`.

**Test support.** `TH/artifacts_rule_support.py`, on `U/story_ready.make_project` (a locked spec, an
open cycle) and the real stores, building the frozen states as `U/test_records_locks_pred.py` does:
`amending(root)`, `accept(root, "ADR-001")`, `prove(root, "VP-001")`, `deliver(root, "S-9.01")`,
`close_cycle(root)`. Valid texts by kind: `tests.unit.test_catalogue_validate.SAMPLES`;
other texts are strings in the tests. The payloads are tracked JSON.

## 3. Interfaces this unit provides

### 3.1 `vsdd.hooks.edits`

`result(tool: str, tool_input: Mapping, target) -> str`; `target` is the file the call lands on
(`Ctx.target`), read only for `Edit` and `MultiEdit`, as UTF-8 bytes with line ends untouched.
`EditUnreadable(ContextUnavailable)` (`H/model.py`'s class) has `code` and `message`; nothing else
leaves `result`. `CODES`: the codes below.

| Path | Result |
|---|---|
| `Write`, `content` a string | `content` |
| `Edit`: `old_string`, `new_string` strings, `replace_all` absent or a bool; `old_string` occurs once, or at least once with `replace_all` | The file's text with that occurrence, or all, replaced |
| `MultiEdit`: `edits` a non-empty list of such objects | Each applied in order to the running text |
| Another tool; a field missing or of another type; `target` `None` or no file; not readable, a directory, not UTF-8 | `not_an_edit`; `bad_input`; `no_file`; `file_unreadable` |
| `old_string` empty; occurring nowhere; more than once without `replace_all` | `old_empty`; `old_absent`; `old_ambiguous` |

Promised to `hook-core`: "`Ctx.new_content -> str` is `edits.result(self.tool,
self.tool_input, self.target)`, imported inside the property, computed once a call; an
`EditUnreadable` is raised again at each read."

### 3.2 `vsdd.state.artifact_lock` (`__all__ = []`)

- `governs(rel: str) -> str`: `"guidance"` when a glob of class `guidance` matches; `"set"` when one
  of `spec-product`, `spec-arch`, `spec-ux` does and none of `brief`; else `""`. Globs from
  `policy.load("classes")` through `glob_regex`.
- `Lock(kind: str, rel: str, artifact: str)`, frozen; `kind` is `frozen`, `guidance` or `set`.
- `write_lock(project, rel) -> Lock | None`: the lock a write of `rel` meets now (D4). It raises
  `LockUnmeasured(Exception)` for a path it cannot place, the predicates' `StoreCorrupt`, nothing else.
- `reason(lock) -> str`. `set`: "{rel}: the specification is approved and locked; it changes in an
  amendment run". `guidance`: "{rel}: guidance is locked while a cycle is open; it is edited between
  cycles". `frozen`: "{rel} is frozen: " and, by artifact kind, "an approved specification accepted
  this decision record" (`adr`), "this property is proven" (`verification-property`), "this story is
  delivered" (`story`), else "this {kind} is final".
- `taken(root, rel, text) -> list[Problem]`: `id_mismatch` for each item heading of `text`
  (`A.defined_items`) that occurs twice in it or that another file of its directory and kind
  defines, naming that file and, when `A.next_id(root, <item id>)` answers, the next free id; an
  unreadable neighbour is one `unreadable` problem. Never raises.
- `tree_problems(project, rels=None, *, condition) -> list[Problem]` (D5, D6). Never raises.

| Path of `tree_problems` | Result |
|---|---|
| Measured, nothing frozen changed | `[]` |
| A changed file under a lock that counts (D5) | `Problem(rel, "artifact_frozen", reason + "; it differs from the last state commit", "error")` |
| Whole tree, the set locked, its decision stale, no set file changed | One at `.factory/specs`: "the specification changed after <id> approved it, and the change is committed" |
| `condition` not `ready`; `changed_paths` raises; `StoreError`; `LockUnmeasured` | One `Problem(".factory" or rel, "lock_unreadable", cause, "error")` |

`vsdd validate` keeps its keys; `artifact_frozen` and `lock_unreadable` are errors (exit 1).
**Changed promises.** `validate` without a ready mount exits 1 (D6); its callers at the base (`grep
'"validate"'`: `U/test_artifacts.py`) use mounted projects with no decision. `vsdd new` of a guidance
file is refused only while a cycle is open; `reason` keeps the sentence `catalogue`'s #31 reads.

### 3.3 The rule

`vsdd.rules.artifacts.check(ctx, cfg) -> list[Block | Advise] | None`; one function, `_block(code,
rel, why, **facts)`, builds every block. `SELFTEST_CASES`: one case, `unknown_artifact_path`, a
`Write` of `{root}/.factory/stories/notes.txt` (`session_id` `selftest`, `cwd` `{root}`).

| Path | Result | Runner exit (launcher) |
|---|---|---|
| No file path, project or state form; each state form of no kind, or passing | `None` | 0 (0) |
| Only warnings | `[Advise(code, message)]` | 0 (0) |
| A problem | `[Block, ...]`, five at most, the fifth's reason ending "(and <n> more)" | 10 (2) |
| `PolicyInvalid`; another exception (`RegistryError`, `OSError`) | the runner's `policy_invalid`; `rule_error` | 10 (2) |

For each state form, in order: (1) kind `_unknown`: `check_text`'s problem. (2) `AL.write_lock`. (3)
`ED.result(ctx.tool, ctx.tool_input, ctx.target)`. (4) `A.check_text(rel, text, config=project.config,
references=None, old_size=<bytes of ctx.target, None when absent>)` and `AL.taken`: a block for each
error. An error at 1 to 3 ends the form. `Why:` is the problem's own message, or the text below.

| Code | `Why:`, when not the check's message | `Instead:` |
|---|---|---|
| `unknown_artifact_path` | | Write it at the path of its kind. Kinds here: {the globs of the kinds under `.factory/<second component>/`, eight at most} |
| `artifact_frozen` | `AL.reason(lock)` | `set`, `guidance`: Report the change you need in your result. `frozen`: Write a new {kind} for the change (an `adr`: one whose supersedes names {id}). |
| `lock_unreadable` | the lock on {rel} cannot be read: {cause} | Return blocked, kind environment. |
| `edit_unmeasured` | this {tool} call cannot be worked out: {message} | Write the whole file with the Write tool. (`Write` itself: Give the file's text as content.) |
| `frontmatter_invalid` | | Correct the frontmatter and write again. Keys of a {kind}: {the row's keys}. |
| `unreadable` | | Return blocked, kind environment. |
| Every other code of `check_text` and `taken` | | Correct that and write the file again. |

`r::remedy[<code>]` makes, as the refused caller, the write each fix names, and it passes.

## 4. Interfaces this unit needs

**At the base** (opened). `H/model.py`: `Ctx.{tool, tool_input, cwd, env, target_literal, target,
project}`, `Block`, `Advise`, `ContextUnavailable`; the project's `root` and `config`.
`A`: `kind_of`, `registry()` with `Kind.{raw, fm_spec, raw_glob}` and `Registry.raw`, `check_text`,
`changed_paths`, `Problem`. `DEC.spec_approved(project) -> (bool, str)`.
`S/store.py`: `root_of`, `safe_segment`, `StoreError`, `StoreRefused`. `S/gitrun.GitError`;
`Invocation.condition`; `policy.load`, `globs.glob_regex`; `project.FACTORY_DIR`.

**Promises planned against** (each corrected for what was built, before the cut):
- `records-locks` 3.1: `DEC.spec_locked(project)`, `guidance_locked(project)`, `artifact_locked(project,
  path)`, each raising only `StoreCorrupt`; its section 2: `DEC.FROZEN_KINDS`, kind to predicate.
- `catalogue` 3.1, 3.2: `check_text(..., items=None)`; `defined_items(text, kind) -> [(id, title)]`;
  `next_id(tree, kind, group="")`; `[[item]]` rows; the cells `format` and `lock`; D6; `stamp`;
  `SAMPLES`.
- `walls-write` 3.1: `paths.forms_of(path, project, where=None, plugin_root="") -> tuple[Form, ...]`,
  `Form(path, classes, region)`, region `state` under the resolved root's `.factory`. Its worktree
  shows a fifth argument, `raw`: if built so, D3 passes `raw=` and drops its second call. **A new
  After:** `walls-write` below this unit (`../ORDER.md` names `catalogue`, `records-locks`).
- `session-rules` 3.6: the form of `SELFTEST_CASES`.

**Seams.** Base code, real: the hook runner (`r::`), the launcher (`c`), the dispatcher (`v::`),
`flush` (`v::tree`). Same wave:
- `hook-core` 3.4: `Ctx.new_content`, as 3.1 words it. Needed only by `x::`, the seam's one
  cross test, run when this unit is stacked above `hook-core`. x1: for the three
  tools `Ctx(...).new_content == ED.result(...)`, and an absent `old_string` raises
  `EditUnreadable`, twice. x2 (`gate-guard` GG-4), with `gate-guard`'s row and a
  main-session `Edit` of `{root}/.claude/settings.json`: `"a": 1` to `"a": 2` passes; a result
  holding `"disableAllHooks": true` blocks `settings_disables`; an absent `old_string` blocks
  `settings_unmeasured`. x3 (`hook-core`'s case): an `Edit` through the runner, and a fixture rule
  reading `ctx.new_content` sees the text after the edit.
- `flags-core` (State group, cut After this unit; its P9): it adds the row
  `DEC.FROZEN_KINDS["flag"] = <predicate(project, stem) -> bool>` and, on the registry's `Kind`,
  `stem` and `id_of(rel)`, by which D4 places a flag record at any stem. Without the key D4
  answers `lock_unreadable` for every flag record.

**One home.** Read, not retyped: the class globs, the registry, `DEC`'s predicates, `forms_of`,
`changed_paths`, `safe_segment`. `AL.governs` types the five class names `digests.spec_file_set` holds
privately; `l::tie` ties the two (F5). New shared names: those of 3.1 and 3.2, and the codes
`edit_unmeasured` and `lock_unreadable` (home: `SP/rules/artifacts.md`).

**Facts about tools.**
- A typed path with `..` after a linked directory is opened physically. In a `mktemp -d` directory
  (Python 3.11.7, macOS), with `a/link -> .factory/specs/product`, `open("a/link/../x.md", "w")` made
  `.factory/specs/x.md`; `realpath(join(cwd, typed))` printed that path, and `realpath(abspath(...))`,
  which is `Ctx.target`, printed `a/x.md`.
- `Edit` carries `file_path`, `old_string`, `new_string`, `replace_all`; `Write` `file_path`, `content`
  (`rewrite/spike/probes-round-8/P8-7/a-allow/hooklog-part01.jsonl`); beyond that, Q1.

## 5. Design decisions

- **D1. The rule calls `ED.result`, not `ctx.new_content`.** The property is `hook-core`'s, and a
  fail-closed gate cannot stand in a missing one; one function serves both.
- **D2. `ED` models exact replacement and nothing else.** Any other input is `edit_unmeasured`, a
  block: `Write` is always a way through, and the spec has the rule fail closed.
- **D3. Every form is judged.** Forms: `forms_of(ctx.target_literal, project, where=ctx.cwd,
  plugin_root=<CLAUDE_PLUGIN_ROOT>)` and, when `P = realpath(join(cwd, typed file_path))` is not
  `ctx.target`, those of `P`; `rel` is the form's path below the resolved root. With `P` not
  `ctx.target`, an `Edit` or `MultiEdit` is `edit_unmeasured`: which file the platform reads is not
  known. First, a call none of whose three paths has a `.factory` component returns `None`, no
  state module imported.
- **D4. Order of the lock.** `cell` is the kind row's `lock`. (1) `cell` set and not `"spec"`: the
  kind must be a key of `DEC.FROZEN_KINDS` and the file placed, else `LockUnmeasured`: a kind with
  a `stem` cell (`flags-core`'s `Kind.stem`, read by `getattr`) is placed when `kind.id_of(rel)`
  is not `None`, any other when its file stem is a `safe_segment`; `artifact_locked(project, rel)`
  true: `frozen`. (2) `governs(rel)` is `guidance` and
  `guidance_locked`: `guidance`. (3) it is `set` and `spec_locked`: `set`. A predicate is called
  only for a path it governs.
- **D5. What `validate` checks of the lock;** the spec names the check and does not define it. A
  checked file is `artifact_frozen` when git reports it changed in the state worktree
  (`A.changed_paths`) and `write_lock` gives a lock; a `set` lock counts only when `spec_approved` is
  false: while the digest holds, the files are as approved. A whole-tree run adds 3.2's row for a
  change already committed.
- **D6. No mount, no measure.** With `condition` not `ready` nothing says what changed: one
  `lock_unreadable` error.
- **D7. "Already taken" at a write** is an item heading, the one identifier a path does not make
  unique. One number in two spellings (`ADR-0005`) is the registry's: F6.
- **D8. A write that keeps an over-cap file's size passes,** as `A._size_problem` is built.

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | Test |
|---|---|---|
| The registry or a class table does not load | `rule_error` or `policy_invalid`, exit 10 | `r::registry` |
| `factory.toml` invalid | Defaults: a raised cap does not apply | `r::config` |
| A decision, run or closure record, or `lock.json`, corrupt (`except StoreError`, the one handler in `RA`) | `lock_unreadable` naming the path | `r::corrupt`, `v::corrupt` |
| A `lock` cell nothing answers for; a stem no record can carry | `lock_unreadable` | `l::unplaced` |
| Each code of `ED.CODES`; an input that is no mapping | `edit_unmeasured`; `EditUnreadable` only | `r::unmeasured`, `e::closed` |
| A neighbour of an item file unreadable | `unreadable`, a block | `r::taken` |
| Not mounted; `git status` fails (`except (GitError, OSError, StoreError, LockUnmeasured)` in `tree_problems`) | `lock_unreadable`, exit 1 | `v::unmounted` |
| A name with a space, `é`, `*`, `[`; a spelling in another case | Judged by its form | `r::names` |

**5.2 Kill points and shared state.** None of its own: the rule and `validate` write nothing;
`stamp` reads the lock inside its `flush.lock`. A decision settled between check and write lets one
write into a locked set: the digest then reads stale (`v::tree`, 5).

**5.3 Destructive actions.** None: nothing is deleted, overwritten or moved.

**5.4 Text the unit reads but does not control.**
1. *The path of the call.* An early block; the guarantee is measured by `flush` (a changed file that
   fails `check_paths` is not committed: `U/test_state_commits.py`) and by `validate`'s lock
   (`v::tree`). Grammar: the forms of D3 in region `state`. All else: no outcome.
2. *The edit.* An early block, measured as 1. Grammar: 3.1's first three rows; all else
   `edit_unmeasured` (D2). `e::second`: 300 seeded edits against a second implementation written
   from 3.1's sentences.
3. *The file's text* is read by `A.check_text` (`catalogue`'s grammar); *the lock records* are the
   stores' own. No grant rests on either.
4. Outside the grammar, one ledger entry (F7): the platform's own normalisations of an edit; a hard
   link into the state directory; `~` in a path.

All are closed. The limit, for `SP/rules/artifacts.md`: "The write-time check reads the call as
`edits.result` models it. What reaches the disk another way, or differs from the model, is judged by
flush and by `vsdd validate`."

## 6. Findings

- **`SL1-17`**: `fixed`. (1) The reader takes the superset: built (`V/frontmatter.py`). (2) Flatness
  and the 200-character line are held for artifacts: `catalogue` D6, proven through the rule by
  `r::content` (nested, 201). (3) `SP/rules/artifacts.md` says which is which (section 2). (4)
  `SP/topics/hook-runner.md` describes the reader only; `SP/topics/artifact-rules.md` already
  calls the flat form "inside the subset": no change.
- **`SL1-18`**: `fixed`. (1) The reader reads a bare date: built
  (`U/test_frontmatter.py::test_iso_date_becomes_a_date`). (2) `SP/topics/hook-runner.md` lists it;
  `SP/rules/artifacts.md` will (section 2).
- **Handed by wave 1** (`../wave-1/ORDER.md` 9): `artifact_locked` is never read as "writable" (D4,
  `l::unplaced`); `validate` and `new` go through the lock (3.2, `v::`); GG-4: `ED` computes,
  `hook-core` wires, `x::` x2 tests.
- **Written by this unit.** F1 (S2b): `flush` commits a frozen file changed
  behind the hook; it should leave it uncommitted by `AL.tree_problems`, once the checkpoint's
  order (closure, then flush) is settled for an edit made before the freeze. F2 (H4):
  `NotebookEdit` meets no artifact check; add the atom and block `unknown_artifact_path`. F3 (S1):
  `changed_paths` leaves deletions out: a deleted done story is reported by nothing. F4: the hunk
  in `stamp`, if refused. F5 (S2a): `digests` publishes its class names; `AL.governs` reads them. F6
  (C2): an id is compared with what `mint` renders for its number. F7: 5.4, item 4. F8 (H1): taken
  by `hook-core`, whose section 2 writes the `new_content` row of `SP/topics/rule-model.md`. F9
  (spec pass):
  `SP/topics/{spec-lock,artifact-rules}.md` name `validate`'s lock and take D8's wording.

## 7. Tests

A refusal test first runs the same call accepted.

| Test | Proves | Break |
|---|---|---|
| `e::paths` | 3.1, every row: the text, or the code | Replace every occurrence without `replace_all` |
| `e::examples` | By hand: `aXbXc`, `X` to `Y`: `old_ambiguous`; with `replace_all`: `aYbYc`; `b` to nothing: `aXXc`; a `MultiEdit` whose second edit matches only the first's output; CRLF kept | Apply each edit to the original text |
| `e::closed`, `e::second` | 5.1; 5.4, item 2 | Let `KeyError` out; count overlapping matches |
| `l::governs`, `l::tie` | `prd.md`, a contract, an asset: `set`; the brief, a story: none; the two guidance files: `guidance`. A tree with one file a class: `set` exactly for `digests.spec_file_set` | Drop the `brief` exclusion |
| `l::locks` | By hand from `SP/topics/spec-lock.md`: five states (no decision; approved, cycle open; amendment live; approved, no cycle; an open decision over an approved one) by eight paths (`prd.md`, brief, `conventions.md`, an ADR accepted and not, a story done and not, a proven property) | Test `set` before `frozen`; skip the cycle |
| `l::unplaced`, `l::reasons` | D4's two refusals, with a fixture registry row; a fixture kind placed by its `id_of`; 3.2's sentences | Return `None` for an unknown `lock` cell |
| `r::demo`, `r::kinds`, `r::edits`, `r::silent`, `r::relaxed`, `r::unknown` | a1 to a3, a6, a7, b1 | Block kind `raw`; judge `ctx.target` only; ignore strength |
| `r::locks` | a5, b2; an `Edit` with an absent `old_string` on a frozen file answers `artifact_frozen` | Compute the text before the lock |
| `r::content`, `r::edits_bad`, `r::taken` | b3 to b6, one case a code; an item in a neighbour, twice in the text, free | Pass `references=root`; skip `taken` |
| `r::sizes` | Cap `c`, from the spec's sentence: no file, `c`: pass; `c+1`: block; old `c+10`, new `c+9` and `c+10`: pass; `c+11`: block; old `c-1`, new `c+1`: block | Pass no `old_size` |
| `r::unmeasured`, `r::remedy[...]` | b7, each code; D3's `..` case; 3.3's fixes | Pass on `EditUnreadable`; list a glob of no kind |
| `r::forms` | A link in `.factory/demo/` to `prd.md`; `a/link/../x.md` into `specs/`; the root through an alias: each judged where it lands | Drop the second `forms_of` call |
| `r::registry`, `r::config`, `r::corrupt`, `r::names`, `r::five`, `r::warning` | 5.1; seven problems give five blocks and "(and 2 more"; a warning, with `unknown_policy` patched to `warn` | Catch `Exception`; emit all seven; block on a warning |
| `v::clean`, `v::new` | a8, b8's `new` | Report an unchanged frozen file |
| `v::tree` | D5, by hand, locked unless said: (1) nothing changed: none; (2) `prd.md` edited: one, on it; (3) a new contract, untracked: one; (4) written, approved, never flushed: none; (5) edited, flushed, whole tree: one at `.factory/specs`; with `--changed`: none; (6) a done story edited: one; (7) `conventions.md` edited, cycle open: one; closed: none; (8) amendment live: `prd.md` edited: none; an accepted ADR: one; (9) `PATH` of an unchanged frozen file while another changed: none | Compare with `spec_locked` alone; drop the tree row |
| `v::unmounted`, `v::corrupt` | D6; 5.1 | Return `[]` when `changed_paths` raises |
| `c` (`[[case]]`, `launcher = true`) | Block: `develop-checkout`, `artifacts-rule-write.json` at `{root}/.factory/specs/product/prd.md`: `artifact_frozen`. Allow: `story-after-red`, `artifacts-rule-story.json`: a story-writer's valid `{root}/.factory/stories/E-9/S-9.02.md` | Remove the row |
| `x::` x1, x2, x3 | Section 4; not run here | Leave the property raising |

Environment: the template's list. `r::names` and `v::clean` use a project path with a space and
`é`; child processes get `U/_repo.py`'s closed environment.

## 8. Order of work, and what the builder returns

On the base before the start: seam 1, `records-locks`, `catalogue`, `walls-write`. Steps: `ED` and
`e::`; `AL` and `l::`; `RA`, the row, `tools/build.py`, `c`, `r::`; the `validate` hunk and `v::`;
the `stamp` hunk; `x::`; the spec files. While working: `uv run --no-sync python -m pytest
tests/unit/test_artifacts*.py tests/unit/test_catalogue_*.py tests/hooks/test_artifacts_rule_*.py
tests/hooks/test_rule_*.py tests/lint/test_hooks_wiring.py`. Before reporting: every check of
`../ORCHESTRATION.md` 3. Not to be touched: section 2's list, and any line of `S/cmd_validate.py`
or `stamp` beyond the hunks.

Return the template's seven items, F1 to F9 by name, and what each promise of 4 was built as.

**Open question, a probe (Q1).** What do the platform's `Edit`, `MultiEdit` and `Write` put on disk:
is an `old_string` that matches only after quote or line-end normalisation applied; is `new_string`
written byte for byte; is `file_path` opened as typed; does `MultiEdit` still exist? "Exactly as
3.1" changes nothing; anything else becomes a row of `ED.result`.
