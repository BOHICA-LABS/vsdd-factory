// The round co-final-product-333 (ORCH-735, with what its rider carries of ORCH-736 and
// ORCH-737): what the feature cycle's specification loop and the ingest's two loops hand a fixer
// and a reviewer - the three hand-overs workflows/spec.js's specification loop carries since
// fix-spec-loop-handovers, laid in feature.js and ingest.js: no advisory finding to a fixer in the
// loop's last fix round; the fix groups in the order of what decides what and a later fixer told
// the paths the earlier ones wrote; a claim handed with the paths its fix wrote. The cases are
// those of tests/workflows/fix_spec_loop_handovers.test.mjs, ported to the two scripts' harnesses
// and edited none of them. Played through the landed harnesses, tests/workflows/feature_scenario.mjs
// and tests/workflows/ingest_scenario.mjs, with stand-in agents; no real claude is started.
//
//   node --test tests/workflows/feature_ingest_handovers.test.mjs
//
// Two ways of breaking the loops are without effect today, and the head names them why: the
// ingest review's reset of its fix steps (`reviewFixSteps = []`) - with the review cap at 2 a
// run plays at most one fix round, so the reset never has a step of an earlier round to clear;
// and a group whose method the fix order does not name - the order names every method of FIXES
// (the case 'orch-736: every method of FIXES stands in the order exactly once' holds it), so no
// such group can be built. A round that widens the review cap or loosens the order's
// completeness makes both observable, and their cases stand beside these then.

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  FEATURE_FILE, FIXES, finding, gateEntry, checkResult, routeResult, runFeature,
} from './feature_scenario.mjs'
import { runIngest, modRow, finding as ingestFinding } from './ingest_scenario.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))

const CHANGER = 'A fix that changes a rule other files restate (a contract clause, an error entry, a decision): ' +
  "follow it through every file of your own role that restates it (Grep the specification for its id), and name each file of another role that restates it on your summary's `Requests:` line with the id."
const CHANGED_BEFORE = 'Changed in this round before you:'
const CLAIM_FILES = 'A claim\'s `files` are the paths its fix wrote: read them with the claim\'s place before you answer it.'

const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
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
// A passing spec gate entry a scenario fix step closes with: the loop's own reading of it
// replaces the reviewed set, items included (feature.js's `printed`).
const scenGate = (head) => gateEntry({ sha: head, metrics: { files: 1, items: { scenarios: ['.factory/holdout/HS-001.md'] } } })

// The feature script's own FIX_ORDER constant, read from the source: the harness exports the
// script's tables, not the round's order, and the harness files are not this round's to edit.
const featureSource = fs.readFileSync(FEATURE_FILE, 'utf8')

// ---------------------------------------------------------------- ORCH-735, the feature cycle

test('orch-735: the last fix round hands no advisory finding, and an advisory-only row is not dispatched (cap 3, nothing used)', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
      'review-product-l1-p4': [{ key: 'code:specs:h3', outcome: 'resolved' }],
    },
  })
  const names = namesOf(run)
  assert.match(promptOf(run, 'fix-architecture-l1-p2'), /code:specs:a2/, 'pass 2 fix lost the advisory finding')
  assert.ok(promptOf(run, 'fix-architecture-l1-p3').includes('Cheaper improvements: []'), 'pass 3 (last) handed advisories')
  assert.ok(!names.includes('fix-domain-spec-l1-p3'), 'the advisory-only row was dispatched in the last fix round')
})

test('orch-735: the scenario loop counts its own rounds used', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 3 },
    config: (c) => ({ ...c, frame: { request: 'CR-1', amendment: false, baseline: 'v1.2.0', ui: false, scenario_rounds_used: 1 } }),
    findings: {
      'review-scenarios-l1-p1': [
        finding({ key: 'holdout:hs1', category: 'holdout', severity: 'high', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001' }),
        finding({ key: 'holdout:hs2', category: 'holdout', severity: 'medium', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-002' }),
      ],
    },
    claims: { 'review-scenarios-l1-p2': [{ key: 'holdout:hs1', outcome: 'resolved' }] },
    // Pass 1's fix closes with a passing spec entry that prints scenario items, so the loop
    // goes on to pass 2: its reviewer hears the claim, the loop converges there, and the
    // verdict answers the count the loop carried into the run plus its two passes. Under the
    // `used: 0` break (feat-scenario-used-zeroed, and fix_review_data's rider-used with it)
    // the same two passes answer 2.
    steps: { 'fix-scenarios-l1-p1': (r) => ({ ...r, gates: [scenGate(r.head)] }) },
  })
  assert.match(promptOf(run, 'fix-scenarios-l1-p1'), /Cheaper improvements: \[\]/, 'the scenario loop\'s last fix round handed advisories')
  const sv = run.result.verdicts.find((v) => v.loop === 'scenarios')
  assert.ok(sv, 'the scenario loop left no verdict')
  assert.equal(sv.outcome, 'converged', `the loop did not go on to its second pass: ${sv.outcome}/${sv.reason}`)
  assert.equal(sv.passes, 2, 'the loop stopped before the pass its claim awaited')
  assert.equal(sv.rounds_used, 3, 'the scenario loop forgot the round it used before the run')
})

