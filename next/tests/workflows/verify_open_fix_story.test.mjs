// The verify script's open fix story (ORCH-1545, rules R1, R2 and R4): only a delivered story's
// keys are claimed fixed, with the commit that moved the head; a claim that carries no commit is
// not taken as resolved; the story is taken up again where its unit is open; the run's end names
// each story the round left undelivered. Run:
//   node --test tests/workflows/verify_open_fix_story.test.mjs
// Every stub answer is shaped by tests/workflows/verify_scenario.mjs, as verify.test.mjs plays
// them (imported, never edited).

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { runVerify, finding, score, unit } from './verify_scenario.mjs'
import { validateValue } from './harness.mjs'

// The result schema, read from the shipped prelude the script was stamped from: the same
// judgment verify.test.mjs's held() makes.
const PRELUDE = fs.readFileSync(new URL('../../workflow-lib/prelude.js', import.meta.url), 'utf8')
const resultSchemaLiteral = /const S_WORKFLOW_RESULT = (\{[\s\S]*?\n\});/.exec(PRELUDE)
assert.ok(resultSchemaLiteral, 'the prelude carries no S_WORKFLOW_RESULT to judge results by')
const WORKFLOW_RESULT = new Function(`return ${resultSchemaLiteral[1]}`)()

// The claim schema, stamped into the script from the shipped
// schemas/claim.schema.json: the contract every shown claim stands in.
const claimSchemaLiteral = /const S_CLAIM = (\{[\s\S]*?\n\});/
  .exec(fs.readFileSync(new URL('../../plugins/vsdd-factory/workflows/verify.js', import.meta.url), 'utf8'))
assert.ok(claimSchemaLiteral, 'the script carries no S_CLAIM to judge claims by')
const S_CLAIM = new Function(`return ${claimSchemaLiteral[1]}`)()

const NAMES = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
const EXISTS = (run, name) => NAMES(run).includes(name)

const held = (t, run) => {
  assert.deepEqual(run.problems, [], `contract(run): ${run.problems.join(' | ')}`)
  assert.doesNotThrow(() => validateValue(WORKFLOW_RESULT, run.result, `result of ${t}`),
    `${t}: the result is not valid against the shipped workflow-result schema`)
  assert.equal(run.result.workflow, 'verify')
  assert.ok(run.result.summary.length <= 600, `${t}: the summary is over 600`)
}

