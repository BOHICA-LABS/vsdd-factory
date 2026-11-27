# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-11-27 at 03:17: the thin slice is complete, the hold
is over, the first eight levels of the widening are on the trunk, and the rest of wave 1 and the first
units of wave 2 are in flight.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md in full. It is the resume record and it wins over anything you remember. Its
   section "In flight when this was written" has the table of runs, the nine steps of "When a workflow
   reports", and what is not committed; its section "Next actions, in order" says what comes next.
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (the trunk, the stack, a landing and its record),
     7 and 8 (what to do around a unit, and for each state a unit can be found in), and
     rewrite/plans/widen/HELPER.md;
   - rewrite/plans/widen/wave-1/ORDER.md, section 8, and the row of walls-read in
     rewrite/plans/widen/wave-1/LAUNCH-NOTES.md;
   - rewrite/plans/widen/wave-2/ORDER.md, sections 2 and 8, and rewrite/plans/widen/wave-2/LAUNCH-NOTES.md;
   - the last eight entries of rewrite/LOG.md.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -6
   git rev-list --count origin/rewrite/v1..HEAD
   bash rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   python3 rewrite/tools/findings.py build | head -1 ; python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -15 ; ls /Users/jmagady/dev2/vsdd-factory-units/.check/
   Do not run the full test suite to warm up: units are being built and checked in their worktrees, the
   load average is 300 to 440, and a full run takes about an hour.
4. For each workflow and background command that STATE.md lists as in flight, work out its state: still
   running (wf_status names a step), finished (its notification arrived, or its result is in
   rewrite/findings/results/), or lost with an earlier session and needing a relaunch from its script with
   the saved args in rewrite/plans/widen/launch/. Never read a task's raw output file whole: use
   python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py <task id> <name>, or a short
   script of your own, and print the parts you need.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me.
   Then carry on with the next action in STATE.md without waiting, unless something there waits on me.

Rules that always apply: Fable at extra-high effort plans, Sonnet at extra-high effort writes code, Opus at
extra-high effort reviews; use a workflow whenever one applies; commit locally at each step boundary and
push only when I ask; no attribution lines or session trailers of any kind in commit messages; never
--no-verify, never force-push main, never move a release tag; plain signed git commit by path, never git
commit-tree; mirror a new capability back to me before designing it; keep rewrite/STATE.md current at
every step boundary; cost is not the constraint, so finish fast while keeping independent review,
confirmation after each fix and the tests; never put my keys, my .mcp.json or my private instruction text
into the repository or into an outside request, and scan what is staged before every commit
(python3 -B rewrite/tools/scan_staged.py); the root CLAUDE.md holds an uncommitted section you did not
write: never stage it and never revert it; read the clock with date before you write a time down; write
everything in English and use they/them for me.
```
