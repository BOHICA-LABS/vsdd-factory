// The checks of the origin universal tests, on their own ground (plan
// widen/wave-4/origin-report.md 7, ``oc``): the forms a workflow() call may
// take, the roster they name, the generated mixtures, and the refused
// survey's rules on temporary scripts. Run: node --test
// tests/workflows/origin_report.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import vm from 'node:vm'
import { fileURLToPath } from 'node:url'

import { stampedTempWorkflow, runWorkflowFile, validateValue } from './harness.mjs'
import {
  PREFIX, HEAD, REFUSED_ERROR, rosterWorkflows, workflowCalls, refusedAnswer, refusedRun,
} from './origin_report_checks.mjs'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')

// The whole file's leak watch (WR-origin-report-C1-3, CO-FINAL-PRODUCT-28-C1-2 /
// CO-FINAL-PRODUCT-21-C1-3): the watch knows the folders this file made and
// no others. tmp(), the one maker of the prefix in this file, records every
// path it made in SCRATCH_DIRS; the oc::refused tests call the watch at the
// file's end, and the watch judges the recorded paths alone, by their exact
// paths. It never lists the temporary folder for the prefix, so a folder
// another run of this same file makes in the same temporary folder at the
// same moment — this file's watch cannot tell it from its own by a listing,
// only by the record — is neither failed on nor removed by this run.
const SCRATCH_DIRS = new Set()

function watchScratchDirs() {
  // Each recorded path that still stands is a leak: the watch asserts that
  // none stands and removes every one it found by its exact path, so a
  // measured break leaves nothing on the machine.
  const standing = [...SCRATCH_DIRS].filter((dir) => fs.existsSync(dir))
  try {
    assert.deepEqual(standing, [])
  } finally {
    for (const dir of standing) {
      fs.rmSync(dir, { recursive: true, force: true })
    }
  }
}

// The two tables of ``oc::forms`` (plan 7): every good form a shipped script
// may spell, and every bad form a break tries. Each bad form carries the
// number of problems the pass owes for it, and ``runs`` marks the forms that
// execute the call under Node's own parser (the differential below). The
// last eleven bad forms are WR-origin-report-2's second and third rounds:
// valid texts whose call hides from a lexer that picks regex or division
// from the previous token alone — a regular expression after the `)` of if,
// while and for, a division after `}`, after `++` and after a property named
// like a keyword, an HTML-like `<!--` open comment and a line beginning
// `-->`, and a call that stands under an alias, behind a comment or inside
// a comma expression at a dependent slash.
const GOOD_FORMS = [
  "const r = workflow('vsdd-factory:story', {});\n",
  'const r2 = workflow("vsdd-factory:plan", {});\n',
  'const key = { workflow: "x", id: 1 };\n',
  'const read = answer.workflow;\n',
  "// workflow('vsdd-factory:story', {});\n",
  "const s = \"workflow('vsdd-factory:story')\";\n",
  "const t = `workflow('vsdd-factory:story')`;\n",
  "const re = /workflow\\('vsdd-factory:story'\\)/;\n",
]

