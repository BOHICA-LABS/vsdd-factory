export const meta = {
  name: 'vsdd-1-0-widen-setup',
  description: 'Set up the widening: write the six workflow scripts the widening plan specifies and do the ledger and registry housekeeping it lists, then review, fix and confirm',
  whenToUse: 'Once, after rewrite/plans/widen/ is written and before wave 1 is planned. Writes rewrite/workflows/widen-*.js, rewrite/tools/findings.py, files under rewrite/findings/ and the two registry departures. Changes nothing under next/.',
  phases: [
    { title: 'Write', detail: 'three writers: the build and fix scripts; the planning, probe and install-check scripts; the ledger and registry housekeeping', model: 'sonnet' },
    { title: 'Review', detail: 'one reviewer reads every script against its specification and runs what can be run', model: 'opus' },
    { title: 'Fix', detail: 'every finding fixed', model: 'sonnet' },
    { title: 'Confirm', detail: 'each fix confirmed', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'

const WHERE = `Your working directory is the repository at ${ROOT}, on branch rewrite/v1. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write (rewrite/ is the process record, and this task is part of keeping it).

Background. The first milestone, the thin slice, is being finished in this working tree by other builders: do not touch next/ at all, and do not run anything under next/. The rest of 1.0, the widening, has just been planned in rewrite/plans/widen/: ORDER.md (89 units in seven waves), ORCHESTRATION.md (each unit is built in its own git worktree and merged), HELPER.md (the helper rewrite/tools/unit.sh, already installed), SCRIPTS.md (the workflow scripts the orchestrating session needs, as arguments and as the text that changes from the slice's scripts), UNIT-TEMPLATE.md and REVIEW-CHECKLIST.md, wave-1/ORDER.md and wave-1/paths.txt, PACKAGES.md and SHARED-FILES.md. Read ORCHESTRATION.md and SCRIPTS.md in full before you write anything.

What a workflow script is. A plain JavaScript file run by the Workflow tool. It begins with "export const meta = {...}", a pure literal (no variables, calls or template interpolation) with name, description, whenToUse and phases (one {title, detail, model} per phase() call, titles matching exactly). The body runs in an async context and may use: agent(prompt, {label, phase, model, effort, schema}) which returns the validated object when a JSON Schema is given (schemas need {type: 'object', properties, required} at the root) or null if the agent died; parallel(arrayOfThunks) which awaits all and yields null for one that failed; phase(title); log(message); and the global args, the value the launcher passed. It ends with a top-level return of a plain object. There is no file system, no process, no Date.now() and no Math.random() in a script; everything a script learns or changes goes through an agent. TypeScript syntax does not parse. The slice's scripts in rewrite/workflows/ are working examples of all of this: slice-build-unit.js, slice-fix-open.js, slice-step-4-plan.js, slice-probes-6.js, spec-fix-open.js.

Rules for every script you write: every agent() call names its model and its effort ('xhigh'); Fable ('fable') plans and integrates, Sonnet ('sonnet') builds and fixes, Opus ('opus') reviews, checks and confirms; no script can start ten or more agents in one run; required arguments are checked at the top with a thrown Error that names the missing one; prompts are written in plain complete sentences, as the slice's are, and say exactly which files an agent may write. Do not edit any existing file in rewrite/workflows/: copy what you need into the new file.

Do not commit, branch, stash or push, and never use git to discard or restore files: other people's uncommitted work is in this tree. You may read git.`

const PARSE_CHECK = `To check that a script parses, run from ${ROOT}:
node -e "const fs=require('fs');let s=fs.readFileSync(process.argv[1],'utf8').replace('export const meta','const meta');new (Object.getPrototypeOf(async function(){}).constructor)('agent','parallel','phase','log','args','workflow','budget',s);console.log('parses')" <path>
(node --check alone rejects the top-level return, which is expected.)`

const WRITERS = [
  {
    key: 'build-and-fix',
    task: `Write two scripts in rewrite/workflows/:
- widen-build-unit.js, from slice-build-unit.js, exactly as SCRIPTS.md section 1 gives it: its arguments, every piece of text that changes, what it returns, and start_at.
- widen-fix-open.js, from slice-fix-open.js, as SCRIPTS.md section 2 gives it, including its use for seams, a stopped replay, close-out and wave-close failures.
Where SCRIPTS.md says "ORCHESTRATION.md section N in the second person", read that section and write it into the prompt in full, addressed to the agent: an agent of a unit has not read the plan documents and will not. Where it names REVIEW-CHECKLIST.md, the reviewer and the confirmer are told to read that file under their worktree and follow it, and the prompt states its stop rule in a sentence. Keep everything of the slice's script that SCRIPTS.md does not change.`,
    files: 'rewrite/workflows/widen-build-unit.js and rewrite/workflows/widen-fix-open.js',
  },
  {
    key: 'plan-probe-install',
    task: `Write four scripts in rewrite/workflows/:
- widen-plan-wave.js {wave, group, units, read_first} and widen-plan-close.js {wave, groups}, as SCRIPTS.md section 3 gives them, on the model of slice-step-4-plan.js: one Fable planner a unit writes rewrite/plans/widen/wave-<n>/<key>.md to UNIT-TEMPLATE.md; one Opus reviewer checks the group's plans against each other and the code; one Fable integrator corrects them. The close script: one Opus review across the groups and one Fable integrator that corrects the plans, the wave's ORDER.md and paths.txt and writes its RESOLUTIONS.md. A group has at most seven units, so the script stays under ten agents; refuse more.
- widen-probes-7.js, from slice-probes-6.js, and widen-install-check.js, as SCRIPTS.md section 4 gives them.
Planners plan from the main checkout (they read ${ROOT}; they write only under rewrite/plans/widen/wave-<n>/), and they are told that the slice is still being built in next/, which unit files are fenced off (the wave's ORDER.md), and to read the template in full first.`,
    files: 'rewrite/workflows/widen-plan-wave.js, widen-plan-close.js, widen-probes-7.js and widen-install-check.js',
  },
  {
    key: 'housekeeping',
    task: `Do the housekeeping of rewrite/plans/widen/ORDER.md section 9.1, items 4 and 5, and nothing else of that section:
- The ledger (rewrite/findings/; read rewrite/tools/findings.py to see how sources, triage and outcomes are read, and rewrite/STATE.md's section "How the work is done"). Give owners, in a new triage file rewrite/findings/triage/orchestrator-widen.json, to VSA-01 (G4a), VSA-14 (C1), VSA-18 (G4a, W2) and L2-catchup-fix-3 (T3), each with the files and on_slice_path its ledger entry has. Do not touch PR6-1 to PR6-3: they wait for the packages of decision D36.
- rewrite/tools/findings.py: one change, so that an entry of a sources/extra-*.json file may carry "packages" (a list of package ids) and that list is used as the entry's owners when no triage file names the entry; a triage file still wins. Keep its output for today's files identical apart from entries that now gain owners: run python3 rewrite/tools/findings.py build before and after and compare the first three lines and the list of findings whose packages changed, and report both.
- rewrite/findings/triage/widen-wave1.json, from the table in rewrite/plans/widen/wave-1/ORDER.md section 5: each entry repeats files, packages and on_slice_path as the ledger has them and adds "unit". If findings.py ignores an unknown key in a triage entry, say so; if it refuses one, make the smallest change that lets it accept "unit".
- The registry: the two departures listed in rewrite/plans/widen/PACKAGES.md (E4 without E3; D2's dependencies), made the way that file says, in rewrite/spec/registry.d/ if the registry file itself may not be edited by hand for that (read rewrite/spec/README.md and rewrite/tools/gen_packages.py first), then python3 rewrite/tools/gen_packages.py.
Then run, from ${ROOT}: python3 rewrite/tools/findings.py build ; python3 rewrite/tools/gen_packages.py ; python3 rewrite/tools/sections.py coverage ; python3 rewrite/tools/spec_lint.py. The spec lint reports problems today in files that another run is writing (names containing script-origin, workflow-launch or workflow-manifest): those are not yours; report any other.`,
    files: 'rewrite/findings/triage/orchestrator-widen.json, rewrite/findings/triage/widen-wave1.json, rewrite/tools/findings.py, a file under rewrite/spec/registry.d/ for the two departures, and what the generators rewrite',
  },
]

const WRITE_SCHEMA = {
  type: 'object',
  properties: {
    part: { type: 'string' },
    files_written: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
    departures: { type: 'array', items: { type: 'string' } },
    checks: { type: 'string' },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['part', 'files_written', 'summary', 'departures', 'checks', 'open_questions'],
}

phase('Write')
const written = await parallel(
  WRITERS.map((w) => () =>
    agent(
      `You are setting up the next stage of a large build. ${WHERE}

YOUR PART (${w.key}). ${w.task}

You may create or edit only: ${w.files}. ${PARSE_CHECK}

Return the structured result: the files you wrote; a summary; every place where you departed from the specification and why; what you ran and what it printed; open questions only for what you could not decide.`,
      { label: `write:${w.key}`, phase: 'Write', model: 'sonnet', effort: 'xhigh', schema: WRITE_SCHEMA },
    ),
  ),
)
const missing = WRITERS.filter((_, i) => !written[i]).map((w) => w.key)
if (missing.length) log(`Writers that did not return: ${missing.join(', ')}`)
const done = written.filter(Boolean)

const FINDING = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
    file: { type: 'string' },
    problem: { type: 'string' },
    proposed_fix: { type: 'string' },
  },
  required: ['id', 'severity', 'file', 'problem', 'proposed_fix'],
}
const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    checks_run: { type: 'string' },
    findings: { type: 'array', items: FINDING },
  },
  required: ['verdict', 'checks_run', 'findings'],
}

