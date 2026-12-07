// fix-story-owner-sentence (ORCH-545 layer 2 part a; ORCH-563 script part; C1-1): the review
// task's owner sentence and the road it opens, held through the shipped scripts with the
// stand-ins.
//
// ORCH-545: in a kind with no red gate the review task of story.js used to name the kind's
// implement agent as the owner of every finding, "whatever its category", so a finding whose fix
// is a file that agent may not write (a README asked of devops) reached a fixer the write hook
// refuses, and three greenfield legs died of it at their scaffold story. The sentence now sends
// such a finding to the agent that writes the file, with the scope "integration"; the routing
// below it defers it to the wave, whose fix story is of the kind the owner builds. D10 stands: a
// blocked fix step is still a stop, byte for byte.
//
// C1-1: the parenthesis is keyed on the implement agent's write grants as py/vsdd/policy/walls.toml
// ships them, never on a hand list of kinds. C2-1 (way b, the ruling of 2026-12-05): it names what
// the agent may write, one rule for every class read from the same strict rows, so a finding whose
// fix is any other file routes to the agent that writes it -- a product source file on a docs
// story, on a harness story and on a chore at ci, and a scaffold chore's own already-existing
// source file; a create-only grant at the story's method is named by the wall's own words, a
// new source or test file or one this story created (fix-create-own-file stands below this
// round's base).
//
// ORCH-563: the wave script told its gate's lenses a deferred finding's key alone, so the owner
// was lost between the story and the wave and the wave's fix story fell to an agent the write
// hook refuses too. The gate's context now carries each unwalled deferred finding's key with the
// owner and the title it came with; the items line and the adversary's task line stand byte for
// byte (team-delivery, which joins after this round, appends to that line).
//
// Written red on the base cce0536aed5885cd237d18485e095d9d577cb1ee before the change of the round
// that owns this file; C1-1's row test is red on that round's sentence (the harness row and the
// repo-setup chore), and the two break rows of the table prove each half separately.
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { finding, SCENARIOS, runStory, unit, ROOT } from './story_scenario.mjs'
import { runWave, gate, fixUnit, waveFinding } from './wave_scenario.mjs'

const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
const KIND_FILE = path.join(PLUGIN, 'py', 'vsdd', 'policy', 'artifacts.toml')
const WALLS_FILE = path.join(PLUGIN, 'py', 'vsdd', 'policy', 'walls.toml')
const SCHEMA_FILE = path.join(PLUGIN, 'schemas', 'story-unit.schema.json')

const named = (run, name) => run.calls.filter((c) => (c.label || '').includes(` · ${name} `) || (c.label || '').endsWith(` · ${name}`))
const first = (run, name) => named(run, name)[0]
const stepNames = (run) => run.calls.map((c) => /· ([a-z0-9-]+)/.exec(c.label)?.[1])

// A documentation finding the way the legs' adversaries raised it: the story's scaffold was
// asked for a README its builder could not write.
const docFinding = (seed) => finding({
  key: `docs:${seed}:readme`, title: 'The README is missing', category: 'docs', scope: 'integration',
  owner: 'technical-writer', location: { path: 'README.md', line_start: 1, line_end: 1 },
})
// A test finding in a kind with no tests stage: the legs met this shape twice.
const testFinding = (seed) => finding({
  key: `test:${seed}:regression`, title: 'No regression test covers it', category: 'test', scope: 'integration',
  owner: 'test-writer', location: { path: 'tests/test_reg.py', line_start: 1, line_end: 1 },
})

// ---------------------------------------------------------------- the shipped policy rows

