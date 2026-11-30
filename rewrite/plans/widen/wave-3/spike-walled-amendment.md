# Amendment to `spike-walled.md`: the kept worktree is read as `holdout`

Holds over the unit plan where the two differ. Abbreviations as there; `RW` = `R/read_walls.py`,
`MO` = `H/model.py`, `d` = the new `TH/test_spike_walled_differential.py`. "Home": a walled
worktree's parent directory. D: a caller whose row, wall-relaxed, denies `holdout`, the walled
spike's own runner apart. Measured on HEAD `5e395e39` and on a scratch copy of its plugin with the
change, "the prototype".

## 1. What changes and why

Goes: the bound's own reader, `SB` lines 85 to 446. After two rounds it passes forms that
`.factory/holdout` refuses (fact 1).
Comes: one class reading. For D a path at or below a walled spike's kept worktree is in the class
`holdout`; `PA._classify` computes it from a carrier on the hook's project, as it computes
`own-worktree`. `read-walls` judges it with the code it has; a search from above meets one sequence
of allowances, run for the state directory and then for each home. `SB` keeps one check: a write
by D. The reading lives in `PA`: both wall rules read one class, and `write-scopes` changes no
verdict (fact 3); `RW` would need forms of its own, a glob in `CT` would wall every kept worktree.
`SB` shrinks by 310 lines (983 to 673); `RW` grows by 111, `PA` by 55, `MO` by 57. No signature
another unit calls changes: a changed function is private, or gains a keyword with today's default.

## 2. Files

**Removed.** `SB`: `_WORD_EDGE`, `_walled_worktree`, `_walled_named`, `_home`, `_search_reason`,
`_SEARCH_FIX`, `_search_reaches`, `_glob_pieces`, `_ignored_readings`, `_directory_opens`,
`_open_parts_match`, `_worktrees_excluded`, `_spellings`, `_raw_command_names`, `_form_under`,
`_walled_unreadable`. `RW`: the public `BRACE_CAP`, `expand_braces`, `gitignore_match`,
`parts_match`, `wildmatch` (the module tail; `__all__` is `["check", "SELFTEST_CASES"]`).
`w::tilde_cd_is_a_limit`, `ancestor_passes`, `glob_differential_against_rg` with its tables,
`own_roots_exception`. `SP/rules/spike-bounds.md`: the bullet "The walled worktree"; in Faults the
clause on a linked worktree and the sentence on a hit through a search root.

**In the unit's lines.** `SB`: `_walled_write(ctx) -> Block | None`, first in `check`: for a tool
of `PA.FILE_TOOLS` or `Bash` and `ctx.row` denying `holdout`, the targets `write_scopes.check`
reads (`ctx.target_literal` with the typed field as `raw`; `writes.write_targets`,
`writes.shell_command_targets`). A form of `PA.forms_of` with `holdout` in its classes and a
region other than `state` blocks: `walled_worktree`, "{path} is in the kept worktree of walled
spike {id}; {row} is denied holdout.", the built fix; or, when `PA.walled_at` gives `""`,
`ledger_unreadable`, "the spike ledger cannot be read, so every kept worktree is walled; {path} is
in one.", "Return blocked and report the fault." `WT`: the unit's sentence reads "For a row that
denies holdout, the worktree a walled spike's ledger entry records is in holdout too (paths.py
computes it, read-walls judges it)." `CT`: the closing comment names the computed `holdout`.

**Hunks outside the unit's lines** (question 2).
- `MO`, hook core (`origin-verdict` holds `Ctx.__init__`, `write_marker`, `__all__`: not met).
  Added above `_HookProject`: `_wall_stands(project) -> bool`, the body of
  `Ctx.main_session_wall` after its project read, and `_relaxed_row(row, wall)`, the body of
  `Ctx._relaxed_main_wall`, `wall` a function called after the two row tests; those two bodies
  call them. Added beside `own_worktrees`: the cached property `walled_worktrees`. `()` when
  `_relaxed_row(policy.tables().row(self._agent_type), lambda: _wall_stands(self))` does not deny
  `holdout` or cannot be read; else `(root, id)` of each triple of `SK.walled_worktrees(self)`,
  but one whose agents hold `self._agent_id` when the row is the spike row; `None` on
  `StoreCorrupt`. Held by `TH/test_ctx.py`, `test_session_rules_core.py`.