phase('Review')
const review = await agent(
  `You are reviewing the set-up of the next stage of a large build before the orchestrating session runs it. ${WHERE}

Three writers have just written, at the same time: six workflow scripts (rewrite/workflows/widen-build-unit.js, widen-fix-open.js, widen-plan-wave.js, widen-plan-close.js, widen-probes-7.js, widen-install-check.js) and some housekeeping of the ledger and the registry.${missing.length ? ` These parts did not return: ${missing.join(', ')}; report each missing file as a blocker.` : ''} What they reported:
${JSON.stringify(done)}

Check each script, line by line, against rewrite/plans/widen/SCRIPTS.md and the sections of ORCHESTRATION.md and REVIEW-CHECKLIST.md it names, and against the slice script it was made from (rewrite/workflows/slice-*.js): every required argument is checked; every piece of changed text SCRIPTS.md lists is there and says what it must; nothing of the slice's script that should have stayed was lost (the records an agent writes, the two passes of fix and confirm, the schemas, what the script returns); an agent that follows the prompt literally would work only inside its worktree and would never write, search or run anything in the main checkout; every agent() call names model and effort 'xhigh' with Fable planning, Sonnet building and fixing, Opus reviewing and confirming; no run can start ten agents; meta is a pure literal and its phases match the phase() calls; the script uses nothing a workflow script may not (no require, no fs, no Date.now, no Math.random, no TypeScript). ${PARSE_CHECK} Run that for all six. Then read each prompt as the agent who will receive it, with no other knowledge of this project: say where it would not know what to do, where two sentences contradict each other, and where a path or a command is wrong (try the commands that are safe to try: the helper's read-only commands, the JSON parse check).

Check the housekeeping: the four owners are in the ledger (run python3 rewrite/tools/findings.py build and read rewrite/findings/ledger.json for the four ids); the change to rewrite/tools/findings.py does what was asked and nothing else (read its diff with git diff); rewrite/findings/triage/widen-wave1.json matches the table of rewrite/plans/widen/wave-1/ORDER.md section 5 entry for entry; the two registry departures are as rewrite/plans/widen/PACKAGES.md says; python3 rewrite/tools/gen_packages.py and python3 rewrite/tools/sections.py coverage are clean. The spec lint reports problems today in files another run is writing (names containing script-origin, workflow-launch or workflow-manifest); report any other.

Do not modify any file. Return the structured result. Severity: "blocker" means a script would not run or would make an agent write in the wrong place; "major" means a unit run from it would go wrong or lose a record; "minor" is anything else. Give each finding an id (WS-1, ...).`,
  { label: 'review', phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
)

const FIX_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    outcomes: {
      type: 'array',
      items: {
        type: 'object',
        properties: { id: { type: 'string' }, outcome: { type: 'string', enum: ['fixed', 'not-fixed', 'rejected'] }, what_was_done: { type: 'string' } },
        required: ['id', 'outcome', 'what_was_done'],
      },
    },
    checks: { type: 'string' },
  },
  required: ['summary', 'outcomes', 'checks'],
}
const CONFIRM_SCHEMA = {
  type: 'object',
  properties: {
    checks_run: { type: 'string' },
    confirmed: { type: 'number' },
    still_open: { type: 'array', items: FINDING },
  },
  required: ['checks_run', 'confirmed', 'still_open'],
}

