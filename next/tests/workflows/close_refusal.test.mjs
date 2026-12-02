// The close-refusal tests (ORCH-115, the round fix-close-refusal): in each of the four landed
// workflow scripts a close that answers ok false with no status and an error is an answer, not
// silence. The retry stays as it is; the refusing answer's word rides after the summary whole
// through the composer that cuts the summary to fit; the first answer's word survives a retry;
// 'The checkpoint did not answer' is said for true silence alone; a missing tool keeps its
// remedy; and an answer with a status is not asked twice.
//
// Run: node --test tests/workflows/close_refusal.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { SCENARIOS as INGEST, runIngest } from './ingest_scenario.mjs'
import { SCENARIOS as STORY, runStory } from './story_scenario.mjs'
import { SCENARIOS as SPEC, runSpec } from './spec_scenario.mjs'
import { SCENARIOS as PLAN, runPlan } from './plan_scenario.mjs'

// The error the finding was measured with: the real refusal the fix-spec-files confirmer got
// from `vsdd checkpoint spec` on a project with 100 specification files.
const ERR = 'the spec checkpoint could not finish: spec.json is 8088 bytes; the cap is 4000'
// The relay's own sentence, for a clerk that returned nothing twice (workflow-lib/prelude.js).
const RELAY_LOST = 'The clerk step returned nothing, twice.'

// Every close answer of these tests is a row of the script's own scenario file, changed only as
// the case needs: the unit team-claims is in flight and adds fields to every close row of these
// files, and a row written out here would lack them once its sync lands.
const SCRIPTS = [
  {
    name: 'ingest',
    run: runIngest,
    ref: INGEST.closeNotOnPath.close[0],
    silent: INGEST.closeSilentTwice.close[0],
    ok: INGEST.closeSilent.close[1],
  },
  {
    name: 'story',
    run: runStory,
    ref: STORY.closeNotOnPath.close[0],
    silent: STORY.closeSilentAlways.close[0],
    ok: STORY.closeSilentOnce.close[1],
  },
  {
    name: 'spec',
    run: runSpec,
    ref: SPEC.closeSilent.close[0],
    silent: SPEC.closeSilent.close[0],
    ok: SPEC.loopAtCap.close[0],
  },
  {
    name: 'plan',
    run: runPlan,
    ref: PLAN.closeNotOnPath.close[0],
    silent: PLAN.closeSilentAlways.close[0],
    ok: PLAN.closeSilentOnce.close[1],
  },
]

const named = (run, name) =>
  run.calls.filter((c) => (c.label || '').includes(` · ${name} `) || (c.label || '').endsWith(` · ${name}`))
const closeSteps = (run) => ({ close: named(run, 'close').length, retry: named(run, 'close-2').length })

// A deterministic error of an exact length, for the cut.
const sized = (n) => {
  const phrase = 'the cap is exceeded; '
  return phrase.repeat(Math.ceil(n / phrase.length)).slice(0, n)
}