const GATES = [
  { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a' }), finding({ key: 'mut:b' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
  { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
  { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h2', holdout: { seed: '', contracts: {} } } },
]

const claimsShown = (run, pass) => {
  const prompt = (run.calls || []).map((c) => c.prompt || '').find((p) => p.includes(`review-adversary-l1-p${pass}`))
  assert.ok(prompt, `pass ${pass}'s review never ran`)
  const shown = /Claims to verify from the last pass: (\[[\s\S]*?\])\./.exec(prompt)
  assert.ok(shown, `pass ${pass}'s review shows no claims`)
  return Object.fromEntries(JSON.parse(shown[1]).map((c) => [c.key, c]))
}

const WORLD = {
  frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
  gates: GATES,
}

test('R1: only a delivered story\'s keys are claimed fixed, with its commit; the end names the undelivered', async () => {
  // Two fix stories of one round: one delivered, one whose child ends without a record (the
  // leg's world). On the base both keys were claimed fixed, the undelivered one with ''.
  const run = await runVerify({
    ...WORLD,
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('R1', run)
  assert.equal(EXISTS(run, 'baseline-r2'), true, 'one delivered story moves the head; the round goes on')
  const byKey = claimsShown(run, 2)
  assert.equal(byKey['mut:a'].resolution, 'fixed', JSON.stringify(byKey))
  assert.equal(byKey['mut:a'].commit, 'h1', `the delivered story's commit claims its key: ${JSON.stringify(byKey)}`)
  assert.equal(byKey['mut:b'].resolution, 'open', `the undelivered key is not claimed fixed: ${JSON.stringify(byKey)}`)
  assert.equal(byKey['mut:b'].commit, '', `the undelivered key claims no commit: ${JSON.stringify(byKey)}`)
  // the run's end names the story the round left undelivered
  assert.match(run.result.summary, /Not delivered: S-9\.62\./, run.result.summary)
})

test('R2: a claim that carries no commit is not taken as resolved by the script', async () => {
  // On the base the second pass's resolved claim check converged the run over the undelivered
  // story. On the mark the key stays open: the loop runs a further fix round over it and the
  // verdict's blocking carries the key when the head stops moving.
  const run = await runVerify({
    ...WORLD,
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('R2', run)
  assert.equal(EXISTS(run, 'new-fix-r2'), true, 'the undelivered key stays open: the fix round runs again')
  const verdict = run.result.verdicts[0]
  assert.ok((verdict.blocking || []).includes('mut:b'),
    `the undelivered story's key stands open in the verdict: ${JSON.stringify(verdict)}`)
  assert.match(run.result.summary, /Not delivered: S-9\.62\./, run.result.summary)
})

test('R4: the story is taken up again where its unit is open, and a delivered attempt resolves', async () => {
  // The second fix round takes the same story up; delivered, its key claims the commit and the
  // verification converges clean at the moved head, no undelivered story named.
  const run = await runVerify({
    ...WORLD,
    fixes: [
      { units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] },
      { units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'] })] },
    ],
  })
  held('R4', run)
  assert.equal(EXISTS(run, 'new-fix-r2'), true, 'the same story is taken up again')
  assert.equal(run.result.verdicts[0].outcome, 'converged', JSON.stringify(run.result.verdicts))
  assert.match(run.result.summary, /Verify of c-1 converged at h3 after 3 round\(s\)\./, run.result.summary)
  assert.doesNotMatch(run.result.summary, /Not delivered:/, run.result.summary)
  const byKey = claimsShown(run, 3)
  assert.equal(byKey['mut:b'].resolution, 'fixed', JSON.stringify(byKey))
  assert.equal(byKey['mut:b'].commit, 'h1', JSON.stringify(byKey))
})

test('R1 (a): a key no fix story was written for stays open, and the end names it', async () => {
  // One delivered story claims its key; a raised key no story was written for (new-fix's
  // 'owner <x> builds no story kind', an uncarried key, a finding that names no member) is
  // handed on open with no commit, the reviewers' default resolved is not taken, and the run
  // does not converge over it: further fix rounds run and the end names the key.
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'code:a' }), finding({ key: 'code:b' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h2', holdout: { seed: '', contracts: {} } } },
    ],
    fixes: [{ units: [unit('S-9.61', { fixes: ['code:a'] })] }],
  })
  held('R1a', run)
  const byKey = claimsShown(run, 2)
  assert.equal(byKey['code:a'].resolution, 'fixed', JSON.stringify(byKey))
  assert.equal(byKey['code:a'].commit, 'h1', JSON.stringify(byKey))
  assert.equal(byKey['code:b'].resolution, 'open', `the key no story was written for is not claimed fixed: ${JSON.stringify(byKey)}`)
  assert.equal(byKey['code:b'].commit, '', JSON.stringify(byKey))
  const verdict = run.result.verdicts[0]
  assert.notEqual(verdict.outcome, 'converged', JSON.stringify(run.result.summary))
  assert.ok((verdict.blocking || []).includes('code:b'),
    `the key stands open in the verdict: ${JSON.stringify(verdict)}`)
  assert.match(run.result.summary, /No fix story for: code:b\./, run.result.summary)
})

test('R1 (a): every claim the script shows stands in the claim schema', async () => {
  // The claims of the R1 world — one fixed with a commit, one open without — validate against
  // the shipped claim schema the script was stamped from (convergence.md's three values).
  const run = await runVerify({
    ...WORLD,
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('schema', run)
  const shown = claimsShown(run, 2)
  assert.ok(shown['mut:a'] && shown['mut:b'], JSON.stringify(Object.keys(shown)))
  for (const claim of Object.values(shown)) {
    assert.doesNotThrow(() => validateValue(S_CLAIM, claim, `claim ${claim.key}`),
      `the claim does not stand in the schema: ${JSON.stringify(claim)}`)
  }
})

test('R4 (b): the gate\'s open-story refusal at a round\'s baseline runs the fix round, the cap stops', async () => {
  // The refusal the gate's own test pins, answered at baseline-r2: no stop — the pass runs its
  // fix round over the open findings again (the story taken up where its unit is open), and the
  // cap's stop for a person ends the route.
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a' }), finding({ key: 'mut:b' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { ok: false, error: 'the cycle holds a story unit admitted and neither delivered nor descoped: story S-9.62; descope it (vsdd decide blocked.S-9.62 descope) or deliver it, then measure again' },
    ],
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('R4b', run)
  assert.equal(EXISTS(run, 'new-fix-r2'), true,
    `the open-story refusal is no stop: the fix round runs again (${run.result.summary})`)
  assert.notEqual(run.result.verdicts[0].outcome, 'converged', run.result.summary)
  assert.match(run.result.summary, /did not converge \(cap\)/, run.result.summary)
  assert.match(run.result.summary, /Not delivered: S-9\.62\./, run.result.summary)
  assert.ok((run.result.verdicts[0].blocking || []).includes('mut:b'),
    `the undelivered story's key stands open in the verdict: ${JSON.stringify(run.result.verdicts[0])}`)
})

test('R1 (b): a whole-sample holdout key its undelivered story carries stays open (T1)', async () => {
  // The confirmer's world (ORCH-1545 part (a)): a whole-sample holdout key raised by a failed
  // pass, its fix story S-9.72 written and not delivered, pass 2 above the floor. The claim
  // carries no commit, so the whole-sample spare does not apply: the measured `resolved` is not
  // taken, the key stands open in the verdict and the end names S-9.72. On `since` — the spare
  // keyed on the last word alone — the run converged over the undelivered story.
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a' }), finding({ key: 'holdout::mean' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h2', holdout: { seed: '', contracts: {} } } },
    ],
    scores: { 'review-holdout-b1-l1-p1': [score({ satisfaction: 0.95 })], 'review-holdout-b1-l1-p2': [score({ satisfaction: 0.95 })] },
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.72', { fixes: ['holdout::mean'], fail_child: true })] }],
  })
  held('T1-confirmer', run)
  const verdict = run.result.verdicts[0]
  assert.notEqual(verdict.outcome, 'converged', run.result.summary)
  assert.ok((verdict.blocking || []).includes('holdout::mean'),
    `the whole-sample key its story carries stands open: ${JSON.stringify(verdict)}`)
  assert.match(run.result.summary, /Not delivered: S-9\.72\./, run.result.summary)
})

