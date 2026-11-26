// Run a workflow script with stub agents: node wf_stub.js <script> '<args json>' [markmode]
const fs = require('fs')
const [, , file, argsJson, markMode] = process.argv
const src = fs.readFileSync(file, 'utf8').replace('export const meta', 'const meta')
const AF = Object.getPrototypeOf(async function () {}).constructor
let n = 0
const prompts = []
const agent = async (prompt, opts) => {
  n++
  prompts.push({ label: opts.label, prompt })
  const mark = markMode === 'nomark' ? '' : `m${n}`
  const l = opts.label || ''
  if (l.startsWith('confirm')) return n < 4 ? { tests_rerun: 'ok', checks_rerun: 'ok', checked: 1, confirmed: 0, still_open: [{ id: 'X-1', severity: 'minor', file: 'f', problem: 'p', proposed_fix: 'q', packages: ['S1'] }] } : { tests_rerun: 'ok', checks_rerun: 'ok', checked: 1, confirmed: 1, still_open: [] }
  return { summary: 's', mark, resolutions: [{ id: 'X-1', outcome: 'fixed', what_was_done: 'w', test: 't' }], foreign_defects: [], tests_passed: 1, tests_failed: 0, checks: 'ok' }
}
const run = new AF('agent', 'parallel', 'phase', 'log', 'args', 'workflow', 'budget', src)
run(agent, async (ts) => Promise.all(ts.map((t) => t())), () => {}, (m) => console.log('LOG', m), JSON.parse(argsJson), null, { total: null })
  .then((r) => {
    console.log('agents', n, 'marks', JSON.stringify(r.marks), 'records', JSON.stringify(r.record_files))
    for (const p of prompts) if (p.label.startsWith('confirm')) { const m = p.prompt.match(/(What this round's fixer changed|The last round's mark|The fixer's mark is missing|The mark before)[^\n]*/); console.log(p.label, '=>', m ? m[0].slice(0, 330) : 'NO DIFF LINE') }
    const w = prompts[0].prompt; const i = w.indexOf('Units have landed'); console.log('landed sentence:', i < 0 ? 'absent' : w.slice(i, i + 90))
  })
  .catch((e) => console.log('THROWN', e.message))
