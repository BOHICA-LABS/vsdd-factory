# Seam review of wave 2, group Rules

Units: `hook-core`, `rules-order`, `artifacts-rule`, `spike-bounds`, `rules-secrets`. Plans read in full:
`wave-2/{hook-core,rules-order,artifacts-rule,spike-bounds,rules-secrets}.md`, with `SHARED-FILES.md`,
`ORDER.md` sections 1 to 6, `wave-2/ORDER.md` and `additive-files.txt`. `wave-2/paths.txt` is not written yet.
Read beside them, for the seams across groups and waves: `wave-2/{config-set,flags-core,team-core,status,
verdicts-rest,jobs-rest,agents-analysis}.md` and `REVIEW-agents.md`, plus `wave-1/ORDER.md` (6, 7, 9),
`wave-1/paths.txt` and `wave-1/{session-rules,gate-guard,walls-write,registers-spikes,records-locks,catalogue}.md`.

The code is the trunk commit `f8db295b` with seam 1 (`49c010cb`), read at `vsdd-factory-units/seam-1`
(`H/{model,main,emit,registry,paths}.py`, `V/{events,config}.py`, `S/{store,decisions,artifacts}.py`,
`P/policy/walls.toml`, `T/lint/test_hooks_wiring.py`). Where a wave 1 promise was in doubt, I read that
unit's uncommitted work in its worktree, as evidence of the promise and not as the base:
`session-rules` (`C/cmd_hooks.py`), `records-locks` (`S/decisions.py`), `catalogue`
(`P/policy/artifacts.toml`) and `walls-write` (`TH/test_walls_write_shell.py`). All five plans say they
planned against the commit, and none relies on an uncommitted file of the main checkout. Paths are as in
`ORDER.md`. `HC`, `RO`, `AR`, `SB` and `RS` stand for the five plans.

## Verdict

The five plans do not fit together as written. There are three blockers, and each one is an interface
the hook core must provide and plans in another form:

1. `HC` 3.4 wires `Ctx.new_content` to a function `edits.new_content(ctx)`. `AR` builds
   `edits.result(tool, tool_input, target)`. Each plan writes a cross test for the same seam, in
   opposite directions (WG2-rules-1).
2. `SB` needs an `own_worktrees` carrier, read from the ledger, on the context's project object. `HC`
   provides `gitfs.linked_worktree` and `Ctx.own_worktree`, reads no ledger, and leaves the ledger's
   worktree to `SB`. But `SB` may not edit `H/model.py`. Two readers of git's worktree pointers result,
   and they answer differently (WG2-rules-2).
3. `HC` 3.3 changes the first stderr line of a block on `UserPromptExpansion`. `vsdd hooks selftest`
   matches only `… this <tool> call. [...]`, so the selftest case that `RO` ships for `decisions` fails,
   and so does `vsdd hooks selftest` in every project. No unit of the wave owns `C/cmd_hooks.py`
   (WG2-rules-3).

There are six majors. Two are the seam review's named subjects: the fingerprint misses two sections
that `config-set` adds (WG2-rules-4), and the `flag` kind is refused by the artifact rule (WG2-rules-6).
Three are shared-file and reader questions: the corpus file (WG2-rules-7), a second reader of a command
string (WG2-rules-8), and the `rule.block` line carrying a secret value (WG2-rules-5). One is a change
to another unit's tested behaviour and spec text: `write-scopes` (WG2-rules-15). The rest are minor.

### Seams that were checked and fit

- `rules-order` ← `hook-core`, the typed command: the names (`Ctx.prompt_command`, `Ctx.prompt_args`),
  the selection of a row with no atoms (`registry.select`), the context delivered as
  `additionalContext` (`emit._CONTEXT_EVENTS` already holds the event), and the wire, which is generated
  from the `decisions` row with the event row's matcher `^vsdd-factory:decide$`. `decisions` is already
  in `config._LOCKED_HOOK_RULES`, so `test_locked_rows_match_config` holds for `locked=True`.
- `rules-order` ← `status` (`vsdd.state.driver.driver_read(project) -> {state, at, session}`, raising
  `StoreCorrupt`; `status` 3.5) and ← `verdicts-rest` (`verdicts.is_walled(agent_type, finding)`,
  `walled_key(key)`, `store_step` taking a walled finding; `verdicts-rest` 3.3 and N3, which calls
  `X/test_verdicts_rest__rules_order.py` "theirs"). The names and shapes agree. Only the bookkeeping
  is missing (WG2-rules-9).
- `spike-bounds` ← `registers-spikes`: `spike_entry(project, agent_id, worktree)` answers by agent
  first, as `SB` D1 needs, and the extra keyword `now=""` on `asker_types` is compatible with the call
  as `registers-spikes` makes it.
