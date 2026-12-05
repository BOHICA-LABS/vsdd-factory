// The plan workflow's owner routing at the schedule's fix loop (ORCH-482): a
// schedule finding goes to its owner. The plan gate's P-SCEN:uncovered finding
// names the product-owner, so it reaches a product-owner step with the method
// holdout-scenarios, and the story-writer is sent only for the findings it can
// cure; a finding whose owner has no fix step in the plan run (the
// F-*:unmeasured findings' architect) ends the loop without spending a round.
// The cap still counts 2 rounds; at the cap the close says what stood, and when
// every fix step answered done one reporting step asks the first open finding's
// owner for the blocked word, so the checkpoint opens its decision and a person
// is asked once. Run: node --test tests/workflows/plan_owner.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runPlan, gate, finding, psenFinding, psenGate } from './plan_scenario.mjs'

const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2] || c.label)
const agentCalls = (run, name) => (run.calls || []).filter((c) => c.agentType === `vsdd-factory:${name}`)
const clerkCalls = (run) => agentCalls(run, 'clerk')

const assertResultShape = (t, run) => {
  assert.equal(run.error, null, `${t}: ${run.error && run.error.stack || run.error}`)
  assert.deepEqual(run.problems, [], `${t}: contract problems`)
  assert.ok(typeof run.result.summary === 'string' && run.result.summary.length <= 600, `${t}: summary length`)
}

const rStatus = (run) => run.result.status

const BLOCKED_CLOSE = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }]
const DONE_CLOSE = [{ ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }]

// ---------------------------------------------------------------------------

test('po-routed: a P-SCEN finding reaches a product-owner step, and no story-writer step is sent for it', async () => {
  const run = await runPlan({
    close: DONE_CLOSE,
    schedules: [psenGate(), gate(2)],
  })
  assertResultShape('po-routed', run)
  // The product-owner's step, the method holdout-scenarios, the row's own name.
  const po = agentCalls(run, 'product-owner')
  assert.equal(po.length, 1, 'one product-owner step ran')
  assert.match(po[0].label, / · schedule-scenarios-1 #/)
  assert.match(po[0].prompt, /^Method: holdout-scenarios\./m)
  // The step's brief names the wave's fault and the holdout directory, and no
  // story text beyond the findings' ids.
  assert.match(po[0].prompt, /P-SCEN:uncovered/)
  assert.match(po[0].prompt, /\.factory\/holdout/)
  // The finding carries the wave's uncovered contracts by id into the brief,
  // the ids the gate's sentence named (ORCH-482's part (e)).
  assert.match(po[0].prompt, /BC-1\.01\.003/)
  // The closing carries the surveyed cycle: gate spec refuses with "add --cycle
  // <id>" when several cycles are open (ORCH-482's fix-plan-owner-C1-2), as the
  // spec and feature runs' own scenario closings do.
  assert.match(po[0].prompt, /Finish by running: vsdd -C \/proj gate spec --only scenarios --cycle C-1 --wait 540 --json/)
  // No story-writer fix step ran for a finding the story-writer cannot cure.
  assert.deepEqual(namesOf(run).filter((n) => /^schedule-fix-\d+$/.test(n)), [])
  // The measure passed on the second relay: the review ran, the run closed done.
  assert.deepEqual(namesOf(run).filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2'])
  assert.ok(namesOf(run).includes('review-adversary-l1-p1'))
  assert.equal(rStatus(run), 'done')
})

test('both-owners: one fix round holds the product-owner step first, then the story-writer step, then one measure', async () => {
  const mixed = psenGate()
  mixed.findings = [psenFinding('W-04'), finding({ key: 'code:bad-story' }), finding({ key: 'code:bad-two' })]
  mixed.failures = ['P-SCEN:uncovered: the wave W-04 has no hidden scenario', 'P-FORM: a story is a placeholder']
  const run = await runPlan({
    close: DONE_CLOSE,
    schedules: [mixed, gate(2)],
  })
  assertResultShape('both-owners', run)
  const names = namesOf(run)
  // Round 1: both owners' steps, the product-owner's first, one measure.
  const atScen = names.indexOf('schedule-scenarios-1')
  const atFix = names.indexOf('schedule-fix-1')
  const atMeasure = names.indexOf('schedule-2')
  assert.ok(atScen >= 0, 'the product-owner step ran')
  assert.ok(atFix > atScen, `the product-owner step ran first (scenarios at ${atScen}, fix at ${atFix})`)
  assert.ok(atMeasure > atFix, 'one measure followed both steps')
  // One round, one measure: no second round and no second measure of it.
  assert.deepEqual(names.filter((n) => /^schedule-scenarios-\d+$/.test(n)), ['schedule-scenarios-1'])
  assert.deepEqual(names.filter((n) => /^schedule-fix-\d+$/.test(n)), ['schedule-fix-1'])
  assert.equal(rStatus(run), 'done')
})

test('cap-rounds: the cap still counts 2 rounds when both owners are sent every round', async () => {
  const mixed = () => {
    const g = psenGate()
    g.findings = [psenFinding('W-04'), finding({ key: 'code:bad-story' }), finding({ key: 'code:bad-two' })]
    return g
  }
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: [mixed(), mixed(), mixed()],
  })
  assertResultShape('cap-rounds', run)
  const names = namesOf(run)
  // Two rounds, each with both owners' steps and one measure.
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2', 'schedule-3'])
  assert.deepEqual(names.filter((n) => /^schedule-scenarios-\d+$/.test(n)), ['schedule-scenarios-1', 'schedule-scenarios-2'])
  assert.deepEqual(names.filter((n) => /^schedule-fix-\d+$/.test(n)), ['schedule-fix-1', 'schedule-fix-2'])
  assert.equal(agentCalls(run, 'adversary').length, 0, 'no review after the cap')
  assert.equal(rStatus(run), 'blocked')
})

