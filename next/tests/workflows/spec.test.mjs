// The spec workflow's own tests (plan wf-spec.md 7): every path of 3.2 and the step table of
// 3.3, one scenario at a time through the shipped file. Run: node --test tests/workflows/spec.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'

import { runSpec, SCENARIOS, scenarioNames, contract, AMENDMENT, finding, UX_ITEM } from './spec_scenario.mjs'

// The result every path returns: the shape of 3.2.
const assertShape = (run, { closed = false } = {}) => {
  assert.equal(run.error, null, String(run.error && (run.error.message || run.error)))
  const r = run.result
  assert.equal(r.workflow, 'spec')
  assert.equal(r.subject, '')
  assert.ok(['done', 'partial', 'needs_human', 'blocked', 'failed'].includes(r.status), `status ${r.status}`)
  assert.equal(typeof r.summary, 'string')
  assert.ok(Array.isArray(r.verdicts))
  assert.ok(Number.isInteger(r.counts.agents) && Number.isInteger(r.counts.spikes))
  if (closed) {
    assert.ok('progress' in r && 'decisions' in r && 'next' in r, 'a closed result carries progress, decisions and next')
  }
  return r
}

const verdicts = (run) => run.result.verdicts
const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])

// Every result path closes through the checkpoint: --outcome failed on a failed run, never
// otherwise (R2/R3; WF wf-spec-7).
const assertCloseForm = (run, r) => {
  const closes = (run.calls || []).filter((c) => /checkpoint spec/.test(c.prompt || ''))
  const line = (closes[closes.length - 1] || {}).prompt ? closes[closes.length - 1].prompt.split('\n').pop() : ''
  if (!line) {
    // R1 fails before any agent runs, and R2 ends with no run id when the survey opened
    // nothing: either way no close is held, the lock is the survey's.
    assert.ok(r.status === 'blocked' || run.calls.length === 0, `${r.status}: the run closed with no close call but made calls`)
    return
  }
  assert.match(line, /^vsdd (-C \S+ )?checkpoint spec --run r1( --outcome failed)? --json$/, `the close form: ${line}`)
  // A failed run whose close answered carries --outcome failed; a close that printed nothing
  // twice left the run failed without an answer, whatever word the close was issued with.
  if (r.status === 'failed' && 'progress' in r) assert.match(line, /--outcome failed/, 'a failed run closed without --outcome failed')
  else assert.ok(!line.includes('--outcome'), `a ${r.status} run closed with --outcome failed`)
}

// ---------------------------------------------------------------- row 1: the fresh path

test('path::fresh: every step of 3.3 in order, closed, needs_human from the checkpoint', async () => {
  // The profile's product has one external service and no reference, so both
  // assessment steps of 3.3 run on the lists the architecture returns.
  const sc = {
    ...SCENARIOS.ui,
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
    steps: { architecture: (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] }, clones_required: ['svc'], port_candidates: ['ref'] } }) },
  }
  const run = await runSpec({ ...sc, args: { guidance: 'g', sources: 'docs/prd.md' } })
  const r = assertShape(run, { closed: true })
  assert.equal(r.status, 'needs_human')
  const names = namesOf(run)
  const uniq = (xs) => [...new Set(xs)]
  const order = uniq(names.filter(Boolean))
  // Every step of 3.3 ran, in the plan's order: the stages and, inside one, the steps.
  const expected = ['survey', 'intake', 'intake-retry1', 'domain', 'contracts', 'architecture', 'properties',
    'assessments', 'assessments-clones', 'scenarios', 'ux-spec', 'ux-design-system', 'ux',
    'checks', 'review-architecture-l1-p1', 'review-product-l1-p1', 'close']
  assert.ok(!order.includes('review-ui-l1-p1'), 'no ui-reviewer with no ux items')
  for (const name of expected) assert.ok(order.includes(name), `the fresh run never ran ${name}`)
  assert.ok(order.indexOf('domain') < order.indexOf('contracts'), 'domain before contracts')
  assert.ok(order.indexOf('contracts') < order.indexOf('architecture'), 'contracts before architecture')
  assert.ok(order.indexOf('architecture') < order.indexOf('assessments'), 'architecture before the parallel three')
  assert.ok(order.indexOf('checks') < order.indexOf('review-product-l1-p1'), 'checks before the review')
  assert.ok(order.indexOf('review-product-l1-p1') < order.indexOf('close'), 'the review precedes the close')
  assert.equal(order[order.length - 1], 'close', 'the close is last')
  // The research directory rides the domain and contracts prompts (3.3).
  for (const name of ['domain', 'contracts']) {
    const call = run.calls.find((c) => (c.label || '').includes(` · ${name} `))
    assert.ok(call, `${name} never ran`)
    assert.match(call.prompt, /Research directory: \.factory\/research\./, `${name} lost the research directory`)
  }
  // The ui stage ran its three steps: the survey said the product has a UI.
  assert.ok(order.includes('ux-spec') && order.includes('ux'), 'the ux steps ran')
  assert.deepEqual(JSON.parse(JSON.stringify(verdicts(run).map((v) => v.loop))), ['specification', 'scenarios'])
  assert.equal(contract(run).length, 0, `contract: ${contract(run).join('; ')}`)
  assertCloseForm(run, r)
})

test('path::no_ui: without a UI no ux step runs and no ui-reviewer is dispatched', async () => {
  const run = await runSpec(SCENARIOS.noUi)
  assertShape(run, { closed: true })
  const names = (run.calls || []).map((c) => c.label || '')
  assert.ok(!names.some((n) => /· ux/.test(n)), 'the ux step ran without a UI')
  assert.ok(!names.some((n) => /review-ui/.test(n)), 'the ui-reviewer ran without ux items')
  assert.equal(contract(run).length, 0)
})

test('contract: on every scenario the calls match the step table', async () => {
  for (const name of scenarioNames()) {
    const run = await runSpec(SCENARIOS[name])
    assert.equal(run.error, null, `${name}: ${run.error}`)
    const problems = contract(run)
    assert.equal(problems.length, 0, `${name}: ${problems.join('; ')}`)
  }
})

// ---------------------------------------------------------------- 3.1 and R1: the arguments

test('args::forms: the typed word and the object give one run either way', async () => {
  const typed = await runSpec(SCENARIOS.typedForms)
  const object = await runSpec(SCENARIOS.objectForms)
  assert.equal(typed.error, null, String(typed.error))
  assert.equal(object.error, null, String(object.error))
  const surveyOf = (run) => run.calls.find((c) => (c.prompt || '').includes('vsdd survey spec'))
  const line = (run) => surveyOf(run).prompt.split('\n').pop()
  assert.equal(line(typed), line(object), 'the two forms give different survey commands')
  assert.match(line(typed), /--guidance-uri tighten%20the%20latency%20contracts /)
  assert.match(line(typed), / --wait 540 --json$/)
  assert.equal(contract(typed).length, 0)
})

