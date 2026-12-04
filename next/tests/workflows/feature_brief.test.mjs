// The feature workflow's brief questions (ORCH-236, with the rider ORCH-237), over the
// scenario harness: the survey's `config.frame.brief` decides what the opener says; every
// task of the review loop names the cycle's change request and the change analysis; Q names
// the cycle's own request beside the amendment's requests sentence, never instead of it.
// Node built-ins only; run with the workflow tests: node --test tests/workflows/feature_brief.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import {
  OPENER, OPENER_NO_BRIEF, BRIEF_PATH, NO_BRIEF_SENTENCE, runFeature, routeResult, checkResult,
} from './feature_scenario.mjs'

const body = (c) => (c.prompt || '').split('\n').slice(1).join('\n')
const tasks = (run) => (run.calls || []).filter((c) => c.result && c.result.step && c.result.step.workflow === 'feature')
const named = (run, re) => tasks(run).filter((c) => re.test(c.result.step.name))

// The measured shape (the run of the finding): a standard-route feature cycle the survey
// marks as holding the amendment, its own change request CR-001, on a project whose
// specification an ingest recovered.
const closeNeedsHuman = [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the delta packet' }], next: { kind: 'human' } }]
const BRIEF_FRAME = { request: 'CR-001', amendment: true, baseline: 'ingest', brief: BRIEF_PATH }
const NO_BRIEF_FRAME = { request: 'CR-001', amendment: true, baseline: 'ingest' }

test('brief::absent: no task names brief.md; the opener says what stands in its place', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    config: (c) => ({ ...c, frame: { ...NO_BRIEF_FRAME } }),
    close: closeNeedsHuman,
  })
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  const every = tasks(run)
  assert.ok(every.length > 0, 'the run dispatched steps')
  // No task of the run names the brief the project does not have.
  for (const c of every) {
    assert.ok(!body(c).includes('brief.md'), `the task names no absent brief: ${c.result.step.name}`)
    assert.ok(body(c).includes(NO_BRIEF_SENTENCE), `the task says there is no brief: ${c.result.step.name}`)
    // Clause 2's amendment sentence on a project without a brief: the
    // request and the direction are what is judged against, never the brief.
    assert.ok(body(c).includes('change what the request and the direction ask'),
      `${c.result.step.name}: the amendment names the request`)
    assert.ok(!body(c).includes('change what the brief'),
      `${c.result.step.name}: the amendment names no absent brief`)
  }
  // The ruled opener, word for word (the frame's frame without the key).
  assert.ok(every.some((c) => body(c).includes(OPENER_NO_BRIEF)), 'the no-brief opener, word for word')
})

test('brief::review-loop: every task of the review loop names the request and the analysis', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    config: (c) => ({ ...c, frame: { ...NO_BRIEF_FRAME } }),
    close: closeNeedsHuman,
  })
  const reviewers = named(run, /^review-(product|architecture|ux|ui)-l\d+-p\d+$/)
  assert.ok(reviewers.length > 0, 'the review loop ran')
  for (const c of reviewers) {
    const text = body(c)
    assert.ok(text.includes('Change request CR-001.'), `${c.result.step.name}: the request`)
    assert.ok(text.includes('The change analysis is at /proj/.factory/cycles/c-1/units/feature.json.'),
      `${c.result.step.name}: the analysis`)
  }
})

test('brief::request-path: the review loop names the change request at its path', async () => {
  // The measured shape of the confirmed gap (fix-feature-brief-C1-1): a run
  // the survey does not mark — the first run of every standard-route cycle —
  // whose reviewer has no shell and reads paths as given. An id alone reads
  // as a reference to no file.
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    config: (c) => ({ ...c, frame: { request: 'CR-001', amendment: false, baseline: 'ingest', brief: '' } }),
    close: closeNeedsHuman,
  })
  const reviewers = named(run, /^review-(product|architecture|ux|ui)-l\d+-p\d+$/)
  assert.ok(reviewers.length > 0, 'the review loop ran')
  for (const c of reviewers) {
    assert.ok(body(c).includes('The change request is at /proj/.factory/requests/CR-001.md.'),
      `${c.result.step.name}: the request at its path`)
  }
})

