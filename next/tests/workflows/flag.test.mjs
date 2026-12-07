// The flag scenarios' canned halves (`fs`): each of the brief's eight scenarios runs through the
// shipped workflow script, unedited, on canned answers, and the script's path is what plan
// widen/wave-6/flags-duties-b.md 3.4 states. Run: node --test tests/workflows/flag.test.mjs
//
// The measured halves (`rl`) live in tests/unit/test_flags_duties_real.py: they show the real
// tool printing the lines the canned answers stand for.

import test from 'node:test'
import assert from 'node:assert/strict'

import { FLAG_SCENARIOS, scenarioNames, runFlag } from './flag_scenario.mjs'

// Every scenario runs through here, so the script's own contract holds against every call: the
// step rows, the tiers, the shipped files, the relay's background sentences.
const run = async (name, overlay = {}) => {
  const run_ = await runFlag(name, overlay)
  assert.equal(run_.error, null, `${name}: ${run_.error && run_.error.message}`)
  assert.deepEqual(run_.problems, [], `${name}: the contract failed:\n${run_.problems.join('\n')}`)
  return run_
}

// A step's label is "<subject> · <name> #<n>"; a clerk relay's is the bare name (sometimes
// " · name"). Both are read the way the scenario modules read them.
const labelName = (label) => {
  const m = /^([^·]*) · ([a-z0-9-]+)/.exec(label || '')
  return m ? m[2] : (label || '').trim()
}
const names = (run_) => run_.calls.map((c) => labelName(c.label))
const call = (run_, name) => run_.calls.find((c) => labelName(c.label) === name)
const promptOf = (run_, name) => (call(run_, name) || {}).prompt || ''
const childrenOf = (run_) => run_.calls.filter((c) => (c.label || '').includes(' · work '))
const hasChild = (run_) => childrenOf(run_).length > 0

// An uncovered item in every review pass: no pass can mark it checked, so no pass converges clean.
const neverCovered = (item, state = 'not_checkable', note = 'the flag is off here') => {
  const passes = {}
  for (let p = 1; p <= 6; p++) {
    passes[`review-adversary-l1-p${p}`] = [
      { item: 'AC-1', state: 'checked', note: 'ok' },
      { item: 'AC-2', state: 'checked', note: 'ok' },
      { item, state, note },
    ]
  }
  return passes
}
const BLOCKED = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: 'done' } }]

// The canned keys that are relays of a dictated vsdd command (WR-flags-duties-b-4): a
// checkpoint close, the plan gate's schedule, the feature route, the maintain new-fix, the
// survey answer. The relays a scenario runs are derived from the run itself — no hand list:
// each top-level canned key but `steps` and `coverage` is deleted from the scenario, the
// reduced run is laid beside the full run's, and a key whose deletion changes a clerk call's
// answer is the answer of that clerk's relay. Every relay key a scenario holds must be named
// in its `toolJson` (the rl tie) or in `owed` (the unit whose landing settles the shape), so
// no relay is answered by a stand-in untested.
const sameAnswer = (a, b) => {
  try {
    assert.deepStrictEqual(a, b)
    return true
  } catch {
    return false
  }
}
const relayKeysOf = async (name, full) => {
  const clerkResults = (run_) => (run_.calls || [])
    .filter((c) => c.agentType === 'vsdd-factory:clerk')
  const base = clerkResults(full)
  const keys = new Set()
  for (const key of Object.keys(FLAG_SCENARIOS[name].scenario)) {
    if (key === 'steps' || key === 'coverage') continue
    let reduced
    try {
      reduced = await runFlag(name, { [key]: undefined })
    } catch {
      keys.add(key) // the reduction derails the run: the canned key answers it
      continue
    }
    const mine = clerkResults(reduced)
    const theirs = new Map(base.map((c) => [c.label, c.result]))
    for (const one of mine) {
      if (theirs.has(one.label) && !sameAnswer(theirs.get(one.label), one.result)) keys.add(key)
    }
  }
  return [...keys]
}

