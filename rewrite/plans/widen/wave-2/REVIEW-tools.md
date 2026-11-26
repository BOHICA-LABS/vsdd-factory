# Seam review: wave 2, planning group "tools"

Units: `doctor` (T1), `lint` (B6, B0, B1, B2), `origin-manifest` (P1). Plans read in full:
`wave-2/{doctor,lint,origin-manifest}.md`. Read with them: `../SHARED-FILES.md`, `../ORDER.md` sections
1 to 8, `wave-2/ORDER.md` (`wave-2/paths.txt` does not exist yet), `../additive-files.txt`,
`../ORCHESTRATION.md` 3, `../REVIEW-CHECKLIST.md`, `rewrite/tools/{unit.sh,resolve_generated.py}`, the
wave 1 promises the three cite (`wave-1/{session-rules,init-detect,export,gate-guard,ci}.md`,
`wave-1/ORDER.md` 9), and the plans of the other groups where a seam crosses this one: `delivery-pr`,
`team-core`, `config-set`, `hook-core`, `jobs-rest` and the six `agents-*`. Spec read:
`commands/doctor.md`, `packaging/{workflow-manifest,check-command,build-step}.md`,
`tables/{lint-checks,script-origin-proof-checks,script-origin-checks}.toml`, the ledger entries of T1.

Code read at the trunk commit `f8db295b` (`git show <commit>:<path>`) and at `widen/seam-1`
(`49c010cb`, the worktree `U/seam-1`): `tools/{build,check}.py`, `C/dispatch.py`, `V/config.py`,
`V/events.py`, `S/{callers,mount,worktrees,commits}.py`, `G/{junit,gatelib}.py`, `H/registry.py`,
`P/hooks/hooks.json`, `P/.claude-plugin/plugin.json`, `T/lint/{test_build,test_hooks_wiring,
test_check,test_agent_files,test_roster_lint}.py`, `U/test_policy.py`, `next/pyproject.toml`. Two
read-only measurements at seam 1: `ruff check --no-cache --output-format json .` (53 findings, by
file and code) and the registered command keys (14). The checkout's uncommitted files were read only
to see what the slice is still changing (`WF/story.js` and `T/lint/test_story_workflow.py` are
untracked there, `workflow-lib/prelude.js` modified).

Paths as in `../ORDER.md`; `DR` = `V/doctor`, `MF` = `H/workflow-scripts.toml`, `AF` =
`T/lint/test_agent_files.py`, `DD` = `next/tests/doubles/gh` (a directory, by `delivery-pr` 2).

## Verdict

The three units write disjoint files and none edits a file another of the three owns, except the one
row `origin-manifest` adds to `doctor`'s table. They fit together once that row has one owner and one
form: today each plan hands the row (and decision D36-14's command-level cases) to the other in the
order in which the two may well be cut, and the row form the two plans describe differ in status,
line id, JSON shape and environment. No blocker; nine majors and sixteen minors.

Of the majors, three are inside the group (the row's owner, its form, and the ownership of
`tools/build.py` against `prelude`), two are about generated or tolerated text that would stop
syncs or turn `static` red for units that did nothing wrong (`MF` is not wholly generated for
`resolve_generated.py`; `RUFF_KNOWN` counts over all of `next/`, tests included), one is a lint that
silently skips a new shipped shell script (`shim.sh`), and three cross into other groups: `doctor`
against `delivery-pr`'s host module and double as that plan now gives them, two homes for "the
remote of a branch" (`team-core`, `delivery-pr`), and what the six agent units ask of `lint` (or
seam 2) in `AF`, which `lint`'s plan does not hold.

## Findings

### WG2-tools-1 (major): the O-INSTALL row has no owner in one of the two possible orders

Plans: `doctor`, `origin-manifest`.

