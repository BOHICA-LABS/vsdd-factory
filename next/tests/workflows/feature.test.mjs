// The feature workflow's tests, over the scenario harness (plan wf-feature.md 7). Each test
// name is the plan's first-column name; the contract check runs on every scenario. Node
// built-ins only: node --test tests/workflows/feature.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { runWorkflowFile, surveyConfig, validateValue } from './harness.mjs'
import {
  BACKGROUND_SENTENCES, ERR_20, ERR_200, ERR_700, FEATURE_FILE, MET_REQUEST_SENTENCE, MET_REQUEST_WAY_OUT, NO_BRIEF_SENTENCE, OPENER, SCENARIOS,
  RELAY_LOST_SENTENCE, WALL_LINE, contract, finding, runFeature, startedIds, storyUnit, routeResult,
  checkResult, gateEntry, deltaData, heldClose, refusalClose, silentClose,
} from './feature_scenario.mjs'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const RESULT_SCHEMA = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'plugins', 'vsdd-factory', 'schemas', 'workflow-result.schema.json'), 'utf8'),
)
const STORY_FILE = path.join(ROOT, 'plugins', 'vsdd-factory', 'workflows', 'story.js')

const plain = (v) => JSON.parse(JSON.stringify(v))
const stepNames = (run, re) => (run.calls || [])
  .filter((c) => c.result && c.result.step && c.result.step.workflow === 'feature' && re.test(c.result.step.name))
  .map((c) => c.result.step.name)
const clerkLines = (run, re) => (run.calls || [])
  .filter((c) => c.agentType === 'vsdd-factory:clerk' && re.test((c.prompt || '').split('\n').pop()))
  .map((c) => (c.prompt || '').split('\n').pop())

test('fast::routes', async () => {
  for (const [name, route] of [['fastBugfix', 'bugfix'], ['fastTrivial', 'trivial'], ['fastHotfix', 'hotfix']]) {
    const run = await runFeature({ ...SCENARIOS[name] })
    assert.equal(run.error, null, `${name}: ${run.error}`)
    assert.deepEqual(run.problems, [], `${name}: ${run.problems.join('; ')}`)
    const res = run.result
    assert.equal(res.status, 'done', `${name}: ${res.summary}`)
    assert.equal(res.route, route)
    assert.equal(res.workflow, 'feature')
    // row 1: delta, the route, one child, done; the story-writer's own story.
    assert.deepEqual(startedIds(run), ['S-1.01'], `${name}: one child, once`)
    assert.deepEqual(plain(res.stories), [{ subject: 'S-1.01', status: 'done', pr: '', merged_sha: 'm1' }])
    assert.ok(stepNames(run, /^delta$/).length === 1, `${name}: one delta step`)
    assert.equal(clerkLines(run, /feature route --run r1 --wait 540 --json/).length, 1)
    assert.ok(stepNames(run, /^story-draft$/).length === 1, `${name}: the change's own story`)
  }
})

test('contract, on every scenario', async () => {
  for (const name of Object.keys(SCENARIOS)) {
    if (name === 'seamChild') continue
    const run = await runFeature({ ...SCENARIOS[name] })
    assert.equal(run.error, null, `${name}: ${run.error && run.error.message}`)
    assert.deepEqual(run.problems, [], `${name}: ${run.problems.join('; ')}`)
  }
})

test('fast::passes', async () => {
  // One step a readiness need, in READY's order; a chore's child ends before the next step;
  // the change's own story is the last batch. By hand: no need; scaffold; ci; harness+ci; all.
  const none = await runFeature({ ...SCENARIOS.passesNone })
  assert.deepEqual(stepNames(none, /^readiness-/), [])
  assert.equal(none.result.status, 'done')

  const scaffold = await runFeature({ ...SCENARIOS.passesScaffold })
  assert.deepEqual(stepNames(scaffold, /^readiness-/), ['readiness-scaffold'])
  assert.equal(startedIds(scaffold).length, 2, 'the chore and the change story')
  // the chore's delivery sits between the readiness step and the story-draft step: the
  // child call after the readiness step is the chore's, and story-draft follows it.
  const calls = scaffold.calls || []
  const at = calls.findIndex((c) => c.result && c.result.step && c.result.step.name === 'readiness-scaffold')
  const draftAt = calls.findIndex((c) => c.result && c.result.step && c.result.step.name === 'story-draft')
  const childAt = calls.findIndex((c, i) => i > at && (c.prompt || '').includes('gate green --story'))
  assert.ok(at >= 0 && childAt > at && draftAt > childAt, 'the chore is delivered alone before the next row is read')

  const ci = await runFeature({ ...SCENARIOS.passesCi })
  assert.deepEqual(stepNames(ci, /^readiness-/), ['readiness-ci'])
  const hc = await runFeature({ ...SCENARIOS.passesHarnessCi })
  assert.deepEqual(stepNames(hc, /^readiness-/), ['readiness-harness', 'readiness-ci'])
  const all = await runFeature({ ...SCENARIOS.passesAll })
  assert.deepEqual(stepNames(all, /^readiness-/), ['readiness-scaffold', 'readiness-harness', 'readiness-ci'])
  assert.equal(startedIds(all).length, 4, 'three chores and the change story')
  // each: the story-draft step is told to run the closing command once for each story;
  // the readiness pass is not.
  const draftCall = (all.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'story-draft')
  assert.ok((draftCall.prompt || '').includes('once for each story'), 'story-draft is an each step')
  const readCall = (all.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'readiness-scaffold')
  assert.ok(!(readCall.prompt || '').includes('once for each'), 'the readiness pass carries no each')
  // The delivery of each chore sits between its own pass and the next: no pass is
  // drafted while the chore before it is undelivered (D2), in READY's order.
  const sequence = (all.calls || []).filter((c) => {
    const st = c.result && c.result.step
    return (st && st.workflow === 'feature' && /^(readiness-|story-draft)/.test(st.name)) || (c.prompt || '').includes('gate green --story')
  })
  const markers = sequence.map((c) => {
    const st = c.result && c.result.step
    return st && st.workflow === 'feature' ? st.name : 'child'
  })
  // the survey's own live story is delivered first (D3), then a chore a pass,
  // each child between its pass and the next, then the change's own story.
  const wanted = [
    'child', 'readiness-scaffold', 'child', 'readiness-harness', 'child', 'readiness-ci', 'child', 'story-draft',
  ]
  assert.deepEqual(markers, wanted, `the passes and their deliveries in order: ${markers.join(', ')}`)
})

test('fast::stops, ::skipped, ::held, ::unit', async () => {
  const stops = await runFeature({ ...SCENARIOS.childFails })
  assert.equal(stops.result.status, 'blocked', stops.result.summary)
  assert.match(stops.result.summary, /^Story S-1\.01: the story failed/)
  assert.equal(stops.result.stories[0].status, 'failed')
  assert.deepEqual(stepNames(stops, /^story-draft$/), [], 'no later pass after a child not done')

  const skipped = await runFeature({ ...SCENARIOS.batchSkipped })
  assert.equal(skipped.result.status, 'partial', skipped.result.summary)
  assert.equal(skipped.result.summary, '3 stories are left for the next run.')
  assert.equal(startedIds(skipped).length, 0, 'a batch that did not fit started nothing')

  const held = await runFeature({ ...SCENARIOS.held })
  assert.equal(held.result.status, 'partial', held.result.summary)
  assert.match(held.result.summary, /^Stories S-2\.01 are held elsewhere or wait for a decision/)
  assert.deepEqual(startedIds(held), ['S-1.01'], 'the live stories are delivered first, in one call')
  assert.deepEqual(stepNames(held, /^delta$/), [], 'nothing is drafted while a listed story is held')

  const unit = await runFeature({ ...SCENARIOS.blockedUnit })
  assert.equal(unit.result.status, 'partial', unit.result.summary)
  assert.match(unit.result.summary, /S-1\.02/)
  assert.deepEqual(startedIds(unit), ['S-1.01'])

  // R7, by hand: no unit; two; a fix unit; another method.
  const noUnit = await runFeature({ ...SCENARIOS.noAdmittedChore })
  assert.equal(noUnit.result.status, 'blocked')
  assert.equal(noUnit.result.summary, 'The readiness step for scaffold returned no admitted chore.')
  const two = await runFeature({ ...SCENARIOS.noAdmittedChore, readinessUnits: (r, id) => [storyUnit(id, { kind: 'chore', impl_method: r[2] }), storyUnit(id, { kind: 'chore', impl_method: r[2] })] })
  assert.equal(two.result.summary, 'The readiness step for scaffold returned no admitted chore.')
  const fixKind = await runFeature({ ...SCENARIOS.noAdmittedChore, readinessUnits: (r, id) => [storyUnit(id, { kind: 'fix', impl_method: r[2] })] })
  assert.equal(fixKind.result.summary, 'The readiness step for scaffold returned no admitted chore.')
  const otherMethod = await runFeature({ ...SCENARIOS.noAdmittedChore, readinessUnits: (r, id) => [storyUnit(id, { kind: 'chore', impl_method: 'ci' })] })
  assert.equal(otherMethod.result.summary, 'The readiness step for scaffold returned no admitted chore.')
})