test('review-path: the review\'s fix reaches the same owners', async () => {
  const run = await runPlan({
    close: DONE_CLOSE,
    schedules: [gate(1), psenGate(), gate(2)],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })] },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:r1', resolution: 'fixed', commit: 'c1' } ] },
  })
  assertResultShape('review-path', run)
  const names = namesOf(run)
  const atReview = names.indexOf('review-adversary-l1-p1')
  // The review's re-measure failed with the P-SCEN finding: the fix loop of
  // the review routed it to the product-owner, by the same step names.
  assert.ok(names.indexOf('schedule-scenarios-1') > atReview, 'the review path reached the product-owner')
  assert.match(agentCalls(run, 'product-owner')[0].prompt, /^Method: holdout-scenarios\./m)
  assert.deepEqual(names.filter((n) => /^schedule-fix-\d+$/.test(n)), [], 'no story-writer step for the P-SCEN finding')
  assert.equal(rStatus(run), 'done')
  assert.equal(run.result.verdicts[0].outcome, 'converged')
})

test('cap-close: the last fix step returns blocked naming the finding and its owner, the close word stays blocked', async () => {
  const blockedLast = {
    close: BLOCKED_CLOSE,
    schedules: [psenGate(1), psenGate(2), psenGate(3)],
    steps: {
      'schedule-scenarios-2': (r) => ({
        ...r, status: 'blocked', head: '', gates: [],
        summary: 'the gap stands; the stories cannot move',
        blocked: { kind: 'spec_gap', reason: 'the wave W-04 has no hidden scenario' },
      }),
    },
  }
  const run = await runPlan(blockedLast)
  assertResultShape('cap-close', run)
  assert.equal(rStatus(run), 'blocked')
  // The close is asked with the script's word: blocked, never failed.
  const lastClose = clerkCalls(run)[clerkCalls(run).length - 1]
  assert.doesNotMatch(lastClose.prompt, /--outcome failed/)
  // The run's reason names what stood: the step's own summary, which names no
  // finding, beside the open findings by key and owner, which the script adds.
  assert.match(run.result.summary, /the gap stands; the stories cannot move/)
  assert.match(run.result.summary, /P-SCEN:uncovered:\.factory\/holdout:W-04 \(owner product-owner\)/)
  // The last round's step was asked, in its brief, to return the blocked word
  // naming the finding and its owner (the checkpoint opens its decision).
  const lastPo = agentCalls(run, 'product-owner').at(-1)
  assert.match(lastPo.prompt, /spec_gap/)
  assert.match(lastPo.prompt, /P-SCEN:uncovered/)
  assert.match(lastPo.prompt, /product-owner/)
  assert.match(lastPo.prompt, /second and last fix round/)
})

// The real checkpoint's answer for a run whose records hold the report step's
// blocked record (kind spec_gap): the decision spec-gap.plan is open and the
// next move is the person's. Measured through `vsdd checkpoint plan --json` in
// tests/unit/test_fix_plan_owner.py; the shape here follows that measure and
// the typed S_CLOSE schema.
const REAL_BLOCKED_CLOSE = [{
  ok: true, error: '', status: 'blocked', progress: false,
  decisions: [{ id: 'spec-gap.plan', kind: 'spec-gap', summary: 'the wave W-04 still has no hidden scenario after 2 fix rounds' }],
  sync: null, not_pushed: [], uncommitted: [], next: { kind: 'human' },
}]

