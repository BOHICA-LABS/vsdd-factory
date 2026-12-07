// The widened story unit: the tool's ci_failed and awaiting_merge answers, a re-freeze after a
// repair, a step's spike served inside the run, a person's direct, and the flag items. Every test
// runs the shipped plugins/vsdd-factory/workflows/story.js through runStory and holds the
// contract of the step table against every call. Run: node --test tests/workflows/story_rest.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { validateValue } from './harness.mjs'
import { unit, finding, contract, SCENARIOS, runStory, askOnce, ROOT } from './story_scenario.mjs'

const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')

const story = async (name, mods = {}) => {
  const run = await runStory({ ...SCENARIOS[name], ...mods })
  assert.equal(run.error, null, `${name}: ${run.error && run.error.message}`)
  assert.deepEqual(run.problems, [], `${name}: the contract failed:\n${run.problems.join('\n')}`)
  return run
}

const named = (run, name) => run.calls.filter((c) => (c.label || '').includes(` · ${name} `) || (c.label || '').endsWith(` · ${name}`))
const first = (run, name) => named(run, name)[0]
const names = (run) => run.calls.map((c) => /· ([a-z0-9-]+)/.exec(c.label)?.[1])
const runners = (run) => run.calls.filter((c) => c.agentType === 'vsdd-factory:spike-runner')
const DEFECTS = [{ path: 'tests/test_blade.py', test: 'test_median', reason: 'asserts the old behaviour' }]
// The word the close is asked with, read off the close prompt itself (WR-story-rest-2): 'failed'
// when the script dictates --outcome failed, 'plain' for a close without it, null when no close
// ran. Standalone, the result's status is the canned checkpoint's (D1), so only this word proves
// which end the script itself chose.
const closeWord = (run) => {
  const close = named(run, 'close')[0]
  if (!close) return null
  return close.prompt.includes('--outcome failed') ? 'failed' : 'plain'
}

// ---------------------------------------------------------------- 3.1 the result

test('every end carries the result keys', async () => {
  // 3.1, a scenario for each row of the word table and the child form: the thirteen keys on every
  // path, the checkpoint's three beside them standalone after a survey that opened a run.
  const KEYS = ['advisory', 'agents', 'counts', 'deferred', 'merged_sha', 'pr', 'passes', 'status', 'subject', 'summary', 'verdicts', 'workflow', 'spikes']
  const schema = JSON.parse(fs.readFileSync(path.join(PLUGIN, 'schemas', 'workflow-result.schema.json'), 'utf8'))
  for (const [name, word] of [['clean', 'done'], ['awaitingMerge', 'needs_human'], ['deliveryRoundsBound', 'blocked'], ['foreignSha', 'failed']]) {
    const run = await story(name)
    assert.equal(run.result.status, word)
    assert.equal(closeWord(run), name === 'foreignSha' ? 'failed' : 'plain', `${name}: the close is not asked with the end's word`)
    assert.deepEqual(Object.keys(run.result).sort(), [...KEYS, 'decisions', 'next', 'progress'].sort(),
      `${name}: the result keys are not the table's`)
    assert.equal(typeof run.result.summary, 'string')
    assert.ok(Number.isInteger(run.result.passes) && Number.isInteger(run.result.advisory))
    assert.ok(Array.isArray(run.result.verdicts) && Array.isArray(run.result.deferred))
    assert.deepEqual(Object.keys(run.result.counts).sort(), ['agents', 'spikes'])
    validateValue(schema, run.result, name)
  }
  // The survey that refused with no run: blocked, no close, so no checkpoint keys.
  const refused = await story('surveyRefused')
  assert.equal(refused.result.status, 'blocked')
  assert.equal(closeWord(refused), null, 'a survey that refused ran a close')
  assert.deepEqual(Object.keys(refused.result).sort(), [...KEYS, 'next'].sort())
  // The child form: no checkpoint keys.
  const u = unit()
  const child = await story('clean', {
    args: { story: u.id, position: u, run_id: 'r1', project_dir: '/proj', plugin_root: '/plugin', tier: null, limits: { agents: 40, passes: 3, delivery_rounds: 3, attempts: 2, spikes_per_step: 2, spikes_per_run: 6, story_agents: 3 } },
  })
  assert.equal(child.result.status, 'done')
  assert.deepEqual(Object.keys(child.result).sort(), KEYS.sort())
  // A bad id: thirteen keys, failed, no close.
  const bad = await story('badId')
  assert.deepEqual(Object.keys(bad.result).sort(), KEYS.sort())
  assert.equal(bad.result.status, 'failed')
  assert.equal(closeWord(bad), null, 'a bad id ran a close')
})

