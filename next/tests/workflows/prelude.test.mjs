// The prelude's own tests (prelude.md section 7): p1 to p15, each break beside its test.
// Run: node --test tests/workflows/prelude.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { runWorkflowFile, stampedTempWorkflow, minimal, surveyConfig, DeadAgentError } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(HERE, '..', '..')

// A stamped workflow in a fresh temporary directory; `body` runs with the prelude on its scope.
const stamped = (t, name, body) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-pt-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  return stampedTempWorkflow(dir, name, body)
}
const run = async (t, name, body, options = {}) => runWorkflowFile(await stamped(t, name, body), options)

// A blocking finding, every required key of schemas/finding.schema.json carried.
const finding = (extra = {}) => ({
  key: 'code:k1', title: 'A defect', severity: 'high', category: 'code', scope: 'unit',
  owner: 'implementer', location: { path: 'x.py' }, spec_ref: 'BC-1', repro: 'r', observed: 'o', expected: 'e',
  ...extra,
})
const walledFinding = () => finding({ key: 'holdout:h1', category: 'holdout', owner: 'product-owner', location: { path: '' } })

// A done step answer whose gates carry one entry per [subject, sha, extra]; data.units lists them.
const stepWithGates = (entries, units, head = 'h1') => (prompt, opts = {}) => {
  const v = minimal(opts.schema)
  v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
  v.status = 'done'
  v.summary = ''
  v.head = head
  v.gates = entries.map(([subject, sha, extra]) => gateEntry(subject, sha, { metrics: { missing: [] }, ...(extra || {}) }))
  v.data = { units }
  return v
}

function gateEntry(subject, sha, extra = {}) {
  return { ok: true, gate: 'green', subject, passed: true, sha, evidence: 'e', failures: [], ...extra }
}