`doctor` 1.3 gives "O-INSTALL, O-REPORT lines" to `origin-manifest` and `origin-report`, and its 6
leaves `D36-14` as "remainder for P1 and P5: their rows and cases". `origin-manifest` 4.2 and 1.3 write
the row and T24 "only when `doctor` is on its base; otherwise both go to `doctor` with 3.1 as the
promise, and `doctor` writes `X/test_origin_manifest__doctor.py`", and its 6 says "`D36-14` is
`doctor`'s" (its cases at the command). `ORDER.md` puts no After between them: `doctor` waits for
`session-rules`, `init-detect`, `export` and `delivery-pr`; `origin-manifest` waits for the first real
run. Either can be cut first. If `origin-manifest` is, the row lands on a `doctor` plan that has no
row, no module for it, no case and no cross test, and `D36-14`'s eight cases through `vsdd doctor`
(a script that matches, differs, is missing, is not in the manifest; the manifest missing with
`doctor` running to its end; the wire absent; the newer Claude Code; the variable set) are built by
neither. The spec wants `doctor` to print these lines (O-INSTALL `runs`: "it takes the function when
package T1 is built"; `commands/doctor.md`, "Shipped scripts only").

Resolution: one owner, fixed in `wave-2/ORDER.md` section 6 as a Row with After. `origin-manifest`
gets `doctor` in its After (`doctor` waits on no first run, so it is normally on the stack long
before; `origin-manifest` is on chain 6 and loses nothing unless `delivery-pr` runs late). The row,
its module (WG2-tools-2) and all eight `D36-14` cases through `vsdd doctor` are `origin-manifest`'s
(T24 widened to the eight; through the real `doctor`, so no cross test). If `doctor` is still not
stacked when the rest of `origin-manifest` is done, the row and the eight cases go to `origin-report`
(4), which has both below it through its After chain, never back to `doctor`. Correct `doctor` 1.3
and 6 (`D36-14`: "Built here: the table, the row form, `claude_version`; remainder for P1: the
O-INSTALL row and its cases; for P5: O-REPORT") and `origin-manifest` 1.3, 4.2 and 6.

### WG2-tools-2 (major): the row form `origin-manifest` proposes is not `doctor`'s

Plans: `origin-manifest`, `doctor`.

`origin-manifest` 3.3: the row "prints each `text`, those with `warn` among its warnings ... under
`--json` a line is `{subject, state, text}`", calling `install_report(..., environ=os.environ)` with
"the string doctor read". `doctor` 3.2: a row is `Check(id, section, run="pkg.module:function",
needs)`, its function `(env) -> Iterable[Line(id, status, summary, fix, data)]`, `status` in
`STATUSES`, each id the row's or `<row id>.<x>`; `checks` entries in JSON are `{id, section, status,
summary, fix, data}`; a line with an unknown status or a foreign id becomes one `fail` line (5.1),
which gives exit 1. Unsettled between the two:

- `InstallLine` carries only `warn: bool`, so `claude-code: unmeasured` and every `unreadable` line
  would be counted as `warn`, although `doctor` D1 prints `unmeasured` apart and never as a pass.
- The line id. A subject is `script:<name>`; `doctor` states no id grammar, and an id it rejects
  turns a warning into a `fail` line that changes the exit status, which O-INSTALL forbids.
- The adapter has no home. `run` cannot name `install_report` (wrong signature); putting the adapter
  in `H/workflow_manifest.py` would make the hooks package import `doctor`'s `Line`; `origin-manifest`
  lists no file under `DR/` ("the exact file and row form are `doctor`'s plan's").
- `os.environ` against `env.environ`: `doctor`'s tests run in process through
  `_doctor_support.doctor(root, *args, environ, ...)`, so `D36-14`'s case "the variable set in
  `doctor`'s own environment" would not see the test's environment.
- `claude_version` is a dict in `doctor` 3.3; the row wants a string.

Resolution, written into `wave-2/ORDER.md` as the row's promise: `doctor` 3.2 states the id grammar
(`<row id>` or `<row id>.<x>`, `x` matching `[a-z0-9][a-z0-9.-]*`). The row is `Check("origin.install",
"origin", "vsdd.doctor.checks_origin:install", needs="none")` in a new `DR/checks_origin.py`, owned by
the row's unit (paths.txt). Its lines: id `origin.install.manifest`, `origin.install.script.<name>`,
`origin.install.wire`, `origin.install.claude-code`, `origin.install.session-records`; status `ok` for
`matches`, `unmeasured` for the states `unmeasured` and `unreadable`, `warn` for the rest; `summary`
the text; `fix` empty (the text ends in `FIX`); `data` `{subject, state}`. It calls
`install_report(env.plugin_root, claude_version=checks_machine.claude_version(env.environ)["version"],
tested_through="", environ=env.environ)`. `origin-manifest` 3.3 drops its own JSON shape.

### WG2-tools-3 (major): `doctor`'s hunks do not fit `delivery-pr`'s host module and double as planned

Plans: `doctor`, `delivery-pr` (Gates group).

`doctor` planned against the spec because `delivery-pr`'s plan was not visible. Against that plan
(3.4 to 3.6, D3, D10):

- The double is a directory: `DD/gh` (sh) execs `DD/gh_double.py`, whose `HANDLERS` dict has a row
  per command form; state is `state.json` under `$GH_DOUBLE_STATE`, written under a file lock, and a
  test scripts it through `DD/control.py`. `doctor`'s hunk "answers `api -i <path>` from a table the
  test writes", in "`next/tests/doubles/gh`", must be a `HANDLERS` row `("api",)` and a control
  function (for example `control.set_api(dir, answers)`), in `DD/gh_double.py` and `DD/control.py`.
- `plain_run(cwd, *, timeout=20.0)` takes no environment. `doctor`'s `tool_status(root, *, environ)`
  and `protection(...)` start `gh` with the test's `PATH` and `GH_DOUBLE_STATE` and want
  `GH_PROMPT_DISABLED=1` and 10 s: the hunk needs an `env` keyword on `plain_run` (a changed promise in
  `delivery-pr`'s file) or its own runner inside `host.py`.
- `serves(address) -> Repo | None` (not `bool`), and the address must be the configured one,
  `remote.address(root, remote)` (`delivery-pr` D3), not git's rewritten one.
- `remote_of` is only "asked for in the return, not taken" by `delivery-pr` (a hunk in
  `S/worktrees.py`); it raises `WorktreeError` for no remote and for two remotes without upstream
  alike, while `doctor` has the one reason `no_remote` (see WG2-tools-4).
- Every host function raises `HostError(code ∈ missing, login, failed, unreadable, timeout)`;
  `doctor` must map the codes to its reasons (`tool_missing`, `not_logged_in`, `answer_unreadable`,
  `no_answer`) and catch nothing broader.
- `th::tool_named_once` scans every `P/py/vsdd/**/*.py` for the tool's name. `doctor`'s texts ("`gh` is
  missing or not logged in", the `machine.host-tool` line) must take the name from `host.py`
  (`tool_status()["tool"]`, `HostError.message`), never write `gh` in `DR/`.
- `delivery-pr` 1.3 expects "one function (3.4) and one handler row (3.6)"; `doctor` adds
  `tool_status`, `protection` and maybe `_ask`.

Resolution: correct `doctor` 3.4, 4 and 7 (`td`) to these names now rather than at the cut; paths.txt
names `D/host.py` (the two functions, `plain_run`'s keyword), `DD/gh_double.py` (one row) and
`DD/control.py` (one function) as `doctor`'s hunks; `delivery-pr` 1.3 says "two functions and one
handler row".

### WG2-tools-4 (major): two homes for "the remote of a branch"

Plans: `doctor`, `delivery-pr`, `team-core`.

`team-core` 3.3 builds `vsdd.state.remotes.branch_remote(root, branch) -> Choice` ("the home of
T-REMOTE's choice": `upstream`, `single`, `ambiguous`, `none`, `other_ref`, `no_remote`), as
`wave-1/ORDER.md` 9 hands it "one reading of the remote". `delivery-pr` D10 adds
`worktrees.remote_of(root, branch) -> str` beside the private `_remote_head` for the same rule, and
says "if `team-core`'s reading of the remote covers a product branch, `remote_of` is that function";
`branch_remote` does cover it (its `upstream-target` line reads `branches.integration`). `doctor` D10
needs the integration branch's remote "found as delivery finds it" and names `remote_of`.

Resolution: the close picks one home, `remotes.branch_remote`, and `delivery-pr`'s `remote_of`
becomes a thin wrapper over it (or is dropped; `tu::remote_tie` then ties `_remote_head` to
`branch_remote`). `doctor` reads `branch_remote(root, branches.integration)`: `.ok` gives the remote;
`none` and `no_remote` give `no_remote`; `ambiguous` and `other_ref` a new reason `remote_ambiguous`
(also `unmeasured`). That puts `team-core` in `doctor`'s After (cheap: it is a chain-1 unit, built
early).

### WG2-tools-5 (major): `RUFF_KNOWN` over all of `next/` turns `static` red for units that did nothing

Plans: `lint`, and every unit stacked above it.

`lint` D2 runs ruff over `.` from `next/` and tolerates, per file and code, the count at its base;
"any other finding fails". At seam 1 ruff finds 53: 9 in shipped Python (8 files), 44 in tests and
`tools/build.py` (measured here). Among the tolerated files: `U/test_sample_runner.py`, which the slice
is changing in the main checkout now; `U/test_policy.py` (hunks from `lint`, `flags-core`, `importer`);
`U/test_config_keys.py` (`config-set`); `U/test_init.py` (`team-core`'s `cmd_init` hunk); `tools/build.py`
(`origin-manifest`); `H/writes.py`, `R/step_results.py` (`rules-order`). A count that rises in any of
them, by the slice on a replay or by a unit placed below `lint` in the stack, makes `lint`'s T4 and
`check.py static` red at `lint`'s level and every level above, a fix round in `lint` each time. A unit
above `lint` whose own files have any ruff finding fails `static` too, and no other plan of the wave
says to run ruff (`REVIEW-CHECKLIST.md` 3 runs only `F821,F822`). L-PY (`tables/lint-checks.toml`)
scopes "ruff is clean" to shipped Python.

Resolution: ruff runs over `plugins/vsdd-factory/py` (and `tools/`, which only `lint`, seam 2 and
`origin-manifest` touch), L-PY's scope; the table then holds nine entries in eight shipped files, none
fenced. `wave-2/ORDER.md` states for every plan: no ruff finding (the default set) in a file the unit
creates, and none added in a file it edits; `REVIEW-CHECKLIST.md` 3 runs the default set over the
unit's files.

### WG2-tools-6 (major): the manifest is generated text that `unit.sh sync` would stop on

Plans: `origin-manifest`; the orchestrating session's tools.

`rewrite/tools/resolve_generated.py` has `WHOLLY_GENERATED = [".../hooks/hooks.json"]`; anything else
that conflicts in a rebase is a "real conflict" and the sync stops. `MF` changes whenever a byte of
any `WF/*.js` changes: every restamp after `prelude.js` changes (its schema literals when a unit adds a
schema of `LITERAL_NAMES`, its roster tables), and every workflow unit of wave 3 (`story-rest`,
`wf-spike-discover`, `wf-spec`, `wf-plan`, `wf-ingest`) adds or edits a script, each writing a line of
`MF` at the same place. Once `origin-manifest` is stacked, nearly every pair of such units conflicts in
`MF`. `origin-manifest` asks only for the `SHARED-FILES.md` row.

Resolution: before `origin-manifest` is stacked, the orchestrating session adds
`next/plugins/vsdd-factory/py/vsdd/hooks/workflow-scripts.toml` to `WHOLLY_GENERATED` (in
`rewrite/tools/` and `proto/`) and to the "Generated text" row of `SHARED-FILES.md`; `build_generated`
then rewrites it after each sync.

### WG2-tools-7 (major): `tools/build.py` belongs to `prelude`, which can be cut before `origin-manifest`

Plans: `origin-manifest`; `prelude` (3).

`SHARED-FILES.md`: hand-written `tools/build.py` is `prelude`'s (3), "before it the slice's steps 5
and 6, and seam 2 for the name sets; after it nobody". `ORDER.md`'s wave 2 row gives `origin-manifest`
"one product in `tools/build.py`", and its plan adds three functions, three statements in `build()` and
docstring item 6. `prelude`'s After is "-" (wave 3 table); it and `origin-manifest` both wait for the
first real run, so `prelude` can be cut from a stack top without `origin-manifest` and rewrite
`build()` around the hunk, a conflict or a rebuild on replay.

Resolution: `SHARED-FILES.md`'s row gains "`origin-manifest` (2): the manifest product (its functions,
three statements of `build()`, docstring item 6)"; `ORDER.md` gives `prelude` `origin-manifest` in its
After (chain 6 holds `origin-manifest`; `prelude` is on no chain).

### WG2-tools-8 (major): what the agent units ask of `AF` is not in `lint`'s plan

Plans: `lint`; `agents-product`, `-analysis`, `-architect`, `-builders`, `-support`, `-reviewers`.

`AF` is `lint`'s (`SHARED-FILES.md`), seam 2 makes its method table the whole of `methods.toml`. The
agent plans need, below them, from "seam 2 or `lint`" (their N1): `AGENT_METHODS` and
`AGENT_TOOL_SETS` for all 20 agents with no `KeyError` (product, analysis, architect, reviewers); the
`listed_methods` pattern `[a-z-]+` widened to `[a-z0-9-]+`, which `agents-builders` writes as its own
"asked for" hunk in `lint`'s file; the rows of `agents-builders` 3.1 in `METHOD_GATE`, `METHOD_DATA`,
`BUILDER_METHODS`; `agents-support` 3.5's `SUPPORT_METHODS`; public names for `af._section` and
`test_roster_lint._grant_parts` (`agents-architect` AA-5, `agents-builders` N1). `lint` D13 offers only
`AGENT_TOOL_SETS` and two derived predicates (E3, E4), "unless the close gives them to seam 2", and
publishes other names (`parse_frontmatter`, `hand_written_region`, `strip_comments_and_strings`). If
`lint` takes N1 as planned, the six agent units wait for `lint`, which waits for seven other units, and
still lack what they listed; if `agents-builders` keeps its hunk, two units edit `AF`.

Resolution: the close gives all of N1 to seam 2 (mechanical: the 20 rows of `topics/tool-sets.md`, the
rows the agent plans give in their sections 3, the pattern, the two public names), so the agent units
need no After on `lint`; `lint` drops E3 and E4 and keeps E1 and E2. If seam 2 cannot take the rows of
plans, `lint` takes them and the six agent units get `lint` in their After in `ORDER.md`.

### WG2-tools-9 (major): L-SH looks at three files; `doctor`'s shim is never linted

Plans: `lint`, `doctor`.

`check.py`'s `shell_sources()` is the literal `[py/launch.sh, py/find-root.sh, bin/vsdd]` and L-SH's
`what` names those three; `lint` leaves both as built. `doctor` ships `DR/shim.sh`, POSIX `sh`, copied
to `~/.local/bin/vsdd` and run on every terminal call, on Linux too. No `sh -n`, `dash -n`, `bash --posix
-n` or shellcheck ever runs on it, so a bashism passes every check on macOS and breaks under `dash`:
a check that passes on a file it never reads.

Resolution: `lint` makes `shell_sources()` computed (every regular `*.sh` under the plugin, plus
`bin/*`), each required to start `#!/bin/sh`, and rewords L-SH ("every shipped shell source"); `doctor`
3.5 gives `shim.sh` that first line and a test that `sh -n` passes.

### WG2-tools-10 (minor): if the probe says "differ", the ASCII change waits on a unit that must come later

Plans: `origin-manifest`.

On "differ" the builder stops and "the prelude's owner changes four lines" (`prelude.js` lines 1, 11:
`—` in comments; 3486, 3556: ` · ` in `label:` strings) before the unit is cut again. After the first
run that owner is `prelude` (3), which WG2-tools-7 puts above `origin-manifest`: a circle.

Resolution: `paths.txt` gives `origin-manifest` a contingent hunk, those four places only (the
labels are display text), with `tools/build.py` run after; the builder searches `TW/` for a pinned
label first and returns any hit as a need.

### WG2-tools-11 (minor): `tools/check.py` without a word changes meaning under the other plans

Plans: `lint`, `doctor`, `origin-manifest`.

After `lint`, the bare command runs `static`, `unit` and `workflows`, and `unit` is pytest over the
`testpaths`, `tests/cross` among them. `doctor` 8 and `origin-manifest` 8 step 7 (like `ORCHESTRATION.md`
3, line 87, and `unit.sh:104`) run `tools/check.py` meaning the registry. Stacked above `lint`, a unit's
own run would then include `X/` (against `ORCHESTRATION.md` 3: "`tests/cross/` is left out of a unit's
own runs") and the whole suite twice. `lint` asks only for `unit.sh` and `ORCHESTRATION.md`.

Resolution: the close writes `tools/check.py static` in every wave 2 plan's run steps and in
`ORCHESTRATION.md` 3 when it changes `unit.sh` (the word is ignored at the base, so the change can be
made at once).

### WG2-tools-12 (minor): "cannot measure fails" meets the reviewers' break copies

Plans: `lint`; `ORCHESTRATION.md` 3.

`lint` D3 makes `shipped_files_are_not_gitignored` fail outside a git work tree.
`ORCHESTRATION.md` 3 has reviewers break code in an `rsync` copy, which is no work tree, and plain
`pytest tests/lint` there runs `test_check.py::TestRepositoryChecks::test_every_registered_check`
(deselected only inside `static`), so every reviewer's run of the lint tests in a copy goes red.

Resolution: `ORCHESTRATION.md` 3 makes the break copy with `git worktree add --detach` (or `git clone
--local`) of the unit's sealed tree, which `lint`'s T5 already proves passes; nothing is skipped.

### WG2-tools-13 (minor): `D33-22`'s "doctor's own lines" are routed to a unit that does not build them

Plans: `doctor`, `team-core`.

The ledger: T1 "prints its lines and the rest when T1 is built". `team-core` 6: "(3) Doctor's own lines:
`doctor`", `left-for-builder` "remainder ... for T1: 3". `doctor` 6: "Not here: `D33-22` (`team-core`;
lines: `team-sync`)". The lines beyond the preflight (`commands/doctor.md`, "Team use": the address each
factory branch is pushed to, credentials removed; the state branch's length; what the factory needs of
the repository's rules; "whether the clone may push stays unmeasured") are built by nobody.

Resolution: give them to `team-sync` (3), which adds the team rows to `doctor`'s table (`ORDER.md` 6);
correct `team-core`'s outcome text ("for M1: 3") and `doctor` 1.3 (the row adds those lines).

### WG2-tools-14 (minor): later units that add a row to `doctor`'s table are not all told

Plans: `doctor`; `ORDER.md`.

`doctor` 1.3 gives the hub's repositories to `hub-state` (4); `ORDER.md`'s `hub-state` row does not
say so. `jobs-rest` writes JR-4 (T1: `doctor` reports a missing `curl` through `env.probe_tool()`) after
the first real run, when `doctor` is likely closed. `team-sync` (3) has it only through section 6.

Resolution: `wave-2/ORDER.md` lists the table's row-adders and sections (`origin-manifest` or
`origin-report`: `origin`; `team-sync`: `team`; `origin-report`: `origin`; `hub-state`:
`delivery.hub.<repo>`; `jobs-rest` or `close-out`: `machine.curl`), and `ORDER.md`'s `hub-state` row
gains "one row in `doctor`'s `delivery` section".

### WG2-tools-15 (minor): one same-wave need has no cross test; the one cross test named is not one

Plans: `doctor`.

`doctor`'s `team.pending` reads `config.data["team"]["enabled"]`, a promise of `team-core` and
`config-set` (`config/team.md`), built at the same time with no After; `ORDER.md` 6 has the consumer
write the cross test, and none is named. Conversely `XG` (`X/test_gate_guard__doctor.py`) tests
`gate-guard`, a wave 1 unit already below `doctor`: under `SHARED-FILES.md` it is not a cross test, and
in `X/` it is left out of `doctor`'s own runs, so R3 is never run by the builder.

Resolution: add `X/test_team_core__doctor.py` (`[team] enabled = true`: `team.pending` `unmeasured`,
exit unchanged; off: `skipped`); move `XG`'s case to `TH/test_doctor_hooks.py`.

### WG2-tools-16 (minor): the lock test takes git's index lock beside a running flush

Plans: `doctor`; base `S/commits.py`.

`doctor` D8 runs `git update-index --force-write-index` in the `.factory` mount, which takes and releases
`index.lock`; 5.2 says "no lock taken". The state flush commits in that mount under the store's
`flush.lock` (`commits.flush`). A `doctor` run during a factory run can make a flush fail with
`index.lock` exists, reported as a state failure.

Resolution: take `store.locked(root, "flush.lock", wait=<a few seconds>)` around the call; busy is
`unmeasured`; correct 5.2.

### WG2-tools-17 (minor): the 90 s limit does not keep `doctor` under the Bash tool's limit

Plans: `doctor`.

The deadline is tested between rows; a row begun just before it runs to its end: `hooks.selftest`
(`CASE_TIMEOUT = 60` a case), or the protection calls (10 s each, several a branch, two branches). `setup`
runs `doctor` through the Bash tool, whose default limit is two minutes; past it the call is killed
and `setup` sees no output.

Resolution: each row receives the time left (`env.deadline - now`) and passes it down as the timeout
of `proc.run`, the host calls and `selftest`, so the run ends inside 100 s; or `setup`'s step passes a
Bash timeout and the plan says so.

### WG2-tools-18 (minor): L-SIZE's cap will fail an innocent unit; decide it now

Plans: `lint`.

`lint`'s open question 1 is right: each workflow script carries the stamped prelude (`story.js` is
125 KB), twelve are planned, and the plugin is 1.12 MB at seam 1 without one. The first workflow unit
of wave 3 or 4 to cross 3 MiB fails `static` for a cause it cannot change.

Resolution: the close takes the question to the user with that projection before wave 3 is planned.

### WG2-tools-19 (minor): `lint` 3.2 binds every other plan, and none planned against it

Plans: `lint`, all of wave 2.

From the moment `lint` is below a unit, that unit's shipped files meet L-DEAD (117 hyphenated old skill
names and 22 agent names as whole tokens, in Python, TOML and shell too), L-XREF, L-SIZE and ruff
(WG2-tools-5). `lint` also needs of `rules-order`, which rewrites `merge-guard`, that
`vsdd.rules.merge_guard.GOVERNED` keep its name (it lists `config-set`, `origin-manifest`, `hook-core`).

Resolution: `wave-2/ORDER.md` quotes `lint` 3.2's contract and names `T/lint/dead-words.toml` for every
plan; `lint`'s same-wave needs gain `rules-order` (`merge_guard.GOVERNED`).

### WG2-tools-20 (minor): D6 lets an argument after a one-word command pass, which defeats another plan's break

Plans: `lint`, `agents-architect`.

Under D6 a span passes when its first k words are a command, and while `COMPLETE` is false the design's
commands count. `list` is a design command (`commands/list.md`), so `vsdd list contract` passes.
`agents-architect`'s L7 uses exactly that span as its break; with `lint` below it the break no longer
fails.

Resolution: `agents-architect` changes the break to a span that names no command (`vsdd lists x`);
`lint` 5.4 states the limit (an argument of a command is not checked) under LINT-F3.

### WG2-tools-21 (minor): the design's command words are taken from file stems

Plans: `lint`.

D5 reads the design's commands as "the stems of `design_path("commands")/*.md`, hyphens for spaces".
`story-new-fix.md` is `vsdd story new-fix` and `version.md` is `vsdd --version` (their headings), so a
correct `vsdd story new-fix` in a method fails while the command is unbuilt, and `vsdd story new fix`
or `vsdd version` passes.

Resolution: read each file's first heading (`` # `vsdd <words>` ``), its words before the first
flag; a file without that heading is a `cannot measure` problem.

### WG2-tools-22 (minor): the wire line reads a match-all matcher as no wire

Plans: `origin-manifest`; `origin-verdict` (3).

The wire is present when a `PostToolUse` entry's matcher is absent or passes
`registry.matches(m, "Workflow")`. `matches("*", ...)` falls back to equality and `matches("", ...)`
fails, though the platform reads both as every tool, so a wire written that way prints the
"no wire" warning. Which form `origin-verdict` writes is not fixed.

Resolution: absent, `""` and `"*"` count as every tool (T19 gains the two); `wave-3`'s `origin-verdict`
is told the form the line reads.

### WG2-tools-23 (minor): two homes for the events directory

Plans: `doctor`, `hook-core`.

`doctor`'s `project.events` probes `events.events_dir_for(root)`, which reads `os.environ`, not
`env.environ`. `hook-core` moves `events_dir_of(environ, root)` into `V/events.py` (OBS-2) as the one
home.

Resolution: `doctor` calls `events.events_dir_of(env.environ, root)` once `hook-core` is below it
(otherwise `events_dir_for`, and the plan says which it was cut with).

### WG2-tools-24 (minor): `lint` routes P3OPS-18's wiring lint to `hook-core`, which does not take it

Plans: `lint`, `hook-core`.

`lint` 1.3: "L-HOOK and its wired-entry lint (`P3OPS-18`): `hook-core`". The ledger (H1, B8) and
`wave-1/LAUNCH-NOTES.md` give it to `session-rules`; `hook-core`'s plan does not mention it.

Resolution: `lint` 1.3 names `session-rules`; if that unit did not build it, the close names one owner
(L-HOOK's home is the wiring test, the hook core's).

### WG2-tools-25 (minor): what the close must write for this group

Plans: all three.

`wave-2/paths.txt` does not exist yet. Lines and hunks it needs: `doctor`'s files of its section 2,
with hunks in `D/host.py`, `DD/gh_double.py`, `DD/control.py` (not "`next/tests/doubles/gh`");
`origin-manifest`'s seven files, its hunk in `tools/build.py`, `next/.gitattributes`, and the row's
`DR/checks_origin.py` plus one line of `DR/table.py` (or the same for `origin-report`); `lint`'s files,
its hunks in `ci.yml`, `T/lint/test_ci_workflow.py`, `U/test_policy.py` 26 to 31 and `plugin.json`, the
place in `U/test_policy.py` beside `flags-core`'s and `importer`'s. `additive-files.txt` gains
`DR/table.py` (rows ordered by section, so the order inside a section is only display order). Units'
After in `ORDER.md`: `doctor` gains `export` (and `team-core`, WG2-tools-4); `lint` gains `catalogue`,
`gate-guard`, `ci`, `observe`, `preview`, `export` and seam 2; `origin-manifest` gains `doctor` and
seam 2; `prelude` gains `origin-manifest`.

## Build order

The three can be built at the same time: no file is written by two of them. `lint` writes
`tools/check.py` and `T/lint/` (its own files), `origin-manifest` writes `tools/build.py` and `H/`,
`doctor` writes `C/cmd_doctor.py`, `DR/` and hunks in `delivery-pr`'s files. `check.py`'s
`build_is_current` calls `build.build(check_only=True)` unchanged, so `lint` and `origin-manifest` meet
only through that call, whose signature both keep. The one shared file is `DR/table.py`, and only for
the O-INSTALL row.

In order, and why:

- `delivery-pr` before `doctor`: `doctor` adds hunks to `D/host.py` and the double, which do not exist
  before it. `session-rules`, `init-detect`, `export` (and `team-core`, WG2-tools-4) also below.
- `doctor` before the O-INSTALL row: the row is a line of `DR/table.py` and a module that runs against
  `doctor`'s `Env` (WG2-tools-1). If `doctor` is late, the row goes to `origin-report` and
  `origin-manifest` does not wait.
- The first real run and seam 2 before `origin-manifest` (`ORDER.md` 3; seam 2's name sets in
  `tools/build.py`).
- `origin-manifest` before `prelude` (3): both write `tools/build.py` (WG2-tools-7).
- Seam 2 and `catalogue`, `gate-guard`, `ci`, `observe`, `preview`, `export` before `lint`: it reads
  their names and files (`skeleton_problems`, `HUMAN_ONLY`, the CI hunk's file, L-OBS's home, the first
  `SKILL.md`, the assets).
- Seam 2 (or `lint`, if the close so decides) before the six agent units (WG2-tools-8).
