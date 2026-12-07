// The resume-after-the-merge scenarios (ORCH-61): a story run started again with its position
// already `delivered` returns a result that names the merge, whichever session delivered it.
// The fields are the closure's delivery.merged_sha and delivery.pr, read back through the
// delivery command's own re-attach (path 12) — never a second delivery, never the unit head.
// Run: node --test tests/workflows/story_resume.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { unit, SCENARIOS, runStory } from './story_scenario.mjs'

const named = (run, name) => run.calls.filter((c) => (c.label || '').includes(` · ${name} `) || (c.label || '').endsWith(` · ${name}`))
const first = (run, name) => named(run, name)[0]
const names = (run) => run.calls.map((c) => /· ([a-z0-9-]+)/.exec(c.label)?.[1])

const CHILD_ARGS = (u) => ({
  story: u.id, position: u, run_id: 'r1', project_dir: '/proj', plugin_root: '/plugin', tier: null,
  limits: { agents: 40, passes: 3, delivery_rounds: 3, attempts: 2, spikes_per_step: 2, spikes_per_run: 6, story_agents: 3 },
})

test('a run resumed after the merge names the closure merge, not the unit head', async () => {
  const run = await runStory({ unit: unit({ position: 'delivered', head: 'bh1' }) })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  // The read-back is one more delivery relay beside the survey and the close.
  assert.deepEqual(names(run), ['survey', 'deliver-1', 'close'])
  assert.equal(run.result.status, 'done')
  // The fields and the summary come from the closure's record; the unit's head (bh1, the branch
  // tip where the worktree survived the cleanup) is taken nowhere.
  assert.equal(run.result.merged_sha, 'm1')
  assert.equal(run.result.pr, '')
  assert.ok(run.result.summary.includes('m1'), `the summary names no merge: ${run.result.summary}`)
  assert.ok(!run.result.summary.includes('bh1'), `the summary fell back to the head: ${run.result.summary}`)
  // The read-back is the delivery command's re-attach for this run, not another gate or a survey.
  const deliver = first(run, 'deliver-1')
  assert.ok(deliver, 'no delivered read-back relay ran')
  assert.match(deliver.prompt, /story deliver --story S-1\.01 --run r1 --wait 540 --json/)
})

test('a resumed delivered story in pr mode carries the link and the merge commit', async () => {
  // The pull request's head (ph1) is the branch tip; the merge commit (m9) differs, and the
  // delivery's record holds both, the link with the merge.
  const run = await runStory({
    unit: unit({ position: 'delivered', head: 'ph1' }),
    deliveries: [{
      ok: true, error: '', state: 'merged', pr: 'https://git.example/acme/app/pull/7',
      merged_sha: 'm9', detail: '', reviewed_sha: 'rv9', changed_files: [], diff_patch: '', needs_person: '', hand_items: [],
    }],
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, 'm9')
  assert.equal(run.result.pr, 'https://git.example/acme/app/pull/7')
  assert.ok(run.result.summary.includes('m9'), run.result.summary)
})

test('a resumed delivered story whose read-back names no merge claims none', async () => {
  // A lost clerk answer (twice), or a refused re-attach: the run still ends done, the fields
  // stay empty, and the summary says the merge could not be read back — it never takes the
  // unit head (bh1) for the merge, so the fields and the summary agree.
  const run = await runStory({
    unit: unit({ position: 'delivered', head: 'bh1' }),
    deliveries: [{ ok: false, state: '', error: 'The clerk step returned nothing, twice.', hand_items: [] }],
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.deepEqual(names(run), ['survey', 'deliver-1', 'close'])
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, '')
  assert.equal(run.result.pr, '')
  assert.ok(run.result.summary.includes('could not be read back'), run.result.summary)
  assert.ok(!run.result.summary.includes('bh1'), `the summary fell back to the head: ${run.result.summary}`)
  assert.ok(!run.result.summary.includes('is merged at'), `the summary claims a merge: ${run.result.summary}`)
  // The branch ends done, not failed: the close relay carries no --outcome failed (the end word
  // is otherwise invisible here, the harness's checkpoint answering done whatever the word).
  const close = first(run, 'close')
  assert.ok(close, 'no close relay ran')
  assert.doesNotMatch(close.prompt, /--outcome failed/)
})

test('a child whose delivered read-back names no merge ends done with empty fields', async () => {
  // The child variant pins the end word itself: a child returns at once (no close relay), so the
  // word lands in the result the parent script reads (fix-story-resume-C2-1).
  const u = unit({ position: 'delivered', head: 'bh1' })
  const run = await runStory({
    unit: u,
    args: CHILD_ARGS(u),
    deliveries: [{ ok: false, state: '', error: 'The clerk step returned nothing, twice.', hand_items: [] }],
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.deepEqual(names(run), ['deliver-1'])
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, '')
  assert.equal(run.result.pr, '')
  assert.ok(run.result.summary.includes('could not be read back'), run.result.summary)
  assert.ok(!run.result.summary.includes('bh1'), `the summary fell back to the head: ${run.result.summary}`)
})

test('an ordinary run is unchanged: its own delivery fills the fields once', async () => {
  const run = await runStory(SCENARIOS.clean)
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(names(run), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, 'm1')
})

test('a child resumed after the merge hands the fields to its parent', async () => {
  // A wave starts a child with a.position set: no survey, no close — the delivered read-back
  // runs, and the child's result carries the closure's fields to the script that reads results.
  const u = unit({ position: 'delivered', head: 'bh1' })
  const run = await runStory({ unit: u, args: CHILD_ARGS(u) })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.deepEqual(names(run), ['deliver-1'])
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, 'm1')
  assert.equal(run.result.pr, '')
  assert.ok(run.result.summary.includes('m1'), run.result.summary)
})