const BAD_FORMS = [
  { text: 'workflow(name);\n', want: 1 },
  { text: "const j = workflow('vsdd-factory:' + n);\n", want: 1 },
  { text: 'const t2 = workflow(`vsdd-factory:story`);\n', want: 1 },
  { text: "workflow('story');\n", want: 1 },
  { text: "workflow('other:story');\n", want: 1 },
  { text: "workflow('vsdd-factory:nosuch');\n", want: 1 },
  { text: 'const w = workflow;\n', want: 1 },
  { text: 'const sh = { workflow };\n', want: 1 },
  { text: 'const c = cond ? workflow : x;\n', want: 1 },
  { text: "globalThis.workflow('vsdd-factory:story');\n", want: 1 },
  { text: "const r = workflow('vsdd-factory:story', {})\nconst f = (s) => /'/.test(s)\nconst go = (n) => workflow(n)\nconst g = (s) => /'/.test(s)\n", want: 1 },
  { text: "const r = workflow('vsdd-factory:story', {})\nconst r1 = /[/]'/\nworkflow(name)\nconst r2 = /[/]'/\n", want: 1 },
  { text: "const r = workflow('vsdd-factory:story', {})\n\\u0077orkflow(name)\n", want: 1, runs: true },
  { text: "const r = workflow('vsdd-factory:story', {})\nglobalThis.workflow (name)\n", want: 1, runs: true },
  { text: "const r = workflow('vsdd-factory:story', {})\nglobalThis.workflow?.(name)\n", want: 1, runs: true },
  { text: "const r = workflow('vsdd-factory:story', {})\nglobalThis.workflow\n(name)\n", want: 1, runs: true },
  { text: "const r = workflow('vsdd-factory:story', {})\nx = 1;/'/.test(s); workflow(name); y = /'/.test(s)\n", want: 1 },
  { text: "if (a) /'/.test(s); const w = workflow; w(name); //'\n", want: 1, runs: true },
  { text: "if (a) /'/.test(s); workflow /**/ (name); //'\n", want: 1, runs: true },
  { text: "if (a) /'/.test(s); (0, workflow)(name); //'\n", want: 1, runs: true },
  { text: "if (a) /'/.test(s); workflow(name); //'\n", want: 1, runs: true },
  { text: "while (a) /'/.test(s); workflow(name); //'\n", want: 1, runs: true },
  { text: "for (a of b) /'/.test(s); workflow(name); //'\n", want: 1, runs: true },
  { text: "const q = {} / 1 // '\nworkflow(name)\n// '\n", want: 2, runs: true },
  { text: "i++ / 1 // '\nworkflow(name)\n// '\n", want: 2, runs: true },
  { text: "1 <!-- '\nworkflow(name)\n// '\n", want: 2, runs: true },
  { text: "const t = 1\n--> '\nworkflow(name)\n// '\n", want: 2, runs: true },
  { text: "o.return / 2 // '\nworkflow(name)\n// '\n", want: 2, runs: true },
  { text: "if (a) /'/.test(s); workflow(name); <!-- '\n", want: 1, runs: true },
]

