// The wave script's tests, over the shipped plugins/vsdd-factory/workflows/wave.js in the
// harness, children of the real story.js (the wave plan's section 7). One test per row of 1.4;
// the refusal tests show the input accepted first. `node --test tests/workflows/wave.test.mjs`.

import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'

import { HOLDERS, validateValue } from './harness.mjs'
import {
  CLOSED, ROOT, SCENARIOS, fixUnit, gate, runWave as runWaveRaw, stampedChild, waveFinding,
} from './wave_scenario.mjs'

const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
const METHODS = path.join(PLUGIN, 'methods')
const AGENTS = path.join(PLUGIN, 'agents')
// The close's lost-answer word, read off the script's own constant (the lint test ties the
// constant to the stamped relay's sentence; here it is served to the stub in the relay's place).
const RELAY_LOST = /const RELAY_LOST = '([^']+)'/.exec(
  fs.readFileSync(path.join(PLUGIN, 'workflows', 'wave.js'), 'utf8'),
)[1]
const RESULT_SCHEMA = JSON.parse(
  fs.readFileSync(path.join(PLUGIN, 'schemas', 'workflow-result.schema.json'), 'utf8'),
)
const KEPT = () => waveFinding('code:integration:w1')
const clerkLines = (run) => run.calls
  .filter((c) => c.agentType === 'vsdd-factory:clerk')
  .map((c) => c.prompt.split('\n').pop())
const reviewCalls = (run) => run.calls.filter((c) => /^W-1 · review-/.test(c.label || ''))
// The result of a path, held to the schema it ships with (3.3: valid against workflow-result).
const assertResultShape = (run, where) => {
  assert.equal(run.error, null, `${where}: ${run.error}`)
  validateValue(RESULT_SCHEMA, JSON.parse(JSON.stringify(run.result)), where)
  assert.ok(JSON.stringify(run.result).length < 2000, `${where}: over 2,000 bytes`)
}
// The class-closer of ORCH-1082 / co-final-product-186-C1-1: every recorded answer a relay took
// under a schema is replayed through that schema — the harness's own decision on the same object,
// for the harness records the answer before it validates it (the fill mutates call.result in
// place), so a refusal the script absorbs leaves the leg green while the leg dies before the end
// its fixture describes. refusalLabels names a deliberate refusal: the relay a leg refuses on
// purpose (the unmeasured survey, whose refusal is the leg's own subject).
const relaysPassTheirSchemas = (run, refusalLabels = []) => {
  let replayed = 0
  for (const call of run.calls) {
    if (!call.schema || call.result === null) continue
    if (refusalLabels.includes(call.label)) continue
    validateValue(call.schema, call.result, `replayed: ${call.label || call.agentType}`)
    replayed++
  }
  assert.ok(replayed > 0, 'no schema-backed call recorded to replay')
}
// The class-closer stands over every run of this file (the rider of co-final-product-186-C1-1):
// a run that recorded schema-backed answers is replayed through them here, so no runWave site
// can skip the replay by omission. refusals names the deliberate refusal a leg rests on (the
// unmeasured survey's, in the holdout-threshold legs).
const runWave = async (sc, refusals = []) => {
  const run = await runWaveRaw(sc)
  if (run.calls.length) relaysPassTheirSchemas(run, refusals)
  return run
}
// The claims array of a wave review prompt, read past the nested objects a naive regex loses.
const claimsOf = (prompt) => {
  const at = prompt.indexOf('Claims to verify: [')
  if (at < 0) return null
  const start = prompt.indexOf('[', at)
  let depth = 0
  for (let i = start; i < prompt.length; i++) {
    if (prompt[i] === '[') depth++
    else if (prompt[i] === ']') {
      depth--
      if (depth === 0) return JSON.parse(prompt.slice(start, i + 1))
    }
  }
  return null
}

// A round the wave gate failed, carrying the fix units it admitted.
const failedRound = (sha, findings, fixUnits) =>
  gate(sha, { passed: false, findings, fix_units: fixUnits, test_output: `log-${sha}` })

// ------------------------------------------------------------------ pt::clean, pt::needs

test('pt::clean: the calls in order on 3.4, two stories, no second lens, 12 agents', async () => {
  const run = await runWave({ ...SCENARIOS.plain })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.match(run.result.summary, /^Wave W-1 passed its gate after 1 round\(s\)\.$/)
  // The calls in order: survey; per story tests, implement, review, deliver; gate; review; close.
  const shapes = run.calls.map((c) => c.agentType.slice('vsdd-factory:'.length))
  assert.deepEqual(shapes, [
    'clerk', 'test-writer', 'test-writer', 'implementer', 'implementer', 'adversary', 'adversary',
    'clerk', 'clerk', 'clerk', 'adversary', 'clerk',
  ])
  // One review step: no security, no UI, no holdout batches.
  assert.equal(reviewCalls(run).length, 1)
  assert.equal(run.agentsUsed, 12)
  // The agents/spent split: the children's charge is not the script's own count.
  assert.equal(run.result.agents, 4)
  assert.equal(run.result.spent, 12)
  // The verdict is carried once, at the gate's own head. (The result crosses the harness's
  // realm: compare by shape, not by prototype.)
  assert.equal(run.result.verdicts.length, 1)
  assert.deepEqual(JSON.parse(JSON.stringify(run.result.verdicts)), [
    { loop: 1, outcome: 'converged', reason: 'clean', passes: 1, rounds_used: 1, head: 'gw1' },
  ])
})

test('pt::needs: security, UI and two batches give five review steps, one pass, one close', async () => {
  const run = await runWave({ ...SCENARIOS.clean })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  const reviews = reviewCalls(run).map((c) => c.result.step.name)
  assert.deepEqual(reviews, [
    'review-adversary-l1-p1',
    'review-security-reviewer-l1-p1',
    'review-ui-reviewer-l1-p1',
    'review-holdout-b1-l1-p1',
    'review-holdout-b2-l1-p1',
  ])
  // Every identity carries loop 1 and pass 1 and the workflow's own name.
  for (const call of reviewCalls(run)) {
    assert.equal(call.result.step.loop, 1)
    assert.equal(call.result.step.pass, 1)
    assert.equal(call.result.step.workflow, 'wave')
  }
  // The product start line, the command in backticks (WM-4 as ruled), the commit through
  // safe() and the directory through shellWord.
  const uiPrompt = run.calls.find((c) => (c.label || '').includes('review-ui-reviewer')).prompt
  assert.match(uiPrompt, /`vsdd -C \/proj env start --subject W-1 --head gw1 --json`, the method's start command/)
  const evalPrompt = run.calls.find((c) => (c.label || '').includes('review-holdout-b1')).prompt
  assert.match(evalPrompt, /Scenarios: HS-1, HS-2\. Scenario directory: \/proj\/\.factory\/holdout\. Subject: W-1\./)
  // The close ran once.
  assert.equal(run.calls.filter((c) => /checkpoint wave/.test(c.prompt)).length, 1)
})

// ------------------------------------------------------------------ pt::fixed, ::gate_failed

test('pt::fixed: a fix story, round 2 reviews the fix range, the claim holds the merge', async () => {
  const run = await runWave({ ...SCENARIOS.fixed })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].passes, 2)
  assert.equal(run.result.verdicts[0].rounds_used, 2)
  // The gate ran twice, --settle on the run's first call only; the fix came from the gate, so
  // no new-fix clerk ran; the pass-2 review names the fix commits and the delivered sha.
  const gates = clerkLines(run).filter((l) => /gate wave/.test(l))
  assert.equal(gates.length, 2)
  assert.match(gates[0], /--settle/)
  assert.doesNotMatch(gates[1], /--settle/)
  assert.equal(clerkLines(run).filter((l) => /story new-fix/.test(l)).length, 0)
  const second = run.calls.filter((c) => /^W-1 · review-adversary-l1-p2/.test(c.label || ''))
  assert.equal(second.length, 1)
  assert.match(second[0].prompt, /Round 2: review the fix commits only, gw1\.{3}gw2, of the fix stories S-1\.01-F1\./)
  const claims = claimsOf(second[0].prompt)
  assert.equal(claims.length, 1)
  assert.equal(claims[0].key, 'code:integration:w1')
  assert.equal(claims[0].resolution, 'fixed')
  assert.equal(claims[0].commit, 'm1')
})

test('pt::gate_failed: a failed gate with no fix units asks the new-fix clerk once', async () => {
  const run = await runWave({ ...SCENARIOS.gateFailed })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(clerkLines(run).filter((l) => /story new-fix/.test(l)).length, 1)
  // The failed round's findings were the pass: no reviewer ran on it, and the run converged on
  // the second round's clean answer.
  assert.equal(reviewCalls(run).length, 1)
  assert.equal(run.result.verdicts[0].passes, 2)
})

// ------------------------------------------------------------------ pt::limit, ::pending, rm::again