// ---------------------------------------------------------------- row 1: ci_failed

test('ci failed repairs and delivers with the link in the result', async () => {
  const run = await story('ciFailed')
  const repair = first(run, 'repair-1')
  assert.ok(repair, 'no repair step after ci_failed')
  assert.match(repair.prompt, /Delivery failed \(ci_failed\): ci: the build is red/)
  assert.ok(names(run).includes('review-adversary-l2-p1'), 'the scoped review did not run')
  assert.ok(names(run).includes('deliver-2'), 'no second delivery')
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.pr, 'https://example/pr/7', 'the link the delivery named is not in the result')
})

// ---------------------------------------------------------------- row 2: awaiting_merge

test('waits names the kind and the link, each when the answer carries it', async () => {
  // 3.3 in four worked examples: the words are the script's own; the link rides in pr.
  const both = await story('awaitingMergeKind')
  assert.equal(both.result.status, 'needs_human')
  assert.equal(both.result.summary,
    "Story S-1.01 passed every gate and waits for a person's merge decision (protected_path): https://example/pr/9.")
  assert.equal(both.result.pr, 'https://example/pr/9')

  const kindOnly = await story('awaitingMergeLocal')
  assert.equal(kindOnly.result.summary,
    "Story S-1.01 passed every gate and waits for a person's merge decision (configured).")
  assert.equal(kindOnly.result.pr, '')

  const linkOnly = await story('awaitingMerge')
  assert.equal(linkOnly.result.summary,
    "Story S-1.01 passed every gate and waits for a person's merge decision: https://example/pr/9.")

  const neither = await story('awaitingMerge', {
    deliveries: [{ ok: true, error: '', state: 'awaiting_merge', pr: '', merged_sha: '', detail: '', reviewed_sha: 'rv1', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
  })
  assert.equal(neither.result.summary, "Story S-1.01 passed every gate and waits for a person's merge decision.")
})

// ---------------------------------------------------------------- rows 9 and 10: the guards

test('odd state is blocked with the state named', async () => {
  const run = await story('awaitingMerge', {
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }],
    deliveries: [{ ok: true, error: '', state: 'checkout_dirty', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
  })
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'Delivery stopped in state checkout_dirty.')
  assert.equal(closeWord(run), 'plain')
})

test('a repairable state with no usable reviewed_sha fails naming the field', async () => {
  for (const reviewed_sha of ['', '-x oops']) {
    const run = await runStory({
      close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }],
      deliveries: [{ ok: true, error: '', state: 'ci_failed', pr: '', merged_sha: '', detail: 'ci red', reviewed_sha, changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
    })
    assert.equal(run.error, null, String(run.error && run.error.message))
    assert.equal(run.result.status, 'failed', `reviewed_sha ${reviewed_sha}: not failed`)
    assert.match(run.result.summary, /reviewed_sha/)
    assert.match(first(run, 'close').prompt, /--outcome failed/)
  }
  // The same answer with a state and a commit that work repairs (the contrast is sr::ci failed).
  const run = await story('ciFailed')
  assert.equal(run.result.status, 'done')
})

// ---------------------------------------------------------------- row 3: the re-freeze

test('refreeze routes the repair through the test-writer and back', async () => {
  const run = await story('refreezeAfterRepair')
  assert.deepEqual(names(run), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'repair-1', 'test-defects-r1', 'repair-1-again', 'review-adversary-l2-p1', 'deliver-2', 'close'])
  const repair = first(run, 'repair-1')
  assert.match(repair.prompt, /Delivery failed \(conflict\): behind Repair it\./)
  assert.match(repair.prompt, /frozen test says "frozen test changed"|green gate says "frozen test changed"/)
  assert.match(repair.prompt, /data\.test_defects/)
  assert.match(repair.prompt, /gate green --story S-1\.01 --run r1 --since h2/)
  const writer = first(run, 'test-defects-r1')
  assert.match(writer.prompt, /The repairing builder reports these frozen tests as needing a change: \[\{"path":"tests\/test_blade\.py"/)
  assert.match(writer.prompt, /gate red --story S-1\.01 --run r1 --refreeze/)
  const again = first(run, 'repair-1-again')
  assert.match(again.prompt, /The test-writer answered your report of frozen tests/)
  assert.match(again.prompt, /gate green --story S-1\.01 --run r1 --since h2/)
  // Loop 2's items are repair-1-again's changed_files, the second repair's answer.
  assert.match(first(run, 'review-adversary-l2-p1').prompt, /Account for each of: tests\/test_blade\.py/)
  assert.equal(run.result.status, 'done')
  // D3: the repair and its second run take S_IMPLEMENT_DATA, whose required data names
  // test_defects, so a report of frozen tests reaches the test-writer's branch (WR-story-rest-3).
  for (const name of ['repair-1', 'repair-1-again']) {
    const wanted = ((((first(run, name).schema || {}).properties || {}).data || {}).required) || []
    assert.ok(wanted.includes('test_defects'), `${name}: the schema's data does not require test_defects`)
  }
  // The frozen word rides only with a red gate: the same repair of a kind without one is bare.
  const noGate = await story('repairDefectsNoRedGate')
  const docsRepair = first(noGate, 'repair-1')
  assert.ok(!docsRepair.prompt.includes('The tests frozen at the red gate are read-only'), 'a no-red-gate repair carried the frozen word')
})

test('the test-writer’s commanded green run quotes a project path that is not one word', async () => {
  // WR-story-rest-1, the script's own command: the run directory enters the review fixer's
  // commanded green run as one quoted POSIX word, so the clerk's shell splits it as the one
  // directory it is.
  const run = await runStory({ ...SCENARIOS.strengthenedTest, project_dir: '/tmp/p q é' })
  assert.equal(run.error, null, run.error && run.error.message)
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  assert.equal(run.result.status, 'done')
  const words = (line) => (line.match(/'[^']*'|\S+/g) || []).map((w) => (w.startsWith("'") ? w.slice(1, -1) : w))
  const line = /After the re-freeze below, also run: (.*)/.exec(first(run, 'fix-test-writer-l1-p1').prompt)?.[1] || ''
  const argv = words(line)
  assert.deepEqual(argv.slice(0, 3), ['vsdd', '-C', '/tmp/p q é'], `the run directory is not one quoted word: ${line}`)
  // The commanded run is a whole green-gate call: it ends with the wait and json flags, so a slow
  // re-freeze is waited for and its answer reaches gates as JSON (WR-story-rest-C1-1).
  const at = argv.indexOf('--wait')
  assert.ok(at > 0 && argv[at + 1] === '540' && argv[at + 2] === '--json',
    `the commanded run lost its --wait 540 --json tail: ${line}`)
})

test('a second report of frozen tests in one round ends the run', async () => {
  const run = await story('refreezeAgainBlocked')
  assert.equal(run.result.status, 'blocked')
  assert.equal(closeWord(run), 'plain')
  assert.equal(named(run, 'test-defects-r1').length, 1, 'the test-writer ran twice in one round')
  assert.equal(named(run, 'review-adversary-l2-p1').length, 0, 'a review ran after the second report')
  assert.equal(names(run).includes('deliver-2'), false, 'a delivery ran after the second report')
  assert.match(run.result.summary, /second report/)
})

test('a report from a kind with a red gate reaches the test-writer', async () => {
  const run = await story('repairDefectsRedGate')
  const writer = first(run, 'test-defects-r1')
  assert.ok(writer, 'no test-writer step for a red-gate kind')
  assert.equal(writer.agentType, 'vsdd-factory:test-writer')
  assert.equal(first(run, 'repair-1').agentType, 'vsdd-factory:technical-writer')
  assert.equal(run.result.status, 'done')
  // Row 8's refusal: a report from a kind without a red gate is the repair's own end.
  const bare = await story('repairDefectsNoRedGate')
  assert.equal(bare.result.status, 'blocked')
  assert.equal(closeWord(bare), 'plain')
  assert.equal(named(bare, 'test-defects-r1').length, 0, 'a no-red-gate report ran the test-writer')
  assert.equal(names(bare).includes('review-adversary-l2-p1'), false, 'a review ran after the no-red-gate report')
  assert.equal(names(bare).includes('deliver-2'), false, 'a delivery ran after the no-red-gate report')
})

test('a bare blocked repair keeps its own summary', async () => {
  // 5.1: test_defects empty. A made() result with no data at all (the gate budget spent, the
  // gate stuck) takes the same end, held by the base's own frozen-test repair test.
  const run = await story('refreezeAfterRepair', {
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }],
    steps: { 'repair-1': (r) => ({ ...r, status: 'blocked', summary: 'the green gate is red', gates: [], head: '', data: { test_defects: [] } }) },
  })
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /the green gate is red/)
  assert.equal(named(run, 'test-defects-r1').length, 0, 'an empty report opened the test-writer branch')
  const stuck = await story('frozenTestBlocksRepair')
  assert.equal(stuck.result.status, 'blocked')
  assert.match(stuck.result.summary, /green gate still fails/)
  assert.equal(named(stuck, 'test-defects-r1').length, 0, 'a report-less stop opened the test-writer branch')
})

