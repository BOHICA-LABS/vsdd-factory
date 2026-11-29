# Unit plan: walls-read

Wave 1, rules group. Packages H3 (`read-walls`; `write-scopes` is `walls-write`'s) and C2 (the wall
table). Briefs: `rewrite/spec/packages/H3.md`, `C2.md`. Spec: `rules/read-walls.md`,
`topics/{information-walls,rule-model,rule-testing}.md`, `tables/{walls,rules,events}.toml`.
Planned against trunk `6d2ae47e` and the plans of
the three units it comes after (section 4), from whose stack it is cut. Builds on the plans
`step-3/hook-runner.md`, `hook-runner-b.md` and `step-4/rules.md`. Paths as `ORDER.md`; `RW` =
`R/read_walls.py`, `RD` = `H/reads.py`, `ST` = `V/scenario_text.py`, `WT` = `V/policy/walls.toml`.

## 1. Scope

**1.1 Built.** The rule `read-walls`: its row, `RW`, and `RD`, the one reader of what a call reads. It
judges `Read`, `Grep`, `Glob`, `Bash`, `Agent`, `Task` and the four browser tools on `PreToolUse`, and a
scenario reader's final message on `SubagentStop` (`ST`). `WT` gains policy tests and two `read`
entries.

**1.2 Already there** (at the base). `WT` whole, a `list <kind>` entry for each of the 32 kinds;
`classes_of`, `Ctx.row`, `shell.parse`; `H/writes.py`, the model for `RD`.

**1.3 Left out.**

| Item | Owner | Meanwhile |
|---|---|---|
| A spike runner's inherited walls; walled spikes (`P3REQ-09`) | `spike-bounds` (2), replacing `RW._spike_block` | A spike row reads only `tmp` and the plugin: `spike_walls_unbuilt` (T21). An accepted limit: no spike works before then |
| `list flag` (`D31-2`); `sync`, `claim` (`D33-4`) | `flags-core` (2), `team-claims` (4) | An unknown kind is refused (T17) |

**1.4 Ordinary use.** Closed. `impl` = `vsdd-factory:implementer`; the last cell is the test.

| # | Must work (led to by) | |
|---|---|---|
| W1 | main: `Read` of source, a story, a contract, the event log (every skill) | T10 |
| W2 | main: `Grep`, `Glob` from the project root; as built by the rounds `fix-walls-read` (2026-11-28), also by an absolute pattern or path under the project and under the state directory | T12, and passing rows of `TH/cases/read-walls.toml` |
| W3 | `impl` in a story worktree: `Read` of `src/`, of a contract by absolute path | T10 |
| W4 | code-reviewer: `Read` of `conventions.md`, of evidence; `vsdd list project-conventions` | T11, T17 |
| W5 | product-owner: `Read` of a scenario; `vsdd list holdout-scenario` (`classes.toml`) | T10, T17 |
| W6 | clerk: `vsdd survey story --json` (`WT`) | T17 |
| W7 | an agent starts `vsdd-factory:spike-runner`; main starts any agent (`WT`) | T18 |
| W8 | the corpus, for main, `other` and every `story_only` row; with it since the rounds `fix-walls-read`, the rule's case table holds the ordinary absolute `Grep` and `Glob` forms as passing rows | T22 |
| W9 | main starts the product-owner, whose reply paraphrases; a workflow step stops | T24, T26 |
| W10 | main with `main_session_wall = false`: `Read` of a scenario | T13 |
| W11 | ui-reviewer: `browser_navigate` to an `http` address | T19 |
| W12 | adversary, which denies `outside`: `Read` under the plugin and `tmp` | T10 |