let open = review ? review.findings : []
const rounds = []
for (let round = 1; round <= 2 && open.length; round++) {
  phase('Fix')
  const fix = await agent(
    `You are fixing the set-up of the next stage of a large build. ${WHERE}

A reviewer read the six workflow scripts rewrite/workflows/widen-*.js and the ledger and registry housekeeping against rewrite/plans/widen/SCRIPTS.md, ORCHESTRATION.md, REVIEW-CHECKLIST.md and ORDER.md section 9.1. Fix every finding below, in the file it names. You may edit only: the six scripts rewrite/workflows/widen-build-unit.js, widen-fix-open.js, widen-plan-wave.js, widen-plan-close.js, widen-probes-7.js and widen-install-check.js; rewrite/tools/findings.py; rewrite/findings/triage/orchestrator-widen.json and widen-wave1.json; and the registry.d file of the two departures. ${PARSE_CHECK} Run it for every script you changed, and the ledger build if you changed the housekeeping.

The findings:
${JSON.stringify(open)}

Return one outcome per finding.`,
    { label: `fix:${round}`, phase: 'Fix', model: 'sonnet', effort: 'xhigh', schema: FIX_SCHEMA },
  )
  phase('Confirm')
  const confirm = fix
    ? await agent(
        `You are confirming fixes to the set-up of the next stage of a large build. ${WHERE}

A reviewer raised the findings below about the six workflow scripts rewrite/workflows/widen-*.js and the ledger and registry housekeeping, and a fixer reports what it did with each. For each finding, open the file and decide whether the fix holds, against rewrite/plans/widen/SCRIPTS.md and the documents it names. ${PARSE_CHECK} Run it for all six scripts. Read the whole of each changed prompt again as the agent who will receive it: a fix often opens the next gap beside it. Report as still_open every finding that is not fixed and every new problem a fix introduced, each with a concrete proposed fix. Do not modify any file.

The findings:
${JSON.stringify(open)}

What the fixer reports:
${JSON.stringify(fix.outcomes)}`,
        { label: `confirm:${round}`, phase: 'Confirm', model: 'opus', effort: 'xhigh', schema: CONFIRM_SCHEMA },
      )
    : null
  rounds.push({ round, fix, confirm })
  open = confirm ? confirm.still_open : open
}

return {
  missing,
  written: done,
  review: review ? { verdict: review.verdict, checks_run: review.checks_run, findings: review.findings } : null,
  rounds,
  still_open: open,
}