test('a stopping test-writer ends the round as its own word', async () => {
  const stop = (status) => ({
    close: [{ ok: true, error: '', status, progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }],
    steps: {
      'repair-1': (r) => ({
        ...r, status: 'blocked', summary: 'first report', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_blade.py', test: 'test_median', reason: 'asserts the old behaviour' }] },
      }),
      'test-defects-r1': (r) => ({ ...r, status, summary: 'the frozen tests are all yours', gates: [], head: '' }),
    },
  })
  const blocked = await story('refreezeAfterRepair', stop('blocked'))
  assert.equal(blocked.result.status, 'blocked')
  assert.equal(closeWord(blocked), 'plain', 'a stopping test-writer closed as failed')
  assert.match(blocked.result.summary, /the frozen tests are all yours/)
  assert.equal(names(blocked).includes('repair-1-again'), false)

  const failed = await story('refreezeAfterRepair', stop('failed'))
  assert.equal(failed.result.status, 'failed')
  assert.equal(closeWord(failed), 'failed')
  assert.match(first(failed, 'close').prompt, /--outcome failed/)
})

test('two rounds of reports repeat no step name', async () => {
  const run = await story('refreezeTwoRounds')
  assert.equal(run.result.status, 'done')
  assert.equal(named(run, 'test-defects').length, 1, 'the implement stage report ran twice')
  assert.equal(named(run, 'test-defects-r1').length, 1, 'the round-one report ran twice')
  assert.equal(named(run, 'test-defects-r2').length, 1, 'the round-two report ran twice')
  assert.equal(new Set(names(run).filter((n) => n.startsWith('repair-'))).size, names(run).filter((n) => n.startsWith('repair-')).length,
    'a repair name repeated')
})

