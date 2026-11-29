# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-11-29 at 05:39: forty-two levels of the widening are on
the trunk (`artifacts-rule` at 02:16, `fix-lint` at 03:40, `fix-gate-plan` and `wave-checks` at 05:34); the record
of the last three is not committed yet, because two full checks stand on the tip (`skills-tools`, the first unit
of wave 3, and the round `fix-artifacts-rule`), and one record commit follows them. **One question blocks
landings: the plugin has reached its 3 MB size cap (item 27 of "Waiting on the user"); five closed units wait on
the stack for the answer, and a round that raises the cap is built and lands only on the user's word.** Twelve
workflows run. Three guard readers were turned from tables into shapes this night (the secrets rule's reader of
web calls, the read-walls rule's Grep glob, the tests' gate registry), and a fault in how test sets were written
was found and closed (a folder named beside a file inside it runs only the file).

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md from its head through the section "Next actions, in order" (it is long: read it
   in pages; what follows that section is reference). It is the resume record and it wins over anything
   you remember. Its section "In flight when this was written" has the paragraph "At <time>" with every
   run and background command, the stack, how rounds and builds run on their measured sets, the nine
   steps of "When a workflow reports", and what is not committed. Then read items 25, 26 and 27 of its
   section "Waiting on the user" (27 has no default and blocks landings) and the first nine bullets of its
   section "What has been learned that changes how to work".
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (the trunk, the stack, a landing and its record),
     7 and 8, and rewrite/plans/widen/HELPER.md;
   - rewrite/plans/widen/wave-2/ORDER.md, sections 2 and 8, and rewrite/plans/widen/wave-2/LAUNCH-NOTES.md;
   - rewrite/plans/widen/wave-3/RESOLUTIONS.md, sections 3 to 6, and rewrite/plans/widen/wave-3/ORDER.md,
     sections 1, 2 and 8;
   - rewrite/plans/widen/wave-3/LAUNCH-NOTES.md;
   - decision D41 at the end of rewrite/spec/decisions-later-2.md;
   - the entries of rewrite/LOG.md from 01:05 on 2026-11-29 on;
   - rewrite/workflows/widen-fix-open.js, its head through the line that defines CHECKS_AT.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | grep -v 'wave-3/' | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -4
   git rev-list --count origin/rewrite/v1..HEAD
   bash rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   ls /Users/jmagady/dev2/vsdd-factory-units/.check/
   python3 rewrite/tools/findings.py build | head -1 ; python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -12
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.check/ | head -4
   tail -3 of each full.txt and own.txt that the paragraph "At <time>" of rewrite/STATE.md names as running
   df -h /System/Volumes/Data | tail -1
   Do not run the full test suite to warm up: a full check of the stack may be running in a unit worktree
   (STATE.md says whether), and no record commit is made while one runs (STATE.md says why).
4. For each workflow and background command that STATE.md lists as in flight, work out its state: still
   running (wf_status names a step with a recent write), finished (its notification arrived, or its result
   is in rewrite/findings/results/), or dead and to be taken up again as the section "In flight" says
   (a resume with exactly the saved args where the script is unchanged; else a fresh launch with a note
   that the earlier attempt's work is in the worktree; and first look for record files an interrupted
   confirmation already wrote). Never read a task's raw output file whole: use
   python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py <task id> <name>, or a short
   script of your own, and print the parts you need.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me
   (the disk clean-up is still my question to answer: delete nothing until I say which items; items 25,
   26 and 27 of "Waiting on the user" are mine too; 27, the plugin's size cap, blocks landings until I answer).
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
write: never stage it and never revert it; never change my Claude Code configuration, the plugins it
enables among it; read the clock with date before you write a time down; write everything in English and
use they/them for me.
```
