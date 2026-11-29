export const meta = {
  name: 'vsdd-1-0-widen-plan-prep',
  description: 'Prepare the planning of a widening wave: a Fable drafter writes the preliminary order file the planners start from and the triage file of the findings the wave takes, an Opus reviewer checks both against the ledger and the plans, the drafter corrects them',
  whenToUse: 'Once per wave, before widen-plan-wave.js, when the close of the wave before did not return the next wave\'s triage. Reads the repository, the ledger and rewrite/plans/widen/; writes only rewrite/plans/widen/wave-N/ORDER.md and rewrite/findings/triage/widen-waveN.json. Pass args {wave, units, state, model_order, candidates?, handed?}.',
  phases: [
    { title: 'Draft', detail: 'the preliminary order file and the triage file', model: 'fable' },
    { title: 'Review', detail: 'both files against the ledger, the master order and the plans of the wave before', model: 'opus' },
    { title: 'Correct', detail: 'the drafter decides every finding and corrects the files', model: 'fable' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const A = args || {}
for (const name of ['wave', 'units', 'state', 'model_order']) {
  if (A[name] === undefined || A[name] === null || A[name] === '') throw new Error(`args.${name} is required`)
}
if (!Array.isArray(A.units) || !A.units.length || A.units.some((u) => !u || !u.key || !u.packages)) throw new Error('args.units must be a non-empty array of {key, packages}')
const WAVE = String(A.wave)
const BEFORE = String(Number(A.wave) - 1)
const DIR = `rewrite/plans/widen/wave-${WAVE}`
const ORDER = `${DIR}/ORDER.md`
const TRIAGE = `rewrite/findings/triage/widen-wave${WAVE}.json`
const KEYS = A.units.map((u) => u.key)
const ITEM = (v) => (typeof v === 'string' ? v : JSON.stringify(v))

const CONTEXT = `Your working directory is the repository at ${ROOT}, on branch rewrite/v1. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin, in its second milestone, the widening: 96 units in seven waves, each built in its own git worktree from a unit plan, reviewed, fixed and landed. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the two files under rewrite/ that you write.

Where things are. The design is rewrite/spec/ (rewrite/spec/README.md; a brief per build package in rewrite/spec/packages/<ID>.md). The widening is ordered in rewrite/plans/widen/ORDER.md; how a wave is planned is rewrite/plans/widen/SCRIPTS.md section 3; each wave has rewrite/plans/widen/wave-<n>/ with its ORDER.md, paths.txt, RESOLUTIONS files, one plan a unit and LAUNCH-NOTES.md. Known problems are in a ledger: rewrite/findings/ledger.json (every finding with its outcome and, where one is assigned, its unit), rewrite/findings/by-package/<ID>.md, the raw findings in rewrite/findings/sources/, the owners in rewrite/findings/triage/ and the outcomes in rewrite/findings/outcomes/ (the owner records of landed units are orchestrator-widen-<key>.json there; those of closed units that have not landed are rewrite/findings/pending/outcomes--orchestrator-widen-<key>.json).

WHERE THE BUILD STANDS, as the orchestrating session gives it (it holds over an older sentence of any file you read): ${A.state}

THE UNITS OF WAVE ${WAVE}, from the master order file: ${JSON.stringify(A.units)}

You write two files and nothing else: ${ORDER} and ${TRIAGE}. Do not write or change anything else under rewrite/ or anything under next/; do not run rewrite/tools/findings.py, gen_packages.py or sections.py --write-index; do not commit, branch, stash or push; never use git to discard or restore files: other people's uncommitted work is in this tree. Do not read rewrite/STATE.md or rewrite/LOG.md whole (each is very large): the state you need is given above. You start no claude session and run no test suite.`

const FILES_SPEC = `FILE 1, ${ORDER}: the preliminary order file of the wave, which its planners read first and which the planning close later rewrites. Your model, section by section and in length (about 8 KB), is the preliminary order file of wave ${BEFORE} as the orchestrating session first wrote it: ${A.model_order} prints it. It has a short head (what the file is, who wrote it, that the close rewrites it), then "## 1. What the planners plan against" and "## 2. Planning groups". Section 1 for this wave says, each as a bullet with the paths a planner opens: the code (the trunk commit and the stack of closed units above it, as given above; which worktree holds the stack's top built out is named by the launch, not by you); what of waves 1 to ${BEFORE} is not on the trunk or the stack and is therefore a promise (name the units of wave ${BEFORE} by state: closed, being built, not cut, and where each one's promises are: its plan's section 3, rewrite/plans/widen/wave-${BEFORE}/ORDER.md sections 6, 8 and 9, and what the built units handed on in rewrite/plans/widen/wave-${BEFORE}/LAUNCH-NOTES.md); the findings (the triage file); the fence (which fenced files this wave's units take over, and what stays closed: read rewrite/plans/widen/wave-${BEFORE}/ORDER.md section 1 and rewrite/plans/widen/SHARED-FILES.md and carry the fence forward for this wave's owners); the story-path rule as wave ${BEFORE} states it, which holds; the decisions and platform facts since wave ${BEFORE} was planned (read rewrite/spec/decisions-later-2.md from D41 on and the platform record's newest pages, rewrite/spec/topics/platform-proven-8.md and whatever follows it, and name the items by number; the cap on the shipped plugin's size is an open question with the user and no plan may assume its answer); and how units are built here (carry wave ${BEFORE}'s bullet forward, with what its builds taught and that file records: a unit's measured set in place of the whole suite, cross tests, no real session, the rules of rewrite/plans/widen/wave-${BEFORE}/ORDER.md section 7). Section 2 is the table of planning groups (group, units, what its seam review looks at) and a closing paragraph "Across the groups": cut the wave's ${KEYS.length} units into groups by shared surface, at most seven units a group, three to five groups, so that the units that write or read one surface are planned and reviewed together; say in one sentence a group why its units belong together. If rewrite/plans/widen/wave-${BEFORE}/ORDER.md lists things handed to this wave that no ledger entry carries, add "## 3. Handed to this wave with no ledger entry": one row a thing, with the unit that takes it and where it is written. Paths are abbreviated as rewrite/plans/widen/ORDER.md abbreviates them. Plain present tense, no praise, no history of how the file came to be.

FILE 2, ${TRIAGE}: a JSON array of {"id": "<finding id>", "unit": "<unit key>"}, one entry a finding that a unit of this wave takes; the triage file of the wave before, rewrite/findings/triage/widen-wave${BEFORE}.json, is the model. A finding belongs in it when it is in the ledger, is not fixed or rejected there (or is fixed only in part, with a remainder), and one of these holds: (a) its outcome text, an owner record (landed or pending), a launch note or section 9 of an order file hands it, or a named part of it, to a unit of this wave; (b) its package is built in this wave and by no unit that is still to be built in an earlier wave, and no outcome gives it to another unit; (c) the master order file's row of the unit names it. Method, not a search for words alone: for each unit and each of its packages read rewrite/findings/by-package/<ID>.md, then the ledger entry and its outcome for every candidate; read every pending owner record and every orchestrator-widen-*.json outcome file for a sentence that names a unit of this wave; read rewrite/plans/widen/wave-${BEFORE}/ORDER.md section 9 and LAUNCH-NOTES.md. A finding that a unit of an earlier wave owns and has not built stays with that unit. A finding whose package several waves build goes to the earliest unit that can build the part in question, and you say which part in your return. Never invent an id: a handed-on thing with no ledger entry goes into section 3 of the order file. Each id appears once.`

const DRAFT_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    groups: { type: 'array', items: { type: 'object', properties: { group: { type: 'string' }, units: { type: 'array', items: { type: 'string' } }, why: { type: 'string' } }, required: ['group', 'units', 'why'] } },
    assignments: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, unit: { type: 'string' }, why: { type: 'string' } }, required: ['id', 'unit', 'why'] } },
    handed_without_id: { type: 'array', items: { type: 'string' } },
    left_with_earlier_units: { type: 'array', items: { type: 'string' } },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'groups', 'assignments', 'handed_without_id', 'left_with_earlier_units', 'open_questions'],
}
const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          where: { type: 'string' },
          problem: { type: 'string' },
          proposed_resolution: { type: 'string' },
        },
        required: ['id', 'severity', 'where', 'problem', 'proposed_resolution'],
      },
    },
  },
  required: ['verdict', 'findings'],
}