test('oc::forms good: the call in quotes, a key, a property read, and each literal kind', () => {
  for (const form of GOOD_FORMS) {
    const found = workflowCalls(form, rosterWorkflows(), PREFIX)
    assert.deepEqual(found.problems, [], form)
    if (/workflow\('/.test(form) && !form.includes('globalThis') && !form.includes('//') &&
        !form.includes('"workflow(') && !form.includes('`workflow(') && !form.includes('/workflow')) {
      assert.equal(found.calls.length, 1, form)
      assert.match(found.calls[0].name, /^[a-z][a-z0-9-]*$/, form)
    }
  }
})

test('oc::forms bad: each broken form names the problems it owes', () => {
  for (const form of BAD_FORMS) {
    const found = workflowCalls(form.text, rosterWorkflows(), PREFIX)
    assert.equal(
      found.problems.length, form.want,
      `${form.text}: ${JSON.stringify(found.problems)}`,
    )
    for (const problem of found.problems) {
      assert.match(problem, /^line \d+: /, form.text)
    }
  }
})

test('oc::forms: an unterminated string or comment is a problem', () => {
  const found = workflowCalls("const s = 'open", rosterWorkflows(), PREFIX)
  assert.equal(found.problems.length, 1)
  assert.match(found.problems[0], /ends inside a string/)
  const found2 = workflowCalls('/* open', rosterWorkflows(), PREFIX)
  assert.equal(found2.problems.length, 1)
  assert.match(found2.problems[0], /ends inside a comment/)
})

// The third round's differential (WR-origin-report-2): generated, not
// chosen. Every dependent-slash context the reader resolves is crossed with
// every shape of the name the rule judges, and each joined text runs under
// Node's own parser with a spy in the name `workflow`; whenever the spy saw
// a call whose argument is not a plain literal naming a roster workflow,
// the pass owes a problem. The last context is one whose readings disagree
// on the fault counts — the HTML-like `<!--` is a fault of this grammar
// that Node's own parser tolerates — the fork the fault-asymmetric rule
// was written for. ORP-7's open list — a route that never names
// `workflow`, as `globalThis[name]` or `eval` — is not generated here; it
// stays the conformance tier's to find (the helper's head comment).
const SLASH_CONTEXTS = [
  (body) => `if (a) /'/.test(s); ${body}; //'`,
  (body) => `if (a) /'/.test(s); ${body}; <!-- '`,
  (body) => `const q = {} / 1 // '\n${body}\n// '`,
  (body) => `i++ / 1 // '\n${body}\n// '`,
  (body) => `o.return / 2 // '\n${body}\n// '`,
  (body) => `${body}\n`,
]

const CALLED_SHAPES = [
  'workflow(name)',
  'const w = workflow; w(name)',
  'workflow /**/ (name)',
  '(0, workflow)(name)',
  'globalThis.workflow(name)',
  'o.workflow(name)',
  '\\u0077orkflow(name)',
  "workflow ('vsdd-factory:other')",
  'workflow?.(name)',
]

test('oc::differential: every generated context and shape Node runs is flagged', () => {
  const roster = rosterWorkflows()
  const literal = (arg) =>
    typeof arg === 'string' && /^vsdd-factory:[a-z][a-z0-9-]*$/.test(arg) && roster.has(
      arg.slice('vsdd-factory:'.length),
    )
  // The bad forms marked ``runs`` execute the call under Node's own parser:
  // the spy must see it.
  for (const form of BAD_FORMS) {
    if (!form.runs) continue
    const seen = []
    const sandbox = {
      workflow: (arg) => seen.push(arg),
      name: 'vsdd-factory:other',
      s: '',
      a: 0,
      b: [],
      cond: 0,
      n: 1,
      x: 0,
      i: 0,
      o: { return: 1 },
    }
    const whole = `(function () {\ntry {\n${form.text}\n} catch (error) {}\n}())`
    new vm.Script(whole, { filename: 'oc-form' }) // the form is valid JavaScript
    vm.runInNewContext(whole, sandbox)
    assert.ok(seen.length >= 1, `the spy saw no call in ${form.text}`)
  }
  for (const context of SLASH_CONTEXTS) {
    for (const shape of CALLED_SHAPES) {
      const text = context(shape)
      const seen = []
      const sandbox = {
        workflow: (arg) => seen.push(arg),
        name: 'vsdd-factory:other',
        s: '',
        a: 0,
        b: [],
        cond: 0,
        n: 1,
        x: 0,
        i: 0,
        o: { return: 1 },
      }
      const whole = `(function () {\ntry {\n${text}\n} catch (error) {}\n}())`
      new vm.Script(whole, { filename: 'oc-generated' }) // the text is valid JavaScript
      vm.runInNewContext(whole, sandbox)
      if (seen.length >= 1 && seen.every((arg) => !literal(arg))) {
        const found = workflowCalls(text, roster, PREFIX)
        assert.ok(
          found.problems.length >= 1,
          `the spy saw ${JSON.stringify(seen)} and the pass answered ${
            JSON.stringify(found.problems)
          } in\n${text}`,
        )
      }
    }
  }
})

test('oc::differential: the shipped scripts read clean under Node and under the reader', () => {
  // The differential is generated over the shipped scripts too
  // (WR-origin-report-2, fourth round): every called shape of the
  // differential above stands, on its own line, at every 50th line boundary
  // of every shipped script (k = 50, the bound this round sets). Which of
  // those boundaries carry the shape is Node's own parser's to say — the
  // second judge: a boundary is viable when the script with the shape
  // inserted there parses in its platform wrapping — the reading the
  // platform itself gives a workflow script, the meta export a plain const
  // (harness.mjs) — and the same text with the shape's last ')' removed
  // does not, so the shape stands in code under Node's reading. Each
  // script's viable boundaries gather into one text per shape, kept when
  // its wrapping parses and the same text with every inserted shape's last
  // ')' removed does not; every kept text owes the reader at least one
  // problem, and the unmodified scripts still read clean. The corpus is
  // read from the folder as it stands and no count of the shipped scripts
  // is asserted (ORCH-69).
  const roster = rosterWorkflows()
  const directory = path.join(ROOT, 'plugins', 'vsdd-factory', 'workflows')
  const shipped = fs.readdirSync(directory).filter((name) => name.endsWith('.js'))
  assert.ok(shipped.length >= 1, 'the tree ships no workflow script')
  const STRIDE = 50
  const wrap = (text) =>
    `(async (args) => {\n${text.replace('export const meta', 'const meta')}\n})`
  const parses = (text) => {
    try {
      new vm.Script(wrap(text), { filename: 'oc-shipped' })
      return true
    } catch {
      return false
    }
  }
  for (const name of shipped) {
    const source = fs.readFileSync(path.join(directory, name), 'utf8')
    // u14's own assertion, kept: the unmodified script reads clean, and
    // Node parses what the reader passes.
    new vm.Script(wrap(source), { filename: name })
    const unshaped = workflowCalls(source, roster, PREFIX)
    assert.deepEqual(unshaped.problems, [], `${name}: ${JSON.stringify(unshaped.problems)}`)
    const lines = source.split('\n')
    // The boundaries Node reads the shape into: every 50th line, screened
    // one insertion at a time by the two-sided judge (a statement fits a
    // line boundary by its position, not its spelling, so one canary
    // screens for every shape; the one declaring shape is guarded below).
    const viable = []
    for (let at = STRIDE; at < lines.length; at += STRIDE) {
      const probed = lines.slice()
      probed.splice(at, 0, 'workflow(name);')
      const hurt = lines.slice()
      hurt.splice(at, 0, 'workflow(name;')
      if (parses(probed.join('\n')) && !parses(hurt.join('\n'))) viable.push(at)
    }
    for (const shape of CALLED_SHAPES) {
      // The one shape that declares bindings collides with itself across
      // the script's one scope: each of its insertions is scoped in a
      // block, which reads wherever the bare statement reads.
      const guarded = shape.startsWith('const ')
      const row = (body) => (guarded ? `{ ${body}; }` : `${body};`)
      const damagedShape = shape.slice(0, shape.lastIndexOf(')')) // the last ')' gone
      const shaped = lines.slice()
      const injured = lines.slice()
      for (let i = viable.length - 1; i >= 0; i -= 1) {
        shaped.splice(viable[i], 0, row(shape))
        injured.splice(viable[i], 0, row(damagedShape))
      }
      const shapedText = shaped.join('\n')
      if (!parses(shapedText)) continue // kept only under Node's own parser
      if (parses(injured.join('\n'))) continue // the insertions are not felt
      const found = workflowCalls(shapedText, roster, PREFIX)
      assert.ok(
        found.problems.length >= 1,
        `${name}: the shape ${shape} over ${viable.length} boundaries read clean: ${
          JSON.stringify(found.problems)
        }`,
      )
    }
  }
})

test('oc::roster: every roster name passes, one outside it fails', () => {
  const roster = rosterWorkflows()
  assert.ok(roster.size >= 10, 'the roster names its workflows')
  for (const name of roster) {
    const found = workflowCalls(`workflow('${PREFIX}:${name}', {});\n`, roster, PREFIX)
    assert.deepEqual(found.problems, [], name)
    assert.deepEqual(found.calls, [{ line: 1, name }], name)
  }
  const outsider = workflowCalls("workflow('vsdd-factory:nosuch');\n", roster, PREFIX)
  assert.equal(outsider.calls.length, 0)
  assert.equal(outsider.problems.length, 1)
  assert.match(outsider.problems[0], /nosuch/)
})

test('oc::roster: a file without the [workflows] table throws', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'origin-report-roster-'))
  try {
    const without = path.join(dir, 'roster.toml')
    fs.writeFileSync(without, '[other]\nname = 1\n', 'utf8')
    assert.throws(() => rosterWorkflows(without), /\[workflows\]/)
    fs.writeFileSync(without, '[workflows]\n', 'utf8')
    assert.throws(() => rosterWorkflows(without), /names no workflow/)
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
})