test('orch-1778: the scenario loop\'s last fix round hands its blocking finding', async () => {
  // Cap 2, nothing used: the first fix round is the loop's last. Its task hands the blocking
  // finding beside the empty cheaper-improvements list; the break that reads the blocking list
  // as an early round's (lastRound ? [] : open0) loses the key, and this case fails red.
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 2 },
    findings: {
      'review-scenarios-l1-p1': [
        finding({ key: 'holdout:hs1', category: 'holdout', severity: 'high', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001' }),
      ],
    },
    claims: { 'review-scenarios-l1-p2': [{ key: 'holdout:hs1', outcome: 'resolved' }] },
    steps: { 'fix-scenarios-l1-p1': (r) => ({ ...r, gates: [scenGate(r.head)] }) },
  })
  const p1 = promptOf(run, 'fix-scenarios-l1-p1')
  assert.ok(p1.includes('Cheaper improvements: []'), `the last fix round handed advisories: ${p1.slice(-200)}`)
  assert.match(p1, /holdout:hs1/, 'the scenario loop\'s last fix round lost its blocking finding')
  const sv = run.result.verdicts.find((v) => v.loop === 'scenarios')
  assert.ok(sv, 'the scenario loop left no verdict')
  assert.equal(sv.outcome, 'converged', `the loop broke: ${sv.outcome}/${sv.reason}`)
})

test('orch-1778: with the cap 4 the scenario loop\'s pass 1 hands the advisories and pass 3 does not', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 4 },
    findings: {
      'review-scenarios-l1-p1': [
        finding({ key: 'holdout:hs1', category: 'holdout', severity: 'high', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001' }),
        finding({ key: 'holdout:ha1', category: 'holdout', severity: 'medium', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-101' }),
      ],
      'review-scenarios-l1-p2': [
        finding({ key: 'holdout:hs2', category: 'holdout', severity: 'high', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-002' }),
        finding({ key: 'holdout:ha2', category: 'holdout', severity: 'medium', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-102' }),
      ],
      'review-scenarios-l1-p3': [
        finding({ key: 'holdout:hs3', category: 'holdout', severity: 'high', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-003' }),
        finding({ key: 'holdout:ha3', category: 'holdout', severity: 'medium', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-103' }),
      ],
    },
    claims: {
      'review-scenarios-l1-p2': [{ key: 'holdout:hs1', outcome: 'resolved' }],
      'review-scenarios-l1-p3': [{ key: 'holdout:hs2', outcome: 'resolved' }],
      'review-scenarios-l1-p4': [{ key: 'holdout:hs3', outcome: 'resolved' }],
    },
    steps: {
      'fix-scenarios-l1-p1': (r) => ({ ...r, gates: [scenGate(r.head)] }),
      'fix-scenarios-l1-p2': (r) => ({ ...r, gates: [scenGate(r.head)] }),
      'fix-scenarios-l1-p3': (r) => ({ ...r, gates: [scenGate(r.head)] }),
    },
  })
  // Pass 1's fix is no last round: the pass's advisory finding rides. Under the break that
  // counts every round as the last (const lastRound = true) it is lost, and the case fails red.
  assert.match(promptOf(run, 'fix-scenarios-l1-p1'), /holdout:ha1/, 'pass 1 lost the advisory finding')
  const p3 = promptOf(run, 'fix-scenarios-l1-p3')
  assert.ok(p3.includes('Cheaper improvements: []'), `pass 3 (last) handed advisories: ${p3.slice(-200)}`)
  assert.doesNotMatch(p3, /holdout:ha3/, 'pass 3 (last) handed the pass advisory finding')
})

// ---------------------------------------------------------------- ORCH-736, the feature cycle

test('orch-736: the fix groups run in the order of what decides what, and a later fixer is told what changed before it', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
  const row = /const FIX_ORDER = (\[.*\])/.exec(featureSource)
  assert.ok(row, 'the script holds no order constant')
  let order = []
  // The constant is JavaScript's own single-quoted list: the names carry no apostrophe.
  try { order = JSON.parse(row[1].replace(/'/g, '"')) } catch { assert.fail('the order constant does not parse') }
  assert.ok(Array.isArray(order), 'the script holds no order constant')
  assert.equal(new Set(order).size, order.length, 'the order names a method twice')
  const methods = FIXES.map(([, m]) => m)
  assert.deepEqual([...new Set(order)].sort(), [...new Set(methods)].sort(), 'the order and the fix table disagree')
})

// ---------------------------------------------------------------- ORCH-737, the feature cycle

test('orch-737: a claim carries the paths its fix wrote; a held claim carries none', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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

// ------------------------------------------------- C1-1: the hand-over guards, the feature cycle

test('C1-1: a claim\'s files come from the step whose resolutions hold the key, not the step that was handed it', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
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

// ------------------------------------------------------- ORCH-735, the ingest loops

test('orch-735: the ingest review loop\'s fix rounds hand no advisory finding (cap 2)', async () => {
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:b1', severity: 'high', owner: 'codebase-analyzer' }),
        ingestFinding({ key: 'code:ing:a1', severity: 'medium', owner: 'product-owner' }),
      ],
    },
    resolutions: { 'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:b1', resolution: 'fixed' }] },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:ing:b1', outcome: 'resolved' }] },
  })
  // With the cap 2 the first fix round is the loop's last: the analyzer's task hands no
  // advisory finding, the recovery's neither.
  const fix = promptOf(run, 'fix-codebase-analyzer-l1-p1')
  assert.ok(fix, 'the analyzer fixer never ran')
  assert.ok(fix.includes('Fix these too where it is cheap: [].'), `the last fix round handed advisories: ${fix.slice(-220)}`)
  assert.ok(fix.includes('code:ing:b1'), 'the fixer lost its blocking finding')
})

test('orch-735: the ingest chain hands the pass advisory findings in the first fix round and none in the second (cap 3)', async () => {
  const run = await runIngest({
    mapModules: [modRow({ name: 'Core', paths: ['src/core/**'] })],
    findings: {
      'review-m-core-l1-p1': [
        ingestFinding({ key: 'code:m-core:b1', severity: 'high' }),
        ingestFinding({ key: 'code:m-core:a1', severity: 'medium' }),
      ],
      'review-m-core-l1-p2': [
        ingestFinding({ key: 'code:m-core:b2', severity: 'high' }),
        ingestFinding({ key: 'code:m-core:a2', severity: 'medium' }),
      ],
    },
    claims: {
      'review-m-core-l1-p2': [{ key: 'code:m-core:b1', outcome: 'resolved' }],
      'review-m-core-l1-p3': [{ key: 'code:m-core:b2', outcome: 'resolved' }],
    },
    resolutions: { 'fix-m-core-l1-p1': [{ key: 'code:m-core:b1', resolution: 'fixed' }] },
  })
  // Pass 1's correction is not the last round: the advisory rides.
  const p1 = promptOf(run, 'fix-m-core-l1-p1')
  assert.ok(p1, 'the chain fixer never ran')
  assert.ok(p1.includes('code:m-core:a1'), 'the first fix round lost the advisory finding')
  // Pass 2's correction is the last (the cap of three, nothing used): cheaper improvements hand
  // none, the pass's own advisory finding with them.
  const p2 = promptOf(run, 'fix-m-core-l1-p2')
  assert.ok(p2, 'the chain never reached its second fix round')
  assert.ok(p2.includes('code:m-core:b2'), 'the last fix round lost its blocking finding')
  assert.ok(p2.includes('Fix these too where it is cheap: [].'), `the chain's last fix round handed advisories: ${p2.slice(-220)}`)
  assert.ok(!p2.includes('code:m-core:a2'), 'the last fix round handed the pass advisory finding')
})

// ------------------------------------------------------- ORCH-736 and ORCH-737, the ingest review loop

test('orch-736: the ingest review loop tells a later fixer the paths written before it, and every fix task carries the changer\'s duty', async () => {
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:b1', severity: 'high', owner: 'codebase-analyzer' }),
        ingestFinding({ key: 'code:ing:b2', severity: 'high', owner: 'product-owner' }),
      ],
    },
    resolutions: {
      'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:b1', resolution: 'fixed' }],
      'fix-product-owner-l1-p1': [{ key: 'code:ing:b2', resolution: 'fixed' }],
    },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: ['.factory/analysis/codebase/module-core.md'] }) },
  })
  const analyzer = promptOf(run, 'fix-codebase-analyzer-l1-p1')
  assert.ok(analyzer.includes(CHANGER), 'the first fix task lacks the changer\'s sentence')
  assert.ok(!analyzer.includes(CHANGED_BEFORE), 'the first fix task was told of changes before it')
  const owner = promptOf(run, 'fix-product-owner-l1-p1')
  assert.ok(owner.includes(CHANGER), 'the second fix task lacks the changer\'s sentence')
  assert.ok(owner.includes(`${CHANGED_BEFORE} [".factory/analysis/codebase/module-core.md"]`), 'the later fixer was not told the earlier paths')
  const task = taskTextOf(run, 'fix-product-owner-l1-p1')
  assert.ok(task.endsWith('list it in `artifacts`.'), 'the changed-before-you sentence does not end the task')
})