test('args::refused: a bad argument fails the run naming it, with no agent dispatched', async () => {
  for (const args of [
    { only: 'nope' },
    { sources: [] },
    { sources: [''] },
    { sources: Array.from({ length: 21 }, (_, i) => `d${i}.md`) },
    { sources: [42] },
    { sources: ['x'.repeat(401)] },
    { variant: '-C oops' },
    { repo: '../x' },
  ]) {
    const run = await runSpec({ args: { guidance: 'g', ...args } })
    assert.equal(run.error, null, String(run.error))
    assert.equal(run.result.status, 'failed', `${JSON.stringify(args)} did not fail`)
    assert.ok(run.result.summary.length > 0, `${JSON.stringify(args)}: the refusal names nothing`)
    assert.ok(run.calls.length === 0, `${JSON.stringify(args)}: an agent ran (${run.calls.length})`)
    assert.ok('counts' in run.result && 'verdicts' in run.result, 'dropped counts or verdicts on R1')
  }
})

// ---------------------------------------------------------------- intake covers (3.4)

test('intake::covers: accepted names skip their stage; out-of-scope and malformed ones are logged and ignored', async () => {
  const run = await runSpec({ ...SCENARIOS.overClaim, args: { sources: 'docs/one.md', guidance: 'g' } })
  assert.equal(run.error, null, String(run.error))
  const names = namesOf(run)
  // The product-owner claimed ux: ignored, so the ux stage would run for a UI product; the
  // architect's claims ../x and 3 are ignored too. With ui false the ux stage rests on todo().
  assert.equal(contract(run).length, 0)
  assert.ok(names.includes('intake') && names.includes('intake-retry1'), 'both intake steps ran')
  const logged = (run.logs || []).join('\n')
  assert.match(logged, /ux/, 'the out-of-scope claim was not logged')
  assert.match(logged, /\.\.\/x/, 'the malformed claim was not logged')
  // The covered domains: domain and contracts from the product-owner, architecture (+properties)
  // and assessments from the architect - none of those steps run again.
  const run2 = await runSpec({ ...SCENARIOS.covered, close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] })
  const names2 = namesOf(run2)
  assert.ok(!names2.includes('domain'), 'a covered stage ran again')
  assert.ok(!names2.includes('contracts'), 'a covered stage ran again')
  assert.ok(!names2.includes('architecture'), 'a covered stage ran again')

  assert.ok(names2.includes('scenarios-check'), 'the uncovered scenario loop recovered its scen')
})

// ---------------------------------------------------------------- row 4: resume and only

test('resume::done: only stages not done run; the revise note rides every non-clerk prompt', async () => {
  const run = await runSpec(SCENARIOS.resumeDone)
  assertShape(run, { closed: true })
  const names = namesOf(run)
  for (const done of ['domain', 'contracts', 'architecture', 'properties', 'scenarios']) {
    assert.ok(!names.includes(done), `the done stage ${done} ran again`)
  }
  assert.ok(names.includes('checks'), 'the checks stage ran')
  // revise-note scenarios: the note rides every non-clerk prompt.
  const noteRun = await runSpec(SCENARIOS.reviseReview)
  const clerk = 'vsdd-factory:clerk'
  for (const call of noteRun.calls) {
    if (call.agentType === clerk) continue
    assert.match(call.prompt, /Direction from the person: tighten the contracts/, `${call.label}: the revise note is missing`)
  }
})

test('resume::pairs: a kill between two steps of one stage resumes at the second (D2)', async () => {
  // Architecture done, properties not: properties runs alone.
  const props = await runSpec(SCENARIOS.resumeProps)
  let names = namesOf(props)
  assert.ok(!names.includes('architecture'), 'the done architecture ran again')
  assert.ok(names.includes('properties'), 'properties never ran on a resume after architecture')
  // The assessments' first step done: the second runs, named assessments.
  const assess = await runSpec(SCENARIOS.resumeAssessments)
  names = namesOf(assess)
  assert.ok(!names.includes('assessments-clones'), 'the done clone assessment ran again')
  assert.ok(names.includes('assessments'), 'the port assessment did not resume')
  // The ux spec done: the design system and the variants run, the spec does not.
  const ux = await runSpec(SCENARIOS.resumeUx)
  names = namesOf(ux)
  assert.ok(!names.includes('ux-spec'), 'the done ux-spec ran again')
  assert.ok(names.includes('ux-design-system') && names.includes('ux'), 'the remaining ux steps ran')
  for (const run of [props, assess, ux]) assert.equal(contract(run).length, 0, contract(run).join('; '))
})

test('resume::revise and only::examples: only runs exactly the named stages, done or not; review runs checks first', async () => {
  // only=domain: one planner step, no checks, no review.
  const dom = await runSpec(SCENARIOS.onlyDomain)
  let names = namesOf(dom)
  assert.deepEqual(names.filter((n) => !['close', 'survey'].includes(n)), ['domain'])
  // only=review: the check runs first, then the loops; done stages would run too (D1).
  const rev = await runSpec(SCENARIOS.onlyReview)
  names = namesOf(rev)
  assert.ok(!names.includes('domain'), 'only runs exactly the named stages (D1)')
  assert.ok(names.indexOf('checks') < names.indexOf('review-product-l1-p1'), 'naming review runs checks first')
})

// ---------------------------------------------------------------- feasibility (3.4, D8)