// A seeded generator over the two tables: the joined text owes exactly the
// problems its parts owe, no problem exactly when every part is good.
function rng(seed) {
  let state = seed >>> 0
  return () => {
    state += 0x6d2b79f5
    let rand = state
    rand = Math.imul(rand ^ (rand >>> 15), rand | 1)
    rand ^= rand + Math.imul(rand ^ (rand >>> 7), rand | 61)
    return ((rand ^ (rand >>> 14)) >>> 0) / 4294967296
  }
}

test('oc::generated: 500 joined texts (seed 14) answer exactly their parts', () => {
  const random = rng(14)
  const roster = [...rosterWorkflows()]
  for (let round = 0; round < 500; round += 1) {
    const goods = 1 + Math.floor(random() * 5)
    const bads = random() < 0.5 ? 0 : 1 + Math.floor(random() * 2)
    let text = ''
    let owed = 0
    for (let i = 0; i < goods; i += 1) {
      const form = GOOD_FORMS[Math.floor(random() * GOOD_FORMS.length)]
      text += form.replaceAll('vsdd-factory:story', `vsdd-factory:${roster[round % roster.length]}`)
    }
    for (let i = 0; i < bads; i += 1) {
      const form = BAD_FORMS[Math.floor(random() * BAD_FORMS.length)]
      text += form.text
      owed += form.want
    }
    text += 'const tail = 1;\n'
    const found = workflowCalls(text, rosterWorkflows(), PREFIX)
    assert.equal(
      found.problems.length, owed,
      `round ${round}: ${JSON.stringify(found.problems)} in\n${text}`,
    )
  }
})