test('pt::limit and rm::again: one story a run; the remedy, a second run, goes on', async () => {
  const units = [{ id: 'S-1.01' }, { id: 'S-1.02' }]
  const first = await runWave({ units, limits: { stories_per_run: 1 }, close: CLOSED('partial') })
  assert.equal(first.error, null, String(first.error))
  assert.equal(first.result.status, 'partial')
  assert.match(first.result.summary, /^1 of 2 open stories delivered; 1 are left\. Run \/vsdd-factory:wave W-1 again\.$/)
  // No gate ran, and the checkpoint was asked without --outcome failed.
  assert.equal(clerkLines(first).filter((l) => /gate wave/.test(l)).length, 0)
  assert.equal(clerkLines(first).filter((l) => /--outcome failed/.test(l)).length, 0)
  // The remedy, typed as a second run: the whole wave goes on.
  const second = await runWave({ units, limits: { stories_per_run: 2 } })
  assert.equal(second.result.status, 'done')
  assert.equal(second.started.length, 2)
  // A child that ran and failed is not lost from the count (M3: m is n - d).
  const failedChild = await runWave({
    units,
    limits: { stories_per_run: 1 },
    deliveriesByStory: {
      'S-1.01': [{ ok: false, error: 'tests fail', state: 'ci_failed', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
    },
    close: CLOSED('partial'),
  })
  relaysPassTheirSchemas(failedChild)
  assert.equal(failedChild.result.status, 'partial')
  assert.match(failedChild.result.summary,
    /^0 of 2 open stories delivered; 2 are left\. Run \/vsdd-factory:wave W-1 again\.$/)
  // The leg ends on the child's own error, not on the schema's refusal (ORCH-1082): the
  // deliver relay's answer is the failed delivery, every required key of the prelude's
  // S_DELIVERY included — an answer without hand_items is refused by the harness's schema
  // before the child can read its error, and the leg dies thrown instead. The deepEqual pins
  // the recorded answer; the validateValue replay under it is the harness's own decision on
  // the same object, red on the schema's refusal alone.
  const delivers = failedChild.calls.filter((c) => (c.label || '') === 'S-1.01 · deliver-1')
  assert.equal(delivers.length, 1)
  validateValue(delivers[0].schema, delivers[0].result, 'the failedChild leg: S-1.01 · deliver-1')
  assert.deepEqual(delivers[0] && delivers[0].result, {
    ok: false, error: 'tests fail', state: 'ci_failed', pr: '', merged_sha: '', detail: '',
    reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [],
  })
})

test('pt::pending: stories the gate still waits on end the run partial, M4, and the again-run goes on', async () => {
  const pendingGate = gate('gw1', { passed: false, pending: ['S-1.02'], findings: [] })
  const run = await runWave({ units: [{ id: 'S-1.01' }], gate: [pendingGate], close: CLOSED('partial') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary, /^Stories not yet delivered: S-1\.02\. Run \/vsdd-factory:wave W-1 again\.$/)
  // The remedy, typed as a second run: the wave goes on.
  const second = await runWave({ units: [{ id: 'S-1.01' }] })
  assert.equal(second.result.status, 'done')
})

test('rm::again: a converged loop the checkpoint does not confirm says M2, and the again-run goes on', async () => {
  const run = await runWave({ ...SCENARIOS.plain, close: CLOSED('partial') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  // The checkpoint's word is the run's: partial, with M2 added to the converged summary.
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary,
    /^Wave W-1 passed its gate after 1 round\(s\)\. The gate loop converged, but the checkpoint answered partial: the wave is not closed\. Run \/vsdd-factory:wave W-1 again\.$/)
  assertResultShape(run, 'M2')
  // The remedy, typed as a second run: the wave closes.
  const second = await runWave({ ...SCENARIOS.plain })
  relaysPassTheirSchemas(second)
  assert.equal(second.result.status, 'done')
})

// ------------------------------------------------------------------ pt::resume

test('pt::resume: the survey answer alone says where a re-entered run starts', async () => {
  const units = [
    { id: 'S-1.01', position: 'delivered' },
    { id: 'S-1.02', position: 'ready' },
    { id: 'S-1.03', position: 'ready', blocked: { open: true, kind: 'finding' } },
    { id: 'S-1.04', position: 'evidenced' },
    { id: 'S-1.05', position: 'ready' },
    { id: 'S-1.06', position: 'ready', deferred: [] },
    { id: 'S-1.07', position: 'ready', deferred: [waveFinding('code:integration:w9')], fixes: ['code:integration:w9'] },
    { id: 'S-1.08', position: 'green' },
  ]
  const run = await runWave({
    units,
    gate: [gate('gw1'), gate('gw2')],
    surveyOverride: (s) => ({ ...s, rounds_used: 2 }),
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  // The 2nd, 4th, 5th, 6th, 7th and 8th start, in survey order, each as its own position; the
  // delivered story and the one waiting on an open decision do not. Deferred is an array on
  // every unit (D1): an empty one and a carried one both start.
  assert.deepEqual(run.started, ['S-1.02', 'S-1.04', 'S-1.05', 'S-1.06', 'S-1.07', 'S-1.08'])
  // Each started unit runs at its position first (plan 1.4 row 3, P3OPS-07): a ready story
  // begins at its tests, an evidenced one at its delivery, a green one at its review.
  const firstStep = {}
  for (const call of run.calls) {
    const step = call.result && call.result.step
    let subject = null
    let kind = null
    if (step && run.started.includes(step.subject)) {
      subject = step.subject
      kind = call.agentType === 'vsdd-factory:clerk' ? 'deliver' : call.agentType.slice('vsdd-factory:'.length)
    } else {
      const m = /story deliver --story (\S+)/.exec((call.prompt || '').split('\n').pop() || '')
      if (m && run.started.includes(m[1])) { subject = m[1]; kind = 'deliver' }
    }
    if (subject && !firstStep[subject]) firstStep[subject] = kind
  }
  assert.deepEqual(firstStep, {
    'S-1.02': 'test-writer',
    'S-1.04': 'deliver',
    'S-1.05': 'test-writer',
    'S-1.06': 'test-writer',
    'S-1.07': 'test-writer',
    'S-1.08': 'adversary', // green: its review runs first
  })
  // rounds_used 2 in the survey, cap 3: one pass runs, and the verdict's rounds_used is 3.
  assert.equal(run.result.verdicts[0].rounds_used, 3)
  // None to start: the gate runs at once.
  const atOnce = await runWave({ units: [{ id: 'S-1.01', position: 'delivered' }] })
  assert.equal(atOnce.error, null, String(atOnce.error))
  assert.equal(atOnce.started.length, 0)
  assert.equal(clerkLines(atOnce).filter((l) => /gate wave/.test(l)).length, 1)
})

// ------------------------------------------------------------------ hd::args, ::bad_arg, ::refused, ::close

test('hd::args: the text and the object form give one survey command', async () => {
  // With a repo argument the canned survey answers the real member shape (ORCH-1231): the part
  // as the subject, the frame's wave and repo.
  const asText = await runWave({ args: 'W-2 repo=api' })
  const asObject = await runWave({ args: { wave: 'W-2', repo: 'api' } })
  assert.equal(asText.error, null, String(asText.error))
  assert.equal(asObject.error, null, String(asObject.error))
  const text = clerkLines(asText).find((l) => /survey wave/.test(l))
  const object = clerkLines(asObject).find((l) => /survey wave/.test(l))
  assert.equal(text, 'vsdd survey wave --subject W-2 --repo api --wait 540 --json')
  assert.equal(object, text)
})

test('hd::keys: a member answer that lost the frame\'s wave is asked once more, then named', async () => {
  // The gate measures the wave id the survey's frame names (ORCH-1231): a yes answer whose
  // subject carries a part owes config.frame.wave. A relay that dropped the key is asked for
  // once more — one second ask serves a lost fix_stories beside it — and lost twice the run
  // fails by name and no gate is asked.
  // Each canned answer below carries the repo a member's subject owes (ORCH-1293): the case
  // lays the one key it is about losing, and the frame answers the subject with the rest.
  const lostWave = (s) => ({
    ...s, subject: 'W-1.api',
    config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, repo: 'api' } },
  })
  const once = await runWave({ surveyOverride: lostWave, close: CLOSED('failed') })
  relaysPassTheirSchemas(once)
  assert.equal(once.error, null, String(once.error))
  assert.equal(once.result.status, 'failed')
  assert.equal(once.result.summary, 'The clerk\'s relay lost config.frame.wave.')
  assert.equal(clerkLines(once).filter((l) => /survey wave/.test(l)).length, 2)
  assert.equal(clerkLines(once).filter((l) => /gate wave/.test(l)).length, 0)

  // Both frame keys lost: still one second ask, and the failure names both.
  const both = await runWave({
    surveyOverride: (s) => ({ ...s, subject: 'W-1.api', config: { ...(s.config || {}), frame: { repo: 'api' } } }),
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(both)
  assert.equal(both.result.status, 'failed')
  assert.equal(both.result.summary, 'The clerk\'s relay lost config.frame.fix_stories and config.frame.wave.')
  assert.equal(clerkLines(both).filter((l) => /survey wave/.test(l)).length, 2)
  assert.equal(clerkLines(both).filter((l) => /gate wave/.test(l)).length, 0)

  // A frame wave that is no identifier is lost like an absent one (C1-1): the gate's --wave goes
  // through the same safe() as every word the script speaks, so a member answer whose wave is
  // 'W 1' is asked for once more, named when it is lost twice, and the gate is never handed the
  // part in its place.
  const unsafeWave = (s) => ({
    ...s, subject: 'W-1.api',
    config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: 'W 1', repo: 'api' } },
  })
  const unsafe = await runWave({ surveyOverride: unsafeWave, close: CLOSED('failed') })
  relaysPassTheirSchemas(unsafe)
  assert.equal(unsafe.error, null, String(unsafe.error))
  assert.equal(unsafe.result.status, 'failed')
  assert.equal(unsafe.result.summary, 'The clerk\'s relay lost config.frame.wave.')
  assert.equal(clerkLines(unsafe).filter((l) => /survey wave/.test(l)).length, 2)
  assert.equal(clerkLines(unsafe).filter((l) => /gate wave/.test(l)).length, 0)

  // A single project's answer owes no frame wave: the subject stands where the frame names none.
  const single = await runWave({
    surveyOverride: (s) => ({ ...s, subject: 'W-1', config: { ...(s.config || {}), frame: { fix_stories: [] } } }),
  })
  relaysPassTheirSchemas(single)
  assert.equal(single.result.status, 'done')
  assert.equal(clerkLines(single).filter((l) => /gate wave --wave W-1 /.test(l)).length, 1)
})

test('hd::start_repo: the start line names the member, and no frame word but the subject\'s own reaches a line', async () => {
  // ORCH-1292: at a hub member the tool refuses `env start` for a subject that is no story's
  // unless the member is named (gates/env.py::_site_of), so the start line the UI review and the
  // evaluators dictate names the frame's repo beside the subject; in a single project the line
  // is byte for byte the line without a member. ORCH-1293: the frame's keys are taken only
  // where they compose to the run's subject — asked for in the survey's one second ask, named
  // when wrong twice; in a single project nothing is asked and the subject stands (T8a).
  const member = await runWave({ ...SCENARIOS.clean, args: 'W-1 repo=api' })
  relaysPassTheirSchemas(member)
  assert.equal(member.error, null, String(member.error))
  assert.equal(member.result.status, 'done')
  const memberStart = '`vsdd -C /proj env start --subject W-1.api --head gw1 --repo api --json`'
  const memberUi = member.calls.find((c) => (c.label || '').includes('review-ui-reviewer')).prompt
  assert.ok(memberUi.includes(memberStart), memberUi)
  const memberEval = member.calls.find((c) => (c.label || '').includes('review-holdout-b1')).prompt
  assert.ok(memberEval.includes(memberStart), memberEval)
  const plain = await runWave({ ...SCENARIOS.clean })
  relaysPassTheirSchemas(plain)
  const plainStart = '`vsdd -C /proj env start --subject W-1 --head gw1 --json`'
  const plainUi = plain.calls.find((c) => (c.label || '').includes('review-ui-reviewer')).prompt
  assert.ok(plainUi.includes(plainStart), plainUi)
  assert.ok(!plainUi.includes('--repo'), plainUi)

  // The frame's repo lost at a member: asked for in the survey's one second ask, named when it
  // is lost twice, and no gate is asked.
  const lostRepo = (s) => ({
    ...s, subject: 'W-1.api',
    config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: 'W-1' } },
  })
  const repoGone = await runWave({ surveyOverride: lostRepo, close: CLOSED('failed') })
  relaysPassTheirSchemas(repoGone)
  assert.equal(repoGone.result.status, 'failed')
  assert.equal(repoGone.result.summary, 'The clerk\'s relay lost config.frame.repo.')
  assert.equal(clerkLines(repoGone).filter((l) => /survey wave/.test(l)).length, 2)
  assert.equal(clerkLines(repoGone).filter((l) => /gate wave/.test(l)).length, 0)

  // A member's repo that is another member's: both keys are words the grammar takes that do
  // not compose to the subject, so both are named (T8b) — not one by prefix or suffix.
  const wrongRepo = await runWave({
    surveyOverride: (s) => ({ ...s, subject: 'W-1.api',
      config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: 'W-1', repo: 'web' } } }),
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(wrongRepo)
  assert.equal(wrongRepo.result.status, 'failed')
  assert.equal(wrongRepo.result.summary, 'The clerk\'s relay lost config.frame.wave and config.frame.repo.')

  // The seven frame values that move a single project's gate line on the unit as joined
  // (ORCH-1293): at a member each is asked for once more and named when it disagrees twice, and
  // no gate line and no start line carries the word; in a single project nothing is asked, the
  // subject stands, and every line is the subject's own.
  const SEVEN = ['W-2', 'W-1.web', 'W-1.api', 'a/../../etc/passwd', 'x'.repeat(300), 7, true]
  for (const value of SEVEN) {
    const atMember = await runWave({
      surveyOverride: (s) => ({ ...s, subject: 'W-1.api',
        config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: value, repo: 'api' } } }),
      close: CLOSED('failed'),
    })
    assert.equal(atMember.result.status, 'failed', `member, ${String(value)}: ${atMember.result.summary}`)
    assert.equal(atMember.result.summary, 'The clerk\'s relay lost config.frame.wave and config.frame.repo.', String(value))
    assert.equal(clerkLines(atMember).filter((l) => /gate wave/.test(l)).length, 0, String(value))

    const atSingle = await runWave({
      ...SCENARIOS.clean,
      surveyOverride: (s) => ({ ...s,
        config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: value, repo: 'api' } } }),
    })
    assert.equal(atSingle.result.status, 'done', `single, ${String(value)}: ${atSingle.result.summary}`)
    for (const line of clerkLines(atSingle).filter((l) => /gate wave/.test(l))) {
      assert.ok(line.startsWith('vsdd -C /proj gate wave --wave W-1 --run r1'), `${String(value)}: ${line}`)
    }
    const ui = atSingle.calls.find((c) => (c.label || '').includes('review-ui-reviewer')).prompt
    assert.ok(ui.includes(plainStart) && !ui.includes('--repo'), `${String(value)}: ${ui}`)
  }

  // A subject whose part holds two dots and a frame whose words each pass safe() yet do not
  // compose to it (C1-1): both keys are named, the run asks twice, and no gate line and no
  // start line carries the frame's words.
  const twoDots = await runWave({
    surveyOverride: (s) => ({ ...s, subject: 'W-1.x.api',
      config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: 'W-1', repo: 'api' } } }),
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(twoDots)
  assert.equal(twoDots.result.status, 'failed')
  assert.equal(twoDots.result.summary, 'The clerk\'s relay lost config.frame.wave and config.frame.repo.')
  assert.equal(clerkLines(twoDots).filter((l) => /survey wave/.test(l)).length, 2)
  assert.equal(clerkLines(twoDots).filter((l) => /gate wave/.test(l)).length, 0)
  for (const call of twoDots.calls) assert.ok(!call.prompt.includes('env start'), call.prompt)
})