test('resume::units, ::killed, by hand', async () => {
  // All passes done, a ready toolchain chore and an evidenced story: both in the first
  // call, before any step, and no story-writer call.
  const units = await runFeature({ ...SCENARIOS.resumeUnits })
  assert.deepEqual(startedIds(units), ['S-1.01', 'S-1.02'], 'the survey\'s live stories, in its order')
  assert.deepEqual(stepNames(units, /story-writer|Method: story/), [])
  assert.deepEqual(stepNames(units, /^story-draft$/), [])
  assert.ok((units.calls || []).every((c) => !((c.prompt || '').includes('Method: story.'))), 'no story-writer call')

  const delivered = await runFeature({ ...SCENARIOS.resumeDelivered })
  assert.deepEqual(startedIds(delivered), [], 'a delivered unit is not started again')

  const none = await runFeature({ ...SCENARIOS.resumeNoneLive })
  assert.equal(none.result.status, 'done', none.result.summary)

  // story-draft not in done, its story live: delivered once.
  const once = await runFeature({ ...SCENARIOS.resumeDraftLive })
  assert.deepEqual(startedIds(once), ['S-1.01'], 'the story is delivered once')
})

test('seam::child', async () => {
  // The real story.js as the child: one story deliver --story <id> --run <run> each, and
  // the parent charged the child's counts.agents (RX P1; survey-build's seam).
  const units = [storyUnit('S-1.01', { position: 'evidenced' }), storyUnit('S-1.02', { position: 'evidenced' })]
  const run = await runFeature({
    units,
    done: ['readiness-scaffold', 'readiness-harness', 'readiness-ci'],
    unitsForKind: 'S-1.01',
    children: { 'vsdd-factory:story': STORY_FILE },
    checks: [checkResult()],
    routes: [routeResult({ route: 'bugfix', readiness: [] })],
    byCommand: [['story deliver', { ok: true, error: '', state: 'merged', pr: 'pr-1', merged_sha: 'm1', detail: '', reviewed_sha: 'm1', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }]],
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  // The parent's own story-draft names S-1.01; S-1.02 rides the survey alone.
  const delivers = (run.calls || []).filter((c) => /story deliver --story S-\d\.\d+ --run r1/.test((c.prompt || '').split('\n').pop()))
  assert.equal(delivers.length, 2, `exactly one deliver relay a story: ${delivers.length}`)
  const delivered = run.result.stories.filter((one) => one.status === 'done' && one.merged_sha)
  assert.equal(delivered.length, 2, 'both units delivered once')
  // the parent is charged the children's counts, never its own agents (RX P2)
  assert.ok(run.result.spent - run.result.agents >= 2, 'each child charged its counts to spent alone')
  // one deliver a unit: the two deliver relays name two stories, once each.
  const ids = delivers.map((c) => (/story deliver --story (S-\d+\.\d+) --run r1/.exec((c.prompt || '').split('\n').pop()) || [])[1])
  assert.deepEqual([...new Set(ids)].sort(), ['S-1.01', 'S-1.02'], 'one deliver a unit')
})

test('std::fresh, ::evolve, by hand', async () => {
  const fresh = await runFeature({ ...SCENARIOS.stdFresh })
  assert.equal(fresh.result.status, 'needs_human', fresh.result.summary)
  assert.deepEqual(stepNames(fresh, /^evolve$/), ['evolve'])
  // The architect's steps run in turn; evolve-scenarios and evolve-ux run beside them in a
  // parallel three, so the set and the architect's own order are what holds here.
  const idx = (name) => (fresh.calls || []).findIndex((c) => c.result && c.result.step && c.result.step.name === name)
  const arch = ['evolve-architecture', 'evolve-properties', 'evolve-clones', 'evolve-port'].map(idx)
  assert.deepEqual(arch, [...arch].sort((x, y) => x - y), 'the architect\'s steps in the table\'s order')
  for (const name of ['evolve', 'evolve-scenarios']) assert.ok(idx(name) >= 0, `${name} ran`)
  assert.equal(idx('evolve-ux'), -1, 'the change has no user-visible surface: no ux step')
  assert.deepEqual(plain(fresh.result.verdicts.map((v) => v.loop)), ['specification', 'scenarios'])
  assert.ok(fresh.result.verdicts.every((v) => v.outcome === 'converged'), fresh.result.verdicts.map((v) => `${v.loop}:${v.outcome}:${v.reason}`).join(', '))

  // contracts both []: no properties or scenarios step; ui false: no ux.
  const idle = await runFeature({ ...SCENARIOS.stdEvolveIdle })
  assert.deepEqual(stepNames(idle, /^evolve-properties$/), [])
  assert.deepEqual(stepNames(idle, /^evolve-scenarios$/), [])
  assert.deepEqual(stepNames(idle, /^evolve-ux$/), [])
  assert.ok(stepNames(idle, /^evolve-architecture$/).length === 1)
  // The fresh run's own evolve-architecture data decides the two assessments
  // (ORCH-204): the idle profile's canned architecture answers two empty
  // lists, so neither assessment step runs; stdFresh's lists are typed into
  // the two tasks.
  assert.deepEqual(stepNames(idle, /^evolve-clones$/), [], 'two empty lists from the fresh step: no clone step')
  assert.deepEqual(stepNames(idle, /^evolve-port$/), [], 'two empty lists from the fresh step: no port step')
  const taskOf = (run, name) => (((run.calls || []).find((c) => c.result && c.result.step && c.result.step.name === name) || {}).prompt) || ''
  assert.ok(taskOf(fresh, 'evolve-clones').includes('["svc"]'), 'the clone task carries the list the step returned')
  assert.ok(taskOf(fresh, 'evolve-port').includes('["ref"]'), 'the port task carries the list the step returned')

  // ui true: the ux step runs.
  const withUx = await runFeature({ ...SCENARIOS.stdUxTrue })
  assert.deepEqual(stepNames(withUx, /^evolve-ux$/), ['evolve-ux'])

  // Each of the six later tasks is told that, if the change analysis shows nothing of
  // its part changes, it writes nothing; the first evolve step's prompt is not
  // (WR-wf-feature-C2-1).
  const QUIET = 'If the change analysis shows nothing of yours changes, write nothing.'
  const told = (run, name) => {
    const call = (run.calls || []).find((c) => c.result && c.result.step && c.result.step.name === name)
    return call ? (call.prompt || '').includes(QUIET) : null
  }
  assert.equal(told(fresh, 'evolve'), false, 'the first evolve step carries no quiet sentence')
  for (const name of ['evolve-architecture', 'evolve-properties', 'evolve-clones', 'evolve-port', 'evolve-scenarios']) {
    assert.equal(told(fresh, name), true, `${name} carries the quiet sentence`)
  }
  assert.equal(told(withUx, 'evolve-ux'), true, 'evolve-ux carries the quiet sentence')

  // data absent, or a key of another type: the step it would skip runs.
  const absent = await runFeature({ ...SCENARIOS.stdDataAbsent })
  assert.deepEqual(stepNames(absent, /^evolve-properties$/), ['evolve-properties'])
  assert.deepEqual(stepNames(absent, /^evolve-scenarios$/), ['evolve-scenarios'])
  assert.deepEqual(stepNames(absent, /^evolve-ux$/), ['evolve-ux'])

  // An assessment is asked while it is todo, though every other flag is quiet: the
  // architect's thunk hangs on its own four steps alone (WR-wf-feature-13).
  const assessed = await runFeature({ ...SCENARIOS.archAssessTodo })
  assert.deepEqual(stepNames(assessed, /^evolve-clones$/), ['evolve-clones'])
  assert.deepEqual(stepNames(assessed, /^evolve-port$/), ['evolve-port'])
})

test('assess::stored: the frame\'s stored lists decide the evolve assessments (ORCH-204)', async () => {
  // A resumed standard route: the architecture ran in an earlier run, and the
  // frame carries its stored data (D5). Two empty lists: no assessment step.
  const storedNone = await runFeature({
    ...SCENARIOS.resumeStd,
    config: (c) => ({ ...c, frame: { ...c.frame, architecture: { clones_required: [], port_candidates: [] } } }),
  })
  assert.deepEqual(stepNames(storedNone, /^evolve-clones$/), [], 'stored empty lists: no clone step')
  assert.deepEqual(stepNames(storedNone, /^evolve-port$/), [], 'stored empty lists: no port step')
  // One stored list of one: its step runs; the empty one's does not. The
  // stage's own steps are still each asked by their todo (D2), so the done
  // list of this scenario leaves the two assessments to run.
  const storedCloned = await runFeature({
    ...SCENARIOS.resumeStd,
    done: ['delta', 'evolve', 'evolve-architecture', 'evolve-properties', 'evolve-scenarios', 'evolve-ux'],
    config: (c) => ({ ...c, frame: { ...c.frame, architecture: { clones_required: ['svc'], port_candidates: [] } } }),
  })
  assert.deepEqual(stepNames(storedCloned, /^evolve-clones$/), ['evolve-clones'])
  assert.deepEqual(stepNames(storedCloned, /^evolve-port$/), [])
  // A stored record that holds no list is the not-established form: both steps
  // run, told to establish the answer from the architecture and the brief,
  // never handed a missing input; a canned 'none' answer ends done.
  const establish = await runFeature({
    ...SCENARIOS.resumeStd,
    done: ['delta', 'evolve', 'evolve-architecture', 'evolve-properties', 'evolve-scenarios', 'evolve-ux'],
    config: (c) => ({ ...c, frame: { ...c.frame, architecture: false } }),
  })
  assert.deepEqual(stepNames(establish, /^evolve-clones$/), ['evolve-clones'])
  assert.deepEqual(stepNames(establish, /^evolve-port$/), ['evolve-port'])
  for (const name of ['evolve-clones', 'evolve-port']) {
    const call = (establish.calls || []).find((c) => (c.label || '').includes(` · ${name} `))
    assert.match(call.prompt, /establish it from the architecture and the brief/, 'the establishing words reach the step')
    assert.ok(!call.prompt.includes('not in hand'), 'no task types the missing-input words')
    assert.ok(!call.prompt.includes('undefined'), 'no task types the word undefined')
  }
  // The same establishing rows on a project without a brief (the frame names
  // none): the tasks then follow the frame and name the change request
  // (ORCH-270), and no task of the run holds 'the brief' outside the
  // no-brief sentence.
  const establishBare = await runFeature({
    ...SCENARIOS.resumeStd,
    done: ['delta', 'evolve', 'evolve-architecture', 'evolve-properties', 'evolve-scenarios', 'evolve-ux'],
    config: (c) => ({ ...c, frame: { ...c.frame, brief: '', architecture: false } }),
  })
  assert.deepEqual(stepNames(establishBare, /^evolve-clones$/), ['evolve-clones'])
  assert.deepEqual(stepNames(establishBare, /^evolve-port$/), ['evolve-port'])
  for (const name of ['evolve-clones', 'evolve-port']) {
    const call = (establishBare.calls || []).find((c) => (c.label || '').includes(` · ${name} `))
    assert.match(call.prompt, /establish it from the architecture and the change request/,
      'the establishing words follow the frame without a brief')
    assert.ok(!call.prompt.includes('not in hand'), 'no task types the missing-input words')
    assert.ok(!call.prompt.includes('undefined'), 'no task types the word undefined')
  }
  for (const call of establishBare.calls || []) {
    const rest = (call.prompt || '').split(NO_BRIEF_SENTENCE).join('')
    assert.ok(!rest.includes('the brief'), `${call.label}: the task holds 'the brief'`)
  }
  // The architecture step's data schema requires the lists: a canned result
  // without them is refused by the platform's validation, the parallel stage
  // ends the run failed, and the run says so. The refusal's own words are held
  // by spec's assess::examples row and by the schema's fixtures.
  const refused = await runFeature({
    ...SCENARIOS.stdFresh,
    steps: { 'evolve-architecture': (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] } } }) },
  })
  assert.match(refused.result.summary, /ended in an error/)
  assert.equal(refused.result.status, "needs_human", "the close of the failed run answers, its word the run takes")
})