test('feas::examples: the four shapes of the feasibility stage', async () => {
  // ok false: the product-owner revises, then the architect judges; still not ok: two rounds, the run goes on.
  const notOk = await runSpec(SCENARIOS.feasNotOk)
  assertShape(notOk, { closed: true })
  let names = namesOf(notOk)
  assert.ok(names.includes('feasibility-contracts-r1') && names.includes('feasibility-contracts-r2'), 'the two revise rounds ran')
  assert.ok(names.includes('feasibility') && names.includes('feasibility-retry1'), 'the architect judged between the rounds')
  assert.ok(!names.includes('feasibility-contracts-r3'), 'a third round ran')
  assert.ok(names.includes('checks'), 'the run went on after two infeasible rounds')
  // ok after round 1.
  const okLater = await runSpec(SCENARIOS.feasOkRound1)
  names = namesOf(okLater)
  assert.ok(names.includes('feasibility-contracts-r1'), 'round 1 ran')
  assert.ok(!names.includes('feasibility-contracts-r2'), 'round 2 ran after the judgement said ok')
  // None in hand and the stage named: the architect judges first, and no judgement is R6.
  const named = await runSpec(SCENARIOS.feasNamed)
  names = (named.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
  assert.equal(names.filter((n) => n === 'feasibility').length, 1, 'the architect judges first when none is in hand')
  assert.ok(!names.includes('feasibility-contracts-r1'), 'no revise before a judgement is in hand')
  assert.match(named.result.summary, /feasibility judgement/)
  // None at all: R6 with M2.
  const none = await runSpec(SCENARIOS.feasNone)
  const r = assertShape(none, { closed: true })
  assert.match(r.summary, /feasibility judgement/)
  assertCloseForm(none, r)
})

test('feas::absent_is_not_ok: a fresh run with no judgement asks the architect, then R6 (D8)', async () => {
  // A fresh run whose architecture returned no data.feasibility: the architect judges first.
  const fresh = await runSpec(SCENARIOS.feasFreshNone)
  let names = namesOf(fresh)
  assert.ok(names.includes('feasibility'), 'the architect never judged on a fresh run')
  assert.ok(!names.includes('feasibility-contracts-r1'), 'no revise before a judgement is in hand')
  const r = assertShape(fresh, { closed: true })
  assert.equal(r.status, 'blocked')
  assert.match(r.summary, /feasibility judgement/)
  // only=feasibility alone: the architect judges first, no architecture step runs.
  const only = await runSpec(SCENARIOS.onlyFeas)
  names = namesOf(only)
  assert.ok(names.includes('feasibility'), 'only=feasibility ran no step at all')
  assert.ok(!names.includes('architecture'), 'only=feasibility ran the architecture')
  // A wrongly typed judgement counts as none, whichever limb is mistyped: the architect
  // judges first, no revise round opens, and no judgement is R6 (D13; WS-5/B7). The
  // architecture's own data is typed by the step's data schema now (ORCH-204), so the
  // wrongly typed judgement rides the judging step's answer, which carries no schema.
  const shapes = [
    ['a word', 'nope'],
    ['ok no boolean', { ok: 'yes', issues: [] }],
    ['issues no array', { ok: false, issues: 'x' }],
  ]
  for (const [what, feas] of shapes) {
    const wrong = await runSpec({
      steps: {
        architecture: (r) => ({ ...r, data: { clones_required: [], port_candidates: [] } }),
        feasibility: (r) => ({ ...r, data: { feasibility: feas } }),
      },
      close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
    })
    const wnames = namesOf(wrong)
    assert.equal(wnames.filter((n) => n === 'feasibility').length, 1, `${what}: the architect judged once, not "a wrong-typed judgement read as none"`)
    assert.equal(wnames.indexOf('feasibility-contracts-r1'), -1, `${what}: a revise round opened before a judgement was in hand`)
    assert.equal(wnames.indexOf('feasibility-retry1'), -1, `${what}: a second judging round ran`)
    assert.match(wrong.result.summary, /feasibility judgement/, `${what}: the run did not end on R6`)
    assert.equal(wrong.result.status, 'blocked', `${what}: R6 is blocked`)
  }
})

// ---------------------------------------------------------------- assessments; the ux decision

test('assess::examples: the lists decide which assessment steps run; the last one is named assessments', async () => {
  const namesOf = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
  const none = await runSpec(SCENARIOS.assessNone)
  assert.ok(!namesOf(none).some((n) => n.startsWith('assessments')), 'both lists empty: no step')
  const clones = await runSpec(SCENARIOS.assessClonesOnly)
  assert.deepEqual(namesOf(clones).filter((n) => n.startsWith('assessments')), ['assessments'], 'clones only: one step, named assessments')
  const both = await runSpec(SCENARIOS.assessBoth)
  assert.deepEqual(namesOf(both).filter((n) => n.startsWith('assessments')), ['assessments-clones', 'assessments'], 'both lists: two steps')
  // The task asks for the two lists ALWAYS, the empty list an answer (ORCH-204):
  // never again 'when the product has external services or a reference implementation'.
  const archCall = (both.calls || []).find((c) => (c.label || '').includes(' · architecture '))
  assert.match(archCall.prompt, /return data\.clones_required and data\.port_candidates ALWAYS, an empty list/,
    'the architecture task asks for the lists always')
  // The architecture step's data schema requires the lists (ORCH-204): the
  // platform's validation refuses a canned result without them, and the run
  // stops on the refusal that names the list. The script's own tolerance for
  // a stored record that holds no list is held by the resume rows below.
  const absent = await runSpec(SCENARIOS.assessAbsent)
  assert.match(`${absent.error && absent.error.message} ${absent.result && absent.result.summary}`, /clones_required/, 'an architecture result without the lists is refused, the list named')
  // A resumed run reads the stored lists from the frame (D5).
  const stored = await runSpec(SCENARIOS.assessResumeNone)
  assert.equal(namesOf(stored).filter((n) => n.startsWith('assessments')).length, 0, 'stored empty lists: no assessment step')
  const storedCloned = await runSpec(SCENARIOS.assessResumeCloned)
  assert.deepEqual(namesOf(storedCloned).filter((n) => n.startsWith('assessments')), ['assessments'], 'a stored list of one: its step runs')
  // A stored record that holds no list is the not-established form: the steps
  // run, told to establish the answer, never handed a missing input.
  const establish = await runSpec(SCENARIOS.assessEstablish)
  assert.equal(namesOf(establish).filter((n) => n.startsWith('assessments')).length, 2, 'no stored list: both steps run')
  for (const call of (establish.calls || []).filter((c) => / · assessments/.test(c.label || ''))) {
    assert.match(call.prompt, /establish it from the architecture and the brief/, 'the establishing words reach the step')
    assert.ok(!call.prompt.includes('not in hand'), 'no task types the missing-input words')
    assert.ok(!call.prompt.includes('undefined'), 'no task types the word undefined')
  }
  assert.equal(establish.result.status, 'done', 'a stored record without lists does not block the run')
})

test('assess::resume feasibility: a stored judgement is an earlier run\'s word (D8)', async () => {
  // The frame carries the stored architecture's whole data, but only the two
  // lists ride: a feasibility judgement in hand is the run that wrote the
  // architecture's, so this run's stage settles by itself (D8) and opens only
  // when a person names it.
  const resumed = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
  // A stored judgement that is not ok, and nothing named: no round opens.
  const settled = await runSpec(SCENARIOS.feasResumeNotOk)
  assert.equal(resumed(settled).filter((n) => n.startsWith('feasibility')).length, 0,
    'a stored not-ok judgement opens no feasibility round by itself')
  // A stored ok judgement, the stage named by only: the architect judges again.
  const only = await runSpec(SCENARIOS.feasResumeOnly)
  assert.ok(resumed(only).includes('feasibility'), 'only=feasibility runs the stage despite a stored ok judgement')
  // ... and the stage named by revise stage=: the same.
  const revise = await runSpec(SCENARIOS.feasResumeRevise)
  assert.ok(resumed(revise).includes('feasibility'), 'revise stage=feasibility runs the stage despite a stored ok judgement')
})

test('ux::frame: true runs three steps, false none, no boolean blocks after domain ran', async () => {
  const yes = await runSpec(SCENARIOS.uxTrue)
  let names = namesOf(yes)
  assert.ok(names.includes('ux-spec') && names.includes('ux-design-system') && names.includes('ux'), 'three ux steps for ui true')
  const absent = await runSpec({ ...SCENARIOS.uxFramesAbsent, close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] })
  const r = assertShape(absent, { closed: true })
  assert.equal(r.status, 'blocked')
  assert.match(r.summary, /UI \(config\.frame\.ui\)/)
  names = namesOf(absent)
  assert.ok(names.includes('domain'), 'R7 comes after domain ran')
  assert.ok(!names.includes('ux-spec'), 'no ux step ran')
})

test('ux::paths: the ux step is told the paths ux-spec wrote, else every screen (3.3)', async () => {
  const wrote = await runSpec({
    ...SCENARIOS.uxTrue,
    steps: { 'ux-spec': (r) => ({ ...r, artifacts: ['.factory/specs/ux/overview.md', '.factory/specs/ux/S-1.md'] }) },
  })
  const uxCall = wrote.calls.find((c) => (c.label || '').includes(' · ux '))
  assert.match(uxCall.prompt, /the paths the ux specification wrote: \.factory\/specs\/ux\/overview\.md, \.factory\/specs\/ux\/S-1\.md\./)
  const bare = await runSpec(SCENARIOS.uxTrue)
  const bareCall = bare.calls.find((c) => (c.label || '').includes(' · ux '))
  assert.match(bareCall.prompt, /every screen under \.factory\/specs\/ux\./)
})