test('hd::member_by_subject: whether a run is a member\'s is read from the answer\'s subject, not from its arguments', async () => {
  // fix-wave-start-repo-C2-1: the script asks the answer's subject, and nothing else, whether the
  // run is a member's (T8a, T8b). A run started with repo=api whose answer's subject carries no
  // part is no member's: nothing is asked again, the frame is not taken, the gate's word is the
  // subject and the start line names no member, whatever wave and member the frame names. And a
  // run started with no repo whose answer's subject is a part is a member's: its frame composes,
  // the gate's word is the frame's wave and the start line names the member.
  const startLines = (run) => [...new Set(run.calls.flatMap((c) =>
    [...String(c.prompt || '').matchAll(/Start the product with: `(vsdd[^`]*)`/g)].map((m) => m[1])))]
  const noPart = await runWave({
    ...SCENARIOS.clean, args: 'W-1 repo=api',
    surveyOverride: (s) => ({ ...s, subject: 'W-1',
      config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: 'W-2', repo: 'web' } } }),
  })
  assert.equal(noPart.error, null, String(noPart.error))
  assert.equal(clerkLines(noPart).filter((l) => /survey wave/.test(l)).length, 1)
  const noPartGates = clerkLines(noPart).filter((l) => /gate wave/.test(l))
  assert.ok(noPartGates.length >= 1, clerkLines(noPart).join('\n'))
  for (const line of noPartGates) assert.ok(line.startsWith('vsdd -C /proj gate wave --wave W-1 --run r1'), line)
  assert.deepEqual(startLines(noPart), ['vsdd -C /proj env start --subject W-1 --head gw1 --json'])
  for (const call of noPart.calls) assert.ok(!/--wave W-2|--repo web/.test(call.prompt), call.prompt)

  const part = await runWave({
    ...SCENARIOS.clean, args: 'W-1',
    surveyOverride: (s) => ({ ...s, subject: 'W-1.api',
      config: { ...(s.config || {}), frame: { fix_stories: s.config.frame.fix_stories, wave: 'W-1', repo: 'api' } } }),
  })
  assert.equal(part.error, null, String(part.error))
  assert.equal(clerkLines(part).filter((l) => /survey wave/.test(l)).length, 1)
  const partGates = clerkLines(part).filter((l) => /gate wave/.test(l))
  assert.ok(partGates.length >= 1, clerkLines(part).join('\n'))
  for (const line of partGates) assert.ok(line.startsWith('vsdd -C /proj gate wave --wave W-1 --run r1'), line)
  assert.deepEqual(startLines(part), ['vsdd -C /proj env start --subject W-1.api --head gw1 --repo api --json'])
})

test('hd::bad_arg: a wave id or repo that is no identifier fails before any step', async () => {
  for (const args of ['../x', 'W 1', '-C/x', 'W-é', '*']) {
    const run = await runWave({ args })
    assert.equal(run.error, null, `${args}: ${run.error}`)
    assert.equal(run.result.status, 'failed', args)
    assert.match(run.result.summary, /^The (wave id|repo) .+ is not usable: give it as the plan names it\.$/, args)
    assert.equal(run.calls.length, 0, `${args}: a step ran`)
    assert.equal(run.result.spent, 0, args)
    assertResultShape(run, args)
  }
  // The same five inputs as the repo, given with the object form and, where the word survives
  // the text form's split, as typed text (5.1 row 1).
  for (const repo of ['../x', 'W 1', '-C/x', 'W-é', '*']) {
    for (const args of [{ wave: 'W-1', repo }, ...(repo === 'W 1' ? [] : [`W-1 repo=${repo}`])]) {
      const run = await runWave({ args })
      assert.equal(run.error, null, `${JSON.stringify(args)}: ${run.error}`)
      assert.equal(run.result.status, 'failed', `repo ${repo}`)
      assert.match(run.result.summary, /^The repo .+ is not usable: give it as the plan names it\.$/, `repo ${repo}`)
      assert.equal(run.calls.length, 0, `repo ${repo}: a step ran`)
      assertResultShape(run, `repo ${repo}`)
    }
  }
  // The accepted input, first: the same shape as an argument runs.
  const ok = await runWave({ args: 'W-2' })
  assert.equal(ok.result.status, 'done')
})

test('hd::refused: the survey refusal is the run, blocked, one clerk answer relayed', async () => {
  const next = { kind: 'human', command: 'vsdd decide', args: { decision: 'merge.S' } }
  const run = await runWave({
    args: 'W-1 repo=api',
    surveyOverride: (s) => ({ ...s, ok: false, error: '--repo api: this project is not a hub', run_id: '', workflow: '', next }),
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, '--repo api: this project is not a hub')
  // The blocked run's next is the survey answer's own (3.3 row 2).
  assert.deepEqual(run.result.next, next)
  // The refusal named no workflow: the survey was asked once more, and nothing else ran.
  assert.equal(run.calls.length, 2)
  assert.equal(run.calls.every((c) => c.agentType === 'vsdd-factory:clerk'), true)
})

test('hd::refused: a missing tool names itself, once, and no close follows', async () => {
  const run = await runWave({
    surveyOverride: (s) => ({ ...s, ok: false, error: 'vsdd_not_on_path', run_id: '' }),
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /^vsdd_not_on_path: /)
  assert.equal(run.calls.length, 1)
})

test('hd::refused: an unmet precondition that still holds a run id closes the run failed', async () => {
  const run = await runWave({
    surveyOverride: (s) => ({ ...s, ok: true, error: '', run_id: 'r9',
      preconditions: [{ name: 'plan_ready', met: false, detail: 'the plan is not ready' }] }),
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary, 'plan_ready: the plan is not ready')
  assert.match(clerkLines(run).filter((l) => /checkpoint wave/.test(l))[0], /--outcome failed/)
})

test('hd::refused: the run is classified before it is adopted, an unknown limit key and all', async () => {
  // Classification first (D4): a refused survey never reaches applyLimits, so a refusal whose
  // limits carry an unknown key ends blocked on the survey's word — not failed through the
  // catch, which is what adopting the run first would do.
  const run = await runWave({
    surveyOverride: (s) => ({ ...s, ok: false, error: 'the plan is not ready', run_id: '', workflow: '', limits: { bogus: 1 } }),
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'the plan is not ready')
  // The survey was asked once more and nothing else ran.
  assert.equal(run.calls.length, 2)
})

test('hd::close: a checkpoint that prints nothing twice ends failed with the lock sentence', async () => {
  const silence = { ok: false, error: '', sync: null, not_pushed: [], uncommitted: [] }
  const run = await runWave({ close: [silence, silence] })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /The checkpoint did not answer for run r1; the run lock may still be held\./)
  // The same close command, asked twice; the word was done, so no --outcome failed rides.
  const closes = clerkLines(run).filter((l) => /checkpoint wave/.test(l))
  assert.deepEqual(closes, [
    'vsdd -C /proj checkpoint wave --run r1 --json',
    'vsdd -C /proj checkpoint wave --run r1 --json',
  ])
})

test('hd::close: a checkpoint that refuses ends failed with its reason', async () => {
  // ORCH-116: a close that answers ok false with an error of its own is an answer, not
  // silence. The overlay measured at the round, served to every ask (a single-entry close
  // array is consumed to its last entry): the run ends failed with the checkpoint's reason,
  // and the exchange ends after one ask.
  const refusal = {
    ok: false,
    error: 'the wave checkpoint could not finish: wave.json is 8088 bytes; the cap is 4000',
    status: '',
  }
  const run = await runWave({ close: [refusal, refusal] })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  // The reason rides whole at the summary's end, after the converged sentence — not the
  // silence sentence, whose clause about the run lock is false here.
  assert.ok(
    run.result.summary.startsWith('Wave W-1 passed its gate after 1 round(s). '),
    `the path's summary is gone: ${run.result.summary}`,
  )
  assert.ok(
    run.result.summary.endsWith('the wave checkpoint could not finish: wave.json is 8088 bytes; the cap is 4000'),
    `the refusal's reason is not the summary's end: ${run.result.summary}`,
  )
  assert.doesNotMatch(run.result.summary, /did not answer for run/)
  // A refusal ends the exchange: one close call, no close-2, no --outcome failed (the gate
  // loop converged, so the word was done).
  assert.deepEqual(clerkLines(run).filter((l) => /checkpoint wave/.test(l)), [
    'vsdd -C /proj checkpoint wave --run r1 --json',
  ])
  assertResultShape(run, 'refused close')
})

test('hd::close: the relay\'s own lost-answer sentence is silence too', async () => {
  // The relay's own word for a clerk that invents nothing twice (RELAY_LOST in the script,
  // tied to the stamped relay by the lint test) is silence as an empty error is: asked once
  // more, and the lock sentence stands.
  const silence = { ok: false, error: RELAY_LOST, status: '' }
  const run = await runWave({ close: [silence, silence] })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary, 'The checkpoint did not answer for run r1; the run lock may still be held.')
  assert.equal(clerkLines(run).filter((l) => /checkpoint wave/.test(l)).length, 2)
})

test('close::table: every class of the close, on the converged path and the failed path', async () => {
  // ORCH-116's table: each class of the close through the real script in the harness, on the
  // path that ends done (the gate loop converged) and on one that reaches end() with failed
  // (a gate that refuses, the gone integration worktree). Each result is held to the schema,
  // the close-call count to one after an answer or a refusal and two after silence, the
  // --outcome argument as the path gives it, and the summary to 600 characters.
  const DONE_WHY = 'Wave W-1 passed its gate after 1 round(s).'
  const GONE = 'the integration worktree is gone'
  const LOUD = 'The gate loop converged, but the checkpoint refused the close: the wave is not closed. Run /vsdd-factory:wave W-1 again.'
  const LOCK = 'The checkpoint did not answer for run r1; the run lock may still be held.'
  const errOf = (n) => ('the checkpoint refused: ' + 'r'.repeat(n)).slice(0, n)
  const answer = (status) => ({ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'done' } })
  const silence = { ok: false, error: '', status: '' }
  const tool = { ok: false, error: 'vsdd_not_on_path', status: '' }
  const closes = (run) => clerkLines(run).filter((l) => /checkpoint wave/.test(l))

  for (const where of ['done', 'failed']) {
    const done = where === 'done'
    const runRow = async (seq) => {
      const run = await runWave(done
        ? { ...SCENARIOS.plain, close: seq }
        : { gate: [{ ...gate('gw1'), ok: false, error: GONE }], close: seq })
      relaysPassTheirSchemas(run)
      assertResultShape(run, `close::table ${where}`)
      assert.ok(run.result.summary.length <= 600, `${where}: the summary is ${run.result.summary.length} characters`)
      return run
    }
    const outcomeArgument = (run) => {
      assert.equal(/--outcome failed/.test(closes(run)[0]), !done, `${where}: the --outcome argument`)
    }

    // An answer that is ok: the checkpoint's word is the run's, the summary the path's own.
    let run = await runRow([answer(done ? 'done' : 'failed')])
    assert.equal(run.result.status, done ? 'done' : 'failed', `${where}::answer`)
    assert.equal(closes(run).length, 1, `${where}::answer: one close call`)
    outcomeArgument(run)
    assert.equal(run.result.summary, done ? DONE_WHY : GONE, `${where}::answer: the summary`)

    // A refusal, its error whole at the summary's end: about 20 and about 200 characters.
    for (const n of [20, 200]) {
      run = await runRow([{ ok: false, error: errOf(n), status: '' }])
      assert.equal(run.result.status, 'failed', `${where}::refusal-${n}`)
      assert.equal(closes(run).length, 1, `${where}::refusal-${n}: one close call`)
      outcomeArgument(run)
      assert.equal(run.result.summary, done ? `${DONE_WHY} ${LOUD} ${errOf(n)}` : `${GONE} ${errOf(n)}`,
        `${where}::refusal-${n}: the summary`)
    }

    // A 700-character refusal: the error is cut at its end only, and on the converged path
    // the loud sentence stands whole before it.
    run = await runRow([{ ok: false, error: errOf(700), status: '' }])
    assert.equal(run.result.status, 'failed', `${where}::refusal-700`)
    assert.equal(closes(run).length, 1, `${where}::refusal-700: one close call`)
    outcomeArgument(run)
    assert.equal(run.result.summary, done ? `${LOUD} ${errOf(700)}`.slice(0, 600) : errOf(700).slice(0, 600),
      `${where}::refusal-700: the summary`)
    if (done) assert.ok(run.result.summary.startsWith(`${LOUD} `), `${where}::refusal-700: the loud sentence`)

    // The missing tool: its remedy, and one ask.
    run = await runRow([tool])
    assert.equal(run.result.status, 'failed', `${where}::tool`)
    assert.equal(closes(run).length, 1, `${where}::tool: one close call`)
    outcomeArgument(run)
    assert.match(run.result.summary, /^vsdd_not_on_path: /, `${where}::tool: the remedy`)

    // Silent twice, with an empty error and with the relay's own sentence: the lock sentence.
    for (const [name, silent] of [['silent-empty', silence], ['silent-relay', { ok: false, error: RELAY_LOST, status: '' }]]) {
      run = await runRow([silent, silent])
      assert.equal(run.result.status, 'failed', `${where}::${name}`)
      assert.equal(closes(run).length, 2, `${where}::${name}: two close calls`)
      outcomeArgument(run)
      assert.equal(run.result.summary, LOCK, `${where}::${name}: the summary`)
    }

    // Silent once, then a refusal: the refusal is what is kept.
    run = await runRow([silence, { ok: false, error: errOf(20), status: '' }])
    assert.equal(run.result.status, 'failed', `${where}::silent-refused`)
    assert.equal(closes(run).length, 2, `${where}::silent-refused: two close calls`)
    outcomeArgument(run)
    assert.equal(run.result.summary, done ? `${DONE_WHY} ${LOUD} ${errOf(20)}` : `${GONE} ${errOf(20)}`,
      `${where}::silent-refused: the summary`)

    // Silent once, then an answer: the checkpoint's word and the path's summary stand.
    run = await runRow([silence, answer(done ? 'done' : 'failed')])
    assert.equal(run.result.status, done ? 'done' : 'failed', `${where}::silent-ok`)
    assert.equal(closes(run).length, 2, `${where}::silent-ok: two close calls`)
    outcomeArgument(run)
    assert.equal(run.result.summary, done ? DONE_WHY : GONE, `${where}::silent-ok: the summary`)
  }

  // The composer's room: the path's summary is what is cut, the word rides whole. A path
  // summary of 600 characters and a refusal error of 20: 579 of the summary, a space, the
  // error — 600 in all.
  const roomRun = await runWave({
    gate: [{ ...gate('gw1'), ok: false, error: 'g'.repeat(600) }],
    close: [{ ok: false, error: errOf(20), status: '' }],
  })
  relaysPassTheirSchemas(roomRun)
  assert.equal(roomRun.result.status, 'failed', 'composer-room')
  assertResultShape(roomRun, 'composer-room')
  assert.equal(roomRun.result.summary.length, 600, `composer-room: ${roomRun.result.summary.length} characters`)
  assert.equal(roomRun.result.summary, `${'g'.repeat(579)} ${errOf(20)}`, 'composer-room: the summary')
})