test('R1 (b): a `code:x:mean` key its undelivered story carries stays open (T1, x08)', async () => {
  // The category is read, not the last word alone: a key that merely ends in `:mean` is no
  // whole-sample holdout claim, and its undelivered story's key is not spared the denial.
  // On `since` the run converged over the undelivered story.
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'code:x:mean' })], failures: ['one red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h2', holdout: { seed: '', contracts: {} } } },
    ],
    fixes: [{ units: [unit('S-9.63', { fixes: ['code:x:mean'], fail_child: true })] }],
  })
  held('T1-x08', run)
  const verdict = run.result.verdicts[0]
  assert.notEqual(verdict.outcome, 'converged', run.result.summary)
  assert.ok((verdict.blocking || []).includes('code:x:mean'),
    `the mean-suffixed key of no holdout stands open: ${JSON.stringify(verdict)}`)
  assert.match(run.result.summary, /not delivered: S-9\.63\./i, run.result.summary)
})

test('R1 (b): a `code:y:spread` key no story carries is named in the end (T1, x09)', async () => {
  // No fix story was written for the key: it is no whole-sample holdout claim (the category is
  // read), so the storyless naming names it — and its claimless `resolved` is not taken. On
  // `since` the key was spared both: the run converged and named nothing.
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'code:a' }), finding({ key: 'code:y:spread' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h2', holdout: { seed: '', contracts: {} } } },
    ],
    fixes: [{ units: [unit('S-9.61', { fixes: ['code:a'] })] }],
  })
  held('T1-x09', run)
  const verdict = run.result.verdicts[0]
  assert.notEqual(verdict.outcome, 'converged', run.result.summary)
  assert.ok((verdict.blocking || []).includes('code:y:spread'),
    `the spread-suffixed key of no holdout stands open: ${JSON.stringify(verdict)}`)
  assert.match(run.result.summary, /No fix story for: code:y:spread\./, run.result.summary)
})

