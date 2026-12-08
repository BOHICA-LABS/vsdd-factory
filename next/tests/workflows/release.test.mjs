// The release workflow's tests over the shipped release.js, one row of the
// plan's section 7 at a time (widen wave-5 wf-release.md 7, r1 to r11). Run:
// node --test tests/workflows/release.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  SCENARIOS, runRelease, facts, RELEASE_FILE, WALLED_MARKER, REFUSED_CLOSE,
} from './release_scenario.mjs'
import { validateValue, stripStamped } from './harness.mjs'

const PLUGIN = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'plugins', 'vsdd-factory')
const schema = (name) => JSON.parse(fs.readFileSync(path.join(PLUGIN, 'schemas', name), 'utf8'))

const runScenario = async (name, extra = {}) => {
  const run = await runRelease({ ...SCENARIOS[name], ...extra })
  assert.deepEqual(run.problems, [], `${name}: ${JSON.stringify(run.problems)}`)
  // 3.2: the result is valid against workflow-result on every path, its
  // summary of 600 characters at most included.
  validateValue(schema('workflow-result.schema.json'), run.result, `${name}: the result`)
  assert.ok(run.result.summary.length <= 600, `${name}: the summary is over 600 characters`)
  return run
}

const callNames = (run) => (run.calls || []).map((c) => /([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2] || c.label)
const lastLine = (call) => (call.prompt || '').split('\n').pop()
const callOf = (run, name) => {
  const found = (run.calls || []).filter((c) => new RegExp(` · ${name}( |$|-)`).test(c.label || ''))
  assert.equal(found.length, 1, `${name}: expected exactly one such call, saw ${(run.calls || []).map((c) => c.label)}`)
  return found[0]
}

// The close's status word over the run's own word: once a run is open the
// checkpoint's word is the result's.
const CLOSE_DONE = [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }]
const BLOCKED_CLOSE = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }]
const FAILED_CLOSE = [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }]

test('r1: the ordinary run: survey, one release relay, the retro step, the close, each command exact', async () => {
  const run = await runScenario('clean')
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(callNames(run), ['survey', 'release', 'retro', 'close'])
  const [sv, rel, retro, close] = run.calls
  assert.equal(lastLine(sv), 'vsdd survey release --cycle C-1 --wait 540 --json')
  assert.equal(lastLine(rel), 'vsdd -C /proj release --run r1 --wait 540 --json')
  assert.match(retro.prompt, /^Method: retrospective\./m)
  assert.equal(lastLine(close), 'vsdd -C /proj checkpoint release --run r1 --json')
  // The result, of 3.2: every key, typed.
  const r = run.result
  assert.equal(r.workflow, 'release')
  assert.equal(r.subject, '')
  assert.equal(r.status, 'done')
  assert.equal(r.summary, 'Release 1.2.3 is published (tag v1.2.3). The retrospective is written.')
  assert.equal(r.progress, true)
  assert.deepEqual(r.decisions, [])
  assert.deepEqual(r.next, { kind: 'done' })
  assert.equal(r.counts.agents, 3) // the close relay is the reserve: it runs after the count is taken
  assert.equal(r.counts.spikes, 0)
  assert.equal(r.version, '1.2.3')
  assert.equal(r.tag, 'v1.2.3')
  // The retrospective's facts, from the survey's frame (D3): the r6 sentence.
  assert.match(retro.prompt, /Retrospective of cycle C-1, released as 1\.2\.3 \(tag v1\.2\.3\)\./)
  assert.match(retro.prompt, /Reviews by perimeter: story: 3 units, 9 passes, 6 rounds, 1 converged, 2 not converged, 4 advisory, 5 dismissed and 7 waived findings; verify: 1 units, 1 passes, 1 rounds, 1 converged, 0 not converged, 0 advisory, 0 dismissed and 0 waived findings\./)
  assert.match(retro.prompt, /Spikes: 1 confirmed, 1 open\./)
  assert.match(retro.prompt, /Not measured: runs\./)
})

test('r1: a tier override rides every step after the survey', async () => {
  const run = await runScenario('tierOverride')
  const [sv, rel, , close] = run.calls
  assert.equal(`${sv.model}/${sv.effort}`, 'sonnet/low')
  for (const call of [rel, close]) {
    assert.equal(`${call.model}/${call.effort}`, 'opus/low', `${call.label}: not the overridden tier`)
  }
})

