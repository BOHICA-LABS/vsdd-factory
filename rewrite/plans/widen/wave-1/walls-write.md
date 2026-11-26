# Wave 1 plan: `walls-write` (package H3, the write half)

Unit `walls-write`, wave 1, package H3 (`rewrite/spec/packages/H3.md`). Spec, under `rewrite/spec/`:
`rules/write-scopes.md`, `topics/information-walls.md`, `rule-model.md`, `rules/tests-first.md`.
Base: `widen/seam-1` on trunk `6d2ae47e`, the commit every interface was read at. Paths as in
`../ORDER.md`; `{wt}` is a story worktree, `{root}` the
project root.

## 1. Scope

**1.1 Built by this unit.** The rule `write-scopes`: every path a file tool or a readable `Bash` write
would change is held to the seven checks of `write-scopes.md` against the caller's wall row. In
`H/paths.py`: the `reference` class, a class answer per form of a path, the rest of
`S3R-hook-runner-b-6`, `/tmp`, the on-disk spelling where a filesystem folds case, check 5's
predicate. In `classes.toml`: a `route` for each product class.

**1.2 Already there.** `H/paths.py`: `classes_of` over `_forms`, `_anchored`, `_classify`. `H/model.py`:
`Ctx.target_literal`, `command`, `row`, `project_at`, `story_at`, `cwd`, `env`; `Block`. `H/writes.py`:
`write_targets(seg)`, `shell_command_targets(seg)`. `H/policy.py`: `PolicyRow`, `PolicyInvalid`.
`classes.toml`: `route` on `config` and `holdout`; `[reference]` listed, never matched (F4).

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| `@<method>` grants; the resolved method is private to the fenced `story_unit` | `rules-order` (2): `story_unit` publishes `stage_method(root, story, agent) -> str`, `_method_holds` calls it (a hunk), the three `@repo-setup` cases (m1 to m3) flip | The grant never counts; where only it could grant, `method_grant_unread`: `test_scope_case[m1..m3]` |
| The spike runner's platform and ledger worktrees as `own-worktree` | `spike-bounds` (2) | Only `.worktrees/` counts; else `class_not_granted`: b9 |
| The remedy `status --fix`; the skills a route names | `status` (2); `skills-authoring` (3) | The text is printed; the owner's test runs it |

**1.4 Ordinary use.** Each row is one or more `[[scope_case]]` entries of `TH/cases/write-scopes.toml`,
run as `TH/test_walls_write_examples.py::test_scope_case[<id>]` through `run_hook` with `entries=`
naming this unit's row (and `tests-first`'s for w1, w2): exit 0, or exit 10 with the tag
`write-scopes/<code>`.

