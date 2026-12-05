// ORCH-256, ORCH-257, ORCH-258: the reviewing steps of feature.js and spec.js carry the
// review data schema (a) ; a wrong coverage shape is refused at the step and no fix round
// runs on it; a reviewer's blocked answer is still taken; the scenario-reviewer's task names
// no review rules its wall denies (d); and the scenarios loop starts at the count the survey
// gave (the rider's script side, ORCH-258). Node built-ins only.

import assert from 'node:assert/strict'
import test from 'node:test'

import { checkResult, SCENARIOS, runFeature } from './feature_scenario.mjs'
import { SCENARIOS as SPEC_SCENARIOS, runSpec } from './spec_scenario.mjs'

// ------------------------------------------------------------------ the wrong shapes

// The four shapes the real run's invalid records took, one per review step of the
// specification loop and one for the scenarios loop.
const WRONG_SHAPES = {
  'review-product-l1-p1': (r) => ({
    ...r,
    data: { ...r.data, coverage: (r.data.coverage || []).map(({ state, ...rest }) => ({ ...rest, status: state })) },
  }),
  'review-architecture-l1-p1': (r) => ({
    ...r,
    data: { ...r.data, coverage: (r.data.coverage || []).map(({ note, ...rest }) => rest) },
  }),
  'review-ux-l1-p1': (r) => ({
    ...r,
    data: { ...r.data, coverage: (r.data.coverage || []).map((one) => one.item) },
  }),
  'review-ui-l1-p1': (r) => {
    const { reviewed_sha, ...rest } = r.data
    return { ...r, data: rest }
  },
  'review-scenarios-l1-p1': (r) => ({
    ...r,
    data: { ...r.data, coverage: (r.data.coverage || []).map(({ state, ...rest }) => ({ ...rest, status: state })) },
  }),
}
// Only the scenarios loop's reviewer answers wrong: the specification loop
// converges, so the run reaches the scenarios loop.
const WRONG_SHAPES_SCENARIOS = { 'review-scenarios-l1-p1': WRONG_SHAPES['review-scenarios-l1-p1'] }
const WRONG_SHAPES_SPECIFICATION = {
  'review-product-l1-p1': WRONG_SHAPES['review-product-l1-p1'],
  'review-architecture-l1-p1': WRONG_SHAPES['review-architecture-l1-p1'],
  'review-ux-l1-p1': WRONG_SHAPES['review-ux-l1-p1'],
  'review-ui-l1-p1': WRONG_SHAPES['review-ui-l1-p1'],
}
const UX_CHECK = checkResult({
  metrics: {
    scope: 'full', part: '', files: 5, warnings: 0, walled: 0,
    items: {
      product: ['.factory/specs/product/BC-1.md'],
      architecture: ['.factory/specs/architecture/A-1.md'],
      ux: ['.factory/specs/ux/U-1.md'],
      scenarios: ['.factory/holdout/HS-001.md'],
    },
  },
})