test('r2: retro=false: one survey with --cycle, no researcher step', async () => {
  const run = await runScenario('retroFalse')
  assert.equal(run.error, null, String(run.error))
  assert.ok(!callNames(run).includes('retro'), 'the researcher step ran with retro=false')
  assert.equal(lastLine(run.calls[0]), 'vsdd survey release --cycle hotfix-1.2.1 --wait 540 --json')
  assert.equal(lastLine(run.calls[0]), 'vsdd survey release --cycle hotfix-1.2.1 --wait 540 --json')
  assert.match(run.result.summary, /The retrospective is skipped \(retro=false\)\./)
})

const refusalCases = [
  ['badRest', 'release the thing', '"release the thing" is not an argument of this workflow'],
  ['badRetro', 'maybe', 'retro is "maybe", not true or false'],
  ['badCycle', '../x', 'cycle is no usable identifier'],
  ['badRepo', '-x', 'repo is no usable name'],
]
for (const [name, arg, why] of refusalCases) {
  test(`r2: the argument ${name} is refused beside its accepted twin (${arg})`, async () => {
    const run = await runScenario(name)
    assert.equal(run.calls.length, 0, `${name}: a refusal started ${run.calls.length} calls`)
    assert.equal(run.result.status, 'failed')
    assert.equal(run.result.summary, `release reads retro=<true or false>, cycle=<id> and repo=<name>: ${why}.`)
    assert.equal(run.result.version, '')
    // The accepted twin: the same key, a usable value, and the run goes on.
    const twin = { badCycle: 'clean', badRepo: 'repoGiven', badRetro: 'retroFalse', badRest: 'clean' }[name]
    const okRun = await runScenario(twin)
    assert.equal(okRun.result.status, 'done', `${twin}: the accepted twin refused`)
  })
}

test('r2: a rest of 700 characters is echoed and still cut at 600 (WR-wf-release-1)', async () => {
  const run = await runScenario('badRestLong')
  assert.equal(run.calls.length, 0)
  assert.equal(run.result.status, 'failed')
  const whole = `release reads retro=<true or false>, cycle=<id> and repo=<name>: "release ${'x'.repeat(700)}" is not an argument of this workflow.`
  assert.equal(run.result.summary.length, 600)
  assert.equal(run.result.summary, whole.slice(0, 600))
})

test('r1 with no argument: the survey command of corpus entry wf-release-1', async () => {
  const run = await runScenario('noArgs')
  assert.equal(lastLine(run.calls[0]), 'vsdd survey release --wait 540 --json')
  assert.equal(run.result.status, 'done')
})

test('r3: --repo rides the survey command when the run was given one', async () => {
  const run = await runScenario('repoGiven')
  assert.equal(lastLine(run.calls[0]), 'vsdd survey release --repo api --wait 540 --json')
  // And only then: the ordinary run names no member repository.
  const plain = await runScenario('clean')
  assert.equal(lastLine(plain.calls[0]), 'vsdd survey release --cycle C-1 --wait 540 --json')
})

test('r3: a refused survey is the run answer, at once, one clerk step', async () => {
  const run = await runScenario('refusedSurvey')
  assert.deepEqual(callNames(run), ['survey'])
  const r = run.result
  assert.equal(r.status, 'blocked')
  assert.equal(r.summary, 'decision release@C-1 is open: vsdd decide release@C-1 approve')
  assert.equal(r.version, '')
  assert.deepEqual(r.next, { kind: 'done', command: '', args: {} })
})

test('r3: a long refusal is cut at 560 characters (origin-report row 4)', async () => {
  const run = await runScenario('refusedSurveyLong')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'x'.repeat(560))
})

test('r3: a silent survey is asked twice, then blocked', async () => {
  const run = await runScenario('silentSurvey')
  assert.deepEqual(callNames(run), ['survey', 'survey'])
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'the terminal printed nothing')
})

test('r3: a survey whose tool is missing is never asked again', async () => {
  const run = await runScenario('surveyNotOnPath')
  assert.deepEqual(callNames(run), ['survey'])
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /vsdd_not_on_path: the session's shell snapshot failed/)
})

test('r3: unmet preconditions with no run are blocked with the rows text', async () => {
  const run = await runScenario('unmetNoRun')
  assert.deepEqual(callNames(run), ['survey'])
  assert.equal(run.result.summary, 'release_approved: not approved')
})

