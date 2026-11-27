# Wave 3, group Rules: what was done with each finding of `REVIEW-rules.md`

Written by the group's integrator on 2026-11-27. Only the three plans (`rules-bash`,
`origin-verdict`, `spike-walled`) and this file were changed. Each plan is under 28,000 bytes
(27,971, 27,946 and 27,970) and keeps its eight sections. Code read: trunk `8e1bbf81`; the
worktree of `delivery-pr` was read as evidence of its promise, never as the base.

The plans cite this file as `RES`. Sections 4 to 6 hold quoted texts, commands and lists that were
moved out of the plans, unchanged, to keep them under the cap: a builder reads the section of its
unit with its plan, and where a plan says `RES` ("Facts"), the text here is part of that plan.
"The close" names what `ORDER.md`, `paths.txt`, `../ORDER.md`, `../SHARED-FILES.md`,
`../additive-files.txt`, the ledger or another group's plan must still receive: the integrator may
not write those. Paths are abbreviated as in `../ORDER.md`.

## 1. Where the plans differ from the review's proposal, or choose between its options

1. **WG3-rules-9, the second option.** `R/secrets.py` keeps its host-tool rows (`gh auth token`,
   `gh auth status` with `--show-token` or `-t`) and its fix line. `rules-bash`'s
   `Th::tool_named_once` exempts that file by name, and the outcome text of `D33-18` names the
   remainder for `close-out`. Reasons: the rows are a fail-closed gate's, written by another unit
   that is not built yet; a third hunk there would widen the meeting with `flags-story`; 1.0
   serves one host, so the remainder costs nothing a user sees. Seen in `delivery-pr`'s worktree:
   `th::tool_named_once` matches the quoted word `gh` (`["']gh["']`) in every `.py` of the
   plugin but `host.py` and `merge_guard.py`, so message texts and the family name `gh-pr` are
   not counted, and a `"gh"` literal in `secrets.py` is.
2. **WG3-rules-11, the second option.** `auto-allow` keeps `FAMILY` and its core form as built;
   `Tf::ties` holds `AA.FAMILY[v]` to `FM.family` of `git v` for each key, and the extended form
   asks `FM.family` and `FM.granted`. No statement of `auto-allow`'s core form changes and no
   shared name of wave 1 is removed.
3. **WG3-rules-5, one clause more than proposed.** Step 4 also blocks a target at or above
   `<root>/.claude/worktrees`. Measured (section 4, M4): when `.claude/` is ignored, git lists
   nothing for it, so neither `paths.linked_worktree_of` (which answers for a path inside a
   worktree, not above one) nor step 7 would stop `rm -rf .claude`.
4. **WG3-rules-10: `rules-bash` first.** `flags-story` is the second of the two in
   `R/secrets.py` and is cut After `rules-bash`. Both stand on a critical chain (`../ORDER.md` 8,
   chains 4 and 5); the Rules chain is the one "made of the slowest kind of unit", so it does not
   wait. `R/secrets.py` is not built yet: if the built `check` leaves an untouched line between
   the top of its `Bash` path, where `flags-story` adds its call, and the `for` of the segment
   loop, which `rules-bash` rewrites, the close may drop the order and name the two anchors in
   `paths.txt` instead.
5. **Test names are written short** in `rules-bash` and `origin-verdict` (`Tf::ties` is
   `test_ties` of that file; `J::wait` is `test_wait`), as `spike-walled` and the State group
   already write them. Each plan says so where it names its test files. Tests of other units keep
   their full names.

## 2. The findings

