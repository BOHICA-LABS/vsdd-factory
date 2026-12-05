// The multi script's own tests (plan widen/wave-5 hub-run.md 3.5, section 7's row 6): the
// `m::` tests of 1.3 and 1.4, the keys on every path, the wall of a finding's text, and the
// two breaks the plan names. Node built-ins only.

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  MULTI_FILE, SCENARIOS, commandsOf, runMulti, stepsOf, survey, config, frame, close,
} from './multi_scenario.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const ROLES = new Set(['architect', 'product-owner'])

// m::idle, m::keys: nothing due and the close answers done. The result carries every key
// wf-wave.md 3.3 gives (workflow 'multi', subject '', verdicts []), valid under
// schemas/workflow-result.schema.json's key set.
test('m::idle and m::keys: the run closes done with the result keys of wave.js', async () => {
  const run = await runMulti({ ...SCENARIOS.idle })
  assert.equal(run.error, null, String(run.error))
  const result = run.result
  for (const key of ['workflow', 'subject', 'status', 'summary', 'progress', 'decisions',
    'next', 'counts', 'agents', 'spent', 'spikes', 'verdicts']) {
    assert.ok(key in result, `the result carries ${key}`)
  }
  assert.equal(result.workflow, 'multi')
  assert.equal(result.subject, '')
  assert.equal(result.status, 'done')
  assert.equal(result.verdicts.length, 0)
  assert.equal(typeof result.summary, 'string')
  assert.ok(result.summary.length <= 600)
  // exactly two clerk relays: the survey and the close
  assert.equal(commandsOf(run).length, 2)
  assert.match(commandsOf(run)[0], /vsdd survey multi --wait 540 --json/)
  assert.match(commandsOf(run)[1], /vsdd -C \S+ checkpoint multi --run r1 --json/)
})

// m::idle, second leg: again past the stuck limit — the run whose close answers done while
// the script said nothing is still done, and no stuck decision is opened (RH P7's row).
test('m::idle: a run at which nothing is due is not counted stuck', async () => {
  // The close closes by measurement (RH P7): a run whose close answers partial while no
  // stage was due still ends done, with M13 naming what the checkpoint found.
  const run = await runMulti({
    ...SCENARIOS.idle,
    close: [close({ status: 'partial' })],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.ok(!run.result.summary.includes('stuck'), run.result.summary)
})

// m::args: stage=integrate and repo=api ride both argument forms to the same survey command,
// and repo alone runs contracts alone, the others named in the summary. The survey is asked
// once at the hub, with no --repo: the hub survey refuses it (WR-hub-run-2); contracts runs at
// the hub level and the summary names the member.
test('m::args: the text and object forms give the same survey command; repo narrows to contracts', async () => {
  const byObject = await runMulti({ ...SCENARIOS.args })
  assert.equal(byObject.error, null, String(byObject.error))
  assert.match(commandsOf(byObject)[0], /vsdd survey multi --wait 540 --json$/)
  const byText = await runMulti({ ...SCENARIOS.args, args: 'repo=api' })
  assert.equal(byText.error, null, String(byText.error))
  assert.equal(
    commandsOf(byObject)[0].replace(/ --wait 540 --json$/, ''),
    commandsOf(byText)[0].replace(/ --wait 540 --json$/, ''),
  )
  // contracts alone: the integration gate is never asked
  const tails = commandsOf(byObject).map((one) => one.replace(/vsdd -C \S+ /, ''))
  assert.ok(tails.some((one) => one.startsWith('gate contracts')), tails.join(' | '))
  assert.ok(!tails.some((one) => one.startsWith('gate integration')), tails.join(' | '))
  assert.match(byObject.result.summary, /contracts for api/)
})

// m::split: a member made by split has no remote and the tool makes none: its url is its
// path (D4), and M5 names the remedy.
test('m::split: the url of a made member is its path, and M5 asks for the remote', async () => {
  const run = await runMulti({ ...SCENARIOS.split })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary, /Give each new member a remote and write its url in its \[\[repo\]\] entry\./)
  assert.match(commandsOf(run)[1], /vsdd (-C \S+ )?repos split --wait 540 --json/)
})

// m::synthesize: the architect runs before the product-owner, each with the members and the
// directories, and the first is told to give every subsystem its repo.
test('m::synthesize: architect then product-owner, the members named, the repo line first', async () => {
  const run = await runMulti({ ...SCENARIOS.synthesize })
  assert.equal(run.error, null, String(run.error))
  const stepped = (run.calls || []).filter((c) => c.agentType !== 'vsdd-factory:clerk')
  assert.equal(stepped.length, 2)
  const prompts = stepped.map((c) => c.prompt)
  const first = prompts[0]
  assert.match(first, /Method: multi-repo-synthesis\./)
  assert.match(first, /Give every subsystem its repo\./)
  assert.match(first, /api at repos\/api/)
  assert.match(first, /web at repos\/web é/)
  assert.match(prompts[1], /Method: domain-spec\./)
})

// m::contracts: the gate fails with a fix unit, the story delivers, round 2 passes.
test('m::contracts: the fix story is served and the second round passes', async () => {
  const run = await runMulti({ ...SCENARIOS.contracts })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  const tails = commandsOf(run).map((one) => one.replace(/vsdd -C \S+ /, ''))
  assert.equal(tails.filter((one) => one.startsWith('gate contracts')).length, 2, tails.join(' | '))
  // the fix story ran as a child story run (its own checkpoint), without a repo (RX P8)
  assert.ok(tails.some((one) => one.startsWith('checkpoint toy-story')) || (run.calls || []).some((c) => /checkpoint toy-story/.test(c.prompt || '')), tails.join(' | '))
})

// m::integrate: the suite's failure is partial with M6, and no finding names a repository
// (HR-2: the integration failure names no repository — no fix story).
test('m::integrate: a failed suite is partial with M6 and serves no fix story', async () => {
  const run = await runMulti({ ...SCENARIOS.integrate })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary, /The integrated suite failed/)
  assert.ok(!(run.result.summary.includes('repo:') && run.result.summary.includes('fix')), run.result.summary)
  const tails = commandsOf(run).map((one) => one.replace(/vsdd -C \S+ /, ''))
  assert.ok(tails.some((one) => one.startsWith('gate integration')), tails.join(' | '))
})