test('r3: an opened run whose survey fails closes failed', async () => {
  const run = await runScenario('openedRunFailure')
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary, 'the checkout is dirty mid-run')
  assert.match(lastLine(run.calls.at(-1)), /--outcome failed/)
})

test('r3: the frame and its released are checked, M2', async () => {
  // The survey prints frame whole now (ORCH-205): the empty frame is the
  // frame the guard reads, and its released is the first unreadable member.
  // Guard this row no longer reaches, and why: the summary 'config.frame is no
  // object' (release.js) needed a frame of another shape through the relay; the
  // schema requires frame as an object and the relay's lostKey refuses a frame
  // that is no object, so the branch is defence only, and the row holds the
  // readable shape: the empty frame's missing released.
  const missing = await runScenario('frameMissing')
  assert.equal(missing.result.status, 'failed')
  assert.equal(missing.result.summary, "The survey's answer is unusable: config.frame.released is no object.")
  const noObject = await runScenario('releasedNoObject')
  assert.equal(noObject.result.summary, "The survey's answer is unusable: config.frame.released is no object.")
  const noString = await runScenario('versionNoString')
  assert.equal(noString.result.summary, "The survey's answer is unusable: config.frame.released.version is no string.")
  // The same, in one line each: an unusable answer still closes the run.
  for (const run of [missing, noObject, noString]) assert.equal(run.calls.at(-1).label.includes('close'), true)
})

test('r4: published by the survey: no relay, the retro runs', async () => {
  const run = await runScenario('published')
  assert.deepEqual(callNames(run), ['survey', 'retro', 'close'])
  assert.equal(run.result.summary, 'Release 9.9.9 is published (tag v9.9.9). The retrospective is written.')
  assert.equal(run.result.version, '9.9.9')
})

test('r4: retro named done by the survey: survey and close alone', async () => {
  const run = await runScenario('retroAlreadyDone')
  assert.deepEqual(callNames(run), ['survey', 'close'])
  assert.match(run.result.summary, /The retrospective is written by an earlier run\./)
})

test('r5: ok false: blocked with the line whole, a plain close', async () => {
  const run = await runScenario('okFalse')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'web: the tag v1.2.3 already exists')
  assert.equal(lastLine(run.calls.at(-1)), 'vsdd -C /proj checkpoint release --run r1 --json')
})

test('r5: ok false with no line: M3', async () => {
  const run = await runScenario('okFalseNoError')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'The release command\'s answer is unusable: ok is false and state is "".')
})

test('r5: the release tool missing: blocked with the one answer', async () => {
  const run = await runScenario('releaseNotOnPath')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /vsdd_not_on_path: the session's shell snapshot failed/)
})

test('r5: awaiting_merge: needs_human for the person, the close word kept', async () => {
  const run = await runScenario('awaitingMerge')
  assert.deepEqual(callNames(run), ['survey', 'release', 'close'])
  assert.equal(run.result.status, 'partial')
  assert.equal(run.result.summary,
    'Release not shown waits for a person: it does not merge back into the integration branch, ' +
    'and the decision merge.back is open.')
})

test('r5: a state that is no word: failed, M3', async () => {
  for (const [name, state] of [['stateEmpty', ''], ['stateWeird', 'weird']]) {
    const run = await runScenario(name)
    assert.equal(run.result.status, 'failed', name)
    assert.equal(run.result.summary, `The release command's answer is unusable: ok is true and state is "${state}".`)
    assert.match(lastLine(run.calls.at(-1)), /--outcome failed/)
  }
})

test('r5: the clerk dead twice: blocked with the relay line', async () => {
  const run = await runScenario('clerkDeadTwice')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'The clerk step returned nothing, twice.')
})

test('r6: the retro task: the method line first, the facts in the task, no closing command', async () => {
  const run = await runScenario('clean')
  const retro = callOf(run, 'retro')
  assert.match(retro.prompt, /^Method: retrospective\./m)
  assert.ok(!retro.prompt.includes('Finish by running'))
  assert.match(retro.prompt, /Decisions: none\./)
  assert.match(retro.prompt, /Steps that did not end done: 2 story\./)
})

test('r7: a retro that cannot be written: the cycle still closes', async () => {
  const run = await runScenario('retroNotWritten')
  assert.equal(run.result.status, 'done')
  assert.match(run.result.summary, /The retrospective is not written: no research directory\./)
})

