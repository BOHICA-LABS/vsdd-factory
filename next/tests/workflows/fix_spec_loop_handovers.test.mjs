// The round fix-spec-loop-handovers: what the specification loop's script hands a fixer and a
// reviewer (ORCH-735, ORCH-736, ORCH-737) and the two whole-set check relays that must ask once
// more for the review items (ORCH-685; the round's second pass replaced the first pass's anyOf
// with the second ask and wrote the C1-1 guard cases). Written red first: every case an entry
// calls red fails on the round's base (commit 35cd0690) and passes on the round's mark. Played
// through the landed harness, tests/workflows/spec_scenario.mjs, with stand-in agents; no real
// claude is started.
//
//   node --test tests/workflows/fix_spec_loop_handovers.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { runSpec, SCENARIOS, finding, checkResult, FIX_ORDER, FIXES } from './spec_scenario.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))

// The two capped legs as stored: played through the script below, never edited here.
const LEGS = JSON.parse(fs.readFileSync(path.join(HERE, 'fix_spec_loop_handovers_legs.json'), 'utf8'))

const CHANGER = 'A fix that changes a rule other files restate (a contract clause, an error entry, a decision): ' +
  "follow it through every file of your own role that restates it (Grep the specification for its id), and name each file of another role that restates it on your summary's `Requests:` line with the id."
const CHANGED_BEFORE = 'Changed in this round before you:'
const CLAIM_FILES = 'A claim\'s `files` are the paths its fix wrote: read them with the claim\'s place before you answer it.'

const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
// The gate clerk's labels, the retry marker kept: the second ask runs through relay() itself,
// which carries its own one retry on a lost key, so a passing answer without the items is asked
// up to three times in all (fix-spec-loop-handovers-C2-1, measured on the mark ecfcc602).
const gateLabels = (run) => (run.calls || [])
  .filter((c) => c.agentType === 'vsdd-factory:clerk' && /gate spec/.test((c.prompt || '').split('\n').pop()))
  .map((c) => / · ([a-z0-9-]+(?: \(retry\))?)/.exec(c.label || '')?.[1])
const indexOfName = (run, name) => namesOf(run).indexOf(name)
const promptOf = (run, name) => (run.calls || []).find((c) => (c.label || '').includes(` · ${name} `))?.prompt || ''
// The task proper: the prompt up to the platform's own lines that follow it.
const taskTextOf = (run, name) => {
  const p = promptOf(run, name)
  const at = p.indexOf('\nProject directory: ')
  return (at >= 0 ? p.slice(0, at) : p).trimEnd()
}

// The claims a reviewer's task was handed, parsed back out of the task's JSON.
const claimsOf = (prompt) => {
  const m = /Claims to verify from the last pass: (\[.*?\])\./.exec(prompt || '')
  try { return m ? JSON.parse(m[1]) : null } catch { return m ? m[1] : null }
}

// A stored leg's run as a harness scenario: the stored review steps speak their findings and
// claim checks, the stored fix steps return their resolutions and artifacts, one passing check.
const scenarioOfRun = (legName, runName, { roundsUsed = 0, cap = 3 } = {}) => {
  const run = LEGS.legs.find((l) => l.leg === legName).runs.find((r) => r.run === runName)
  const sc = {
    limits: { passes: cap }, rounds_used: roundsUsed,
    findings: {}, claims: {}, resolutions: {}, steps: {}, checks: [checkResult()],
  }
  for (const step of run.steps) {
    if (step.step.startsWith('review-')) {
      // The stored short finding holds every required field but spec_ref and repro (booleans in
      // the store) and observed and expected (no quote is kept): the strings stand in.
      sc.findings[step.step] = step.findings.map((f) => ({
        ...f,
        spec_ref: f.has_spec_ref ? 'x' : '',
        repro: f.has_repro ? 'r' : '',
        observed: 'as stored',
        expected: 'as stored',
      }))
      if (step.claim_checks.length) sc.claims[step.step] = step.claim_checks
    } else {
      sc.resolutions[step.step] = step.resolutions
      sc.steps[step.step] = (r) => ({ ...r, artifacts: [...step.artifacts] })
    }
  }
  return sc
}

// ---------------------------------------------------------------- ORCH-735

