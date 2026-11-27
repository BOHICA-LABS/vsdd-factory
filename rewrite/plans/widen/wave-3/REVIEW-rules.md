# Wave 3, group Rules: seam review of `rules-bash`, `origin-verdict`, `spike-walled`

Reviewed 2026-11-27 against trunk `8e1bbf81` (no stack top named). Read in full: the three plans,
`../SHARED-FILES.md`, `../additive-files.txt`, `../ORDER.md` (sections 1 to 9), `ORDER.md` of this
wave (the group's row: the shell and git readers as `rules-bash` uses them; the rule rows and their
order; the `PostToolUse` wire; `origin` in the context and the marker; the walled spike against
`spike-bounds`, `walls-read` and `registers-spikes`; the corpus). `paths.txt` of this wave does not
exist yet. Read for the seams: `../wave-2/{ORDER,rules-order,rules-secrets,spike-bounds,delivery-pr,
hook-core,flags-core}.md`, `../wave-1/{auto-allow,gate-guard,walls-read}.md`, the wave-3 plans
`delivery-governed`, `flags-story`, `team-harness`, `survey-build`, `wf-spike-discover`, `prelude`,
`skills-control`, and the reviews `REVIEW-workflows.md` and `REVIEW-skills.md` already written beside
this one. Code read at `8e1bbf81`: `H/{registry,main,model,caller,shell,writes,gitfs}.py`,
`R/{merge_guard,lifecycle_log}.py`, `S/{spikes,artifacts,callers,store}.py`, `V/config.py`,
`V/policy/{walls,artifacts,classes}.toml`, `D/__init__.py`, `project.py`, the corpus and its test,
`TH/test_{latency,rule_cases,rule_tables,session_rules_core}.py`, `T/lint/test_hooks_wiring.py`,
`U/{state_fixtures,test_policy}.py`. One fact measured (git 2.50.1, in the scratchpad, below
WG3-rules-5).

Within the group the three plans fit together: they share one file (`H/registry.py`), and the
generated `hooks.json`. Most findings are where a plan meets a unit of another group, or the
trunk's code.

## Findings

### WG3-rules-1 (major). The shared-file rule says rule-row order means nothing; `origin-verdict` needs one row in one place

**Plans:** `origin-verdict` (D2, section 2), `rules-bash` (registry rows).

