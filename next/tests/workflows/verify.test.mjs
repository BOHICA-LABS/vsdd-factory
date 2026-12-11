// The verify workflow's node tests (plan widen/wave-4/wf-verify.md 7, rows v1 to v16). Run:
//   node --test tests/workflows/verify.test.mjs
// Every stub answer is shaped by tests/workflows/verify_scenario.mjs; the tie, build and seam
// checks that need pytest or the tool run there (tests/lint/test_verify_workflow.py,
// tests/unit/test_wf_verify_seam.py).
//
// Every v test ends with the run's contract held (the step table) and the result valid against
// the shipped workflow-result schema. A stop test reads the script's own word: the scenario's
// close answers by the --outcome the script sent, never a canned word.

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { runVerify, SCENARIOS, finding, score, unit, UNIVERSAL, VERIFY_FILE } from './verify_scenario.mjs'
import { validateValue, HOLDERS } from './harness.mjs'

// The result schema, read from the shipped prelude the script was stamped from: the result of
// every path is judged against the very workflow-result schema the plugin ships.
const PRELUDE = fs.readFileSync(new URL('../../workflow-lib/prelude.js', import.meta.url), 'utf8')
const resultSchemaLiteral = /const S_WORKFLOW_RESULT = (\{[\s\S]*?\n\});/.exec(PRELUDE)
assert.ok(resultSchemaLiteral, 'the prelude carries no S_WORKFLOW_RESULT to judge results by')
const WORKFLOW_RESULT = new Function(`return ${resultSchemaLiteral[1]}`)()
const SOURCE = fs.readFileSync(VERIFY_FILE, 'utf8')

const NAMES = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
const IDX = (run, name) => NAMES(run).indexOf(name)
const EXISTS = (run, name) => NAMES(run).includes(name)
const CLERK_LINES = (run) => (run.calls || [])
  .filter((c) => c.agentType === 'vsdd-factory:clerk')
  .map((c) => c.prompt.split('\n').pop())
const PROMPT_OF = (run, name) => (run.calls || []).find((c) => (c.label || '').includes(` · ${name} `))?.prompt || ''

const held = (t, run) => {
  assert.deepEqual(run.problems, [], `contract(run): ${run.problems.join(' | ')}`)
  assert.doesNotThrow(() => validateValue(WORKFLOW_RESULT, run.result, `result of ${t}`),
    `${t}: the result is not valid against the shipped workflow-result schema`)
  assert.equal(run.result.workflow, 'verify')
  assert.equal(run.result.subject, '')
  assert.ok(run.result.summary.length <= 600, `${t}: the summary is over 600`)
  assert.ok(Number.isInteger(run.result.spent), `${t}: no spent count`)
  assert.ok(run.result.agents <= run.result.spent, `${t}: agents over spent`)
  assert.ok(Array.isArray(run.result.verdicts), `${t}: verdicts is no array`)
}

test('v1: the calls of a full round, measured beside the reviews, the product steps after', async () => {
  const run = await runVerify({
    frame: { route: 'standard', first_release: true, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', test_output: 'junit', evidence: 'ev', diff_patch: '/p/d.patch',
        metrics: { required: ['baseline', 'mutation'], needs: { security: true, ui: false }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', test_output: 'junit', evidence: 'ev',
        metrics: { required: ['baseline', 'mutation'], needs: { security: true, ui: false }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  })
  held('v1', run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(NAMES(run)[0], 'survey')
  assert.equal(IDX(run, 'baseline-r1'), 1, 'the baseline is the run\'s first call after the survey')
  for (const call of run.calls || []) {
    const identity = /Return step = ({.*?}) unchanged\./.exec(call.prompt || '')
    if (identity && JSON.parse(identity[1]).workflow === 'verify') {
      assert.equal(JSON.parse(identity[1]).subject, '', `${call.label}: the step's subject is not empty`)
    }
  }
  assert.equal(EXISTS(run, 'measured-r1'), true, 'the measured check ran')
  assert.equal(EXISTS(run, 'review-adversary-l1-p1'), true)
  assert.equal(EXISTS(run, 'review-security-reviewer-l1-p1'), true)
  assert.equal(EXISTS(run, 'review-ui-reviewer-l1-p1'), false, 'no UI review without needs.ui')
  // The security review's task carries the review rules and the account-for sentence
  // (3.3: 'the same, and ...'), beside its own scanner and evidence inputs.
  const sec = PROMPT_OF(run, 'review-security-reviewer-l1-p1')
  assert.match(sec, /Review rules: none\. Account for each of: nothing\./)
  assert.match(sec, /Scanner and test output: junit; evidence: ev\./)
  // D5: the reviews that run the product start after the measured answer returned. The UI review
  // and the evaluators sit in a second parallel(); the adversary's task names the whole system.
  const adv = PROMPT_OF(run, 'review-adversary-l1-p1')
  assert.match(adv, /Scope: the whole system\. Architecture: \/proj\/\.factory\/specs\/architecture\./)
  assert.doesNotMatch(adv, /Diff patch:/)
  assert.match(adv, /Commit reviewed: h1\./)
  assert.match(adv, /Account for each of: nothing\./)
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  assert.match(run.result.summary, /Verify of c-1 converged at h1 after 1 round\(s\)\./)
  assert.equal(run.result.verdicts.length, 1)
  assert.deepEqual(JSON.parse(JSON.stringify(run.result.verdicts[0])), {
    loop: 1, outcome: 'converged', reason: 'clean', passes: 1, rounds_used: 1, head: 'h1', coverage_missing: [],
    blocking: [],
  })
})

test('v1c: a full sha is shown whole and comes back as the reviewed commit', async () => {
  // WR-wf-verify-1: the task and the delta range name the commit the gate measured, whole —
  // the reviewer copies what the task shows, and the tool compares reviewed_sha exactly.
  const SHA = '0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c'
  const BASE = '0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3b'
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: SHA, diff_patch: '/p/d.patch',
      metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: BASE, holdout: { seed: '', contracts: {} } },
    }],
  })
  held('v1c', run)
  const adv = PROMPT_OF(run, 'review-adversary-l1-p1')
  assert.ok(adv.includes(`Commit reviewed: ${SHA}.`), 'the task does not name the full commit')
  assert.ok(adv.includes(`(range ${BASE}...${SHA})`), `the range does not name the full commit: ${adv}`)
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  assert.match(run.result.summary, /Verify of c-1 converged at 0f1e2d3c4b5a after 1 round\(s\)\./)
})

test('v1b: the UI review and the evaluator start after measured returned (the second parallel)', async () => {
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d.patch',
      metrics: { required: ['baseline'], needs: { security: false, ui: true }, holdout_batches: [{ scenarios: ['login'] }], base: 'h0', holdout: { seed: 's', contracts: { login: ['BC-1'] } } },
    }],
  })
  held('v1b', run)
  assert.equal(EXISTS(run, 'measured-r1'), false, 'nothing but the baseline is required')
  const measuredAt = IDX(run, 'baseline-r1')
  assert.ok(IDX(run, 'review-ui-reviewer-l1-p1') > measuredAt)
  assert.ok(IDX(run, 'review-holdout-b1-l1-p1') > measuredAt)
  const holdoutPrompt = PROMPT_OF(run, 'review-holdout-b1-l1-p1')
  assert.match(holdoutPrompt, /Evaluate the hidden scenarios \["login"\] against the running product\./)
  assert.match(holdoutPrompt, /Scenario directory: \/proj\/\.factory\/holdout\. Subject: c-1\./)
  assert.match(holdoutPrompt, /env start --subject c-1 --head h1 --json/, 'the product start line names the subject and the measured commit')
  const uiPrompt = PROMPT_OF(run, 'review-ui-reviewer-l1-p1')
  assert.match(uiPrompt, /Lens: ui\. Subject: c-1\. UX files: \/proj\/\.factory\/specs\/ux\./)
  assert.match(uiPrompt, /Account for each of: nothing\./, 'the UI review is not told what to account for')
  assert.match(uiPrompt, /env start --subject c-1 --head h1 --json/, 'the UI review starts the product at the measured commit')
  // The evaluation answered over the floors: no holdout finding, the run converged.
  assert.equal(run.result.status, 'needs_human', run.result.summary)
})

test('v2: the argument grammar, each refusal beside its accepted twin', async () => {
  const ok = await runVerify({ args: { cycle: 'c-1' } })
  held('v2 ok', ok)
  assert.equal(ok.result.status, 'needs_human', ok.result.summary)
  assert.match(CLERK_LINES(ok).find((l) => l.includes('survey verify')), /--cycle c-1/)
  for (const [args, re] of [
    [{ cycle: '../x' }, /cycle="\.\.\/x"/],
    [{ cycle: 'c-2', bogus: 'x' }, /"bogus" is not an argument of this workflow/],
    ['cycle=c-1 only=perf only=ui', /only= is named twice/],
    ['cycle=c-1 repo=a repo=b', /repo= is named twice/],
  ]) {
    const run = await runVerify({ args })
    assert.equal(run.result.status, 'failed', `${JSON.stringify(args)}: ${run.result.summary}`)
    assert.match(run.result.summary, /verify reads only=<checks>, cycle=<id> and repo=<name>/)
    assert.match(run.result.summary, re)
    assert.equal((run.calls || []).length, 0, `${JSON.stringify(args)}: a refused argument starts no step`)
    held(`v2 ${JSON.stringify(args)}`, run)
  }
  // The accepted twins of the object and repeat cases.
  const twinObject = await runVerify({ args: { cycle: 'c-2' } })
  held('v2 twin object', twinObject)
  assert.equal(twinObject.result.status, 'needs_human', twinObject.result.summary)
  assert.match(CLERK_LINES(twinObject).find((l) => l.includes('survey verify')), /--cycle c-2/)
  const twinRepeat = await runVerify({ args: 'cycle=c-1 only=perf' })
  held('v2 twin repeat', twinRepeat)
  assert.equal(twinRepeat.result.status, 'needs_human', twinRepeat.result.summary)
  assert.match(twinRepeat.result.summary, /Measured only: perf: passed\. No review ran\./)
  for (const args of [{ only: 'a,,b' }, { only: 'a,a' }, { only: '1,2,3,4,5,6,7,8,9' }, { only: '../x' }, { cycle: '../x' }]) {
    const run = await runVerify({ args: { ...args } })
    assert.equal(run.result.status, 'failed', `${JSON.stringify(args)}: ${run.result.summary}`)
    assert.match(run.result.summary, /verify reads only=<checks>, cycle=<id> and repo=<name>/)
    assert.equal((run.calls || []).length, 0, `${JSON.stringify(args)}: a refused argument starts no step`)
  }
  // An unread word is refused (the plan's row 8); the object form names the same arguments.
  const word = await runVerify({ args: 'cycle=c-1 surprise' })
  held('v2 unread word', word)
  assert.equal(word.result.status, 'failed')
  assert.match(word.result.summary, /surprise/)
  const object = await runVerify({ args: { cycle: 'c-2', only: 'baseline' } })
  held('v2 object only', object)
  assert.equal(object.result.status, 'needs_human', object.result.summary)
  assert.match(object.result.summary, /Measured only: baseline: passed\. No review ran\./)
  assert.match(CLERK_LINES(object).find((l) => l.includes('gate release')), /--only baseline/)
})