| Id | Caller and call (the shipped file that leads there) | Result |
|---|---|---|
| w1 | implementer `Edit {wt}/src/lib.rs` after red, `{wt}/Cargo.toml` (`methods/tdd.md` 2) | allow |
| w2 | test-writer `Write {wt}/tests/test_ac1.py`, a stub in `{wt}/src/` before red, `{wt}/src/parser/tests.rs` after red (`methods/failing-tests.md`) | allow |
| w5 | demo-recorder `Write` of `AC-1.sh`, `AC-1.txt`, `report.md` in `demo_dir`; `Bash` `cd {wt} && sh {demo}/AC-1.sh > /tmp/ac1.txt 2>&1` (`methods/demo.md`) | allow |
| w7 | technical-writer `Write {wt}/README.md`; verifier `{wt}/fuzz/fuzz_targets/parse.rs`; devops `{wt}/Cargo.toml`, `.github/workflows/ci.yml` (their methods) | allow |
| w10 | main `Edit {root}/README.md`, `{root}/scripts/build.sh` (no class); `workflow-subagent` `Edit {wt}/src/lib.rs`; clerk, code-reviewer `Write` under `$TMPDIR` and `/tmp` | allow |
| w11 | main `Write` of `brief.md`, `.factory/deferred/D-1.md`, and with the wall off (N1) of `.factory/specs/architecture/x.md`; product-owner `brief.md`; architect `conventions.md`; adversary a new `.factory/reviews/R-1.md` | allow |
| w12 | main `Write` of `<config>/projects/x/memory/MEMORY.md`, `<config>/plans/p.md` (D11) | allow |
| w15 | clerk `Bash` `vsdd -C {root} survey story --subject S-9.01 --json`; implementer `Bash` in `{wt}`: `git add -A && git commit -m x`, `git restore src/lib.rs` | allow |
| w19 | every corpus entry, as its own caller | allow, but the listed |
| b1 | implementer `Edit {wt}/tests/test_x.py`, `{wt}/src/parser/tests.rs`, `{wt}/.github/workflows/ci.yml`; `Bash` `sed -i s/a/b/ tests/test_x.py` | `class_not_granted` |
| b3 | implementer, devops `Write {wt}/scripts/build.sh` (no class) | `unclassified` |
| b4 | implementer `Edit {root}/src/lib.rs`, and under `.worktrees/_integration/` | `story_only` |
| b5 | any caller `Edit` of `factory.toml`, a file under `.reference/`; an evidence or decision record | `class_read_only`; `class_code_only` |
| b6 | main, demo-recorder `Bash` `echo x > .factory/demo/a.txt`, and each program of check 4 | `shell_state_write` |
| b7 | product-owner `Write {wt}/.factory/specs/product/prd.md`; main `Write brief.md` with `.factory/.git` removed | `stray_state_path`; `state_unmounted` |
| b8 | adversary `Write` over an existing review; devops `Edit` of an existing source file | `create_only` |
| b9 | spike-runner in `{root}` `Write {wt}/x.rs`; main, wall on, a story file; architect a contract; demo-recorder `{wt}/src/lib.rs` | `class_not_granted` |
| b13 | main `Edit /opt/vsdd-walls-write-probe/x`, and a session's `workflows/scripts/x.js` | `outside_project` |

