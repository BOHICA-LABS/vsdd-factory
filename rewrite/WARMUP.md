# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-12-01 at 15:44 (the counts in this
paragraph are of that time; the block it names in `rewrite/STATE.md` is kept current and wins): the closed
units above the trunk are one chain of forty levels on the record commit `fbdf07b0`, `fix-no-abbrev` on top
(the plugin there is 5,056,289 bytes against its cap of 3,145,728). **One question blocks every landing: the
plugin's size cap (item 27 of "Waiting on the user").** A whole run of every suite on the top is complete:
red are the size cap and two tests that each have a round (`ORCH-66`, `ORCH-69`). Eight workflows run: the
rounds `widen-survey-build-r4` (most of wave 4 waits for it), `fix-walls-rule-r4`, `fix-walls-paths-r2`,
`widen-rules-bash-r3`, `fix-battery-import` and `fix-count-pins`, and the unit builds `team-harness` and
`wf-spike-discover`. The connection to the model failed twice on 2026-12-01 and every run was recovered.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md: its head (lines 1 to 70), then the block that begins "RESUME HERE, AT" inside the
   section "In flight when this was written" (one very long line: print the block with a short script,
   never the line whole):
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**RESUME HERE, AT');print(t[i:t.index('**END OF THE RESUME BLOCK.**',i)])"
   That block is the resume record and wins over anything you remember and over every sentence below it:
   (A) where things stand, (B) the chain of closed levels with their commits, (C) what stands beside it,
   (D) the workflows in flight with task ids, run ids, the file of each one's saved arguments and what
   each needs when it reports, (E) the whole run on the top and where its output is, (F) the steps at
   a report, in order, with their commands, (G) how a run that ended on a connection error is recovered,
   (H) the findings entered on 2026-12-01, (I) what is still to cut and in which order, (J) what waits on
   me, (K) the slips of the last session. The older block "IN SHORT, AT 18:27" right after it keeps the
   detail of each unit and each ruling: read its sentences on a unit when you handle that unit (search for
   its key), not all of it now. Then read items 27 to 34 of the section "Waiting on the user" (27 has no
   default and blocks landings) and the first six bullets of "What has been learned that changes how to
   work".
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (the trunk, the stack, a landing and its record),
     7 and 8, and rewrite/plans/widen/HELPER.md;
   - the entries of rewrite/LOG.md from the line that begins "- **Between 08:43 and 08:47 a connection
     failure" to its end;
   - rewrite/workflows/widen-fix-open.js, its head through the line that defines CHECKS_AT;
   - the launch files of the runs that part (D) of that block names, their field about and the first 2,500
     characters of their field notes (each holds rulings of the orchestrating session, and some begin with
     a paragraph added while the run was under way): under rewrite/plans/widen/launch/, on the afternoon of
     2026-12-01 widen-survey-build-r4.json, fix-walls-paths-r2.json, fix-walls-rule-r4.json,
     widen-rules-bash-r3.json, fix-battery-import.json, fix-count-pins.json, widen-team-harness.json and
     widen-wf-spike-discover.json;
   - the docstrings of rewrite/tools/run_breaks.py and rewrite/tools/unit.sh (its verbs), and
     /Users/jmagady/dev2/vsdd-factory-units/.orch/stack_set2.sh whole;
   - rewrite/plans/widen/wave-4/ORDER.md (section 4, the table of units and what each waits for) and
     LAUNCH-NOTES.md beside it: the wave's first unit, origin-refusals, is cut when survey-build is chained.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -4 | cut -c1-150
   git rev-list --count origin/rewrite/v1..HEAD
   bash rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.check/ | head -8
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.orch/ | head -12
   python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -14 ; ls rewrite/findings/pending | wc -l
   df -h /System/Volumes/Data | tail -1
   Do not run the full test suite to warm up, and do not run findings.py build. A record commit names its
   paths and never stages rewrite/ whole. Every test run you start gets a temp root of its own under the
   session's scratchpad (TMPDIR=<scratchpad>/tmp/<name>), never under the units folder.
4. For each workflow that part (D) of that block lists as in flight, work out its state: still running
   (wf_status names a step with a recent write), finished (its notification arrived, or its result is in
   rewrite/findings/results/), or dead. A dead run is taken up as part (G) says: read its journal and its
   worktree first; resume it with resumeFromRunId and exactly the saved arguments of the file part (D)
   names; read the journal again afterwards. Never read a task's raw output file whole: use
   python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py <task id> <name>, or a short
   script of your own, and print the parts you need. Never send a message to an agent of a workflow.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me
   (item 27, the plugin's size cap, blocks every landing of the chain until I answer; item 34 and items 17
   to 33 are mine too and do not block; the stray folder .git at the top of the units folder is mine to
   keep or remove; the disk clean-up is still my question: delete nothing until I say which items). Then
   carry on with what that block names next (a report to take, a cut to make) without waiting, unless
   something there waits on me.

Rules that always apply: Fable at extra-high effort plans, Sonnet at extra-high effort writes code, Opus at
extra-high effort reviews; use a workflow whenever one applies; commit locally at each step boundary and
push only when I ask; no attribution lines or session trailers of any kind in commit messages; never
--no-verify, never force-push main, never move a release tag; plain signed git commit by path, never git
commit-tree; mirror a new capability back to me before designing it; keep rewrite/STATE.md current at
every step boundary; cost is not the constraint, so finish fast while keeping independent review,
confirmation after each fix and the tests; never put my keys, my .mcp.json or my private instruction text
into the repository or into an outside request, and scan what is staged before every commit
(python3 -B rewrite/tools/scan_staged.py); the root CLAUDE.md holds an uncommitted section you did not
write: never stage it and never revert it; never change my Claude Code configuration, the plugins it
enables among it; only the orchestrating session starts a real claude session, and no builder, fixer or
reviewer writes under my Claude Code configuration; read the clock with date before you write a time
down, and copy a commit id from git, never type one; write everything in English and use they/them for me.
```