test('loop::clean, ::units', async () => {
  // loop::clean: a check with no findings converges in one pass, both loops.
  const clean = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  })
  assert.deepEqual(plain(clean.result.verdicts.map((v) => [v.loop, v.outcome, v.passes])),
    [['specification', 'converged', 1], ['scenarios', 'converged', 1]])

  // loop::units: one adversary per part whose items are not empty, the ui-reviewer
  // with ux items, and none for a part the check named nothing of.
  const units = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 3, warnings: 0, walled: 0, items: {
      product: [], architecture: ['.factory/specs/architecture/A-1.md'], ux: ['.factory/specs/ux/U-1.md'],
      scenarios: [],
    } } })],
    scenariosCheckMetrics: { files: 0, items: { scenarios: [] } },
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  })
  assert.ok(stepNames(units, /^review-architecture-l1-p1$/).length === 1, 'architecture is reviewed')
  assert.ok(stepNames(units, /^review-ui-l1-p1$/).length === 1, 'the ui-reviewer reviews ux')
  assert.deepEqual(stepNames(units, /^review-product-l1-p1$/), [], 'no product adversary without product items')
  assert.deepEqual(stepNames(units, /^review-scenarios-l1-p1$/), [], 'no scenario items: no scenario loop')
})

test('end::r5: of two stopped thunks the first in the table\'s order is named', async () => {
  const ordered = await runFeature({ ...SCENARIOS.parallelOrder })
  assert.equal(ordered.result.status, 'blocked', ordered.result.summary)
  assert.equal(ordered.result.summary, 'architecture needs a decision', 'the architect\'s thunk precedes the others')
})

test('amend::route', async () => {
  const amend = await runFeature({ ...SCENARIOS.amendRun })
  assert.equal(clerkLines(amend, /vsdd feature route/).length, 0, 'a run that holds the amendment makes no route call')
  assert.equal(amend.result.route, 'standard')
  assert.deepEqual(startedIds(amend), [], 'the amendment run starts no earlier story')
  assert.equal(amend.result.status, 'needs_human')

  const byArg = await runFeature({ ...SCENARIOS.amendArg })
  assert.equal(clerkLines(byArg, /vsdd feature route/).length, 0)
  assert.equal(byArg.result.route, 'standard')
  assert.ok((byArg.calls || []).some((c) => (c.prompt || '').includes('Amendment requests, if any, are the change requests under /proj/.factory/requests')), 'the amendment Q beside the change request')
  assert.ok((byArg.calls || []).every((c) => !(c.prompt || '').includes('Change request .')), 'the empty change request is never spelled')

  // amend given but the survey marked none: the relay decides (5.1), never M6
  // (WR-wf-feature-13). The route answer runs the run to its end.
  const unmarked = await runFeature({
    args: { request: 'r', amend: true },
    config: (c) => ({ ...c, frame: { amendment: false, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md' } }),
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: '' } }],
  })
  assert.notEqual(unmarked.result.summary, 'The survey named no change request (config.frame.request).')
  assert.equal(clerkLines(unmarked, /feature route --run r1 --wait 540 --json/).length, 1, 'the relay decides')
  assert.equal(unmarked.result.route, 'bugfix')
  // Q follows the argument (WR-wf-feature-C1-1): the tasks open with the
  // amendment's requests sentence, never the empty 'Change request .'.
  const body = (c) => (c.prompt || '').split('\n').slice(1).join('\n')
  const tasks = (unmarked.calls || []).filter((c) => c.agentType !== 'vsdd-factory:clerk')
  assert.ok(tasks.some((c) => body(c).startsWith('Amendment requests, if any, are the change requests under /proj/.factory/requests')),
    'the delta task opens with the amendment\'s requests')
  assert.ok(tasks.every((c) => !body(c).includes('Change request .')), 'no empty change request in any task')
})

