# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-12-02 at 01:42 (the counts in this paragraph are of
that time; part (0) of the block 'RESUME HERE' in `rewrite/STATE.md` is the digest of that moment and
wins): the user's date for all planned functionality is **Saturday 2026-12-05 at midnight**. The trunk is
frozen at `0cb20ebbb` (pushed); a stack of forty-four closed levels waits on one full check, which runs on
the sealed commit `4252401a` in a detached worktree and is expected to end at about 03:00; then it lands,
its record is committed and it is pushed. Forty workflows run: sixteen unit builds and older rounds,
nineteen light rounds (fifteen batches of the close-out, three rounds for the first red run of the root
workflow on hosted runners, one for a product defect of the spec decision), and the planning of waves 5,
6 and 7. Two product defects were found on the night of 2026-12-01: on Python 3.11 to 3.13 a Bash call
that holds one long word is blocked, and the spec decision of a specification of about sixty files or
more cannot be opened; each has its round.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md: its head (lines 1 to 70), then PART (0) of the block that begins "RESUME HERE,
   AT" (the digest written for the compaction of 2026-12-02; it wins over parts (A) to (L) of that block
   and over everything you remember):
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**(0) THE DIGEST OF');print(t[i:t.index('**(A) WHERE THINGS STAND.**',i)])"
   It gives: (0.1) the aim and the user's date; (0.2) THE LANDING and its steps, the first thing to look
   at; (0.3) every workflow in flight with its task id and run id and what it needs at its report;
   (0.4) what is closed and sealed; (0.5) the background commands and the fork still at work; (0.6) the
   cuts to make and the signal of each; (0.7) what was found; (0.8) what the orchestrating session owes;
   (0.9) what waits on me. Parts (A) to (L) of the same block keep the detail of each unit and ruling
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
