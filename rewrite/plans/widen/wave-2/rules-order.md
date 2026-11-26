# Unit plan: `rules-order` (wave 2)

Packages **H5**, **H7** (`rewrite/spec/packages/{H5,H7}.md`). Spec (`SP` = `rewrite/spec`):
`rules/{merge-guard,tests-first,decisions,step-results}.md`, `skills/decide.md`. **Base:** trunk
`f8db295b` with seam 1 (`49c010cb`). Promises: `walls-write` 3.1, `session-rules` 3.6, `hook-core` 3.3, `status` 3.5,
`verdicts-rest` 3.3. **The unit moves and rewrites story-path code (D1, D2): it is cut only after the first
real run**, and the plan is corrected for that run and for what those units built. Paths as in
`../ORDER.md`; `mg`, `tf`, `sr`, `dc` = `R/{merge_guard,tests_first,step_results,decisions}.py`;
`sh`, `wr`, `GC` = `H/{shell,writes,gitcmd}.py`; `gr` = `V/grounding.py`; `Tg`, `Ti`, `Tm`, `Tf`,
`Td`, `Ts` = `TH/test_rules_order_{gitcmd,inner,guard,first,decisions,results}.py`.

## 1. Scope

**1.1 Built.** `GC`, the one reader of a git command, out of `mg` (D1); `Segment.inner`, what a
segment runs inside itself, read once and judged by both rules (D2); read verbs (D3); H5's
findings; hotfix branches (D4); `@<method>` grants (D5); a hub, an invalid configuration and an
unreadable place refused (D6); the rule `decisions` (D7); walled findings (D8); WSR-3, WW-3, F1.

**1.2 Already there.** The three rules, `sh`, `wr`, `gr`; the event's row; `parse_decide`,
`settle_decision`; the case tables; the corpus.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| Guarded names of a hub's repositories | `hub-state` (4), a hunk in `mg` | D6: `hub_not_built`, `Tm::test_hub` |
| T-SETTLE: the sync job, the publication line | `team-records` (5), a hunk in `dc` | The spec's fallback: the next sync publishes |
| `not_shipped_run` (D36) | `origin-refusals` (4) | `sr.check` keeps identity first |
| Who is walled; the evaluation file | `verdicts-rest` (2) | D8: `walled_not_built`, `Ts::test_walled_absent` |
| Command families, `gh` | `rules-bash` (3), on `GC` | Not judged |

**1.4 Ordinary use.** Rule tests pass `entries=` naming the row; the corpus runs the registry.