test('v3: the survey paths, each as SS answers it, with --repo only when given', async () => {
  // The survey printed nothing twice: blocked, its word, two calls.
  const silent = await runVerify(SCENARIOS.surveySilent)
  held('v3 silent', silent)
  assert.equal(silent.result.status, 'blocked', silent.result.summary)
  assert.match(silent.result.summary, /the terminal printed nothing/)
  assert.equal(CLERK_LINES(silent).filter((l) => l.includes('survey verify')).length, 2)
  // ok false with no run id: blocked, the survey's error, one call.
  const refused = await runVerify(SCENARIOS.surveyRefused)
  held('v3 refused', refused)
  assert.equal(refused.result.status, 'blocked')
  assert.equal(refused.result.summary, 'unmet: cycle_open')
  // A lost tool: the one answer, no second call.
  const lost = await runVerify(SCENARIOS.surveyNotOnPath)
  held('v3 lost', lost)
  assert.equal(lost.result.status, 'blocked')
  assert.match(lost.result.summary, /vsdd_not_on_path/)
  assert.equal(CLERK_LINES(lost).filter((l) => l.includes('survey verify')).length, 1)
  // ok false with a run id: the close is asked with --outcome failed.
  const opened = await runVerify(SCENARIOS.surveyOpenedRun)
  held('v3 opened', opened)
  assert.equal(opened.result.status, 'failed', opened.result.summary)
  assert.match(CLERK_LINES(opened).find((l) => l.includes('checkpoint verify')), /--outcome failed/)
  // The refusal of --repo is relayed: the survey's word is the run's, one clerk step.
  const hub = await runVerify(SCENARIOS.surveyHubRefusal)
  held('v3 hub', hub)
  assert.equal(hub.result.status, 'blocked')
  assert.equal(hub.result.summary, 'survey verify runs once at the hub: run it without --repo')
  assert.equal((hub.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk').length, 1)
  // --repo is sent only when the person gave it.
  const withRepo = await runVerify({ survey: (s0) => ({ ...s0 }) , args: { cycle: 'c-1', repo: 'api' } })
  held('v3 with repo', withRepo)
  assert.match(CLERK_LINES(withRepo).find((l) => l.includes('survey verify')), /--repo api/)
  const noRepo = await runVerify({})
  held('v3 no repo', noRepo)
  assert.doesNotMatch(CLERK_LINES(noRepo).find((l) => l.includes('survey verify')), /--repo/)
})

test('v4: the open stories are delivered first; a blocked unit stops before any gate call', async () => {
  const short = await runVerify(SCENARIOS.openStoriesLeft)
  held('v4 short', short)
  assert.equal(short.result.status, 'needs_human', short.result.summary)
  assert.match(short.result.summary, /1 of 2 open stories were delivered; not delivered: S-1\.02\./)
  assert.equal(EXISTS(short, 'baseline-r1'), false, 'no gate call while a story is open')
  const blocked = await runVerify(SCENARIOS.storyUndelivered)
  held('v4 blocked', blocked)
  assert.equal(blocked.result.status, 'needs_human', blocked.result.summary)
  assert.match(blocked.result.summary, /not delivered: S-1\.01\./)
  assert.equal(EXISTS(blocked, 'baseline-r1'), false, 'a unit left blocked.open stops the run')
  // All delivered: the run proceeds to round 1.
  const all = await runVerify(SCENARIOS.childThrows)
  held('v4 all delivered', all)
  assert.equal(all.result.status, 'needs_human', all.result.summary)
  assert.equal(IDX(all, 'baseline-r1') > IDX(all, 'survey'), true)
})

test('v5: the hold note rides every review and the arbiter, and no command', async () => {
  const note = 'Keep the launcher dumb.'
  const withNote = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    config: { revise: { stage: 'verify', note } },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: { security: true, ui: true }, holdout_batches: [{ scenarios: ['login'] }], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: { security: true, ui: true }, holdout_batches: [{ scenarios: ['login'] }], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: { security: true, ui: true }, holdout_batches: [{ scenarios: ['login'] }], base: 'h2', holdout: { seed: '', contracts: {} } } },
    ],
    scores: { 'review-holdout-b1-l1-p1': [score({ satisfaction: 0.3 })], 'review-holdout-b1-l1-p2': [score({ satisfaction: 0.9 })], 'review-holdout-b1-l1-p3': [score({ satisfaction: 0.3 })] },
    fixes: [
      { units: [unit('S-9.94', { fixes: ['holdout:login'] })] },
      { units: [unit('S-9.93', { fixes: ['holdout:login'] })] },
    ],
    limits: { rounds: 2 },
  })
  held('v5', withNote)
  for (const name of ['review-adversary-l1-p1', 'review-security-reviewer-l1-p1', 'review-ui-reviewer-l1-p1']) {
    assert.match(PROMPT_OF(withNote, name), new RegExp(note.replace('.', '\\.')), `${name}: the note is missing`)
  }
  assert.equal(EXISTS(withNote, 'arbitrate-l1'), false, 'the note stands for the arbiter (RX P6)')
  assert.doesNotMatch(PROMPT_OF(withNote, 'review-holdout-b1-l1-p1'), /person's direction/, 'the evaluator\'s task is its own')
  for (const line of CLERK_LINES(withNote)) {
    assert.doesNotMatch(line, new RegExp(note.split(' ')[0]), `the note reached a command: ${line}`)
  }
  // Absent, no sentence.
  const absent = await runVerify({})
  held('v5 absent', absent)
  assert.doesNotMatch(PROMPT_OF(absent, 'review-adversary-l1-p1') || 'x', /person's direction/) // no review runs
  assert.equal((absent.calls || []).some((c) => (c.prompt || '').includes("person's direction")), false)
})