// p1: emptyOf — the schema's empty object, null for a oneOf with a null branch.
test('p1. emptyOf: the survey config empties to null, empty string and three zeros; no schema, no throw', async (t) => {
  const res = await run(t, 'p1',
    `return { config: emptyOf(S_SURVEY).config, plain: emptyOf({ type: 'object', properties: { a: { type: 'string' } }, required: ['a'] }), none: emptyOf(undefined) }\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(
    JSON.stringify({ config: res.result.config, plain: res.result.plain, none: res.result.none }),
    JSON.stringify({
      config: {
        tier_override: null,
        review_rules: '',
        holdout: { mean_min: 0, must_pass_min: 0, stddev_max: 0 },
        notes: [],
        revise: {},
        guidance: '',
        frame: {},
      },
      plain: { a: '' },
      none: {},
    }),
  )
  // The break: drop the null clause and tier_override empties to ''.
  const broken = await run(t, 'p1b',
    `const s = JSON.parse(JSON.stringify(S_SURVEY))\ndelete s.properties.config.properties.tier_override.oneOf\nreturn emptyOf(s).config.tier_override\n`)
  assert.equal(broken.result, '')
})

// p2: gated() with each — the worked rows of RW section 6.
test('p2. gated with each: the worked rows (RW section 6)', async (t) => {
  const rows = [
    { a: [[['S-1', 'd1', { metrics: { missing: [] } }], ['S-2', 'd2', { metrics: { missing: [] } }]]], status: 'done' },
    { a: [[]], status: 'blocked', note: /no gate result was returned/ },
    { a: [[['S-1', 'd1', { metrics: { missing: [] } }], ['S-2', 'd9', { passed: false, metrics: { missing: [] } }]], [['S-2', 'd2', { metrics: { missing: [] } }]]], status: 'blocked', note: /S-1: no gate result this time/ },
    { a: [[['S-1', 'd1', { metrics: { missing: [] } }], ['S-2', 'd9', { passed: false, metrics: { missing: [] } }]], [['S-1', 'd1x', { metrics: { missing: [] } }], ['S-2', 'd2', { metrics: { missing: [] } }]]], status: 'done' },
    { a: [[['S-1', 'd9', { passed: false, metrics: { missing: [] } }], ['S-1', 'd1', { metrics: { missing: [] } }]]], status: 'done' },
    { a: [[['S-1', 'd1', { metrics: { missing: [] } }], ['S-1', 'd9', { passed: false, metrics: { missing: [] } }]]], status: 'blocked', note: /S-1: / },
    { a: [[['S-1', 'd1', { metrics: { missing: [] } }]]], noUnits: true, status: 'blocked', note: /S-1: passed, but its unit is not in data\.units/ },
    { a: [[['S-1', 'd1', { metrics: { missing: [{ need: 'ci' }] } }], ['S-2', 'd2', { metrics: { missing: [] } }]]], status: 'done' },
    { a: [[['S-1', 'd1', { metrics: { missing: [] } }]]], noMetrics: true, status: 'blocked', note: /the route still needs: unknown \(no result listed metrics\.missing\)/ },
    { a: [[['S-1', 'd1', { metrics: { missing: ['harness'] } }]]], status: 'blocked', note: /the route still needs: harness/ },
    { a: [[['S 1é', 'd1', { metrics: { missing: [] } }], ['../x', 'd2', { metrics: { missing: [] } }]]], status: 'done' },
  ]
  for (const [i, row] of rows.entries()) {
    let call = 0
    const prompts = []
    const res = await run(t, 'p2row',
      `RUN.wf = 'p2'\nRUN.limits.attempts = 3\n` +
      `const r = await gated('implementer', 'work', 'S-1.01', 'Do it.', 'green', { method: 'tdd', each: 'story' })\n` +
      `return { status: r.status, summary: r.summary }\n`,
      {
        agents: {
          '*': (prompt, opts) => {
            prompts.push(prompt)
            const attempt = row.a[Math.min(call, row.a.length - 1)]
            call++
            const v = minimal(opts.schema)
            v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
            v.status = 'done'; v.summary = ''; v.head = 'h1'
            v.gates = attempt.map(([s, sha, extra]) => gateEntry(s, sha, extra))
            v.data = { units: row.noUnits ? [] : attempt.map(([s]) => ({ id: s })) }
            if (row.noMetrics) for (const g of v.gates) delete g.metrics
            return v
          },
        },
      },
    )
    assert.equal(res.error, null, `row ${i + 1}: ${res.error}`)
    assert.equal(res.result.status, row.status, `row ${i + 1}: ${JSON.stringify(res.result)}`)
    // The row's own note travels to a retry's prompt (never another row's phrase).
    if (row.note) {
      const noted = prompts.filter((p) => p.includes('did not pass last time'))
      assert.ok(noted.length >= 1, `row ${i + 1}: no retry prompt carried a note`)
      assert.ok(
        noted.some((p) => row.note.test(p)),
        `row ${i + 1}: the note did not travel; got: ${noted.map((p) => p.split('\n')[2]).join(' | ').slice(-300)}`,
      )
    }
  }
})

// p3: the differential — gated(each) agrees with a second checker over every combination.
test('p3. gated with each: the differential over two subjects and a need, two attempts', async (t) => {
  // The checker is written from the sentence of prelude-steps.md: E1 the last entry of a subject
  // counts; E2 an entry passes when it passed and its unit is in data.units; E3 every subject any
  // attempt answered is answered again; E4 a need is missing when EVERY entry of this attempt with
  // an array metrics.missing lists it — two entries of one subject both count.
  const checker = (attempts) => {
    const seen = new Set()
    for (const entries of attempts) {
      const units = [...new Set(entries.filter((g) => !g.noUnit).map((g) => g.subject))]
      const last = new Map()
      for (const g of entries) last.set(g.subject, g)
      const bad = [...last.values()].filter((g) => !(g.passed && units.includes(g.subject)))
      const lists = entries.filter((g) => Array.isArray(g.metrics && g.metrics.missing)).map((g) => g.metrics.missing)
      const needs = lists.length ? lists.reduce((a, s) => a.filter((n) => s.includes(n))) : null
      const answeredAgain = [...seen].every((s) => last.has(s))
      for (const s of last.keys()) seen.add(s)
      // An attempt that measures and passes ends the run, as gated() returns at it.
      if (!last.size || bad.length || !answeredAgain || needs === null || needs.length) continue
      return true
    }
    return false
  }
  const shape = (kind) => ({
    'S-1 pass': { ok: true, gate: 'green', subject: 'S-1', passed: true, sha: 'd1', evidence: 'e', failures: [], metrics: { missing: ['n1'] } },
    'S-2 pass empty': { ok: true, gate: 'green', subject: 'S-2', passed: true, sha: 'd2', evidence: 'e', failures: [], metrics: { missing: [] } },
    'S-2 fail': { ok: true, gate: 'green', subject: 'S-2', passed: false, sha: 'd2', evidence: 'e', failures: ['f'], metrics: { missing: ['n1'] } },
    'S-2 pass no list': { ok: true, gate: 'green', subject: 'S-2', passed: true, sha: 'd3', evidence: 'e', failures: [], metrics: {} },
    'S-2 pass, unit absent': { ok: true, gate: 'green', subject: 'S-2', passed: true, sha: 'd4', evidence: 'e', failures: [], metrics: { missing: [] }, noUnit: true },
    'S-1 twice': [
      { ok: true, gate: 'green', subject: 'S-1', passed: true, sha: 'd1', evidence: 'e', failures: [], metrics: { missing: [] } },
      { ok: true, gate: 'green', subject: 'S-1', passed: true, sha: 'd5', evidence: 'e', failures: [], metrics: { missing: ['n1'] } },
    ],
  }[kind])
  for (const a1 of ['S-1 pass', 'S-1 twice', 'S-2 pass empty', 'S-2 fail', 'S-2 pass no list', 'S-2 pass, unit absent', 'none']) {
    for (const a2 of ['S-1 pass', 'S-1 twice', 'S-2 pass empty', 'S-2 fail', 'S-2 pass no list', 'S-2 pass, unit absent', 'none']) {
      const built = [a1, a2].map((k) => {
        if (k === 'none') return []
        const one = shape(k)
        return (Array.isArray(one) ? one : [one]).map((g) => JSON.parse(JSON.stringify(g)))
      })
      let call = 0
      const res = await run(t, 'p3row',
        `RUN.wf = 'p3'\n` +
        `const r = await gated('implementer', 'work', 'S-1.01', 'Do it.', 'green', { method: 'tdd', each: 'story' })\n` +
        `return { status: r.status }\n`,
        {
          agents: {
            '*': (prompt, opts) => {
              const attempt = built[Math.min(call, built.length - 1)]
              call++
              const v = minimal(opts.schema)
              v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
              v.status = 'done'; v.summary = ''; v.head = 'h1'
              v.gates = attempt.map((g) => JSON.parse(JSON.stringify(g)))
              v.data = { units: attempt.filter((g) => !g.noUnit).map((g) => ({ id: g.subject })) }
              return v
            },
          },
        },
      )
      assert.equal(res.error, null, String(res.error))
      assert.equal(res.result.status, checker(built) ? 'done' : 'blocked', `attempts ${JSON.stringify([a1, a2])}`)
    }
  }
})

// p4: without each, the answer at the head counts (the last entry whose sha is head, else the
// last) and its sha must equal head.
test('p4. gated single: the answer at the head counts (the last entry whose sha is head, else the last) and its sha is held to head', async (t) => {
  const stale = [['S-1.01', 'stale']]
  const runAt = (mode) => run(t, 'p4row',
    `RUN.wf = 'p4'\n` +
    `const r = await gated('implementer', 'work', 'S-1.01', 'Do it.', 'green', { method: 'tdd'${mode} })\n` +
    `return { status: r.status }\n`,
    { agents: { '*': stepWithGates(stale, [{ id: 'S-1.01' }]) } },
  )
  assert.equal((await runAt('')).result.status, 'blocked', 'a stale sha fails in single mode')
  assert.equal((await runAt(", each: 'story'")).result.status, 'done', 'with each the sha is not held to head')
})

// p5: direct — at the cap the arbiter is not called; one more fix and one more pass run.
test('p5. direct: exactly one more round, no arbiter', async (t) => {
  const script = (extra) =>
    `RUN.wf = 'p5'\n` +
    `const seen = { review: 0, fix: 0, arbitrate: 0 }\n` +
    `const finding = ${JSON.stringify(finding())}\n` +
    `const v = await converge({\n` +
    `  perimeter: 'story', subject: 'S-1.01', cap: 3, used: ${extra.used}, waived: [],${extra.direct ? ' direct: true,' : ''}\n` +
    `  review: async () => { seen.review++; return { ok: true, head: 'h1', findings: ${extra.clean ? 'seen.review > 1 ? [] : [finding]' : '[finding]'}, claim_checks: ${extra.clean ? 'seen.review > 1 ? [{ key: \'code:k1\', outcome: \'resolved\' }] : []' : '[]'}, coverage_missing: [] } },\n` +
    `  fix: async () => { seen.fix++; return { ok: true, resolutions: [] } },\n` +
    `  arbitrate: async () => { seen.arbitrate++; return { rulings: [] } },\n` +
    `})\n` +
    `return { outcome: v.outcome, reason: v.reason, rounds_used: v.rounds_used, seen }\n`
  const runCase = (extra) => run(t, 'p5row', script(extra))
  const blocked = await runCase({ used: 2, direct: true })
  assert.equal(blocked.result.outcome, 'blocked')
  assert.equal(blocked.result.reason, 'cap')
  assert.equal(JSON.stringify(blocked.result.seen), JSON.stringify({ review: 2, fix: 1, arbitrate: 0 }))
  const clean = await runCase({ used: 2, direct: true, clean: true })
  assert.equal(clean.result.outcome, 'converged')
  assert.equal(clean.result.rounds_used, 4)
  const arbitrated = await runCase({ used: 2 })
  assert.equal(arbitrated.result.seen.arbitrate, 1, 'the arbiter is asked without direct')
  const spent = await runCase({ used: 3, direct: true })
  assert.equal(JSON.stringify(spent.result.seen), JSON.stringify({ review: 0, fix: 0, arbitrate: 0 }))
  assert.equal(spent.result.outcome, 'blocked')
  const four = await runCase({ used: 0, direct: true })
  assert.equal(JSON.stringify(four.result.seen), JSON.stringify({ review: 4, fix: 3, arbitrate: 0 }))
})

// p6: the job line — JOB_COMMANDS and nothing else.
test('p6. the relay names a job by the command; other commands wait', async (t) => {
  const check = async (command) => {
    let mark = ''
    const res = await run(t, 'p6row',
      `await relay('x', 'S-1.01', ${JSON.stringify('vsdd ' + command)}, S_CLOSE, 'P')\nreturn 'ok'\n`,
      { agents: { '*': (prompt, opts) => { mark = prompt; return minimal(opts.schema) } } },
    )
    assert.equal(res.error, null, String(res.error))
    return mark.includes(' This command is a job.')
  }
  const jobs = ['gate red', 'gate green', 'gate wave', 'gate release', 'gate ingest', 'gate contracts', 'gate integration', 'gate sweep', 'story deliver', 'release', 'plan schedule', 'sync']
  for (const job of jobs) assert.equal(await check(job), true, `vsdd ${job} is a job`)
  for (const other of ['survey', 'checkpoint', 'gate demo', 'gate plan', 'releasex']) {
    assert.equal(await check(other), false, `vsdd ${other} is not a job`)
  }
  // The breaks: drop the line, or drop the space that separates it from the command.
  const text = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  assert.ok(text.includes(" This command is a job."), 'the job line is in the prelude')
  assert.ok(JOB_COMMANDS_IN(text), 'the line rides on JOB_COMMANDS')
  function JOB_COMMANDS_IN(source) {
    return source.includes('JOB_COMMANDS.some')
  }
})

// p7: runSpike's step key and label.
test('p7. runSpike: an empty key leaves --step out; a key labels the step, never the question', async (t) => {
  const calls = []
  const head = `RUN.id = 'r1'; RUN.dir = '/proj'; RUN.root = '/plugin'\n`
  const noKey = await run(t, 'p7a',
    head +
    `return await runSpike({ question: 'Why is the sky blue, in detail?', why_blocking: 'b', ref: '' }, '', 'S')\n`,
    { agents: { 'vsdd-factory:spike-runner': (prompt, opts) => { calls.push({ prompt, opts }); return null } } },
  )
  assert.equal(noKey.error, null, String(noKey.error))
  assert.equal(noKey.result.verdict, 'inconclusive', 'the quick spike keeps its inconclusive finding')
  assert.equal(calls.length, 1)
  assert.ok(calls[0].prompt.includes('First run: vsdd -C /proj spike open --run r1 --ref integration --json'), calls[0].prompt)
  assert.doesNotMatch(calls[0].prompt, /--step /, 'an empty step key must leave --step out')
  // The label carries the run id, which the spike-bounds rule's round parses back (WR-prelude-11).
  assert.match(calls[0].opts.label, /^spike 1 r1: Why is the sky blue/)
  // With a key: --step on the First run line; the label holds no word of the question.
  const keyed = await run(t, 'p7b',
    head +
    `return (await runSpike({ question: 'Why is the sky blue, in detail?', why_blocking: 'b', ref: 'main' }, 'wf/S-1.01/work.1', 'S')).question\n`,
    { agents: { 'vsdd-factory:spike-runner': (prompt, opts) => { calls.push({ prompt, opts }); return { ledger_id: 'SP-1', question: 'q', verdict: 'confirmed', answer: 'a', method: 'm', evidence: [], confidence: 0.9, cached: false } } } },
  )
  assert.equal(keyed.result, 'q')
  const keyedCall = calls[calls.length - 1]
  assert.ok(keyedCall.prompt.includes('First run: vsdd -C /proj spike open --run r1 --step wf/S-1.01/work.1 --ref main --json'), keyedCall.prompt)
  assert.equal(keyedCall.opts.label, 'spike 1 r1: wf/S-1.01/work.1')
})

// p8: runStories' share and charge.
test('p8. runStories: share 0 when the run takes no spikes; the charge reads counts, then the result', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-p8-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  const child = path.join(dir, 'kid.js')
  fs.writeFileSync(child, "export const meta = {\n  name: 'kid',\n  phases: [],\n}\nreturn { agents: 5, spikes: 0, share: args.limits ? args.limits.spikes_per_run : -1 }\n")
  const counter = path.join(dir, 'counter.js')
  fs.writeFileSync(counter, "export const meta = {\n  name: 'counter',\n  phases: [],\n}\nreturn { counts: { agents: 7, spikes: 1 } }\n")
  const throwing = path.join(dir, 'p8boom.js')
  fs.writeFileSync(throwing, "export const meta = {\n  name: 'p8boom',\n  phases: [],\n}\nthrow new Error('child boom')\n")
  const parent = async (childFile, body) => runWorkflowFile(await stamped(t, 'p8row', body), {
    agents: { '*': 'ok' },
    workflows: { 'vsdd-factory:story': childFile },
  })
  const counted = await parent(counter, `RUN.limits.spikes_per_run = 6\nawait runStories([{ id: 'S-1' }], {})\nreturn { agents: RUN.agents, spikes: RUN.spikes }\n`)
  assert.equal(counted.error, null, String(counted.error))
  assert.equal(counted.result.agents, 7, 'the child is charged counts.agents')
  assert.equal(counted.result.spikes, 1, 'the child is charged counts.spikes')
  const plain = await parent(child, `RUN.limits.spikes_per_run = 6\nawait runStories([{ id: 'S-1' }], {})\nreturn { agents: RUN.agents, spikes: RUN.spikes }\n`)
  assert.equal(plain.result.agents, 5, 'without counts the charge is r.agents')
  const thrown = await parent(throwing, `RUN.limits.spikes_per_run = 6\nawait runStories([{ id: 'S-1' }], {})\nreturn { agents: RUN.agents, spikes: RUN.spikes }\n`)
  assert.equal(thrown.result.agents, 40, 'a throwing child is charged the story budget')
  assert.equal(thrown.result.spikes, 0)
  // The share each child was given: limit 6, none used, three children: 2 each; six used: 1 each
  // (never 0 while the run takes spikes); the run takes no spikes: 0 (the break: Math.max(1, ..) alone).
  const share = async (limit, used) => {
    const run = await parent(child,
      `RUN.limits.spikes_per_run = ${limit}\nRUN.spikes = ${used}\n` +
      `const out = await runStories([{ id: 'S-1' }, { id: 'S-2' }, { id: 'S-3' }], {})\n` +
      `return { shares: out.results.map((r) => r.share) }\n`)
    assert.equal(run.error, null, String(run.error))
    return run.result.shares
  }
  assert.deepEqual(await share(6, 0), [2, 2, 2])
  assert.deepEqual(await share(6, 6), [1, 1, 1])
  assert.deepEqual(await share(0, 3), [0, 0, 0])
})

// p9: holdoutFindings without a threshold throws, naming it.
test('p9. holdoutFindings: no silent thresholds', async (t) => {
  const scores = [{ scenario: 's1', must_pass: true, ran: true, satisfaction: 0.5 }]
  const res = await run(t, 'p9',
    `const scores = JSON.parse(JSON.stringify(${JSON.stringify(scores)}))\n` +
    `const out = {}\n` +
    `out.full = holdoutFindings('S-1.01', scores, { mean_min: 0.5, must_pass_min: 0.6, stddev_max: 0.15 }).length\n` +
    `for (const key of ['mean_min', 'stddev_max', 'must_pass_min']) {\n` +
    `  const opts = { mean_min: 0.85, must_pass_min: 0.6, stddev_max: 0.15 }\n` +
    `  delete opts[key]\n` +
    `  try { holdoutFindings('S-1.01', scores, opts); out[key] = 'no throw' } catch (e) { out[key] = String(e.message) }\n` +
    `}\n` +
    `try { holdoutFindings('S-1.01', scores, { mean_min: '0.6', must_pass_min: 0.6, stddev_max: 0.15 }); out.text = 'no throw' } catch (e) { out.text = String(e.message) }\n` +
    `try { holdoutFindings('S-1.01', scores, { mean_min: NaN, must_pass_min: 0.6, stddev_max: 0.15 }); out.nan = 'no throw' } catch (e) { out.nan = String(e.message) }\n` +
    `out.atMean = holdoutFindings('S-1.01', [{ scenario: 's1', must_pass: true, ran: true, satisfaction: 0.85 }], { mean_min: 0.85, must_pass_min: 0.6, stddev_max: 0.15 }).length\n` +
    `out.atFloor = holdoutFindings('S-1.01', [{ scenario: 's1', must_pass: true, ran: true, satisfaction: 0.6 }], { mean_min: 0.5, must_pass_min: 0.6, stddev_max: 0.15 }).length\n` +
    `out.underFloor = holdoutFindings('S-1.01', [{ scenario: 's1', must_pass: true, ran: true, satisfaction: 0.59 }], { mean_min: 0.5, must_pass_min: 0.6, stddev_max: 0.15 }).length\n` +
    `return out\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(res.result.full, 1, 'a score under its floor makes one finding')
  for (const key of ['mean_min', 'stddev_max', 'must_pass_min']) {
    assert.match(res.result[key], new RegExp(`holdoutFindings\\(\\) was given no ${key}: pass the survey's config\\.holdout\\.`))
  }
  assert.match(res.result.text, /was given no mean_min/)
  assert.match(res.result.nan, /was given no mean_min/)
  assert.equal(res.result.atMean, 0, 'a score at mean_min makes no mean finding')
  assert.equal(res.result.atFloor, 0, 'a score exactly at must_pass_min makes no finding (WR-prelude-4)')
  assert.equal(res.result.underFloor, 1, 'a score just under the floor makes one finding')
})

// p10: the stampedTempWorkflow helper (L2-catchup-fix-2).
test('p10. stampedTempWorkflow: the body alone runs and sees the prelude; a bad name throws', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-p10-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  const file = stampedTempWorkflow(dir, 'p10-helper', `return { reserve: CLOSE_RESERVE, ok: typeof step === 'function' && typeof gated === 'function' }\n`)
  const out = await runWorkflowFile(file, {})
  assert.equal(out.error, null, String(out.error))
  assert.equal(out.result.reserve, 30)
  assert.equal(out.result.ok, true)
  assert.throws(() => stampedTempWorkflow(dir, '../escape', ''), /refuses the name/)
  const text = fs.readFileSync(file, 'utf8')
  assert.equal((text.match(/^\/\/ >>> stamped:prelude$/gm) || []).length, 1)
  // The closing marker stands on its own line: the prelude ends with a newline (WR-prelude-12).
  assert.equal((text.match(/^\/\/ <<< stamped:prelude$/gm) || []).length, 1)
  // The universal tests quote the markers nowhere else: the helper is their only stamping hand
  // (L2-catchup-fix-2). The harness holds the markers; no other test file may.
  for (const other of fs.readdirSync(HERE).filter((f) => f.endsWith('.test.mjs') && f !== 'prelude.test.mjs')) {
    const source = fs.readFileSync(path.join(HERE, other), 'utf8')
    assert.ok(!source.includes('// >>> stamped:prelude') && !source.includes('// <<< stamped:prelude'), `${other} quotes the stamped markers by hand`)
  }
  const pyTool = fs.readFileSync(path.join(ROOT, 'tests', 'unit', 'test_prelude_tool.py'), 'utf8')
  assert.ok(!pyTool.includes('// >>> stamped:prelude') && !pyTool.includes('// <<< stamped:prelude'), 'test_prelude_tool.py quotes the stamped markers by hand')
  void surveyConfig
})

