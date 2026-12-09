// The round co-final-product-373: the specification loop's mask over a bare path (ORCH-1864).
// workflows/spec.js::shownPath decides which artifact paths reach a later fixer ("Changed in
// this round before you:") and a reviewer (a claim's `files`). Its place reading cuts at the
// LAST `.factory` segment, so a path the tool's state/steps.py::under_holdout reads as inside
// the holdout wall — a `.factory/holdout` pair anywhere in it, or a holdout segment at the
// path's start — is named in the spelling a nested `.factory` maps it into specs/. Written red
// first through the landed harness (tests/workflows/spec_scenario.mjs, stand-in agents; no real
// program): the finding's twelve spellings and the four dot-segment and empty-segment forms
// (DD/E) beside ordinary paths among the artifacts of fix-requirements-l1-p1, so every clause of
// the mask has a discriminating path here — the start clause (spellings 3, 4, 5), the pair
// clause (1, 2, 6, 7, 8, 9, 12), the ASCII fold (6, 7, 9, 11), the backslash reading (10), the
// dot segments (5, DD-1, DD-2), the empty segments (E-1, E-2).
//
//   node --test tests/workflows/spec_shown_path_wall.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runSpec, finding } from './spec_scenario.mjs'

// The twelve spellings the finding measured — five the tool's own under_holdout reads as
// inside, seven that a file system folding ASCII case or reading backslashes opens inside,
// one the `.factory/holdout` pair of a nested tree — and the four dot-segment (`..` climb)
// and empty-segment (doubled slash) forms of the same rule. Each is shown by ::shown, so
// the mask alone hides it.
const WALL_SPELLINGS = [
  '.factory/holdout/sub/.factory/specs/product/BC-nested.md',
  '.factory/holdout/.factory/specs/product/BC-direct.md',
  'holdout/.factory/specs/product/BC-start.md',
  'holdout/sub/.factory/specs/product/BC-nested2.md',
  './holdout/.factory/specs/architecture/A-start.md',
  '.Factory/holdout/sub/.factory/specs/product/BC-x.md',
  '.FACTORY/Holdout/sub/.factory/specs/product/BC-x.md',
  '.Factory/holdout/sub/.factory/specs/architecture/A-x.md',
  '.FACTORY/HOLDOUT/.factory/specs/product/BC-y.md',
  '.factory\\Holdout\\sub\\.factory\\specs\\product\\BC-bs.md',
  'Holdout/.factory/specs/product/BC-start.md',
  'sub/.factory/holdout/x/.factory/specs/product/BC-member.md',
  'a/../holdout/.factory/specs/product/DD-1.md',
  '.factory/x/../holdout/.factory/specs/product/DD-2.md',
  '.factory//holdout/.factory/specs/product/E-1.md',
  'sub/.factory//holdout/x/.factory/specs/product/E-2.md',
]

// Paths the mask must keep naming: the ordinary forms and the near misses of the rule — a
// holdout segment with no `.factory` behind it and none at the start (`specs/product/holdout/`),
// a word that merely begins like it (`holdouts/`), an absolute ordinary form.
const ORDINARY = [
  'specs/product/BC-ok.md',
  '.factory/specs/product/BC-ok2.md',
  '/repo/.factory/specs/product/BC-ok3.md',
  'specs/architecture/A-ok.md',
  'specs/product/holdout/inner.md',
  'holdouts/.factory/specs/product/near.md',
]

const promptOf = (run, name) => (run.calls || []).find((c) => (c.label || '').includes(` · ${name} `))?.prompt || ''

const changedOf = (prompt) => {
  const m = /Changed in this round before you: (\[.*?\])\./.exec(prompt || '')
  try { return m ? JSON.parse(m[1]) : null } catch { return m ? m[1] : null }
}

const claimsOf = (prompt) => {
  const m = /Claims to verify from the last pass: (\[.*?\])\./.exec(prompt || '')
  try { return m ? JSON.parse(m[1]) : null } catch { return m ? m[1] : null }
}

// The one run both surfaces are read from: pass 1's requirements fixer claims the wall
// spellings beside the ordinary paths; the architecture fixer of the same pass — the later
// group of the round — is told what the round wrote before it, and pass 2's product reviewer
// is handed the claim with its `files`.
const runOnce = async (claimed) => runSpec({
  limits: { passes: 3 },
  findings: {
    'review-product-l1-p1': [finding({ key: claimed, severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } })],
    'review-architecture-l1-p1': [finding({ key: `${claimed}-a`, severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } })],
  },
  resolutions: { 'fix-requirements-l1-p1': [{ key: claimed, resolution: 'fixed' }] },
  steps: {
    'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: [...WALL_SPELLINGS, ...ORDINARY] }),
  },
  claims: {
    'review-product-l1-p2': [{ key: claimed, outcome: 'resolved' }],
    'review-architecture-l1-p2': [{ key: `${claimed}-a`, outcome: 'resolved' }],
  },
})

test('orch-1864: the wall spellings beside ordinary paths are named in no task of the loop', async () => {
  const run = await runOnce('code:specs:h1')
  assert.equal(run.problems.length, 0, `the contract broke: ${run.problems.join('; ')}`)
  assert.equal(run.result.verdicts[0].outcome, 'converged', `the loop moved: ${run.result.verdicts[0].outcome}/${run.result.verdicts[0].reason}`)

  // A later fixer is told no wall spelling among what the round wrote before it.
  const changed = changedOf(promptOf(run, 'fix-architecture-l1-p1'))
  assert.ok(Array.isArray(changed), 'the architecture fixer task holds no changed list')
  for (const spelling of WALL_SPELLINGS) {
    assert.ok(!changed.includes(spelling), `a wall path is named to the later fixer: ${spelling}`)
  }
  assert.deepEqual(changed, ORDINARY, 'the mask hid an ordinary path or reordered the named ones')

  // A claim's files carry none either.
  const claims = claimsOf(promptOf(run, 'review-product-l1-p2'))
  assert.ok(Array.isArray(claims), 'pass 2 heard no claim')
  const h1 = claims.find((c) => c.key === 'code:specs:h1')
  assert.ok(h1, 'the claim never reached pass 2')
  assert.deepEqual(h1.files, ORDINARY, 'a claim\'s files name a wall path or lost an ordinary one')
})

test('orch-1864: no ordinary path is newly hidden', async () => {
  const run = await runOnce('code:specs:n1')
  const changed = changedOf(promptOf(run, 'fix-architecture-l1-p1'))
  assert.ok(Array.isArray(changed), 'the architecture fixer task holds no changed list')
  // Direction two, held apart from the first test's exact list (was
  // `assert.deepEqual(changed, ORDINARY, 'the near misses of the rule are not all named')`,
  // which repeated the exact-list demand and failed under a leak with the misleading
  // message that a near miss was dropped): every ordinary path is still named, also
  // under a break that leaks wall paths beside them.
  for (const p of ORDINARY) {
    assert.ok(changed.includes(p), `an ordinary path left the changed list: ${p}`)
  }
  const claims = claimsOf(promptOf(run, 'review-product-l1-p2'))
  const n1 = (claims || []).find((c) => c.key === 'code:specs:n1')
  assert.ok(n1 && Array.isArray(n1.files), 'the near-miss claim lost its files')
  // Was `assert.deepEqual(n1.files, ORDINARY, ...)`: the same direction apart.
  for (const p of ORDINARY) {
    assert.ok(n1.files.includes(p), `an ordinary path left a claim's files: ${p}`)
  }
})
