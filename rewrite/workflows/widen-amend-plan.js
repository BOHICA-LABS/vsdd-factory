export const meta = {
  name: 'vsdd-1-0-widen-amend-plan',
  description: 'Widening: amend the plan of a built unit before a further fix round changes its shape: a Fable planner writes the amendment from the orchestrating session\'s ruling and the code as built, an Opus reviewer checks it against the code and by measurement, the planner corrects it',
  whenToUse: 'When two fix rounds have left a class open in a guard or wall rule and the orchestrating session rules a change of shape. Reads the unit\'s worktree and the repository; writes one file, the amendment, in the main checkout. Pass args {key, worktree, plan, amendment, about, ruling, measured?, open_findings, read_first?}.',
  phases: [
    { title: 'Amend', detail: 'the amendment, from the ruling and the code as built', model: 'fable' },
    { title: 'Review', detail: 'the amendment against the code, by reading and by measurement', model: 'opus' },
    { title: 'Correct', detail: 'the planner decides every finding and corrects the amendment', model: 'fable' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const U = '/Users/jmagady/dev2/vsdd-factory-units'
const A = args || {}
for (const name of ['key', 'worktree', 'plan', 'amendment', 'about', 'ruling', 'open_findings']) {
  if (A[name] === undefined || A[name] === null || A[name] === '') throw new Error(`args.${name} is required`)
}
if (A.worktree !== `${U}/${A.key}`) throw new Error(`args.worktree must be ${U}/${A.key}`)
if (!/^rewrite\/plans\/widen\/wave-[0-9]+\/[a-z0-9-]+-amendment(-[0-9]+)?\.md$/.test(A.amendment)) throw new Error('args.amendment must be rewrite/plans/widen/wave-<n>/<key>-amendment[-<n>].md')
const KEY = A.key
const WT = A.worktree
const FILE = `${ROOT}/${A.amendment}`
const ITEM = (v) => (typeof v === 'string' ? v : JSON.stringify(v))
const READ_FIRST = A.read_first === undefined ? [] : Array.isArray(A.read_first) ? A.read_first : [A.read_first]

const CONTEXT = `This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin, in its second milestone, the widening: each unit is built in its own git worktree from a unit plan by a Sonnet builder, reviewed and confirmed by Opus, and landed. The repository is ${ROOT} (the main checkout, branch rewrite/v1); the unit ${KEY} is built in the worktree ${WT}, which holds its code as built, replayed onto the units below it. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the one file you write.

THE UNIT AND WHY ITS PLAN IS AMENDED: ${A.about}

THE ORCHESTRATING SESSION'S RULING, which the amendment turns into a plan a Sonnet fixer can build from without asking anything: ${A.ruling}

WHAT THE ORCHESTRATING SESSION MEASURED, through the real hook entry, before it ruled: ${ITEM(A.measured || 'nothing beyond what the ruling says')}

THE FINDINGS OPEN AFTER THE UNIT'S SECOND CONFIRMATION, which the changed shape must close or hand on by name: ${ITEM(A.open_findings)}

Where things are. The unit's plan is ${A.plan} (read it in the worktree: ${WT}/${A.plan}); the form of a unit plan and the sixteen kinds of defect it exists to prevent are rewrite/plans/widen/UNIT-TEMPLATE.md; the rule for files many units touch is rewrite/plans/widen/SHARED-FILES.md; the wave's order file and paths.txt are beside the plan (paths.txt is read in the main checkout: ${ROOT}/rewrite/plans/widen/). The design is rewrite/spec/. The code is under ${WT}/next/. To measure, run the real hook through the tests' own helpers from ${WT}/next with: PYTHONPATH=plugins/vsdd-factory/py uv run --no-sync python -B -m pytest -q -p no:cacheprovider -s <a probe file of your own>, the probe file in a directory your own mktemp -d call printed; never write in the worktree, never run uv without --no-sync, never install anything, import the plugin's code only with python -B.${READ_FIRST.length ? ' Read first: ' + READ_FIRST.join('; ') + '.' : ''}

You write one file and nothing else: ${FILE}. Do not write or change anything in ${WT} or in any other worktree under ${U}, anything under next/ or rewrite/spec/ of the main checkout, or any other file under rewrite/; do not run rewrite/tools/findings.py, gen_packages.py or sections.py --write-index; do not commit, branch, stash or push; never use git to discard or restore files. Remove a scratch directory only by the exact path your own mktemp -d call printed. Stop only a process whose PID your own command printed. You start no claude session.`

const SPEC = `THE AMENDMENT is a short plan (6 to 12 KB), in the unit template's manner, that holds over the unit's plan where the two differ. Its sections: (1) What changes and why, in ten lines: the shape that goes and the shape that comes. (2) Files: each function, table row, test and spec sentence that is removed, by file and name as the worktree holds it; each that is added or changed, with its signature, its one home, and the file it lives in; each file outside the unit's lines of paths.txt that the change needs, named as a hunk with its reason and the statements it may touch (and which other unit holds a hunk in the same file, so that the two do not meet). (3) The behaviour, as a table a test can be written from: for each kind of call and caller, the verdict and its code, and where the verdict comes from. (4) The acceptance tests, each with the break that must fail it; where the ruling asks for a differential, say how its cases are generated, how many there are, what is compared, and what is exempt and why. (5) The limit: the sentence or sentences the unit's spec page states, and which stated limit of another rule it now shares by a link in place of a list of its own. (6) What each open finding becomes: closed by the change (and by which test), moot because its code is gone, or handed on by name with the owner. (7) Facts measured for this amendment, with the command and what it printed. (8) Open questions that only the orchestrating session or the user can answer; none is left that a fixer would have to decide. Plain present tense; no praise; no history of how the plan came to be; every name checked against the code in the worktree.`

const DRAFT_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    removed: { type: 'array', items: { type: 'string' } },
    added: { type: 'array', items: { type: 'string' } },
    hunks_outside_the_lines: { type: 'array', items: { type: 'object', properties: { path: { type: 'string' }, reason: { type: 'string' } }, required: ['path', 'reason'] } },
    findings: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, becomes: { type: 'string' } }, required: ['id', 'becomes'] } },
    measured: { type: 'array', items: { type: 'string' } },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'removed', 'added', 'hunks_outside_the_lines', 'findings', 'measured', 'open_questions'],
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