test('orch-737: the ingest review\'s claim carries the paths its fix wrote', async () => {
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:k1', severity: 'high', owner: 'codebase-analyzer' }),
      ],
    },
    resolutions: { 'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:k1', resolution: 'fixed' }] },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: ['.factory/analysis/codebase/module-core.md', '.factory/analysis/codebase/extra.md'] }) },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:ing:k1', outcome: 'not_resolved' }] },
  })
  // The first pass's task is the base's: no claims are handed, so no sentence rides.
  const p1 = promptOf(run, 'review-adversary-l1-p1')
  assert.ok(!p1.includes(CLAIM_FILES), 'the files sentence leaked into a first pass')
  const p2 = promptOf(run, 'review-adversary-l1-p2')
  assert.ok(p2.includes(CLAIM_FILES), 'the reviewer task lacks the files sentence')
  const claims = claimsOf(p2)
  assert.ok(Array.isArray(claims), 'the claims did not parse out of the task')
  const k1 = claims.find((c) => c.key === 'code:ing:k1')
  assert.ok(k1, 'the claim never reached pass 2')
  assert.deepEqual(k1.files, ['.factory/analysis/codebase/module-core.md', '.factory/analysis/codebase/extra.md'], 'the claim lost the paths of its fix')
})

test('C1-1: the ingest claim takes the resolving step\'s paths over the handed step\'s', async () => {
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:c11', severity: 'high', owner: 'codebase-analyzer' }),
        ingestFinding({ key: 'code:ing:c12', severity: 'high', owner: 'architect' }),
      ],
    },
    resolutions: {
      'fix-architect-l1-p1': [{ key: 'code:ing:c11', resolution: 'fixed' }, { key: 'code:ing:c12', resolution: 'fixed' }],
    },
    steps: {
      'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: ['.factory/analysis/codebase/module-core.md'] }),
      'fix-architect-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/architecture/overview.md'] }),
    },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:ing:c11', outcome: 'resolved' }] },
  })
  const claims = claimsOf(promptOf(run, 'review-adversary-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const c11 = claims.find((c) => c.key === 'code:ing:c11')
  assert.ok(c11, 'the claim handed to the analyzer never reached pass 2')
  assert.deepEqual(c11.files, ['.factory/specs/architecture/overview.md'], 'the claim did not take the resolving step\'s files')
})

