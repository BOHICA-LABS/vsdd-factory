// The amendment run's play in the script's stand-in harness (ORCH-1492,
// round co-final-product-285, ruling U1-5): the survey's answer is the
// scenario's, the agents are stubs, and what the play shows is the
// dispatches — the change analysis and the evolve tasks of an amendment run
// are handed the amendment's own sentence, and the review loop is played.
// What the stand-ins cannot show is named in the round's report, not
// asserted here: the stores, the specification lock and the wave's next
// review are the unit tests' and the real legs'. Node built-ins only:
// node --test tests/workflows/feature_amendment.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { SCENARIOS, checkResult, contract, runFeature } from './feature_scenario.mjs'

// The amendment run as the cured survey answers it: the frame's request
// names the active amendment request, the amendment mark stands, and done
// holds none of the stages the two pages name for an amendment — so the
// script owes and plays them.
const amendmentPlay = {
  ...SCENARIOS.amendRun,
  config: (c) => ({ ...c, frame: { request: 'CR-2', amendment: true, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md' } }),
  // The change brings one service to clone and one reference to port from,
  // so all four of the architect's steps run (ORCH-204), and a user-visible
  // surface, so the ux-designer's step runs.
  deltaExtra: { ui: true },
  steps: { 'evolve-architecture': (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'] } }) },
  checks: [checkResult()],
  close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the amended set' }], next: { kind: 'human' } }],
}

// The leg's symptom, kept as the script's own contract: a survey answer
// that names every stage done dispatches no agent at all — the cure is the
// survey's one rule, and the script reads the answer it is given.
const amendmentAllDone = {
  ...amendmentPlay,
  done: ['delta', 'evolve', 'evolve-architecture', 'evolve-properties', 'evolve-clones', 'evolve-port', 'evolve-scenarios', 'evolve-ux', 'checks', 'review'],
}

const stepCalls = (run) => (run.calls || []).filter((c) => c.result && c.result.step && c.result.step.workflow === 'feature')

test('amendment::the_reopened_stages_play_with_the_amendment_sentence', async () => {
  const run = await runFeature({ ...amendmentPlay })
  assert.equal(run.error, null, run.error && run.error.message)
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  const res = run.result
  assert.equal(res.status, 'needs_human', res.summary)
  assert.equal(res.route, 'standard', 'a run that holds the amendment is standard, with no call (CL-R1)')

  const steps = stepCalls(run)
  const names = steps.map((c) => c.result.step.name)
  for (const stage of ['delta', 'evolve', 'evolve-architecture', 'evolve-properties', 'evolve-clones', 'evolve-port', 'evolve-scenarios', 'evolve-ux']) {
    assert.ok(names.includes(stage), `${stage} is dispatched (got ${names.join(', ')})`)
  }
  assert.ok(names.some((n) => /^review-/.test(n)), `the review loop is dispatched (got ${names.join(', ')})`)
  // The change analysis and the evolve tasks are dispatched with the
  // amendment's sentence beside the request's, never in its place.
  for (const stage of ['delta', 'evolve']) {
    const call = steps.find((c) => c.result.step.name === stage)
    assert.match(call.prompt, /Change request CR-2\. /, `${stage}: the request's sentence`)
    assert.match(call.prompt, /Amendment requests, if any, are the change requests under /, `${stage}: the amendment's requests sentence`)
    assert.match(call.prompt, /This run amends an approved specification: change what the brief and the direction ask;/, `${stage}: the amendment's mark sentence`)
  }
  // The stage after the analysis is handed its path (the delta task writes
  // the analysis; the evolve stage reads it).
  assert.match(steps.find((c) => c.result.step.name === 'evolve').prompt,
    /The change analysis is at /, 'evolve: the analysis\'s path')
  // The review loop is played, and the unit's reviewers name the request at
  // its path: a reviewer of an amended specification judges it against what
  // was asked. (The scenario loop's reviewer rides its own opener.)
  const reviewers = steps.filter((c) => /^review-/.test(c.result.step.name) && c.result.step.subject === '')
  assert.ok(reviewers.length > 0, 'the review loop plays')
  for (const call of reviewers) {
    assert.match(call.prompt, /The change request is at \S*\/\.factory\/requests\/CR-2\.md\./, call.result.step.name)
  }
  // The specification set is written by the planner roles alone: the
  // dispatched writers of the set are the evolve stage's planners.
  const writers = new Set(steps.map((c) => c.agentType))
  for (const agent of writers) {
    assert.match(agent, /^vsdd-factory:(architect|product-owner|ux-designer|clerk|adversary|scenario-reviewer|ui-reviewer)$/, `${agent} is a planner or a reading role`)
  }
  // The close is the amendment's own: the checkpoint opens the decision.
  assert.match(res.summary, /The amended specification is reviewed/)
})

test('amendment::a_survey_answer_that_names_every_stage_done_dispatches_no_agent', async () => {
  const run = await runFeature({ ...amendmentAllDone })
  assert.equal(run.error, null, run.error && run.error.message)
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  const agents = stepCalls(run)
  assert.deepEqual(agents.map((c) => c.result.step.name), [], 'no stage step plays (the close relay aside)')
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  assert.match(run.result.summary, /The amended specification is reviewed/)
})

test('amendment::contract, on both amendment scenarios', async () => {
  for (const scenario of [amendmentPlay, amendmentAllDone]) {
    const run = await runFeature({ ...scenario })
    assert.equal(run.error, null, run.error && run.error.message)
    assert.deepEqual(run.problems, [], run.problems.join('; '))
  }
})