const isReviewCall = (name) => /^review-(product|architecture|ux|ui|scenarios)-l\d+-p\d+$/.test(name)
const callName = (label) => /^[^·]* · ([^#]*?)(?: #\d+)?$/.exec(label || '')?.[1] || ''
const fixCalls = (run) => (run.calls || []).filter((c) => {
  const name = callName(c.label)
  return name.startsWith('fix-') || name.startsWith('checks-fix')
})

const BLOCKED_STEP = (name) => (r) => ({
  ...r,
  status: 'blocked',
  summary: 'the request file the task names is missing',
  blocked: { kind: 'reviewer_blocked', reason: 'the request file the task names is missing' },
})

test('feature::wrong_shapes_refused_no_fix_round', async () => {
  const run = await runFeature({
    ...SCENARIOS.stdFresh,
    checks: [UX_CHECK],
    steps: WRONG_SHAPES_SPECIFICATION,
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  // No wrong answer was taken: the specification loop ends with no counted
  // pass, no fix round ran on it.
  assert.match(run.result.summary, /no_result/, run.result.summary)
  const specification = run.result.verdicts.find((v) => v.loop === 'specification')
  assert.ok(specification, 'no specification verdict')
  assert.equal(specification.reason, 'no_result', JSON.stringify(specification))
  assert.equal(specification.passes, 1, JSON.stringify(specification))
  assert.equal(fixCalls(run).length, 0, 'a fix round ran on an answer the schema refuses')
})

// Each specification reviewer's own run with one wrong shape, the others
// answering right (ORCH-256 a, part 3): the wrong answer fails the step's
// schema at the agent call — the harness validates it as the platform does —
// and the run ends neither blocked cap nor in a fix round on it.
const WRONG_DATA_SHAPES = {
  'status for state': (data) => ({
    ...data,
    coverage: (data.coverage || []).map(({ state, ...rest }) => ({ ...rest, status: state })),
  }),
  'no note': (data) => ({ ...data, coverage: (data.coverage || []).map(({ note, ...rest }) => rest) }),
  'string entries': (data) => ({ ...data, coverage: (data.coverage || []).map((one) => one.item) }),
  'no reviewed_sha': (data) => {
    const { reviewed_sha, ...rest } = data
    return rest
  },
}
const SPECIFICATION_REVIEWERS = [
  'review-product-l1-p1',
  'review-architecture-l1-p1',
  'review-ux-l1-p1',
  'review-ui-l1-p1',
]

test('feature::each_reviewer_each_wrong_shape_refused', async () => {
  for (const reviewer of SPECIFICATION_REVIEWERS) {
    for (const [why, bend] of Object.entries(WRONG_DATA_SHAPES)) {
      const run = await runFeature({
        ...SCENARIOS.stdFresh,
        checks: [UX_CHECK],
        steps: { [reviewer]: (r) => ({ ...r, data: bend(r.data || {}) }) },
      })
      assert.equal(run.error, null, `${reviewer} ${why}: ${String(run.error && run.error.message)}`)
      assert.deepEqual(run.problems, [], `${reviewer} ${why}: ${run.problems.join('; ')}`)
      // The step holds its answers to the review data schema: the call the
      // run made names the four data keys as required.
      const call = (run.calls || []).find((c) => callName(c.label) === reviewer)
      assert.ok(call, `${reviewer} ${why}: no call of the reviewer ran`)
      const required = call.schema?.properties?.data?.required || []
      assert.deepEqual(
        [...required].sort(),
        ['claim_checks', 'coverage', 'findings', 'reviewed_sha'],
        `${reviewer} ${why}: the step's data schema is not review-data`,
      )
      // The wrong answer failed that schema: no counted pass, no fix round,
      // and the loop did not run to its cap on it.
      const verdict = run.result.verdicts.find((v) => v.loop === 'specification')
      assert.ok(verdict, `${reviewer} ${why}: no specification verdict`)
      assert.equal(verdict.reason, 'no_result', `${reviewer} ${why}: ${JSON.stringify(verdict)}`)
      assert.equal(
        fixCalls(run).length, 0,
        `${reviewer} ${why}: a fix round ran on an answer the schema refuses`,
      )
    }
  }
})

test('feature::scenario_wrong_shape_refused_no_fix_round', async () => {
  const run = await runFeature({
    ...SCENARIOS.stdFresh,
    checks: [UX_CHECK],
    steps: WRONG_SHAPES_SCENARIOS,
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  // The specification loop converged; the scenario-reviewer's wrong answer
  // was refused at the step and the run did not go on to a fix round on it.
  const specification = run.result.verdicts.find((v) => v.loop === 'specification')
  assert.ok(specification, 'no specification verdict')
  assert.equal(specification.outcome, 'converged', JSON.stringify(specification))
  assert.match(run.result.summary, /review-scenarios-l1-p1/, run.result.summary)
  assert.match(run.result.summary, /state/, run.result.summary)
  assert.equal(fixCalls(run).length, 0, 'a fix round ran on an answer the schema refuses')
  // The scenario-reviewer's own step holds its answers to the schema too.
  const scenCall = (run.calls || []).find((c) => callName(c.label) === 'review-scenarios-l1-p1')
  assert.ok(scenCall, 'no scenario-reviewer call ran')
  const scenRequired = scenCall.schema?.properties?.data?.required || []
  assert.deepEqual(
    [...scenRequired].sort(),
    ['claim_checks', 'coverage', 'findings', 'reviewed_sha'],
    "the scenario-reviewer's step data schema is not review-data",
  )
})

test('spec::wrong_shapes_refused_no_fix_round', async () => {
  const run = await runSpec({ ...SPEC_SCENARIOS.fresh, steps: WRONG_SHAPES })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  assert.match(run.result.summary, /no_result/, run.result.summary)
  const specification = run.result.verdicts.find((v) => v.loop === 'specification')
  assert.ok(specification, 'no specification verdict')
  assert.equal(specification.reason, 'no_result', JSON.stringify(specification))
  assert.equal(specification.passes, 1, JSON.stringify(specification))
  assert.equal(fixCalls(run).length, 0, 'a fix round ran on an answer the schema refuses')
})

for (const [name, runner, base] of [
  ['feature', runFeature, () => ({ ...SCENARIOS.stdFresh, steps: { 'review-product-l1-p1': BLOCKED_STEP() } })],
  ['spec', runSpec, () => ({ ...SPEC_SCENARIOS.fresh, steps: { 'review-product-l1-p1': BLOCKED_STEP() } })],
]) {
  test(`${name}::reviewer_blocked_answer_still_taken`, async () => {
    const run = await runner(base())
    assert.equal(run.error, null, String(run.error && run.error.message))
    assert.deepEqual(run.problems, [], run.problems.join('; '))
    // The blocked answer is taken: the run goes on to its close and the
    // decision the reviewer's stop opens.
    const blocked = (run.calls || []).filter((c) => c.result && c.result.status === 'blocked')
    assert.ok(blocked.length >= 1, 'no blocked reviewer answer was taken')
    const verdict = run.result.verdicts.find((v) => v.loop === 'specification')
    assert.ok(verdict, 'no specification verdict')
    assert.equal(verdict.reason, 'reviewer_blocked', JSON.stringify(verdict))
  })
}

// --------------------------------------------------- the scenario-reviewer's opener (d)

const REVIEW_RULES_CONFIG = (c) => ({ ...c, review_rules: 'rr.md' })

for (const [name, runner, base] of [
  ['feature', runFeature, () => ({ ...SCENARIOS.stdFresh, config: REVIEW_RULES_CONFIG })],
  ['spec', runSpec, () => ({ ...SPEC_SCENARIOS.amendment })],
]) {
  test(`${name}::scenario_reviewer_task_names_no_review_rules`, async () => {
    const run = await runner(base())
    assert.equal(run.error, null, String(run.error && run.error.message))
    assert.deepEqual(run.problems, [], run.problems.join('; '))
    let sawScenarioReviewer = false
    let sawOtherReviewer = false
    for (const call of run.calls) {
      if (!isReviewCall(callName(call.label))) continue
      if (call.agentType === 'vsdd-factory:scenario-reviewer') {
        sawScenarioReviewer = true
        assert.doesNotMatch(call.prompt, /Review rules:/, `${call.label}: the scenario-reviewer heard the review rules`)
        assert.ok(!call.prompt.includes('.factory/specs/architecture'), `${call.label}: the scenario-reviewer heard the architecture directory`)
      } else if (call.agentType === 'vsdd-factory:adversary' || call.agentType === 'vsdd-factory:ui-reviewer') {
        sawOtherReviewer = true
        assert.match(call.prompt, /Review rules: rr\.md/, `${call.label}: the review rules line is missing`)
      }
    }
    assert.ok(sawScenarioReviewer, 'no scenario-reviewer call in the run')
    assert.ok(sawOtherReviewer, 'no adversary or ui-reviewer call in the run')
  })
}

// ------------------------------------------------- the scenarios loop starts at the count

test('feature::scenarios_loop_starts_at_the_count_the_survey_gave', async () => {
  const frame = { request: 'CR-1', amendment: false, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md', scenario_rounds_used: 2 }
  const run = await runFeature({
    ...SCENARIOS.stdFresh,
    config: (c) => ({ ...c, frame: { ...(c.frame || {}), ...frame } }),
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  // The scenarios loop starts at the count the survey gave: its first pass is
  // the cap's last, and a converged pass reads rounds_used 2 + 1.
  const scenarios = run.result.verdicts.find((v) => v.loop === 'scenarios')
  assert.ok(scenarios, 'no scenarios verdict')
  assert.equal(scenarios.outcome, 'converged', JSON.stringify(scenarios))
  assert.equal(scenarios.rounds_used, 3, JSON.stringify(scenarios))
})

test('feature::scenarios_at_cap_makes_no_pass_and_closes', async () => {
  // fix-review-data-C1-4: the rider's at-cap path. The survey's count is at
  // the cap: the loop makes no pass, no scenario-reviewer is called, the
  // scenarios verdict is blocked cap with passes 0, and the run closes with
  // the checkpoint (the script's own verdict is what the close judges).
  const frame = { request: 'CR-1', amendment: false, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md', scenario_rounds_used: 3 }
  const run = await runFeature({
    ...SCENARIOS.stdFresh,
    config: (c) => ({ ...c, frame: { ...(c.frame || {}), ...frame } }),
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  assert.ok(
    !(run.calls || []).some((c) => c.agentType === 'vsdd-factory:scenario-reviewer'),
    'a scenario-reviewer ran although the survey gave the cap',
  )
  const scenarios = run.result.verdicts.find((v) => v.loop === 'scenarios')
  assert.ok(scenarios, 'no scenarios verdict')
  assert.equal(scenarios.outcome, 'blocked', JSON.stringify(scenarios))
  assert.equal(scenarios.reason, 'cap', JSON.stringify(scenarios))
  assert.equal(scenarios.passes, 0, JSON.stringify(scenarios))
  assert.equal(scenarios.rounds_used, 3, JSON.stringify(scenarios))
  assert.ok((run.calls || []).some((c) => /close/.test(String(c.label))), 'the run never called its close')
  // The close is called with the script's own verdict and the checkpoint
  // answers for the person: the run's status is the checkpoint's.
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  assert.match(run.result.summary, /checkpoint opens the decision/)
})
