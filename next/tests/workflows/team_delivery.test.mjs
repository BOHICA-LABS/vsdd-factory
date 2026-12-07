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
  changed_files: [], diff_patch: '', needs_person: '', hand_items: [], ...extra,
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

// ------------------------------------------- part B: the hand items (RT P2) --

import { CLOSED as WAVE_CLOSED, SCENARIOS as WAVE_SCENARIOS, gate as waveGate, runWave } from './wave_scenario.mjs'
import { runVerify, VERIFY_FILE, UNIVERSAL, SCENARIOS as VERIFY_SCENARIOS } from './verify_scenario.mjs'

const HAND_COMMIT = 'a'.repeat(40)
const HAND_ITEM = 'hand:' + HAND_COMMIT.slice(0, 12)

test('tw::arrived: the scoped loop reviews the hand items the delivery named', async () => {
  // The delivery answers conflict and names its item; the shipped script
  // gives it to the scoped review beside the flag items (P2), and the
  // reviewer that marks it checked converges the loop.
  const run = await runStory({
    close: CLOSED('needs_human'),
    deliveries: [DELIVERY({
      state: 'conflict',
      detail: 'a teammate brought a commit in',
      reviewed_sha: 'rv2',
      hand_items: [HAND_ITEM],
    })],
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  const scoped = run.calls.filter((c) => /· review-/.test(c.label || ''))
  const named = scoped.filter((c) => c.prompt.includes(HAND_ITEM))
  assert.ok(named.length, 'no review of the scoped loop named the hand item')
})

const gateEntryGreenFlags = (items, sha) => {
  const g = { ok: true, gate: 'green', subject: 'S-1.01', passed: true, sha,
              evidence: 'e', failures: [], diff_patch: 'patch-g1', test_output: 'log-g1' }
  g.metrics = { flags: { review_items: items } }
  return g
}

test('tw::arrived: takeGreen keeps the hand items beside the flag items', async () => {
  // The green answer names the flag items the next pass reviews (RT P2, B5):
  // takeGreen keeps every hand item the seed already carried, so the pass
  // that follows the green accounts for the hand item beside the flag item.
  const FLAG = 'flag-on:k'
  const run = await runStory({
    unit: unit({ review_items: [HAND_ITEM] }),
    close: CLOSED('done'),
    coverage: { 'review-adversary-l1-p1': [{ item: FLAG, state: 'checked', note: 'ok' },
                                           { item: HAND_ITEM, state: 'checked', note: 'ok' }] },
    steps: {
      implement: (r) => ({
        ...r, gates: [gateEntryGreenFlags([FLAG], r.head)],
      }),
    },
  })
  assert.equal(run.error, null, `${run.error && run.error.message}`)
  const review = run.calls.find((c) => (c.prompt || '').includes('Account for each of'))
  assert.ok(review, 'no review ran')
  assert.ok(review.prompt.includes(FLAG), 'the green\'s flag item is not reviewed')
  assert.ok(review.prompt.includes(HAND_ITEM),
            `the hand item fell out of the review after takeGreen: ${review.prompt.match(/Account for each of: [^.]*\./)}`)
})

test('tw::wave: the pending stop names the holder, and the next is a person\'s', async () => {
  const pendingGate = waveGate('gw1', {
    passed: false, pending: ['S-1.02'], findings: [],
    metrics: { moved: [], elsewhere: [{ story: 'S-1.02', holder: 'clone-b', at: 'at-1' }] },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }], gate: [pendingGate], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary, /S-1\.02 \(held by clone-b\)/)
  assert.equal(run.result.next.kind, 'human')
  assert.deepEqual(run.result.next.args.stories, ['S-1.02'])
})

test('tw::wave: a pending story whose claim does not read is named in the gate\'s words', async () => {
  // WR-team-delivery-3: a claim file that does not read is listed in the
  // gate's metrics.elsewhere with an empty holder; the summary a person
  // reads names it as the gate's error does, never `(held by )`.
  const pendingGate = waveGate('gw1', {
    passed: false, pending: ['S-1.02'], findings: [],
    metrics: { moved: [], elsewhere: [{ story: 'S-1.02', holder: '', at: '' }] },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }], gate: [pendingGate], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.equal(run.result.summary,
    'Stories not yet delivered: S-1.02 (held by a claim that does not read). Run /vsdd-factory:wave W-1 again.')
  assert.equal(run.result.next.kind, 'human')
  assert.deepEqual(run.result.next.args.stories, ['S-1.02'])
})

test('tw::wave: a pending stop with no holder reads as the base\'s summary', async () => {
  const pendingGate = waveGate('gw1', { passed: false, pending: ['S-1.02'], findings: [] })
  const run = await runWave({
    units: [{ id: 'S-1.01' }], gate: [pendingGate], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.match(run.result.summary, /^Stories not yet delivered: S-1\.02\. Run \/vsdd-factory:wave W-1 again\.$/)
})

// ORCH-597 part (2): a fix story this wave's rounds admitted, named in the survey's
// config.frame.fix_stories ([{id, decision}], surveys/wave.py frame_config, S3's key), whose unit
// still waits on a person leaves the gate nothing to measure. The stand-in close answers what the
// real checkpoint answers for an open wave whose run recorded nothing: `partial`.
const FIX_WAITS = { kind: 'blocked', decision: 'blocked.S-1.03', open: true }
const fixFrame = (...entries) => ({ frame: { wave: 'W-1', fix_stories: entries } })
const gateCalls = (run) => (run.calls || []).filter((c) => /gate wave/.test(String(c.prompt).split('\n').pop()))
// The clerk lines the wave's close is asked with, the last line of each call's
// prompt (as verify.test.mjs's CLERK_LINES): the close's own command line.
const closeLines = (run) => (run.calls || []).map((c) => String(c.prompt).split('\n').pop()).filter((l) => / checkpoint wave /.test(l))
const shapeOf = (run) => (run.calls || []).map((c) => [c.agentType, c.label, String(c.prompt).split('\n').pop()])

test('tw::wave: a fix story of the wave\'s rounds that waits on a person: no gate, no round, blocked', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            { id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'], blocked: FIX_WAITS }],
    config: fixFrame({ id: 'S-1.03', decision: 'blocked.S-1.03' }),
    gate: [waveGate('gw1')], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(gateCalls(run), [], 'the gate was measured while the fix story waits')
  assert.deepEqual(run.started, [], 'a waiting fix story was started')
  assert.equal(run.result.verdicts.length, 0, 'a gate loop ran')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'Wave W-1 measured nothing: the fix story S-1.03 waits on blocked.S-1.03.')
  assert.deepEqual(run.result.decisions.map((d) => [d.id, d.kind]), [['blocked.S-1.03', 'blocked']])
  const closes = run.calls.filter((c) => /checkpoint wave/.test(String(c.prompt).split('\n').pop()))
  assert.equal(closes.length, 1)
  assert.ok(!closes[0].prompt.includes('--outcome'), 'the stop closed with --outcome')
})

test('tw::wave: a fix story of the wave\'s rounds that could run is started, and the gate is measured', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            { id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'] }],
    config: fixFrame({ id: 'S-1.03', decision: '' }),
    gate: [waveGate('gw1')],
  })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(run.started, ['S-1.03'])
  assert.equal(gateCalls(run).length, 1)
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.summary, 'Wave W-1 passed its gate after 1 round(s).')
})