test('orch-735: the last fix round hands no advisory finding, and an advisory-only row is not dispatched (cap 3, nothing used)', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:h1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:a1', severity: 'medium', location: { path: '.factory/specs/product/BC-2.md' } }),
      ],
      'review-product-l1-p2': [
        finding({ key: 'code:specs:h2', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } }),
        finding({ key: 'code:specs:a2', severity: 'low', location: { path: '.factory/specs/product/BC-3.md' } }),
      ],
    },
    claims: {
      'review-product-l1-p2': [{ key: 'code:specs:h1', outcome: 'resolved' }],
      'review-product-l1-p3': [{ key: 'code:specs:h2', outcome: 'resolved' }],
    },
    resolutions: { 'fix-architecture-l1-p2': [{ key: 'code:specs:h2', resolution: 'fixed' }] },
  })
  const names = namesOf(run)
  // Pass 1's fix is not the last round: its fixer holds the pass's advisory findings as today.
  const p1 = promptOf(run, 'fix-requirements-l1-p1')
  assert.match(p1, /code:specs:h1/, 'pass 1 fix lost its blocking finding')
  assert.match(p1, /code:specs:a1/, 'pass 1 fix lost the advisory finding')
  // Pass 2's fix is the last: cheaper improvements hand none ...
  const p2 = promptOf(run, 'fix-architecture-l1-p2')
  assert.ok(p2.includes('Cheaper improvements: []'), `pass 2 fix handed advisories: ${p2.slice(-200)}`)
  // ... and a row whose pass-2 findings are all advisory gets no fixer at all.
  assert.ok(!names.includes('fix-requirements-l1-p2'), 'the advisory-only row was dispatched in the last fix round')
  // The loop still ends by its own rule: the pass-2 finding is fixed and pass 3 cleans up.
  const v = run.result.verdicts[0]
  assert.equal(v.loop, 'specification')
  assert.equal(v.outcome, 'converged', `the loop broke: ${v.outcome}/${v.reason}`)
})

test('orch-735: one round used before the run makes pass 1 the last fix round', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    rounds_used: 1,
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:h1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:h2', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } }),
        finding({ key: 'code:specs:a1', severity: 'medium', owner: 'product-owner', location: { path: '.factory/specs/product/domain/DC-1.md' } }),
        finding({ key: 'code:specs:a2', severity: 'medium', owner: 'product-owner', location: { path: '.factory/specs/product/domain/DC-2.md' } }),
      ],
    },
  })
  const names = namesOf(run)
  assert.match(promptOf(run, 'fix-requirements-l1-p1'), /Cheaper improvements: \[\]/, 'the last fix round handed advisories')
  assert.ok(!names.includes('fix-domain-spec-l1-p1'), 'the advisory-only row was dispatched in the last fix round')
  assert.ok(names.includes('fix-requirements-l1-p1'), 'the blocking row lost its fixer')
  assert.ok(names.includes('fix-architecture-l1-p1'), 'the blocking architecture row lost its fixer')
})

test('orch-735: with the cap 4 pass 2 hands the advisories and pass 3 does not', async () => {
  const run = await runSpec({
    limits: { passes: 4 },
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:h1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:a1', severity: 'medium', location: { path: '.factory/specs/product/BC-2.md' } }),
      ],
      'review-product-l1-p2': [
        finding({ key: 'code:specs:h2', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } }),
        finding({ key: 'code:specs:a2', severity: 'low', owner: 'architect', location: { path: '.factory/specs/architecture/A-2.md' } }),
      ],
      'review-product-l1-p3': [
        finding({ key: 'code:specs:h3', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-3.md' } }),
        finding({ key: 'code:specs:a3', severity: 'medium', owner: 'product-owner', location: { path: '.factory/specs/product/domain/DC-3.md' } }),
      ],
    },
    claims: {
      'review-product-l1-p2': [{ key: 'code:specs:h1', outcome: 'resolved' }],
      'review-product-l1-p3': [{ key: 'code:specs:h2', outcome: 'resolved' }],
    },
  })
  const names = namesOf(run)
  assert.match(promptOf(run, 'fix-architecture-l1-p2'), /code:specs:a2/, 'pass 2 fix lost the advisory finding')
  assert.ok(promptOf(run, 'fix-architecture-l1-p3').includes('Cheaper improvements: []'), 'pass 3 (last) handed advisories')
  assert.ok(!names.includes('fix-domain-spec-l1-p3'), 'the advisory-only row was dispatched in the last fix round')
})

