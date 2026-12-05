// The survey's config.notes reaches the run's result `notes` in each of the three frame
// workflows (ORCH-199, part 3): the relay line of ingest.js, feature.js and spec.js, so a
// person's retry note rides the answer the run prints. Each test ends its run at a stop the
// whole, valid config still reaches — for the ingest, the scripted blocked close, which the
// run reaches over the stubbed stages (ORCH-391: an incomplete config, tier_override
// undefined, is refused at the relay itself, before the notes line, so the key is absent and
// the config whole).
// Run: node --test tests/workflows/packet_sections_notes.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runIngest } from './ingest_scenario.mjs'
import { runFeature } from './feature_scenario.mjs'
import { runSpec } from './spec_scenario.mjs'

const NOTES = ["the person's note for the step"]
// The run's status is the checkpoint's own word (the close's); the scripted
// stop just after the relay is answered blocked, so the stop is observable.
const CLOSED_BLOCKED = [{ ok: true, error: '', status: 'blocked', progress: false, decisions: [], next: { kind: '' } }]

test('in::notes: the ingest relay puts config.notes in the run result', async () => {
  // a whole, valid config (ORCH-391): the notes are taken at the relay and
  // ride to the scripted blocked close that ends the run — the run's
  // status is the close's own word, so the stop is observable
  const run = await runIngest({
    config: { notes: NOTES },
    frame: { mode: 'project', source: '/proj', inventory: 'not-an-array' },
    close: CLOSED_BLOCKED,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked', run.result.summary)
  assert.deepEqual(run.result.notes, NOTES, JSON.stringify(run.result))
})

test('fe::notes: the feature relay puts config.notes in the run result', async () => {
  // no change request named: the run ends right after the relay (M6)
  const run = await runFeature({
    config: (base) => ({
      ...base,
      notes: NOTES,
      frame: { request: '', amendment: false, baseline: '', brief: '' },
    }),
    close: CLOSED_BLOCKED,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked', run.result.summary)
  assert.deepEqual(run.result.notes, NOTES, JSON.stringify(run.result))
})

test('sp::notes: the spec relay puts config.notes in the run result', async () => {
  // the first intake step blocked: the run ends right after the relay
  const run = await runSpec({
    args: { guidance: 'g', sources: ['existing.md'] },
    config: (base) => ({ ...base, notes: NOTES }),
    steps: { intake: { status: 'blocked', summary: 'stop here' } },
    close: CLOSED_BLOCKED,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked', run.result.summary)
  assert.deepEqual(run.result.notes, NOTES, JSON.stringify(run.result))
})