test('tw::wave: no fix story of the wave\'s rounds, or a member that waits: the run is as before', async () => {
  // SCENARIOS.plain call for call, with no frame key, an empty list, and a listed fix story
  // that is not among the units (delivered or gone).
  const base = await runWave(WAVE_SCENARIOS.plain)
  assert.equal(base.result.status, 'done')
  for (const config of [fixFrame(), fixFrame({ id: 'S-9.99', decision: 'blocked.S-9.99' })]) {
    const run = await runWave({ ...WAVE_SCENARIOS.plain, config })
    assert.deepEqual(shapeOf(run), shapeOf(base), JSON.stringify(config))
    // each run's objects are of its own context: compared as the JSON they print
    assert.deepEqual(JSON.parse(JSON.stringify(run.result)), JSON.parse(JSON.stringify(base.result)), JSON.stringify(config))
  }
  // A plan member that waits on its own decision does not hold the wave: not started, the gate
  // is measured (its --settle moves the member), the run goes on (wave.md, open decisions).
  const member = await runWave({
    units: [{ id: 'S-1.01' }, { id: 'S-1.02', blocked: { kind: 'blocked', decision: 'blocked.S-1.02', open: true } }],
    config: fixFrame(),
    gate: [waveGate('gw1')],
  })
  assert.equal(member.error, null, String(member.error))
  assert.deepEqual(member.started, ['S-1.01'])
  assert.equal(gateCalls(member).length, 1)
  assert.equal(member.result.status, 'done')
})