| Id | Outcome | What was done; what the close carries |
|---|---|---|
| WG3-rules-1 | fixed | `origin-verdict` section 2 names its two hunks of `H/registry.py` apart: the `EVENTS` row (hook core, outside the row markers, no additive line) and the rule row, "inserted directly above the `step-results` row". D2 gives the reason (`PreToolUse` rules run in table order) and says `LW::row` and `RN::order` hold the place after a sync too. Section 8 makes OV-1 in the spec a condition of the cut; OV-4 hands `lint-close` and the close the exception. `rules-bash` keeps its two rows before `# <<< rules` and says so in its section 4. The close: the two sentences of 3.3 below; two `origin-verdict hunk` lines for the file |
| WG3-rules-2 | fixed | `origin-verdict`: in `write_marker`, `origin = getattr(ctx, "origin", None)`, written when it is not `None`; `CA::stand_in` runs a four-field stand-in and finds no `origin` key (break: read `ctx.origin`). `RESOLUTIONS-gates.md` Q13 has `harness.marker` build the real `Ctx`, so only the trunk's `U/state_fixtures.py::caller_marker` rests on this; that fixture gets no hunk. The close: tell `team-harness` both forms of its marker work, in either landing order |
| WG3-rules-3 | fixed | `spike-walled` D10 takes WSD-1 in its own file: `_attach` adds `if agent_id: entry["agent"] = agent_id` (a row of the changed-statements table of its section 2; held by `named::test_create_attach`). The creator's session line is written at the creation, so `_owns` still finds it. `spike_entry`, hook-core's carrier (P15), `spike-bounds`' `runner_entry` and `_owns` then find the attached runner with no hunk in the hook core. `w::attached` goes through `run_hook`, the real carrier and `write-scopes`, for a named spike walled and not. SW-4 is withdrawn as a finding. This is promise S3 of `RESOLUTIONS-workflows.md` in its first form. The close: list S3 as provided by `spike-walled`; `wf-spike-discover` After `spike-walled`, the content of its cross test going into `rp::second_session` as its plan says |
| WG3-rules-4 | fixed | `prelude` now builds the label (`RESOLUTIONS-workflows.md` P2: with a step key `spike <n>: <stepKey>`; u10 reads labels). `spike-walled` 1.3 says the step label shows the question until `prelude` lands; its outcome for `P3REQ-09` reads "remainder for B5 (`prelude`): 5, with the step label"; SW-1 is withdrawn. The close: `P3REQ-09` is whole only when both units have landed |
| WG3-rules-5 | fixed | `rules-bash` 3.3: a path's worktree is `PA.linked_worktree_of(p, root)`, else `project.containing_worktree(p, root).path` (steps 4 and 6); step 4 also takes a target at or above `<root>/.claude/worktrees` (1.3 above); in step 7 a listed entry ending `/` is unmeasured (5.1's row). `spike-bounds` 3.4 is in section 4 with its signature, and among the After. `Td::steps` has the three cases from the main checkout; `Tr.bash_project` has a linked worktree `.claude/worktrees/a`. `P3OPS-25` part 3 names it |
| WG3-rules-6 | fixed | `rules-bash` step 7: for a pattern `p` the specs are `:(glob)<t>/**/<p>` and `:(glob)<t>/**/<p>/**` (`icase,glob` for `-iname`; `t` alone if it holds `*`, `?`, `[` or `\`), so the listing and the cap hold only what the delete takes; the `fnmatch` filter stays. Measured: M5 in section 4. `Td::measure_examples`: of 2,001 tracked files the pattern form passes and `rm -rf src` blocks; break: list a pattern's target whole |
| WG3-rules-7 | fixed | `rules-bash` 3.2: the three `ai_attribution` codes have the exact fix "Remove the AI attribution lines (Co-Authored-By, Generated with/by) from the message and commit again."; `Tr::remedies` runs that commit without the lines. RB-4 is reworded and RB-5 added (section 4, "Findings"). The return counts the attribution blocks of the real story run. K1's part is claimed by `skills-control` (`RESOLUTIONS-skills.md`). The close: RB-5 reaches `agents-builders` before it lands, or `close-out` after |
| WG3-rules-8 | fixed | `rules-bash` section 2: hunk (2) replaces the `git` branch of D11's test only; "its branch for a program named `git-credential-*` stays". `Th::secrets` adds `git-credential-osxkeychain get` (block) and `git-cred get` (pass); break: drop the program branch |
| WG3-rules-9 | fixed, the second option | 1.1 above. `rules-bash`: the `SEC` bullet says the host-tool rows stay; `Th::tool_named_once` reads "no file but `HO` and `SEC` names the tool"; `D33-18`'s outcome text ends "for `close-out`: the host-tool rows of `secrets`". The close: that remainder into `close-out`'s list |
| WG3-rules-10 | fixed here; the close writes the order | `rules-bash` section 4: "`flags-story` adds a call beside `SEC`'s hunk (1) and is cut After this unit." The close: `flags-story` After `rules-bash` in `ORDER.md`; `flags-story` N4 changes from "either order" to "second, After `rules-bash`; `check` is read again at the cut"; or the two anchors in `paths.txt`, as 1.4 says |
| WG3-rules-11 | fixed, the second option | 1.2 above. `rules-bash` section 4 ("One home"): the tie in `Tf::ties`; `auto-allow` 3.3's `FAMILY` is among the needs |
| WG3-rules-12 | fixed | `rules-bash` 3.1: the verb is read through `VERBS` and `LISTING` for `why` `""` or `options`. `Tf::family_examples` has `push --bogus` (`options`): `git-push`, which the `family` row blocks for the implementer |
| WG3-rules-13 | needs-a-person | The user's question, through the close (question 2 of `rules-bash`): may an agent type the factory does not list, the platform's `Explore`, `Plan` and `general-purpose` among them, run git's read commands in a factory project? The plan builds the table as it stands: 1.4's `family` row blocks `git log` for the row `other`, with the fix "`other` runs no git command.". A yes is one cell, `commands = ["git-read"]` under `[other]` in `V/policy/walls.toml` (a named hunk for `rules-bash`; the file is `walls-read`'s), and the row moves to "Must pass" |
| WG3-rules-14 | fixed | `spike-walled`: `flags-core` 3.2 is in section 4 with what it adds to `S/artifacts.py`, both functions of 3.3 are read again at the cut, `flags-core` is asked among the After, and `p::identity` asserts `alternate_rels` is `()` for the `flag` kind. `flags-plan` adds `headings` to the same file: another statement |
| WG3-rules-15 | fixed in the plans; one run for the orchestrating session | Each unit returns the median of `TH/test_latency.py` with and without its part. `rules-bash`: `FM.host()` imports on first use. `origin-verdict` 3.3: `SO` imports `OR`, `LN`, `GG` and `WM` where it uses them, so a `Bash` call that is no `vsdd` call returns after `caller.is_vsdd_call` (`RN::lazy`). `spike-walled` D9: the row, then `walled_worktrees`, only then `RD` and the paths. The close: `delivery-governed` keeps `D/__init__.py` free of imports (a docstring at the trunk); the orchestrating session runs `TH/test_latency.py` once on a trunk that holds all three |
| WG3-rules-16 | needs-a-person (the close) | The plans state each need; section 3 below lists the After entries and the hunks for `ORDER.md`, `../ORDER.md` 4 and `paths.txt` |

## 3. For the close

**3.1 After, and the build order.** Inside the group no unit calls another: `rules-bash`,
`origin-verdict` and `spike-walled` are built at the same time and land in any order; the second
of `rules-bash` and `origin-verdict` runs `tools/build.py` after its sync.

| Unit | After (beside what `../ORDER.md` 4 has) | Why |
|---|---|---|
| `rules-bash` | `delivery-pr`, `rules-secrets`, `config-set`, `auto-allow`, `spike-bounds` | `host.MERGE_ARGV`; the hunks in `R/secrets.py`; `attribution`'s three values; `AA.GIT`; `paths.linked_worktree_of` |
| `origin-verdict` | `gate-guard` | `GG.tool_call`, `carries`, `longest_entry`, `runner_write` |
| `spike-walled` | `cycles`, `flags-core` | `CYCLE_ID_RE`; `flags-core`'s hunks in `S/artifacts.py` |
| `flags-story` (State) | `rules-bash` | Adjacent statements of `secrets.check` (WG3-rules-10) |
| `wf-spike-discover` (Workflows) | `spike-walled` | D10 is its WSD-1 (WG3-rules-3) |

`team-harness` and `origin-verdict`: either order (WG3-rules-2).

**3.2 Hunks for `paths.txt`** (files the unit changes and does not own).

- `rules-bash`: `H/registry.py`, two rows before `# <<< rules` (additive). `H/shell.py`: `walk`
  after `parse`, and its name in `__all__`. `D/host.py`: the tables of its 3.5 after `MERGE_ARGV`;
  the owner of `D/` this wave is `delivery-governed`, which does not edit the file and must grant
  the hunk. `R/merge_guard.py`: the six statements of its section 2, and `guarded_branch`.
  `R/secrets.py`: the segment loop of `check`, and the `git` branch of D11's test.
  `R/auto_allow.py`: `GIT_READ` and the extended form. `TH/cases/ordinary-commands.toml`: the
  entries `rules-bash-1` to `-8` (additive). `U/test_delivery_pr_host.py::tool_named_once`: the
  exemption of `merge_guard.py` goes. `TH/test_rules_secrets_*.py`: the T11 rows for a subshell and
  a substitution. `TH/cases/auto-allow.toml`: the row `git-show`. If the user says yes to question
  2: the cell `commands` of `[other]` in `V/policy/walls.toml`.
- `origin-verdict`: the table of its section 2, the registry line as two (the `EVENTS` row, hook
  core; the rule row "directly above the `step-results` row"); `H/model.py`, `H/caller.py`,
  `S/callers.py`, `V/config.py` (`_LOCKED_HOOK_RULES` and D7's branch; `flags-plan` and `prelude`
  change other statements of the file), `R/lifecycle_log.py`,
  `P/schemas/caller-marker.schema.json`, `T/lint/test_hooks_wiring.py`,
  `U/test_state_callers.py::test_caller`.
- `spike-walled`: `S/spikes.py` (its section 2, now with the line in `_attach`),
  `S/artifacts.py`, `R/spike_bounds.py`; the comments of `V/policy/walls.toml` (`team-sync`
  changes `[callers].author` there, and `REVIEW-state.md` names `gate-sweep` too); the cells
  `[spike-ledger-entry].glob` and `.lifecycle` of `V/policy/artifacts.toml` and
  `[holdout-evaluations].writer` of `V/policy/classes.toml`;
  `U/test_registers_spikes_open.py::test_holdout_reader_refused` and the half of
  `TH/test_spike_bounds_seam.py::test_dispatch` that expects `walled_not_built`.

**3.3 The shared-file rule.** In `../SHARED-FILES.md`, the row "Hook rule rows in
`H/registry.py`": after "rows stand in landing order" add "but `script-origin`, which stands
directly above `step-results` (D36-2): the runner runs `PreToolUse` rules in table order, and that
rule sets the verdict `step-results` reads in the same call". In the paragraph on the additive
list: "order carries no meaning, but for that one row of the hook registry". `lint-close` sorts
by `rewrite/spec/tables/rules.toml`, so OV-1's `[rules.script-origin]` above
`[rules.step-results]` must be in the spec before `origin-verdict` is cut.

**3.4 Other groups' plans.**

- `flags-story` (State): N4, as WG3-rules-10 says.
- `delivery-governed` (Gates): grants `rules-bash`'s hunk in `D/host.py`; `D/__init__.py` stays
  free of imports.
- `wf-spike-discover`, `prelude` (Workflows): S3 is `spike-walled` D10; the label is P2.
- `skills-control` (Skills): RB-4, K1's part, as `RESOLUTIONS-skills.md` has it.
- `survey-build`, `gate-sweep`: a walk of `.factory/holdout/evaluations/*` takes only names that
  match `CYCLE_ID_RE`; `_spikes` is none (`spike-walled`, section 4).
- `lint-close`: OV-4. `close-out`: the host-tool rows of `secrets` (`D33-18`), OV-5.

**3.5 The ledger.** `D33-18`: the remainder for `close-out` (1.1). RB-5 for A4 and A5 (section 4).
WSD-1 and SW-4 are one entry, built by `spike-walled`. `P3REQ-09`: parts 2 to 4 `spike-walled`,
part 5 with the label `prelude`.

**3.6 Questions.** For the user: `rules-bash` 1 (`gh auth status` for a caller holding
`git-read`) and 2 (WG3-rules-13); `origin-verdict` Q2 (D5 adds a state and `SessionStart` to the
rule); `spike-walled` 2 (a walled finding returned on a command the runner types). Probes:
`origin-verdict` Q1 (the `began` line before the in-flight step's next call); `spike-walled` 1
(`Grep` from the project root into a kept worktree).

## 4. For `rules-bash`

### Facts

git 2.50.1 (Apple Git-155), in a scratch directory outside the repository; the parser from an
archive of the trunk's `py/`, run with `python3 -I -B`. The builder measures each again (step 1).

- **M1.** `shell.parse(text, "/tmp")`, the program and `args` of each segment. For
  `git commit -m "$(cat <<'EOF'\nsubject\n\nbody line\nEOF\n)"` it printed
  `'git' ('commit', '-m', "$(cat <<'EOF'\nsubject\n\nbody line\nEOF\n)")`; for
  `git commit -F - <<'EOF'\nsubject\nEOF\n` it printed `'git' ('commit', '-F', '-')`.
- **M2** (the planner's measurement, not run again here). `forms_of`: `src` is `unclassified`,
  `src/_` is `source`, `<root>/.factory` has region `state`.
- **M3.** In a repository whose `.gitignore` holds `target/`, with `target/o.bin` and an
  untracked `sp ace é/b.PYC`:
  `git ls-files -z --cached --others --exclude-standard -- target nosuch "sp ace é"` printed the
  one entry `sp ace é/b.PYC`, NUL-ended and unquoted, exit 0; `-- /etc` printed
  `fatal: /etc: '/etc' is outside repository at '<the repository>'`, exit 128. The paths are
  relative to the directory the command runs in (the planner ran it at the worktree's root).
- **M4.** `git worktree add -q .claude/worktrees/agent-1 -b wt1`, then an untracked
  `.claude/worktrees/agent-1/src/new.py`. From the main checkout,
  `git ls-files -z --cached --others --exclude-standard -- .claude/worktrees/agent-1` printed the
  one entry `.claude/worktrees/agent-1/`, exit 0; `-- .claude` printed the same entry; with
  `.claude/` in `.git/info/exclude`, `-- .claude` printed nothing. Run inside the linked
  worktree, `-- .` printed `src/new.py` and `src/a.py`.
- **M5.** With `src/pkg/a.pyc`, `src/pkg/__pycache__/{a.cpython.pyc,keep.txt}`, `top.pyc`,
  `sp ace é/b.PYC`, `src/Deep/__PyCache__/z.txt` and `src/pkg/we[i]rd.pyc`, all untracked:
  `-- ':(glob)**/*.pyc'` printed the four `.pyc` files of every depth, `top.pyc` among them;
  `-- ':(glob)src/**/*.pyc'` the three under `src`; `-- ':(glob)**/__pycache__'` nothing;
  `-- ':(glob)**/__pycache__/**'` the two files under that directory;
  `-- ':(icase,glob)**/*.pyc' ':(icase,glob)**/__pycache__/**'` also `sp ace é/b.PYC` and
  `src/Deep/__PyCache__/z.txt`; the absolute form `:(glob)<repository>/src/**/*.pyc` the same
  three as the relative one; a plain target beside two glob specs in one call was listed with
  them. `-- ':(glob)d[1]/**/*.pyc'` printed `d1/q.pyc` and not `d[1]/sub/q.pyc`: a `[` in the
  target is read as a glob, which is why such a target is listed whole. In a repository of 2,001
  tracked `src/f<n>.py` and one `src/a.pyc`, the two pattern specs listed 1 path and `-- src`
  listed 2,002.

### Spec text

- **The limit,** for a section "Limit" of `rules/bash-destructive.md` and of `rules/bash-git.md`:
  "The rule blocks what it reads: a command called by its own name with literal words. A script,
  an interpreter, an alias, an unknown wrapper or a path held in a variable is not read, and
  nothing else measures these actions: commit work before a risky command."
- `rules/bash-destructive.md`: the recursive bullet says what steps 3 to 7 of 3.3 say, and ends
  "What git ignores is build output and may go."
- `rules/bash-git.md`: "`--force`, `-f` and a `+<refspec>`; `--force-with-lease` passes here, and
  a push onto the integration or release branch is [[rule:merge-guard]]'s"; "`attribution` is
  `block` (the default), `advise` or `off`, for this check alone" (`CS-F3`).
- `tables/command-families.toml`: "`hooks/families.py` classifies" in place of the sentence that
  names `shell.py`.
- `rules/secrets.md`: the limit sentence loses "A subshell, a substitution" and gains "What a
  segment runs inside itself is read where the parser reads it".

### Findings

- **RB-1** (H5). In `SP/rules/merge-guard.md`, "runs `gh pr merge`" becomes "runs the host tool's
  merge command (`host.MERGE_ARGV`)".
- **RB-2** (H6). In `SP/rules/auto-allow.md`, after "the `git-read` family": "of git; the host
  tool's read commands meet the prompt".
- **RB-3** (H2). The open list of the plan's 5.4.
- **RB-4** (K1, T1, A1). The project's settings (the two `attribution` keys empty, platform item
  93) remove the platform's own trailer. The model may still type a "Generated with Claude Code"
  line of its own, which `bash-git` refuses under `attribution = "block"` with the fix line of
  3.2. K1: `setup`'s offer says what a no costs. T1: the doctor's row for the setting says the
  same. A1: a method names only git commands of its agent's families.
- **RB-5** (A4, A5). The commit sentence of the builder methods (`P/methods/tdd.md`, "Git writes:
  ...") gains "with no attribution line".

### Before the cut

The six providers are on the trunk, and the plan is corrected for: `GitCall`'s fields and its
`why` names; the statements of `R/merge_guard.py` and `R/secrets.py` as `rules-order` and
`rules-secrets` left them; `AA`'s tables and `FAMILY`; `paths.linked_worktree_of` as built; what
`th::tool_named_once` matches (1.1 above: if it had counted the family name `gh-pr`, that name
would come from a new `HO.PULL_FAMILY`), and which exemption it gives `secrets.py`; the corpus
entries and case tables the wave added; where `flags-story` will put its call in `check`.

## 5. For `origin-verdict`

### OV-1

For H1 and B4b, the spec pass before the cut. `tables/event-types.toml`: `workflow.launched` = "a
`Workflow` launch was recorded (extra: run, workflow, resume, keys)", `workflow.launch_unread` =
"a launch could not be read, or its line not written (extra: reason)"; `session.end` gains
`launches_pruned`. `tables/events.toml`: a `PostToolUse` row (`^Workflow$`, notify, 5,
`["script-origin"]`), eight events, `PostToolUse` out of the unwired list. `tables/rules.toml`:
`[rules.script-origin]` before `[rules.step-results]`, as the row of the plan's 3.3 (result
"None", relax "Locked", fail "open"). 18 rules in `overview.md` and `topics/hook-runner.md`; eight
events there and in `topics/hook-wiring.md`. `topics/rule-model.md`: the rule's two writes.
`schemas/caller-marker.schema.json`: the property of the plan's 3.4.

### D5

`told`, for `[state.session_cleared]` of `tables/script-origin-codes.toml`: "This session was
cleared with /clear while this workflow run was going. The factory does not carry a run across a
clear."

## 6. For `spike-walled`

### Facts

The base's `py/` by `git archive` into `mktemp -d`, `python3 -B`; the planner's measurements, as
its plan held them.

1. `kind_of("<WAL>/SP-001.md")` printed `_unknown`; with section 2's cell, the kind, and
   `check_text` answered `id_mismatch` ("... belongs at .factory/spikes/SP-001.md, not ..."). No
   other kind with an `id` cell has two alternatives;
   `dataclasses.replace(kind, raw_glob=<second>).expected_rel("SP-1000")` printed the `WAL` path.
2. `classes_of` of that path: `('holdout-evaluations', 'holdout')`. `[a-z0-9][a-z0-9.-]{1,39}`
   does not match `_spikes`; it matches `spikes`.
3. With the cell changed: `catalogue.entries` listed both places; `links(root, "SP-002")` gave no
   target and `omitted: 1`, the target with the flag; `path_for("SP-002")` the `PUB` path; the
   index cache held the walled file's frontmatter.

Read at the trunk for D10 (`S/spikes.py`): the creating open writes the session line
`{at, run, agent}` of the creator; `_attach` replaces the attaching agent's own line and adds it
last; `_owns` answers for the entry's `agent` and for every session agent; `spike_entry` takes
the newest entry whose `agent` is the caller's id, else the newest open one at the caller's
worktree. The file keeps the last ten session lines, so a creator loses `_owns` only after ten
other agents attached.

### Spec text

- **The limit,** for "Containment" of `SP/rules/spike-bounds.md`: "A caller denied `holdout` may
  not open a path in the worktree a walled spike's entry records: a file tool's path, a `Grep` or
  `Glob` root, a path a `Bash` command names, or the worktree's own path written in it. The
  spike's own runners are the exception. What reaches it another way passes: a search from above
  it (add `.claude/worktrees/` to `.git/info/exclude` to keep `Grep` out of a kept platform
  worktree), git's reading of its branch, a variable, a script, a browser tool. A story or
  integration worktree is never walled."
- **The comments of `V/policy/walls.toml`.** Under the coverage note: "A row that denies `holdout`
  is also kept out of the worktree a walled spike's ledger entry records (rule spike-bounds)." At
  `[reveals]`: "A walled spike's entry is listed by its id and path: the entry stays `spikes`."

### Findings

- **SW-2** (S1). `.factory/local/index.json`, class `local`, caches every artifact's frontmatter,
  a hidden scenario's `title` too; it leaves out that of a file in `holdout`.
- **SW-3** (no package). `SP/topics/{spikes,walled-findings,information-walls}.md` and
  `[rules.spike-bounds]` of `SP/tables/rules.toml` take the quoted sentences of the plan's
  section 5.
- **SW-5** (H8, S6). The open list of the plan's 5.4.
- **SW-6** (S1). `.claude/worktrees/` in `mount.ensure_excludes`.
- SW-1 is withdrawn: `prelude` builds the label. SW-4 is withdrawn: D10 builds it.