// --- the refused survey, on temporary scripts --------------------------------

const BODY_HEADER = "const a = parseArgs(args, 'probe', [])\n"
const BLOCKED = (cut) => `
phase('Survey')
const s = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
return { status: 'blocked', summary: String(s.error || '').slice(0, ${cut}), next: s.next,
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`

function tmp() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'origin-report-oc-'))
  SCRATCH_DIRS.add(dir)
  return dir
}

test('oc::refused: the script that returns as the rule says gives no problem', async () => {
  const dir = tmp()
  try {
    const file = stampedTempWorkflow(dir, 'refused-ok', BODY_HEADER + BLOCKED(600))
    const problems = await refusedRun(file, {})
    assert.deepEqual(problems, [], problems.join('; '))
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
})

test('oc::refused: each broken script names its problem', async () => {
  const cases = [
    ['one more step', BODY_HEADER + `
phase('Survey')
const s = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
phase('Extra')
await relay('note', 'S-1', 'vsdd note --text x', null, 'Extra')
return { status: 'blocked', summary: String(s.error || '').slice(0, 600), next: s.next,
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`],
    ['a child', BODY_HEADER + `
phase('Survey')
const s = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
await workflow('vsdd-factory:story', { position: 'x' })
return { status: 'blocked', summary: String(s.error || '').slice(0, 600), next: s.next,
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`],
    ['the checkpoint', BODY_HEADER + `
phase('Survey')
const s = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
await relay('checkpoint', 'S-1', 'vsdd checkpoint story --run s-1 --json', null, 'Checkpoint')
return { status: 'blocked', summary: String(s.error || '').slice(0, 600), next: s.next,
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`],
    ['asks again', BODY_HEADER + `
phase('Survey')
const s1 = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
const s2 = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
return { status: 'blocked', summary: String((s2 || s1).error || '').slice(0, 600),
  next: (s2 || s1).next, workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`],
    ['failed status', BODY_HEADER + BLOCKED(600).replaceAll("'blocked'", "'failed'")],
    ['a cut error', BODY_HEADER + BLOCKED(300)],
    ['a dropped next', BODY_HEADER + `
phase('Survey')
const s = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
return { status: 'blocked', summary: String(s.error || '').slice(0, 600),
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`],
  ]
  for (const [name, body] of cases) {
    const dir = tmp()
    try {
      const file = stampedTempWorkflow(dir, 'refused-bad', body)
      const problems = await refusedRun(file, {})
      assert.equal(problems.length, 1, `${name}: ${JSON.stringify(problems)}`)
    } finally {
      fs.rmSync(dir, { recursive: true, force: true })
    }
  }
})

test('oc::refused: the runs 5.1 refuses to pass, one problem each', async () => {
  const cases = [
    ['no agent call', BODY_HEADER + `
return { status: 'blocked', summary: '', next: null, workflow: 'probe', passes: 0,
  advisory: 0, deferred: [] }
`],
    ['a first call that is no survey', BODY_HEADER + `
phase('Other')
const first = await relay('note', 'S-1', 'vsdd note --text x', null, 'Other')
const s = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
return { status: 'blocked', summary: String(s.error || '').slice(0, 600), next: s.next,
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`],
    ['a clerk dead twice', BODY_HEADER + `
phase('Survey')
throw new Error('the clerk is dead')
`],
  ]
  for (const [name, body] of cases) {
    const dir = tmp()
    try {
      const file = stampedTempWorkflow(dir, 'refused-shape', body)
      const problems = await refusedRun(file, {})
      assert.ok(problems.length >= 1, `${name}: ${JSON.stringify(problems)}`)
    } finally {
      fs.rmSync(dir, { recursive: true, force: true })
    }
  }
})

test('oc::refused: the script asks again only when the answer names no workflow', async () => {
  const dir = tmp()
  try {
    const file = stampedTempWorkflow(dir, 'refused-ask', BODY_HEADER + `
phase('Survey')
const first = await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
const s = first.workflow ? first
  : await relay('survey', 'S-1', 'vsdd survey story --json', S_SURVEY, 'Survey')
return { status: 'blocked', summary: String(s.error || '').slice(0, 600), next: s.next,
  workflow: 'probe', passes: 0, advisory: 0, deferred: [] }
`)
    const problems = await refusedRun(file, {})
    assert.deepEqual(problems, [], problems.join('; '))
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
})

test('oc::refused: no scratch folder of the temporary scripts is left behind', async () => {
  // The file's last test, and the whole file's leak watch
  // (WR-origin-report-C1-3): every oc::refused case removes the folder it
  // made, whatever the run answered — every path tmp() recorded stands
  // gone when the watch runs, over every test of the file at once.
  const dir = tmp()
  try {
    const file = stampedTempWorkflow(dir, 'refused-clean', BODY_HEADER + BLOCKED(600))
    const problems = await refusedRun(file, {})
    assert.deepEqual(problems, [], problems.join('; '))
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
  watchScratchDirs()
})

test('oc::refused: the watch names a recorded folder left standing and removes it', () => {
  // ORCH-887: the watch judges the folders tmp() recorded, and the line
  // that records them is guarded here. A folder tmp() made and left
  // standing is named by the watch's difference by its exact path and is
  // then gone: with the record line dropped from tmp(), the watch sees
  // nothing to judge and this test is red.
  const dir = tmp()
  const live = path.join(dir, 'live.txt')
  fs.writeFileSync(live, 'stood', 'utf8')
  try {
    assert.throws(
      () => watchScratchDirs(),
      (error) => Array.isArray(error.actual) && error.actual.includes(dir),
      'the watch named no leak',
    )
    assert.ok(!fs.existsSync(dir), 'the watch left the recorded folder standing')
    assert.ok(!fs.existsSync(live), 'the watch left the recorded file standing')
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
})

test('oc::refused: the leak watch leaves a folder it did not make alone', () => {
  // A folder of the prefix that this module did not record — another run
  // of this same file, working in the same temporary folder at the same
  // moment, makes exactly such a folder — stands outside the watch: the
  // watch neither fails on it nor removes it. The test removes it by its
  // own path, as its own run would.
  const foreign = fs.mkdtempSync(path.join(os.tmpdir(), 'origin-report-oc-'))
  try {
    assert.doesNotThrow(() => watchScratchDirs())
    assert.ok(fs.existsSync(foreign), 'the watch removed a folder it did not make')
  } finally {
    fs.rmSync(foreign, { recursive: true, force: true })
  }
})

test('oc::refused: the answer passes the shipped survey schema', () => {
  const schema = JSON.parse(
    fs.readFileSync(path.join(ROOT, 'plugins', 'vsdd-factory', 'schemas', 'survey.schema.json'),
                    'utf8'),
  )
  const answer = refusedAnswer(schema, 'story')
  assert.doesNotThrow(() => validateValue(schema, answer, 'refusedAnswer'))
  assert.equal(typeof HEAD, 'number')
  assert.ok(REFUSED_ERROR.length >= HEAD)
  assert.match(REFUSED_ERROR, /^shipped_script: \[origin\/unjudged\] /)
})