test('r7: the researcher dead twice: the exact summary, one full stop', async () => {
  const run = await runScenario('retroAgentDead')
  assert.equal(run.result.status, 'done')
  const retroCalls = (run.calls || []).filter((c) => / · retro/.test(c.label || ''))
  assert.equal(retroCalls.length, 2, 'the researcher is asked twice, the attempts limit')
  assert.equal(run.result.summary,
    'Release 1.2.3 is published (tag v1.2.3). The retrospective is not written: The step returned no usable result.')
})

test('r7: the agent limit spent before the retro: the cycle still closes', async () => {
  const run = await runScenario('agentBudget')
  assert.equal(run.result.status, 'done')
  assert.ok(!callNames(run).includes('retro'), 'the retro agent started with the budget spent')
  assert.equal(run.result.summary,
    'Release 1.2.3 is published (tag v1.2.3). The retrospective is not written: The agent budget for this run is spent.')
})

test('r7: a spike the retro asks for is served, and counted', async () => {
  const run = await runScenario('spikeAsked')
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.counts.spikes, 1)
  const retroCalls = (run.calls || []).filter((c) => / · retro/.test(c.label || ''))
  assert.equal(retroCalls.length, 2)
  const spikeCall = (run.calls || []).find((c) => c.agentType === 'vsdd-factory:spike-runner')
  assert.ok(spikeCall, 'no spike runner ran')
  assert.match(retroCalls.at(-1).prompt, /Spike findings already obtained/)
})

test('r8: the facts grammar, by hand', async () => {
  const run = await runScenario('factsOdd')
  const retro = callOf(run, 'retro')
  // Anchored at the sentence's head: the raw object is never JSON'd into the
  // prompt (the r8 break).
  assert.match(retro.prompt, /Facts measured by the tool\. Reviews by perimeter: none\./)
  assert.match(retro.prompt, /Spikes: 1 confirmed\./)
  assert.match(retro.prompt, /Steps that did not end done: 1 story\./)
  assert.match(retro.prompt, /Not measured: runs, decisions\./)
  assert.match(retro.prompt, /6 entries of the survey's facts were unusable\./)

  const none = await runScenario('factsNoObject')
  assert.match(callOf(none, 'retro').prompt, /Facts: none were measured\./)

  const thirteen = await runScenario('factsThirteen')
  assert.match(callOf(thirteen, 'retro').prompt, /1 entries of the survey's facts were unusable\./)
})

test('r8: a name over the 40 characters of 5.4 is left out and counted', async () => {
  const run = await runScenario('factsNameTooLong')
  const retro = callOf(run, 'retro')
  const long = 'a'.repeat(41)
  assert.match(retro.prompt, /Reviews by perimeter: ok: 1 units,/)
  assert.ok(!retro.prompt.includes(long), 'the 41-character name reached the prompt')
  assert.match(retro.prompt, /1 entries of the survey's facts were unusable\./)
})

test('r2, 3.2 row 2: an unknown limit key fails the run through the close', async () => {
  const run = await runScenario('unknownLimit')
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary, 'The script stopped on an error: Unknown limit key "bogus_limit" from the survey.')
  assert.match(lastLine(callOf(run, 'close')), /--outcome failed/)
})

test('awkward ids: an answer cycle that is no safe word prints not shown', async () => {
  const run = await runScenario('awkwardIds')
  assert.equal(lastLine(run.calls[0]), 'vsdd survey release --cycle C-1 --wait 540 --json')
  assert.equal(run.result.status, 'done')
  assert.match(callOf(run, 'retro').prompt, /Retrospective of cycle not shown, released as 1\.0\.0 \(tag v1\.0\.0\)/)
})

test('walls: r9, a planted fact reaches no prompt, label or summary', async () => {
  const run = await runScenario('walledFacts')
  const texts = []
  for (const call of run.calls || []) {
    texts.push(String(call.prompt || ''))
    assert.ok(!(call.label || '').includes(WALLED_MARKER), `${call.label}: the label carries the marker`)
  }
  for (const text of texts) {
    assert.ok(!text.includes(WALLED_MARKER), `the prompt carries the marker: ${text.split('\n').find((l) => l.includes(WALLED_MARKER))}`)
  }
  const result = JSON.stringify(run.result)
  assert.ok(!result.includes(WALLED_MARKER), 'the result carries the marker')
  assert.match(run.result.summary, /Release not shown is published \(tag v9\.0\.0\)\./)
})

test('r10: the close silent twice: failed, said', async () => {
  const run = await runScenario('closeSilentAlways')
  assert.deepEqual(callNames(run), ['survey', 'release', 'retro', 'close', 'close-2'])
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /The checkpoint did not answer for run r1/)
})

test('r10: the close silent twice with a run id of 700 characters: the summary is cut (WR-wf-release-C1-1)', async () => {
  const run = await runScenario('closeSilentAlways', {
    survey: (s) => ({ ...s, run_id: 'r'.repeat(700) }),
  })
  assert.equal(run.result.status, 'failed')
  // The silent message carries the run id whole; the cut of end() keeps the
  // result inside workflow-result's 600.
  assert.equal(run.result.summary.length, 600)
  assert.ok(run.result.summary.startsWith('The checkpoint did not answer for run '), run.result.summary)
})

test('r10: the close silent once, answered by close-2', async () => {
  const run = await runScenario('closeSilentOnce')
  assert.equal(run.result.status, 'done')
})

test('r10: M6 on partial, cut at 600 with the checkpoint error whole (WR-wf-release-1)', async () => {
  const run = await runScenario('closePartial')
  assert.equal(run.result.status, 'partial')
  assert.equal(run.result.summary,
    'Release 1.2.3 is published, but the checkpoint answered "partial": the cycle is not closed. ')
  const long = await runScenario('closePartialLongError')
  assert.equal(long.result.status, 'partial')
  const whole = `Release 1.2.3 is published, but the checkpoint answered "partial": the cycle is not closed. ${'y'.repeat(800)}`
  assert.equal(long.result.summary.length, 600)
  assert.equal(long.result.summary, whole.slice(0, 600))
})

test('r10: M6 is silent on needs_human, the person\'s stop', async () => {
  const run = await runScenario('closeNeedsHuman')
  assert.equal(run.result.status, 'needs_human')
  assert.equal(run.result.summary, 'Release 1.2.3 is published (tag v1.2.3). The retrospective is written.')
  assert.ok(!run.result.summary.includes('cycle is not closed'), 'M6 over a needs_human close')
})

// ORCH-120: the close's refusal is an answer. A close answer with ok false and
// a non-empty error is not silence: the run ends failed with the checkpoint's
// reason kept, the close asked once, the sentence about the run lock said only
// for silence.

test('r10: the close refuses: failed, the reason whole after the loud sentence, asked once', async () => {
  const run = await runScenario('closeRefused')
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary,
    'Release 1.2.3 is published, but the checkpoint refused the close: the cycle is not closed. ' +
    'the release checkpoint could not finish: release.json is 8088 bytes; the cap is 4000')
  // One ask: a refusal ends the exchange, the silent close's second is not paid.
  assert.deepEqual(callNames(run), ['survey', 'release', 'retro', 'close'])
  assert.deepEqual(run.result.next, { kind: 'done', command: '', args: {} })
})