for (const S of SCRIPTS) {
  const refErr = (err) => ({ ...S.ref, error: err })
  const withStatus = (err) => ({ ...S.ok, ok: false, status: 'partial', decisions: [], error: err })

  test(`${S.name}: a close that answered done says nothing of the close`, async () => {
    const run = await S.run({ close: [{ ...S.ok }] })
    assert.equal(run.error, null, run.error && run.error.message)
    if (run.problems) assert.deepEqual(run.problems, [])
    assert.equal(run.result.status, 'done')
    const summary = run.result.summary
    assert.ok(!summary.includes('did not close'), summary)
    assert.ok(!summary.includes('did not answer'), summary)
    assert.ok(!summary.includes('the run lock may still be held'), summary)
    assert.ok(!summary.includes(ERR), summary)
  })

  test(`${S.name}: a close that refuses twice is an answer, and its error rides whole`, async () => {
    const run = await S.run({ close: [refErr(ERR), refErr(ERR)] })
    assert.equal(run.error, null, run.error && run.error.message)
    if (run.problems) assert.deepEqual(run.problems, [])
    assert.equal(run.result.status, 'failed')
    const steps = closeSteps(run)
    assert.equal(steps.close, 1, 'the close did not run once')
    assert.equal(steps.retry, 1, 'the close was not asked once more')
    const summary = run.result.summary
    assert.ok(summary.length <= 600, `the summary is ${summary.length} characters`)
    assert.ok(summary.endsWith(ERR), `the error is not the summary's end: ${summary}`)
    assert.ok(summary.includes('did not close run r1'), summary)
    assert.ok(summary.includes('the run lock may still be held'), summary)
    assert.ok(!summary.includes('did not answer'), summary)
  })

  test(`${S.name}: true silence alone says the checkpoint did not answer`, async () => {
    const run = await S.run({ close: [{ ...S.silent, error: '' }, { ...S.silent, error: RELAY_LOST }] })
    assert.equal(run.error, null, run.error && run.error.message)
    assert.equal(run.result.status, 'failed')
    assert.equal(run.result.summary, 'The checkpoint did not answer for run r1; the run lock may still be held.')
  })

  test(`${S.name}: a missing tool at the close keeps its remedy, not the lost-checkpoint words`, async () => {
    const run = await S.run({ close: [{ ...S.ref, error: 'vsdd_not_on_path' }, { ...S.ref, error: 'vsdd_not_on_path' }] })
    assert.equal(run.result.status, 'failed')
    const summary = run.result.summary
    assert.ok(summary.includes('vsdd_not_on_path'), `the summary does not name the cause: ${summary}`)
    assert.ok(summary.includes('Start a new session'), `the summary does not name the remedy: ${summary}`)
    assert.ok(!summary.includes('did not answer'), summary)
    assert.ok(!summary.includes('did not close'), summary)
  })

  test(`${S.name}: a refusal, then an answer that is not done: the second's status, the first's word`, async () => {
    const run = await S.run({ close: [refErr(ERR), { ...S.ok, status: 'partial', decisions: [] }] })
    assert.equal(run.error, null, run.error && run.error.message)
    assert.equal(run.result.status, 'partial')
    assert.equal(closeSteps(run).retry, 1, 'the close was not asked once more')
    assert.ok(run.result.summary.endsWith(ERR), `the first answer's word is lost: ${run.result.summary}`)
  })

  test(`${S.name}: a refusal, then done, ends with the clean close's own summary`, async () => {
    const clean = await S.run({ close: [{ ...S.ok }] })
    const run = await S.run({ close: [refErr(ERR), { ...S.ok }] })
    assert.equal(run.result.status, 'done')
    assert.equal(clean.result.status, 'done')
    assert.equal(run.result.summary, clean.result.summary, 'a close that then succeeded has nothing to explain')
  })

  test(`${S.name}: an answer that refuses with a status is not asked twice, and its error rides`, async () => {
    const run = await S.run({ close: [withStatus(ERR)] })
    const steps = closeSteps(run)
    assert.equal(steps.close, 1)
    assert.equal(steps.retry, 0, 'an answer with a status was asked once more')
    assert.equal(run.result.status, 'partial')
    assert.ok(run.result.summary.endsWith(ERR), `the error is lost: ${run.result.summary}`)
  })

  test(`${S.name}: the cut keeps a fitting error whole and leaves exactly 600 for one that is not`, async () => {
    const e580 = sized(580)
    const fit = await S.run({ close: [withStatus(e580)] })
    assert.ok(fit.result.summary.length <= 600, `the summary is ${fit.result.summary.length} characters`)
    assert.ok(fit.result.summary.endsWith(e580), `the 580-character error did not ride whole: ${fit.result.summary.slice(-30)}`)
    const e700 = sized(700)
    const cut = await S.run({ close: [withStatus(e700)] })
    assert.equal(cut.result.summary.length, 600, `the cut left ${cut.result.summary.length}`)
  })
}

// The paths with a reason of their own: what the path said is kept, and the close's word rides
// after it whole.
test('ingest: a blocked stop keeps its reason and the refusing close speaks after it', async () => {
  const run = await runIngest({ ...INGEST.mapEmpty, close: [
    { ...INGEST.closeNotOnPath.close[0], error: ERR },
    { ...INGEST.closeNotOnPath.close[0], error: ERR },
  ] })
  assert.equal(run.error, null, run.error && run.error.message)
  assert.equal(run.result.status, 'failed')
  const summary = run.result.summary
  assert.ok(summary.startsWith('The map of the codebase still fails the gate'), `the path's reason is lost: ${summary}`)
  assert.ok(summary.includes('did not close run r1'), summary)
  assert.ok(summary.endsWith(ERR), `the error is not the summary's end: ${summary}`)
})

test('story: a failed survey that opened a run keeps its reason and the refusing close speaks after it', async () => {
  const run = await runStory({ ...STORY.surveyOpenedRun, close: [
    { ...STORY.closeNotOnPath.close[0], error: ERR },
    { ...STORY.closeNotOnPath.close[0], error: ERR },
  ] })
  assert.equal(run.error, null, run.error && run.error.message)
  if (run.problems) assert.deepEqual(run.problems, [])
  assert.equal(run.result.status, 'failed')
  const summary = run.result.summary
  assert.ok(summary.startsWith('the checkout is dirty mid-run'), `the path's reason is lost: ${summary}`)
  assert.ok(summary.includes('did not close run r1'), summary)
  assert.ok(summary.endsWith(ERR), `the error is not the summary's end: ${summary}`)
})

test('plan: a thrown step keeps its reason and the refusing close speaks after it', async () => {
  const run = await runPlan({ ...PLAN.throwingStep, close: [
    { ...PLAN.closeNotOnPath.close[0], error: ERR },
    { ...PLAN.closeNotOnPath.close[0], error: ERR },
  ] })
  assert.equal(run.error, null, run.error && run.error.message)
  if (run.problems) assert.deepEqual(run.problems, [])
  assert.equal(run.result.status, 'failed')
  const summary = run.result.summary
  assert.ok(summary.startsWith('The script stopped on an error: the outline exploded'), `the path's reason is lost: ${summary}`)
  assert.ok(summary.includes('did not close run r1'), summary)
  assert.ok(summary.endsWith(ERR), `the error is not the summary's end: ${summary}`)
})
