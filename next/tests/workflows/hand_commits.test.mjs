// The hand-commit items at the three presented perimeters, in the shipped
// scripts (plan widen/wave-6/hand-commits.md 1.4 row 4, hw::story, ::wave,
// ::release, ::presented). The canned answers are the real gate answers the
// plan's 3.3 promises: `metrics.hand_commits` entries with the patch path.
// Run: node --test tests/workflows/hand_commits.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runWave, gate as waveGate } from './wave_scenario.mjs'
import { runStory, SCENARIOS as STORY_SCENARIOS, unit as storyUnit } from './story_scenario.mjs'

const STORY_CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }]
const storyDelivery = (extra = {}) => ({
  ok: true, error: '', state: 'merged', pr: '', merged_sha: 'm1', detail: '', reviewed_sha: '',
  changed_files: [], diff_patch: '', needs_person: '', hand_items: [], ...extra,
})
import { runVerify } from './verify_scenario.mjs'

const HAND_COMMIT = 'a'.repeat(40)
const HAND_ITEM = 'hand:' + HAND_COMMIT.slice(0, 12)
const HAND_PATCH = `/proj/.factory/local/evidence/W-1/hand.${HAND_COMMIT.slice(0, 12)}.patch`

// Recorded from a real measured `vsdd gate wave` answer (the metrics dump of
// tests/unit/test_hand_commits_gates.py::test_wave_lists_the_teammates_commit,
// 2026-12-05), the hand fields re-pointed at the canned commit.
const waveMetrics = () => ({
  baseline: '',
  checks: {
    build: { exit: 0, passed: true, seconds: 0.001 },
    lint: { exit: 0, passed: true, seconds: 0.002 },
    suite: { exit: 0, failed: 0, passed: true, seconds: 0.089, tests: 8 },
  },
  hand_commits: [{ commit: HAND_COMMIT, author: 'Bob Field <bob@example.test>',
                   subject: 'a hand commit', files: { source: ['tally/x.py'] },
                   patch: HAND_PATCH }],
  hand_more: 0,
  hand_start: 'b0000000000000000000000000000000000000000',
  moved: [],
  round: 1,
  seconds: 0.376,
  skipped: {
    fidelity: 'commands.fidelity is not configured',
    flags: 'flags are off',
    mutation: 'commands.mutation is not configured',
    ui: 'no story of the wave has ui',
  },
})

// The release result's own metrics shape, as verify.js reads it: the
// required checks, the needs and the holdout of the release job, beside
// the three hand keys (hg::release measures the same three).
const releaseMetrics = () => ({
  required: ['baseline'], needs: {}, holdout_batches: [], base: 'b0',
  holdout: { seed: '', contracts: {} },
  hand_commits: [{ commit: HAND_COMMIT, author: 'Bob Field <bob@example.test>',
                   subject: 'a hand commit', files: {},
                   patch: HAND_PATCH }],
  hand_start: 'b0000000000000000000000000000000000000000',
  hand_more: 0,
})

test('hw::wave: the shipped wave.js names the hand item with its patch', async () => {
  const g = waveGate('gw1', { passed: true, metrics: waveMetrics() })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [g],
    review: { 1: { coverage: { 'review-wave': [{ item: HAND_ITEM, state: 'checked', note: '' }] } } },
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  const adversary = (run.calls || []).find(
    (c) => (c.prompt || '').includes('Hand commits to account for'))
  assert.ok(adversary, 'no wave review saw the hand commit')
  assert.match(
    adversary.prompt,
    new RegExp(`Hand commits to account for, each an item with its patch: ` +
               `${HAND_ITEM} at ${HAND_PATCH.replace(/[.]/g, '[.]')}[.]`))
  assert.equal(run.result.verdicts[0].outcome, 'converged')
})

test('hw::wave: an item no reviewer marks checked keeps the wave open', async () => {
  // The `checked` filter is the script's own rule (RT P2): a coverage mark
  // of any other state leaves the item open, and a wave whose hand item no
  // one accounts for does not converge on the pass.
  const g = () => waveGate('gw1', { passed: true, metrics: waveMetrics() })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [g()],
    review: { 1: { coverage: { 'review-wave': [{ item: HAND_ITEM, state: 'skipped', note: '' }] } } },
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  // The pass's verdict, not the close: a skipped mark does not account for
  // the item, so the pass does not converge (the same set by the same rule
  // as the tool, RT P2).
  assert.notEqual(run.result.verdicts[0].outcome, 'converged',
    JSON.stringify(run.result.verdicts))
})

test('hw::story: the shipped story.js names the delivery hand items', async () => {
  const run = await runStory({
    close: STORY_CLOSED('needs_human'),
    deliveries: [storyDelivery({
      state: 'conflict',
      detail: 'a teammate brought a commit in',
      reviewed_sha: 'rv2',
      hand_items: [HAND_ITEM],
    })],
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  const scoped = (run.calls || []).filter((c) => /· review-/.test(c.label || ''))
  const named = scoped.filter((c) => (c.prompt || '').includes(HAND_ITEM))
  assert.ok(named.length, 'no review of the scoped loop named the hand item')
})

test('hw::release: the shipped verify.js names the measured answer\'s items', async () => {
  const measured = (sha) => ({
    passed: true, sha,
    diff_patch: `/p/diff.${sha}.patch`,
    metrics: {
      ...releaseMetrics(),
      required: ['baseline', 'adversarial'], base: 'h0',
    },
  })
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [measured('h1'), measured('h1')],
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  const adversary = (run.calls || []).find(
    (c) => (c.prompt || '').includes('Hand commits to account for'))
  assert.ok(adversary, 'no verify review saw the hand commit')
  assert.ok(adversary.prompt.includes(`${HAND_ITEM} at ${HAND_PATCH}`))
})

test('hw::presented: each presented script names the canned item in a prompt', async () => {
  // HC.PRESENTED is ("story", "wave", "verify"): the same canned hand
  // commit is named by the story's scoped review, by the wave review and by
  // the verify review. `multi` has no shipped script here; its verdict asks
  // for no items (the tool answers none for a workflow outside the tuple,
  // tests/unit/test_hand_commits_items.py::test_items_at_each_presented...).
  const wave = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [waveGate('gw1', { passed: true, metrics: waveMetrics() })],
    review: { 1: { coverage: { 'review-wave': [{ item: HAND_ITEM, state: 'checked', note: '' }] } } },
  })
  assert.equal(wave.error, null, `${wave.error && wave.error.message}`)
  assert.ok((wave.calls || []).some(
    (c) => /· review-/.test(c.label || '') &&
           (c.prompt || '').includes('Hand commits to account for')),
    'wave.js named no hand item')

  const story = await runStory({
    close: STORY_CLOSED('needs_human'),
    deliveries: [storyDelivery({
      state: 'ci_failed', reviewed_sha: 'rv2', hand_items: [HAND_ITEM],
    })],
  })
  assert.equal(story.error, null, `${story.error && story.error.message}`)
  assert.ok((story.calls || []).some(
    (c) => /· review-/.test(c.label || '') && (c.prompt || '').includes(HAND_ITEM)),
    'story.js named no hand item')

  const verify = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [(() => {
      const m = releaseMetrics()
      return { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: m }
    })(), (() => {
      const m = releaseMetrics()
      return { passed: true, sha: 'h1', metrics: m }
    })()],
  })
  assert.equal(verify.error, null, `${verify.error && verify.error.message}`)
  assert.ok((verify.calls || []).some(
    (c) => (c.prompt || '').includes('Hand commits to account for')),
    'verify.js named no hand item')
})