test('v6: the scope follows first_release; a value that is no boolean is refused', async () => {
  const full = await runVerify({
    frame: { route: 'standard', first_release: true, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: '', holdout: { seed: '', contracts: {} } } }],
  })
  held('v6 full', full)
  assert.match(PROMPT_OF(full, 'review-adversary-l1-p1'), /Scope: the whole system\./)
  const delta = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v6 delta', delta)
  assert.match(PROMPT_OF(delta, 'review-adversary-l1-p1'), /Scope: the delta\. Diff patch: \/p\/d\.patch \(range h0\.\.\.h1\)\./)
  const bad = await runVerify(SCENARIOS.frameFirstReleaseNoBoolean)
  held('v6 bad', bad)
  assert.equal(bad.result.status, 'failed', bad.result.summary)
  assert.match(bad.result.summary, /The survey's answer is unusable/)
  const noRequired = await runVerify(SCENARIOS.frameNoRequired)
  held('v6 no required', noRequired)
  assert.equal(noRequired.result.status, 'failed')
  assert.equal((noRequired.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk').length, 2)
})

test('v7: a delta review needs the patch; a full review needs none', async () => {
  const withPatch = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v7 with patch', withPatch)
  assert.equal(withPatch.result.status, 'needs_human', withPatch.result.summary)
  assert.equal(EXISTS(withPatch, 'review-adversary-l1-p1'), true)
  const without = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v7', without)
  assert.equal(without.result.status, 'needs_human', without.result.summary)
  assert.match(without.result.summary, /named no diff patch for h1: the delta cannot be reviewed without it\./)
  assert.equal(EXISTS(without, 'review-adversary-l1-p1'), false, 'no review without the patch')
})

test('v8: the routes by hand, read from the answer the survey gives', async () => {
  // standard, both needs, two batches: the measured answer and five steps.
  const standard = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d.patch',
      metrics: { required: ['baseline', 'mutation'], needs: { security: true, ui: false }, holdout_batches: [{}, {}], base: 'h0', holdout: { seed: '', contracts: {} } },
    }],
  })
  held('v8 standard', standard)
  for (const name of ['measured-r1', 'review-adversary-l1-p1', 'review-security-reviewer-l1-p1', 'review-holdout-b1-l1-p1', 'review-holdout-b2-l1-p1']) {
    assert.equal(EXISTS(standard, name), true, `${name} did not run`)
  }
  assert.equal(EXISTS(standard, 'review-ui-reviewer-l1-p1'), false)
  // bugfix: no needs but the adversary, one batch: measured and two steps.
  const bugfix = await runVerify({
    frame: { route: 'bugfix', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v8 bugfix', bugfix)
  assert.equal(EXISTS(bugfix, 'review-adversary-l1-p1'), true)
  assert.equal(EXISTS(bugfix, 'review-security-reviewer-l1-p1'), false)
  assert.equal(EXISTS(bugfix, 'review-holdout-b1-l1-p1'), true)
  // hotfix: the adversary alone; with a batch, one evaluator.
  const hotfix = await runVerify({
    frame: { route: 'hotfix', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v8 hotfix', hotfix)
  assert.equal(EXISTS(hotfix, 'review-adversary-l1-p1'), true)
  assert.equal(EXISTS(hotfix, 'review-holdout-b1-l1-p1'), false)
  // trivial: no review step; converged in one round.
  const trivial = await runVerify({
    frame: { route: 'trivial', first_release: false, required: ['baseline'] },
    gates: [{ passed: true, sha: 'h1', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v8 trivial', trivial)
  assert.equal(trivial.result.status, 'needs_human', trivial.result.summary)
  assert.equal(EXISTS(trivial, 'review-adversary-l1-p1'), false, 'trivial launches no review')
  assert.equal(EXISTS(trivial, 'measured-r1'), false, 'trivial measures the baseline alone')
  assert.equal((trivial.calls || []).some((c) => /Return step = /.test(c.prompt || '') && JSON.parse(/Return step = ({.*?}) unchanged\./.exec(c.prompt)[1]).workflow === 'verify'), false, 'trivial runs no step of its own')
  // A route of "" reads as standard: whatever the required list says.
  const emptyRoute = await runVerify({
    frame: { route: '', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v8 empty route', emptyRoute)
  assert.equal(EXISTS(emptyRoute, 'review-adversary-l1-p1'), true)
  // flags in metrics.required is a name like any other: the measured answer runs.
  const flags = await runVerify({
    gates: [
      { passed: true, sha: 'h1', metrics: { required: ['baseline', 'flags'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', metrics: { required: ['baseline', 'flags'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  })
  held('v8 flags', flags)
  assert.equal(EXISTS(flags, 'measured-r1'), true)
  assert.equal(flags.result.status, 'needs_human', flags.result.summary)
})

test('v9: each case of usable(), a failed round\'s consequences, and M6', async () => {
  const cases = [
    [{ ok: false, error: 'the baseline job died' }, 'blocked', /the baseline job died/],
    [{ ok: true, gate: 'wave', passed: true, sha: 'h1', metrics: { required: [] } }, 'failed', /The release gate's answer is unusable: the answer names no release gate\./],
    [{ ok: true, gate: 'release', passed: true, sha: '', metrics: { required: [] } }, 'failed', /no commit the run can measure at/],
    [{ ok: true, gate: 'release', passed: true, sha: 'h1', metrics: { required: [], repos: { api: {} }, needs: {}, holdout_batches: [] } }, 'blocked', /The release gate answered for a hub: verify there is not built\./],
  ]
  for (const [gate, word, re] of cases) {
    const run = await runVerify({
      frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
      gates: [gate],
    })
    held(`v9 usable ${re.source.slice(0, 30)}`, run)
    assert.equal(run.result.status, word === 'failed' ? 'failed' : 'needs_human',
      `${JSON.stringify(gate).slice(0, 60)}: ${run.result.summary}`)
    assert.match(run.result.summary, re)
    assert.equal(EXISTS(run, 'review-adversary-l1-p1'), false, 'no review after an unusable answer')
  }
  // The tool's own refusal -- no metrics, the shape `vsdd gate release`
  // prints when it cannot run -- ends the run with its own error after one
  // baseline call and no ask again (r2-C1-1): a refusal is not a loss.
  {
    const refused = await runVerify({
      frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
      gates: [{ ok: false, error: 'the baseline job died' }],
    })
    held('v9 usable refused', refused)
    assert.equal(refused.reasked.length, 0, JSON.stringify(refused.reasked))
    const baselines = (refused.calls || []).filter((c) => /· baseline-r1$/.test(c.label || ''))
    assert.equal(baselines.length, 1, JSON.stringify((refused.calls || []).map((c) => c.label)))
    assert.match(refused.result.summary, /the baseline job died/)
  }
  // A refusal at the measured relay names its own error too: the pass stops
  // with what the gate said, not with a relay loss (r2-C1-1).
  {
    const refusedMeasured = await runVerify({
      frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
      gates: [
        { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
        { ok: false, error: 'the measured gate was refused' },
      ],
      findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })] },
      fixes: [{ units: [unit('S-9.99', { fixes: ['code:r1'] })] }],
    })
    held('v9 measured refusal', refusedMeasured)
    assert.equal(refusedMeasured.reasked.length, 0, JSON.stringify(refusedMeasured.reasked))
    assert.match(refusedMeasured.result.summary, /the measured gate was refused/)
  }
  // ORCH-552 at the baseline: the reader's condition metrics.required holds
  // on a yes answer only (r2-C1-1), so the answer that lost it is asked for
  // once more -- the ask-again call's label ends '-lost' -- and the run goes
  // on; the lost key is named when the answer is lost twice.
  const lostRun = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch',
              lost: ['metrics.required'],
              metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
            { passed: true, sha: 'h1', diff_patch: '/p/d.patch',
              metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v9 lost metrics.required', lostRun)
  assert.equal(lostRun.reasked.length, 0, lostRun.reasked)
  const lostBaselines = (lostRun.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || ''))
  assert.equal(lostBaselines.length, 2, JSON.stringify((lostRun.calls || []).map((c) => c.label)))
  assert.match(lostBaselines[1].label, /· baseline-r1-lost$/)
  assert.equal(lostRun.result.status, 'needs_human', lostRun.result.summary)
  // A failed baseline: no review, but new-fix and round 2.
  const failed = await runVerify(SCENARIOS.measuredFixed)
  held('v9 failed round', failed)
  assert.equal(EXISTS(failed, 'review-adversary-l1-p1'), false, 'a failed round runs no review')
  assert.equal(EXISTS(failed, 'new-fix-r1'), true)
  assert.equal(EXISTS(failed, 'baseline-r2'), true)
  assert.equal(failed.result.status, 'needs_human', failed.result.summary)
  // A failed measured answer drops the round's reviews and ends the pass with its findings.
  const failedMeasured = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline', 'perf'], needs: { security: true, ui: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'perf:wall' })], failures: ['perf under the bar'], metrics: { required: ['baseline', 'perf'], needs: { security: true, ui: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
    fixes: [{ units: [unit('S-9.90', { fixes: ['perf:wall'] })] }, { units: [] }],
    gates_after: undefined,
  })
  held('v9 failed measured', failedMeasured)
  assert.equal(EXISTS(failedMeasured, 'review-adversary-l1-p1'), true, 'the reviews ran beside the measured check')
  assert.equal(EXISTS(failedMeasured, 'review-ui-reviewer-l1-p1'), false, 'a failed measured check drops the product steps')
  // A failed measured round that names no finding answers no pass either: failed, M4 (the plan's
  // 3.4, the same guard the failed baseline carries), and no fix story is written over nothing.
  const failedMeasuredNoFinding = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline', 'perf'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [], failures: ['perf under the bar'], metrics: { required: ['baseline', 'perf'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
    fixes: [{ units: [unit('S-9.91', { fixes: ['perf:wall'] })] }],
  })
  held('v9 failed measured, no finding', failedMeasuredNoFinding)
  assert.equal(failedMeasuredNoFinding.result.status, 'failed', failedMeasuredNoFinding.result.summary)
  assert.match(failedMeasuredNoFinding.result.summary, /a failed measured round named no finding/)
  assert.equal(EXISTS(failedMeasuredNoFinding, 'new-fix-r1'), false, 'no fix story over nothing')
  assert.equal(EXISTS(failedMeasuredNoFinding, 'baseline-r2'), false, 'the run ends at the failed round')

  // M6: the fix command refused.
  const m6 = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: false, sha: 'h1', findings: [finding()], failures: ['the suite is red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    fixes: [{ error: 'the story writer is busy' }],
  })
  held('v9 m6', m6)
  assert.equal(m6.result.status, 'needs_human', m6.result.summary)
  assert.match(m6.result.summary, /no fix story was written for them: the story writer is busy\./)

  // A failed round that names no finding answers no pass: failed, M4 (the plan's 3.4), and no
  // fix story is written over nothing.
  const noFinding = await runVerify({
    gates: [{ passed: false, sha: 'h1', findings: [], failures: ['the suite is red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v9 no finding', noFinding)
  assert.equal(noFinding.result.status, 'failed', noFinding.result.summary)
  assert.match(noFinding.result.summary, /The release gate's answer is unusable: a failed round named no finding/)
  assert.equal(EXISTS(noFinding, 'new-fix-r1'), false, 'a failed round with no finding writes no fix story')
  // M9 holds over failed rounds too: a round whose baseline names the commit of the round
  // before stops partial, pass or fail (D7: no round measures the commit of the round before).
  const roundGate = { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }
  const stuckHead = await runVerify({
    gates: [roundGate, { ...roundGate }, { ...roundGate }],
    fixes: [{ units: [unit('S-9.79', { fixes: ['mut:a'] })] }, { units: [unit('S-9.78', { fixes: ['mut:a'] })] }, { units: [unit('S-9.77', { fixes: ['mut:a'] })] }],
  })
  held('v9 stuck head', stuckHead)
  assert.equal(stuckHead.result.status, 'needs_human', stuckHead.result.summary)
  assert.match(stuckHead.result.summary, /The head is still h1 after the fix round of round 1\./)
  assert.equal(EXISTS(stuckHead, 'baseline-r2'), true)
  assert.equal(EXISTS(stuckHead, 'baseline-r3'), false, 'no third round over one commit')
})

test('v19: the lost key of a relayed gate answer is asked for once more, and a loss twice is named (ORCH-552)', async () => {
  // ORCH-552, the second sighting: the leg's three runs died unusable on the
  // baseline's own answer, whose relay lost `metrics`; the landed worlds lose
  // the key on a passing answer's relay only. A failed baseline is a yes
  // answer still (r2-C1-1), so it asks the same question: once more, whole,
  // and the run goes on -- the fix story and round 2. Lost twice, the relay's
  // refusal is the reader's word for it (blocked), the loop stops before any
  // round, and the close the stop opens carries the summary's sentence whole;
  // the close's own answer is the run's status, as at every stop.
  const run = await runVerify(SCENARIOS.baselineFailedLostMetrics)
  held('v19 failed baseline lost metrics', run)
  assert.equal(run.reasked.length, 0, JSON.stringify(run.reasked))
  const baselines = (run.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || ''))
  assert.equal(baselines.length, 2, JSON.stringify((run.calls || []).map((c) => c.label)))
  assert.match(baselines[1].label, /· baseline-r1-lost$/)
  assert.equal(EXISTS(run, 'new-fix-r1'), true, 'the failed baseline runs its fix round')
  assert.equal(EXISTS(run, 'baseline-r2'), true, 'the run goes on to round 2')
  assert.doesNotMatch(run.result.summary, /metrics\.required is no array/)
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  const twice = await runVerify(SCENARIOS.baselineFailedLostTwice)
  held('v19 lost twice', twice)
  const asked = (twice.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || ''))
  assert.equal(asked.length, 2, JSON.stringify((twice.calls || []).map((c) => c.label)))
  assert.equal(twice.reasked.length, 0, JSON.stringify(twice.reasked))
  assert.match(twice.result.summary, /^The clerk's relay lost metrics\.required\.$/)
  assert.equal(EXISTS(twice, 'new-fix-r1'), false, 'no fix round after an unusable baseline')
  assert.equal(EXISTS(twice, 'baseline-r2'), false, 'the run ends at the refused baseline')
  // The close the stop opens is not sent out with --outcome failed: the refusal
  // of a relayed answer is not the tool's verdict (the word 'blocked').
  assert.equal(CLERK_LINES(twice).filter((l) => l.includes('checkpoint verify') && l.includes('--outcome failed')).length, 0)
  // co-final-product-176-C1-1: the ask-again is sent with the same command as the
  // first relay -- both carry `gate release --only baseline`, so the clerk answers the
  // baseline question again, not the measured one.
  const firstLine = baselines[0].prompt.split('\n').pop()
  const againLine = baselines[1].prompt.split('\n').pop()
  assert.match(firstLine, / gate release --only baseline --run /)
  assert.equal(againLine, firstLine)
  const twiceFirstLine = asked[0].prompt.split('\n').pop()
  const twiceAgainLine = asked[1].prompt.split('\n').pop()
  assert.match(twiceFirstLine, / gate release --only baseline --run /)
  assert.equal(twiceAgainLine, twiceFirstLine)
  // widen-team-delivery-r2-C2-1: the key lost inside `metrics` -- the
  // reader's own metrics.required -- lost on both baseline answers: the
  // relay's lost-twice replacement answers refused with the key named, the
  // run is not converged, and the reader's own 'metrics.required is no
  // array' is never spoken (the break takes the replacement out and the
  // metric-less answer reaches the reader as it stands).
  const requiredTwice = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.required'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.required'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  })
  held('v19 baseline lost metrics.required twice', requiredTwice)
  assert.equal(requiredTwice.reasked.length, 0, JSON.stringify(requiredTwice.reasked))
  const askedTwice = (requiredTwice.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || ''))
  assert.equal(askedTwice.length, 2, JSON.stringify((requiredTwice.calls || []).map((c) => c.label)))
  assert.match(askedTwice[1].label, /· baseline-r1-lost$/)
  assert.notEqual(requiredTwice.result.status, 'converged', requiredTwice.result.summary)
  assert.match(requiredTwice.result.summary, /The clerk's relay lost metrics\.required/)
  assert.doesNotMatch(requiredTwice.result.summary, /metrics\.required is no array/)
  // The same ask-again on every key a gate reader refuses a yes answer for (ORCH-552): the
  // failed baseline's lost `findings`, the failed measured round's lost `findings`, the
  // measured answer's lost `metrics.needs` with the security review needed. Each answers
  // whole on the ask-again and the run goes on; the lost-twice holdout world's summary
  // names the key, as the lost-twice metrics world above names its own.
  const lostFindings = await runVerify(SCENARIOS.baselineFailedLostFindings)
  held('v19 failed baseline lost findings', lostFindings)
  assert.equal(lostFindings.reasked.length, 0, JSON.stringify(lostFindings.reasked))
  const baseLF = (lostFindings.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || ''))
  assert.equal(baseLF.length, 2, JSON.stringify((lostFindings.calls || []).map((c) => c.label)))
  assert.match(baseLF[1].label, /· baseline-r1-lost$/)
  assert.equal(EXISTS(lostFindings, 'new-fix-r1'), true, 'the failed baseline runs its fix round')
  assert.equal(EXISTS(lostFindings, 'baseline-r2'), true, 'the run goes on to round 2')
  assert.doesNotMatch(lostFindings.result.summary, /named no finding for the pass to answer/)

  const measLost = await runVerify(SCENARIOS.measuredFailedLostFindings)
  held('v19 failed measured lost findings', measLost)
  assert.equal(measLost.reasked.length, 0, JSON.stringify(measLost.reasked))
  const meas = (measLost.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
  assert.equal(meas.length, 2, JSON.stringify((measLost.calls || []).map((c) => c.label)))
  assert.match(meas[1].label, /· measured-r1-lost$/)
  assert.equal(EXISTS(measLost, 'new-fix-r1'), true, 'the failed measured round runs its fix round')
  assert.equal(EXISTS(measLost, 'baseline-r2'), true, 'the run goes on to round 2')
  assert.doesNotMatch(measLost.result.summary, /named no finding for the pass to answer/)

  const lostNeeds = await runVerify(SCENARIOS.measuredLostNeeds)
  held('v19 measured lost metrics.needs', lostNeeds)
  assert.equal(lostNeeds.reasked.length, 0, JSON.stringify(lostNeeds.reasked))
  const needsCalls = (lostNeeds.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
  assert.equal(needsCalls.length, 2, JSON.stringify((lostNeeds.calls || []).map((c) => c.label)))
  assert.match(needsCalls[1].label, /· measured-r1-lost$/)
  assert.equal(EXISTS(lostNeeds, 'review-security-reviewer-l1-p1'), true, 'the security review the baseline asked for runs')
  assert.equal((lostNeeds.result.verdicts || [{}])[0].outcome, 'converged', JSON.stringify(lostNeeds.result.verdicts))

  const lostBatches = await runVerify(SCENARIOS.measuredLostBatchesTwice)
  held('v19 measured lost holdout_batches twice', lostBatches)
  assert.equal(lostBatches.reasked.length, 0, JSON.stringify(lostBatches.reasked))
  assert.match(lostBatches.result.summary, /^The clerk's relay lost metrics\.holdout_batches\.$/)
  // ORCH-1146 (r2-C1-1): the tool's own not-attempted refusal -- ok false, gate 'release', a
  // commit, empty metrics -- names the gate and the commit and is never asked again: the relay
  // keeps it as it stands, the run ends with the tool's own error, and the close the stop opens
  // goes out with no --outcome (blocked, not failed).
  const refusedBase = await runVerify(SCENARIOS.baselineNotAttempted)
  held('v19 baseline not attempted', refusedBase)
  assert.equal(refusedBase.reasked.length, 0, JSON.stringify(refusedBase.reasked))
  assert.equal((refusedBase.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || '')).length, 1,
    JSON.stringify((refusedBase.calls || []).map((c) => c.label)))
  assert.match(refusedBase.result.summary, /the gate job failed/)
  assert.equal(CLERK_LINES(refusedBase).filter((l) => l.includes('checkpoint verify') && l.includes('--outcome')).length, 0)
  const refusedMeas = await runVerify(SCENARIOS.measuredNotAttempted)
  held('v19 measured not attempted', refusedMeas)
  assert.equal(refusedMeas.reasked.length, 0, JSON.stringify(refusedMeas.reasked))
  assert.equal((refusedMeas.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || '')).length, 1,
    JSON.stringify((refusedMeas.calls || []).map((c) => c.label)))
  assert.match(refusedMeas.result.summary, /the gate job failed/)
  assert.equal(CLERK_LINES(refusedMeas).filter((l) => l.includes('checkpoint verify') && l.includes('--outcome')).length, 0)
  // ORCH-1147 (E4): a passed baseline that carries no findings key at all is not asked again --
  // the findings branch holds on a failed answer only.
  const passedNoFindings = await runVerify(SCENARIOS.passedBaselineNoFindings)
  held('v19 passed baseline no findings key', passedNoFindings)
  assert.equal(passedNoFindings.reasked.length, 0, JSON.stringify(passedNoFindings.reasked))
  assert.equal((passedNoFindings.calls || []).filter((c) => /^ · baseline-r1(-lost)?$/.test(c.label || '')).length, 1,
    JSON.stringify((passedNoFindings.calls || []).map((c) => c.label)))
  assert.doesNotMatch(passedNoFindings.result.summary, /The clerk's relay lost/)
  // ORCH-1147 (E7): metrics.needs present but null is asked for once more, and answered whole
  // the run goes on -- the security review the baseline asked for runs.
  const needsNull = await runVerify(SCENARIOS.measuredLostNeedsNull)
  held('v19 measured lost needs, null', needsNull)
  assert.equal(needsNull.reasked.length, 0, JSON.stringify(needsNull.reasked))
  const needsNullCalls = (needsNull.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
  assert.equal(needsNullCalls.length, 2, JSON.stringify((needsNull.calls || []).map((c) => c.label)))
  assert.match(needsNullCalls[1].label, /· measured-r1-lost$/)
  assert.equal(EXISTS(needsNull, 'review-security-reviewer-l1-p1'), true, 'the security review the baseline asked for runs')
  assert.equal((needsNull.result.verdicts || [{}])[0].outcome, 'converged', JSON.stringify(needsNull.result.verdicts))
  // ORCH-1147 (E6): metrics.needs present as a string is asked for once more too -- the
  // predicate asks an object, not any truthy value.
  const needsString = await runVerify(SCENARIOS.measuredLostNeedsString)
  held('v19 measured lost needs, a string', needsString)
  assert.equal(needsString.reasked.length, 0, JSON.stringify(needsString.reasked))
  const needsStringCalls = (needsString.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
  assert.equal(needsStringCalls.length, 2, JSON.stringify((needsString.calls || []).map((c) => c.label)))
  assert.match(needsStringCalls[1].label, /· measured-r1-lost$/)
  assert.equal(EXISTS(needsString, 'review-security-reviewer-l1-p1'), true, 'the security review the baseline asked for runs')
  assert.equal((needsString.result.verdicts || [{}])[0].outcome, 'converged', JSON.stringify(needsString.result.verdicts))
  // ORCH-1147 (E8): metrics.holdout_batches present but null, and present as a string, are each
  // asked for once more, and answered whole the round converges.
  const batchesNull = await runVerify(SCENARIOS.measuredLostBatchesNull)
  held('v19 measured lost holdout_batches, null', batchesNull)
  assert.equal(batchesNull.reasked.length, 0, JSON.stringify(batchesNull.reasked))
  const batchesNullCalls = (batchesNull.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
  assert.equal(batchesNullCalls.length, 2, JSON.stringify((batchesNull.calls || []).map((c) => c.label)))
  assert.match(batchesNullCalls[1].label, /· measured-r1-lost$/)
  assert.equal((batchesNull.result.verdicts || [{}])[0].outcome, 'converged', JSON.stringify(batchesNull.result.verdicts))
  const batchesString = await runVerify(SCENARIOS.measuredLostBatchesString)
  held('v19 measured lost holdout_batches, a string', batchesString)
  assert.equal(batchesString.reasked.length, 0, JSON.stringify(batchesString.reasked))
  const batchesStringCalls = (batchesString.calls || []).filter((c) => /^ · measured-r1(-lost)?$/.test(c.label || ''))
  assert.equal(batchesStringCalls.length, 2, JSON.stringify((batchesString.calls || []).map((c) => c.label)))
  assert.match(batchesStringCalls[1].label, /· measured-r1-lost$/)
  assert.equal((batchesString.result.verdicts || [{}])[0].outcome, 'converged', JSON.stringify(batchesString.result.verdicts))
  // ORCH-1147 (E13): two keys lost together, the twice-lost sentence names the predicate's
  // first -- metrics.needs is read before metrics.holdout_batches.
  const needsAndBatches = await runVerify(SCENARIOS.measuredLostNeedsAndBatchesTwice)
  held('v19 measured lost needs and batches twice', needsAndBatches)
  assert.equal(needsAndBatches.reasked.length, 0, JSON.stringify(needsAndBatches.reasked))
  assert.match(needsAndBatches.result.summary, /^The clerk's relay lost metrics\.needs\.$/)
  // ORCH-1147 (E14): a failed answer that lost findings and metrics.required together names
  // metrics.required -- the reader's metrics.required is read before the findings branch.
  const findingsAndRequired = await runVerify(SCENARIOS.baselineLostFindingsAndRequiredTwice)
  held('v19 baseline lost findings and required twice', findingsAndRequired)
  assert.equal(findingsAndRequired.reasked.length, 0, JSON.stringify(findingsAndRequired.reasked))
  assert.match(findingsAndRequired.result.summary, /^The clerk's relay lost metrics\.required\.$/)
})

test('v10: three rounds and the arbiter; claims fixed with the story\'s commit and no text', async () => {
  // A reviewer's finding open after round 1, gone in round 2: converged with two passes.
  const two = await runVerify(SCENARIOS.reviewFixed)
  held('v10 two rounds', two)
  assert.equal(two.result.verdicts[0].passes, 2, JSON.stringify(two.result.verdicts))
  assert.equal(two.result.status, 'needs_human', two.result.summary)
  // rounds_used 2 from the survey: the arbiter hears round 1's finding at the cap of 3.
  const ruled = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })], 'review-adversary-l1-p2': [finding({ key: 'code:r1' })] },
    rounds_used: 2,
    rulings: { 'arbitrate-l1': [{ key: 'code:r1', ruling: 'defect', reason: 'a real defect' }] },
    fixes: [{ units: [unit('S-9.89', { fixes: ['code:r1'] })] }],
  })
  assert.equal(EXISTS(ruled, 'arbitrate-l1'), true, 'the arbiter runs at the cap')
  assert.equal(ruled.result.verdicts[0].rounds_used, 4, JSON.stringify(ruled.result.verdicts))
  assert.equal(ruled.result.verdicts[0].outcome, 'blocked')
  assert.equal(ruled.result.status, 'needs_human', ruled.result.summary)
  held('v10 ruled', ruled)
  // The arbiter's task is the verdict's own sentence, with the tree root and the commit (SS).
  const arbiterPrompt = PROMPT_OF(ruled, 'arbitrate-l1')
  assert.match(arbiterPrompt, /A reviewer and a builder still disagree after \d+ passes\. Rule on each finding: /)
  assert.match(arbiterPrompt, /Tree root: \/proj\/\.worktrees\/_integration\. Commit reviewed: h1\./)
  // The resolution claims every open key fixed, with the delivered story's commit and no text:
  // the claims the next pass's reviewer sees carry the story's merged_sha and no title.
  const later = (two.calls || []).map((c) => c.prompt || '').find((p) => p.includes('review-adversary-l1-p2'))
  const claimed = /Claims to verify from the last pass: (\[[\s\S]*?\])\./.exec(later)
  assert.ok(claimed, 'the second review shows no claims')
  for (const claim of JSON.parse(claimed[1])) {
    if (claim.key === 'code:r1') {
      assert.equal(claim.commit, 'h1', `the claim's commit is the story's: ${JSON.stringify(claim)}`)
      assert.ok(!('title' in claim) && !('observed' in claim), 'the claim carries fixer text')
    }
  }
  assert.equal(EXISTS(ruled, 'new-fix-r1'), true, 'the fix round ran after the arbitration')
  // rounds_used at the cap with no revise note: no pass runs, the run ends blocked, cap (WW-4).
  const atCap = await runVerify({ rounds_used: 3, limits: { rounds: 3 } })
  held('v10 at cap', atCap)
  assert.equal(atCap.result.status, 'needs_human', atCap.result.summary)
  assert.deepEqual(JSON.parse(JSON.stringify(atCap.result.verdicts[0])), {
    loop: 1, outcome: 'blocked', reason: 'cap', passes: 0, rounds_used: 3, head: '', coverage_missing: [],
    blocking: [],
  })
  // With the person's note the extra round runs without the arbiter (RX P6): the note stands
  // for it. From rounds_used 2 the cap lands in the run's third pass.
  const directAtCap = await runVerify({
    config: { revise: { stage: 'verify', note: 'Ship it anyway.' } },
    rounds_used: 2, limits: { rounds: 3 },
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h2', holdout: { seed: '', contracts: {} } } },
    ],
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:r1' })],
      'review-adversary-l1-p2': [finding({ key: 'code:r1' })],
      'review-adversary-l1-p3': [finding({ key: 'code:r1' })],
    },
    fixes: [{ units: [unit('S-9.88', { fixes: ['code:r1'] })] }, { units: [unit('S-9.88', { fixes: ['code:r1'] })] }],
  })
  held('v10 direct at cap', directAtCap)
  assert.equal(EXISTS(directAtCap, 'baseline-r2'), true, 'the note buys one more round')
  assert.equal(EXISTS(directAtCap, 'arbitrate-l1'), false, 'the note stands for the arbiter')
  assert.equal(directAtCap.result.status, 'needs_human', directAtCap.result.summary)
})

test('v11: the fix round\'s stops and recoveries', async () => {
  const stopCase = (fixes, word, re) => async () => {
    const run = await runVerify({
      gates: [{ passed: false, sha: 'h1', findings: [finding()], failures: ['the suite is red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
      fixes,
    })
    held('v11 stop case', run)
    assert.equal(run.result.status, 'needs_human', run.result.summary)
    assert.match(run.result.summary, re)
  }
  await stopCase([{ error: 'no story fits the finding' }], 'needs_human', /no fix story was written for them: no story fits the finding\./)()
  await stopCase([{ units: [] }], 'needs_human', /no fix story was written for them\./)()
  // A delivered story whose commit the next round measures again: the head did not move (M9,
  // over failed rounds as over passed ones, D7).
  await stopCase([{ units: [unit('S-9.87', { fixes: ['code:verify:x'] })] }, { units: [unit('S-9.86', { fixes: ['code:verify:x'] })] }, { units: [unit('S-9.85', { fixes: ['code:verify:x'] })] }],
    'needs_human',
    /The head is still h1 after the fix round of round 1\./)()
  // A fix story that does not deliver: partial, the head named.
  const undelivered = await runVerify({
    gates: [{ passed: false, sha: 'h1', findings: [finding()], failures: ['the suite is red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    fixes: [{ units: [unit('S-9.90')] }],
    limits: { agents: 45, stories_per_run: 24 },
  })
  held('v11 undelivered', undelivered)
  assert.equal(undelivered.result.status, 'needs_human', undelivered.result.summary)
  assert.match(undelivered.result.summary, /A fix round did not fit in this run: S-9\.90\./)
  // One of two stories delivered: the round goes on (the plan's 3.4 stops only when no fix
  // story is delivered), the delivered key claims its commit, the failed one's key stays open
  // (ORCH-1545 R1: it was claimed fixed with an empty commit on the base, and the run converged
  // over the undelivered story). The run ends partial when the head stops moving after the
  // round that again left the story undelivered, and its summary names the story.
  const oneOfTwo = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a' }), finding({ key: 'mut:b' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('v11 one of two', oneOfTwo)
  assert.equal(oneOfTwo.result.status, 'needs_human', oneOfTwo.result.summary)
  assert.equal(EXISTS(oneOfTwo, 'baseline-r2'), true, 'one delivered story moves the head; the round goes on')
  assert.doesNotMatch(oneOfTwo.result.summary, /The head is still h1/)
  assert.match(oneOfTwo.result.summary, /The head is still h2 after the fix round of round 2\. Not delivered: S-9\.62\./,
    oneOfTwo.result.summary)
  const laterReview = (oneOfTwo.calls || []).map((c) => c.prompt || '').find((p) => p.includes('review-adversary-l1-p2'))
  const shown = JSON.parse(/Claims to verify from the last pass: (\[[\s\S]*?\])\./.exec(laterReview)[1])
  const byKey = Object.fromEntries(shown.map((c) => [c.key, c]))
  assert.equal(byKey['mut:a'].resolution, 'fixed', `the delivered story's key is claimed fixed: ${JSON.stringify(byKey)}`)
  assert.equal(byKey['mut:a'].commit, 'h1', `the delivered story's commit claims its key: ${JSON.stringify(byKey)}`)
  assert.equal(byKey['mut:b'].resolution, 'open', `the failed story's key is handed on open: ${JSON.stringify(byKey)}`)
  assert.equal(byKey['mut:b'].commit, '', `the failed story's key claims no commit: ${JSON.stringify(byKey)}`)
})

test('v12: a reviewer\'s experiment is isolated, labelled by the step key, without the question', async () => {
  const QUESTION = 'why does the wall flake under load?'
  let spikeAnswers = 0
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    steps: {
      'review-adversary-l1-p1': (base, prompt) => {
        if (!/Spike findings already obtained/.test(prompt)) {
          return { ...base, status: 'needs_spike', summary: 'needs an experiment', head: '',
            spike_request: { question: QUESTION, why_blocking: 'blocks the review', kind: 'experiment' } }
        }
        return { ...base, data: { reviewed_sha: 'h1', findings: [], claim_checks: [], coverage: [] } }
      },
    },
  })
  void spikeAnswers
  held('v12', run)
  const spike = (run.calls || []).find((c) => c.agentType === 'vsdd-factory:spike-runner')
  assert.ok(spike, 'no spike ran for the reviewer')
  assert.equal(spike.isolation, 'worktree', 'the spike is not isolated')
  assert.match(spike.label, /^spike \d+ r1: verify\/\/review-adversary-l1-p1\./)
  assert.ok(!spike.label.includes(QUESTION), 'the label carries the question')
  assert.equal(EXISTS(run, 'review-adversary-l1-p1'), true, 'the review ran again with the finding')
  assert.equal(run.result.status, 'needs_human', run.result.summary)
})

test('v13: D9 by hand, the measured claims and M2', async () => {
  // A failed baseline, then a passed round: the claim is resolved, converged in 2.
  const resolved = await runVerify(SCENARIOS.measuredFixed)
  held('v13 resolved', resolved)
  assert.equal(resolved.result.status, 'needs_human', resolved.result.summary)
  assert.deepEqual(resolved.result.verdicts[0].rounds_used, 2)
  // A scenario under its floor, then over: resolved; under again: not_resolved, open to the cap.
  const fixed = await runVerify(SCENARIOS.holdoutFixed)
  held('v13 fixed', fixed)
  assert.equal(fixed.result.status, 'needs_human', fixed.result.summary)
  assert.equal(fixed.result.verdicts[0].passes, 2)
  const again = await runVerify(SCENARIOS.holdoutAgain)
  held('v13 again', again)
  assert.equal(again.result.status, 'needs_human', again.result.summary)
  assert.equal(again.result.verdicts[0].outcome, 'blocked')
  assert.equal(again.result.verdicts[0].reason, 'cap')
  // A reviewer's finding no reviewer checks again stays open even when the round passed clean:
  // the reviewers say nothing (no claim_checks), the measurement says nothing of a reviewer's
  // key, and the loop runs to the cap.
  const stuck = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h2', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h4', diff_patch: '/p/d4.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h3', holdout: { seed: '', contracts: {} } } },
    ],
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:stay' })],
      'review-adversary-l1-p2': [finding({ key: 'code:stay' })],
    },
    claims: { 'review-adversary-l1-p2': [], 'review-adversary-l1-p3': [], 'review-adversary-l1-p4': [] },
    fixes: [{ units: [unit('S-9.84', { fixes: ['code:stay'] })] }, { units: [unit('S-9.83', { fixes: ['code:stay'] })] }],
  })
  held('v13 stuck', stuck)
  assert.equal(stuck.result.verdicts[0].passes >= 2, true)
  assert.equal(stuck.result.verdicts[0].outcome, 'blocked', JSON.stringify(stuck.result.verdicts))
  assert.equal(stuck.result.verdicts[0].reason, 'cap', JSON.stringify(stuck.result.verdicts))
  assert.deepEqual(JSON.parse(JSON.stringify(stuck.result.verdicts[0].blocking)), ['code:stay'])
  // M2: the checkpoint answers neither done nor needs_human after a converged run.
  const m2 = await runVerify({
    close: [{ ok: true, error: '', status: 'blocked', progress: false, decisions: [], next: { kind: 'human', command: 'vsdd decide', args: {} } }],
  })
  held('v13 m2', m2)
  assert.equal(m2.result.status, 'blocked')
  assert.match(m2.result.summary, /Verify converged in this run, but the checkpoint answered "blocked": it is not closed\./)
})

test('v14: only measures, in order, and nothing else runs', async () => {
  const run = await runVerify({ args: { only: 'perf,ui' }, units: [unit('S-1.01')] })
  held('v14', run)
  assert.equal(run.result.status, 'needs_human', run.result.summary)
  assert.match(run.result.summary, /^Measured only: perf: passed; ui: passed\. No review ran\.$/)
  assert.equal(EXISTS(run, 'baseline-r1'), false, 'no round runs under only')
  assert.equal((run.calls || []).some((c) => (c.prompt || '').includes('story new-fix')), false, 'no fix story under only')
  assert.equal((run.calls || []).filter((c) => c.agentType === 'vsdd-factory:implementer').length, 0, 'no child under only')
  const lines = CLERK_LINES(run).filter((l) => l.includes('gate release'))
  assert.match(lines[0], /--only perf/)
  assert.match(lines[1], /--only ui/)
  // An unknown name: the gate's error is quoted.
  const unknown = await runVerify({ args: { only: 'nosuch' }, gates: [{ ok: false, error: "'nosuch' is not a check of the release gate" }] })
  held('v14 unknown name', unknown)
  assert.match(unknown.result.summary, /'nosuch' is not a check of the release gate/)
  assert.equal(unknown.result.status, 'needs_human')
  // A plain close: no --outcome on the close line.
  assert.doesNotMatch(CLERK_LINES(run).find((l) => l.includes('checkpoint verify')), /--outcome failed/)
})

test('v15: unusable reviewers, the agent limit, the throw and the tier override', async () => {
  const deadReviewer = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'failed', summary: 'the reviewer fell over' }) },
  })
  held('v15 dead reviewer', deadReviewer)
  assert.equal(deadReviewer.result.status, 'failed')
  assert.match(deadReviewer.result.summary, /did not converge \(no_result\)/)
  assert.match(CLERK_LINES(deadReviewer).find((l) => l.includes('checkpoint verify')), /--outcome failed/)
  const foreignSha = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, data: { ...r.data, reviewed_sha: 'elsewhere' } }) },
  })
  held('v15 foreign sha', foreignSha)
  assert.equal(foreignSha.result.status, 'failed')
  const blockedReviewer = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot read the tree' }) },
  })
  held('v15 blocked reviewer', blockedReviewer)
  assert.equal(blockedReviewer.result.status, 'needs_human')
  assert.match(blockedReviewer.result.summary, /did not converge \(reviewer_blocked\)/)
  // The agent limit reached inside a review: the step is blocked, the run needs a person.
  const limit = await runVerify(SCENARIOS.agentBudget)
  held('v15 limit', limit)
  assert.equal(limit.result.status, 'needs_human', limit.result.summary)
  assert.match(limit.result.summary, /not delivered: S-1\.01\./)
  // No holdout thresholds: the answer's holdout is lost twice at the relay and
  // named (ORCH-205), so the run is blocked at the survey, before any step. The
  // guard this row no longer reaches, and why: the prelude's own throw for a
  // missing threshold (holdoutFindings, 'no silent thresholds') heard a survey
  // whose config.holdout carried no thresholds; the schema requires holdout with
  // its three thresholds, so a relayed answer without one is the relay's lost
  // key first. The throw is still held directly by p9 in prelude.test.mjs.
  const noThreshold = await runVerify({
    survey: (s0) => ({ ...s0, config: { ...s0.config, holdout: undefined } }),
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v15 no threshold', noThreshold)
  assert.equal(noThreshold.result.status, 'blocked', noThreshold.result.summary)
  assert.match(noThreshold.result.summary, /The clerk's relay lost config\.holdout/)
  // A limit key the prelude does not know throws applyLimits; the outer catch
  // closes the run failed with --outcome failed (5.2): a throw closes, it
  // does not strand the lock. The throw reaches the catch beside the survey's
  // relayed keys, whose losses the relay names before any throw (ORCH-205).
  const badLimit = await runVerify({
    limits: { bogus_limit: 7 },
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v15 unknown limit', badLimit)
  assert.equal(badLimit.result.status, 'failed', badLimit.result.summary)
  assert.match(badLimit.result.summary, /The script stopped on an error: Unknown limit key "bogus_limit"/)
  const throwCloses = (badLimit.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk' && / checkpoint /.test(c.prompt))
  assert.ok(throwCloses.length >= 1, 'a thrown run closes')
  assert.match(throwCloses[0].prompt, /--outcome failed/)
  // A tier override on the survey reaches every step after it.
  const override = await runVerify({
    config: { tier_override: { model: 'sonnet', effort: 'low' } },
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
  })
  held('v15 tier override', override)
  for (const call of override.calls || []) {
    assert.equal(call.model, 'sonnet', `${call.label}: the override did not reach the step`)
    assert.equal(call.effort, 'low')
  }
})

// ORCH-117: the classification's word for a converged loop the checkpoint refuses the close on.
const LOUD = 'Verify converged in this run, but the checkpoint refused the close: it is not closed.'
// The stamped relay's own lost-answer sentence, spelled in the scenario module's closeLostRelay.
const RELAY_SENTENCE = 'The clerk step returned nothing, twice.'

const CLOSE_CALLS = (run) => NAMES(run).filter((n) => n === 'close' || n === 'close-2').length
const CLERKS = (run) => CLERK_LINES(run).filter((l) => l.includes('checkpoint verify'))

test('v17: a refusing close is an answer; its reason is kept whole (ORCH-117)', async () => {
  // The measured refusal: the cycle converged and the checkpoint could not finish (a record
  // over its cap, a store fault). One close call, status failed, the reason whole at the
  // summary's end behind the loud sentence -- never the silence sentence.
  const refused = await runVerify(SCENARIOS.closeRefused)
  held('v17 refused', refused)
  assert.equal(refused.result.status, 'failed', refused.result.summary)
  assert.match(refused.result.summary, /Verify converged in this run, but the checkpoint refused the close: it is not closed\./)
  assert.ok(refused.result.summary.endsWith('the verify checkpoint could not finish: verify.json is 8088 bytes; the cap is 4000'),
    `the refusal's reason is not whole at the end: ${refused.result.summary}`)
  assert.equal(CLOSE_CALLS(refused), 1, 'a refusal ends the exchange: one close call')
  assert.equal(refused.result.progress, false)
  assert.equal(refused.result.decisions.length, 0, 'a refusal carries no decisions')
  assert.equal(refused.result.next.kind, '', `the close's own next is kept: ${JSON.stringify(refused.result.next)}`)
  assert.doesNotMatch(refused.result.summary, /did not answer for run/, 'the silence sentence is said of a refusal')

  // An empty error twice is silence, word for word: two calls, the checkpoint did not answer.
  const silent = await runVerify(SCENARIOS.closeSilentTwice)
  held('v17 silent twice', silent)
  assert.equal(silent.result.status, 'failed', silent.result.summary)
  assert.equal(silent.result.summary, 'The checkpoint did not answer for run r1; the run lock may still be held.')
  assert.equal(CLOSE_CALLS(silent), 2, 'a silent close is asked once more')

  // The relay's own lost-answer sentence is silence too: the same words, two calls.
  const relayLost = await runVerify(SCENARIOS.closeLostRelay)
  held('v17 relay lost', relayLost)
  assert.equal(relayLost.result.status, 'failed', relayLost.result.summary)
  assert.equal(relayLost.result.summary, 'The checkpoint did not answer for run r1; the run lock may still be held.')
  assert.equal(CLOSE_CALLS(relayLost), 2)

  // A silent first answer followed by a refusal: the refusal is what is kept.
  const thenRefused = await runVerify(SCENARIOS.closeSilentThenRefused)
  held('v17 silent then refused', thenRefused)
  assert.equal(thenRefused.result.status, 'failed', thenRefused.result.summary)
  assert.match(thenRefused.result.summary, /Verify converged in this run, but the checkpoint refused the close: it is not closed\./)
  assert.ok(thenRefused.result.summary.endsWith('the verify checkpoint could not finish: verify.json is 8088 bytes; the cap is 4000'),
    `the refusal's reason is not whole at the end: ${thenRefused.result.summary}`)
  assert.equal(CLOSE_CALLS(thenRefused), 2)
})

test('v18: the close table, each class of answer through the real script (ORCH-117)', async () => {
  const pad = (s, n) => (s + ' ' + 'x'.repeat(n)).slice(0, n)
  const E20 = pad('the store is locked', 20)
  const E200 = pad('the verify checkpoint could not finish: verify.json grew past its cap while the evidence was written', 200)
  const E599 = pad('the verify checkpoint could not finish: verify.json is 8088 bytes and the cap is 4000', 599)
  const E700 = pad('the verify checkpoint could not finish: the evidence directory vanished beneath the close', 700)
  const refusal = (E) => [{ ok: false, error: E, status: '', progress: false, decisions: [], next: { kind: '' } }]
  const ANSWER = [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }]
  const SILENT = [
    { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
    { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
  ]
  const LOST = [
    { ok: false, error: RELAY_SENTENCE, status: '', progress: false, decisions: [], next: { kind: '' } },
    { ok: false, error: RELAY_SENTENCE, status: '', progress: false, decisions: [], next: { kind: '' } },
  ]
  const NOT_ON_PATH = [
    { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
    { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
  ]
  // [label, close list, class, the refusal's error]; the class decides the close-call count and
  // the summary's shape. Every row runs on the converged path and on a failed path.
  const rows = [
    ['answer ok', ANSWER, 'answer', ''],
    ['refusal 20', refusal(E20), 'refused', E20],
    ['refusal 200', refusal(E200), 'refused', E200],
    ['refusal 599', refusal(E599), 'refused', E599],
    ['refusal 700', refusal(E700), 'refused', E700],
    ['not on path', NOT_ON_PATH, 'not-on-path', ''],
    ['silent empty twice', SILENT, 'lost', ''],
    ['silent relay twice', LOST, 'lost', ''],
    ['silent then refusal', [SILENT[0]].concat(refusal(E20)), 'silent-refused', E20],
    ['silent then ok', [SILENT[0]].concat(ANSWER), 'silent-answer', ''],
  ]
  for (const donePath of [true, false]) {
    for (const [label, close, kind, E] of rows) {
      const name = `v18 ${label}${donePath ? ' done' : ' failed'}`
      const run = await runVerify(donePath ? { close } : { frame: undefined, close })
      held(name, run)
      const calls = CLOSE_CALLS(run)
      for (const line of CLERKS(run)) {
        assert.equal(line.includes('--outcome failed'), !donePath, `${name}: the --outcome argument moved`)
      }
      if (kind === 'answer' || kind === 'silent-answer') {
        assert.equal(run.result.status, 'done', `${name}: ${run.result.summary}`)
        assert.equal(calls, kind === 'answer' ? 1 : 2, `${name}: close calls`)
        assert.equal(run.result.progress, true, `${name}: the close's progress rides`)
        assert.equal(run.result.next.kind, 'done', `${name}: the close's next rides`)
        if (donePath) assert.match(run.result.summary, /Verify of c-1 converged at h1 after 1 round\(s\)\./)
      } else if (kind === 'refused' || kind === 'silent-refused') {
        assert.equal(run.result.status, 'failed', `${name}: ${run.result.summary}`)
        assert.equal(calls, kind === 'silent-refused' ? 2 : 1, `${name}: close calls`)
        assert.equal(run.result.progress, false, `${name}: progress`)
        assert.equal(run.result.decisions.length, 0, `${name}: decisions`)
        assert.ok(run.result.summary.length <= 600, `${name}: summary over 600`)
        assert.ok(!/^\s/.test(run.result.summary), `${name}: leading space in the summary`)
        if (donePath) assert.ok(run.result.summary.includes(LOUD), `${name}: the loud sentence is gone`)
        const overWord = E.length + (donePath ? LOUD.length + 1 : 0) > 600
        const want = overWord ? E.slice(0, 600 - (donePath ? LOUD.length + 1 : 0)) : E
        assert.ok(run.result.summary.endsWith(want), `${name}: the error is not at the summary's end: ${run.result.summary}`)
      } else {
        assert.equal(run.result.status, 'failed', `${name}: ${run.result.summary}`)
        assert.equal(calls, 2, `${name}: close calls`)
        if (kind === 'not-on-path') {
          assert.match(run.result.summary, /vsdd_not_on_path: the session's shell snapshot failed/, `${name}: ${run.result.summary}`)
        } else {
          assert.equal(run.result.summary, 'The checkpoint did not answer for run r1; the run lock may still be held.',
            `${name}: ${run.result.summary}`)
        }
      }
    }
  }
  // One refusal whose next is the checkpoint's own empty one: every field of the
  // answer prints now (ORCH-205), so the close's next stands, not the survey's.
  // Guard this row no longer reaches, and why: the refused branch's fallback to
  // the survey's next (verify.js, 'out.next = c.next ? c.next : ...') heard a
  // close answer without a next; the close's schema requires next, so a relayed
  // refusal always carries one, a dropped next being asked twice at the relay
  // and answered by the schema's empty form. The fallback stands as defence.
  const noNext = await runVerify({ close: [{ ok: false, error: E20, status: '', progress: false, decisions: [], next: { kind: '' } }] })
  held('v18 refusal no next', noNext)
  assert.equal(noNext.result.status, 'failed', noNext.result.summary)
  assert.deepEqual(noNext.result.next, { kind: '' }, `the close's next stands: ${JSON.stringify(noNext.result.next)}`)
})

// WR-wf-verify-C1-2: the inputs the script's own table (INPUT_ROWS in verify.js) states for
// each review method, one label a row. Every dispatched review prompt carries every label of
// its method; the lint test holds the same rows to each method's `## Inputs` line.
const INPUT_LABELS = {
  'review-system': ['Tree root: ', 'Scope: ', 'Architecture: ', 'Contracts: ', 'Properties: ', 'Review rules: ', 'Account for each of: ', 'Claims to verify from the last pass: '],
  'security-review': ['Tree root: ', 'Scope: ', 'Diff patch: ', 'Story file: ', 'Contract paths (bc_paths): ', 'Review rules: ', 'Account for each of: ', 'Scanner and test output: ', 'Claims to verify from the last pass: '],
  'ui-review': ['Tree root: ', 'Lens: ui. Subject: ', 'UX files: ', 'Account for each of: ', 'env start --subject', 'Claims to verify from the last pass: '],
  'holdout-eval': ['Evaluate the hidden scenarios ', 'Scenario directory: ', 'Subject: ', 'env start --subject'],
}

test('v-table: every dispatched review prompt states each input of its method', async () => {
  // One run a shape of dispatched reviews: the adversary beside the security reviewer, the
  // product steps (UI review and an evaluator), and the arbiter.
  const reviewers = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d.patch', test_output: 'junit', evidence: 'ev',
      metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } },
    }],
  })
  held('v-table reviewers', reviewers)
  // WR-wf-verify-C1-2 (a): the security task carries the delta's patch and range...
  const secDelta = PROMPT_OF(reviewers, 'review-security-reviewer-l1-p1')
  assert.match(secDelta, /Scope: the delta\. Diff patch: \/p\/d\.patch \(range h0\.\.\.h1\)\./)
  // ...and, in full scope, that there is none of either and which commit is the reviewed one.
  const fullScope = await runVerify({
    frame: { route: 'standard', first_release: true, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', test_output: 'junit', evidence: 'ev',
      metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } },
    }],
  })
  held('v-table full scope', fullScope)
  const secFull = PROMPT_OF(fullScope, 'review-security-reviewer-l1-p1')
  assert.match(secFull, /Scope: the whole system\. Diff patch: none; commit range: none; the commit reviewed is the one named above\./)
  const product = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d.patch',
      metrics: { required: ['baseline'], needs: { security: false, ui: true }, holdout_batches: [{ scenarios: ['login'] }], base: 'h0', holdout: { seed: '', contracts: {} } },
    }],
  })
  held('v-table product steps', product)
  const arbited = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })], 'review-adversary-l1-p2': [finding({ key: 'code:r1' })] },
    rounds_used: 2,
    rulings: { 'arbitrate-l1': [{ key: 'code:r1', ruling: 'defect', reason: 'a real defect' }] },
    fixes: [{ units: [unit('S-9.90', { fixes: ['code:r1'] })] }],
  })
  held('v-table arbiter', arbited)
  const seen = new Set()
  for (const run of [reviewers, fullScope, product, arbited]) {
    for (const call of run.calls || []) {
      const method = /^Method: (\S+)\./m.exec(call.prompt || '')?.[1]
      if (!method) continue
      seen.add(method)
      const labels = INPUT_LABELS[method]
      if (!labels) continue
      for (const label of labels) {
        assert.ok((call.prompt || '').includes(label), `${call.label}: the ${method} task lacks its input: ${label}`)
      }
    }
  }
  for (const method of Object.keys(INPUT_LABELS)) {
    assert.ok(seen.has(method), `${method} was never dispatched; its rows are unproved`)
  }
  // The arbiter's own inputs (its rows are stated inline: the findings with their keys, the
  // dispute notes, the tree root).
  const arbiter = (arbited.calls || []).find((c) => c.agentType === 'vsdd-factory:architect')
  assert.ok(arbiter, 'the arbiter did not run')
  for (const label of ['Tree root: ', 'Rule on each finding: ', 'dispute note']) {
    assert.ok(arbiter.prompt.includes(label), `the arbitrate task lacks its input: ${label}`)
  }
})

