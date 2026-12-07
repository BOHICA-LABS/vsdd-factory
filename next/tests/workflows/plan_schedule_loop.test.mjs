// The plan workflow's schedule loop for the round fix-plan-schedule-loop
// (ORCH-577, ORCH-578, ORCH-579). Three seams, each through the SHIPPED script
// with the landed stand-ins (tests/workflows/plan_scenario.mjs, as
// plan_owner.test.mjs imports it):
//
//   ORCH-577  the outline's and the write steps' tasks carry, in place of the
//             bare words, the gate's own sentence of what meets each lack -
//             the title of the readiness relay answer's P-READY:no_chore
//             finding; where that answer holds no such finding (or only walled
//             ones, or findings of another key) the base's sentences stand.
//   ORCH-578  a schedule-fix step is told to cure each finding as its text
//             says (a finding that names no story file asks for a story to be
//             ADDED, never a story of another finding amended), reads what the
//             story-writer's own earlier fix rounds of the run answered, and
//             is judged by its closing answer's metrics.plan_findings.
//   ORCH-579  at the cap a reporting step may say done; after a done report
//             the plan is measured once more: a pass ends the loop green, a
//             fail ends the run blocked by what that measure named; a report
//             that answered blocked ends the run as before, with no measure.
//             A report that failed, and a measure that could not run, end the
//             run by their own words; the reporting step is asked at most
//             once a run (C1-1): a later cap ends the run on the new
//             measure's own sentence.
//
// The relay answer a test builds here is built from the gate's sentence as the
// fork's measure.test.mjs builds it; the Python file of this round
// (tests/unit/test_fix_plan_schedule_loop.py) holds that sentence against the
// real gate. Run: node --test tests/workflows/plan_schedule_loop.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runPlan, gate, finding, survey, WALLED_MARKER, SCENARIOS } from './plan_scenario.mjs'

const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2] || c.label)
const callOf = (run, name) => (run.calls || []).find((c) => new RegExp(` · ${name} #`).test(c.label || ''))
// The relays' labels carry no attempt number: the close is found by name alone.
const relayCallOf = (run, name) => (run.calls || []).find((c) => new RegExp(` · ${name}$`).test(c.label || ''))
const promptsOf = (run) => (run.calls || []).map((c) => c.prompt || '')

const BLOCKED_CLOSE = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }]
const DONE_CLOSE = [{ ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }]
const FAILED_CLOSE = [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }]

// The real checkpoint's answer for the cap-reported-once world's records
// (measured through `vsdd checkpoint plan --json`, co-final-product-165-C2-3):
// the report step answers done, so no blocked record stands at the later cap,
// and the close reads partial with no decision, the plan run itself the next
// move.
const REAL_PARTIAL_CLOSE = [{
  ok: false, error: 'the review verdict is failed (no_result)', status: 'partial', progress: false,
  decisions: [], sync: null, not_pushed: [], uncommitted: [],
  next: { kind: 'workflow', command: 'plan' },
}]

// ---------------------------------------------------------------------------
// The plan gate's readiness findings, as gates/gate_plan.py::_p_ready writes
// them: one finding a lack, its key carrying the lack, its title the gate's own
// sentence of what meets it. The METHOD table is the measure's stand-in; the
// Python file of this round holds it against planlib.READINESS.

const METHOD = { scaffold: 'repo-setup', harness: 'toolchain' }
const lack = (word) => finding({
  key: `P-READY:no_chore:lack: ${word}`,
  title: `the project lacks ${word}: add a chore story in E-0 with impl_method: ${METHOD[word]}`,
  severity: 'high', category: 'traceability', scope: 'spec', owner: 'story-writer',
  location: { path: `lack: ${word}` }, spec_ref: '', repro: '', expected: '',
  observed: `the project lacks ${word}: add a chore story in E-0 with impl_method: ${METHOD[word]}`,
})