test('C1-1: a holdout path beside a shown path stays out of the ingest review\'s hand-overs', async () => {
  // The product-owner fixer writes a scenario seed - a holdout path - beside the contract it
  // recovered, and the architect's finding rides in the same pass (the walls deny the architect
  // and the pass-2 adversary holdout): the holdout path is named to neither.
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:h1', severity: 'high', owner: 'product-owner' }),
        ingestFinding({ key: 'code:ing:h2', severity: 'high', owner: 'architect' }),
      ],
    },
    resolutions: {
      'fix-product-owner-l1-p1': [{ key: 'code:ing:h1', resolution: 'fixed' }],
      'fix-architect-l1-p1': [{ key: 'code:ing:h2', resolution: 'fixed' }],
    },
    steps: {
      'fix-product-owner-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/behavioral-contracts/BC-1.01.001.md', '.factory/holdout/HS-012.md'] }),
    },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:ing:h1', outcome: 'resolved' }] },
  })
  const archTask = taskTextOf(run, 'fix-architect-l1-p1')
  assert.ok(archTask.includes(`${CHANGED_BEFORE} [".factory/specs/product/behavioral-contracts/BC-1.01.001.md"]`),
    `the architect was not told the shown path: ${archTask.slice(-260)}`)
  assert.ok(!archTask.includes('HS-012.md'), 'a holdout path was named to the architect')
  const claims = claimsOf(promptOf(run, 'review-adversary-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const h1 = claims.find((c) => c.key === 'code:ing:h1')
  assert.ok(h1, 'the claim never reached pass 2')
  assert.deepEqual(h1.files, ['.factory/specs/product/behavioral-contracts/BC-1.01.001.md'], 'a claim\'s files carried a holdout path')
  assert.ok(!JSON.stringify(claims).includes('HS-012.md'), 'a holdout path reached the reviewer')
})

test('ORCH-1776: no spelling of a holdout path stays in the ingest review\'s hand-overs', async () => {
  // The round's measure: thirteen spellings of a holdout path returned among the artifacts of
  // the fix steps beside one ordinary path each, grown by the confirmation's spellings for the
  // mask's single parts: a `..` and a `.` the clause must resolve, a backslash path, a holdout
  // at the path's start in both casings (the start check), a holdout behind a second `.factory`
  // after an ordinary first one, and the `.factory` segment itself in two other casings. The
  // prelude's walled reads behind a path's LAST `/.factory/`, so the nested spelling (a second
  // `.factory` folder inside the holdout folder) and the capitalised `Holdout` slipped past it
  // on the round's mark; the mask beside shownPath reads every segment and walls them all, the
  // ordinary paths named still. The exact-list assertions below hold every spelling out of the
  // tasks and the claim's files, so a break of any single part of the clause turns this case red
  // (co-final-product-333-r2-C1-1, co-final-product-333-r2-C1-2).
  const SPELLINGS = [
    '.factory/holdout/HS-001.md', '.factory/holdout/HS 2 blank.md', '.factory/holdout/.hidden.md', '/proj/.factory/holdout/HS-003.md',
    '.factory\\holdout\\HS-004.md', './.factory/./holdout/HS-005.md', '.factory/specs/../holdout/HS-006.md', '.factory/holdout', 'holdout/HS-007.md',
    'file:///proj/.factory/holdout/HS-008.md', '.factory/holdout/sub/.factory/specs/product/BC-nested.md', '.factory/Holdout/HS-009.md', 'sub/.factory/holdout/HS-010.md',
    '.factory/specs/../holdout/sub/.factory/specs/BC-dot.md', '.factory/./holdout/sub/.factory/specs/BC-onedot.md',
    '.factory\\holdout\\sub\\.factory\\specs\\BC-bs.md', 'holdout/sub/.factory/specs/BC-start.md', 'Holdout/HS-start-caps.md',
    '.factory/x/.factory/holdout/sub/.factory/specs/BC-mid.md', '.FACTORY/holdout/HS-q-factory-caps.md', '.Factory/Holdout/HS-r-both-caps.md',
  ]
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:w1', severity: 'high', owner: 'codebase-analyzer' }),
        ingestFinding({ key: 'code:ing:w2', severity: 'high', owner: 'product-owner' }),
        ingestFinding({ key: 'code:ing:w3', severity: 'high', owner: 'architect' }),
      ],
    },
    resolutions: {
      'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:w1', resolution: 'fixed' }],
      'fix-product-owner-l1-p1': [{ key: 'code:ing:w2', resolution: 'fixed' }],
      'fix-architect-l1-p1': [{ key: 'code:ing:w3', resolution: 'fixed' }],
    },
    steps: {
      'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: [...SPELLINGS, '.factory/analysis/codebase/module-core.md'] }),
      'fix-product-owner-l1-p1': (r) => ({ ...r, artifacts: [...SPELLINGS, '.factory/specs/product/behavioral-contracts/BC-1.01.001.md'] }),
      'fix-architect-l1-p1': (r) => ({ ...r, artifacts: [...SPELLINGS, '.factory/specs/architecture/overview.md'] }),
    },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:ing:w3', outcome: 'resolved' }] },
  })
  const ownerTask = taskTextOf(run, 'fix-product-owner-l1-p1')
  assert.ok(ownerTask.includes(`${CHANGED_BEFORE} [".factory/analysis/codebase/module-core.md"]`),
    `the owner was not told the analyzer's ordinary path alone: ${ownerTask.slice(-300)}`)
  const archTask = taskTextOf(run, 'fix-architect-l1-p1')
  assert.ok(archTask.includes(`${CHANGED_BEFORE} [".factory/analysis/codebase/module-core.md",".factory/specs/product/behavioral-contracts/BC-1.01.001.md"]`),
    `the architect was not told the shown paths alone: ${archTask.slice(-300)}`)
  assert.ok(!archTask.includes('BC-nested.md'), 'the nested spelling was named to the architect')
  assert.ok(!archTask.includes('HS-009.md') && !archTask.includes('HS-010.md'), 'a capitalised or late spelling was named to the architect')
  const claims = claimsOf(promptOf(run, 'review-adversary-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const w3 = claims.find((c) => c.key === 'code:ing:w3')
  assert.ok(w3, 'the architect\'s claim never reached pass 2')
  assert.deepEqual(w3.files, ['.factory/specs/architecture/overview.md'], 'a claim\'s files carried a spelling of the holdout wall')
  assert.ok(!JSON.stringify(claims).includes('holdout'), 'a spelling of the holdout wall reached the reviewer')
})

