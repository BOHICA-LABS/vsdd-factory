// The summary of a run delivered by pull request (ORCH-64): the merge is made on the remote and
// the project's local integration branch stays one commit behind it, so a pr summary says where
// the merge is and what was not moved, in words that leave the session nothing to do — it names
// the link, and tells no one to run a git command. The local summary stands unchanged.
// Run: node --test tests/workflows/story_pr_note.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { unit, SCENARIOS, runStory } from './story_scenario.mjs'

const names = (run) => run.calls.map((c) => /· ([a-z0-9-]+)/.exec(c.label)?.[1])

const LINK = 'https://git.example/acme/app/pull/7'
const MERGED_PR = { ok: true, error: '', state: 'merged', pr: LINK, merged_sha: 'm7', detail: '', reviewed_sha: 'rv7', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }

// The sentence itself, prefix and all: the pr summary says it whole, the local summary ends at
// the merge commit.
const PR_SUMMARY = `Story S-1.01 is merged at m7. Pull request ${LINK}. ` +
  "The merge is on the remote's branch: a delivery by pull request does not move the local branch of that name, and the factory reads the remote's. Nothing is left to run."
const LOCAL_SUMMARY = 'Story S-1.01 is merged at m1.'

test('a pr run carries the sentence and the link in its summary', async () => {
  const run = await runStory({ deliveries: [MERGED_PR] })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, 'm7')
  assert.equal(run.result.pr, LINK)
  assert.equal(run.result.summary, PR_SUMMARY, run.result.summary)
  // Words that leave nothing to do, and none that send the reader to git.
  assert.doesNotMatch(run.result.summary, /git (pull|merge)|fast-forward|your terminal/i, run.result.summary)
})

test('a local run summary is the one of today', async () => {
  const run = await runStory(SCENARIOS.clean)
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.equal(run.result.pr, '', 'the local delivery answers no link')
  assert.equal(run.result.summary, LOCAL_SUMMARY, run.result.summary)
})

test('a run resumed after the merge holds the sentence in pr mode', async () => {
  const run = await runStory({ unit: unit({ position: 'delivered', head: 'ph1' }), deliveries: [MERGED_PR] })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.summary, PR_SUMMARY, run.result.summary)
})

test('a child run in pr mode holds the sentence', async () => {
  const u = unit()
  const run = await runStory({
    unit: u,
    deliveries: [MERGED_PR],
    args: {
      story: u.id, position: u, run_id: 'r1', project_dir: '/proj', plugin_root: '/plugin',
      tier: null, limits: { agents: 40, passes: 3, delivery_rounds: 3, attempts: 2, spikes_per_step: 2, spikes_per_run: 6 },
    },
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.deepEqual(names(run), ['tests', 'implement', 'review-adversary-l1-p1', 'deliver-1'])
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.summary, PR_SUMMARY, run.result.summary)
})

test('a run that ends awaiting a merge holds no sentence', async () => {
  const run = await runStory(SCENARIOS.awaitingMerge)
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.equal(run.result.status, 'needs_human')
  assert.ok(run.result.summary.includes('https://example/pr/9'), run.result.summary)
  assert.doesNotMatch(run.result.summary, /Nothing is left to run|remote's branch/, run.result.summary)
})

test('a run that ends blocked holds no sentence', async () => {
  const run = await runStory(SCENARIOS.deliveryRefused)
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.equal(run.result.status, 'blocked')
  assert.doesNotMatch(run.result.summary, /Nothing is left to run|remote's branch|merged at/, run.result.summary)
})

test('the pr summary stays under the result cap', async () => {
  const longLink = `https://git.example/acme/${'a'.repeat(120)}/app/pull/7`
  const run = await runStory({ deliveries: [{ ...MERGED_PR, pr: longLink, merged_sha: 'm'.repeat(40) }] })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.ok(run.result.summary.length <= 600, `summary is ${run.result.summary.length} characters`)
  assert.equal(run.result.summary, PR_SUMMARY.replace(LINK, longLink).replace('m7.', `${'m'.repeat(40)}.`), run.result.summary)
})