// ------------------------------------------------------------------ gl::cap, ::direct, ::spent, ::blocked

test('gl::cap: a finding kept to the cap is arbitrated plain, then one more pass, blocked', async () => {
  const run = await runWave({ ...SCENARIOS.theCap, close: CLOSED('needs_human') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'needs_human')
  assert.match(run.result.summary, /Wave W-1 gate did not converge \(cap\); 1 finding\(s\) open\./)
  assert.equal(run.result.verdicts[0].outcome, 'blocked')
  assert.equal(run.result.verdicts[0].reason, 'cap')
  assert.equal(run.result.verdicts[0].passes, 4)
  const gates = clerkLines(run).filter((l) => /gate wave/.test(l))
  assert.equal(gates.length, 4)
  const arbitrate = run.calls.filter((c) => (c.result?.step || {}).name === 'arbitrate-l1')
  assert.equal(arbitrate.length, 1)
  assert.equal(arbitrate[0].result.step.pass, 3)
  assert.match(arbitrate[0].prompt, /code:integration:w1/)

  // A spec-gap ruling (1.4 row 9): the loop stops at once, needs_human, the reason named.
  const specGap = await runWave({
    ...SCENARIOS.plain,
    units: [{ id: 'S-1.01' }],
    gate: [gate('gw1'), gate('gw2')],
    review: {
      1: { findings: { 'review-wave': [waveFinding('spec:w1', { scope: 'spec', category: 'spec' })] } },
      2: { findings: { 'review-wave': [waveFinding('spec:w1', { scope: 'spec', category: 'spec' })] } },
    },
    close: CLOSED('needs_human'),
  })
  relaysPassTheirSchemas(specGap)
  assert.equal(specGap.error, null, String(specGap.error))
  assert.equal(specGap.result.status, 'needs_human')
  assert.match(specGap.result.summary, /did not converge \(spec_gap\)/)
  assert.equal(specGap.result.verdicts[0].reason, 'spec_gap')
  assert.equal(specGap.calls.filter((c) => (c.result?.step || {}).name === 'arbitrate-l1').length, 0)

  // The arbiter's own ruling (1.4 row 9): the loop ran to pass 3, the arbiter ruled the kept
  // finding a spec gap, and the run ends needs_human with the reason named — wave.js's
  // arbitrate plumbing, not the prelude's judge alone (WR-wf-wave-5: arbitrate returning null
  // would end this run at the cap, reason cap, so the case notices).
  const ruled = await runWave({
    ...SCENARIOS.theCap,
    close: CLOSED('needs_human'),
    steps: {
      'arbitrate-l1': (r) => ({
        ...r,
        data: { rulings: [{ key: 'code:integration:w1', ruling: 'spec_gap', reason: 'the spec is silent on it' }] },
      }),
    },
  })
  relaysPassTheirSchemas(ruled)
  assert.equal(ruled.error, null, String(ruled.error))
  assert.equal(ruled.result.status, 'needs_human')
  assert.equal(ruled.result.verdicts[0].outcome, 'blocked')
  assert.equal(ruled.result.verdicts[0].reason, 'spec_gap')
  assert.equal(ruled.result.verdicts[0].passes, 3)
  const ruling = ruled.calls.find((c) => (c.result?.step || {}).name === 'arbitrate-l1')
  assert.ok(ruling, 'no arbiter ran')
  assert.equal(ruling.result.step.pass, 3)
  assert.match(ruling.prompt, /Rule on each finding that is still open/)
})

test('hd::no_wave: a survey that names no wave fails with the sentence', async () => {
  const run = await runWave({ args: {}, surveyOverride: (s) => ({ ...s, subject: '' }), close: CLOSED('failed') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.summary, 'The survey named no wave.')
  assertResultShape(run, 'no_wave')
  // The close was asked with --outcome failed.
  assert.match(clerkLines(run).filter((l) => /checkpoint wave/.test(l))[0], /--outcome failed/)
})

test('gl::direct: a person’s note gives the extra pass, no arbiter', async () => {
  const run = await runWave({ ...SCENARIOS.spiked })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].passes, 2)
  assert.equal(run.result.verdicts[0].rounds_used, 4) // the survey's 2 + the two passes
  assert.equal(run.calls.filter((c) => (c.result?.step || {}).name === 'arbitrate-l1').length, 0)
  // The note reached the review.
  assert.match(run.calls.find((c) => /^W-1 · review-adversary/.test(c.label)).prompt,
    /Direction from the person: aim at the tallies/)
  // The evaluator's spike was served: the runner ran, isolated, once or twice (the child may ask).
  const spikes = run.calls.filter((c) => c.agentType === 'vsdd-factory:spike-runner')
  assert.ok(spikes.length >= 1, 'no spike runner ran')
  assert.equal(spikes[0].isolation, 'worktree')
})