- `rules-secrets` ← `jobs-rest` (`product_ports(root, *, session_id=None)` is kept, `jobs-rest` line 183)
  and ← the loader (`_HOOK_RULE_OWN_KEYS["secrets"]` holds `secret_globs`). The four event types the
  group logs (`config.changed`, `decision.recorded`, `decision.refused`, the three `spike.*`,
  `web.call`) are already rows of `SP/tables/event-types.toml`.
- Rows in the three policy tables: no unit of the group adds one. `[callers].env` exists, which
  `rules-secrets`' `loopback` rows read. The spike runner's row grants `own-worktree` and nothing
  else does. `walls.toml` gives no other row that class.
- The hook core (`ORDER.md` 1: `H/{model,main,emit}.py`, `H/registry.py` outside its markers,
  `T/lint/test_hooks_wiring.py`, `TH/runner_helpers.py`): only `hook-core` edits it. The other four add
  rows inside the markers, new modules under `H/`, and named hunks in files outside the core.

## Findings

### WG2-rules-1 (blocker): `Ctx.new_content` and `H/edits.py` disagree on name, signature and cross test
*Plans: hook-core (3.4, 4, 6), artifacts-rule (3.1, 4, F8).*

- **The two plans name different functions.** `HC` 3.4 says that for `Write`, `Edit` and `MultiEdit`
  the property "calls `vsdd.hooks.edits.new_content(ctx) -> str`". `AR` 3.1 builds no such function. It
  builds `edits.result(tool: str, tool_input: Mapping, target) -> str`, raising only `EditUnreadable`,
  and it words the promise for `hook-core` as "`Ctx.new_content` is `edits.result(self.tool,
  self.tool_input, self.target)`, imported inside the property".
- **The mismatch would fail silently.** `HC` answers `ContextUnavailable` "while the module
  `vsdd.hooks.edits` does not exist". A builder who writes that as `try: from .edits import
  new_content` / `except ImportError` gets `ContextUnavailable` forever once `AR` lands, because
  "cannot import name" is an `ImportError`. Nothing in either unit's own run would show it.
  `gate-guard` p6 then answers `settings_unmeasured` for every `Edit` of a settings file, and GG-4
  never takes effect.
- **The seam has two cross tests.** `HC` writes `X/test_artifacts_rule__hook_core.py`, with itself as
  the consumer of `edits`. `AR` writes `X/test_hook_core__artifacts_rule.py`, with itself as the
  consumer of the property. Each test has a different function in mind.
- **The spec text differs too.** `HC` writes `SP/topics/rule-model.md`'s `new_content` row "as 3.4".
  `AR`'s F8 gives that row another sentence ("Computed by `vsdd.hooks.edits.result`; a call it cannot
  compute raises `EditUnreadable`, a `ContextUnavailable`").

**Resolution.**
1. `HC` 3.4 takes `AR` 3.1's wording exactly. The property does `from . import edits` inside itself
   and returns `edits.result(self.tool, self.tool_input, self.target)`. It caches the result or the
   exception, and raises the cached `EditUnreadable` again at each read.
2. Only a `ModuleNotFoundError` whose `name` is `vsdd.hooks.edits` becomes `ContextUnavailable`. Any
   other `ImportError` or `AttributeError` propagates: it is the reading rule's crash, and a fail-closed
   rule blocks on it. `tx::test_new_content_absent` keeps the stand-in module in `sys.modules` and adds
   a module with no `result` attribute, which must not read as absent.
3. There is one cross test, `X/test_hook_core__artifacts_rule.py`, written by `AR`, which is stacked
   above `hook-core`. It carries `AR`'s x1 and x2 and `HC`'s case (an `Edit` through the runner, where
   a fixture rule sees the text after the edit). `HC` drops `X/test_artifacts_rule__hook_core.py`.
4. `HC` writes F8's sentence into `rule-model.md`.

### WG2-rules-2 (blocker): a spike's own worktree is asked of the core in a form the core does not plan
*Plans: spike-bounds (3.4, 4.2, D-list, wt::carrier), hook-core (1.3, 3.5, 5.4 item 2).*

- **`SB` asks the core for a carrier.** `SB` 4.2 asks `hook-core`, citing the hook core row of
  `SHARED-FILES.md` ("a spike's own worktree for `spike-bounds`"), for `own_worktrees: tuple[Path,
  ...]` on the object that `Ctx.project` and `Ctx.project_at(path)` return. The value comes from
  `vsdd.state.spike_entry(project, ctx.agent_id, ctx.cwd)` for the spike row, is `()` otherwise and on
  `StoreCorrupt`, and is computed once per call. `SB`'s `paths.own_roots` reads it with `getattr`.
  Without it, a named spike's write into its worktree is `class_not_granted` (`wt::no_carrier`).
- **`HC` plans the opposite.** It plans "the core reads no ledger", puts "the `own-worktree` class with
  the ledger's worktree" in `SB`'s column (1.3), and provides `gitfs.linked_worktree(path, root)` with
  `Ctx.own_worktree = linked_worktree(cwd, project.root)`.
- **`SB` cannot build the carrier itself.** `_HookProject` and `Ctx.project_at` are in `H/model.py`,
  which belongs to the hook core.
- **`HC`'s provision has no consumer.** `SB` never reads `Ctx.own_worktree`: it classifies through
  `paths.classes_of(path, project, …)`, which receives the project and not the context.
- **Two readers of git's pointer files would ship.** They are `gitfs.linked_worktree` (`HC` 3.5) and
  `paths.linked_worktree_of` (`SB` 3.4), beside the base's `project.containing_worktree`. They answer
  differently, and the difference matters for a grant:
  - `SB`'s reader demands a directory below the resolved root and not under `.factory`. `HC`'s has
    neither condition.
  - The state directory is itself a linked worktree of the repository. `status`, under facts about
    tools, measured the admin directory `.git/worktrees/-factory`. So `HC`'s reader answers `.factory`
    for any `cwd` inside the state directory, and it also accepts a worktree of the repository that
    lies outside the project.
  - `HC` 5.4 item 2 says a grant rests on this reader ("`own-worktree`, through `spike-bounds`").

**Resolution.**
1. `HC` builds the carrier exactly as `SB` 4.2 words it, in `Ctx.project_at`. It reads the ledger only
   when `ctx.row.spike` and `ctx.agent_id` are both set, imports `vsdd.state.spike_entry` inside the
   function, and answers `()` on `StoreCorrupt`. It records the change of the sentence "the core reads
   no ledger" in its section 1.3.
2. `gitfs.linked_worktree` is the one pointer reader, and it carries `SB`'s two conditions: below the
   resolved root, and not under the root's `.factory`. `SB` drops `paths.linked_worktree_of` and calls
   `gitfs.linked_worktree` from `paths.own_roots`. Its `wt::pointers` differential test moves to that
   function, or stays in `SB` as a tie.
3. `Ctx.own_worktree` is dropped, since nothing reads it, unless the close names a consumer.
4. The cross test stays `X/test_hook_core__spike_bounds.py`, with `hook-core` below `spike-bounds` on
   the stack.

### WG2-rules-3 (blocker): the selftest cannot read the new head, and no unit of the wave owns it
*Plans: hook-core (3.3), rules-order (3.5 `SELFTEST_CASES`, RO-4, `Td::test_selftest_case`, X test).*

- **The selftest matches one form of line.** `session-rules` 3.4 promises that `blocked` means "exit 2
  and a stderr line that is exactly `vsdd-factory blocked this <tool> call. [<rule>/<code> b-<six
  hex>]`". Its work in progress has `_BLOCK_LINE = ^vsdd-factory blocked this (?P<tool>.+) call\.
  \[…\]$`, read in `C/cmd_hooks.py` of its worktree.
- **The new head does not match it.** `HC` 3.3 prints `vsdd-factory blocked this /vsdd-factory:decide
  command. [...]`. The case for `decisions/bad_grammar` therefore reads `launch_failed`, and
  `vsdd hooks selftest` exits 1 in every project once `rules-order` lands. `doctor` and CI run it.
- **No unit can fix the selftest.** `RO`'s `Td::test_selftest_case` and
  `X/test_hook_core__rules_order.py` assert `blocked`, and `RO` may not edit `C/cmd_hooks.py`.
  `HC`'s list of files not touched includes `C/`. `RO` RO-4 hands the fix to "H9, no owner this wave".

**Resolution.** Either option is decided before either unit is cut.
- **(a) A hunk in the selftest, owned by `hook-core`.** `hook-core` changes the head, so it owns the
  matching change. It takes a named hunk in `C/cmd_hooks.py`, where `_BLOCK_LINE` accepts
  `this (?P<subject>.+) (call|command)\.`, and a hunk in `SP/commands/hooks-selftest.md`. A `tp` test
  holds a fixture gate row on `UserPromptExpansion` read `blocked` by `cmd_hooks.selftest`.
- **(b) No new head.** `hook-core` keeps the word "call" in the head (`… this /vsdd-factory:decide
  call. [...]`), which today's pattern matches.

### WG2-rules-4 (major): the fingerprint misses `[coverage]` and `[perf]`, and no test would notice
*Plans: hook-core (3.1 `SECTIONS`, D4, `X/test_config_set__hook_core.py`), config-set (1.3, CS-F2).*

- **Two gate-bearing sections are left out.** `config-set` adds the top-level sections `[coverage]`
  (`coverage.min`, the coverage floors by criticality) and `[perf]` (`regression_pct`) in this wave.
  Its CS-F2 hands "`[coverage]`, `[perf]` in the fingerprint" to `hook-core`. `HC`'s `SECTIONS` holds
  the spec's fourteen names plus `team` and `flags`, without these two. Lowering a coverage floor or
  raising the perf tolerance would pass unannounced, which is the silent relaxation
  `records/config-fingerprint.md` exists to prevent.
- **The test checks one direction only.** `X/test_config_set__hook_core.py` holds that every name of
  `SECTIONS` is a property of the schema. It never holds the reverse, so this section, and any later
  one, is left out with no test failing.
- **One case of the cross test needs a third unit.** The case "`[team] enabled = true` … is announced
  while the loader accepts the file" depends on `team-core`, not on `config-set`. `config-set` 1.3
  says its loader refuses `[team]` until `team-core` adds the loader rows.

**Resolution.**
1. `SECTIONS` gains `coverage` and `perf`. `FP` adds `NOT_FINGERPRINTED` with every other top-level
   name the loader or the schema knows: `schema`, `project`, `evidence`, `notify`, `repo`, `discover`,
   `maintain`, `reference` and `state`.
2. The cross test holds that every top-level property of `P/schemas/config.schema.json` is in exactly
   one of the two tuples.
3. `tf::test_sections_tie` excepts the names that `config-set` and the two loaders add (`coverage`,
   `perf`, `team`, `flags`) at `hook-core`'s base.
4. The `[team]` case asserts the announcement whatever the loader says, and the "loader accepts"
   half goes to `team-core`'s own cross test.
5. The record's spec file lists both tuples. Q1 stays for `[evidence]` and `[project]`.

### WG2-rules-5 (major): a blocked command's secret value is written to the event log, and only the core can stop it
*Plans: rules-secrets (T24, H1 finding), hook-core (3.6, `V/events.py` hunk).*

- **`RS` tests something it cannot make true.** `RS` T24 asserts that "stderr and the event lines lack
  the value" for every block of T12 to T15. For a `Bash` block, the runner logs the whole command:
  `emit.context_target_fields` gives `command`, which `events` cuts to 200 characters and passes
  through `redact`. `redact` masks `NAME=value`, flag forms and `TOKEN_PATTERNS`, but not an
  environment variable's value standing inside a URL query. `RS` D4 blocks exactly that form
  (`curl https://h/?k=<the value of API_KEY>`), so the value reaches `rule.block`.
