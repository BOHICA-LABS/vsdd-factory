// The plan workflow's own tests: j1 to j15 of plan widen/wave-3 wf-plan.md 7, on the shipped
// plugins/vsdd-factory/workflows/plan.js through the scenario module. Each ends with
// contract(run) empty. The `walls` test holds the wall of findings at the plan's review that
// universal test 10 cannot reach (WB-wf-plan-1, WR-wf-plan-F1-2: its exemption reads this name).
// Run: node --test tests/workflows/plan.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { runWorkflowFile, readMeta, stripStamped, universalProfile, validateValue } from './harness.mjs'
import { PLAN_FILE, ROOT, survey, config, gate, outline, finding, contract, runPlan, SCENARIOS, WALLED_MARKER } from './plan_scenario.mjs'

const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
const schema = (name) => JSON.parse(fs.readFileSync(path.join(PLUGIN, 'schemas', name), 'utf8'))

const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2] || c.label)
const callsByName = (run, re) => (run.calls || []).filter((c) => re.test(/^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2] || ''))
const promptsOf = (run) => (run.calls || []).map((c) => c.prompt || '')
const agentCalls = (run, name) => (run.calls || []).filter((c) => c.agentType === `vsdd-factory:${name}`)
const clerkCalls = (run) => agentCalls(run, 'clerk')

const assertResultShape = (t, run) => {
  assert.equal(run.error, null, `${t}: ${run.error && run.error.stack || run.error}`)
  assert.deepEqual(run.problems, [], `${t}: contract problems`)
  const r = run.result
  validateValue(schema('workflow-result.schema.json'), r, `${t}: the result`) // WR-wf-plan-12
  assert.equal(r.workflow, 'plan')
  assert.equal(r.subject, '')
  assert.ok(['done', 'partial', 'needs_human', 'blocked', 'failed', ''].includes(r.status), `${t}: status ${r.status}`)
  assert.ok(typeof r.summary === 'string' && r.summary.length <= 600, `${t}: summary length`)
  assert.equal(typeof r.progress, 'boolean')
  assert.ok(Array.isArray(r.decisions))
  assert.ok(r.counts && Number.isInteger(r.counts.agents) && Number.isInteger(r.counts.spikes))
  assert.ok(Array.isArray(r.verdicts))
  for (const v of r.verdicts) {
    for (const key of ['loop', 'outcome', 'reason', 'passes', 'rounds_used', 'head', 'coverage_missing']) {
      assert.ok(key in v, `${t}: verdict carries ${key}`)
    }
  }
  assert.ok(Buffer.byteLength(JSON.stringify(r)) < 2000, `${t}: the result is under 2,000 bytes`)
}

// The script's own word on a stop is carried by the close command's --outcome, and only there:
// the close's answer is the stub's word (WR-wf-plan-1).
const closeOutcome = (run) => {
  const clerk = clerkCalls(run)
  assert.ok(clerk.length >= 2, 'no close ran')
  return clerk[clerk.length - 1].prompt.includes('--outcome failed') ? 'failed' : 'blocked'
}

// j1 ---------------------------------------------------------------------------

test('j1: row 1, every stage in order on its row of 3.4, the close answering done', async () => {
  const run = await runPlan({
    survey: (s) => ({ ...s, config: config({ guidance: 'from config', revise: { note: 'tighten the waves' } }) }),
  })
  assertResultShape('j1', run)
  assert.deepEqual(namesOf(run), ['survey', 'readiness', 'outline', 'write-1', 'schedule-1', 'review-adversary-l1-p1', 'close'])
  // `where` carries the guidance and the revise note, and the paths of the registry (p2).
  const outlinePrompt = agentCalls(run, 'story-writer')[0].prompt
  assert.match(outlinePrompt, /Plan of cycle C-1; scope: full\./)
  assert.match(outlinePrompt, /Specification directory: \/proj\/\.factory\/specs\./)
  assert.match(outlinePrompt, /Stories directory: \/proj\/\.factory\/stories \(a story is at \/proj\/\.factory\/stories\/E-<N>\/S-<N>\.<NN>\.md, its epic at \/proj\/\.factory\/stories\/E-<N>\/epic\.md\)\./)
  assert.match(outlinePrompt, /Direction from the person: from config\./)
  assert.match(outlinePrompt, /The person asked for a revision: tighten the waves\./)
  // The readiness relay's metrics.lacks reach the outline and the write prompts (WR-wf-plan-2).
  assert.match(outlinePrompt, /Readiness chores named: harness\./)
  assert.match(agentCalls(run, 'story-writer')[1].prompt, /Readiness chores named: harness;/)
  assert.doesNotMatch(outlinePrompt, /flag/i)
  // The result's verdict is the one converged entry; the run took one pass.
  assert.equal(run.result.verdicts.length, 1)
  assert.equal(run.result.verdicts[0].outcome, 'converged')
  assert.equal(run.result.verdicts[0].reason, 'clean')
  assert.equal(run.result.verdicts[0].passes, 1)
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.next.kind, 'done')
  // The done summary carries the schedule's own counts (WR-wf-plan-2).
  assert.match(run.result.summary, /The plan is scheduled and reviewed\. 2 stories in 2 waves, about 9 agents\./)
})

// j2 ---------------------------------------------------------------------------

test('j2: the text form, the object form, and raw punctuation never on a command line', async () => {
  const text = 'keep stories small; make it (fast) *now*!'
  const textRun = await runPlan({ args: `${text} repo=api` })
  assertResultShape('j2-text', textRun)
  const asked = clerkCalls(textRun)[0].prompt.split('\n').pop()
  assert.match(asked, /--guidance-uri /)
  assert.match(asked, /--repo api /)
  // The whole --guidance-uri word is one URI token, and it decodes back to the text (WR-wf-plan-11).
  const word = /--guidance-uri (\S+)/.exec(asked)[1]
  assert.match(word, /^[A-Za-z0-9%._~-]+$/, `raw punctuation on the command line: ${word}`)
  assert.equal(decodeURIComponent(word), text)
  const objectRun = await runPlan({ args: { guidance: 'keep stories small', repo: 'api' } })
  assertResultShape('j2-object', objectRun)
  const objectAsked = clerkCalls(objectRun)[0].prompt.split('\n').pop()
  const objectWord = /--guidance-uri (\S+)/.exec(objectAsked)[1]
  assert.match(objectWord, /^[A-Za-z0-9%._~-]+$/)
  assert.equal(decodeURIComponent(objectWord), 'keep stories small')
  assert.match(objectAsked, /--repo api /)
  // The scenario form of the same object args answers identically (WR-wf-plan-11).
  const scenarioRun = await runPlan(SCENARIOS.objectArgs)
  assertResultShape('j2-objectScenario', scenarioRun)
  const scenarioWord = /--guidance-uri (\S+)/.exec(clerkCalls(scenarioRun)[0].prompt.split('\n').pop())[1]
  assert.equal(decodeURIComponent(scenarioWord), 'keep stories small; make it (fast) *now*!')
  // A key=value word that is no named argument stays in the guidance (timeout=30).
  const timeoutRun = await runPlan({ args: 'timeout=30 with care' })
  assertResultShape('j2-timeout', timeoutRun)
  const timeoutAsked = clerkCalls(timeoutRun)[0].prompt.split('\n').pop()
  assert.match(timeoutAsked, /--guidance-uri timeout%3D30%20with%20care/)
})