test('walls: v16, walled text stays with its holders and out of every summary and command', async () => {
  const MARK = 'WV16-walled-scenario-text-marker'
  const planted = [
    { key: 'holdout:login:clause', title: MARK, severity: 'high', category: 'holdout', scope: 'system',
      owner: 'implementer', location: { path: '' }, spec_ref: '', repro: 'WV16', observed: MARK, expected: 'fine' },
    { key: 'code:walled-path', title: MARK, severity: 'high', category: 'code', scope: 'system',
      owner: 'implementer', location: { path: '.factory/specs/../holdout/WV16.md' }, spec_ref: '', repro: 'WV16', observed: MARK, expected: 'fine' },
  ]
  const gates = (sha, base) => ({
    passed: true, sha, diff_patch: '/p/d.patch',
    metrics: { required: ['baseline'], needs: {}, holdout_batches: [{ scenarios: ['login'] }], base, holdout: { seed: '', contracts: {} } },
  })
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [gates('h1', 'h0'), gates('h2', 'h1')],
    findings: { 'review-adversary-l1-p1': planted, 'review-adversary-l1-p2': [] },
    symptoms: { 'review-holdout-b1-l1-p1': [{ scenario: 'login', observed: MARK, expected: 'fine' }], 'review-holdout-b1-l1-p2': [] },
    scores: { 'review-holdout-b1-l1-p1': [score({ satisfaction: 0.3 })], 'review-holdout-b1-l1-p2': [score({ satisfaction: 0.9 })] },
    fixes: [{ units: [unit('S-9.82', { fixes: ['holdout:login:clause'] })] }],
    steps: {
      'review-holdout-b1-l1-p1': (r) => ({ ...r, summary: `the wall holds: ${MARK}` }),
    },
  })
  held('v16', run)
  assert.equal(run.error, null, String(run.error))
  // The marker reaches no agent outside HOLDERS but the spike runner: the arbiter and the clerks
  // are outside it. (A spike needs a needs_spike step; none ran here, so no spike label at all.)
  const arbiter = (run.calls || []).find((c) => c.agentType === 'vsdd-factory:architect')
  if (arbiter) assert.ok(!arbiter.prompt.includes(MARK), 'the walled text reached the arbiter')
  for (const call of run.calls || []) {
    if (call.agentType === 'vsdd-factory:clerk') {
      assert.ok(!call.prompt.includes(MARK), `the marker reached a clerk prompt (${call.label})`)
      assert.ok(!call.prompt.split('\n').pop().includes(MARK), 'the marker reached a command line')
    }
  }
  assert.ok(!run.result.summary.includes(MARK), 'the marker is in the summary')
  // The walled path's claim is stripped to key, resolution and commit: no location rides it.
  const laterReview = (run.calls || []).map((c) => c.prompt || '').find((p) => p.includes('review-adversary-l1-p2'))
  assert.ok(laterReview, 'no second review ran')
  const claimsShown = /Claims to verify from the last pass: (\[[\s\S]*?\])\./.exec(laterReview)
  assert.ok(claimsShown, 'the second review shows no claims')
  for (const claim of JSON.parse(claimsShown[1])) {
    if (claim.key === 'code:walled-path') {
      assert.ok(!('location' in claim) && !('path' in claim) && !('line_start' in claim), `the walled claim carries a location: ${JSON.stringify(claim)}`)
    }
  }
})