// ------------------------------------------------- C1-3: the hand-overs break three ways

test('C1-3: a claim both fix rounds resolved takes the latest round\'s paths', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:r1', location: { path: '.factory/specs/product/BC-1.md' } })],
    },
    resolutions: {
      'fix-requirements-l1-p1': [{ key: 'code:specs:r1', resolution: 'fixed' }],
      'fix-requirements-l1-p2': [{ key: 'code:specs:r1', resolution: 'fixed' }],
    },
    steps: {
      'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md'] }),
      'fix-requirements-l1-p2': (r) => ({ ...r, artifacts: ['.factory/specs/product/domain/DC-9.md'] }),
    },
    claims: {
      'review-product-l1-p2': [{ key: 'code:specs:r1', outcome: 'not_resolved' }],
      'review-product-l1-p3': [{ key: 'code:specs:r1', outcome: 'resolved' }],
    },
  })
  const claims = claimsOf(promptOf(run, 'review-product-l1-p3'))
  assert.ok(Array.isArray(claims), 'pass 3 heard no claim')
  const r1 = claims.find((c) => c.key === 'code:specs:r1')
  assert.ok(r1, 'the claim never reached pass 3')
  assert.deepEqual(r1.files, ['.factory/specs/product/domain/DC-9.md'], 'the pass-3 claim took round 1\'s files')
})

test('C1-3: a path two earlier steps wrote is named once in the third group\'s task', async () => {
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:d1', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:d2', location: { path: '.factory/specs/product/domain/DC-1.md' } }),
        finding({ key: 'code:specs:d3', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } }),
      ],
    },
    steps: {
      'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md'] }),
      'fix-domain-spec-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md'] }),
    },
  })
  const archTask = taskTextOf(run, 'fix-architecture-l1-p1')
  assert.ok(archTask.includes(`${CHANGED_BEFORE} [".factory/specs/product/BC-1.md"]`),
    `the third group's list is not the path once: ${archTask.slice(-260)}`)
})

test('C2-2: a path two earlier steps wrote is named once in the architect\'s task', async () => {
  // The ingest review's twin of the C1-3 dedupe: the analyzer and the product-owner both wrote
  // the same contract, and the architect is told it once. With the review loop's dedupe dropped
  // the task names the path twice, and this case fails red.
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:d1', severity: 'high', owner: 'codebase-analyzer' }),
        ingestFinding({ key: 'code:ing:d2', severity: 'high', owner: 'product-owner' }),
        ingestFinding({ key: 'code:ing:d3', severity: 'high', owner: 'architect' }),
      ],
    },
    steps: {
      'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/behavioral-contracts/BC-1.01.001.md'] }),
      'fix-product-owner-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/behavioral-contracts/BC-1.01.001.md'] }),
    },
  })
  const archTask = taskTextOf(run, 'fix-architect-l1-p1')
  assert.ok(archTask.includes(`${CHANGED_BEFORE} [".factory/specs/product/behavioral-contracts/BC-1.01.001.md"]`),
    `the third group's list is not the path once: ${archTask.slice(-260)}`)
})

test('C1-3: an ingest claim whose key no step resolved takes the handed step\'s artifacts', async () => {
  const run = await runIngest({
    findings: {
      'review-adversary-l1-p1': [
        ingestFinding({ key: 'code:ing:f1', severity: 'high', owner: 'codebase-analyzer' }),
      ],
    },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: ['.factory/analysis/codebase/module-core.md'] }) },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:ing:f1', outcome: 'resolved' }] },
  })
  const claims = claimsOf(promptOf(run, 'review-adversary-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const f1 = claims.find((c) => c.key === 'code:ing:f1')
  assert.ok(f1, 'the claim never reached pass 2')
  assert.deepEqual(f1.files, ['.factory/analysis/codebase/module-core.md'], 'the claim lost the handed step\'s files')
})

// ------------------------------------------------- r2-C2-1: the differential over a generated grid

// The wall clause both pages rule, stated from the pages and not read off the scripts: backslashes
// read as slashes, dot segments resolved first, the two segments compared with their ASCII letters
// folded; a spelling is held when its first segment is `holdout` or when a `.factory` segment
// stands directly before a `holdout` one (ORCH-1776, laid beside the ingest review's shownPath and,
// since this pass, beside the specification loop's).
const SEGMENTS = (raw) => {
  const segs = []
  for (const seg of String(raw).split('\\').join('/').split('/')) {
    if (seg === '..' && segs.length && segs[segs.length - 1] !== '..') segs.pop()
    else if (seg && seg !== '.') segs.push(seg)
  }
  return segs
}
const foldSeg = (s) => s.replace(/[A-Z]/g, (c) => c.toLowerCase())
const clauseHolds = (raw) => {
  const segs = SEGMENTS(raw)
  if (segs.length && foldSeg(segs[0]) === 'holdout') return true
  for (let i = 0; i + 1 < segs.length; i++)
    if (foldSeg(segs[i]) === '.factory' && foldSeg(segs[i + 1]) === 'holdout') return true
  return false
}
// The first readings, premises this pass did not change, each stated from its page: the ingest
// review's is the prelude's own wall (a location under a `.factory/holdout/` tree, the path read
// as text); the specification loop's is ::shown (the place behind the first `.factory` segment
// under specs/product, specs/architecture or specs/ux).
const preludeHolds = (raw) => {
  let p = SEGMENTS(raw).join('/')
  const at = p.lastIndexOf('/.factory/')
  if (at >= 0) p = p.slice(at + '/.factory/'.length)
  else if (p.startsWith('.factory/')) p = p.slice('.factory/'.length)
  return p === 'holdout' || p.startsWith('holdout/')
}
const featureShows = (raw) => {
  // ::placeOf's own reading, stated from the page and not from the code: dot segments resolved
  // first, a `..` that leaves the root leaving no place; the place behind the FIRST `.factory`
  // segment lies under specs/product, specs/architecture or specs/ux.
  const segs = []
  for (const seg of String(raw).split('\\').join('/').split('/')) {
    if (seg === '..') {
      if (!segs.length || segs[segs.length - 1] === '..') return false
      segs.pop()
    } else if (seg && seg !== '.') segs.push(seg)
  }
  const at = segs.indexOf('.factory')
  const place = at >= 0 ? segs.slice(at + 1).join('/') : segs.join('/')
  return ['specs/product', 'specs/architecture', 'specs/ux'].some((d) => place === d || place.startsWith(`${d}/`))
}
const namedByIngest = (sp) => !preludeHolds(sp) && !clauseHolds(sp)
const namedByFeature = (sp) => featureShows(sp) && !clauseHolds(sp)