| # | Must be blocked | |
|---|---|---|
| X1 | `impl`: `Read` of a scenario; any caller: under `.factory/local/runs/` | T10 |
| X2 | code-reviewer: `Read` of `architecture/overview.md`; adversary: of `/etc/hosts` | T10, T11 |
| X3 | `impl` `Bash`: `cat .factory/holdout/HS-001.md`; `cd .factory && cat holdout/HS-001.md`; `cat < ...`; `sh -c 'cat ...'`; the path inside `python3 -c` | T15 |
| X4 | `impl`: `vsdd list holdout-scenario`, `vsdd refs X --include-w`; adversary: `vsdd review show U`; anyone: `vsdd list nonsuch` | T17 |
| X5 | main: `Grep` at `.factory`, at `.factory/holdout`; `Glob` `.factory/holdout/*.md` | T12 |
| X6 | scenario-reviewer: `Grep` from the project root; holdout-evaluator: `grep -rn x .` there | T12, T29 |
| X7 | `Read` of `<worktree>/.factory/stories/x.md` | T14 |
| X8 | `impl` starts the adversary; the clerk starts anything | T18 |
| X9 | ui-reviewer: `browser_navigate` to a `file:` address of a scenario; an upload of one | T19 |
| X10 | the main-started product-owner's reply repeats 8 words of a scenario, each try | T24 |

**The corpus** (seam 1's form and loader, `wave-1/ORDER.md` 3; an expected block is a
`[[corpus_block]]` in `TH/cases/read-walls.toml`): no entry is a block of this rule for W8's callers (T22
runs each as each of them); one whose own caller is the holdout-evaluator or the spike runner,
naming a denied path, is listed.

## 2. Files

**New.** `RW` (`check`, `SELFTEST_CASES`; `__all__ = []`); `RD` and `ST` (section 3; `ST` is not
under `H/`: the tool's check before a fix story will import it).
`TH/test_walls_read_{policy,reads,rule,stop,scenario_text,corpus}.py`; `TH/cases/read-walls.toml`;
payloads `TH/payloads/{PreToolUse,SubagentStop}/walls-read-*.json`, by hand (fact 4).

**Extended.** `H/registry.py`, one whole row in the base's row form before `# <<< rules`:
`RuleEntry(id="read-walls", on=(("PreToolUse", ("Read", "Grep", "Glob", "Bash", "Agent", "Task", <the
playwright atom, spelt as in TOOL_ATOMS>)), ("SubagentStop", ())), kind="gate", fail="closed",
locked=True, summary=...)`. `WT`: `[callers].read` gains `"--help"` and `"-h"` (they reveal
nothing, like `--version`); the closing note points `HUMAN_ONLY` at
`vsdd/rules/gate_guard.py` and `GOVERNED` at `vsdd/rules/merge_guard.py`; nothing else.
`U/test_policy.py`: the pinned `read` list gains the two entries, nothing else.

**Generated.** `P/hooks/hooks.json`, by `tools/build.py`.

**Spec files.** `rules/read-walls.md`: the Bash bullet becomes the grammar and limit of 5.4 S1;
`Grep`/`Glob` gain D5 and D6; sentences for D2 to D4 and D7 to D14; the codes of 3.1; `Task` beside
`Agent`.

**Not touched.** The hook core, `H/{shell,writes,paths,policy,caller}.py`, `R/gate_guard.py`,
`V/config.py`, the other files of `TH/`. Another owner's test that fails only because this row now
runs on its call is reported, not edited. **Test support.** `runner_helpers`;
`rule_projects.story_project` for W3 and T22.

## 3. Interfaces provided

**3.1 The rule.** `vsdd.rules.read_walls.check(ctx, cfg) -> Block | None`; one builder `_block(code,
reason, fix)`; `None` when nothing is denied or the input names nothing, else the first of:

| Path | Code; fix |
|---|---|
| row shape wrong, `PreToolUse` | raises `hooks.policy.PolicyInvalid`; the core blocks `policy_invalid` |
| spike row, D11 | `spike_walls_unbuilt`; "Return blocked: spike containment is not built yet." |
| invalid configuration, D12 | `config_invalid`; "Fix .factory/factory.toml." |
| check 5 | `stray_state_path`; "Read `<the correct absolute path>`." |
| a path in a denied class | `class_denied`; F1 or F2 |
| search root above a denied class, D5 | `ancestor_search`; "Narrow the path to a directory below `<root>`."; D6: "Add the line .factory/ to .git/info/exclude, or narrow the path." |
| `vsdd` read command, D7 | `reveal_denied`; F2 |
| dispatch, D8 | `dispatch_denied`; "`<row>` may start only: `<list, or "no agent">`." |
| browser address unreadable | `address_unreadable`; "Open an http address, or use the Read tool." |
| stop: a quote | `quotes_scenario`; "Say what you did without quoting scenario text." |
| stop: cannot measure | `final_message_unreadable`; "Reply again in plain text." |

F1, for `runs`, to a row that does not deny `reviews`: "No caller reads step records; findings are shown
by vsdd review show `<unit>`."; a row that denies `reviews` gets F2. F2: "This wall is locked. Work from
what your prompt gives you, or return blocked and say what you need." A reason names the path or words,
the class and the row, never scenario text (a quote names the file). On `PreToolUse` only
`PolicyInvalid` and an `OSError` of `classes_of` leave `check` (`policy_invalid`, `rule_error`); at
a stop the core would only log, so there every exception becomes `final_message_unreadable`.
`SELFTEST_CASES` (`session-rules` 3.6): one case, `code`
`class_denied`, `payload` the implementer's `Read` of `{root}/.factory/holdout/x.md` (`session_id`
`selftest`, `cwd` `{root}`), `files` that file.