- **The unit that could fix it does not plan to.** `RS` may not edit the core or `V/events.py`, so its
  finding H1 hands the masking to `hook-core`. `hook-core` is H1's only unit in the wave and the last
  owner of the core, and its plan has no such item. T24 cannot pass as planned.

**Resolution.**
1. `hook-core` takes the fix. It adds one function to `V/events.py`, for example
   `redact_values(text, values)`.
2. The values are the call environment's values of variables whose names fit `SECRET_NAME_RE`, at
   least 8 characters long, raw and quoted with `urllib.parse.quote(value, safe="")`.
3. `emit` and `main` apply it to every string field of `rule.block`, `rule.would_block` and
   `rule.advise`. `hook-core` adds a test.
4. `RS`'s T24 runs on the stack above `hook-core`, or becomes `X/test_hook_core__rules_secrets.py`.
5. If the close declines this, T24 is narrowed to stderr and `reason`, and the leak is written as a
   limit into `rules/secrets.md` and `topics/event-log.md`.

`RS`'s other H1 finding (`tables/rules.toml`, `[rules.secrets].tools`) and `SB`'s SB-2 (no
`SubagentStart`; `Task`) are spec text that `hook-core` does not plan. They go to the spec pass, not
to a unit.

### WG2-rules-6 (major): the `flag` kind is refused by the artifact rule, and two units edit `stamp`
*Plans: artifacts-rule (D4, `l::unplaced`, the `stamp` hunk), flags-core (D8, D12, X2).*

