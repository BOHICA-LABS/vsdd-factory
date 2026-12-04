// team-claims' node twin (plan widen/wave-4/team-claims.md 3.3, the `tb`
// row of section 7): in the harness, the script passes every unit that
// starts and sets RUN.limits.stories_per_run = N; the harness's own
// runStories() slices to the first N in the survey's order — the test
// reads what the children answered, so it fails when the limit, the
// filter or the order is lost.
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, stampedTempWorkflow } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const FIXTURE = path.join(HERE, '..', 'unit', 'fixtures', 'team_claims', 'batch.json')

const stamped = (t, name, body) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-tc-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  return stampedTempWorkflow(dir, name, body)
}

test('tb. runStories(units.filter(starts)) starts the first N that start', async (t) => {
  const table = JSON.parse(fs.readFileSync(FIXTURE, 'utf8'))
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-claims-kids-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  const child = path.join(dir, 'kid.js')
  fs.writeFileSync(
    child,
    "export const meta = {\n  name: 'kid',\n  phases: [],\n}\n" +
    "return { story: args.story ?? (args.position && args.position.id) ?? '' }\n",
  )
  const runCase = async (name) => {
    const case_ = table.unit_cases.find((c) => c.name === name)
    const body =
      `const units = ${JSON.stringify(case_.units)}\n` +
      `const N = ${case_.N}\n` +
      `RUN.limits.stories_per_run = N\n` +
      `const starts = (u) => u.position !== 'delivered' && !(u.blocked && u.blocked.open)\n` +
      `const rs = await runStories(units.filter(starts), {})\n` +
      `return { started: rs.results.map((r) => r.story) }\n`
    const answer = await runWorkflowFile(await stamped(t, `tc-${name}`, body), {
      agents: { '*': 'ok' },
      workflows: { 'vsdd-factory:story': child },
    })
    assert.equal(answer.error, null, String(answer.error))
    return JSON.stringify(answer.result.started)
  }
  assert.equal(await runCase('two-held-three-free'), JSON.stringify(['S-1.03', 'S-1.04']))
  assert.equal(await runCase('delivered-blocked-free'), JSON.stringify(['S-1.03']))
  assert.equal(await runCase('empty'), JSON.stringify([]))
})