test('orch-735: the scenario loop counts its own rounds used', async () => {
  const run = await runSpec({
    ...SCENARIOS.fresh,
    limits: { passes: 3 },
    config: (c) => ({ ...c, frame: { ui: false, scenario_rounds_used: 1 } }),
    findings: {
      'review-scenarios-l1-p1': [
        finding({ key: 'holdout:hs1', category: 'holdout', severity: 'high', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001' }),
        finding({ key: 'holdout:hs2', category: 'holdout', severity: 'medium', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-002' }),
      ],
    },
    claims: { 'review-scenarios-l1-p2': [{ key: 'holdout:hs1', outcome: 'resolved' }] },
  })
  assert.match(promptOf(run, 'fix-scenarios-l1-p1'), /Cheaper improvements: \[\]/, 'the scenario loop\'s last fix round handed advisories')
})

// ---------------------------------------------------------------- ORCH-736

test('orch-736: the fix groups run in the order of what decides what, and a later fixer is told what changed before it', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:b1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } }),
      ],
      'review-architecture-l1-p1': [
        finding({ key: 'code:specs:p1', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/properties/V-1.md' } }),
        finding({ key: 'code:specs:a9', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-2.md' } }),
      ],
    },
    steps: { 'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md', '.factory/holdout/HS-009.md'] }) },
  })
  const names = namesOf(run)
  // The order: requirements, then architecture, then verification-properties (the properties
  // row's finding arrived first in the base's findings order).
  const atReq = indexOfName(run, 'fix-requirements-l1-p1')
  const atArch = indexOfName(run, 'fix-architecture-l1-p1')
  const atProps = indexOfName(run, 'fix-verification-properties-l1-p1')
  assert.ok(atReq >= 0 && atArch >= 0 && atProps >= 0, `a fix step missing: ${names.join(', ')}`)
  assert.ok(atArch < atProps, 'architecture did not run before verification-properties')
  // The first group's task names nothing.
  const reqTask = promptOf(run, 'fix-requirements-l1-p1')
  assert.ok(!reqTask.includes(CHANGED_BEFORE), 'the first group was told about changes before it')
  // Every fix task carries the changer's sentence ...
  for (const name of [atReq, atArch, atProps].map((i) => names[i])) {
    const task = promptOf(run, name)
    assert.ok(task.includes(CHANGER), `${name} lacks the changer's sentence`)
  }
  // ... and the task of a later group ends with the changed-before-you sentence, holdout paths
  // unnamed, a step that returned no artifacts adding nothing.
  const archTask = taskTextOf(run, 'fix-architecture-l1-p1')
  assert.ok(archTask.includes(`${CHANGED_BEFORE} [".factory/specs/product/BC-1.md"]`), `architecture not told: ${archTask.slice(-260)}`)
  assert.ok(!archTask.includes('HS-009.md'), 'a holdout path was named to a later fixer')
  assert.ok(archTask.endsWith('list it in `artifacts`.'), 'the changed-before-you sentence does not end the task')
  const propsTask = taskTextOf(run, 'fix-verification-properties-l1-p1')
  assert.ok(propsTask.includes(`${CHANGED_BEFORE} [".factory/specs/product/BC-1.md"]`), 'the second writer was not told the first paths')
  assert.ok(propsTask.endsWith('list it in `artifacts`.'), 'the changed-before-you sentence does not end the task')
})

test('orch-736: every method of FIXES stands in the order exactly once', () => {
  assert.ok(Array.isArray(FIX_ORDER), 'the script holds no order constant')
  assert.equal(new Set(FIX_ORDER).size, FIX_ORDER.length, 'the order names a method twice')
  const methods = FIXES.map(([, m]) => m)
  assert.deepEqual([...new Set(FIX_ORDER)].sort(), [...new Set(methods)].sort(), 'the order and the fix table disagree')
})

// ---------------------------------------------------------------- ORCH-737

