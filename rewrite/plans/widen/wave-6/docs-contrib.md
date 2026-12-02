# Unit plan: `docs-contrib` (wave 6, group Tree close)

Package **D3** (`rewrite/spec/packages/D3.md`). Spec (`SP` = `rewrite/spec`): `RC` =
`SP/packaging/repo-claude-md.md`, the one page D3 implements; with it `DOC`, `PR`, `CC` =
`SP/packaging/{documentation,plugin-release,check-command}.md`. **Base:** `df1669a32b9c`, planned
against its **code**, and against two **promises**: `release-tools` (`RT` =
`../wave-5/release-tools.md` 1.3, 2, 3.1 to 3.3, 3.5, D1, D6) and
`lint-first` (`LC` = `lint-first.md` here, 3.2; `O6` = `ORDER.md` here, which holds). `RS` =
`RESOLUTIONS-tree.md` here; `RS` 5: texts moved out of this plan, part of it.

Paths as `../ORDER.md`; `N` = `next`; `CL`, `CT`, `RM`, `RE`, `CH` =
`N/{CLAUDE,CONTRIBUTING,README,RELEASING,CHANGELOG}.md`; `CK`, `BD` = `N/tools/{check,build}.py`; `SL`,
`RL`, `CIW` = `T/lint/{shipped_lint,test_roster_lint,test_ci_workflow}.py`; `DL` =
`T/lint/docs_contrib_lint.py`; tests `tf` = `T/lint/test_docs_contrib_files.py`, `xr` =
`X/test_release_tools__docs_contrib.py`. In section 3 `pv/` stands for `plugins/vsdd-factory/`, which
a document writes in full.

## 1. Scope

**1.1 Built.** The five root documents in their final text, written for the repository root as it
stands after cutover step X3: paths are relative to that root, and none names `next/` or `rewrite/`.
`DL`: pure checks that hold each document to the tree, so that a later change of the tree fails the
static tier until the document follows. `tf`; `xr`; `RC` brought to the file as built. No story-path
file, rule, script or agent file changes: the unit lists no statement.

**1.2 Already there** (read). Five placeholders of 5 to 12 lines; four name `rewrite/`. Only `CH`'s
text is read, by `T/lint/test_lint_tree.py`. `BD` refuses the stamped-prelude markers in every `.md`
under `N` that it does not stamp (fact 2).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `tools/release.py`, `.github/workflows/release.yml`, `docs/migrating-from-rc.md`, `tests/design/` | `release-tools` (5) | Named now (D4); `DL.WAITS` passes each while `tools/release.py` is absent (`tf::waits`); `xr` skips, naming the unit and `RT` 3.1 to 3.3 |
| `tools/gen_reference.py`, `docs/reference/`, the pages of `docs/` but `migrating-from-rc.md` | `docs-user` (7) | The same, while `tools/gen_reference.py` is absent |
| A page beyond `DOC`'s set (team use) | `docs-user`, with its line of the map (DC-F1) | `tf::map` fails on a `docs/*.md` the map lacks |
| The sort of the hook rows and its lint, ES-1; `COMPLETE`, RT-F3 | `lint-first`; `lint-close` | `tf::changelog` passes the switch as true |

**1.4 Ordinary use.**

| Must work (document) | Test |
|---|---|
| U1 `uv run --no-sync python tools/check.py`, also with `static` or `e2e-smoke` (`CL`, `CT`) | `tf::check_words`: the child `python -B tools/check.py no-such-word` exits 2; its usage line holds each word a document writes after `tools/check.py`; `tf::check_exits` |
| U2 `uv run --no-sync python tools/build.py`, `--check` (`CL`, `CT`) | `tf::build`: the child exits 0 |
| U3 Every path named, as in `uv run --no-sync pytest -q tests/unit/test_dispatch.py`, `claude --plugin-dir plugins/vsdd-factory` and U6 | `tf::paths_live` |
| U4 `/vsdd-factory:setup`, `/vsdd-factory:status`, `vsdd doctor`, `vsdd release` (`RM`, `RE`) | `tf::names_live` |
| U5 The install lines of `P/README.md`: `/plugin marketplace add bohica-labs/claude-mp`, `/plugin install vsdd-factory@claude-mp` (`RM`) | `tf::ties` |
| U6 `node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs`, the line of `ci.yml`'s job `workflows` (`CT`) | `tf::ties` |
| U7 `uv run --no-sync python tools/release.py prepare <x.y.z>`; the notes of `1.0.0` (`RE`, `CH`) | `xr` |
| U8 `gh secret set <NAME> --repo bohica-labs/vsdd-factory`, and `gh secret list` with that option (`RE`; fact 3) | `tf::secrets` |