test('route::read', async () => {
  const refused = await runFeature({ routes: [{ ok: false, error: 'no stored change analysis for run r1', passed: false, readiness: [] }], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] })
  assert.equal(refused.result.status, 'blocked')
  assert.equal(refused.result.summary, 'no stored change analysis for run r1')

  const notPassed = await runFeature({ routes: [{ ok: true, passed: false, route: '', failures: ['the analysis fails its grammar'], readiness: [] }], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] })
  assert.equal(notPassed.result.summary, 'the analysis fails its grammar')

  // the empty route: the schema permits it, the run refuses it (the break 'accept route: ""').
  const empty = await runFeature({ routes: [{ ok: true, passed: true, route: '', readiness: [] }], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] })
  assert.equal(empty.result.summary, 'vsdd feature route answered no usable route.')

  // a route word and a readiness need the schema refuses never reach the run: the typed
  // relay's own refusal at the agent call.
  const unknown = await runFeature({ routes: [{ ok: true, passed: true, route: 'random', readiness: [] }], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] })
  assert.match(String(unknown.result.summary), /route\.route: "random" is not one of/, 'the typed relay refuses it')
  const badNeed = await runFeature({ routes: [{ ok: true, passed: true, route: 'bugfix', readiness: [{ need: 'party', kind: 'chore', method: 'x', repo: '', depends_on: [] }] }], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] })
  assert.match(String(badNeed.result && badNeed.result.summary), /need.*"party" is not one of|readiness\[0\]\.need/, 'the typed refusal is the schema\'s, at the readiness need')

  // a standard route starts no unit.
  const standard = await runFeature({ ...SCENARIOS.stdFresh, units: [] })
  assert.deepEqual(plain(startedIds(standard)), [])
  assert.equal(standard.result.route, 'standard')
})

test('resume::std, ::revise', async () => {
  const std = await runFeature({ ...SCENARIOS.resumeStd })
  assert.deepEqual(stepNames(std, /^evolve/), [], 'a step in done runs again for no one')
  assert.deepEqual(stepNames(std, /^delta$/), [])
  assert.ok(stepNames(std, /^review-product-l1-p1$/).length === 1)
  assert.equal(std.result.status, 'needs_human')

  const revise = await runFeature({ ...SCENARIOS.reviseEvolve })
  assert.ok(stepNames(revise, /^evolve$/).length === 1, 'revise stage=evolve clears the named step and the later ones')
  const told = (revise.calls || []).filter((c) => c.result && c.result.step && c.result.step.workflow === 'feature')
  assert.ok(told.length >= 2 && told.every((c) => (c.prompt || '').includes('tighten the latency contracts')), 'the text in each prompt')
})

test('checks::examples, route::owner, route::method, loop::clean, ::fixed, ::cap, ::used, ::units, ::regate, ::stops', async () => {
  // The check failing with something to route: one fix round, the findings in the prompt,
  // then the pass.
  const fixed = await runFeature({ ...SCENARIOS.checksFixOnce })
  assert.ok(clerkLines(fixed, /\bgate spec\b/).length >= 2, 'the clerk measures before and after the fix round')
  const fixNames = stepNames(fixed, /^checks-fix-/)
  assert.deepEqual(fixNames, ['checks-fix-requirements-r1'])
  const fixCall = (fixed.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'checks-fix-requirements-r1')
  assert.ok((fixCall.prompt || '').includes('reports these findings of the product part'), 'the fix step is told')
  assert.ok((fixCall.prompt || '').includes('code:specs:p1'))
  assert.deepEqual(plain(fixed.result.verdicts.map((v) => v.loop)), ['specification', 'scenarios'])

  // checks::examples: the check fails and routes nothing — no findings, no wall count —
  // so no fix round runs and the failures are the run's end.
  const unrouted = await runFeature({ ...SCENARIOS.checksNoRoute })
  assert.equal(unrouted.result.status, 'blocked', unrouted.result.summary)
  assert.equal(unrouted.result.summary, 'the delta names no file')
  assert.deepEqual(stepNames(unrouted, /^checks-fix-/), [], 'no fix round for a check that routes nothing')

  // Routing is exact: a held finding (under .factory/research, no part's place) takes
  // the first row whatever its owner says; an owned architecture finding takes the
  // architecture row (route::owner, route::method).
  const routed = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [
      checkResult({
        passed: false, sha: '',
        findings: [
          finding({ key: 'code:specs:h', location: { path: '.factory/research/2026-11-01-notes.md' }, owner: 'architect' }),
          finding({ key: 'code:specs:a', location: { path: '.factory/specs/architecture/A-1.md' }, owner: 'architect' }),
        ],
        failures: ['h', 'a'],
      }),
      checkResult(),
    ],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  })
  const owners = stepNames(routed, /^checks-fix-/)
  assert.deepEqual(owners, ['checks-fix-holdout-scenarios-r1', 'checks-fix-architecture-r1'], owners.join(','))
  const heldCall = (routed.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'checks-fix-holdout-scenarios-r1')
  assert.equal(heldCall.agentType, 'vsdd-factory:product-owner', 'the held finding is fixed on the first row')
  const archCall = (routed.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'checks-fix-architecture-r1')
  assert.equal(archCall.agentType, 'vsdd-factory:architect', 'the architecture finding is fixed on its owner\'s row')
  assert.ok((archCall.prompt || '').includes('code:specs:a'), 'the finding rides its row\'s prompt')
  const held = (routed.calls || []).find((c) => c.result && c.result.step && (c.result.step.name || '').startsWith('checks-fix-domain-spec'))
  if (held) assert.equal(held.result.step.subject, '', 'the run\'s own steps carry the empty subject')

  // loop::cap: the specification loop stops at its cap and the run reads the ends after both.
  const cap = await runFeature({ ...SCENARIOS.loopAtCap })
  assert.equal(cap.result.status, 'done', cap.result.summary)
  const verdict = cap.result.verdicts[0]
  assert.equal(verdict.outcome, 'blocked')
  assert.equal(verdict.reason, 'cap')

  // loop::used: rounds_used rides the survey's count.
  const used = await runFeature({ ...SCENARIOS.loopUsed2 })
  assert.equal(used.result.verdicts[0].rounds_used, 3)
  assert.ok(stepNames(used, /^review-product-l1-p1$/).length === 1)

  // loop::regate: the passing check after the fix round replaces the set; the claim resolved.
  const regate = await runFeature({ ...SCENARIOS.loopRegate })
  assert.equal(regate.result.verdicts[0].outcome, 'converged')
  assert.ok(clerkLines(regate, /\bgate spec\b/).length >= 3, 'the loop re-checks after the fix round')
  // the second pass reviews the NEW set: the re-check's sha, not the first check's.
  const secondPass = (regate.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'review-product-l1-p2')
  assert.ok((secondPass.prompt || '').includes('The commit under review: cs3'), 'the replaced set is reviewed')

  // loop::stops: the re-check after a fix round fails: the loop stops, and the run
  // names what the failing re-check printed.
  const stops = await runFeature({ ...SCENARIOS.loopCheckFails })
  assert.equal(stops.result.status, 'blocked', stops.result.summary)
  assert.equal(stops.result.verdicts[0].outcome, 'failed')
  assert.match(stops.result.summary, /loop-f1/, 'the failing re-check\'s own failures are the run\'s summary')
})