test('orch-737: a claim carries the paths its fix wrote; a held claim carries none', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:k1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:held1', severity: 'high', location: { path: '.factory/research/2026-11-01-notes.md' } }),
      ],
    },
    resolutions: { 'fix-requirements-l1-p1': [{ key: 'code:specs:k1', resolution: 'fixed' }] },
    steps: { 'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md', '.factory/specs/product/BC-9.md'] }) },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:k1', outcome: 'not_resolved' }] },
  })
  // The first pass's task is the base's: no claims are handed, so no sentence rides.
  assert.ok(!promptOf(run, 'review-product-l1-p1').includes(CLAIM_FILES), 'the files sentence leaked into a first pass')
  // The pass-2 product reviewer hears the claim with its files and the one sentence.
  const p2 = promptOf(run, 'review-product-l1-p2')
  assert.ok(p2.includes(CLAIM_FILES), 'the reviewer task lacks the files sentence')
  const claims = claimsOf(p2)
  assert.ok(Array.isArray(claims), 'the claims did not parse out of the task')
  const k1 = claims.find((c) => c.key === 'code:specs:k1')
  const held = claims.find((c) => c.key === 'code:specs:held1')
  assert.ok(k1 && k1.resolution === 'fixed', 'the fixed claim never reached the reviewer')
  assert.deepEqual(k1.files, ['.factory/specs/product/BC-1.md', '.factory/specs/product/BC-9.md'], 'the claim lost the paths of its fix')
  assert.ok(held, 'the held claim never reached its raiser')
  assert.equal(held.files, undefined, 'a held claim was given files')
  // The architecture reviewer's task holds neither claim nor paths.
  const arch = promptOf(run, 'review-architecture-l1-p2')
  assert.ok(!arch.includes('code:specs:k1') && !arch.includes('BC-1.md'), 'another reviewer heard the claim')
})

// ---------------------------------------------------------------- ORCH-685

test('orch-685: the relay after a fix round asks once more for the review items and the loop goes on', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult(), checkResult({ metrics: {} }), checkResult()],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:rb1', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:rb1', outcome: 'resolved' }] },
  })
  const names = namesOf(run)
  assert.ok(names.includes('review-product-l1-p2'), `the loop did not go on to pass 2: ${run.result.summary}`)
  assert.equal(run.result.verdicts[0].outcome, 'converged', 'the loop broke')
})

test('orch-685: three asks without the items, the run names the lost key', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult(), checkResult({ metrics: {} }), checkResult({ metrics: {} })],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:rb2', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
  })
  assert.match(run.result.summary, /lost metrics\.items/, `the summary names no lost key: ${run.result.summary}`)
  assert.ok(!namesOf(run).includes('review-product-l1-p2'), 'the loop went on past a relay that lost the items twice')
})

test('orch-685: a failing check is not asked twice for its items', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f1'] }),
      checkResult(),
    ],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:rb3', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:rb3', outcome: 'resolved' }] },
  })
  const gateCalls = (run.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk' && /gate spec/.test((c.prompt || '').split('\n').pop()))
  // Three relays (the check, the re-check after the failed one, the check after the fix round),
  // each answered on its first ask: a failing check is asked twice for nothing.
  assert.equal(gateCalls.length, 3, `the gate was relayed ${gateCalls.length} times, not once a check`)
  const names = namesOf(run)
  assert.ok(names.includes('checks-fix-requirements-r1'), 'the failing check never reached its fixer')
  assert.ok(names.includes('review-product-l1-p1'), 'the passing check never reached the review')
})

// The refusal as cli/dispatch.py::_relay_failure prints it: the schema's empty object, ok false,
// the error, and no metrics at all.
const REFUSAL = { ok: false, error: 'the store is corrupt', passed: false, sha: '', metrics: undefined }
const gateCallsOf = (run) => (run.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk' && /gate spec/.test((c.prompt || '').split('\n').pop()))

test('orch-685: a refusal without metrics at the checks relay is taken on its first ask', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult(REFUSAL)],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  })
  const calls = gateCallsOf(run)
  assert.equal(calls.length, 1, `the refused check was relayed ${calls.length} times, not once`)
  assert.ok(calls.every((c) => !(c.label || '').includes('(retry)')), 'the refusal was asked again')
  assert.match(run.result.summary, /the store is corrupt/, `the gate's own error is not in the summary: ${run.result.summary}`)
})