// j3 ---------------------------------------------------------------------------

test('j3: the survey rows of 3.3, each with its clerk count', async () => {
  // Nothing printed: asked once more, then blocked on the reason (rows 2 and 1; two clerks).
  const silent = await runPlan(SCENARIOS.silentSurvey)
  assertResultShape('j3-silent', silent)
  assert.equal(silent.result.status, 'blocked')
  assert.match(silent.result.summary, /the terminal printed nothing/)
  assert.equal(clerkCalls(silent).length, 2)
  assert.equal(agentCalls(silent, 'story-writer').length, 0)

  // A usage refusal that names no workflow: asked once more, then the row above (two clerks).
  const refused = await runPlan({ survey: (s) => ({ ...s, ok: false, workflow: '', error: 'usage: survey plan', run_id: '' }) })
  assertResultShape('j3-refused', refused)
  assert.equal(refused.result.status, 'blocked')
  assert.equal(clerkCalls(refused).length, 2)

  // Refused with no run: blocked once, one clerk, the reason and next carried.
  const refusedOnce = await runPlan(SCENARIOS.refusedSurvey)
  assertResultShape('j3-refusedOnce', refusedOnce)
  assert.equal(refusedOnce.result.status, 'blocked')
  assert.equal(refusedOnce.result.summary, 'the specification is not approved')
  assert.equal(refusedOnce.result.next.kind, 'workflow')
  assert.equal(clerkCalls(refusedOnce).length, 1)

  // Unmet preconditions and no run: blocked on the unmet rows, no close, no lock.
  const unmet = await runPlan(SCENARIOS.unmetNoRun)
  assertResultShape('j3-unmet', unmet)
  assert.equal(unmet.result.status, 'blocked')
  assert.match(unmet.result.summary, /spec_approved: not approved/)
  assert.equal(unmet.result.progress, false)
  assert.equal(JSON.stringify(unmet.result.decisions), '[]')
  assert.equal(clerkCalls(unmet).length, 1)

  // The tool on no path: named as such, with its remedy, and not asked again (one clerk).
  const notOnPath = await runPlan(SCENARIOS.surveyNotOnPath)
  assertResultShape('j3-notOnPath', notOnPath)
  assert.equal(notOnPath.result.status, 'blocked')
  assert.match(notOnPath.result.summary, /vsdd_not_on_path/)
  assert.equal(clerkCalls(notOnPath).length, 1)

  // ok false with a run id: the close runs with --outcome failed (two clerks).
  const opened = await runPlan(SCENARIOS.openedRunFailure)
  assertResultShape('j3-opened', opened)
  assert.equal(opened.result.status, 'failed')
  assert.equal(opened.result.summary, 'the checkout is dirty mid-run')
  assert.equal(clerkCalls(opened).length, 2)
  assert.match(clerkCalls(opened)[1].prompt, /--outcome failed/)

  // config.tier_override of the wrong shape: the survey schema itself refuses it, loudly, and
  // the script keeps its own defensive branch besides (the shape cannot pass the platform).
  const badTier = await runPlan(SCENARIOS.badTier)
  assert.match(String(badTier.error), /matches 0 of the 2 oneOf branches/)

  // An unknown limit key: failed, loudly, through the close.
  const unknownLimit = await runPlan(SCENARIOS.unknownLimit)
  assertResultShape('j3-unknownLimit', unknownLimit)
  assert.equal(unknownLimit.result.status, 'failed')
  assert.match(unknownLimit.result.summary, /Unknown limit key "bogus_limit"/)
  assert.match(clerkCalls(unknownLimit)[1].prompt, /--outcome failed/)

  // Row 7 of the ordinary-use table: no cycle open, the lock held - the survey's refusal stands.
  const noCycle = await runPlan({ survey: (s) => ({ ...s, ok: false, error: 'no cycle is open', run_id: '' }) })
  assertResultShape('j3-noCycle', noCycle)
  assert.equal(noCycle.result.status, 'blocked')
  assert.equal(noCycle.result.summary, 'no cycle is open')
})

// j4 ---------------------------------------------------------------------------

