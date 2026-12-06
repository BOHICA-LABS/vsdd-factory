// ORCH-763, the close's words (the director's term (3) on row 82): on a fast route, what the
// plan gate could not check of the change's own stories — a sentence of a passing plan entry's
// metrics.route_warnings in the story-draft step — becomes a line of the run's notes, once,
// after the survey's notes, and the done summary says the notes hold it. With no such sentence
// the result is the base's; a failing entry's sentences and a readiness step's are not taken.
// Plays the shipped workflows/feature.js with the landed harness (feature_scenario.mjs; its key
// planMetrics gives every plan entry what the gate said beside `missing`).
// Run: node --test tests/workflows/fast_route_story_contracts.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runFeature, SCENARIOS } from './feature_scenario.mjs'

const BASE_SUMMARY = 'The change is delivered; the checkpoint closes the cycle.'
const NO_MAP = 'S-1.01 lists BC-1.01.001 on a bugfix route and the project holds no module map the gate can read (No such file or directory): whether the change analysis names its module is not checked'
const UNPLACED = 'S-1.01 lists BC-3.01.001, whose subsystem SS-03 no module of the module map carries: whether the change analysis names its module is not checked'
const SURVEY_NOTES = ["the person's note for the run"]
const withSurveyNotes = (base) => ({ ...base, notes: [...SURVEY_NOTES] })
// the run's result is built in the workflow's own realm: compared as plain data
const plain = (value) => JSON.parse(JSON.stringify(value))

const done = (run, label) => {
  assert.equal(run.error, null, `${label}: ${run.error}`)
  assert.deepEqual(run.problems, [], `${label}: ${run.problems.join('; ')}`)
  assert.equal(run.result.status, 'done', `${label}: ${run.result.summary}`)
  return run.result
}

test('the warnings of a passing plan entry are the notes, once each, after the survey notes, and the summary says so', async () => {
  for (const name of ['fastBugfix', 'fastTrivial', 'fastHotfix']) {
    // the same sentence twice and a second one: each once, in the gate's order
    const run = await runFeature({ ...SCENARIOS[name], config: withSurveyNotes, planMetrics: { route_warnings: [NO_MAP, UNPLACED, NO_MAP] } })
    const res = done(run, name)
    assert.deepEqual(plain(res.notes), [...SURVEY_NOTES, NO_MAP, UNPLACED], `${name}: ${JSON.stringify(res.notes)}`)
    assert.equal(res.summary, `${BASE_SUMMARY} The notes hold what the plan gate could not check of the stories' contracts against the module map (2 lines).`, name)
  }
  const one = done(await runFeature({ ...SCENARIOS.fastBugfix, planMetrics: { route_warnings: [NO_MAP] } }), 'one sentence')
  assert.deepEqual(plain(one.notes), [NO_MAP])
  assert.equal(one.summary, `${BASE_SUMMARY} The notes hold what the plan gate could not check of the stories' contracts against the module map (1 line).`)
})

test('without a sentence the result is the base result, byte for byte', async () => {
  for (const extra of [{}, { planMetrics: {} }, { planMetrics: { route_warnings: [] } }]) {
    const without = done(await runFeature({ ...SCENARIOS.fastBugfix, config: withSurveyNotes }), 'as today')
    const res = done(await runFeature({ ...SCENARIOS.fastBugfix, config: withSurveyNotes, ...extra }), JSON.stringify(extra))
    assert.equal(res.summary, BASE_SUMMARY)
    assert.deepEqual(plain(res.notes), SURVEY_NOTES)
    assert.equal(JSON.stringify(res), JSON.stringify(without), JSON.stringify(extra))
  }
})

test('a failing entry and a readiness step give no line', async () => {
  // the story-draft step's gates hold a failing entry of the story, with a sentence, before its
  // passing entry, which has none: the step passes on the last entry and nothing is taken
  const failing = await runFeature({
    ...SCENARIOS.fastBugfix,
    steps: {
      'story-draft': (base) => ({
        ...base,
        gates: [{ ...base.gates[0], passed: false, failures: ['S-1.01 lists BC-2.01.001 of SS-02 (module tools), which the change analysis does not name'], metrics: { missing: [], route_warnings: [UNPLACED] } }, ...base.gates],
      }),
    },
  })
  const res = done(failing, 'a failing entry')
  assert.deepEqual(plain(res.notes), [])
  assert.equal(res.summary, BASE_SUMMARY)
  // a readiness pass whose plan entry carries a sentence: not the change's own story
  const readiness = await runFeature({
    ...SCENARIOS.passesScaffold,
    gateEntries: { 'readiness-scaffold': { metrics: { missing: [], route_warnings: [NO_MAP] } } },
  })
  const ready = done(readiness, 'a readiness step')
  assert.deepEqual(plain(ready.notes), [])
  assert.equal(ready.summary, BASE_SUMMARY)
})

test('the lines are in the notes when the delivery stops after the story-draft step', async () => {
  // no earlier live story: the story-draft step runs, then its story's child fails
  const run = await runFeature({ ...SCENARIOS.childFails, units: [], planMetrics: { route_warnings: [NO_MAP] } })
  assert.equal(run.error, null, String(run.error))
  assert.notEqual(run.result.status, 'done')
  assert.deepEqual(plain(run.result.notes), [NO_MAP])
  assert.ok(!run.result.summary.includes('The notes hold'), run.result.summary)
})