test('orch-685: a refusal without metrics at the re-check after a fix round is taken on its first ask', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult(), checkResult(REFUSAL)],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:rr1', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
  })
  const calls = gateCallsOf(run)
  assert.equal(calls.length, 2, `the gate was relayed ${calls.length} times, not once a check`)
  assert.ok(calls.every((c) => !(c.label || '').includes('(retry)')), 'the refusal was asked again')
  assert.ok(namesOf(run).includes('fix-requirements-l1-p1'), 'the fix round never ran')
  assert.match(run.result.summary, /the store is corrupt/, `the gate's own error is not in the summary: ${run.result.summary}`)
})

test('orch-685: the gate\'s own nothing-to-check answer is taken on its first ask', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult({ passed: false, sha: '', findings: [], failures: ['nothing to check: no file in the full scope'], metrics: { scope: 'full', part: '', files: 0, warnings: 0, walled: 0 } })],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  })
  const calls = gateCallsOf(run)
  assert.equal(calls.length, 1, `the nothing-to-check answer was relayed ${calls.length} times, not once`)
  assert.ok(calls.every((c) => !(c.label || '').includes('(retry)')), 'the failing answer was asked again for its items')
  assert.match(run.result.summary, /nothing to check: no file in the full scope/, `the failure line is not in the summary: ${run.result.summary}`)
})

test('orch-685: the checks relay before the review asks once more for the items, and the review runs', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult({ metrics: {} }), checkResult()],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:rc1', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:rc1', outcome: 'resolved' }] },
  })
  const names = namesOf(run)
  const firstAsk = names.filter((n) => n === 'checks')
  assert.equal(firstAsk.length, 2, `the checks relay was not asked twice for its items: ${JSON.stringify(names)}`)
  assert.ok(names.includes('review-product-l1-p1'), `the review never ran: ${run.result.summary}`)
  assert.equal(run.result.verdicts[0].outcome, 'converged', 'the loop broke')
})

// fix-spec-loop-handovers-C2-1/C2-2: the second ask is relay() itself, so a passing answer
// without the items is asked up to three times (the relay's own retry answers the third), the
// lost-key line - never the script's own M1 - ends a run whose clerk never prints the items,
// and the `g.passed` half of the guards takes a failing answer on its first ask.
test('orch-685: a relay that always loses the items is asked three times and ends with the lost key, not M1', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult({ metrics: {} })],
  })
  assert.deepEqual(gateLabels(run), ['checks', 'checks', 'checks (retry)'],
    `the gate clerk labels are not the three asks: ${JSON.stringify((run.calls || []).map((c) => c.label))}`)
  assert.match(run.result.summary, /The clerk's relay lost metrics\.items\./, `the summary is not the lost-key line: ${run.result.summary}`)
  assert.ok(!run.result.summary.includes('printed no review items'), `the summary is the script's own M1 line: ${run.result.summary}`)
})

test('orch-685: the checks relay loses the items twice and the third ask carries the review', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [checkResult({ metrics: {} }), checkResult({ metrics: {} }), checkResult()],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:c3t', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:c3t', outcome: 'resolved' }] },
  })
  assert.deepEqual(gateLabels(run), ['checks', 'checks', 'checks (retry)', 'checks-l1-p1'],
    `the gate clerk labels are not the measured asks: ${JSON.stringify((run.calls || []).map((c) => c.label))}`)
  assert.ok(namesOf(run).includes('review-product-l1-p1'), `the review never ran: ${run.result.summary}`)
  assert.equal(run.result.verdicts[0].outcome, 'converged', 'the loop broke')
})

test('orch-685: a failing re-check whose metrics lack the items is taken on its first ask', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    checks: [
      checkResult(),
      checkResult({ passed: false, sha: '', findings: [], failures: ['f9'], metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0 } }),
    ],
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:f9c', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
  })
  assert.deepEqual(gateLabels(run), ['checks', 'checks-l1-p1'],
    `the failing re-check was asked again: ${JSON.stringify((run.calls || []).map((c) => c.label))}`)
  assert.match(run.result.summary, /f9/, `the summary lost the failure line: ${run.result.summary}`)
})

// ---------------------------------------------- fix-spec-loop-handovers-C1-1: the hand-over guards

