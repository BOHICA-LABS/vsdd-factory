// The delivery on a team, in the shipped story.js (plan team-delivery-a 3.6):
// a delivery that answers `queued` ends the run `partial`, opens no decision,
// and carries the summary that names the pull request and the remedy. Run:
//   node --test tests/workflows/team_delivery.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { validateValue } from './harness.mjs'
import { unit, finding, SCENARIOS, runStory } from './story_scenario.mjs'

const DELIVERY = (extra = {}) => ({
  ok: true, error: '', state: 'merged', pr: '', merged_sha: 'm1', detail: '', reviewed_sha: 'rv1',
  changed_files: [], diff_patch: '', needs_person: '', ...extra,
})

const CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'workflow' }, sync: null, not_pushed: [], uncommitted: [] }]

test('queued ends the run partial with no decision and the story summary', async () => {
  const run = await runStory({
    close: CLOSED('partial'),
    deliveries: [DELIVERY({
      state: 'queued',
      pr: 'https://example/pr/9',
      reviewed_sha: 'rv1',
      detail: 'the host accepted https://example/pr/9 and has not merged it: run the story again',
    })],
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  assert.deepEqual(run.problems, [], `the contract failed:\n${run.problems.join('\n')}`)
  assert.equal(run.result.status, 'partial')
  assert.equal(
    run.result.summary,
    "Story S-1.01's pull request merges by itself at the host: https://example/pr/9. Run the story again to adopt the merge.",
  )
  // No decision opened: the close is asked with no --outcome (nothing failed),
  // and the canned close answers no decisions for the story.
  const close = run.calls.filter((c) => (c.label || '').includes('close'))[0]
  assert.ok(close, 'the run was never closed')
  assert.ok(!close.prompt.includes('--outcome'), 'a queued run closed with --outcome')
  const decisions = run.result.decisions || []
  assert.deepEqual(decisions.filter((d) => d.kind === 'merge'), [], 'a queued run opened a merge decision')
  // the next name the checkpoint answers is the workflow's (promise 3 to
  // proof-drivers): a run that ends partial over a queued delivery leaves
  // the story with the workflow as its next, never 'done'
  assert.equal(run.result.next.kind, 'workflow')
})

test('the queued state rides in the shipped delivery schema', async () => {
  // The scenario table's awaitingMerge case keeps its word; the shipped
  // schema literal in story.js accepts queued because S_DELIVERY is stamped
  // from the same source the fixtures walk.
  const run = await runStory(SCENARIOS.awaitingMerge)
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  assert.equal(run.result.status, 'needs_human')
})

test('the delivery answer with queued passes the shipped schema shape', async () => {
  // Re-run the harness's own validation of a queued answer through the
  // scenario's relaying: one finding is reviewed before the queued answer,
  // so the run covers the whole shape the script reads.
  const run = await runStory({
    close: CLOSED('partial'),
    deliveries: [
      DELIVERY({ state: 'queued', pr: 'https://example/pr/9', reviewed_sha: 'rv1', detail: 'd' }),
    ],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  assert.deepEqual(run.problems, [], `the contract failed:\n${run.problems.join('\n')}`)
  assert.equal(run.result.status, 'partial')
})