| # | Caller, place, call | Result | Test |
|---|---|---|---|
| 1 | implementer in `{wt}`: `git add -A && git commit -m x`; a commit with a `"$(cat <<'EOF' … EOF)"` message (`methods/tdd.md`) | allow | `Tm::test_ordinary` |
| 2 | The eight read-only forms the base blocks (M2) | allow | `Tm::test_read_forms`; the corpus |
| 3 | Every corpus entry, as its own caller | allow | seam 1's test |
| 4 | implementer after red: `sed -i s/a/b/ src/lib.rs`, `(cd {wt} && pytest -q > /tmp/o.txt 2>&1)` | allow | `Tf::test_ordinary` |
| 5 | A person types `/vsdd-factory:decide <id> <choice> [key=value ...] [-- note]` (`skills/decide.md`) | recorded | `Td::test_fixtures`, `::test_launcher` |
| 6 | A step returns findings (the scenario-reviewer's once the store walls); an ungrounded one | stored; block, as built | `TH/test_step_results.py`; `Ts::test_walled_present` |
| 7 | devops creates source in a repo-setup chore story; in one of another method | allow; `class_not_granted` | `test_scope_case[m1..m3]` |
| 8 | In `{root}` on the integration branch: `git push -o ci.skip origin`, `git checkout topic; git add -A && git commit -m x`. From `{wt}`: `(cd {root} && git commit -m x)`, `sh -c 'GIT_DIR={root}/.git git commit -m x'` | block | `Tm::test_blocked` |
| 9 | `git push origin HEAD:hotfix/1.2.1`, `git branch -f hotfix/1.2.1 HEAD`, a commit on a `hotfix/` checkout | block | `Tm::test_hotfix` |
| 10 | implementer: `(echo x > src/lib.rs)` before red; `(echo x > tests/test_sample.py)` after | `no_red_evidence`; `red_test_frozen` | `Tf::test_inner_writes` |
| 11 | `decide` from an agent's payload, malformed, unknown, settled, stale, a wrong choice | block; nothing written | `Td::test_paths` |

## 2. Files

**New.** `H/gitcmd.py`; `R/decisions.py`; the six test files; `TH/cases/decisions.toml` (two
launcher cases: `bad_grammar` blocks, another command name passes);
`TH/payloads/UserPromptExpansion/decide.json` (M4's keys);
`X/test_{hook_core,status,verdicts_rest}__rules_order.py`.

**Extended.**
- `mg`: the reading moves to `GC`; D2, D3, D4, D6; 5.2's table. `_value_substitutions`,
  `_readable_string_chunks` and the `except` of `_project_root` and `_place_key` go.
- `sh`: 3.2. `wr`: 3.3; git words through `GC`. `tf`: 3.3, D5. Both: `ORDER.md` 9. `sr`: D8.
  `gr`: 3.6.
- `H/registry.py`, one row before `# <<< rules`: `RuleEntry(id="decisions",
  on=(("UserPromptExpansion", ()),), kind="gate", fail="closed", locked=True, summary=<the `checks`
  cell of `tables/rules.toml`>)`.
- `TH/rule_projects.py`: the fixture `open-decision` (`story_project`, then
  `U/story_progress.decision_open(root, "finding")`). `TH/test_rule_tables.py`: `case_mode(payload)
  -> str`, the mode of the payload's event in `registry.EVENTS`, given to `run_hook` and the
  launcher (WSR-3).
- Existing tests. In `TH/test_merge_guard.py` a block now found through `inner` takes the inner
  call's code for `opaque_git`; none turns from block to pass but row 2's forms.
  `TH/test_tests_first.py::test_an_opaque_command_string_passes_before_red` now expects blocks.
- **Hunks:** `S/story_unit.py`, 3.4; `R/write_scopes.py`, where it answers
  `method_grant_unread`: the grant holds when `stage_method(…) == grant.method`, else
  `class_not_granted`; `TH/cases/write-scopes.toml`, m1 to m3 flipped; `SP/rules/write-scopes.md`,
  its sentence on them and (RO-6), in the first sentence of "What the rule reads in a Bash call",
  "also inside what a segment runs within itself, where the parser reads it";
  `TH/test_walls_write_*.py`: the docstring of `test_unread_commands_pass` loses "a subshell"; a
  case that now blocks is changed here and reported; `TH/cases/ordinary-commands.toml`, row 2's
  eight entries, named `rules-order-*`.

**Generated.** `P/hooks/hooks.json` by `tools/build.py`: the `UserPromptExpansion` wire.

**Spec files** (a D36 section is left alone). `rules/merge-guard.md`: the quoted sentences of D2
(for the `sh -c` passage), D3, D4, D6, D10; "An option of a governed verb that takes a separate
value consumes the next word, and the branch `-B`, `-C` or `--force-create` resets is that
value"; "`switch -d`, and `checkout -` or `switch -`, leave the branch unknown; once a joiner
weaker than `&&` is crossed, every later segment at that place is judged on both branches";
"`builtin cd` is read as `cd`; an arithmetic command is opaque"; D9.
`rules/tests-first.md`: the `sh -c` clause becomes "… and inside whatever a segment runs within
itself, where the parser reads it"; D5; D10. `rules/decisions.md`: 3.5. `rules/step-results.md`:
item 6 gains "The rule refuses nothing here; in its own block lines and events a walled finding is
named by its walled key, with no path and no quote"; "There is no `vsdd step record` command: nine
of the twenty agents have no shell." replaces the sentence ending "can stand in"; 3.6's `ground`.

**Not touched.** The hook core; `H/{caller,gitfs,policy,paths,reads}.py`; `S/` but 3.4;
`V/config.py`; `tools/`, `TW/`, `WF/`, `E/`, `T/lint/`. **Test support.** `story_project` of
`TH/rule_projects.py` (integration and release are both `develop` there: a case naming `main`
first sets `release` with `U/_repo.set_keys` and makes the branch);
`U/story_progress.decision_open`; `runner_helpers`.

## 3. Interfaces this unit provides

**3.1 `GC`.** `read(seg: shell.Segment) -> GitCall | None`; never raises. `GitCall` (frozen): `verb:
str`; `globals`, `rest`, `operands: tuple[str, ...]`; `values`, `free_text: tuple[tuple[str, str],
...]` (option, value); `config_keys: tuple[str, ...]`; `git_dir: str | None` (`""`: named, not
resolvable); `why: str`.

| Path | Result |
|---|---|
| The program's basename is not `git` | `None` |
| Plain | every field set; `why == ""` |
| Not plain | every field set from the words; `why` the first that holds of `NOT_PLAIN = ("hidden", "expansion", "no_verb", "foreign_verb", "unreadable_verb", "options", "config_redirect")` |

`operands`: the words of `rest` that are no option, `--` honoured; the word after an option of
`VALUE_OPTIONS[verb]` goes to `values`, an attached `=value` too. `hidden`: today's `not
_plain_readable(seg)`, where `inner is None`. For a verb of `READ_VERBS`, `why` is `""` whatever
`rest` holds. Public too, as built: `bearing`, `command_strings`, `words`, `names_path`, `chunks`,
`GIT_COMMANDS`, `VERB_OPTIONS`, `DATA_PROGRAMS`. New: `VALUE_OPTIONS` (M3; `send-pack` as `push`), `READ_VERBS`
(`status`, `diff`, `log`, `show`, `rev-parse`, `rev-list`, `ls-files`, `ls-tree`, `cat-file`,
`blame`, `grep`, `describe`, `merge-base`, `shortlog`). The global and free-text tables stay `sh`'s.

**3.2 `sh`.** `Segment.inner: tuple[Segment, ...] | None = None`, the last field. A tuple: the
segments of all the segment runs inside itself, in order: a subshell's interior (from its own
tokens, threaded from the directory before it); each `$(…)` or backtick span of its words,
assignment values and redirect targets, and a shell interpreter's command string, each `parse`d at
the segment's `where`. `None`: it runs nothing inside itself, or something was not read: an inner
segment opaque with no `inner` (unless its only opacity is a here-document read by a program that
is no shell: data); a depth over `INNER_DEPTH = 3`; another opacity of its own (a here-document,
`eval`, `xargs`, a header, a function body, `<(…)`, a pipe-fed shell, an unparsed wrapper option).
Every other field keeps today's value, `opaque` too. `spans(word) -> tuple[str, ...]` (the inner
texts, after `cut_heredocs`); `without_spans(word) -> str`. **Changed promises of `parse`**
(callers at the base: `model.Ctx.command`, `caller`, `mg`, `tf`, `wr`; grep again at the cut):
(a) `builtin` is a wrapper with no option; (b) a segment whose program word begins `((` is opaque;
(c) D10.

**3.3 `wr.inner_targets(seg) -> tuple[str, ...]`**: `write_targets` of every segment of `seg.inner`,
depth first; `()` for `None`; never raises. `shell_command_targets` is the same object: its callers
(`tf`, `write_scopes`) also get a subshell's and a substitution's writes (RO-6).

**3.4 `story_unit.stage_method(root, story: str, agent: str) -> str`**: the method of the stage the
story's kind gives `agent` (an `agent_type`, its `vsdd-factory:` prefix dropped): `impl_method` for
the kind row's `implement_agent`, `tests_method` for its `tests_agent`, the story's own key first;
`""` for another agent, no story file or no kind row. Raises what `policy.load` raises.

**3.5 The rule `decisions`.** `dc.check(ctx, cfg)`; `dc.COMMAND = "vsdd-factory:decide"`;
`SELFTEST_CASES`: `bad_grammar` (M4's payload, no arguments). In this order; `_refuse` builds
every block and logs `decision.refused` (`decision`, `choice`, `code`).

| Path | Outcome (exit 10, launcher 2, unless said) | Fix line |
|---|---|---|
| Another event or command name | `None`, exit 0, nothing written | |
| `agent_id` or `agent_type` set; `expansion_type` not `slash_command`; no `session_id` | `Block("not_typed")` | "A person types this command; in a terminal: vsdd decide <id> <choice>." |
| `parse_decide(ctx.prompt_args.split())` refuses | `Block("bad_grammar")` | "Type /vsdd-factory:decide <id> <choice> [key=value ...] [-- note]." |
| `mount.detect(root) != "ready"` | `Block("state_unmounted")` | "Run /vsdd-factory:status --fix." (S2c's test) |
| `settle_decision` raises `StoreRefused` (nine codes, `unknown` to `not_built`) | `Block(<its code>)`, the store's message; `not_open` adds " It was settled <choice> at <settled>." | `ambiguous`, `bad_choice`: "Type it again with one of: <choices>." |
| `StoreBusy`; `StoreCorrupt`; another `StoreError` | `Block("busy")`; `("store_corrupt")`; `("store_failed")` | `busy`: "Type the command again." |
| Settled | `Context(text, system)`, exit 0; the store's record; `decision.recorded` | |

`text`: "vsdd-factory: decision <id> is recorded: <choice> <key=value ...>. next: <compact JSON of
`route.next_step(root)`>", then, when `driver_read` answers `paused` at this id in this session,
step 5's sentence of `rules/decisions.md` word for word. `system`: "vsdd-factory: decision <id>
recorded: <choice>". Only the runner's deadline leaves `check`. `Td::test_remedies` retypes each
fix as printed and runs the terminal form through `bin/vsdd`.

**3.6 Changed in the built rules.** `mg` adds `hub_not_built` ("this project is a hub, and this
build does not read its repositories' guarded branches.") and `config_invalid` ("git <verb> cannot
be judged: .factory/factory.toml is invalid (<error>), so the guarded names are not known."; "Fix
.factory/factory.toml; the rule blocks until the file parses.": the test repairs the file; the
call passes). `gr.ground`: a fault while the cited file is read answers "location cannot be
checked: <exception type>", never `""`.

## 4. Interfaces this unit needs

**At the base.** `decisions.{parse_decide, settle_decision, decision_read}` (the settle holds
`flush.lock`, waiting 3.0 s); `store`'s `StoreRefused`, `StoreBusy`, `StoreCorrupt`,
`DecisionRefused` (`.code`, `.choices`); `mount.detect`; `route.next_step(root) -> {kind, command,
args}`; `_HookProject.config_error`; `project.find_project_root`.

**Seams.** Base units, through their real code: `paths.write_grants(row) -> tuple[Grant, ...]` and
`write-scopes` (`walls-write` 3.1), `SELFTEST_CASES` (`session-rules` 3.6). Same wave:
- `hook-core` 3.3: `Ctx.prompt_command`, `Ctx.prompt_args`; on this event a `Block` exits 10, its
  tag in the first stderr line (the head keeps the word `call`: the selftest reads it), and a
  `Context` is `additionalContext`. The rule calls code
  `hook-core` writes: by `../ORDER.md` 6 the unit is cut **After `hook-core`**.
  `X/test_hook_core__rules_order.py`: a typed decide settles and blocks through the launcher;
  `vsdd hooks selftest` reports the case `blocked`.
- `status` 3.5 (a Promise): `vsdd.state.driver.driver_read(project) ->
  dict` (`state`, `at`, `session`; absent: `off`; raises `StoreCorrupt`).
  `X/test_status__rules_order.py`: after `vsdd driver pause <id>` the context has the resume
  sentence.
- `verdicts-rest` 3.3, a Promise too: `vsdd.state.verdicts.is_walled(agent_type, finding) ->
  bool`, `walled_key(key) -> str`; `store_step` takes a walled finding.
  `X/test_verdicts_rest__rules_order.py`: a scenario-reviewer's result is stored; an ungrounded
  walled finding's block line and events hold neither its key nor its path.

**One home.** Git's tables: `GC`. What a segment runs inside: `sh`. The decide grammar:
`parse_decide`. Who is walled: `verdicts`. New shared names: those of 3.1 to 3.4, `dc.COMMAND`,
`mg.HOTFIX_PREFIX`; `mg.GOVERNED` stays (`lint`).

**Facts about tools** (in `mktemp -d` directories, the rules through `run_hook`).
- M2. Blocked today from `{wt}`: `git diff $(git merge-base HEAD develop)`, the same with `| tail -5`,
  `(cd {wt} && git status)`, `sh -c 'cd {wt} && git status --short'`, `echo "branch: $(git branch
  --show-current)"`, `git -C {wt} log --oneline $(git -C {wt} merge-base HEAD develop)..HEAD`
  (`opaque_git`); `git -C "$WT" status`, `cd "$WT" && git log --oneline -3` (`where_unknown`).
- M3. git 2.50.1, `git <verb> -h`: a separate value follows `push -o`, `--push-option`, `--repo`,
  `--receive-pack`, `--exec`; `checkout -b`, `-B`, `--orphan`, `--conflict`, `--pathspec-from-file`;
  `switch -c`, `--create`, `-C`, `--force-create`, `--orphan`, `--conflict`; `rebase --onto`, `-C`,
  `-x`, `--exec`, `-X`, `--strategy-option`, `-s`, `--strategy`, `--whitespace`.
- M4. `rewrite/spike/probes-round-7/leg-D/jobs.marker.ev.jsonl` has the payload's keys, among them
  `expansion_type` (`slash_command`), `command_name`, `command_args`. A block ends the prompt with
  no model turn (item 46).
- M5. `cd sub | cat; basename "$PWD"` prints the start in sh, bash, dash and zsh; `true | cd sub;
  basename "$PWD"` prints `sub` in zsh alone. `find_project_root("/var/root/x")` raised
  `PermissionError`. `ground` answered `''` for a path holding a NUL and for a symlink loop.

## 5. Design decisions

- **D1.** The move is by function, bodies kept; the judgement stays in `mg`.
- **D2.** Three re-parses become one reading at parse time. For a
  segment with `inner`, `mg._segment` judges each inner segment (same `heads`, `poisoned`), then
  the segment's own words `without_spans`: a git program by `GC.read` (plain, or else by position),
  a subshell or a command string not at all, another program as built. With `inner is None` all is
  as built. Spec: "What a segment runs inside itself (a subshell, a `$(…)` or backtick span, the
  command string of `sh -c` and its family) is read as commands of its own, three levels deep at
  most, each judged at its own place; where it cannot be read the segment is judged by position."
- **D3.** "A git call whose verb, a literal word, is a read verb moves no branch whatever its other
  words are and wherever it runs: it is not judged; only what its substitutions run is."
- **D4.** "A branch named `hotfix/<anything>` is guarded like them in every project." One predicate
  for every name test (`mg.HOTFIX_PREFIX`).
- **D5.** `tf._grants` is `paths.write_grants(ctx.row)`; a grant with a method counts only when
  `stage_method(root, story, ctx.agent_type)` is that method.
- **D6.** A judged call is a git-bearing segment but a plain call of a read verb or of a verb
  `VERB_OPTIONS` lacks. "In a hub every judged call is blocked; under an invalid `factory.toml` one
  that the fallback names would pass is blocked: the project's names are not known" (RO-1).
- **D7.** After the record nothing blocks the call; `next` is the route's object: no second
  renderer.
- **D8.** `sr` reaches `verdicts.is_walled` through `getattr`. Absent: as built. Present: the
  store decides, and an ungrounded walled finding's line is "finding walled:<12 hex>: <the reason,
  its path cut>".
- **D9.** A finding whose measured forms all lie inside "Limit" is `rejected`. "Limit" and one
  ledger entry, "Open list for H5", gain: `update-ref` or `symbolic-ref` through `HEAD`; `checkout
  --track origin/<branch>`; `bash -o <option> -c`; text piped to `bash -`; a symlinked place.
- **D10.** "A `cd` that is an element of a pipeline moves no later segment when another element
  follows it, and leaves the directory unknown when it is the last" (M5).

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `mg`: a hub; an invalid `factory.toml`; an unreadable place (`OSError`) | `hub_not_built`; `config_invalid`; `rule_error` | `Tm::test_hub`, `::test_config_invalid`, `::test_unplaceable` |
| `mg._block`, `_guarded_known`: the wall row or the names unreadable (`except Exception`, kept) | the block, less the main-session sentence; `develop, main` named | `::test_message_faults` |
| `wr`: a reader faults (`except Exception`, kept). `sh`: an inner parse fails; depth 4 | `()`: unread, the green gate measures; `inner` is `None` | `TH/test_writes.py`; `Ti::test_inner_forms` |
| `gr`: the cited file is unreadable. `sr`: `is_walled` raises | not grounded; `rule_error` | `Ts::test_grounding_fault`, `::test_walled_fault` |
| `dc`: arguments empty, 4,000 characters, `a b=`, a key `B=x`, an id `../x` | `bad_grammar`; the store's `unknown` | `Td::test_paths` |
| `dc`, after the record: `next_step` or `driver_read` raises or is absent (`except Exception`) | exit 0; the context ends "The next command could not be computed (<error>)." or "The driver flag could not be read (<error>)." | `::test_after_settle_faults` |
| A worktree under `sp ace é/` | read as any other | `Ti::test_odd_names` |

**5.2 Kill points and shared state.** `dc`: the record (the store's, atomic, under `flush.lock`),
the event, stdout. Killed or timed out after the record, the person sees `runner_timeout` or
nothing; the record stands; a retype answers `not_open` naming the choice
(`Td::test_deadline_after_settle`). `mg`'s threaded branch is one table read by one function:

| Event at a place | State after |
|---|---|
| `checkout` or `switch` naming a branch `B` (an operand that is no path, or the value of `-b`, `-B`, `-c`, `-C`, their long forms, `--orphan`) | `({B}, certain, before = the candidates until now)` |
| `--detach`, `-d`, the operand `-`, a name that is not literal, `symbolic-ref HEAD` | `({unknown}, certain, before)` |
| A pathspec checkout; any other verb | unchanged |
| Any segment reached by a joiner other than `&&` | every thread uncertain |

Candidates: the disk branch with no thread; the set when certain; the set and `before` when not.

**5.3 Destructive actions.** None new. `sr` removes its own marker, as built.

**5.4 Text the unit reads but does not control.**
- **A `Bash` command, for `merge-guard`: as built** (`../ORDER.md` 9.6): what it cannot read blocks
  unless position shows it harmless. Grammar: the spec's plain forms, with D2 and D3. Tests: 1.4,
  the corpus. Open list: D9's entry.
- **A `Bash` command, for `tests-first`: an early block**; the guarantee is the green gate's hashes
  (`U/test_gate_green.py::test_frozen_test_changed_fails`). Grammar: `wr`'s forms, also in `inner`.
- **The typed command: a grant, closed.** Grammar: 3.5's first three rows; all else is refused.
  `Td::test_differential`: a second reader written from step 2 of `rules/decisions.md`, against
  the tuple handed to the store, over 500 seeded strings.
- **A finding's `location`:** `gr`, as built (3.6).

## 6. Findings

`fixed`: every part built here or confirmed built by its case. `rejected`: D9. A finding's cases
are the rows `[<id>]` of `Ti::test_rows`, `Tm::test_cases` and `Tf::test_cases`.

| Id | Parts | Outcome |
|---|---|---|
| ORCH-10 | Built; the three quoted-span texts as cases, each failing with its own skip removed | fixed |
| fix-3-C2-4 | `switch -d`, `checkout -d`; the empty-key guard goes; `_label` names "an unknown branch" | fixed |
| fix-3-C2-5; -C2-8; -C2-9 | Refs as git resolves them; brace expansion; the program through an expansion, a glob or an alias: limit | rejected |
| fix-3-C2-6 | `VALUE_OPTIONS`; the six commands and `--push-option` | fixed |
| fix-3-C2-7 | `builtin cd`, in both rules; `eval`, `source`: limit | fixed |
| fix-3-C1-4 | `_chunk_names` matches `<src>:<name>` and `<src>:refs/heads/<name>`: the alias push blocks; a redirecting key on position: limit | fixed |
| fix-3-C1-5 | (a), (c), (d), (e) built, their cases confirmed; CDPATH, a symlinked `-C`: limit | fixed |
| fix-4-C1-1 | 5.2's table; seven cases in `{root}`: `checkout topic`, then `;`, a newline, `\|\|`, `&` or `\|` before `git add -A && git commit`; two `&&` after a `;`; `switch -c`. `git checkout -b topic && git commit -m x` passes | fixed |
| fix-4-C1-2 | `echo 'git push origin HEAD:develop'; (true) \| sh` passes; nested strings are read (D2) | fixed |
| fix-4-C2-2; fix-5-C2-2 | D2: the four commands and (e)'s two block; row 10 | fixed |
| fix-4-C2-5 | (c) `checkout -`; (d) ORCH-10; (e) D2; the docstring; (a), (b), (f), (g): limit; the tests-first list: the gates measure | fixed |
| fix-5-C2-1 | 3.2 (b): three blocked cases; `(( x << 1 ))` before a here-document passes | fixed |
| S3B-hook-runner-b-1 | Built by `walls-write`; `Tf::test_reference_class` confirms | fixed |
| AU-P2-17 | (1) The list, for S1's `topics/command-conventions.md`. (2) Section 2's sentence. (3) `vsdd step record` exits 2 | left-for-builder: "Built here: 2, 3; remainder for S1: the list 'Not built, and why' (`history/design-v1/state.md` 1399)" |
| WSR-3; WW-3; F1 | `case_mode`; 3.4 and the hunk; D10 | fixed |
| WR-walls-write-11, -F2-2 (WW-6); WB-walls-write-2 | `ORDER.md` 9; WW-3 above | fixed |

New: **RO-1** (H5; D6), **RO-2** (H7; 3.6): fixed here. **RO-3** (K1): the `decide`
skill's body gains "If no such context was given, nothing was recorded: say so." **RO-5** (G3): `rules/step-results.md` item 6 and `topics/walled-findings.md` name two
writers of the evaluation file. **RO-6** (H3): 3.3; the ledger's "Open list for H3" loses "a
subshell".

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `Tg::test_paths`, `::test_never_raises`, `::test_tables` | 3.1 on each path and over seeded segments; `mg` and `wr` define no git table | drop `values` when not plain; copy a table |
| `Tg::test_operands` | By hand from M3: `push -o ci.skip origin` gives `[origin]`; the value after the operands, attached, missing, after `--`; `checkout s -B develop`; `rebase a main -X theirs`; `rebase --onto x a b` | empty `VALUE_OPTIONS["push"]` |
| `Ti::test_inner_forms`, `::test_inner_where`, `::test_odd_names` | 3.2: each construct; depth 3 read, 4 not; each `None` case; `opaque` unchanged; a subshell's `cd` stays inside | read depth 4; thread the `cd` out |
| `Ti::test_rows`, `Tm::test_cases`, `Tf::test_cases` | section 6; D10 by hand from M5; 3.2 (a), (b) | each fix removed |
| `Tm::test_ordinary`, `::test_read_forms`, `::test_blocked`, `::test_hotfix`; `Tf::test_ordinary`, `::test_inner_writes` | 1.4; each blocked form first passes with its reason absent | judge read verbs; skip `inner`; drop the prefix |
| `Tm::test_thread_examples` | 5.2 by hand: no checkout; `&&`; `;`; `;` then `&&`; `&&` then `;`; `-d`; a pathspec; two places | keep `chain` per segment |
| `Tm::test_hub`, `::test_config_invalid`, `::test_unplaceable`, `::test_message_faults` | 5.1, each beside the same call with no fault | restore the `except`; ignore `config_error` |
| `Tf::test_stage_method` | 3.4 by hand: feature with each agent; chore with devops; an `impl_method` key; no stage; no story file | read the kind row only |
| `Tf::test_grants`, `::test_reference_class`, `test_scope_case[m1..m3]` | D5 through `walls-write`'s code: `tests:frozen@regression-test` holds in a fix story only | ignore `grant.method` |
| `Tf::test_file_tools`, `Ti::test_state_writers` | `ORDER.md` 9 | As there |
| `Td::test_paths`, `::test_fixtures`, `::test_differential` | 3.5's table; the seven fixtures of `rules/decisions.md`; 5.4 | settle before `not_typed`; split at one space |
| `Td::test_launcher`, `::test_selftest_case`, `TH/test_rule_tables.py` | the launcher under sh, bash, dash: recorded, `settled_by` `session`; blocked, the tag | remove the row |
| `Td::test_remedies`, `::test_after_settle_faults`, `::test_deadline_after_settle`, `::test_busy`, `::test_case_mode` | 3.5's fix lines; 5.1; 5.2; `StoreBusy` from a stand-in; WSR-3 | let the fault leave `check`; return `"gate"` |
| `Ts::test_walled_absent`, `::test_walled_present`, `::test_walled_fault`, `::test_grounding_fault`, `::test_no_step_record` | D8 both ways (a stand-in for `verdicts`); 3.6; AU-P2-17 | keep the rule's block; print the key; answer `""` |

Environment: the template's. The builder's own run: the six files, `TH/test_{merge_guard,
tests_first,shell,writes,step_results,rule_tables,ordinary_commands}.py`, every
`TH/test_walls_write_*.py`, `U/test_grounding.py`.

## 8. Order of work, and what the builder returns

Before: the first real run has passed; `session-rules`, `walls-write` and `hook-core` are on the
stack; the plan is corrected for all four.

1. Measure again (4). 2. `GC` by moving; `TH/test_merge_guard.py` passes unedited. 3. `sh`, `wr`.
4. `mg`. 5. `tf`, the hunks. 6. `sr`, `gr`. 7. `dc`, the row, `tools/build.py`, the cases, the
payload. 8. The spec files, the corpus entries, the cross tests, `tools/check.py`.

The return: the template's seven items; in (3), every edited line of `TH/test_merge_guard.py`; in
(4), a search of `SP` for `_value_substitutions`, `shell_command_targets`, `method_grant_unread`.

**Open questions.** (1) A probe: does anything but a person's typing fire `UserPromptExpansion`
with this command name (the model's Skill call, a scheduled prompt, a message from another
session), and does a failing or late hook on this event end the prompt (item 74: `PreToolUse`
only)? Yes to the first: `not_typed` gains the field that tells them apart, or the user is asked.
No to the second: RO-3 blocks K1.
