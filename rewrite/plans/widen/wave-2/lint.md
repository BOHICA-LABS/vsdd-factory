# Unit plan: `lint` (wave 2, packages B6, B0, B1, B2)

Briefs: `rewrite/spec/packages/{B6,B0,B1,B2}.md`. Planned against the trunk
commit `f8db295b` with seam 1 (`49c010cb`); `WF/story.js`, built since (`4ee27b22`), was read
for the step names `SP/workflows/story.md` (lines 101 to 107) promises. Paths: `N` = `next`;
`P` = `N/plugins/vsdd-factory`; `L` = `N/tests/lint`; `U` = `N/tests/unit`; `CK` =
`N/tools/check.py`; `SL` = `L/shipped_lint.py`; `RL` = `L/test_roster_lint.py`; `AF` =
`L/test_agent_files.py`; `SP` = `rewrite/spec`.

## 1. Scope

**1.1 Built.** `CK` as the one command of `check-command.md` (`ci`'s CI-F1): tiers, ruff, the lint
suite. The lint checks not built, as pure functions in `SL`: L-SKILL, L-BUDGET's total, L-XREF and
L-DEAD over every shipped file, L-METHOD's tie and reach, L-TEMPLATE's citations, L-SIZE, L-DOC's
changelog half, the open clauses of L-POLICY, L-MCP and L-SH. A table of where each of the 18
checks lives. The step-name lint (`S4B-verdicts-2`). The foundation findings of B0 and B1.

**1.2 Already there** (read). `CK`: 30 registered checks; `main()` ignores `sys.argv`; L-MAN, L-SH,
L-MCP but one clause, L-PY but ruff. `RL`: L-AGENT, L-KIND, L-ROSTER one-sided, part of L-XREF.
`AF`: L-METHOD's listing, the dead phrases and `vsdd` mentions of 25 files. L-HOOK: the wiring
test. L-POLICY but two clauses: `U/test_policy.py`. B0, B1, B2 are built whole.

**1.3 Left out, to whom, and meanwhile.**
- `lint-close` (6): the second half of each one-sided check; the ruff table emptied. Built and
  fixture-tested; off in the live tests (D4).
- `docs-user` (7): `gen_reference --check`. `static` prints `SKIP gen_reference:
  tools/gen_reference.py is not built (package D2)`; T1.
- `e2e-smoke` (4): `check.py e2e-smoke`. Exit 2 (3.1); T1.
- Their owners (LINT-F1): the 10 ruff findings in shipped Python and `tools/build.py`.
  `RUFF_KNOWN`; any other fails (D2); T2.
- `docs-contrib` (6): a `1.0.0` heading in `N/CHANGELOG.md`. Clause (c) of L-DOC waits for
  `COMPLETE`; T23.
- `release-tools` (5): the tables copied to `N/tests/design/`, other tests moved to `design_path`
  (CI-F2). `design_path` fails when no home has the file; T6.
- `session-rules` (1): L-HOOK's wired-entry lint (`P3OPS-18`). The agent units: the method frame,
  L-KIND's rows (`L2-b6-1`). Unchanged.

**1.4 Ordinary use.**

| # | Must work | Test |
|---|---|---|
| U1 | `cd next && uv run --no-sync python tools/check.py` (both `CLAUDE.md` files): three tiers | T1; section 8, step 6 |
| U2 | `… tools/check.py static` (`ci.yml`; `ORCHESTRATION.md` 3) | T1, T4 |
| U3 | A unit adds a file the design lists, naming commands not built yet: every check passes with no edit of `L/` | T12, T15, T17, T24 |
| U4 | A shipped file with a space and a non-ASCII letter in its name is listed and judged | T5, T13, T22 |
| | **Must be refused** | |
| R1 | `check.py e2e-smoke`; an unknown or a second word | T1 |
| R2 | A ruff error the table does not hold | T2, T4 |
| R3 | A shipped file git ignores; a tree that is no git work tree | T5 |
| R4 | The plain violation of each row of 3.2, and of D13 | T8, T10 to T26, T28 |

**The corpus.** None: the unit reads no shell text an agent writes.

## 2. Files

**New.** `SL` (3.2; with `plugin_tree(tmp_path, files) -> Path`, the tests' builder);
`L/checks.toml` (D12); `L/dead-words.toml` (D7); `L/test_lint_{check_cmd,skill,xref,method,tree,
steps,homes}.py`. No fixture file.

**Extended.**
- `CK`: `main` (3.1); `ruff_findings`, `ruff_problems`, `RUFF_KNOWN` (D2); `design_path` (3.3);
  `ignored_shipped_files(next_dir)` under `shipped_files_are_not_gitignored` (D3); `shell_sources`
  (D13); `mcp_value_problems(servers, declared)` under `mcp_configuration` (D11);
  `policy_tables_are_consistent` reads `vsdd.rules.gate_guard.HUMAN_ONLY` and
  `vsdd.rules.merge_guard.GOVERNED`, and `command-families.toml` through `design_path` (GG-3);
  `prelude_respects_platform_constraints` is annotated `-> None`. Not touched: the schema name sets
  (seam 2).
- `RL`: public aliases `parse_frontmatter`, `hand_written_region`, `strip_comments_and_strings`,
  `grant_parts`, `stamping_sources`; `reference_problems` strips a trailing `.` or `-` from a name.
- `AF`: E1 `L_DEAD_WORDS` is `SL.dead_words()["phrases"]`; E2 `subcommand_problems(paths)` returns
  `SL.mention_problems(paths, SL.command_names(SL.COMPLETE))`. Nothing else: the rest is seam 2's.
- Hunks for wave 2's `paths.txt`: `N/.github/workflows/ci.yml`, the step `Lint suite` deleted;
  `L/test_ci_workflow.py`, T7 and its example E3 count `tools/check.py static` as the one run of
  `tests/lint` (`ci.md` 3.2); `U/test_policy.py` lines 26 to 31, the two sets from the code (GG-3).
  `P/.claude-plugin/plugin.json` and `MANIFEST_HOSTS` only under `SL1-42` part 2.

**Generated.** None.

**Spec files.**
- `packaging/check-command.md`: the three commands with `--no-sync` and what each runs (3.1); "about
  a minute" becomes "about three minutes on a quiet machine"; new: "The first sync needs the package
  index: `uv sync --frozen`, with `UV_SYSTEM_CERTS=1` where uv does not trust the shell's
  certificates. A step that cannot measure fails. Exit 0: all passed; 1: a failure; 2: usage, or a
  tier not built. Ruff reads shipped Python and `tools/`; while the build runs it tolerates what
  `RUFF_KNOWN` lists."
- `packaging/rewrite-layout.md`: "(see 2.11)" becomes "(product code under `next/`; `rewrite/` is the
  orchestrating session's)"; "Builders work only under `next/`" gains "and in the spec files their
  package implements"; new: "A required directory holds a `.gitkeep` until its first file: git
  tracks no empty directory, and `tools/check.py` fails on one."; the sentences on continuous
  integration become D39, answer 15 (CI-F4).
- `packaging/repo-layout.md`: the size rule gains "(3 × 1024 × 1024 bytes; the icon counts in the
  total)"; the `.nvmrc` line gains "; at run time the `npx` servers, the export engines and the
  preview server use Node too" (XF2).
- `packaging/plugin-manifest.md`: the `*.githubusercontent.com` row: "`uv python install`, run by a
  person when no Python at the floor is installed; the launcher never downloads one"; new:
  "`--profile directory` reports `PRIVACY_URL_MISSING`, accepted for 1.0 (D29)"; "L-MCP rejects
  it" gains "and the variable of the same effect".
- `packaging/tests-lint.md`: new: "Where each check lives, and what of it waits, is
  `tests/lint/checks.toml`; `shipped_lint.COMPLETE` turns the waiting half on."
- `tables/lint-checks.toml`: L-MCP, L-POLICY, L-XREF, L-DEAD, L-SIZE, L-DOC, L-PY, L-SH, L-METHOD,
  L-TEMPLATE, L-OBS, each reworded to its row of 3.2 and to D2, D6, D7, D9 to D11, D13, D14.
- `topics/hook-launcher.md` (`AU-S2-11`): lines 17, 39, 40 name [[packaging:cli-entry]] and
  [[packaging:repo-layout]], not `packaging.md`.

**Not touched.** `tools/build.py`, `workflow-lib/`, `TW/`, `WF/` (fenced); `L/roster.toml`; the
other units' files in `L/` but the hunk; `N/pyproject.toml`; `N/CHANGELOG.md`; `P/agents/`,
`P/methods/`, `P/skills/`; `SP/tables/methods.toml`, `SP/topics/tool-sets.md` (LINT-F2).

**Test support.** No project builder fits: `SL.plugin_tree` and `git init` under `tmp_path` make
plugin-shaped trees and a bare repository.

## 3. Interfaces this unit provides

**3.1 The command.** `main(argv: list[str] | None = None, *, tiers: Mapping[str, Callable[[],
bool]] | None = None) -> int`; `TIERS` is the real table; `_finish(results) -> int` prints the last
line and gives the exit code on every path.

| Path | Exit | Last line |
|---|---|---|
| No word: `static`, `unit`, `workflows`, each run whatever the one before gave | 0, or 1 if one failed | `check: static <r>, unit <r>, workflows <r>`; `<r>` is `passed` or `failed` |
| `static` | 0 or 1 | `check: static <r>` |
| A step cannot measure (ruff, pytest or node absent; unreadable output; no test file matched) | 1 | The tier `failed`, after `FAIL <step>: cannot measure: <why>` |
| `e2e-smoke` | 2 | `check.py e2e-smoke is not built: the smoke tier comes with package E1. Nothing was run.` |
| Another word, or a second | 2 | `usage: check.py [static \| e2e-smoke]` |

`static`: (1) the registry, printed as today; (2) ruff (D2); (3) `sys.executable` with `-B -m
pytest -q -p no:cacheprovider tests/lint --deselect
tests/lint/test_check.py::TestRepositoryChecks::test_every_registered_check` (D1); (4)
`tools/gen_reference.py --check` when the file exists, else the `SKIP` line. `unit`: that call with
`--ignore-glob=tests/lint/*` for the path and the deselect. `workflows`: `node --test` with the
sorted matches of `tests/workflows/*.test.mjs` and `tests/conformance/*.test.mjs`; either list
empty: cannot measure. Children: `cwd` `N`, closed standard input, no time limit.

**3.2 What every shipped file is held to.** Functions of `SL`, each returning `list[str]`, empty
when clean; an unreadable input is a problem beginning `cannot measure:`. `shipped_files(plugin)
-> list[Path]`: every regular file, sorted, none with a `__pycache__` part. `shipped_texts(plugin)
-> tuple[dict[str, str], list[str]]`: text by POSIX path, and a problem for each file but the icon
that is not UTF-8. `COMPLETE = False`.

| Check | Function | Holds | Only with `complete` |
|---|---|---|---|
| L-SKILL | `skill_problems(plugin, roster)` | Each directory of `skills/`: `SKILL.md` exists and parses; keys within those of `SP/topics/skill-file.md`, and `when_to_use`; `name` is the directory's and no workflow's; `description` plus `when_to_use` at most 1,536 characters; roster `person`: `disable-model-invocation: true`; `both`: no such key, `description` at most 400; `context: fork` only with `agent: vsdd-factory:<roster agent>`, and neither alone; at most `skill_file_lines` lines; a relative Markdown link's target exists | - |
| L-BUDGET | `budget_problems(plugin, roster)` | At most `model_visible_skills` skills lack `disable-model-invocation: true`; every agent `description` plus those skills' `description` and `when_to_use` total at most `listed_description_chars`; no agent file: cannot measure | - |
| L-XREF | `root_path_problems(texts, plugin)`, `mention_problems(texts, names)`, `command_names(complete)` | Every `vsdd-factory:<name>` in a shipped text is a roster agent, skill or workflow (`RL.reference_problems`). Every `${CLAUDE_PLUGIN_ROOT}/<path>` exists (5.4's grammar). Every backticked span of a `.md` file beginning `vsdd` or `gate` names a command (D6) | Registered names alone |
| L-DEAD | `dead_words()`, `dead_word_problems(texts, words)` | No phrase of the eleven as a substring; no dropped name as a whole token (D7) | - |
| L-METHOD | `step_tie_problems(methods, steps)`, `reach_problems(plugin, methods, steps, kinds, complete)` | Each method of a row of `step-methods.toml` has, in `methods.toml`, an owner among the row's agents (noted `positional`: `agents[n]` owns `methods[n]`) | Each method file is in a row, or a story kind's stage agent owns it, or a `SKILL.md` names `methods/<name>.md` |
| L-TEMPLATE | `citation_problems(plugin)` | In `methods/*.md`: each `assets/<path>` and `templates/<file>.md` exists; no path `skills/<dir>/` | - |
| L-POLICY | `callers_problems(walls, names)`, `gates_table_problems(plugin)` | The words of each `[callers]` entry before its first `-` word are a command or the start of one (no words: passes); no `gates.toml` | Registered names alone |
| L-SIZE | `size_problems(plugin, total_max=3 * 1024 * 1024, file_max=256 * 1024)` | Each file at most `file_max` bytes but the icon; all, the icon included, at most `total_max`; no file: a problem | - |
| L-DOC | `changelog_problems(text, version, tagged, complete)`, `version_tagged(next_dir, version) -> bool` | D9 | Clause (c) |
| Step names | `step_name_problems(js)` | D10 | - |

**3.3** `design_path(rel: str, dirs: tuple[Path, ...] = DESIGN_DIRS) -> Path`; `DESIGN_DIRS = (NEXT
/ "tests" / "design", SPEC_DIR)`; the first that holds `rel` wins; neither: `CheckError("cannot
measure: the design file <rel> is in neither next/tests/design nor rewrite/spec")`.

**Errors.** `CheckError(Exception)`, as built; `main` never raises (T1, T3). `version_tagged` and
`ignored_shipped_files` raise it outside a work tree. `SL` raises nothing of its own: a table that
does not parse errors the test.

**Messages that say what to do.** (a) `cannot measure: <dir> is not inside a git work tree, so no
ignore rule can be read. Run the checks in a clone or a worktree, not in a copy.` T5 makes the tree
a work tree and sees the check pass. (b) Per ruff finding `<path>:<line>: <code> <message>`, then
`ruff: <n> finding(s) outside RUFF_KNOWN. See them: uv run --no-sync ruff check --no-cache <paths>`.
T2 runs it on the scratch tree, removes what it names and sees the step pass.

**Changed promises.** (1) `main()` ran the registry whatever its words; with none it now runs three
tiers, `X/` too. Callers by `grep`: `rewrite/tools/unit.sh:104`, `ORCHESTRATION.md` 3 and every
wave 2 plan's run steps (`ORDER.md` 7: each runs `check.py static`; the base ignores the
word); `ci.yml` (the hunk). (2)
`shipped_files_are_not_gitignored` fails outside a work tree: a reviewer's break copy must be a
`git clone --local` or a detached worktree, not an `rsync` copy (asked for `ORCHESTRATION.md` 3).
(3) D13.

## 4. Interfaces this unit needs

**In the code at the base** (opened). `CK`: `REGISTRY`, `CheckError`, `SPEC_DIR`, `shell_sources`.
`RL`: `load_roster(path=ROSTER) -> dict`, `_parse_frontmatter(text) -> tuple[dict, list[str]]`,
`_hand_written_region`, `_strip_comments_and_strings` (offsets kept), `_grant_parts`,
`_stamping_sources`, `reference_problems(paths, roster)`. `AF`: `L_DEAD_WORDS`,
`subcommand_problems`.
`vsdd.cli.dispatch.commands() -> dict[tuple[str, ...], Command]`. `merge_guard.GOVERNED` (line 45).
`build.WORKFLOW_DIRS`, `PRELUDE_MARKERS`, `build(check_only=True) -> (drifted, problems)`. The
shipped `[callers]` and `[[story-kind]]` (`tests_agent`, `implement_agent`); the roster's `[budgets]`.

**Seams.** All with wave 1, through real code once those units are below this one. `catalogue` 3.2
`skeleton_problems(templates_dir=None) -> list[str]`, held by `U/test_catalogue_templates.py`,
the home of L-TEMPLATE's first half;
`gate-guard` 3.2 `HUMAN_ONLY: tuple[str, ...]`; `ci` 3.2, the hunk; `observe` OBS-5,
`U/test_observe_stack_files.py`; `preview` 3.1, the first `SKILL.md`; `export`, the assets. Seam
2, below this unit and the agent units: `AF` total for the 20 agents; no agent unit waits for this
one. Of wave 2 nothing is called: its units' files meet 3.2, D2 and D13 when stacked (`ORDER.md` 7:
a failure these checks find in another unit's file is that unit's fix round, reported here, not edited),
and the live tests are then the test through both, so no
file under `X/`. `config-set`
keeps `dispatch.commands`, `origin-manifest` what `build.build` returns, `hook-core` the wiring
test's path, `rules-order` `merge_guard.GOVERNED`.