// A failing plan schedule relay whose findings are the readiness lacks the
// schedule stage names (the leg's first two measures).
const failing = (n, word) => gate(n, {
  passed: false,
  failures: [lack(word).title],
  findings: [lack(word)],
  metrics: { lacks: ['scaffold', 'harness'] },
})

// --------------------------------------------------------------------------- ORCH-577

test('ready-sentence: the outline and the write step carry the gate sentence of every lack, not the bare words', async () => {
  const run = await runPlan({
    readinessLacks: ['scaffold', 'harness'],
    readinessFindings: [lack('scaffold'), lack('harness')],
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const outline = callOf(run, 'outline').prompt
  const write = callOf(run, 'write-1').prompt
  for (const prompt of [outline, write]) {
    assert.ok(prompt.includes(lack('scaffold').title), 'the scaffold sentence rides whole')
    assert.ok(prompt.includes(lack('harness').title), 'the harness sentence rides whole')
    assert.match(prompt, /one chore story a lack/)
    assert.match(prompt, /a story of its own/)
    assert.ok(!prompt.includes('Readiness chores named'), 'the bare words stood down')
  }
})

test('ready-fallback: where the relay answer holds no such finding the base sentences stand byte for byte', async () => {
  const run = await runPlan({ readinessLacks: ['scaffold', 'harness'] })
  assert.equal(run.error, null, run.error && run.error.stack)
  const outline = callOf(run, 'outline').prompt
  const write = callOf(run, 'write-1').prompt
  assert.ok(outline.includes('Readiness chores named: scaffold, harness. '))
  assert.ok(write.includes('Readiness chores named: scaffold, harness; the schedule stage names what the project lacks. '))
})

test('ready-walled: a walled readiness finding reaches no prompt of the run', async () => {
  const run = await runPlan({
    readinessLacks: ['harness'],
    readinessFindings: [
      lack('harness'),
      finding({
        key: 'P-READY:no_chore:lack: held', title: WALLED_MARKER, observed: WALLED_MARKER,
        severity: 'high', category: 'holdout', scope: 'spec', owner: 'story-writer',
        location: { path: '.factory/holdout/evaluations/x' },
      }),
    ],
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const carried = callOf(run, 'outline').prompt
  assert.ok(carried.includes(lack('harness').title), 'the unwalled sentence is carried')
  for (const prompt of promptsOf(run)) {
    assert.ok(!prompt.includes(WALLED_MARKER), 'no prompt holds the walled text')
  }
})

test('ready-other-keys: a finding of another key is not carried, and the bare words stand', async () => {
  const stranger = finding({ key: 'P-STORY:no_story', title: 'ASTRAY-P-STORY-TITLE' })
  const run = await runPlan({
    readinessLacks: ['harness'],
    readinessFindings: [stranger],
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const outline = callOf(run, 'outline').prompt
  assert.ok(outline.includes('Readiness chores named: harness. '), 'the fallback stands')
  for (const prompt of promptsOf(run)) {
    assert.ok(!prompt.includes('ASTRAY-P-STORY-TITLE'), 'no prompt carries another check\'s finding')
  }
})

// --------------------------------------------------------------------------- ORCH-578

test('fix-rounds: round 2 is told what round 1 changed and how a cure reads; the verb amend is gone', async () => {
  const third = gate(3, { passed: false, failures: ['P-GRAPH: a ring stands in depends_on'], findings: [] })
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: [failing(1, 'harness'), failing(2, 'scaffold'), third, gate(4)],
    resolutions: {
      'schedule-fix-1': [{ key: 'P-READY:no_chore:lack: harness', resolution: 'fixed', note: 'ROUND-ONE-NOTE: set impl_method toolchain on S-0.01' }],
      'schedule-fix-2': [{ key: 'P-READY:no_chore:lack: scaffold', resolution: 'fixed', note: 'ROUND-TWO-NOTE: wrote S-0.02 as a chore' }],
    },
    steps: { 'schedule-report-story-writer': { status: 'blocked', blocked: { kind: 'spec_gap', reason: 'still stands' }, summary: 'the report' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const one = callOf(run, 'schedule-fix-1').prompt
  const two = callOf(run, 'schedule-fix-2').prompt
  assert.ok(!/earlier fix rounds|Round \d+ changed/.test(one), 'the first round reads no earlier round')
  assert.ok(two.includes('P-READY:no_chore:lack: harness'), 'round 2 holds round 1\'s key')
  assert.ok(two.includes('ROUND-ONE-NOTE: set impl_method toolchain on S-0.01'), 'round 2 holds round 1\'s note')
  assert.match(two, /adding the story it asks for/)
  assert.match(two, /metrics\.plan_findings/)
  assert.ok(!two.includes('Amend the story files it names'), 'the amend verb is gone')
})

test('fix-walls: what a product-owner step answered reaches no story-writer fix prompt', async () => {
  const mixed = psenMixed()
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: [mixed, mixed, mixed],
    resolutions: {
      'schedule-scenarios-1': [{ key: 'P-SCEN:uncovered:.factory/holdout:W-04', resolution: 'fixed', note: 'PRODUCT-OWNER-NOTE-XYZ wrote the hidden scenario' }],
      'schedule-fix-1': [{ key: 'code:bad-story', resolution: 'fixed', note: 'STORY-NOTE-ABC amended the story' }],
    },
    steps: { 'schedule-report-product-owner': { status: 'blocked', blocked: { kind: 'spec_gap', reason: 'still stands' }, summary: 'the report' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const two = callOf(run, 'schedule-fix-2').prompt
  assert.ok(two.includes('STORY-NOTE-ABC'), 'the story-writer\'s own round is remembered')
  assert.ok(!two.includes('PRODUCT-OWNER-NOTE-XYZ'), 'nothing of the product-owner\'s step crosses')
})

// A failing measure that holds both owners' findings (the mixed round).
const psenMixed = () => {
  const g = failing(9, 'harness')
  g.findings = [lack('harness'), finding({
    key: 'P-SCEN:uncovered:.factory/holdout:W-04', title: 'the wave W-04 has no hidden scenario',
    severity: 'high', category: 'coverage', scope: 'spec', owner: 'product-owner',
    location: { path: '.factory/holdout' },
  })]
  g.failures = [lack('harness').title, 'P-SCEN:uncovered: the wave W-04 has no hidden scenario']
  return g
}

// --------------------------------------------------------------------------- ORCH-579

const CAP_SCHEDULES = () => [failing(1, 'harness'), failing(2, 'scaffold'), failing(3, 'harness')]

test('cap-done-pass: a report that says the tree cures the findings buys one measure; a pass goes on to the review', async () => {
  const run = await runPlan({
    close: DONE_CLOSE,
    schedules: [...CAP_SCHEDULES(), gate(4)],
    steps: { 'schedule-report-story-writer': { status: 'done', summary: 'cured: S-0.03 written' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const names = namesOf(run)
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)),
    ['schedule-1', 'schedule-2', 'schedule-3', 'schedule-4'], 'a fourth measure ran')
  assert.ok(names.includes('review-adversary-l1-p1'), 'the review is reached')
  assert.equal(run.result.status, 'done')
  assert.deepEqual(names.filter((n) => /^schedule-fix-\d+$/.test(n)), ['schedule-fix-1', 'schedule-fix-2'])
  for (const c of run.calls || []) {
    if (c.result && c.result.step) assert.notEqual(c.result.status, 'blocked', `${c.label} answered blocked`)
  }
})

test('cap-done-fail: a done report whose measure still fails ends the run blocked by that measure alone', async () => {
  const fourth = gate(4, {
    passed: false,
    failures: ['P-TEXT: FOURTH-ROUND-STILL-BAD'],
    findings: [finding({ key: 'P-TEXT:FOURTH-FINDING-KEY-NAMED' })],
  })
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: [...CAP_SCHEDULES(), fourth],
    steps: { 'schedule-report-story-writer': { status: 'done', summary: 'cured: S-0.03 written' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const names = namesOf(run)
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)),
    ['schedule-1', 'schedule-2', 'schedule-3', 'schedule-4'], 'no fifth measure')
  assert.equal(names.filter((n) => /^schedule-report-/.test(n)).length, 1, 'no further step ran')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /FOURTH-ROUND-STILL-BAD/, 'the reason names the fourth measure\'s failure')
  assert.match(run.result.summary, /P-TEXT:FOURTH-FINDING-KEY-NAMED/, 'the reason names the fourth measure\'s finding')
  assert.deepEqual(names.filter((n) => /^schedule-fix-\d+$/.test(n)),
    ['schedule-fix-1', 'schedule-fix-2'], 'the rounds are still two')
})

test('cap-blocked: a report that answers blocked ends the run as before, with no measure after it', async () => {
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: CAP_SCHEDULES(),
    steps: { 'schedule-report-story-writer': { status: 'blocked', blocked: { kind: 'spec_gap', reason: 'still stands' }, summary: 'the report' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const names = namesOf(run)
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2', 'schedule-3'], 'no fourth measure')
  assert.equal(run.result.status, 'blocked')
  assert.deepEqual(names.filter((n) => /^schedule-fix-\d+$/.test(n)), ['schedule-fix-1', 'schedule-fix-2'])
})

test('cap-report-ask: the reporting step keeps its pinned words and gains the cure clause', async () => {
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: CAP_SCHEDULES(),
    steps: { 'schedule-report-story-writer': { status: 'blocked', blocked: { kind: 'spec_gap', reason: 'still stands' }, summary: 'the report' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const report = callOf(run, 'schedule-report-story-writer').prompt
  assert.match(report, /No other work is asked/)
  assert.match(report, /if the tree as it stands cures each finding named here, answer done and name what cures it/)
  assert.match(report, /else answer blocked \(kind spec_gap\)/)
})

test('cap-report-failed: a reporting step that fails ends the run failed by its own summary, with no measure after it', async () => {
  const run = await runPlan({
    close: FAILED_CLOSE,
    schedules: CAP_SCHEDULES(),
    steps: {
      'schedule-report-story-writer': { status: 'failed', summary: 'REPORT-DIED-SUMMARY: the closing gate exploded' },
    },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const names = namesOf(run)
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)),
    ['schedule-1', 'schedule-2', 'schedule-3'], 'no fourth measure')
  assert.equal(names.filter((n) => /^schedule-report-/.test(n)).length, 1, 'no further step ran')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /REPORT-DIED-SUMMARY/, 'the summary holds the report\'s own word')
  // The script's own word is in the close's command, not in the canned
  // close's status (ORCH-579's confirmation, the second round): a break that
  // turns the failed report's stop into blocked changes this command line.
  const closeCommand = relayCallOf(run, 'close').prompt.split('\n').pop()
  assert.ok(closeCommand.includes(' --outcome failed'), 'the close is asked with the failed word')
})

test('cap-done-unrunnable: a measure that cannot run after a done report ends the run by that measure\'s own stop', async () => {
  const notOnPathFourth = gate(4, { ok: false, error: 'vsdd_not_on_path', passed: false })
  const run = await runPlan({
    close: BLOCKED_CLOSE,
    schedules: [...CAP_SCHEDULES(), notOnPathFourth],
    steps: { 'schedule-report-story-writer': { status: 'done', summary: 'cured: S-0.03 written' } },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const names = namesOf(run)
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)),
    ['schedule-1', 'schedule-2', 'schedule-3', 'schedule-4'], 'no fifth measure')
  assert.equal(names.filter((n) => /^schedule-report-/.test(n)).length, 1, 'no further step ran')
  assert.equal(run.result.status, 'blocked', 'the measure\'s own stop word')
  assert.match(run.result.summary, /vsdd_not_on_path: the session's shell snapshot failed/,
    'the measure\'s own summary, not an empty sentence of the cap')
  // The script's own word, read from the close's command (ORCH-579, second
  // round): a measure that stopped blocked asks no failed close.
  const closeCommand = relayCallOf(run, 'close').prompt.split('\n').pop()
  assert.ok(!closeCommand.includes(' --outcome failed'), 'the blocked stop is no failed word')

  // A pass that carries no sha is unusable (M4): the run ends failed by the
  // measure's own word.
  const m4 = await runPlan({
    close: FAILED_CLOSE,
    schedules: [...CAP_SCHEDULES(), gate(4, { sha: '' })],
    steps: { 'schedule-report-story-writer': { status: 'done', summary: 'cured: S-0.03 written' } },
  })
  assert.equal(m4.error, null, m4.error && m4.error.stack)
  assert.equal(m4.result.status, 'failed', 'the measure\'s own stop word')
  assert.match(m4.result.summary, /needs a sha and metrics\.waves/, 'the measure\'s own summary')
  const m4Close = relayCallOf(m4, 'close').prompt.split('\n').pop()
  assert.ok(m4Close.includes(' --outcome failed'), 'the failed stop asks the failed close')
})

test('cap-reported-once: the reporting step is asked at most once a run; a later cap ends the run by the new measure\'s sentence', async () => {
  // The schedule reaches the cap, the report says done and the fourth measure
  // passes; the review's first pass returns a blocking finding and the review
  // fixer's re-measure fails. The cap is reached a second time: the run ends
  // there, on that measure's own M3 sentence and open findings, and the
  // reporting step is not asked again with the identity it answered once. The
  // case plays the SCENARIOS world the replay test dumps (C2-3), with the
  // measured close: no blocked record stands at the later cap, so the real
  // checkpoint answers partial with no decision.
  //
  // The one home of the world's builders (C1-2): the scenario's schedules,
  // built from plan_scenario.mjs's readyFinding and readyGate, agree with this
  // file's own builders (METHOD, lack, failing) on the same world - a change
  // to either definition stands out here instead of riding silently.
  assert.deepEqual(SCENARIOS.capReportedOnce.schedules,
    [...CAP_SCHEDULES(), gate(4), failing(5, 'harness'), gate(6)])
  const run = await runPlan({
    ...SCENARIOS.capReportedOnce,
    close: REAL_PARTIAL_CLOSE,
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const names = namesOf(run)
  assert.equal(names.filter((n) => /^schedule-report-/.test(n)).length, 1, 'the reporting step is asked once')
  assert.deepEqual(names.filter((n) => /^schedule-\d+$/.test(n)),
    ['schedule-1', 'schedule-2', 'schedule-3', 'schedule-4', 'schedule-5'], 'no sixth measure')
  assert.equal(run.result.status, 'partial', 'the measured close: partial with no decision')
  assert.deepEqual(run.result.decisions, [])
  assert.deepEqual(run.result.next, { kind: 'workflow', command: 'plan' })
  assert.match(run.result.summary, /The plan gate still fails after 2 fix rounds/, 'the cap\'s own sentence')
  assert.match(run.result.summary, /the project lacks harness/, 'the fifth measure\'s failure line')
  assert.match(run.result.summary, /P-READY:no_chore:lack: harness \(owner story-writer\)/, 'the fifth measure\'s open finding')
})

// --------------------------------------------------------------------------- ORCH-614
// The readiness relay before the outline: the leg's real answer (the seven
// required keys of S_GATE and `error`, no metrics, no findings) rode whole to
// the reader, and the reader said 'Readiness chores named: none yet' over a
// project whose failure lines spoke both lacks. The reader now takes the
// gate's own sentences from `failures` before it says that.

// The leg's answer, built from the same sentences the harness holds: the
// failure lines are the P-READY titles the gate wrote.
const legAnswer = () => ({
  ok: true, gate: 'plan', subject: 'plan', passed: false, sha: '""', evidence: '""',
  failures: [lack('scaffold').title, lack('harness').title],
  error: lack('scaffold').title,
})

// Runs the shipped plan.js with the readiness relay answered from `answers`
// in order, the last one repeated: the measure of ORCH-614's play, as a test.
const playReadiness = async (answers) => {
  let asked = 0
  const run = await runPlan({
    clerk: (prompt) => {
      const tail = prompt.split('\n').pop()
      if (/vsdd survey plan/.test(tail)) return survey()
      if (/ gate plan --json$/.test(tail.trim())) return answers[Math.min(asked++, answers.length - 1)]
      if (/plan schedule/.test(tail)) {
        return { ok: false, error: '', gate: 'plan', subject: 'plan', passed: false, sha: '', evidence: '', failures: [], metrics: {}, ...gate(1) }
      }
      if (/checkpoint plan/.test(tail)) {
        return { ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }
      }
      return { ok: false, error: 'the clerk was asked for an unknown command', gate: '', subject: '', passed: false, sha: '', evidence: '', failures: [] }
    },
  })
  // r2-C1-3: the clerk's own count of the gate-plan askings rides beside the
  // run: the relay labels its second asking ` · readiness (retry)`, so a
  // label filter alone never counts it (co-final-product-183, the rider's
  // fix for relay-lost-metrics).
  return { ...run, readinessAsked: asked }
}

test('relay-lost-metrics: the leg\'s answer is asked once, and once alone: the outline and the write step name both chores', async () => {
  // r2-C1-3: the relay is asked ONCE on the leg's answer - the script's own
  // lost-key check reads the root's required list, so a whole answer held
  // behind it is never read. What cures the tasks is the reader's failures
  // fallback, here proved against the answer the relay actually gave.
  const whole = {
    ...legAnswer(),
    metrics: { lacks: ['scaffold', 'harness'] },
    findings: [lack('scaffold'), lack('harness')],
  }
  const run = await playReadiness([legAnswer(), whole])
  assert.equal(run.error, null, run.error && run.error.stack)
  assert.equal(run.readinessAsked, 1, 'the readiness relay is asked exactly once on the leg\'s answer')
  const outline = callOf(run, 'outline').prompt
  const write = callOf(run, 'write-1').prompt
  for (const prompt of [outline, write]) {
    assert.ok(prompt.includes(lack('scaffold').title), 'the scaffold lack is named with its method')
    assert.ok(prompt.includes(lack('harness').title), 'the harness lack is named with its method')
    assert.ok(!prompt.includes('Readiness chores named: none yet'), 'none yet is never said')
  }
})

test('relay-twice-leg: the leg\'s answer at every asking: the task carries the two failure sentences', async () => {
  const run = await playReadiness([legAnswer()])
  assert.equal(run.error, null, run.error && run.error.stack)
  const outline = callOf(run, 'outline').prompt
  const write = callOf(run, 'write-1').prompt
  for (const prompt of [outline, write]) {
    assert.ok(prompt.includes(lack('scaffold').title), 'the scaffold sentence rides whole')
    assert.ok(prompt.includes(lack('harness').title), 'the harness sentence rides whole')
    assert.ok(!prompt.includes('Readiness chores named: none yet'), 'none yet is never said')
  }
})

test('relay-walled-failure: a walled finding\'s failure sentence reaches no task', async () => {
  const walledTitle = 'the project lacks scaffold: add a chore story in E-0 with impl_method: WALLED-MARKER-XYZ'
  const answer = {
    ...legAnswer(),
    failures: [walledTitle, lack('harness').title],
    findings: [finding({
      key: 'P-READY:no_chore:lack: scaffold', title: walledTitle,
      severity: 'high', category: 'holdout', scope: 'spec', owner: 'story-writer',
      location: { path: '.factory/holdout/evaluations/x' },
    })],
  }
  const run = await playReadiness([answer])
  assert.equal(run.error, null, run.error && run.error.stack)
  const outline = callOf(run, 'outline').prompt
  assert.ok(outline.includes(lack('harness').title), 'the unwalled sentence rides')
  for (const prompt of promptsOf(run)) {
    assert.ok(!prompt.includes('WALLED-MARKER-XYZ'), 'no prompt holds the walled sentence')
  }
})

test('relay-hollow-metrics: an answer that presents metrics without lacks is not waved through', async () => {
  const run = await playReadiness([{ ...legAnswer(), metrics: {} }])
  assert.equal(run.error, null, run.error && run.error.stack)
  assert.equal(namesOf(run).includes('outline'), false, 'the outline never starts on a hollow answer')
  assert.match(run.result.summary, /"lacks"/, 'the run\'s word names the key the answer lost')
})

// --------------------------------------------------------------------------- ORCH-613
// The review task of every pass ends with the waves of the measure before it,
// so the reviewer reads the order the schedule stored and measures no wave
// the gate keeps.

test('review-waves: the review task ends with the waves of the measure before it', async () => {
  const run = await runPlan({})
  assert.equal(run.error, null, run.error && run.error.stack)
  const review = callOf(run, 'review-adversary-l1-p1').prompt
  assert.ok(review.includes('Not yet covered: nothing. Waves as scheduled: W-01: S-1.01; W-02: S-1.02.'),
    review.slice(-260))
})

test('review-waves-leg: the leg\'s seven one-story waves read S-0.01 alone in W-01 and S-1.01 in W-03', async () => {
  const legWaves = {
    'W-01': ['S-0.01'], 'W-02': ['S-0.02'], 'W-03': ['S-1.01'], 'W-04': ['S-2.01'],
    'W-05': ['S-3.01'], 'W-06': ['S-4.01'], 'W-07': ['S-5.01'],
  }
  const run = await runPlan({
    schedules: [gate(1, { metrics: { waves: legWaves, estimate: { stories: 7, waves: 7, agents: 9 }, lacks: [] } })],
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const review = callOf(run, 'review-adversary-l1-p1').prompt
  assert.ok(review.includes('Waves as scheduled: W-01: S-0.01; W-02: S-0.02; W-03: S-1.01;'), review.slice(-260))
})

test('review-waves-renewed: pass 2 carries the re-measure\'s layout, not pass 1\'s', async () => {
  const first = gate(2)
  const remeasured = gate(4, { metrics: { waves: { 'W-01': ['S-1.01', 'S-1.02'] }, estimate: { stories: 2, waves: 1, agents: 9 }, lacks: [] } })
  const run = await runPlan({
    schedules: [failing(1, 'harness'), first, remeasured],
    resolutions: { 'schedule-fix-1': [{ key: 'P-READY:no_chore:lack: harness', resolution: 'fixed', note: 'the chore stands' }] },
    findings: { 'review-adversary-l1-p1': [finding()] },
  })
  assert.equal(run.error, null, run.error && run.error.stack)
  const one = callOf(run, 'review-adversary-l1-p1').prompt
  const two = callOf(run, 'review-adversary-l1-p2').prompt
  assert.ok(one.includes('Not yet covered: nothing. Waves as scheduled: W-01: S-1.01; W-02: S-1.02.'),
    one.slice(-260))
  assert.ok(two.includes('Waves as scheduled: W-01: S-1.01, S-1.02.'), two.slice(-260))
  assert.ok(!two.includes('W-01: S-1.01; W-02: S-1.02.'), 'pass 2 carries no stale layout')
})