// ---------------------------------------------------------------- row 4: the served spike

const STAGE_SPIKES = [
  ['spikeServed', 'tests'],
  ['spikeImplemented', 'implement'],
  ['spikeLens', 'review-adversary-l1-p1'],
  ['spikeFixed', 'fix-implementer-l1-p1'],
  ['spikeWriterFixed', 'fix-test-writer-l1-p1'],
  ['spikeRecorded', 'evidence'],
  ['spikeRepaired', 'repair-1'],
]

test('a spike is served at each stage, opened with the step key', async () => {
  for (const [name, stepName] of STAGE_SPIKES) {
    const run = await story(name)
    assert.equal(runners(run).length, 1, `${name}: not exactly one runner`)
    const runner = runners(run)[0]
    assert.match(runner.prompt, new RegExp(`spike open --run r1 --step story/S-1\\.01/${stepName}\\.1 --ref`), `${name}: the opening line lost the step key`)
    assert.match(runner.prompt, /^Method: spike\./, `${name}: the runner prompt does not begin with its method`)
    assert.equal(runner.isolation, 'worktree', `${name}: the runner is not isolated`)
    // The step runs again with the finding: some later brief carries it.
    const after = run.calls.slice(run.calls.indexOf(runner) + 1).filter((c) => /Return step = /.test(c.prompt || ''))
    assert.ok(after.some((c) => c.prompt.includes('Spike findings already obtained for this step') && c.prompt.includes('the experiment settles it')),
      `${name}: the finding did not reach the asking step's second run`)
    assert.equal(run.result.status, 'done', `${name}: the run did not deliver`)
    assert.equal(run.result.spikes, 1, `${name}: the spike is not counted`)
    assert.equal(run.result.counts.spikes, 1, `${name}: the count lost the spike`)
  }
})

test('a spike scenario backs two runs in one process', async () => {
  // WR-story-rest-9: askOnce reads the result's own attempt, so no scenario is consumed by its
  // first run and the second run asks again.
  for (let i = 0; i < 2; i++) {
    const run = await story('spikeServed')
    assert.equal(runners(run).length, 1, `run ${i + 1}: the consumed scenario did not ask again`)
    assert.equal(run.result.spikes, 1)
  }
})