test('R4 (b): a refusal that names another run\'s story stops the run, whole (T2, x11)', async () => {
  // The open-story refusal is the round's fix order only where every story it names stands in
  // this run's own undelivered list; a refusal that names another run's story (S-7.01) is the
  // run's end, whole, with the tail's names after it — behind a full stop, where the refusal's
  // sentence has none. On `since` the refusal ran the fix rounds to the cap and S-7.01 was
  // named nowhere.
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a' }), finding({ key: 'mut:b' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { ok: false, error: 'the cycle holds a story unit admitted and neither delivered nor descoped: story S-7.01; descope it (vsdd decide blocked.S-7.01 descope) or deliver it, then measure again' },
    ],
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('T2-x11', run)
  assert.equal(EXISTS(run, 'new-fix-r2'), false,
    `another run's story is no fix order of this run's: the run stops (${run.result.summary})`)
  assert.match(run.result.summary, /story S-7\.01;/, run.result.summary)
  assert.match(run.result.summary, /then measure again\. Not delivered: S-9\.62\./,
    `the tail joins behind a full stop where the stop sentence has none: ${run.result.summary}`)
  assert.doesNotMatch(run.result.summary, /did not converge \(cap\)/, run.result.summary)
})

test('R4 (b): the gate\'s sentence with two open stories reads both, and a foreign story still stops the run (T2)', async () => {
  // The gate's real words with two open stories — the shipped gate joins the stories with ', '
  // (the round's ruled test reads the shipped script's own regex against the sentence GR.measure
  // raises), this run's own undelivered story named first, another run's second. The reading
  // yields BOTH ids, so the refusal is no fix order of this run's: it stops the run, whole. On
  // the round's bare-space join the second `story` stood behind no separator, the reading saw
  // the first id alone, and the run took the refusal for its fix order, with S-7.01 named
  // nowhere.
  const refusal = 'the cycle holds a story unit admitted and neither delivered nor descoped: '
    + 'story S-9.62; descope it (vsdd decide blocked.S-9.62 descope) or deliver it, '
    + 'story S-7.01; descope it (vsdd decide blocked.S-7.01 descope) or deliver it, then measure again'
  const run = await runVerify({
    ...WORLD,
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:a' }), finding({ key: 'mut:b' })], failures: ['two red'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { ok: false, error: refusal },
    ],
    fixes: [{ units: [unit('S-9.61', { fixes: ['mut:a'] }), unit('S-9.62', { fixes: ['mut:b'], fail_child: true })] }],
  })
  held('T2-two-named', run)
  assert.equal(EXISTS(run, 'new-fix-r2'), false,
    `a refusal that names another run's story is no fix order: the run stops (${run.result.summary})`)
  assert.equal(run.result.summary, `${refusal}. Not delivered: S-9.62.`,
    `the refusal stands whole, the tail behind its full stop: ${run.result.summary}`)
})

test('R4 (b): a refusal with nothing undelivered ends as the refusal, byte for byte (r2-C1-1)', async () => {
  // The full stop joins the tail only where a tail is joined: with nothing undelivered the
  // run's end is the refusal's sentence and nothing else. On the mark a full stop was added to
  // the sentence that has none.
  const refusal = 'the cycle holds a story unit admitted and neither delivered nor descoped: '
    + 'story S-7.01; descope it (vsdd decide blocked.S-7.01 descope) or deliver it, then measure again'
  const run = await runVerify({
    ...WORLD,
    gates: [
      { ok: false, error: refusal },
    ],
  })
  held('C1-1', run)
  assert.equal(run.result.summary, refusal,
    `the end adds nothing to a stop sentence with an empty tail: ${run.result.summary}`)
})