**3.2 `vsdd.hooks.reads`.** Only `file_address` raises.

- `read_targets(seg: shell.Segment, home: str = "") -> tuple[str, ...]`: absolute paths in word order, by
  5.4 S1; `()` on any internal fault.
- `recursive_roots(seg, home="") -> tuple[str, ...]`: `()` unless D13 holds; else the segment's
  targets that are existing directories, or `(seg.where,)` when it has none.
- `file_address(text) -> str | None`: the absolute path a `file:` address in `text` names; escapes
  decoded by `cli.dispatch.decode_text`, query and fragment cut; `None` when there is none. Raises
  `AddressUnreadable(ValueError)`: a host other than `localhost`, a relative form, a bad escape.
- `search_root(tool, tool_input, cwd) -> tuple[str, str, str]`: as built by the rounds `fix-walls-read`
  (a departure from this line as first written, which gave two values): E in its lexical form, E in its
  physical form, and the unjoined rest of the pattern (D5).
- `denied(names, deny, allow, classes) -> tuple[str, ...]`: the members of `names` in `deny` that no member
  of `names` in `allow` lifts (D4). `contains(outer, inner, classes) -> bool`: every glob of `inner` begins
  with `X/` for a glob `X/**` of `outer`. `prefixes(name, classes) -> tuple[str, ...]`: each shipped glob
  of the class, cut before its first component holding `*`, `?` or `[`. `denies_product(row,
  classes) -> bool`: `read_deny` holds a name of `[_product].precedence`.

**3.3 `vsdd.scenario_text`.** `QUOTE_WORDS = 8`. `words_of(text) -> list[str]`: casefolded, split at
runs of characters that are not `str.isalnum`. `quoted(text, holdout_dir, *, words=QUOTE_WORDS) ->
str | None`: the POSIX name, relative to `holdout_dir`, of the first file in sorted order (every
regular file below it, read as UTF-8 with replacement) sharing `words` consecutive words with
`text`; `None` when none, or no such directory. Raises `OSError` for a file it cannot read.

**Changed promises.** None: these names are new.

## 4. Interfaces needed

**At the base** (each opened), under `V/`: `hooks/model.py` (`Ctx`, `Block`); `hooks/policy.py`
(`PolicyInvalid`, `PolicyRow(name, data, spike)`, `tables().classes`); `hooks/shell.py` (`parse`,
`Segment`, `HEREDOC_SHELL_READERS`, `shell_command_string`); `hooks/gitfs.py::worktree_root`;
`config.Config.get`; `cli/dispatch.py::decode_text`. A `Block` exits 2 in every mode (`launch.sh`
line 158).

**Seams: this unit comes After three of its wave** (`ORDER.md` 6): a fail-closed gate cannot stand
in a missing import. It is cut from the stack's top once `session-rules`, `walls-write` and
`gate-guard` are on it, calls their code as their plans give it, and tests through it; no cross
test is owed.
- `session-rules` 3.5: `Ctx.row`, `Ctx.main_session_wall`; at a stop, gates run before
  `lifecycle-log`, which does no stop work while a `Block` stands (T13, T24, T30).