**One home for each fact.** Read, not retyped: the roster; the registered commands; the design's
commands (D5); the three design tables; the shipped policy tables; the two lists in the code. New shared names: `design_path`,
`DESIGN_DIRS`, `RUFF_KNOWN` (`CK`); `shipped_files`, `shipped_texts`, `COMPLETE`, `command_names`,
`dead_words`, `plugin_tree` (`SL`); `L/checks.toml`; `L/dead-words.toml`.

**Facts about tools** (run 2026-11-26 in `mktemp -d`, or read-only with `--no-cache`).
- git 2.50.1: `git -C <dir outside a repository> rev-parse --show-toplevel` exits 128. `printf
  'p/sp ace/ö.json\0p/keep.txt\0p/.mcp.json\0' | git check-ignore -z --stdin` printed
  `p/.mcp.json`, NUL-ended; nothing ignored: exit 1; a force-added file is not listed.
- ruff 0.13.3: `python -m ruff check --no-cache --output-format json <paths>` exits 1 with a JSON
  list of objects holding `filename` (absolute), `code`, `location`, `message`. At seam 1 over
  `plugins/vsdd-factory/py tools`: 10, nine in eight shipped files (`H/writes.py`,
  `R/step_results.py` among them), one in `tools/build.py`.
- pytest 8.4.2, Node 24: `ci.md`, "Facts about tools". Item 74: no watchdog is built.

