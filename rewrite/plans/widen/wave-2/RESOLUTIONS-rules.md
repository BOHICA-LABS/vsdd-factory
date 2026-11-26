# Wave 2, group Rules: what was done with each finding of `REVIEW-rules.md`

Written by the group's integrator on 2026-11-26. Only the five plans (`hook-core`, `rules-order`,
`artifacts-rule`, `spike-bounds`, `rules-secrets`) and this file were changed; each plan is under
28,000 bytes and keeps its eight sections. "The close" names what `wave-2/ORDER.md`,
`wave-2/paths.txt`, `../ORDER.md`, `../SHARED-FILES.md`, `../additive-files.txt`, the ledger or another
group's plan must still receive: the integrator may not write those. Code read: trunk `f8db295b` with
seam 1 at `vsdd-factory-units/seam-1`; the worktrees of `session-rules`, `records-locks`,
`registers-spikes` and `walls-write` were read as evidence of their promises, never as the base.

## Three decisions that differ from the review's proposal

1. **The one reader of git's worktree pointers is `spike-bounds`' `paths.linked_worktree_of`, and the
   carrier says who is a spike runner** (WG2-rules-2, -19). `hook-core` builds, in `Ctx.project_at`,
   `own_worktrees: tuple[Path, ...] | None` on the hook project: `None` for every caller but the
   spike row, for that row the ledger entry's worktree or `()`. `spike-bounds` adds one branch to
   `paths._classify` that reads it; with `None` the classification is exactly as built, so the
   change of story-path code is an addition whose answer differs only for the spike row. Neither
   unit calls the other's code, so both are built at once. `gitfs.linked_worktree` and
   `Ctx.own_worktree` are not built: nothing would read them. Found while planning it: in
   `session-rules`' build `Ctx.row` reads `Ctx.project` for the main row, so the carrier reads the
   wall row from `policy.tables()` directly; through `Ctx.row` it would recurse.
2. **The block head keeps the word "call"** (WG2-rules-3, option b): on `UserPromptExpansion` the
   first line is `vsdd-factory blocked this /vsdd-factory:decide call. [<rule>/<code> b-<hex>]`.
   `SP/topics/rule-model.md` gives the form `blocked this <subject> call.`, and `_BLOCK_LINE` in
   `session-rules`' `C/cmd_hooks.py` matches it, so no unit edits the selftest.
3. **WG2-rules-11 is rejected**: a project root whose `.git` is a file is not a layout the product
   runs in (see the line below).

## The findings

