# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-11-30 at 18:28, for a compaction (the counts in this paragraph are of that time; the block
it names in `rewrite/STATE.md` is kept current and wins): fifty-five levels of the
widening are on the trunk (the plugin there is 3,144,417 bytes, 1,311 under its cap). **One question blocks
landings: the plugin's 3 MB size cap (item 27 of "Waiting on the user"). The closed units above the trunk are one
chain of twenty-eight levels on the record commit `fbdf07b0`, `fix-env-head` on top; with it the plugin is over
4.6 MB.** Twelve workflows run. Rounds: `survey-build` r3 (twenty-four entries; most of wave 4 waits for it),
`importer` r6, `team-sync` r3, `fix-hook-caller`, `fix-git-forms` r2, `fix-env-head` r2 (a port race found below
it), `fix-gate-release`,
`fix-walls-paths`, `fix-walls-rule`, `fix-spike-label`. Unit builds: `rules-bash` and `e2e-story`, the first unit
of wave 4. A real story run from the chain's top passed at 18:30; the wide set on that top is still running. Item 33 is new and does not block (a recursive shell search from the project root shows an
implementer matching lines of a hidden scenario). Items 28 to 32 wait and do not block.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md: its head (lines 1 to 70), then the block that begins "IN SHORT, AT 18:27 ON
   2026-11-30" inside the paragraph "At <time>" of the section "In flight when this was written" (one
   very long line: print the block with a short script, never the line whole):
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**IN SHORT, AT 18:27');print(t[i:t.index('**(0) THE DIGEST.**',i)])"
   That block is the resume record and wins over anything you remember and over every sentence below it:
   (i) the trunk, (ii) the chain of closed levels with their commits, (iii) what stands
   beside it and on which commit, (iv) the workflows in flight with task ids, run ids and what
   each needs when it reports, (v) the rulings made today, (vi) what is still to cut, (vii) what waits
   on me, (viii) the slips of the last session. Part "(0) THE DIGEST" and parts (1) to (7) after it hold
   the detail of each unit, newest first: read the sentences on a unit when you handle it (search the
   paragraph for its key), not all of them now. Then read the section "Next actions, in order" (item 0
   only), items 27 to 34 of the section "Waiting on the user" (27 has no default and blocks landings)
   and the first ten bullets of "What has been learned that changes how to work".
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (the trunk, the stack, a landing and its record),
     7 and 8, and rewrite/plans/widen/HELPER.md;
   - the entries of rewrite/LOG.md from the line that begins "- **`survey-build` reported at 17:40 after a
     day's build; not closed.**" to its end;
   - rewrite/workflows/widen-fix-open.js, its head through the line that defines CHECKS_AT;
   - the launch files of five rounds in flight, their fields about and notes only:
     rewrite/plans/widen/launch/widen-survey-build-r3.json, fix-walls-rule.json, fix-spike-label.json,
     widen-importer-r6.json, fix-git-forms-r2.json (each holds a ruling of the orchestrating session: a
     stopped replay resolved, a class that reopened and changes shape, a seam that drifted, or a
     limit closed); the plan rewrite/plans/widen/wave-4/env-head-amendment.md, sections 1 and 2; and
     the docstrings of rewrite/tools/run_breaks.py and rewrite/tools/unit.sh (its verbs);
   - rewrite/plans/widen/wave-4/ORDER.md (sections 4, 6 and 8), RESOLUTIONS.md (sections 3 and 5) and
     LAUNCH-NOTES.md beside it: the wave's first units are cut with rewrite/tools/make_unit_args_w4.py
     once survey-build is closed (origin-refusals first); e2e-story is cut and building, and a unit of
     the wave is cut only from a chain that stands on the record's tip, so that its worktree holds its plan.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -4 | cut -c1-150
   git rev-list --count origin/rewrite/v1..HEAD
   bash rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.check/ | head -6
   tail -3 /Users/jmagady/dev2/vsdd-factory-units/.check/top-1828/own.txt
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.orch/ | head -12
   python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -14 ; ls rewrite/findings/pending
   df -h /System/Volumes/Data | tail -1
   Do not run the full test suite to warm up, and do not run findings.py build: a landing's outcome files
   are ordered before any ledger build (STATE.md says how). No record commit is made while a full check
   that is to land something stands on the tip. A record commit names its paths and never stages rewrite/
   whole.
4. For each workflow that part (iv) of that block lists as in flight, work out its state: still running (wf_status names
   a step with a recent write), finished (its notification arrived, or its result is in
   rewrite/findings/results/), or dead and to be taken up again as the section "In flight" says (a
   resume with exactly the saved args where the script is unchanged; else a fresh launch with a note
   that the earlier attempt's work is in the worktree; and first look for record files an interrupted
   confirmation already wrote). Never read a task's raw output file whole: use
   python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py <task id> <name>, or a short
   script of your own, and print the parts you need. Never send a message to an agent of a workflow.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me
   (item 27, the plugin's size cap, blocks every landing of the waiting stack until I answer; items 28,
   29, 30, 32, 33 and 34 are mine too and do not block; item 31 holds the twelve questions of wave 4's planning, each
   built at its default, one of them a repository secret that I set myself in my own terminal; the disk
   clean-up is still my question: delete nothing until I say which items). Then carry on with what that block names next (a report to take, a cut to make) without waiting,
   unless something there waits on me.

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