test('gl::spent: a run opened at the cap makes no pass and ends blocked, cap', async () => {
  const run = await runWave({ surveyOverride: (s) => ({ ...s, rounds_used: 3 }), close: CLOSED('needs_human') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'needs_human')
  assert.match(run.result.summary, /did not converge \(cap\)/)
  assert.equal(run.result.verdicts[0].passes, 0)
  assert.equal(run.result.verdicts[0].rounds_used, 3)
  assert.equal(reviewCalls(run).length, 0)
  assert.equal(clerkLines(run).filter((l) => /gate wave/.test(l)).length, 1)
})

test('gl::blocked: a reviewer that stops opens a decision, needs_human; a spent budget is partial', async () => {
  const blocked = {
    ...SCENARIOS.plain,
    units: [{ id: 'S-1.01' }],
    steps: {
      'review-adversary-l1-p1': (r) => ({ ...r, status: 'blocked', blocked: { kind: 'gate', reason: 'not now' } }),
    },
  }
  const run = await runWave({ ...blocked, close: CLOSED('needs_human') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'needs_human')
  assert.match(run.result.summary, /did not converge \(reviewer_blocked\)/)
  assert.equal(run.result.verdicts[0].reason, 'reviewer_blocked')

  const spent = {
    units: [{ id: 'S-1.01' }],
    steps: {
      'review-adversary-l1-p1': (r) => ({
        ...r, status: 'blocked', blocked: { kind: 'agent_budget', reason: 'The agent budget for this run is spent.' },
      }),
    },
  }
  const poor = await runWave({ ...spent, close: CLOSED('partial') })
  assert.equal(poor.error, null, String(poor.error))
  assert.equal(poor.result.status, 'partial')
  assert.match(poor.result.summary, /^The agent budget of this run is spent\. Run \/vsdd-factory:wave W-1 again\.$/)
  // The remedy, typed as a second run: the wave closes.
  const second = await runWave({ ...SCENARIOS.plain, units: [{ id: 'S-1.01' }] })
  relaysPassTheirSchemas(second)
  assert.equal(second.result.status, 'done')
})

// ------------------------------------------------------------------ gl::thresholds, ::unmeasured, ::measured_claims

test('gl::thresholds: the floors are the survey’s three, named one by one', async () => {
  // Under the canned thresholds (0.85, 0.6, 0.15) the 0.65 must-pass scenario holds.
  const canned = await runWave({
    ...SCENARIOS.holdoutFixed,
    config: {},
    gate: [gate('gw1', { holdout_batches: [['HS-1', 'HS-2', 'HS-3', 'HS-4']] })],
    scores: [{
      scores: [
        { scenario: 'HS-1', satisfaction: 0.65, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-3', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-4', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [],
    }],
  })
  relaysPassTheirSchemas(canned)
  assert.equal(canned.error, null, String(canned.error))
  assert.equal(canned.result.status, 'done')
  assert.equal(canned.result.verdicts[0].passes, 1)

  // The survey's must_pass_min 0.7 does not hold 0.65: a fix round, then 0.70 passes.
  const strict = await runWave({ ...SCENARIOS.holdoutFixed })
  relaysPassTheirSchemas(strict)
  assert.equal(strict.error, null, String(strict.error))
  assert.equal(strict.result.status, 'done')
  assert.equal(strict.result.verdicts[0].passes, 2)
  assert.equal(strict.result.verdicts[0].outcome, 'converged')
  assert.equal(strict.result.verdicts[0].rounds_used, 2)

  // The gate's own holdout carries seed and contracts, never a threshold (D8): a must_pass_min
  // of 0.5 smuggled into g.holdout lowers nothing, and the 0.65 scenario still raises.
  const gateFloor = await runWave({
    ...SCENARIOS.holdoutFixed,
    gate: [
      gate('gw1', { holdout_batches: [['HS-1']], holdout: { must_pass_min: 0.5 } }),
      gate('gw2', { holdout_batches: [['HS-1']], holdout: { must_pass_min: 0.5 } }),
    ],
  })
  relaysPassTheirSchemas(gateFloor)
  assert.equal(gateFloor.error, null, String(gateFloor.error))
  assert.equal(gateFloor.result.status, 'done')
  assert.equal(gateFloor.result.verdicts[0].outcome, 'converged')
  assert.equal(gateFloor.result.verdicts[0].passes, 2, 'the gate\'s holdout lowered a threshold')

  // Zero is a threshold like any other (WR-wf-wave-6, L2-catchup-fix-1: no silent default).
  // With stddev_max 0 any spread at all raises the spread finding, with mean_min 0 the 0.82
  // mean holds and with must_pass_min 0 the 0.65 must-pass scenario raises none — exactly the
  // spread claim comes back. A `|| default` on mean_min or stddev_max changes this run (the
  // 0.82 mean sits under 0.85; the 0.17 spread under 0.3), so a defaulted floor shows here.
  const zero = await runWave({
    ...SCENARIOS.holdoutFixed,
    config: { holdout: { mean_min: 0, must_pass_min: 0, stddev_max: 0 } },
    scores: [
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.65, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [] },
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [] },
    ],
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['holdout:W-1:spread'])] }],
  })
  relaysPassTheirSchemas(zero)
  assert.equal(zero.error, null, String(zero.error))
  const zeroReview = zero.calls.find((c) => /^W-1 · review-adversary-l1-p2/.test(c.label || ''))
  assert.ok(zeroReview, 'the zero-threshold run never reached pass 2 with its claim')
  assert.deepEqual(claimsOf(zeroReview.prompt), [
    { key: 'holdout:W-1:spread', resolution: 'fixed', commit: 'm1' },
  ])

  // must_pass_min 0 with a 0.65 must-pass scenario raises no must-pass finding: the wave
  // converges on pass 1.
  const zeroFloor = await runWave({
    ...SCENARIOS.holdoutFixed,
    config: { holdout: { mean_min: 0.6, must_pass_min: 0, stddev_max: 0.2 } },
    gate: [gate('gw1', { holdout_batches: [['HS-1']] })],
    scores: [{ scores: [{ scenario: 'HS-1', satisfaction: 0.65, must_pass: true, ran: true }], symptoms: [] }],
  })
  relaysPassTheirSchemas(zeroFloor)
  assert.equal(zeroFloor.error, null, String(zeroFloor.error))
  assert.equal(zeroFloor.result.status, 'done')
  assert.equal(zeroFloor.result.verdicts[0].passes, 1)
})