// The grid, generated in the test from the dimensions the second confirmation's walk used: the
// prefixes, the casings of the factory segment and near misses of it, the separators, the dot
// parts, the casings of the holdout segment and near misses of it, and the tails. Casings of a
// segment cross every structural form; a near miss of a segment crosses the plain forms, so the
// walk keeps the class cells and stays inside a world of at most 40 artifacts a step.
const STRUCTURAL = [
  '{F}/{H}/HS.md', '{F}/{H}', '{F}/{H}/', './{F}/{H}/HS.md', '{F}/./{H}/HS.md', '{F}/specs/../{H}/HS.md',
  '{F}/{H}/../{H}/HS.md', '{F}//{H}/HS.md', '{F}\\{H}\\HS.md', '{F}\\{H}/HS.md', '/abs/{F}/{H}/HS.md',
  'file:///proj/{F}/{H}/HS.md', 'sub/{F}/{H}/HS.md', '{F}/{H}/sub/.factory/specs/BC.md', '{F}/x/{F}/{H}/HS.md',
  'x/../{F}/{H}/HS.md', '{H}/HS.md', 'docs/{H}/HS.md',
]
const FACTORY_SEGS = ['.factory', '.FACTORY', '.Factory', '.factory.bak', 'factory']
const HOLDOUT_SEGS = ['holdout', 'Holdout', 'HOLDOUT']
const HOLDOUT_NEAR = ['holdouts', 'holdout-notes', 'xholdout']
const generatedGrid = () => {
  const out = []
  const push = (s) => { if (!out.includes(s)) out.push(s) }
  for (const t of STRUCTURAL) for (const F of FACTORY_SEGS) {
    for (const H of [...HOLDOUT_SEGS, ...HOLDOUT_NEAR]) {
      const full = ['{F}/{H}/HS.md', '{F}/{H}', '{F}/{H}/', '{F}/{H}/sub/.factory/specs/BC.md', '{F}/x/{F}/{H}/HS.md']
      if (full.includes(t) || HOLDOUT_SEGS.includes(H)) push(t.split('{F}').join(F).split('{H}').join(H))
    }
  }
  return out
}
// The ten spellings the second pass's report measured in the specification loop, the six ordinary
// paths beside them, and the single cells that turn each of the differential's breaks.
const TEN = [
  'holdout/.factory/specs/product/BC-start.md', 'holdout/sub/.factory/specs/product/BC-nested2.md',
  './holdout/.factory/specs/architecture/A-start.md', '.Factory/holdout/sub/.factory/specs/product/BC-x.md',
  '.FACTORY/Holdout/sub/.factory/specs/product/BC-x.md', '.Factory/holdout/sub/.factory/specs/architecture/A-x.md',
  '.FACTORY/HOLDOUT/.factory/specs/product/BC-y.md', 'Holdout/.factory/specs/product/BC-start.md',
  '.factory/specs/product/sub/.factory/holdout/HS.md', '.factory/specs/architecture/x/.factory/holdout/HS.md',
]
const ORDINARY = [
  '.factory/specs/product/BC-holdout.md', '.factory/holdout/../specs/product/BC-back-out.md',
  '/proj/.factory/specs/product/BC-abs.md', 'repos/api/.factory/specs/product/BC-hub.md',
  'x/.Factory/y/.factory/specs/product/BC.md', '.factory/holdout/../specs/product/BC-back.md',
]
const BREAK_CELLS = ['.Factory/holdouts/x/.factory/specs/product/BC.md', '.factory/specs/product/holdout/HS.md',
  '.factory/specs/product/x/.factory/holdout', 'docs/holdout/HS.md']