test('the walls plant of the measured exemption: the run under the universal stubs reaches no review', async () => {
  // The exemption's own fact (RX P1, u10 by profile): the universal profile's minimal gate answer
  // stops the run at baseline-r1 with M4, before any review step. Held here so the walls test
  // above is the exemption's and not a silent escape.
  const { runVerify: runOf } = await import('./verify_scenario.mjs')
  const run = await runOf({
    ...UNIVERSAL,
    // Answer relays with the schema's minimal usable answers: metrics without required.
    gates: [{ ok: true, gate: 'release', passed: true, sha: 'h1', metrics: { needs: {}, holdout_batches: [], base: '', holdout: {} } }],
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
  })
  held('walls plant', run)
  assert.equal(EXISTS(run, 'review-adversary-l1-p1'), false, 'the universal run reached a review; the walls exemption is wrongly claimed')
})

// ORCH-1364 r2: the loop, the verified-at answer and the waiting decisions ride
// config.frame -- the object the survey's schema names -- and the no-work sentence
// names the open decisions alone.

test('a survey whose config.frame names loop 2 at the cap runs no round (ORCH-1364)', async () => {
  // (f)(v): the landed cap case of v10, played at a later loop: no pass runs, the
  // run ends blocked at the cap, and the verdict's entry names the judged loop.
  const atCap = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'], loop: 2 },
    rounds_used: 3, limits: { rounds: 3 },
  })
  held('r2 loop 2 at cap', atCap)
  assert.equal(atCap.result.status, 'needs_human', atCap.result.summary)
  assert.deepEqual(JSON.parse(JSON.stringify(atCap.result.verdicts[0])), {
    loop: 2, outcome: 'blocked', reason: 'cap', passes: 0, rounds_used: 3, head: '', coverage_missing: [],
    blocking: [],
  })
})