// p11: the oneOf reading of the harness and both empty builders.
test('p11. the oneOf: exactly one branch; minimal first, alternate last; anyOf still throws', async (t) => {
  const { validateValue, minimal: mn, alternate: al } = await import('./harness.mjs')
  const tierOverride = {
    oneOf: [{ type: 'null' }, { type: 'object', properties: { model: { type: 'string' }, effort: { type: 'string' } }, required: ['model', 'effort'] }],
  }
  assert.doesNotThrow(() => validateValue(tierOverride, null, 'x'))
  assert.doesNotThrow(() => validateValue(tierOverride, { model: 'opus', effort: 'low' }, 'x'))
  assert.throws(() => validateValue(tierOverride, 'none', 'x'), /matches 0 of the 2 oneOf branches/)
  assert.throws(() => validateValue(tierOverride, { model: 7 }, 'x'), /matches 0 of the 2 oneOf branches/)
  // A value both branches take matches 2 of the 2 (the break: pass on any match).
  const doubled = { oneOf: [{ type: 'string' }, { type: 'string', enum: ['a'] }] }
  assert.throws(() => validateValue(doubled, 'a', 'x'), /matches 2 of the 2 oneOf branches/)
  assert.equal(mn(tierOverride), null)
  assert.equal(JSON.stringify(al(tierOverride)), JSON.stringify({ model: 'x', effort: 'x' }))
  // anyOf and a list of types still throw (5.1).
  assert.throws(() => validateValue({ anyOf: [{ type: 'string' }] }, 'x', 'y'), /unsupported schema type/)
  assert.throws(() => validateValue({ type: ['string', 'number'] }, 'x', 'y'), /unsupported schema type/)
})

// p12: the relay's prompt holds the two sentences of the clerk's Rules bullet.
test('p12. the clerk rule and the relay text agree, word for word', async (t) => {
  const clerk = fs.readFileSync(path.join(ROOT, 'plugins', 'vsdd-factory', 'agents', 'clerk.md'), 'utf8')
  const bullet = clerk.split('\n').find((l) => l.startsWith('- If the call is moved to the background'))
  assert.ok(bullet, 'clerk.md carries the background bullet')
  const two = bullet.replace(/^- /, '')
  let mark = ''
  const res = await run(t, 'p12row',
    `await relay('x', 'S-1.01', 'vsdd sync --json', S_CLOSE, 'P')\nreturn 'ok'\n`,
    { agents: { '*': (prompt, opts) => { mark = prompt; return minimal(opts.schema) } } },
  )
  assert.equal(res.error, null, String(res.error))
  assert.ok(mark.includes('If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches.'), 'the first sentence')
  assert.ok(mark.includes('Otherwise wait for it, as the notice says.'), 'the second sentence')
  // The bullet's sentences are the relay's, word for word: both halves of the bullet appear.
  for (const sentence of two.split('. ').filter(Boolean)) {
    assert.ok(mark.includes(sentence.replace(/\.$/, '')) || mark.includes(sentence), `the relay carries: ${sentence}`)
  }
})

// p13: the named spike (RW P2's worked cases).
test('p13. the named spike: open and close, prompts, schema, label, refusals', async (t) => {
  const calls = []
  const head = `RUN.id = 'r1'; RUN.dir = '/proj'; RUN.root = '/plugin'\n`
  const runOpen = await run(t, 'p13o',
    head +
    `const f = await runSpike({ question: 'the mission', ref: 'main' }, '', 'S', { name: 'n1', mode: 'open' })\n` +
    `return { f, spikes: RUN.spikes, agents: RUN.agents, tier: TIER[ROLE['spike-runner']] }\n`,
    { agents: { 'vsdd-factory:spike-runner': (prompt, opts) => { calls.push({ prompt, opts }); return { ledger_id: 'SP-1', question: 'q', verdict: 'confirmed', answer: 'the answer', method: 'm', evidence: [], confidence: 0.9, cached: false } } } },
  )
  assert.equal(runOpen.error, null, String(runOpen.error))
  assert.equal(runOpen.result.f.answer, 'the answer')
  assert.equal(runOpen.result.spikes, 1, 'the named spike counts in RUN.spikes')
  assert.equal(runOpen.result.agents, 1, 'the named spike counts in RUN.agents')
  const [openCall] = calls
  const lines = openCall.prompt.split('\n')
  assert.equal(lines[0], 'Method: spike. Read /plugin/methods/spike.md first.')
  assert.equal(lines[1], 'Named spike n1. Mission, or what to do in this session: the mission')
  assert.equal(lines[2], 'First run: vsdd -C /proj spike open --name n1 --run r1 --ref main --json')
  assert.equal(lines[3], 'If it refuses, return its finding (verdict "refused") and do nothing else.')
  assert.match(lines[4], /^Make one bounded increment in the worktree the reply names,/)
  assert.equal(openCall.opts.label, 'spike open n1')
  assert.equal(openCall.opts.isolation, 'worktree')
  assert.equal(openCall.opts.model, runOpen.result.tier.model, 'the named spike runs on the spike-runner tier')
  assert.equal(openCall.opts.effort, runOpen.result.tier.effort)
  assert.equal(JSON.stringify(openCall.opts.schema.required), JSON.stringify(['answer']))
  calls.length = 0
  const runClose = await run(t, 'p13c',
    head +
    `return await runSpike({ ref: '' }, '', 'S', { name: 'n1', mode: 'close' })\n`,
    { agents: { 'vsdd-factory:spike-runner': (prompt, opts) => { calls.push({ prompt, opts }); return null } } },
  )
  assert.equal(runClose.result, null, 'a dead runner of a named spike answers null')
  const closeCall = calls[calls.length - 1]
  const closeLines = closeCall.prompt.split('\n')
  assert.equal(closeLines[1], 'Close the named spike n1.')
  assert.equal(closeLines[3], 'If it refuses, return its finding (verdict "refused") and do nothing else.')
  // Line 6 (wf-spike-discover.md 3.1's words): no spike of that name was open.
  assert.match(closeLines[4], /^If its state is "opened", no spike of that name was open and this call opened an empty one:/)
  assert.ok(closeCall.prompt.includes('First run: vsdd -C /proj spike open --name n1 --run r1 --json'), closeCall.prompt)
  assert.equal(closeCall.opts.label, 'spike close n1')
  assert.equal(JSON.stringify(closeCall.opts.schema.required), JSON.stringify(['ledger_id', 'question', 'verdict', 'answer', 'method', 'evidence', 'confidence', 'cached']))
  const bad = await run(t, 'p13b',
    head +
    `const out = {}\n` +
    `try { await runSpike({}, '', 'S', { name: '../x', mode: 'open' }); out.name = 'started' } catch (e) { out.name = String(e.message) }\n` +
    `try { await runSpike({}, '', 'S', { name: 'n1', mode: 'attach' }); out.mode = 'started' } catch (e) { out.mode = String(e.message) }\n` +
    `return { spikes: RUN.spikes, agents: RUN.agents, out }\n`)
  assert.match(bad.result.out.name, /runSpike\(\) was given no usable spike name\./)
  assert.match(bad.result.out.mode, /runSpike\(\) mode is open or close\./)
  assert.equal(bad.result.spikes, 0, 'no counter moved before the refusals')
  assert.equal(bad.result.agents, 0)
})

