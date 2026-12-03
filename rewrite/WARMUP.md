# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-12-03 at 11:35 (part (0.0) of the block 'RESUME HERE'
in `rewrite/STATE.md` is the index of that moment and wins; THE FIRST ROW OF ITS LIST 'OWED BY THE
ORCHESTRATING SESSION' holds the facts of the machine; part (0.10) holds every step as one dated sentence).
SINCE 2026-12-03 THE WORK RUNS ON A LINUX WORKER (`claude-01`: Ubuntu 24.04, x86_64, 128 threads; read
`~/MOVED-TO-WORKER.md` first; every folder keeps its path; there is no macOS, so every Mac form in older
text of the record is history): the whole suite runs in seven minutes as 32 processes, the test queue has
48 slots, and nothing is 'load' any more. The user's date for all planned functionality is **Saturday
2026-12-05 at midnight**; the owner's word of 2026-12-03 is to run flat out. Twenty-seven levels landed on
2026-12-02 and were pushed (`c1ee8375`); ten closed levels stand stacked on that point; local record commits
stand above it, not pushed; seventeen unit builds and ten rounds are in flight, relaunched on the worker by
their run ids. A STOPPED RUN IS RELAUNCHED from `U/.orch/relaunch/<run id>.js` with
`Workflow({scriptPath, resumeFromRunId})` (`U/.orch/launch_args.py --write`, then
`U/.orch/relaunch_scripts.py`), never by typing its arguments. No real claude run until the guard
`U/.orch/claude_guarded.sh` is rebuilt for Linux. The numbered steps of the block below that name files or
commands of 2026-12-02 are history where the index says otherwise: follow the index.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md: its head (lines 1 to 70), then PART (0.0), THE INDEX, of the block that begins
   "RESUME HERE, AT" (written at 05:32 on 2026-12-02 by U/.orch/state_index.py; it wins over parts (0.1)
   to (0.9) of the digest, over parts (A) to (L) of that block and over everything you remember):
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**(0.0) THE INDEX OF');print(t[i:t.index('**(0.1) THE AIM.**',i)])"
   It gives the trunk, the stack for the next landing, every unit build and round in flight with its
   task id and run id, what the orchestrating session owes, what waits on me, and the product defects
   found and not yet landed. THE DETAIL of every line is in part (0.10), SINCE THE DIGEST, one dated
   sentence a step, newest last (about 80,000 characters: never print it whole; print its last entries,
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**(0.10) SINCE THE DIGEST');b=t[i:t.index('**(A) WHERE THINGS STAND.**',i)];print(b[-9000:])"
   and the sentences of a unit when you handle it, by searching for its key in the block, as below).
   Parts (0.1) to (0.9) are the digest of 01:41: (0.1) the aim and the user's date still hold; the rest
   is history where the index or (0.10) says otherwise. Parts (A) to (L) of the same block keep the detail of each unit and ruling
   (the block is very long: never print it whole; print the sentences of a unit when you handle it:
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**RESUME HERE, AT');b=t[i:t.index('**END OF THE RESUME BLOCK.**',i)];k=b.index('<a phrase>');print(b[k-200:k+3000])"
   ). Part (F) there is the steps at a report, part (G) how a run that ended on a connection error is
   recovered, part (L) how the work is done since 2026-12-01.
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (5.3 a landing, 5.4 its record), 7 and 8, and
     rewrite/plans/widen/HELPER.md;
   - /Users/jmagady/dev2/vsdd-factory-units/.orch/take_report.txt (how a fork takes a light round's
     report) and the head comments of full_check_at.sh, land_record2.py, early_cuts_b.sh, early_join.sh,
     early_cuts_hub.sh, co_batches.py and ci_batches.py in the same folder;
   - the entries of rewrite/LOG.md from the line that begins "- **The user gave a date at about 22:50"
     to its end;
   - rewrite/workflows/widen-fix-open.js, its head through the line that defines CHECKS_AT;
   - the field about and the first 2,500 characters of the field notes of these launch files under
     rewrite/plans/widen/launch/: widen-survey-build-r5.json, fix-spec-files.json, ci-longname.json,
     fix-spawn-bytecode.json, co-hook-core.json (one batch of the close-out, as the model of the others),
     plan-wave5-close.json (its notes are a list: print the last twelve);
   - rewrite/plans/widen/wave-5/ORDER.md when its planning close has reported (the order of the cuts),
     and the heading "For make_unit_args_w5.py" of wave-5/RESOLUTIONS.md.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -3 | cut -c1-150
   git rev-list --count origin/rewrite/v1..HEAD
   tail -16 /Users/jmagady/dev2/vsdd-factory-units/.check/fix-spawn-bytecode-full/own.txt | cut -c1-200
   git rev-parse refs/widen/fix-spawn-bytecode/checked widen/fix-spawn-bytecode
   cat /Users/jmagady/dev2/vsdd-factory-units/.slots/limit
   cat /Users/jmagady/dev2/vsdd-factory-units/.check/py311-hooks/own.txt
   the wf_status command in the section "In flight" of rewrite/STATE.md (forty-one runs)
   for k in origin-refusals survey-upkeep flags-story team-claims wf-feature e2e-smoke wf-wave wf-verify wf-maintain; do echo "$k $(git rev-parse -q --verify refs/widen/$k/built)"; done
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.check/ | head -10
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.orch/ | head -15
   python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -24 ; ls rewrite/findings/pending | wc -l
   df -h /System/Volumes/Data | tail -1
   (bash rewrite/tools/unit.sh list takes minutes under the machine's load: run it in the background if
   you need it.) Do not run the full test suite to warm up, and do not run findings.py build. A record
   commit names its paths and never stages rewrite/ whole. Every test run you start gets a SHORT temp
   root of its own under the session's scratchpad (TMPDIR=<scratchpad>/tmp/<a few letters>), never under
   the units folder.
4. For each workflow that part (0.3) lists, work out its state: still running (wf_status names a step
   with a recent write), finished (its notification arrived, or its result is in
   rewrite/findings/results/), or dead. A light round that finished is given to a fork (the prompt of
   part (0.1)); a planning group's result is saved and its wave's close launched when all three have
   reported; a unit build's report goes through part (F) and then its dependents are cut (0.6). A dead
   run is taken up as part (G) says: read its journal and its worktree first; resume it with
   resumeFromRunId and exactly the saved arguments; read the journal again afterwards. Never read a
   task's raw output file whole: use python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py
   <task id> <name>, or a short script of your own, and print the parts you need. Never send a message
   to an agent of a workflow (a fork of your own that you started with the Agent tool is not one).
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from
   me (part (0.9): the machine's load from my other projects is the largest brake; none of the questions
   blocks). Then carry on with what the digest names next (the landing when its check has ended; a
   report to take; a cut to make at a mark `built`) without waiting, unless something there waits on me.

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