test('walls::prompts', async () => {
  const run = await runFeature({ ...SCENARIOS.walled })
  assert.equal(run.error, null, String(run.error && run.error.message))
  // The walled finding's marker reaches the product-owner and the scenario-reviewer alone;
  // no clerk, adversary, ui-reviewer or story-writer prompt carries it.
  let markerPrompts = 0
  for (const call of run.calls || []) {
    const prompt = call.prompt || ''
    if (prompt.includes('HS-007-marker')) {
      markerPrompts++
      assert.ok(
        call.agentType === 'vsdd-factory:product-owner' || call.agentType === 'vsdd-factory:scenario-reviewer',
        `${call.label}: the walled text reached ${call.agentType}`,
      )
    }
  }
  assert.ok(markerPrompts >= 1, 'the marker reached its holder')
  // The held finding is routed by the wall, never by its owner: an architect-owned
  // finding under the holdout wall goes to the first row (the product-owner's
  // holdout-scenarios method), because no reviewer of the loop may hear its claim.
  const heldFix = stepNames(run, /^checks-fix-holdout-scenarios-r\d+$/)
  assert.ok(heldFix.length === 1, `the held finding took the first row: ${heldFix.join(',')}`)
  const heldCall = (run.calls || []).find((c) => c.result && c.result.step && /^checks-fix-holdout-scenarios-r\d+$/.test(c.result.step.name))
  assert.equal(heldCall.agentType, 'vsdd-factory:product-owner', 'the first row\'s agent fixes the held finding')
  // The wall line (count, no findings) is what the fixer's group is told.
  const toldWall = (run.calls || []).some((c) => (c.prompt || '').includes('inside the holdout wall'))
  assert.ok(toldWall, 'the walled check\'s line reached the fixer')
  // the claims ride as keys: no title, note or observed text of a walled finding elsewhere.
  for (const call of run.calls || []) {
    if (call.agentType === 'vsdd-factory:scenario-reviewer') continue
    const prompt = call.prompt || ''
    if (prompt.includes('holdout:code:specs:m1') || prompt.includes('"note"')) {
      assert.ok(prompt.includes('product-owner') || call.agentType === 'vsdd-factory:clerk', `${call.label}: a claim left the loop`)
    }
  }
})

test('scen::probe, by hand', async () => {
  // passed at the step's head with items an array: the scenario loop runs on it.
  const passed = await runFeature({ ...SCENARIOS.scenPassed })
  assert.ok(stepNames(passed, /^review-scenarios-l1-p1$/).length === 1, 'the loop runs on the passing entry')
  assert.deepEqual(plain(passed.result.verdicts.map((v) => v.loop)), ['specification', 'scenarios'])

  // not passed with files 0: no loop, logged.
  const noFiles = await runFeature({ ...SCENARIOS.scenNoFiles })
  assert.deepEqual(stepNames(noFiles, /^review-scenarios-l1-p1$/), [], 'files 0: no loop')
  assert.ok((noFiles.logs || []).some((one) => one.includes('no scenario file to review')), 'the skip is logged, never silent')

  // files 2, failing: R10, its failures.
  const failing = await runFeature({ ...SCENARIOS.scenFailing })
  assert.equal(failing.result.status, 'blocked', failing.result.summary)

  // no entry at all: R10 with the case's own summary, never a skip (WR-wf-feature-4).
  const noEntry = await runFeature({ ...SCENARIOS.scenNoEntry })
  assert.deepEqual(stepNames(noEntry, /^review-scenarios-l1-p1$/), [])
  assert.equal(noEntry.result.status, 'blocked', noEntry.result.summary)
  assert.equal(noEntry.result.summary, 'scenarios-check returned no usable spec gate entry.')

  // another head: not at the step's head, so R10, and the run says its own word.
  const foreign = await runFeature({ ...SCENARIOS.scenForeignHead })
  assert.equal(foreign.result.status, 'blocked', foreign.result.summary)
  assert.equal(foreign.result.summary, 'vsdd gate spec printed no review items (metrics.items).')

  // items no array: R10 with M1.
  const notArray = await runFeature({ ...SCENARIOS.scenItemsNotArray })
  assert.equal(notArray.result.status, 'blocked')
  assert.equal(notArray.result.summary, 'vsdd gate spec printed no review items (metrics.items).')
})

test('args::forms, ::refused', async () => {
  const text = await runFeature({ ...SCENARIOS.typedForms })
  const obj = await runFeature({ ...SCENARIOS.objectForms })
  const lineOf = (run) => clerkLines(run, /vsdd survey feature/)[0]
  assert.equal(lineOf(text), lineOf(obj), 'text and object give one survey command')
  assert.match(lineOf(text), /--request-uri CSV%20export%20drops%20the%20last%20row/)
  assert.match(lineOf(text), /--intent bug-fix/)
  assert.match(lineOf(text), /--severity critical/)

  const exotic = await runFeature({ ...SCENARIOS.exoticRequest })
  const line = clerkLines(exotic, /vsdd survey feature/)[0]
  const m = /--request-uri (\S+)/.exec(line)
  assert.ok(m, 'the request is one segment')
  assert.match(m[1], /^[A-Za-z0-9%._~-]+$/, 'one encoded segment, whole')
  assert.equal(decodeURIComponent(m[1]), exotic._scenario.args.request)
  for (const call of (exotic.calls || []).filter((one) => one.agentType === 'vsdd-factory:clerk')) {
    const last = (call.prompt || '').split('\n').pop()
    assert.match(last, /^[A-Za-z0-9%._~=/:,@+ -]+$/, `the clerk command is one safe line: ${last}`)
  }

  const repo = await runFeature({ ...SCENARIOS.withRepo })
  const repoLines = (repo.calls || []).filter((c) => (c.prompt || '').includes('--repo api'))
  assert.equal(repoLines.length, 1, 'the repo reaches the survey and no child')
  assert.ok((repoLines[0].prompt || '').includes('vsdd survey feature'))

  // R1: a bad argument, no agent.
  const bad = await runFeature({ ...SCENARIOS.badAmend })
  assert.equal(bad.result.status, 'failed')
  assert.equal(bad.result.summary, 'Bad argument amend: true or false.')
  assert.equal((bad.calls || []).length, 0, 'no agent on a bad argument')

  // R1 for each word key: a given value that survives no safe() ends the run
  // before any agent, dropped nowhere (WR-wf-feature-3).
  for (const [name, key] of [
    ['badIntent', 'intent'],
    ['badSeverity', 'severity'],
    ['badCycle', 'cycle'],
    ['badRepo', 'repo'],
  ]) {
    const refused = await runFeature({ ...SCENARIOS[name] })
    assert.equal(refused.result.status, 'failed', `${name}: ${refused.result.summary}`)
    assert.equal(refused.result.summary, `Bad argument ${key}: identifiers and path segments only.`, name)
    assert.equal((refused.calls || []).length, 0, `${name}: no agent on a bad ${key}`)
  }

  const word = await runFeature({ ...SCENARIOS.amendWord })
  assert.ok(clerkLines(word, /vsdd survey feature .*--amend/).length === 1)
  const noAmend = await runFeature({ ...SCENARIOS.amendFalse })
  assert.ok(clerkLines(noAmend, /vsdd survey feature(?!.*--amend)/).length === 1)
})

const RESULTS_OF = [
  'fastBugfix', 'childFails', 'held', 'noFrameRequest', 'unknownLimit', 'closeSilent', 'stdFresh',
  'badAmend', 'unmetPrecondition', 'refusedWithRun', // R1, R2, R3 (WR-wf-feature-5)
  'closeRefused', 'closeHeld', // the overlays of ORCH-119
]