// p14: walled() and converge's holder (RW P3's worked cases).
test('p14. walled and the holder rule', async (t) => {
  const cases = [
    { w: true, f: { category: 'holdout' } },
    { w: true, f: { location: { path: '.factory/holdout/a' } } },
    { w: true, f: { location: { path: 'holdout/a' } } },
    { w: true, f: { location: { path: 'holdout' } } },
    { w: true, f: { location: { path: '/p/.factory/holdout/a' } } },
    { w: true, f: { location: { path: 'C:\\p\\.factory\\holdout\\x' } } },
    { w: true, f: { location: { path: 'specs/../holdout/a' } } },
    { w: true, f: { location: { path: '.factory/../holdout/x' } } },
    { w: false, f: { location: { path: '.factory/holdoutx/a' } } },
    { w: false, f: { location: { path: '../holdout/a' } } },
    { w: false, f: { location: { path: '' } } },
    { w: false, f: null },
    { w: false, f: 'a string' },
    { w: false, f: {} },
  ]
  const walledRun = await run(t, 'p14a',
    `const cases = ${JSON.stringify(cases)}\n` +
    `const out = []\n` +
    `for (const c of cases) { let w = false\n  try { w = walled(c.f) } catch (e) { out.push('threw'); continue }\n  out.push(w === c.w ? 'ok' : 'wrong ' + JSON.stringify(c.f)) }\n` +
    `return out\n`)
  assert.equal(walledRun.error, null, String(walledRun.error))
  assert.equal(JSON.stringify(walledRun.result), JSON.stringify(cases.map(() => 'ok')))

  const script = (holder, plantExpr) =>
    `RUN.wf = 'p14'\n` +
    `const wl = ${JSON.stringify(walledFinding())}\n` +
    `const plain = ${JSON.stringify(finding())}\n` +
    `const seen = { fix: [], arbitrate: [], review: [] }\n` +
    `const v = await converge({\n` +
    `  perimeter: 'story', subject: 'S-1.01', cap: 2, used: 0, waived: [],${holder ? ' holder: true,' : ''}\n` +
    `  review: async (pass, claims) => { seen.review.push(JSON.parse(JSON.stringify(claims))); return { ok: true, head: 'h1', findings: ${plantExpr}, claim_checks: [], coverage_missing: [] } },\n` +
    `  fix: async (open) => { seen.fix.push(open.map((f) => f.key)); return { ok: true, resolutions: [] } },\n` +
    `  arbitrate: async (open) => { seen.arbitrate.push(open.map((f) => f.key)); return { rulings: [] } },\n` +
    `})\n` +
    `return { outcome: v.outcome, reason: v.reason, blocking: v.blocking.map((f) => f.key), seen, claims: v.blocking.filter((f) => f.category === 'holdout').length }\n`
  const pass1 = await run(t, 'p14b', script(false, 'JSON.parse(JSON.stringify([wl, plain]))'))
  assert.equal(pass1.error, null, String(pass1.error))
  assert.equal(JSON.stringify(pass1.result.seen.fix[0]), JSON.stringify(['code:k1']), 'the fixer saw the plain finding alone')
  // The arbiter's input hides the walled finding, and the walled claim travels as held (RW P3).
  assert.equal(JSON.stringify(pass1.result.seen.arbitrate), JSON.stringify([['code:k1']]), 'the arbiter saw the plain finding alone')
  const heldClaim = pass1.result.seen.review[1].find((c) => c.key === 'holdout:h1')
  assert.deepEqual({ ...heldClaim }, { key: 'holdout:h1', resolution: 'held', commit: '' }, 'the walled finding’s claim is held')
  const pass2 = await run(t, 'p14c', script(false, 'JSON.parse(JSON.stringify([wl]))'))
  assert.equal(pass2.error, null, String(pass2.error))
  assert.equal(pass2.result.outcome, 'blocked')
  assert.equal(pass2.result.reason, 'cap')
  assert.equal(JSON.stringify(pass2.result.seen.fix), JSON.stringify([]))
  assert.equal(JSON.stringify(pass2.result.seen.arbitrate), JSON.stringify([]))
  assert.ok(pass2.result.blocking.includes('holdout:h1'), 'the walled finding stays open')
  const holderRun = await run(t, 'p14d', script(true, 'JSON.parse(JSON.stringify([wl, plain]))'))
  assert.equal(JSON.stringify(holderRun.result.seen.fix[0]), JSON.stringify(['holdout:h1', 'code:k1']))
  // The holder's arbiter sees everything, and no claim is held.
  assert.equal(JSON.stringify(holderRun.result.seen.arbitrate), JSON.stringify([['holdout:h1', 'code:k1']]))
  assert.ok(!JSON.stringify(holderRun.result.seen.review).includes('"held"'), 'the holder claims no finding as held')
  // The rulings leave each key exactly once (WR-prelude-2's second part): the second fix call sees
  // the two keys alone, and the claims the third review reads carry each key once. v.blocking cannot
  // see a duplicate — pass 3 recomputes it from the review findings — so the break (a concat of the
  // walled findings under the holder) is caught here or not at all.
  assert.equal(JSON.stringify(holderRun.result.seen.fix[1]), JSON.stringify(['holdout:h1', 'code:k1']), 'the holder fixed a walled finding twice')
  const claimedKeys = holderRun.result.seen.review[2].map((c) => c.key)
  // JSON forms, not assert.deepEqual: the run's objects answer in the harness's own realm, and a
  // deepStrictEqual of their arrays against a local array fails on the realm alone.
  assert.equal(JSON.stringify(claimedKeys), JSON.stringify(['holdout:h1', 'code:k1']), 'the third review read a duplicated claim')
  // The holder's open list carries no duplicate after the rulings (WR-prelude-2's second part).
  assert.equal(holderRun.result.blocking.filter((k) => k === 'holdout:h1').length, 1, 'the holder duplicates a walled finding')

  // The fixer reads open as the rulings left it: a finding the arbiter dismissed is not fixed
  // again (WR-prelude-2's first part). Cap 2, two plain findings, the first disputed and ruled
  // not_defect at the cap: the second fix call sees the surviving finding alone.
  const disputeScript =
    `RUN.wf = 'p14'\n` +
    `const a = ${JSON.stringify(finding({ key: 'code:k1' }))}\n` +
    `const b = ${JSON.stringify(finding({ key: 'code:b2' }))}\n` +
    `const seen = { fix: [] }\n` +
    `const v = await converge({\n` +
    `  perimeter: 'story', subject: 'S-1.01', cap: 2, used: 0, waived: [],\n` +
    `  review: async () => ({ ok: true, head: 'h1', findings: [JSON.parse(JSON.stringify(a)), JSON.parse(JSON.stringify(b))], claim_checks: [], coverage_missing: [] }),\n` +
    `  fix: async (open) => { seen.fix.push(open.map((f) => f.key)); return { ok: true, resolutions: [{ key: 'code:k1', resolution: 'disputed', commit: '', note: 'checked; not a defect' }] } },\n` +
    `  arbitrate: async (open) => ({ rulings: open.map((f) => ({ key: f.key, ruling: f.key === 'code:k1' ? 'not_defect' : 'defect', reason: 'the dispute stands' })) }),\n` +
    `})\n` +
    `return { outcome: v.outcome, reason: v.reason, blocking: v.blocking.map((f) => f.key), seen }\n`
  const drop = await run(t, 'p14e', disputeScript)
  assert.equal(drop.error, null, String(drop.error))
  assert.equal(JSON.stringify(drop.result.seen.fix), JSON.stringify([['code:k1', 'code:b2'], ['code:b2']]), 'the fixer fixed the dismissed finding again')
  assert.equal(drop.result.outcome, 'blocked')
  assert.equal(JSON.stringify(drop.result.blocking), JSON.stringify(['code:b2']))

  // The held claim comes before any dispute (WR-prelude-C2-3): a fixer that
  // disputes the walled key it was never shown leaves no note for the arbiter,
  // and the walled finding is never dismissed, whatever its ruling.
  const notNoteScript =
    `RUN.wf = 'p14'\n` +
    `const wl = ${JSON.stringify(walledFinding())}\n` +
    `const plain = ${JSON.stringify(finding())}\n` +
    `const seen = { notes: [] }\n` +
    `const v = await converge({\n` +
    `  perimeter: 'story', subject: 'S-1.01', cap: 2, used: 0, waived: [],\n` +
    `  review: async () => ({ ok: true, head: 'h1', findings: [JSON.parse(JSON.stringify(wl)), JSON.parse(JSON.stringify(plain))], claim_checks: [], coverage_missing: [] }),\n` +
    `  fix: async () => ({ ok: true, resolutions: [` +
    `    { key: 'holdout:h1', resolution: 'disputed', commit: '', note: 'scenario text' },` +
    `    { key: 'code:k1', resolution: 'disputed', commit: '', note: 'n' }] }),\n` +
    `  arbitrate: async (open, pass, notes) => { seen.notes.push(Array.from(notes || [], (p) => [p[0], p[1]])); return { rulings: [` +
    `    { key: 'holdout:h1', ruling: 'not_defect', reason: 'r' },` +
    `    { key: 'code:k1', ruling: 'not_defect', reason: 'r' }] } },\n` +
    `})\n` +
    `return { outcome: v.outcome, reason: v.reason, blocking: v.blocking.map((f) => f.key), dismissed: v.dismissed, seen }\n`
  const notNote = await run(t, 'p14f', notNoteScript)
  assert.equal(notNote.error, null, String(notNote.error))
  assert.equal(
    JSON.stringify(notNote.result.seen.notes),
    JSON.stringify([[['code:k1', 'n']]]),
    'the arbiter read the plain key’s note alone, no walled key',
  )
  assert.equal(
    JSON.stringify(notNote.result.dismissed.map((d) => d.key)),
    JSON.stringify(['code:k1']),
    'the walled finding was never dismissed',
  )
  assert.ok(notNote.result.blocking.includes('holdout:h1'), 'the walled finding stays open')
})

// p15: step() refuses a review, fix or arbitrate result whose identity lacks
// the loop and pass it was given (ORCH-33).
test('p15. step: a result with a pass echoes the loop and pass its brief gave it', async (t) => {
  const echo = (mutate) => (prompt, opts) => {
    const v = minimal(opts.schema)
    v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    if (mutate) mutate(v.step)
    v.status = 'done'
    v.summary = ''
    return v
  }
  const body = (pass) =>
    `RUN.wf = 'p15'\n` +
    `const r = await step('code-reviewer', 'review-1', 'S-1.01', 'Do it.', { method: 'tdd'${pass ? ', pass: 1' : ''} })\n` +
    `return { status: r.status, summary: r.summary, step: r.step, agents: RUN.agents }\n`
  // (a) the first result carries no loop and pass: not used, the step started
  // again; the second echoes them and is used. RUN.agents is 2.
  let calls = 0
  const first = await run(t, 'p15a', body(true), {
    agents: { '*': echo((s) => { if (++calls === 1) { delete s.loop; delete s.pass } }) },
  })
  assert.equal(first.error, null, String(first.error))
  assert.equal(first.result.status, 'done')
  assert.equal(first.result.step.loop, 1)
  assert.equal(first.result.step.pass, 1)
  assert.equal(first.result.agents, 2, `the refused result counts against the attempts (${first.result.agents})`)
  // (b) the same with a pass of another number on the first call.
  calls = 0
  const other = await run(t, 'p15b', body(true), {
    agents: { '*': echo((s) => { if (++calls === 1) s.pass = 2 }) },
  })
  assert.equal(other.error, null, String(other.error))
  assert.equal(other.result.status, 'done')
  assert.equal(other.result.step.pass, 1)
  assert.equal(other.result.agents, 2)
  // (c) every call wrong: the step ends failed with that sentence after
  // RUN.limits.attempts calls.
  const bad = await run(t, 'p15c', body(true), {
    agents: { '*': echo((s) => { delete s.loop; delete s.pass }) },
  })
  assert.equal(bad.error, null, String(bad.error))
  assert.equal(bad.result.status, 'failed')
  assert.equal(bad.result.summary, 'The step returned no usable result.')
  assert.equal(bad.result.agents, 2, 'RUN.limits.attempts is 2')
  // (d) a plain step (no pass) is judged as now: a result without loop and
  // pass is used at once, and so is one that carries them unasked.
  const plain = await run(t, 'p15d', body(false), {
    agents: { '*': echo((s) => { delete s.loop; delete s.pass }) },
  })
  assert.equal(plain.error, null, String(plain.error))
  assert.equal(plain.result.status, 'done')
  assert.equal(plain.result.agents, 1, 'a plain step takes the first result')
  const unasked = await run(t, 'p15e', body(false), {
    agents: { '*': echo((s) => { s.loop = 1; s.pass = 1 }) },
  })
  assert.equal(unasked.error, null, String(unasked.error))
  assert.equal(unasked.result.status, 'done')
  assert.equal(unasked.result.agents, 1, 'loop and pass carried unasked are not refused')
})