test('C1-1: a claim\'s files come from the step whose resolutions hold the key, not the step that was handed it', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:c11', location: { path: '.factory/specs/product/BC-1.md' } })],
      'review-architecture-l1-p1': [finding({ key: 'code:specs:c12', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } })],
    },
    resolutions: {
      'fix-requirements-l1-p1': [{ key: 'code:specs:other', resolution: 'fixed' }],
      'fix-architecture-l1-p1': [{ key: 'code:specs:c11', resolution: 'fixed' }, { key: 'code:specs:c12', resolution: 'fixed' }],
    },
    steps: {
      'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md'] }),
      'fix-architecture-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/architecture/properties/VP-009.md'] }),
    },
    claims: {
      'review-product-l1-p2': [{ key: 'code:specs:c11', outcome: 'resolved' }],
      'review-architecture-l1-p2': [{ key: 'code:specs:c12', outcome: 'resolved' }],
    },
  })
  const claims = claimsOf(promptOf(run, 'review-product-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const c11 = claims.find((c) => c.key === 'code:specs:c11')
  assert.ok(c11, 'the claim handed to requirements never reached pass 2')
  assert.deepEqual(c11.files, ['.factory/specs/architecture/properties/VP-009.md'], 'the claim did not take the resolving step\'s files')
})

test('C1-1: a key no step\'s resolutions hold takes the handed step\'s artifacts', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:c21', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    // No resolutions at all: the claim rides the loop's default, and its files the step that was handed the finding.
    steps: {
      'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md', '.factory/specs/product/domain/DC-2.md'] }),
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:c21', outcome: 'resolved' }] },
  })
  const claims = claimsOf(promptOf(run, 'review-product-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const c21 = claims.find((c) => c.key === 'code:specs:c21')
  assert.ok(c21, 'the claim never reached pass 2')
  assert.deepEqual(c21.files, ['.factory/specs/product/BC-1.md', '.factory/specs/product/domain/DC-2.md'], 'the claim lost the handed step\'s files')
})

test('C1-1: a holdout path beside a shown path stays out of a claim\'s files', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:c31', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    resolutions: { 'fix-requirements-l1-p1': [{ key: 'code:specs:c31', resolution: 'fixed' }] },
    steps: {
      'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/holdout/HS-001.md', '.factory/specs/product/BC-1.md'] }),
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:c31', outcome: 'resolved' }] },
  })
  const claims = claimsOf(promptOf(run, 'review-product-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const c31 = claims.find((c) => c.key === 'code:specs:c31')
  assert.ok(c31, 'the claim never reached pass 2')
  assert.deepEqual(c31.files, ['.factory/specs/product/BC-1.md'], 'the claim carried a path that is not shown')
})

test('C1-1: a round whose earlier step wrote nothing adds no changed sentence', async () => {
  const run = await runSpec({
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:c41', location: { path: '.factory/specs/product/BC-1.md' } })],
      'review-architecture-l1-p1': [finding({ key: 'code:specs:c42', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } })],
    },
    steps: { 'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: [] }) },
    claims: {
      'review-product-l1-p2': [{ key: 'code:specs:c41', outcome: 'resolved' }],
      'review-architecture-l1-p2': [{ key: 'code:specs:c42', outcome: 'resolved' }],
    },
  })
  const archTask = taskTextOf(run, 'fix-architecture-l1-p1')
  assert.ok(!archTask.includes(CHANGED_BEFORE), `the second task was told of changes no step wrote: ${archTask.slice(-260)}`)
})