- `PA` (`spike-bounds`' and `fix-spike-walls`' `_forms` and `_anchored` are not touched). Added, in
  `__all__`: `walled_roots(project, where=None)`, `(root, id)` pairs: the carrier when it is a
  tuple; `()` without one (state code); for `None`, each directory of `<root>/.claude/worktrees/`
  and each of `<root>/.worktrees/` that `vsdd.project.classify_worktree` names a spike, resolved,
  id `""`, but those under `own_roots(where, root, project)` or `linked_worktree_of(where, root)`.
  `walled_at(path, project, where=None) -> str | None`: the id of the root holding `path`. In
  `_classify` after the `own-worktree` branch: `if walled_at(abs_path, project, where) is not None:
  names.append("holdout")`. The docstring's "the four" gains it. Held by `TH/test_walls_write_*.py`.
- `RW` (question 1). Added: `_walled(ctx, row)`: `PA.walled_roots(ctx.project, ctx.cwd)` when
  `_deny_list(ctx, row)` holds `holdout`, else `()`. `_walled_name(id)`: "walled spike {id}"; for
  `""`, "a spike, while the spike ledger cannot be read". `_walled_prefix(walled_root, root)`: the
  root-relative path in lower case, absolute outside the root. `_walled_pairings(ctx, row)`:
  `("holdout", prefix, ())` each. `_walled_spike(ctx, row, shown) -> str | None`: the id, by
  `PA.walled_at` over the forms of a path, else by the prefix in a command's text.
  `_hidden_rel(root, hidden)`: `hidden.relative_to(root)`, unresolved; `""` outside.
  `_walled_homes(ctx, row, forms, stems, root)`: for each home with a worktree of `_walled` below
  a form or a stem, `(home, name, table, shown)`: "the worktree home of {_walled_name}"; the table
  `{"holdout": {"globs": ["<rel>/**", ...]}}` of its worktrees, `None` outside the root; the form
  above it. `_from_above(ctx, row, forms, rest, tool, root, hidden, name, table, shown, spelled)`:
  the statements of `_search_judged` from "E above a denied class" to its end, moved, with
  `hidden` for `root / ".factory"`, `name` for "the state directory", `table` for `classes`
  (`None`: every `Glob` reaches), `shown` for `above`, `_hidden_rel` for `".factory"` (`""`: no
  pattern test, the stock fix).
  Changed, each held unchanged for the state directory by the named test of
  `TH/test_walls_read_rule.py`. `_search_judged` from `if above is None`: `_from_above` for
  `(root / ".factory", "the state directory", classes, above)` when `above` is set, then for each
  of `_walled_homes`, one dict `spelled` for all (`test_search_verdicts`, `test_remedies_work`).
  Keyword `hidden=None` on `_grep_glob_form`, `_state_readings` (five statements naming
  `root / ".factory"` or `(".factory",)`), `_state_relative`, `_exclude_ok` (the four spellings of
  `_hidden_rel`); keyword `spelled=None` on the first two and `_byname_readings`, which reads
  `_on_disk_spelling(real)` once a dict (`test_grep_glob_differential_against_rg`).
  `_class_block`, for `holdout` with an id: "{shown} is in the kept worktree of {_walled_name},
  read as the holdout class; the {row} caller may not read it." (`test_read_rows`). `_bash`:
  `mentions` gains `_walled_pairings` (`test_bash_mentions`).
- `SP/rules/read-walls.md` (H3) and `SP/topics/rule-model.md` (hook core; no unit of this wave
  holds it): section 5. Without its line in `paths.txt`, a sentence is returned as a finding
  that carries the text.

## 3. Behaviour