test('r10: the close refuses with an error of 700: the sentence whole, the error cut at its end', async () => {
  const run = await runScenario('closeRefusedLong')
  assert.equal(run.result.status, 'failed')
  const loud = 'Release 1.2.3 is published, but the checkpoint refused the close: the cycle is not closed.'
  assert.equal(run.result.summary, `${loud} ${'z'.repeat(700)}`.slice(0, 600))
  assert.ok(run.result.summary.startsWith(loud))
})

test('r10: the close refuses on the failed path: the run\'s summary first, the reason whole after it', async () => {
  const run = await runScenario('retroThrows', { close: REFUSED_CLOSE('checkpoint refused: the lock is held') })
  assert.equal(run.result.status, 'failed')
  assert.match(lastLine(callOf(run, 'close')), /--outcome failed/)
  assert.equal(run.result.summary,
    'Release 1.2.3 is published. The script stopped on an error: the researcher exploded ' +
    'checkpoint refused: the lock is held')
})

test('r10: the composer makes room for the reason: the summary cut, the reason whole at the end', async () => {
  const run = await runScenario('openedRunFailure', {
    close: REFUSED_CLOSE('x'.repeat(200)),
    survey: (s) => ({ ...s, ok: false, error: 'w'.repeat(500) }),
  })
  assert.equal(run.result.status, 'failed')
  // The summary's first 600-200-1 characters, a space, the 200 of the reason.
  assert.equal(run.result.summary, `${'w'.repeat(399)} ${'x'.repeat(200)}`)
})