test('fs::names - a name the module does not hold is thrown, naming the names', async () => {
  await assert.rejects(() => runFlag('no-such-scenario'), (err) => {
    assert.match(String(err.message), /no-such-scenario/)
    for (const one of scenarioNames()) assert.match(String(err.message), new RegExp(one))
    return true
  })
  // The eight of the brief, no more, no fewer.
  assert.deepEqual(scenarioNames().sort(), ['approval', 'enable', 'enablePending', 'moved',
    'removalAuto', 'removalHuman', 'required', 'withdraw'])
  for (const [name, row] of Object.entries(FLAG_SCENARIOS)) {
    assert.ok(row.script && row.scenario, `${name}: carries script and scenario`)
    // The tie rule (plan D3, WR-flags-duties-b-4): every entry names which canned answers are
    // the tool's own JSON, and each name is a key of the scenario.
    assert.ok(Array.isArray(row.toolJson), `${name}: names its tool-JSON answers`)
    for (const key of row.toolJson) {
      assert.ok(Object.prototype.hasOwnProperty.call(row.scenario, key),
        `${name}: ${key} is a canned answer`)
    }
    // Every relay key the run's own clerk calls answer from a canned key of the scenario is
    // declared: in `toolJson` or, for a shape another unit owns, in `owed` naming that unit.
    // A relay whose key the scenario does not carry is the script's own default.
    const run_ = await runFlag(name)
    const owed = row.owed || {}
    for (const key of await relayKeysOf(name, run_)) {
      if (!Object.prototype.hasOwnProperty.call(row.scenario, key)) continue
      assert.ok(row.toolJson.includes(key) || Object.prototype.hasOwnProperty.call(owed, key),
        `${name}: the relay ${key} is named in toolJson or owed`)
    }
    for (const key of Object.keys(owed)) {
      assert.ok(typeof owed[key] === 'string' && owed[key],
        `${name}: owed.${key} names the unit that owns the shape`)
      assert.ok(Object.prototype.hasOwnProperty.call(row.scenario, key),
        `${name}: owed.${key} is a canned answer`)
    }
  }
})

test('fs::moved - the implementer stops on the frozen test, the test-writer answers, the run is done', async () => {
  const run_ = await run('moved')
  assert.deepEqual(names(run_), ['survey', 'tests', 'implement', 'test-defects', 'implement-2',
    'review-adversary-l1-p1', 'deliver-1', 'close'])
  // The defect rides in the test-writer's prompt, word for word as the implementer reported it.
  const defectPrompt = promptOf(run_, 'test-defects')
  assert.match(defectPrompt, /The implementer reports these frozen tests as wrong:/)
  assert.match(defectPrompt, /test_bill/)
  assert.match(defectPrompt, /asserts the behaviour the on state replaces/)
  // The implement stage ran once more with the test-writer's word.
  assert.match(promptOf(run_, 'implement-2'), /The test-writer answered your report of wrong tests:/)
  // The review accounted for the flag item, and the run is done.
  assert.match(promptOf(run_, 'review-adversary-l1-p1'), /flag-off:checkout_v2/)
  assert.equal(run_.result.status, 'done')
  assert.equal(run_.result.merged_sha, 'm1')
})

test('fs::moved - a moved test marked not_checkable is never covered: no delivery', async () => {
  const run_ = await run('moved', {
    coverage: neverCovered('flag-off:checkout_v2'),
    close: BLOCKED,
  })
  assert.equal(names(run_).includes('deliver-1'), false, 'no delivery while the item is uncovered')
  assert.equal(run_.result.status, 'blocked')
})

test('fs::required - the schedule gate fails, the fix carries what the gate printed, the gate passes', async () => {
  const run_ = await run('required')
  // The first schedule relay failed; the fix step's prompt carries the gate's failures; the
  // second relay passed.
  const fix = call(run_, 'schedule-fix-1')
  assert.ok(fix, 'the schedule fix step ran')
  assert.match(fix.prompt, /The plan gate failed: /)
  assert.match(fix.prompt, /must ship behind a flag \(flags\.require is high-risk\)/)
  assert.equal(run_.result.status, 'done')
  const scheduleCount = names(run_).filter((n) => n === 'schedule-1' || n === 'schedule-2').length
  assert.equal(scheduleCount, 2, 'the schedule was measured twice')
})

test('fs::required - never passing: blocked after two fix rounds, the gate text in the summary', async () => {
  const failing = { ok: true, error: '', gate: 'plan', subject: 'plan', passed: false, sha: 's1',
    evidence: 'e1', failures: ['S-1.01 must ship behind a flag'], metrics: {} }
  const run_ = await run('required', {
    schedules: [failing, failing, failing],
    close: BLOCKED,
  })
  assert.equal(run_.result.status, 'blocked')
  assert.match(run_.result.summary, /The plan gate still fails after 2 fix rounds: /)
  assert.match(run_.result.summary, /must ship behind a flag/)
})

test('fs::approval - the close answers needs_human with the spec decision in it', async () => {
  const run_ = await run('approval')
  assert.equal(run_.result.status, 'needs_human')
  const decided = run_.result.decisions || []
  assert.ok(decided.some((d) => d.kind === 'spec'), `the spec decision rides in the result: ${JSON.stringify(decided)}`)
  // The closing step relayed the checkpoint spec.
  assert.ok(names(run_).includes('close'))
})