// The [[story-kind]] rows, read strictly: a row one of whose cells this reader cannot read is an
// error naming the row, never a silent skip (the landed story test reads the same table the same
// way, and holds its ids against the schema's kind enum here once more, so a row added to the
// table is held by the tests below without an edit of this file).
const storyKindRows = () => {
  const rows = []
  let row = null
  let cells = 0
  const stringCell = /^\s*"?(id|tests_agent|tests_method|implement_agent|implement_method)"?\s*=\s*"([^"]*)"\s*(?:#.*)?$/
  const boolCell = /^\s*"?(red_gate)"?\s*=\s*(true|false)\s*(?:#.*)?$/
  const endRow = () => {
    if (!row) return
    for (const key of ['id', 'implement_agent', 'implement_method']) {
      assert.ok(key in row, `artifacts.toml: a [[story-kind]] row has no readable ${key} cell: ${JSON.stringify(row)}`)
    }
    assert.strictEqual(cells, 1, `artifacts.toml: a [[story-kind]] row gave ${cells} red_gate cells, not one: ${JSON.stringify(row)}`)
    assert.ok(typeof row.red_gate === 'boolean', `artifacts.toml: a [[story-kind]] row has no readable red_gate cell: ${JSON.stringify(row)}`)
    rows.push(row)
    row = null
    cells = 0
  }
  for (const line of fs.readFileSync(KIND_FILE, 'utf8').split('\n')) {
    if (line.startsWith('[')) {
      endRow()
      if (line.startsWith('[[story-kind]]')) row = {}
      continue
    }
    if (!row) continue
    const s = stringCell.exec(line)
    if (s) { row[s[1]] = s[2]; continue }
    const b = boolCell.exec(line)
    if (b) { row[b[1]] = b[2] === 'true'; cells += 1 }
  }
  endRow()
  assert.ok(rows.length > 0, 'artifacts.toml holds no readable [[story-kind]] row')
  const kinds = JSON.parse(fs.readFileSync(SCHEMA_FILE, 'utf8')).properties.kind.enum
  assert.deepEqual(
    rows.map((r) => r.id).sort(), [...kinds].sort(),
    'artifacts.toml: the [[story-kind]] rows read differ from the schema story-unit kind enum',
  )
  return rows
}

// The write grants of the agent rows of walls.toml, read strictly beside the story-kind rows: the
// shipped row's grants decide the parenthesis, so a grant token the reader cannot read is an
// error naming the row, never a silent skip. Tokens are `class`, `class:suffix` or
// `class:suffix@method` (`tests`, `tests:frozen`, `tests:create@repo-setup`).
const wallGrants = (wantedAgents) => {
  const rows = {}
  let agent = null
  let buf = null
  const tokens = (chunk, who) => (chunk.match(/"([^"]+)"/g) || []).map((t) => t.slice(1, -1))
  for (const raw of fs.readFileSync(WALLS_FILE, 'utf8').split('\n')) {
    const header = /^\s*\["vsdd-factory:([a-z0-9-]+)"\]\s*(?:#.*)?$/.exec(raw)
    if (header) {
      assert.ok(buf === null, `walls.toml: the row of ${agent} ends inside its write array`)
      agent = header[1]
      rows[agent] = null
      continue
    }
    if (!agent) continue
    if (buf !== null) {
      buf += ` ${raw}`
      if (buf.includes(']')) {
        rows[agent] = tokens(buf.slice(0, buf.indexOf(']')), agent)
        buf = null
      }
      continue
    }
    const w = /^\s*write\s*=\s*\[(.*)$/.exec(raw)
    if (w) {
      if (w[1].includes(']')) rows[agent] = tokens(w[1].slice(0, w[1].indexOf(']')), agent)
      else buf = w[1]
    }
  }
  assert.ok(buf === null, `walls.toml: the row of ${agent} ends inside its write array`)
  for (const who of wantedAgents) {
    assert.ok(Array.isArray(rows[who]) && rows[who].length > 0, `walls.toml gave no readable write grants for ${who}`)
    for (const t of rows[who]) {
      assert.match(t, /^[a-z0-9-]+(?::[a-z0-9-]+)?(?:@[a-z0-9-]+)?$/, `walls.toml: the row of ${who} holds an unreadable write grant: ${t}`)
    }
  }
  return rows
}

// ---------------------------------------------------------------- ORCH-545 (a): the sentence

test('the road: a chore defers a documentation finding and closes with no fix step', async () => {
  const run = await runStory({ ...SCENARIOS.kindChore, findings: { 'review-adversary-l1-p1': [docFinding('chore')] } })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].outcome, 'converged', 'the loop did not converge clean')
  const fixes = stepNames(run).filter((n) => /^fix-/.test(n || ''))
  assert.deepEqual(fixes, [], 'a deferred finding still reached a fix step')
  assert.equal(run.result.deferred.length, 1, 'the finding was not deferred')
  assert.equal(run.result.deferred[0].key, 'docs:chore:readme')
  assert.equal(run.result.deferred[0].owner, 'technical-writer')
  assert.equal(run.result.deferred[0].scope, 'integration')
  const names = stepNames(run)
  assert.ok(names.includes('deliver-1'), 'the delivery did not run')
  assert.ok(names.includes('close'), 'the close did not run')
})