test('gl::unmeasured: a holdout threshold missing fails the run, the cause named', async () => {
  const wide = await runWave({
    ...SCENARIOS.holdoutFixed,
    surveyOverride: (s) => ({ ...s, config: { ...s.config, holdout: { mean_min: 0.9, must_pass_min: 0.7, stddev_max: 'wide' } } }),
    close: CLOSED('failed'),
  }, ['W-1 · survey'])
  // The survey refusal is the leg's subject: its relay is replayed excepted.
  relaysPassTheirSchemas(wide, ['W-1 · survey'])
  assert.equal(wide.error, null, String(wide.error))
  assert.equal(wide.result.status, 'failed')
  assert.match(wide.result.summary, /stddev_max/)
  assert.match(clerkLines(wide).filter((l) => /checkpoint wave/.test(l))[0], /--outcome failed/)

  // A threshold absent altogether: no silent default stands in for it (L2-catchup-fix-1).
  const absent = await runWave({
    ...SCENARIOS.holdoutFixed,
    surveyOverride: (s) => ({ ...s, config: { ...s.config, holdout: { must_pass_min: 0.7, stddev_max: 0.2 } } }),
    close: CLOSED('failed'),
  }, ['W-1 · survey'])
  // The survey refusal is the leg's subject: its relay is replayed excepted.
  relaysPassTheirSchemas(absent, ['W-1 · survey'])
  assert.equal(absent.error, null, String(absent.error))
  assert.equal(absent.result.status, 'failed')
  assert.match(absent.result.summary, /mean_min/)
})

test('gl::unmeasured: a pass that cannot measure anything names its cause, and the run fails with it', async () => {
  // A failed gate that names no finding: the pass has nothing to measure (3.5).
  const bare = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [gate('gw1', { passed: false, findings: [] })],
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(bare)
  assert.equal(bare.error, null, String(bare.error))
  assert.equal(bare.result.status, 'failed')
  assert.match(bare.result.summary, /round 1 failed and named no finding/)
  assertResultShape(bare, 'bare')

  // The gate's ok false at pass 2 gives the gate's error, not a bare no_result (3.3 row 3).
  const gone = await runWave({
    ...SCENARIOS.fixed,
    close: CLOSED('failed'),
    gate: [SCENARIOS.fixed.gate[0], { ...gate('gw2'), ok: false, error: 'the integration worktree is gone' }],
  })
  relaysPassTheirSchemas(gone)
  assert.equal(gone.result.status, 'failed')
  assert.match(gone.result.summary, /the integration worktree is gone/)

  // A reviewer that does not answer done; a reviewer on another commit; an evaluator at
  // another head; a gate sha that is not usable. Each failed with its cause (5.1 row 2).
  const dead = await runWave({
    ...SCENARIOS.plain,
    units: [{ id: 'S-1.01' }],
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'failed' }) },
    close: CLOSED('failed'),
  })
  assert.equal(dead.result.status, 'failed')
  assert.match(dead.result.summary, /review-adversary-l1-p1 did not answer done/)

  const other = await runWave({
    ...SCENARIOS.plain,
    units: [{ id: 'S-1.01' }],
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, data: { ...r.data, reviewed_sha: 'other' } }) },
    close: CLOSED('failed'),
  })
  assert.equal(other.result.status, 'failed')
  assert.match(other.result.summary, /review-adversary-l1-p1 reviewed other, not the gate's gw1/)

  const evalOtherHead = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [gate('gw1', { holdout_batches: [['HS-1']] })],
    scores: [{ scores: [{ scenario: 'HS-1', satisfaction: 0.99, must_pass: true, ran: true }], symptoms: [] }],
    steps: { 'review-holdout-b1-l1-p1': (r) => ({ ...r, head: 'other' }) },
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(evalOtherHead)
  assert.equal(evalOtherHead.result.status, 'failed')
  assert.match(evalOtherHead.result.summary, /The evaluator ran other, not the gate's gw1/)

  const badSha = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [gate('W 1')], // a sha that fails safe(): truthy, but no identifier
    close: CLOSED('failed'),
  })
  relaysPassTheirSchemas(badSha)
  assert.equal(badSha.result.status, 'failed')
  assert.match(badSha.result.summary, /The gate's sha is not usable/)
})

test('gl::measured_claims: raised again the claim is not resolved, and no arbiter sees it', async () => {
  const run = await runWave({ ...SCENARIOS.holdoutAgain, close: CLOSED('needs_human') })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'needs_human')
  assert.equal(run.result.verdicts[0].outcome, 'blocked')
  assert.equal(run.result.verdicts[0].reason, 'cap')
  // Pass 2 scored the scenario again (its batch ran): the measurement raised the key itself
  // (HS-1 at 0.5), so the claim is not resolved by it, and the loop goes to the cap (plan 7's
  // raised-again path).
  const evalSteps = run.calls.filter((c) => (c.result?.step || {}).method === 'holdout-eval')
  const secondEval = evalSteps.find((c) => c.result.step.pass === 2)
  assert.ok(secondEval, 'the second pass never scored the scenario')
  assert.deepEqual((secondEval.result.data || {}).scores, [
    { scenario: 'HS-1', satisfaction: 0.5, must_pass: true, ran: true },
    { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
    { scenario: 'HS-3', satisfaction: 0.99, must_pass: true, ran: true },
    { scenario: 'HS-4', satisfaction: 0.99, must_pass: true, ran: true },
  ])
  // Every open finding was walled: the arbiter step never ran.
  assert.equal(run.calls.filter((c) => (c.result?.step || {}).name === 'arbitrate-l1').length, 0)

  // The failed-gate rule, the same pair: a failed round's finding claimed fixed and gone is
  // resolved by the next passed round; raised again by a reviewer it stays open to the cap.
  const resolved = await runWave({ ...SCENARIOS.fixed, review: { 2: { claims: [] } } })
  relaysPassTheirSchemas(resolved)
  assert.equal(resolved.result.status, 'done')
  assert.equal(resolved.result.verdicts[0].outcome, 'converged')
  assert.equal(resolved.result.verdicts[0].passes, 2)
  assert.equal(resolved.result.verdicts[0].rounds_used, 2)
  assert.match(resolved.result.summary, /^Wave W-1 passed its gate after 2 round\(s\)\.$/)
  const raisedAgain = await runWave({
    ...SCENARIOS.fixed,
    close: CLOSED('needs_human'),
    gate: [SCENARIOS.fixed.gate[0], gate('gw2')],
    review: {
      2: { claims: [], findings: { 'review-wave': [KEPT()] } },
      3: { claims: [], findings: { 'review-wave': [KEPT()] } },
    },
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['code:integration:w1'])] }],
    limits: { rounds: 2 },
  })
  relaysPassTheirSchemas(raisedAgain)
  assert.equal(raisedAgain.error, null, String(raisedAgain.error))
  assert.equal(raisedAgain.result.status, 'needs_human')
  assert.equal(raisedAgain.result.verdicts[0].reason, 'cap')

  // Raised again as advisory only: the re-filed finding alone would not hold the wave, the
  // unresolved claim on the measured key does — the measurement resolves only what the round
  // does not raise (D10).
  const advisoryAgain = await runWave({
    ...SCENARIOS.fixed,
    close: CLOSED('needs_human'),
    gate: [SCENARIOS.fixed.gate[0], gate('gw2'), gate('gw3')],
    review: {
      2: { claims: [], findings: { 'review-wave': [waveFinding('code:integration:w1', { severity: 'low' })] } },
      3: { claims: [], findings: { 'review-wave': [waveFinding('code:integration:w1', { severity: 'low' })] } },
    },
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['code:integration:w1'])] }],
  })
  relaysPassTheirSchemas(advisoryAgain)
  assert.equal(advisoryAgain.error, null, String(advisoryAgain.error))
  // The unresolved claim keeps the wave open past pass 2: a pass runs on, and the arbiter sees
  // the finding. Had the measurement resolved the raised-again key, pass 2 would be the end.
  assert.equal(advisoryAgain.result.verdicts[0].outcome, 'converged')
  assert.ok(advisoryAgain.result.verdicts[0].passes >= 3,
    `the claim resolved although the round raised it: ${advisoryAgain.result.verdicts[0].passes} passes`)
  assert.ok(advisoryAgain.calls.some((c) => (c.result?.step || {}).name === 'arbitrate-l1'), 'no arbiter ran')
})

test('gl::measured_disputed: the reviewer’s not_resolved stands over the measurement (D10)', async () => {
  const run = await runWave({ ...SCENARIOS.measuredDisputed })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  // The reviewer's not_resolved on the measured key sends the loop one more pass: converged
  // on pass 3, never on pass 2.
  assert.equal(run.result.verdicts[0].outcome, 'converged')
  assert.equal(run.result.verdicts[0].passes, 3)
  assert.equal(run.result.verdicts[0].rounds_used, 3)
  assert.match(run.result.summary, /^Wave W-1 passed its gate after 3 round\(s\)\.$/)
})

// ------------------------------------------------------------------ fx::undelivered, ::none, ::no_units, ::short

const twoFixUnits = () => [
  fixUnit('S-1.01-F1', ['code:integration:k1']),
  fixUnit('S-1.01-F2', ['code:integration:k2']),
]
const twoFindings = () => [
  waveFinding('code:integration:k1'),
  waveFinding('code:integration:k2'),
]