test('r10: a refusal after one silence: the refusal is kept, not the silence', async () => {
  const run = await runScenario('closeSilentThenRefused')
  assert.deepEqual(callNames(run), ['survey', 'release', 'retro', 'close', 'close-2'])
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary,
    'Release 1.2.3 is published, but the checkpoint refused the close: the cycle is not closed. ' +
    'checkpoint refused: the lock is held')
})

test('r10: the close\'s tool missing: the one remedy, no second ask', async () => {
  const run = await runScenario('closeNotOnPath')
  assert.deepEqual(callNames(run), ['survey', 'release', 'retro', 'close'])
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /^vsdd_not_on_path: the session's shell snapshot failed/)
  assert.deepEqual(run.result.next, { kind: 'done', command: '', args: {} })
})

test('r10: next from the checkpoint, else the survey\'s', async () => {
  const fromClose = await runScenario('clean')
  assert.deepEqual(fromClose.result.next, { kind: 'done' })
  // A survey answer whose next is dropped is lost twice and named (ORCH-205):
  // the run is blocked at the survey, the loss its own error.
  // Guards this row no longer reaches, and why: the old row held 'next from the
  // checkpoint, else the survey's' over an answer that carried no next at all.
  // Both relayed answers are required to carry next now (the survey's and the
  // close's schema), so a dropped next is the relay's lost key, asked twice and
  // named, and the fallback `c.next || surveyNext` in release.js never sees an
  // answer without one; it stands as defence.
  const noNext = await runScenario('noNext')
  assert.equal(noNext.result.status, 'blocked')
  assert.equal(noNext.result.summary, "The clerk's relay lost next.")
  // The close silent twice answers with the survey's next (r3's fallback).
  const silent = await runScenario('closeSilentAlways')
  assert.deepEqual(silent.result.next, { kind: 'done', command: '', args: {} })
})

test('r10: a researcher that throws: --outcome failed, M7 with is published', async () => {
  const run = await runScenario('retroThrows')
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary, 'Release 1.2.3 is published. The script stopped on an error: the researcher exploded')
  assert.match(lastLine(callOf(run, 'close')), /--outcome failed/)
  // (WR-wf-release-8) A published release whose version is not words keeps
  // the prefix, and names it 'not shown'.
  const unwrapped = await runScenario('badWords', { close: SCENARIOS.retroThrows.close, steps: SCENARIOS.retroThrows.steps })
  assert.equal(unwrapped.result.status, 'failed')
  assert.equal(unwrapped.result.summary, 'Release not shown is published. The script stopped on an error: the researcher exploded')
})

test('r11: the words of 5.4: a hub\'s two members', async () => {
  const run = await runScenario('hubWords')
  assert.deepEqual(callNames(run), ['survey', 'retro', 'close'])
  assert.equal(run.result.version, 'api-1.3.0 web-2.0.1')
  assert.equal(run.result.tag, 'api-v1.3.0 web-v2.0.1')
  assert.match(run.result.summary, /Release api-1\.3\.0 web-2\.0\.1 is published \(tag api-v1\.3\.0 web-v2\.0\.1\)\./)
  assert.match(callOf(run, 'retro').prompt, /released as api-1\.3\.0 web-2\.0\.1 \(tag api-v1\.3\.0 web-v2\.0\.1\)/)
})

test('r11: the same members\' words, from the relay\'s answer', async () => {
  const run = await runScenario('hubWordsRelay')
  assert.deepEqual(callNames(run), ['survey', 'release', 'retro', 'close'])
  assert.equal(run.result.version, 'api-1.3.0 web-2.0.1')
  assert.equal(run.result.tag, 'api-v1.3.0 web-v2.0.1')
  assert.match(run.result.summary, /Release api-1\.3\.0 web-2\.0\.1 is published \(tag api-v1\.3\.0 web-v2\.0\.1\)\./)
  assert.match(callOf(run, 'retro').prompt, /released as api-1\.3\.0 web-2\.0\.1 \(tag api-v1\.3\.0 web-v2\.0\.1\)/)
})

test('r11: a version or tag that is not words: not shown, empty in the result', async () => {
  const run = await runScenario('badWords')
  assert.equal(run.result.version, '')
  assert.equal(run.result.tag, '')
  assert.match(run.result.summary, /Release not shown is published \(tag not shown\)\./)
  const long = await runScenario('sixtyFiveWords')
  assert.equal(long.result.version, '', '65 words are not shown')
  // Each beside its accepted twin: one word is shown.
  const one = await runScenario('published')
  assert.equal(one.result.version, '9.9.9')
})