test('fs::enable - the route answers trivial, one child runs, done', async () => {
  const run_ = await run('enable')
  assert.equal(run_.result.status, 'done')
  const children = (run_.logs || []).filter((l) => /^child-started /.test(l))
  assert.equal(children.length, 1, `one child story: ${JSON.stringify(children)}`)
  // The route relay ran before the child was drafted.
  assert.ok(names(run_).includes('route'))
})

test('fs::enablePending - the implementer stops with no defects: no review, no delivery, the checkpoint\'s partial', async () => {
  const run_ = await run('enablePending')
  assert.deepEqual(names(run_), ['survey', 'tests', 'implement', 'close'])
  const saw = names(run_)
  assert.equal(saw.includes('test-defects'), false, 'no test defects were reported')
  assert.equal(saw.some((n) => n.startsWith('review-')), false, 'no review ran')
  assert.equal(saw.includes('deliver-1'), false, 'no delivery ran')
  // The close is the relay of the dictated `checkpoint story`: the run returns its word
  // (D1), and the real checkpoint answers `partial` at this state (measured 2026-12-07).
  assert.equal(run_.result.status, 'partial')
  assert.match(run_.result.summary, /flag_pending/)
})

test('fs::removalHuman - the real new-fix answer blocks the run with M4\'s line', async () => {
  const run_ = await run('removalHuman')
  const saw = names(run_)
  assert.equal(saw.includes('new-fix'), true)
  // The relay dictated the maintain form of new-fix, and no child story ran.
  assert.match(promptOf(run_, 'new-fix'), /vsdd -C \S+ story new-fix --maintain --run /)
  assert.equal(hasChild(run_), false, 'no child story: the answer carried no unit')
  // The real tool answers ok: false with M4's line (rl::removalHuman measures it); the script
  // takes its nf.ok === false branch: the run ends needs_human with the refusal as its
  // summary, remedy words included.
  assert.equal(run_.result.status, 'needs_human')
  assert.match(String(run_.result.summary), /removing flag checkout_v2 waits for a person:/)
  assert.match(String(run_.result.summary), /vsdd decide merge\.flag-checkout_v2 approve, then \/vsdd-factory:maintain/)
  // The close relayed the checkpoint maintain, whose needs_human answer carries the
  // merge.flag-<stem> decision.
  assert.match(promptOf(run_, 'close'), /vsdd -C \S+ checkpoint maintain --run /)
})

test('fs::removalHuman - again, after the person approved: one child, done, the decision settled', async () => {
  // The second maintain run: the new-fix answers the cleanup unit (as removalAuto's does) and
  // the checkpoint's answer carries the merge.flag decision the person settled. The decision is
  // read from the module's own canned close — the tool's id and summary, which rl::removal_human
  // ties — and this leg's run is done, the word the real checkpoint answers a finished run.
  const settled = FLAG_SCENARIOS.removalHuman.scenario.close[0].decisions[0]
  const run_ = await run('removalAuto', {
    close: [{
      ok: true, error: '', status: 'done', progress: true,
      decisions: [{ id: settled.id, kind: settled.kind, summary: settled.summary }],
      next: { kind: 'done' },
    }],
  })
  assert.equal(hasChild(run_), true, 'one child story ran over the cleanup unit')
  assert.equal(run_.result.status, 'done')
  assert.match(run_.result.summary, /1 fix stories delivered/)
  const decided = run_.result.decisions || []
  assert.ok(decided.some((d) => String(d.id).startsWith('merge.flag-')),
    `the merge.flag decision rides in the result: ${JSON.stringify(decided)}`)
})

test('fs::removalAuto - the new-fix answers one unit: one child, done', async () => {
  const run_ = await run('removalAuto')
  assert.equal(hasChild(run_), true, 'one child story ran over the new-fix answer\'s unit')
  assert.equal(run_.result.status, 'done')
  assert.match(run_.result.summary, /1 fix stories delivered/)
})

test('fs::withdraw - the fix story accounts for flag-removed and is done only when checked', async () => {
  const run_ = await run('withdraw')
  assert.match(promptOf(run_, 'review-adversary-l1-p1'), /flag-removed:checkout_v2/)
  assert.equal(run_.result.status, 'done')
  assert.equal(run_.result.merged_sha, 'm1')
})

test('fs::withdraw - the item not checked: no delivery', async () => {
  const run_ = await run('withdraw', {
    coverage: neverCovered('flag-removed:checkout_v2', 'not_checkable', 'left for the next pass'),
    close: BLOCKED,
  })
  assert.equal(names(run_).includes('deliver-1'), false, 'no delivery while the item is uncovered')
  assert.equal(run_.result.status, 'blocked')
  assert.match(run_.result.summary, /Review did not converge/)
})