test('spike limits hold per step and per run', async () => {
  const perStep = await story('spikePerStep')
  assert.equal(runners(perStep).length, 1, 'the per-step limit allowed a second runner')
  assert.equal(perStep.result.status, 'blocked')
  assert.equal(closeWord(perStep), 'plain')

  const perRun = await story('spikePerRun')
  assert.equal(runners(perRun).length, 1, 'the per-run limit allowed a second runner')
  assert.equal(perRun.result.status, 'blocked')
  assert.equal(closeWord(perRun), 'plain')

  const three = await story('spikeThreeAsks')
  assert.equal(runners(three).length, 2, 'the per-step limit of 2 allowed a third runner')
  assert.equal(three.result.status, 'blocked')
  assert.equal(closeWord(three), 'plain')

  const two = await story('spikeTwoAsks')
  assert.equal(runners(two).length, 2, 'the per-step limit of 2 did not allow two runners')
  assert.equal(two.result.status, 'done')
  assert.equal(closeWord(two), 'plain')

  const zero = await story('spikeLimit')
  assert.equal(zero.result.status, 'blocked')
  assert.equal(closeWord(zero), 'plain')
  assert.equal(runners(zero).length, 0, 'a limit of 0 started a runner')
})

test('the served finding rides into the retry after a gate retry too', async () => {
  // Row 4's last leg (plan 7, the stage row): the spike is served, the step's own second attempt
  // fails its red gate once, and the retry's brief still carries the finding.
  const run = await story('spikeThenRedRetry')
  assert.equal(runners(run).length, 1, 'the retry produced a second runner')
  const retry = first(run, 'tests-retry1')
  assert.ok(retry, 'no retry of the tests step')
  assert.match(retry.prompt, /Spike findings already obtained for this step/, 'the retry brief lost the spike findings')
  assert.ok(retry.prompt.includes('the experiment settles it'), 'the finding answer did not reach the retry')
  assert.equal(run.result.status, 'done')
})

test('a refused runner ends blocked, a silent one inconclusive and again', async () => {
  const refused = await story('spikeRefusedRunner')
  assert.equal(refused.result.status, 'blocked')
  assert.ok(!first(refused, 'close').prompt.includes('--outcome failed'), 'a refused spike closed as failed')
  assert.equal(runners(refused).length, 1)

  const silent = await story('spikeSilentRunner')
  assert.equal(silent.result.status, 'done', 'the inconclusive finding did not give the step its second run')
  assert.equal(runners(silent).length, 1)
  assert.ok(silent.calls.some((c) => (c.prompt || '').includes('"verdict":"inconclusive"')),
    'the prelude\'s inconclusive finding did not reach the step')
})

test('a child counts its spikes', async () => {
  const u = unit()
  const run = await story('clean', {
    args: { story: u.id, position: u, run_id: 'r1', project_dir: '/proj', plugin_root: '/plugin', tier: null, limits: { agents: 40, passes: 3, delivery_rounds: 3, attempts: 2, spikes_per_step: 2, spikes_per_run: 6, story_agents: 3 } },
    steps: { tests: askOnce(1) },
  })
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.spikes, 1)
  assert.equal(run.result.counts.spikes, 1)
  assert.equal(runners(run).length, 1)
})

