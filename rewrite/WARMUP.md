# Warm-up prompt

Paste the block below after a compaction, or as the first message of a new session, to reload what is
needed to continue the 1.0 rewrite. Refreshed on 2026-12-04 at 09:12 on the Linux worker, for a compaction
asked by the director. Part (0.0) of the block 'RESUME HERE' in `rewrite/STATE.md` is the index of that
moment and wins over everything older in the record; its first row under OWED BY THE ORCHESTRATING SESSION
BEGINS WITH "THE STATE AT THE COMPACTION OF" and that hour (thirteen numbered points: the trunk and the
check branch, the stack with the joins that run and the next landing, the model server and what was resumed
and what waits for a fork's verdict, the longest chain and the team line, the forks, the background tasks
and real runs, what is prepared and not launched with its order, the closed units and the riders, my
rulings, my tools changed today, what waits on the owner, what is uncommitted, my errors); the older state
of that row follows it for its commands; its LAST owed row tells the outage of 08:37 to 09:04 as it went;
part (0.10) holds every step as one dated sentence, newest last.

Where things stood then: the owner's date is NOON ON SATURDAY 2026-12-05, and their five decisions of
2026-12-03 stand in the first row of the index under WAITING ON THE USER, with their word of 06:16 on
2026-12-04 that this project and Vestigo come first on the worker. The trunk is pushed as `ece0b396`
(the third landing of the day, 05:50); a throwaway branch `check/2` carries the stack's top for a hosted
reading. The stack holds twelve levels; four more are sealed and joining, among them the two rounds the
next landing waits for (fix-flags-jobs-plugins, the repair of ORCH-290, and fix-job-limits, ORCH-325).
THE CODE-WRITING MODEL (Sonnet) IS SERVED BY THE WORKER'S LOCAL MODEL SERVER, WHICH WAS DOWN FROM 08:37 TO
09:04: twenty-seven runs ended at a builder's or fixer's step; seventeen were resumed at 09:06, the chain
first; the runs whose second fix pass had died are read by forks at their first confirmation and closed
there by the stop rule where nothing open is a blocker or a major on the path. THE DATE IS AT RISK and the
owner is told: the chain's third link lost its builder's conversation twice; three sync rounds stand in a
row on the team line; the greenfield proof's driver stops after the spec decision for want of the test
commands; the brownfield bare proof needs more than four hours of sessions; the cutover is blocked until
the staging-path rounds are in. One question waits on the owner: whether Opus may write code while the
local server is down (their rule gives code-writing to Sonnet and stands until they answer). My guard's
stop handling is repaired and a real kill leg passed through it; the other kill legs and the proof legs
were started again at 09:07. The branch `check/1` still stands on the remote: never retried.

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
     stalls.py, pulse.py (the agent now at work in every run and its last commands), watch_marks.sh
     (WATCH_ONLY='/built$' reports only the marks that open a cut), state_since.py and state_index.py (the
     record tools), index_edit.py (EVERY edit of the index's lists: read with ast, written back whole, exit 1 and
     nothing written on a fault) and append_findings.py (numbered findings appended in order);
     join_and_check.sh (ONE join and the whole suite of the joined tree: <key> <sealed id> <top key | TRUNK>
     [<check tree>], CHECK_VF=<letter> for a second suite side by side; never edit it while a run of it is in
     flight) and clean_pytest_dead.py (the temp folders of dead pytest processes); for the longest chain:
     model_wait.py (the wait of a run's agents for each model answer: the measure that rules what starts),
     pause_round.py (marks a paused round and its resume call), ci_parts_at.sh with
     ci_parts_known_reds.txt (the hosted job's parts, each as one process), sweeps/sweep_owner.py and
     sweeps/holders_of.py (the sweeps' owner records; who holds or has changed a file), rehearse_p.sh and
     rehearse_p_tree.sh (the proof driver's legs on the rehearsal tree), cut_proof_checks.sh,
     cut_lint_close.sh, cut_docs_user_2.sh (the cuts off the chain); since the compaction of 07:47:
     model_wait_all.py (THE measure of the model server: the lower quartile over every run and fork),
     rehearse_p_resume.sh (a stopped leg resumed; --until none plays it to the proof's end),
     rehearse_q_tree.sh with rehearse-q/README.txt (the second rehearsal tree), probe_o_install.sh (the
     model of a probe I run), save_tier.py (<name>/tier <name> "<launched with>"), the generators a fork
     leaves for a round (hub_state_r2.py, hand_commits_1_r2.py, team_handoff_r2.py, flags_approve_r2.py,
     fix_spike_finding_path.py, co_spec_riders.py: each refuses until its base stands), own-tools/ (my own
     tools repaired on copies, put in place by one cp and one mv), cutover-rehearsal/ (the checklist,
     the owed list, promote_and_run.sh), <unit>-join/ (meeting sentences and riders for a report-taker);
     for the longest chain:
     early_signal.py, watch_early.sh, early_mark.sh and the cut
     scripts cut_<unit>.sh (cut_hub_run.sh --early <mark> is the model), with cut_lib.sh, cut_reds.py and
     cut_known_reds.json; cut_hub_deliver.sh and cut_team_delivery_a.sh (the third and fourth links, rehearsed;
     an early cut passes the launch tool's built-mark check: EARLY_NOT_BUILT, W6_NOT_BUILT; a cut that stopped
     after `unit.sh new` is finished with HR_FINISH, HD_FINISH or TDA_FINISH); cut_team_delivery.sh,
     cut_hand_commits.sh, cut_proof_team_3.sh and cut_docs_user_3.sh (links five, six, eight and nine, each
     with its pre-flight folder and my rulings in the index); U/.orch/open-survey/ (the survey of every open
     entry of 2026-12-04, its riders and what each late round and sweep took);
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
sandbox, in the background, and its result is read by a fork; a session that runs a whole workflow gets at
least 120 minutes and 12 dollars; a run that waits half an hour on one model answer is stopped and started
again by its run id; no report-taker runs a whole suite unless its task names one, and I run one on the
stack's top after a batch of joins when the load allows; A LEVEL ENTERS THE STACK ONLY AFTER THE WHOLE SUITE OF
ITS JOINED TREE SHOWS NO NEW RED (join_and_check.sh makes the join, checks the tree out and runs the suite;
U/land-check-2 serves, and U/land-check too with CHECK_VF=j while no real run uses it), and a landing only on a
suite without one failure; a round whose sync stops is repaired by a round IN the stopped replay, then
`unit.sh continue`; after every landing the landed worktrees are dropped and the disk is read; a second pass
that works on minors alone may be stopped at a confirmed first pass; before a stalled run is restarted, look
whether the same step waited as long before; a report-taker's trial join runs the tests of other
units that name the unit's modules, checks that every confirmer's entry reached a fixer, and for a hosted
repair runs the new tests under Python 3.11 and 3.15; a join repair goes through a light round, never a
script's amend; a check branch is the stack's top with the root
workflow generated on it, pushed as check/<n>, read leg by leg and deleted; a time written into the record is read from
`date` or from a file's time, and a commit id is copied from git; findings are numbered by you alone. Since 2026-12-04:
the model server is the limit of parallel work: the chain's builder, the blockers of the real runs and the
proofs' units are never paused, everything else runs in the places they leave (the last owed row of the
index); a sweep's level changes no product file and joins without a suite of its own; a clean one-pass round
may be taken from its journal without a fork; one whole suite at a time in a check tree that no parts run
uses; a loop is written for `sh -c`, never for the interactive shell; a tool is tried on a copy, never on
live launch files; a watcher must be able to end. Since 07:47 on 2026-12-04: a spec-only or record-only
level joins by join_one.sh on the lint tier its fork measured on that very top; a parts run's temp root
is removed in the same command line; a real run's evidence is read by a fork before it is called the
tree's (the kill legs failed by my guard); before a folder is removed, what uses it is read by working
directory and temp root, never by a search that finds its own command line; an owner tool is never given
--help; a fork's path report that is not added is moved out of U/.orch's top folder, where the holders
tool reads every *-paths*.txt.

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