test('the road: a harness story keeps a test finding its verifier writes and defers a documentation one, and a facade story defers the test finding', async () => {
  // The verifier's walls row grants tests, so the sentence names the test class among what it
  // may write: a test finding owned by the verifier with the scope `unit` stays in the story
  // and reaches fix-verifier-l1-p1 (C2-1, way b: the parenthesis names what the agent may write).
  const verifierOwned = finding({
    key: 'test:harness:bench-gap', title: 'No benchmark covers the import', category: 'test', scope: 'unit',
    owner: 'verifier', location: { path: 'bench/import.py', line_start: 1, line_end: 1 },
  })
  const kept = await runStory({ ...SCENARIOS.kindHarness, findings: { 'review-adversary-l1-p1': [verifierOwned] } })
  assert.equal(kept.error, null, String(kept.error))
  assert.ok(first(kept, 'fix-verifier-l1-p1'), 'the verifier-owned test finding never reached its fix step')
  assert.equal(kept.result.status, 'done')
  assert.equal(kept.result.deferred.length, 0, 'a finding the verifier may fix was deferred')
  // The same story defers a documentation finding: the technical-writer, scope integration.
  const docRun = await runStory({ ...SCENARIOS.kindHarness, findings: { 'review-adversary-l1-p1': [docFinding('harness')] } })
  assert.equal(docRun.error, null, String(docRun.error))
  assert.equal(docRun.result.status, 'done')
  assert.deepEqual(stepNames(docRun).filter((n) => /^fix-/.test(n || '')), [], 'a fix step ran for the documentation finding')
  assert.equal(docRun.result.deferred.length, 1, 'the documentation finding was not deferred')
  assert.equal(docRun.result.deferred[0].owner, 'technical-writer')
  assert.equal(docRun.result.deferred[0].scope, 'integration')
  // The facade's deferral stands: the implementer's walls row grants no test class.
  const facadeRun = await runStory({ ...SCENARIOS.kindFacade, findings: { 'review-adversary-l1-p1': [testFinding('facade')] } })
  assert.equal(facadeRun.error, null, String(facadeRun.error))
  assert.equal(facadeRun.result.status, 'done')
  assert.deepEqual(stepNames(facadeRun).filter((n) => /^fix-/.test(n || '')), [], 'a fix step ran in the facade')
  assert.equal(facadeRun.result.deferred.length, 1, 'the facade test finding was not deferred')
  assert.equal(facadeRun.result.deferred[0].owner, 'test-writer')
  assert.equal(facadeRun.result.deferred[0].scope, 'integration')
})

test('the twin: a finding the builder can write stays in the story', async () => {
  const run = await runStory({
    ...SCENARIOS.kindChore,
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:pyproject:readme-field', owner: 'devops', scope: 'unit' })] },
  })
  assert.equal(run.error, null, String(run.error))
  assert.ok(first(run, 'fix-devops-l1-p1'), 'the builder-fixable finding never reached its fix step')
  assert.equal(run.result.status, 'done')
})