test('cap-summary: even a run whose last step answers done names the finding and its owner at the cap', async () => {
  const run = await runPlan({
    close: REAL_BLOCKED_CLOSE,
    schedules: [psenGate(1), psenGate(2), psenGate(3)],
  })
  assertResultShape('cap-summary', run)
  assert.equal(rStatus(run), 'blocked')
  assert.match(run.result.summary, /The plan gate still fails after 2 fix rounds/)
  assert.match(run.result.summary, /P-SCEN:uncovered:\.factory\/holdout:W-04 \(owner product-owner\)/)
  // The close's answer rides whole: the decision opened and the person is asked.
  assert.deepEqual(run.result.decisions.map((d) => d.id), ['spec-gap.plan'])
  assert.deepEqual(run.result.next, { kind: 'human' })
})

test('cap-report: at the cap with every fix step done, one reporting step asks the first open finding\'s owner for the blocked word', async () => {
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: [psenGate(1), psenGate(2), psenGate(3)],
  })
  assertResultShape('cap-report', run)
  const names = namesOf(run)
  // Two fix rounds ran; no third.
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2', 'schedule-3'])
  assert.deepEqual(names.filter((n) => /^schedule-scenarios-\d+$/.test(n)), ['schedule-scenarios-1', 'schedule-scenarios-2'])
  // One reporting step, to the first open finding's owner, named for the records.
  assert.deepEqual(names.filter((n) => /^schedule-report-/.test(n)), ['schedule-report-product-owner'])
  const report = agentCalls(run, 'product-owner').find((c) => / · schedule-report-product-owner #/.test(c.label))
  assert.ok(report, 'the reporting step ran on the product-owner')
  // Its brief says what stood and asks for the blocked word, kind spec_gap,
  // naming the open findings by key and owner, and no other work.
  assert.match(report.prompt, /The plan gate still fails after 2 fix rounds/)
  assert.match(report.prompt, /spec_gap/)
  assert.match(report.prompt, /P-SCEN:uncovered[^\n]*\(owner product-owner\)/)
  assert.match(report.prompt, /No other work is asked/)
  // The run still ends blocked, its reason naming what stood.
  assert.equal(rStatus(run), 'blocked')
  assert.match(run.result.summary, /P-SCEN:uncovered:\.factory\/holdout:W-04 \(owner product-owner\)/)
})

test('architect-stranded: a finding whose owner has no fix step ends the loop at once, without spending a round', async () => {
  const stranded = psenGate(1)
  stranded.findings = [finding({ key: 'F-REQUIRE:unmeasured:x', owner: 'architect' })]
  stranded.failures = ['F-REQUIRE:unmeasured:x the flag row is unmeasured']
  const run = await runPlan({ close: BLOCKED_CLOSE, schedules: [stranded] })
  assertResultShape('architect-stranded', run)
  const names = namesOf(run)
  // No round spent: the measure ran once and the loop ended.
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1'])
  assert.deepEqual(names.filter((n) => /^(schedule-fix|schedule-scenarios)-/.test(n)), [])
  // The report goes to the owner the gate named.
  assert.deepEqual(names.filter((n) => /^schedule-report-/.test(n)), ['schedule-report-architect'])
  const report = agentCalls(run, 'architect').find((c) => / · schedule-report-architect #/.test(c.label))
  assert.ok(report, 'the reporting step ran on the architect')
  assert.match(report.prompt, /spec_gap/)
  // The close names the finding and its owner.
  assert.match(run.result.summary, /F-REQUIRE:unmeasured:x \(owner architect\)/)
  assert.equal(rStatus(run), 'blocked')
})

test('resume-names: a resumed run names its schedule steps the same', async () => {
  const failing = { close: DONE_CLOSE, schedules: [psenGate(), psenGate(), gate(2)] }
  const fresh = await runPlan(failing)
  const resumed = await runPlan({ ...failing, survey: (s) => ({ ...s, done: ['outline'] }) })
  assertResultShape('resume-fresh', fresh)
  assertResultShape('resume-resumed', resumed)
  // The schedule-stage names from the first schedule relay on, so the outline
  // step the resumed run repeats stands outside the comparison.
  const from = (run) => namesOf(run).indexOf('schedule-1')
  const freshNames = namesOf(fresh).slice(from(fresh))
  const resumedNames = namesOf(resumed).slice(from(resumed))
  assert.deepEqual(resumedNames, freshNames)
  assert.ok(freshNames.includes('schedule-scenarios-1'), 'the fresh run had a fix to name')
})