**Refused,** the lint naming document and thing, each by the test of section 7 that carries its
number: R1 an absent path; R2 the literal marker; R3 a count of shipped parts; R4 a token-shaped
value; R5 `next/` or `rewrite/`; R6 a document over its cap; R7 no heading for the manifest's
version, or no text under it; R8 a `vsdd` word that is no command, a `vsdd-factory:<name>` outside
the roster, an old-system word; R9 a secret a workflow reads that `RE` lacks; R10 a `docs/*.md` the
map lacks. **The corpus:** unchanged; the unit reads no shell text.

## 2. Files

**New.** `DL`; `tf`; `T/lint/docs_contrib_breaks.json`; `xr`. **Extended** (B0's placeholders; each
text is replaced whole; no existing test changes): `CL`, `CT`, `RM`, `RE`, `CH`. **Generated.** None.
`paths.txt` gives the unit these nine and `RC`; no hunk in another unit's file.

**Spec files.** `RC`: the fenced skeleton becomes `CL` as built; "about forty lines" gains "; the lint
holds it to 60 lines and 4,096 bytes"; after the skeleton: "The marker comments are named without
their leading characters: `tools/build.py` refuses the whole marker in a file it does not stamp. A
line that names what a later package builds stands from the start; the lint passes such a path until
that package's first file exists. What the lint cannot read is held by review."

**Not touched.** `CK`, `BD`, `SL`, `RL`, `CIW`, `T/lint/checks.toml` (`lint-close`); `P/README.md`,
`N/docs/` (`docs-user`, `release-tools`); `ci.yml`, `e2e.yml`; `DOC`, `PR`, `CC`; the root `CLAUDE.md`.
**Test support.** `SL.plugin_tree(tmp_path, files)` builds every fixture tree: no factory
project is needed. **Bytes shipped (D42):** none.

## 3. Interfaces this unit provides

3.1 to 3.5 are the content: each document's `##` headings in order (`DL.HEADINGS`) and what stands
under each; a fact not listed is not written. Paths and commands stand in backticks.

**3.1 `CL`.** `RC`'s skeleton, heading for heading and sentence for sentence, but: (a) `## Check your
work`: the indented line `uv run --no-sync python tools/check.py`, its comment "static checks, unit
tests, workflow tests; about three minutes"; "The first time, run `uv sync --frozen`."; the two
sentences on the end-to-end tests. (b) `## Where things are`: a table with its separator row; five
rows, the first cell one backticked directory: `pv/` (the plugin: `agents/`, `skills/`, `methods/`,
`workflows/`, `schemas/`, `hooks/`, `py/`, `bin/`, `templates/`, `assets/`, `observability/`);
`workflow-lib/` (`prelude.js`: shared workflow code, stamped into every workflow); `tests/` (`unit/`,
`hooks/`, `lint/`, `conformance/`, `cross/`: pytest; `workflows/`: node --test; `e2e/`); `tools/`
(`build.py`, `check.py`, `gen_reference.py`, `release.py`); `docs/` (documentation; `docs/reference/`
is generated). (c) `## Rules the checks enforce`: six bullets; the second: "Do not edit between the
two `stamped:prelude` marker comments of a workflow file. Edit `workflow-lib/prelude.js`, then run
`uv run --no-sync python tools/build.py`."; the third with `uv run --no-sync python
tools/gen_reference.py`. `## Git`, `## Releasing`, `## What this repository is not`: unchanged.