// p15 (ORCH-1552): a step whose agent ended without a recorded result is never passed over in
// silence. The next attempt's task carries the last refusal's sentence, the identity of that
// attempt carries `attempt`, and the loss record carries the attempt and the refusal's sentence,
// so the story's end can name the step and the cause.
test('p15. step: the lost step starts again with the refusal\'s sentence, the attempt in its identity, and the cause on its record', async (t) => {
  const body = `const r = await step('code-reviewer', 'review-1', 'S-1.01', 'Do it.', { method: 'tdd' })\n` +
    `return { status: r.status, summary: r.summary, step: r.step, refused: r.refused }\n`
  // (a) a dead agent, twice: the second attempt's task carries the refusal's sentence, and the
  // loss record carries the attempt and the cause.
  const dead = await run(t, 'p15f', body, { agents: { '*': () => { throw new DeadAgentError('the agent died') } } })
  assert.equal(dead.error, null, String(dead.error))
  assert.equal(dead.result.status, 'failed')
  assert.equal(dead.result.step.attempt, 2, JSON.stringify(dead.result.step))
  assert.equal(dead.result.refused, 'the agent ended without a recorded result', String(dead.result.refused))
  assert.equal(dead.calls.length, 2, 'RUN.limits.attempts is 2')
  assert.ok(dead.calls[0].prompt.includes('The step\'s last attempt was refused:') === false, dead.calls[0].prompt)
  assert.ok(dead.calls[1].prompt.includes('The step\'s last attempt was refused: the agent ended without a recorded result'), dead.calls[1].prompt)
  // the sentence the second attempt starts with is one sentence of its own: the refusal's sentence
  // carries its full stop before the run-again word (co-final-product-336-C1-1).
  assert.ok(dead.calls[1].prompt.includes('The step\'s last attempt was refused: the agent ended without a recorded result. Start the step again; the store holds every result to its limits.'), dead.calls[1].prompt)
  // (b) a result that does not name this step is refused in so many words: the record carries the
  // sentence, the next attempt's task says it. (The platform never sends a result carrying an error
  // key: the store's refusal is a hook block the agent reads, and an ended agent arrives as null.)
  let calls = 0
  const refusedEcho = (prompt, opts) => {
    const v = minimal(opts.schema)
    v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    if (++calls === 1) v.step.name = 'someone-else'
    v.status = 'done'
    v.summary = ''
    return v
  }
  const said = await run(t, 'p15g', body, { agents: { '*': refusedEcho } })
  assert.equal(said.error, null, String(said.error))
  assert.equal(said.result.status, 'done')
  assert.equal(said.calls.length, 2, 'the refused result counts against the attempts')
  assert.ok(said.calls[1].prompt.includes('The step\'s last attempt was refused: the result the agent returned does not name this step. Start the step again'), said.calls[1].prompt)
  // (e) a result that names another step and carries an error key (ORCH-1851): the step is started
  // again, the result is not taken, and the key's words stand in no task and on no record.
  const KEY = 'THE AGENTS OWN ERROR WORDS ' + 'z'.repeat(240)
  const keyedEcho = (prompt, opts) => {
    const v = minimal(opts.schema)
    v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    v.error = KEY
    v.status = 'done'
    v.summary = ''
    v.step.name = 'someone-else'
    return v
  }
  const keyed = await run(t, 'p15i', body, { agents: { '*': keyedEcho } })
  assert.equal(keyed.error, null, String(keyed.error))
  assert.equal(keyed.result.status, 'failed', JSON.stringify(keyed.result))
  assert.equal(keyed.calls.length, 2, 'the step is started again although the result carries an error key')
  assert.equal(keyed.result.refused, 'the result the agent returned does not name this step', String(keyed.result.refused))
  for (const c of keyed.calls) assert.ok(!c.prompt.includes(KEY), c.prompt)
  assert.ok(keyed.calls[1].prompt.includes('was refused: the result the agent returned does not name this step. Start'), keyed.calls[1].prompt)
  // (c) the retry's identity carries the attempt: the brief asks for it back, unchanged.
  assert.ok(dead.calls[1].prompt.includes('"attempt":2'), dead.calls[1].prompt.slice(0, 400))
  // (d) an unusable answer, then a usable needs_spike answer: the attempt after the spike is not
  // told of the refusal again (co-final-product-336-C1-1).
  let tries = 0
  const spikeThenDone = (prompt, opts) => {
    const v = minimal(opts.schema)
    v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    tries++
    if (tries === 1) { v.step.name = 'someone-else'; return v } // an unusable answer: the identity names another step
    if (tries === 2) {
      v.status = 'needs_spike'
      v.spike_request = { question: 'which format?', why_blocking: 'undocumented', kind: 'experiment' }
      return v
    }
    v.status = 'done'
    v.summary = ''
    return v
  }
  const spiked = await run(t, 'p15h',
    `RUN.wf = 'p15'\n` +
    `const r = await step('code-reviewer', 'review-1', 'S-1.01', 'Do it.', { method: 'tdd' })\n` +
    `return { status: r.status }\n`,
    { agents: { '*': spikeThenDone, 'vsdd-factory:spike-runner': () => ({ ledger_id: '', question: 'which format?', verdict: 'confirmed', answer: 'a', method: '', evidence: [], confidence: 0, cached: false }) } })
  assert.equal(spiked.error, null, String(spiked.error))
  assert.equal(spiked.result.status, 'done', String(spiked.error))
  const thirdPrompt = spiked.calls.filter((c) => c.prompt.includes('Return step = '))[2]
  assert.ok(thirdPrompt, 'the step ran a third attempt after the spike')
  assert.ok(thirdPrompt.prompt.includes('The step\'s last attempt was refused:') === false, thirdPrompt.prompt)
})

