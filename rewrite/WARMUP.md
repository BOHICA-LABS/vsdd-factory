# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-11-29 at 16:33: fifty-three levels of the widening are on
the trunk (`fix-walls-anchor` and `fix-trunk-smalls` landed at 15:40; the plugin there is 3,141,885 bytes, 3,843
under its cap). **One question blocks landings: the plugin's 3 MB size cap (item 27 of "Waiting on the user").
Thirteen closed units stand as one stack above the trunk and wait for the answer; with them the plugin is over
3.83 MB.** Nine workflows run: a trunk round on the read wall (containment by file identity, after a leak was
measured at spellings `realpath` does not unify), the fifth round of `rules-order` (a review result without its
loop and pass is refused, after a real story run failed on it: `ORCH-31`), two short rounds that resolve stopped
replays (`spike-bounds`, `gate-release`), and four units of wave 3 (`origin-verdict`, `spike-walled`, `prelude`,
`importer`). Two more questions wait and do not block: items 28 and 29.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md from its head through the section "Next actions, in order" (it is long: read it
   in pages; what follows that section is reference). It is the resume record and it wins over anything
   you remember. In its section "In flight when this was written", the paragraph that begins "At <time>"
   opens with "IN SHORT": the trunk, the stack of waiting units with its commits, the nine workflows with
   their task ids and what each needs when it reports, what waits on me, the rounds planned for later and
   what was learned today. That head holds over every older sentence below it. Then read items 27, 28
   and 29 of the section "Waiting on the user" (27 has no default and blocks landings) and the first
   nine bullets of the section "What has been learned that changes how to work".
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (the trunk, the stack, a landing and its record),
     7 and 8, and rewrite/plans/widen/HELPER.md;
   - rewrite/plans/widen/wave-3/ORDER.md, sections 1, 2 and 8, and the last sixty lines of
     rewrite/plans/widen/wave-3/LAUNCH-NOTES.md;
   - the entries of rewrite/LOG.md from the line "Record commit at 13:26" of 2026-11-29 to its end;
   - rewrite/workflows/widen-fix-open.js, its head through the line that defines CHECKS_AT;
   - the launch files of the rounds in flight, their fields about and notes only:
     rewrite/plans/widen/launch/fix-walls-identity.json, widen-rules-order-r5.json,
     widen-spike-bounds-r4.json, widen-gate-release-r4.json.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -4 | cut -c1-150
   git rev-list --count origin/rewrite/v1..HEAD
   bash rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.check/ | head -6
   tail -12 /Users/jmagady/dev2/vsdd-factory-units/.check/delivery-governed-stack/own.txt
   python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -12 ; ls rewrite/findings/pending
   df -h /System/Volumes/Data | tail -1
   Do not run the full test suite to warm up, and do not run findings.py build: a landing's outcome files
   are ordered before any ledger build (STATE.md says how). No record commit is made while a full check
   that is to land something stands on the tip.
4. For each workflow that STATE.md lists as in flight, work out its state: still running (wf_status names
   a step with a recent write), finished (its notification arrived, or its result is in
   rewrite/findings/results/), or dead and to be taken up again as the section "In flight" says (a
   resume with exactly the saved args where the script is unchanged; else a fresh launch with a note
   that the earlier attempt's work is in the worktree; and first look for record files an interrupted
   confirmation already wrote). Never read a task's raw output file whole: use
   python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py <task id> <name>, or a short
   script of your own, and print the parts you need. Never send a message to an agent of a workflow.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me
   (item 27, the plugin's size cap, blocks every landing of the waiting stack until I answer; items 28
   and 29 are mine too and do not block; the disk clean-up is still my question: delete nothing until I
   say which items). Then carry on with the next action in STATE.md without waiting, unless something
   there waits on me.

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
down; write everything in English and use they/them for me.
```