// m::bad_arg: a stage that is none of 3.4's names fails the run before any step (M7).
test('m::bad_arg: an unknown stage fails before any step', async () => {
  const run = await runMulti({ ...SCENARIOS.bad_arg })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /multi reads stage=<name> and repo=<name>:/)
  assert.equal(commandsOf(run).length, 0, 'no clerk call on a bad argument')
})

// m::bad_arg, second leg: an argument that safe() empties, and a stray word in rest.
test('m::bad_arg: an unsafe argument and a stray word fail before any step', async () => {
  const unsafe = await runMulti({ ...SCENARIOS.bad_arg, args: 'stage=../x' })
  assert.equal(unsafe.result.status, 'failed')
  const strays = await runMulti({ ...SCENARIOS.bad_arg, args: 'extra words here' })
  assert.equal(strays.result.status, 'failed')
})

// m::locked: the close refuses a write: the run answers blocked with the line.
test('m::locked: a close that refuses a write blocks the run with its line', async () => {
  const run = await runMulti({ ...SCENARIOS.locked })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /the flush lock is busy/)
})

// walls (u10's exemption): no finding's text reaches another agent through a step prompt.
// multi.js reviews nothing: the reviewer perimeter is verify.js's (D5). The assertion walks
// every agent prompt of a run whose gate answers with findings and holds that no finding key
// or title rides a non-clerk prompt.
test('walls: no gate finding text reaches an agent step prompt', async () => {
  const run = await runMulti({
    ...SCENARIOS.contracts,
    contracts: [
      (await import('./multi_scenario.mjs')).waveGate({
        passed: false, error: 'stale pair integration:C:contracts.P.deadbeef',
        failures: ['integration:C:contracts.P.deadbeef: the contracts changed'],
        findings: [{
          key: 'integration:C:contracts.P.deadbeef', title: 'the contracts changed',
          severity: 'high', category: 'integration', scope: 'spec', owner: 'implementer',
          location: { path: 'P/C' }, spec_ref: '', repro: '', observed: 'the contracts changed',
          expected: '',
        }],
        fix_units: [],
      }),
    ],
  })
  assert.equal(run.error, null, String(run.error))
  for (const c of run.calls || []) {
    if (c.agentType === 'vsdd-factory:clerk') continue
    assert.ok(!c.prompt.includes('deadbeef'), `a finding key leaked into a ${c.agentType} prompt`)
    assert.ok(!c.prompt.includes('the contracts changed'), `a finding text leaked into a ${c.agentType} prompt`)
  }
})


// The breaks (hub_run_breaks.json): a stage not due run; a failed stage passed over.
test('break: a stage that is not due must not run', async () => {
  // synthesize is not due; the run with stage=synthesize runs no stage at
  // all: the only clerk call is the survey's
  const notDue = await runMulti({
    ...SCENARIOS.synthesize,
    survey: (s) => ({ ...s, config: config({ frame: frame({ due: ['split'] }) }) }),
    close: [close()],
  })
  assert.equal(notDue.error, null, String(notDue.error))
  const tails = commandsOf(notDue).map((one) => one.replace(/vsdd -C \S+ /, ''))
  // the survey and the close: no stage's relay runs
  assert.equal(tails.length, 2, tails.join(' | '))
  assert.match(tails[0], /vsdd survey multi/, tails.join(' | '))
  assert.ok(!tails.some((one) => one.startsWith('repos split')), tails.join(' | '))
})

test('break: a failed stage must not be passed over', async () => {
  // the split refuses: the run must not continue to the later stages
  const run = await runMulti({
    ...SCENARIOS.split,
    split: [{ ok: false, error: 'repos split: a member refuses', repos: [] }],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /repos split: a member refuses/)
  const tails = commandsOf(run).map((one) => one.replace(/vsdd -C \S+ /, ''))
  assert.ok(!tails.some((one) => one.startsWith('gate contracts')), tails.join(' | '))
})

// The `commands` export is the script's own dictation (WR-hub-run-2): the clerk calls of a
// run whose every stage is due, with the project directory and the run id normalised, are
// exactly the lines the export dictates — the seam's s::commands runs each, word for word.
test('commands: the export is the dictation the script makes', async () => {
  const { commands } = await import('./multi_scenario.mjs')
  const run = await runMulti({})
  assert.equal(run.error, null, String(run.error))
  const made = commandsOf(run).map((one) => one
    .replace(/^vsdd -C \S+ /, 'vsdd ')
    .replace(/--run \S+/, '--run <run>'))
  assert.deepEqual(made, commands)
})