- **Every flag record write would be blocked.** `AR` D4 (1) refuses, with `lock_unreadable`, any kind
  whose `lock` cell is set to something other than `"spec"` unless the kind is a key of
  `DEC.FROZEN_KINDS`. `flags-core` gives the `[flag]` row `lock = "removed"`, and in D8 adds "one
  branch in `artifact_locked`", not an entry of `FROZEN_KINDS`. `records-locks` as it is being built
  dispatches through that table (`FROZEN_KINDS = {"adr": …, "verification-property": …, "story": …}`;
  `checker = FROZEN_KINDS.get(kind)`, in its worktree's `S/decisions.py`). So every `Write` or `Edit`
  of a flag record would block `artifacts/lock_unreadable`, and `flags-core`'s X2 ("a `Write` of a
  record at its stem passes") would turn red.
- **Two units edit one function.** Both plans also hunk `S/catalogue.py::stamp`: `AR` replaces its
  lock rule with `AL.write_lock`, and `flags-core` D12 adds a branch for stem kinds. The function has
  two writers in one wave and no stated order.

**Resolution.**
1. `flags-core` adds `FROZEN_KINDS["flag"] = <its predicate>`, a row in the table, in place of a branch.
   `AR` D4 stays as planned.
2. `paths.txt` names both `stamp` hunks and the order within the function: `flags-core`'s branch
   chooses the path and comes before `AR`'s lock line.
3. Alternatively, `flags-core` is stacked above `artifacts-rule` and its builder places the branch.

### WG2-rules-7 (major): three units of the group append to the corpus file, which is not additive
*Plans: rules-order (eight entries), spike-bounds (three), rules-secrets (six); also importer,
agents-analysis, agents-support, agents-architect (`REVIEW-agents.md` WG2-agents-13).*

- **The appends will meet at the end of the file.** `TH/cases/ordinary-commands.toml` belongs to
  seam 1, and `additive-files.txt` lists only `H/registry.py` and `V/config.py`. Each of the three
  units appends at the end, so every replay after the first stops on a conflict and needs a fixer
  run (`ORCHESTRATION.md` 5.6).

**Resolution.** This is the same as WG2-agents-13.
1. Add the file to `additive-files.txt`. Each `[[entry]]` is whole, its `name` unique, and its order
   free. The close confirms that `test_ordinary_commands.corpus` reads no order.
2. Give each unit a named hunk line in `paths.txt`, and have each prefix its entries' `name` with its
   key.

### WG2-rules-8 (major): `rules-secrets` writes its own reader of a command string and a git reader
*Plans: rules-secrets (3.1, 5.1 row 8, 5.4 S1, D11), rules-order (D2, 3.1).*

- **`RS` adds a re-parse that `RO` is removing.** `RS` reads "for a program of
  `shell.HEREDOC_SHELL_READERS`, the segments of its `-c` string when that parses not opaque (one
  level)", through `shell_command_string` and then `parse`. `RO` D2 exists to turn the three such
  re-parses into one reading at parse time, `Segment.inner`. After both land, two readers of a command
  string remain.
- **Common forms pass, and the limit does not name them.** At the base, `(cat .env)` and
  `echo "$(cat .env)"` are each one opaque segment (measured with `shell.parse` on seam 1), so the
  `secrets` rule passes both silently. Its limit sentence names "a substitution", but not a subshell.
- **D11 is a second git reader in all but name.** It reads `git` by its first argument and passes
  `git -C d credential fill`, where `SHARED-FILES.md` says "nobody writes a second reader".
- **Waiting is not the answer.** `rules-secrets` cannot wait for `rules-order`, which waits for the
  first real run.

**Resolution.**
1. `RS` keeps its one level for now and writes subshells into the limit sentence of `rules/secrets.md`
   ("A subshell, a substitution, …"), with the two forms above in its open list.
2. The orchestrating session records one H2 entry for `rules-bash` (wave 3, After `rules-order`, the
   same package). It is a named hunk in `R/secrets.py`: read `Segment.inner` in place of the one-level
   re-parse, and route D11 through `gitcmd.read`.
3. The `SHARED-FILES.md` row for `H/shell.py` gains: "`rules-secrets`' one-level `-c` reading and its
   first-argument git test stand until `rules-bash`."

### WG2-rules-9 (minor): needs inside the wave that the plans name and `ORDER.md` 6 does not
*Plans: rules-order (4), artifacts-rule (4), hook-core (8), rules-secrets (4, 8).*

The providers agree with each of these, as the "fit" list above records. The planning close writes
them into `wave-2/ORDER.md` 6 and the stack order:
- **`rules-order` ← `status` (Promise).** `driver_read`. Cross test `X/test_status__rules_order.py`.
- **`rules-order` ← `verdicts-rest` (Promise).** `is_walled`, `walled_key` and `store_step` taking a
  walled finding. Cross test `X/test_verdicts_rest__rules_order.py`.
- **`rules-order` After `hook-core`.** It calls `Ctx.prompt_*` and relies on the head and the hunk of
  WG2-rules-3.
- **`artifacts-rule` After `walls-write`.** `paths.forms_of` is called by a fail-closed gate, and
  `ORDER.md` names only `catalogue` and `records-locks`.
- **`hook-core` After `observe`.** The seven OBS-1 rows and the hunk that empties `KNOWN_UNDOCUMENTED`
  land in one commit. Otherwise that hunk goes to `lint`.
- **`rules-secrets` After `auto-allow`.** It needs the three rows and the row edit of WG2-rules-14.

### WG2-rules-10 (minor): the selftest case of `spike-bounds` is judged by the first block line of the whole registry
*Plans: spike-bounds (3.1 `SELFTEST_CASES`, `se::selftest`), session-rules 3.4 (wave 1).*

- **Another gate could block first.** `vsdd hooks selftest` runs each case through the launcher with
  the full registry, and reads only the first stderr line. `SB`'s case has the runner run `ls` in
  `{root}` with no entry. Rows stand in landing order, so the rows of `read-walls` and `write-scopes` come
  before `spike-bounds`' row, and `lint-close` re-sorts them later.
- **The prerequisite is a hunk not yet granted.** Until `SB`'s change to `read-walls` is in, a spike
  row may read only `tmp` and the plugin (the wave 1 limit). `read-walls` would then block `ls` first,
  and the case would read `wrong_block`. `SB` makes `read-walls` judge the row by its own `read_deny`
  (section 2), so the case holds only if that hunk is granted.
- **`SB`'s own run does not check this.** `se::selftest` runs inside the unit, where the stack's later
  rows are absent.

**Resolution.** `SB` states the dependency of its case on the `read-walls` hunk. The close runs
`vsdd hooks selftest` on the stack's top after each rule unit of the wave goes on (with the check of
`wave-1/ORDER.md` 7 rule 9). A case that another gate blocks first is that unit's finding.