test('the spike contract holds tier, isolation and the step key', () => {
  const openAt = (key, run = 'r1') => `Method: spike. Read /plugin/methods/spike.md first.\nQuestion: q\nFirst run: vsdd -C /proj spike open --run ${run} --step ${key} --ref integration --json`
  // The asking step: an implement step of the unit whose result returned needs_spike. Its opener
  // is bound to that step's run and key `story/<id>/<name>.<attempt>` (WR-story-rest-4).
  const ask = (name, attempt, run = 'r1') => ({
    label: `S-1.01 · ${name} #${attempt}`,
    agentType: 'vsdd-factory:implementer',
    model: 'sonnet', effort: 'xhigh',
    prompt: `Method: tdd. Read /plugin/methods/tdd.md first.\nReturn step = ${
      JSON.stringify({ run, workflow: 'story', name, subject: 'S-1.01', method: 'tdd', attempt })
    } unchanged.\nFinish by running: vsdd -C /proj gate green --story S-1.01 --run r1 --wait 540 --json`,
    result: { status: 'needs_spike', step: { run, workflow: 'story', name, subject: 'S-1.01', method: 'tdd', attempt } },
  })
  const good = {
    label: 'spike 1 r1: story/S-1.01/implement.1', agentType: 'vsdd-factory:spike-runner',
    model: 'fable', effort: 'xhigh', isolation: 'worktree', prompt: openAt('story/S-1.01/implement.1'),
  }
  assert.deepEqual(contract({ calls: [ask('implement', 1), good] }, unit()), [], 'a well-formed pair drew problems')
  const wrongTier = { ...good, model: 'sonnet', effort: 'low' }
  assert.ok(contract({ calls: [ask('implement', 1), wrongTier] }, unit()).some((p) => p.includes('is not the tier')), 'a wrong tier is no problem')
  const noIsolation = { ...good, isolation: '' }
  assert.ok(contract({ calls: [ask('implement', 1), noIsolation] }, unit()).some((p) => p.includes('worktree')), 'a call without isolation is no problem')
  const otherStep = { ...good, prompt: openAt('story/S-1.01/demo.9'), label: 'spike 1 r1: story/S-1.01/demo.9' }
  assert.ok(contract({ calls: [ask('implement', 1), otherStep] }, unit()).some((p) => p.includes('another step')), 'a key naming another step is no problem')
  const otherRun = { ...good, prompt: openAt('story/S-1.01/implement.1', 'r9') }
  assert.ok(contract({ calls: [ask('implement', 1), otherRun] }, unit()).some((p) => p.includes("not the asking step's run")), 'a run the ask does not name is no problem')
  assert.ok(contract({ calls: [ask('implement', 2), good] }, unit()).some((p) => p.includes('another step')), 'a key at another attempt than the ask is no problem')
  assert.ok(contract({ calls: [good] }, unit()).some((p) => p.includes('no step result before it asked')), 'a lone runner drew no problem')
  assert.ok(contract({ calls: [{ ...good, isolation: '' , prompt: openAt('nope/nonsense.1') }] }, unit()).length >= 2, 'problems collapsed')
})

// ---------------------------------------------------------------- row 6: a kind's own method

const KIND_ROWS = () => {
  const text = fs.readFileSync(path.join(PLUGIN, 'py', 'vsdd', 'policy', 'artifacts.toml'), 'utf8')
  const rows = []
  let row = null
  for (const line of text.split('\n')) {
    if (line.startsWith('[[')) { if (row) rows.push(row); row = line.startsWith('[[story-kind]]') ? {} : null; continue }
    if (!row) continue
    const m = /^\s*(\w+)\s*=\s*"([^"]*)"\s*(?:#.*)?$/.exec(line)
    if (m) row[m[1]] = m[2]
    const flag = /^\s*red_gate\s*=\s*(true|false)\s*$/.exec(line)
    if (flag) row.red_gate = flag[1] === 'true'
  }
  if (row) rows.push(row)
  return rows
}

