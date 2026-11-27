# vsdd-factory 1.0 rewrite — resume record

A session starting cold, or one that has just compacted, reads this file first. It wins over anything
remembered. The full dated history of how the work got here is in `rewrite/LOG.md`; this file holds only
what is needed to continue.

Last updated: 2026-11-27 02:40: **the thin slice is complete and the hold is over.** The first real story run passed at both tiers with the documented command (2026-11-26), and **the first landing of the widening is made** (02:37 on 2026-11-27): seam 1, `init-detect`, `records-locks`, `catalogue`, `session-rules`, `walls-write`, `registers-spikes` and seam 2 of wave 2 are on the trunk (`d8774549`), after a green full check of their top (2,177 tests) and a story run from that top, where the rules of `session-rules` and `walls-write` met the story for the first time and blocked nothing (all 13 checks). The ledger holds their findings, each with an outcome or an owner. Wave 1 still to land: `registers-ideas` (closed, stacked), `export` (third round, a blocker), `gate-guard` and `auto-allow` (seam rounds), `ci` (third round), `cycles` (seam round), `observe` and `preview` (building), and `walls-read` (to cut once `gate-guard` is in). Wave 2: `delivery-pr` is building; nine more units can be cut from the trunk now. Open with the user (none blocking): an uncommitted change to the root `CLAUDE.md` that this session did not make (item 17), the backlog list, the D36 backstop, the private marketplace source, step X1, the leftovers in the home directory.

## Resume in one breath

vsdd-factory is being rewritten from scratch as version 1.0 on branch `rewrite/v1`: a native Claude Code
plugin with JavaScript workflows, a standard-library Python tool and hook runner started through `uv`, and
every agent and skill rewritten. The design is in `rewrite/spec/` (one small file per thing; 91 build
packages). Working code is under `next/`. The current milestone is the thin slice: one story delivered on
the sample project through the real platform. Of its 6 steps, steps 1 to 3 are built and closed; step 4 has
four of its five units built and the last, `delivery`, being built; step 5 (the agent and method files) is
being built beside it; step 6 is planned, its probe gate passed, and it is built when 4 and 5 report. The
widening to all packages is planned (`rewrite/plans/widen/`), with builds in isolated git worktrees. Two decisions the user adopted on
2026-11-24 are in the design and are built after the slice: feature flags (D31) and team use (D33).

## In flight when this was written

Fifteen workflows are running in the background of the session that launched them (the same session,
compacted for the fourth time at 06:40 on 2026-11-26; all thirteen then in flight came through it). A workflow keeps running through a compaction of that
session and reports back with a notification. It cannot be resumed from a new session; there, see which
outputs exist on disk and relaunch what is missing from the saved script with the same `args` (for a unit
of the widening: `rewrite/plans/widen/ORCHESTRATION.md` section 8 has the table of what to do for each
state it can be found in). Launch arguments are saved in the session scratchpad under `launch/`
(`/private/tmp/claude-501/-Users-jmagady-dev2-vsdd-factory/f468fc16-2190-4e04-8bbb-50654bb31906/scratchpad/launch/`),
which a reboot can clear; since 06:45 on 2026-11-26 the arguments of the thirteen runs below and of seam 1 are
also in the repository, in `rewrite/plans/widen/launch/` (`widen-<key>.json`, `plan-wave2-<group>.json`,
`step6-first-run.json`), and `rewrite/tools/make_unit_args.py` writes a new unit's arguments there.