test('the review task names the owner the shipped story-kind rows imply', async () => {
  const rows = storyKindRows()
  const grants = wallGrants([...new Set(rows.filter((r) => !r.red_gate).map((r) => r.implement_agent))])
  const grantedWord = { docs: 'documentation', ci: 'CI', 'repo-config': 'repository configuration' }
  // C1-1 and C2-1 (way b): the parenthesis names what the agent may write, read from the shipped
  // walls table, never on a hand list of kinds: every class the row grants stands in it (C2-1:
  // the source class with the others, from the same strict rows), a create-only grant at the
  // story's method is named by the wall's own words, a new source or test file or one this story
  // created (co-final-product-163-r2: both halves of the wall, the new file and the story's own),
  // and the finding of any other file routes to the agent that writes it.
  const expectedGranted = (agent, method) => {
    const g = grants[agent]
    const words = g.filter((t) => !t.includes(':')).map((t) => grantedWord[t] || t)
    const created = [...new Set(g.filter((t) => t.endsWith(`:create@${method}`)).map((t) => (t.split(':')[0] === 'tests' ? 'test' : t.split(':')[0])))]
    if (created.length) words.push(`a new ${created.join(' or ')} file or one this story created`)
    const listed = words.length <= 1 ? words.join('') : `${words.slice(0, -1).join(', ')} and ${words[words.length - 1]}`
    return `its walls row grants it ${listed}`
  }
  for (const r of rows) {
    if (!r.red_gate) {
      // The chore row's other methods, per the comment of its own walls row: repo-setup is the
      // row's default; a toolchain or ci chore resolves impl_method to them.
      const methods = r.id === 'chore' ? [r.implement_method, 'toolchain', 'ci'] : [r.implement_method]
      for (const method of [...new Set(methods)]) {
        const u = unit({
          kind: r.id, tests_agent: r.tests_agent, tests_method: r.tests_method,
          impl_agent: r.implement_agent, impl_method: method, red_gate: r.red_gate,
        })
        const run = await runStory({ unit: u })
        assert.equal(run.error, null, `${r.id}@${method}: ${String(run.error)}`)
        const prompt = first(run, 'review-adversary-l1-p1').prompt
        const sentence = `: ${r.implement_agent}; for a finding whose fix is a file that agent may not write (${expectedGranted(r.implement_agent, method)}), the agent that writes it, and the scope "integration"`
        assert.ok(prompt.includes(sentence), `${r.id}@${method}: the review task does not carry the granted sentence\n  want: ${sentence}\n  got:  ${prompt}`)
        assert.ok(!prompt.includes('whatever its category'), `${r.id}@${method}: the old sentence still stands`)
      }
    } else {
      const u = unit({
        kind: r.id, tests_agent: r.tests_agent, tests_method: r.tests_method,
        impl_agent: r.implement_agent, impl_method: r.implement_method, red_gate: r.red_gate,
      })
      const run = await runStory({ unit: u })
      assert.equal(run.error, null, `${r.id}: ${String(run.error)}`)
      const prompt = first(run, 'review-adversary-l1-p1').prompt
      assert.ok(prompt.includes(' as your method directs'), `${r.id}: the red-gate sentence changed`)
      assert.ok(!prompt.includes('may not write'), `${r.id}: a red-gate kind was told the new words`)
      assert.ok(!prompt.includes('whatever its category'), `${r.id}: the red-gate task changed`)
    }
  }
})