test('result::schema', async () => {
  for (const name of RESULTS_OF) {
    const run = await runFeature({ ...SCENARIOS[name] })
    const res = run.result
    for (const key of ['workflow', 'subject', 'status', 'summary', 'route', 'stories', 'verdicts', 'counts', 'agents', 'spent']) {
      assert.ok(key in res, `${name}: the result lacks ${key}`)
    }
    assert.equal(typeof res.agents, 'number', `${name}: agents`)
    assert.equal(typeof res.spent, 'number', `${name}: spent`)
    assert.ok(Array.isArray(res.stories), `${name}: stories`)
    if (res.progress !== undefined || res.decisions !== undefined) {
      assert.ok('progress' in res && 'decisions' in res && 'next' in res, `${name}: the close's keys arrive together`)
    } else {
      // R2 adds next alone; every other result carries no close keys at all.
      assert.ok(res.next === undefined || (res.next && typeof res.next === 'object'), `${name}: next rides alone on R2`)
    }
    validateValue(RESULT_SCHEMA, res, `${name}: workflow-result`)
    assert.ok(Object.keys(res.counts).includes('agents') && Object.keys(res.counts).includes('spikes'))
    assert.equal(res.workflow, 'feature')
    assert.ok(res.spent - res.agents >= 0, `${name}: the children are charged to spent, not agents`)
  }
})

test('end::precondition, ::queued, ::cross_repo, ::survey_lost, ::not_on_path', async () => {
  const unmet = await runFeature({ ...SCENARIOS.unmetPrecondition })
  assert.equal(unmet.result.status, 'blocked')
  assert.match(unmet.result.summary, /baseline_exists: no baseline/)
  // R2 hands next over as the survey gave it (the canned answer's own).
  assert.deepEqual(unmet.result.next, { kind: 'workflow', command: 'vsdd-factory:feature', args: {} })

  const queued = await runFeature({ ...SCENARIOS.surveyQueued })
  assert.equal(queued.result.status, 'blocked')
  assert.match(queued.result.summary, /^queued: CR-3 starts when cycle c-1 closes/)
  assert.ok('next' in queued.result, 'R2 adds next alone')

  const crossRepo = await runFeature({ ...SCENARIOS.crossRepoRefused })
  assert.equal(crossRepo.result.status, 'blocked')
  assert.match(crossRepo.result.summary, /hub layout is not built yet/)

  const lost = await runFeature({ ...SCENARIOS.surveySilent })
  assert.equal(lost.result.status, 'blocked')
  assert.match(lost.result.summary, /^The clerk step returned nothing, twice\./)
  assert.equal(clerkLines(lost, /vsdd survey feature/).length, 4, 'the survey is asked twice: each ask tries the relay twice')

  const onPath = await runFeature({ ...SCENARIOS.surveyNotOnPath })
  assert.equal(onPath.result.status, 'blocked')
  assert.match(onPath.result.summary, /^vsdd_not_on_path: the session's shell snapshot failed/)
  assert.equal(clerkLines(onPath, /vsdd survey feature/).length, 1, 'a missing tool is not asked twice')

  const relayBackground = await runFeature({ ...SCENARIOS.fastBugfix })
  assert.ok((relayBackground.calls || []).every((c) => !(c.prompt || '').includes(BACKGROUND_SENTENCES) || c.agentType === 'vsdd-factory:clerk'))
})

test('end::frame, ::limit, ::close_lost, ::throw, ::not_closed', async () => {
  const frame = await runFeature({ ...SCENARIOS.noFrameRequest })
  assert.equal(frame.result.summary, 'The survey named no change request (config.frame.request).')
  const frameAbsent = await runFeature({ ...SCENARIOS.frameAbsent })
  assert.equal(frameAbsent.result.summary, 'The survey named no change request (config.frame.request).')

  const limit = await runFeature({ ...SCENARIOS.unknownLimit })
  assert.equal(limit.result.status, 'failed', limit.result.summary)
  assert.ok(clerkLines(limit, /checkpoint feature --run r1 --outcome failed --json/).length >= 1)

  const closeLost = await runFeature({ ...SCENARIOS.closeSilent })
  assert.equal(closeLost.result.status, 'failed')
  assert.match(closeLost.result.summary, /The checkpoint did not answer for run r1/)
  assert.equal(clerkLines(closeLost, /checkpoint feature/).length, 2, 'a close that prints nothing is asked once more')

  const thrown = await runFeature({ ...SCENARIOS.throwingStep })
  assert.equal(thrown.result.status, 'failed')
  assert.match(thrown.result.summary, /^The script stopped on an error: /)

  const notClosed = await runFeature({ ...SCENARIOS.partialNoDecision })
  // A fast route ran no review: its own summary stands, and the M4 rewrite is silent
  // (WR-wf-feature-12).
  assert.equal(notClosed.result.status, 'partial')
  assert.equal(notClosed.result.summary, 'The change is delivered; the checkpoint closes the cycle.')
  const stdPartial = await runFeature({ ...SCENARIOS.stdPartialNoDecision })
  assert.equal(stdPartial.result.status, 'partial')
  assert.match(stdPartial.result.summary, /but the checkpoint answered partial and opened no decision/)

  const deltaStuck = await runFeature({ ...SCENARIOS.deltaNotDone })
  assert.equal(deltaStuck.result.status, 'blocked', deltaStuck.result.summary)
  assert.equal(deltaStuck.result.summary, 'the analysis cannot be written')
})

// ORCH-678: the delta step reads the base for what the request asks. A request
// the tree already holds is answered by the step's blocked sentence, and the
// frame ends on that sentence: no route relay, no readiness pass, no
// story-draft, no gate — the step's summary rides to the run's answer whole,
// and the close's `next` rides with it.
test('delta::met_request: the frame ends on the step\'s met sentence', async () => {
  const run = await runFeature({ ...SCENARIOS.deltaMetRequest })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  assert.equal(run.result.status, 'blocked', run.result.summary)
  assert.ok(run.result.summary.startsWith(MET_REQUEST_SENTENCE), run.result.summary)
  assert.ok(run.result.summary.includes(MET_REQUEST_WAY_OUT), run.result.summary)
  assert.ok(run.result.summary.length <= 600, String(run.result.summary.length))
  assert.deepEqual(stepNames(run, /^delta$/), ['delta'], 'the delta step ran once')
  assert.equal(clerkLines(run, /feature route --run r1/).length, 0, 'no route relay for a met request')
  assert.deepEqual(stepNames(run, /^story-draft$/), [], 'no story is drafted')
  assert.deepEqual(stepNames(run, /^readiness-/), [], 'no readiness pass runs')
  assert.equal(clerkLines(run, /\bgate spec\b/).length, 0, 'no gate is called')
  assert.deepEqual(startedIds(run), [], 'no child is started for a met request')
  assert.deepEqual(run.result.next, { kind: '' }, 'the close\'s next rides whole')
})

// ORCH-119: a close that refuses is an answer, and its error rides whole after the
// summary; the sentence that names the run's work finished stands before it on the
// done path. The missing tool keeps its remedy; only silence is asked twice.
test('end::close_refused', async () => {
  const run = await runFeature({ ...SCENARIOS.closeRefused })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  assert.equal(run.result.status, 'failed', run.result.summary)
  assert.ok(run.result.summary.startsWith('The run finished, but the checkpoint refused the close'),
    run.result.summary)
  assert.ok(run.result.summary.endsWith(ERR_200), run.result.summary)
  assert.ok(run.result.summary.length <= 600, String(run.result.summary.length))
  assert.equal(clerkLines(run, /checkpoint feature --run r1/).length, 1, 'a refusal is not asked again')
})

test('end::close_held', async () => {
  const run = await runFeature({ ...SCENARIOS.closeHeld })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('; '))
  assert.equal(run.result.status, 'partial', run.result.summary)
  assert.equal(run.result.summary,
    'The change is delivered; the checkpoint closes the cycle. the review verdict is failed (no_result)',
    run.result.summary)
  assert.equal(clerkLines(run, /checkpoint feature --run r1/).length, 1, 'an answer is not asked again')
})

// The table of ORCH-119: every class of the close through the real script, on the fast
// route's done path, on the standard route's done path where M4 can speak, on a path
// that closes failed or blocked, and on the long-why base the composer is read by.
const TABLE_BASES = ['fastBugfix', 'stdPartialNoDecision', 'childFails', 'throwLong']