// The floor spellings, in the grid exactly: the holdout folder folded behind a `.factory` whose
// prelude reading (case exact) calls it outside, and a near miss of the factory segment beside it.
const FLOOR = ['.factory/x/.factory/HOLDOUT', '.factory/x/.factory.bak/HOLDOUT']
// The specification loop's grid: cells whose tail ::shown shows, so the clause decides and not
// ::shown alone (the grid the ingest case walks ends in tails ::shown never shows, and ::shown
// hides it before the clause is asked). The dimensions of the second confirmation's walk, crossed:
// the casings of the factory segment and its near misses; the separators '/', '\' and '//'; the
// dot parts '', './' and 'specs/../'; the casings of the holdout segment and its near misses; two
// shapes - the holdout folder first, typed from the state folder, and a `.factory/holdout` pair
// behind a shown place -; and the product, architecture and ux tails. The seven prefixes ('',
// './', '../', '/abs/', 'file:///p/', 'sub/', 'repos/api/') rotate over the cells, so each
// reaches the clause on some of them; a '..' that leaves the root has no place (::placeOf's rule
// the oracle states), so its cells stay unnamed either way.
const FEATURE_PREFIXES = ['', './', '../', '/abs/', 'file:///p/', 'sub/', 'repos/api/']
const FEATURE_SEPS = ['/', '\\', '//']
const FEATURE_DOTS = ['', './', 'specs/../']
const FEATURE_PARTS = ['product', 'architecture', 'ux']
const featureGrid = () => {
  const out = []
  const push = (s) => { if (!out.includes(s)) out.push(s) }
  for (const F of FACTORY_SEGS) for (const sep of FEATURE_SEPS) for (const dot of FEATURE_DOTS) {
    // The dot strand sits between specs and the tail and resolves away: the place behind the
    // first `.factory` segment stays under specs/<part>, so ::shown shows every cell.
    const mid = dot === '' ? '' : dot === './' ? `.${sep}` : `specs${sep}..${sep}`
    for (const H of [...HOLDOUT_SEGS, ...HOLDOUT_NEAR]) for (const part of FEATURE_PARTS) {
      // The holdout folder first, typed from the state folder: held by the clause's start rule
      // for a holdout casing, named for a near miss.
      push(`${H}${sep}.${F}${sep}specs${sep}${mid}${part}${sep}BC-g.md`)
      // A `.factory/holdout` pair behind a shown place: ::shown reads the first `.factory`
      // segment, the pair stands behind it.
      push(`.${F}${sep}specs${sep}${part}${sep}${mid}x${sep}.${F}${sep}${H}${sep}HS.md`)
    }
  }
  return out.map((one, at) => `${FEATURE_PREFIXES[at % FEATURE_PREFIXES.length]}${one}`)
}
const CHUNK = 39
const chunksOf = (list) => {
  const chunks = []
  for (let at = 0; at < list.length; at += CHUNK) chunks.push(list.slice(at, at + CHUNK))
  return chunks.length ? chunks : [[]]
}
const answerShape = (r) => [r.result && r.result.status, Boolean(r.error)]

test('r2-C2-1: the differential over a generated grid - no held spelling and no near miss moves in the ingest review\'s hand-overs', async () => {
  const spellings = [...new Set([...generatedGrid(), ...TEN, ...ORDINARY, ...BREAK_CELLS, ...FLOOR])]
  const chunks = chunksOf(spellings)
  for (let at = 0; at < chunks.length; at++) {
    const [first, second, third] = [chunks[at], chunks[(at + 1) % chunks.length], chunks[(at + 2) % chunks.length]]
    const artifactsOf = (chunk, ordinary) => [...chunk, ordinary]
    const run = await runIngest({
      findings: {
        'review-adversary-l1-p1': [
          ingestFinding({ key: 'code:ing:g1', severity: 'high', owner: 'codebase-analyzer' }),
          ingestFinding({ key: 'code:ing:g2', severity: 'high', owner: 'product-owner' }),
          ingestFinding({ key: 'code:ing:g3', severity: 'high', owner: 'architect' }),
        ],
      },
      resolutions: {
        'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:g1', resolution: 'fixed' }],
        'fix-product-owner-l1-p1': [{ key: 'code:ing:g2', resolution: 'fixed' }],
        'fix-architect-l1-p1': [{ key: 'code:ing:g3', resolution: 'fixed' }],
      },
      steps: {
        'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: artifactsOf(first, '.factory/analysis/codebase/module-core.md') }),
        'fix-product-owner-l1-p1': (r) => ({ ...r, artifacts: artifactsOf(second, '.factory/specs/product/behavioral-contracts/BC-1.01.001.md') }),
        'fix-architect-l1-p1': (r) => ({ ...r, artifacts: artifactsOf(third, '.factory/specs/architecture/overview.md') }),
      },
      claims: at === 0 ? { 'review-adversary-l1-p2': [{ key: 'code:ing:g3', outcome: 'resolved' }] } : {},
    })
    assert.equal(run.error, null, `world ${at} threw: ${run.error}`)
    // Every spelling the oracle holds stays out of a later fixer's list, every other spelling is
    // named: the lists are the whole expected answer, not excerpts.
    const ownerList = artifactsOf(first, '.factory/analysis/codebase/module-core.md').filter(namedByIngest)
    const archList = [...first.filter(namedByIngest), '.factory/analysis/codebase/module-core.md',
      ...second.filter(namedByIngest), '.factory/specs/product/behavioral-contracts/BC-1.01.001.md']
    assert.ok(taskTextOf(run, 'fix-product-owner-l1-p1').includes(`${CHANGED_BEFORE} ${JSON.stringify(ownerList)}`),
      `world ${at}: the owner's list is not the oracle's (${ownerList.length} paths)`)
    assert.ok(taskTextOf(run, 'fix-architect-l1-p1').includes(`${CHANGED_BEFORE} ${JSON.stringify(archList)}`),
      `world ${at}: the architect's list is not the oracle's (${archList.length} paths)`)
    if (at === 0) {
      const claims = claimsOf(promptOf(run, 'review-adversary-l1-p2'))
      assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
      const g3 = claims.find((c) => c.key === 'code:ing:g3')
      assert.ok(g3, 'the architect\'s claim never reached pass 2')
      const files = artifactsOf(third, '.factory/specs/architecture/overview.md').filter(namedByIngest)
      assert.deepEqual(g3.files, files, 'a claim\'s files are not the oracle\'s')
      assert.ok(files.includes('.factory/specs/architecture/overview.md'), 'the ordinary path left the claim\'s files')
    }
  }
  // The floor: a world whose artifacts hold `` and `.` ends with the same status as the world
  // without them, so the mask never throws on an artifact that resolves to no segment.
  const oddArtifacts = ['', '.', '.factory/analysis/codebase/module-core.md']
  const withOdd = await runIngest({
    findings: { 'review-adversary-l1-p1': [ingestFinding({ key: 'code:ing:o1', severity: 'high', owner: 'codebase-analyzer' })] },
    resolutions: { 'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:o1', resolution: 'fixed' }] },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: oddArtifacts }) },
  })
  const withoutOdd = await runIngest({
    findings: { 'review-adversary-l1-p1': [ingestFinding({ key: 'code:ing:o1', severity: 'high', owner: 'codebase-analyzer' })] },
    resolutions: { 'fix-codebase-analyzer-l1-p1': [{ key: 'code:ing:o1', resolution: 'fixed' }] },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, artifacts: [oddArtifacts[2]] }) },
  })
  assert.deepEqual(answerShape(withOdd), answerShape(withoutOdd), 'the empty and dot artifacts moved the run\'s status')
})

