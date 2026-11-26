# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-11-26, with step 6 of the slice and wave 1 of the
widening in flight.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md in full. It is the resume record and it wins over anything you remember.
2. Read, for the work now running:
   - rewrite/plans/step-6/ORDER.md, sections 2, 4 and 7 (the last slice step and the first real run);
   - rewrite/plans/widen/ORCHESTRATION.md, sections 7 and 8 (what to do around a unit, and for each state
     a unit can be found in), and rewrite/plans/widen/HELPER.md;
   - rewrite/plans/widen/wave-1/ORDER.md, section 8 (the order of building and the stack), and
     rewrite/plans/widen/wave-1/LAUNCH-NOTES.md;
   - rewrite/plans/widen/wave-2/ORDER.md.
3. Run these and read what they print:
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -5
   sh rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   python3 rewrite/tools/findings.py build | head -3 ; python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -15
   Do not run the full test suite to warm up: builders are working in the main checkout and in the unit
   worktrees, and a full run takes half an hour.
4. For each workflow that STATE.md lists as in flight, work out its state: still running (wf_status names
   a step), finished (its notification arrived, or its result is in rewrite/findings/results/), or lost
   with an earlier session and needing a relaunch from its script with the saved args. Never read a
   workflow's raw output file whole: load it with a short script and print the parts you need.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me.
   Then carry on with the next action in STATE.md without waiting, unless something there waits on me.

Rules that always apply: Fable at extra-high effort plans, Sonnet at extra-high effort writes code, Opus at
extra-high effort reviews; use a workflow whenever one applies; commit locally at each step boundary and
push only when I ask; no attribution lines of any kind in commit messages; mirror a new capability back to
me before designing it; keep rewrite/STATE.md current at every step boundary; cost is not the constraint,
so finish fast while keeping independent review, confirmation after each fix and the tests; never put my
keys, my .mcp.json or my private instruction text into the repository or into an outside request, and scan
what is staged before every commit; write everything in English.
```