test('each kind method is one its agent file lists, whose Finish names the stage gate', async () => {
  // The ten methods the kind rows name, pinned; every one is a shipped file the agent lists and
  // whose Finish names its stage's gate. A story may then name another method of its agent.
  const TEN = ['docs', 'equivalence-tests', 'failing-tests', 'fix-findings', 'port-translation', 'proofs', 'regression-test', 'repo-setup', 'service-clone', 'tdd']
  const rows = KIND_ROWS()
  assert.equal(rows.length, 7, 'the kind table changed shape')
  const methods = rows.flatMap((r) => [r.tests_method, r.implement_method]).filter(Boolean)
  assert.deepEqual(methods.sort(), TEN, 'the kind rows no longer name the ten of the base')
  for (const r of rows) {
    for (const [agent, method, gate] of [[r.tests_agent, r.tests_method, 'red'], [r.implement_agent, r.implement_method, 'green']]) {
      if (!method) continue
      const agentText = fs.readFileSync(path.join(PLUGIN, 'agents', `${agent}.md`), 'utf8')
      const listed = agentText.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
      assert.ok(listed.includes(`\`${method}\``), `${agent} does not list \`${method}\``)
      const finish = fs.readFileSync(path.join(PLUGIN, 'methods', `${method}.md`), 'utf8').split('## Finish', 2)[1] || ''
      assert.ok(finish.includes(`gate ${gate}`), `methods/${method}.md does not close with gate ${gate}`)
    }
  }
  // Row 6 as the plan's test table has it: every method on disk that a story builder's file lists
  // and whose Finish names a stage gate is read from the builders' own files, and the ten of the
  // base are pinned among them. A later unit adds builder methods; the test pins none by count.
  const roster = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
  const agentsSection = /^\[agents\]([^[]*)/m.exec(roster)?.[1] || ''
  const builders = [...agentsSection.matchAll(/^\s*([\w-]+)\s*=\s*"builder"\s*$/gm)].map((m) => m[1])
  assert.ok(builders.includes('implementer') && builders.includes('test-writer'), 'the roster names no builder tier for the implementer')
  const listed = []
  for (const agent of builders) {
    const text = fs.readFileSync(path.join(PLUGIN, 'agents', `${agent}.md`), 'utf8')
    const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
    for (const method of [...section.matchAll(/`([a-z][a-z-]+)`/g)].map((m) => m[1])) {
      const file = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(file)) continue
      const finish = fs.readFileSync(file, 'utf8').split('## Finish', 2)[1]?.split(/\n## /, 1)[0] || ''
      const gate = /\bgate (red|green|demo)\b/.exec(finish)?.[1]
      if (gate && !listed.some(([a, m]) => a === agent && m === method)) listed.push([agent, method, gate])
    }
  }
  for (const method of TEN) {
    assert.ok(listed.some(([, m]) => m === method), `the builders' own files no longer list \`${method}\` with a gate-carrying Finish`)
  }
  // Row 6 for every pair, not two: the story runs with the method in the slot its Finish's gate
  // names, the contract holds and the step's brief carries the method (WR-story-rest-10). A
  // literal method in the script would fail every other pair of that slot here. A method whose
  // Finish names the demo gate is the recorder's own (the evidence step dispatches it, no unit
  // slot carries it), so the red and green pairs are the ones a story can be dressed with.
  for (const [agent, method, gate] of listed) {
    if (gate !== 'red' && gate !== 'green') continue
    const slot = gate === 'red' ? { tests_agent: agent, tests_method: method } : { impl_agent: agent, impl_method: method }
    const rowRun = await story('ciFailed', { unit: unit(slot) })
    assert.match(first(rowRun, gate === 'red' ? 'tests' : 'implement').prompt, new RegExp(`^Method: ${method}\\.`),
      `${agent}: the ${gate}-gate slot's brief does not carry \`${method}\``)
    assert.equal(rowRun.result.status, 'done', `${agent}/${method}: the run did not deliver`)
  }
  // Row 6 with both slots overridden at once: a story whose tests_method and impl_method name
  // other methods of the same agents.
  const run = await story('ciFailed', {
    unit: unit({ tests_method: 'ui-tests', impl_method: 'ui-implementation' }),
  })
  assert.match(first(run, 'tests').prompt, /Method: ui-tests\./)
  assert.match(first(run, 'implement').prompt, /Method: ui-implementation\./)
  assert.equal(run.result.status, 'done')
})

// ---------------------------------------------------------------- row 12: direct

test('a person’s direct gives one more round and no arbiter', async () => {
  const run = await story('guidedDirect')
  assert.equal(run.result.status, 'blocked')
  assert.equal(closeWord(run), 'plain')
  assert.equal(run.result.verdicts[0].reason, 'cap')
  assert.equal(names(run).includes('arbitrate-l1'), false, 'the arbiter was asked despite the direct')
  assert.equal(named(run, 'review-adversary-l1-p1').length, 1)
  assert.equal(named(run, 'review-adversary-l1-p2').length, 1)
  assert.equal(named(run, 'review-adversary-l1-p3').length, 0, 'more than one extra round ran')
  // The same unit without the person's word asks the arbiter after pass 1, as at the base.
  const arbitrated = await story('guidedDirect', {
    unit: unit({ blocked: { kind: 'finding' }, rounds_used: 2 }),
    rulings: { 'arbitrate-l1': [{ key: 'code:d1', ruling: 'defect', reason: 'still a defect' }] },
  })
  assert.equal(names(arbitrated).indexOf('arbitrate-l1'), names(arbitrated).indexOf('review-adversary-l1-p1') + 1,
    'the arbiter did not follow pass 1')
  assert.equal(arbitrated.result.status, 'blocked')
  // A unit whose blocked kind is not a finding asks the arbiter too.
  const notFinding = await story('guidedDirect', {
    unit: unit({ guidance: 'fix the retry', blocked: { kind: 'blocked' }, rounds_used: 2 }),
    rulings: { 'arbitrate-l1': [{ key: 'code:d1', ruling: 'defect', reason: 'still a defect' }] },
  })
  assert.ok(names(notFinding).includes('arbitrate-l1'), 'a blocked unit got the direct for free')
  // A repair's loop 2 under the same unit: the member is false for every loop but the first.
  const repairLoop = await story('guidedDirect', {
    unit: unit({ guidance: 'fix the retry', blocked: { kind: 'finding' } }),
    deliveries: [{ ok: true, error: '', state: 'conflict', pr: '', merged_sha: '', detail: 'behind', reviewed_sha: 'rv1', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
    findings: {
      'review-adversary-l2-p1': [finding({ key: 'code:l2' })],
      'review-adversary-l2-p2': [finding({ key: 'code:l2' })],
    },
    rulings: { 'arbitrate-l2': [{ key: 'code:l2', ruling: 'defect', reason: 'still a defect' }] },
  })
  assert.ok(names(repairLoop).includes('arbitrate-l2'), 'loop 2 ran under the direct')
})

// ---------------------------------------------------------------- row 13: the flag items

test('flag items are named and only checked covers one', async () => {
  const run = await story('flagUnit')
  const pass1 = first(run, 'review-adversary-l1-p1').prompt
  assert.match(pass1, /Account for each of: AC-1, AC-2, flag-off:k\./, 'the unit flag item is missing from pass 1')
  const pass2 = first(run, 'review-adversary-l1-p2').prompt
  assert.match(pass2, /Account for each of: AC-1, AC-2, not-a-flag\./, 'the green entry did not renew the items')
  assert.ok(!/Account for each of: [^"]*flag-off:k/.test(pass2), 'the superseded item stayed in the account sentence')
  assert.equal(run.result.status, 'done')
  assert.deepEqual(run.result.verdicts[0].coverage_missing, [], 'the renewed item was not covered')
  // A unit with no items and green entries with no metrics reads exactly as the base reads.
  const clean = await story('clean')
  assert.match(first(clean, 'review-adversary-l1-p1').prompt, /Account for each of: AC-1, AC-2\./)
  // A flag list that is no array is no item: the account sentence reads as the base's, and with
  // no other finding the review converges on the first pass. The scalar rides the green entry
  // (whose metrics.flags carries review_items free-form), the unit's own key being typed.
  const scalar = await story('flagUnit', {
    unit: unit({}),
    steps: {
      'fix-test-writer-l1-p1': (r) => ({
        ...r, gates: r.gates.map((g) => ({ ...g, metrics: { flags: { review_items: 'x' } } })),
      }),
    },
  })
  assert.match(first(scalar, 'review-adversary-l1-p1').prompt, /Account for each of: AC-1, AC-2\./)
  assert.equal(named(scalar, 'review-adversary-l1-p2').length, 0, 'a scalar list still made an item')
})

test('a flag item the security reviewer alone marks checked covers one', async () => {
  // RW S4 with two lenses: the flag coverage reads every reviewer's record, so the security
  // reviewer's checked mark alone covers the item and the first pass ends clean.
  const run = await story('flagCheckedBySecurity')
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].passes, 1, 'the mark did not cover the item on the first pass')
  assert.deepEqual(run.result.verdicts[0].coverage_missing, [])
})

// ---------------------------------------------------------------- row 14: the walled findings

const WALLED = () => [
  finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
  finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
]

for (const [name, step, fixStep] of [['walledLoop1', 'review-adversary-l1-p1', 'fix-implementer-l1-p1'], ['walledLoop2', 'review-adversary-l2-p1', 'fix-implementer-l2-p1']]) {
  test(`a walled finding reaches no fixer and no arbiter (${name})`, async () => {
    const run = await story(name)
    // The reviewer that reports the plants holds them; its result carries both, the visible
    // finding beside them.
    const review = first(run, step)
    const keys = (review.result.data.findings || []).map((f) => f.key)
    assert.ok(keys.includes('holdout:w1') && keys.includes('code:w2'), 'the plants did not ride in the review result')
    // The fixer runs for the visible finding; its prompt and the arbiter's carry no plant.
    const fix = first(run, fixStep)
    assert.ok(fix, 'the visible finding was not fixed')
    assert.ok(fix.prompt.includes('code:v0'), 'the visible finding did not reach the fixer')
    const inside = run.calls.filter((c) => /fix-|arbitrate/.test(c.label || ''))
    assert.ok(inside.length >= 1, 'no fixer or arbiter call at all')
    for (const call of inside) {
      assert.ok(!call.prompt.includes('HS-007'), `${call.label}: a walled finding reached it`)
    }
    assert.equal(run.result.status, 'blocked')
    assert.equal(closeWord(run), 'plain')
    assert.equal(run.result.verdicts[run.result.verdicts.length - 1].reason, 'cap')
  })
}
