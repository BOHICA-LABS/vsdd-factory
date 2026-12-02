# Resolutions: wave 5, the Proof and tooling group

**What the planning close changed** (2026-12-02; `RESOLUTIONS.md`, `ORDER.md` 9; where this file
and `ORDER.md` differ, `ORDER.md` holds). 3.1's lines stand in `paths.txt`, both commented lines
among them: the two closed hunks of 3.3 are sanctioned (`tools/build.py::build`'s guard; test
`6b.` of `TW/universal.test.mjs`), so `release-tools` builds them and no fallback. 2.3 stays at
(b): no line is given for the install step above `e2e.yml`'s marker. `release-tools`' D1 stands
(the copy under `tests/design/` is made at X8). 3.4, item 5, is carried to `release-tools` as a
launch note: `verify` first runs `tools/release.py notes --out`. At `origin-proof`'s cut 3.2's
anchors are read again on the tree that holds the batch `co-e2e`.

What was decided on `REVIEW-proof.md` and written into the two plans (`origin-proof`,
`release-tools`) on 2026-12-02. Only the two plans and this file could be written here: `ORDER.md`,
`paths.txt`, the ledger and the plans of other groups are corrected by the close from sections 3
and 4. The plans cite this file as `RP`. Section 2 holds the texts both plans rest on, stated once
so that the two cannot differ. Section 4 holds, in full, the findings the builders write. Sections
5 and 6 hold passages moved out of a plan to keep it under the cap, unchanged but where a line
says so. Where a plan says `RP` n.n the text here is part of that plan: a builder reads sections 2
to 4 and the section of its unit with its plan. A bare number in this file is a section of this
file. Both plans are under 28,000 bytes and keep their eight sections.

Paths as `../ORDER.md` and the plans: `PB`, `RN`, `LG` = `E/{probe,run,legs}.py`; `OP` =
`E/origin`; `OD` = `E/origin_driver.py`; `SM` = `E/smoke`; `CO` = `V/doctor/checks_origin.py`;
`RL`, `CK`, `BD` = `next/tools/{release,check,build}.py`; `RY` =
`next/.github/workflows/release.yml`; `W` = `U/origin_proof_world.py`; `lw` =
`T/lint/test_origin_proof_workflow.py`; `xo` = `X/test_origin_proof__release_tools.py`; `PSO`,
`PR` = `SP/packaging/{proof-script-origin,plugin-release}.md`; `C` = `uv run --no-sync python -B
tests/e2e/origin/run.py`, from `next/`.

Read in the code at the trunk `df1669a3` before deciding: `PB.run_attempt` (the entry's append,
`_attempt_from_dir`, the block `if attempt.records:` with its `record["attempts"][-1]`),
`PB._run_record` (its default holds `"claude_version": ""`) and the public `run_record`;
`RN._refusal_problems_early`, the one writer of that key, and `_claude_version`; `e2e.yml` and
`ci.yml` (the install with and without a version, the set-up of `static`);
`T/lint/test_ci_workflow.py` (G1 to G7) and `test_e2e_story_workflow.py`; in `CK`
`plugin_manifest`, the two checks that read `NEXT.parent / "rewrite" / "spec"`, `SPEC_DIR`,
`design_path` and `_run_registry`; `BD`'s marker guard; `U/e2e_scripted.py::build_scripted_run`;
`CO`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG5-proof-1 | fixed | 2.1. `origin-proof`'s runner measures the version once and writes it into each run directory's `run.json` before that directory's first session (its 3.4). `rn::tested` judges a tree a scripted `C probe shipped` wrote itself and expects 0; its break is the seed dropped. `release-tools`' `xo::tested` builds its tree with `W.probe_tree`, the real runner, and `build_scripted_run` laid out as `tier.py` lays a leg out. An empty version still fails |
| WG5-proof-2 | fixed | 2.1. R1 of `origin-proof` 1.4 is for `probe` and `facts` only; `tested` reads the files and `CO` and starts nothing. `rn::tested` and `xo::tested` run it on a `PATH` that holds no `claude`. `RY`'s `tested` job installs no Claude Code and no Node (`release-tools` 3.3) |
| WG5-proof-3 | needs-a-person | The orchestrating session, and the user if (a) is taken: 2.3. Built meanwhile, complete with no sanction: (b). `C tested`'s exit 1 prints a remedy; `prepare`, run again for the same version, rewrites the line alone; `xo::remedy` runs it; `PR` states the limit. (a), the named version installed when the release calls, is worded in 2.3 with its step; it needs a line of `paths.txt` for one step above `e2e.yml`'s marker |
| WG5-proof-4 | fixed | 2.2. `conformance`'s `if` leaves out a call from `release.yml`; `lw::jobs` and `xo::shape` hold it. OP-6 hands the same clause for `smoke-macos` to E1. `PR` names what a release waits on. That `github.workflow_ref` names the caller is a probe (`origin-proof` question 4): if it does not, the job runs in a dispatched release as it did before, and nothing is worse |
| WG5-proof-5 | fixed | A probe is owed (5.3). `origin` keeps no `if`: `PSO` 3 puts the probe in the release. (1) `--within` (2.6), 50 in both jobs, worked in `rn::bounds`. (2) The interactive leg answers a table of screens and reports `first_run_screen` with the pane saved (2.7). No plan guesses a runner's screens or a file that hides them: the first run on GitHub's runners shows them (5.3), and they become rows. (3) `PR` names the ten `origin` jobs among what a release waits on; RT-F9 carries X5's sentence to CO2. `origin-proof`'s question 3 (the permission mode `default`) stands as a probe |
| WG5-proof-6 | fixed | Handed on, and kept in sight: RT-F7 for `lint-close` (section 4). `x3::after_prepare` runs `prepare` in a tree of `LY`'s and then the registered checks: the one failure is `plugin_manifest`'s pin, and the test names RT-F7 |
| WG5-proof-7 | fixed | RT-F8 for `lint-close`. `x3::spec_checks` plants an offending `S_` name and a malformed `vsdd checkpoint` call in the layout's spec and expects both checks to fail: `xfail(strict=True)` naming RT-F8. `WB-ci-2`'s outcome text names the remainder |
| WG5-proof-8 | fixed | 2.4. The verdict goes to the entry of the attempt's own `n`, never `[-1]`; `od::stored` puts another attempt's entry between the two writes. The lost update of a shared `run.json`, and the base's own `[-1]`, are OP-7 for E1 and E2. The verdict cannot join the entry's first write: `_attempt_from_dir`, which gives the records, reads that entry |
| WG5-proof-9 | needs-a-person | The close: section 3 gives the lines of `paths.txt` for both units, `origin-proof`'s hunks word for word with their owners (3.2), WG5-proof-8's wording among them, and the change of `ORDER.md` 1.1 to two jobs. `origin-proof` says there is no fallback and that it is not cut without `PB`'s, `LG`'s and `RN`'s lines. `release-tools`' two closed hunks stay asked, the fallback built otherwise (3.3): `tools/build.py` and `TW/universal.test.mjs` are not files it extends unless the lines are given |
| WG5-proof-10 | fixed | `xo::shape` reads the joined `e2e.yml` (2.2): no job reads another secret or an input; every job that runs `tier.py` or `C probe` uploads, `if: always()`, under a name `e2e-*`; `conformance` holds its clause |
| WG5-proof-11 | fixed | 2.5. One home, `RL.TESTED_RE`; `lw.LINE` is the same pattern, tied by `xo::line`; `lw::line` fails when a test file spells the constant's value |
| WG5-proof-12 | fixed | `origin-proof` section 6: `D36-13` is `left-for-builder`, "Built here: parts 1 to 7 for the six legs, the smoke tier and the probe; remainder: OP-2 (E2), the proofs' drivers (`proof-drivers`)" |
| WG5-proof-13 | fixed | `release-tools` 3.3: `tag` sets the Actions bot's `user.name` and `user.email` before `claude plugin tag`; `verify`'s set-up is `ci.yml` `static`'s (uv, Node from `.nvmrc`, the sync); `tested` takes uv and the sync. `wf::graph` holds them; both are on the X5 probe list (its question 4) |
| WG5-proof-14 | fixed | `origin-proof` section 2: no new file holds a stamped marker; a saved copy, or a record's `script`, of a shipped script has its stamped region cut to one comment line. `lw::markers` reads the two markers from `BD.PRELUDE_MARKERS` and never spells them, or the lint file itself would trip the guard |
| WG5-proof-15 | fixed | RT-F9 for CO2 (section 4): X3 moves the dot-entries too. `LY` keeps its copy, and its docstring names the step it models |
| WG5-proof-16 | fixed | Under `release-tools`' D1 nothing changes. If the orchestrating session takes its question 3, `paths.txt` gains `* any next/tests/design/*`; `origin-proof`'s section 8 already holds the step: where its base holds `tests/design/packaging/`, `fill.py --write` after the `PSO` edit |