| Id | Outcome | What was done; what the close carries |
|---|---|---|
| WG2-rules-1 | fixed | `hook-core` 3.4 takes `artifacts-rule` 3.1's words: the property does `from . import edits` inside itself and returns `edits.result(self.tool, self.tool_input, self.target)`, cached; a cached `EditUnreadable` is raised again. Only a `ModuleNotFoundError` named `vsdd.hooks.edits` becomes `ContextUnavailable`; another `ImportError` or an `AttributeError` leaves the property (`tx::new_content_absent` has a module with no `result`). One cross test, `X/test_hook_core__artifacts_rule.py`, written by `artifacts-rule`, with x1, x2 and `hook-core`'s case as x3; `hook-core` dropped its own and writes F8's sentence into `topics/rule-model.md`. The close: the promise into `wave-2/ORDER.md` 6; `hook-core` below `artifacts-rule` on the stack |
| WG2-rules-2 | fixed, in another form | Decision 1 above. `hook-core` 3.5 and `spike-bounds` 4.2 state the carrier in the same words; the ledger is read only for the spike row with an `agent_id`, `spike_entry` is taken by `getattr` inside the function, and `StoreCorrupt` gives `()`. The reader (`spike-bounds` 3.4) keeps its two conditions: below the resolved root, not under `.factory`. Cross test `X/test_hook_core__spike_bounds.py` (`spike-bounds` writes it): a named spike's and a platform worktree's `Write` pass `write-scopes`, a story worktree's blocks. The close: the promise, with the signature of `hook-core` 3.5, into `wave-2/ORDER.md` 6; `hook-core` below `spike-bounds` on the stack; the hook core row of `../SHARED-FILES.md` may say "the carrier of a spike runner's ledger worktree" |
| WG2-rules-3 | fixed | Decision 2 above. A name that fails `^[A-Za-z0-9:_-]{1,80}$` gives the subject `typed-command`. `hook-core`'s `tp::selftest` runs `cmd_hooks.selftest` on a fixture gate of the event and reads `blocked`. `rules-order`'s RO-4 is withdrawn |
| WG2-rules-4 | fixed | `fingerprint.SECTIONS` gains `coverage` and `perf` (18 names); `NOT_FINGERPRINTED` holds `schema`, `project`, `evidence`, `notify`, `repo`, `discover`, `maintain`, `reference`, `state`. `X/test_config_set__hook_core.py` holds that the top-level properties of the configuration schema are exactly the names of the two tuples; `tf::sections_tie` holds the same against the loader, excepting `team`, `flags`, `coverage`, `perf` at `hook-core`'s base; the `[team]` case asserts the announcement whatever the loader says. The record's spec file names both tuples. Q1 stays for `[evidence]` and `[project]`. The close: `config-set`'s schema must have exactly those 27 top-level properties, or the test names the difference; the "loader accepts `[team]`" half is `team-core`'s own cross test |
| WG2-rules-5 | fixed | `hook-core` 3.6: `events.redact_values(value, secrets)`, applied in `Ctx.log`, the one door of every event of a call, before a command is cut to 200 characters; the values are those of the environment's variables whose names fit `SECRET_NAME_RE`, 8 characters or more, raw and `quote(value, safe="")`; `te::masked`. `rules-secrets`' T24 now holds stderr and the fields the rule itself logs, and `X/test_hook_core__rules_secrets.py` holds the `command` field. The two `tables/rules.toml` findings (`rules-secrets`' H1, `spike-bounds`' SB-2) are labelled for the spec pass in their plans. The close: the promise into `wave-2/ORDER.md` 6; `hook-core` below `rules-secrets` on the stack; the two spec-pass items |
| WG2-rules-6 | fixed, with the State group's P9 | Read against `RESOLUTIONS-state.md` (WG2-state-11, -12, P9), which was written first. Both sides now say the same: `flags-core` adds the row `decisions.FROZEN_KINDS["flag"] = <predicate(project, stem) -> bool>` (`records-locks`' own tie test, `pred::frozen_kinds_tie`, asks it of every row whose `lock` is not `spec`) and `Kind.stem`, `Kind.id_of(rel)`; `artifacts-rule` D4 places a kind with a `stem` cell by `kind.id_of(rel)` not being `None`, read by `getattr`, and every other kind by `safe_segment`, as P9 asks, so the close need not change D4 (`l::unplaced` has a fixture kind placed by its `id_of`). `flags-core` is cut After `artifacts-rule`; in `catalogue.stamp` its branch makes the id and the path above the lock line, which `artifacts-rule` replaces and `flags-core` leaves alone. The close: both `stamp` hunks in `paths.txt`; `flags-core` above `artifacts-rule` on the stack, where `flags-core`'s X2 runs |
| WG2-rules-7 | needs-a-person (the close) | In the plans: each unit names its corpus entries by its key (`rules-order-*`, eight; `spike-bounds-*`, three; `rules-secrets-*`, six). The close: `next/tests/hooks/cases/ordinary-commands.toml` into `../additive-files.txt` after confirming that `test_ordinary_commands.corpus` reads no order; a `hunk` line a unit in `paths.txt`; the same for the agents group (WG2-agents-13) |
| WG2-rules-8 | fixed in the plans; the close records | `rules-secrets` keeps its one level; its limit sentence and row 8 of 5.1 name a subshell; the open list gains `(cat .env)` and `echo "$(cat .env)"`; D11 says the first-argument test and the one level stand until `rules-bash`; its findings carry the H2 entry for `rules-bash`: a named hunk in `R/secrets.py`, `Segment.inner` in place of the one-level `-c` reading and D11 through `gitcmd.read`. `rules-order` edits no line of `R/secrets.py`. The close: that H2 entry into the ledger; the `H/shell.py` row of `../SHARED-FILES.md` gains "`rules-secrets`' one-level `-c` reading and its first-argument git test stand until `rules-bash`" |
| WG2-rules-9 | needs-a-person (the close) | The plans state each need; nothing in them was wrong. The close writes into `wave-2/ORDER.md` 6 and the stack order: `rules-order` ← `status` (Promise, `driver_read`, `X/test_status__rules_order.py`); `rules-order` ← `verdicts-rest` (Promise, `is_walled`, `walled_key`, `store_step`, `X/test_verdicts_rest__rules_order.py`); `rules-order` After `hook-core`; `artifacts-rule` After `walls-write`; `hook-core` After `observe`; `rules-secrets` After `auto-allow` |
| WG2-rules-10 | fixed | `spike-bounds` 3.1 says its selftest case holds only with its `read-walls` hunk, else `read-walls` blocks the `ls` first (`wrong_block`). The close: run `vsdd hooks selftest` on the stack's top after each rule unit goes on; a case another gate blocks first is that unit's finding |
| WG2-rules-11 | rejected | Read at the base: `S/mount.py` (lines 183 to 189) takes the state worktree only when its common directory is `<root>/.git`, and `project.find_project_root` gives a directory whose `.git` is a linked-worktree pointer to its main checkout. So a root that is itself a linked worktree, or has a separate git directory, has no mounted state, no spike opens there, and granting `own-worktree` there would rest on a layout nothing else supports. The reader keeps `<root>/.git/worktrees` and answers `None` for such a root (`spike-bounds`, fact 1). Measured for the day the product supports such roots (git 2.50.1): the admin directory of a worktree added inside a linked worktree is under the common directory, which that worktree's `commondir` file names; under `--separate-git-dir=S` it is `S/worktrees` |
| WG2-rules-12 | fixed | `spike-bounds` D7 says `ctx.blocked` only spares a write, whatever the row order, and that D5 carries the safety; `ru::dispatch_blocked` places the blocking row before and after this one and, after, asserts the next runner gets the union of walls |
| WG2-rules-13 | fixed | First option: "Runs on" in `rules/spike-bounds.md` says "any tool the hook matcher names" and "A tool the matcher does not name is not seen". Not planned in this group, for the close to place if wanted: a lint that holds the spike runner's tool list (`agents-analysis`) to `registry.TOOL_ATOMS` |
| WG2-rules-14 | needs-a-person (the close) | `rules-secrets` section 2 says the `auto-allow` registry row is changed in place, a named hunk and no added row. The close: `rules-secrets hunk` lines in `paths.txt` for the row in `H/registry.py`, `R/auto_allow.py`, `TH/cases/auto-allow.toml`, `TH/test_auto_allow_inputs.py` and `rewrite/spec/rules/auto-allow.md`; one sentence in `wave-2/ORDER.md` |
| WG2-rules-15 | fixed | `rules-order` runs every `TH/test_walls_write_*.py`; its hunk in `rules/write-scopes.md` also changes the first sentence of "What the rule reads in a Bash call"; the docstring of `test_unread_commands_pass` loses "a subshell", and a `walls-write` case that now blocks is changed in that hunk and reported; RO-6 says the ledger's "Open list for H3" loses "a subshell". The close: `rules-order hunk` lines for `TH/test_walls_write_*.py` and `rewrite/spec/rules/write-scopes.md`; the ledger entry |
| WG2-rules-16 | fixed, but (c) | (a) `hook-core`'s ties are `X/test_{gate_guard,auto_allow,observe}__hook_core.py`, so `X/test_*__hook_core.py` is its glob and `X/test_hook_core__*.py` the consumers'. (b) `hook-core` adds the layout lines for `gitcmd.py`, `admissions.py` and `webcalls.py` to `topics/hook-runner.md`. (c) not taken: `spike-bounds` keeps reading `gate_guard.PLUGIN_ROOT`, because a fail-closed gate built beside `hook-core` cannot import a name its base lacks and a fallback would be a second home; `hook-core`'s HC-2 hands the re-pointing to `close-out`, and `X/test_gate_guard__hook_core.py` holds the copy to the home |
| WG2-rules-17 | needs-a-person (a probe) | One probe, asked once: `spike-bounds` question 2c, before that unit is cut. `hook-core` rests nothing on it any more (its Q3 and HC-4 are gone with the reader) |
| WG2-rules-18 | fixed | First option: `rules-secrets` D13 reads `hooks.rules.secrets.secret_globs` from the file's own TOML when `config_error` is set (T4), and the spec sentence says so. What stays, as one finding for the close (H1, `topics/hook-failure.md` and the notice in `main`): "the strictest settings" is inexact when the file is not TOML or the rule's own table is faulty, where the configured globs are not in force |
| WG2-rules-19 | needs-a-person (the close) | `spike-bounds`: settled by decision 1; `H/paths.py` gets two functions and one added branch, and `wt::others` holds that an implementer in a linked worktree is classed as built. `hook-core`: the five changed statements stay marked **(c)** in its section 2 (the call in `emit.finish`, `EventLog.read`, the rebinding of `main.events_dir_of`, `MARKER_SCHEMA`, the body of `new_content`); the mask line in `Ctx.log` and the attribute set in `Ctx.project_at` are additions inside built functions. The close accepts them in `wave-2/ORDER.md` or holds `hook-core` for the first real run |
| WG2-rules-20 | fixed | First option: `rules-secrets` 1.3 no longer says `[flags]` is no section; the feature-flags section of `rules/secrets.md`, which already gives the work to package F2, gains "Until then `flags.key_env` is loaded and not read by the rule". `flags-story` (wave 3) fills `named_secret_variables`, as `../ORDER.md` has it |