test('D10 stands: a blocked fixer whose every finding is disputed still ends the run blocked', async () => {
  // The checkpoint's word is the run's (D1): the blocked decision is the close that answers
  // blocked, as the landed blockedFixer scenario arranges it; the summary stays the fixer's.
  const run = await runStory({
    ...SCENARIOS.kindChore,
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:pyproject:readme-field', owner: 'devops', scope: 'unit' })] },
    steps: {
      'fix-devops-l1-p1': (r) => ({
        ...r, status: 'blocked', gates: [], head: '',
        summary: 'the write hook refused README.md: Documentation is written by the technical-writer',
        data: { resolutions: [{ key: 'code:pyproject:readme-field', resolution: 'disputed', note: 'another role' }] },
      }),
    },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked', 'a disputed-and-blocked fixer did not stop the run')
  assert.match(run.result.summary, /write hook refused README\.md/)
  const names = stepNames(run)
  assert.ok(!names.includes('review-adversary-l1-p2'), 'the loop ran a second review pass after the stop')
})

// ---------------------------------------------------------------- ORCH-563: the road to the wave

test('the road played once: the story defers it, the wave is told the owner and the title, a docs fix story runs', async () => {
  const f = docFinding('chore')
  f.key = 'docs:README.md:CHORE-readme-placeholder'
  f.title = 'The README the criterion asks for is missing'
  // Entry one's case: the story closes with the finding deferred, whole.
  const storyRun = await runStory({ ...SCENARIOS.kindChore, findings: { 'review-adversary-l1-p1': [f] } })
  assert.equal(storyRun.error, null, String(storyRun.error))
  assert.equal(storyRun.result.status, 'done')
  assert.equal(storyRun.result.deferred.length, 1, 'the story did not defer the finding')
  const deferred = storyRun.result.deferred
  assert.equal(deferred[0].owner, 'technical-writer')
  assert.equal(deferred[0].title, 'The README the criterion asks for is missing')
  // The wave takes the story's deferred finding as its own.
  const run = await runWave({
    units: [{ id: 'S-1.01', deferred }],
    gate: [
      gate('gw1', { stories: [{ ...fixUnit('S-1.01', []), story_path: '/proj/.factory/stories/E-1/S-1.01.md', deferred }] }),
      gate('gw2'),
    ],
    review: { 1: { findings: { 'review-wave': [f] } } },
    newFix: [{
      ok: true, error: '',
      units: [fixUnit('S-1.01-F1', [f.key], {
        kind: 'docs', tests_agent: '', tests_method: '', impl_agent: 'technical-writer', impl_method: 'docs', red_gate: false,
      })],
    }],
  })
  assert.equal(run.error, null, String(run.error))
  const adversary = run.calls.find((c) => /^W-1 · review-adversary-l1-p1/.test(c.label || ''))
  assert.ok(adversary, 'no wave adversary ran')
  // The items line stands: the key alone.
  assert.ok(adversary.prompt.includes(`Account for each of: ${f.key}`), 'the key left the items line')
  // The new sentence: the key with the owner and the title it came with.
  const m = /Deferred findings, each with the owner and the title it came with: (\[.*?\])\./.exec(adversary.prompt)
  assert.ok(m, 'the wave task holds no owner sentence')
  const listed = JSON.parse(m[1])
  assert.deepEqual(listed, [{ key: f.key, owner: 'technical-writer', title: f.title }])
  // The fix story is the owner's kind: the technical-writer implements it.
  const implement = run.calls.find((c) => /^S-1\.01-F1 · implement/.test(c.label || ''))
  assert.ok(implement, 'the docs fix story never implemented')
  assert.equal(implement.agentType, 'vsdd-factory:technical-writer', 'the fix story was not given the technical-writer')
  assert.equal(run.result.status, 'done', 'the wave did not end done')
})

test('walls: a walled deferred finding stands in neither sentence', async () => {
  const walledF = waveFinding('holdout:HS-7', {
    title: 'MARKER the hidden scenario fails', category: 'holdout',
    location: { path: '.factory/holdout/scenarios/hs7.md', line_start: 1, line_end: 1 },
  })
  const plain = waveFinding('code:integration:w1', { title: 'A plain defect' })
  const run = await runWave({
    units: [{ id: 'S-1.01', deferred: [walledF, plain] }],
    gate: [gate('gw1', { stories: [{ ...fixUnit('S-1.01', []), story_path: '/proj/.factory/stories/E-1/S-1.01.md', deferred: [walledF, plain] }] })],
  })
  assert.equal(run.error, null, String(run.error))
  const adversary = run.calls.find((c) => /^W-1 · review-adversary-l1-p1/.test(c.label || ''))
  assert.ok(adversary, 'no wave adversary ran')
  assert.ok(!adversary.prompt.includes('holdout:HS-7'), 'the items line carries a walled key')
  assert.ok(!adversary.prompt.includes('MARKER'), 'the new sentence carries a walled finding')
  assert.ok(adversary.prompt.includes('code:integration:w1'), 'the plain key vanished from both sentences')
  assert.ok(/Deferred findings, each with the owner and the title it came with: /.test(adversary.prompt), 'the plain finding lost its sentence')
})

test('the cap of 20 holds in the items line and in the new sentence', async () => {
  const deferred = Array.from({ length: 21 }, (_, i) => waveFinding(`code:integration:d${i}`))
  const run = await runWave({
    units: [{ id: 'S-1.01', deferred }],
    gate: [gate('gw1', { stories: [{ ...fixUnit('S-1.01', []), story_path: '/proj/.factory/stories/E-1/S-1.01.md', deferred }] })],
  })
  assert.equal(run.error, null, String(run.error))
  const adversary = run.calls.find((c) => /^W-1 · review-adversary-l1-p1/.test(c.label || ''))
  const items = /Account for each of: (.*?)\./.exec(adversary.prompt)[1].split(', ')
  assert.equal(items.length, 20, `the items line holds ${items.length} keys`)
  const m = /Deferred findings, each with the owner and the title it came with: (\[.*?\])\./.exec(adversary.prompt)
  assert.ok(m, 'the wave task holds no owner sentence')
  assert.equal(JSON.parse(m[1]).length, 20, 'the owner sentence holds more than 20 findings')
})

test('with no deferred finding the wave context holds no owner sentence', async () => {
  const run = await runWave({ ...SCENARIOS.plain })
  assert.equal(run.error, null, String(run.error))
  const adversary = run.calls.find((c) => /^W-1 · review-adversary-l1-p1/.test(c.label || ''))
  assert.ok(!adversary.prompt.includes('Deferred findings, each with the owner and the title it came with'),
    'the context grew a sentence with nothing to carry')
})