// ---------------------------------------------------------------- the checks stage (3.4)

test('checks::examples: passes, fix rounds, the bound, and ok false', async () => {
  const once = await runSpec(SCENARIOS.fresh)
  let names = namesOf(once)
  assert.equal(names.filter((n) => /^checks(-\d+)?$/.test(n)).length, 1, 'a passing check asks the clerk once')
  const fixedOnce = await runSpec(SCENARIOS.checksFixOnce)
  names = namesOf(fixedOnce)
  assert.ok(names.includes('checks-fix-requirements-r1'), 'the routed fix step ran')
  assert.ok(names.includes('checks-2'), 'the clerk measured again after the fixes')
  assert.ok(!names.includes('checks-3'), 'no third clerk when the check passes')
  // A third failure: R8.
  const three = await runSpec(SCENARIOS.checksFailsThree)
  const r = assertShape(three, { closed: true })
  assert.equal(r.status, 'blocked')
  assert.match(r.summary, /f3/)
  const clerkChecks = (three.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
  assert.equal(clerkChecks.filter((n) => /^checks(-\d+)?$/.test(n)).length, 3, 'exactly three clerks')
  assert.ok(!clerkChecks.includes('checks-4'), 'the third failure ends the stage: no fourth clerk')
  // ok false: R8 with the gate's error.
  const okFalse = await runSpec(SCENARIOS.checksOkFalse)
  assert.equal(okFalse.result.status, 'blocked')
  assert.match(okFalse.result.summary, /corrupt/)
  // A passing check without metrics.items: M1, loud.
  const noItems = await runSpec(SCENARIOS.checksNoItems)
  assert.equal(noItems.result.status, 'blocked')
  assert.match(noItems.result.summary, /metrics\.items/)
  assertCloseForm(noItems, noItems.result)
})

test('checks::names_nothing: a check that neither passes nor names anything is R8, never adopted (WF wf-spec-11)', async () => {
  const run = await runSpec(SCENARIOS.checksPrintsNothing)
  const r = assertShape(run, { closed: true })
  assert.equal(r.status, 'blocked')
  assert.match(r.summary, /metrics\.items/)
  const names = namesOf(run)
  assert.ok(!names.some((n) => /review-/.test(n || '')), 'the review ran on an unnamed check')
  assert.equal(names.filter((n) => /^checks(-\d+)?$/.test(n || '')).length, 1, 'the printed-nothing shape is not asked twice')
  assertCloseForm(run, r)
})

test('checks::walled: the walled count routes to the product-owner inside the two-round bound (WF wf-spec-3)', async () => {
  const run = await runSpec(SCENARIOS.checksWalled)
  assertShape(run, { closed: true })
  const names = namesOf(run)
  assert.ok(names.includes('checks-fix-holdout-scenarios-r1'), 'the walled fix step never ran')
  assert.ok(names.includes('checks-2'), 'the clerk measured again after the walled fix')
  assert.ok(!names.includes('checks-3'), 'the second measure passed')
  const fix = run.calls.find((c) => (c.label || '').includes(' · checks-fix-holdout-scenarios-r1 '))
  assert.match(fix.prompt, /holds 1 findings inside the holdout wall/)
  assert.match(fix.prompt, /vsdd gate spec --only scenarios/)
  assert.ok(run.result.status !== 'failed')
})

test('checks::walled_and_held: the walled count joins the first row’s group, one step carries both (WF wf-spec-C1-2)', async () => {
  const run = await runSpec(SCENARIOS.checksWalledAndHeld)
  assertShape(run, { closed: true })
  const fixes = run.calls.filter((c) => (c.label || '').includes(' · checks-fix-holdout-scenarios-r1 '))
  assert.equal(fixes.length, 1, `the walled count split the round into ${fixes.length} steps of one name`)
  assert.match(fixes[0].prompt, /holds 1 findings inside the holdout wall/, 'the merged step lost the wall count')
  assert.match(fixes[0].prompt, /1 findings are inside the holdout wall/, 'the merged step lost the wall line')
  assert.match(fixes[0].prompt, /HELD-1-marker/, 'the merged step lost the held finding')
})

test('checks::recheck_and_parts: a blind re-check and an empty part list each stop the loops (WF wf-spec-11)', async () => {
  // A not-passed re-check that names nothing — no finding, no failure, no walled count —
  // is R9 with M1, and no second pass adopts it.
  const blind = await runSpec(SCENARIOS.recheckNamesNothing)
  const br = assertShape(blind, { closed: true })
  assert.equal(br.status, 'blocked')
  assert.match(br.summary, /metrics\.items/)
  const bnames = namesOf(blind)
  assert.ok(bnames.includes('checks-l1-p1'), 'the re-check never ran')
  assert.ok(!bnames.some((n) => /-p2$/.test(n || '')), 'a second pass ran on a re-check that named nothing')
  assert.notEqual(verdicts(blind)[0].outcome, 'converged', 'the loop converged on a re-check that named nothing')
  // A passing check with every specification part's items empty dispatches no reviewer:
  // blocked with M1, and no review call of either loop.
  const noParts = await runSpec(SCENARIOS.reviewNoParts)
  const nr = assertShape(noParts, { closed: true })
  assert.equal(nr.status, 'blocked')
  assert.match(nr.summary, /metrics\.items/)
  const nnames = namesOf(noParts)
  assert.ok(!nnames.some((n) => /review-/.test(n || '')), 'a reviewer ran on an all-empty item list')
  assert.notEqual(verdicts(noParts)[0].outcome, 'converged', 'the specification loop converged with no reviewer')
  assert.equal(verdicts(noParts)[0].loop, 'specification', 'the scenario loop ran')
})

// ---------------------------------------------------------------- routing (3.5)

test('route::owner and ::method: each row routes by the place, the owner is the part\'s, held goes first', async () => {
  const run = await runSpec(SCENARIOS.routed)
  assertShape(run, { closed: true })
  const promptOf = (name) => (run.calls || []).find((c) => (c.label || '').includes(` · ${name} `))?.prompt || ''
  // The architecture finding routes to the architect, method architecture.
  assert.match(promptOf('checks-fix-architecture-r1'), /A-1\.md/)
  // The held finding (research/) goes to the product-owner under the first row's method.
  assert.match(promptOf('checks-fix-holdout-scenarios-r1'), /research\/2026-11-01-notes\.md/)
  // The finding with no path is held too: the product-owner alone; and an ux-designer owner
  // with no path: no planner owns it - the first matching row, which is held's row.
  const poPrompt = promptOf('checks-fix-holdout-scenarios-r1')
  assert.match(poPrompt, /noPath/)
  // The ux-designer's owned path routes to the ux-designer.
  assert.equal(contract(run).length, 0)
})

// The unit's wall test (universal test 10 reads it by name: a top-level test( whose literal
// name begins "walls"). It holds what holdWalls holds: the walled finding's text stands in
// the prompt and label of no agent call but the holders' (the product-owner and the
// scenario-reviewer, the unit's plan 3.5) - no relay to the clerk, no fix task of another
// agent - and every claim a later pass carries is a key, a resolution, a commit and a place,
// never a title, note or observed text.
test('walls::prompts: the marker reaches only the product-owner and the scenario-reviewer; held claims reach no adversary', async () => {
  const run = await runSpec(SCENARIOS.walled)
  assertShape(run, { closed: true })
  const MARKER = 'HS-007-marker'
  const holders = ['vsdd-factory:product-owner', 'vsdd-factory:scenario-reviewer']
  // The holder's side: the walled finding rides the first row's holdout fixer, a
  // product-owner prompt; its label stays clean (the prompt may carry the finding, the
  // label never may - holdWalls's shape for the one caller that may read holdout).
  const holder = run.calls.find((c) => (c.label || '').includes(' · fix-holdout-scenarios-l1-p1 '))
  assert.ok(holder && holders.includes(holder.agentType), `the holdout fixer of the first round never ran: ${namesOf(run).join(', ')}`)
  assert.ok(
    (holder.prompt || '').includes(MARKER),
    `the walled finding never reached its holder's prompt (fix-holdout-scenarios-l1-p1): ${(holder.prompt || '').slice(0, 240)}`,
  )
  assert.ok(!holder.label.includes(MARKER), 'the holdout fixer label carries the marker')
  // The wall's side: no other call's prompt carries the marker - no relay to the clerk, no
  // fix task of another agent - and no label at all does. (A spike's question is its
  // holder's prompt by the prelude's own rule; the walled run asks no spike.)
  for (const call of run.calls) {
    if (holders.includes(call.agentType) || call.agentType === 'vsdd-factory:spike-runner') continue
    const prompt = call.prompt || ''
    assert.ok(
      !prompt.includes(MARKER),
      `${call.label} (${call.agentType}): a non-holder's prompt carries walled text: ${prompt.slice(0, 200)}`,
    )
  }
  for (const call of run.calls) {
    assert.ok(!(call.label || '').includes(MARKER), `${call.label}: the label carries the marker`)
  }
  // Every claim a later pass's prompt carries holds only the members the prelude gives a
  // claim: the key, its resolution, the commit, the place - no title, note or observed text.
  const withClaims = run.calls.filter((c) => (c.prompt || '').includes('"resolution"'))
  assert.ok(withClaims.length >= 1, 'no claim was ever passed')
  for (const c of withClaims) {
    const prompt = c.prompt || ''
    const claim = /Claims to verify from the last pass: [^\n]*/.exec(prompt)?.[0] || ''
    assert.ok(
      !prompt.includes('"title"') && !prompt.includes('"note"') && !prompt.includes('"observed"'),
      `${c.label}: the claim carries text: ${claim.slice(0, 220)}`,
    )
  }
  // Every adversary prompt's claims are free of the held finding's claim, but for the
  // raiser's own: a claim is a key and a resolution, and the raiser saw the finding.
  const adversarial = run.calls.filter((c) => c.agentType === 'vsdd-factory:adversary')
  assert.ok(adversarial.length >= 2, 'the adversary ran at least two passes')
  const raisers = adversarial.filter((c) => (c.prompt || "").includes('code:specs:m1') && (c.prompt || "").includes('"resolution"'))
  assert.ok(raisers.length >= 1, 'the raiser did not re-verify its own held claim')
  const otherAdversaries = adversarial.filter((c) => !raisers.includes(c) && /-p2|-p3/.test(c.label || ''))
  for (const c of otherAdversaries) {
    assert.ok(!(c.prompt || "").includes('code:specs:m1'), `a non-raiser adversary got a held claim: ${c.label}`)
  }
  // The architecture adversary raises nothing (the walled scenario's product adversary
  // does): its pass-2 prompt carries no held claim's claim at all.
  const arch = adversarial.find((c) => /review-architecture-l1-p2/.test(c.label || ''))
  assert.ok(arch, 'the architecture adversary ran a second pass')
  assert.ok(!(arch.prompt || "").includes('code:specs:m1'), 'the held claim reached the architecture adversary')
  // The result names no scenario path: counts only (D11).
  assert.ok(!JSON.stringify(run.result.verdicts).includes('HS-007'), 'the result carries a scenario path')
})

// ---------------------------------------------------------------- the loops (3.5)

test('loop::clean, ::fixed, ::cap, ::used: converge at one pass, after fixes, and the cap closes the run', async () => {
  const clean = await runSpec(SCENARIOS.fresh)
  let v = verdicts(clean)
  assert.deepEqual(JSON.parse(JSON.stringify(v.map((x) => [x.loop, x.outcome, x.passes]))), [['specification', 'converged', 1], ['scenarios', 'converged', 1]])
  assert.deepEqual(v[0].open, 0)
  assert.deepEqual(v[0].uncovered, 0)
  // A finding fixed on pass 2: the loop re-checks, and the passing check replaces the set (D4).
  const fixed = await runSpec(SCENARIOS.loopRegate)
  const names = namesOf(fixed)
  assert.ok(names.includes('checks-l1-p1'), 'the loop re-checked after the fixes')
  assert.equal(verdicts(fixed)[0].outcome, 'converged', `the fixed loop did not converge: ${verdicts(fixed)[0].reason}`)
  assert.equal(verdicts(fixed)[0].passes, 2, 'the loop did not converge on the second pass')
  const pass2 = (fixed.calls || []).find((c) => /review-.*-l1-p2/.test(c.label || ''))
  assert.ok(pass2, 'the loop ran a second pass')
  assert.match(pass2.prompt, /The commit under review: cs3/, 'a passing check replaces the set: the second pass reviews the new commit')
  // The fix step hears the advisory findings converge gathered (WF wf-spec-15).
  const fixCall = (fixed.calls || []).find((c) => (c.label || '').includes(' · fix-requirements-l1-p1 '))
  assert.ok(fixCall, 'the loop fixed')
  assert.match(fixCall.prompt, /code:specs:adv/, "the fix ignores converge's advisory list")
  // Open at the cap: blocked, cap, no arbiter, and the run still closes (R10).
  const cap = await runSpec(SCENARIOS.loopAtCap)
  v = verdicts(cap)
  assert.equal(v[0].outcome, 'blocked')
  assert.equal(v[0].reason, 'cap')
  assert.ok(v[0].open >= 1)
  const r = assertShape(cap, { closed: true })
  assert.ok(['done', 'needs_human', 'partial'].includes(r.status), `the run did not close: ${r.status}`)
  assert.ok(namesOf(cap).includes('review-scenarios-l1-p1'), 'a specification loop at its cap skipped the scenario loop')
  assertCloseForm(cap, r)
  // rounds_used carries: 2 leaves one pass, 3 leaves none.
  const used2 = await runSpec(SCENARIOS.loopUsed2)
  assert.equal(verdicts(used2)[0].passes, 1, 'used 2 of 3: one pass')
  assert.equal(verdicts(used2)[0].outcome, 'converged', 'the one pass is a whole pass')
  const used3 = await runSpec(SCENARIOS.loopUsed3)
  assert.equal(verdicts(used3)[0].passes, 0, 'used 3 of 3: no pass')
  assert.equal(verdicts(used3)[0].rounds_used, 3)
})

test('loop::units, ::regate, ::stops; scen::items', async () => {
  // Units by items: with architecture and product items both adversaries run (fresh default).
  const fresh = await runSpec(SCENARIOS.fresh)
  let names = namesOf(fresh)
  assert.ok(names.includes('review-product-l1-p1') && names.includes('review-architecture-l1-p1'), 'units by items')
  assert.ok(!names.includes('review-ui-l1-p1'), 'the ui-reviewer ran with no ux items')
  // Claims travel to their raiser; a new sha after a fix round re-gates the loop (D4).
  assert.equal(contract(fresh).length, 0)
  // Each stop of R9.
  const reviewerBlocked = await runSpec(SCENARIOS.blockedReviewer)
  assert.equal(reviewerBlocked.result.status, 'blocked')
  assert.match(reviewerBlocked.result.summary, /did not converge/)
  const foreign = await runSpec(SCENARIOS.foreignSha)
  assert.equal(foreign.result.status, 'failed', 'a reviewer on another commit ends failed')
  assert.match(foreign.result.summary, /did not converge/)
  const fixerBlocked = await runSpec(SCENARIOS.blockedFixer)
  assert.equal(fixerBlocked.result.status, 'blocked', 'a blocked fixer ends blocked, never failed')
  assert.match(fixerBlocked.result.summary, /no writer for the store/, 'the blocked fixer did not stop the loop')
  const fixerFailed = await runSpec(SCENARIOS.failedFixer)
  assert.equal(fixerFailed.result.status, 'failed')
  assert.match(fixerFailed.result.summary, /did not converge/)
  for (const run of [reviewerBlocked, foreign, fixerBlocked, fixerFailed]) assertCloseForm(run, run.result)
  // The loop's re-check fails after the fix round: R9.
  const recheck = await runSpec(SCENARIOS.loopCheckFails)
  assert.equal(recheck.result.status, 'blocked')
  assert.match(recheck.result.summary, /loop-f1/, 'the failing re-check did not stop the loop')
  assert.ok(namesOf(recheck).includes('checks-l1-p1'), 'the re-check never ran')
  assertCloseForm(recheck, recheck.result)
  // scen from scenarios, from scenarios-check, none: R8.
  const fromCheck = await runSpec(SCENARIOS.scenFromCheck)
  names = namesOf(fromCheck)
  assert.ok(names.includes('scenarios-check'), 'scen fell back to scenarios-check')
  assert.ok(names.includes('review-scenarios-l1-p1'), 'the scenario loop ran with the recovered scen')
  const noItems = await runSpec(SCENARIOS.scenNoItems)
  assert.equal(noItems.result.status, 'blocked')
  assert.match(noItems.result.summary, /metrics\.items/)
  // The scenario fix's passing entry that printed no items at all: R8 with M1, no pass 2
  // (WF wf-spec-15).
  const scenFixNone = await runSpec(SCENARIOS.scenFixNoItems)
  assert.equal(scenFixNone.result.status, 'blocked')
  assert.match(scenFixNone.result.summary, /metrics\.items/)
  const sfn = namesOf(scenFixNone)
  assert.ok(sfn.includes('fix-scenarios-l1-p1'), 'the scenario fix never ran')
  assert.ok(!sfn.includes('review-scenarios-l1-p2'), 'a second scenario pass ran on an entry that measured nothing')
})

test('loop::scenario_fixed: a scenario finding raised, fixed and resolved converges without --outcome failed (WF wf-spec-1)', async () => {
  const run = await runSpec({
    ...SCENARIOS.scenReplace,
    claims: { 'review-scenarios-l1-p2': [{ key: 'holdout:hs1', outcome: 'resolved' }] },
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the set' }], next: { kind: 'done' } }],
  })
  const r = assertShape(run, { closed: true })
  assert.equal(run.error, null, String(run.error))
  const v = verdicts(run)[1]
  assert.equal(v.loop, 'scenarios')
  assert.equal(v.outcome, 'converged', `the scenario loop did not converge: ${v.reason}`)
  assert.equal(v.passes, 2, 'the finding was fixed on pass 2')
  // The reviewer heard the replaced item list of the passing gate entry (D4).
  const p2 = (run.calls || []).find((c) => /review-scenarios-l1-p2/.test(c.label || ''))
  assert.match(p2.prompt, /HS-002\.md/, 'the passing entry did not replace scen')
  // The run closed clean.
  assert.ok(!JSON.stringify(r.status).includes('failed'), `the run ended ${r.status}`)
  assertCloseForm(run, r)
})

test('loop::gaps: a reviewer hears the gaps of its part, not every gap (WF wf-spec-15)', async () => {
  const run = await runSpec(SCENARIOS.gapSplit)
  assertShape(run, { closed: true })
  const arch2 = (run.calls || []).find((c) => /review-architecture-l1-p2/.test(c.label || ''))
  const prod2 = (run.calls || []).find((c) => /review-product-l1-p2/.test(c.label || ''))
  assert.ok(prod2 && arch2, 'the second pass did not run')
  assert.match(prod2.prompt, /Not yet covered: \.factory\/specs\/product\/BC-1\.md/, 'the product adversary missed its gap')
  assert.match(arch2.prompt, /Not yet covered: nothing/, 'the architecture adversary heard another part’s gap')
})

test('loop::scenario_used: the frame’s scenario_rounds_used is the scenario loop’s used count (N4)', async () => {
  const run = await runSpec(SCENARIOS.scenarioUsed2)
  assertShape(run, { closed: true })
  const v = verdicts(run)[1]
  assert.equal(v.loop, 'scenarios')
  assert.equal(v.rounds_used, 3, 'the frame’s count was not adopted (2 used + 1 pass)')
  assert.equal(v.passes, 1, 'used 2 of 3 leaves one pass')
})

test('loop::ui_reviewer: dispatched with the heuristics lens on ux items, and its rows account for nothing (WF wf-spec-2)', async () => {
  const run = await runSpec(SCENARIOS.uiItems)
  const r = assertShape(run, { closed: true })
  const names = namesOf(run)
  assert.ok(names.includes('review-ui-l1-p1'), 'the ui-reviewer never ran with ux items')
  const ui = run.calls.find((c) => (c.label || '').includes(' · review-ui-l1-p1 '))
  assert.match(ui.prompt, /heuristics lens/, 'the ui-reviewer lost its lens')
  assert.match(ui.prompt, /heuristic|Review items:/)
  const v = verdicts(run)[0]
  assert.equal(v.outcome, 'converged', `the specification loop did not converge with a ui-reviewer: ${v.reason}`)
  assert.equal(contract(run).length, 0, contract(run).join('; '))
  // An item the ui-reviewer marks skipped is not missing: only an adversary's row accounts,
  // the ux adversary's (3.5). Convergence on pass 1 — a second pass would mean the skipped
  // row fell through to a missing item (WR-wf-spec-2).
  const skipped = await runSpec(SCENARIOS.uiSkipped)
  const sv = verdicts(skipped)[0]
  assert.equal(sv.outcome, 'converged', `a skipped ui row made an item missing: ${sv.reason}`)
  assert.equal(sv.uncovered, 0, 'the ui-reviewer’s skipped row counted as a missing item')
  assert.equal(sv.passes, 1, 'the skipped ui row forced a second pass')
  assert.ok(!namesOf(skipped).some((n) => /-p2$/.test(n || '')), 'a second pass ran for a skipped ui row')
  // A claim on a finding the ui-reviewer raised rides the ui-reviewer's prompt alone, not
  // an adversary's: the whole desk routes the claims (C1-1).
  const claimed = await runSpec({
    ...SCENARIOS.uiItems,
    findings: { 'review-ui-l1-p1': [finding({ key: 'code:specs:ui1', owner: 'product-owner', location: { path: UX_ITEM } })] },
    claims: { 'review-ui-l1-p2': [{ key: 'code:specs:ui1', outcome: 'resolved' }] },
  })
  const cv = verdicts(claimed)[0]
  assert.equal(cv.outcome, 'converged', `the ui claim run did not converge: ${cv.reason}`)
  const ui2 = (claimed.calls || []).find((c) => (c.label || '').includes(' · review-ui-l1-p2 '))
  const prod2 = (claimed.calls || []).find((c) => (c.label || '').includes(' · review-product-l1-p2 '))
  const uxAdv2 = (claimed.calls || []).find((c) => (c.label || '').includes(' · review-ux-l1-p2 '))
  assert.ok(ui2 && prod2 && uxAdv2, 'the second pass of the ui claim run missed a reviewer')
  assert.match(ui2.prompt, /code:specs:ui1/, 'the ui-reviewer did not hear its own claim')
  for (const other of [prod2, uxAdv2]) {
    assert.ok(!(other.prompt || '').includes('code:specs:ui1'), `${other.label}: an adversary got the ui-reviewer's claim`)
  }
})

test('loop::scenario_reviewer_blocked: the run ends blocked, not done (R9; WF wf-spec-6)', async () => {
  const run = await runSpec(SCENARIOS.scenarioReviewerBlocked)
  const r = assertShape(run, { closed: true })
  assert.equal(r.status, 'blocked')
  assert.match(r.summary, /scenario review did not converge/)
  assertCloseForm(run, r)
})

test('end::parallel_throw: a thrown stage job fails the run (R3/R5; WF wf-spec-6)', async () => {
  const run = await runSpec(SCENARIOS.parallelThrow)
  const r = assertShape(run, { closed: true })
  assert.equal(r.status, 'failed')
  assert.match(r.summary, /ended in an error/)
  const names = namesOf(run)
  assert.ok(!names.includes('checks'), 'the run went on after a stage was lost')
  assertCloseForm(run, r)
})

// ---------------------------------------------------------------- the ends (R2 to R11)

test('end::precondition, ::survey_lost, ::not_on_path, ::tier, ::limit, ::close_lost, ::throw, ::not_closed; result::schema', async () => {
  // R2: an unmet precondition with no run id - blocked, the survey's rows, next the survey's.
  const unmet = await runSpec(SCENARIOS.unmetNoRun)
  assert.equal(unmet.result.status, 'blocked')
  assert.match(unmet.result.summary, /brief: not approved/)
  assert.deepEqual(unmet.result.next, { kind: 'workflow', command: 'vsdd-factory:spec', args: {} })
  assert.ok(unmet.calls.length === 1, `the survey was asked ${unmet.calls.length} times`)
  // R2: the survey silent twice.
  const silent = await runSpec(SCENARIOS.surveySilent)
  assert.equal(silent.result.status, 'blocked')
  assert.match(silent.result.summary, /returned nothing/)
  assert.equal(silent.calls.length, 4, 'the survey is asked once more when it answers nothing (two relays, one retry each)')
  // R2: the tool on no path - its own summary, no second ask.
  const lost = await runSpec(SCENARIOS.surveyNotOnPath)
  assert.equal(lost.result.status, 'blocked')
  assert.match(lost.result.summary, /vsdd_not_on_path/)
  assert.equal(lost.calls.length, 1, 'a missing tool is not asked twice')
  // The plan's R4 is not coded (WR-wf-spec-7): S_SURVEY's own schema (config required;
  // tier_override null or {model, effort}, both strings) refuses a bad answer at the
  // agent call, and a clerk that returns nothing usable twice leaves the relay's empty
  // object (ok false, no run_id), which ends on R2 - the surveySilent case above. What a
  // run proves here is the adoption of a usable override.
  const stepped = await runSpec({ ...SCENARIOS.fresh, config: (c) => ({ ...c, tier_override: { model: 'fable', effort: 'low' } }) })
  for (const call of stepped.calls) {
    if (call.agentType === 'vsdd-factory:clerk') continue
    assert.equal(call.model, 'fable', `${call.label}: the override tier was not adopted`)
  }
  // R3: an unknown limit key closes the run as failed.
  const limit = await runSpec(SCENARIOS.unknownLimit)
  assert.equal(limit.result.status, 'failed')
  assert.ok((limit.calls || []).some((c) => (c.prompt || '').includes('--outcome failed')), 'the close lost --outcome failed')
  // R11: the close prints nothing twice.
  const closeLost = await runSpec(SCENARIOS.closeSilent)
  assert.equal(closeLost.result.status, 'failed')
  assert.match(closeLost.result.summary, /run lock may still be held/)
  // R3: an exception closes with --outcome failed.
  const thrown = await runSpec(SCENARIOS.throwingStep)
  assert.equal(thrown.result.status, 'failed')
  assert.match(thrown.result.summary, /exploded/)
  // M4: a partial answer with no decision on the done path.
  const partial = await runSpec(SCENARIOS.partialNoDecision)
  assert.equal(partial.result.status, 'partial')
  assert.match(partial.result.summary, /The review ended \(.*\), but the checkpoint answered partial and opened no decision\./)
  // M4 is the done path's word: a blocked run keeps its own summary (WF wf-spec-15).
  const blockedPartial = await runSpec(SCENARIOS.partialBlocked)
  assert.equal(blockedPartial.result.status, 'partial')
  assert.ok(!/The review ended/.test(blockedPartial.result.summary), 'M4 overrode a non-review end')
  assert.match(blockedPartial.result.summary, /corrupt/)
  // The amendment mark and the review rules ride the configured prompts, each with its row's
  // opener (the scenario-reviewer hears the product directory only; WF wf-spec-9). The
  // scenario-reviewer's task alone names no review rules: its wall denies the file
  // (ORCH-257; was: every non-clerk prompt held `Review rules: rr.md`).
  const amend = await runSpec(SCENARIOS.amendment)
  for (const call of amend.calls) {
    if (call.agentType === 'vsdd-factory:clerk') continue
    assert.ok(call.prompt.includes(AMENDMENT), `${call.label}: no amendment mark`)
    if (call.agentType === 'vsdd-factory:scenario-reviewer') {
      assert.doesNotMatch(call.prompt, /Review rules:/, `${call.label}: the scenario-reviewer heard the review rules`)
    } else {
      assert.match(call.prompt, /Review rules: rr\.md/)
    }
    assert.match(call.prompt, /Direction from the person: mind the deadline/)
  }
  assert.equal(contract(amend).length, 0, contract(amend).join('; '))
  // The scenario-reviewer is told no other directory but the product's (WF wf-spec-9).
  for (const call of amend.calls) {
    if (call.agentType !== 'vsdd-factory:scenario-reviewer') continue
    assert.ok(!call.prompt.includes('architecture .factory'), `${call.label}: the scenario-reviewer heard the architecture directory`)
    assert.ok(!call.prompt.includes('ux .factory'), `${call.label}: the scenario-reviewer heard the ux directory`)
    assert.ok(call.prompt.includes('.factory/holdout'), `${call.label}: the scenario-reviewer lost the holdout`)
  }
  // The close form of every result path, held against the shipped schema's keys.
  for (const name of scenarioNames()) {
    const run = await runSpec(SCENARIOS[name])
    const r = run.result
    assert.equal(typeof r.summary, 'string', `${name}: summary`)
    assert.ok(r.summary.length > 0, `${name}: an empty summary`)
    assert.ok(Array.isArray(r.verdicts), `${name}: verdicts`)
    for (const v of r.verdicts) {
      for (const key of ['loop', 'outcome', 'reason', 'passes', 'rounds_used', 'open', 'uncovered']) {
        assert.ok(key in v, `${name}: the verdict lacks ${key}`)
      }
      assert.ok(['specification', 'scenarios'].includes(v.loop), `${name}: the loop word`)
    }
    assert.ok(Number.isInteger(r.counts.agents) && Number.isInteger(r.counts.spikes), `${name}: counts`)
    assertCloseForm(run, r)
  }
})

test('the survey asked twice; the close command carries the run id and --outcome failed only for failed', async () => {
  // The happy run's close.
  const run = await runSpec(SCENARIOS.fresh)
  const closes = run.calls.filter((c) => /checkpoint spec/.test(c.prompt || ''))
  assert.equal(closes.length, 1)
  assert.match(closes[0].prompt.split('\n').pop(), /^vsdd (-C \S+ )?checkpoint spec --run r1 --json$/)
  const failed = await runSpec(SCENARIOS.throwingStep)
  const failedCloses = failed.calls.filter((c) => /checkpoint spec/.test(c.prompt || ''))
  assert.match(failedCloses[failedCloses.length - 1].prompt.split('\n').pop(), /--outcome failed/)
  assert.ok(!closes[0].prompt.split('\n').pop().includes('--outcome'), 'a non-failed close carries no --outcome')
})

// ORCH-2298: the reviewed close says what was advisory — the count and the highest severity, and
// nothing of any finding; no advisory finding, the base's sentence.
test('path::orc: the reviewed close says the advisory findings\' count and highest severity', async () => {
  const inject = (base) => ({ ...base, data: { ...(base.data || {}), findings: [
    finding({ key: 'code:adv-1', spec_ref: '', repro: '' }),
    finding({ key: 'code:adv-2', spec_ref: '', repro: '' }),
  ] } })
  const run = await runSpec({ steps: { 'review-product-l1-p1': inject } })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.summary,
    'The specification is reviewed: nothing blocking; 2 advisory, the highest high; the checkpoint opens the decision.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// ORCH-2298's bound: a close with no advisory finding prints the base's sentence byte for byte.
test('path::orc-clean: the clean reviewed close is the base\'s sentence byte for byte', async () => {
  const run = await runSpec({})
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary, 'The specification is reviewed; the checkpoint opens the decision.')
})

// The scenario loop's advisory findings join the clause, and nothing of them stands in the words:
// no key of its own, no walled key, no title and no location of a walled finding.
test('path::orc-scenarios: nothing of the scenario loop\'s advisory findings stands in the close', async () => {
  const holdout = (extra = {}) => finding({
    key: 'holdout:s1', category: 'holdout', scope: 'integration', owner: 'product-owner',
    location: { path: '' }, spec_ref: 'HS-001', ...extra,
  })
  const scenarioFindings = (base) => ({ ...base, data: { ...(base.data || {}), findings: [
    holdout({ grounded: false }), holdout({ key: 'holdout:s2', severity: 'medium', spec_ref: 'HS-002' }),
  ] } })
  const run = await runSpec({ steps: { 'review-scenarios-l1-p1': scenarioFindings } })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary,
    'The specification is reviewed: nothing blocking; 2 advisory, the highest high; the checkpoint opens the decision.')
  assert.ok(!run.result.summary.includes('holdout:s1'), 'the walled finding\'s own key stands in the words')
  assert.ok(!run.result.summary.includes('holdout:s2'), 'the walled finding\'s own key stands in the words')
  assert.ok(!run.result.summary.includes('walled:916b79eaeb3c'), 'a walled key stands in the words')
  assert.ok(!run.result.summary.includes('walled:8f52506f9f2d'), 'a walled key stands in the words')
  assert.ok(!run.result.summary.includes(holdout().title), 'the walled finding\'s title stands in the words')
})

// Advisory findings of both loops stand together in the count, each key once.
test('path::orc-both-loops: the two loops\' advisory findings stand together in the clause', async () => {
  const adv = (key) => finding({ key, spec_ref: '', repro: '' })
  const inject = (found) => (base) => ({ ...base, data: { ...(base.data || {}), findings: found } })
  const scenarioFindings = (base) => ({ ...base, data: { ...(base.data || {}),
    findings: [finding({ key: 'holdout:s1', category: 'holdout', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001', grounded: false })] } })
  const run = await runSpec({ steps: {
    'review-product-l1-p1': inject([adv('code:adv-1'), adv('code:adv-2')]),
    'review-scenarios-l1-p1': scenarioFindings,
  } })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary,
    'The specification is reviewed: nothing blocking; 3 advisory, the highest high; the checkpoint opens the decision.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('holdout:s1'), 'the walled finding\'s own key stands in the words')
  assert.ok(!run.result.summary.includes('walled:916b79eaeb3c'), 'a walled key stands in the words')
})

// The clause stands only where every loop the run ran converged: a scenario loop stopped at its
// cap holds a blocking finding open, and the close is the base's sentence byte for byte.
test('path::orc-cap: a scenario loop stopped at its cap leaves the close the base\'s sentence', async () => {
  const holdout = () => finding({
    key: 'holdout:s1', category: 'holdout', scope: 'integration', owner: 'product-owner',
    location: { path: '' }, spec_ref: 'HS-001',
  })
  const capClose = [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'open issues' }], next: { kind: 'done' } }]
  const run = await runSpec({
    limits: { passes: 2 },
    findings: {
      'review-product-l1-p1': [finding({ key: 'code:adv-1', spec_ref: '', repro: '' }), finding({ key: 'code:adv-2', spec_ref: '', repro: '' })],
      'review-scenarios-l1-p1': [holdout()],
      'review-scenarios-l1-p2': [holdout()],
    },
    claims: { 'review-scenarios-l1-p2': [{ key: 'holdout:s1', outcome: 'not_resolved' }] },
    close: capClose,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary, 'The specification is reviewed; the checkpoint opens the decision.')
})

// A finding the survey waived is neither counted nor named in the reviewed close.
test('path::orc-waived: a finding the survey waived is neither counted nor named', async () => {
  const run = await runSpec({
    surveyShape: (s) => ({ ...s, waived: ['code:v1'] }),
    steps: { 'review-product-l1-p1': (base) => ({ ...base, data: { ...(base.data || {}), findings: [finding({ key: 'code:v1' })] } }) },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.summary, 'The specification is reviewed; the checkpoint opens the decision.')
})

// The same condition the other way round (ORCH-2298 and ORCH-2429, levelled behind the second pass):
// a specification loop stopped at its cap holds a blocking finding open, so the close is the base's
// sentence byte for byte although the scenario loop behind it converged over an advisory finding.
test('path::orc-cap-spec: a specification loop stopped at its cap leaves the close the base\'s sentence', async () => {
  const capClose = [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'open issues' }], next: { kind: 'done' } }]
  const run = await runSpec({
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
    close: capClose,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(verdicts(run).map((v) => `${v.loop} ${v.outcome} ${v.reason}`).join('; '),
    'specification blocked cap; scenarios converged clean')
  assert.equal(run.result.summary, 'The specification is reviewed; the checkpoint opens the decision.')
})