test('a later loop names its review steps with its own number (ORCH-1364)', async () => {
  // (f)(v): the survey's config.frame names loop 2; the review steps carry l2, and
  // no step is numbered with loop 1. The landed step table names loop 1's steps only
  // (verify_scenario.mjs is not this pass's file): the l2 names are the point here,
  // and every other contract row is held beside them.
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'], loop: 2 },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d.patch',
      metrics: { required: ['baseline'], needs: { security: true, ui: true }, holdout_batches: [{ scenarios: ['login'] }], base: 'h0', holdout: { seed: 's', contracts: { login: ['BC-1'] } } },
    }],
  })
  const otherProblems = run.problems.filter((p) => !/step name "(review|arbitrate)[a-z0-9-]*-l2[^"]*" matches no row/.test(p))
  assert.deepEqual(otherProblems, [], `contract(run): ${otherProblems.join(' | ')}`)
  assert.equal(EXISTS(run, 'review-adversary-l2-p1'), true)
  assert.equal(EXISTS(run, 'review-adversary-l1-p1'), false, 'the run ran at loop 1')
  assert.equal(EXISTS(run, 'review-security-reviewer-l2-p1'), true)
  assert.equal(EXISTS(run, 'review-holdout-b1-l2-p1'), true)
})

test('a survey that names the loop at the answer\'s top alone runs at loop 1 (ORCH-1364 r2)', async () => {
  // (f)(v): the relay loses an answer's top key the schema does not name, so the
  // script reads the loop in config.frame and nowhere else: a top-level loop of 2
  // with no loop in config.frame runs at loop 1.
  const run = await runVerify({
    survey: (s0) => ({ ...s0, loop: 2 }),
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d.patch',
      metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } },
    }],
  })
  held('r2 top loop alone', run)
  assert.equal(EXISTS(run, 'review-adversary-l1-p1'), true)
  assert.equal(EXISTS(run, 'review-adversary-l2-p1'), false, 'the top key moved the run')
})