## 5. Design decisions

- **D1.** `static` runs the registry and deselects the lint test that runs it again. No lint test
  starts `check.py static`: it would run itself.
- **D2. Ruff** runs over `plugins/vsdd-factory/py` and `tools`, L-PY's scope and the two tools; not
  over the tests, which the slice and other units still change. `ruff_findings(root) -> list[dict]`;
  `ruff_problems(findings, known) -> list[str]` counts by file and code. `RUFF_KNOWN: dict[str,
  dict[str, int]]` is that count at the unit's base, made by the builder with the command. A pair
  passes while its count is at most the table's; a pair the table lacks fails. LINT-F1 carries the
  cleaning to the owners.
- **D3.** A check that cannot measure fails: `ignored_shipped_files` no longer returns in a tree
  that is no work tree, and passes names with `-z`.
- **D4.** One switch, `SL.COMPLETE`; `lint-close` sets it and deletes the skip in `RL`.
- **D5.** While the build runs, a real subcommand is a registered command or one of the design,
  read only through `design_path`, CI-F2's one switch: the words before the first flag in the first
  heading, `` # `vsdd <words>` ``, of each `commands/*.md` (`story new-fix`; none for `vsdd
  --version`). A file without that heading: cannot measure.
- **D6. Mentions.** Flags (`--x`, `-C`) and `<placeholders>` are dropped from a span; it passes when
  no word is left or its first k words, k at least 1, are a name. `AF`'s two exact words fail `vsdd
  survey story`. What follows a command's words is not read: `vsdd list contract` passes (5.4).
- **D7. Dropped names.** `L/dead-words.toml`: `phrases`, the eleven; `agents`, the 22 file stems of
  the old `plugins/vsdd-factory/agents/` at the base that are no roster name; `skills`, the 117
  names of the old `skills/` that hold a hyphen and are no roster name, method or design command,
  less `adversarial-review` (a manifest keyword). A token is a longest run of `[A-Za-z0-9_-]`. No
  test reads the old tree.
- **D8.** Sizes are `st_size`.
- **D9. Changelog.** A line `## ` is `## [Unreleased]`, first only, or `## <x.y.z>` with an optional
  ` — <text>`; any other is a problem. Versions strictly descend as integer triples. (c) With
  `complete`: an untagged `version` has its heading. `tagged` is `git tag --list v<version>`.