test('end::close_table', async () => {
  const okWordOf = { fastBugfix: 'done', stdPartialNoDecision: 'partial', childFails: 'blocked', throwLong: 'failed' }
  const classes = [
    { name: 'ok', close: (w) => [{ ok: true, error: '', status: w, progress: true, decisions: [], next: { kind: '' } }], status: (w) => w, calls: 1 },
    { name: 'refusal-20', close: () => [refusalClose(ERR_20)], status: () => 'failed', calls: 1, error: ERR_20 },
    { name: 'refusal-200', close: () => [refusalClose(ERR_200)], status: () => 'failed', calls: 1, error: ERR_200 },
    { name: 'refusal-700', close: () => [refusalClose(ERR_700)], status: () => 'failed', calls: 1, error: ERR_700 },
    { name: 'not-on-path', close: () => [refusalClose('vsdd_not_on_path')], status: () => 'failed', calls: 1 },
    { name: 'silent-empty', close: () => [silentClose(), silentClose()], status: () => 'failed', calls: 2, silent: true },
    { name: 'silent-relay', close: () => [silentClose(), { ...silentClose(), error: RELAY_LOST_SENTENCE }], status: () => 'failed', calls: 2, silent: true },
    { name: 'silent-then-refusal', close: () => [silentClose(), refusalClose(ERR_200)], status: () => 'failed', calls: 2, error: ERR_200 },
    { name: 'silent-then-ok', close: (w) => [silentClose(), { ok: true, error: '', status: w, progress: true, decisions: [], next: { kind: '' } }], status: (w) => w, calls: 2 },
    { name: 'held', close: () => [heldClose('partial', ERR_200)], status: () => 'partial', calls: 1, error: ERR_200 },
  ]
  for (const base of TABLE_BASES) {
    for (const one of classes) {
      const row = `${base}::${one.name}`
      const run = await runFeature({ ...SCENARIOS[base], close: one.close(okWordOf[base]) })
      assert.equal(run.error, null, `${row}: ${run.error && run.error.message}`)
      assert.deepEqual(run.problems, [], `${row}: ${run.problems.join('; ')}`)
      const res = run.result
      validateValue(RESULT_SCHEMA, res, `${row}: workflow-result`)
      assert.equal(res.status, one.status(okWordOf[base]), `${row}: ${res.summary}`)
      assert.equal(clerkLines(run, /checkpoint feature --run r1/).length, one.calls, `${row}: the close's asks`)
      assert.ok(res.summary.length <= 600, `${row}: the summary is ${res.summary.length} characters`)
      if (one.silent) {
        assert.match(res.summary, new RegExp(`The checkpoint did not answer for run r1`), `${row}: ${res.summary}`)
        continue
      }
      if (one.name === 'not-on-path') {
        assert.match(res.summary, /^vsdd_not_on_path:/, `${row}: ${res.summary}`)
        continue
      }
      if (one.name === 'ok' || one.name === 'silent-then-ok') continue
      // a refusal or a held close keeps its error whole at the summary's end; only the
      // 700-character one is cut, at its end, and the done path's sentence stands whole.
      const cut = one.error.length > 600 ? one.error.slice(0, 600) : one.error
      assert.ok(res.summary.endsWith(one.error) || res.summary.endsWith(cut), `${row}: ${res.summary}`)
      if (one.name === 'refusal-700' && base === 'fastBugfix') {
        assert.ok(res.summary.startsWith('The run finished, but the checkpoint refused the close'), `${row}: ${res.summary}`)
      }
    }
  }
})

test('end::r3: a refusal with a run id closes the run failed', async () => {
  const refused = await runFeature({ ...SCENARIOS.refusedWithRun })
  assert.equal(refused.result.status, 'failed', refused.result.summary)
  assert.equal(refused.result.summary, 'the survey refused the request')
  assert.ok(clerkLines(refused, /checkpoint feature --run r1 --outcome failed --json/).length >= 1, 'the close names the outcome')
})

test('end::tier: the typed survey refuses an unusable override at the agent call', async () => {
  // R4's tier half is the typed survey's own refusal: the harness validates the answer
  // against S_SURVEY, so a tier_override without an effort never reaches the run.
  const run = await runFeature({
    config: (c) => ({ ...c, tier_override: { model: 'fable' } }),
  })
  assert.ok(run.error, 'the unusable override is refused loudly')
  assert.match(String(run.error && run.error.message), /tier_override|effort/)
})

test('the background sentences and the opener word for word', async () => {
  const run = await runFeature({ ...SCENARIOS.fastBugfix })
  const survey = (run.calls || []).find((c) => (c.prompt || '').includes('vsdd survey feature'))
  assert.ok((survey.prompt || '').includes(BACKGROUND_SENTENCES))
  const delta = (run.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'delta')
  assert.ok((delta.prompt || '').includes(OPENER), 'the standard opener is W\'s')
  assert.ok((delta.prompt || '').includes('Change request CR-1.'), 'Q opens the delta task')
  const draft = (run.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'story-draft')
  assert.ok((draft.prompt || '').includes('The change analysis is at /proj/.factory/cycles/c-1/units/feature.json'), 'DR after delta')
})

test('fast::hub: one readiness pass a member, the repo named (widen-hub-gates-r2-C1-1)', async () => {
  // A hub: two members lack the same need. One story-writer pass a (need, repo)
  // item, keyed readiness-<need>-<repo>, each naming its member to the
  // story-writer; the change's own story follows.
  const run = await runFeature({ ...SCENARIOS.passesHubTwins })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(run.problems, [], `${run.problems.join('; ')}`)
  assert.deepEqual(stepNames(run, /^readiness-/), ['readiness-scaffold-twin', 'readiness-scaffold-api'])
  const promptOf = (stepName) => {
    const call = (run.calls || []).find((c) => c.result && c.result.step && c.result.step.name === stepName)
    return call ? call.prompt || '' : ''
  }
  assert.match(promptOf('readiness-scaffold-twin'), /Write the one readiness chore story for scaffold: kind chore, impl_method repo-setup, repo: twin, and no other\./)
  assert.match(promptOf('readiness-scaffold-api'), /Write the one readiness chore story for scaffold: kind chore, impl_method repo-setup, repo: api, and no other\./)
  // Each member's chore is delivered alone before the next item is read, and the
  // change's own story is last.
  const markers = (run.calls || []).filter((c) => {
    const st = c.result && c.result.step
    return (st && st.workflow === 'feature' && /^(readiness-|story-draft)/.test(st.name)) || (c.prompt || '').includes('gate green --story')
  }).map((c) => {
    const st = c.result && c.result.step
    return st && st.workflow === 'feature' ? st.name : 'child'
  })
  assert.deepEqual(markers, [
    'child', 'readiness-scaffold-twin', 'child', 'readiness-scaffold-api', 'child', 'story-draft',
  ], `the passes and their deliveries in order: ${markers.join(', ')}`)

  // A single project's fast route answers as on the base: the bare item's key and
  // task keep their words, and no repo is named.
  const single = await runFeature({ ...SCENARIOS.passesScaffold })
  assert.equal(single.error, null, String(single.error))
  assert.deepEqual(stepNames(single, /^readiness-/), ['readiness-scaffold'])
  const barePrompt = ((single.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'readiness-scaffold') || {}).prompt || ''
  assert.ok(barePrompt.includes('Write the one readiness chore story for scaffold: kind chore, impl_method repo-setup, and no other.'), barePrompt)
})

test('relays::lost_metrics: a passing check without its items is asked once more (ORCH-685)', async () => {
  // Lost once at the check before the review: the second ask under the same step
  // name is answered whole, and the review works from the second answer's set.
  const lostOnce = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0 } }), checkResult({ sha: 'cs9' })],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  })
  assert.equal(lostOnce.result.status, 'needs_human', lostOnce.result.summary)
  const review = (lostOnce.calls || []).find((c) => c.result && c.result.step && /^review-product-l1-p1$/.test(c.result.step.name))
  assert.ok(review, 'the review ran')
  assert.ok((review.prompt || '').includes('The commit under review: cs9'), 'the second answer’s set is what the review works from')

  // Lost for ever: the relay asks three times in all (the gate's schema, the items
  // schema, the relay's own retry), and the run ends with the lost key's name.
  const lostForever = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0 } })],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  })
  assert.equal(lostForever.result.status, 'blocked', lostForever.result.summary)
  assert.equal(clerkLines(lostForever, /\bgate spec\b/).length, 3, 'three asks in all')
  // The relay's own lost-key error is the run's end: it names the key.
  assert.equal(lostForever.result.summary, "The clerk's relay lost metrics.items.")
})