phase('Draft')
const draft = await agent(
  `You prepare the planning of wave ${WAVE} of the widening. ${CONTEXT}

${FILES_SPEC}

A FIRST SCAN, by the orchestrating session, of the ledger for findings that are not fixed and that name a unit of this wave, carry it as their unit, or belong to a package only this wave builds; each entry is [id, outcome, why it was caught, the unit the ledger holds]. It is a start and it is not checked: confirm, correct or drop each, and find what it missed. ${ITEM(A.candidates || 'none given')}

HANDED ON BY UNITS THAT CLOSED AFTER WAVE ${BEFORE}'S ORDER FILE WAS WRITTEN, as the orchestrating session recorded them; check each against the ledger and put it where the rules above say: ${ITEM(A.handed || 'none given')}

Read first, in this order: rewrite/plans/widen/ORDER.md (sections 1 to 4, 6 and 8: the rows of this wave's units, what each waits for, the critical chains); rewrite/plans/widen/SCRIPTS.md section 3; the model of file 1; rewrite/plans/widen/wave-${BEFORE}/ORDER.md (sections 1, 2, 6, 8 and 9); rewrite/plans/widen/SHARED-FILES.md; the model of file 2. Then do the work of file 2, then write file 1, then check: file 2 parses as a JSON array (python3 -B -c "import json;d=json.load(open('${TRIAGE}'));assert isinstance(d,list) and all(set(e)=={'id','unit'} for e in d);print(len(d))"), every unit in it is one of ${KEYS.join(', ')}, every id is in rewrite/findings/ledger.json, no id twice; python3 -B rewrite/tools/spec_lint.py prints 0 problem(s).

Return the groups, every assignment with one sentence of why, what you left with units of earlier waves and why, the things with no ledger id, and the questions that only the orchestrating session or the user can answer.`,
  { label: `draft:wave-${WAVE}`, phase: 'Draft', model: 'fable', effort: 'xhigh', schema: DRAFT_SCHEMA },
)
if (!draft) throw new Error('the drafter returned nothing')

