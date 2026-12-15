export const meta = {
  name: 'vsdd-1-0-widen-fix-open',
  description: 'Widening: fix a list of findings in a unit worktree (Sonnet) and confirm each fix (Opus), once more if anything is still open; serves fix rounds, red stack levels, stopped replays, landed-code defects, wave-close failures and seams',
  whenToUse: 'Launched by the orchestrating session when findings stay open or arise outside a build. Pass args {name, about, key, worktree, base, findings, plan?, landed_since?, notes?, stopped_sync?, since?, checks_pytest?, checks_pytest_from?, checks_pytest_after_fix_1?, confirm_checks_pytest?}. checks_pytest names the pytest targets a round on a replayed tree is measured on (run in one process, the cross tests among them) in place of the whole suite, for every step from checks_pytest_from on (fix, confirm, fix-2 or confirm-2; default fix): a run stopped at a later step and resumed with a later checks_pytest_from replays every earlier step from the cache, since those prompts are unchanged. checks_pytest_after_fix_1 names a set for every step after the first fixer, and confirm_checks_pytest one for the confirmers alone. The orchestrating session runs the full check of the commit that lands, so a whole-suite run inside such a round repeats it. since names the mark an unsealed worktree stood at when the round began (the confirmer reads the diff from it; default HEAD, for a sealed worktree). name is the record name for the outcome files, in the form KEY, KEY-r<number> or widen-KEY-r<number> (a numbered round, such as widen-cycles-r3); plan, when given, names the plan file whose 1.4 rows and section 3 promises the checklist cites (default: the one file matching rewrite/plans/widen/wave-*/KEY.md, when this run is in a unit worktree); stopped_sync.onto names the replay the fixer resumes.',
  phases: [
    { title: 'Fix', detail: 'every finding fixed with a test that fails without the fix', model: 'sonnet' },
    { title: 'Confirm', detail: 'each fix confirmed against the code and its tests', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const U = '/Users/jmagady/dev2/vsdd-factory-units'
const A = args || {}
for (const name of ['name', 'about', 'key', 'worktree', 'base']) {
  if (!A[name]) throw new Error(`args.${name} is required`)
}
if (!Array.isArray(A.findings) || !A.findings.length) throw new Error('args.findings must be a non-empty array')
const NAME = A.name
const KEY = A.key
// Who writes the code: the local server's model unless the orchestrating session launches the round with
// writer_model "opus" (served by Anthropic): the owner's word of 2026-12-05 for a full local server. The
// confirmer stays another agent with a fresh context.
const WRITER = A.writer_model || 'sonnet'
if (WRITER !== 'sonnet' && WRITER !== 'opus') throw new Error('args.writer_model must be "sonnet" or "opus"')
const WT = A.worktree
const BASE = A.base
const ABOUT = A.about
const NOTES = A.notes || ''
if (WT !== `${U}/${KEY}`) throw new Error(`args.worktree must be ${U}/${KEY}, the worktree of unit ${KEY}`)
// One unit's key can be the hyphen-prefix of another's (lint and lint-close), so a free suffix after
// the key could name another unit's record files. The name is the key itself, or the key with a
// numbered round: KEY-r3 or widen-KEY-r3.
const NAME_FORM = new RegExp(`^(widen-)?${KEY.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(-r[0-9]+)?$`)
if (!NAME_FORM.test(NAME)) {
  throw new Error(`args.name must be ${KEY}, ${KEY}-r<number> or widen-${KEY}-r<number> (a numbered round), so that no record file of another run or another unit is overwritten`)
}
const STEM = [NAME, `${NAME}-2`, `${NAME}-confirm`, `${NAME}-confirm-2`]
const BUILD_STEM = [`widen-${KEY}`, `widen-${KEY}-fix`, `widen-${KEY}-fix-2`, `widen-${KEY}-confirm`, `widen-${KEY}-confirm-2`, `widen-${KEY}-review`].find((s) => STEM.includes(s))
if (BUILD_STEM) {
  throw new Error(`args.name ${NAME} would write the build run's record files (its stems collide at ${BUILD_STEM}); take a name whose files do not collide with widen-${KEY}, widen-${KEY}-fix, widen-${KEY}-fix-2, widen-${KEY}-confirm, widen-${KEY}-confirm-2 or widen-${KEY}-review`)
}
if (A.since && !/^(refs\/widen\/[a-z0-9-]+\/[A-Za-z0-9-]+|[0-9a-f]{7,40})$/.test(A.since)) throw new Error('args.since must be a mark (refs/widen/<key>/<label>) or a commit id')
if (A.stopped_sync && !A.stopped_sync.onto) throw new Error('args.stopped_sync.onto is required when args.stopped_sync is given: it names the replay the fixer resumes')
// A list-of-units argument renders by type: a string as it is, an array one line a unit, an object
// (units and what each landed) as JSON. Anything else is a mistake worth stopping for.
// An empty value renders as '', so that no sentence says a landing happened when none did.
const RENDER_UNITS = (name, v) => {
  if (typeof v === 'string') return v
  if (Array.isArray(v)) return v.map((x) => (typeof x === 'string' ? x : JSON.stringify(x))).join('; ')
  if (v && typeof v === 'object') return Object.keys(v).length ? JSON.stringify(v) : ''
  throw new Error(`args.${name} must be a string, an array or an object, not ${v === null ? 'null' : typeof v}`)
}
const LIST_LANDED = A.landed_since === undefined || A.landed_since === null ? '' : RENDER_UNITS('landed_since', A.landed_since)
const SYNC = A.stopped_sync ? A.stopped_sync.onto : ''
// The plan that the checklist's rows of 1.4 and the section 3 promises cite. A unit worktree has one;
// a fix-<name>, seam-<n> or close-out worktree has none.
const PLAN_NOTE = A.plan
  ? `The plan of this work is ${A.plan}: the rows of 1.4 and the section 3 promises the checklist cites are that file's.`
  : `No plan is named for this run; if this work is a unit's, its plan is the one file matching rewrite/plans/widen/wave-*/${KEY}.md. When no such file exists — a fix-<name>, seam-<n> or close-out worktree — there are no rows of 1.4 and no section 3 of a plan: the confirmer reruns each finding's own reproduction instead.`

const CHECKS = `Run each of these as one Bash call:
- cd ${WT}/next && uv run --no-sync python tools/build.py --check
- cd ${WT}/next && uv run --no-sync python tools/check.py static
- cd ${WT}/next && uv run --no-sync python -m pytest -q --ignore-glob='tests/cross/*' --deselect tests/hooks/test_latency.py
- cd ${WT}/next && node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs
- cd ${WT} && python3 -B rewrite/tools/spec_lint.py

You never install anything (no uv sync, no uv add, no pip) and you never run uv without --no-sync; report a missing module instead. Import the plugin's code only with python -B. Run the sixth command, cd ${WT}/next && uv run --no-sync python tools/build.py, only after you have changed one of its sources and before your final checks, so that its generated output is on disk with your work. Do not run rewrite/tools/findings.py, gen_packages.py or sections.py --write-index. Your pytest line leaves out tests/cross/ and the latency test; a cross test named in the findings is read by the reviewer and first run when the unit is stacked on the other.

A command that runs longer than one Bash call may (the pytest line takes 25 to 40 minutes on this machine): start it in the background with its output in a file, then wait for it inside your turn, with one foreground Bash call after another of the form until [ -s <file> ] || ! ps -p <pid> >/dev/null 2>&1; do sleep 10; done; tail -n 8 <file> — each with a timeout of 600000 — until it has ended. Your turn's end is your report: the run stops there and every command you started dies with it. So never end a turn, and never answer with text alone, while a command you started is still running or a step of this task is still to do; a notification or a monitor does not bring you back. You report once, with the StructuredOutput call, after the last check and the mark.`

// The pytest line of the checks is the whole suite by default. A round on a replayed tree names the set
// it is measured on instead (args.checks_pytest, from the step args.checks_pytest_from on; or
// args.checks_pytest_after_fix_1 for every step after the first fixer, args.confirm_checks_pytest for the
// confirmers alone): the orchestrating session runs the full check of the commit that lands, and a
// whole-suite run inside the round repeats it at two to three hours under this machine's load. With
// neither argument the text is CHECKS itself, byte for byte, so that a resumed run replays its fixer.
const SET_FORM = /^[A-Za-z0-9_.\/*:\[\]=, -]+$/
for (const name of ['checks_pytest', 'checks_pytest_after_fix_1', 'confirm_checks_pytest']) {
  if (A[name] !== undefined && (typeof A[name] !== 'string' || !SET_FORM.test(A[name]))) {
    throw new Error(`args.${name} must be a string of pytest targets and options (letters, digits and _ . / * : [ ] = , - and blanks)`)
  }
}
const WHOLE_LINE = `- cd ${WT}/next && uv run --no-sync python -m pytest -q --ignore-glob='tests/cross/*' --deselect tests/hooks/test_latency.py`
const WHOLE_NOTE = 'Your pytest line leaves out tests/cross/ and the latency test; a cross test named in the findings is read by the reviewer and first run when the unit is stacked on the other.'
const SET_NOTE = `Your pytest line is the set this round is measured on, run in one process, with the cross tests in it. Do not run the whole suite in this round, whatever another sentence of this task or of the checklist says: the orchestrating session runs the full check of the commit that lands, and a whole-suite run takes two to three hours at this machine's load. A test of the set that fails there and passes when you run it once more by itself failed under the load: name it and go on. EVERY pytest line you start, the set's and any narrower one, goes THROUGH THE TEST QUEUE and never beside it: from ${WT}/next: python3 -B /Users/jmagady/dev2/vsdd-factory/rewrite/tools/test_slot.py -- ${WT}/next/.venv/bin/python -B -m pytest <options and targets> (the machine runs many rounds at once; a line beside the queue takes the slots of another round's line). You end no process by a number you typed and none by pkill or killall: a line of yours that must stop is stopped through the handle you started it with.`
if (!CHECKS.includes(WHOLE_LINE) || !CHECKS.includes(WHOLE_NOTE)) throw new Error('CHECKS no longer holds the pytest line or its note: bring CHECKS_OF level with it')
const CHECKS_OF = (set) => (set
  ? CHECKS.replace(WHOLE_LINE, `- cd ${WT}/next && uv run --no-sync python -B -m pytest -q -p no:cacheprovider ${set}`).replace(WHOLE_NOTE, SET_NOTE)
  : CHECKS)
const SET_STEPS = ['fix', 'confirm', 'fix-2', 'confirm-2']
const SET_FROM = A.checks_pytest_from || 'fix'
if (!SET_STEPS.includes(SET_FROM)) throw new Error(`args.checks_pytest_from must be one of ${SET_STEPS.join(', ')}`)
if (A.checks_pytest_from && !A.checks_pytest) throw new Error('args.checks_pytest_from needs args.checks_pytest, the set it starts')
const SET_FOR = (step) => {
  if (step.startsWith('confirm') && A.confirm_checks_pytest) return A.confirm_checks_pytest
  if (step !== 'fix' && A.checks_pytest_after_fix_1) return A.checks_pytest_after_fix_1
  if (A.checks_pytest && SET_STEPS.indexOf(step) >= SET_STEPS.indexOf(SET_FROM)) return A.checks_pytest
  return ''
}
const CHECKS_AT = (step) => CHECKS_OF(SET_FOR(step))

const WHERE = `You work in one directory: ${WT}. It is a git worktree of the vsdd-factory repository on its own branch, widen/${KEY}, cut from commit ${BASE}, and it holds the whole repository. Nobody else writes in it. Every path in this task, the spec and CLAUDE.md means that path under ${WT}. ${ROOT} is another checkout with other people's unfinished work: never search, write or run anything there, and read there only the two things the notes of this task name by their full path, when they name them: the launch file of this task under ${ROOT}/rewrite/plans/widen/launch/ (it holds your notes and the findings' texts, which your worktree does not hold) and the paths file under ${ROOT}/rewrite/plans/widen/. Reading those two is part of the task for a builder, a reviewer, a fixer and a confirmer alike: a step that has not read the launch file its notes point at has not read its notes. Your shell starts in ${ROOT} on every call, so every command begins cd ${WT}/next && or cd ${WT} &&, and every Read, Write, Edit, Grep and Glob call names a path that starts with ${WT}/. Report paths relative to ${WT}. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

Where things are:
- The design is rewrite/spec/, one small file per thing. rewrite/spec/README.md gives the layout and the link form [[kind:id]]. Each build package has a brief, rewrite/spec/packages/<ID>.md. The spec was converted from six larger documents kept in rewrite/history/design-v1/, which settle any doubt about what a spec file should say.
- Working code is under next/; the plugin is next/plugins/vsdd-factory/.
- Known problems are in a ledger under rewrite/findings/: raw findings in sources/, outcomes in outcomes/, and ledger.json built from them by the orchestrating session. Look a finding up there by its id to read its history.
- The plans for the widening are in rewrite/plans/widen/: the order of all its units in rewrite/plans/widen/ORDER.md, and the lines that begin with ${KEY} in rewrite/plans/widen/wave-*/paths.txt, which say which files ${KEY} may change. When no paths.txt names ${KEY} — a fix-<name> or close-out worktree — only the files the findings name, and their tests, may change. In both cases the may-change set also takes in the files and generated regions tools/build.py rewrites when you run it (the wholly generated files are the * lines of paths.txt; generated regions sit in workflow-lib/prelude.js and in the workflow, toy and agent files), the spec file that owns a fact your fix changes, and the record files named below. ${PLAN_NOTE}

Git: you may read git (git -C ${WT} --no-optional-locks status, diff, log, show). You never run a git command that writes: no add, commit, stash, checkout, restore, reset, clean, merge, rebase, branch, worktree or push. Your work is uncommitted until the orchestrating session commits it, so nothing you delete can be brought back. The one exception is the mark command. A scratch copy is a clone you make under a directory of your own (mktemp -d), and every git command that writes, fetch and pull among them, runs there and never with ${WT} as its directory: before one, print where it runs (git -C <that directory> rev-parse --show-toplevel) and see that it is not ${WT} (ORCH-334: on 2026-12-04 a fixer ran git fetch and git checkout --detach in the unit's worktree in place of its scratch clone, and the unit was sealed on a detached head). Write such a command as git -C <the scratch clone's full path> ..., never after a cd: your shell starts in ${ROOT} on every call, a cd that fails leaves it there, and whatever follows a semicolon or stands on a later line then runs in ${ROOT}; never hide a cd's failure (no 2>/dev/null on a cd), and see that the path printed is the clone you made, neither ${WT} nor ${ROOT} (on 2026-12-04 a fixer's call cd <a scratch folder> 2>/dev/null && ...; git switch -c feature/other2 met a folder that was not there: the main checkout was switched to a new branch and the orchestrating session's commits landed on it for 53 minutes). You never write git's global or system configuration: no git config --global or --system that sets, adds, replaces or unsets a key, and no edit of ~/.gitconfig or of ~/.config/git; they are the person's own files outside this worktree, and a read of them (--get, --list) changes nothing and is allowed. A probe of how git behaves under some configuration gets a configuration of its own: in the same Bash call and BEFORE its first git command, export GIT_CONFIG_GLOBAL=<a file under your own mktemp -d> GIT_CONFIG_NOSYSTEM=1 (or export HOME=<a directory under it>); a variable set in front of one later command does not cover the commands before it (on 2026-12-06 a fixer's probe ran git config --global blame.ignoreRevsFile <a missing file> and set GIT_CONFIG_GLOBAL only for the command after it: the person's real configuration was written and every plain git blame on the machine failed for two hours).

Fixed constraints: macOS and Linux only. Shell is POSIX sh and must run under sh, bash and dash. Python is standard library only at run time, floor 3.11, started through uv. Nothing is compiled. Product code goes under next/. Do not edit anything under plugins/, crates/, rewrite/history/, rewrite/tools/ or rewrite/plans/.${LIST_LANDED ? ` Units have landed on the trunk since this worktree was cut: ${LIST_LANDED}. They are not in your worktree.` : ''}`

const SYNC_TEXT = `A replay of this unit onto ${SYNC} stopped on conflicts. git -C ${WT} diff --name-only --diff-filter=U lists the files that hold markers. The generated regions of workflow-lib/prelude.js, of the workflow and toy files and of the agent files are empty and staged, so tools/build.py --check, tools/check.py and the node tests fail until tools/build.py has run, and it cannot run while a file it reads holds markers. So: first resolve the hand-written conflicts, keeping the behaviour of both units (each finding names both plans); then run tools/build.py; then the checks. Never run a git command that continues or ends the rebase.`

const FINDING = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
    file: { type: 'string' },
    problem: { type: 'string' },
    proposed_fix: { type: 'string' },
    packages: { type: 'array', items: { type: 'string' } },
  },
  required: ['id', 'severity', 'file', 'problem', 'proposed_fix', 'packages'],
}

const FIX_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    mark: { type: 'string' },
    resolutions: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          outcome: { type: 'string', enum: ['fixed', 'rejected', 'not-fixed'] },
          what_was_done: { type: 'string' },
          test: { type: 'string' },
        },
        required: ['id', 'outcome', 'what_was_done', 'test'],
      },
    },
    tests_passed: { type: 'number' },
    tests_failed: { type: 'number' },
    checks: { type: 'string' },
  },
  required: ['summary', 'mark', 'resolutions', 'tests_passed', 'tests_failed', 'checks'],
}

const CONFIRM_SCHEMA = {
  type: 'object',
  properties: {
    checks_rerun: { type: 'string' },
    checked: { type: 'number' },
    confirmed: { type: 'number' },
    still_open: { type: 'array', items: FINDING },
  },
  required: ['checks_rerun', 'checked', 'confirmed', 'still_open'],
}

// args.first_fix: a first fixer whose work stands in the worktree and whose return was lost (it finished, took its
// mark and wrote its outcome file, and its last message did not fit FIX_SCHEMA, so the run failed at that step).
// The orchestrating session recovers what the fixer meant to return and hands it here; round 1 then starts at its
// confirmation and no first fixer is started. The call order of a run without the argument is unchanged.
const FIRST_FIX = A.first_fix || null
if (FIRST_FIX) {
  for (const k of FIX_SCHEMA.required) {
    if (FIRST_FIX[k] === undefined || FIRST_FIX[k] === null) throw new Error(`args.first_fix.${k} is required: it is a fixer's whole return`)
  }
  if (!Array.isArray(FIRST_FIX.resolutions) || !FIRST_FIX.resolutions.length) throw new Error('args.first_fix.resolutions must be a non-empty array')
  if (!/^[0-9a-f]{40}$/.test(FIRST_FIX.mark)) throw new Error('args.first_fix.mark must be the full commit id of the mark the fixer took')
}

// args.max_passes (1 or 2; default 2): a light round is one fix and one confirmation, for a test-only or a
// single-finding repair; what its confirmation leaves comes back as still_open and the orchestrating session
// decides. Without the argument the loop is what it was.
if (A.max_passes !== undefined && A.max_passes !== 1 && A.max_passes !== 2) throw new Error('args.max_passes must be 1 or 2')
const MAX_PASSES = A.max_passes === 1 ? 1 : 2
const marks = {}
const record_files = { outcomes: [], sources: [] }
const rounds = []
let open = A.findings

for (let round = 1; round <= MAX_PASSES && open.length; round++) {
  const suffix = round === 1 ? '' : `-${round}`
  phase('Fix')
  const fixed = round === 1 && FIRST_FIX ? FIRST_FIX : await agent(
    `You are fixing problems in code already written for vsdd-factory 1.0. ${WHERE}

THE WORK: ${ABOUT}
${NOTES ? `\n${NOTES}\n` : ''}
${SYNC ? `${SYNC_TEXT}\n` : ''}
${round === 1 ? 'These findings are open, and they are yours to fix. Read each finding whole, every numbered part of it,' : 'These findings were given to you or another fixer in the last round, and an independent check found them still open. Read exactly what the check says is still wrong, every numbered part of it,'} and fix every one of them properly, the minor ones included:
${JSON.stringify(open)}

For each: read its history — a ledger id's in rewrite/findings/ledger.json; the history of a WB- or WR- finding of this worktree's unit in its own record files under WT, rewrite/findings/sources/extra-*.json and rewrite/findings/outcomes/*.json — then make the fix; add or correct the test that would have caught it, so that the test fails without the fix; re-run that test. A test that fails in a full run and passes when you run it once more by itself failed under the machine's load: report it in your summary as a finding for the package that owns the test and go on. ${round === 1 ? 'Fix the whole of what the finding describes, each numbered part of it, not only the example it gives.' : 'Fix the whole of what the finding describes, each numbered part of it: a fix that covers the example and not the rule is why these are still open.'} Change only the files the findings concern, their tests, and files the lines that begin with ${KEY} in rewrite/plans/widen/wave-*/paths.txt give ${KEY} (when no paths.txt names ${KEY}, only the files the findings name and their tests may change) — in both cases plus the files and generated regions tools/build.py rewrites when you run it (the wholly generated files are the * lines of paths.txt; generated regions sit in workflow-lib/prelude.js and in the workflow, toy and agent files: never hand-revert generated text), the spec file that owns a fact your fix changes, and the record files named below; for a file another unit owns, mark the finding not-fixed and say what its owner must do. That holds for a finding in the list above too: when the file a finding names is not on ${KEY}'s lines of paths.txt and is not a test of a file that is (another unit's code, another unit's test, a fixture or a spec file of another package), the finding belongs to that file's owner even though it was handed to you: change nothing in that file, give the finding the outcome not-fixed and name the owner. The owner may be fixing it at this moment in its own worktree, in another way than you would, and a second fix made here is taken out again by the orchestrating session. If you are sure a finding is wrong, change nothing for it, mark it rejected and say why in a way a reviewer can check. Where the design must follow what you built, make the spec file that owns the fact say it, and run cd ${WT} && python3 -B rewrite/tools/spec_lint.py.

Write rewrite/findings/outcomes/${NAME}${suffix}.json with the Write tool: a JSON array with one object per finding above, {"id": "...", "outcome": "fixed" | "rejected" | "not-fixed", "what_was_done": "...", "where": "file and test"}. When it is written, check that it parses as an array: cd ${WT} && python3 -B -c 'import json,sys; assert all(isinstance(json.load(open(p)), list) for p in sys.argv[1:])' rewrite/findings/outcomes/${NAME}${suffix}.json. When all are done, run every check and report what they print. ${CHECKS_AT(`fix${suffix}`)}

When your work is on disk and your checks have run, record the mark: cd ${WT} && sh rewrite/tools/unit.sh mark ${KEY} ${NAME}-${round}. Return the commit it prints as mark. If it fails, return an empty mark and say why in the summary; try no other git command. Return the structured result with one resolution per finding.`,
    { label: `fix${suffix}`, phase: 'Fix', model: WRITER, effort: 'xhigh', schema: FIX_SCHEMA },
  )
  if (!fixed) {
    log(`The fixer (round ${round}) did not return. ${open.length} findings stay open.`)
    rounds.push({ round, fix: null, confirm: null })
    break
  }
  if (fixed.mark) marks[`${NAME}-${round}`] = fixed.mark
  record_files.outcomes.push(`${NAME}${suffix}.json`)
  // What this round's fixer changed. Round 1 starts from where this run began: the orchestrating session
  // sealed the worktree before the launch, so that is HEAD, or the conflict mark of a stopped replay.
  // Round 2 starts from round 1's mark; without it, from the mark's own parent, or, with no mark from
  // this fixer either, from where the run began. The prompt says plainly what each diff holds.
  // A round launched in an unsealed worktree (a unit's third round, started before its seal) names the
  // mark its work stands on as args.since, so that the confirmer's diff is this round's change alone.
  const RUN_BASE = SYNC ? `refs/widen/${KEY}/conflict` : (A.since || 'HEAD')
  const truePrev = round === 1 ? RUN_BASE : marks[`${NAME}-${round - 1}`]
  const READ_ALL = 'Read all of it, not only the lines the findings name.'
  const confirmDiff = fixed.mark
    ? truePrev
      ? `What this round's fixer changed is exactly git -C ${WT} diff ${truePrev} ${fixed.mark}. ${READ_ALL}`
      : `The last round's mark was not returned to this run, so the diff is taken from the mark's own parent: git -C ${WT} diff ${fixed.mark}^ ${fixed.mark}. If the round-1 fixer took no mark at all, this diff also holds its change. ${READ_ALL}`
    : truePrev
      ? `The fixer's mark is missing. What it changed is the working files against ${truePrev}: git -C ${WT} diff ${truePrev}, with git -C ${WT} status --short for files it added. ${READ_ALL}`
      : `The fixer's mark is missing, and so is the last round's. See what changed with git -C ${WT} status --short and git -C ${WT} diff ${RUN_BASE}: the working files against where this run began, which holds the round-1 fixer's change too. ${READ_ALL}`
  phase('Confirm')
  const confirm = await agent(
    `You are confirming fixes in code already written for vsdd-factory 1.0. ${WHERE}

THE WORK: ${ABOUT}
${NOTES ? `\n${NOTES}\n` : ''}
Read ${WT}/rewrite/plans/widen/REVIEW-CHECKLIST.md and follow the confirmer's steps in it: every check with the ruff line of reviewer step 3, the break of step 2, the look beside the fix of step 3, the rows of 1.4 of the plan again (which file the plan is, and what to do when there is none, is said under "Where things are" above), and search no further (step 5). The stop rule in one sentence: after the fix rounds only a blocker or a major on the path of ordinary use stays open for another round, and everything else still open is assigned to the package that must settle it as left-for-builder with a concrete resolution, so nothing is dropped and nothing stays open without an owner.

${round === 1 ? 'These findings were given to the fixer:' : 'An earlier check found these problems still open:'}
${JSON.stringify(open)}

A fixer says it dealt with them like this:
${JSON.stringify(fixed.resolutions)}

${confirmDiff}

You did not make these fixes and should not trust the account. Run the checks yourself and report what they print. ${CHECKS_AT(`confirm${suffix}`)} Then, for every finding and every numbered part of it: open the code and confirm the problem is gone; confirm there is a test that fails without the fix (break the code only in a scratch tree of the unit's last mark outside the repository, never in the worktree and never in a copy of it: S=$(mktemp -d /tmp/${KEY}-confirm.XXXXXX) && mkdir $S/${KEY} && git -C ${WT} archive refs/widen/${KEY}/last | tar -x -C $S/${KEY} — or, only where git itself is needed in the scratch tree, git clone -q --no-hardlinks --no-checkout ${WT} $S/${KEY} && git -C $S/${KEY} fetch -q ${WT} refs/widen/${KEY}/last && git -C $S/${KEY} checkout -q --detach FETCH_HEAD; never with --local — change the scratch tree, and from $S/${KEY}/next run the named test THROUGH THE TEST QUEUE of the main checkout, as the launch notes give it, with TMPDIR set to an empty folder under $S: python3 -B /Users/jmagady/dev2/vsdd-factory/rewrite/tools/test_slot.py -- ${WT}/next/.venv/bin/python -B -m pytest -q -p no:cacheprovider <file>; no pytest line, of one test or of the round's whole line, is started beside the queue, and no process is ended by a typed process number); and confirm the fix did not break anything next to it. For a finding marked rejected, judge the reason: if it holds, count the finding as confirmed.

List under still_open every finding that is not properly fixed, keeping its id, with what is still wrong and what to do. A problem you meet in a file that is not this unit's and that this unit's change did not cause (another unit's red test, a fixture, a level of the stack below this one) is not listed under still_open, because the next fixer of this unit would take it for its own: describe it in checks_rerun, and write it to the sources file below with the package that owns it. If a fix introduced a new problem, or you find a problem in this unit's own files that no finding above names, ADD IT TO still_open with a new id (${NAME}-C${round}-1, ...): the next fixer is given still_open and nothing else, so a problem you write only into a file reaches no fixer (twice on 2026-12-03 a confirmer's new entries stood in its sources file alone and the next pass never saw them). Write rewrite/findings/outcomes/${NAME}-confirm${suffix}.json with the Write tool: a JSON array with one object per finding in still_open that kept its id, {"id": "...", "outcome": "not-fixed", "what_was_done": "what the check found still wrong", "where": "the file"}; write an empty array if all are fixed. If you added new problems, also write them to rewrite/findings/sources/extra-${NAME}-confirm${suffix}.json as a JSON array of {"id": "...", "origin": "${NAME}, confirmation", "severity": "blocker" | "major" | "minor", "where": "the file", "problem": "...", "proposed_resolution": "...", "packages": ["<package id that must settle it>"], "on_slice_path": true or false}. When they are written, check that they parse as arrays: cd ${WT} && python3 -B -c 'import json,sys; assert all(isinstance(json.load(open(p)), list) for p in sys.argv[1:])' <the files you wrote>. Those are the only files you may create or change. Return the structured result.`,
    { label: `confirm${suffix}`, phase: 'Confirm', model: 'opus', effort: 'xhigh', schema: CONFIRM_SCHEMA },
  )
  if (confirm) {
    record_files.outcomes.push(`${NAME}-confirm${suffix}.json`)
    const knownIds = new Set(open.map((f) => f.id))
    if (confirm.still_open.some((f) => !knownIds.has(f.id))) {
      record_files.sources.push(`rewrite/findings/sources/extra-${NAME}-confirm${suffix}.json`)
    }
  }
  rounds.push({
    round,
    fix: { summary: fixed.summary, mark: fixed.mark, tests_passed: fixed.tests_passed, tests_failed: fixed.tests_failed, checks: fixed.checks, not_fixed: fixed.resolutions.filter((r) => r.outcome !== 'fixed') },
    confirm: confirm ? { checks_rerun: confirm.checks_rerun, checked: confirm.checked, confirmed: confirm.confirmed, still_open: confirm.still_open.length } : null,
  })
  if (!confirm) {
    log(`The confirmation (round ${round}) did not return. The fixes are unconfirmed.`)
    break
  }
  log(`${NAME}, round ${round}: ${confirm.confirmed} of ${confirm.checked} fixes confirmed, ${confirm.still_open.length} still open.`)
  open = confirm.still_open
  // A confirmer's stop comes back to the orchestrating session and no further fixer is started over it
  // (ORCH-2295's class: eight runs of 2026-12-09 and 2026-12-10 saw a second fixer build over a first
  // confirmer's stop though the notes forbade it). The control flow holds it here, not a sentence of a brief:
  // a stop is read from the confirmer's own first words (it says STOP in capitals; NO STOP and Not a stop are not one).
  const saysStop = (s) => /\bSTOPS?\b/.test(String(s || '').slice(0, 600).replace(/\b(no|not a|not)\s+stops?\b/gi, ''))
  if (saysStop(confirm.checks_rerun) || open.some((f) => saysStop(f.problem))) {
    log(`${NAME}, round ${round}: the confirmer returned a stop. No further fix round is started; it goes back to the orchestrating session.`)
    break
  }
}

return { name: NAME, worktree: WT, base: BASE, given: A.findings.length, rounds, still_open: open, marks, record_files }