test('orch-685: the done summary holds no empty quoted string', async () => {
  const run = await runSpec({
    ...SCENARIOS.fresh,
    close: [{ ok: false, error: '""', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the set' }], next: { kind: 'done' } }],
  })
  assert.equal(run.result.status, 'done')
  assert.ok(!run.result.summary.includes('""'), `the summary prints empty quotes: ${run.result.summary}`)
})

// ---------------------------------------------------------------- the stored legs

test('legs: rehearse-z-green-2 as stored, cap 3: no advisory-only fixer in pass 2, pass 1 told the changed contract', async () => {
  const run = await runSpec(scenarioOfRun('rehearse-z-green-2', 'r-20261205-2026-5g'))
  const names = namesOf(run)
  // The last fix round: no requirements fixer in pass 2 (its four findings of that pass were advisory).
  assert.ok(!names.includes('fix-requirements-l1-p2'), 'fix-requirements-l1-p2 ran in the last fix round')
  assert.ok(!names.includes('fix-domain-spec-l1-p2'), 'fix-domain-spec-l1-p2 ran in the last fix round')
  // The blocking rows keep their fixers, in the order of what decides what.
  const atArch = indexOfName(run, 'fix-architecture-l1-p2')
  const atProps = indexOfName(run, 'fix-verification-properties-l1-p2')
  assert.ok(atArch >= 0 && atProps >= 0, `the blocking rows lost their fixers: ${names.join(', ')}`)
  assert.ok(atArch < atProps, 'architecture did not run before verification-properties in pass 2')
  // Pass 1: the properties fixer is told the contract the requirements fixer changed.
  const props = promptOf(run, 'fix-verification-properties-l1-p1')
  assert.ok(props.includes(`${CHANGED_BEFORE} [`), 'the properties fixer was told nothing')
  assert.ok(props.includes('.factory/specs/product/contracts/1.01/BC-1.01.005.md'), 'the changed contract is not named to the properties fixer')
  assert.ok(props.includes(CHANGER), 'the pass 1 fix task lacks the changer sentence')
  // The stored ends hold: the specification loop blocked at its cap, the scenario loop converged.
  assert.equal(run.result.verdicts[0].outcome, 'blocked')
  assert.equal(run.result.verdicts[0].reason, 'cap')
  assert.equal(run.result.verdicts[1].outcome, 'converged')
})

test('legs: rehearse-z-green-2 with cap 4: pass 2 runs requirements and domain-spec before the architecture steps', async () => {
  const run = await runSpec(scenarioOfRun('rehearse-z-green-2', 'r-20261205-2026-5g', { cap: 4 }))
  const names = namesOf(run)
  for (const step of ['fix-requirements-l1-p2', 'fix-domain-spec-l1-p2', 'fix-architecture-l1-p2', 'fix-verification-properties-l1-p2']) {
    assert.ok(indexOfName(run, step) >= 0, `${step} never ran`)
  }
  assert.ok(indexOfName(run, 'fix-requirements-l1-p2') < indexOfName(run, 'fix-architecture-l1-p2'), 'requirements ran after architecture')
  assert.ok(indexOfName(run, 'fix-domain-spec-l1-p2') < indexOfName(run, 'fix-architecture-l1-p2'), 'domain-spec ran after architecture')
  assert.ok(indexOfName(run, 'fix-architecture-l1-p2') < indexOfName(run, 'fix-verification-properties-l1-p2'), 'architecture ran after verification-properties')
})

test('legs: rehearse-z-green-1, second run: the not-resolved claim carries the paths that cured it', async () => {
  const run = await runSpec(scenarioOfRun('rehearse-z-green-1', 'r-20261205-2157-ya', { roundsUsed: 1 }))
  const p2 = promptOf(run, 'review-architecture-l1-p2')
  assert.ok(p2.includes(CLAIM_FILES), 'the architecture reviewer was given no files sentence')
  const claims = claimsOf(p2)
  assert.ok(Array.isArray(claims) && claims.length, 'the architecture reviewer heard no claim')
  const claim = claims.find((c) => c.key.includes('E-INPUT-002-uncovered'))
  assert.ok(claim, `the E-INPUT-002 claim is not among the handed claims: ${JSON.stringify(claims)}`)
  assert.deepEqual(claim.files, [
    '.factory/specs/architecture/properties/VP-006.md',
    '.factory/specs/architecture/properties/VP-007.md',
    '.factory/specs/architecture/properties/VP-002.md',
  ], 'the claim lost the two new properties')
})

test('legs: the stored sequences are held by the sha256 their own key names', () => {
  // The file's sha256_of_sequences hashes its legs array as python's
  // json.dumps(legs, sort_keys=True, ensure_ascii=False) spells it.
  const canon = (v) => {
    if (v === null || typeof v !== 'object') return JSON.stringify(v)
    if (Array.isArray(v)) return `[${v.map(canon).join(', ')}]`
    const keys = Object.keys(v).sort()
    return `{${keys.map((k) => `${JSON.stringify(k)}: ${canon(v[k])}`).join(', ')}}`
  }
  const sum = crypto.createHash('sha256').update(canon(LEGS.legs), 'utf8').digest('hex')
  assert.equal(sum, LEGS.sha256_of_sequences, 'the stored sequences changed under the file\'s own key')
})