test('relays::lost_metrics_after_fix: the re-check after a fix round is asked once more too (ORCH-685)', async () => {
  // The check before the review fails with one routable finding; the re-check after
  // the review's fix round answers once without its items and once whole, and the
  // loop goes on to pass 2 in the same run.
  const run = await runFeature({
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding({ key: 'code:specs:r1', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['f1'] }),
      checkResult({ sha: 'cs2' }),
      checkResult({ metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0 } }),
      checkResult({ sha: 'cs8' }),
    ],
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:r2', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } }),
      ],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:r2', outcome: 'resolved' }] },
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  })
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  const secondPass = (run.calls || []).find((c) => c.result && c.result.step && c.result.step.name === 'review-product-l1-p2')
  assert.ok(secondPass, 'the loop reached pass 2 in the same run')
  assert.ok((secondPass.prompt || '').includes('The commit under review: cs8'), 'the re-check’s second answer is the set')
})

// ORCH-2298: the amended close says what was advisory — the count and the highest severity, and
// nothing of any finding; the amendment play of
// feature_amendment.test.mjs is the plumbing's model, only the close's words are new here.
test('amend::orc: the amended close says the advisory findings\' count and highest severity', async () => {
  const inject = (base) => ({ ...base, data: { ...(base.data || {}), findings: [
    finding({ key: 'code:adv-1', spec_ref: '', repro: '' }),
    finding({ key: 'code:adv-2', spec_ref: '', repro: '' }),
  ] } })
  const run = await runFeature({
    ...SCENARIOS.amendRun,
    config: (c) => ({ ...c, frame: { request: 'CR-2', amendment: true, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md' } }),
    deltaExtra: { ui: true },
    steps: { 'evolve-architecture': (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'] } }), 'review-product-l1-p1': inject },
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the amended set' }], next: { kind: 'human' } }],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary,
    'The amended specification is reviewed: nothing blocking; 2 advisory, the highest high; the checkpoint opens the decision.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// The scenario loop's advisory finding joins the amended close, and nothing of it stands in the
// words: no key of its own, no walled key and no title of the walled finding.
test('amend::orc-scenarios: nothing of the scenario loop\'s advisory finding stands in the close', async () => {
  const holdout = finding({
    key: 'holdout:s1', category: 'holdout', scope: 'integration', owner: 'product-owner',
    location: { path: '' }, spec_ref: 'HS-001', grounded: false,
  })
  const scenarioFindings = (base) => ({ ...base, data: { ...(base.data || {}), findings: [holdout] } })
  const run = await runFeature({
    ...SCENARIOS.amendRun,
    config: (c) => ({ ...c, frame: { request: 'CR-2', amendment: true, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md' } }),
    deltaExtra: { ui: true },
    steps: { 'evolve-architecture': (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'] } }), 'review-scenarios-l1-p1': scenarioFindings },
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the amended set' }], next: { kind: 'human' } }],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary,
    'The amended specification is reviewed: nothing blocking; 1 advisory, the highest high; the checkpoint opens the decision.')
  assert.ok(!run.result.summary.includes('holdout:s1'), 'the walled finding\'s own key stands in the words')
  assert.ok(!run.result.summary.includes('walled:916b79eaeb3c'), 'a walled key stands in the words')
  assert.ok(!run.result.summary.includes(holdout.title), 'the walled finding\'s title stands in the words')
})

// A finding the survey waived is neither counted nor named in the amended close.
test('amend::orc-waived: a finding the survey waived is neither counted nor named', async () => {
  const run = await runFeature({
    ...SCENARIOS.amendRun,
    config: (c) => ({ ...c, frame: { request: 'CR-2', amendment: true, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md' } }),
    deltaExtra: { ui: true },
    surveyShape: (s) => ({ ...s, waived: ['code:v1'] }),
    steps: { 'evolve-architecture': (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'] } }), 'review-product-l1-p1': (base) => ({ ...base, data: { ...(base.data || {}), findings: [finding({ key: 'code:v1' })] } }) },
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the amended set' }], next: { kind: 'human' } }],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary,
    'The amended specification is reviewed; the checkpoint opens the decision.')
})

// The clause stands only where every loop the run ran converged (ORCH-2298 and ORCH-2429, levelled
// behind the second pass): a specification loop stopped at its cap holds a blocking finding open, so
// the amended close is the base's sentence byte for byte although the scenario loop behind it
// converged over an advisory finding. The other half of the condition (a scenario loop at its cap
// behind a specification loop that converged over advisory findings) is held by no test here: this
// harness's run of that kind ends at the spec gate's refusal before the close.
test('amend::orc-cap-spec: a specification loop stopped at its cap leaves the amended close the base\'s sentence', async () => {
  const run = await runFeature({
    ...SCENARIOS.amendRun,
    config: (c) => ({ ...c, frame: { request: 'CR-2', amendment: true, baseline: 'v1.2.0', brief: '.factory/specs/product/brief.md' } }),
    deltaExtra: { ui: true },
    steps: { 'evolve-architecture': (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'] } }) },
    checks: [checkResult()],
    limits: { passes: 2 },
    findings: {
      'review-product-l1-p1': [finding()],
      'review-product-l1-p2': [finding()],
      'review-scenarios-l1-p1': [finding({
        key: 'holdout:s1', category: 'holdout', scope: 'integration', owner: 'product-owner',
        location: { path: '' }, spec_ref: 'HS-001', grounded: false,
      })],
    },
    claims: { 'review-product-l1-p2': [{ key: finding().key, outcome: 'not_resolved' }] },
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'open issues' }], next: { kind: 'done' } }],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.verdicts.map((v) => `${v.loop} ${v.outcome} ${v.reason}`).join('; '),
    'specification blocked cap; scenarios converged clean')
  assert.equal(run.result.summary, 'The amended specification is reviewed; the checkpoint opens the decision.')
})

// Where no scenario file stands the scenario loop is skipped and the specification loop is the
// run's one loop: its advisory findings reach the close from the site behind that loop
// (co-final-product-460-r2-C1-1), on the harness's own scenNoFiles.
test('scen::orc-no-files: the specification loop\'s advisory findings reach the close where no scenario loop ran', async () => {
  const adv = (key) => finding({ key, spec_ref: '', repro: '' })
  const run = await runFeature({
    ...SCENARIOS.scenNoFiles,
    steps: { 'review-product-l1-p1': (base) => ({ ...base, data: { ...(base.data || {}), findings: [adv('code:adv-1'), adv('code:adv-2')] } }) },
  })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(stepNames(run, /^review-scenarios-l1-p1$/), [], 'files 0: no scenario loop')
  assert.equal(run.result.summary,
    'The specification is evolved and reviewed: nothing blocking; 2 advisory, the highest high; the checkpoint opens the decision.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// The same site hands the survey's waivers: a finding the survey waived is neither counted nor
// named, and the close is the base's sentence byte for byte.
test('scen::orc-no-files-waived: a finding the survey waived is neither counted nor named where no scenario loop ran', async () => {
  const run = await runFeature({
    ...SCENARIOS.scenNoFiles,
    surveyShape: (s) => ({ ...s, waived: ['code:v1'] }),
    steps: { 'review-product-l1-p1': (base) => ({ ...base, data: { ...(base.data || {}), findings: [finding({ key: 'code:v1' })] } }) },
  })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(stepNames(run, /^review-scenarios-l1-p1$/), [], 'files 0: no scenario loop')
  assert.equal(run.result.summary, 'The specification is evolved and reviewed; the checkpoint opens the decision.')
})