- `gate-guard` 3.2: `gate_guard.tool_call(segment) -> ToolCall | None` (`.words`, `.flags`),
  `carries(call, flag) -> bool`; `RD` has no reader of a `vsdd` call (T17).
- `walls-write` 3.1: `paths.classes_of(path, project, where=None, plugin_root="")` with its four
  changed answers and its `OSError`; `paths.stray_state_path(path, project) -> Path | None` (T14, T31).
- No unit of the wave adds an artifact kind, so `[reveals]` gains no row.

**One home.** Read, never retyped: classes, nesting and prefixes from `tables().classes`; `[reveals]`
and the row's keys from `WT`; a `vsdd` call's words (`gate_guard`); check 5 (`paths`). New shared
names: all of 3.2 and 3.3. T4 ties `reads.contains` to `test_policy.nested_classes`.

**Facts about tools** (1, 2: `python3 -B` on the base's `py/`; 3: a scratch repository).
1. `classes_of` printed `()` for `<root>/.factory/holdout`, `('holdout',)` for `.../holdout/_`.
2. `hooks.policy.tables().row("reveals")` returned a row named `reveals`; `callers` likewise.
3. ripgrep 15.2.0, `.git/info/exclude` listing `.factory/`: `rg --hidden -l W .` did not print the
   scenario from the root, its parent or a linked worktree; it did when the path or a `-g` named
   `.factory`. So `Grep` (item 14); a `Glob` naming `.factory` reaches in (item 44).
4. `PreToolUse` on `Agent` carries `tool_input.subagent_type`. All 15 `SubagentStop` payloads in
   `rewrite/spike/probes-round-3/logs/` carry `agent_type` and `agent_transcript_path`; 5 also
   `last_assistant_message`. A step's transcript is under `subagents/workflows/` (item 56).

## 5. Design decisions

- **D1.** `Segment.args` do not say which words were quoted, so S1 expands a quoted pattern too.
- **D2.** The main wall's one home is `Ctx.row`: the rule judges the row it is given.
- **D3.** An existing directory is judged as a file `_` directly in it, so the directory a class begins
  at is in the class (fact 1).
- **D4.** `read_allow` lifts only the denial of a class the allowed class is nested in, never `outside`:
  a symlink at an allowed name to a file outside stays denied.
- **D5.** `Grep`, `Glob`. E is `path` or `cwd`, joined with the leading components of the pattern (`Glob`
  `pattern`, `Grep` `glob`) that hold no `*`, `?`, `[` or `{`, its last component left off. In order:
  check 5; E denied (D3); for a row with `denies_product`, E above the project, or on one line of
  ancestry with `<worktree root>/<prefix>` of a configured glob of such a class: `ancestor_search`;
  for E above a denied class with shipped globs: `ancestor_search` if E is the state directory or
  under it, or the unjoined part of the pattern holds `.factory` in any case, or D6 fails.
  **As built by the rounds `fix-walls-read` (2026-11-28; `rewrite/spec/rules/read-walls.md` is the text):**
  E is the literal prefix joined as typed and judged at its lexical and its physical form; a `..` in
  the rest of the pattern is refused, and so is a brace group that cannot be read (unbalanced, or past
  256 expansions), with its own reason; every brace expansion is judged. An absolute `Glob` pattern is
  judged at itself (the base is `/`, not `path` or `cwd`). A `Grep` `glob` is a filter, never a root: it
  keeps `path` or `cwd`, and before the allowance of D6 a glob that can match the state directory's
  name is refused, because such a glob overrides the skip of `.git/info/exclude` (measured with
  ripgrep). Open after the second round: the glob reader models `*` and `?` only (a bracket class is
  read as text), `fix-walls-read-r2-C1-2`, for the round `fix-walls-glob` on the trunk.
  **Amended on 2026-11-29 by the orchestrating session**, after two passes of `fix-walls-glob` left the class
  open twice (the Grep tool splits the field into several globs; ripgrep is anchored at more spellings than
  the reader held; and a correction for reader agents let a search through that the pass before refused): a
  `Grep` `glob` is judged by over-approximation, and every doubt refuses. (i) The field is split exactly as
  the Grep tool splits it (at runs of whitespace; a piece holding `{` and `}` kept whole; every other piece
  split at `,`), and every piece is judged. (ii) The anchor is every directory ripgrep may be started in or
  given: the session's working directory and E, each lexical and physical; no single reading is chosen.
  (iii) A wildcard, a class, a brace group and any construct the reader does not model are taken to match
  whatever would let the piece reach the state directory. (iv) The proof is generated, not chosen: a
  differential against rg, run both ways the tool spawns it (inside the search directory with `.`; from the
  session's directory with the absolute path), over globs generated from every spelling of the state
  directory's path (each suffix with `**/` in front, each proper prefix with `/**` after, each component
  replaced by `*`, the class and brace forms of a component) and over the ordinary globs, at every placement
  (the root; a subdirectory with `..` and with the absolute root; the parent by `..` and by its absolute
  path; a story worktree with the root as path). The rule never allows a call for which rg prints a line
  under the state directory: soundness, without exception. Every over-refusal is listed in the test by name,
  and no ordinary glob (`*.rs`, `**/*.md`, `*.[ch]`, `*.{ts,tsx}`, `test_*.py`, `src/**`, `src/**/*.rs`,
  `docs/**/*.md`) is refused from a placement an ordinary session uses. The confinement of a reader agent's
  search to a glob's stem holds only where realpath(E) is realpath(cwd) and the field is one piece.
- **D6.** The allowance above the state directory is measured: `<project root>/.git/info/exclude` has a
  line `.factory/`, `.factory`, `/.factory/` or `/.factory`.
- **D7.** A `vsdd` call, read by `gate_guard.tool_call` on each segment, reveals: for `list`, the entry
  `list <words[1]>`, or every class the row denies when there is none;
  otherwise the entry of the longest prefix of `words` and, when `carries(call,
  "--include-walled")`, the entry with that flag. On `list` the flag adds nothing.
- **D8.** `Agent` and `Task` alike. `dispatch` absent or `[]`: nothing; `"*"`: anything; else
  `subagent_type` must be a member. A missing or non-string type is the default agent, no member.
- **D9.** Browser tools: every string at any depth of `tool_input` is read for a
  `file:` address; for `browser_file_upload` every other string is a path.
- **D10.** The stop check applies when the stopping agent's row does not deny `holdout`,
  `ctx.main_session_wall` is true, and `agent_transcript_path` does not hold `/subagents/workflows/`.
  The message is `raw["last_assistant_message"]` when a non-empty string (`platform-proven-5.md`,
  "Agent bodies"); else, from the JSON Lines file at `agent_transcript_path`, the `text` blocks of
  `message.content` in the `assistant` lines after the last `user` line. A quote is `QUOTE_WORDS`
  consecutive words of a file under `<state>/holdout/`. `stop_hook_active` is not read.
- **D11.** A spike row: 1.3.
- **D12.** With an invalid configuration no product class can be computed: a row that denies one is
  blocked from every path outside the state directory; other rows are not.
- **D13.** A recursive reader in `Bash`: a program whose basename is `find`, `du`, `tree` or `rg`;
  `grep`, `egrep` or `fgrep` with `r` or `R` in a short cluster, `--recursive` or
  `--dereference-recursive`; `ls` with `R` in a cluster or `--recursive`. For a row with
  `denies_product` each of its `recursive_roots` is judged as D5 judges E.
- **D14.** Under `walls-write`, `.reference/` is no product class, and no shipped row denies
  `reference` (the design's lists do not name it); adding the name to a row keeps it out.

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | Test |
|---|---|---|
| policy table missing or unparsable; `read_deny` absent or not a list of strings; `read_allow`, `dispatch` present and not one; an `agent_type` of `reveals` or `callers` | `PolicyInvalid`, so `policy_invalid` | T27 |
| invalid `factory.toml`: a row denying a product class; any other row | `config_invalid`; judged on state classes, the wall on | T28, T13 |
| the exclude file absent, unreadable or without the line | `ancestor_search` | T12 |
| a word with `$` or a backtick; relative with unknown `where`; `~user`; expansions past the 200th in sorted order | not read (S1) | T6, T7 |
| a path with a space, a non-ASCII letter or `[`; a glob word matching nothing | judged like any other; names nothing | T6, T15 |
| a browser address that cannot be resolved; `subagent_type` missing | `address_unreadable`; D8 | T19, T18 |
| `classes_of` raises `OSError` | `rule_error`, never a pass | T31 |
| stop: the message key absent, empty or not a string: the transcript (D10). Neither source gives text; a holdout file unreadable; any exception (the one `except Exception`) | `final_message_unreadable` | T25 |
| judging passes 4 s; a crash before `check` | `runner_timeout`, `rule_error` on `PreToolUse`; at a stop the core only logs (section 8, question 1) | the core's own |

**5.2 Kill points and shared state.** None: the rule writes nothing.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.**

*S1, the `Bash` command.* An early block with no measured backstop: the template's default. The grammar:
- R1 each word of `seg.args`, for every segment with a program, opaque or not;
- R2 for a word `x=value` or `--opt=value`, the value too;
- R3 the target of a redirect whose operator, after its digits, is `<` or `<>`;
- R4 a `file:` address in any of these (an unreadable one is not read);
- R5 for a shell of `HEREDOC_SHELL_READERS` with a `-c` string whose own parse is not opaque, that
  string's targets, one level, as `writes.shell_command_targets` does;
- each text is dropped if empty, beginning with `-`, or holding `$` or a backtick; `~` and `~/x` take
  `home`; a relative one is joined to `seg.where` and dropped when that is unknown; with `*`, `?` or `[`
  it is expanded by `glob.glob`, sorted, the first 200; else it is the path, existing or not;
- B2 for each denied class with shipped globs and each of its `prefixes`: an occurrence in the raw
  command text, compared without case, counts when the characters before and after it are not of
  `[A-Za-z0-9_.-]` (or are the ends), and the text there does not go on as a prefix of an allowed
  nested class;
- a `vsdd` call (D7); a recursive reader, for a row that denies a product class (D13).

All else passes without a word: substitutions, variables, subshells, here-document bodies, interpreters
(T6, T7, T15 to T17, T22, T29; the forms outside: section 6). The limit, for
`rules/read-walls.md`: "In `Bash` the rule blocks what it can read: a word, an input redirect or a `file:`
address that names a path in a denied class, that class's own path written out, a `vsdd` read
command and, for a row denied product code, a recursive search (`grep -r`, `rg`, `find`, `ls -R`,
`du`, `tree`) from above it. What reaches the path another way passes: a variable, a substitution, a
script, `git show` of the state branch and, for other rows, a recursive search from above the state
directory. Give a walled agent no general shell. `vsdd refs`, `coverage` and `path` print the
paths and titles of files in the caller's denied classes other than `holdout` and `reviews`." A stricter answer tightens the grammar only:
opaque segments, recursive readers for every row, `git show` of the state branch, interpreters.

*S2 to S6, S8, all closed.* `file_path`, `path`: the one path given, its literal and resolved forms
both classified. `Glob` `pattern`, `Grep` `glob`: D5; a pattern reaching the state directory with
neither a literal component nor the text (`.fact*/**`) passes: the ledger entry. Browser input: D9,
with `file:`, `file:/`, `file://`, `file://localhost/` in any case. `subagent_type`: equality. The
exclude file: D6's four lines. `vsdd` words: `gate_guard`'s reader.

*S7, the final message.* A block with no measured backstop that is not shell text: **an open question
for the user** (section 8). Meanwhile: D10's early block, which passes a paraphrase. No surface is
a grant.

## 6. Findings

**`L2-c2-2`** (assigned). 1, one entry per listable kind: confirmed built (32 kinds, 32 entries;
`test_one_reveal_entry_per_artifact_kind`). 2, `list project-conventions = ["guidance"]`: at the
base; pinned by T3. 3, a code-reviewer may list project conventions: T17. 4, spec text,
`rules/read-walls.md`, Notes: "A kind with no entry reveals every class the caller is denied; each
kind has one." Outcome: `fixed`.

**`P3SEAM-24`, part 3** (parts 1, 2: `records-locks`). No code: the core refreshes on every
`PreToolUse` it receives, and this row wires `Read` and `Grep`; T32. `fixed`, for part 3.
**Assigned elsewhere.** H3's others: `walls-write`.

**Written by this unit**, in `extra-widen-walls-read.json`. H1: `Policy.row` resolves the agent
types `reveals` and `callers` to those tables (fact 2; T27). B8, probe P8-3: unproven whether the
platform's `Glob`, from above, lists files of the excluded state directory (items 14, 44); if so,
it is `ancestor_search` for a row with a state denial. H3, from `catalogue` (c): plain `refs`,
`coverage`, `path` have no `[reveals]` entry: 5.4's last limit sentence; three rows are the
stricter answer. H3, the open list: the forms outside S1 and S3.

## 7. Tests

T1 to T3 are in `TH/test_walls_read_policy.py` (importing the helpers of `U/test_policy.py`), T4 to
T9 in `..._reads.py`, T10 to T21 and T27 to T32 in `..._rule.py`, T22 in `..._corpus.py`, T23 in
`..._scenario_text.py`, T24 to T26 in `..._stop.py`. From T10 on (but T23) a test calls
`hooks.main.run` with `entries=` naming this unit's row; the full registry runs only in T22, T24,
T30 and the case table. A block is asserted by its tag `read-walls/<code>`. An "outside" path is
`/etc/hosts`, never beside the project (`/tmp` is `tmp`). `HOME` is `tmp_path`; one project has a
directory `spécs dir` and a scenario `HS 1 é.md`. A refusal's input is first shown accepted.

| Test | Proves | Break |
|---|---|---|
| T1 `test_read_keys_shape` | every row has `read_deny`; it, `read_allow`, `dispatch` are lists of strings | a scratch `WT` row without `read_deny` |
| T2 `test_read_allow_is_nested` | each allowed class lies in a class its row denies | `read_allow = ["demo"]` on main |
| T3 `test_dispatch_and_conventions` | `dispatch` holds `*` or row names; the entry of `L2-c2-2` | delete the entry |
| T4 `test_contains_is_the_nesting` | `contains` equals `nested_classes`, all pairs | true for equal names |
| T5 `test_recursive_roots` | D13, form by form; `grep x f` and `ls -l` are none; a directory named, none named | miss a cluster |
| T6 `test_read_targets_grammar` | a case per form of R1 to R5 and per dropped form | drop R3 |
| T7 `test_expansion_cap` | 0 hits; 1; of 201 sorted, the 200th is returned, the 201st not | cap at 199 |
| T8 `test_file_address_forms` | S4's forms; `%68oldout` decodes; another host, a bad escape raise | skip decoding |
| T9 `test_search_root` | E for 8 pattern shapes | join the last component |
| T10 `test_read_rows` | W1, W3, W5, W12, X1, X2 | `denied` returns `()` |
| T11 `test_allow_lifts_its_container_only` | evidence, guidance, brief readable; the holdout-evaluator's `brief.md`, a symlink to `/etc/hosts`, is denied | lift on any allowed class |
| T12 `test_search_verdicts` | D5, D6: main at the root, `.factory`, `.factory/specs`, `.factory/holdout`; patterns `.factory/stories/**`, `{.FACTORY,x}/**`; scenario-reviewer at the root, at `docs/`; the exclude line present, absent | drop the exclude test |
| T13 `test_main_wall_switch` | W10; `true`, absent, an invalid file keep the block | read the table's row instead of `ctx.row` |
| T14 `test_stray_state_read` | X7 for `Read`, `Grep`, `Glob` | skip check 5 for `Grep` |
| T15 `test_bash_tokens` | X3 in each form; `ls .factory/holdout`; all pass for the product-owner | drop R1; drop B2 |
| T16 `test_bash_mentions` | B2: `.factory/holdout-old`, `x.factory/holdout` pass; code-reviewer: `.factory/local/evidence/r` passes | drop the nested clause |
| T17 `test_vsdd_reveals` | W4 to W6, X4, by hand from `WT`: a kind allowed, denied, unknown, unread; the flag off, on, as `--include-w` and `--inc`, for `refs`, `coverage`, `review show`; with `gate-guard`'s row, main's `vsdd --help` and `-h` pass | look up `list` without its kind; match the flag exactly |
| T18 `test_dispatch` | W7, X8, as `Agent` and as `Task`; `*`, absent, `[]`, member, non-member, missing type | absent as `*` |
| T19 `test_browser` | W11, X9; a new tab; an upload list; an unreadable address | read only a key `url` |
| T20 `test_remedies_work` | as the refused caller: the narrowed search, the printed path, the added exclude line, main's `vsdd review show`, the spike-runner dispatch; the adversary's `runs` block has F2 | print the stray path; F1 for every row |
| T21 `test_spike_row_refused` | a project path blocked; `tmp`, the plugin pass | remove `_spike_block` |
| T22 `test_corpus_passes` | W8: no `read-walls` block for any entry and caller of 1.4 | deny every word that exists |
| T23 `test_quote_examples` | D10's count: nothing shared; 7 in a row pass; 8, 9 block; 8 with one changed pass; case, punctuation ignored; empty text; no directory; the non-ASCII file | `>` for `>=` |
| T24 `test_stop_refuses_a_quote` | X10 twice, `stop_hook_active` true the second time; W9; no scenario word in the block; exit 2 through `launch.sh hook notify`; no `agent.stop` is logged and the agent's product runs on | pass when `stop_hook_active` |
| T25 `test_stop_cannot_measure` | no message key: a transcript that quotes is `quotes_scenario`, a paraphrase passes; neither source, no assistant text, a non-string, an unreadable holdout file: `final_message_unreadable` | `None` on `OSError`; skip the transcript |
| T26 `test_stop_scope` | a quoting reply from a step, from a row denying `holdout`, with the wall off: no check | drop the transcript test |
| T27 `test_bad_rows_block` | 5.1's first two rows, `agent_type` `reveals` included | default `read_deny` to `[]` |
| T28 `test_invalid_config` | D12, both ways | skip the check |
| T29 `test_recursive_reader_walls` | holdout-evaluator at the root: `grep -rn x .`, `find . -name '*.rs'` are `ancestor_search`; `ls docs`, `grep x docs/a.md` pass; so does the implementer's `grep -rn x .` | judge every row |
| T30 `test_selftest_case` | `vsdd hooks selftest` reports `read-walls/class_denied` as `blocked` | another code |
| T31 `test_spellings_and_regions` | where the filesystem folds case, the implementer's `Read`, `Grep` and `cat` of `.FACTORY/holdout/...` block; the holdout-evaluator reads under `.reference/`, the adversary under `/tmp`; `classes_of` patched to raise `OSError`: `rule_error` | catch `OSError` |
| T32 `test_read_refreshes_lock` | `P3SEAM-24` part 3: `hooks.json`'s `PreToolUse` matcher names `Read` and `Grep`; on `TH/test_liveness.py`'s locked run, the implementer's `Read` in its story worktree, from another session, moves the entry's `seen`; the main session's does not | drop `Read` from the row |

`TH/cases/read-walls.toml` (`test_rule_tables.py` runs it): X1 and W3 with `launcher = true`, and a
case each for X3, X4, X5, X8.

## 8. Order of work, and what the builder returns

**Before the builder starts.** `session-rules`, `walls-write` and `gate-guard` are on the stack it is
cut from, above seam 1. For the orchestrating session:
1. *The user.* S7 is a block nothing else measures. Default: a quote is 8 consecutive words of a
   holdout file; a stop whose check crashes before it runs, or passes its deadline, is logged, not
   refused.
2. *Probe P8-4* (`P3COV-09`). Round 7 saw `last_assistant_message` at `SubagentStop`, once. Is it
   there over 20 stops, a reply that ends after a tool call included? D10 stands either way.

**Steps.** 1. `RD`, T4 to T9. 2. `ST`, T23. 3. `RW` and the row; `tools/build.py`; T10 to T21, T27 to
T31, the case table. 4. The stop branch, T24 to T26. 5. `WT`, T1 to T3, T22. 6. `rules/read-walls.md`.
While working: the unit's test files, `tests/hooks/test_rule_tables.py`,
`test_ordinary_commands.py` and `tests/unit/test_policy.py`; once, before reporting, every command
of `ORCHESTRATION.md` 3.

**Return**: the template's seven items; in (7), first any existing test of another owner that this
row breaks.