test('fx::undelivered: one of two fix stories delivered; the claim holds the sha, the other comes back', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), []), gate('gw2')],
    newFix: [{ ok: true, error: '', units: twoFixUnits() }],
    deliveriesByStory: {
      'S-1.01-F2': [{ ok: false, error: 'the merge waits on a person', state: 'awaiting_merge', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: 'configured', hand_items: [] }],
    },
    review: { 2: { claims: [] } },
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  // Round 2 ran (the next gate was asked) and the round's answers closed the loop.
  assert.equal(run.result.status, 'done')
  assert.ok(run.result.verdicts[0].passes >= 2)
  const second = run.calls.find((c) => /^W-1 · review-adversary-l1-p2/.test(c.label || ''))
  const claims = claimsOf(second.prompt)
  const k1 = claims.find((c) => c.key === 'code:integration:k1')
  const k2 = claims.find((c) => c.key === 'code:integration:k2')
  assert.equal(k1.resolution, 'fixed')
  assert.equal(k1.commit, 'm1')
  assert.equal(k2.resolution, 'fixed')
  assert.equal(k2.commit, '')

  // A child result that carries disputed (P3OPS-22, through a stamped child: today's story
  // run returns no dispute row, so the delivery answer is the wrong place — WR-wf-wave-5).
  // The claims are unchanged: resolution fixed, the commit the delivered story's own; WW-2
  // maps the dispute in the round cut for it.
  const childBody = `
RUN.wf = 'story'
const a = parseArgs(args, 'story', [])
if (a.run_id) RUN.id = a.run_id
if (a.project_dir) RUN.dir = a.project_dir
if (a.plugin_root) RUN.root = a.plugin_root
const u = a.position || {}
const id = safe(u.id) || 'S-1.01-F1'
const merges = { 'S-1.01-F1': 'm1', 'S-1.01-F2': 'm2' }
return {
  workflow: 'story', subject: id, status: 'done',
  summary: 'Story ' + id + ' is merged at ' + (merges[id] || '') + '.',
  merged_sha: merges[id] || '', pr: '',
  disputed: id === 'S-1.01-F2' ? [{ key: 'code:integration:k2', note: 'the fixer disputes it' }] : [],
  deferred: [], agents: 1, spikes: 0, counts: { agents: 1, spikes: 0 },
}
`
  const disputed = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), []), gate('gw2')],
    newFix: [{ ok: true, error: '', units: twoFixUnits() }],
    storyFile: stampedChild('wave-disputed-child', childBody),
    review: { 2: { claims: [] } },
  })
  relaysPassTheirSchemas(disputed)
  assert.equal(disputed.error, null, String(disputed.error))
  assert.equal(disputed.result.status, 'done')
  const secondReview = disputed.calls.find((c) => /^W-1 · review-adversary-l1-p2/.test(c.label || ''))
  assert.ok(secondReview, 'no pass 2 review ran')
  const theDisputedClaims = claimsOf(secondReview.prompt)
  assert.deepEqual(theDisputedClaims.map(({ key, resolution, commit }) => ({ key, resolution, commit })), [
    { key: 'code:integration:k1', resolution: 'fixed', commit: 'm1' },
    { key: 'code:integration:k2', resolution: 'fixed', commit: 'm2' },
  ])
})

test('fx::types: a child result of the wrong types counts as not delivered (5.4)', async () => {
  // One fix story whose result carries subject not a string and merged_sha a number: the
  // type tests in fix() make the child not delivered, so the run says the M6 sentence and
  // ends partial (WR-wf-wave-9: dropping the typeof tests reads the number as a delivery).
  const malformed = `
RUN.wf = 'story'
const a = parseArgs(args, 'story', [])
if (a.run_id) RUN.id = a.run_id
if (a.project_dir) RUN.dir = a.project_dir
if (a.plugin_root) RUN.root = a.plugin_root
return {
  workflow: 'story', subject: 42, status: 'done', summary: 'merged at 12345',
  merged_sha: 12345, pr: '', deferred: [], agents: 1, spikes: 0,
  counts: { agents: 1, spikes: 0 },
}
`
  const single = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', [waveFinding('code:integration:k1')], [])],
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['code:integration:k1'])] }],
    storyFile: stampedChild('wave-type-child', malformed),
    close: CLOSED('partial'),
  })
  relaysPassTheirSchemas(single)
  assert.equal(single.error, null, String(single.error))
  assert.equal(single.result.status, 'partial')
  assert.match(single.result.summary,
    /^No fix story of round 1 was delivered \(merged at 12345\); this result's decisions say what waits\.$/)

  // A delivered story beside a result whose merged_sha is an object: the claim carries the
  // empty commit, never the object (the commit rides a string, and JSON.stringify of anything
  // else would leak it into the next review's claims).
  const twoBody = `
RUN.wf = 'story'
const a = parseArgs(args, 'story', [])
if (a.run_id) RUN.id = a.run_id
if (a.project_dir) RUN.dir = a.project_dir
if (a.plugin_root) RUN.root = a.plugin_root
const u = a.position || {}
const id = safe(u.id) || 'S-1.01-F1'
const odd = id === 'S-1.01-F2'
return {
  workflow: 'story', subject: id, status: 'done', summary: 'merged',
  merged_sha: odd ? { sha: 'm2' } : 'm1', pr: '', deferred: [], agents: 1, spikes: 0,
  counts: { agents: 1, spikes: 0 },
}
`
  const pair = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), []), gate('gw2')],
    newFix: [{ ok: true, error: '', units: twoFixUnits() }],
    storyFile: stampedChild('wave-types-child', twoBody),
    review: { 2: { claims: [] } },
  })
  relaysPassTheirSchemas(pair)
  assert.equal(pair.error, null, String(pair.error))
  assert.equal(pair.result.status, 'done')
  const second = pair.calls.find((c) => /^W-1 · review-adversary-l1-p2/.test(c.label || ''))
  assert.ok(second, 'no pass 2 review ran')
  const pairClaims = claimsOf(second.prompt)
  assert.deepEqual(pairClaims.map(({ key, resolution, commit }) => ({ key, resolution, commit })), [
    { key: 'code:integration:k1', resolution: 'fixed', commit: 'm1' },
    { key: 'code:integration:k2', resolution: 'fixed', commit: '' },
  ])
})

test('fx::none: no fix story delivered ends partial, no further gate', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), [])],
    close: CLOSED('partial'),
    newFix: [{ ok: true, error: '', units: twoFixUnits() }],
    deliveriesByStory: {
      'S-1.01-F1': [{ ok: false, error: 'tests fail', state: 'ci_failed', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
      'S-1.01-F2': [{ ok: false, error: 'tests fail', state: 'ci_failed', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
    },
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary,
    /^No fix story of round 1 was delivered \(tests fail\); this result's decisions say what waits\.$/)
  assert.equal(clerkLines(run).filter((l) => /gate wave/.test(l)).length, 1)
  assert.equal(clerkLines(run).filter((l) => /--outcome failed/.test(l)).length, 0)
})

test('fx::no_units: a new-fix that refuses or names no unit ends partial, M8', async () => {
  const refused = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), [])],
    newFix: [{ ok: false, error: 'the wave is closed', units: [] }],
    close: CLOSED('partial'),
  })
  relaysPassTheirSchemas(refused)
  assert.equal(refused.result.status, 'partial')
  assert.match(refused.result.summary, /^No fix story could be written for round 1: the wave is closed\.$/)

  const empty = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), [])],
    newFix: [{ ok: true, error: '', units: [] }],
    close: CLOSED('partial'),
  })
  relaysPassTheirSchemas(empty)
  assert.equal(empty.result.status, 'partial')
  assert.match(empty.result.summary, /^No fix story could be written for round 1: the command named no unit\.$/)
})

test('fx::short: a fix round that does not fit keeps the reserve and ends partial, M5', async () => {
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    limits: { stories_per_run: 1 },
    gate: [failedRound('gw1', twoFindings(), [])],
    newFix: [{ ok: true, error: '', units: twoFixUnits() }],
    close: CLOSED('partial'),
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'partial')
  assert.match(run.result.summary, /^A fix round for W-1 did not fit in this run\. Run \/vsdd-factory:wave W-1 again\.$/)
  // The remedy, typed as a second run with room for the fix: the wave closes.
  const second = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', twoFindings(), [])],
    newFix: [{ ok: true, error: '', units: twoFixUnits() }],
  })
  relaysPassTheirSchemas(second)
  assert.equal(second.result.status, 'done')
})

// ------------------------------------------------------------------ walls

test('walls: no walled text reaches an agent denied holdout', async () => {
  const walledFinding = waveFinding('holdout:HS-9', {
    title: 'MARKER the hidden scenario fails', category: 'holdout',
    location: { path: '.factory/holdout/scenarios/hs9.md', line_start: 1, line_end: 1 },
  })
  const plainFinding = waveFinding('code:integration:plain', { title: 'A plain defect' })
  const childDeferred = waveFinding('holdout:HS-8', {
    title: 'MARKER the child hid this', category: 'holdout',
    location: { path: '.factory/holdout/scenarios/hs8.md', line_start: 1, line_end: 1 },
  })
  const run = await runWave({
    ...SCENARIOS.plain,
    units: [
      { id: 'S-1.01', deferred: [childDeferred] },
      { id: 'S-1.02' },
    ],
    gate: [
      gate('gw1', {
        stories: [
          { ...fixUnit('S-1.01', []), story_path: '/proj/.factory/stories/E-1/S-1.01.md', deferred: [childDeferred] },
          fixUnit('S-1.02', []),
        ],
      }),
      gate('gw2'), gate('gw3'),
    ],
    review: {
      1: { findings: { 'review-wave': [walledFinding, plainFinding] } },
      2: { findings: { 'review-wave': [walledFinding, plainFinding] }, claims: [] },
      3: { findings: { 'review-wave': [walledFinding, plainFinding] }, claims: [] },
      4: { findings: { 'review-wave': [walledFinding, plainFinding] }, claims: [] },
    },
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['code:integration:plain', 'holdout:HS-9'])] }],
    close: CLOSED('needs_human'),
    steps: {
      'review-holdout-b1-l1-p1': (r) => ({
        ...r, status: 'needs_spike', summary: 'an experiment is needed first', gates: [], head: '',
        spike_request: { question: 'Why does MARKER hold in the scenario?', why_blocking: 'blocks the step', kind: 'experiment' },
      }),
    },
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'needs_human') // the cap, with the plain finding upheld
  // No agent denied holdout saw the marker, the spike runner's own prompt excepted, and no
  // label carried it at all.
  for (const call of run.calls) {
    if (HOLDERS.includes(call.agentType)) continue
    if (call.agentType === 'vsdd-factory:spike-runner') {
      assert.ok(call.prompt.includes('MARKER'), 'the spike runner lost the question')
      assert.ok(!call.label.includes('MARKER'), `the spike label carries the question: ${call.label}`)
      continue
    }
    assert.ok(!call.prompt.includes('MARKER'), `${call.label} received walled text`)
    assert.ok(!call.label.includes('MARKER'), `${call.label} carries walled text`)
  }
  // The arbiter saw the plain finding only.
  const arbitrate = run.calls.find((c) => (c.result?.step || {}).name === 'arbitrate-l1')
  assert.ok(arbitrate, 'no arbitrate ran')
  assert.match(arbitrate.prompt, /code:integration:plain/)
  assert.doesNotMatch(arbitrate.prompt, /holdout:HS-9/)
  // The adversary's accounted items carry no walled key either (3.4: one a key, not walled()).
  const adversary = run.calls.find((c) => /^W-1 · review-adversary-l1-p1/.test(c.label || ''))
  const itemsLine = /Account for each of: (.*?)\./.exec(adversary.prompt)[1]
  assert.ok(!itemsLine.includes('holdout:HS-9') && !itemsLine.includes('holdout:HS-8'),
    `the items line carries a walled key: ${itemsLine}`)
  // Claims are structured data: no title, note or quote reached any review.
  for (const call of reviewCalls(run)) {
    const claims = claimsOf(call.prompt)
    if (!claims) continue
    const text = JSON.stringify(claims)
    assert.ok(!text.includes('"title"') && !text.includes('"note"') && !text.includes('"observed"') && !text.includes('"quote"'), 'the claim carries text')
  }
})