phase('Amend')
const draft = await agent(
  `You amend the plan of one unit of the widening. ${CONTEXT}

${SPEC}

Work in this order: read the unit's plan and its spec pages; read the code the ruling names, as built, whole; measure what you need to be sure of (each claim of the amendment about what a rule answers is one you saw the real hook answer); then write the amendment; then read it once more against the code, name by name. Return what goes, what comes, every hunk outside the unit's lines, what each open finding becomes, what you measured, and the questions left.`,
  { label: `amend:${KEY}`, phase: 'Amend', model: 'fable', effort: 'xhigh', schema: DRAFT_SCHEMA },
)
if (!draft) throw new Error('the planner returned nothing')

phase('Review')
const review = await agent(
  `You review an amendment to the plan of one unit of the widening, before a fixer builds from it. ${CONTEXT}

A Fable planner wrote ${FILE} to this specification:

${SPEC}

What it returned: ${JSON.stringify(draft)}

You did not write it and should not trust the account. You change no file: you return findings. Check, by reading the code in the worktree and by measuring through the real hook where a claim can be measured:
1. Does the changed shape do what the ruling asks, and nothing the ruling does not ask? Is any verdict of the behaviour table wrong for the code as it would stand, for any caller? Try to find a call that the amendment's shape lets through and the ruling means to refuse, and one it refuses that ordinary use needs; measure the nearest thing you can on the tree as built and say what you measured.
2. Is every name, signature and file of sections 2 and 3 true of the worktree? Is a function removed that something else still calls? Is a hunk outside the unit's lines missing from the list, or one listed that another unit's hunk meets?
3. Can a Sonnet fixer build from it without deciding anything? Name each place where it would have to choose.
4. Does each acceptance test fail on its break as stated; is the differential's exemption list closed and justified; does any test pin a count or a listing that a later unit adds to?
5. Is every open finding accounted for, and is 'moot' true (the code it names is really gone)?
Severity: blocker for a shape that leaks or that blocks ordinary use; major for a wrong name, a missing hunk or a decision left to the fixer; minor for wording. Give each finding an id AM-${KEY}-<n>.`,
  { label: `review:${KEY}`, phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
)

phase('Correct')
let final = draft
if (review && review.findings && review.findings.length) {
  const corrected = await agent(
    `You wrote an amendment to the plan of one unit of the widening, and an Opus reviewer has read it against the code. ${CONTEXT}

${SPEC}

What you returned before: ${JSON.stringify(draft)}

The reviewer's findings: ${JSON.stringify(review.findings)}

Decide every finding by reading the code it cites and, where it rests on a measurement, by measuring again: where it holds, correct ${FILE}; where it does not, say why in one sentence. Return the same fields as before, as the amendment now stands, and begin the summary with one line a finding: its id, fixed or rejected, and why.`,
    { label: `correct:${KEY}`, phase: 'Correct', model: 'fable', effort: 'xhigh', schema: DRAFT_SCHEMA },
  )
  if (corrected) final = corrected
}
return { key: KEY, amendment: A.amendment, review: review ? { verdict: review.verdict, findings: review.findings } : null, final }