| # | Call | Caller | Verdict | From |
|---|---|---|---|---|
| 1 | A form at or below the worktree in any reader of read-walls; its own path written in a `Bash` segment | D | `read-walls/class_denied` | `_path_block` by `PA._classify`; `_mentions` |
| 2 | From above: a form of E at or under the home; a pattern naming it; a `Glob` whose rest reaches a worktree; a `Grep` `glob` that opens the home | D | `read-walls/ancestor_search`: the home and the id, never the worktree's name | `_from_above` |
| 3 | Another `Grep` or `Glob` from above; a recursive `Bash` root, for a joined row denying a product class | D | passes when `_exclude_ok(root, home)`; else `ancestor_search`, "Add the line {rel}/ to .git/info/exclude, or narrow the path." A home outside the root: refused, the stock fix | `_from_above` |
| 4 | A file tool's target, a `Bash` write target | main; the implementer's `Bash` | `spike-bounds/walled_worktree` | `_walled_write` |
| | | the implementer's file tools | `write-scopes/story_only` | write-scopes, earlier |
| | | another spike's runner | `write-scopes/class_not_granted` | write-scopes |
| | A `Bash` write whose words or `cwd` lie in the worktree | D | `read-walls/class_denied` | row 1 |
| 5 | `WAL` unreadable | D, no spike row | rows 1 to 4 over `walled_roots`' set, no id, `SB`'s code `ledger_unreadable` | carrier `None` |
| | | a spike runner | every call read-walls judges: `read-walls/rule_error` (`StoreCorrupt` of `admissions.read_deny` in `_deny_list`), as built, not changed | the join |
| 6 | Any | reads holdout; main with the wall off | as with the entry at `PUB`; no `holdout` in `classes_of` | carrier `()` |
| 7 | At its worktree; at `.factory/holdout` | the own runner | as with the entry at `PUB`; as any spike runner | carrier; joined row |

What section 5 names as the limit passes.

## 4. Tests