test('walls::claims: a claim whose path is walled is given as the key, the resolution and the commit', async () => {
  // A finding of another category under a holdout tree is walled all the same: its claim
  // reaches pass 2's review stripped of the path (3.4's last sentence).
  const hidden = waveFinding('code:integration:hidden', {
    location: { path: '.factory/holdout/scenarios/hs9.md', line_start: 1, line_end: 1 },
  })
  const run = await runWave({
    units: [{ id: 'S-1.01' }],
    gate: [failedRound('gw1', [hidden], [fixUnit('S-1.01-F1', ['code:integration:hidden'])]), gate('gw2')],
    review: { 1: { findings: { 'review-wave': [] } }, 2: { claims: [] } },
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  const second = run.calls.find((c) => /^W-1 · review-adversary-l1-p2/.test(c.label || ''))
  assert.ok(second, 'no pass 2 review ran')
  assert.deepEqual(claimsOf(second.prompt), [
    { key: 'code:integration:hidden', resolution: 'fixed', commit: 'm1' },
  ])
})

test('the adversary accounts for at most 20 deferred items, whatever the stories carry', async () => {
  const deferred = Array.from({ length: 21 }, (_, i) => waveFinding(`code:integration:d${i}`))
  const run = await runWave({
    ...SCENARIOS.plain,
    units: [{ id: 'S-1.01', deferred }],
    gate: [gate('gw1', {
      stories: [{ ...fixUnit('S-1.01', []), story_path: '/proj/.factory/stories/E-1/S-1.01.md', deferred }],
    })],
  })
  relaysPassTheirSchemas(run)
  assert.equal(run.error, null, String(run.error))
  const adversary = run.calls.find((c) => /^W-1 · review-adversary-l1-p1/.test(c.label || ''))
  const items = /Account for each of: (.*?)\./.exec(adversary.prompt)[1].split(', ')
  assert.equal(items.length, 20, `the cap of 20 is not held: ${items.length}`)
})

test('res::error: a thrown error is cut to 300 characters in the failed summary', async () => {
  const longKey = 'x'.repeat(400)
  const run = await runWave({ limits: { [longKey]: 1 }, close: CLOSED('failed') })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /^The script stopped on an error: Unknown limit key "/)
  assert.ok(run.result.summary.length <= 332, `the summary is ${run.result.summary.length} characters`)
  assert.ok(!run.result.summary.includes(longKey), 'the error message was not cut')
})

// ------------------------------------------------------------------ res::keys, cmd::forms, contract

test('res::keys: the result carries 3.3’s keys, typed, on every path, under 2,000 bytes', async () => {
  const ok = await runWave({ ...SCENARIOS.plain })
  relaysPassTheirSchemas(ok)
  assertResultShape(ok, 'done')
  const result = ok.result
  for (const key of ['workflow', 'subject', 'status', 'summary', 'progress', 'decisions', 'next', 'counts', 'agents', 'spent', 'spikes', 'verdicts']) {
    assert.ok(key in result, `no ${key}`)
  }
  assert.equal(result.workflow, 'wave')
  assert.equal(typeof result.progress, 'boolean')
  assert.ok(Array.isArray(result.decisions))
  assert.ok(Array.isArray(result.verdicts))
  for (const v of result.verdicts) {
    assert.deepEqual(Object.keys(v).sort(), ['head', 'loop', 'outcome', 'passes', 'reason', 'rounds_used'])
    assert.equal(v.loop, 1)
  }
  assert.equal(typeof result.counts.agents, 'number')
  assert.equal(typeof result.counts.spikes, 'number')
  assert.ok(result.agents <= result.spent)
  assert.ok(JSON.stringify(result).length < 2000, `the result is ${JSON.stringify(result).length} bytes`)

  // A failed run carries the checkpoint's word and the --outcome failed close.
  const failed = await runWave({
    gate: [{ ...gate('gw1'), ok: false, error: 'the worktree is gone' }],
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }],
  })
  relaysPassTheirSchemas(failed)
  assert.equal(failed.result.status, 'failed')
  assert.equal(failed.result.summary, 'the worktree is gone')
  assert.match(clerkLines(failed).filter((l) => /checkpoint wave/.test(l))[0], /--outcome failed/)
  assertResultShape(failed, 'failed')

  // A blocked and a partial run are results on the schema, too (3.3 on every path).
  const blocked = await runWave({
    surveyOverride: (s) => ({ ...s, ok: false, error: 'the plan is not ready', run_id: '', workflow: '' }),
  })
  relaysPassTheirSchemas(blocked)
  assertResultShape(blocked, 'blocked')
  const partial = await runWave({
    units: [{ id: 'S-1.01' }, { id: 'S-1.02' }],
    limits: { stories_per_run: 1 },
    close: CLOSED('partial'),
  })
  assertResultShape(partial, 'partial')

  // A wave id no identifier survives: the M0 summary is cut to the schema's 600.
  const fatRun = await runWave({ args: 'W-' + 'x'.repeat(700) + 'é' })
  assert.equal(fatRun.result.status, 'failed')
  assert.ok(fatRun.result.summary.length <= 600, `the M0 summary is ${fatRun.result.summary.length} characters`)
  assertResultShape(fatRun, 'bad_arg')

  // Decisions are cut to eight, each summary to 120 characters.
  const many = {
    ok: true, error: '', status: 'done', progress: true, next: { kind: 'done' },
    decisions: Array.from({ length: 12 }, (_, i) => ({ id: `d-${i}`, kind: 'finding', summary: 'x'.repeat(200) })),
    sync: null, not_pushed: [], uncommitted: [],
  }
  const capped = await runWave({ close: [many] })
  assert.equal(capped.result.decisions.length, 8)
  assert.ok(capped.result.decisions.every((d) => d.summary.length <= 120))
  assertResultShape(capped, 'capped')
})

test('cmd::forms: every clerk command is a row of 3.4', async () => {
  // The gate lines are plan 3.4's row whole, with and without a repo argument: --repo goes to
  // the survey alone (1.3 row 1), and the gate line never grows it.
  const withRepo = await runWave({ ...SCENARIOS.gateFailed, args: 'W-1 repo=api' })
  relaysPassTheirSchemas(withRepo)
  const without = await runWave({ ...SCENARIOS.gateFailed })
  relaysPassTheirSchemas(without)
  const lines = clerkLines(withRepo)
  assert.ok(lines.includes('vsdd survey wave --subject W-1 --repo api --wait 540 --json'))
  assert.ok(lines.includes('vsdd -C /proj gate wave --wave W-1 --run r1 --settle --wait 540 --json'))
  assert.ok(lines.includes('vsdd -C /proj gate wave --wave W-1 --run r1 --wait 540 --json'))
  assert.ok(lines.includes('vsdd -C /proj story new-fix --wave W-1.api --round 1 --run r1 --json'))
  assert.ok(lines.includes('vsdd -C /proj checkpoint wave --run r1 --json'))
  // The same gate lines without a repo argument: the two runs dictate one gate command.
  assert.deepEqual(
    clerkLines(without).filter((l) => /gate wave/.test(l)),
    lines.filter((l) => /gate wave/.test(l)),
  )
})

test('contract: every prompt begins with its method line, and the method names the data', async () => {
  const run = await runWave({ ...SCENARIOS.clean })
  relaysPassTheirSchemas(run)
  for (const call of run.calls) {
    const name = call.agentType.slice('vsdd-factory:'.length)
    assert.ok(fs.existsSync(path.join(AGENTS, `${name}.md`)), `agents/${name}.md is missing`)
    if (name === 'clerk') continue
    assert.match(call.prompt, /^Method: /, `${call.label}: no method line`)
    const method = /^Method: (\S+)\./m.exec(call.prompt)[1]
    assert.ok(fs.existsSync(path.join(METHODS, `${method}.md`)), `methods/${method}.md is missing`)
    const wanted = ((call.schema?.properties?.data || {}).required) || []
    const resultSection = fs.readFileSync(path.join(METHODS, `${method}.md`), 'utf8').split('## Result', 2)[1] || ''
    for (const field of wanted) {
      assert.ok(resultSection.includes(`\`${field}\``), `${method} does not name data.${field}`)
    }
    const agentSection = fs.readFileSync(path.join(AGENTS, `${name}.md`), 'utf8').split('## Method', 2)[1] || ''
    assert.ok(agentSection.includes(`\`${method}\``), `${name} does not list the method`)
  }
})

// ORCH-2298: the gate-passed close says the advisory findings' count and highest severity, and
// nothing of any finding.
test('wt::orc: the passed close says the advisory findings\' count and highest severity', async () => {
  const inject = (base) => ({ ...base, data: { ...(base.data || {}), findings: [
    waveFinding('code:adv-1', { spec_ref: '', repro: '' }),
    waveFinding('code:adv-2', { spec_ref: '', repro: '' }),
  ] } })
  const run = await runWave({ ...SCENARIOS.plain, steps: { 'review-adversary-l1-p1': inject } })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.summary,
    'Wave W-1 passed its gate after 1 round(s): nothing blocking; 2 advisory, the highest high.')
  assert.ok(!run.result.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!run.result.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// A finding the survey waived is neither counted nor named in the gate-passed close.
test('wt::orc-waived: a finding the survey waived is neither counted nor named', async () => {
  const run = await runWave({
    ...SCENARIOS.plain,
    survey: { ...(SCENARIOS.plain.survey || {}), waived: ['code:w1'] },
    steps: { 'review-adversary-l1-p1': (base) => ({ ...base, data: { ...(base.data || {}), findings: [waveFinding('code:w1')] } }) },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.summary, 'Wave W-1 passed its gate after 1 round(s).')
})