test('tw::wave: one fix story waits and one could run: the runnable one is started, then the run ends blocked before the gate', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'], blocked: FIX_WAITS },
            { id: 'S-1.04', kind: 'fix', fixes: ['code:integration:w1'] }],
    config: fixFrame({ id: 'S-1.03', decision: 'blocked.S-1.03' }, { id: 'S-1.04', decision: '' }),
    gate: [waveGate('gw1')], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(run.started, ['S-1.04'])
  assert.deepEqual(gateCalls(run), [], 'the gate was measured while a fix story waits')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /the fix story S-1\.03 waits on blocked\.S-1\.03/)
  assert.doesNotMatch(run.result.summary, /S-1\.04/)
  assert.deepEqual(run.result.decisions.map((d) => d.id), ['blocked.S-1.03'])
})

// widen-team-delivery-r1-C2-2: the stop's own branches, each reached here.
test('tw::wave: the unit\'s own decision is named when it differs from the frame\'s', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            { id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'],
              blocked: { kind: 'blocked', decision: 'blocked.S-9.09', open: true } }],
    config: fixFrame({ id: 'S-1.03', decision: 'blocked.S-1.03' }),
    gate: [waveGate('gw1')], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /waits on blocked\.S-9\.09/, run.result.summary)
  assert.deepEqual(run.result.decisions.map((d) => [d.id, d.kind]),
                   [['blocked.S-9.09', 'blocked']], run.result.decisions)
})

test('tw::wave: a waiting fix story with no decision reads its conflict and adds no decision', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            { id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'],
              blocked: { kind: 'conflict', decision: '', open: true } }],
    config: fixFrame({ id: 'S-1.03', decision: '' }),
    gate: [waveGate('gw1')], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'Wave W-1 measured nothing: the fix story S-1.03 waits on its conflict.')
  assert.deepEqual(gateCalls(run), [], 'the gate was measured while the fix story waits')
  assert.deepEqual(run.result.decisions, [], 'a conflict with no decision named a decision')
})

test('tw::wave: a decision the checkpoint already named is not doubled', async () => {
  const close = [{ ...WAVE_CLOSED('partial')[0],
                   decisions: [{ id: 'blocked.S-1.03', kind: 'blocked', summary: 'the checkpoint named it' }] }]
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            { id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'], blocked: FIX_WAITS }],
    config: fixFrame({ id: 'S-1.03', decision: 'blocked.S-1.03' }),
    gate: [waveGate('gw1')], close,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.deepEqual(run.result.decisions.map((d) => d.id), ['blocked.S-1.03'],
                   'the checkpoint\'s decision stands once')
  assert.equal(run.result.decisions.filter((d) => d.id === 'blocked.S-1.03').length, 1)
})

test('tw::wave: sixteen waiting fix stories hold eight decisions at most, under the result bound', async () => {
  const ids = Array.from({ length: 16 }, (_, k) => `S-2.${String(k + 1).padStart(2, '0')}`)
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            ...ids.map((id) => ({ id, kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'],
                                  blocked: { kind: 'blocked', decision: `blocked.${id}`, open: true } }))],
    config: fixFrame(...ids.map((id) => ({ id, decision: `blocked.${id}` }))),
    gate: [waveGate('gw1')], close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.equal(ids.length, 16)
  assert.ok(run.result.decisions.length <= 8, `decisions: ${run.result.decisions.length}`)
  assert.ok(JSON.stringify(run.result).length < 2000,
            `the result is ${JSON.stringify(run.result).length} bytes`)
})