test('r2-C2-1: the differential over a generated grid - no held spelling and no near miss moves in the specification loop\'s hand-overs', async () => {
  const spellings = [...new Set([...featureGrid(), ...TEN, ...ORDINARY, ...BREAK_CELLS, ...FLOOR])]
  // The grid reaches the clause: it holds cells ::shown shows and the clause holds, and cells
  // ::shown shows that the clause leaves named - the case decides by the clause, not by ::shown.
  assert.ok(spellings.some((s) => featureShows(s) && clauseHolds(s)), 'the grid holds no shown spelling the clause holds')
  assert.ok(spellings.some((s) => featureShows(s) && !clauseHolds(s)), 'the grid holds no shown spelling the clause leaves named')
  const chunks = chunksOf(spellings)
  for (let at = 0; at < chunks.length; at++) {
    const [first, second] = [chunks[at], chunks[(at + 1) % chunks.length]]
    const run = await runFeature({
      routes: [routeResult({ route: 'standard', readiness: [] })],
      limits: { passes: 3 },
      findings: {
        'review-product-l1-p1': [finding({ key: 'code:specs:w1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } })],
        'review-architecture-l1-p1': [finding({ key: 'code:specs:w2', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } })],
      },
      resolutions: {
        'fix-requirements-l1-p1': [{ key: 'code:specs:w1', resolution: 'fixed' }],
        'fix-architecture-l1-p1': [{ key: 'code:specs:w2', resolution: 'fixed' }],
      },
      steps: {
        'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: [...first, '.factory/specs/product/BC-1.md'] }),
        'fix-architecture-l1-p1': (r) => ({ ...r, artifacts: [...second, '.factory/specs/architecture/overview.md'] }),
      },
      claims: { 'review-architecture-l1-p2': [{ key: 'code:specs:w2', outcome: 'not_resolved' }] },
    })
    assert.equal(run.error, null, `world ${at} threw: ${run.error}`)
    const archTask = taskTextOf(run, 'fix-architecture-l1-p1')
    const firstList = [...first, '.factory/specs/product/BC-1.md'].filter(namedByFeature)
    assert.ok(archTask.includes(`${CHANGED_BEFORE} ${JSON.stringify(firstList)}`),
      `world ${at}: the architect's list is not the oracle's (${firstList.length} paths)`)
    // A claim's files in every world, so the claim reader's own clause (the one the row
    // feat-claims-reader-without-clause takes off) is guarded by the case too.
    const claims = claimsOf(promptOf(run, 'review-architecture-l1-p2'))
    assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
    const w2 = claims.find((c) => c.key === 'code:specs:w2')
    assert.ok(w2, 'the architect\'s claim never reached pass 2')
    const files = [...second, '.factory/specs/architecture/overview.md'].filter(namedByFeature)
    assert.deepEqual(w2.files, files, 'a claim\'s files are not the oracle\'s')
    assert.ok(files.includes('.factory/specs/architecture/overview.md'), 'the ordinary path left the claim\'s files')
  }
  // The floor here too: `` and `.` among the artifacts end with the same status as the world
  // without them, and the later fixer's list is the oracle's still (the two odd artifacts name
  // nothing and hide nothing: shown() holds them, the clause's start check passes them).
  const base = {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 3 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:specs:w3', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } })],
      'review-architecture-l1-p1': [finding({ key: 'code:specs:w4', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } })],
    },
    resolutions: {
      'fix-requirements-l1-p1': [{ key: 'code:specs:w3', resolution: 'fixed' }],
      'fix-architecture-l1-p1': [{ key: 'code:specs:w4', resolution: 'fixed' }],
    },
    claims: { 'review-architecture-l1-p2': [{ key: 'code:specs:w4', outcome: 'not_resolved' }] },
  }
  const oddSteps = {
    'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['', '.', '.factory/specs/product/BC-1.md'] }),
    'fix-architecture-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/architecture/overview.md'] }),
  }
  const plainSteps = {
    'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/product/BC-1.md'] }),
    'fix-architecture-l1-p1': (r) => ({ ...r, artifacts: ['.factory/specs/architecture/overview.md'] }),
  }
  const withOdd = await runFeature({ ...base, steps: oddSteps })
  const withoutOdd = await runFeature({ ...base, steps: plainSteps })
  assert.deepEqual(answerShape(withOdd), answerShape(withoutOdd), 'the empty and dot artifacts moved the run\'s status')
  for (const run of [withOdd, withoutOdd]) {
    const archTask = taskTextOf(run, 'fix-architecture-l1-p1')
    assert.ok(archTask.includes(`${CHANGED_BEFORE} [".factory/specs/product/BC-1.md"]`),
      `the architect's list is not the oracle's when the artifacts hold the odd forms: ${archTask.slice(-260)}`)
  }
})