**3.2 `CT`.** `# Contributing to vsdd-factory`, then:
- `## Set up`: `uv`, git, Node at `.nvmrc`'s major, Python at the roster's floor; `uv sync --frozen`
  once; `claude --plugin-dir plugins/vsdd-factory` tries the plugin.
- `## Layout`: the paths of `CL`'s table, a line each, with `pv/py/vsdd/` (standard library only)
  and `.github/workflows/`.
- `## The check command`: `CC`'s three forms and what each runs, as `LC` leaves the command: no
  ruff finding is tolerated, and nothing is called "not built". The exits, each code a backticked
  number (G-EXIT): `0` passed; `1` a failure; `2` usage, or the smoke runner absent or refusing;
  `130` a smoke run interrupted. `tools/build.py` writes the generated files and `--check` holds
  them.
- `## The four test layers`: (1) pytest: `tests/unit/`, `tests/hooks/` (a rule in process and through
  the real launcher), `tests/cross/`; U3's pytest line. (2) U6's line: `tests/workflows/` through
  `tests/workflows/harness.mjs`, and `tests/conformance/`. (3) Lint: `tests/lint/`, with
  `tests/lint/roster.toml`. (4) End to end, only when asked: real sessions in a copy of
  `tests/e2e/sample-project/`: `tools/check.py e2e-smoke`, and `tests/e2e/tier.py` in
  `.github/workflows/e2e.yml`.
- `## Adding an agent`: `pv/agents/<name>.md`; its rows in `tests/lint/roster.toml` and
  `pv/py/vsdd/policy/walls.toml`; its methods in `pv/methods/`; the build stamps the block of
  `workflow-lib/agent-shared.md`.
- `## Adding a skill`: `pv/skills/<name>/SKILL.md`; its roster row.
- `## Adding a workflow`: `pv/workflows/<name>.js` with the two marker comments of a shipped script;
  its roster row; `tests/workflows/<name>.test.mjs`, `tests/workflows/<name>_scenario.mjs`,
  `tests/lint/test_<name>_workflow.py`; the build stamps the prelude and writes
  `pv/py/vsdd/hooks/workflow-scripts.toml`.
- `## Adding a rule`: `pv/py/vsdd/rules/<id with underscores>.py` exposing `check`; one row of `RULES`
  in `pv/py/vsdd/hooks/registry.py`, where the lint that keeps the rows in order says; the build
  writes `pv/hooks/hooks.json`; cases in `tests/hooks/cases/<rule>.toml`, as
  `tests/hooks/cases/README.md` gives them; `tests/hooks/cases/ordinary-commands.toml` still passes.
- `## Adding a subcommand`: a module `cmd_<family>.py` or `cmd_<family>_<x>.py` holding `COMMANDS` in
  `pv/py/vsdd/state/`, `gates/`, `delivery/` or `cli/`; `pv/py/vsdd/cli/dispatch.py` finds it; tests
  in `tests/unit/`, where `tests/unit/test_index_wall_markers.py` walks every command. After the
  five: "Run the check: it names what else must follow. The design tables the tests compare with are
  read through `tests/design/`."
- `## Changelog`: a change a user can notice gets a line under `## [Unreleased]`, the first heading of
  `CHANGELOG.md` (added when absent); `tools/release.py prepare` alone writes a version's heading.
  The one exception: until the tag `vsdd-factory--v1.0.0` exists, an entry goes under `## 1.0.0`.
- `## Git and pull requests`: `CL`'s five rules; the jobs of `.github/workflows/ci.yml` pass.

