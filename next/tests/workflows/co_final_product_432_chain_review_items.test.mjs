// The ingest chain's review items (ORCH-1865): the chain's extraction review — the adversary,
// whom the holdout wall denies — is handed the analyze step's artifacts only as far as the
// review loop's own mask shows them (the script's shownPath, ORCH-1776's reading: the prelude's
// wall plus a holdout segment behind any .factory segment, a holdout at the path's start, the
// ASCII letters of both segments folded). Run:
//   node --test tests/workflows/co_final_product_432_chain_review_items.test.mjs
// The staged worlds play the shipped plugins/vsdd-factory/workflows/ingest.js through the landed
// scenario harness, with the four spellings of the finding beside one analysis file.

import test from 'node:test'
import assert from 'node:assert/strict'
import { runIngest } from './ingest_scenario.mjs'

// The four spellings the finding played, walled by at least one reading of the mask: the
// prelude's own (behind the path's last .factory), a holdout behind any .factory segment, a
// holdout at the path's start, and the folded casing of the holdout folder's name.
const WALLED_ARTIFACTS = [
  '.factory/holdout/HS-001.md',
  '.factory/holdout/sub/.factory/specs/product/BC-nested.md',
  '.factory/Holdout/HS-009.md',
  'holdout/HS-007.md',
]
// The one plain item beside them: the analysis file the analyze step wrote, which no reading
// walls and whose name the review must still carry.
const ANALYSIS_FILE = '.factory/analysis/codebase/module-core.md'

const ITEMS = (prompt, at) => {
  const line = /The items to review: (\[.*?\])\. Copy into reviewed_sha/.exec(prompt || '')
  assert.ok(line, `${at}: the chain review task names its items to review`)
  return JSON.parse(line[1])
}

test('chain::review_items: the extraction review is handed no path behind the holdout wall', async () => {
  const run = await runIngest({
    steps: { 'analyze-m-core': (r) => ({ ...r, artifacts: [...WALLED_ARTIFACTS, ANALYSIS_FILE] }) },
  })
  assert.equal(run.error, null, String(run.error))
  const review = (run.calls || []).find((c) => (c.label || '').includes(' · review-m-core-l1-p1 '))
  assert.ok(review, 'the chain ran its extraction review')
  assert.equal(review.agentType, 'vsdd-factory:adversary', 'the chain reviewer is the adversary, whom the wall denies')
  const items = ITEMS(review.prompt, 'review-m-core-l1-p1')
  assert.deepEqual(items, [ANALYSIS_FILE],
    'the review items are the analyze step\'s artifacts the mask shows, the analysis file alone')
  // The mask takes no path that is not shown, and keeps every shown one: none of the four
  // spellings is named, the analysis file is.
  for (const walled of WALLED_ARTIFACTS) {
    assert.ok(!items.includes(walled), `the review was given the walled artifact ${walled}`)
  }
  assert.ok(items.includes(ANALYSIS_FILE), 'the review lost the plain analysis file beside the walled ones')
  // The kept world: the chain still converges on its first pass and the run ends needs_human,
  // the clean run's own end (the spec decision opens at the close).
  assert.equal(run.result.status, 'needs_human')
})

test('chain::review_items: with every artifact walled the review names the chain\'s own item', async () => {
  // The mask shows none of the analyze step's artifacts: the chain's own items stand (the
  // module's analysis file), the same rule as for a step that returns no artifact - an empty
  // items list would hand the reviewer nothing and let an extraction converge unexamined
  // (the close-out's empty-mask finding on ORCH-1865).
  const run = await runIngest({
    steps: { 'analyze-m-core': (r) => ({ ...r, artifacts: [...WALLED_ARTIFACTS] }) },
  })
  assert.equal(run.error, null, String(run.error))
  const review = (run.calls || []).find((c) => (c.label || '').includes(' · review-m-core-l1-p1 '))
  assert.ok(review, 'the chain ran its extraction review')
  const items = ITEMS(review.prompt, 'review-m-core-l1-p1')
  assert.equal(items.length, 1, `the review names the chain's one own item, got ${JSON.stringify(items)}`)
  assert.ok(String(items[0]).endsWith('/module-core.md'),
    `the item is the chain's analysis file, got ${items[0]}`)
  for (const walled of WALLED_ARTIFACTS) {
    assert.ok(!items.includes(walled), `the review was given the walled artifact ${walled}`)
  }
  assert.equal(run.result.status, 'needs_human')
})

test('chain::review_items: with no artifacts from the analyze step the review still names the chain\'s own item', async () => {
  // The forbidden direction guarded from the other side: the items the script names itself —
  // the analysis file of the chain — are named as before, artifacts or none.
  const run = await runIngest({})
  assert.equal(run.error, null, String(run.error))
  const review = (run.calls || []).find((c) => (c.label || '').includes(' · review-m-core-l1-p1 '))
  assert.ok(review, 'the chain ran its extraction review')
  const items = ITEMS(review.prompt, 'review-m-core-l1-p1')
  assert.equal(items.length, 1, 'the review names the chain\'s one own item')
  assert.ok(String(items[0]).endsWith('/module-core.md'), `the item is the chain's analysis file, got ${items[0]}`)
  assert.equal(run.result.status, 'needs_human')
})
