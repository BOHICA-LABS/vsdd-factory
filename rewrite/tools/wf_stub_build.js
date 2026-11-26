const fs = require('fs')
const [, , file, argsJson, markMode] = process.argv
const src = fs.readFileSync(file, 'utf8').replace('export const meta', 'const meta')
const AF = Object.getPrototypeOf(async function () {}).constructor
let n = 0
const prompts = []
const F = { id: 'WR-x-1', severity: 'minor', file: 'f', problem: 'p', proposed_fix: 'q', packages: ['S1'] }
const agent = async (prompt, opts) => {
  n++
  const l = opts.label || ''
  prompts.push({ label: l, prompt, model: opts.model, effort: opts.effort })
  const mark = markMode === 'nomark' ? '' : `m${n}`
  if (l.startsWith('build')) return { unit: 'u', summary: 's', mark, files_changed: ['a'], commands_run: [], tests: [], breaks: [], spec_readback: '', check_output: '', tests_passed: 1, tests_failed: 0, findings_fixed: 0, findings_left: [], new_findings: 0, departures_from_plan: [], spec_files_changed: [], deferred: [], needs: [], foreign_defects: [], cross_tests: [], blocked: false }
  if (l.startsWith('review')) return { unit: 'u', verdict: 'v', tests_rerun: 'ok', interfaces_checked: 1, interfaces_as_promised: 1, outcomes_checked: 0, outcomes_confirmed: 0, findings: [F] }
  if (l.startsWith('confirm')) return { tests_rerun: 'ok', checked: 1, confirmed: l.includes('-2') ? 1 : 0, still_open: l.includes('-2') ? [] : [F] }
  return { summary: 's', mark, resolutions: [{ id: 'WR-x-1', outcome: 'fixed', what_was_done: 'w', test: 't' }], foreign_defects: [], tests_passed: 1, tests_failed: 0, checks: 'ok' }
}
const run = new AF('agent', 'parallel', 'phase', 'log', 'args', 'workflow', 'budget', src)
run(agent, async (ts) => Promise.all(ts.map((t) => t())), () => {}, (m) => console.log('LOG', m), JSON.parse(argsJson), null, { total: null })
  .then((r) => {
    console.log('agents', n, prompts.map((p) => `${p.label}/${p.model}/${p.effort}`).join(' '))
    console.log('marks', JSON.stringify(r.marks), 'records', JSON.stringify(r.record_files), 'still_open', r.still_open.length)
    for (const p of prompts) if (p.label.startsWith('confirm')) { const m = p.prompt.match(/(What this round's fixer changed|The mark before|The fixer's mark is missing)[^\n]*/); console.log(p.label, '=>', m ? m[0].slice(0, 420) : 'NO DIFF LINE') }
    const w = prompts[0].prompt
    const i = w.indexOf('Units have landed'); console.log('landed sentence:', i < 0 ? 'absent' : w.slice(i, i + 80))
    const j = w.indexOf('each in its own worktree:'); console.log('in flight:', w.slice(j, j + 70))
    const k = w.indexOf("your wave's order"); console.log('wave files:', w.slice(k, k + 150))
  })
  .catch((e) => console.log('THROWN', e.message))
