# Resolutions of the seam review, wave 2, group "tools"

The integrating step for `REVIEW-tools.md`, 2026-11-26. One line per finding. "Fixed" means the three
plans (`doctor.md`, `lint.md`, `origin-manifest.md`) now say it; where a fix also needs a file this
step may not write, the line ends "Close:" and the action is repeated in the list below. Code read at
the trunk commit `f8db295b` and at `widen/seam-1` (`49c010cb`); `session-rules`' uncommitted worktree
was read only to see what its `selftest` takes. Sizes after the corrections: `doctor` 27,994, `lint`
27,984, `origin-manifest` 27,986 bytes; each keeps its eight sections. Each plan was at the cap before
the corrections, so the last section here lists what was compressed to make room.

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WG2-tools-1 | major | fixed | One owner: `origin-manifest` builds the O-INSTALL row, its module `V/doctor/checks_origin.py` and all eight cases of `D36-14` through `vsdd doctor` (T24, widened), with `doctor` below it. `doctor` 1.3 and 6 say "never this unit" and word `D36-14`'s outcome "remainder for P1: the O-INSTALL row and its eight cases (P5, if P1 was cut without `doctor`); for P5: O-REPORT"; `origin-manifest` 1.1, 2, 3.3, 4.2, 6 and 8 take the row and claim that remainder. Close: `doctor` in `origin-manifest`'s After; the Row in `wave-2/ORDER.md`; the fallback (the row, module and T24 go to `origin-report` (4), never back to `doctor`) is in `doctor`'s plan only, because `origin-manifest`'s plan assumes the After |
| WG2-tools-2 | major | fixed | The review's form, stated once in `origin-manifest` 3.3 and cited from `doctor` 3.2, which now gives the id grammar (`<row id>` or `<row id>.<x>`, `x` matching `[a-z0-9][a-z0-9.-]*`). Three things added: `InstallLine` loses `warn` (the row maps by `state`); a script name outside `NAME_RE` gets the id `origin.install.script`, so a stray file can never turn into `doctor`'s foreign-id `fail`; `tested_through` comes from `checks_origin.TESTED_THROUGH = ""`, which `origin-proof` sets and T24 sets in its plugin copy for the `newer` case. Close: the row's promise in `wave-2/ORDER.md` |
| WG2-tools-3 | major | fixed | `doctor` 2, 3.4, 4 and `td` are rewritten against `delivery-pr` 3.4 to 3.6. The hunk in `D/host.py`: the keyword `environ=None` on `plain_run` (default: as built), `tool_status(cwd, *, environ, timeout=10.0)` and `protection(cwd, repo: Repo, branch, *, environ, timeout=10.0)`, each catching `HostError` alone (`missing` to `tool_missing`, `login` to `not_logged_in`, `timeout` and `failed` to `no_answer`, `unreadable` to `answer_unreadable`). `tool_status` no longer reads a version, so the double needs one row, `("api",)`, in `DD/gh_double.py` and one function, `control.set_api(dir, answers)`. The address is `remote.address(root, remote)`; `serves` returns `Repo | None`; no file of `V/doctor/` writes the tool's name. Close: the three hunks in `paths.txt`; `delivery-pr` 1.3 reads "two functions, one keyword and one handler row" |
| WG2-tools-4 | major | fixed | `doctor` D10 reads `remotes.branch_remote(root, branches.integration)` for both branches: `none` and `no_remote` give `no_remote`; `ambiguous`, `other_ref` and a `GitError` give the new reason `remote_ambiguous` (also `unmeasured`). `REVIEW-gates.md` WG2-gates-13 decides the same home. Close: `team-core` in `doctor`'s After; `remote_of` dropped or made a wrapper in `delivery-pr` |
| WG2-tools-5 | major | fixed | `lint` D2 runs ruff over `plugins/vsdd-factory/py` and `tools` only. Measured at seam 1 with `--no-cache`: 10 findings, nine in eight shipped files and one (`F841`) in `tools/build.py`. `doctor` and `origin-manifest` section 8 hold their own units to the rule. Close: the rule for every wave 2 plan in `wave-2/ORDER.md`, and the default rule set over the unit's files in `REVIEW-CHECKLIST.md` 3 |
| WG2-tools-6 | major | fixed in the plan | `origin-manifest` 8 makes it a condition of the cut. Close: the manifest in `WHOLLY_GENERATED` (`rewrite/tools/resolve_generated.py` and `proto/`) and in the "Generated text" row of `SHARED-FILES.md` |
| WG2-tools-7 | major | fixed in the plan | `origin-manifest` 2 names the hunk in the hand-written `tools/build.py` and asks for the two changes. Close: the `SHARED-FILES.md` row; `origin-manifest` in `prelude`'s After |
| WG2-tools-8 | major | fixed | Seam 2 takes all of N1 (as `REVIEW-agents.md` WG2-agents-1 decides). `lint` drops E3, E4, the old D13, its tests T28 and T29 and `test_lint_agent_tables.py`; it edits `test_agent_files.py` for E1 and E2 only. For WG2-agents-12 it adds the public aliases `grant_parts` and `stamping_sources` in `test_roster_lint.py`. Close: seam 2's task; no agent unit waits for `lint` |
| WG2-tools-9 | major | fixed | `lint` D13 (the number is reused): `shell_sources(plugin=PLUGIN)` is every regular `*.sh` under the plugin and every regular file of `bin/`; L-SH is reworded; T28 holds it, a `.sh` beginning `#!/bin/bash` included. `doctor` 3.5 gives `shim.sh` the first line `#!/bin/sh` and `tsh:runs` runs `sh -n` on it |
| WG2-tools-10 | minor | fixed | `origin-manifest` takes a contingent hunk: on "differ" with the text whole but for the two characters, `ASCII_ONLY = True` and the four places of `prelude.js` (lines 1, 11, 3486, 3556), then `tools/build.py`; not made, and returned as a need, if a test under `tests/workflows` pins a label. A `script` that is absent, cut short or different elsewhere still returns `blocked`. Close: the contingent hunk in `paths.txt` |
| WG2-tools-11 | minor | fixed in these plans | `doctor` 8 and `origin-manifest` 8 run `tools/check.py static`; `lint` 3 states the changed promise and its callers. Close: the same word in the other wave 2 plans, `ORCHESTRATION.md` 3 and `unit.sh:104` |
| WG2-tools-12 | minor | fixed in the plan | `lint` 3 (changed promise 2) and its step 7 make every break copy a clone. Close: `ORCHESTRATION.md` 3 |
| WG2-tools-13 | minor | fixed | `doctor` 1.3 and 6 give every team line, T1's part 3 of `D33-22` included, to `team-sync`. Close: `team-core`'s outcome text ("for M1: 3"); the Row of `ORDER.md` 6 |
| WG2-tools-14 | minor | fixed in part | `doctor` 1.3 names `hub-state`'s row and its section 6 names JR-4 as `jobs-rest`'s. Close: the list of row-adders in `wave-2/ORDER.md`; `ORDER.md`'s `hub-state` row; JR-4 to `jobs-rest` as a Row, or to `close-out` |
| WG2-tools-15 | minor | fixed, in another form | With `team-core` in `doctor`'s After, `[team] enabled` is real code below the unit, so the case is `tp:team` in `U/test_doctor_project.py`, through the real loader, and there is no cross test. `XG` is gone; its case is in `th:live` (`TH/test_doctor_hooks.py`), row R3. Close: if the After is not granted, `tp:team` and one `no_remote` case become `X/test_team_core__doctor.py` |
| WG2-tools-16 | minor | fixed | `doctor` D8 wraps the index test in `store.locked(root, "flush.lock", wait=3.0)`; `StoreBusy` or an `OSError` on the lock is `unmeasured`; 5.2 and `ts:lock` follow |
| WG2-tools-17 | minor | fixed, by the review's second form | `doctor` 3.2 says a row begun before the deadline runs to its end, and F3 (K1) has `setup` run `vsdd doctor` with the Bash tool's `timeout` at 600000. The first form was drafted (a `left()` on `Env`, passed to every child, and the selftest run as a child of `bin/vsdd hooks selftest --json` because `session-rules`' `selftest` takes no limit) and taken out for the size cap. Close: the stronger form is about 400 bytes of plan if it is wanted |
| WG2-tools-18 | minor | needs-a-person | `lint`'s open question, with the projection, for the user before wave 3 is planned |
| WG2-tools-19 | minor | fixed in these plans | `lint` 4 adds `rules-order` (`merge_guard.GOVERNED` kept) and asks for the contract. `doctor` 8 and `origin-manifest` 8 say their files meet `lint.md` 3.2 once `lint` is below. Close: the contract and `tests/lint/dead-words.toml` in `wave-2/ORDER.md` |
| WG2-tools-20 | minor | fixed | `lint` D6 and 5.4 state the limit and LINT-F3 carries it. Close: `agents-architect`'s L7 break names no command |
| WG2-tools-21 | minor | fixed | `lint` D5 reads the first heading of each command file, the words before the first flag; a file without it is `cannot measure`; T15 has the examples |
| WG2-tools-22 | minor | fixed | `origin-manifest` 3.1: an absent matcher, `""` and `"*"` are every tool; T19 has the cases. Close: `origin-verdict` (3) is told the form |
| WG2-tools-23 | minor | fixed, in another form | `doctor` calls `vsdd.hooks.main.events_dir_of(env.environ, root)`, `session-rules`' promise, which `hook-core` keeps as the name over `events.events_dir_of`: one function whichever of the two is below at the cut |
| WG2-tools-24 | minor | fixed | `lint` 1.3 names `session-rules`. Close: an owner, if that unit did not build the lint |
| WG2-tools-25 | minor | for the close | The lines are below |

## For the close

1. **`ORDER.md`, After.** `doctor`: `export`, `team-core` (with `session-rules`, `init-detect`,
   `delivery-pr`). `origin-manifest`: `doctor`, seam 2. `lint`: seam 2, `catalogue`, `gate-guard`, `ci`,
   `observe`, `preview`, `export`. `prelude` (3): `origin-manifest`. The `hub-state` row gains "one row
   in `doctor`'s `delivery` section".
2. **`wave-2/ORDER.md`.** The Row of WG2-tools-1 and its promise (WG2-tools-2). The row-adders of
   `doctor`'s table: `origin.install` (`origin-manifest`, else `origin-report`), `origin.report`
   (`origin-report`), the `team` rows (`team-sync`), `delivery.hub` (`hub-state`), `machine.curl`
   (`jobs-rest`, else `close-out`). For every plan: `lint.md` 3.2 with `tests/lint/dead-words.toml`,
   D13 (a shipped `*.sh` begins `#!/bin/sh`), the ruff rule, and `tools/check.py static` in the run
   steps.
3. **`wave-2/paths.txt`.** `doctor`: `C/cmd_doctor.py`, `V/doctor/` but `checks_origin.py`, its eight
   test files and `U/_doctor_support.py`; hunks in `D/host.py`, `next/tests/doubles/gh/gh_double.py`,
   `next/tests/doubles/gh/control.py`. `origin-manifest`: `H/workflow_manifest.py`,
   `H/workflow-scripts.toml`, `V/doctor/checks_origin.py`, `next/.gitattributes`, its four test
   files; hunks in `tools/build.py`, one row of `V/doctor/table.py`, and the contingent hunk in
   `next/workflow-lib/prelude.js`. `lint`: its files of section 2; hunks in `ci.yml`,
   `T/lint/test_ci_workflow.py`, `U/test_policy.py` lines 26 to 31, and `plugin.json` under `SL1-42`.
4. **`additive-files.txt`:** `V/doctor/table.py`. **`SHARED-FILES.md`:** the manifest under
   "Generated text"; `origin-manifest` (2) in the row of the hand-written `tools/build.py`.
5. **Tools and process.** `resolve_generated.py` (WG2-tools-6); `ORCHESTRATION.md` 3: clone copies
   (WG2-tools-12) and `check.py static` (WG2-tools-11); `REVIEW-CHECKLIST.md` 3 (WG2-tools-5).
6. **Other groups' plans.** `delivery-pr` 1.3 and `remote_of` (WG2-tools-3, -4); `team-core`'s outcome
   text (WG2-tools-13); `agents-architect`'s break (WG2-tools-20); seam 2's task (WG2-tools-8);
   `jobs-rest`'s JR-4 (WG2-tools-14); `origin-verdict`'s matcher (WG2-tools-22).

## Open questions carried

- **For the user, `lint`:** L-SIZE's 3 MB cap. The plugin is 1.12 MB at seam 1 with no workflow
  script; `story.js` is 125 KB, one of twelve, each carrying the stamped prelude; the Python is
  1.0 MB at slice depth. A workflow unit of wave 3 or 4 that cannot change the cause will cross it.
  Default: the cap as written, and that unit reports it; another number changes one constant and two
  sentences.
- **For the user, `origin-manifest` Q1:** the probe's Linux leg needs a Linux machine with Claude
  Code logged in. Default: macOS sets `ASCII_ONLY` and Linux waits for `origin-proof`.
- **For the user, `doctor`:** `P3COV-13`'s other alternative, `setup` creating the remote and
  protecting its branches, is a new capability; it is not built.
- **Probe, `doctor` Q1,** on a scratch GitHub repository with two logins, one an administrator:
  D10's calls for no rule; a ruleset requiring a pull request, with and without a bypass; classic
  protection; an organisation ruleset; a branch with a `/`. A no changes rows of D10.
- **Probe, `doctor` Q2:** is `CLAUDE_CODE_EXECPATH` set, ending in the running version, in a Bash
  child of a main session, a step, a sandboxed call, on Linux, an npm install? A no drops the session
  source of D3.
- **Probe, `doctor` Q3:** do empty `attribution.commit` and `.pr` remove both trailers, and does the
  project-local file win? A no changes D6 and M8.
- **Probe, `origin-manifest` step 1:** does a hook get the whole text, with the file's digest, for
  110 KB holding `·` and `—`? A text cut short means O-LAUNCH cannot hold at this size, and goes to
  the user before P4 is planned. **Probe, P3's (OM-4):** is `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0`
  read as set?

## What the size cap cost

Nothing a builder codes from was dropped, but detail moved or was shortened:

- `doctor`: the five statuses are written without backticks from D1 on; 5.1 points at 3.2 and the
  decisions for each status; the open questions are one line there and in full above; the outcome
  texts of section 6 are shortened to "Built: ...; <package>: ..."; `tm:attribution`'s worked list
  is "a case a clause" (the list was: no file warn; user off ok; project `commit: "x"` warn; local
  off ok; `includeCoAuthoredBy: false` ok; bad JSON unmeasured; M8 applied ok); the bounded run of
  WG2-tools-17 is out.
- `lint`: 1.3, 5.1, 5.4 and section 6 are prose where they were tables; the sentence on one-word old
  names (`wrap` meets L-XREF) is out of D7.
- `origin-manifest`: 1.3, 5.1 and 5.4 are prose; Q2 and Q3 are folded into step 1 and OM-4; the
  fallback of WG2-tools-1 is not repeated there.