`d`'s forms are `(tool, input, cwd)` built for a place (`.factory/holdout`, the worktree) and its
hidden directory (`.factory`, the home): a hand table of 60 or more, each with its exit for D
(every tool read-walls judges; each kind of word, redirect, `cd`, search root and glob; at, below
and above; 10 by rows 1 and 2, 0 for the limit, a search that cannot reach, the write and
`ORCH-34`'s word: today 50 and 15); every entry of `corpus()` run in the place, `{root}` and `{wt}` the place; each
case of `TH/cases/read-walls.toml` naming `{root}/.factory/holdout`, or `{root}/.factory` alone
(3 of 10; another class's path has no twin). No total is asserted. Real hook, the read-walls row
alone, exit and code compared: `echo x > <place>/n.md` is write-scopes' at holdout and `SB`'s at
the worktree, and `w::writes` holds it.

| Test | Proves | Break |
|---|---|---|
| `d::places` | Implementer, main, another spike's runner: each form answers at the worktree as at `.factory/holdout`; a hand form's exit is its row's | The `_classify` branch; `_walled_pairings`; the homes left out of `_search_judged` |
| `d::twin`, `c::walled_present` | Scenario-reviewer, own runner: as with the entry at `PUB`; the own runner at holdout as the other runner. Across places a holdout reader differs (fact 2). Each corpus entry at the root likewise | The carrier keeps the own runner's root; the prefix cut to `.claude` |
| `w::blocked_tools`, `path_table` | Rows 1 and 4 by tag; the id and the row in the reason, no `m`; launcher exit 2; the `PUB` twin passes | `_walled_write` gone; `_class_block`'s branch |
| `w::writes` | `write-scopes` alone, every row and main with the wall off, `Edit`, `Write`, `echo >`, `cp`: walled equals `PUB`. Whole registry: row 4 | The carrier's row test |
| `w::above`, `rg_sound` | No line: a root `Grep` is `ancestor_search`; its fix applied, it passes, main too; a named spike by `.worktrees/`; `grep -rn x .` passes both ways; a home outside the root is refused. Where `rg`, spawned both ways, prints a line of the worktree, the `Grep` is refused | `_exclude_ok` ignores `hidden`; `hidden` not handed to `_state_readings` |
| `w::unmeasured` | Row 5: the implementer's reads in kept, sibling and named-spike worktrees `class_denied`, its `Edit` `ledger_unreadable`; `src`, a story worktree and the worktree holding its `cwd` pass; a runner's `Read` of `src` is `rule_error` | `()` on `StoreCorrupt`; the `linked_worktree_of` exemption |
| `w::seated` | Another spike's runner seated in the worktree is refused, `class_denied` | The carrier's test by `own_roots` |
| `w::cost` | By count: `SK.walled_worktrees` once a call for the implementer, never for the product-owner; `RW._on_disk_spelling` once for a root `Grep` with a glob; no entry parsed with no `WAL` | The cache; `spelled` |
| `p::carrier` | A walled entry standing: for every row but the spike row, the wall on and off, the carrier is `()` exactly where `ctx.row` does not deny `holdout`. State code's `classes_of` has no `holdout` | The raw row; `_classify` reads the ledger |
| `w::limit_branch` | After a commit on the worktree's branch, the implementer's `git show <branch>:secret.md` passes: the limit, pinned | The branch among the mention pairs |

`w::passes`, `other_runner`, `attached`, `inputs`, `search_through_symlink` stay. `block_tag` and
`passes` fire `s`'s `ROWS`; the default tag is `read-walls/class_denied`; of `walled_calls` the
`Edit` is `spike-bounds/walled_worktree` (fact 5).
The return adds the cost table: `sup.fire`, those two rows, 3 calls to warm, the median of 25 by
`time.process_time`, for the implementer and the product-owner with 0, 1 and 11 walled entries,
from the root: `Read` of `src/lib.rs`; `cat src/lib.rs README.md src/lib.rs`; `Grep {pattern x}`,
and with `glob *.rs`; `Glob {pattern *.md}`; `RW._on_disk_spelling` patched to return its
argument, since its scan of a crowded temporary directory hides the rest. Bound: with one entry
each call adds under 2 ms to its median with none. Eleven are reported, not bounded.

## 5. The limit

`SP/rules/spike-bounds.md`, Containment: "**The walled worktree.** For a caller whose row denies
`holdout`, the worktree a walled spike's entry records is in the class `holdout`: [[rule:read-walls]]
answers a path at, below or above it as it answers `.factory/holdout`, and names the spike by its
id. What that page states as its limit for `Bash` holds here too. The spike's own runner keeps the
worktree. A write there by such a caller is `walled_worktree`. While the ledger's walled place
cannot be read, every directory of `.claude/worktrees/` and every spike worktree of `.worktrees/`
is read so, but the caller's own. A story or integration worktree is never walled." "Runs on": "a
file-writing tool or `Bash` by a caller whose row denies `holdout`". Faults: `walled_worktree`
carries section 2's reason and the built fix; `ledger_unreadable`'s clause on a linked worktree
becomes "for a write into a kept worktree while the walled place cannot be read", section 2's
reason.
`SP/rules/read-walls.md`, Mechanics: "A path in the kept worktree of a walled spike is in `holdout`
for a caller whose row denies it ([[rule:spike-bounds]]). For a search from above, the worktree's
parent directory stands where the state directory stands, with its own line of
`.git/info/exclude`; in the limit for `Bash`, the spike's branch stands where the state branch
does." `SP/topics/rule-model.md`, "Path classes", after "`tmp` and `outside`.": "A path in the
kept worktree of a walled spike is also in `holdout` when the call's caller is denied it
([[rule:spike-bounds]])."

## 6. Findings

- WR-1: (a) handed on, `ORCH-34`, `fix-spike-walls`; `d::places` holds the places alike. (b) Moot;
  `w::unmeasured`. (c) Handed on to `fix-spike-walls`, a new entry: fact 5.
- WR-5: closed. Part 3 of `P3REQ-09` reads "built as the class `holdout` (`d::places`); open:
  `ORCH-34`, the tilde `cd`".
- WR-9, C2-1: closed. `root / WALLED_REL` at `c` line 40 and in `w::cost`; the three imports move.
- WR-12: moot. A variable holding the worktree's path and both `Glob` forms are refused; a
  variable holding the home (the listed form) and the recursive readers pass inside read-walls'
  limit; the tilde `cd` and the `..` word are handed on; the brace glob stays refused.
- C1-2: closed, `w::above`. C2-2: (1) moot. (2) For main and the implementer no `Bash` verdict
  depends on the line. For a spike runner whose entry denies a product class, row 3 judges
  `grep -r x .claude` by it (fact 5): D13's own reading, H3's, question 4. C2-3: moot.
- WB-1, WB-5: untouched. WB-2 (SW-3) and WB-3 take section 5; S3 stays. WB-4 stays.

## 7. Facts measured

Probes `test_probe_<name>.py` in `<scratchpad>/amend-sw.cgAmj0` (`diff`) and
`<scratchpad>/amend-sw2.iKExZB` (the others; the prototype is its `proto/`), run from
`U/spike-walled/next` by the task's command, with `PYTHONPATH` and `-o pythonpath=` at
`proto/py` for the prototype.
1. `diff`, as built, 65 forms, five callers: 197 of 325 pairs differ; for D, 17 pass at the worktree
   where holdout refuses.
2. `accept`, 244 forms (the third table case is a hand form): D 732 pairs, 642 refused, 0 unequal;
   twin 488, 0 unequal. Across places the reviewer differs on 25, none about `holdout`.
   `corpus_root`: 391 calls, walled equals `PUB`.
3. `write`, 25 callers, 6 writes: the prototype equals as built on all 150.
4. `rg`, 266 calls, five exclude files: none passes where `rg` prints the worktree; 73
   over-refusals, read-walls' own readings.
5. `review`, `misc`, `outside`, `kept`: section 3's rows; the 26 calls of `walled_calls` by the
   implementer and main carry section 4's tags. `git show`, `log -p`, `diff`, `grep` and
   `archive` of the kept branch exit 0 while `sh` prints, as built too. The product-denying
   runner's `grep -r x .claude` is refused without the line and passes with it.
   `cd ~/proj/.factory && cat holdout/HS-001.md` and its twin at the worktree exit 0 while `sh`
   prints.
6. `cost3`, section 4's measure, load 250: one entry adds 0.0 to 0.7 ms to each of the five calls
   by the implementer, eleven 2.2 to 3.4; nothing for the product-owner. `cost2`, `counts`,
   unpatched: a root `Grep` costs 40 to 50 ms, the scan of a temporary directory of 51,546
   entries; before `spelled` a glob added a second scan, 37 ms.
7. Suites on the prototype: `TH/test_walls_read_*.py`, `test_walls_write_*.py`,
   `test_spike_bounds_*.py`, `test_ordinary_commands.py`, `test_ctx.py`,
   `test_session_rules_core.py`, `s`, `c`, `U/test_policy.py` and the cross test of the main wall:
   775 passed. One passed alone after a `runner_timeout` under load; two after
   `caller.PLUGIN_ROOT` was pointed at the worktree's plugin.

## 8. Open questions

1. Session: cut the round from a base holding `fix-walls-identity`; else the replay meets it in
   `_state_relative` and at the `_folded_parts_below` statement of `_state_readings`, gone
   there: its text wins, with `hidden`.
2. Session: sanction `MO`, `PA`, the two spec files and `RW`'s reason in `paths.txt`; the round is
   not cut without `MO` and `PA`.
3. Session: confirm `d::twin` for the ruling's "every caller" (fact 2); the named spikes'
   worktrees in the unreadable set; the branch clause in read-walls' sentence and not in
   `spike-bounds.md`.
4. Session: write two entries: the tilde `cd` (fact 5, `fix-spike-walls`); D13's verdict by an
   exclude line its reader never reads (H3).
5. User: item 30 (refuse every recursive shell search from above while a walled worktree is
   kept); whether git's reading of a walled spike's branch is refused (bash-git's). Meanwhile,
   as ruled, both pass.