test('brief::present: with a brief every drafting, evolve and review task names it, the request and the analysis', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    config: (c) => ({ ...c, frame: { ...BRIEF_FRAME } }),
    close: closeNeedsHuman,
  })
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  const stages = tasks(run).filter((c) =>
    /^(delta|evolve|story-draft|readiness|review-(product|architecture|ux|ui)-l\d+-p\d+|fix-)/.test(c.result.step.name))
  assert.ok(stages.length > 0, 'the run dispatched the ruled stages')
  for (const c of stages) {
    const text = body(c)
    assert.ok(text.includes(`the brief at ${BRIEF_PATH}`), `${c.result.step.name}: the brief`)
    assert.ok(text.includes('Change request CR-001.'), `${c.result.step.name}: the request`)
    // Clause 2's amendment sentence on a project with a brief: the brief and
    // the direction.
    assert.ok(text.includes('change what the brief and the direction ask'),
      `${c.result.step.name}: the amendment names the brief`)
    // The change analysis is named after `delta` wrote it (plan 3.3): the
    // delta task itself opens with the request alone.
    const after = c.result.step.name !== 'delta'
    assert.ok(!after || text.includes('The change analysis is at /proj/.factory/cycles/c-1/units/feature.json.'),
      `${c.result.step.name}: the analysis`)
  }
  assert.ok(tasks(run).some((c) => body(c).includes(OPENER)), 'the opener with the brief, word for word')
  assert.ok(tasks(run).every((c) => !body(c).includes(NO_BRIEF_SENTENCE)), 'no no-brief sentence on a project with one')
})

test('brief::rider: the request\'s sentence stands beside the amendment\'s, in every task', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    config: (c) => ({ ...c, frame: { ...BRIEF_FRAME } }),
    close: closeNeedsHuman,
  })
  const stages = tasks(run).filter((c) =>
    /^(delta|evolve|review-(product|architecture|ux|ui)-l\d+-p\d+|scenarios-check)/.test(c.result.step.name))
  assert.ok(stages.length > 0, 'the run dispatched the ruled stages')
  for (const c of stages) {
    const text = body(c)
    assert.ok(text.includes('Change request CR-001.'), `${c.result.step.name}: the cycle's own request`)
    assert.ok(text.includes('Amendment requests, if any, are the change requests under /proj/.factory/requests'),
      `${c.result.step.name}: the amendment's sentence beside it`)
  }
})

test('brief::amend-no-request: a run sent with amend and no request keeps the amendment\'s sentence', async () => {
  const run = await runFeature({
    args: { request: 'r', amend: true },
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    config: (c) => ({ ...c, frame: { amendment: true, baseline: 'v1.2.0', brief: BRIEF_PATH } }),
    close: closeNeedsHuman,
  })
  const stages = tasks(run).filter((c) => /^(delta|evolve)/.test(c.result.step.name))
  assert.ok(stages.length > 0, 'the run dispatched steps')
  for (const c of stages) {
    const text = body(c)
    assert.ok(text.includes('Amendment requests, if any, are the change requests under /proj/.factory/requests'),
      `${c.result.step.name}: the amendment's sentence`)
    assert.ok(!text.includes('Change request .'), `${c.result.step.name}: no empty change request`)
  }

  // The sharper case (WR-wf-feature-C1-1): amend given and the survey marked
  // none — Q still opens with the amendment's sentence, never the empty
  // 'Change request .'.
  const unmarked = await runFeature({
    args: { request: 'r', amend: true },
    config: (c) => ({ ...c, frame: { amendment: false, baseline: 'v1.2.0', brief: BRIEF_PATH } }),
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: '' } }],
  })
  const opened = tasks(unmarked).filter((c) => /^delta$/.test(c.result.step.name))
  assert.ok(opened.length > 0, 'the unmarked amend run dispatched delta')
  for (const c of opened) {
    const text = body(c)
    assert.ok(text.startsWith('Amendment requests, if any, are the change requests under /proj/.factory/requests'),
      'the amendment\'s sentence opens the task')
    assert.ok(!text.includes('Change request .'), 'no empty change request')
  }
})

test('brief::lost-key: a frame without the key is read as no brief', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    // No `brief` key at all: the frame the shipped tool always fills, lost.
    config: (c) => ({ ...c, frame: { request: 'CR-1', amendment: false, baseline: 'v1.2.0' } }),
    close: closeNeedsHuman,
  })
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  for (const c of tasks(run)) {
    assert.ok(!body(c).includes('brief.md'), `the lost key names no brief: ${c.result.step.name}`)
    assert.ok(body(c).includes(NO_BRIEF_SENTENCE), `the lost key says there is none: ${c.result.step.name}`)
  }
})
