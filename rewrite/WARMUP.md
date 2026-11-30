# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-11-30 at 00:27: fifty-five levels of the widening are on
the trunk (`fix-walls-identity` and `fix-driver-attribution` landed at 20:29 on 2026-11-29; the plugin there is
3,144,417 bytes, 1,311 under its cap). **One question blocks landings: the plugin's 3 MB size cap (item 27 of
"Waiting on the user"). Sixteen closed units stand above the trunk in two chains that are joined when
`rules-order`'s sixth round is sealed; with them the plugin is over 4.0 MB.** Thirteen workflows run: six rounds
(`rules-order`, `prelude`, `agents-reviewers`, `spike-walled`, `skills-authoring`, `importer`), six unit builds
of wave 3 (`origin-verdict`, `team-sync`, `survey-build`, `wf-ingest`, `wf-spec`, `gate-sweep`) and the last
planning group of wave 4, after which the wave's planning is closed. Items 28, 29 and 30 wait and do not block.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1. Warm up before doing anything else.

1. Read rewrite/STATE.md: its head (lines 1 to 70), then, in the section "In flight when this was written",
   the paragraph that begins "At <time>" (one very long line: read it with a short script, not whole). Its
   part "(0) THE DIGEST" is the resume record in short and wins over anything you remember: the trunk, the
   two chains of the waiting stack with their commits, the thirteen workflows with their task ids and what
   each needs when it reports, the cuts to make as unit builds close, the close of wave 4's planning, what
   waits on me, and what was learned since the last compaction. Print part (0) whole, for example:
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**(0) THE DIGEST.**');print(t[i:t.index('**(1) THE TRUNK**',i)])"
   Parts (1) to (7) of that paragraph hold the detail of each unit: read the sentences on a unit when you
   handle it (search the paragraph for its key), not all of them now. Then read the section "Next actions,
   in order" (item 0 only), items 27 to 30 of the section "Waiting on the user" (27 has no default and
   blocks landings) and the first nine bullets of "What has been learned that changes how to work".
2. Read, for the work now running:
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (the trunk, the stack, a landing and its record),
     7 and 8, and rewrite/plans/widen/HELPER.md;
   - the entries of rewrite/LOG.md from the line that begins "- **The eighth round of `rules-secrets`
     reported at 21:26**" to its end;
   - rewrite/workflows/widen-fix-open.js, its head through the line that defines CHECKS_AT;
   - the launch files of four rounds in flight, their fields about and notes only:
     rewrite/plans/widen/launch/widen-rules-order-r6.json, widen-agents-reviewers-r5.json,
     widen-spike-walled-r3.json, widen-prelude-r4.json;
   - rewrite/plans/widen/wave-4/ORDER.md and the three files RESOLUTIONS-state.md, RESOLUTIONS-gates.md
     and RESOLUTIONS-e2e.md beside it, their first section and their section on what the close must carry.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M' ; uptime
   git status --short | awk '{print $1}' | sort | uniq -c ; git log --format='%h %G? %s' -4 | cut -c1-150
   git rev-list --count origin/rewrite/v1..HEAD
   bash rewrite/tools/unit.sh list
   the wf_status command in the section "In flight" of rewrite/STATE.md
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.check/ | head -6
   ls -t /Users/jmagady/dev2/vsdd-factory-units/.orch/ | head -12
   python3 rewrite/tools/spec_lint.py | tail -1
   ls -t rewrite/findings/results | head -14 ; ls rewrite/findings/pending
   df -h /System/Volumes/Data | tail -1
   Do not run the full test suite to warm up, and do not run findings.py build: a landing's outcome files
   are ordered before any ledger build (STATE.md says how). No record commit is made while a full check
   that is to land something stands on the tip. A record commit names its paths and never stages rewrite/
   whole: the planners of wave 4 write plans in the main checkout.
4. For each workflow that part (0) lists as in flight, work out its state: still running (wf_status names
   a step with a recent write), finished (its notification arrived, or its result is in
   rewrite/findings/results/), or dead and to be taken up again as the section "In flight" says (a
   resume with exactly the saved args where the script is unchanged; else a fresh launch with a note
   that the earlier attempt's work is in the worktree; and first look for record files an interrupted
   confirmation already wrote). Never read a task's raw output file whole: use
   python3 -B /Users/jmagady/dev2/vsdd-factory-units/.orch/save_result.py <task id> <name>, or a short
   script of your own, and print the parts you need. Never send a message to an agent of a workflow.
5. Tell me in a few lines where we are, what is running, what you will do next, and what you need from me
   (item 27, the plugin's size cap, blocks every landing of the waiting stack until I answer; items 28,
   29 and 30 are mine too and do not block; the questions of wave 4's planning come to me at its close,
   one of them a repository secret that I set myself; the disk clean-up is still my question: delete
   nothing until I say which items). Then carry on with the next action of part (0) without waiting,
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