phase('Review')
const review = await agent(
  `You review the preparation of the planning of wave ${WAVE} of the widening, before any planner reads it. ${CONTEXT}

A Fable drafter wrote the two files to this specification:

${FILES_SPEC}

What it returned: ${JSON.stringify(draft)}

You did not write them and should not trust the account. You change no file: you return findings. Check, by reading the sources yourself:
1. The triage file, entry by entry: is the finding in the ledger, not fixed or rejected (or with a named remainder), and does a source really hand it to that unit? Quote the sentence that does. Then look for what is missing: read rewrite/findings/by-package/<ID>.md for every package of every unit of the wave, every pending owner record (rewrite/findings/pending/outcomes--*.json) and every rewrite/findings/outcomes/orchestrator-widen-*.json for sentences that name a unit of this wave, section 9 of rewrite/plans/widen/wave-${BEFORE}/ORDER.md and its LAUNCH-NOTES.md; a finding that should be in the file and is not is a finding of yours, with the sentence that hands it. A finding given to a unit of this wave that a unit of an earlier wave still owns and will build is one too.
2. The order file's section 1 against the state given above and against rewrite/plans/widen/wave-${BEFORE}/ORDER.md: a unit of wave ${BEFORE} named in the wrong state; a promise pointed at the wrong section; a fenced file given to no owner or to two; a decision or platform item cited by a wrong number or left out; a sentence that assumes an answer to the open question of the plugin's size cap.
3. The planning groups against rewrite/plans/widen/ORDER.md's rows and section 6: two units that write or read one surface in different groups without the "Across the groups" paragraph naming the surface; a group over seven units; a unit of the wave in no group or in two.
4. The form: file 2 parses and holds only {id, unit}; python3 -B rewrite/tools/spec_lint.py prints 0 problem(s); the order file reads as wave ${BEFORE}'s first one did, in plain present tense.
Severity: blocker for what would make a planner plan the wrong thing (a wrong owner of a fenced file, a unit in no group); major for a wrong or missing assignment or a wrong state of a unit; minor for wording. Give each finding an id W${WAVE}P-<n>.`,
  { label: `review:wave-${WAVE}`, phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
)

phase('Correct')
let final = draft
if (review && review.findings && review.findings.length) {
  const corrected = await agent(
    `You wrote the preparation of the planning of wave ${WAVE} of the widening, and an Opus reviewer has read it. ${CONTEXT}

${FILES_SPEC}

What you returned before: ${JSON.stringify(draft)}

The reviewer's findings: ${JSON.stringify(review.findings)}

Decide every finding by reading the source it cites: where it holds, correct the file; where it does not, say why in one sentence. Then run the checks of the two files again (the triage file parses as a JSON array of {id, unit}, every unit is one of ${KEYS.join(', ')}, every id is in rewrite/findings/ledger.json, no id twice; python3 -B rewrite/tools/spec_lint.py prints 0 problem(s)). Return the same fields as before, as the files now stand, and begin the summary with one line a finding: its id, fixed or rejected, and why.`,
    { label: `correct:wave-${WAVE}`, phase: 'Correct', model: 'fable', effort: 'xhigh', schema: DRAFT_SCHEMA },
  )
  if (corrected) final = corrected
}
return { wave: WAVE, order: ORDER, triage: TRIAGE, review: review ? { verdict: review.verdict, findings: review.findings } : null, final }