**3.3 `RM`,** under 150 lines. `# vsdd-factory`; the manifest's `description`, word for word.
`## What it does`: the method in a few sentences (the description's terms; workflows run it, hooks
enforce it). `## Requirements`: Claude Code and Python at the roster's floors, the Python found by
`uv`; `uv`, `git`, `gh`; macOS or Linux. `## Install`: U5's lines. `## First steps`: U4's two
skills and `vsdd doctor`, then `docs/getting-started.md`. `## Documentation`, **the map**: one list
line a page, `- [<title>](<path>): <for whom, as DOC>`, in `DOC`'s order:
`docs/{getting-started,concepts,running-the-pipeline,configuration,observability,troubleshooting,migrating-from-rc}.md`,
`docs/reference/`, `docs/architecture.md`. `## Contributing`: `CONTRIBUTING.md`, `RELEASING.md`,
`CHANGELOG.md`. `## License`: MIT, `LICENSE`.

**3.4 `RE`,** at most 80 lines. `# Releasing vsdd-factory`: `PR`'s first paragraph; this is the
plugin's own release, not `vsdd release`, which releases a project that uses the plugin.
`## The procedure`: (1) U7's command, with what `RT` 3.1 says it writes (the version in
`pv/.claude-plugin/plugin.json`; `## <x.y.z> — <date>` over the entries of `## [Unreleased]`; the
Claude Code version the release is tested through, read from the `claude` on the path or `--claude
<path>`) and refuses; a pull request with what it wrote; CI passes; merge. (2)
`.github/workflows/release.yml` runs on every push to `main` and to `develop`: a list, each item
beginning with a job's id in backticks and saying in a clause what `RT` 3.3 gives it: `check` (the
tag `vsdd-factory--v<version>` absent: every job runs; at this commit: `release` and `marketplace`
publish what is missing; at another: the run ends), `verify`, `e2e`, `tested`, `untested`, `tag`
(`claude plugin tag plugins/vsdd-factory --push`), `release`, `marketplace` (the pull request in
`bohica-labs/claude-mp` that moves the entry's `ref` and `sha`). (3) There: review, its checks pass,
merge. `## What holds`: `PR`'s properties as `RT`'s hunk leaves them (an empty `CLAUDE_MP_PAT`
fails no job); a manual run with `skip_e2e` says in its summary that nothing was checked of the
tested version. `## Secrets`: list items beginning with the name in backticks: `CLAUDE_MP_PAT`
(read by `marketplace`; a fine-grained token on `claude-mp` alone,
Contents and Pull requests read and write; without it the job warns and prints the command to run by
hand in a clone of that repository, and the previous pin stands); `ANTHROPIC_API_KEY` (the jobs that
start real sessions); U8's lines; the owner types the command in their own terminal and pastes the
value at the prompt: no value goes into a file, a commit, a log or a session. `## Why the marketplace
is a separate repository`: publishing and rollback are a change there, never a moved tag here; a
user's machine receives the plugin directory alone. `## Versions`: `PR`'s last paragraph.

**3.5 `CH`.** `# Changelog`; two sentences (newest first; the release-candidate line is the tag
`v1.0.0-rc.25`), no line beginning `## `; then one `## ` heading, `## 1.0.0`, bare, over the notes of
1.0.0 as a list: the first release of the rewritten plugin; plain text, nothing compiled; workflows
run the pipeline, hooks enforce its rules, one tool `vsdd`; feature flags; team use; a project on a
release candidate follows `docs/migrating-from-rc.md`.

**3.6 `DL`,** standard library, pure. A `*_problems` returns `list[str]` and never raises on a
document's text: `[]`; a string for each defect, beginning `<document>: `; or one beginning `cannot
measure: ` (5.1). `DOCUMENTS`; `HEADINGS`; `CAPS`, lines then bytes (D5); `RELEASE_JOBS`, the eight
ids of `RT` 3.3 in order; `WAITS = ((marker, unit, paths), ...)`, 1.3's first two rows in that
order: the marker is the row's first path, the pages of `docs/` the map's seven others.
`read_documents(root) -> (texts, problems)`; `section(text, heading) -> str`; `named_paths(text,
anchors) -> list`; `path_problems(texts, root, waits=WAITS, complete=False)` (D4);
`count_problems(texts)`; `staging_problems(texts)`; `cap_problems(texts, caps)`;
`heading_problems(texts, headings)` (in order; others may stand between); `check_words(texts)`,
`usage_words(output)`, `exit_codes(text)`, `secret_names(workflows_dir)`: sets;
`listed_secrets(text)`, `job_names(text)`: lists; `secret_problems(text, workflows_dir,
both=False)`; `map_problems(text, root)`; `tie_problems(texts, plugin_readme, roster, description,
ci_doc)`. **Changed promises:** none.

## 4. Interfaces this unit needs

**4.1 At the base** (opened; loaded by path with `importlib.util`, `T/lint` on `sys.path` first).
`CK.main(argv=None, *, tiers=None) -> int`, `CK.SKELETON_DIRS`, `CK.MANIFEST_DESCRIPTION`;
`SL.{NEXT,COMPLETE}`, `SL.plugin_tree(tmp_path, files)`, `SL.changelog_problems(text, version, tagged,
complete)`, `SL.mention_problems(texts, names)`, `SL.command_names(complete)`, `SL.dead_words()`,
`SL.dead_word_problems(texts, words)`; `RL.reference_problems(paths: list[Path], roster: dict)`;
`CIW.load_ci(path=None) -> dict`; `vsdd.rules.secrets.token_format(text) -> bool`; `[platform]` of
`T/lint/roster.toml`.

**4.2 EARLY CUT.**

| Unit | Needed, by name | Fixed in; at the base | Code or name | Redo if its review changes it |
|---|---|---|---|---|
| `release-tools` (5) | `tools/release.py prepare <x.y.z> [--claude BIN] [--root DIR]`: its writes and refusals; no `x.y.z`: exit 2, the usage line. `notes [<x.y.z>]`: the text from `## <v>` to the next `## `, 0. **P1, asked:** a `## <v>` whose tag is absent answers `files.changelog` `already`, judged before R1: one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag give `prepared`, `TESTED_THROUGH` written | `RT` 3.1, 3.2, D6; not at the base. P1 stands in none: R1 can be read to refuse it (`RS` 4) | Name. `xr` skips until both files exist. Owed at the meeting: `xr` run; `RE` read against both | `RE` step 1; `CT` `## Changelog`; `xr`; `CH`, should P1 fall (question 2) |
| `release-tools` | `release.yml`, on push to `main` and `develop`: 3.4's eight job ids; `check`'s modes `full`, `finish`, `none`; the input `skip_e2e`; the two secrets. The paths of `WAITS`' first row | `RT` 3.3, 2, 3.5, D1; not at the base | Name; as above; the row ends by itself | `RE` step 2, `## Secrets`; `RELEASE_JOBS`; the row; `CT`'s closing sentence |
| `lint-first` (6); `e2e-smoke` (4) | `CK.main` on an unknown word prints `usage: check.py [<word> \| ...]` with `e2e-smoke` in it, returns 2 and runs nothing, also after ES-1; 4.1's names of `SL` keep name and signature; a lint file keeps `RULES`' rows in order; `CK.SMOKE_EXITS: dict[int, str] = {0: "passed", 1: "failed", 2: "refused", 130: "interrupted"}` | `O6` 1 (the fence), 3; `LC` 3.2; all stand but ES-1, the constant and that lint | Code at the base; those three are sentences of `CT`; `tf::check_exits` skips, naming `LC` 3.2, until `CK` holds the constant | U1's words; `CT` `## The check command`, `## Adding a rule` |

**The cut: at once, whole, from the stack's top. It lands after `lint-first`, synced onto it, so
that `tf::check_exits` runs and the trunk never holds a sentence the code contradicts (`O6`).**

**Seams.** Built code, no stand-in: `CK` (`tf::check_words`), `BD` (`tf::build`), `SL` and `RL`
(`tf::names_live`, `tf::changelog`), `CIW` (`tf::ties`: the round `ci-legs` keeps the job
`workflows`), the secrets rule (`tf::token`). `lint-first`: the row above. `lint-close` takes
of this unit the line `## 1.0.0` of `CH`. Cross test: `xr`.

**One home.** Reused through 4.1's names, never retyped: the changelog's forms, command names,
roster names, old words, token shapes, the floors, the description, the install lines, the node
line, the anchors.
**New shared names,** in `DL`, for `docs-user`'s pages: `DOCUMENTS`, `WAITS`, `section`,
`named_paths`, `path_problems`, `count_problems`, `staging_problems`.

**Facts about tools** (2026-12-02, in a `git archive` copy of `df1669a3`).
1. `python3 -B tools/check.py nonsense`: `usage: check.py [static | e2e-smoke]`, exit 2.
2. `python3 -B tools/build.py --check`: exit 0. With the skeleton's marker sentence appended to
   `CLAUDE.md`: twice `ERROR .../next/CLAUDE.md: stamped marker outside the stamping scope`, exit 1.
   With "the two `stamped:prelude` marker comments" in its place: exit 0.
3. `gh secret set --help` (gh 2.104.0): `gh secret set <secret-name> [flags]`; the value "reads from
   standard input if not specified"; `-R, --repo`, as `gh secret list` has.
4. At the base the workflows read `ANTHROPIC_API_KEY` alone; `CL` as 3.1 drafts to 44 lines.

**WAVE 5 AS READ** (the table: `RS` 5; checked at the close: `O6` 9). `RT` 1.3 gives this unit
the `## 1.0.0` heading, and R3 refuses only "neither heading"; `origin-proof.md` 3.5: `prepare`
alone writes the tested version (3.4, step 1).

## 5. Design decisions

- **D1. The marker sentence.** `RC`'s skeleton writes both markers; `BD`, which is closed, fails on
  them in `CL` (fact 2). The sentence names the comments by `stamped:prelude`; `RC` follows.
- **D2.** `CC` is the command's home: U1's line, "about three minutes". `RC`'s "about a minute" and
  its form without `--no-sync` go.
- **D3.** `DL` resolves a path against `SL.NEXT`, the root after X3.
- **D4. What a later unit builds is named now** (the orchestrating session's answer 14), and no
  sentence says "not built". A missing path passes only while its row's marker is absent: the waiver
  ends with that unit's landing, and nobody edits a document or `tf` for it. The first row (a unit
  of wave 5) waives nothing with `complete`; the second ends with `docs-user`'s
  `CK._run_gen_reference`, which fails on an absent generator (`DL`'s docstring).
- **D5. Caps.** `RM` "under 150 lines": 149. `CL` "about forty": 60 lines and 4,096 bytes. `RE`
  "about fifty": 80.
- **D6. No Markdown parser:** the paths are a regular expression over raw text, as L-XREF's path
  half is. So a `## ` line inside a fence reads as a heading: `DL`'s docstring and DC-OPEN-1 say so.
- **D7. `CH`:** one bare `## 1.0.0`: the date is the release's; nothing is unreleased beside it,
  and clause (c) of L-DOC needs the heading before the tag (P1).
- **D8.** `RE` does not copy the hand pin's command, which the job's warning prints: G-PATH would
  read the copy as a path here.
- **D9.** Old words are refused in four documents; `CH` may name what a release removed.

**5.1 Cannot measure; unexpected input.**

| Input | Result | Test |
|---|---|---|
| A document absent, not UTF-8 or empty; no workflow file, or one not UTF-8; `## Secrets`, `## Documentation` or the job list absent | `cannot measure: <what>: <why>`; never a pass | `tf::cannot` |
| The roster or the manifest absent or unparsable; no usage line from the child | The test errors or fails | `tf::ties`, `tf::check_words` |
| A row's marker there, its path not; the first row's path absent with `complete` | A problem | `tf::waits` |
| A path with a space, a non-ASCII letter or a glob character | Read up to it (G-PATH) | `tf::path_examples` |

No `except` but `UnicodeDecodeError` and `OSError` in the readers, each giving its `cannot measure`.

**5.2 Kill points.** None: nothing is written at run time. **5.3 Destructive actions.** None: the
package's own five placeholders are replaced.

**5.4 Text the unit reads but does not control:** the documents as later hands edit them, the
workflow files, `CK`'s usage line. None grants: each is a lint that fails the static tier on what
it reads and passes the rest without a word; review holds the rest, as `RC` says. All closed.

| Grammar | Reads |
|---|---|
| G-PATH | `(?<![A-Za-z0-9_./<>-])(?:A)/[A-Za-z0-9_./-]*`, `A` the first segments of `CK.SKELETON_DIRS`. Before `<`, `*`, `{`, `$`, `[` the token is cut back to its last `/`; else its trailing dots go. One ending `/` is a directory; any other exists |
| G-ROW | A table line whose first cell is one backticked G-PATH directory: each backticked `[A-Za-z0-9_.-]+/?` of its other cells is that directory plus the name |
| G-COUNT | `(?<![\w.])(\d+\|two ... twenty)\s+(?:[a-z-]+\s+)?(agents\|skills\|workflows\|hooks\|rules\|methods\|schemas\|templates\|commands\|subcommands\|gates\|checks\|scripts)\b`, case-blind |
| G-STAGE | `(?<![A-Za-z0-9_./-])(?:rewrite\|next)/` |
| G-SECRET | In a workflow file `\bsecrets\.([A-Z][A-Z0-9_]*)` but `GITHUB_TOKEN`; in `RE` the items of `## Secrets` that begin with a whole backticked span `[A-Z][A-Z0-9_]*` |
| G-JOBS | The items of `## The procedure` that begin with a whole backticked span `[a-z][a-z0-9-]*` |
| G-EXIT | In `CT`'s `## The check command`: each whole backticked span `\d+` |
| G-USAGE | `^usage: check\.py \[(.+)\]$`, split on ` \| `; in a document `tools/check\.py[ \t]+([a-z][a-z0-9-]*)` |

Outside, one ledger entry (DC-OPEN-1): a root-level file name; a path outside the anchors; a number
above twenty in words; "one"; `secrets: inherit`, `secrets[...]`; a `## ` line inside a fence.

## 6. Findings

None is assigned: wave 6's triage gives the unit no id, and the ledger holds no open entry of D3.
Handed on without an id (`O6` 3), both built: the `1.0.0` heading (3.5, `tf::changelog`); the two
secrets named, no value (3.4, `tf::secrets`, `tf::token`). `RT`'s RT-F3 (the tag's name in
`SL.version_tagged`) is `lint-close`'s, part B. **Written here.** DC-F1 (minor; D2): `DOC` lists no
page of team use, which D2 delivers after M5; replacement: a bullet for it in `DOC`, and
`docs-user` adds its line to the map (a hunk in `RM`).

## 7. Tests

Breaks: `T/lint/docs_contrib_breaks.json`, `{id, file, old, new, tests, why}`, for
`rewrite/tools/run_breaks.py`: B1 to B16, one at least a document and three in `DL`. A child is
`sys.executable -B`, a closed input, `LC_ALL=C`, no bound in seconds. No test starts `uv`, `gh` or
`claude`, or writes in the repository. An `_examples` test first accepts the input with the reason
absent.

| Test (`tf::`) | Proves | Break |
|---|---|---|
| `path_examples` | R1; G-PATH, G-ROW, worked: a file there; absent; `agents/<name>.md` and `test_<name>_workflow.py` cut to their directory; a trailing full stop; a web address and `<repo>/plugins/...` unread; a row's names | B1 `DL`: the cut before a pattern character dropped |
| `paths_live` | U3 | B2 `CL`: `check.py` to `chekc.py` in the table; B3 `CT`: `harness.mjs` misspelled |
| `waits` | Marker absent: a row's missing path passes; present: a problem; an unlisted missing path fails both ways; with `complete` the first row's fails and the second's passes (live: `SL.COMPLETE`) | B4 `DL`: the marker test dropped |
| `count_examples`, `counts_live` | R3 from `DOC`'s sentence, worked: "20 agents", "twelve workflows", "13 model-visible skills", "2 rules" fail; "1 agent", "Python 3.11", "the four test layers", the empty text pass | B5 `RM`: "20 agents" |
| `staging`, `token` | R5, R4, by example and live | B6 `CT`: a `rewrite/spec/` path |
| `caps`, `headings` | R6 at both sides: 149, 150 lines; 60, 61; 4,096, 4,097 bytes; 80, 81. One heading more passes; one missing or moved fails. Live | B8 `DL`: `149` to `150`; B9 `CL`: `## Git` renamed |
| `names_live` | U4, R8: `SL.mention_problems` with `SL.command_names(SL.COMPLETE)`, `RL.reference_problems`, and `SL.dead_word_problems` over the four (D9): `[]` | B7 `RM`: `vsdd doctor` to `vsdd doctr` |
| `changelog` | R7: `SL.changelog_problems(text, version, False, True)` is `[]` for the manifest's version; `section` of its heading holds text | B10 `CH`: `## 1.0.0` to `## 1.0.1` |
| `check_words`, `build` | U1, U2, R2 | B14 `CT`: `static` to `statik`; B11 `CL`: the opening marker in bullet two, its slashes as JSON escapes (`u002f`), so the table passes `BD` |
| `secrets` | R9, U8: each name `secret_names` finds is listed, with its `gh secret set` line; a fixture reading a second name fails | B12 `RE`: `ANTHROPIC_API_KEY` renamed |
| `check_exits`, `jobs` | `exit_codes` of `CT`'s section is `set(CK.SMOKE_EXITS)`. `job_names(RE)` is `list(RELEASE_JOBS)`; an item that opens with a backticked command gives no id | B15 `CT`: `130` to `131`, run once the constant stands; B16 `DL`: the whole-span test dropped |
| `ties`, `map`, `cannot` | U5, U6: `RM` holds the description (white space folded), both floors, and install lines that stand in `P/README.md`; `CT` holds the `node --test` line of `CIW.load_ci()`'s job `workflows`. R10, fixture and live. 5.1's rows | B13 `RM`: a floor changed |
| `xr::prepare`, `notes`, `jobs`, `secrets`, `first_release` | No `x.y.z`: exit 2, naming `prepare`. `notes <manifest version>`: 0, `CH`'s section. Each id of `job_names(RE)` is a job of `release.yml`, `skip_e2e` its input. `secret_problems(..., both=True)` is `[]`. `prepare 1.0.0 --root` on a `git init` tree under `tmp_path` with the real `plugin.json`, `CH` and `checks_origin.py`, `RT`'s double as `--claude`: `prepared`, `files.changelog` `already`, the constant written (P1) | (at the meeting) |

## 8. Order of work, and what the builder returns

Steps: `DL` and `tf` with their fixtures (the live tests fail on the
placeholders); `CL`, then `tf::build`; `CT`; `RM`; `RE`; `CH`; `RC`; the breaks table; `xr`;
`tools/check.py static` once; the unit's line once, through the queue: `T/lint` and the four
story-path files of `O6` 1. The builder touches nothing of "Not touched" and writes
each document from section 3 and the tree.

**The return:** the template's seven items; the plugin's size, unchanged; lines and bytes of the five
documents; DC-F1, DC-OPEN-1.

**Open questions.**
1. The user (`../wave-4/RESOLUTIONS.md` 5, question 7; `RT`'s questions 1 and 2). `RE` names
   `ANTHROPIC_API_KEY` and the pin job as the defaults build them; another answer changes two items.
2. P1 (`RS` 4) is carried to `release-tools`' launch (`O6` 9); `xr::first_release` holds it.
3. Probe, at X5: `RT`'s question 4; `RE` follows `release.yml`.