test('j4: the start table, by hand', async () => {
  const at = (done) => runPlan({ survey: (s) => ({ ...s, done }), ...(Array.isArray(done) && done.includes('review') ? {} : {}) })

  const fresh = await at([])
  assertResultShape('j4-fresh', fresh)
  assert.deepEqual(namesOf(fresh), ['survey', 'readiness', 'outline', 'write-1', 'schedule-1', 'review-adversary-l1-p1', 'close'])

  // `outline` done: the earlier-work line is on the outline and the write step (D3), and the
  // stages run again.
  const outlined = await runPlan({ survey: (s) => ({ ...s, done: ['outline'] }) })
  assertResultShape('j4-outlined', outlined)
  assert.match(agentCalls(outlined, 'story-writer')[0].prompt, /Earlier work on this step may be on disk/)
  assert.match(agentCalls(outlined, 'story-writer')[1].prompt, /Earlier work on this step may be on disk/)

  // `schedule` done: outline and write are skipped (a passing plan gate proves the stories).
  const scheduled = await runPlan({ survey: (s) => ({ ...s, done: ['schedule'] }) })
  assertResultShape('j4-scheduled', scheduled)
  assert.deepEqual(namesOf(scheduled), ['survey', 'schedule-1', 'review-adversary-l1-p1', 'close'])
  assert.ok(!namesOf(scheduled).includes('readiness'))

  // Both: outline and write skipped, the schedule stage still runs.
  const both = await runPlan({ survey: (s) => ({ ...s, done: ['outline', 'schedule'] }) })
  assertResultShape('j4-both', both)
  assert.deepEqual(namesOf(both), ['survey', 'schedule-1', 'review-adversary-l1-p1', 'close'])
  assert.ok(!namesOf(both).includes('readiness'))

  // `review` done: two clerk steps, nothing else (j4's row: two clerk steps). The run ran no
  // stage itself: the summary says whose work it was, and carries no counts (WR-wf-plan-6).
  const reviewed = await runPlan({ survey: (s) => ({ ...s, done: ['review'] }) })
  assertResultShape('j4-reviewed', reviewed)
  assert.deepEqual(namesOf(reviewed), ['survey', 'close'])
  assert.match(reviewed.result.summary, /The plan was scheduled and reviewed by an earlier run\./)
  assert.doesNotMatch(reviewed.result.summary, /0 stories in 0 waves/)
  // And the M2 wording for that case names the earlier run, not this run.
  const reviewedPartial = await runPlan({ survey: (s) => ({ ...s, done: ['review'] }), close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] })
  assertResultShape('j4-reviewedPartial', reviewedPartial)
  assert.match(reviewedPartial.result.summary, /The stages of the plan were finished by an earlier run, but the checkpoint answered "partial": the plan is not closed\./)

  // A name the table does not know runs the stages; a non-array is failed through the close.
  const bogus = await runPlan({ survey: (s) => ({ ...s, done: ['bogus'] }) })
  assertResultShape('j4-bogus', bogus)
  assert.ok(namesOf(bogus).includes('outline'))

  // A non-array `done` cannot pass the survey schema: the platform refuses the input loudly
  // before the script sees it, and the script keeps its own defensive branch besides.
  const noArray = await runPlan(SCENARIOS.doneNoArray)
  assert.match(String(noArray.error), /expected an array/)
})

// j5 ---------------------------------------------------------------------------