## Also for the close

- **Build order, as the plans now stand.** At the same time, once seam 2 and wave 1 are below:
  `hook-core`, `artifacts-rule`, `spike-bounds`, `rules-secrets`. `rules-order` After `hook-core` and
  after the first real run. On the stack `hook-core` stands below the other four, whose cross tests
  `X/test_hook_core__{artifacts_rule,spike_bounds,rules_secrets,rules_order}.py` run there.
- **`hook-core` no longer edits `H/gitfs.py`**; the file stays in its row of `../ORDER.md` untouched.
- **Read against the other groups' resolutions** (all four were written before this file). Tools:
  `lint` reads `merge_guard.GOVERNED`, which `rules-order` keeps (said in its section 4); `doctor`
  calls `main.events_dir_of`, which `hook-core` keeps as a name over `events.events_dir_of`. Gates:
  `verdicts.is_walled`, `walled_key` as `rules-order` 4 has them; `verdicts-rest` waits for the
  first real run, as `rules-order` does. State: P9 (above); CS-F2 is taken by `hook-core`; SP-F3
  (four `VSDD_DECISION_*` rows of `tables/environment.toml`) stays a finding for H1 and is not in
  `hook-core`'s plan, which has no room for it: the spec pass, or a hunk the close gives a unit.
- **Byte budget.** To hold 28,000 bytes after the additions, each plan lost wording and a few
  rationale sentences, never an interface, a path row, a test or a finding. Two visible changes:
  `hook-core` and `rules-secrets` name tests by short forms (`tf::x` is `test_x`; `T<n>` is
  `test_t<n>_<subject>`).
- **Questions that were already open and stay so**: `hook-core` Q1, Q2 (user); `rules-order` 1 (a
  probe: what fires `UserPromptExpansion`); `artifacts-rule` Q1 (a probe: what the file tools write);
  `spike-bounds` 1 (user: no unit builds the walled spike) and 2a, 2b (probes); `rules-secrets`
  2 (user) and P-RS-1 (a probe).