test('tw::wave: a survey answer that lost fix_stories is asked once more; a refusal ends on its own error', async () => {
  // ORCH-597: the script reads config.frame.fix_stories, and the plain S_SURVEY cannot see the
  // key's loss -- so the script holds it: a yes answer without the key is asked for once more,
  // and when it is lost twice the run fails and names the key. A refusal prints config.frame {}
  // and is never asked for the key: it ends on its own error, as any refusal's does.
  const surveyCalls = (run) => (run.calls || []).filter((c) => /survey wave/.test(String(c.prompt).split('\n').pop()))
  let asked = 0
  const run = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' },
            { id: 'S-1.03', kind: 'fix', fixes: ['spec-fidelity:S-1.01:readme'], blocked: FIX_WAITS }],
    config: fixFrame({ id: 'S-1.03', decision: 'blocked.S-1.03' }),
    gate: [waveGate('gw1')], close: WAVE_CLOSED('partial'),
    surveyOverride: (base) => {
      asked++
      if (asked === 1) {
        const lost = { ...base, config: { ...base.config, frame: { ...base.config.frame } } }
        delete lost.config.frame.fix_stories
        return lost
      }
      return base
    },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(surveyCalls(run).length, 2, 'the survey was not asked again for the lost key')
  assert.deepEqual(gateCalls(run), [], 'the gate was measured while the fix story waits')
  assert.equal(run.result.verdicts.length, 0, 'a gate loop ran')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'Wave W-1 measured nothing: the fix story S-1.03 waits on blocked.S-1.03.')
  assert.deepEqual(run.result.decisions.map((d) => [d.id, d.kind]), [['blocked.S-1.03', 'blocked']])

  const refused = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' }],
    config: fixFrame(),
    gate: [waveGate('gw1')],
    surveyOverride: (base) => ({ ...base, ok: false, error: 'the survey refused the call',
                                 config: { ...base.config, frame: {} } }),
  })
  assert.equal(refused.error, null, String(refused.error))
  assert.equal(surveyCalls(refused).length, 1, 'a refusal was asked again for the key')
  assert.match(refused.result.summary, /the survey refused the call/)
  assert.ok(!/fix_stories/.test(refused.result.summary), refused.result.summary)

  // widen-team-delivery-r2-C2-1: the key lost on both answers is the failed
  // end that names it -- the lost-twice line is reached (the break takes it
  // out and the run answers as if the key did not matter), no gate is
  // measured, and the close is asked with --outcome failed.
  let lostAsked = 0
  const lostTwice = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' }],
    config: fixFrame(),
    gate: [waveGate('gw1')],
    close: WAVE_CLOSED('failed'),
    surveyOverride: (base) => {
      lostAsked++
      const lost = { ...base, config: { ...base.config, frame: { ...base.config.frame } } }
      delete lost.config.frame.fix_stories
      return lost
    },
  })
  assert.equal(lostTwice.error, null, String(lostTwice.error))
  assert.equal(lostAsked, 2, 'the survey was not asked exactly twice')
  assert.equal(surveyCalls(lostTwice).length, 2, 'the survey was not asked once more')
  assert.deepEqual(gateCalls(lostTwice), [], 'the gate was measured over a lost key')
  assert.equal(lostTwice.result.status, 'failed', lostTwice.result.summary)
  assert.equal(lostTwice.result.summary, 'The clerk\'s relay lost config.frame.fix_stories.')
  // The status alone pins nothing (C1-1): the canned close answers 'failed'
  // itself, and end() takes the checkpoint's word as the run's, so a broken
  // end word still reads failed here. The close the end asks is pinned in its
  // own command line: a failed end asks it with --outcome failed.
  assert.equal(closeLines(lostTwice).filter((l) => l.includes('--outcome failed')).length, 1,
               'the failed end did not ask the close with --outcome failed')

  // The second answer a refusal: two survey calls, the run fails on the
  // refusal's own error, never on the key's (the `if (!s.ok) return end`
  // line after the second askSurvey).
  let refusedSecondAsked = 0
  const refusedSecond = await runWave({
    units: [{ id: 'S-1.01', position: 'delivered' }],
    config: fixFrame(),
    gate: [waveGate('gw1')],
    close: WAVE_CLOSED('failed'),
    surveyOverride: (base) => {
      refusedSecondAsked++
      if (refusedSecondAsked === 1) {
        const lost = { ...base, config: { ...base.config, frame: { ...base.config.frame } } }
        delete lost.config.frame.fix_stories
        return lost
      }
      return { ...base, ok: false, error: 'the survey refused the call',
               config: { ...base.config, frame: {} } }
    },
  })
  assert.equal(refusedSecond.error, null, String(refusedSecond.error))
  assert.equal(refusedSecondAsked, 2, 'the survey was not asked exactly twice')
  assert.equal(surveyCalls(refusedSecond).length, 2, 'the survey was not asked once more')
  assert.equal(refusedSecond.result.status, 'failed', refusedSecond.result.summary)
  assert.match(refusedSecond.result.summary, /the survey refused the call/)
  assert.ok(!/fix_stories/.test(refusedSecond.result.summary), refusedSecond.result.summary)
  // As in the lost-twice world: the close the refusal's end asks carries
  // --outcome failed, whatever word the canned close answers (C1-1).
  assert.equal(closeLines(refusedSecond).filter((l) => l.includes('--outcome failed')).length, 1,
               'the refusal end did not ask the close with --outcome failed')
})