test('j5: the outline rows of 5.1, each refused loudly with no write step', async () => {
  for (const [name, scenario, why] of [
    ['noEpics', SCENARIOS.outlineNoEpics, 'no epics were named'],
    ['repeatedEpic', SCENARIOS.outlineRepeatedEpic, 'the epic id E-1 is given twice'],
    ['epicNoStory', SCENARIOS.outlineEpicNoStory, 'the epic E-1 names no story'],
    ['epicNoId', SCENARIOS.outlineEpicNoId, 'an epic carries no id'],
    ['repeatedStory', SCENARIOS.outlineRepeatedStory, 'the story id S-1.01 is given twice'],
    ['storyNoId', SCENARIOS.outlineStoryNoId, 'a story of the epic E-1 carries no id'],
  ]) {
    const run = await runPlan(scenario)
    assertResultShape(`j5-${name}`, run)
    assert.equal(run.result.status, 'blocked')
    assert.equal(run.result.summary, `The outline is unusable: ${why}.`)
    assert.equal(agentCalls(run, 'story-writer').length, 1, `${name}: no write step after a bad outline`)
  }
  // An awkward id and title ride in the write prompt as JSON, in no command and no step name.
  const awkward = await runPlan(SCENARIOS.outlineAwkwardIds)
  assertResultShape('j5-awkward', awkward)
  const writePrompt = agentCalls(awkward, 'story-writer')[1].prompt
  assert.match(writePrompt, /as the outline returned it: \{"id":"E- caf&#233;|as the outline returned it: \{"id":"E- caf/)
  assert.match(writePrompt, /The \\"first\\" epic|first\\\" epic/)
  assert.equal(/^([^·]*) · ([a-z0-9-]+)/.exec(agentCalls(awkward, 'story-writer')[1].label || '')?.[2], 'write-1')
  assert.doesNotMatch(writePrompt, /--story E-/) // no id in the closing command's <id> slot
  // And the accepting side: a good outline is written (j1 shows the whole row accepted).
  const good = await runPlan({})
  assert.equal(good.result.status, 'done')
})

// j6 ---------------------------------------------------------------------------

test('j6: the write stage fans out, each step started before the first returns', async () => {
  const run = await runPlan(SCENARIOS.threeEpics)
  assertResultShape('j6', run)
  const writeNames = namesOf(run).filter((n) => /^write-\d+$/.test(n))
  assert.deepEqual(writeNames, ['write-1', 'write-2', 'write-3'])
  const starts = run.events.filter((e) => e.startsWith('start:')).map((e) => e.slice(6))
  const ends = run.events.filter((e) => e.startsWith('end:')).map((e) => e.slice(4))
  assert.equal(starts.length, 3)
  assert.equal(ends.length, 3)
  const lastStart = Math.max(...starts.map((_n, i) => run.events.indexOf(`start:${starts[i]}`)))
  const firstEnd = Math.min(...ends.map((n) => run.events.indexOf(`end:${n}`)))
  assert.ok(lastStart < firstEnd, `a write step returned before another started: ${run.events.join(', ')}`)
  assert.match(promptsOf(run).find((p) => /write-1/.test(p)), /once for each story you wrote/)

  // The stops: one blocked step blocks the run, a dead one fails it, each after all returned.
  const blocked = await runPlan(SCENARIOS.writeBlocked)
  assertResultShape('j6-blocked', blocked)
  assert.equal(blocked.result.status, 'blocked')
  assert.match(blocked.result.summary, /write-1/)

  const dead = await runPlan(SCENARIOS.writeDead)
  assertResultShape('j6-dead', dead)
  assert.equal(dead.result.status, 'failed')

  // The break: a sequential write stage is a defect this test refuses.
  assert.notDeepEqual(run.events.slice(0, 2), ['end:write-1', 'start:write-2'])
})

// j7 ---------------------------------------------------------------------------

test('j7: at most 2 fix rounds, by hand', async () => {
  // Zero failures: one relay, no fix.
  const clean = await runPlan({})
  assert.deepEqual(namesOf(clean).filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1'])

  // One failure: two relays, one fix, then the review.
  const once = await runPlan(SCENARIOS.gateFailsOnce)
  assertResultShape('j7-once', once)
  assert.deepEqual(namesOf(once).filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2'])
  assert.ok(namesOf(once).includes('schedule-fix-1'))
  assert.equal(once.result.status, 'done')

  // Two failures: three relays, two fixes, then the review.
  const twice = await runPlan({ ...SCENARIOS.gateFailsThreeTimes, close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }], schedules: [gate(1, { passed: false, failures: ['f1'] }), gate(2, { passed: false, failures: ['f2'] }), gate(3)] })
  assertResultShape('j7-twice', twice)
  assert.deepEqual(namesOf(twice).filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2', 'schedule-3'])
  assert.deepEqual(namesOf(twice).filter((n) => /^schedule-fix-\d+$/.test(n)), ['schedule-fix-1', 'schedule-fix-2'])
  assert.equal(twice.result.status, 'done')

  // Three failures: three relays, two fixes, blocked with M3, no review.
  const thrice = await runPlan(SCENARIOS.gateFailsThreeTimes)
  assertResultShape('j7-thrice', thrice)
  assert.deepEqual(namesOf(thrice).filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2', 'schedule-3'])
  assert.deepEqual(namesOf(thrice).filter((n) => /^schedule-fix-\d+$/.test(n)), ['schedule-fix-1', 'schedule-fix-2'])
  assert.equal(thrice.result.status, 'blocked')
  assert.match(thrice.result.summary, /The plan gate still fails after 2 fix rounds: f3/)
  assert.equal(agentCalls(thrice, 'adversary').length, 0)

  // ok false is "could not measure": blocked at once, no fix, no review.
  const okFalse = await runPlan(SCENARIOS.scheduleOkFalse)
  assertResultShape('j7-okFalse', okFalse)
  assert.equal(okFalse.result.status, 'blocked')
  assert.equal(okFalse.result.summary, 'the run record is unreadable')
  assert.equal(namesOf(okFalse).filter((n) => /^schedule-fix/.test(n)).length, 0)
  assert.equal(agentCalls(okFalse, 'adversary').length, 0)

  // A pass the script cannot use: failed with M4, never reviewed.
  for (const [name, scenario] of [['noSha', SCENARIOS.scheduleNoSha], ['noWaves', SCENARIOS.scheduleNoWaves], ['unsafeId', SCENARIOS.scheduleUnsafeId]]) {
    const run = await runPlan(scenario)
    assertResultShape(`j7-${name}`, run)
    assert.equal(run.result.status, 'failed')
    assert.match(run.result.summary, /unusable: it needs a sha and metrics\.waves/)
    assert.equal(agentCalls(run, 'adversary').length, 0, name)
  }

  // The schedule relay not on the path: blocked with the prelude's M1 sentence, no fix
  // (WR-wf-plan-2). The summary is the whole NOT_ON_PATH_SUMMARY, not the bare error: the
  // colon and the remedy distinguish the M1 sentence from the raw 'vsdd_not_on_path' word,
  // so dropping notOnPath() in measure() fails this row.
  const notOnPath = await runPlan(SCENARIOS.scheduleNotOnPath)
  assertResultShape('j7-notOnPath', notOnPath)
  assert.equal(notOnPath.result.status, 'blocked')
  assert.match(notOnPath.result.summary, /vsdd_not_on_path:/)
  assert.match(notOnPath.result.summary, /Start a new session and run the command again/)
  assert.equal(agentCalls(notOnPath, 'adversary').length, 0)

  // The fix step reads every failure whole and the gate's findings, cut to 20 (WR-wf-plan-7).
  // The relay's answer is schema-bound to at most 20 failures (S_GATE's maxItems), so the
  // whole-list deep equal is the strongest whole-form test: any cut below 20 fails it.
  const many = await runPlan(SCENARIOS.manyGateFindings)
  assertResultShape('j7-many', many)
  assert.equal(many.result.status, 'done')
  const fixPrompt = agentCalls(many, 'story-writer').find((c) => / · schedule-fix-1 #/.test(c.label)).prompt
  const failures = JSON.parse(/The plan gate failed: (\[.*?\])\./.exec(fixPrompt)[1])
  const gateFindings = JSON.parse(/The gate's findings: (\[.*?\])\./.exec(fixPrompt)[1])
  assert.deepEqual(failures, Array.from({ length: 20 }, (_x, i) => `P-FORM: failure ${i + 1}`))
  assert.equal(gateFindings.length, 20) // 22 given, cut to 20
  assert.equal(gateFindings[0].key, 'code:k1')
})

// j8 ---------------------------------------------------------------------------

test('j8: the review fix re-measures; pass 2 reviews the new sha and items', async () => {
  const run = await runPlan(SCENARIOS.reviewFixed)
  assertResultShape('j8', run)
  assert.ok(namesOf(run).includes('fix-story-writer-l1-p1'))
  assert.deepEqual(namesOf(run).filter((n) => /^schedule-\d+$/.test(n)), ['schedule-1', 'schedule-2'])
  const pass2 = agentCalls(run, 'adversary').find((c) => /-p2 #/.test(c.label))
  assert.ok(pass2, 'the review ran a second pass')
  assert.match(pass2.prompt, /Commit reviewed: sch2\./)
  assert.match(pass2.prompt, /Account for each of: S-1\.01, S-1\.02\./)
  // The claims ride as structured data: key, resolution, commit, and no title, quote or note
  // (WR-wf-plan-2).
  const claims = JSON.parse(/Claims to verify from the last pass: (\[.*?\])\./.exec(pass2.prompt)[1])
  assert.equal(claims.length, 1)
  for (const c of claims) {
    assert.equal(typeof c.key, 'string')
    assert.ok(['fixed', 'disputed'].includes(c.resolution), `claim resolution ${c.resolution}`)
    assert.equal(typeof c.commit, 'string')
    for (const field of ['title', 'quote', 'note', 'observed', 'expected']) {
      assert.ok(!(field in c), `a claim carries ${field}`)
    }
  }
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].head, 'sch2')

  // Twelve advisory findings are offered ten at most (WR-wf-plan-2).
  const advisory = await runPlan(SCENARIOS.manyAdvisory)
  assertResultShape('j8-advisory', advisory)
  assert.equal(advisory.result.status, 'done')
  const fixPrompt = agentCalls(advisory, 'story-writer').find((c) => / · fix-story-writer-l1-p1 #/.test(c.label)).prompt
  const cheap = JSON.parse(/Fix these too where it is cheap: (\[.*?\])\./.exec(fixPrompt)[1])
  assert.equal(cheap.length, 10) // 12 given, cut to 10
})

// j9 ---------------------------------------------------------------------------

test('j9: cap 2 with an arbiter, by hand', async () => {
  // A finding open on every pass: pass 1, pass 2, arbitration, pass 3, blocked at the cap.
  const cap = await runPlan(SCENARIOS.theCap)
  assertResultShape('j9-cap', cap)
  assert.deepEqual(namesOf(cap).filter((n) => /^review-adversary/.test(n)), ['review-adversary-l1-p1', 'review-adversary-l1-p2', 'review-adversary-l1-p3'])
  assert.ok(namesOf(cap).includes('arbitrate-l1'))
  assert.equal(cap.result.verdicts[0].reason, 'cap')
  assert.equal(cap.result.verdicts[0].passes, 3)
  assert.equal(cap.result.status, 'blocked')

  // One disputed finding ruled not_defect: converged, the dismissal recorded; the arbiter's
  // prompt carries the fixer's dispute note (WR-wf-plan-2).
  const disputed = await runPlan(SCENARIOS.disputed)
  assertResultShape('j9-disputed', disputed)
  assert.equal(disputed.result.status, 'done')
  assert.equal(disputed.result.verdicts[0].outcome, 'converged')
  const arbitrate = agentCalls(disputed, 'architect')[0]
  assert.ok(arbitrate, 'the arbiter ran')
  assert.match(arbitrate.prompt, /the history says otherwise/)

  // A finding the survey waived never blocks: converged on the first pass (WR-wf-plan-2).
  const waived = await runPlan(SCENARIOS.waivedFinding)
  assertResultShape('j9-waived', waived)
  assert.equal(waived.result.status, 'done')
  assert.equal(waived.result.verdicts[0].outcome, 'converged')
  assert.equal(waived.result.verdicts[0].passes, 1)

  // The survey's rounds_used rides in the verdict; a spent cap runs no pass at all.
  const usedOne = await runPlan(SCENARIOS.roundsUsedOne)
  assertResultShape('j9-usedOne', usedOne)
  assert.equal(usedOne.result.verdicts[0].rounds_used, 2)

  const spent = await runPlan(SCENARIOS.roundsSpent)
  assertResultShape('j9-spent', spent)
  assert.equal(spent.result.verdicts[0].passes, 0)
  assert.equal(spent.result.verdicts[0].reason, 'cap')
  assert.equal(agentCalls(spent, 'adversary').length, 0)
  assert.equal(agentCalls(spent, 'architect').length, 0)
})

// j10 --------------------------------------------------------------------------

test('j10: the reviewer rows of 5.1', async () => {
  // A blocked reviewer: blocked, no --outcome failed, the fixer never called.
  const blockedReviewer = await runPlan(SCENARIOS.blockedReviewer)
  assertResultShape('j10-blockedReviewer', blockedReviewer)
  assert.equal(blockedReviewer.result.status, 'blocked')
  assert.match(blockedReviewer.result.summary, /did not converge \(reviewer_blocked\)/)
  assert.doesNotMatch(clerkCalls(blockedReviewer).pop().prompt, /--outcome failed/)
  assert.equal(namesOf(blockedReviewer).filter((n) => /^fix-story-writer/.test(n)).length, 0)

  // A dead reviewer or a foreign reviewed_sha: failed, closed with --outcome failed.
  const dead = await runPlan(SCENARIOS.deadReviewer)
  assertResultShape('j10-dead', dead)
  assert.equal(dead.result.status, 'failed')
  const foreign = await runPlan(SCENARIOS.foreignSha)
  assertResultShape('j10-foreign', foreign)
  assert.equal(foreign.result.status, 'failed')
  assert.match(clerkCalls(foreign).pop().prompt, /--outcome failed/)

  // A skipped item is itself uncovered: the loop runs another pass and converges.
  const skipped = await runPlan(SCENARIOS.coverageGap)
  assertResultShape('j10-skipped', skipped)
  assert.ok(namesOf(skipped).includes('review-adversary-l1-p2'))
  assert.equal(skipped.result.status, 'done')

  // An ungrounded finding is advisory: the first pass converges.
  const ungrounded = await runPlan(SCENARIOS.ungroundedFinding)
  assertResultShape('j10-ungrounded', ungrounded)
  assert.equal(ungrounded.result.status, 'done')
  assert.equal(ungrounded.result.verdicts[0].passes, 1)

  // A walled finding reaches neither the story-writer nor the architect (RW P3).
  const walled = await runPlan(SCENARIOS.walledFinding)
  assertResultShape('j10-walled', walled)
  for (const p of promptsOf(walled)) {
    if (/Method: (story|arbitrate)\./.test(p)) assert.doesNotMatch(p, /holdout:h1/)
  }
  assert.equal(walled.result.status, 'blocked')
  assert.equal(walled.result.verdicts[0].reason, 'cap')

  // A fixer that stops on a spec gap: blocked, and never closed as failed.
  const fixerBlocked = await runPlan(SCENARIOS.fixerBlocked)
  assertResultShape('j10-fixerBlocked', fixerBlocked)
  assert.equal(fixerBlocked.result.status, 'blocked')
  assert.doesNotMatch(clerkCalls(fixerBlocked).pop().prompt, /--outcome failed/)

  // A re-measure that still fails with the rounds spent: blocked with M3.
  const reMeasured = await runPlan(SCENARIOS.reMeasureFails)
  assertResultShape('j10-reMeasure', reMeasured)
  assert.equal(reMeasured.result.status, 'blocked')
  assert.match(reMeasured.result.summary, /The plan gate still fails after 2 fix rounds/)
})

// j11 --------------------------------------------------------------------------

test('j11: the close rows', async () => {
  const partial = await runPlan(SCENARIOS.closePartial)
  assertResultShape('j11-partial', partial)
  assert.equal(partial.result.status, 'partial')
  assert.match(partial.result.summary, /Every stage of the plan finished in this run, but the checkpoint answered "partial": the plan is not closed\./)

  const needsHuman = await runPlan(SCENARIOS.closeNeedsHuman)
  assertResultShape('j11-needsHuman', needsHuman)
  assert.equal(needsHuman.result.status, 'needs_human')
  assert.match(needsHuman.result.summary, /The plan is scheduled and reviewed\./)

  const silent = await runPlan(SCENARIOS.closeSilentAlways)
  assertResultShape('j11-silent', silent)
  assert.equal(silent.result.status, 'failed')
  assert.match(silent.result.summary, /the run lock may still be held/)
  // Silent once, answered by close-2: its answer is the run's (WR-wf-plan-2).
  const once = await runPlan(SCENARIOS.closeSilentOnce)
  assertResultShape('j11-once', once)
  assert.equal(once.result.status, 'done')
  assert.deepEqual(namesOf(once).filter((n) => /^close/.test(n)), ['close', 'close-2'])

  // The close silent twice leaves next as the survey's, on the failed result (WR-wf-plan-12).
  assert.equal(silent.result.next.kind, 'workflow')

  // A stop that reaches the close before the survey's limits are applied still carries the
  // survey's next: the { kind: '' } fallback never hides a next the survey answered
  // (WR-wf-plan-C1-1).
  const openedSilent = await runPlan({ ...SCENARIOS.openedRunFailure, close: SCENARIOS.closeSilentAlways.close })
  assertResultShape('j11-openedSilent', openedSilent)
  assert.equal(openedSilent.result.status, 'failed')
  assert.deepEqual(openedSilent.result.next, { kind: 'workflow', command: 'vsdd-factory:wave', args: {} })

  const notOnPath = await runPlan(SCENARIOS.closeNotOnPath)
  assertResultShape('j11-notOnPath', notOnPath)
  assert.equal(notOnPath.result.status, 'failed')
  assert.match(notOnPath.result.summary, /vsdd_not_on_path/)

  // A throw anywhere after the run id: the close runs with --outcome failed (nothing returned
  // before it).
  const threw = await runPlan(SCENARIOS.throwingStep)
  assertResultShape('j11-threw', threw)
  assert.equal(threw.result.status, 'failed')
  assert.match(threw.result.summary, /The script stopped on an error: the outline exploded/)
  assert.match(clerkCalls(threw).pop().prompt, /--outcome failed/)
})

// j12 --------------------------------------------------------------------------

test('j12: a served spike starts the step again with the finding', async () => {
  const run = await runPlan(SCENARIOS.spikeServed)
  assertResultShape('j12', run)
  assert.equal(agentCalls(run, 'spike-runner').length, 1)
  const outlines = agentCalls(run, 'story-writer').filter((c) => / · outline #/.test(c.label))
  assert.equal(outlines.length, 2)
  assert.equal(JSON.parse(/Return step = ({.*?}) unchanged\./.exec(outlines[1].prompt)[1]).attempt, 2)
  assert.match(outlines[1].prompt, /Spike findings already obtained for this step/)
  assert.match(outlines[1].prompt, /the layering is by hand/)
  assert.equal(run.result.status, 'done')

  // The survey's spikes_per_step 0 is blocked, spike_limit, before any runner runs.
  const limited = await runPlan(SCENARIOS.spikeLimit)
  assertResultShape('j12-limit', limited)
  assert.equal(limited.result.status, 'blocked')
  assert.equal(agentCalls(limited, 'spike-runner').length, 0)
  assert.match(limited.result.summary, /which layering\?|need an experiment/)
})

// j13 --------------------------------------------------------------------------

test('j13: the agent budget in the write stage, and the cut that keeps the result small', async () => {
  const budget = await runPlan(SCENARIOS.smallBudget)
  assertResultShape('j13-budget', budget)
  assert.equal(budget.result.status, 'blocked')
  assert.match(budget.result.summary, /write-1/)

  const tiny = await runPlan(SCENARIOS.tinyVerdict)
  assertResultShape('j13-tiny', tiny)
  assert.equal(tiny.result.verdicts[0].coverage_missing.length, 20)
  assert.ok(Buffer.byteLength(JSON.stringify(tiny.result)) < 2000, 'the result is under 2,000 bytes')
})

// j14 --------------------------------------------------------------------------

test('j14: the tier override on every step after the survey', async () => {
  const run = await runPlan(SCENARIOS.tierOverride)
  assertResultShape('j14', run)
  for (const call of run.calls) {
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    if (name === 'survey') {
      assert.equal(call.model, 'sonnet', call.label)
    } else {
      assert.equal(call.model, 'opus', call.label)
      assert.equal(call.effort, 'low', call.label)
    }
  }
})

// j15 --------------------------------------------------------------------------

test('j15: no prompt names a flag, unknown survey keys are noise, the notes reach the summary', async () => {
  const run = await runPlan(SCENARIOS.noted)
  assertResultShape('j15', run)
  for (const p of promptsOf(run)) assert.doesNotMatch(p, /flag/i)
  assert.match(run.result.summary, /Survey notes: mind the freeze\./)
  assert.equal(run.result.status, 'done')
})

// j16: the script's own word on every stop of 3.3 and 5.1 (WR-wf-plan-1). The word is held by
// the last checkpoint command's --outcome, and only there: the close's answer is the stub's.
// Every flip of one of these words (failed to blocked or the reverse) flips exactly this flag,
// so a wrong word fails its row.

test('j16: the close carries --outcome failed exactly for the failed stops', async () => {
  const rows = [
    // 3.3: a stop after the run id is known closes through the checkpoint.
    ['openedRun', SCENARIOS.openedRunFailure, 'failed'],
    ['unknownLimit', SCENARIOS.unknownLimit, 'failed'],
    // 5.1: the outline's stop word.
    ['outlineBlocked', SCENARIOS.outlineBlocked, 'blocked'],
    ['outlineFailed', SCENARIOS.outlineFailed, 'failed'],
    ['outlineUnusable', SCENARIOS.outlineNoEpics, 'blocked'],
    // 5.1: the write stage's word, both directions.
    ['writeBlocked', SCENARIOS.writeBlocked, 'blocked'],
    ['writeDead', SCENARIOS.writeDead, 'failed'],
    // 5.1: the schedule's word: ok false is blocked (M1), an unusable pass failed (M4).
    ['scheduleOkFalse', SCENARIOS.scheduleOkFalse, 'blocked'],
    ['scheduleNotOnPath', SCENARIOS.scheduleNotOnPath, 'blocked'],
    ['scheduleNoSha', SCENARIOS.scheduleNoSha, 'failed'],
    ['scheduleNoWaves', SCENARIOS.scheduleNoWaves, 'failed'],
    ['scheduleUnsafeId', SCENARIOS.scheduleUnsafeId, 'failed'],
    // 5.1: the schedule-fix stop word, and the gate still failing after the rounds (M3).
    ['scheduleFixStopBlocked', SCENARIOS.scheduleFixStopBlocked, 'blocked'],
    ['scheduleFixStopFailed', SCENARIOS.scheduleFixStopFailed, 'failed'],
    ['gateStillFails', SCENARIOS.gateFailsThreeTimes, 'blocked'],
    // 5.1: the reviewer's rows, and the fixer's.
    ['blockedReviewer', SCENARIOS.blockedReviewer, 'blocked'],
    ['deadReviewer', SCENARIOS.deadReviewer, 'failed'],
    ['foreignSha', SCENARIOS.foreignSha, 'failed'],
    ['fixerBlocked', SCENARIOS.fixerBlocked, 'blocked'],
    // A throw anywhere: failed, through the close.
    ['throwingStep', SCENARIOS.throwingStep, 'failed'],
  ]
  for (const [name, scenario, want] of rows) {
    const run = await runPlan(scenario)
    assertResultShape(`j16-${name}`, run)
    assert.equal(closeOutcome(run), want, `${name}: the close's --outcome is the stop's word (status ${run.result.status})`)
  }
})

// WR-wf-plan-F1-2 ---------------------------------------------------------------

test('WR-wf-plan-F1-2: under the universal tests’ schema-minimal clerk the schedule never passes, so the review is unreached (documents the u10 plan leg; the fix is prelude’s)', async () => {
  const { runWorkflowFile: runFile, minimal } = await import('./harness.mjs')
  const run = await runFile(PLAN_FILE, {
    args: {},
    maxAgents: 80,
    agents: {
      'vsdd-factory:clerk': (prompt, opts) => {
        const v = minimal(opts.schema)
        if (v && typeof v === 'object') {
          if ('ok' in v) v.ok = true
          if ('run_id' in v) {
            v.run_id = v.run_id || 'r1'
            v.project_dir = v.project_dir || '/proj'
            v.plugin_root = v.plugin_root || '/plugin'
            v.config = config()
          }
          if (v.step !== undefined) {
            const echo = /Return step = ({.*?}) unchanged\./.exec(prompt)
            v.step = JSON.parse(echo[1])
            v.status = 'done'
            v.summary = ''
            v.head = v.head || 'h1'
            v.data = v.data || {}
          }
        }
        return v
      },
      '*': (prompt, opts) => {
        const v = minimal(opts.schema)
        if (v && v.step !== undefined) {
          const echo = /Return step = ({.*?}) unchanged\./.exec(prompt)
          v.step = JSON.parse(echo ? echo[1] : '{}')
          v.status = 'done'
          v.summary = ''
          v.head = v.head || 'h1'
          v.data = v.data || {}
          if (/^Method: decompose\./m.test(prompt)) v.data = { epics: outline().epics }
          if (Array.isArray(v.gates) && v.gates.length === 0) v.gates = []
        }
        return v
      },
    },
  })
  assert.equal(run.error, null)
  // The mechanism u10 trips on: the schema-minimal schedule relay never passes,
  // the two fix rounds run, and the run ends blocked before any review pass -
  // so u10's planter agent is never called and its claims assert cannot hold.
  assert.ok(!namesOf(run).some((n) => /^review-adversary/.test(n)), 'the review ran')
  assert.equal(run.result.status, '') // the close's minimal answer: the script took its word
  assert.match(run.result.summary, /The plan gate still fails after 2 fix rounds/)
})

// walls -------------------------------------------------------------------------

// The wall at the plan's review, held here because the plan's run under the universal stubs
// never reaches its review (WB-wf-plan-1, WR-wf-plan-F1-2; universal test 10's exemption reads
// this test's name). The finding's marker text is planted in the review's findings, and the run
// goes through the review's second pass. plan.js passes converge no holder, so the marker may
// stand in the prompt and label of no agent call at all - no review prompt, no relay to the
// clerk, no fix task; and every claim a later pass's prompt carries holds only the members the
// prelude gives a claim: key, resolution, commit, and the location of a finding it may name.
test('walls::review: the walled marker stands in no agent call, and the held claims carry the prelude’s members only', async () => {
  const run = await runPlan(SCENARIOS.walledReview)
  assertResultShape('walls', run)

  // The run reached the review and its second pass, and the fixer ran: the assertions below
  // would be vacuous without these.
  const names = namesOf(run)
  for (const step of ['review-adversary-l1-p1', 'review-adversary-l1-p2', 'fix-story-writer-l1-p1']) {
    assert.ok(names.includes(step), `walls: the run never reached ${step}`)
  }
  assert.ok(clerkCalls(run).length >= 2, 'walls: no relay to the clerk ran')

  // The planted findings truly entered the pipeline: the review's answer carries the three keys.
  const p1 = agentCalls(run, 'adversary').find((c) => / · review-adversary-l1-p1 #/.test(c.label))
  assert.ok(p1, 'walls: the first review call is missing')
  assert.deepEqual((p1.result.data.findings || []).map((f) => f.key), ['code:p1', 'holdout:hs7', 'code:pathwall'])

  // The marker stands in the prompt and label of no agent call. Roles a holder would spare the
  // plan names none (its converge passes no holder), so every call is held: the reviewer's own
  // prompts, the clerk relays, and the fix task.
  for (const call of run.calls) {
    assert.ok(!call.prompt.includes(WALLED_MARKER), `walls: ${call.agentType} (${call.label}) received walled scenario text`)
    assert.ok(!call.label.includes(WALLED_MARKER), `walls: ${call.agentType} label ${call.label} carries walled text`)
  }

  // The fix task ran on the open, unwalled finding: its prompt is live data, and it names the
  // benign key while carrying none of the marker.
  const fix = agentCalls(run, 'story-writer').find((c) => / · fix-story-writer-l1-p1 #/.test(c.label))
  assert.ok(fix, 'walls: no fix task ran')
  assert.match(fix.prompt, /code:p1/)

  // Every claim a later pass's prompt carries holds only the members the prelude gives a claim.
  const p2 = agentCalls(run, 'adversary').find((c) => / · review-adversary-l1-p2 #/.test(c.label))
  assert.ok(p2, 'walls: the review ran no second pass')
  assert.match(p2.prompt, /"resolution"/)
  for (const field of ['"title"', '"note"', '"quote"', '"observed"']) {
    assert.ok(!p2.prompt.includes(field), `walls: the pass-2 prompt carries ${field}`)
  }
  const claims = JSON.parse(/Claims to verify from the last pass: (\[.*?\])\./.exec(p2.prompt)[1])
  assert.equal(claims.length, 3)
  for (const c of claims) {
    for (const field of ['title', 'note', 'quote', 'observed', 'expected']) {
      assert.ok(!(field in c), `walls: a claim carries ${field}`)
    }
  }
  // The walled keys ride held, with the prelude's held-claim shape alone; the seen finding
  // carries its location, as converge gives it.
  for (const key of ['holdout:hs7', 'code:pathwall']) {
    assert.deepEqual(claims.find((c) => c.key === key), { key, resolution: 'held', commit: '' })
  }
  const seen = claims.find((c) => c.key === 'code:p1')
  assert.equal(seen.resolution, 'fixed')
  assert.equal(seen.path, '.factory/stories/E-1/S-1.01.md')

  // The held finding never blocked the plan: converged on the second pass.
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].outcome, 'converged')
  assert.equal(run.result.verdicts[0].passes, 2)
})

// U ----------------------------------------------------------------------------

test('U: no prelude name is redeclared, and the scenario module carries the UNIVERSAL export', async () => {
  const source = fs.readFileSync(PLAN_FILE, 'utf8')
  const prelude = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  const decls = [...prelude.matchAll(/^(?:const|(?:async )?function)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1])
  const body = stripStamped(source)
  for (const name of decls) {
    assert.doesNotMatch(body, new RegExp(`^\\s*(?:const|let|function)\\s+${name}\\b`, 'm'), `redeclares ${name}`)
  }
  const meta = readMeta(source)
  assert.equal(meta.name, 'plan')
  const profile = await universalProfile(PLAN_FILE)
  assert.ok(profile && typeof profile.survey === 'function', 'universalProfile reads the UNIVERSAL export')
  // The break: a second `const safe` in the body would trip universal test 1.
  assert.ok(!/^const safe = /m.test(body))
})

test('U2: the shipped file runs the universal profile end to end with the smallest answers', async () => {
  const { runWorkflowFile: runFile } = await import('./harness.mjs')
  const { minimal } = await import('./harness.mjs')
  const run = await runFile(PLAN_FILE, {
    args: {},
    maxAgents: 80,
    agents: {
      '*': (prompt, opts) => {
        const base = minimal(opts.schema)
        if (base && typeof base === 'object') {
          if ('ok' in base) base.ok = true
          if ('run_id' in base) {
            base.run_id = base.run_id || 'r1'
            base.project_dir = base.project_dir || '/proj'
            base.plugin_root = base.plugin_root || '/plugin'
            base.preconditions = []
            base.done = []
            base.units = []
            base.config = config()
            base.limits = {}
          }
          if (base.step !== undefined) {
            const echo = /Return step = ({.*?}) unchanged\./.exec(prompt)
            if (echo) base.step = JSON.parse(echo[1])
            base.status = 'done'
            base.summary = ''
            base.head = base.head || 'h1'
            base.data = base.data || {}
          }
          if (base.gate) base.passed = false // an unusable pass ends the run loudly, not with an error
        }
        return base
      },
    },
  })
  assert.equal(run.error, null, String(run.error && run.error.stack || run.error))
  assert.ok(run.agentsUsed >= 1 && run.agentsUsed <= 80)
})

// ORCH-2298: the done summary says what was advisory — the count and the highest severity, and
// nothing of any finding — while the status, the decisions and the steps stay as before.
// The review's two findings carry no anchor: the hook's half asked once, and what reaches the
// close is the pair as advisory.
test('j-orc: the done summary says the advisory findings\' count and highest severity', async () => {
  const inject = (base) => ({ ...base, data: { ...(base.data || {}), findings: [
    finding({ key: 'code:adv-1', spec_ref: '', repro: '' }),
    finding({ key: 'code:adv-2', spec_ref: '', repro: '' }),
  ] } })
  const run = await runPlan({ steps: { 'review-adversary-l1-p1': inject } })
  assertResultShape('j-orc', run)
  assert.equal(run.result.status, 'done')
  assert.deepEqual(run.result.decisions, [])
  assert.equal(run.result.verdicts[0].outcome, 'converged')
  assert.equal(run.result.verdicts[0].reason, 'clean')
  assert.equal(run.result.summary,
    'The plan is scheduled and reviewed: nothing blocking; 2 advisory, the highest high. 2 stories in 2 waves, about 9 agents.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// ORCH-2298's bound: a close with no advisory finding prints the base's sentence byte for byte.
test('j-orc-clean: the clean done summary is the base\'s sentence byte for byte', async () => {
  const run = await runPlan({})
  assertResultShape('j-orc-clean', run)
  assert.equal(run.result.summary,
    'The plan is scheduled and reviewed. 2 stories in 2 waves, about 9 agents.')
})

// A finding the person waived is neither counted nor named in the close's words: the survey waived
// code:v1 and the review returned it, and the packet of the same close already keeps the rule.
test('j-orc-waived: the waived finding is neither counted nor named in the done summary', async () => {
  const run = await runPlan({ ...SCENARIOS.waivedFinding })
  assertResultShape('j-orc-waived', run)
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].outcome, 'converged')
  assert.equal(run.result.summary,
    'The plan is scheduled and reviewed. 2 stories in 2 waves, about 9 agents.')
})

// ORCH-309: a delta scope whose survey's frame names the cycle's stored change analysis. Every
// planner task carries the path sentence, and the outline says it re-traces the stories the
// analysis names and decomposes what the analysis adds; a delta run whose survey answers no
// value and a full-scope run (whose frame is the empty object) hold neither sentence.
test('j-delta-analysis: the frame\'s path rides in every planner task on a delta scope', async () => {
  const ANALYSIS = '/proj/.factory/cycles/C-1/units/feature.json'
  const delta = await runPlan({ ...SCENARIOS.deltaAnalysis })
  assertResultShape('j-delta-analysis', delta)
  const planners = agentCalls(delta, 'story-writer').map((c) => c.prompt)
  assert.ok(planners.length >= 2, 'the delta run starts no write step')
  for (const prompt of planners) {
    assert.ok(prompt.includes(`The change analysis is at ${ANALYSIS}.`),
      `the planner task carries no analysis path: ${prompt.slice(0, 200)}`)
  }
  const outlineTask = planners.find((p) => p.includes('Decompose the approved specification'))
  assert.ok(outlineTask, 'no outline task ran')
  assert.match(outlineTask, /On a delta scope it re-traces the stories the change analysis names and decomposes what the analysis adds\./)

  const bareDelta = agentCalls(await runPlan({ survey: (s) => ({ ...s, scope: 'delta' }) }), 'story-writer')
    .map((c) => c.prompt)
  assert.ok(bareDelta.length >= 2, 'the bare delta run starts no write step')
  for (const prompt of bareDelta) {
    assert.ok(!prompt.includes('The change analysis is at'), 'a bare delta task names an analysis')
    assert.doesNotMatch(prompt, /re-traces the stories/)
  }
  const full = agentCalls(await runPlan({ survey: (s) => ({ ...s, scope: 'full' }) }), 'story-writer')
    .map((c) => c.prompt)
  assert.ok(full.length >= 2, 'the full-scope run starts no write step')
  for (const prompt of full) {
    assert.ok(!prompt.includes('The change analysis is at'), 'a full-scope task names the analysis')
    assert.doesNotMatch(prompt, /re-traces the stories/)
  }
})