// p16: brief names the limits the store holds, with the summary cap stamped from the step-record
// schema (ORCH-44). The number is read back from the brief and held to the schema's own, so a cap
// typed as another (instead of the stamped literal) fails here.
test('p16. brief states the limits the store holds, its summary cap the schema cap', async (t) => {
  const schema = JSON.parse(
    fs.readFileSync(path.join(ROOT, 'plugins', 'vsdd-factory', 'schemas', 'step-result.schema.json'), 'utf8'),
  )
  const cap = schema.properties.summary.maxLength
  assert.equal(cap, 600, 'the step-result schema lost its summary cap')
  const res = await run(t, 'p16',
    `return brief({ run: 'r1', workflow: 'w', name: 'n', subject: 's' }, 1, 'Do it.', [], ` +
      `{ method: 'tdd', closing: 'gate green --json' })\n`)
  assert.equal(res.error, null, String(res.error))
  const text = res.result
  const stated = /summary is at most (\d+) characters/.exec(text)
  assert.ok(stated, `the brief states no summary cap:\n${text}`)
  assert.equal(
    Number(stated[1]),
    cap,
    `the brief's summary cap (${stated[1]}) is not the step-result schema's (${cap})`,
  )
  assert.match(text, /data is present \(an empty object where the method names none\)/)
  assert.match(text, /every gate entry is the gate's output whole/)
  // The sentence joins the Return-step line, one line of the brief, for every step.
  const returnLine = text.split('\n').find((l) => l.startsWith('Return step = '))
  assert.ok(returnLine, `no Return-step line in the brief:\n${text}`)
  assert.match(returnLine, /at most \d+ characters/, 'the limits sentence does not ride the Return-step line')
})

// p17: the relay's own check of the required keys, at every depth the schema
// names (ORCH-205). The first lost key travels as a dotted path; a value of
// the wrong type is the key lost; a oneOf of null and one other type keeps
// its null. In the harness the platform's validation refuses a lost key
// before relay sees it (the same refusal, named, is asserted in the
// scenario tests); the relay's check is the second belt on the live platform.
test('p17. relay: the lost key of a relayed answer is named', async (t) => {
  const probe = await run(t, 'p17',
    `const base = emptyOf(S_SURVEY)\n` +
    `base.ok = true\n` +
    `base.config = ${JSON.stringify(surveyConfig())}\n` +
    `const out = {}\n` +
    `out.whole = lostKey(S_SURVEY, base, '')\n` +
    `const noFrame = JSON.parse(JSON.stringify(base)); delete noFrame.config.frame\n` +
    `out.frame = lostKey(S_SURVEY, noFrame, '')\n` +
    `const noNotes = JSON.parse(JSON.stringify(base)); delete noNotes.config.notes\n` +
    `out.notes = lostKey(S_SURVEY, noNotes, '')\n` +
    `const noDepth = JSON.parse(JSON.stringify(base)); delete noDepth.config.holdout.stddev_max\n` +
    `out.stddev = lostKey(S_SURVEY, noDepth, '')\n` +
    `const stringFrame = JSON.parse(JSON.stringify(base)); stringFrame.config.frame = 'yes'\n` +
    `out.stringFrame = lostKey(S_SURVEY, stringFrame, '')\n` +
    `return out\n`)
  assert.equal(probe.error, null, String(probe.error))
  assert.equal(JSON.stringify(probe.result), JSON.stringify({
    whole: '', frame: 'config.frame', notes: 'config.notes',
    stddev: 'config.holdout.stddev_max', stringFrame: 'config.frame',
  }))
  // The relay asks once more for a lost key, as it does for no answer, and its
  // fallback after two asks names what was lost: a dead clerk twice, whose
  // empty answer carries the four members' empty forms (the harness's
  // validator refuses the misshapen answer first on the live path).
  let calls = 0
  const res = await run(t, 'p17b',
    `RUN.wf = 'p17b'\n` +
    `const r = await relay('survey', '', 'vsdd survey spec --wait 540 --json', S_SURVEY, 'P')\n` +
    `return { ok: r.ok, error: r.error, config: r.config }\n`,
    { agents: { 'vsdd-factory:clerk': (prompt, opts) => { calls++; return calls === 1 ? null : minimal(opts.schema) } } },
  )
  assert.equal(res.error, null, String(res.error))
  assert.equal(calls, 2, 'the clerk answered again after the dead first ask')
  assert.equal(res.result.error, '', 'the second answer is used whole, no lost-key word')
  assert.equal(JSON.stringify(res.result.config.frame), '{}', 'the answer is used whole')
  const silent = await run(t, 'p17c',
    `RUN.wf = 'p17c'\n` +
    `const r = await relay('survey', '', 'vsdd survey spec --wait 540 --json', S_SURVEY, 'P')\n` +
    `return { ok: r.ok, error: r.error, config: r.config }\n`,
    { agents: { 'vsdd-factory:clerk': () => null } },
  )
  assert.equal(silent.result.ok, false)
  assert.equal(silent.result.error, 'The clerk step returned nothing, twice.')
  assert.equal(silent.result.config.notes.length, 0, 'the empty forms of the four members')
  assert.equal(JSON.stringify(silent.result.config.revise), '{}')
  assert.equal(JSON.stringify(silent.result.config.frame), '{}')
})

// p16: parseArgs, the reader's table of cases (ORCH-636). `guidance=` is the one name
// whose value is prose: its value runs to the next <name>= of the names list or to the
// end of the line, so a typed sentence stays one direction and its tail is not read as
// the main argument (the tail's second change request). Every line that holds no
// guidance= parses as before, and an object rides through unchanged.
test('p16. parseArgs: the guidance= value is prose to the next name= or the line\'s end', async (t) => {
  const names = ['intent', 'severity', 'guidance', 'amend', 'cycle', 'repo']
  const cases = [
    // [raw, expected]
    ['guidance=This change touches no contract: write the criterion under AC-1',
      { guidance: 'This change touches no contract: write the criterion under AC-1' }],
    ['guidance=add the tests for the edge case intent=bug-fix',
      { guidance: 'add the tests for the edge case', intent: 'bug-fix' }],
    ['Fix the logout redirect guidance=keep the query parameters',
      { guidance: 'keep the query parameters', request: 'Fix the logout redirect' }],
    ['Fix the logout redirect',
      { request: 'Fix the logout redirect' }],
    ['CSV broke extra=1 intent=bug-fix',
      { request: 'CSV broke extra=1', intent: 'bug-fix' }],
    ['guidance=first guidance=second',
      { guidance: 'first second' }],
    ['guidance=a repo=twin b',
      { guidance: 'a', repo: 'twin', request: 'b' }],
    ['guidance=wait on not=Surely now',
      { guidance: 'wait on not=Surely now' }],
    ['',
      {}],
  ]
  const res = await run(t, 'p16',
    `const cases = ${JSON.stringify(cases)}\n` +
    `const names = ${JSON.stringify(names)}\n` +
    `return { parsed: cases.map(([raw, want]) => parseArgs(raw, 'request', names)), object: parseArgs({ request: 'plain object', guidance: 'typed' }, 'request', names) }\n`)
  assert.equal(res.error, null, String(res.error))
  // Cross-realm objects: compared by their sorted entries, not by identity.
  const canon = (o) => JSON.stringify(Object.keys(o).sort().map((k) => [k, o[k]]))
  assert.equal(res.result.parsed.map(canon).join('|'), cases.map(([, want]) => canon(want)).join('|'))
  // The object form rides through unchanged, whatever names the caller holds.
  assert.equal(JSON.stringify(res.result.object), JSON.stringify({ request: 'plain object', guidance: 'typed' }))
})

// p17: withStoppedWords — the stopped end's sentence (ORCH-765). A next that carries
// args names the driver, which hands next.args to the workflow whole, and no argument
// is written into the line (co-final-product-270-r3-C1-2); 'again' is the run's own
// command alone when the next carries no args; the human reason is cut so the sentence
// stays within 300 characters; and where the summary already ends with the script's own
// run-again sentence for that command, it stays word for word and only the remark that
// no record of the run is read joins it.
test('p17. withStoppedWords: a next with args names the driver, no again for another workflow, the reason cut, the own run-again sentence kept', async (t) => {
  const res = await run(t, 'p17',
    `RUN.wf = 'feature'\n` +
    `const withArgs = withStoppedWords('partial', 'A paragraph.', { kind: 'workflow', command: 'feature', args: { amend: true, cycle: 'c-2' } })\n` +
    `const foreign = withStoppedWords('partial', 'A paragraph.', { kind: 'workflow', command: 'plan' })\n` +
    `const long = withStoppedWords('partial', 'A paragraph.', { kind: 'human', args: { reason: 'r'.repeat(700) } })\n` +
    `RUN.wf = 'multi'\n` +
    `const double = withStoppedWords('partial', "The hub's stories did not all finish (1 of 1). Run /vsdd-factory:multi again.", { kind: 'workflow', command: 'multi' })\n` +
    `const done = withStoppedWords('done', 'A paragraph.', { kind: 'workflow', command: 'multi' })\n` +
    `const failed = withStoppedWords('failed', 'A paragraph.', { kind: 'workflow', command: 'multi' })\n` +
    `const humanEnd = withStoppedWords('needs_human', 'A paragraph.', { kind: 'workflow', command: 'multi' })\n` +
    `const noNext = withStoppedWords('blocked', 'A paragraph.', { kind: '' })\n` +
    `return { withArgs, foreign, long, double, done, failed, humanEnd, noNext }\n`)
  assert.equal(res.error, null, String(res.error))
  // A next that carries args names the driver and writes no argument.
  assert.equal(res.result.withArgs, 'A paragraph. The run stopped before its end: run /vsdd-factory:drive; read no record of the run.')
  // Another workflow's next, no args: named without 'again'.
  assert.equal(res.result.foreign, 'A paragraph. The run stopped before its end: run /vsdd-factory:plan; read no record of the run.')
  // A long human reason is cut: the sentence stays within 300 characters, the summary within the result's 600.
  assert.ok(res.result.long.length <= 313, String(res.result.long.length))
  assert.ok(res.result.long.startsWith('A paragraph. The run stopped before its end: the next step asks a person: '), res.result.long)
  assert.ok(res.result.long.endsWith('; read no record of the run.'), res.result.long)
  assert.ok(!res.result.long.includes('r'.repeat(300)), 'the reason rode whole')
  // The script's own run-again sentence stays word for word; the no-record remark follows it as a sentence of its own.
  assert.equal(res.result.double, "The hub's stories did not all finish (1 of 1). Run /vsdd-factory:multi again. Read no record of the run.")
  // A done, failed or needs_human end and a next that names nothing carry no sentence.
  assert.equal(res.result.done, 'A paragraph.')
  assert.equal(res.result.failed, 'A paragraph.')
  assert.equal(res.result.humanEnd, 'A paragraph.')
  assert.equal(res.result.noNext, 'A paragraph.')
})

// p17: the summary cut for the sentence (co-final-product-270-r3, ORCH-1586 b): the cut
// lands at a word's end and carries the one mark, and the sentence stands whole at the end,
// the result within its 600 characters.
test('p17. withStoppedWords: the summary cut for the sentence stands at a word\'s end and carries the mark', async (t) => {
  const prose = 'word '.repeat(120).trimEnd() // 599 characters of words
  const res = await run(t, 'p17cut',
    `RUN.wf = 'feature'\n` +
    `const prose = ${JSON.stringify(prose)}\n` +
    `const cut = withStoppedWords('partial', prose, { kind: 'workflow', command: 'feature' })\n` +
    `const whole = withStoppedWords('partial', 'A short paragraph.', { kind: 'workflow', command: 'feature' })\n` +
    `return { cut, whole, inLength: prose.length, outLength: cut.length }\n`)
  assert.equal(res.error, null, String(res.error))
  const out = res.result.cut
  assert.ok(res.result.inLength === 599, String(res.result.inLength))
  assert.ok(out.length <= 600, `${out.length}: ${out}`)
  assert.ok(out.endsWith('The run stopped before its end: run /vsdd-factory:feature again; read no record of the run.'), out)
  // the cut is spoken: the one mark stands where the summary was shortened
  const markAt = out.indexOf(' [...]')
  assert.ok(markAt > 0, out)
  assert.ok(out.slice(0, markAt).length < 599, 'the mark stands outside the summary it shortened')
  // the cut lands at a word's end: the shortened text is a whole-word prefix of the summary
  const shortened = out.slice(0, markAt)
  assert.ok(prose.startsWith(shortened), out)
  assert.notEqual(shortened.charAt(shortened.length - 1), ' ', out)
  assert.equal(prose.charAt(shortened.length), ' ', out)
  // a summary that leaves room is not cut and carries no mark
  assert.equal(res.result.whole, 'A short paragraph. The run stopped before its end: run /vsdd-factory:feature again; read no record of the run.')
  // the two edges of the cut (co-final-product-270-r3-C1-3): a summary whose join is
  // exactly 600 comes back whole with no mark, and one character more is cut at a
  // word's end and carries the mark — both within the result's 600 characters.
  const edges = await run(t, 'p17edges',
    `RUN.wf = 'feature'\n` +
    `const sentence = withStoppedWords('partial', '', { kind: 'workflow', command: 'feature' })\n` +
    `const wide = 'word '.repeat(130)\n` +
    `const wholeInput = wide.slice(0, 599 - sentence.length)\n` +
    `const cutInput = wide.slice(0, 600 - sentence.length)\n` +
    `const whole = withStoppedWords('partial', wholeInput, { kind: 'workflow', command: 'feature' })\n` +
    `const cut = withStoppedWords('partial', cutInput, { kind: 'workflow', command: 'feature' })\n` +
    `return { width: sentence.length, wholeLength: whole.length, whole, cut, wholeInput: wholeInput, cutInput: cutInput, wholeInputLength: wholeInput.length, cutInputLength: cutInput.length }\n`)
  assert.equal(edges.error, null, String(edges.error))
  assert.ok(edges.result.width > 0 && edges.result.width < 600, String(edges.result.width))
  assert.equal(edges.result.wholeInputLength, 599 - edges.result.width, String(edges.result.wholeInputLength))
  assert.equal(edges.result.wholeLength, 600, String(edges.result.wholeLength))
  assert.ok(!edges.result.whole.includes(' [...]'), edges.result.whole)
  assert.ok(edges.result.cutInputLength === 600 - edges.result.width, String(edges.result.cutInputLength))
  assert.ok(edges.result.cut.length <= 600, String(edges.result.cut.length))
  assert.ok(edges.result.cut.includes(' [...]'), edges.result.cut)
  assert.ok(edges.result.cut.endsWith('The run stopped before its end: run /vsdd-factory:feature again; read no record of the run.'), edges.result.cut)
  const cutHead = edges.result.cut.slice(0, edges.result.cut.indexOf(' [...]'))
  assert.ok(cutHead.length < edges.result.cutInputLength, edges.result.cut)
  assert.ok(edges.result.cutInput.startsWith(cutHead), edges.result.cut)
  assert.notEqual(cutHead.charAt(cutHead.length - 1), ' ', edges.result.cut)
})

// p17 (co-final-product-270-r3-C1-2): the kept branch is bounded. A summary that already
// ends with the script's own run-again sentence keeps that sentence word for word, and
// where the joined text would pass the result's 600 the text before the sentence is cut
// at a word's end and marked, so the result never passes 600.
test('p17. withStoppedWords: a 600-character summary that ends with the script\'s own run-again sentence stays within 600', async (t) => {
  const res = await run(t, 'p17kept',
    `RUN.wf = 'wave'\n` +
    `const own = 'Run /vsdd-factory:wave W-2 again.'\n` +
    `let pad = 'abcdefgh. '\n` +
    `while (pad.length < 600 - own.length) pad += 'abcdefgh. '\n` +
    `pad = pad.slice(0, 600 - own.length - 2) + '. '\n` +
    `const s600 = pad + own\n` +
    `const kept = withStoppedWords('partial', s600, { kind: 'workflow', command: 'wave' })\n` +
    `return { inputLength: s600.length, kept, padLength: pad.length }\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(res.result.inputLength, 600, String(res.result.inputLength))
  const out = res.result.kept
  assert.ok(out.length <= 600, `${out.length}: ${out}`)
  assert.ok(out.endsWith('Run /vsdd-factory:wave W-2 again. Read no record of the run.'), out)
  // the own sentence stands whole, exactly once
  const own = 'Run /vsdd-factory:wave W-2 again.'
  assert.equal(out.indexOf(own), out.lastIndexOf(own), out)
  // the cut is spoken and stands at a word's end of the text before the sentence
  const markAt = out.indexOf(' [...]')
  assert.ok(markAt > 0, out)
  const head = out.slice(0, markAt)
  assert.ok(!head.endsWith(' '), out)
  assert.ok(out.startsWith(' [...]', markAt), out)
})

// p17 (co-final-product-270-r3-C1-2): the branch keeps the summary's LAST own run-again sentence
// and nothing before it — an earlier sentence that begins 'Run /vsdd-factory:<command>' stays the
// summary's own text — the result never passes 600 by one exit, and the mark stands only where
// something was cut. Every length from 574 to 600 that ends with the own sentence, and every bare
// length to 600, comes back within the cap.
test('p17. withStoppedWords: the kept words are the last own sentence alone, and every length up to 600 stays within 600', async (t) => {
  const res = await run(t, 'p17last',
    `RUN.wf = 'wave'\n` +
    `const own = 'Run /vsdd-factory:wave W-2 again.'\n` +
    `const twoOwn = 'Run /vsdd-factory:wave prep. Then more work. '\n` +
    `const wide = (twoOwn + 'x').padEnd(600 - own.length - 2, 'x') + '. ' + own\n` +
    `const last = withStoppedWords('partial', twoOwn + own, { kind: 'workflow', command: 'wave' })\n` +
    `const cut = withStoppedWords('partial', wide, { kind: 'workflow', command: 'wave' })\n` +
    `const sweep = []\n` +
    `for (let n = 574; n <= 600; n++) {\n` +
    `  let pad = 'abcdefgh. '\n` +
    `  while (pad.length < n - own.length) pad += 'abcdefgh. '\n` +
    `  pad = pad.slice(0, n - own.length)\n` +
    `  sweep.push(withStoppedWords('partial', pad + own, { kind: 'workflow', command: 'wave' }).length)\n` +
    `}\n` +
    `const bare = []\n` +
    `for (let n = 1; n <= 600; n++) bare.push(withStoppedWords('partial', 'z'.repeat(n), { kind: 'workflow', command: 'wave' }).length)\n` +
    `return { last, cut, sweep, bare }\n`)
  assert.equal(res.error, null, String(res.error))
  // the whole two-sentence summary comes back with the remark, and nothing cut
  assert.equal(res.result.last, 'Run /vsdd-factory:wave prep. Then more work. Run /vsdd-factory:wave W-2 again. Read no record of the run.', res.result.last)
  // where the text is cut, the own sentence stands whole after the mark, alone, remark last
  const markAt = res.result.cut.indexOf(' [...]')
  assert.ok(markAt > 0, res.result.cut)
  assert.equal(res.result.cut.slice(markAt + 6), ' Run /vsdd-factory:wave W-2 again. Read no record of the run.', res.result.cut)
  assert.ok(res.result.cut.includes('Run /vsdd-factory:wave prep.'), 'the earlier own sentence stays the summary\'s own text')
  // every length holds
  assert.ok(res.result.sweep.every((n) => n <= 600), String(Math.max(...res.result.sweep)))
  assert.ok(res.result.bare.every((n) => n <= 600), String(Math.max(...res.result.bare)))
})

// p17 (co-final-product-270-r3-C1-2, red first): the kept span is one sentence — from the last
// sentence start to the final again. no sentence end is crossed — and where the kept sentence and
// the remark leave no room the plain sentence is said and the summary cut as elsewhere. Measured
// here on the three inputs the check played: a 588-character summary whose last sentence is not a
// run-again sentence, a 600-character summary that is one run-again span, and a summary whose
// last sentence starts with the command but is not one.
test('p17. withStoppedWords: the kept span is one sentence and the plain sentence is said where it leaves no room', async (t) => {
  const res = await run(t, 'p17own',
    `RUN.wf = 'wave'\n` +
    `const one = withStoppedWords('partial', 'Run /vsdd-factory:wave W-2 after the fix lands. ' + 'x'.repeat(520) + '. Then try it again.', { kind: 'workflow', command: 'wave' })\n` +
    `const span = 'Run /vsdd-factory:wave ' + 'x'.repeat(570) + ' again.'\n` +
    `const two = withStoppedWords('partial', span, { kind: 'workflow', command: 'wave' })\n` +
    `const three = withStoppedWords('partial', 'Run /vsdd-factory:wave prep. Then more work again.', { kind: 'workflow', command: 'wave' })\n` +
    `return { one, two, three, spanLength: span.length, lens: [one.length, two.length, three.length] }\n`)
  assert.equal(res.error, null, String(res.error))
  assert.ok(Math.max(...res.result.lens) <= 600, String(res.result.lens))
  // no result is led by the cut's mark: the mark stands only where something was cut
  for (const key of ['one', 'two', 'three']) assert.ok(!res.result[key].startsWith(' [...]'), res.result[key])
  // the first: the last sentence is not a run-again sentence, so the plain sentence is said
  assert.ok(res.result.one.endsWith('The run stopped before its end: run /vsdd-factory:wave again; read no record of the run.'), res.result.one)
  // the second: a 600-character summary that is one run-again span leaves no room for a cut
  assert.equal(res.result.spanLength, 600, String(res.result.spanLength))
  assert.ok(res.result.two.endsWith('The run stopped before its end: run /vsdd-factory:wave again; read no record of the run.'), res.result.two)
  // the third: the kept words are the plain words, not the summary's last two sentences
  assert.equal(res.result.three, 'Run /vsdd-factory:wave prep. Then more work again. The run stopped before its end: run /vsdd-factory:wave again; read no record of the run.', res.result.three)
})

// p17 (co-final-product-336-C2-2, red first): the one-exit fallback's bound is 599 minus the
// mark's six characters, so a kept sentence of 593 to 598 characters falls back to the plain
// words. Own run-again sentences whose kept form is 560 to 620 characters are swept behind a
// short summary and behind none: every result stays within 600 and none is led by the mark, and
// a sentence of 592 characters still comes back kept, whole with its remark.
test('p17. withStoppedWords: own run-again sentences of 560 to 620 characters stay within 600, none led by the mark', async (t) => {
  const res = await run(t, 'p17sweep',
    `RUN.wf = 'wave'\n` +
    `const sweep = [], led = []\n` +
    `for (let want = 560; want <= 620; want++) {\n` +
    `  const span = 'Run /vsdd-factory:wave ' + 'y'.repeat(want - 57) + ' again.'\n` +
    `  const bare = withStoppedWords('partial', span, { kind: 'workflow', command: 'wave' })\n` +
    `  const short = withStoppedWords('partial', 'Halfway there. ' + span, { kind: 'workflow', command: 'wave' })\n` +
    `  sweep.push([bare.length, short.length])\n` +
    `  led.push([bare.startsWith(' [...]'), short.startsWith(' [...]')])\n` +
    `}\n` +
    `const kept = withStoppedWords('partial', 'Run /vsdd-factory:wave ' + 'y'.repeat(535) + ' again.', { kind: 'workflow', command: 'wave' })\n` +
    `return { sweep, led, kept, span592: 'Run /vsdd-factory:wave ' + 'y'.repeat(535) + ' again.' }\n`)
  assert.equal(res.error, null, String(res.error))
  const sweep = res.result.sweep, led = res.result.led
  assert.equal(sweep.length, 61, 'the sweep covers a kept form of 560 through 620 characters')
  assert.ok(sweep.every(([b, s]) => b <= 600 && s <= 600), JSON.stringify(sweep.filter(([b, s]) => b > 600 || s > 600)))
  assert.ok(led.every(([b, s]) => !b && !s), JSON.stringify(led.filter(([b, s]) => b || s)))
  assert.equal(res.result.kept, res.result.span592 + ' Read no record of the run.', res.result.kept)
})

// p17 (co-final-product-336-C2-2, red first): the lookahead refuses a last sentence that holds a
// second own command, so the plain words are said where one sentence carries two of them.
test('p17. withStoppedWords: two own commands in one sentence take the plain words', async (t) => {
  const res = await run(t, 'p17twin',
    `RUN.wf = 'wave'\n` +
    `const twin = withStoppedWords('partial', 'Done. Run /vsdd-factory:wave A or Run /vsdd-factory:wave B again.', { kind: 'workflow', command: 'wave' })\n` +
    `return { twin }\n`)
  assert.equal(res.error, null, String(res.error))
  const twinWant = 'Done. Run /vsdd-factory:wave A or Run /vsdd-factory:wave B again.'
    + ' The run stopped before its end: run /vsdd-factory:wave again; read no record of the run.'
  assert.equal(res.result.twin, twinWant, res.result.twin)
})

// p17 (co-final-product-270-r3-C2-1): three conditions of the stopped words no case held: a
// blocked end whose next is done says nothing new; the words applied twice give what they give
// once, on the kept form and on the plain form; a blankless 600-character summary is cut within
// the cap and carries the mark.
test('p17. withStoppedWords: a done next says nothing new, the words are idempotent, a blankless 600 stays within 600', async (t) => {
  const res = await run(t, 'p17r3c2',
    `RUN.wf = 'wave'\n` +
    `const done = withStoppedWords('blocked', 'A paragraph.', { kind: 'done', command: '', args: {} })\n` +
    `const keptOnce = withStoppedWords('partial', 'Left. Run /vsdd-factory:wave W-2 again.', { kind: 'workflow', command: 'wave' })\n` +
    `const keptTwice = withStoppedWords('partial', keptOnce, { kind: 'workflow', command: 'wave' })\n` +
    `const plainOnce = withStoppedWords('partial', 'Left; read no record of the run.', { kind: 'workflow', command: 'wave' })\n` +
    `const plainTwice = withStoppedWords('partial', plainOnce, { kind: 'workflow', command: 'wave' })\n` +
    `const blankless = withStoppedWords('partial', 'S'.repeat(600), { kind: 'workflow', command: 'wave' })\n` +
    `return { done, keptOnce, keptTwice, plainOnce, plainTwice, blankless }\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(res.result.done, 'A paragraph.', JSON.stringify(res.result.done))
  assert.equal(res.result.keptTwice, res.result.keptOnce, res.result.keptTwice)
  // a summary already ending with the remark is handed on unchanged, once and twice
  assert.equal(res.result.plainOnce, 'Left; read no record of the run.', res.result.plainOnce)
  assert.equal(res.result.plainTwice, res.result.plainOnce, res.result.plainTwice)
  assert.ok(res.result.blankless.length <= 600, String(res.result.blankless.length))
  assert.ok(res.result.blankless.includes(' [...]'), res.result.blankless)
})

// p18 (co-final-product-270-r3-C1-2, red first): for every next shape the route builds,
// the sentence's line typed back through the target script's own parseArgs form gives
// exactly the next's args — or names the driver and nothing else where the next carries
// args. No line of the sentence writes an argument.
const STOP_SHAPES = [
  ['route._workflow, no cycle', (c) => ({ kind: 'workflow', command: c, args: {} }),
    ['feature', 'spec', 'plan', 'wave', 'verify', 'release', 'multi', 'ingest', 'maintain']],
  ['route._workflow, a hotfix beside another cycle', (c) => ({ kind: 'workflow', command: c, args: { cycle: 'H-001' } }),
    ['feature', 'spec', 'plan', 'wave', 'verify', 'release']],
  ['route: the amendment', () => ({ kind: 'workflow', command: 'feature', args: { amend: true } }), ['feature']],
  ['route: the amendment in a named cycle', () => ({ kind: 'workflow', command: 'feature', args: { amend: true, cycle: 'c-2' } }), ['feature']],
  ['surveys/routes._no_cycle: a queued request', () => ({ kind: 'workflow', command: 'feature', args: { request: 'CR-003' } }), ['feature']],
  ['hub: multi at a stage', () => ({ kind: 'workflow', command: 'multi', args: { stage: 'synthesize' } }), ['multi']],
  ['hub: a member owes its ingest', () => ({ kind: 'workflow', command: 'ingest', args: { repo: 'api' } }), ['ingest']],
  ['hub: a member named', () => ({ kind: 'workflow', command: 'wave', args: { repo: 'api' } }), ['wave']],
  ['hub: a member named beside a cycle', (c) => ({ kind: 'workflow', command: c, args: { cycle: 'H-001', repo: 'api' } }),
    ['wave', 'verify', 'release', 'plan', 'spec']],
  ['a value with a blank', () => ({ kind: 'workflow', command: 'feature', args: { request: 'add a flag' } }), ['feature']],
]

test('p18. the stopped sentence names the driver for a next with args and its own command for a next without', async (t) => {
  // the shipped scripts' own argument forms, read from the shipped files, never copied here
  const wfDir = path.join(ROOT, 'plugins', 'vsdd-factory', 'workflows')
  const forms = {}
  for (const f of fs.readdirSync(wfDir).filter((f) => f.endsWith('.js'))) {
    const src = fs.readFileSync(path.join(wfDir, f), 'utf8')
    const m = /parseArgs\(args, '([a-z_]+)', (\[[^\]]*\])\)/.exec(src)
    if (m) forms[f.replace(/\.js$/, '')] = [m[1], JSON.parse(m[2].replace(/'/g, '"'))]
  }
  assert.ok(Object.keys(forms).length >= 12, `the shipped forms are incomplete: ${Object.keys(forms)}`)
  const cells = []
  for (const [what, make, cmds] of STOP_SHAPES) {
    for (const cmd of cmds) for (const own of [cmd, 'feature']) {
      if (own !== cmd && cmd === 'feature') continue
      cells.push([what, make(cmd), cmd, own])
    }
  }
  const body = `const forms = ${JSON.stringify(forms)}\n` +
    `const cells = ${JSON.stringify(cells.map(([, next, cmd, own]) => ({ next, own })))}\n` +
    `return { out: cells.map(({ next, own }) => {\n` +
    `  RUN.wf = own\n` +
    `  const s = withStoppedWords('partial', 'A paragraph.', next)\n` +
    `  const m = /run \\/vsdd-factory:([a-z-]+)(.*?)( again)?; read no record of the run\\.$/.exec(s)\n` +
    `  const tail = m ? m[2].trim() : null\n` +
    `  const form = forms[next.command] || ['', []]\n` +
    `  const back = m ? parseArgs(tail, form[0], form[1]) : null\n` +
    `  return { sentence: s, named: m ? m[1] : null, tail, again: Boolean(m && m[3]), back }\n` +
    `}) }\n`
  const res = await run(t, 'p18', body)
  assert.equal(res.error, null, String(res.error))
  const canon = (o) => JSON.stringify(Object.entries(o || {}).map(([k, v]) => [k, String(v)]).sort())
  let driver = 0
  res.result.out.forEach(({ sentence, named, tail, again, back }, at) => {
    const [what, next, cmd] = cells[at]
    if (next.args && Object.keys(next.args).length > 0) {
      // the driver, and no other command: `run /vsdd-factory:drive`, no tail, no 'again'
      assert.equal(`${named}|${tail}|${again}`, 'drive||false', `${what}/${cmd} (run ${cells[at][3]}): ${sentence}`)
      driver++
    } else {
      // the next's own command; typed back, exactly the next's args
      assert.equal(named, next.command, `${what}/${cmd} (run ${cells[at][3]}): ${sentence}`)
      assert.equal(canon(back), canon(next.args), `${what}/${cmd} (run ${cells[at][3]}): ${sentence}`)
    }
    assert.equal(tail === null || tail === '', true, `${what}/${cmd} (run ${cells[at][3]}): an argument is written: ${sentence}`)
  })
  assert.ok(driver > 0, 'no cell carried args')
})

// ORCH-2298: the close summaries' advisory words.

// p-orc1. advisoryWords: the clause — the count and the highest severity, the order of severities
// critical before high before medium before low, the judge's own — and nothing for an empty list.
// The whole answer is asserted, so no finding's key can stand in it.
test('p-orc1. advisoryWords: the clause, the order of severities, nothing for an empty list', async (t) => {
  const res = await run(t, 'p-orc-phrase',
    `return {
      none: advisoryWords([]),
      miss: advisoryWords(),
      one: advisoryWords([{ severity: 'medium' }]),
      two: advisoryWords([{ severity: 'high', key: 'a' }, { severity: 'high', key: 'b' }]),
      order: advisoryWords([{ severity: 'medium', key: 'code:km' }, { severity: 'critical', key: 'code:kc' }, { severity: 'low', key: 'code:kl' }, { severity: 'high', key: 'code:kh' }]),
    }\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(res.result.none, '')
  assert.equal(res.result.miss, '')
  assert.equal(res.result.one, ': nothing blocking; 1 advisory, the highest medium')
  assert.equal(res.result.two, ': nothing blocking; 2 advisory, the highest high')
  assert.equal(res.result.order, ': nothing blocking; 4 advisory, the highest critical')
})

// p-orc2. advisoryWords: nothing of a walled advisory finding stands in the words — not its own
// key, not its walled key, not its title, location or text.
test('p-orc2. advisoryWords: nothing of a walled finding stands in the words', async (t) => {
  const res = await run(t, 'p-orc-keys',
    `const wf = { severity: 'critical', key: 'holdout:hs7', category: 'holdout', title: 'SECRET TITLE', location: { path: '.factory/holdout/e/x' }, observed: 'SECRET TEXT' }
     return advisoryWords([wf, { severity: 'high', key: 'a' }])\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(res.result, ': nothing blocking; 2 advisory, the highest critical')
  assert.ok(!res.result.includes('holdout:hs7'), 'the walled finding\'s own key stands in the words')
  assert.ok(!res.result.includes('walled:40dd5f8cd548'), 'a walled key stands in the words')
  assert.ok(!JSON.stringify(res.result).includes('SECRET'), `a walled finding's own text stands in the words`)
})

// p-orc4. the helper's words over the conformance judge's own advisory list: the case
// j12-advisory-severity-order holds the same list in the Python judge, so the ranking here stands
// against the tool's copy of the rule, and the words are the clause alone.
test('p-orc4. the advisory words over the j12 case the two judges hold', async (t) => {
  const caseJson = JSON.parse(fs.readFileSync(path.join(HERE, '..', 'conformance', 'cases', 'j12-advisory-severity-order.json'), 'utf8'))
  const body = `const c = ${JSON.stringify({ input: caseJson.input })}
    const v = judge(c.input.findings, c.input.perimeter, c.input.waived)
    return { list: v.advisory, words: advisoryWords(v.advisory) }
  `
  const res = await run(t, 'p-orc-conf', body)
  assert.equal(res.error, null, String(res.error))
  assert.deepEqual(JSON.parse(JSON.stringify(res.result.list)).map((f) => f.key),
    ['code:km', 'code:kc', 'code:kl', 'code:kh'], 'the judge\'s own order')
  assert.equal(res.result.words, ': nothing blocking; 4 advisory, the highest critical')
})

// The second ruling on the helper: the second argument is the very waiver list the caller handed
// its loop, and a finding whose key it holds is not counted (the empty string, so a close whose
// only advisory findings are waived prints the base's sentence); a key that stands twice is counted
// once, at the more severe of its ratings, whichever of its copies stands first.
test('p-orc5. advisoryWords: the waivers, once by key at the more severe rating', async (t) => {
  const res = await run(t, 'p-orc-second-pass',
    `const hi = (key) => ({ severity: 'high', key }), cr = (key) => ({ severity: 'critical', key })
     return {
      waivedAlone: advisoryWords([{ severity: 'high', key: 'a' }], ['a']),
      waivedBeside: advisoryWords([hi('a'), hi('b')], ['a']),
      allWaived: advisoryWords([hi('a'), hi('b')], ['a', 'b']),
      walledWaived: advisoryWords([{ severity: 'critical', key: 'holdout:hs7', category: 'holdout' }], ['holdout:hs7']),
      onceByKeyAtHigher: advisoryWords([hi('a'), cr('a'), hi('b')]),
      laterLessSevere: advisoryWords([cr('a'), hi('a')]),
      criticalLast: advisoryWords([hi('code:h1'), hi('code:h2'), hi('code:h3'), cr('code:c1')]),
      fiveSevereCriticalLast: advisoryWords([hi('code:h1'), hi('code:h2'), hi('code:h3'), hi('code:h4'), cr('code:c1')]),
      fiveHighTail: advisoryWords([hi('code:h1'), hi('code:h2'), hi('code:h3'), hi('code:h4'), hi('code:h5')]),
     }\n`)
  assert.equal(res.error, null, String(res.error))
  assert.equal(res.result.waivedAlone, '')
  assert.equal(res.result.allWaived, '')
  assert.equal(res.result.walledWaived, '')
  assert.equal(res.result.waivedBeside, ': nothing blocking; 1 advisory, the highest high')
  assert.equal(res.result.onceByKeyAtHigher, ': nothing blocking; 2 advisory, the highest critical')
  assert.equal(res.result.laterLessSevere, ': nothing blocking; 1 advisory, the highest critical')
  assert.equal(res.result.criticalLast, ': nothing blocking; 4 advisory, the highest critical')
  assert.equal(res.result.fiveSevereCriticalLast, ': nothing blocking; 5 advisory, the highest critical')
  assert.equal(res.result.fiveHighTail, ': nothing blocking; 5 advisory, the highest high')
})