test('tw::hand: the wave review names the hand commits with their patches,', +
     ' and the overflow item keeps the pass open', async () => {
  const handGate = (sha) => waveGate('gw' + sha, {
    passed: true, sha,
    metrics: {
      required: ['baseline'], needs: {}, holdout_batches: [], base: 'b0',
      holdout: { seed: '', contracts: {} },
      hand_commits: [{ commit: HAND_COMMIT, author: 'Ann <a@example.com>',
                       subject: 'made by hand', files: {},
                       patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
      hand_more: 1,
    },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [handGate('h1'), handGate('h2'), handGate('h3')],
    close: WAVE_CLOSED('partial'),
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  const adversary = run.calls.find((c) => (c.prompt || '').includes('Hand commits to account for'))
  assert.ok(adversary, 'no wave adversary review ran')
  assert.match(adversary.prompt,
    new RegExp(`Hand commits to account for, each an item with its patch: ${HAND_ITEM} at hand[.]${HAND_COMMIT.slice(0, 12)}[.]patch[.]`))
  // The items are enumerated by the Account-for-each-of list too, in place
  // of `nothing` (RT P2, B5): the prompt never says `nothing` while a hand
  // item stands.
  assert.match(adversary.prompt, new RegExp(`Account for each of: ${HAND_ITEM}[.]`))
  // The pass keeps open the item no reviewer record marks checked — the
  // overflow item no reviewer can mark — so the wave does not converge on
  // the first pass and answers for a person at the cap: the review ran on
  // every one of the three passes the canned gates serve.
  assert.notEqual(run.result.status, 'done')
  // the unchecked item and the overflow hold the pass open to the cap: the
  // adversary reviewed in every pass the three gate answers served
  const rounds = run.calls.filter((c) => (c.prompt || '').includes('Account for each of'))
  assert.equal(rounds.length, 2, `the cap was not reached: ${rounds.length} review passes`)
})

test('tw::hand: a reviewer that marks the item checked converges the pass', async () => {
  // The same world with the overflow at zero and one reviewer record that
  // marks the hand item checked in the first pass: the pass's
  // coverage_missing is empty, the wave converges on the first pass, and
  // the close carries the run (P2: only checked accounts for one).
  const handGate = (sha) => waveGate('gw' + sha, {
    passed: true, sha,
    metrics: {
      required: ['baseline'], needs: {}, holdout_batches: [], base: 'b0',
      holdout: { seed: '', contracts: {} },
      hand_commits: [{ commit: HAND_COMMIT, author: 'Ann <a@example.com>',
                       subject: 'made by hand', files: {},
                       patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
      hand_more: 0,
    },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [handGate('h1')],
    close: WAVE_CLOSED('partial'),
    review: { 1: { coverage: { 'review-wave': [{ item: HAND_ITEM, state: 'checked', note: 'read it' }] } } },
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  const gatesAsked = run.calls.filter((c) => (c.prompt || '').includes('gate wave'))
  assert.equal(gatesAsked.length, 1, `the pass did not converge on the checked item: ${gatesAsked.length} gate answers consumed`)
  assert.equal(run.result.status, 'partial')
  // the pass's verdict converged with no uncovered item (P2: the checked
  // record accounts for it) — the signal a broken checked filter erases
  const verdict = (run.result.verdicts || [{}]).at(-1)
  assert.equal(verdict.outcome, 'converged', JSON.stringify(run.result.verdicts))
  assert.deepEqual(verdict.coverage_missing || [], [])
})

test('tw::hand: an unchecked item keeps the pass open while a gate remains', async () => {
  // No reviewer record marks the hand item checked (the record reads
  // `skipped`, a state the review-data schema answers): the pass does not
  // converge (P2). Were the coverage wiped, the pass would converge on the
  // first pass and the run would close with the canned partial.
  const handGate = (sha) => waveGate('gw' + sha, {
    passed: true, sha,
    metrics: {
      required: ['baseline'], needs: {}, holdout_batches: [], base: 'b0',
      holdout: { seed: '', contracts: {} },
      hand_commits: [{ commit: HAND_COMMIT, author: 'Ann <a@example.com>',
                       subject: 'made by hand', files: {},
                       patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
      hand_more: 0,
    },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [handGate('h1')],
    close: WAVE_CLOSED('partial'),
    review: { 1: { coverage: { 'review-wave': [{ item: HAND_ITEM, state: 'skipped', note: 'skimmed' }] } } },
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  // the item stood unchecked, so the pass was held open and the review ran
  // again (a wiped coverage would have converged on the first pass); the
  // run's verdict answers not converged (WR-team-delivery-7)
  const rounds = run.calls.filter((c) => (c.prompt || '').includes('Account for each of'))
  assert.ok(rounds.length >= 2, `the pass did not stay open: ${rounds.length} review passes`)
  const verdict = (run.result.verdicts || [{}]).at(-1)
  assert.notEqual(verdict.outcome, 'converged', JSON.stringify(run.result.verdicts))
})

test('tw::hand: hand_more 1 keeps the pass open over every checked item', async () => {
  // The overflow item no reviewer can mark (RT P2): with hand_more 1 the
  // pass stays open even though the one listed item is marked checked.
  const handGate = (sha) => waveGate('gw' + sha, {
    passed: true, sha,
    metrics: {
      required: ['baseline'], needs: {}, holdout_batches: [], base: 'b0',
      holdout: { seed: '', contracts: {} },
      hand_commits: [{ commit: HAND_COMMIT, author: 'Ann <a@example.com>',
                       subject: 'made by hand', files: {},
                       patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
      hand_more: 1,
    },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [handGate('h1')],
    close: WAVE_CLOSED('partial'),
    review: { 1: { coverage: { 'review-wave': [{ item: HAND_ITEM, state: 'checked', note: 'read it' }] } } },
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  const rounds = run.calls.filter((c) => (c.prompt || '').includes('Account for each of'))
  assert.ok(rounds.length >= 2, `hand_more 1 did not hold the pass open: ${rounds.length} review passes`)
  // the pass never converges while the overflow item stands (P2) — the
  // signal a dropped hand:more concat erases
  const verdict = (run.result.verdicts || [{}]).at(-1)
  assert.notEqual(verdict.outcome, 'converged', JSON.stringify(run.result.verdicts))
})

test('tw::verify: the measured answer\'s hand commits are the pass\'s uncovered items', async () => {
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch',
        metrics: { required: ['baseline', 'adversarial'],
                   needs: { security: false, ui: false }, holdout_batches: [],
                   base: 'h0', holdout: { seed: '', contracts: {} },
                   hand_commits: [{ commit: HAND_COMMIT, author: 'Bob <b@example.com>',
                                    subject: 'made by hand', files: {},
                                    patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
                   hand_more: 0 } },
      { passed: true, sha: 'h1',
        metrics: { required: ['baseline', 'adversarial'],
                   needs: { security: false, ui: false }, holdout_batches: [],
                   base: 'h0', holdout: { seed: '', contracts: {} },
                   hand_commits: [{ commit: HAND_COMMIT, author: 'Bob <b@example.com>',
                                    subject: 'made by hand', files: {},
                                    patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
                   hand_more: 0 } },
    ],
    close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [],
              next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }],
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  const adversary = run.calls.find((c) => (c.prompt || '').includes('Hand commits to account for'))
  assert.ok(adversary, 'no adversary review ran')
  assert.match(adversary.prompt, new RegExp(HAND_ITEM))
  // The items are enumerated by the Account-for-each-of list, in place of
  // `nothing` (RT P2, B6), and the Account-for list never reads `nothing`
  // while a hand item stands.
  assert.ok(!/Account for each of: nothing[.]/.test(adversary.prompt), adversary.prompt)
  // The stub's reviewers mark nothing checked: the pass keeps the item open
  // (P2: only checked accounts for one) — the run never converges to `done`
  // while a hand item stands unchecked, and the verdict's coverage_missing
  // names the item (WR-team-delivery-11).
  assert.notEqual(run.result.status, 'done', run.result.status)
  const verdict = (run.result.verdicts || [{}])[0]
  assert.notEqual(verdict.outcome, 'converged', JSON.stringify(run.result.verdicts))
  assert.ok((verdict.coverage_missing || []).includes(HAND_ITEM),
            JSON.stringify(run.result.verdicts))
})

test('tw::verify: a reviewer that marks the item checked converges the pass,', +
     ' and hand_more 1 keeps it open', async () => {
  // The same world with the pass's adversary record marking the item
  // checked: coverage_missing is empty, the pass converges on the first
  // pass (P2). With the overflow at one the same record is not enough: the
  // overflow item no reviewer can mark holds the pass open.
  const measured = (more) => ({
    passed: true, sha: 'h1', diff_patch: '/p/d.patch',
    metrics: { required: ['baseline', 'adversarial'],
               needs: { security: false, ui: false }, holdout_batches: [],
               base: 'h0', holdout: { seed: '', contracts: {} },
               hand_commits: [{ commit: HAND_COMMIT, author: 'Bob <b@example.com>',
                                subject: 'made by hand', files: {},
                                patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
               hand_more: more },
  })
  const world = (more) => ({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [measured(more), measured(more)],
    close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [],
              next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }],
    steps: {
      'review-adversary-l1-p1': (base) => ({
        ...base, data: { ...base.data,
                         coverage: [{ item: HAND_ITEM, state: 'checked', note: 'read it' }] },
      }),
    },
  })
  const run = await runVerify(world(0))
  assert.equal(run.error, null, String(run.error && run.error.message))
  const verdict = (run.result.verdicts || [{}])[0]
  assert.equal(verdict.outcome, 'converged', JSON.stringify(run.result.verdicts))
  assert.deepEqual(verdict.coverage_missing || [], [])
  // hand_more 1: the overflow holds the pass open
  const held = await runVerify(world(1))
  assert.equal(held.error, null, String(held.error && held.error.message))
  const heldVerdict = (held.result.verdicts || [{}])[0]
  assert.notEqual(heldVerdict.outcome, 'converged', JSON.stringify(held.result.verdicts))
  assert.ok((heldVerdict.coverage_missing || []).includes('hand:more'),
            JSON.stringify(held.result.verdicts))
})

test('tw::verify: the measured relay that lost metrics is asked once more, and the run goes on', async () => {
  // ORCH-552, r2-C1-1: the relay hands the clerk S_GATE and the reader's conditions hold on a
  // yes answer only. The clerk's first measured answer lost `metrics` (and, in the second world,
  // `metrics.required` inside it); the script asks once more -- the ask-again call's label ends
  // '-lost' -- the clerk answers whole, the reader never says 'metrics.required is no array',
  // and the round converges. A refusal would have gone to the reader with its own error.
  for (const [name, key] of [['measuredLostMetrics', 'metrics'], ['measuredLostRequired', 'required']]) {
    const run = await runVerify(VERIFY_SCENARIOS[name])
    assert.equal(run.error, null, `${name}: ${run.error && run.error.message}`)
    assert.deepEqual(run.problems, [], name)
    const measured = run.calls.filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
    assert.equal(measured.length, 2, `${name}: the measured relay ran ${measured.length} times`)
    assert.match(measured[1].label, /· measured-r1-lost$/, `${name}: the ask-again is not named for ${key}`)
    assert.equal(run.reasked.length, 0, `${name}: ${JSON.stringify(run.reasked)}`)
    assert.notEqual(run.result.status, 'failed', `${name}: ${run.result.summary}`)
    assert.ok(!/metrics\.required is no array/.test(run.result.summary), run.result.summary)
    const verdict = (run.result.verdicts || [{}])[0]
    assert.equal(verdict.outcome, 'converged', JSON.stringify(run.result.verdicts))
  }
  // The bound: a measured answer that keeps its metrics is asked once, as before.
  const whole = await runVerify(VERIFY_SCENARIOS.reviewFixed)
  assert.equal(whole.error, null, String(whole.error && whole.error.message))
  assert.deepEqual(whole.reasked, [])
})

test('tw::verify: the hand items of the measured answer, not the baseline\'s, are the pass\'s', async () => {
  // The measured answer ran and lists a hand commit the baseline's metrics
  // do not (RT P2, B6: g, else b): its item is the pass's uncovered one, so
  // the review ran a second pass while it stood unchecked.
  const measuredOnly = (sha) => ({
    passed: true, sha,
    metrics: { required: ['baseline', 'adversarial'],
               needs: { security: false, ui: false }, holdout_batches: [],
               base: 'h0', holdout: { seed: '', contracts: {} },
               hand_commits: [{ commit: HAND_COMMIT, author: 'Bob <b@example.com>',
                                subject: 'made by hand', files: {},
                                patch: `hand.${HAND_COMMIT.slice(0, 12)}.patch` }],
               hand_more: 0 },
  })
  const baseline = { passed: true, sha: 'h1', diff_patch: '/p/d.patch',
                     metrics: { required: ['baseline', 'adversarial'],
                                needs: { security: false, ui: false }, holdout_batches: [],
                                base: 'h0', holdout: { seed: '', contracts: {} } } }
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [baseline, measuredOnly('h1'), measuredOnly('h2')],
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  // The measured answer's item stands unchecked, so the pass is kept open
  // for a person (had the script read the baseline's metrics alone, whose
  // metrics name no hand commit, the pass would have converged).
  assert.equal(run.result.status, 'needs_human', run.result.status)
})
