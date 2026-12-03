# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Rewritten on 2026-12-03 at 13:05 for a compaction on the Linux worker.
Part (0.0) of the block 'RESUME HERE' in `rewrite/STATE.md` is the index of that moment and wins over
everything older in the record; part (0.10) holds every step as one dated sentence, newest last.

Where things stood then: the work runs on the Linux worker `claude-01` since 2026-12-03 (128 threads; the
whole suite in seven minutes as 32 processes; nothing is 'load' any more). Twenty-seven levels landed on
2026-12-02 and were pushed (`c1ee8375`); twelve closed levels stand stacked on that point for the next
landing (the top is `ci2-tests`); the record commits above the pushed point are local. Fifteen unit builds
and twelve rounds run; forks take reports as they arrive. The real story legs and the brownfield ingest
passed on Linux under the rebuilt guard. The stack is not yet green here: it needs the rounds `linux-reds`
and `fix-walls-paths-r4` on it. The owner's date is Saturday 2026-12-05 at midnight; their word of
2026-12-03 is to run flat out.

```
We are continuing the vsdd-factory 1.0 rewrite on branch rewrite/v1, on the Linux worker claude-01.
Warm up before doing anything else. R is /Users/jmagady/dev2/vsdd-factory, U is
/Users/jmagady/dev2/vsdd-factory-units.

1. Read ~/MOVED-TO-WORKER.md (the machine; there is no macOS here). Then read rewrite/STATE.md: its head
   (lines 1 to 70), then THE INDEX, part (0.0) of the block that begins "RESUME HERE, AT":
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**(0.0) THE INDEX OF');print(t[i:t.index('**(0.1) THE AIM.**',i)])"
   It wins over everything older, and over what you remember. It gives the trunk, the stack for the next
   landing, what is closed and not stacked, every unit build and round in flight with its task id and run
   id, what the orchestrating session owes (its first rows: the forks and background tasks in flight, the
   machine, how a run is launched and relaunched), what waits on me, and the next free finding id. Then
   read the newest steps of part (0.10), one dated sentence a step:
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**(0.10) SINCE THE DIGEST');b=t[i:t.index('**(A) WHERE THINGS STAND.**',i)];print(b[-14000:])"
   The sentences of one unit are found by its key:
   python3 -c "t=open('rewrite/STATE.md').read();i=t.index('**RESUME HERE, AT');b=t[i:t.index('**END OF THE RESUME BLOCK.**',i)];k=b.rindex('<a phrase>');print(b[k-200:k+3000])"
   Part (F) of the same block is the steps at a unit's report (k=b.index('**(F)');print(b[k:k+7000])).
   Never print the block whole.
2. Read, for the work now running:
   - U/.orch/take_report.txt (how a fork takes a round's report) and
     U/.orch/machine_paragraph_20261203.txt (what every launch file's notes end with: the machine, the red
     lists of this machine, how a restarted agent goes on);
   - the head comments of these helpers in U/.orch: new_launch.py (a new run is launched from a script that
     carries its arguments: Workflow({scriptPath}) and nothing typed), launch_args.py and
     relaunch_scripts.py with in_flight.py (a stopped run is started again by its run id), add_paths.py
     (the only way path lines are added), join_one.sh (one join of the stack), full_check_at.sh and
     full_check_base.sh (a whole suite, under the cover of the real gh), land_over_records.sh (a landing
     over local record commits), claude_guarded.sh (the guard of every real claude run, bubblewrap here),
     stalls.py, watch_marks.sh, state_since.py and state_index.py (the record tools);
   - rewrite/plans/widen/ORCHESTRATION.md, sections 5 (5.3 a landing, 5.4 its record), 7 and 8;
   - the last twenty entries of rewrite/LOG.md.
3. Run these and read what they print:
   date '+%Y-%m-%d %H:%M'; uptime; cat U/.slots/limit
   git status --short | head; git log --format='%h %G? %s' -3 | cut -c1-140; git rev-list --count origin/rewrite/v1..HEAD
   python3 -B U/.orch/in_flight.py
   python3 -B U/.orch/stalls.py | tail -6
   for k in $(python3 -c "import ast;t=ast.parse(open('/Users/jmagady/dev2/vsdd-factory-units/.orch/state_index.py').read());print(' '.join([ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='STACK'][0]))"); do echo "$k $(git rev-parse --short=8 widen/$k)"; done
   sh U/.orch/early_cuts_w5.sh --table | cut -c1-200; sh U/.orch/w6_cuts.sh --table | cut -c1-200; sh U/.orch/w7_cuts.sh --table | cut -c1-200
4. For each run and fork the index lists, work out its state: still at work (in_flight.py: fewer agents
   returned than started and a fresh transcript), reported (its notification arrived, or its journal ends
   in a result for every agent), or dead. A report is taken by a fork of yourself (the Agent tool,
   subagent_type fork) that follows take_report.txt, runs everything whole and returns the sealed id, the
   path lines as a file for add_paths.py, and any new finding as text with the id ORCH-<n> for you to
   number; you order the joins, one at a time. A fork that was at work when the context was compacted
   returns by a notification: act on its return as the index says. A dead run is started again from
   U/.orch/relaunch/<run id>.js with Workflow({scriptPath, resumeFromRunId}) after its arguments were
   saved by launch_args.py --write and relaunch_scripts.py. Never send a message to an agent of a
   workflow (a fork you started with the Agent tool is not one). Never read a task's raw output file
   whole: read a run's last result from its journal with a short script.
5. Tell me in a few lines where we are, what is running, what you will do next and what you need from
   me. Then carry on without waiting: take the reports that arrived, order the joins, launch what is
   prepared, cut a unit when its mark `built` stands, run the stack's full check when the rounds it
   waits for are on it, and land when that check is green here and I have answered what blocks it.

How the work is done here (my own practices; keep them): a round or a unit is launched only after its
path lines are in (add_paths.py) and its notes end with the machine paragraph; the stop rule: only a
blocker, or a major on the path of ordinary use, gets another round, and a red test on a tree that is to
be stacked is never left; a unit cut from the preview of survey-build is not stacked before survey-build;
between landings the record commits stay local; every real claude run goes through the guard, outside the
sandbox, in the background, and its result is read by a fork; a time written into the record is read from
`date` or from a file's time, and a commit id is copied from git; findings are numbered by you alone.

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