`../SHARED-FILES.md`, the hook-rule-rows row: "The order of rows carries no meaning ... so the file
is additive and rows stand in landing order; `lint-close` sorts them into the order of
`rewrite/spec/tables/rules.toml`". `../additive-files.txt` lists `H/registry.py` on the same
grounds. Wave 2's rule 9 reads: "A row is added, never ordered." `origin-verdict` D2, the spec
(`rules/script-origin.md`: "placed before the row of `step-results`, which reads the verdict in the
same call") and ledger `D36-2`/`D36-3` all need the opposite. At the base the runner runs PreToolUse
rules in `registry.select` order, unsorted in gate mode (`main.py` lines 112 to 152), so the
position is what makes the verdict exist before `step-results` reads it (from `origin-refusals` in
wave 4 onward). `tables/rules.toml` has no `[rules.script-origin]` today: if the spec pass of OV-1
has not added it above `[rules.step-results]` when `lint-close` sorts, the sort moves or drops the
row. `unit.sh sync` resolves this file with `git merge-file --union` ("trunk's first"). That is
safe for rows added at the end marker, but it is the wrong tool for a row whose place counts. It
would also be the wrong tool for `origin-verdict`'s `EVENTS` hunk, which sits outside the markers
in hook-core text.

**Resolution.** The close amends the row of `../SHARED-FILES.md` (and the sentence of
`additive-files.txt`): rows are additive and unordered except `script-origin`, which stands
directly above `step-results` (D36-2). `paths.txt` names `origin-verdict`'s two registry hunks
apart: the `EVENTS` row, which is hook core and not additive, and the rule row, "directly above the
`step-results` row". OV-1's `tables/rules.toml` row is a precondition of the cut, as the plan says,
and also of `lint-close`. `LW::test_row` and `RN::test_order` hold the place. `rules-bash` keeps its
two rows at the end marker, so the two units never write the same lines.

### WG3-rules-2 (major). `write_marker`'s new `ctx.origin` read breaks every stand-in context

**Plans:** `origin-verdict` (section 2, `H/caller.py`), and in the Gates group `team-harness`.

The hunk is `if ctx.origin is not None: marker["origin"] = ctx.origin`. Callers of `write_marker`
that pass no hook `Ctx` already exist or are planned. `tests/unit/state_fixtures.py::caller_marker`
(trunk) passes a bare `_Context` with four attributes. `team-harness` 3.1's `marker(clone, *,
session, agent_type)` calls `caller.write_marker(ctx, key, root)` "reading
`ctx.{session_id, agent_id, agent_type, cwd}`" (its section 4). Each gets an `AttributeError`. That
happens in whichever unit lands second: `tests/team` is in `testpaths`, although CI's `unit` job
ignores it. `origin-verdict` names neither caller.

**Resolution.** In `write_marker`: `origin = getattr(ctx, "origin", None)`, written when it is not
`None`. One test (`RN` or `CA`) runs `write_marker` with a four-field stand-in and finds no `origin`
key. The close tells `team-harness` that its stand-in stays valid.

### WG3-rules-3 (major). WSD-1 and SW-4 are one defect; nobody takes it, and `spike-walled`'s O6 overstates what is built

**Plans:** `spike-walled` (O6, `w::passes`, SW-4); in the Workflows group `wf-spike-discover` (WSD-1,
`rp::second_session`).

After a named spike's attach, `spike_entry` finds the entry by worktree. But hook-core's carrier
(P15) gives `own_worktrees` only when `e["agent"] == ctx.agent_id`. `_attach` (trunk
`S/spikes.py` 1163) only adds a `sessions` line. So the attached runner gets `own_worktrees == ()`
and `write-scopes` blocks its writes in `.worktrees/spike-<name>/`. `spike-walled` O6 says "the
walled spike's runner, creating or attached, works in its worktree". Its test `w::passes` uses
`own_worktrees None` (P15 gives `()` for a spike row) and checks only the new bound. It writes the
defect as SW-4 for H1 and H8. The hook core has no owner in wave 3. `wf-spike-discover` asks for the
same fix and does not close while `rp::second_session` fails. This duplicates `WG3-workflows-9`; the
close settles it once.

**Resolution.** `spike-walled` takes it in `S/spikes.py`, its own file. `_attach` sets
`entry["agent"]` to the attaching agent; the creator is kept in `sessions`. The carrier, spike-bounds'
`runner_entry` and `_owns` then all find the attached runner, with no hook-core hunk.
`walled_worktrees` already reads both `agent` and the `sessions` agents. O6's test runs the real
carrier and `write-scopes`: an attached runner writes in its worktree. `wf-spike-discover` is cut
After `spike-walled`.

### WG3-rules-4 (major). The walled question still leaks through the spike's step label

**Plans:** `spike-walled` (1.3, SW-1); in the Workflows group `prelude`.

`spike-walled` seals every reply and the frontmatter. It hands to `prelude` the label `runSpike()`
builds from 48 characters of the question (trunk `workflow-lib/prelude.js` 3461). `prelude` does not
plan the change, and nobody edits the prelude after it. Until then, a holder's question is shown
wherever the platform shows step labels, the main session's view included. That leak is silent.
`spike-walled` still reports P3REQ-09 parts 2 to 4 as built, and its test `o::reply_shape` looks at
replies only. This is the same defect as `WG3-workflows-10`.

**Resolution.** As `WG3-workflows-10`: `prelude` labels a spike with a step key as `spike <n>:
<stepKey>`, and its u10 checks labels as well as prompts. `spike-walled`'s outcome for P3REQ-09
names the label as part 5's, not its own.

### WG3-rules-5 (major). P3OPS-25 is marked `fixed`, but a platform-kept spike worktree can still be deleted

**Plans:** `rules-bash` (3.3 steps 4 and 6, section 6); context `spike-walled` (fact 5).

Step 4 finds "a worktree's own directory" by `project.containing_worktree(t, root)`. At the trunk
that function reads only `<root>/.worktrees/<name>` (`project.py` 217). Step 6 says "a worktree other
than that of `seg.where`" and names no reader. A quick spike runs in a platform-kept worktree
`<project>/.claude/worktrees/<id>` (items 81 and 84; `spike-walled` fact 5), and neither step sees
it. Step 7 then measures from the main checkout, and git does not descend into a nested worktree.
Measured here (git 2.50.1): with `.claude/worktrees/agent-1` added by `git worktree add` and holding
an untracked `src/new.py`, `git ls-files -z --cached --others --exclude-standard --
.claude/worktrees/agent-1` printed the one entry `.claude/worktrees/agent-1/` and exit 0. That
entry has no class `source` or `tests`, so the delete passes. `rm -rf .claude/worktrees/<id>` from
the main checkout destroys the runner's uncommitted work. The finding's "only the tool removes
worktree directories" is not met.

**Resolution.** Steps 4 and 6 use `paths.linked_worktree_of(t, root)` (spike-bounds 3.4, "the one
reader of git's worktree pointers") as well as `containing_worktree`. A target that is, or lies
inside, a linked worktree other than the one holding `seg.where` blocks (`worktree_delete` or
`sibling_worktree_delete`). In step 7, a listed entry that ends in `/` (a nested repository) counts
as unmeasured. Add the row to `Td::test_steps`, and `PA.linked_worktree_of` to section 4.

### WG3-rules-6 (major). The 2,000-path cap blocks the ordinary clean-ups of 1.4 in any real-sized worktree

**Plan:** `rules-bash` (3.3 step 7, 5.1, 1.4 `clean`).

For `find . -name '*.pyc' -delete` and `find . -name __pycache__ -exec rm -rf {} +` the target is
`.`. Step 7 lists every file under it that git does not ignore, and only then filters by the
pattern. 5.1 makes "over 2,000 paths" a `protected_path_delete` ("could not be measured"), and
`Td::test_measure_examples` pins 2,000 and 2,001. In any worktree with more than 2,000 tracked or
untracked files, these two "Must pass" rows block. The test project and the corpus project are too
small to show it.

**Resolution.** Give the pattern to git as a pathspec (`:(glob)<t>/**/<name>`, or
`:(icase,glob)` for `-iname`). The listing is then what the delete would take, and the cap counts
only that. Add a `Td` case: a worktree with 2,001 tracked files, where the pattern form passes and
the unfiltered `rm -rf src` still blocks.

### WG3-rules-7 (major). RB-4 says clearing the settings stops the attribution blocks; platform item 93 says it does not

**Plans:** `rules-bash` (3.2, 1.3, RB-4); `skills-control` (`machine.attribution`; see `WG3-skills-7`).

Item 93 (`topics/platform-proven-7.md`): with no key, the model types `Co-Authored-By: Claude ...
<noreply@anthropic.com>` into its own `git commit -m`. With the keys empty "it still added a
'Generated with Claude Code' line of its own". That line is pattern TV-007 of `OLD`
(`ai_attribution_generated`). So RB-4's "blocks until the project's settings clear it" is wrong.
With `attribution = "block"`, the default, a builder's commit can be refused even in a configured
project. That includes the real story run `rules-bash` must pass before it lands. 3.2 also gives no
fix line for the three `ai_attribution_*` codes, although `Tr::test_remedies` runs "each exact fix".

**Resolution.** 3.2 gives the three codes one exact fix: "Remove the AI attribution lines
(Co-Authored-By, Generated with/by) from the message and commit again." `Tr::test_remedies` runs it.
RB-4 is reworded: the settings remove the trailer; the model may still add a "Generated" line, which
the rule refuses once per commit. The return counts the attribution blocks in the real story run.
The commit sentence of the builder methods (`tdd.md`, "Git writes: ...") gains "with no attribution
line": a finding for A4 and A5, not this unit's edit.

### WG3-rules-8 (minor). The D11 hunk in `R/secrets.py` can drop the `git-credential-*` program form

**Plan:** `rules-bash` (section 2, `SEC` hunk (2)).

`rules-secrets` D11 reads `git` by `credential fill` or `credential-*`, "also a program named
`git-credential-*`". `rules-bash` replaces "D11's test" with `GC.read(seg)`, which returns `None`
for any program not named `git`. If the whole test is replaced, `git-credential-osxkeychain get`
passes `secrets` without a word, which weakens a gate. `Th::test_secrets` does not list the form.

**Resolution.** The hunk replaces only the `git` branch. The program-name branch stays, and
`Th::test_secrets` adds `git-credential-osxkeychain get` (block) beside a near miss.

### WG3-rules-9 (minor). `Th::test_tool_named_once` as worded fails on `R/secrets.py`

**Plans:** `rules-bash` (3.5, section 7, D33-18); `flags-story` (same file).

The test says "no file but `HO` names the tool". `rules-secrets` (wave 2) writes `gh auth token`,
`gh auth status` with `--show-token` or `-t`, and the fix line "Check the login: gh auth status"
into `R/secrets.py`. `rules-bash`'s `SEC` hunk moves none of them. Section 8 already says the test's
reach is corrected at the cut; this is the case that correction must decide.

**Resolution.** Either the `SEC` hunk gains a third part: the credential argv rows move to `HO`
(`CREDENTIAL_ARGV`, `CREDENTIAL_OPTIONS`), read through `FM.argv_match`, with the fix line built
from them; `flags-story` is told. Or the test is scoped to the files `rules-bash` writes, and the
exemption of `R/secrets.py` is a `left-for-builder` remainder with `close-out` as owner. Not both.

### WG3-rules-10 (minor). Two units change adjacent statements of `secrets.check`, "either order"

**Plans:** `rules-bash` (`SEC` (1): the segment loop becomes `for seg in shell.walk(...)`);
`flags-story` (`_flag_key(ctx)` "called first in `check`'s `Bash` path").

These are no shared statement, but they are adjacent lines of a hand-written file that is not on
the additive list. A three-way merge marks adjacent hunks as a conflict. `flags-story` N4 and the
`rules-bash` report both say "either order".

**Resolution.** The close orders them: the second unit is cut After the first and re-reads `check`
at its cut. Or `paths.txt` names anchors that are at least one untouched line apart.

### WG3-rules-11 (minor). `auto-allow` gets a second home for "which family a git verb is"

**Plan:** `rules-bash` (3.6, D7).

`AA` keeps its core `git` form with its own `FAMILY` (`add` and `commit` are `git-commit`; `status`,
`diff` and `log` are `git-read`) and its own grant test ("the row's `commands` holds `FAMILY[sub]` or
`*`"). 3.6 adds `FM.family` and `FM.granted` for the extended form only. The family table and the
grant rule then live in two places in one rule. `Tf::test_ties` ties `FAMILIES` to the wall table
and to `FAMILY_ARGV`, not to `AA.FAMILY`.

**Resolution.** The core form also asks `FM.family(seg)` and `FM.granted(row, ...)`, and `AA.FAMILY`
goes. Otherwise `Tf::test_ties` holds `AA.FAMILY[v] == FM.family` of `git v` for each key.

### WG3-rules-12 (minor). `FM.family` does not say what the `why` of `options` gives

**Plan:** `rules-bash` (3.1) against `rules-order` 3.1.

`GC.NOT_PLAIN` has seven names. 3.1 maps three to "unread" (`hidden`, `expansion`, `no_verb`) and
three to `git-other` (`foreign_verb`, `unreadable_verb`, `config_redirect`), and leaves out
`options`. A builder working from the plan alone could treat it as unread, and an unread call
passes.

**Resolution.** 3.1 says: `why == "options"` is classified by its verb, like `""`. `Tf` gets one
example (an unknown option on `push`, by an implementer: `family_not_granted`).

### WG3-rules-13 (minor). The `[other]` row blocks every git call of the platform's own subagents

**Plan:** `rules-bash` (1.4, `FM.granted`); the wall table (`walls-read`'s file).

`[other]` has no `commands`, and `granted` says "absent grants nothing". So bash-git blocks
`git log`, `git blame` and `git show` when the main session dispatches the platform's `Explore`,
`general-purpose` or `Plan` agents in a factory project. That is ordinary use, and no row of 1.4
shows it. The spec intends "the strictest treatment"; the effect on a person's own session is not
stated anywhere.

**Resolution.** A question for the user, through the close. Either `[other]` gains
`commands = ["git-read"]` (a named cell hunk in `walls.toml`), or 1.4 gains a "Must block" row for it
and `family_not_granted`'s fix for `other` says that the platform's agents run no git in a factory
project.

### WG3-rules-14 (minor). `spike-walled` plans `S/artifacts.py` against the trunk only; `flags-core` changes it first

**Plan:** `spike-walled` (2, 3.3, 4).

`flags-core` (wave 2, stack 16, below this wave) adds `Kind.stem`, `STEMS`, `Kind.id_of` and a stem
branch in `expected_rel` to the same file. `alternate_rels` uses
`dataclasses.replace(self, raw_glob=...)`. Its `_check_identity` branch is anchored on
`elif expected != Path(rel).as_posix():`. `flags-core` is not in `spike-walled`'s needs.

**Resolution.** Add `flags-core` 3.2 to section 4. Re-read `_check_identity` and `expected_rel` at
the cut. `p::identity` also asserts that `alternate_rels` is `()` for the `flag` kind.

### WG3-rules-15 (minor). The gate-latency budget is shared, and each unit measures it alone

**Plans:** all three.

`TH/test_latency.py` holds the median of twenty launches of `echo hi`, through the full registry,
under 120 ms. Wave 3 adds `bash-git`, `bash-destructive` and `script-origin` on every `Bash` call, and
the walled bound on every call of every caller denied holdout. Each builder measures with only its
own rows, so the unit that lands last absorbs the others' cost. Only `rules-bash` returns the median.

**Resolution.** Each of the three returns the median with and without its rows. Each rule returns
before its heavy imports on a call it does not judge: `FM.host()` is lazy, `script_origin` imports
`origin` and `launches` only for an acceptance call, and the bound imports `reads` only past D9's
first two tests. `vsdd.delivery`'s package `__init__` stays free of imports (`delivery-governed`
edits it). The orchestrating session runs `test_latency.py` once on the trunk holding all three.

### WG3-rules-16 (minor). For the close: the After entries and hunks the three plans ask for

**Plans:** all three.

- After entries asked for: `rules-bash`: `delivery-pr`, `rules-secrets`, `config-set`, `auto-allow`
  (beside `rules-order`). `origin-verdict`: `gate-guard`. `spike-walled`: `cycles`, and
  `flags-core` (WG3-rules-14). All are on earlier waves' stacks, so none delays a cut.
- Hunks in other units' files that `paths.txt` must name:
  - `rules-bash`: `D/host.py`, after `MERGE_ARGV`. The owner in wave 3 is `delivery-governed`, which
    says it does not touch `host.py`, so it must grant the hunk. Also `R/merge_guard.py` (six
    statements), `R/secrets.py`, `R/auto_allow.py`, `H/shell.py`,
    `U/test_delivery_pr_host.py::tool_named_once`, `TH/test_rules_secrets_*.py` (the T11 rows) and
    the `git-show` row of `TH/cases/auto-allow.toml`.
  - `origin-verdict`: the table of its section 2 (WG3-rules-1 splits the registry line).
  - `spike-walled`: the cells of `artifacts.toml` and `classes.toml`, the comments of `walls.toml`
    (`team-sync` edits another line of that file), and the two tests that expect `walled_not_built`.

**Resolution.** Write these into `ORDER.md`, `../ORDER.md` 4 (After) and `paths.txt`.

## What was checked and found sound

- `rules-bash`'s use of `rules-order`'s readers fits the promise as worded: `GC.read` with `verb`,
  `free_text` (`-m`, `-F` are `shell.GIT_FREE_TEXT_OPTIONS`), `config_keys` and `git_dir`;
  `READ_VERBS` for `git-read`; `Segment.inner` walked by the new `sh.walk`. No second reader of git
  or of shell text is written. `wr.write_targets` reads `rm`, `git rm`, `truncate` and `cp` (trunk
  `writes.py` 35 and 166), as the state-file codes need. The statements of `R/merge_guard.py` named
  for the hunk exist at the trunk (lines 326, 327, 1247, 1250, 1358).
- `origin-verdict`'s hook-core hunks fit the trunk. `EventSpec` takes the new row. `_wire_entry`
  gives a non-`PreToolUse` event its fixed matcher, and `Workflow` is an atom. `test_shape`'s
  `expected` dict and `test_all_names_exist` are the only wiring-test lines that change. Nothing at
  the trunk pins seven events or names `PostToolUse`. `_LOCKED_HOOK_RULES`,
  `_apply_hook_rules`' `isinstance(table, dict)` test, `callers.caller`'s `answer` and
  `lifecycle_log._end_of_session` exist as cited. A case file with no `[[case]]` table is read
  without error by both shared loaders (`table.get("case", [])`).
- The run-command list against the other groups: every `pipeline` or `measure` command that wave 3
  adds takes `--run` (`gate sweep`, `gate release`, `story new-fix`). `idea register` and
  `discover collect` are on `RUN_COMMANDS`, as `wf-spike-discover` expects.
- `spike-walled` against `walls-read`, `spike-bounds` and `registers-spikes`: `read_targets`,
  `search_root`, `own_roots`, `linked_worktree_of` and `asker_types` are used as promised. A sealed
  entry keeps every key that spike-bounds' runner path and the carrier read. `covering_classes` reads
  the first glob alternative only, so `list spike-ledger-entry` stays `["spikes"]` and
  `test_policy.py` is untouched. `_spikes` matches no cycle id, and the `holdout-evaluation` glob
  (`<cycle>/<unit>-<n>.json`) does not match `SP-<NNN>.md`.
- The corpus: the eight new `rules-bash` entries pass under the other two units' rules. The
  `seam-2-*` entries that carry `--run` are acceptance calls; with no transcript they end at row 2
  (`platform_unrecognised`) without a wait, so `RN::test_corpus` holds. (U5's "the corpus: not
  judged" should read "judged, never waiting".)

## Building in parallel, and in order

Inside the group no unit calls another, and no statement is shared.

- **At the same time:** `rules-bash`, `origin-verdict` and `spike-walled`. `rules-bash` and
  `origin-verdict` meet only in `H/registry.py` and in the generated `hooks.json`. `rules-bash`'s
  rows sit at the end marker; `origin-verdict`'s row sits above `step-results`, and its `EVENTS`
  hunk lies outside the markers (WG3-rules-1). They land in either order, and the second runs
  `tools/build.py` after its sync. `spike-walled` shares no file with either.
- **In order, across groups** (for the close):
  - `wf-spike-discover` After `spike-walled`: WSD-1 is fixed in `S/spikes.py` (WG3-rules-3).
  - `rules-bash` and `flags-story`, one After the other: adjacent statements of `secrets.check`
    (WG3-rules-10).
  - `team-harness` and `origin-verdict`: either order once `write_marker` reads `origin` by
    `getattr` (WG3-rules-2).
  - `delivery-governed` grants `rules-bash`'s hunk in `D/host.py`. No order is needed.