### WG2-rules-11 (minor): both pointer readers fix the admin directory at `<root>/.git/worktrees`
*Plans: hook-core (3.5), spike-bounds (3.4, fact 1).*

- **Both readers assume one layout.** Both demand that the worktree's `gitdir` lie in `<resolved
  root>/.git/worktrees/`.
- **That fails when the project root is itself a linked worktree.** Every unit worktree of this
  build, `vsdd-factory-units/<key>`, is one, and a separate git directory has the same effect. Then
  `<root>/.git` is a file, and git keeps the admin directories of further worktrees in the common
  directory. Neither reader then ever grants `own-worktree`, so a spike runner gets
  `class_not_granted` in such a checkout.
- **The differential tests do not include that layout.** Neither plan's test against git has a
  project root that is itself a worktree.

**Resolution.** In the one reader of WG2-rules-2:
1. When `<root>/.git` is a file, follow it to the root's own `gitdir` and read the `commondir` file
   there.
2. Accept `G` under `<common dir>/worktrees/`.
3. Add that layout to the differential test.

### WG2-rules-12 (minor): `spike-bounds` D7 gives row order a meaning that `SHARED-FILES.md` says it has not
*Plans: spike-bounds (D7, `ru::dispatch_blocked`).*

- **The design reads earlier rows.** "A dispatch already blocked (`ctx.blocked`) records nothing"
  depends on the blocking row standing above `spike-bounds`'.
- **The shared-file rule says order means nothing.** `SHARED-FILES.md` says the order of rows carries
  no meaning, and `lint-close` re-sorts the rows into `rules.toml` order.
- **The dependence is harmless, and the plan does not say why.** By D5 a stale admission only adds
  walls. Blocks by later rows and permission prompts the person refuses already leave such
  admissions.

**Resolution.** D7 says that `ctx.blocked` only spares a write and that D5 carries the safety.
`ru::dispatch_blocked` also places `spike-bounds`' row before the blocking row and asserts that the
next runner gets the union of walls.

### WG2-rules-13 (minor): "every call" on `PreToolUse` reaches only the tool atoms
*Plans: spike-bounds (3.1, 1.4 O6, `SP/rules/spike-bounds.md` "Runs on").*

- **The rule cannot see some tools.** `on=(("PreToolUse", ()),)` selects every call that reaches the
  runner, but the wire's matcher is the 16 `TOOL_ATOMS`. A spike runner's call of a tool outside them
  is never seen, so bound 1 does not hold for it. Examples: another MCP server, `Skill`, `TodoWrite`,
  `KillShell`.

**Resolution.** Choose one:
- `SP/rules/spike-bounds.md` "Runs on" says "the tool atoms of the matcher" and names the gap.
- The spike runner's agent file lists no tool outside the atoms, and `lint` holds it.

### WG2-rules-14 (minor): `rules-secrets` edits another rule's row in the registry
*Plans: rules-secrets (2, "Extended"; 8 item 1).*

- **An edit is not an addition.** `auto-allow`'s registry row gains `WebFetch`, `WebSearch` and the
  two MCP atoms. `SHARED-FILES.md` says a rule unit adds only its own rows. The additive merge of
  `ORCHESTRATION.md` 5.6 covers added rows only, so a changed row is a fixer's conflict.

**Resolution.**
1. A named hunk for the row in `wave-2/paths.txt`, with the `auto-allow` files `RS` lists:
   `R/auto_allow.py`, `TH/cases/auto-allow.toml`, `TH/test_auto_allow_inputs.py`, and
   `SP/rules/auto-allow.md`.
2. A sentence in the wave's `ORDER.md` that the row is changed in place.

### WG2-rules-15 (major): `rules-order` changes how `write-scopes` reads a command, and does not plan for the owner's tests and limit
*Plans: rules-order (3.3, RO-6, the builder's run list), walls-write (wave 1: `test_unread_commands_pass`,
the "Open list for H3", `rules/write-scopes.md`).*

- **`write-scopes` starts reading forms it has passed.** `shell_command_targets` becomes
  `inner_targets`, so `write-scopes` (`walls-write`'s rule) starts reading the writes of a subshell
  and of a substitution.
- **The owner has tested and written that it passes them.** `walls-write` tests that "a subshell, an
  opaque command" pass silently (`TH/test_walls_write_shell.py::test_unread_commands_pass`, its
  docstring, in that unit's worktree). Its limit sentence and its open list name "a subshell".
- **`RO` does not touch any of it.** Its run list holds only `test_walls_write_examples.py`, and its
  hunk in `rules/write-scopes.md` touches only the m1 to m3 sentence.

**Resolution.**
1. `RO` runs every `TH/test_walls_write_*.py`.
2. Its hunk in `rules/write-scopes.md` also rewrites the limit's subshell clause, and the open list
   for H3 loses "a subshell".
3. A case of `walls-write`'s that now blocks is reported and changed through a named hunk, never
   silently.

### WG2-rules-16 (minor): names, layout lines and copies of the plugin root
*Plans: hook-core (2, 4; `topics/hook-runner.md`; `T/lint/test_hooks_wiring.py`), spike-bounds (4.2,
5.4 S3), rules-order, artifacts-rule, rules-secrets (new modules under `H/`).*

- **One prefix covers four units' cross tests.** `HC`'s ties are `X/test_hook_core__{gate_guard,
  auto_allow,observe}.py`, named as if `hook-core` were the provider to wave 1 code. They share the
  prefix `test_hook_core__` with the cross tests of `rules-order`, `artifacts-rule` and `spike-bounds`,
  so an `own X/test_hook_core__*` line in `paths.txt` would cover all four units. Write exact paths
  in `paths.txt`, or name the ties `X/test_<wave-1 key>__hook_core.py`.
- **`hook-runner.md` misses three new modules.** `HC` owns that file this wave and adds lines for
  `liveness.py`, `writes.py` and `fingerprint.py`. The group adds `gitcmd.py`, `admissions.py` and
  `webcalls.py`, and no plan edits the layout for them. `HC` adds the three lines. Its
  `test_all_names_exist` line is for `fingerprint` only, and the others can follow at `lint-close`.
- **`SB` reads a copy of the plugin root.** `SB` reads `gate_guard.PLUGIN_ROOT` for its
  `method_read` test, but `HC` makes `caller.PLUGIN_ROOT` the home this wave. New code reads the home
  (`HC` holds the copy to it). Otherwise close-out's HC-2 gains one more copy to fold.

### WG2-rules-17 (minor): one probe, asked twice
*Plans: hook-core (Q3, HC-4), spike-bounds (`wt::platform`, open question 2).*

- **The question is unproven.** Both plans rest on an Agent-tool dispatch with `isolation: worktree`
  running in a linked worktree of the project, at `<project>/.claude/worktrees/<name>`. Item 81 shows
  this for a workflow step only.

**Resolution.** One probe, before `spike-bounds` is cut, recorded once. Both plans cite its result,
and on a "no" both are corrected in the same round.

### WG2-rules-18 (minor): an invalid configuration relaxes `secrets` while the notice says "strictest"
*Plans: rules-secrets (5.1 row 4), rules-order (D6), the core's invalid-configuration notice.*

- **The configured globs drop out.** With `factory.toml` invalid, the loader falls back to the
  defaults, so the configured `secret_globs` are not in force. The rule then blocks fewer files.
- **The core's notice says otherwise.** It reads "built-in defaults, the strictest settings, are in
  force", which is untrue for this key.
- **The two rule plans treat the case oppositely.** `RO` D6 blocks under an invalid configuration
  (`config_invalid`), where the names cannot be known.

**Resolution.** Choose one:
- `RS` reads `[hooks.rules.secrets].secret_globs` from the file's raw TOML when `config_error` is set,
  when it parses, and keeps the built-in list otherwise.
- The notice (`hook-core`'s, this wave) names the configured secret globs among what is not in force.

### WG2-rules-19 (minor): edits of story-path code before the first real run
*Plans: hook-core (the five statements marked (c), D5), spike-bounds (`_in_own_worktree`, `_classify` in
`H/paths.py`).*

- **The rule allows only additions.** `SHARED-FILES.md`'s story-path rule says that until the first
  real run, units add functions, modules and rows to the hook core and to code the story run uses.
- **Both units change existing statements.**
  - `HC` changes five: the `block_lines` call in `finish`, together with the `More:` line, which a
    blocked story agent reads; `EventLog.read`; the rebinding of `main.events_dir_of`;
    `MARKER_SCHEMA`; and the body of `new_content`.
  - `SB` changes `_in_own_worktree` and `_classify`, which `tests-first` and `write-scopes` reach
    through `classes_of`.
- **Neither unit waits.** `rules-order` is the group's only unit that waits for the run.

**Resolution.** The close either names these edits as accepted exceptions in `wave-2/ORDER.md`, as
`HC` marks them, or holds the units for the run. If it accepts them, `SB` writes its change as an added
branch whose answer differs only for a caller whose row grants `own-worktree`, so only the spike row,
and `wt::others` holds that.

### WG2-rules-20 (minor): `flags.key_env` is loaded this wave, but `secrets` ignores it until wave 3
*Plans: rules-secrets (1.3, 3.2 `named_secret_variables`), flags-core (3.3: `KEYS`, the 22 rows of
`tables/flag-config-keys.toml`, `flags.key_env` among them).*

- **The plan's premise is false.** `RS` says "`[flags]` is no section yet: no case arises".
  `flags-core` loads `flags.key_env` in this wave.
- **A spec rule goes unenforced for a wave, unannounced.** From `flags-core`'s landing until
  `flags-story` (wave 3) fills `named_secret_variables`, a variable named there whose name is not
  secret-shaped can be echoed, or put into a web address, without a block. `rules/secrets.md` says
  such a variable is secret "whatever its name looks like".

**Resolution.** Choose one:
- `RS` writes the limit into `rules/secrets.md` until `flags-story`.
- `RS` reads `flags.settings.value(config, "key_env")` through `getattr` now, with a cross test
  `X/test_flags_core__rules_secrets.py` that runs when it is stacked above `flags-core`.

## Building: at once, and in order

**At the same time:** `hook-core`, `artifacts-rule`, `spike-bounds` and `rules-secrets`. Their files are
disjoint except in four places:
- `H/registry.py`, where the rows are additive;
- `P/hooks/hooks.json`, which is generated;
- the corpus file, which is additive once WG2-rules-7 is applied;
- `auto-allow`'s row, which `rules-secrets` edits alone (WG2-rules-14).

Each calls the others only through the interfaces of WG2-rules-1, WG2-rules-2 and WG2-rules-5. So the
plans must be corrected for those first, and then the four can be built at once against them.

**In order:**
1. **The first real run, then `rules-order`.** `rules-order` is cut only after the first real run has
   passed. It rewrites `merge_guard`, `shell`, `writes` and `tests_first`.
2. **`hook-core`, then `rules-order`.** `rules-order` is After `hook-core`: it calls
   `Ctx.prompt_command` and `Ctx.prompt_args`, its block head and selftest case need WG2-rules-3, and
   its cross test `X/test_hook_core__rules_order.py` runs above it.
3. **The stack order of `hook-core`:**
   - below `artifacts-rule`, so that `X/test_hook_core__artifacts_rule.py` runs there;
   - below `spike-bounds`, for the `own_worktrees` carrier of `X/test_hook_core__spike_bounds.py`;
   - below `rules-secrets`, if `hook-core` takes the masking of WG2-rules-5, so that T24 holds.
4. **The rest of the group's After units.** `artifacts-rule` also needs `walls-write`, `catalogue`
   and `records-locks`. `spike-bounds` needs `registers-spikes`, the two walls units, `gate-guard`,
   `session-rules` and seam 2. `rules-secrets` needs `walls-read` and `auto-allow`. `hook-core` needs
   `session-rules`, `observe` and seam 2.

Across the groups: `flags-core` stands above `artifacts-rule` if WG2-rules-6 is solved by the stack
rather than by the `FROZEN_KINDS` row. `config-set` stands below `hook-core`'s cross test
`X/test_config_set__hook_core.py`.