- **D10. Step names.** In the hand-written region, inside the parentheses of each `converge(` (in
  the stripped text), the second argument of each `step(` and `gated(` call is one template literal
  `review-<w>-l${…}-p${…}`, `fix-<w>-l${…}-p${…}` or `arbitrate-l${…}`, `<w>` a word or an
  interpolation. Outside `converge(` nothing is read.
- **D11.** Each string under a server's `env` or `headers` is `${user_config.<declared key>}`,
  alone or after `Bearer `; `mcp_value_problems` also holds both Playwright clauses.
- **D12. Homes.** `L/checks.toml`: per id `home`, paths under `N`, and `open`, what waits and for
  whom. The `what` text stays in the spec table.
- **D13. Shell sources.** `shell_sources(plugin=PLUGIN) -> list[Path]`: every regular `*.sh` under
  the plugin and every regular file of `bin/`, sorted; none: cannot measure. L-SH: "every shipped
  shell source: each `*.sh`, each file of `bin/`". LINT-F2: `tool-sets.md`'s "not a second table
  the lint reads" is stale.
- **D14.** "[reveals] equals what the build generates": the build has no such product;
  `U/test_policy.py::TestRegistryVocabularyAgrees` holds the content.

**5.1 When it cannot measure, and unexpected input.** A tier's tool absent, or ruff exiting other
than 0 or 1 or printing no JSON list of objects: `FAIL <step>: cannot measure`, exit 1 (T1, T3). No
work tree, git absent; a design file in neither home; a command file with no heading: `CheckError`
(message (a); 3.3; D5; T5, T23, T6, T15). `SKILL.md` absent, not UTF-8, frontmatter unparsable: a
problem naming the file (T10). No agent file; no shipped file; an empty word list; an empty test
glob; no shell source: `cannot measure` (T11, T22, T16, T1, T28). A file name with a space, `ö` or
`*`: listed, judged, named whole (T5, T13, T22). A `converge(` that never closes, a name outside
it: not read (5.4; T25). The one broad `except` is `main`'s, as built: `FAIL <name>: <type>:
<text>`.

**5.2 Kill points and shared state.** None: the unit writes only its output (pytest without its
cache, ruff with `--no-cache`).

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** Each reading is an early block on the
repository's own files, none a grant; a miss is measured by the dispatcher's exit 2
(`U/test_dispatch.py`), universal test 6, the scenario tests and the smoke tier. Grammars: shipped
references `vsdd-factory:[A-Za-z0-9._-]+` and plugin paths `${CLAUDE_PLUGIN_ROOT}/[A-Za-z0-9._/-]*`;
Markdown mentions, citations and links (D6, 3.2); workflow scripts (D10): anything else passes.
`CHANGELOG.md` (D9), `.mcp.json` values (D11): closed, anything else is a problem. Ruff's and git's
output (section 4): anything else is cannot measure. Known forms outside them, one entry (LINT-F3,
`lint-close`): a command named outside backticks or in a script; the arguments after a command's
words (D6); a step name built by a helper.

## 6. Findings

Outcome `fixed` unless said.
- `SL1-15`, `SL1-39`: (1) the working forms in `check-command.md`; (2) `uv.lock` committed: confirmed.
- `SL1-16`, `SL1-45`: the sentence in `plugin-manifest.md`; no link: D29, its effect is not shown.
- `SL1-32`: D3; T5; "A step that cannot measure fails". `SL1-35`: still `-> bool` at `CK` line 771:
  corrected; T7. `SL1-38`: the `.gitkeep` sentence; the code confirmed (`CK` 112 to 120).
- `SL1-42`: (1) the host's row; (2) the browser hosts: if `extra-widen-export.json` at the base
  names them (XF5), added to `plugin.json`, `MANIFEST_HOSTS`, the literal and the table. `fixed`, or
  `left-for-builder`: "Built here: part 1; remainder for B1 (`close-out`): the two hosts".
- `SL1-43`: the two sentences of `rewrite-layout.md`; the root file already carves out `rewrite/`.
- `SL1-44`: the sentences of L-MCP and `plugin-manifest.md`; `mcp_value_problems`; T8.
- `layer-2a-fix-3-C1-1`: already `fixed` (`RL` 1242 to 1292); unchanged.
- `AU-S2-09`: B6's part confirmed: `conventions.md` and `topics/model-tiers.md` point at the
  roster. `left-for-builder`: "Built here: B6's part; remainder for C2, H1, S1".
- `AU-S2-11`: B1's part confirmed (lines 62, 120, 128 are links); `rewrite-layout.md`,
  `hook-launcher.md` here. `left-for-builder`: "Built here: B0, B1, B2; remainder for H7, S1, S5".
- `S4B-verdicts-2`: the lint, D10; T25, T26; a sentence under L-XREF.

Handed by `wave-1/ORDER.md` 9: GG-3 (`CK`, the `U/test_policy.py` hunk, T9; the tie `s4` goes with
CI-F2's remainder); OBS-5 (T27); CI-F1 (3.1, D2, the hunk); CI-F2 ("Built here: `design_path` and
this unit's reads; remainder for `release-tools`"); CI-F4 (spec text); XF2, partial: B0's
sentence (T1's Node line: `doctor`).
Not this unit's: `L2-b6-1`, `S5B-agents-3`, `S3B-hook-runner-1`.

## 7. Tests

Files `L/test_lint_<x>.py`, names `test_<name>`. A refusal case first sees its input accepted.

| # | File, name | Proves | Break |
|---|---|---|---|
| T1 | `check_cmd`, `paths` | 3.1: the refusals as a child process; the tier rows with a stub `tiers`; all run after a failure; the `SKIP` line | Stop at the first failed tier |
| T2 | `ruff_examples` | D2, worked: clean; at the table's count; one more; fewer; a new file; message (b) | `>` becomes `>=` |
| T3 | `ruff_cannot_measure` | 5.1 row 1 | `[]` on a JSON error |
| T4 | `known_table_is_current` | The live tree | An unused import |
| T5 | `ignored_shipped_files` | D3, R3, U4: no work tree; `git init`; a rule over `sp ace/ö.json`; force-added | The early return restored |
| T6 | `design_path` | 3.3; the layout after step X3 | The order swapped |
| T7 | `registered_checks_return_none` | `SL1-35` | `-> bool` |
| T8 | `mcp_values` | D11 | The `env` clause dropped |
| T9 | `policy_reads_the_code` | GG-3: `status` in a patched `HUMAN_ONLY` fails the check | The spec table read again |
| T10 | `skill`, `skill_cases` | L-SKILL, a case per clause | Each clause removed in turn |
| T11 | `budget_examples` | L-BUDGET, worked: 0, 1, 2 visible against 1; 4,400 and 4,401 characters; no agent | `<=` becomes `<` |
| T12 | `live_skills_and_budget` | The real tree | The key removed from a skill |
| T13 | `xref`, `reference_cases` | Resolves; a trailing dot; unknown; in JSON, TOML, Python; U4 | The strip dropped |
| T14 | `root_path_cases` | Exists; missing; a placeholder after the directory | `exists()` dropped |
| T15 | `mention_examples` | D5, D6, worked: `vsdd gate red --story X`; `vsdd survey story`; `vsdd -C <dir> path <id>`; `vsdd nope`; `vsdd gate nope`; `gate wave`, both switches; `vsdd story new-fix`, `vsdd --version`, `vsdd list contract` pass; `vsdd story new fix`, `vsdd version` fail; no heading | k fixed at 2; names from stems |
| T16 | `dead_word_cases` | D7: a phrase; `pr-manager`; `wave-gate-data`, `adversarial-review` pass; 11, 22, 117 entries; no list | Substring match for names |
| T17 | `live_xref_and_dead` | The real tree | `spec-steward` in a method |
| T18 | `method`, `step_table_tie` | The two real tables; a broken row | The positional pairing dropped |
| T19 | `reach_examples` | L-METHOD, worked: in a row; a stage agent's; a skill's; none; the switch off | The skill clause dropped |
| T21 | `citation_cases` | L-TEMPLATE; the real tree | The `skills/` clause dropped |
| T22 | `tree`, `size_examples` | L-SIZE, worked: 262,144 and 262,145 bytes; the icon; the total at the cap, one over; empty; real | `>` becomes `>=` |
| T23 | `changelog_examples` | D9, worked: descending; reversed; equal; another heading; (c) both switches; `version_tagged` | Equal versions accepted |
| T24 | `callers_examples` | L-POLICY: `gate`, `status --fix`, `--version` pass; `nope` fails; `gates.toml`; real | The prefix rule dropped |
| T25 | `steps`, `step_name_cases` | D10: the three forms; `'check'`, a ternary, no `-p${` inside `converge(`; anything outside | `-p` made optional |
| T26 | `live_workflows` | Every script and toy; one with `converge(` yields a name | `-p${pass}` renamed |
| T27 | `homes`, `every_check_has_a_home` | D12: the ids are the design's; each home exists | A row deleted |
| T28 | `check_cmd`, `shell_sources` | D13: `py/a b/ö.sh`, `bin/vsdd`, `bin/x` listed; the real tree; a `.sh` beginning `#!/bin/bash` fails `shell_syntax`, with `#!/bin/sh` passes; no source | The literal list restored |

The environment: the template's; git children also get a `HOME` under `tmp_path` and 60 seconds. No
test starts Node.

## 8. Order of work, and what the builder returns

Before the builder starts: the stack holds seam 1, seam 2 and the six wave 1 units of section 4;
`unit.sh` names `check.py static`.

1. `SL` with its example tables (T10 to T26), then the two data files.
2. `CK`: `design_path`, GG-3, D3, D11, D13, the annotation; then `main` and ruff (T1 to T9, T28).
3. `RL`, `AF` (E1, E2), the three hunks, `L/checks.toml`, T27.
4. While working: `uv run --no-sync python -B -m pytest -q -p no:cacheprovider tests/lint
   tests/unit/test_policy.py`.
5. The spec files of section 2.
6. Once: the commands of `ORCHESTRATION.md` 3, then `uv run --no-sync python tools/check.py
   static`, its last ten lines copied.
7. The breaks, in a scratch clone (D3) with `rewrite/spec` beside it.

Return the template's seven items, with the generated `RUFF_KNOWN`, LINT-F1 to LINT-F3 (in
`extra-widen-lint.json`), and the branch taken of `SL1-42`.

**Open question,** for the user before wave 3 is planned: L-SIZE's 3 MB cap (1.12 MB at seam 1;
`story.js`, one of twelve, is 125 KB) will be crossed by a workflow unit that cannot change the
cause. Default: the cap as written; that unit reports it.