**The corpus** (seam 1's form and loader, `wave-1/ORDER.md` 3). `write-scopes` blocks an entry only when the command
writes, in a form `H/writes.py` reads, into the state directory, into a `none` or `code` class, or
a file of a product class the entry's caller does not hold. The builder lists each such entry
under `[[corpus_block]]` (`name`, `code`, `reason`) in the case table, read by seam 1's test, and
returns the list; any other block is a defect.

## 2. Files

**New.** `R/write_scopes.py`: `check`, `SELFTEST_CASES`, private helpers. The five test files of
section 7. `TH/cases/write-scopes.toml`: three `[[case]]` entries for the fenced
`test_rule_tables.py`, which reads that key alone (w1, b1 on its fixture `story-after-red` with
`launcher = true`; b6 on `develop-checkout`); the `[[scope_case]]` entries; `[[corpus_block]]`.
`TH/payloads/PreToolUse/walls-write-{write,multiedit,notebook}.json`, by hand.
`X/test_session_rules__walls_write.py`.

**Extended.**
- `TH/cases/tests-first.toml`, the one sanctioned edit inside the fence (`paths.txt`): the `set` of the case "an unfrozen test file passes after red" gains `"agent_type" =
  "vsdd-factory:verifier"`, whose row writes `tests`; the implementer's does not (b1). Nothing else.
- `H/paths.py` (story-path code: nothing renamed, moved or reformatted). Added: the
  names of 3.1, `_on_disk`, `_folds`; branches in `_classify` (D5, D6), in `_anchored` before its
  fallback (6), in `_forms` (D7).
- `V/policy/classes.toml`: `route` on the seven product classes (D10); the closing comment follows
  D1 and D6.
- `H/registry.py`, one whole row in the base's row form before `# <<< rules`:
  `RuleEntry(id="write-scopes", on=(("PreToolUse", ("Edit", "Write", "MultiEdit", "NotebookEdit",
  "Bash")),), kind="gate", fail="closed", locked=True, summary=<the `checks` cell of
  `tables/rules.toml`>)`.
- `TH/test_classes.py`, `U/test_policy.py` (`TestPathClasses`, after its last test): section 7's
  tests; none changed.

**Generated.** `P/hooks/hooks.json` by `tools/build.py`; no difference is expected.

**Spec files.** `rules/write-scopes.md`, edited with the code (its D36 section is left alone):
- Check 2 gains: "A state path's classes are every class whose globs match it; the write is granted
  when the row grants any of them, after check 1 has refused a match that is code-only or none. A
  `project` or `own-worktree` grant covers every path of that region outside the state directory,
  classified or not; a path no class matches is blocked for a row that grants neither. A path reached
  through a symlink is judged where the call names it and where it lands, and both must pass. A file
  tool's write outside the project and the temporary directory is blocked for every caller, but the
  main session's into Claude Code's own memory and plan directories."
- Check 4 gains `git checkout`, `restore`, `rm`, `mv` of a path. Check 7 reads "any condition but `ready`".
- A new section, "What the rule reads in a Bash call": "A shell write is blocked only when its target
  is read (the forms of [[rule:tests-first]]) and lies in the state directory, in a class no tool may
  write, or in a product class the caller's row does not grant. A shell write to a path no class
  matches, or outside the project, is not blocked, and nothing else measures it: read a story's diff
  for files outside `[paths]`."
- The case table: the three `@repo-setup` cases wait for `rules-order`. The block codes of 3.2.

**Not touched.** The hook core; `H/{writes,shell,policy}.py`; `walls.toml`; `R/tests_first.py`;
`TH/rule_projects.py`, `runner_helpers.py`; the corpus; `topics/rule-model.md` (WW-4). Test
support: `rule_projects.story_project(tmp, kind=...)` with `U/_repo.set_keys` for `[paths]`;
`runner_helpers.make_project` only for an unmounted project (F6).

## 3. Interfaces this unit provides

### 3.1 `H/paths.py`

- `classes_of(path, project, where=None, plugin_root="")`: as built; the union of the forms' classes.
- `forms_of(path, project, where=None, plugin_root="") -> tuple[Form, ...]`: one `Form` a form, the
  place named first, then the destination; one when they agree or `project` is `None`.
  `Form(path: Path, classes: tuple[str, ...], region: str)`, frozen; `region` is the first that holds of
  `REGIONS = ("state", "project", "plugin", "tmp", "outside")`.
- `write_grants(row) -> tuple[Grant, ...]`: the row's `write` list parsed. `Grant(cls: str, create: bool,
  marker: str, method: str, text: str)`, frozen; `marker` is `""`, `"frozen"` or `"before-red"`. Grammar:
  `<class>[:create|:frozen|:before-red][@<method>]`, the class one of `classes.toml`, `project` or
  `own-worktree`.
- `stray_state_path(path, project) -> Path | None`: check 5's one home, for reads too. When `path`
  has a component `.factory` and neither it nor its resolved form lies under the resolved
  `project.state_dir`: the resolved project root, `.factory`, and what follows the last such
  component. Else `None`.

| Path | `forms_of` | `write_grants` |
|---|---|---|
| Measured | 1 or 2 forms, every field set | a tuple; `()` when the row has no `write` |
| A table missing or invalid; a grant outside the grammar; `write` not a list of strings | `PolicyInvalid` | `PolicyInvalid` |
| A directory that cannot be listed, on a folding filesystem | `OSError` | does not apply |

`PolicyInvalid` is `H/policy.py`'s; neither is caught: a rule's crash. `stray_state_path` and
`classes_of` raise the same two.

**Changed promises** of `classes_of`; its callers at the base (`grep`) are `Ctx.classes`,
`Ctx.classes_of` and `tests_first._one_path`, which meets none of these.
(a) Under `<root>/.reference/`: `("reference", "project")`, not the product class. (b) Under `/tmp`:
`tmp`, not `outside`; under the plugin directory, never `tmp`. (c) Where the filesystem folds: the
classes of the on-disk spelling. (d) Through an in-project directory symlink, spelled through an alias
of the root: both forms. (e) It may raise `OSError` (the table above). `walls-read`, cut After this
unit, builds on all five and on `stray_state_path`.

### 3.2 The rule

`vsdd.rules.write_scopes.check(ctx, cfg) -> Block | None`. Targets: a file tool's `ctx.target_literal`;
for `Bash`, `write_targets(seg) + shell_command_targets(seg)` of every segment. Each form of each target
runs down one ordered tuple, `_CHECKS`; the first block of the first target is returned, built by one
function, `_block(code, **facts)`.

| Path | Result | Runner exit (launcher) |
|---|---|---|
| Every form passes; a `Bash` call with no target read | `None` | 0 (0) |
| A form fails a check | `Block(code, reason, fix)`, all three non-empty | 10 (2) |
| `PolicyInvalid` raised | the runner's `policy_invalid` | 10 (2) |
| Another exception (`OSError`, story detection) | the runner's `rule_error` | 10 (2) |

The checks, in order; `{p}` is the form's path, `{row}` the row's name (`ctx.row`: the main-session
switch is the core's, N1). A form passes at once: after `class_*_only`, in region `tmp`, for `Bash` in
`plugin` or `outside`, and for the `main` row's file tool at a platform path (D11); after
`outside_project`, in region `project` when the row grants `project`, or `own-worktree` and the form
has it; after `config_invalid`, for `Bash` at `unclassified`. Region `state` goes from
`class_*_only` to the grants. `SELFTEST_CASES` (`session-rules` 3.6): one case, `code`
`shell_state_write`, `payload` b6's call by main, `echo x > .factory/demo/a.txt` (`session_id`
`selftest`, `cwd` `{root}`).

| Code | When (check) | Reason | Fix |
|---|---|---|---|
| `no_target` | a file tool names no path | this {tool} call names no file path. | Name the file as an absolute path. |
| `stray_state_path` | `paths.stray_state_path(p, project)` is not `None` (5) | {p} is not in this project's state directory. | Write {the returned path} instead. |
| `shell_state_write` | `Bash`; region `state`, or the state directory itself (4) | this command writes {p} in the state directory. | Use the Edit or Write tool, or the vsdd command. |
| `state_unmounted` | region `state`, `mount.detect(root) != "ready"` (7) | the state directory is not mounted on the state branch ({c}). | Ask the person to run /vsdd-factory:status --fix. |
| `class_read_only`, `class_code_only` | a class of the form has `write` `none`, `code` (1) | {p} is in the {cls} class, which no tool call may write. / ..., which only vsdd writes. | the route |
| `outside_project` | region `plugin` or `outside` (2) | {p} is outside the project and the temporary directory. | Write inside the project, or under {tmp}. |
| `config_invalid` | region `project`; `config_error` is set | {p} cannot be classified: {error}. | Fix .factory/factory.toml. |
| `story_only` | region `project`; the row has `story_only`; no story at `{p}`'s directory (6) | {p} is outside a story worktree; {row} writes project code only inside one. | Write under {root}/.worktrees/<story id>/. |
| `unclassified` | the product class is `unclassified`, and the row grants a product class (2) | {p} matches no [paths] class. | Ask the person to add {key} = ["{glob}"] to [paths] in .factory/factory.toml; scratch files go under {tmp}. |
| `create_only` | every grant of the class is `:create`, and `{p}` exists (3) | {p} exists; {row} may only create files in the {cls} class. | Write a new file. |
| `method_grant_unread` | only `@<method>` grants name the class (1.3) | {row} writes the {cls} class only in a {method} story, which this build cannot yet tell. | Return blocked, kind environment. |
| `class_not_granted` | no grant names a class of the form (2) | {p} is in the {cls} class, which {row} may not write. | the route |

The route: the `route` of the innermost class; with none, "The {cls} class is written by: {its `writer`
to the first full stop}."; with neither, "Nothing in this caller's row grants it."; for a state path
in no class, "The state directory holds only the factory's own files." `{key}` is the first product
class the row grants; `{glob}` is the path's first component below its worktree root, and `/**`.
Remedies: `TR::test_remedy[<code>]` makes, as the refused caller, the write by the Write tool
(`shell_state_write`), on the printed path (`stray_state_path`), under `{tmp}` (`outside_project`),
in the worktree (`story_only`), on a new path (`create_only`), and again once the printed line or a
repaired file is in place (`unclassified`, `config_invalid`). A route names another writer:
`TR::test_fix_is_the_route`.

## 4. Interfaces this unit needs

**At the base commit.** The names of 1.2; `vsdd.state.mount.detect(root) -> str`, which never raises
and answers `"none"` on a fault; `_HookProject.config_error`. Seam tests through the real code:
`test_scope_case[b7]` (the mount), `test_walls_write_shell.py` (the reader), `test_scope_case[w1]`
(`tests-first` on the same call).

**Seams with units built at the same time.**
- N1, `session-rules` (its 3.5). Promise: with `[hooks] main_session_wall = false` in the call's
  governing project
  (`ctx.project`), `Ctx.row` returns the `main` row with `spec-product`, `spec-arch` and `spec-ux`
  added to `write`; `vsdd explain --last` and `vsdd hooks selftest` as
  its 3.2 to 3.6 give them. This rule reads `ctx.row` and no configuration key: the switch has no
  copy here; its own tests patch `Ctx.row` with a fixture. The cross test,
  `X/test_session_rules__walls_write.py`: w11's wall-off write passes through the real switch and
  blocks with the key `true`, absent, or the file invalid; b1 blocks, and `vsdd explain --last`
  names the rule and code; the selftest reports this rule's case `blocked`.
- N2, the fence: section 2's hunk in `TH/cases/tests-first.toml`.
- To `preview` (`wave-1/ORDER.md` 6): a file-tool write each of whose forms lies in region `tmp`
  and has no `.factory` component passes for every caller. To `auto-allow`: the rule id
  `write-scopes`. Their cross tests: `X/test_walls_write__{preview,auto_allow}.py`.

**One home for each fact.** Write targets: `H/writes.py`. Product class: `path_class`. Story and
governing project: `Ctx.story_at`, `Ctx.project_at`. Mount: `mount.detect`. The main session's
switch: `Ctx.row`. `tests_first._grants` reads the `write` list as raw strings; `rules-order` moves
it to `write_grants`. New shared names: the six of 3.1; `route` on the product classes; the
case-table keys `scope_case`, `corpus_block`; the codes of 3.2.

**Facts about tools**, each run in a `mktemp -d` directory, macOS 26.5, on the base export.
- F1. `tempfile.gettempdir()` gave `/var/folders/56/.../T`; `/tmp` is `/private/tmp`;
  `classes_of("/tmp/x")` printed `('unclassified', 'outside')`.
- F2. `os.path.exists(".FACTORY/specs/BRIEF.md")` printed `True` for `.factory/specs/brief.md`;
  `realpath` kept the typed spelling; `os.listdir` returns the stored names.
  `classes_of(<root>/.FACTORY/factory.toml)` printed `('unclassified', 'project')`.
- F3. `classes_of(<root>/tests)` printed `('unclassified', 'project')`.
- F4. `classes_of(<root>/.reference/repo/src/x.rs)` printed `('source', 'project')`.
- F5. The reader gave `{root}/.` for `git restore .`, `/dev/stderr` for a redirect to it, nothing for
  `> $OUT`, `{root}/.factory` for `rm -rf .factory`.
- F6. `mount.detect`: `ready` for `_repo.make_project`, `partial` for `runner_helpers.make_project`.

## 5. Design decisions

- D1 to D3. The sentences added to check 2. A region grant covers unclassified paths, or the main
  session could not edit a README. Each form must pass: on the union, a grant for the place a link
  stands would wave its destination through. Any matched state class grants (`P3SEAM-23`).
- D4. `Bash` is an early block over what the reader returns (5.4). A target in no class, in `tmp` or
  outside the project passes (F3, F5).
- D5. A class with `globs` is matched from the root wherever it lies and, outside the state directory,
  replaces the product class (F4).
- D6. `tmp` is the resolved `gettempdir()` and the resolved `/tmp` (F1). The plugin directory is tested
  first.
- D7. Where the filesystem folds (`_folds(root)`: `<root>/.FACTORY` is the file `<root>/.factory`),
  `_on_disk` respells each existing component below the root as `os.listdir` gives it, comparing
  NFC, case-folded names; another spelling of the root: section 6's walk.
- D10. A product class's `route` names its writer and story: tests, the test-writer, and
  `test_defects` for a wrong test; harness, the verifier; ci and repo-config, devops in a chore
  story; manifests, a builder; docs, the technical-writer; source, the implementer.
- D11. Platform paths (**an open question for the user**; this is the default built; item 70:
  nothing else walls a write outside the project; probe P8-5). Claude Code
  writes its own memory and plan files with `Write` and `Edit`, outside the project. For the `main`
  row and a file tool, a form in region `outside` passes when both forms of the path lie under
  `<config>/projects/<one component>/memory/` or `<config>/plans/` (`<config>`: `$CLAUDE_CONFIG_DIR`
  or `~/.claude`): one function, `_platform_path(p, env)`. Every other write outside the project
  stays `outside_project`, a session's saved workflow script included (the D36 section). The other
  answer, anything but the plugin and settings files, changes that function alone.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test (`TH/test_walls_write_rule.py`) |
|---|---|---|
| A policy table missing or unparsable; a grant outside the grammar; a class `write` that is none of the three | `policy_invalid`, exit 2 through the launcher | `test_policy_fault` |
| `factory.toml` invalid | `config_invalid` where a product class would decide, `Bash` included; the rest holds | `test_invalid_config` |
| The mount cannot be read (`detect` answers `none`) | `state_unmounted` | `test_unreadable_mount` |
| A file tool with no path, or one that is not a string | `no_target` | `test_no_target` |
| `Bash`: empty, opaque, a `$` word, a relative path with no known directory | no target read; passes silently | `test_unread_commands_pass` |
| Story detection or `listdir` raises | `rule_error` | `test_fault_blocks` |
| `src/naïve dir/a b[1].rs` | classed `source`, as text | `test_odd_names` |

No `except` is added; `paths._product_classes` keeps its one, which raises `PolicyInvalid`.

**5.2 Kill points and shared state.** None.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.**

- **A file tool's path: closed.** Grammar: one absolute path from `file_path` or `notebook_path`,
  classed in each form by its on-disk spelling; anything else is `no_target`. Tests: 1.4, and a
  second checker written from the seven checks' sentences, run against the rule for every row of
  `walls.toml` and a path of every class and region, existing and not, in a story and not.
- **A `Bash` command: an early block that nothing measures** (`../ORDER.md` 9.6).
  Grammar: the targets the reader returns, judged in the
  state directory, a `none` or `code` class and a product class; all else passes without a word. The
  limit is the sentence of section 2. A stricter answer changes two rows of 3.2: `Bash` judged at
  `unclassified` and at `outside`. One ledger entry, "Open list for H3": a write by a program
  (`python3 -c`), a `$` target, a subshell, the 201st path of a glob, a directory removed by its
  parent's name.
- **The policy tables: closed**, by the grammar of 3.1.

## 6. Findings

- **P3SEAM-23.** (1) The sentence of check 2. (2) Any matched class grants, after check 1:
  `test_scope_case[w11]`, and `[p23-code]`: the product-owner under `.factory/holdout/evaluations/`
  gets `class_code_only`. `fixed`.
- **S3R-hook-runner-b-6.** (1) In `_anchored`, before the fallback, the first of `literal.parents` that
  is the root's own directory (`os.path.samefile`) anchors the path. (2)
  `TC::test_alias_spelled_directory_symlink`: `src/dirlink` to `/etc`, spelled through an alias,
  gives `('source', 'project', 'unclassified', 'outside')`, not `('unclassified', 'outside')`. `fixed`.
- **SL1-29.** (1) A project's tool scripts fall in the class its `[paths]` names, else `unclassified`
  with the line to add: `test_scope_case[b3]`, `test_remedy[unclassified]`. (2) The text naming the
  fresh-copy script is E1's. Outcome `left-for-builder`: "Built here: part 1; remainder for E1:
  `packaging/sample-project.md` gains 'The fresh copy is made by `tests/e2e/make_sample_repo.sh`.'"
- **D36-19.** `outside_project` takes its fix from one function,
  `_outside_fix(p)`: for a path whose last three components are `workflows`, `scripts` and a name
  ending `.js`, "Keep a workflow of your own as a file in the project and start it from there;
  change a factory workflow in the plugin's source." Nothing new is blocked:
  `TR::test_platform_paths`. `fixed`.
- Written by this unit: WW-1 (H3; D7; fixed here). WW-3 (H5): 1.3, first row. WW-4 (H1; taken by
  `session-rules` this wave): `topics/rule-model.md`, "Path classes", gains "A path under
  `.reference/` is in the `reference` class and no product class; `tmp` is the system temporary
  directory and `/tmp`; where the filesystem folds case a path is classed by its spelling on disk;
  `paths.forms_of` gives the classes of each form apart." WW-5 (S2c; K2): the remedy tests of 1.3.

## 7. Tests

`TR` is `TH/test_walls_write_rule.py`, `TC` is `TH/test_classes.py`.

| Test | Proves | Break |
|---|---|---|
| `TR::test_path_table` | each row of 3.2: outcome, exit code, three non-empty fields | `_block` drops `fix` |
| `TR::test_remedy[<code>]`, `test_fix_is_the_route` | 3.2's remedies | `stray_state_path` prints the typed path |
| `TR::test_policy_fault`, `test_invalid_config`, `test_unreadable_mount`, `test_no_target`, `test_fault_blocks`, `test_odd_names` | 5.1, row by row | `!= "ready"` becomes `== "partial"` |
| `TR::test_platform_paths` | D11: w12; the same paths by an agent, and `<config>/settings.json`, `<config>/projects/x/y.md`, a session's `workflows/scripts/x.js` by main: `outside_project`, with D36-19's fix line | pass every outside path for main; one fix line |
| `TH/test_walls_write_examples.py::test_scope_case[<id>]` | 1.4, m1 to m3, `p23-code`, `sym` (`brief.md` linked to `src/main.rs`): by hand from the sentences of checks 1 to 7, with the boundaries (an empty `write` list, one grant, a nested class, `:create` on a new and an existing file) | drop check 6; let `:create` pass an existing file; grant on the outer class only; judge the union |
| `TH/test_walls_write_shell.py::test_state_writes_block` | each program of check 4, `git restore`, `sh -c`, `cd .factory && rm x`, `rm -rf .factory`, for main and an agent; first the same on `/tmp` | `_CHECKS` loses `shell_state_write` |
| `...::test_unread_commands_pass`, `test_passes` | F5's forms, `unclassified`, `outside`, a `vsdd` call | judge `Bash` at `outside` |
| `TH/test_walls_write_differential.py::test_rule_agrees` | 5.4 | swap two entries of `_CHECKS` |
| `TH/test_walls_write_grants.py::test_shipped_grants_parse`, `test_malformed_grant` | 3.1 | accept an unknown suffix |
| `TC::test_reference_class`, `test_slash_tmp`, `test_plugin_under_tmp`, `test_alias_spelled_directory_symlink`, `test_case_variant` (where nothing folds, its twin), `test_forms_union`, `test_stray_state_path` | D5, D6, the finding, D7, 3.1 | remove the branch each names; return the typed path |
| `U/test_policy.py::TestPathClasses::test_product_routes`, `test_write_modes`, `test_reference_is_read_only` | the table the rule reads | delete one `route` |
| `TH/test_rule_tables.py` (fenced, unchanged) on the three `[[case]]` entries | the row through the launcher under sh, bash and dash | remove the row |
| `X/test_session_rules__walls_write.py` | N1; written, not run | |

On the stack: a rule test passes `entries=` naming this unit's row and the rows its case is about,
and asserts a block by its tag; the full registry runs only for the corpus and the three `[[case]]`
entries. Environment: as the template lists. An "outside" path is `/opt/vsdd-walls-write-probe/...`,
never beside the project (on Linux `tmp_path` lies under `/tmp`). `test_odd_names` has the space
and the non-ASCII letter.

## 8. Order of work, and what the builder returns

Before the builder starts: seam 1 is the base.

1. `H/paths.py`, `TC`. 2. `classes.toml`, the `U/test_policy.py` tests. 3. `write_grants` and its tests.
4. `R/write_scopes.py`, the row, `tools/build.py`, then `--check`. 5. The case
table, the payloads, the rule's tests. 6. The corpus (1.4). 7. `rules/write-scopes.md`. 8. The cross test.

While working: the unit's test files, `tests/hooks/test_rule_tables.py`,
`test_ordinary_commands.py` and `tests/unit/test_policy.py`. Once before reporting: `uv run
--no-sync python tools/check.py`. Another unit's test that `write-scopes` now blocks is a finding
for its owner.

The return: the template's seven items. In (4), a search of `rewrite/spec/` for "system temporary
directory". In (7), the `[[corpus_block]]` list.
