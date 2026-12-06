export const meta = {
  name: 'vsdd-1-0-widen-build-unit',
  description: 'Widening: build one unit in its own worktree from its plan (Sonnet), review it (Opus), fix every finding (Sonnet) and confirm each fix (Opus), recording every finding and marking the worktree as it goes',
  whenToUse: 'Launched by the orchestrating session after rewrite/tools/unit.sh new has cut the unit worktree. One run per unit. Pass args {key, title, packages, worktree, base, plan, order?, in_flight?, landed_since?, base_checks?, outside?, notes?, start_at?, findings? (with start_at "fix"), checks_pytest?, checks_pytest_from?}. checks_pytest names the pytest targets the unit is measured on (its own test files, the tests around them, the lint suite), run in one process in place of the whole suite by every step from checks_pytest_from on (build, review, fix, confirm, fix-2 or confirm-2; default review): the builder runs the whole suite once and the full check of the commit that lands is the next whole-suite run. A run stopped at a later step and resumed with a later checks_pytest_from replays every earlier step from the cache. base is the commit id that unit.sh new recorded in refs/widen/<key>/onto, never a branch name: a branch moves when the stack is replayed.',
  phases: [
    { title: 'Build', detail: 'one builder writes the unit from its plan in its worktree', model: 'sonnet' },
    { title: 'Review', detail: 'checks re-run, outcomes checked, findings written in the worktree', model: 'opus' },
    { title: 'Fix', detail: 'every review finding fixed and re-tested, up to two rounds', model: 'sonnet' },
    { title: 'Confirm', detail: 'each fix confirmed against the code and its tests', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const U = '/Users/jmagady/dev2/vsdd-factory-units'
const A = args || {}
for (const name of ['key', 'title', 'packages', 'worktree', 'base', 'plan']) {
  if (!A[name]) throw new Error(`args.${name} is required`)
}
if (A.worktree !== `${U}/${A.key}`) throw new Error(`args.worktree must be ${U}/${A.key}, the worktree of unit ${A.key}`)
// Who writes the code: the local server's model unless the orchestrating session launches the build with
// writer_model "opus" (served by Anthropic): the owner's word of 2026-12-05 for a full local server. The
// reviewer and the confirmers stay other agents with a fresh context.
const WRITER = A.writer_model || 'sonnet'
if (WRITER !== 'sonnet' && WRITER !== 'opus') throw new Error('args.writer_model must be "sonnet" or "opus"')
const START_AT = A.start_at || 'build'
if (START_AT !== 'build' && START_AT !== 'review' && START_AT !== 'fix') throw new Error('args.start_at must be "build", "review" or "fix"')
if (START_AT === 'fix' && (!Array.isArray(A.findings) || !A.findings.length)) throw new Error('args.findings must be a non-empty array when args.start_at is "fix"')

const KEY = A.key
const WT = A.worktree
const BASE = A.base
const TITLE = A.title
const PACKAGES = A.packages
const UNIT = `widen-${KEY}`
const PLAN = A.plan
const ORDER = A.order || 'rewrite/plans/widen/ORDER.md'
// The wave's own order and paths files sit beside the unit's plan, in rewrite/plans/widen/wave-<N>/.
const SLASH = PLAN.lastIndexOf('/')
const PLAN_DIR = SLASH > 0 ? PLAN.slice(0, SLASH) : '.'
const WAVE_ORDER = `${PLAN_DIR}/ORDER.md`
const WAVE_PATHS = `${PLAN_DIR}/paths.txt`
const BUILD_ID = `WB-${KEY}`
const REVIEW_ID = `WR-${KEY}`
const NOTES = A.notes || ''
// The reviewer, the fixers and the confirmers get the same notes as the builder: a correction made
// after the plan was written (an answer of the user, a probe's result) must not read as a departure.
const NOTES_FOR_OTHERS = NOTES ? `\n\nWhat the orchestrating session told the builder beyond the plan; where it and the plan differ, it holds:\n${NOTES}` : ''
const ITEM = (v) => (typeof v === 'string' ? v : JSON.stringify(v))
// A list-of-units argument renders by type: a string as it is, an array one line a unit, an object
// (units and what each owns) as JSON. Anything else is a mistake worth stopping for.
// An empty value renders as '': "nothing landed" and "nothing in flight" are then said, or left
// unsaid, by the caller, never as a sentence that a landing happened.
const RENDER_UNITS = (name, v) => {
  if (typeof v === 'string') return v
  if (Array.isArray(v)) return v.map(ITEM).join('; ')
  if (v && typeof v === 'object') return Object.keys(v).length ? JSON.stringify(v) : ''
  throw new Error(`args.${name} must be a string, an array or an object, not ${v === null ? 'null' : typeof v}`)
}
const LIST_LANDED = A.landed_since === undefined || A.landed_since === null ? '' : RENDER_UNITS('landed_since', A.landed_since)
const IN_FLIGHT = (A.in_flight === undefined || A.in_flight === null ? '' : RENDER_UNITS('in_flight', A.in_flight)) || 'none named'
const OUTSIDE = A.outside || "the helper has not been run on this build; list the changed paths yourself and compare them with the unit's lines in paths.txt"
const BASE_CHECKS = A.base_checks ? ` (${ITEM(A.base_checks)})` : ''

const CHECKS = `Run each of these as one Bash call:
- cd ${WT}/next && uv run --no-sync python tools/build.py --check
- cd ${WT}/next && uv run --no-sync python tools/check.py static
- cd ${WT}/next && uv run --no-sync python -m pytest -q --ignore-glob='tests/cross/*' --deselect tests/hooks/test_latency.py
- cd ${WT}/next && node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs
- cd ${WT} && python3 -B rewrite/tools/spec_lint.py

You never install anything (no uv sync, no uv add, no pip) and you never run uv without --no-sync; report a missing module instead. Import the plugin's code only with python -B. Run the sixth command, cd ${WT}/next && uv run --no-sync python tools/build.py, only after you have changed one of its sources and before your final checks, so that its generated output is on disk with your work. Do not run rewrite/tools/findings.py, gen_packages.py or sections.py --write-index. Your pytest line leaves out tests/cross/ and the latency test; a cross test you write is read by the reviewer and first run when your unit is stacked on the other.`

// The pytest line of the checks is the whole suite by default. With args.checks_pytest every step from
// args.checks_pytest_from on (default review) runs that set in one process instead: the builder has run
// the whole suite, the orchestrating session runs the full check of the commit that lands, and a
// whole-suite run in each of the six steps between them costs two to three hours apiece under this
// machine's load. Without the argument the text is CHECKS itself, byte for byte, so that a resumed run
// replays its finished steps.
const SET_FORM = /^[A-Za-z0-9_.\/*:\[\]=, -]+$/
if (A.checks_pytest !== undefined && (typeof A.checks_pytest !== 'string' || !SET_FORM.test(A.checks_pytest))) {
  throw new Error('args.checks_pytest must be a string of pytest targets and options (letters, digits and _ . / * : [ ] = , - and blanks)')
}
const SET_STEPS = ['build', 'review', 'fix', 'confirm', 'fix-2', 'confirm-2']
const SET_FROM = A.checks_pytest_from || 'review'
if (!SET_STEPS.includes(SET_FROM)) throw new Error(`args.checks_pytest_from must be one of ${SET_STEPS.join(', ')}`)
if (A.checks_pytest_from && !A.checks_pytest) throw new Error('args.checks_pytest_from needs args.checks_pytest, the set it starts')
const WHOLE_LINE = `- cd ${WT}/next && uv run --no-sync python -m pytest -q --ignore-glob='tests/cross/*' --deselect tests/hooks/test_latency.py`
const WHOLE_NOTE = 'Your pytest line leaves out tests/cross/ and the latency test; a cross test you write is read by the reviewer and first run when your unit is stacked on the other.'
const SET_NOTE = 'Your pytest line is the set this unit is measured on in this step, run in one process: the unit\'s own test files, the tests around them and the lint suite. Do not run the whole suite in this step, whatever another sentence of this task or of the checklist says: the builder ran it, the orchestrating session runs the full check of the commit that lands, and a whole-suite run takes two to three hours at this machine\'s load. A test of the set that fails there and passes when you run it once more by itself failed under the load: name it and go on. tests/cross/ stays out of the line: a cross test is read by the reviewer and first run when the unit is stacked on the other. A target of the line that names no file in your worktree is dropped from it; say which.'
if (!CHECKS.includes(WHOLE_LINE) || !CHECKS.includes(WHOLE_NOTE)) throw new Error('CHECKS no longer holds the pytest line or its note: bring CHECKS_AT level with it')
// args.review_checks_pytest and args.confirm_checks_pytest: the set the reviewer, and the confirmers, run in place
// of args.checks_pytest (one test line a round: the builder and the fixers run the unit's whole line, the
// reviewer and the confirmers the tests of what they judge, and the orchestrating session the set on the
// chained tree). args.max_passes (1 or 2; default 2) bounds the fix rounds after the review. Without these
// arguments every prompt is what it was.
for (const name of ['review_checks_pytest', 'confirm_checks_pytest']) {
  if (A[name] !== undefined && (typeof A[name] !== 'string' || !SET_FORM.test(A[name]))) {
    throw new Error(`args.${name} must be a string of pytest targets and options (letters, digits and _ . / * : [ ] = , - and blanks)`)
  }
}
if (A.max_passes !== undefined && A.max_passes !== 1 && A.max_passes !== 2) throw new Error('args.max_passes must be 1 or 2')
const MAX_PASSES = A.max_passes === 1 ? 1 : 2
const SET_FOR = (step) => {
  if (step === 'review' && A.review_checks_pytest) return A.review_checks_pytest
  if (step.startsWith('confirm') && A.confirm_checks_pytest) return A.confirm_checks_pytest
  if (A.checks_pytest && SET_STEPS.indexOf(step) >= SET_STEPS.indexOf(SET_FROM)) return A.checks_pytest
  return ''
}
const CHECKS_AT = (step) => (SET_FOR(step)
  ? CHECKS.replace(WHOLE_LINE, `- cd ${WT}/next && uv run --no-sync python -B -m pytest -q -p no:cacheprovider ${SET_FOR(step)}`).replace(WHOLE_NOTE, SET_NOTE)
  : CHECKS)

const WHERE = `You work in one directory: ${WT}. It is a git worktree of the vsdd-factory repository on its own branch, widen/${KEY}, cut from commit ${BASE}, and it holds the whole repository. Nobody else writes in it. Every path in this task, your plan, the spec and CLAUDE.md means that path under ${WT}. ${ROOT} is another checkout with other people's unfinished work: never search, write or run anything there, and read there only the two things the notes of this task name by their full path, when they name them: the launch file of this task under ${ROOT}/rewrite/plans/widen/launch/ (it holds your notes and the findings' texts, which your worktree does not hold) and the paths file under ${ROOT}/rewrite/plans/widen/. Reading those two is part of the task for a builder, a reviewer, a fixer and a confirmer alike: a step that has not read the launch file its notes point at has not read its notes. Your shell starts in ${ROOT} on every call, so every command begins cd ${WT}/next && or cd ${WT} &&, and every Read, Write, Edit, Grep and Glob call names a path that starts with ${WT}/. Report paths relative to ${WT}. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

Where things are:
- The design is rewrite/spec/, one small file per thing. rewrite/spec/README.md gives the layout and the link form [[kind:id]]. rewrite/spec/registry.toml and rewrite/spec/registry.d/ list every thing and the build package that delivers it; each package has a brief, rewrite/spec/packages/<ID>.md. rewrite/spec/conventions.md gives names, paths and tiers; rewrite/spec/platform.md and rewrite/spec/topics/platform-proven.md give the platform behaviour proven by experiment.
- The spec was converted from six larger documents kept in rewrite/history/design-v1/. Each spec file's frontmatter lists the sections it came from. Read the original section when a spec file is silent or contradicts itself.
- Working code is under next/; the plugin is next/plugins/vsdd-factory/.
- Known problems with the design are in a ledger: rewrite/findings/ledger.json, with one list per package in rewrite/findings/by-package/<ID>.md. Status open means nobody has dealt with it; not-fixed means a fix was tried and found incomplete; left-for-builder means the design was settled and the code must follow.
- The plans for the widening are in rewrite/plans/widen/: the order of all its units in ${ORDER}, your wave's order and your unit's paths in ${WAVE_ORDER} and ${WAVE_PATHS}, which say exactly which files your unit owns. The plan's section 1 says what this unit builds; a part ORDER.md gives to another unit is left-for-builder for that unit.

Git: you may read git (git -C ${WT} --no-optional-locks status, diff, log, show). You never run a git command that writes: no add, commit, stash, checkout, restore, reset, clean, merge, rebase, branch, worktree or push. Your work is uncommitted until the orchestrating session commits it, so nothing you delete can be brought back. The one exception is the mark command. A scratch copy is a clone you make under a directory of your own (mktemp -d), and every git command that writes, fetch and pull among them, runs there and never with ${WT} as its directory: before one, print where it runs (git -C <that directory> rev-parse --show-toplevel) and see that it is not ${WT} (ORCH-334: on 2026-12-04 a fixer ran git fetch and git checkout --detach in the unit's worktree in place of its scratch clone, and the unit was sealed on a detached head). Write such a command as git -C <the scratch clone's full path> ..., never after a cd: your shell starts in ${ROOT} on every call, a cd that fails leaves it there, and whatever follows a semicolon or stands on a later line then runs in ${ROOT}; never hide a cd's failure (no 2>/dev/null on a cd), and see that the path printed is the clone you made, neither ${WT} nor ${ROOT} (on 2026-12-04 a fixer's call cd <a scratch folder> 2>/dev/null && ...; git switch -c feature/other2 met a folder that was not there: the main checkout was switched to a new branch and the orchestrating session's commits landed on it for 53 minutes). You never write git's global or system configuration: no git config --global or --system that sets, adds, replaces or unsets a key, and no edit of ~/.gitconfig or of ~/.config/git; they are the person's own files outside this worktree, and a read of them (--get, --list) changes nothing and is allowed. A probe of how git behaves under some configuration gets a configuration of its own: in the same Bash call and BEFORE its first git command, export GIT_CONFIG_GLOBAL=<a file under your own mktemp -d> GIT_CONFIG_NOSYSTEM=1 (or export HOME=<a directory under it>); a variable set in front of one later command does not cover the commands before it (on 2026-12-06 a fixer's probe ran git config --global blame.ignoreRevsFile <a missing file> and set GIT_CONFIG_GLOBAL only for the command after it: the person's real configuration was written and every plain git blame on the machine failed for two hours).

Fixed constraints: macOS and Linux only. Shell is POSIX sh and must run under sh, bash and dash. Python is standard library only at run time, floor 3.11, started through uv. Nothing is compiled. All product code goes under next/. Do not edit anything under plugins/, crates/, rewrite/history/, rewrite/tools/ or rewrite/plans/.`

const SHARED_TREE = `Other units are being built at the same time, each in its own worktree: ${IN_FLIGHT}. You cannot see their work. The checks passed on your base commit${BASE_CHECKS}, so a failure you see is your own, with one exception: a test that fails in a full run and passes when you run it once more by itself failed under the machine's load; report it as a finding for the package that owns the test and go on.

What you may need from another unit. Planned needs are in section 6 of ${ORDER} and, exactly, in ${WAVE_ORDER}. For a promise, code against the cited signature or record shape. In your own tests, stand the provider in with a fixture built to the promise, never with a copy in product code, and write the cross test next/tests/cross/test_<provider>__<consumer>.py through both units' real entry points. Your own runs leave tests/cross/ out, so nobody can run that cross test until both units are on a stack: the reviewer reads it against the promise, and it first runs when your unit is stacked with the provider below. Its failure there is a finding of your unit, fixed with the provider's code in sight. Return the cross tests you wrote under cross_tests.

If you need something no plan promises, that is a planning defect: record it as a finding against ${WAVE_ORDER}. Write no copy and no stand-in in product code: build what does not need the thing, list the rest under deferred and the need under needs (from_unit, what, blocking), and be reviewed on what you built. If nothing useful can be built, write both record files (empty arrays allowed, the need written as a finding against ${WAVE_ORDER}), record the mark, and return with blocked set to true.

If you find a defect in a file your unit does not own, do not edit the file, unless ${WAVE_PATHS} gives your unit the edit as a hunk, and do not work around the defect. Write a finding in rewrite/findings/sources/extra-${UNIT}.json with the owner's package, and, where you can, a test in your own test file that shows the defect, marked as an expected failure naming the finding id. List it under foreign_defects (id, file, package, blocking) and say whether you are blocked.${LIST_LANDED ? ` Units have landed on the trunk since your work was cut: ${LIST_LANDED}. They are not in your worktree.` : ''}`

const RECORDS = `Record your work in two files, both valid JSON arrays, written with the Write tool:
- rewrite/findings/outcomes/${UNIT}.json: one object per ledger finding you dealt with: {"id": "...", "outcome": "fixed" | "not-fixed" | "left-for-builder" | "rejected", "what_was_done": "...", "where": "file and test"}. Use "left-for-builder" when the fix belongs to a part of the package ORDER.md gives to another unit, and say which package and unit must take it.
- rewrite/findings/sources/extra-${UNIT}.json: one object per new problem you found in the design, in the plan or in code outside your unit: {"id": "${BUILD_ID}-<n>", "origin": "widening ${KEY}, builder", "severity": "blocker" | "major" | "minor", "where": "the spec, plan or code file", "problem": "...", "proposed_resolution": "...", "packages": ["<package id that must settle it>"], "on_slice_path": true or false}. Write an empty array if there are none.
In place of the ledger build, check that both files parse and are arrays: cd ${WT} && python3 -B -c 'import json,sys; assert all(isinstance(json.load(open(p)), list) for p in sys.argv[1:])' rewrite/findings/outcomes/${UNIT}.json rewrite/findings/sources/extra-${UNIT}.json — and confirm every path the entries name exists under ${WT}.`

const MARK = (label) => `When your work is on disk and your checks have run, record the mark: cd ${WT} && sh rewrite/tools/unit.sh mark ${KEY} ${label}. Return the commit it prints as mark. If it fails, return an empty mark and say why in the summary; try no other git command.`

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    unit: { type: 'string' },
    summary: { type: 'string' },
    mark: { type: 'string' },
    files_changed: { type: 'array', items: { type: 'string' } },
    commands_run: {
      type: 'array',
      items: {
        type: 'object',
        properties: { command: { type: 'string' }, result: { type: 'string' } },
        required: ['command', 'result'],
      },
    },
    tests: {
      type: 'array',
      items: {
        type: 'object',
        properties: { test: { type: 'string' }, state: { type: 'string' } },
        required: ['test', 'state'],
      },
    },
    breaks: {
      type: 'array',
      items: {
        type: 'object',
        properties: { applied: { type: 'string' }, test_that_failed: { type: 'string' } },
        required: ['applied', 'test_that_failed'],
      },
    },
    spec_readback: { type: 'string' },
    check_output: { type: 'string' },
    tests_passed: { type: 'number' },
    tests_failed: { type: 'number' },
    findings_fixed: { type: 'number' },
    findings_left: { type: 'array', items: { type: 'string' } },
    new_findings: { type: 'number' },
    departures_from_plan: { type: 'array', items: { type: 'string' } },
    spec_files_changed: { type: 'array', items: { type: 'string' } },
    deferred: { type: 'array', items: { type: 'string' } },
    needs: {
      type: 'array',
      items: {
        type: 'object',
        properties: { from_unit: { type: 'string' }, what: { type: 'string' }, blocking: { type: 'boolean' } },
        required: ['from_unit', 'what', 'blocking'],
      },
    },
    foreign_defects: {
      type: 'array',
      items: {
        type: 'object',
        properties: { id: { type: 'string' }, file: { type: 'string' }, package: { type: 'string' }, blocking: { type: 'boolean' } },
        required: ['id', 'file', 'package', 'blocking'],
      },
    },
    cross_tests: { type: 'array', items: { type: 'string' } },
    blocked: { type: 'boolean' },
  },
  required: ['unit', 'summary', 'mark', 'files_changed', 'commands_run', 'tests', 'breaks', 'spec_readback', 'check_output', 'tests_passed', 'tests_failed', 'findings_fixed', 'findings_left', 'new_findings', 'spec_files_changed', 'deferred', 'needs', 'foreign_defects', 'cross_tests', 'blocked'],
}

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

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    unit: { type: 'string' },
    verdict: { type: 'string' },
    tests_rerun: { type: 'string' },
    interfaces_checked: { type: 'number' },
    interfaces_as_promised: { type: 'number' },
    outcomes_checked: { type: 'number' },
    outcomes_confirmed: { type: 'number' },
    findings: { type: 'array', items: FINDING },
  },
  required: ['unit', 'verdict', 'tests_rerun', 'interfaces_checked', 'interfaces_as_promised', 'outcomes_checked', 'outcomes_confirmed', 'findings'],
}

const FOREIGN_DEFECTS = {
  type: 'array',
  items: {
    type: 'object',
    properties: { id: { type: 'string' }, file: { type: 'string' }, package: { type: 'string' }, blocking: { type: 'boolean' } },
    required: ['id', 'file', 'package', 'blocking'],
  },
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
    foreign_defects: FOREIGN_DEFECTS,
    tests_passed: { type: 'number' },
    tests_failed: { type: 'number' },
    checks: { type: 'string' },
  },
  required: ['summary', 'mark', 'resolutions', 'foreign_defects', 'tests_passed', 'tests_failed', 'checks'],
}

const CONFIRM_SCHEMA = {
  type: 'object',
  properties: {
    tests_rerun: { type: 'string' },
    checked: { type: 'number' },
    confirmed: { type: 'number' },
    still_open: { type: 'array', items: FINDING },
  },
  required: ['tests_rerun', 'checked', 'confirmed', 'still_open'],
}

const marks = {}
const record_files = { outcomes: [], sources: [] }
let BUILT_MARK = ''

phase('Build')
let built = null
if (START_AT === 'build') {
  built = await agent(
    `You are building one unit of vsdd-factory 1.0. ${WHERE}

YOUR UNIT: ${TITLE} (${PACKAGES}).

Your plan is ${PLAN}. A planner who read the whole design wrote it; a reviewer read it against the other units' plans and against the code; and it was corrected. Read it in full first, then ${ORDER}, then ${WAVE_ORDER} and ${WAVE_PATHS}, then the spec files and the code it cites.${NOTES ? `\n\n${NOTES}` : ''}

How to work:
- Build what the plan says, in the order its last section gives. The plan's section 1 says what this unit builds; a part ORDER.md gives to another unit is left-for-builder for that unit. Do not build ahead; list what you left for later under deferred.
- The interfaces in the plan's section 3 are promises to the other units, which are built against them. Build each with exactly the name, signature, return value and refusals stated, and give each a test.
- Write the tests the plan's section 7 names, and at least one that shows a failure is loud. A gate or check that switches off without saying so is the worst defect this project can have.
- Close the ledger findings the plan's section 6 lists, each with a test that would fail without the fix.
- If the plan is wrong (it does not fit the code, it contradicts the design where that matters, or it cannot work), do what is correct, keep the promised interfaces unless they are themselves the fault, and report each departure under departures_from_plan and as a new finding.
- The design follows what runs. Where you built something the spec file that owns the fact does not say, make that spec file say it (one fact in one place), and run cd ${WT} && python3 -B rewrite/tools/spec_lint.py.
- Every claim that something works must come from a command you ran.
- Return what the plan's section 8 [K12] lists: every test of its section 7 with passed, failed or absent (tests), each break you applied in a scratch copy and the test that failed on it (breaks), the spec read-back of section 2 (spec_readback), and what each check printed, copied rather than summarised (check_output).

${SHARED_TREE}

The checks. ${CHECKS_AT('build')} They passed on your base commit${BASE_CHECKS}; run them before you change anything so you know your starting point.

${RECORDS}

When you are done, run every check once more and correct anything it shows. After the final run of every check, and after any change it led to, record the mark; make no change after it. ${MARK('built')} Then return the structured result. Use "${UNIT}" as the unit. Keep the summary under 150 words.`,
    { label: `build:${KEY}`, phase: 'Build', model: WRITER, effort: 'xhigh', schema: BUILD_SCHEMA },
  )

  if (!built) {
    log(`The builder for ${KEY} did not return. Nothing was reviewed.`)
    return { unit: UNIT, worktree: WT, base: BASE, marks, record_files, build: null, review: null, rounds: [], still_open: [], note: 'builder did not return; inspect the worktree before relaunching' }
  }
  if (built.mark) marks.built = built.mark
  record_files.outcomes.push(`${UNIT}.json`)
  record_files.sources.push(`rewrite/findings/sources/extra-${UNIT}.json`)
  if (built.blocked) {
    log(`${KEY} returned blocked: ${built.summary}`)
    return {
      unit: UNIT,
      worktree: WT,
      base: BASE,
      marks,
      record_files,
      build: { summary: built.summary, mark: built.mark, needs: built.needs, foreign_defects: built.foreign_defects, blocked: true },
      review: null,
      rounds: [],
      still_open: [],
      note: 'the builder returned blocked; nothing was reviewed',
    }
  }
} else {
  BUILT_MARK = `refs/widen/${KEY}/built`
  record_files.outcomes.push(`${UNIT}.json`)
  record_files.sources.push(`rewrite/findings/sources/extra-${UNIT}.json`)
  if (START_AT === 'fix') {
    record_files.sources.push(`rewrite/findings/sources/extra-${UNIT}-review.json`)
    log(`${KEY} starts at fix: ${A.findings.length} findings carried into the fix round.`)
  } else {
    log(`${KEY} starts at review: the unit is built and marked; the review runs on the diff.`)
  }
}
if (START_AT === 'build' && built && built.mark) BUILT_MARK = built.mark

phase('Review')
const SCRATCH_COPY = `Make the break copy as ORCHESTRATION.md section 3 gives it, a clone of the unit's last mark (if the tree has changed since its last mark, say so and take the mark's tree as the one you judge): S=$(mktemp -d) && git clone -q --local --no-checkout ${WT} $S/${KEY} && git -C $S/${KEY} fetch -q ${WT} refs/widen/${KEY}/last && git -C $S/${KEY} checkout -q --detach FETCH_HEAD — change the clone, and from $S/${KEY}/next run the named test with ${WT}/next/.venv/bin/python -B -m pytest -q -p no:cacheprovider <file>.`
const REVIEW_STEPS = `You did not write this and should not trust the account. The checklist's thirteen steps are your steps; these four are among them and are not the whole of it.
1. Run the checks yourself and report what they print. ${CHECKS_AT('review')} Up to eight units are in flight on this machine at once, each in its own worktree: the checklist's load rule applies to a failing test that is not this unit's own.
2. Check every interface the plan's section 3 promises against the code: name, module, signature, return value, each refusal. Other units are built against these promises, so a difference is at least major unless the builder reported the departure and it is right. Count how many you checked and how many are as promised.
3. Read rewrite/findings/outcomes/${UNIT}.json. For every entry marked fixed, open the finding in the ledger and confirm that the fix is there and that a test would fail without it: apply the break, as the checklist's step 7 requires, in a scratch copy outside the repository, never in place. ${SCRATCH_COPY} For every entry marked left-for-builder or rejected, judge whether that was right. Count how many you checked and how many you confirmed.
4. Review the code, tests and tables this unit changed under next/, and the spec files it changed. Look for: behaviour that differs from the plan or the design; a claim the code does not support; a test that cannot fail, or behaviour with no test; a failure that would be silent; a race or a partial write that a kill at the wrong moment would leave behind (this tool must be restartable); shell that is not portable; anything beyond the Python standard library at run time; a spec file that now says something the code does not do; a fact now stated in two places; code built beyond what the plan's depth needs.`

const DIFF_LINE = BUILT_MARK
  ? `What the unit changed is git -C ${WT} diff ${BASE} ${BUILT_MARK}. A changed file outside the unit's lines in ${WAVE_PATHS} (${OUTSIDE}), and any sign that an agent read or wrote under ${ROOT}, is a finding.`
  : `What the unit changed: see git -C ${WT} status --short and git -C ${WT} diff ${BASE}. A changed file outside the unit's lines in ${WAVE_PATHS} (${OUTSIDE}), and any sign that an agent read or wrote under ${ROOT}, is a finding.`

let review = null
let open = []
if (START_AT !== 'fix') {
  review = await agent(
    `You are reviewing newly written code for vsdd-factory 1.0. ${WHERE}

THE UNIT UNDER REVIEW: ${TITLE} (${PACKAGES}). Its plan is ${PLAN}; ${WAVE_PATHS} says which files it owns.${NOTES_FOR_OTHERS}

Read ${WT}/rewrite/plans/widen/REVIEW-CHECKLIST.md in full and follow it: it gives your steps, the severities and the stop rule. The stop rule in one sentence: after the fix rounds only a blocker or a major on the path of ordinary use stays open for another round, and everything else still open is assigned to the package that must settle it as left-for-builder with a concrete resolution, so nothing is dropped and nothing stays open without an owner.

${DIFF_LINE}

What the builder says it did:
${built ? JSON.stringify(built) : 'The builder\'s account is not available; rely on the diff.'}

${REVIEW_STEPS}

Severity: "blocker" means it does not work or would break the units built on it; "major" means wrong behaviour, a silent failure, a promised interface that differs, a finding marked fixed that is not, or a missing test for something that matters; "minor" is anything else worth fixing. The checklist's severity rules govern where they differ. Give each finding an id (${REVIEW_ID}-1, ${REVIEW_ID}-2, ...), the file, the problem and a proposed fix, and name the package that must settle it.

Write your findings to rewrite/findings/sources/extra-${UNIT}-review.json with the Write tool, as a JSON array with one object per finding: {"id": "...", "origin": "widening ${KEY}, review", "severity": "...", "where": "the file", "problem": "...", "proposed_resolution": "...", "packages": ["<package id that must settle it>"], "on_slice_path": true or false, as the checklist defines the path of ordinary use}. Write an empty array if you have none. Then check that it parses as an array: cd ${WT} && python3 -B -c 'import json,sys; assert all(isinstance(json.load(open(p)), list) for p in sys.argv[1:])' rewrite/findings/sources/extra-${UNIT}-review.json. That is the only file you may create or change. Then return the structured result with the same findings.`,
    { label: `review:${KEY}`, phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
  )
  if (!review) log(`The reviewer for ${KEY} did not return. The unit is built but unreviewed.`)
  else {
    log(`Review of ${KEY}: ${review.verdict}. ${review.findings.length} findings, ${review.findings.filter((f) => f.severity !== 'minor').length} blocker or major.`)
    record_files.sources.push(`rewrite/findings/sources/extra-${UNIT}-review.json`)
  }
  open = review ? review.findings : []
} else {
  open = A.findings
}

const rounds = []

for (let round = 1; round <= MAX_PASSES && open.length; round++) {
  const suffix = round === 1 ? '' : `-${round}`
  phase('Fix')
  const FIXER_TREE = `Other units are being built at the same time, each in its own worktree: ${IN_FLIGHT}. You cannot see their work. The checks passed on this unit's base commit${BASE_CHECKS}, so a failure you see is this unit's, with one exception: a test that fails in a full run and passes when you run it once more by itself failed under the machine's load; report it in your summary as a finding for the package that owns the test and go on.

If you find a defect in a file this unit does not own, do not edit the file, unless ${WAVE_PATHS} gives this unit the edit as a hunk, and do not work around the defect. Write it in rewrite/findings/sources/extra-${UNIT}-fix${suffix}.json, a JSON array with one object per defect, each as: {"id": "${REVIEW_ID}-F${round}-<n>", "origin": "widening ${KEY}, fixer round ${round}", "severity": "blocker" | "major" | "minor", "where": "the file", "problem": "...", "proposed_resolution": "...", "packages": ["<the owner package id>"], "on_slice_path": true or false} — write an empty array if there are none — and, where you can, add a test in this unit's own test files that shows the defect, marked as an expected failure naming the finding id. Return each defect under foreign_defects (id, file, package, blocking).${LIST_LANDED ? ` Units have landed on the trunk since this unit was cut: ${LIST_LANDED}. They are not in this worktree.` : ''}`
  const fixed = await agent(
    `You are fixing review findings in one unit of vsdd-factory 1.0. ${WHERE}

THE UNIT: ${TITLE} (${PACKAGES}). Its plan is ${PLAN}; ${WAVE_PATHS} says which files it owns.${NOTES_FOR_OTHERS}

${round === 1 ? 'An independent reviewer read the unit after it was built and found these problems.' : 'These findings were given to a fixer once already, and an independent check found them still open or found that the fix broke something. Read what the check says and fix them properly this time.'} Fix every one of them, the minor ones included:
${JSON.stringify(open)}

For each finding: make the fix; add or correct the test that would have caught it, so that the test fails without the fix; re-run that test. Keep the interfaces the plan's section 3 promises unless the finding is about one of them, and if you change one, say so in what_was_done, because other units are built against it. If a finding says a ledger entry marked fixed is not fixed, fix it properly. If you are sure a finding is wrong, change nothing for it, mark it rejected and say why in a way the reviewer can check.

${FIXER_TREE}

Write rewrite/findings/outcomes/${UNIT}-fix${suffix}.json with the Write tool: a JSON array with one object per finding above, {"id": "...", "outcome": "fixed" | "rejected" | "not-fixed", "what_was_done": "...", "where": "file and test"}, plus one object for any other ledger finding whose outcome your work changed. When it is written, check that it parses as an array, together with rewrite/findings/sources/extra-${UNIT}-fix${suffix}.json when you wrote one: cd ${WT} && python3 -B -c 'import json,sys; assert all(isinstance(json.load(open(p)), list) for p in sys.argv[1:])' <files>. When all are done, run every check and report what they print. ${CHECKS_AT(`fix${suffix}`)}

${MARK(`fix-${round}`)} Return the structured result with one resolution per finding, and your foreign_defects if any.`,
    { label: `fix${suffix}:${KEY}`, phase: 'Fix', model: WRITER, effort: 'xhigh', schema: FIX_SCHEMA },
  )
  if (!fixed) {
    log(`The fixer for ${KEY} (round ${round}) did not return. ${open.length} findings stay open.`)
    rounds.push({ round, fix: null, confirm: null })
    break
  }
  if (fixed.mark) marks[`fix-${round}`] = fixed.mark
  record_files.outcomes.push(`${UNIT}-fix${suffix}.json`)
  if (fixed.foreign_defects && fixed.foreign_defects.length) {
    record_files.sources.push(`rewrite/findings/sources/extra-${UNIT}-fix${suffix}.json`)
  }
  // What this round's fixer changed, measured from the last mark this run actually saw: the previous
  // round's mark, else the builder's. Only such a mark makes the diff exact. Without one, the mark's own
  // parent is used (refs/widen/KEY/last as it stood before this fixer ran, which is an earlier agent's
  // mark when that agent took one and returned it empty); with no mark from this fixer either, the
  // working files are read against refs/widen/KEY/last. The prompt says plainly what each diff holds.
  const truePrev = round === 1 ? BUILT_MARK : marks[`fix-${round - 1}`]
  const LAST_REF = `refs/widen/${KEY}/last`
  const READ_ALL = 'Read all of it, not only the lines the findings name.'
  const EARLIER = round === 1 ? "the builder's" : "the round-1 fixer's"
  const confirmDiff = fixed.mark
    ? truePrev
      ? `What this round's fixer changed is exactly git -C ${WT} diff ${truePrev} ${fixed.mark}. ${READ_ALL}`
      : `The mark before this fixer's was not returned to this run, so the diff is taken from the mark's own parent: git -C ${WT} diff ${fixed.mark}^ ${fixed.mark}. If the agent before took no mark at all, this diff also holds ${EARLIER} change. ${READ_ALL}`
    : truePrev
      ? `The fixer's mark is missing. What it changed is the working files against the last mark: git -C ${WT} diff ${truePrev}, with git -C ${WT} status --short for files it added. ${READ_ALL}`
      : `The fixer's mark is missing, and so is the mark before it. See what changed with git -C ${WT} status --short and git -C ${WT} diff ${LAST_REF}, the working files against the unit's newest mark; if the agent before took no mark, this diff also holds ${EARLIER} change. If that ref does not exist, use git -C ${WT} diff ${BASE}, which holds the whole unit. ${READ_ALL}`
  phase('Confirm')
  const confirm = await agent(
    `You are confirming fixes in one unit of vsdd-factory 1.0. ${WHERE}

THE UNIT: ${TITLE} (${PACKAGES}). Its plan is ${PLAN}.${NOTES_FOR_OTHERS}

Read ${WT}/rewrite/plans/widen/REVIEW-CHECKLIST.md and follow the confirmer's steps in it. The stop rule in one sentence: after the fix rounds only a blocker or a major on the path of ordinary use stays open for another round, and everything else still open is assigned to the package that must settle it as left-for-builder with a concrete resolution, so nothing is dropped and nothing stays open without an owner.

A reviewer found these problems:
${JSON.stringify(open)}

A fixer says it dealt with them like this:
${JSON.stringify(fixed.resolutions)}

${confirmDiff}

You did not make these fixes and should not trust the account. Run the checks yourself and report what they print. ${CHECKS_AT(`confirm${suffix}`)} Then, for every finding: open the code and confirm the problem is gone; confirm there is a test that fails without the fix, breaking the code as the checklist's confirmer steps require and never in place: ${SCRATCH_COPY}; and confirm the fix did not break a promised interface or anything next to it. For a finding marked rejected, judge the reason: if it holds, count the finding as confirmed; if not, the finding is still open.

List under still_open every finding that is not properly fixed, keeping its id, with what is still wrong and what to do. A problem you meet in a file that is not this unit's and that this unit's change did not cause (another unit's red test, a fixture, a level of the stack below this one) is not listed under still_open, because the next fixer of this unit would take it for its own: describe it in checks_rerun, and write it to the sources file below with the package that owns it. If a fix introduced a new problem, or you find a problem in this unit's own files that no finding above names, ADD IT TO still_open with a new id (${REVIEW_ID}-C${round}-1, ...) and the package that must settle it: the next fixer is given still_open and nothing else, so a problem you write only into a file reaches no fixer (twice on 2026-12-03 a confirmer's new entries stood in its sources file alone and the next pass never saw them). Write rewrite/findings/outcomes/${UNIT}-confirm${suffix}.json with the Write tool: a JSON array with one object per finding in still_open that kept its id, {"id": "...", "outcome": "not-fixed", "what_was_done": "what the check found still wrong", "where": "the file"}; write an empty array if all are fixed. If you added new problems, also write them to rewrite/findings/sources/extra-${UNIT}-confirm${suffix}.json as a JSON array of {"id": "...", "origin": "widening ${KEY}, confirmation", "severity": "...", "where": "the file", "problem": "...", "proposed_resolution": "...", "packages": ["<package id that must settle it>"], "on_slice_path": true or false}. When they are written, check that they parse as arrays: cd ${WT} && python3 -B -c 'import json,sys; assert all(isinstance(json.load(open(p)), list) for p in sys.argv[1:])' <the files you wrote>. Those are the only files you may create or change. Return the structured result.`,
    { label: `confirm${suffix}:${KEY}`, phase: 'Confirm', model: 'opus', effort: 'xhigh', schema: CONFIRM_SCHEMA },
  )
  if (confirm) {
    record_files.outcomes.push(`${UNIT}-confirm${suffix}.json`)
    const knownIds = new Set(open.map((f) => f.id))
    if (confirm.still_open.some((f) => !knownIds.has(f.id))) {
      record_files.sources.push(`rewrite/findings/sources/extra-${UNIT}-confirm${suffix}.json`)
    }
  }
  rounds.push({
    round,
    fix: { summary: fixed.summary, mark: fixed.mark, tests_passed: fixed.tests_passed, tests_failed: fixed.tests_failed, checks: fixed.checks, foreign_defects: fixed.foreign_defects, rejected: fixed.resolutions.filter((r) => r.outcome !== 'fixed') },
    confirm: confirm ? { tests_rerun: confirm.tests_rerun, checked: confirm.checked, confirmed: confirm.confirmed, still_open: confirm.still_open.length } : null,
  })
  if (!confirm) {
    log(`The confirmation for ${KEY} (round ${round}) did not return. The fixes are unconfirmed.`)
    break
  }
  log(`Round ${round} for ${KEY}: ${confirm.confirmed} of ${confirm.checked} fixes confirmed, ${confirm.still_open.length} still open.`)
  open = confirm.still_open
}

return {
  unit: UNIT,
  worktree: WT,
  base: BASE,
  marks,
  record_files,
  build: built
    ? {
        summary: built.summary,
        mark: built.mark,
        files_changed: built.files_changed.length,
        tests: built.tests,
        breaks: built.breaks,
        spec_readback: built.spec_readback,
        check_output: built.check_output,
        tests_passed: built.tests_passed,
        tests_failed: built.tests_failed,
        findings_fixed: built.findings_fixed,
        findings_left: built.findings_left,
        new_findings: built.new_findings,
        // Not required of the builder since 2026-11-29: two builders left the key out six times running and their
        // runs ended at the retry cap with the work done; a missing list reads as no departure, and the reviewer
        // reads the tree against the plan either way.
        departures_from_plan: built.departures_from_plan || [],
        spec_files_changed: built.spec_files_changed,
        deferred: built.deferred,
        needs: built.needs,
        foreign_defects: built.foreign_defects,
        cross_tests: built.cross_tests,
        blocked: built.blocked,
      }
    : null,
  review: review
    ? {
        verdict: review.verdict,
        tests_rerun: review.tests_rerun,
        interfaces_checked: review.interfaces_checked,
        interfaces_as_promised: review.interfaces_as_promised,
        outcomes_checked: review.outcomes_checked,
        outcomes_confirmed: review.outcomes_confirmed,
        findings: review.findings.length,
        blockers: review.findings.filter((f) => f.severity === 'blocker').length,
        majors: review.findings.filter((f) => f.severity === 'major').length,
      }
    : null,
  rounds,
  still_open: review || START_AT === 'fix' ? open : [],
}