test('the no-work sentence names the open decisions alone (co-final-product-457-C1-2)', async () => {
  // (P2): the survey's config.frame carries verified_at and the waiting decisions;
  // the survey's own decisions key names the settled ones too. The run ends done,
  // no step runs, and the sentence names the open decision and not the settled one.
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'], verified_at: 'h1', waits: ['brief'] },
    survey: (s0) => ({ ...s0, decisions: ['brief', 'release'] }),
    close: [{ status: 'done', progress: true }],
  })
  held('r2 no-work waits', run)
  assert.equal(run.result.status, 'done', run.result.summary)
  assert.deepEqual(NAMES(run), ['survey', 'close'], `steps ran beside the no-work answer: ${JSON.stringify(NAMES(run))}`)
  assert.match(run.result.summary, /The cycle is verified at h1; brief waits\./, run.result.summary)
  assert.doesNotMatch(run.result.summary, /release/)
})

// ORCH-2298: the converged close says the advisory findings' count and highest severity, and
// nothing of any finding.
test('v-orc: the converged close says the advisory findings\' count and highest severity', async () => {
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:adv-1', repro: '' }), finding({ key: 'code:adv-2', repro: '' })] },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary,
    'Verify of c-1 converged at h1 after 1 round(s): nothing blocking; 2 advisory, the highest high.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// A finding the survey waived is neither counted nor named in the converged close.
test('v-orc-waived: a finding the survey waived is neither counted nor named', async () => {
  const run = await runVerify({
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{ passed: true, sha: 'h1', diff_patch: '/p/d.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } }],
    waived: ['code:w1'],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:w1' })] },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary, 'Verify of c-1 converged at h1 after 1 round(s).')
})