**Which step each is on, at any moment** (reads the platform's journals; nothing is changed):

```
python3 -B rewrite/tools/wf_status.py wf_b9e9f2f7-02d:catalogue-r4 wf_8c6f9541-321:first-run-fix-3 \
  wf_fb73afa8-7db:registers-spikes-r3 \
  wf_5e964513-b4b:walls-write-r4 wf_a0d96ce4-1db:gate-guard-r3 wf_26d613cb-f0d:export wf_01a11439-c7e:ci wf_b186be53-133:seam-2 \
    wf_9b13186a-103:auto-allow-r3 wf_b1aff027-c1f:cycles-r3 wf_7bbf66a8-30a:preview wf_6343a34e-8fa:observe wf_d2a14494-132:registers-ideas
```

| Workflow | Task id, run id | Script and args | State at 06:37 on 2026-11-26 | When it reports |
|---|---|---|---|---|
| **The first real story run and the hold**: **passed at both tiers; the hold ended at 02:37 on 2026-11-27 with the first landing** | (nothing running) | Results: `rewrite/findings/results/step6-first-run-fix-3.json`, `step6-story-path-fix.json`, `step6-first-run-fix-4.json`; checks under `U/.check/main/` | **Run 1** (13:29 to 13:37; `~/.cache/vsdd-factory/e2e/story-20261126-192958-c4a4/`; `results/first-run-cheap-1.json`): 84 cents, 7 agent starts; the build and review went through the shipped script, then delivery failed because `vsdd` was on no step's path (a session started from inside another session inherits its `CLAUDE*` variables, and the plugin's `bin/` is then not on the path), and the main session delivered the story itself. **Run 2** (13:43 to 13:47; `story-20261126-194311-759d/`; `results/first-run-cheap-2.json`), with those variables removed by hand: **the shipped script delivered the story end to end**, 251 seconds, 40 cents, 6 agent starts, 2 turns of the main session, no refusal; ten of the eleven counted checks passed, and the eleventh (`session_ended`) cannot pass on the real platform (`E2RUN-8`: it demands a permission mode of the `SessionStart` and `SessionEnd` payloads, which carry none). Nine ledger entries, `E2RUN-1` to `-8` and `TOY-1`, in `sources/extra-first-run-real.json`. Launched at 13:52: the driver round takes `E2RUN-1`, `-2`, `-8`, `-4` (the check that says who delivered), `-6` (1 and 2), `-7` and the seven minors; the story-path round takes `E2RUN-3` (an agent that does not find `vsdd` stops and says so) and `TOY-1` (the toy's method name). `E2RUN-5` is `delivery-pr`'s; `E2RUN-4`'s refusal is D36's; `E2RUN-6` (3) is `rules-order`'s | **The follow-up round reported at 21:30 with nothing open**: `E2RUN-12` (`run_attempt` puts the run's `<plugin>/bin` first on the session's PATH and records `path_entry` in `command.json`; the variable strip is hygiene, tested alone; the driver's comments and `spec/packaging/e2e-story-tier.md` say what item 99 says), `E2RUN-10` (the story script's `NOT_ON_PATH_SUMMARY` names the failed shell snapshot and a remedy that works), `E2RUN-11` (the SIGINT test sets its own handler), `-C2-1` (a test per leg of the who-delivered check); the confirmer broke each fix in a scratch copy, and on a copy of the second real run `run.py story --dir <copy> --assert-only` exits 0 with every check ok. The whole suite ran twice on this tree inside the round (fixer: 1 failed, 1,615 passed; confirmer: 2 failed, 1,614 passed; each failure a latency bound or a race under a load of 300 and more, in files the round did not touch, passing alone); the orchestrating session ran the driver's and the fixture's tests with those by themselves (102 passed), and build check, 30 of 30 and the node suites are green; **the all-checks run started at 21:33 is the third whole-suite run and is still going** (`U/.check/main/summary.txt`). Scanned and **committed by path as `b6e149dc`** (29 files under `next/`), signed. Two things the confirmer noticed and did not count: a relative `--dir` leaves `--plugin-dir` and the PATH entry relative to the session's directory (there before the round); one ambiguous phrase in the ledger's wording. Record commit `625c7298` (signed). **The cheap tier, third run, 21:42 to 21:45: passed** (`~/.cache/vsdd-factory/e2e/story-20261127-034225-9409/`; saved as `rewrite/findings/results/first-run-cheap-3.json`): the documented command unchanged, at a load average above 300; `ok: true`, all 12 counted checks and the uncounted one, 1 attempt, 2 turns of the main session, 196.7 seconds, 0.48 dollars, 6 agent starts (cap 12), nothing improvised, `delivered by S-1.01 · deliver-1`; 17 slow-hook lines (the load); the platform's session folder is left under the home's projects folder, as the report says (the user's leftovers item). `E2RUN-1` and `E2RUN-2` are shown fixed. **The roster tier, 21:46 to 21:57: passed** (`~/.cache/vsdd-factory/e2e/story-20261127-034628-0984/`; saved as `rewrite/findings/results/first-run-roster-1.json`): `cd next && uv run --no-sync python -B tests/e2e/run.py story --tier roster`; `ok: true`, all 12 counted checks and the uncounted one, the tier reached every step, 1 attempt, 2 turns, 644.5 seconds, 1.26 dollars, 6 agent starts, nothing improvised; 18 slow-hook lines. **The first real story run counts as passed** (D37: cheap first, then the roster). Spent on real story runs on 2026-11-26: 0.84, 0.40, 0.48 and 1.26 dollars. **The hold ended as `ORCHESTRATION.md` 5.3 gives it:** the stack replayed on the trunk's tip `752bf834`; `unit.sh check seam-2 full` green at 02:30 (build check, 30 of 30, node, spec lint, pytest 2,177 passed, 1 skipped, the cross tests among them); the story run from the top's worktree, 02:30 to 02:36 (`~/.cache/vsdd-factory/e2e/story-20261127-083038-cde5/`, saved as `results/first-run-stack-1.json`): all 13 checks, 1 attempt, 353 seconds, 46 cents, no rule blocked an ordinary command; `HOLD` removed; `unit.sh land seam-2` moved the trunk forward to `d8774549`. Nothing is left of this row |
| Wave 1, `init-detect` (S1), in `U/init-detect`: **closed, sealed and on the stack** | (runs `wf_4ede2346-1fc` and `wf_2961732b-3a6`, finished) | Results: `rewrite/findings/results/widen-init-detect.json` and `widen-init-detect-r3.json` | Its third round reported at 15:21 on 2026-11-26: the five findings confirmed fixed (the blocker with them: a `.git/info/exclude` that is not UTF-8 keeps its bytes), two minors from its first confirmation fixed in a second pass, one minor left (`widen-init-detect-r3-C1-1`: one more row for the differential test against `make`), for `config-set` (S1, wave 2); pending owner records written. Sealed as `d16b09b4` (signed; `slip` and `scope` silent). Marks `built`, `fix-1`, `fix-2`, `widen-init-detect-r3-1`, `-2` | On the stack; see the stack's row |
| Wave 1, `records-locks` (S2a, S2b), in `U/records-locks`: **reported and sealed** | (run `wf_f95f4f60-c8d`, finished) | Result: `rewrite/findings/results/widen-records-locks.json`; args: `rewrite/plans/widen/launch/widen-records-locks.json` | Reported at 07:23 on 2026-11-26: 43 new tests; its review raised five majors (two on the path of ordinary use, both in the push), all fixed and confirmed in two passes. Three minors are left, none on the path of ordinary use (`WR-records-locks-6`, `-7`, `-C2-1`: the push's fault handling as one handler, and three tests), for `status` (S2b, wave 2); the builder's `WB-records-locks-1` (two schema fields) is for `schemas`. Their outcome and triage files wait in `rewrite/findings/pending/` for the landing (its `README.md` says why). `slip` and `scope` print nothing. Sealed at 07:26 as `3f088a69` (signed). Its cross test with `init-detect` (`next/tests/cross/test_init_detect__records_locks.py`) first runs on the stack | `unit.sh stack` when `init-detect` is closed and on the stack below it; then `check <top> full` |
| Wave 1, `catalogue` (S1, C2), in `U/catalogue`: **closed; its fourth round is in; on the stack, replayed on the trunk's tip** | (run `wf_b9e9f2f7-02d`, finished) | Results: `rewrite/findings/results/widen-catalogue.json`, `-r3.json`, `-r4.json` | Its third round closed it at 17:04 with nothing open; stacked above `records-locks` as `8ed26feb`. **The full check of the stack with it (17:06 to 17:52) is red: 16 failed, 22 errors** (`U/.check/session-rules/pytest.txt`), three collisions the unit could not see alone: `STACK-catalogue-1` (blocker: the flush rejects the story-ready fixture's `SS-01.md`, "depends_on must be a list, got str", so the fixture cannot be loaded and the real story run could not start on this stack), `-2` (a test imports `_cycle` from `tests/unit/story_ready.py`, which step 6 removed), `-3` (its cross test with `records-locks`: a delivered story lists as draft, the accepted ADR case fails, `new contract` is not refused while locked). The four-unit stack below it was green. Launched at 17:54 in the stacked worktree | **The fourth round reported at 00:22 on 2026-11-27**: the three stack findings fixed and confirmed. `STACK-catalogue-1`: the design admits the fixture's `depends_on: ""` (the registry's own emptiness marker), so the unit's check was the side to fix: `""` is the flat form of an unset optional list or reference cell, stated in `artifacts.py` and in `spec/topics/artifact-rules.md`; the fixture is unchanged. `-2`: the test registers its cycle itself. `-3`: the cross test's fixtures were at fault (records in unregistered cycle directories, a spec decision opened without its digest); promise P2 holds as built. Two minors left, both answered: the spec's cell list (corrected by the orchestrating session in the unit's commit; the file is now a sanctioned hunk, `catalogue hunk rewrite/spec/topics/artifact-rules.md`) and the SIGINT test (fixed on the trunk by `E2RUN-11`). Sealed (`slip` and `scope` silent). **Its pending owner record is written** (`rewrite/findings/pending/outcomes--orchestrator-widen-catalogue.json` and `triage--widen-catalogue.json`, 18:58): the three minors its rounds left are answered by the orchestrating session (`conventions.md`; the `STATUS_ROWS` signature in `ORDER.md` and the plan; the hunk line), the fixer's three duplicates are rejected, `WR-catalogue-F1-2` is fixed in `spec/packages/S1.md`, `WB-catalogue-5` by the spec pass; `WB-catalogue-2` and `WR-catalogue-F1-1` go to `walls-read` (launch note and a hunk line for `commands/path.md`), `WB-catalogue-6` to `config-set`, `WB-catalogue-1`, `-3`, `-4`, `-8` to `close-out` |
| Wave 1, `registers-spikes` (S6), in `U/registers-spikes`: **closed, and on the stack above `walls-write`** | (run `wf_fb73afa8-7db`, finished) | Results: `rewrite/findings/results/widen-registers-spikes.json` and `widen-registers-spikes-r3.json` | Built, reviewed (9 majors, 3 on the path of ordinary use), fixed and confirmed twice, then a third round that reported at 19:00 on 2026-11-26 with **nothing open**: the cache is returned again behind another agent's open entry (`-C2-1`), two missing tests and two stale spec sentences done, and a follow-up of its first confirmation (one predicate in two homes) folded in a second pass. Sealed (`slip` and `scope` silent) and **replayed onto the stack's committed top `7bbed381` as `932ce3b3`** without a conflict; its cross test with `catalogue` (`tests/cross/test_catalogue__registers_spikes.py`) passes there with the unit's seven test files (85 passed), which also closes `WB-registers-spikes-1`. **Pending owner record written** (`rewrite/findings/pending/outcomes--orchestrator-widen-registers-spikes.json`, `triage--…`): `-14` and `-F1-1` for `spike-bounds`, `-C2-2` for `jobs-rest`, `P3SEAM-18` part 4 for `prelude` and the spike workflow's unit; the spec sentences it left for the orchestrating session are applied (`topics/spikes.md` with the blueprint's definition and full person row, C11 of `conflicts/workflows.md`, P-4 of `conflicts/people-repair.md`, the `spike_entry` sentence of `topics/state-api.md`), which closes `AU-P2-15`, `AU-S2-14`, `WB-registers-spikes-2` and `WR-registers-spikes-F1-2` | No full check at its level yet: the levels below are red until `catalogue-r4` and `walls-write-r4` are in. When they are: replay it with the rest (`unit.sh stack …`), then the full check |
| Wave 1, `session-rules` (H9, H1; the hook core), in `U/session-rules`: **closed, sealed and on the stack** | (run `wf_64008b98-56e`, finished) | Result: `rewrite/findings/results/widen-session-rules.json`; args: `rewrite/plans/widen/launch/widen-session-rules.json` | Reported at 13:52 on 2026-11-26: its review raised 1 blocker and 3 majors on the path of ordinary use; two passes fixed them. Left, none on the path: `WR-session-rules-10` and `-C1-1` (`hooks selftest` and `explain` on malformed or unreadable input) for `status` (H9), `-C2-1` and `WB-session-rules-2` for `hook-core` (H1), `WB-session-rules-1` for `ci`, `WSR-2` for `status`, `WSR-3` for `rules-order`; `-C1-5` was a missing `paths.txt` line, added. Pending owner records in `rewrite/findings/pending/`. Sealed, then **stacked at 13:54: `seam-1` replayed on the trunk's new tip `4ee27b22` as `c092097e`, `session-rules` on it as `47278467`; the quick check of the top is green (build check, 30 of 30, node)**. The full check of the top is not run yet | On the stack, fully checked; seam 2 is cut from it |
| Wave 1, `walls-write` (H3), in `U/walls-write`: **closed; its fourth round is in; on the stack, replayed on the trunk's tip** | (run `wf_5e964513-b4b`, finished) | Results: `rewrite/findings/results/widen-walls-write.json`, `-r3.json`, `-r4.json` | Its third round reported at 17:25 on 2026-11-26: the three findings fixed (device targets are judged form by form again; the memory folder by the transcript's folder), with the stray-path class closed by identity; left, none on the path: `widen-walls-write-r3-C2-1` (a case variant of the root's own name still gets a wrong extra form) and `-C2-2` (a guard without a test), both for `walls-read` (H3), which gets hunk lines for `hooks/paths.py` and `tests/hooks/test_classes.py` in `wave-1/paths.txt`; two flaky tests of other units for `survey-plan` and `jobs-rest`. Pending owner records written. Sealed, and replayed onto `session-rules` as `7bbed381` (an additive conflict in `hooks/registry.py` resolved by the helper: both units' rows kept); quick check green. **Its cross test with `session-rules` then ran for the first time and three of four tests failed** (`vsdd explain` and `vsdd rules` answer "not an initialised project" in the test's project; `hooks selftest` reports the write wall's own case `launch_failed`): findings `STACK-walls-write-1` and `-2`, to this round, launched at 17:29 in the unit's worktree on the stack **The fourth round reported at 00:48 on 2026-11-27**: both stack findings fixed and confirmed by one change, in the cross test's own fixture (`HOME` beside the project and never the project itself; `PATH` carried, because `hooks selftest` hands the caller's environment to each launcher); the cross test passes 4 of 4, and the confirmer ran the real launcher by hand. **Its second pass then answered a finding that was `catalogue`'s, the other way round from `catalogue`'s own round** (the fixture changed to `[]`, a sentence in `spec/artifacts/subsystem.md` saying a quoted empty list is refused, an edit of `catalogue`'s test). `unit.sh scope` named the three files; **the orchestrating session put all three back before the seal**, so the commit holds the cross test's fix alone (the mark `widen-walls-write-r4-2` keeps the rest). Its three leftovers are answered in the pending record: `-C1-1` fixed by `catalogue-r4`, `-C2-1` rejected (its sentence is gone), `-C2-2` (the SIGINT test's fixed 2-second timer) for `e2e-story` with `seam-2-C1-4`. Sealed and **replayed onto `session-rules` on the trunk's tip as `8d6ad636`**; `registers-spikes` replayed onto it as `afcc5187` | Nothing of its own. `walls-read` is cut from the stack's top once `gate-guard` is sealed, replayed and the top is fully green |
| Wave 1, `gate-guard` (H6), in `U/gate-guard`: **on the stack above `registers-spikes`; fourth round in flight** | `wmolrxtp7`, `wf_4f8d01e9-1be` (`widen-gate-guard-r4`, launched 20:48). Finished: `wfkq09t0q` (`widen-gate-guard-r3`) | `rewrite/workflows/widen-fix-open.js`; `rewrite/plans/widen/launch/widen-gate-guard-r4.json`; results `rewrite/findings/results/widen-gate-guard.json` and `widen-gate-guard-r3.json` | The third round reported at 20:43 on 2026-11-26: the four findings it was given are closed with the change of approach (one rule per argument position; a generated test with a row per alternative), 19 mutants broken by the confirmer. **Two majors left, neither on the path of ordinary use:** `widen-gate-guard-r3-C2-1`, a regression its second pass opened (an attached `-W` or `-X` value that holds an `m` or a `c` stops the reading of the script operand: `python3 -Wmodule <worker>` passes again), and `WR-gate-guard-12`, the open list restated (`uv run -m <value option> vsdd.cli`, a bundled `-mq`, `python3 -m runpy vsdd.cli`; the rest is the user's answer to D39 question 9 and stays the limit). Sealed (`slip` and `scope` silent) and **replayed onto `registers-spikes` as `987f835f`** (the additive file `hooks/registry.py` joined by the helper). On the stack its cross test with `session-rules` ran for the first time: 3 of 4 pass; `test_x3` fails because the test's own `_dispatch` hands `vsdd hooks selftest` an environment without `PATH`, so every case is `launch_failed` (the same fixture defect `walls-write-r4` fixed in its cross test). **The fourth round carries all three** (`-C2-1`, `-12` parts 2a, 3a and runpy, `STACK-gate-guard-1`), each with a measured fix. Not its own, with owners: `WR-gate-guard-11` (`rules-order`), `WB-gate-guard-1` (`walls-read`) | Save as `widen-gate-guard-r4.json`; **run `unit.sh scope gate-guard` and put back any file outside its lines before the seal**: its first confirmation (under the script as it was before 01:10) listed `catalogue`'s red level as `widen-gate-guard-r4-C1-2`, so its second pass may have changed the fixture, `catalogue`'s test or `artifacts.toml`, as `walls-write`'s did; the same holds for `auto-allow-r4`, `ci-r3` and `cycles-r4`. Then seal, replay above the trunk, replay `auto-allow` onto it. Its pending owner record is written for everything that no longer changes (`rewrite/findings/pending/outcomes--orchestrator-widen-gate-guard.json`, 02:13: `-11`, `-F2-1`, `-F1-1` for `rules-order`; `-F2-2` for `walls-read`; `WB-gate-guard-2` for `lint`; `-3`, `-4` for `hook-core`; `-5` for the next probe round; `D33-4` for `team-claims`); the round's own leftovers (`widen-gate-guard-r4-C1-1`, a shell's bundled `-lc` read differently from `-c`) are added when it reports. Then `walls-read` can be cut once the top is fully green |
| Wave 1, `export` (T5), in `U/export`: **built, reviewed, two fix passes; on the stack above `registers-ideas`; third round in flight for a blocker** | `w0p08agoz`, `wf_171066ca-74a` (`widen-export-r3`, launched 02:08 on 2026-11-27). Finished: `wuqcy7xux` (the build run) | `rewrite/workflows/widen-fix-open.js`; `rewrite/plans/widen/launch/widen-export-r3.json`; result `rewrite/findings/results/widen-export.json` | The build run reported at 02:02 on 2026-11-27: all of T5 (54 unit tests and 5 real-engine tests; the real engines tried in a temporary cache), the review's 17 findings through two passes, eight left. **One is a blocker on the path of ordinary use, caused by a fix:** `stop_group` calls `os.waitid`, which CPython lacks on macOS before 3.13, so on the floor interpreters every drawio render ends in an internal error (`WR-export-C2-1`). Three majors and a minor sit in the same stopping and reporting code (`-C1-3`, `-C2-3`, `-C2-5`, `-C2-4`); the third round carries the five. The last fixer had hand-edited `rewrite/findings/ledger.json` (`-C2-2`): **put back by the orchestrating session before the seal** (`scope` named it). Sealed and **replayed onto `registers-ideas` as `2cf37cfa`**; on the stack its static checks are green and its own tests, the lint suite and the corpus give 271 passed, 6 skipped: no seam failure. Not its own, with owners: `WR-export-16` (the open list of Markdown forms: T5's later work and the export skill's unit), `WR-export-17` (`jobs-rest`) | Save as `widen-export-r3.json`; `slip`, `scope`, seal; its pending owner record (`WR-export-16`, `-17`, the builder's XF1 to XF6); `preview` stands above it; `doctor`, `lint`, `agents-product` and `agents-support` (wave 2) wait for it |
| Wave 1, `ci` (B7), in `U/ci`: **built, reviewed, two fix passes; on the stack above `seam-2`; third round in flight** | `wfj9zzmza`, `wf_6bd395ee-7c5` (`widen-ci-r3`, launched 23:43). Finished: `wf88ynqba` (the build run) | `rewrite/workflows/widen-fix-open.js`; `rewrite/plans/widen/launch/widen-ci-r3.json`; result `rewrite/findings/results/widen-ci.json` | The build run reported at 23:40 on 2026-11-26: `next/.github/workflows/ci.yml` with the four jobs and three lint files (31 breaks bit); the review's 14 findings went through two passes, seven left, none on the path of ordinary use. Sealed (`slip` and `scope` silent; `WR-ci-11`'s false sentence in `spec/packaging/ci.md` replaced by D39's words by the orchestrating session before the seal) and **replayed onto `seam-2` as `92e664ea`**. On the stack the lint suite gives 208 passed, 2 skipped, 1 failed: `test_coverage_examples` example E2 adds `tests/cross` to a testpaths list that, with seam 1, already holds it (`STACK-ci-1`). **The third round** carries that with four findings that have exact fixes in the same file: `WR-ci-C2-1` (four untested branches of the pytest-line parser), `-C2-2` (a job-level `if` refused for every pytest job, which would make `e2e-smoke` edit this unit's test), `-C1-1` (matrix `include` and `exclude`), `-C1-3` (one helper for action names). Left for `lint-close` (wave 6): `WR-ci-8`, `WR-ci-12`. The builder's findings: `WB-ci-1` (`CI-F1`) and `-2` (`CI-F2`) and `-4` (`CI-F4`, with its hunk in `rewrite-layout.md`) are `lint`'s by its plan; `-3` done earlier; `-5` applied now (a sentence in `spec/packaging/sample-project.md`); `-6` and `-7` are corrections of the plan's wording that need no change | Save as `widen-ci-r3.json`; `slip`, `scope`, seal; its pending owner record (the list in the cell to the left, plus the round's leftovers); the root `.github/workflows/next.yml` after it has landed (D39, answer 15) |
| Wave 1, `auto-allow` (H6), in `U/auto-allow`: **closed; on the stack above `gate-guard`; a one-test seam round in flight** | `w7gkec9df`, `wf_f6020e60-c83` (`widen-auto-allow-r4`, launched 20:52). Finished: `wdpxotufj` (`widen-auto-allow-r3`) | `rewrite/workflows/widen-fix-open.js`; `rewrite/plans/widen/launch/widen-auto-allow-r4.json`; results `rewrite/findings/results/widen-auto-allow.json` and `widen-auto-allow-r3.json` | The third round reported at 20:46 on 2026-11-26 with **nothing open**: the cross fixtures run the rule at `core`, an Edit through a directory link in the main checkout gets no permit again, the snapshot fixture sees a rewrite; a follow-up of its confirmation (an untested branch) closed in a second pass. Sealed (`slip` and `scope` silent) and **replayed onto `gate-guard`'s committed head as `89484fce`**. On the stack its three cross tests ran against the real rules for the first time, with its own test files, the corpus and the rule tables: **204 of 205 pass**. `test_vsdd_decide_asks_at_core` (`tests/cross/test_gate_guard__auto_allow.py`) fails: it expects the main session's `vsdd decide x` to ask, and the real gate-guard refuses it as `person_only`, which is what gate-guard's spec promises; the test was written against a stand-in. The round `widen-auto-allow-r4` corrects the test (`STACK-auto-allow-1`: no permit from the rule, the block from the gate). **Pending owner record written** (`rewrite/findings/pending/outcomes--orchestrator-widen-auto-allow.json`, `triage--…`): `WB-auto-allow-2` (major: a `cd` in a pipeline), `-F1-1`, `-F1-3` for `rules-order`; `-F1-2`, `WB-…-3`, `-4` for `hook-core`; `-6` for `skills-control`; `-7` for `lint` with `CI-F2`; `-1` for `close-out`; `-5` fixed in `spec/topics/tool-call-approval.md` | Save as `widen-auto-allow-r4.json`; `slip`, `scope`, seal; replay onto `gate-guard` when its fourth round is sealed; full check with the stack |
| Wave 1, `observe` (T3), in `U/observe`, cut from `f8db295b` | `wdud8hjmg`, `wf_6343a34e-8fa` | `rewrite/workflows/widen-build-unit.js` (as corrected at 16:00: `check.py static`, the clone); `rewrite/plans/widen/launch/widen-observe.json` | Launched at 17:04; building | Next action 2 |
| Wave 1, `registers-ideas` (S6), in `U/registers-ideas`: **closed; on the stack above `seam-2`** | (run `wf_d2a14494-132`, finished) | Result: `rewrite/findings/results/widen-registers-ideas.json` | The build run reported at 01:57 on 2026-11-27 with **nothing open**: the five commands as `vsdd.state.registers` with their `cmd_*` modules (59 tests, 30 breaks), the review's 14 findings closed in two passes. Sealed (`slip` and `scope` silent) and **replayed onto `seam-2` as `ca5abcf3`** without a conflict. On the stack: static checks green; its cross test with `catalogue`, its own test files, `registers-spikes`' and seam 2's schema test give 164 passed. **Pending owner record written** (`rewrite/findings/pending/outcomes--orchestrator-widen-registers-ideas.json`, `triage--…`): `WB-registers-ideas-1` (major: nothing calls `registers.apply_selection`, so a registered idea stays `proposed`) for `survey-plan`, in its launch notes; `-2` and `-3` applied to the spec by hand (`conflicts/commands.md` items 14 and 15; the stored input path in `workflows/discover.md` and `topics/state-layout.md`) | Lands with the second landing: replayed onto the trunk after the first, then `unit.sh check registers-ideas full` |
| Wave 1, `cycles` (S3, S2a, S4), in `U/cycles`: **closed; on the stack above `ci`; a one-fixture seam round in flight** | `wrvdz9n9a`, `wf_45597314-a5f` (`widen-cycles-r4`, launched 00:02 on 2026-11-27). Finished: `wp7pjgd5b` (`widen-cycles-r3`) | `rewrite/workflows/widen-fix-open.js`; `rewrite/plans/widen/launch/widen-cycles-r4.json`; results `rewrite/findings/results/widen-cycles.json` and `widen-cycles-r3.json` | The third round reported at 23:57 on 2026-11-26 with **nothing open**: a change request accepted once can make every transition (the size cap is measured against the largest later write; the cycle id width is one name, `cycles.CYCLE_ID_MAX`), the accented name asserted exactly, the unreached branch reached, the note cut tested, an id returned once. Sealed (`slip` and `scope` silent) and **replayed onto `ci` as `06a4d875`** without a conflict. On the stack its three cross tests (with `catalogue`, `records-locks`, `registers-spikes`) pass; of the unit's own tests 51 pass and 2 fail (`test_cycles_settlement.py`, both T10 tests): the fixture `request_row(with_d3=False)` leaves the shipped `[change-request]` row alone, and on the stack `catalogue`'s row already carries the keys `decision` and `spike`, so the cases that expect a refusal 'under the shipped row' are not refused. The product code is right; the round `widen-cycles-r4` makes the fixture take the keys out (`STACK-cycles-1`). **Pending owner record written** (`rewrite/findings/pending/outcomes--orchestrator-widen-cycles.json`, `triage--…`): `WB-cycles-1`, `-2` and the rest of `AU-S2-04` for `close-out`; the rest of `P3OPS-14` and `CL-R2` for `survey-plan` and `survey-story` (in wave 2's launch notes) and `story-rest` | Save as `widen-cycles-r4.json`; `slip`, `scope`, seal; replayed with the stack; `gate-plan` and `importer` (wave 2) wait for it |
| Wave 1, `preview` (K3a), in `U/preview`, cut from `f8db295b` | `wib9umspf`, `wf_7bbf66a8-30a` | `rewrite/workflows/widen-build-unit.js`; `rewrite/plans/widen/launch/widen-preview.json` (the note as launched differs from the saved file in one passage: the builder proves the program creates its own data directory under a `mktemp -d` path, never under a person's Claude Code configuration directory, and starts no session; whether the platform admits the skill's Bash call with the real data folder is for a probe) | Launched at 18:29; building | Next action 2 |
| Wave 2 planning, group `state` (survey-plan, status, config-set, importer, schemas, team-core, flags-core): **reported** | (run `wf_328881f4-1b9`, finished) | Result: `rewrite/findings/results/widen-plan-wave2-state.json` | Reported at 13:23 on 2026-11-26: seven plans, a seam review of 25 findings (2 blockers, both across groups; 13 majors), all decided in `wave-2/RESOLUTIONS-state.md` (22 fixed in the plans; 3 need the close to change files outside the group). `survey-plan` is split: its story-path rewrites are section 4 of that file, for a unit after the first real run | Next action 4 |
| Wave 2 planning, group `rules` (hook-core, rules-order, artifacts-rule, spike-bounds, rules-secrets): **reported** | (run `wf_dad0accb-a5c`, finished) | Result: `rewrite/findings/results/widen-plan-wave2-rules.json` | Reported at 13:34 on 2026-11-26: five plans, a seam review of 20 findings (3 blockers, each an interface of the hook core that two plans had in different forms; 6 majors), all decided in `wave-2/RESOLUTIONS-rules.md`. Measured by the `rules-order` planner through the real hook runner: eight ordinary read-only git forms are blocked at the base, and three defects no ledger entry carried (merge-guard falls back to develop/main under an invalid `factory.toml`; an unreadable place counts as no project; grounding answers grounded when the cited file cannot be read) | Next action 4 |
| **Wave 2's planning is closed** (reported 14:50 on 2026-11-26) | (run `wf_fc5cd22d-4ee`, finished) | Result: `rewrite/findings/results/widen-plan-close-wave2.json`; `wave-2/ORDER.md` (the fence and one story-path rule, 29 units, seam 2's six items, promises P1 to P30, the stack), `wave-2/paths.txt` (601 rules), `wave-2/RESOLUTIONS.md` | The cross review found no blocker and 4 majors; with the 33 findings the groups left open, 48 are fixed in the plans, 1 rejected, 3 need a person. A twenty-ninth unit, `survey-story`, holds the story-path part cut from `survey-plan` (its plan was written at the close and has had no review). Five units wait for the first real run and its fix round: `rules-order`, `jobs-rest`, `origin-manifest`, `verdicts-rest`, `survey-story`; no agent unit is stacked before that fix round. `triage/widen-wave3.json` is written (54 entries) | **What the orchestrating session owes, from `wave-2/RESOLUTIONS.md`:** section 3 (eleven items: the master `ORDER.md` row of `survey-story`, `SHARED-FILES.md`, `additive-files.txt`, the triage, `unit.sh` and `ORCHESTRATION.md` naming `check.py static`, the launch notes), section 4 (the spec pass, 12 texts), section 5 (probe round 9, 15 probes, plus which inherited variable keeps a plugin's `bin/` off the path), section 6 (23 questions for the user, each built on its default). Then seam 2 is cut from the stack's top once the top has passed a full check, and the wave's units as their After units reach the stack |
| **Probe round 9**: run and checked independently (reported 16:38 on 2026-11-26) | (run `wf_ddc4c432-e4b`, finished) | Result: `rewrite/findings/results/widen-probes-9.json`; evidence `rewrite/spike/probes-round-9/` (`CHECK.md` holds over each group's `RESULTS.md`) | 15 of 16 legs settled; the check corrected four conclusions by rerunning them. **P9-16 corrects the orchestrating session's own reading of the first real run:** no `CLAUDE*` variable keeps a plugin's `bin/` off the path. The cause is a failed shell snapshot at session start (a 10-second limit, passed under this machine's load) and the login-shell fallback that follows, whose path holds no entry of the plugin; a path entry given to the session survives it. `E2RUN-2` is restated; `E2RUN-9` (major, for `hook-core`) makes the hook runner's rewrite of a vsdd call put the plugin's `bin/` first on that call's path, so the product no longer rests on the platform for it. The other legs: `spike-bounds`, `rules-secrets`, `agents-*`, `status`, `gate-wave`, `doctor` as planned; `artifacts-rule` takes two more rows and drops `MultiEdit`, which does not exist; `origin-manifest` is cut with `ASCII_ONLY = False`; P3's planning reads `CLAUDE_CODE_SKIP_PROMPT_HISTORY` by truthiness. The check's list, unit by unit, is `rewrite/plans/widen/wave-2/LAUNCH-NOTES.md`. **The evidence folder was redacted by the orchestrating session** (the home name, the per-user temporary folder, a credential field, three listings of the shell path, two over-long result files; two stray paths deleted) and scans clean; not committed yet. Four prober findings are withdrawn or superseded (`outcomes/orchestrator-probes-9.json`) | The apply round below; then commit the evidence with the platform record. **After the driver fix round reports:** a short follow-up (`step6-first-run-fix-4`) so that `run_attempt` prepends the run's `<plugin>/bin` to the session's PATH and the variable strip is tested as hygiene only (the round in flight was given the first, wrong cause) |
| **Probe round 9 applied to the platform record**: done and committed | (run `wf_d821c6b2-4ec`, finished) | Result: `rewrite/findings/results/probes-9-apply.json` | Items 84 to 99 are `rewrite/spec/topics/platform-proven-7.md` (item 99 is the failed shell snapshot and the login-shell fallback; the snapshot is taken as the session's first Bash call starts; a path entry the driver puts first survives the fallback, moved behind the system directories). The three minors it left for the orchestrating session are done by hand (a launch-note sentence; four status sentences in packaging files; two tables worded by value). `PR9-session-2` is rejected. Four unit-owned parts are ledger entries `P9A-3a` to `-3d` (P1 and T1, P4, K1, B8). Committed with the redacted evidence as `883fd3c1` | Nothing: the correction of `spec/packaging/e2e-story-tier.md` is in the follow-up `step6-first-run-fix-4`, in flight |
| **Wave 2's spec pass and record items**: done (reported 15:50 on 2026-11-26) | (run `wf_543a0151-3e4`, finished) | Result: `rewrite/findings/results/widen-wave2-spec-pass.json` | The twelve spec texts are in the spec (four applied by their meaning, as the result says); the master `ORDER.md` has `survey-story`; `SHARED-FILES.md`, `additive-files.txt`, `ORCHESTRATION.md` 3 and `REVIEW-CHECKLIST.md` are brought up to the close; the triage has the takers it could name (`triage/widen-later.json` is new), and the result lists the ids the ledger does not hold yet, with their takers. Done by the orchestrating session since: `spike-walled` added to wave 3 of the master order (D40, answer 11); `resolve_generated.py` names the workflow manifest; `sections.py coverage --write-index`; a ledger source for `W2SP-1` to `-6` | The two unit scripts are corrected (`check.py static`; a clone of the unit's last mark for a break copy; the script check of `ORCHESTRATION.md` 3 prints nothing). `PACKAGES.md` names `spike-walled` (rows C2, S6, H8). `wave-2/LAUNCH-NOTES.md` holds the answers of D40 and what wave 1 built, and gains a line as each unit hands something on |
| **Seam 2** (six items, `wave-2/ORDER.md` 3), in `U/seam-2`: **built, confirmed, sealed and on the stack above `auto-allow`** | (run `wf_b186be53-133`, finished) | Result: `rewrite/findings/results/widen-seam-2.json` | Reported at 21:58 on 2026-11-26. The six items are built as written (the build's name sets, the check's list of the 51 design schemas, the relayed outputs, the public gate list `gate_evidence.GATES`, the agent tables for twenty agents, eight corpus entries); the confirmer broke 24 of 25 mutants in the first pass and the fixer closed the gap. Five findings were left, none on the path of ordinary use, **all with owners** (`rewrite/findings/pending/outcomes--orchestrator-widen-seam-2.json`, `triage--…`): `seam-2-C1-1` (a literal 51 in its schema test), `-C1-2` (the id-to-path sentence in a method with no `path`-form owner; SA-e now carries the one departure) and `-C1-3` (two tests that read the spec, now on `CI-F2`'s list in `wave-1/ci.md`) for `lint`, with a hunk line in `wave-2/paths.txt`; `-C1-4` for `e2e-story` (hardening of the SIGINT test; its cause is fixed on the trunk by `E2RUN-11`); `-C2-1` answered by the orchestrating session: **the seam's fixer had changed `test_e2e_probe.py` and `fake_claude.py`, which are not its files and which the trunk's `b6e149dc` changes differently; both were put back to the seam's base before the seal** (the mark `seam-2-2` keeps the removed change). Sealed (`scope` silent), **replayed onto `auto-allow`'s committed head as `19097ed2`** without a conflict. On the stack: build check clean, 30 of 30, and `tests/lint`, the gate list tests, `test_step_results.py` and the corpus of ordinary commands (with its eight new entries, against every rule on the stack) give 220 passed, 1 skipped | Replayed with the stack when the four fix rounds below it are sealed; the full check of the top then covers it. Wave 2 units are cut from it once that check is green: `unit.sh new <key> widen/seam-2`, then `python3 rewrite/tools/make_unit_args_w2.py <key> --checks "<the top's check results>" <in-flight keys>` (new, 22:08: it reads the unit's row of `wave-2/ORDER.md` 2 and carries every line of `wave-2/LAUNCH-NOTES.md` that names the unit, word for word; dry-run with `--base <commit>`). Ready by their After columns once the top is green: `config-set`, `schemas`, `team-core`, `hook-core`, `artifacts-rule`, `baseline`, `gate-wave`, `verdicts-rest`, `agents-builders`, `agents-analysis`, and `delivery-pr` (the one unit not cut from seam 2); the rest wait for `cycles`, `walls-read`, `export`, `ci`, `observe`, `preview` or a unit of their own wave |
| Wave 2, `delivery-pr` (G4a), in `U/delivery-pr`: **building** (the first unit of wave 2; stage A of `wave-2/ORDER.md` 8) | `wc3xv81kx`, `wf_ca3b6a9c-aa8`, launched 02:12 on 2026-11-27 | `rewrite/workflows/widen-build-unit.js`; `rewrite/plans/widen/launch/widen-delivery-pr.json`, made by `rewrite/tools/make_unit_args_w2.py delivery-pr --trunk --checks "…" <in-flight>` | Cut from the trunk's tip `752bf834` (`unit.sh new delivery-pr`): it is the one unit of the wave that needs nothing below it, not even seam 2. Its notes carry `E2RUN-5` (a delivery called with no session leaves no `pr.merged` event). The tool's `--trunk` form says what the tree lacks (the corpus, the wave 1 rules, the home of cross tests, which it writes all the same) | Save as `widen-delivery-pr.json`; `still_open`; `slip`, `scope`, seal; stack (level 2 of the wave's order, above seam 2); `doctor` waits for it and `team-core` |
| Wave 2 planning, group `gates` (gate-plan, baseline, gate-wave, wave-checks, delivery-pr, verdicts-rest, jobs-rest): **reported** | (run `wf_da8bbffe-268`, finished) | Result: `rewrite/findings/results/widen-plan-wave2-gates.json` | Reported at 13:31 on 2026-11-26: seven plans, a seam review of 27 findings (6 blockers, 10 majors), all decided in `wave-2/RESOLUTIONS-gates.md` (promises P1 to P13, the cross tests, rule R1, the close's lines). Seam 2 carries the gates set; `wave-checks` comes after `gate-wave`; `verdicts-rest` now also waits for the first real run; `jobs-rest` takes `ORCH-12` (`os.waitid` is absent on macOS Python 3.11 and 3.12, measured, so the resolution's first form does not apply there) | Next action 4 |
| Wave 2 planning, group `agents` (agents-product, -analysis, -architect, -builders, -support, -reviewers): **reported** | (run `wf_8817d008-b23`, finished) | Result: `rewrite/findings/results/widen-plan-wave2-agents.json` | Reported at 13:10 on 2026-11-26: six plans, a seam review of 21 findings (3 blockers, 8 majors), all decided in `wave-2/RESOLUTIONS-agents.md` (its section 3 is the close's list). For the close: `tests/lint/test_agent_files.py` must hold twenty agents and seam 2 takes that; `tests/workflows/toys/toy-build.js` names a method `evaluate` that does not exist, so universal test 6 turns red when the twentieth agent file is stacked, and the file is fenced (the orchestrating session's to fix) | Next action 4 |
| Wave 2 planning, group `tools` (doctor, lint, origin-manifest): **reported** | (run `wf_994be00e-45d`, finished) | Result: `rewrite/findings/results/widen-plan-wave2-tools.json` | Reported at 13:28 on 2026-11-26: three plans, a seam review of 25 findings (no blocker, 9 majors), all decided in `wave-2/RESOLUTIONS-tools.md` (22 fixed; one needs a person; one is the close's list). `origin-manifest` owns the O-INSTALL row of `doctor`, after `doctor`; ruff runs over shipped Python and `tools/` only; seam 2 takes the agent tables of `test_agent_files.py`. For the orchestrating session: `rewrite/tools/unit.sh` line 104 and `ORCHESTRATION.md` 3 must name `check.py static` before `lint` is stacked | Next action 4 |

When any workflow reports: copy its result to `rewrite/findings/results/<name>.json` as `{logs, result}`
(the notification gives the output file; never read that file whole into context: load it with a short
Python script and print the parts needed), run `python3 rewrite/tools/findings.py build`, and read
`still_open`. Names: `step6-first-run.json`; `widen-<key>.json` for a unit;
`widen-plan-wave2-<group>.json` for a planning group.

**Not committed in the main checkout** since `4ee27b22` at 13:28 on 2026-11-26: the plans of the wave 2 groups `rules`, `gates` and `tools`, the result of `tools`, and this record. *(The sentence below describes the state before that commit.)* Before it, the last commit was `f8db295b`: step 6's `story-workflow` (built
and confirmed) and `first-run` (in flight) under `next/`; under `rewrite/` the platform record of probe
round 8 with its scrubbed evidence folder, `plans/widen/wave-1/LAUNCH-NOTES.md` and a line of its
`paths.txt`, `plans/widen/wave-2/`, the new tools (`make_unit_args.py`, `wf_status.py`, `wf_stub*.js`,
`run_all_checks.sh`), three workflow scripts (`widen-probes-8.js`, `widen-install-check-fix.js`, and the
notes passed to reviewers in `widen-build-unit.js`), findings and this record. They are committed at the
step 6 boundary (next action 1), staged by path, after the scan for keys, account details and the
markers of the user's private instruction text.

**The session scratchpad is not a safe place.** At some time between 13:54 and 14:53 on 2026-11-26 its
`launch/` and `checks/` folders were removed, by an agent of one of the runs (the scratchpad is shared with
every agent of the session, and it now holds their scratch files). Nothing needed was lost: the launch
arguments of every run are in `rewrite/plans/widen/launch/`, and the task output files are under the
session's `tasks/` folder. Since then the orchestrating session keeps its own scripts in
`U/.orch/` and the checks of the main checkout write to `U/.check/main/` (`run_all_checks.sh`). Any path
in this record that begins `scratchpad/launch/` is gone.

## Where each piece stands

| Piece | State at 22:30 on 2026-11-24 | Record |
|---|---|---|
| Step 1: foundations | Built | `rewrite/LOG.md` |
| Step 2: catch-up, C2, B6 | Built and closed: 57 of 58 findings confirmed fixed; `layer-2a-fix-3-C1-1` left for B6, B5 and W2 | `rewrite/findings/sources/slice-layer-2a-result.json`, `slice-layer-2a-confirm-result.json`, `layer-2a-fix-3-result.json` |
| Step 3 plans | Seven plans, corrected; `ORDER.md` gives order, owners and cross-unit rules | `rewrite/plans/step-3/` |
| Step 3 `state-core` (S1) | Built, reviewed (30 findings), fixed, confirmed; nothing open | `rewrite/findings/results/step3-state-core.json` |
| Step 3 `hook-runner` (H1, B4b) | Built and closed for the slice. The allow-list for approving a `vsdd` call (`ORCH-2`) holds: 6,150 shell runs of texts it accepts, across ten shell setups, ran only `vsdd`. The sixth round pinned the grammar in the tests with an independent checker and a differential test (of 1,163 changes to the grammar tried in a scratch copy, every ASCII one fails a test) and made the bare `/vsdd` program word accepted, as the spec said. One minor is left for H1: the tests do not pin non-ASCII characters, though the code is right on every code point (`step3-hook-runner-fix-6-C2-1`, with the test to add) | `rewrite/findings/results/step3-hook-runner.json` and `step3-hook-runner-fix-3.json` to `-fix-6.json` |
| Step 3 `jobs` (G1) | Built and closed for the slice: 31 findings fixed over four rounds, `MAX_WAIT` raised to 540. Two minor races between overlapping `env start` calls are left for G1 when the build widens, with the instruction to rewrite that logic as one loop under one rule | `rewrite/findings/results/step3-jobs.json`, `step3-jobs-fix-3.json`, `step3-jobs-fix-4.json` |
| Step 3 `records` (S2a, S2b, S4) | Built and closed: every finding of its review and of its four fix rounds is confirmed fixed, `D33-9` included. Nothing open | `rewrite/findings/results/step3-records.json`, `step3-records-fix-3.json`, `step3-records-fix-4.json` |
| Step 3 `jobs-b` (G1, second part) | Built and confirmed; nothing open | `rewrite/findings/results/step3-jobs-b.json` |
| Step 3 `hook-runner-b` (H1, second part) | Built and confirmed: 17 findings fixed, nothing blocker or major open. One symlink case is left for H4 and the reference class for H5 | `rewrite/findings/results/step3-hook-runner-b.json` |
| Step 3 `survey` (S3, first part) | Built and confirmed: its review raised 19 findings (6 major) and the first confirmation 2 more; all 21 are confirmed fixed. Six older findings it built only for the story path are recorded again as left for the packages that widen them. Its builder's three minors have owners (`S3B-survey-2` goes to `survey-2`). A third round (reported 00:50 on 2026-11-25) fixed the `product=` option of `tests/unit/story_ready.py` (`PL6-7`): it no longer copies the product's `.factory/` and takes `[paths]` from the product's own `factory.toml`; five tests in `tests/unit/test_story_ready.py`; confirmed, nothing open | `rewrite/findings/results/step3-survey.json`, `step3-survey-fix-3.json` |
| Step 3 as a whole | Built. Checked on a quiet tree at 23:40: `tools/build.py --check` clean, 30 of 30 checks, 1,039 tests passed with 1 skipped (`tests/hooks/test_latency.py` among them), 27 workflow harness tests, spec lint clean. Snapshot `rewrite-next-1124-2341.tar.gz` | |
| Step 4 `gates` (G2) | Built and confirmed (reported 02:57 on 2026-11-25): its review raised 21 findings (1 blocker, 11 major) and its first confirmation 3 more; all 24 are confirmed fixed. Nothing blocker or major open. A third round on test support (reported 04:36) made the sample's test runner collect plain test functions and keep its report on an import error, and made `gate_project.py` build on the fixed `story_ready` and assert the project's delivery mode and path classes (`ORCH-5`). Two edge cases of the runner (a module that exits or skips at import) are left for the step 6 `first-run` unit. Two step 3 tests of the survey's provisional story position (`test_position_ladder`, `test_position_reviewed_from_closure_verdict`) fail now that real gates are registered: `survey-2` updates them, as `ORDER.md` section 4 gives it | `rewrite/findings/results/step4-gates.json`, `step4-gates-fix-3.json` |
| Step 4 `verdicts` (G3) | Built and confirmed (reported 03:35 on 2026-11-25): its review raised 16 findings (8 major) and its confirmations 5 more; nothing blocker or major is open. Three minors are left for later packages: the replay's round count on a clone with no local records (`S4R-verdicts-15`, for M3 with S3 and G3), one conformance case and a step-name lint. `acs()` in `story_unit.py` is now the one reader of acceptance criteria; `survey-2` keeps it (`ORDER.md` section 4 has the row) | `rewrite/findings/results/step4-verdicts.json` |
| Step 4 `rules` (H5, H7) | Built and closed for the slice after five rounds (the last reported 13:38 on 2026-11-25). Its last confirmation probed about 150 commands through the real hook: every ordinary command of a builder passes and every plain direct command blocks. Decision `ORCH-8` stands: a text rule blocks what it can positively read; tests-first passes the rest because the green and red gates measure it. What protects the integration branch is settled by the user (item 9 of "Waiting on the user"). About twenty findings on unusual spellings are assigned to H5, which does not chase them unless one is a form agents write in ordinary work. The hook runner is inert outside a factory project (`ORCH-6`) | `rewrite/findings/results/step4-rules.json`, `step4-rules-fix-3.json`, `-fix-4.json`, `-fix-5.json` |
| Step 4 stage A as a whole | Checked on a quiet tree at 07:16 on 2026-11-25, with the five `rules` findings above still open: `tools/build.py --check` clean, 30 of 30 checks, 1,326 tests passed with 1 skipped, 27 workflow harness tests and 26 conformance tests, `tests/hooks/test_latency.py` alone in 1.5 seconds, spec lint clean. Snapshot `rewrite-next-1125-0716.tar.gz` | |
| The user's answers of 2026-11-25 | In the design and the step 6 plans: decisions D34 (a spike limit of 0), D35 (the closure records the red and green commits), D36 (only a shipped workflow script delivers a story; adopted, design pending probe round 6) and D37 (speed and quality over cost; the roster-tier run approved), with the team-use answers under D33 and the flag default under D31. Two code changes follow from them: `config.py` accepts 0 for the two spike keys (made by the step 6 `first-run` unit) and the checkpoint writes the `tests` and `implement` entries of a delivered story (the round `step4-survey-2-fix-3`) | `rewrite/spec/decisions-later.md`, `rewrite/findings/results/user-answers-1125.json` |
| Step 4 `survey-2` (S3, second part) | Built and confirmed (reported 13:01 on 2026-11-25): its review raised 12 findings (3 major) and its confirmations 6 more; nothing blocker or major open. Two minors and decision D35 go to a short follow-up round; two builder findings are assigned (G2, W2) **The follow-up for decision D35 is built and confirmed (17:10 on 2026-11-25):** the checkpoint that closes a delivered story writes its `tests` and `implement` entries at the commits of its passing red and green records, and says so loudly when a record is missing; four minors closed with it; one test-only minor (`step4-survey-2-fix-3-C2-1`) is left for S3 (`survey-plan`, wave 2). Row 9 of `rewrite/plans/step-6/ORDER.md` section 5 holds | `rewrite/findings/results/step4-survey-2.json` |
| Decision D36 (only a shipped workflow script can deliver a story) | Designed, reviewed and closed in the design (39 review findings and 10 from two confirming reads, all dealt with; `D36R-F-1` is the user's): a locked recorder rule `script-origin` on the `PostToolUse` of `Workflow`, a build-made manifest of the plugin's scripts, one verdict, three refusals (the survey, the run commands, the step store), public codes by cause. Five packages in the order of work P1, P4, P2, P5, P3 (91 packages in all), built after the first story run as the units `origin-manifest` (wave 2), `origin-verdict` (3), `origin-refusals` and `origin-report` (4), `origin-proof` (5) of `rewrite/plans/widen/ORDER.md`. The stated limit: it stops improvisation, not a session that forges the check's records. 21 ledger entries (`D36-1` to `D36-21`) are left for those builders | `rewrite/spec/topics/script-origin.md`, `script-origin-routes.md`, `script-origin-limit.md`, `rules/script-origin.md`, `tables/script-origin-*.toml`, `registry.d/d36.toml`; `rewrite/findings/results/d36-shipped-script.json`, `d36-fix-2.json` |
| Probe round 7 (B8; wave 1, from the main checkout) | Run and checked independently on 2.1.332 (17:42 on 2026-11-25): 9 of 17 of the prober's results held, four were wrong and are corrected in the ledger (`PR7-1` to `PR7-6`, `rewrite/findings/sources/extra-probes-7.json`); `rewrite/spike/probes-round-7/CHECK.md` holds over `RESULTS.md`. **What bears on the first story run (`PR7-6`, in the step 6 notes):** in two of four typed launches the main session improvised an inline script named after the requested workflow, so only the run record's `script` compared with the plugin's file shows the named run; a budget stop can exit 0 with `subtype: success` while the run record says `killed`, so the driver reads the run record and standard error on every run; SIGTERM leaves no run record. **For later packages:** a workflow survives `/clear` under a new session id (`PR7-3`: the run lock and the D36 verdict meet an unknown id; P4, B8, S2b, H9 decide); a resume works only inside the resumed launching session; a hook past its timeout fails open; the sandbox allowance is not ready, so the sandbox stays off. Still open for a round 8: item 43 on Linux, item 36 from a remote marketplace, the browser half of `S5P-N12`. The pane captures were scrubbed of the session's status line before any commit **Applied to the design at 18:49:** platform items 67 to 72 are `rewrite/spec/topics/platform-proven-5.md`; item 54 has three shapes of a budget stop; `platform.md` tells a driver to read the run record and standard error on every run. `platform.md` and the four newer platform files are each within 60 bytes of the 16 KB limit: the next round starts a `platform-proven-6.md` | `rewrite/spike/probes-round-7/`, `rewrite/findings/results/widen-probes-7.json`, `rewrite/findings/outcomes/orchestrator-probes-7.json`, `rewrite/findings/results/probes-7-apply.json` |
| The marketplace install check (R0; wave 1, from the main checkout) | Built, checked independently and corrected in two passes (18:24 on 2026-11-25). The workflow file installs and validates every marketplace entry in a clean room and asserts the version, that an entry's `sha` is the commit installed, and that its `ref` names that `sha`; it reads the repository only and pins the Claude Code version. Shown each way in a true clean room (`env -i`, an empty HOME, git's own configuration off), over https too. **Not opened as a pull request:** it waits for the user's word and for their answer about the private source (`INST-3`; "Waiting on the user", item 13), at which the check fails, loudly, as built. Left for the short round that applies that answer: `INST-C-1-1` (an `owner/repo` shorthand address) and `INST-C-2-1` (five small corrections of the record). The spec says what the check asserts (`packaging/install-check.md`), and step X1 of the cutover now sets the entry's `sha` beside its `ref` (`INST-7`). Never run: the workflow's own install step, on a GitHub runner | `rewrite/spike/install-check/` (`PATCH.diff`, the workflow file, `RESULTS.md`, `CHECK.md`, `CONFIRM.md`, `CONFIRM-2.md`); `rewrite/findings/results/widen-install-check*.json`; `rewrite/workflows/widen-install-check.js`, `widen-install-check-fix.js` |
| Wave 1 of the widening, planned | **Planning closed at 20:58 on 2026-11-25.** Fifteen unit plans (`rewrite/plans/widen/wave-1/<key>.md`), each written by a Fable planner, reviewed for its seams by Opus (68 findings in three groups, 4 blockers) and across the groups (19 more, no blocker), and corrected: every finding has a line in `wave-1/RESOLUTIONS.md` (the three `RESOLUTIONS-<group>.md` and four `REVIEW-*.md` hold the detail). `wave-1/ORDER.md` is the wave's order (the fence and its two sanctioned hunks, seam 1 with six items, promises P1 to P15, the stack order); `wave-1/paths.txt` has 215 lines, no path with two owners. **Done by the orchestrating session since:** the spec pass, items 1 to 6 (item 7 waits for `export`'s build); `triage/widen-wave1.json` (36 entries) and `widen-wave2.json` (116); owners for what the close handed back; `doctor` after `delivery-pr` in the master order; the `H/shell.py` row of `SHARED-FILES.md`. **Order of building:** 14 units at once (10 from the trunk; `session-rules`, `walls-write`, `gate-guard`, `auto-allow` from `widen/seam-1`), then `walls-read` from the stack's top; `preview` after probe P8-1. **Not yet cut:** nothing is, until the trunk holds a commit with the spec pass, the plans, the helper and the scripts (after `delivery` reports and the checks pass on a quiet tree) | `rewrite/plans/widen/wave-1/`; `rewrite/findings/results/widen-plan-wave1-*.json`, `widen-plan-close-wave1.json` |
| Probe round 8 (the questions of wave 1's planning) | Run and checked independently on 2.1.332 (23:34 on 2026-11-25): of 14 rows, 10 supported, 2 in part, 2 corrected; the check reran the two legs a unit waits on. **P8-1: yes**, both plugin variables are substituted in a typed skill's body, so `preview` is cut as planned (one live check carried into its build). **P8-2: refused**, a plugin hook declared `onFailure: "block"` that outlives its timeout refuses the call, so no watchdog is built and `P3OPS-18` narrows to a lint. A hook's `allow` is honoured in default mode for all four cases `auto-allow` plans; a `Glob` from above the state folder lists its files (`walls-read` gains its prepared branch); an isolated step's `cwd` is its worktree. Not run: P8-12 to P8-14. The prober's findings were corrected in the ledger (`PR8-1` to `PR8-7`). **The evidence folder was scrubbed before any commit:** a compaction record that quoted the session's own context (with the user's e-mail address), an environment listing, and a credential-expiry field in 17 result files are removed; it is not yet committed **Applied to the design at 00:34 on 2026-11-26:** items 73 to 83 are `rewrite/spec/topics/platform-proven-6.md` (its head holds their index rows; `platform.md` has one pointer row and no room left); the last two stale passages were corrected by hand. Not yet committed: the evidence folder, the new topic and `wave-1/LAUNCH-NOTES.md` go into the next commit, at the step 6 boundary | `rewrite/spike/probes-round-8/` (`CHECK.md` holds over `RESULTS.md`), `rewrite/findings/results/widen-probes-8.json`, `rewrite/plans/widen/wave-1/LAUNCH-NOTES.md` |
| The widening plan | Written, reviewed (29 findings, 2 blockers; the reviewer carried the git procedure out in a scratch clone) and corrected: 89 units in seven waves, then cutover; each unit in its own git worktree; a rolling window of about eight in flight; an estimate of 65 to 70 hours of building. Wave 1 (17 units) starts while the slice finishes; nothing of it lands on `rewrite/v1` until the first real run has passed (the hold) | `rewrite/plans/widen/` (`ORDER.md` section 9 says what the orchestrating session does, in order), `rewrite/findings/results/widen-plan.json` |
| Step 5 `agents` (A1, A2b, A4, A5, A6a; the story path's part) | Built and confirmed (reported 19:48 on 2026-11-25): the ten agent files and fifteen method files, stamped from `workflow-lib/agent-shared.md`; `tests/lint/test_agent_files.py`; the deep tests 3 and 6 of the node harness. Its review raised 13 findings (3 major) and its first confirmation one more; all are fixed and confirmed but one minor, which was a decision of the orchestrating session and is recorded as `ORCH-11`. Left with owners: `S5B-agents-2` (the harness's stub answers every gate as green: W2, in the step 6 notes), `S5B-agents-3` (B6). Rows 5 to 8 of `rewrite/plans/step-6/ORDER.md` section 5 hold | `rewrite/findings/results/step5-agents.json`, `rewrite/findings/outcomes/orchestrator-step5.json` |
| Step 4 `delivery` (G4a, local mode) | Built and confirmed (reported 21:37 on 2026-11-25): `vsdd story deliver` as a job, the one refusal list in its planned order, the merge through the project's hooks, adoption after a kill, the conflict merge-in, cleanup and the `pr.merged` event. Its review raised 15 findings (8 major, among them a target branch moved back over a person's commits and a swallowed closure failure, both reproduced) and its confirmations 3 more; all majors are fixed and confirmed. Three minors are left for G4a's unit `delivery-pr` (wave 2): two missing tests and one wrong word in a stored detail on a failure path (`S4R-delivery-15`, `-C1-2`, `-C2-1`). `pr` mode and governed delivery refuse out loud. **Step 4 is complete: five of five units** | `rewrite/findings/results/step4-delivery.json`, `rewrite/findings/outcomes/orchestrator-delivery.json` |
| Step 6 `story-workflow` (W2) | Built and confirmed (reported 05:21 on 2026-11-26): `workflows/story.js` whole (survey to close, thirteen paths, the verdict of each review loop), its scenario harness with a stub that answers for the gate a step names, 75 scenario tests, the cross test against the verdict rebuild; the relay text of the prelude; `toy-steps.js` is gone. Its review raised 11 findings (5 major: a review loop after a delivery round closed a failed run as blocked; the per-call contract did not compare the method and the closing gate; two outcomes claimed fixed that were not); all fixed and confirmed in two rounds, nothing open. One finding of its builder is left for C1 (`S6B-story-workflow-2`: the schema does not type `config.tier_override`, which is an object `{model, effort}` or null, not a string as the launch note said). Not yet committed: `first-run` is still building in the same checkout | `rewrite/findings/results/step6-story-workflow.json`, `rewrite/findings/outcomes/orchestrator-step6.json` |
| Step 4 plans | Five plans (`gates`, `verdicts`, `rules`, `survey-2`, `delivery`), corrected twice: for their seam review and for the probe results | `rewrite/plans/step-4/` |
| Step 6 plans | Two plans (`story-workflow` for W2; `first-run` for the `story-ready` fixture and the driver of the first headless run), reviewed by a walk of one story through the plans of steps 3 to 6 and the built code (16 findings: 1 blocker, 4 major), corrected. `ORDER.md` gives the build order, the exact command of the first run, the changes asked of the step 4 and 5 builds (section 8.1), the probe round (8.2), the questions for the person (8.3) and the ledger entries its build records (8.4) | `rewrite/plans/step-6/`, `rewrite/findings/results/step6-plan.json` |
| Step 5 plan | One plan for ten agent files and fifteen method files, corrected for the probe results | `rewrite/plans/step-5/` |
| Platform probes, round 4 | Run, independently checked, and applied to the platform record and to the plans | `rewrite/spike/probes-round-4/CHECK.md`, `rewrite/findings/results/probes-round-4.json`, `probes-4-apply.json` |
| Platform probes, round 5 | Run and independently checked (the checker reran the main leg whole). **The gate before the first run passed in its primary form**, on Claude Code 2.1.332 in the default permission mode: the plugin's hooks, workflows and `bin/` load with the user's settings kept out; the typed workflow command starts the shipped script with no skill; bare tool names admit a step's read of the plugin's files and its write and commit in a story worktree; a step's hook payload carries the effort it was dispatched with; items 36 to 38 and 40 still hold. Cost about 35 cents plus the check's reruns. The check corrected the prober on leg B (a budget stop mid-workflow kills the workflow and loses the running step; the cap is soft) and on wording; a correction round applied the check to the platform record and to the step 6 plans (18 findings fixed, 3 minors from its confirmation fixed by the orchestrating session) | `rewrite/spike/probes-round-5/CHECK.md`, `rewrite/findings/results/probes-round-5.json`, `probes-5-apply.json` |
| Platform probes, round 6 | Run and independently checked (reported 13:51 on 2026-11-25). The question: can a hook tell which workflow script a step belongs to? **Yes, with limits.** A step's payload names no run, but its transcript sits in the run's folder, the Workflow call's PostToolUse carries the run id and the text that launched, and a saved copy of the script exists from the launch, so a hook can compare the run's text with the plugin's in about a millisecond. A refusal one layer below `vsdd survey` reaches the step and the run ends cleanly. The limit: the session's own steps can rewrite the saved copy or a launch entry, because the factory needs the sandbox off, so the check stops an improvised script and is not a boundary against deliberate forgery. Also found: the platform loads a plugin's workflows at session start (compare against hashes taken then, not the live file); with mixed keys the precedence is `scriptPath`, then `name`, then `script`; a resume keeps its run id. A probe session left an auto-memory note in the scratch project's memory folder recommending a way round a permission refusal; the orchestrating session deleted it | `rewrite/spike/probes-round-6/CHECK.md`, `rewrite/findings/results/probes-round-6.json` |
| Feature flags (D31) | In the design and closed for now: 62 findings fixed, 12 left for the packages F1 to F6 that build it. No further round of design fixes | `rewrite/findings/sources/d31-feature-flags-result.json`, `rewrite/findings/results/d31-fix-2.json` |
| Team use (D33) | In the design and closed for now: `rewrite/spec/topics/team-use.md` explains it and links the rest; packages M1 to M6. Of 105 ledger entries, 70 are fixed and 35 are left for the packages that build it, each with a resolution. The second correction round (reported 23:30) settled which refs a fetch and a push name (T-REMOTE in `tables/sync-checks.toml`), after running each git claim on git 2.34.1 and 2.50.1. No further round of design fixes. Of its entries for the slice units, `D33-9`, `D33-13` and `D33-25` are built; `D33-21` is built for the survey and goes to `delivery`; `D33-33` (a missing `+` in the built `target_head` refspec, pr mode only) goes to `survey-2` | `rewrite/findings/results/d33-team-use.json`, `d33-fix-2.json` |
| Decision D32 | Written into the design | `rewrite/spec/decisions-later.md` |

Readings at 07:16 on 2026-11-25, on a quiet tree before `survey-2` started: the checks as in the row "Step 4
stage A as a whole". Ledger: 908 findings, 691 fixed, 140 left for a named package, 4 rejected, 71 open (2
blockers: the old `P3SEAM-01` outside the slice, and the here-document parser bug that the `rules` round is
fixing), and every open one has an owner. Latest snapshot: `rewrite-next-1125-0716.tar.gz`.

## Widening

The rest of 1.0 after the slice, run from `rewrite/plans/widen/`: `ORDER.md` (waves, units, section 9 "For
the orchestrating session"), `ORCHESTRATION.md` (worktrees, merging, resuming: its section 8 has the table
of what to do for each state a unit can be found in), `HELPER.md` (`rewrite/tools/unit.sh`), `SCRIPTS.md`,
`UNIT-TEMPLATE.md`, `REVIEW-CHECKLIST.md`, `wave-1/ORDER.md` and `wave-1/paths.txt`.

- **Units:** 96 in seven waves (the five `origin-*` units of D36; `survey-story` in wave 2, from the planning close; `spike-walled` in wave 3, by decision D40). **Units root (U):** `/Users/jmagady/dev2/vsdd-factory-units`. **Trunk:** `rewrite/v1`, tip `4ee27b22` since 13:28 on 2026-11-26 (step 6 as built; the stack is replayed on it the next time a unit is stacked, and a trunk unit of wave 1 is still cut at `f8db295b`, which its plan and notes name); before it `f8db295b` (22:07 on 2026-11-25), the base of every unit cut so far; before it, `6d2ae47e`, whose
  last quiet reading is that commit's tree (checked 13:02 to 13:22 on 2026-11-25: 30 of 30 checks, 1,420
  tests passed with 1 skipped, 27 and 26 node tests).
- **The hold is on** (`rewrite/plans/widen/HOLD` exists): nothing of the widening lands on `rewrite/v1`
  until the slice is complete and the first real run has passed. Closed units wait on a stack; later units
  are cut from its top. **Landed at 02:37 on 2026-11-27 (the trunk is `d8774549`, eight signed unit commits above `752bf834`):** `seam-1` (`f48e44ee`), `init-detect` (`0bc74e17`), `records-locks` (`7823db60`), `catalogue` (`0bc8fa90`), `session-rules` (`cb4a8bfa`), `walls-write` (`419bef7a`), `registers-spikes` (`23e09867`), `seam-2` (`d8774549`). The record of 5.4 is made (their 69 outcome files and seven owner files in `outcomes/ORDER`, in written order; `outcomes/orchestrator-widen-land-1.json` and `triage/widen-land-1.json` give the 22 findings that still had no outcome one each; ledger 1,410 findings: 1,128 fixed, 208 left-for-builder, 59 open, 14 rejected, 1 not-fixed; the briefs and the index rebuilt). Their worktrees are dropped. **The stack now, above the trunk** (each replayed onto the trunk's tip after the record commit, in this order, before a check): `registers-ideas` (closed; needs `unit.sh check registers-ideas full`, then it lands alone), `export` (third round in flight), then, when their rounds are sealed, `gate-guard`, `auto-allow`, `ci`, `cycles`; `observe` and `preview` when they report. **Before `gate-guard` and `auto-allow` land, the story run is made again from their top**, because they are rules. **`walls-read`** is cut from the trunk once `gate-guard` has landed. **Landing early is the rule from now on** (5.3, step 2): a unit that closes is replayed onto the trunk's tip, checked in full and landed, alone or with the levels that are ready; each landing is followed by its record (`U/.orch/land_record.py <keys>` prints the order list and moves the pending files; pass the list to `unit.sh order` through `xargs`, because zsh does not split a variable into words), a record commit and `unit.sh drop`. A record commit moves the trunk, so replay before checking, never after.
- **Units allowed in flight:** eight when the slice is done, six while two slice units build; probe P3
  sets the real number. **Commits:** the repository signs commits (`commit.gpgsign` is true); the helper
  commits with plain `git commit`, so its commits are signed; P2 records `%G?` of a sealed commit.
- **Probes** (`ORCHESTRATION.md` 9). **P2 passed** (15:27 on 2026-11-25, log in `scratchpad/widen/p2.log`):
  from this session's own shell `new`, `check quick`, `check full`, `seal`, `stack`, `list` and the
  refusal of `land` under the hold all work, and none printed `Operation not permitted`, so this shell is
  outside the Bash sandbox and can make the story runs itself. A sealed commit is signed (`%G?` is `G`)
  with no prompt. **`base_checks` at `6d2ae47e` (read at `e382bf2b`, the same tree):** `build.py --check` clean; 30 of 30 checks; both node
  suites; pytest 1,418 passed, 1 skipped, 1 deselected (the latency test), and 1 that failed in the full
  run and passes alone (`tests/hooks/test_liveness.py::test_flush_lock_held_never_blocks_session_end`,
  listed as flaky); spec lint clean. The suite took **41 minutes** in the worktree, against 9 on a quiet
  machine. P2 found one gap in the helper: `drop` refuses a unit that has not landed and leaves its branch
  and refs; `unit.sh discard <key>` was added for giving up an unlanded unit. **P1 passed** (16:09 on 2026-11-25): a Sonnet step in
  `U/probe-a` created a file with Write and changed a tracked one with Edit, with no refusal and no
  prompt; `check.py` gave 30 of 30 there; the status and `git diff --stat <onto> <mark>` listed exactly
  the two files; a test ran from a reviewer's scratch copy under `mktemp -d` with the worktree's
  environment; nothing was written in the main checkout. So U stays where it is and needs no `/add-dir`.
  `discard` refused the probe as "landed" (a branch with marks only sits on its base): fixed in
  `unit.sh` and noted in `HELPER.md`. P3 (load) is not run; P4: the installed files are the tried
  copies and P2 exercised them.
- **Load is the limit, not the number of units.** The machine has 16 cores; at 15:30 on 2026-11-25, with
  about eight workflows running, the load average was near 580 and a full suite took four to five times
  its quiet time. Every agent of a unit runs the whole suite, and reviewers add batteries of deliberate
  breaks in scratch copies. So: plan wave 1 now (planning is light), cut its units only as the slice's
  heavy work clears, start with four in flight, and raise the number only while a full suite stays under
  about 15 minutes. If full runs keep colliding, give them a queue (a small wrapper that lets at most four
  run at once) and name it in the unit prompts.
- **Close-out list** (limits 1.0 ships with, shown to the user before cutover): the unusual spellings
  assigned to H5 that `merge-guard` does not read; local delivery mode protected by the text rule only
  (D38); the shipped-script rule stops improvisation and is not a boundary against forgery (D36).
- **Units not yet dropped:** none (the probe worktrees are gone).

What to do next, in order (each is `ORDER.md` 9.x):
1. Housekeeping 9.1: done. The helper is installed in `rewrite/tools/`; the set-up run did items 4 and 5
   (`rewrite/findings/results/widen-setup.json`), and its nine minor leftovers are all applied by hand
   and recorded (`rewrite/findings/outcomes/orchestrator-widen-setup.json`): a fix round's `name` is
   `KEY`, `KEY-r<n>` or `widen-KEY-r<n>`; `rewrite/tools/gen_packages.py` carries the two departures
   of the order of work (E4, D2) in its own source. Stub harnesses for the unit scripts:
   `scratchpad/launch/wf_stub.js`, `wf_stub_build.js`.
2. Probes 9.2: P1 and P2 have passed; P3 (load) when the scripts exist and the slice's load has cleared.
3. Scripts 9.3: written, all six read by the orchestrating session; the planning scripts, `probes-7`
   and `install-check` are in use. A unit's findings carry `packages` as a JSON list; record files a script returns are
   relative to the worktree.
4. Plans of wave 1 (9.4): done and closed (the row "Wave 1 of the widening, planned").
5. Launch wave 1 (9.5), in this order: (a) when `delivery` has reported and every check has passed on a
   quiet tree, commit (`docs(rewrite)` with the spec pass, the plans, the helper and the scripts;
   `feat(next)`); (b) cut `seam-1` from that commit (`rewrite/tools/unit.sh new seam-1`) and run
   `rewrite/workflows/widen-fix-open.js` in it with the six items of `wave-1/ORDER.md` 3 as its
   findings (`name: "seam-1"`); seal, check full, stack; (c) cut units, four in flight at first while
   step 6 builds in the main checkout: the trunk units first (`init-detect`, `records-locks`,
   `catalogue`, `registers-spikes`), the rule units from `widen/seam-1` once it is on the stack;
   `preview` after P8-1; `walls-read` last. Each unit: `unit.sh new <key>`, then
   `widen-build-unit.js` with `{key, title, packages, worktree, base (the commit of
   refs/widen/<key>/onto), plan, in_flight, base_checks}`; when it reports, save the result, `unit.sh
   seal`, `check full`, `stack`, and `unit.sh order` with its `record_files.outcomes`.
6. Corrections owed to the plan: none (the D36 units and `doctor` after `delivery-pr` are in
   `ORDER.md`).

## Next actions, in order

1. **Step 6, when `story-workflow` and `first-run` have both reported:** save each result, rebuild the
   ledger, give the builders' own findings owners; anything blocker or major still open goes to one
   `slice-fix-open` round (two passes, then only a blocker or major on the path of an ordinary run gets
   another). Record the outcomes the plans claim (`rewrite/plans/step-6/ORDER.md` 8.4). Then every check
   on the main checkout (`rewrite/tools/run_all_checks.sh`, which writes its results under the session scratchpad; the node line becomes
   `node --test tests/workflows/*.test.mjs`), the loader once as a model-free smoke check, and a commit.
   **Then the first real run**, from this session's own shell, which is outside the Bash sandbox:
   `cd next && uv run --no-sync python -B tests/e2e/run.py story`, the cheap tier (capped at 6 dollars a
   session and 12 over all attempts), and when it has passed the roster tier (30 and 60), both approved
   (D37). An attempt in which the main session improvised a script is a failed attempt, retried inside
   the cap (`PR7-6`). Fix what the run finds, in the code and in the spec, with review and confirmation.
   When the story run has passed: remove `rewrite/plans/widen/HOLD` and land the stack.
2. **The widening, as each unit reports** (`rewrite/plans/widen/ORCHESTRATION.md` 7): save the result as
   `rewrite/findings/results/widen-<key>.json`; read `still_open` (a blocker or major on the path of
   ordinary use: one `widen-fix-open` round, `name: "widen-<key>-r3"`; the rest: owners, in an
   `orchestrator-widen-<key>.json` under `outcomes/` and `triage/`); `rewrite/tools/unit.sh seal <key>`,
   `check <key> full`, `stack <key>` in the order of `wave-1/ORDER.md` 8, and `unit.sh order` with its
   `record_files.outcomes`. Then cut the next unit, six in flight while step 6 builds and eight after:
   from the trunk `registers-spikes`, `cycles`, `registers-ideas`, `observe`, `export`, `ci`; from
   `widen/seam-1`, once seam 1 is closed, `session-rules`, `walls-write`, `gate-guard`, `auto-allow`;
   `preview` after probe P8-1; `walls-read` last, from the stack's top. Launch arguments are made by
   `rewrite/tools/make_unit_args.py <key> <in-flight keys>` (it carries the notes of `wave-1/LAUNCH-NOTES.md`; a unit cut by hand follows `launch/unit-catalogue-args.json` (the title and packages are the unit's row of `wave-1/ORDER.md` 2;
   `base` is the commit of `refs/widen/<key>/onto`; `in_flight` names the others).
3. **Probe round 8 has reported** (the row "Probe round 8" under "Where each piece stands"); its texts
   are being applied to the platform record ("In flight"). `preview` may be cut as planned; no watchdog
   run is needed; what each unit's launch notes must carry is `rewrite/plans/widen/wave-1/LAUNCH-NOTES.md`.
4. **Wave 2 is being planned** ("In flight": five groups, `rewrite/plans/widen/wave-2/ORDER.md`). When
   the groups have reported, close the planning as for wave 1. The close's notes carry what wave 1 has
   handed to wave 2 since the planners started: `ORCH-12` for `jobs-rest` (the KILL at a deadline);
   `WR-records-locks-6`, `-7`, `-C2-1` for `status`, with a named hunk in `S/commits.py`;
   `WB-records-locks-1` for `schemas`. Its units are cut as their After units
   reach the stack; `rules-order`, `jobs-rest` and `origin-manifest` wait for the first real run.
5. **After `ci` has landed:** the root `.github/workflows/next.yml` (decision D39, answer 15).
6. Then waves 3 to 7, the two proofs and the two-clone proof, the documents, the release tooling and the
   cutover, as `rewrite/plans/widen/ORDER.md` orders them.

The authoritative order for the slice is the section "The thin slice" in
`rewrite/spec/packaging/build-plan.md`; for the widening, `rewrite/plans/widen/ORDER.md`.

## Standing rules from the user

- **Models:** Fable at extra-high effort plans. Sonnet at extra-high effort writes code. Opus at extra-high
  effort reviews. Set model and effort explicitly on every workflow step.
- **Workflows:** always use a workflow when one applies. This is a standing opt-in; do not ask first.
  The session guideline is under ten agents per workflow, so run several workflows instead of one large one.
- **Git:** commit locally at each step boundary (the user's yes of 2026-11-25); push only when asked. No AI
  attribution in commit messages, and that includes the session trailer the harness suggests. Never
  `--no-verify`. Never force-push `main`.
- **Scope:** full rewrite as 1.0; every capability of the old system ports; macOS and Linux only; Python
  through `uv`, standard library only at run time; as low touch as possible; research spikes reachable by a
  person, an agent, a skill and a workflow; brownfield (existing code, and features after a finished build).
- **Feature flags (decision D31, adopted 2026-11-24 with the word "adopt"):** the factory treats feature
  flags as a first-class concern of the software it builds, not of itself. Both halves are in scope: the
  product gets a sound flag system, and features are delivered through it. It is opt-in per project. The
  factory uses an established flag system and the person confirms which one, in this order: the one already
  in the code, the one the person or brief names, the one the architect recommends after research, and
  rolling our own only as a last resort with explicit approval and a recorded reason. The user's words:
  "it should probably also confirm which feature flag system we are using (launchdarkly, unleash, etc, etc,
  etc), rolling our own should be a last resort." Code reaches flags through one interface, OpenFeature where
  the language supports it. The factory writes flag definitions into the repository and never calls the
  outside service; keys stay out of the repository; tests never reach the live service. Operating flags in
  production is out of scope. No new workflow. Built when the build widens past the thin slice. The nine
  clauses as mirrored to the user are in the `DECISION` text of `rewrite/workflows/d31-feature-flags.js`.
- **Team use (decision D33, adopted 2026-11-24 after the user answered five questions).** Several people,
  each with their own machine, clone and session, run the factory against one shared repository like a
  normal development team, and the result must be as sound as with one person. The Git remote is the only
  coordination channel: no server. The user's words on hand-off between machines: "this should be bound
  within the physics achievable with git"; the assistant reads that as coordination and hand-off resting on
  fetch, push and the atomic update of a ref, with work picked up from what has been pushed, and told the
  user so. The factory records who did what and does not enforce who may approve, merge or release: "a
  properly setup repo should enforce this". It must cope with teammates who commit by hand without the
  plugin. Designed now, so that the state code does not bake in one machine; the thin slice stays one
  story on one machine; built when the build widens, with a two-clone test as proof. The eight clauses are
  the `decision` argument of the D33 launch, saved in `rewrite/spec/decisions-later.md` in short and in the
  session transcript in full.
- **The user asks for a mirror before a new capability is designed:** restate what was asked, say what the
  design has today, ask the questions whose answers change the design, and start only after the answer.
- **Only a shipped workflow script can deliver a story (adopted 2026-11-25; mirrored, then "adopt
  recommendations").** If the model, or anyone, runs an improvised script that dispatches the factory's
  agents, the tool accepts nothing from that run; a person's own ad-hoc workflows keep working. The three
  answers: (1) refuse early: `vsdd survey` refuses to open a run unless it is called from a shipped script,
  with a message naming the right command; storing results with a mark and ignoring them later is added
  only as a backstop if the probe shows the early check can be got around. (2) "Shipped" means a script in
  the installed plugin, matched byte for byte; project-registered scripts are item 3 of
  `rewrite/BACKLOG.md`. (3) It is locked like the other integrity rules, with no override in 1.0. It is
  designed after probe round 6 says whether a hook can tell which script a step belongs to, and built
  after the first run.
- **Speed and quality over cost (2026-11-25):** "we dnt have to worry to much about cost at this point, we
  need to get this done (and done correctlly) as fast as we can, while still delivering on quality and
  testing". So: run independent units and planning in parallel wherever the tree allows, plan the next
  stage while the current one builds, and do not hold work back or ask on grounds of cost. The independent
  review, the confirmation after each fix and the checks on a quiet tree stay.
- **Findings:** everything found by review or by building gets a recorded outcome. Nothing is dropped.
- **Resume:** the rewrite and the product must both survive compaction and a cold start.
- The user adopted every recommendation in the blueprint's decisions D1 to D30 (`rewrite/spec/decisions.md`),
  and D32: the hook runner approves an agent's own single `vsdd` call, to attach the caller marker, whatever
  `hooks.rules.auto-allow.scope` says.

## Commits

The user said on 2026-11-25: "yes commit locally and push our branch to the repo." The assistant reads that
as: commit locally at each step boundary from now on, without asking again; the push was asked for once and
was made; a later push is made when the user asks.

Twenty-seven commits are on `rewrite/v1` after the first landing and its record commit; the local branch is twenty-three ahead of the remote (eight of them the landed units, each one signed commit, `f48e44ee` to `d8774549`; the last the record of the landing, made at 02:40 on 2026-11-27, `rewrite/` only, with the removal of `HOLD`). The eighteenth, `752bf834`, at 01:36 on 2026-11-27, signed, `rewrite/` only: the fourth rounds of `catalogue` and `walls-write`, the green lower stack, the two fix scripts hardened. The seventeenth, `d96eaab9`, at 00:03 on 2026-11-27, signed, `rewrite/` only: the slice recorded as complete, `ci` and `cycles` on the stack, `make_unit_args_w2.py`. The sixteenth, `9a357409`, at 22:07 on 2026-11-26, signed, `rewrite/` only: the reports of the two passed story runs, seam 2's result and owner record. The fifteenth is `625c7298` (21:41, signed). The fourteenth, `b6e149dc`, at 21:41 on 2026-11-26, signed, `next/` only (29 files): the fixes of the three rounds that followed the first real story runs, scanned clean; the fifteenth follows it with the record of the same hours (`rewrite/` only: the results and outcomes of those rounds and of the wave 1 units that reported, the pending owner records, the spec sentences applied by hand, the launch arguments), and the local branch is then eleven ahead of the remote. Before them: (the thirteenth, `883fd3c1`, at 17:56 on 2026-11-26, signed, `rewrite/` only: platform items 84 to 99 with the redacted evidence of round 9, the corrected `E2RUN-2`, `E2RUN-9`, wave 2's launch notes, the unit records; scanned clean. The twelfth, `e24d6eea`, at 15:55 on 2026-11-26, signed, `rewrite/` only: wave 2's spec pass, decision D40, the unit records; the evidence of probe round 9 was kept out because it is not scrubbed yet. The eleventh, `4e146055`, made at 14:57 on 2026-11-26, signed, `rewrite/` only: the closed plans of wave 2, the reports and findings of the first real runs, the results of the wave 1 units that reported, the probe script of round 9; staged by path and scanned; the local branch is nine ahead of the remote). The remote (`origin/rewrite/v1`, first pushed 2026-11-25 08:46; the
repository is public) holds the first four, up to `e6d25b0f`; the local branch is six ahead
(`b70e50f9`, `6d2ae47e`, `d4e9f0a3`, `f8db295b`, `77ed400f`, `4ee27b22`), pushed when the user asks:

- `77ed400f` (`rewrite/`) and `4ee27b22` (`next/`), made with plain `git commit` at 13:28 on 2026-11-26,
  both signed: step 6 of the slice as built (the story workflow, the fixture and its loader, the driver
  of the first run), probe round 8 with its scrubbed evidence, the launch notes and arguments of wave 1,
  the results of the units that had reported, the plans of the wave 2 groups `agents` and `state`. Every
  check had just passed on that tree (12:48 to 13:26: build check clean, 30 of 30, pytest 1,606 passed
  and 1 skipped, node 102 and 26, spec lint clean, loader smoke `ok: true`); the latency test alone was
  over its 120 ms limit (123, then 164 to 317 ms in three more readings) under a load average of 150 to
  180, and is read again on a quieter machine. Staged by path and scanned with
  `rewrite/tools/scan_staged.py` (nothing found). Left out on purpose: the plans of the three wave 2
  groups then still being written.

- `d4e9f0a3` (`rewrite/`) and `f8db295b` (`next/`), made with plain `git commit` at 22:07 on 2026-11-25,
  both signed: steps 4 and 5 of the slice complete, the planning of wave 1, decisions D36, D38 and D39,
  probe rounds 6 and 7, the install check. Every check had just passed on that tree (21:34 to 22:05:
  build check clean, 30 of 30, pytest 1,549 passed and 1 skipped, node 27 and 26, spec lint clean). Left
  out on purpose: `rewrite/spike/probes-round-8/`, whose round was still running.

- `2a23827b` and `486b6835`: the first snapshot of `rewrite/` and the `next/` foundations.
- `f60d6672` (`rewrite/`) and `e6d25b0f` (`next/`), first made unsigned as `7f1c91a4` and `db0d655c`: the state that passed every check on a quiet tree at
  07:16 on 2026-11-25, built from the snapshot archive of that moment, so that the commit is a checked state
  and not the half-edited tree of the units then in flight. A clone of `db0d655c` (the same tree as `e6d25b0f`) is run through every
  check to show the commit is complete by itself; the result is in `rewrite/LOG.md`.

How to commit at a step boundary: when nothing is writing to the paths and every check has passed, stage by
path from the main checkout's own tree (`git add -A rewrite next`, or the paths of the step) and commit with
plain `git commit`, in the style of the last commits (`docs(rewrite): ...`, `feat(next): ...`), with no
attribution line and no session trailer. Plain `git commit` signs, as the repository's configuration asks.
**Never commit from a snapshot archive again** (`rewrite/plans/widen/ORCHESTRATION.md` 5.1): once anything
has landed after the snapshot was taken, such a commit silently reverts it. **Never use `git commit-tree`
without `-S`:** the four commits of 2026-11-25 were first made that way and came out unsigned. All four
were made again signed on 2026-11-25, with the same trees, authors and dates (the user: "lets re-sign"):
`f60d6672`, `e6d25b0f`, `b70e50f9`, `6d2ae47e` (ids also in `scratchpad/launch/resigned.txt`). The local
branch points at `6d2ae47e` since 16:04. **The remote holds the signed commits since 16:10 on 2026-11-25:** this
session's permission layer refused the forced push, so the user ran it themselves (with a lease on the old
tip). `origin/rewrite/v1` is `e6d25b0f`; every commit on the branch shows `%G?` = `G`. The local branch is
2 ahead (`b70e50f9`, `6d2ae47e`), pushed when the user asks. A forced push is always the user's to run.

- `b70e50f9` (`rewrite/`) and `6d2ae47e` (`next/`), first made unsigned as `bef43c5e` and `0f52e854` and once re-made as `4cf91d1b` and `e382bf2b`: the state checked between 13:02 and 13:22 on 2026-11-25
  (1,420 tests), built from the snapshot `rewrite-next-1125-1317.tar.gz`: the second survey unit, the rules
  unit's rounds three to five as far as written, and the user's answers. Local only: `rewrite/v1` is two
  commits ahead of `origin/rewrite/v1`. The folders of runs then in flight (`rewrite/plans/widen/`,
  `rewrite/spike/probes-round-6/`) were left out and go into the next commit.

A caution for every commit: the root `.gitignore` ignores `logs/`, and two ignored files of the round-3
probe evidence (`rewrite/spike/probes-round-3/logs/r9a-result.json`, `r9b-result.json`) hold the text of the
user's own user-level `CLAUDE.md`. They are not tracked and must never be force-added. Before each commit,
scan what is staged for that text (the words `tmux-cli` and `Fast Node Manager` are markers) and for keys;
`scratchpad/launch/commit_snapshot.sh` and the commands in the session transcript are the model.

Two things found while committing: the sample project's `.factory/factory.toml` was never tracked, because
the sample's own `.gitignore` ignores `.factory/` (it is force-added now; `ORCH-9`); and two scratch git
repositories inside the round-4 probe evidence were turned into plain folders, their hook scripts kept.

Snapshot archives are no longer taken: the commit at each step boundary is the net against an agent's
mistake, and a unit of the widening has its marks (`refs/widen/<key>/*`).

## Waiting on the user

Nothing here blocks the next actions. Each default stands until the user says otherwise.

1. (Answered on 2026-11-25: yes to local commits at step boundaries, and the branch is pushed. See
   "Commits".)
2. **The Bash sandbox.** With Claude Code's Bash sandbox on, every write under `.git/worktrees/` is refused,
   so the factory cannot commit or create a story worktree. Working assumption, recommended by the
   assistant: the factory requires the sandbox off for the sessions that run it, `doctor` and the first
   survey say so loudly, and a later probe looks for an allowance that works. The first story run is made
   with the sandbox off.
3. (Answered on 2026-11-25 and applied; under D33 in `rewrite/spec/decisions-later.md`.) Team use: every
   clone inherits the project's answer to D4 silently in 1.0 (asking each person is item 1 of
   `rewrite/BACKLOG.md`); GitHub only in 1.0 (other hosts: item 2); the two-clone proof (M5) gates
   cutover beside E3 and E4.
4. **Team use, six limits the design chose:** with team use on, no run starts without a successful fetch (no
   offline runs); team use needs pull-request delivery with CI required; it cannot be turned on in a
   multi-repository hub yet; a fork-only workflow is not supported; the state branch must accept direct,
   unsigned pushes; git 2.34 or later.
5. (Answered on 2026-11-25; under D31.) The default of `flags.require` is `high-risk`; a project sets
   any of the four values, and a story is taken out with `flag_exempt` and a reason or put in by naming
   a `flag`. Three defaults stand unasked: `flags.removal` is `human`; F1 to F6 are built before the
   proofs; the flagged-story run is not added to CI.
6. **Step 4, four defaults for the slice:** until governed delivery (G4b) is built, local delivery refuses a
   story that touches a dependency manifest or `CHANGELOG.md`; a project with `delivery.merge = "human"`
   cannot deliver until G4b; after a local merge the story branch is deleted, so with a squash merge the
   story's individual commits become unreachable (the assistant asked the user to confirm this one); a
   decision is settled with `vsdd decide` in a terminal until the `decide` skill is built.
7. Not blocking: the blueprint's offer (section 11.2) to replace the lock heartbeat with liveness by process
   is still open; the heartbeat is built. The assistant changed the plan for old findings: they are closed
   in code as each package is built. The user was told and has not objected.

8. (Answered on 2026-11-25 and applied by the round `user-answers-1125`; decisions D34 to D37.) `0` is
   a legal spike limit (D34; the code change is in the `first-run` build's notes). A delivered story's
   closure records the commits its red and green gates passed at (D35; built by the `survey-2`
   follow-up). Only a shipped workflow script can deliver a story (D36; designed, built after the first
   run; item 12 is its one open question). The roster-tier run of the first story is approved and cost
   is not the constraint (D37; a rerun after a fix needs no further approval inside the plan's cap).

9. (Answered on 2026-11-25; decision D38, `ORCH-7`.) A project that delivers by pull request relies on
   the repository's branch protection, which `setup` and `vsdd doctor` check read-only; local delivery
   mode is protected by the text rule only, and says so; the guard at the ref is item 4 of
   `rewrite/BACKLOG.md`. For H5: the unusual spellings assigned to it stay inside the documented limit
   unless one turns out to be a form agents write in ordinary work.

10. (Done at 16:10 on 2026-11-25: the user ran the forced push of the re-signed commits. See "Commits".)
11. **The widening's nine questions** (`rewrite/plans/widen/ORDER.md` 9.6), each with the default that
    stands: text rules with no measured backstop pass what they cannot read, with the limit written in
    the rule's file (yes); a unit's landing is a step boundary, committed locally (so it is done); nothing
    of the widening lands before the first real run has passed (the hold); the marketplace install check
    is built in a scratch clone and its pull request waits for the user's word; fixtures cut from real
    projects are not committed to this public branch (synthetic ones are used); no proof needs a real
    GitHub repository (the `gh` stand-in); the list of limits 1.0 ships with is shown before cutover; the
    lock heartbeat stays; a story run is made at each wave's close (up to 12 dollars at the cheap tier).

12. **The backstop of D36, clause 2** (finding `D36R-F-1`, asked 2026-11-25 16:06). Clause 2 adds "storing results
    with a mark and ignoring them later" only if the probe shows the early check can be got around. The
    probe showed two ways round, both by a session that forges the records the check reads, and none for
    a session that only improvises. Does that meet the condition? What the backstop could be, what it
    cannot do (it cannot stop a delivery; it answers "cannot measure" on another machine or once the
    session's files are gone) and its cost (one more package after P3) are in
    `rewrite/spec/topics/script-origin-limit.md`. The assistant's recommendation: not in 1.0; backlog.
    Default until the user answers: no package builds it and none rules it out.

13. **The private source in the marketplace** (finding `INST-3`, asked 2026-11-25 16:50). The source
    repository of the marketplace entry `secops-factory` is private, so the install check fails at that
    install in a true clean room, and would fail on its first CI run; a person without access cannot
    install that plugin from the marketplace. The user chooses: make the source public; or give the
    marketplace repository a read-only token as a secret, which the check uses for private sources
    (assumption N3 is then "no Anthropic credential; a git read credential for private sources"); or
    remove the entry. Until then the workflow file is left failing there and no pull request is
    opened (it waits for the user's word in any case; item 11). Evidence:
    `rewrite/spike/install-check/CHECK.md`.

14. **Leftovers of probe rounds 7 and 8 in the home directory** (told to the user; theirs to remove;
    nothing of these is in the repository). Round 7: a copy of `~/.claude.json` at
    `~/.vsdd-probes/round-7.JcdxM2/cfg/claude.json` (414 KB; private folder, file mode 600); an empty
    `~/.claude/plugins/cache/probe7mkt/`; two trust entries for scratch folders. Round 8 copied no
    configuration file and installed nothing; the platform itself left: an empty `~/.claude/plans/`, the
    empty folders `~/.claude/plugins/data/p8-inline/` and `plugin-inline/`, trust entries for two scratch
    project folders, and about thirty session folders of scratch projects under `~/.claude/projects/`
    (names begin `-Users-...--vsdd-probes-round-8`). **Also, from the tests of the step 6 driver:** 21
    folders in `~/.claude/projects/` whose names hold `pytest-of-` (fake sessions the stand-in `claude`
    wrote before it was given a guard against the real home; finding `S6R-first-run-C1-2`). Nothing of
    the user's is in them; theirs to remove. **From probe round 9** (told to the user at 16:46 on
    2026-11-26): scratch folders `~/.vsdd-probes/round-9-*` (the check's is kept for inspection), about
    fifteen session folders under `~/.claude/projects/` whose names hold `vsdd-probes-round-9`, an empty
    `~/.claude/plugins/data/p9k-inline/`, three trust entries for scratch folders, `/tmp/p9round9-sessgp`,
    and usage entries for the probe plugins `p9`, `p9s`, `p9t`, `p9k` that the platform wrote into the
    configuration file; nothing of the user's was copied or changed. **And from the first real story run:** its session folder and a
    memory note the run's main session wrote, under
    `~/.claude/projects/-Users-...--cache-vsdd-factory-e2e-story-20261126-192958-c4a4-project/`; the run
    directories themselves are under `~/.cache/vsdd-factory/e2e/` (kept until their findings are closed). The scratch folders `~/.vsdd-probes/round-5*` to
    `round-8-check*` hold the probes' own evidence and can go when the user no longer wants it.

15. (Answered 2026-11-25 21:06: decision D39, `rewrite/spec/decisions-later-2.md`.) The eighteen questions of
    wave 1's planning were put to the user in one list with two recommended changes; the user answered
    "adopt". So: `vsdd cycle close` closes a never-released cycle whose `brief` or `spec` decision was
    settled `drop` (in `wave-1/cycles.md`); a root `.github/workflows/next.yml` is added by the
    orchestrating session once `ci` has landed (the one file outside `next/`; it runs on a push, which
    happens when the user asks); the other sixteen defaults stand. Earlier the same day: `vsdd obs
    reset` is not restricted to a person.

16. (Answered 2026-11-26 15:03: decision D40, `rewrite/spec/decisions-later-2.md`.) The twenty-three questions of
    wave 2's planning (`wave-2/RESOLUTIONS.md` 6) were put to the user in one list; the user answered
    "adopt": every default stands, and the walled spike gets a unit in wave 3 (the assistant's reading of
    "adopt" for question 11, told to the user). The launch notes of wave 2's units carry it. The user
    also asked "anything for the backlog?"; the assistant's candidates are in its reply of that time and
    go into `rewrite/BACKLOG.md` only on the user's word.

Decisions the assistant made and told the user, recorded in the ledger:

- **`ORCH-2`: a `vsdd` call is approved by an allow-list, not by parsing the shell.** The hook runner
  approves an agent's own `vsdd` call. It did so when a shell parser found nothing dangerous in the command,
  and four review rounds each found a new construct that slipped through. Approval now also needs a match of
  the whole raw command text: `vsdd`, then arguments that are bare words of letters, digits and
  `_ @ % + = : , . / -`, or single-quoted strings holding no quote and no control character. Anything else
  passes unmarked and unapproved. The same rule is recorded for the auto-allow rule of package H6
  (`ORCH-3`).
- **`merge-guard` passes a git command only when it can read the whole of it** (told to the user on
  2026-11-25). Three review passes each found new spellings that slipped through on the integration branch
  (`env -S`, an expansion in git's own arguments, an exported `GIT_DIR`, a wrapper not in the table). The
  rule now blocks a git-bearing command it cannot read, unless position alone shows it harmless (a story
  worktree, no other branch or directory named). The same change of approach as `ORCH-2`.
- **A rule over command text blocks what it can positively read; the guarantee is measured (`ORCH-8`, told
  to the user on 2026-11-25).** Treating every unreadable command as the violation it could be blocked
  ordinary work (`grep -rn rm src`, `git mv`, a commit message in a here-document) and still never became
  complete. tests-first now passes what it cannot read: the green gate fails on any frozen test whose
  content changed since it was frozen, and the red gate fails if the new tests do not fail. merge-guard
  has no measured backstop until `ORCH-7` is decided, so it still blocks an unreadable git command where
  position does not show it harmless; seven findings about unusual spellings are left for H5.
- **An agent refused a spike carries on (`ORCH-11`, told to the user on 2026-11-25).** Decision D34 lets a
  project switch spikes off; it does not say what an agent does when its request is refused with
  `spike_limit`. The launch notes of the `agents` unit said: carry on without the spike and say in the
  result what could not be settled, because ending the step `blocked` would stall every story of a
  project that has spikes off. Stated once in `rewrite/spec/config/spikes.md`; the shared block carries it.
- **The cause of the first real run's failure was first read wrongly (corrected 2026-11-26 16:45, told to the user).**
  The orchestrating session concluded from three small sessions that the launching session's `CLAUDE*`
  variables kept the plugin's `bin/` off the path. Probe round 9's independent check showed that reading
  wrong: the cause is a failed shell snapshot and the login-shell fallback (`E2RUN-2`, restated). The
  session with the variables removed had simply taken its snapshot in time. What follows: the driver
  puts `<plugin>/bin` on the session's path; the hook runner does the same for each vsdd call
  (`E2RUN-9`, `hook-core`).
- **An agent that does not find `vsdd` stops and says so (`E2RUN-3`, told to the user on 2026-11-26).** In
  the first real run three agents searched the file system for the tool and called it by its path, and
  two gave up, so a broken environment looked like a working one for half the run. The rule: the tool is
  called by its bare name; on exit 127 a clerk step answers `vsdd_not_on_path`, any other step ends
  `blocked`, kind `environment`; the story script ends the run at the survey with the cause and the
  remedy. Built in the fix round after the run.
- **`survey-2` was launched beside the last `rules` round**, against the planned order, to save two to
  three hours: that round touches only the shell reader and the two rules, not the fixtures `survey-2`
  builds on, and each run is told what the other changes.
- **A fix round runs two passes; after that only a blocker or major gets another round.** A minor that is
  left goes to the package that must settle it, with a concrete resolution.

17. **An uncommitted change to the root `CLAUDE.md` that this session did not make** (found 02:09 on
    2026-11-27; the file's time is 22:29 on 2026-11-26): a new section on the release's GitHub Actions
    secret, which reads as written by another session of the user's. It is left exactly as found: not
    committed, not reverted. Every commit of this session is staged by path (`rewrite/`, `next/`), so none
    holds it, and a landing passes over it. To tell the user, and to ask whether it is meant for this
    branch. For `release-tools` (wave 5): the section says a release workflow under `next/` that keeps the
    catalogue pin job needs the secret it names.

## How the work is done

- **The design** is `rewrite/spec/`. `rewrite/spec/README.md` gives the layout: one file per thing, a
  registry, links written `[[kind:id]]`, files under 16 KB. Each build package has a generated brief in
  `rewrite/spec/packages/<ID>.md`. The spec was converted from six larger documents kept in
  `rewrite/history/design-v1/`; a builder reads the original section when a spec file is silent. When a
  package is built, its spec files shrink to pointers at the code.
- **Adding to the design.** A new build package is registered in a `rewrite/spec/registry.d/` file as
  `[package.<ID>]` with `summary`, `delivers`, `depends` and `source`, and
  `python3 rewrite/tools/gen_packages.py` writes its brief. Decisions D1 to D30 are in
  `rewrite/spec/decisions.md` and D31 onwards in `rewrite/spec/decisions-later.md`; a file that comes from
  a later decision takes `sources: [decisions.md#D<n>]`.
- **The ledger** is `rewrite/findings/`. `python3 rewrite/tools/findings.py build` reads the raw findings in
  `sources/`, the owners in `triage/` and the outcomes in `outcomes/` (applied in the order listed in
  `outcomes/ORDER`, so a later file wins), and writes `ledger.json` and one list per package in
  `by-package/`. Whole workflow results are saved in `results/`.
- **The workflow scripts** are in `rewrite/workflows/` and are launched with the Workflow tool's `scriptPath`
  and `args`. The ones to reuse:
  - `slice-build-unit.js`, `{step, key, title, packages, concurrent, notes}`: one unit from its plan. Sonnet
    builds, Opus reviews, Sonnet fixes every finding, Opus confirms, with a second fix and confirmation if
    needed. It records everything in the ledger under the name `step<step>-<key>`.
  - `slice-fix-open.js`, `{name, about, others, findings}`: code findings an earlier round left open.
    Sonnet fixes, Opus confirms, twice at most.
  - `spec-fix-open.js`, `{name, about, findings, may_write, guidance, forbid}`: the same for the design and
    the plans, with Fable correcting and Opus confirming.
  - `design-decision.js`, `{id, slug, decision, read_first, must_answer, soundness_lens, package_prefix,
    extra}`: writes an adopted decision into the design. Fable designs, two Opus reviewers (fit; soundness
    in practice), Fable integrates, Opus confirms.
  - `slice-step-4-plan.js` is the model for a planning run (five Fable planners, one Opus seam review, one
    Fable integrator that writes `ORDER.md` and `RESOLUTIONS.md`); `slice-probes-4.js` for a probe round
    (Sonnet probes, Opus checks the evidence and reruns what matters).
- **Before a stage of builds:** every check on a quiet tree, then a snapshot. **In a launch:** `concurrent`
  names what else is writing to the tree, and `notes` carries what was learned after the plan was written;
  the note says it holds over the plan.
- **Checks under `next/`:** `cd next && uv run --no-sync python tools/build.py --check`, then
  `uv run --no-sync python tools/check.py`, then `uv run --no-sync python -m pytest -q` (about three
  minutes), then `node --test tests/workflows/universal.test.mjs`. If `uv` cannot reach the package index,
  add `--system-certs`. A `__pycache__` folder under `next/plugins/` makes two checks fail; it comes from an
  agent that imported the plugin with plain `python3`, and deleting it is safe.
- **Checks on the spec:** `python3 rewrite/tools/spec_lint.py`, `python3 rewrite/tools/sections.py coverage`
  and `python3 rewrite/tools/gen_packages.py`.
- **Platform probes** use the throwaway plugin in `rewrite/spike/plugin/`, a scratch project outside the
  repository, and headless `claude -p --plugin-dir`. Results are in `rewrite/spec/platform.md`,
  `rewrite/spec/topics/platform-proven.md` and `platform-proven-2.md`; evidence for the last round is in
  `rewrite/spike/probes-round-4/`.

## What has been learned that changes how to work

- Fixing prose does not converge; building with a reviewer and tests behind each unit does. A design round
  gets one correction pass and one more for what its confirmation finds; the rest goes to the packages.
- A reviewer that reruns the checks and breaks the code in a scratch copy finds what tests miss. Every
  step 3 unit passed its own tests when built, and every review found majors.
- A fix often opens the next gap. An independent confirmation after every fix is what catches it; two of the
  step 3 majors were introduced by fixes.
- When rounds keep finding new cases of one kind, change the approach, do not patch again: an allow-list in
  place of a deny-list for the approved command; one loop under one rule for a state machine; a differential
  test against an independent checker in place of hand-picked cases.
- Probe a platform assumption before building on it. Round 4 cost under two dollars, confirmed the verdict
  design could work, and found three things no plan knew (the sandbox, the ten-minute stop of headless
  background work, which git hooks a merge runs). The prober misread five of eleven results; the independent
  check caught each.
- Units built at the same time meet at their seams. Give each builder what the other is changing, in
  `notes`, and add a test that crosses both.
- An agent with an explicit tool list starts with about 3,000 tokens of context; one without starts with
  about 19,000. A workflow step cannot spawn agents; a workflow may call another one level deep only; a
  script cannot read files or run commands. A missing hook launcher does not block anything, so the launch
  command guards itself.
- The assistant's own shell runs sandboxed: it cannot reach the package index without `--system-certs`, and
  a project `CLAUDE.md` is not loaded for a project under `/private/tmp`.

- **An agent's turn ends its step.** A fixer started the whole suite in the background, armed a monitor
  and ended its turn to wait: the step failed with no report (07:19 on 2026-11-26), and the suite was
  killed with it. A step's agent waits inside its turn, with foreground `until ...; do sleep 10; done`
  calls of up to ten minutes each. `widen-fix-open.js` says so since then; for a unit build the sentence
  is in the notes `make_unit_args.py` writes, because editing `widen-build-unit.js` while its runs are in
  flight would cost them their cached steps on a resume. A step that fails this way leaves its work in
  the worktree: relaunch with a note that says what is there and asks for it to be verified and finished.
- **A fix round after a unit's two passes: seal first, or pass `since`.** `widen-fix-open.js` gives the
  confirmer the diff from `HEAD`, which is this round's change only in a sealed worktree
  (`ORCHESTRATION.md` 7: save, `slip`, `seal`, then the round). In an unsealed one, pass
  `since: refs/widen/<key>/<the last mark>`.
- **Scratch copies get their own directory from `mktemp -d`.** A confirmer of the `survey-2` follow-up
  named its mutant copies `m1` to `m6` in the session's shared scratchpad and removed older folders of
  those names, which may have been another run's (reported by itself, 2026-11-25 17:12; nothing in the repository
  was touched). The widening's scripts already say `S=$(mktemp -d)`; the notes of every slice launch
  say it too: a scratch copy lives in a directory the agent made with `mktemp -d` in that call, never
  under a fixed name in a shared directory, and an agent removes only what it made.
- **A confirmer's finding about another unit's file must not reach the same round's second pass.** Seen on
  2026-11-27: `walls-write-r4`'s confirmer listed `catalogue`'s red level under `still_open`, and the second
  pass fixed it in the `walls-write` worktree, the other way round from `catalogue`'s own round (the fixture
  changed, a spec sentence added, `catalogue`'s test edited). `unit.sh scope` named the files, and they were
  put back before the seal. Both scripts now say it (`widen-fix-open.js`: a finding whose file is not on the
  unit's lines is not-fixed with its owner named; both: the confirmer puts such a problem in `checks_rerun`
  and the sources file, not under `still_open`). **Always run `unit.sh scope` before a seal and read what it
  names**; a file it names is either sanctioned as a hunk for a reason or put back.
- **A unit's tests state assumptions about its base** (a fixture that leaves 'the shipped row' alone, an
  example that adds a directory the stack already has, an environment without `PATH`, an expectation written
  against a stand-in). Every unit stacked so far met one. After each replay run the unit's own test files
  and its cross tests at once (two minutes), before the full check, and give a failure its own seam round.


## Where things are

| Path | Contents |
|---|---|
| `rewrite/STATE.md` | This record |
| `rewrite/BACKLOG.md` | What the user put off until after 1.0, with what 1.0 does in the meantime |
| `rewrite/LOG.md` | The dated history, in two parts: up to the first compaction, and what reported on 2026-11-24 |
| `rewrite/WARMUP.md` | The prompt that reloads a session after compaction or from cold |
| `rewrite/spec/` | The design; `README.md`, `conventions.md`, `decisions.md`, `decisions-later.md`, `platform.md`, `packaging/build-plan.md` are the places to start |
| `rewrite/plans/step-<n>/` | Build plans, one per unit, with `ORDER.md` (order, owners, cross-unit rules), `REVIEW.md` and `RESOLUTIONS.md` |
| `rewrite/findings/` | The ledger: `sources/`, `triage/`, `outcomes/`, `results/`, `ledger.json`, `by-package/` |
| `rewrite/workflows/` | Every workflow script run so far |
| `rewrite/tools/` | `spec_lint.py`, `sections.py`, `gen_packages.py`, `findings.py` |
| `rewrite/history/design-v1/` | The six original design documents, unchanged |
| `rewrite/spike/` | The probe plugin and the evidence of each probe round |
| `next/` | The product being built; the plugin is `next/plugins/vsdd-factory/` |
| `plugins/`, `crates/` | The old system: read for reference, never edit |

## Keeping this record current

Update this file at the end of every step and before ending or compacting a session: what is in flight, the
next actions, the commit list, and what is waiting on the user. Put history in `rewrite/LOG.md`, not here.
Workflow results are written to files under `rewrite/` before a step is marked done, because workflow output
does not survive a session.