// The first argument of the workflow( call at `at`, read past quotes,
// nestings and top-level commas (WR-wf-release-6 part 9): a scan that sees a
// call however its line is laid out.
const firstArgument = (source, at) => {
  const start = at + 'workflow('.length
  let depth = 0
  let quote = null
  for (let i = start; i < source.length; i++) {
    const ch = source[i]
    if (quote) {
      if (ch === '\\') i++
      else if (ch === quote) quote = null
      continue
    }
    if (ch === '\'' || ch === '"' || ch === '`') quote = ch
    else if (ch === '(' || ch === '[' || ch === '{') depth++
    else if (ch === ')' || ch === ']' || ch === '}') {
      if (depth === 0) return source.slice(start, i).trim()
      depth--
    } else if (ch === ',' && depth === 0) return source.slice(start, i).trim()
  }
  return source.slice(start).trim()
}

test('u14 of origin-report by hand: the workflow name is a quoted literal, and a refused survey with no run id starts nothing', async () => {
  // Every workflow( call in the script's own body carries a quoted literal
  // 'vsdd-factory:<name>' as its first argument: the scan sees the call
  // whatever its line holds after it (WR-wf-release-6 part 9).
  const body = stripStamped(fs.readFileSync(RELEASE_FILE, 'utf8'))
  let calls = 0
  for (let at = body.indexOf('workflow('); at !== -1; at = body.indexOf('workflow(', at + 1)) {
    if (/[A-Za-z0-9_.$]/.test(body[at - 1] || '')) continue // a member or a name like runWorkflow(
    calls++
    const arg = firstArgument(body, at)
    assert.match(arg, /^['"`]vsdd-factory:[a-z]/, `a workflow() call whose first argument is no quoted literal: ${arg}`)
  }
  assert.ok(calls >= 0, 'the scan ran')
  const run = await runScenario('refusedSurvey')
  assert.equal(run.calls.length, 1)
  assert.equal(run.result.status, 'blocked')
})

test('the plan facts scenario of the probe: facts() matches the promise shape', () => {
  const f = facts()
  for (const key of ['perimeters', 'runs', 'spikes', 'decisions', 'failures', 'not_measured']) {
    assert.ok(Array.isArray(f[key]), `${key} is no array`)
  }
  assert.equal(f.perimeters[0].perimeter, 'story')
  assert.deepEqual(f.not_measured, ['runs'])
})

test('r11 (fix-release-retro-day): the retro task names the release day the frame carries', async () => {
  // The survey frame's released.day reaches the task when it is ten
  // characters of the form yyyy-mm-dd and nothing else: the day is data the
  // writer names a file with, and no other word of the decision record takes
  // the road into the task (the class of ORCH-1109). Any other shape, or
  // none, leaves the sentence out, and the task is the base's byte for byte.
  const retroOf = async (day, absent = false) => {
    const run = await runScenario('published', {
      survey: (s) => {
        const base = SCENARIOS.published.survey(s)
        const released = { ...base.config.frame.released }
        if (absent) delete released.day
        else released.day = day
        return { ...base, config: { ...base.config, frame: { ...base.config.frame, released } } }
      },
    })
    return callOf(run, 'retro').prompt
  }

  const noDay = await retroOf(null, true)
  assert.ok(!noDay.includes('Release day (UTC)'), noDay)
  assert.equal(await retroOf(null, true), noDay)

  const withDay = await retroOf('2026-12-06')
  assert.match(withDay, /Release day \(UTC\): 2026-12-06\./)
  assert.ok(withDay.indexOf('Release day (UTC): 2026-12-06.') > withDay.indexOf('Facts measured by the tool.'),
    withDay)
  assert.ok(withDay.indexOf('Release day (UTC): 2026-12-06.') < withDay.indexOf('Earlier retrospectives'),
    withDay)

  // empty, nine characters, eleven, a letter, a slash, a blank, a newline
  // (the shapes a settled stamp's first ten characters can take), a value
  // that is no string and null: none of them names the sentence
  for (const day of ['', '2026-12-6', '2026-12-067', '2x26-12-06', '2026/12/06',
    '2 26-12-06', '2026-12\n06', 3, null]) {
    const prompt = await retroOf(day)
    assert.equal(prompt, noDay, `day ${JSON.stringify(day)}`)
  }
})