**Build order.** Both at the same time: they write disjoint files and neither calls the other's
code. `release-tools` can be cut now. `origin-proof` is cut when `e2e-smoke`, `origin-report` and
`wf-spike-discover` are built and its lines stand in `paths.txt`. `xo` first runs on the tree that
holds both. The light round `fix-tested-through` follows `origin-proof`'s landing; a real
`prepare` comes at cutover.

## 2. Texts both plans rest on

### 2.1 `C tested`, and what the artifacts hold

**The command** is `origin-proof`'s, in `OP/runner.py`: `C tested --artifacts DIR [DIR ...]`.
`tested(dirs: list[Path], constant: str) -> dict`, built on every path by `_tested`: `ok` (bool),
`state` (`equal`, `differs`, `unmeasured`), `constant`, `found` (`[{file, claude_version}]`, sorted
by file), `problems` (`[str]`). `main(argv)` passes `vsdd.doctor.checks_origin.TESTED_THROUGH`,
read as the module's attribute at the call, prints the object as one line of JSON, and each
problem and the remedy on standard error. It reads every file named `run.json` or `report.json`
at any depth below a `DIR` that is a JSON object with a key `claude_version`; a file of either
name without the key is skipped (the story driver's `attempt-<n>/report.json`).

| Path, the first that applies | `ok`, exit, `state` |
|---|---|
| The constant is empty or no `d.d.d`; a `DIR` is no directory; a file of either name is no JSON object; no file with the key under any `DIR` | false, 2, `unmeasured` |
| One `claude_version` is another version, or no `d.d.d` string (the empty string too) | false, 1, `differs` |
| One at least, and every one equal to the constant | true, 0, `equal` |

It applies no row of `origin-proof`'s R1, needs no `claude`, `node`, `tmux`, build or network,
and starts no process. A file of either name inside a loaded project is the factory's own record:
an object without the key, skipped. Messages; a test runs the remedy of the first two:

- `differs`: a line a file, `<file>: claude_version <value>, the plugin names <constant>`, then
  "the end-to-end run used another Claude Code than the plugin was prepared with: update Claude
  Code to the version the run used, run tools/release.py prepare again for the version in
  plugin.json and merge it; or start release.yml by hand with skip_e2e". `xo::remedy` runs the
  first: `prepare`, with a double that prints the found version, rewrites the line; that value,
  read back with `RL.TESTED_RE` and patched into `CO`, gives 0.
- The constant empty: "set the line in <`CO`'s path>: tools/release.py prepare writes it"
  (`rn::tested`).
- None found: "no run.json or report.json with a claude_version under <dirs>: the download's
  pattern is e2e-*".

**What the artifacts hold.** `e2e-story-<leg>` is `tier.py`'s `--out`: `<leg>-<n>/run.json`,
whose `claude_version` `RN` fills before the first attempt (`_refusal_problems_early`); its
`attempt-<n>/report.json` has no such key and is skipped. `e2e-origin-<leg>-<os>` is
the probe's `--dir`: `report.json` and `<name>.<try>/run.json`. The probe's sessions go through
`PB.run_attempt`, never through `RN.main`, and `PB`'s default record holds `""`. So the runner
measures the version once (`RN.claude_version(BIN)`; none: R1), puts it in `report.json`, and
seeds it: before the first session of a run directory it writes `run.json` as
`PB.run_record(dir)` with `claude_version` set, atomically; `run_attempt` reads the file and
keeps the key. `C facts` seeds the same way. Nothing relaxes the rule that `""` fails.

**Tests.** `rn::tested` (`origin-proof`): the table by hand; the two remedies; a tree
`W.probe_tree(dest, version="9.9.9")` wrote, the constant patched to `9.9.9`, `main` run with a
`PATH` that holds no `claude`: 0. Its break: the seed's statement taken out, which gives 1.
`xo::tested` (`release-tools`): a tree as the download leaves it,
`<art>/e2e-story-plain/plain-1/` from `build_scripted_run` and
`<art>/e2e-origin-shipped-ubuntu-latest/` from `W.probe_tree` with the story run's version. The
words of `RY`'s step after `python`, with `e2e-artifacts` replaced by `<art>`, are run as a child
of `sys.executable`, from `next/`, on a `PATH` with no `claude`: exit 2 while
`CO.TESTED_THROUGH` is empty, else what the comparison gives. Then `main` in the test's process,
the constant patched to that version: 0; and 1 with one `run.json`'s version changed in a copy
of the tree.

### 2.2 What `e2e.yml` runs, and for whom

| Job (owner) | Weekly; a dispatch of `e2e.yml` | Called by `release.yml` | Artifact |
|---|---|---|---|
| `story` (`e2e-story`), six legs | yes | yes | `e2e-story-<leg>` |
| `origin` (`origin-proof`), ten jobs: the eight headless legs and `interactive` on `ubuntu-latest`, `interactive` on `macos-latest` | yes | yes (`PSO` 3: "in the release workflow") | `e2e-origin-<leg>-<os>` |
| `conformance` (`origin-proof`), two systems | yes | no (O-FACTS: "weekly ... and on demand") | `e2e-conformance-<os>` |
| `smoke-macos` (`e2e-smoke`) | yes | today yes, when the release was started by dispatch; no once E1 takes OP-6 | `smoke-macos` |

`conformance`'s `if`, word for word:

```
if: (github.event_name == 'schedule' || github.event_name == 'workflow_dispatch') && !contains(github.workflow_ref, '/.github/workflows/release.yml@')
```

In a called workflow the `github` context is the caller's: `event_name` is the event that
started `release.yml`, which is why `smoke-macos`'s `if` holds in a dispatched release, and
`workflow_ref` names `release.yml`. That is GitHub's documentation of reusable workflows, shown
here by nobody: a probe at the first release started by dispatch. If `workflow_ref` named
`e2e.yml` there, the clause would be true and `conformance` would run in that release, as before.

Every job below the marker reads the secret `ANTHROPIC_API_KEY` and no other, and no input;
`release.yml` passes that secret and no `with`. `RY`'s `tested` downloads `pattern: e2e-*`, so
every job a release runs uploads, `if: always()`, under a name that starts `e2e-`. `xo::shape`
holds this on the joined file: no `secrets.` other than that one and no `inputs.` in the file;
each job with a step that runs `tests/e2e/tier.py` or `tests/e2e/origin/run.py probe` has such an
upload; `conformance`'s `if` holds the clause.

**What a release waits on** (the sentence for `PR`): "Unless it was started by hand with
`skip_e2e`, a release waits on `e2e.yml`: the six legs of the story tier and the nine legs of the
probe ([[packaging:proof-script-origin]]), of which the interactive leg runs on Linux and on
macOS. A failure of one stops the release; `skip_e2e` passes over all of them and checks nothing
of the tested version. The conformance facts and the weekly smoke run are not part of a release."

### 2.3 The Claude Code the release's run installs (WG5-proof-3)

`prepare` writes `TESTED_THROUGH` from the releaser's `claude --version`; every job of `e2e.yml`
installs what `install.sh` gives that day; `C tested` wants them equal. A Claude Code that ships
between `prepare` and the run of the merge stops the release.

**(b), built by both plans.** The race stays, with a remedy that works. `C tested`'s exit 1 prints
2.1's remedy. `prepare`, run again for a version whose tag does not exist, rewrites the line
alone when the local Claude Code differs (`files.tested_through: written`, the other two
`already`, state `prepared`). `xo::remedy` runs it. The sentence for `PR`: "The release's
end-to-end run installs the newest Claude Code. When that is not the version `prepare` wrote,
the release stops at `tested`: update Claude Code, run `prepare` again for the same version and
merge it, or start `release.yml` by hand with `skip_e2e`."

**(a), worded for the orchestrating session; built only if `paths.txt` gives the lines.** When
`release.yml` calls, each job installs the version the checked-out line names; the weekly run
and a dispatch of `e2e.yml` keep the newest. The step "Install Claude Code" of `story` (above
the marker: `e2e-story`'s line, a hunk for `origin-proof`) and of `origin` becomes:

```yaml
      - name: Install Claude Code
        env:
          FOR_RELEASE: ${{ contains(github.workflow_ref, '/.github/workflows/release.yml@') }}
        run: |
          version=latest
          if [ "$FOR_RELEASE" = true ]; then
            version="$(sed -n 's/^TESTED_THROUGH = "\([0-9][0-9.]*\)"$/\1/p' plugins/vsdd-factory/py/vsdd/doctor/checks_origin.py)"
            if [ -z "$version" ]; then echo "TESTED_THROUGH is empty: run tools/release.py prepare"; exit 1; fi
          fi
          curl -fsSL https://claude.ai/install.sh | bash -s "$version"
          echo "$HOME/.local/bin" >> "$GITHUB_PATH"
          mkdir -p "$RUNNER_TEMP/claude-config"
          echo "CLAUDE_CONFIG_DIR=$RUNNER_TEMP/claude-config" >> "$GITHUB_ENV"
```

`ci.yml`'s `validate` shows the installer takes a version or `latest`. `tested` still compares,
and then fails only when the installer gave another version than asked. D36's words stand ("fails
when the Claude Code its end-to-end run used is another one"), but a release's run then no longer
meets the newest Claude Code, which only the weekly run would: that is why a person decides. If
taken: `lw::install` holds the step in the two jobs, `T/lint/test_e2e_story_workflow.py` passes
unchanged (it pins no word of that step), and (b)'s sentence in `PR` becomes "The release's
end-to-end run installs the Claude Code that `prepare` wrote."

### 2.4 The stored verdict in a run directory two children share (WG5-proof-8)

At the base `PB.run_attempt` appends the attempt's entry and writes `run.json`; reads the attempt
back (`_attempt_from_dir`, which finds its entry by `n`); and then, `if attempt.records:`, reads
the file again and sets two keys on `record["attempts"][-1]`. O-DRIVER's verdict needs
`attempt.records`, so it cannot be part of the first write.

The hunk: after that block `run.json` is read once more, the entry whose `n` is this attempt's
own (the local `n`) gains `origin`, and the file is written atomically. No such entry: nothing
is written, and every reader answers `not_stored`. Never `[-1]`.

Why: smoke probe 10 runs two leg children in one run directory (`second` shares `first`'s, and
`first` is stopped once `second` has ended), so the last entry can be the other child's. Each
child has its own `attempt-<n>`: `second` starts only when the lock holds `first`'s entry.
`OD.every_session` reads the entry of `world.legs[name].attempt.n`.

Not settled here, OP-7: the read, change and write of `run.json` has no lock, so two children
that write at the same moment can lose an entry or a key. The loss reads as `not_stored`, which
fails and never passes. The base's own `[-1]` for `agent_count` and `result_agents` has the same
fault and is `e2e-story`'s statement: this unit does not change it.

`od::stored`'s case: `origin_driver.after` is replaced by a function that, when called for
attempt 1, first appends an entry `n: 2` to `run.json` and then returns a verdict. Afterwards
`origin` stands on the entry `n: 1`, and the entry `n: 2` has none. With `[-1]` the verdict lands
on `n: 2`, and the test fails.

### 2.5 The line `TESTED_THROUGH`

In `CO`, once, at column 0: `TESTED_THROUGH = "<v>"`, `<v>` empty or `d.d.d`. The form has one
home, `RL.TESTED_RE = re.compile(r'(?m)^TESTED_THROUGH = "(\d+\.\d+\.\d+)?"$')`, in
`tools/release.py`. `origin-proof`'s builder cannot see `RL`, so its lint holds the same pattern
as the string constant `LINE` of `lw`, and `xo::line` asserts `lw.LINE == RL.TESTED_RE.pattern`.
The pattern in `U/test_origin_manifest_install.py` (`[^"]*`) is looser on purpose: it must match
whatever value stands, and is no second home of the form.

Writers: the light round `fix-tested-through`, once; after it `prepare` alone. `C tested` and
`doctor` read the module's attribute. **No test pins the value,** which `prepare` changes at
every release: `lw::line` fails when a file `test_*.py` or `*.test.mjs` under `tests/` holds the
constant's value, when it is not empty, as a quoted string. A test that needs the value reads
`CO.TESTED_THROUGH`; a stand-in's version is one no release has (`9.9.9`).

### 2.6 `--within` (WG5-proof-5)

`C probe` and `C facts` take `--within M`, minutes for the whole command from its start; both
jobs of `e2e.yml` pass 50, under G1's 60. Without it the limits are the items' own, for a
person's run on demand.

1. No session is given more than the minutes left, less 2; under 1 minute it is not started.
2. For a leg, a session's limit is first `min(its own, (M - 2) // (2 * s))`, `s` being the most
   sessions one try of the leg starts: 3 for `relaunch` and `background` (the killed session, the
   resume, a fresh `K` in ending (b)), 1 for the others. The wait for a background session's
   `done` has the same limit. So both tries of a leg end inside `M`.
3. A try is started only when `s` such limits are left. A first try that is not started puts the
   item in `not_run`, `why: no_time`; a second one that is not started leaves the item failed and
   also in `not_run`. Exit 1 either way, and the report is written before `M`.

Worked by hand, for `rn::bounds`, on a clock the test supplies:

| `M` | A leg of one session (own limit 15) | `own`, `own-agent` (5) | `relaunch`, `background` |
|---|---|---|---|
| 50 | `min(15, 48 // 2)` = 15 | 5 | `48 // 6` = 8; a try at most 24 |
| 20 | `18 // 2` = 9 | 5 | `18 // 6` = 3 |
| 3 | `1 // 2` = 0: not started, `no_time` | the same | the same |

At `M` = 50 a first try of `relaunch` that failed and was over at minute 26, the work between its
sessions counted, leaves 24: the second is started, and by rule 1 its third session gets 6. Over
at minute 27 it leaves 23: not started, `no_time`.

### 2.7 The interactive session's screens (WG5-proof-5)

In `OP/sessions.py`: `SCREENS`, a tuple of rows `(pane text, tmux keys)`, at first the one row
`(TRUST_TEXT, TRUST_KEYS)`, and `READY_TEXT` (5.2, fact 2). The driver reads the pane (`tmux
capture-pane -p`) once a second. A row whose text shows and that was not yet answered gets its
keys. At `READY_TEXT` the driver goes on to type the leg's lines. After 120 seconds with neither,
the session is ended as 5.5's proof allows, the pane's last text is written to
`attempt-<n>/pane.txt`, and the leg is "not measurable: first_run_screen": failed, never passed.

On a runner the session starts from an empty `CLAUDE_CONFIG_DIR` with the key in the
environment, where screens that nobody has recorded may come before the trust dialog. No plan
guesses their texts, or a file that would hide them: neither is in the platform record. They are
found by the first run of `origin (interactive, <os>)` on GitHub's runners (5.3), whose artifact
holds `pane.txt`. Each screen then becomes one row of `SCREENS`, or one file a step of the job
writes under `$CLAUDE_CONFIG_DIR`, in a light round: data, not design. `pl::each` holds the leg
on a world whose stand-in shows a screen no row names.

## 3. For the close

### 3.1 The lines of `paths.txt`

```
# release-tools. Cut from the trunk; waits for nothing unbuilt.
release-tools  own  next/tools/release.py
release-tools  own  next/tools/cutover.py
release-tools  own  next/.github/workflows/release.yml
release-tools  own  next/docs/migrating-from-rc.md
release-tools  own  next/tests/design/*
release-tools  own  next/tests/doubles/claude_plugin/*
release-tools  own  next/tests/unit/test_release_tools_*.py
release-tools  own  next/tests/unit/release_tools_*
release-tools  own  next/tests/lint/test_release_tools_*.py
release-tools  own  next/tests/cross/test_origin_proof__release_tools*.py
release-tools  hunk rewrite/spec/packaging/plugin-release.md
release-tools  hunk rewrite/spec/packaging/cutover-projects.md
# The read alone, by test or constant (RESOLUTIONS-proof.md 6.1): the path built from
# rewrite/spec becomes design_path("<dir>/<file>"); no assertion changes.
release-tools  hunk next/tests/hooks/test_auto_allow_inputs.py
release-tools  hunk next/tests/hooks/test_gate_guard_subcommands.py
release-tools  hunk next/tests/hooks/test_session_rules_core.py
release-tools  hunk next/tests/hooks/test_spike_bounds_rule.py
release-tools  hunk next/tests/hooks/test_status_briefing.py
release-tools  hunk next/tests/unit/test_cmd_env.py
release-tools  hunk next/tests/unit/test_team_sync_facts.py
release-tools  hunk next/tests/unit/test_team_sync_outcomes.py
release-tools  hunk next/tests/unit/test_env_head_cli.py
release-tools  hunk next/tests/unit/test_observe_event_types.py
release-tools  hunk next/tests/unit/test_observe_stack_files.py
release-tools  hunk next/tests/unit/test_state_decisions.py
release-tools  hunk next/tests/unit/test_state_facade.py
release-tools  hunk next/tests/lint/test_agent_files.py
release-tools  hunk next/tests/lint/test_agents_analysis_files.py
release-tools  hunk next/tests/lint/test_roster_lint.py
release-tools  hunk next/tests/lint/test_seam_2_schema_names.py
release-tools  hunk next/tests/workflows/ingest.test.mjs
# Only if the close sanctions them (3.3); else neither line is written.
# release-tools  hunk next/tests/workflows/universal.test.mjs
# release-tools  hunk next/tools/build.py

# origin-proof. After e2e-smoke, origin-report, wf-spike-discover. Not cut without the lines of
# probe.py, legs.py and run.py: O-DRIVER has no other caller.
origin-proof  own  next/tests/e2e/origin_driver.py
origin-proof  own  next/tests/e2e/origin/*
origin-proof  own  next/tests/conformance/origin-facts.toml
origin-proof  own  next/tests/conformance/test_origin_proof_*.py
origin-proof  own  next/tests/unit/origin_proof_world.py
origin-proof  own  next/tests/unit/origin_proof_breaks.json
origin-proof  own  next/tests/unit/test_origin_proof_*.py
origin-proof  own  next/tests/unit/fixtures/origin_proof/*
origin-proof  own  next/tests/lint/test_origin_proof_*.py
origin-proof  hunk rewrite/spec/packaging/proof-script-origin.md
# The hunks, each word for word in RESOLUTIONS-proof.md 3.2.
origin-proof  hunk next/tests/e2e/probe.py
origin-proof  hunk next/tests/e2e/legs.py
origin-proof  hunk next/tests/e2e/run.py
origin-proof  hunk next/tests/e2e/smoke/runner.py
origin-proof  hunk next/tests/unit/test_e2e_smoke_runner.py
origin-proof  hunk next/.github/workflows/e2e.yml
origin-proof  hunk next/plugins/vsdd-factory/py/vsdd/doctor/checks_origin.py
origin-proof  hunk next/tests/unit/test_origin_manifest_install.py
```

If the orchestrating session takes `release-tools`' question 3 (the copy committed now): also
`*  any  next/tests/design/*`, and the line of `tools/build.py` is then needed, not asked.

### 3.2 `origin-proof`'s hunks, word for word

A hunk adds statements unless it says "changed". Files marked * are opened by `ORDER.md` 1.1.

| File (owner) | Hunk |
|---|---|
| `PB` (`e2e-story`) | In `run_attempt`: after `env, removed_session_vars` is bound, `origin_reference = origin_driver.before(plugin, env)` (imported there). After the block `if attempt.records:`: `run.json` is read again, the entry whose `n` equals the local `n` gains the key `origin` = `origin_driver.after(origin_reference, attempt.records, killed=killed, expects_run=bool(probe.workflow))`, and the file is written with `_atomic_write_json`; no such entry, nothing written (2.4). `OPTIONS_DEFAULTS`: `"extra_argv": ()`; `_command`, before `return`: `command += [str(w) for w in opts.get("extra_argv") or ()]`. At the end: `command = _command`, `environment = _environment` |
| `LG` (`e2e-story`) | **Changed:** `probe_for`'s two `return dataclasses.replace(...)` statements: each list of checks ends with `origin_driver.check_origin_driver`. The default leg still returns `PROBE` |
| `RN` (`e2e-story`) | **Changed:** in `_print_report`, the text for the cause `inline_script`: `  the survey refused the main session's own script ([origin/not_shipped]): start the workflow by its command` |
| `SM/runner.py`* (`e2e-smoke`) | `EVERY_SESSION` gains `origin_driver.every_session`. In `U/test_e2e_smoke_runner.py`, the assertion of `rn::discover` that the list is empty goes, if that unit built one |
| `e2e.yml`* | Below the marker, the jobs `origin` and `conformance` (`origin-proof` 3.5; 2.2). `ORDER.md` 1.1 names one job: two are asked. Above the marker, the install step of 2.3 (a) only if the orchestrating session takes (a) |
| `CO`* (`origin-manifest`) | The comment above `TESTED_THROUGH`: "The Claude Code version the probe of packaging/proof-script-origin.md passed on; `tools/release.py prepare` rewrites this line." The statement stays |
| `U/test_origin_manifest_install.py` (`origin-manifest`) | **Changed:** `test_eight_cases_through_the_real_binary` rewrites the line by `re.sub(r'(?m)^TESTED_THROUGH = "[^"]*"$', 'TESTED_THROUGH = "2.0.0"', text, count=1)` and asserts a change |

Story-path statements changed: the three of `LG` and `RN`. They are held, at the base and on the
unit, by `U/test_e2e_story_driver.py::test_plain_is_the_base_command_line` (the default leg is
`PROBE`, 13 checks), `U/test_e2e_story_legs.py` and `U/test_e2e_probe.py`, which also holds
`PB`'s additions. The real story run is made from the worktree before the unit lands. Opened by
`ORDER.md` 1.1 and not used (the plan's D2): `E/legs.py::LEGS`, and the `conformance` line of
`test_tier_refusals`.

### 3.3 `release-tools`' two closed hunks

Both files are closed to all (`ORDER.md` 1, the fence). The plan asks, and builds its fallback
where a line is not given; the builder's return then records "fallback built".

| File | Hunk asked | Fallback (the plan's 1.3) |
|---|---|---|
| `tools/build.py` | In `build`, the guard's statement that skips `.venv` and the caches also skips a path under `NEXT / "rewrite"` or `NEXT / "tests" / "design"`; no test of `T/lint/test_build.py` changes | `x3::registry` asserts that `build_is_current` alone fails, on those paths only; RT-F1 for B4a |
| `TW/universal.test.mjs` | Test `6b.` reads `designPath('tables/methods.toml')`, with the import of `../design/design_path.mjs` | `x3::node` leaves that file out by name; RT-F6 for B4b |

### 3.4 `ORDER.md`, other units, and the people

1. **`ORDER.md` 1.1,** the row of `origin-proof`: two jobs below `e2e.yml`'s marker, `origin` and
   `conformance`; the files of 3.2 that it does not name; the three changed story-path statements
   with their tests. The row of `release-tools`: the list of 6.1 stands for "about thirty files".
2. **E1** (`e2e-smoke`, or the round that follows it): OP-6, OP-7, OP-3. **E2** (`e2e-story`'s
   owner): OP-2, OP-7's half in `PB`, OP-5. **P5:** OP-1. **B7:** OP-5's sentence for `ci.md`.
   **`lint-close`** (6): RT-F7, RT-F8, RT-F3; RT-F7 and RT-F8 each change a test of
   `U/test_release_tools_x3.py`, so `lint-close` takes a hunk there. **CO2:** RT-F2, RT-F5, RT-F9.
   **B4a, B4b:** RT-F1, RT-F6, unless 3.3's lines are given. **B0:** RT-F4. **`proof-drivers`**
   (6): the proofs' drivers call `OD.before` and `OD.after` around each session and count
   `OD.judge` (`D36-13`'s remainder). **`docs-contrib`** (6): the `## 1.0.0` heading.
3. **The orchestrating session:** 2.3, (a) or (b); `release-tools`' question 3; the real runs of
   5.3; the light round `fix-tested-through`.
4. **The user:** `release-tools`' questions 1 and 2 (the job that pins the catalogue; the secret
   `ANTHROPIC_API_KEY`, which a release then needs as the weekly run does); `origin-proof`'s
   question 1 (the Linux run); 2.3 if (a) is taken.
5. **Noticed while deciding, outside the review's findings; not written into a plan.** `RY`'s
   `tag` job runs before `release`, and `release` is the first to read the notes: a version with
   no `## <v>` section would be tagged and then fail at `notes`, and a tag is never moved. The
   merge of X4 is a push to the integration branch, so it starts `release.yml` in full when the
   version of `plugin.json` has no tag. One step would close it: `verify` first runs `python3 -B
   tools/release.py notes --out "$RUNNER_TEMP/notes.md"`. For the orchestrating session to give
   to `release-tools` before its cut, or to its review.

## 4. Findings the builders write

**`origin-proof`.**

- **OP-1** (P5; `SP/tables/script-origin-proof-checks.toml`, O-DRIVER's `runs`). Replacement:
  "inside the driver's `run_attempt`, around every session; counted in the story tier's legs, the
  smoke tier, the proofs and the probe."
- **OP-2** (E2). Count `origin_driver` in the default leg: `ST`'s `PROBE`, three tests that hold
  its 13 checks, `U/e2e_scripted.py`.
- **OP-3** (E1; backlog). The conformance tier's harness rows and alias record have no unit.
- **OP-4** (P3, the open list). Pane texts are triggers only: a pane that shows other words for
  the same screen is "not measurable", by design.
- **OP-5** (E2, E1, B7). The D36 sections of `e2e-story-tier.md` and `tests-e2e.md` name `C`.
  `ci.md`: "`e2e.yml` also holds `origin`, which a release waits on, and `conformance`, which a
  release does not run."
- **OP-6** (E1; minor). `smoke-macos`'s `if` holds whenever the event is `schedule` or
  `workflow_dispatch`, and in a called workflow the event is the caller's: a release started by
  dispatch also runs the weekly macOS smoke run, and a failure there stops it. Change: its `if`
  gains `&& !contains(github.workflow_ref, '/.github/workflows/release.yml@')`, as `conformance`
  has it (2.2); `ci::weekly` holds the clause.
- **OP-7** (E1 for the smoke runner, E2 for `PB`; minor). Two leg children of smoke probe 10 share
  one `run.json`, and each reads, changes and writes the whole file with no lock: a write can
  drop the other child's entry or key. `PB.run_attempt` also sets `agent_count` and
  `result_agents` on `record["attempts"][-1]`, which can be the other child's entry. Change: the
  entry is chosen by `n`, and the read, change and write happen under one lock a run directory
  (or `shares` gives each leg its own `run.json`). Until then a lost verdict reads `not_stored`
  and fails the probe; it never passes.

**`release-tools`** (RT-F1 to RT-F6 are worded in its plan, section 6).

- **RT-F7** (`lint-close`: B6, B1; major). `tools/check.py`, the registered check
  `plugin_manifest`, asserts `manifest["version"] == "1.0.0"`. `plugin-manifest.md` says the
  field is changed by a release pull request. After `prepare 1.0.1` the static check of the
  version pull request and `release.yml`'s `verify` fail, so no release after 1.0.0 can be made.
  Change: the check holds `version` to `\d+\.\d+\.\d+` and, where `CHANGELOG.md` has a released
  heading, to the newest of them (L-DOC's reader). Then `x3::after_prepare`, in
  `U/test_release_tools_x3.py`, expects no failure: a hunk for `lint-close`.
- **RT-F8** (`lint-close`; major; the remainder of `WB-ci-2`). `spec_literals_are_the_generated_set`
  and `checkpoint_calls_match_the_signature` read `NEXT.parent / "rewrite" / "spec"` and skip it
  when it is absent. As after X3 the spec stands at `NEXT / "rewrite" / "spec"`: both read nothing
  of it and pass. Change: both read `SPEC_DIR`; while a `rewrite/` is expected (before X8) an
  absent spec is `CheckError("cannot measure: ...")`; after X8 they read every `*.md` under
  `tests/design` and cannot measure when it holds none. Then the `xfail` of `x3::spec_checks`
  goes.
- **RT-F9** (CO2; `SP/packaging/cutover-steps.md`; minor). X3 says `git mv next/* .`: the glob
  leaves the dot-entries under `next/` (`.github/` with `release.yml`, `e2e.yml` and `ci.yml`,
  `.nvmrc`, `.gitignore`, `.gitattributes`, `.semgrep.yml`), so `release.yml` would not be the
  root's at X4 and X5. Replacement for X3: "move every entry of `next/` to the root, the
  dot-entries too". For X4 and X5: "The merge of X4 is a push to the integration branch:
  `release.yml` runs there, in full when the version of `plugin.json` has no tag. A release waits
  on `verify`, the six story legs and the ten `origin` jobs ([[packaging:plugin-release]]). The
  first run of `e2e.yml` on GitHub's runners comes before the first release where a dispatch from
  the branch is possible; otherwise the first release is expected to stop at `e2e`, and is
  started again when the probe's screens are known."

## 5. `origin-proof`: passages moved out of its plan

### 5.1 `W`, the scripted platform (its section 2)

`W` = `U/origin_proof_world.py`, the tests' `--claude` (run with `-B`). It plays the acts of
`$ORIGIN_WORLD`: a `launch` (by name, inline, by path, a resume) through the copy's real
`PostToolUse` command, as item 62's payload; a `step` command through its real `PreToolUse`
command, the rewritten command then run; `record`, the run record; `wait`, until killed. It
builds the session folder of items 56, 57 and 65 and refuses the real `~/.claude`.

Added: it answers `--version` with the version its world names, and for the interactive leg it
shows the screens its world lists. `probe_tree(dest, *, version)` writes the world of a passing
leg 1, calls the real runner's `main(["probe", "shipped", "--dir", str(dest), "--claude", <W>,
"--claude-home", <a temporary home>])` and raises `AssertionError` unless it returns 0; it skips,
naming `wf-spike-discover`, while the tree holds no `workflows/spike.js`.

### 5.2 Facts about tools (its 4.4)

Unchanged. (1) `claude --help` here (2.1.333; the platform record is of 2.1.332): `--bg` starts a
session "in the background" and "With --resume <session-id>, continues that session in the
background under the same ID"; `--session-id <uuid>`; `--output-format`, `--max-budget-usd` and
F10's flag "only works with --print"; `--permission-mode` offers `acceptEdits, auto,
bypassPermissions, manual, dontAsk, plan`. (2) Round 7's driver
(`rewrite/spike/probes-round-7/scripts/clear-driver5.sh`) waited for the pane texts `trust this
folder` and `? for shortcuts` and sent `Down Enter`. (3) Item 64: a workflow by name runs as the
session loaded it.

### 5.3 The orchestrating session's runs (its section 8)

Unchanged but for the last paragraph. From the unit's worktree, on this machine (macOS), signed
in, no secret: the real story run (the stored verdict `passed`); `C probe` for the eight headless
legs, 11 to 13 sessions booking 22 dollars at most, a few spent; `C probe interactive`, one
session of 15 minutes, capped by no flag; `C facts`, about 18 sessions of 0.5 dollars, about a
dollar spent. Each `found` goes to the platform record. Then the light round
`fix-tested-through`: `TESTED_THROUGH = "<the report's version>"`, with `rn`, `lw`, the doctor's
and `origin-refusals`' tests.

Added. These runs are on a machine that is set up and signed in. The first run of `e2e.yml` on
GitHub's runners is a probe of its own: by dispatch after X3 where the platform allows one from
the branch, else the call of the first release. It shows a runner's first screens (2.7), the
ten `origin` jobs inside their time (2.6), the artifacts as `tested` downloads them, and
`github.workflow_ref` (2.2). Until it has passed, a release reaches `tag` only with `skip_e2e`.

### 5.4 The facts (its 3.3)

Unchanged. A fact is a row of `FT`, in `PSO` 4's order: `id`, `items`, `moves`, `plugin` (`ofacts`
or the factory's), `sessions` and `judge`, a function `(log, folder, world) -> Result` of
`OP/facts.py` holding the row's sentence. Ids: `launch_text` (F1, on Linux `D36-16`'s leg;
`named.js` holds U+00B7 and U+2014), `step_identity`, `agent_dispatch`, `launch_payload`,
`saved_copy`, `child_run`, `resume_keeps`, `mixed_keys`, `session_resume`, `records_off` (F10),
`killed` (F11), `reload`, `allow_rewrite`. `log.py` appends each payload to `$OFACTS_LOG` with
what it computed in process: digest, length and code points above 127 of `tool_input.script` and
of the named file; the directories holding the agent's transcript; the copies and records on
disk. Left open by the page: F10 runs `K` with the factory plugin, with `FT`'s flag and with
`WM.SKIP_VARIABLE=1`, and passes on a refusal of code `platform_unrecognised` and no run; F11
ends `slow.js` mid-step by SIGTERM (no record may be left) and by SIGKILL; `reload` is
interactive. What these three find on disk is `found`; a fact that only records passes when
measured.

### 5.5 Destructive actions; text read but not controlled (its 5.3 and 5.4)

**5.3 Destructive actions.** Unchanged. Ending a background session, and F11's SIGKILL: the pid's
command line (`ps -o command=`) holds `--plugin-dir <this run dir>/plugin`, and F11's pid is the
integer of `attempt-<n>/pid`; else nothing is signalled and the item fails (`rn::kill_proof`).
`tmux kill-session` only for the leg's own name. Leg 8 writes only under `<run dir>/plugin`,
through no symlink (`pl::changed`).

**5.4 Text read but not controlled.** All closed. (1) *Run records:* a grant (a release gate).
Grammar: a JSON object with a string `script`; anything else never passes. `od::differential`
compares a second judge, written from O-DRIVER's sentences, over 500 generated sessions. (2) *The
session folder:* the patterns `subagents/workflows/*/agent-<id>.jsonl`,
`subagents/agent-<id>.jsonl`, `workflows/scripts/*-<run>.js`, `workflows/wf_*.json`; else not
measurable. (3) *The pane:* the texts of `SCREENS` and `READY_TEXT`, triggers only; a miss fails
the leg (OP-4). Changed: it read "two substrings". Added: (4) *The artifacts `C tested` reads:* a
grant (the release's `tested` job). Grammar: files named `run.json` or `report.json` that are
JSON objects, with a `claude_version` that is a `d.d.d` string; anything else is exit 1 or 2 by
2.1's table, never 0. `rn::tested` holds the table by hand and compares a second comparison,
written from the table's sentences, over 200 generated trees.

### 5.6 Open questions 1 to 3, in full (its section 8)

1. The user. The Linux run (F1 for `D36-16`, leg 9, the facts): `e2e.yml` lies under `next/` until
   cutover, so nothing can dispatch it sooner. The user has it started (a dispatch or the
   release's call then, or `C facts` on a Linux machine), with the secret `ANTHROPIC_API_KEY`,
   which the owner sets in their own terminal. Until then `ASCII_ONLY` rests on macOS alone.
2. Probes (legs 7, 9, `reload`). Does `--bg --resume <sid>` take the driver's flags and load a
   `--plugin-dir` plugin (item 69: `--resume` alone did not)? Which keys answer the trust dialog,
   what is the ready text, and which screens come before them on a runner (2.7)? If not as built,
   the leg is "not measurable" until its data change.
3. Probe. 2.1.333's help lists no permission mode `default`, which the driver passes. If refused:
   a round on `PB._command` (E2) first. Until then every tier stops, the release's too.

Settled, and gone from the plan's list: "if `release-tools` compares versions itself, one
comparison goes". Only `C tested` compares.

## 6. `release-tools`: passages moved out of its plan

### 6.1 The reads moved to `design_path` (its section 2)

Unchanged. The path built from `rewrite/spec` becomes `DP("<dir>/<file>")`; no assertion changes.

- `TH/`: `test_auto_allow_inputs.py::test_ties`; `test_gate_guard_subcommands.py::test_s4_tables_tie`,
  `::test_s4_governed_tie`; `test_session_rules_core.py::test_tables_agree`;
  `test_spike_bounds_rule.py::test_table_ties`;
  `test_status_briefing.py::test_the_tie_against_the_shipped_tables`.
- `U/`: `test_cmd_env.py::test_start_refusals_are_all_named_in_the_spec`;
  `test_team_sync_facts.py::test_spec_table_carries_the_decided_sentences`;
  `test_team_sync_outcomes.py::test_local_keys_are_the_tables`; the module constants `PAGE`
  (`test_env_head_cli.py`), `TABLE_PATH` (`test_observe_event_types.py`), `TABLE`
  (`test_observe_stack_files.py`), `DECISION_KINDS` (`test_state_decisions.py`), `API_SPEC`
  (`test_state_facade.py`).
- `T/lint/`: `test_agent_files.py`: `_spec_dir` goes; the three tests that call it name each
  file they read; `test_agents_analysis_files.py::test_owner_table_matches_spec`;
  `test_roster_lint.py::test_the_agent_file_topic_example_passes_stamped` and
  `_skeleton_problems`, which reads `DP(f"topics/{page}")` (its two callers pass the page's name);
  `test_seam_2_schema_names.py::TestAfterPromotionLayout::_lay_out`: the `copytree` of the whole
  spec becomes one of `DP("tables")` and one of `DP("schemas")`.
- `TW/ingest.test.mjs`, test `open::usage: ...`: `fs.readFileSync(designPath('workflows/ingest.md'),
  'utf8')`, with the import of `../design/design_path.mjs`.

### 6.2 Facts about tools (its section 4)

Unchanged. Run on 2026-12-01 in a scratch copy of the base, outside the repository.

1. `claude plugin tag plugins/vsdd-factory --dry-run` (2.1.333, an empty `CLAUDE_CONFIG_DIR`, a
   copy laid out as after X3): "would create tag vsdd-factory--v1.0.0 at HEAD"; without the flag
   an annotated tag; again: exit 1, "already exists locally". N5 holds.
2. `git rev-parse -q --verify 'refs/tags/<absent>^{commit}'`: nothing, exit 1; `git rev-parse
   --is-shallow-repository`: `false`.
3. The installs record here: `{"version": 2, "plugins": {"vsdd-factory@claude-mp": [{scope,
   projectPath, installPath, version, ...}]}}`; eight entries, each `project`, `1.0.0-rc.25`. Six
   projects hold `agent` (`vsdd-factory:orchestrator:orchestrator`) and a key `vsdd-factory` in
   `SLJ`. What `claude plugin update` writes is read back, never assumed.
4. The registered checks in the copy, as after X3: "FAIL build_is_current:
   .../rewrite/spec/conventions.md: stamped marker outside the stamping scope" (29 of 30); with
   the six directories under `tests/design` and no `rewrite/`: the same for `topics/prelude.md`.
   `tools/check.py static` there had not ended after 600 s under load: no test runs a tier.

Added. Fact 1 was run on a machine with a git identity. An annotated tag needs one, and a
GitHub-hosted runner configures none: `RY`'s `tag` job sets it (the plan's 3.3), and that it
suffices is on the X5 probe list. Fact 4's 29 passes include two checks that read nothing of the
spec in that layout (RT-F8).

### 6.3 Text the unit reads but does not control (its 5.4)

Unchanged; "fact 3" is 6.2's. All closed. (a) The installs record: a grant (which project `apply`
may change); grammar as fact 3; anything else exits 2 (`co::shape`, generated). (b) `git status
--porcelain=v1 -z -uall` and `git worktree list --porcelain -z`: an early block, measured by the
importer's own `blocked` (`co::tie`); NUL records as `S/imports/apply.py` reads them. (c)
Changelog headings (L-DOC's two forms), the version line and `CO`'s. (d) `DP` arguments in tests:
a literal `<dir>/...` or an f-string that starts so. A project's `CLAUDE.md`, hooks and
`.mcp.json` are reported only.

### 6.4 The sentences for `PR` and `CP` (its section 2)

Unchanged, then two added. `PR`: the pin as the plan's 3.3 gives it in its last row; for "A
missing `CLAUDE_MP_PAT` secret fails...": "With `CLAUDE_MP_PAT` empty the job warns, names that
command and skips: the release is made and the catalogue keeps the previous pin. A token that is
present but dead fails its checkout."; the three modes; R1 to R6; `tested`, `C tested` and
`untested`'s line in the D36 section; "The job graph first runs at X5; until then `wf` holds it
as text." `CP`: "Clean pre-1.0 story worktrees are left to `vsdd import`, which removes them,
keeps their branches and lists them" (`P3REQ-14`); D4's and D5's readings; old process terms are
`tests/lint/dead-words.toml`'s.

Added, in `PR`: the sentence of 2.2 on what a release waits on, after the bullet "The story tier
is a model-driven gate ..."; and (b)'s sentence of 2.3 in the D36 section, or (a)'s if the
orchestrating session takes (a).

### 6.5 Open questions 3 to 5, in full (its section 8)

3. The orchestrating session. D1 departs from "the copy in `T/design/`". To commit it now: one
   `FL --write` at the seal, a line `* any next/tests/design/*`, the `BD` hunk, and every later
   unit that edits a page of the six directories runs `FL --write`; `origin-proof` edits `PSO`,
   one of them, and its section 8 holds the step. Also: the two closed hunks (3.3).
4. Probe, at X5: shown by nobody, that a later job of the caller downloads what a called
   workflow uploaded, and that `fetch-depth: 0` brings the tags. No to the first: `C tested`
   exits 2, the release stops, the fix is an output of `e2e.yml`. No to the second: the tag's
   push is rejected and nothing moves. Added to the list: `claude plugin tag` with the bot's
   identity; `verify` with `static`'s set-up, the whole of `tools/check.py` inside its job's
   time; the ten `origin` jobs on a runner (2.6, 2.7); `github.workflow_ref` in a called
   workflow (2.2).
5. The orchestrating session, and the user if (a) is taken: 2.3. Built: (b). The release's run
   installs the newest Claude Code, and a release stops at `tested` when that is not the version
   `prepare` wrote; the remedy is printed and tested. Worded: (a), the release's run installs
   the version `prepare` wrote.
