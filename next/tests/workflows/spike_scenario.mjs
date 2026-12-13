// The spike scenario harness: runs the shipped plugins/vsdd-factory/workflows/spike.js with
// stubs, one scenario at a time, and holds every call to the plan's rows
// (widen/wave-3/wf-spike-discover.md 3.1). Node built-ins only; see spike.test.mjs for the tests
// and dump/replay forms' consumers.
//
//   import { runSpikeWorkflow, SCENARIOS, contract } from './spike_scenario.mjs'
//   const run = await runSpikeWorkflow({ ...SCENARIOS.quick })
//
// The clerk answers by the command in its prompt (survey spike, checkpoint spike); the
// spike-runner answers with the scenario's finding. No spike step closes a gate: the close is
// the clerk's relay.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { DeadAgentError, runWorkflowFile, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const SPIKE_FILE = path.join(PLUGIN, 'workflows', 'spike.js')

// The universal profile (RW P1): the question is the free argument.
export const UNIVERSAL = {
  args: { question: 'q' },
  text: 'q',
  free: 'question',
}

// ---------------------------------------------------------------- the step table

// One row per call the script may dispatch. The runner's label is the prelude's own: the named
// form `spike <mode> <name>`, else `spike <n> <run>: <step key or question>`; no `·` in it.
const stepRows = () => [
  { key: 'survey', re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { key: 'runner', re: /^spike( (open|close))? /, agent: 'spike-runner', runner: true, method: 'spike' },
  { key: 'close', re: /^close(-2)?$/, agent: 'clerk', relay: true },
]

const rowFor = (label) => {
  for (const row of stepRows()) {
    if (row.runner) {
      if (row.re.test(label || '')) return { ...row }
      continue
    }
    const name = /^([^·]*) · ([a-z-]+)/.exec(label || '')?.[2] || ''
    if (row.re.test(name)) return { ...row, name }
  }
  return null
}

// The relay's two background sentences, read from the shipped clerk agent file (RW P1: the fact
// has one home); a missing or reshaped file is a problem of the tie, not of this copy.
const clerkFile = (() => {
  try {
    return fs.readFileSync(path.join(PLUGIN, 'agents', 'clerk.md'), 'utf8')
  } catch {
    return ''
  }
})()
const clerkSentence = /^- (If the call is moved to the background and your task says the command is a job.*)$/m.exec(clerkFile)
export const BACKGROUND_SENTENCES = clerkSentence
  ? clerkSentence[1].trim()
  : 'the clerk agent file carries no background sentence'

// contract(run): every call the run made must match its row of the step table - agent, method,
// tier - and a clerk's prompt must carry the relay text. A call the step table does not know is
// a problem.
export function contract(run) {
  const { tiers, agents } = tierTable()
  const problems = []
  for (const call of run.calls || []) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const row = rowFor(call.label)
    if (!row) {
      problems.push(`${at}: label "${call.label}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    if (row.relay) {
      if (!(call.prompt || '').includes(BACKGROUND_SENTENCES)) {
        problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
      }
      continue
    }
    const method = /^Method: (\S+)\./m.exec(call.prompt || '')?.[1]
    if (row.method) {
      if (!method) problems.push(`${at}: the prompt names no method`)
      else if (method !== row.method) problems.push(`${at}: the runner runs method ${method}, not the row's ${row.method}`)
      if (!fs.existsSync(path.join(PLUGIN, 'methods', `${row.method}.md`))) {
        problems.push(`${at}: methods/${row.method}.md is missing`)
      }
      const want = tiers[agents[agent]]
      if (want && (call.model !== want.model || call.effort !== want.effort)) {
        problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
      }
      if (call.isolation !== 'worktree') problems.push(`${at}: the runner is not isolated in a worktree`)
    }
  }
  return problems
}

// ---------------------------------------------------------------- the roster, from tests/lint/roster.toml

const tierTable = () => {
  const text = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
  const section = (name) => {
    const match = new RegExp(`^\\[${name}\\]([^[]*)`, 'm').exec(text)
    const out = {}
    for (const line of (match ? match[1] : '').split('\n')) {
      const m = /^\s*([\w-]+)\s*=\s*(\{[^}]*\}|"[^"]*")\s*(?:#.*)?$/.exec(line)
      if (!m) continue
      out[m[1]] = m[2].startsWith('{')
        ? Object.fromEntries([...m[2].matchAll(/(\w+)\s*=\s*"([^"]*)"/g)].map((x) => [x[1], x[2]]))
        : m[2].slice(1, -1)
    }
    return out
  }
  return { tiers: section('tiers'), agents: section('agents') }
}

// ---------------------------------------------------------------- the stubs

const surveyAnswer = (sc) => ({
  ok: true, error: '', run_id: sc.runId || 'r1', workflow: 'spike',
  subject: sc.subject ?? '', cycle: '_standing', scope: '',
  project_dir: '/proj', plugin_root: '/plugin', head: 'h0',
  preconditions: sc.preconditions || [], done: [], units: [],
  config: surveyConfig({ ...(sc.config || {}) }),
  limits: sc.limits || {}, leftovers: [], spikes_used: 0, rounds_used: 0,
  decisions: [], waived: [], next: sc.surveyNext || { kind: 'workflow', command: 'vsdd-factory:spike', args: {} },
})

const closeAnswerOf = (sc) => {
  const list = sc.close && sc.close.length ? [...sc.close] : []
  return (prompt) => {
    if (list.length) {
      const c = list.length > 1 ? list.shift() : list[0]
      if (c === null || c === undefined) return c // a clerk that answers nothing at all
      return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, ...c }
    }
    const failed = /--outcome failed/.test(prompt || '')
    return {
      ok: true, error: '', status: failed ? 'failed' : 'done', progress: failed,
      decisions: [], next: failed ? { kind: '' } : { kind: 'human', command: 'vsdd decide', args: {} },
    }
  }
}

const defaultStubs = (sc) => {
  let surveyUsed = 0
  const closeAnswer = closeAnswerOf(sc)
  const clerk = (prompt) => {
    const line = prompt.split('\n').pop()
    if (/survey spike/.test(line)) {
      surveyUsed++
      const base = surveyAnswer(sc)
      return sc.survey ? sc.survey(base, surveyUsed) : base
    }
    if (/checkpoint spike/.test(line)) return closeAnswer(line)
    throw new Error(`the clerk was asked an unknown command: ${line}`)
  }
  const runner = (prompt) => {
    if (typeof sc.finding === 'function') return sc.finding(prompt)
    if (sc.deadRunner) throw new DeadAgentError('the scenario kills the runner')
    return {
      ledger_id: 'SP-001', question: '', verdict: 'confirmed', answer: 'it holds',
      method: 'read the source', evidence: ['one line'], confidence: 0.9, cached: false,
      ...(sc.finding || {}),
    }
  }
  return (prompt, opts) => {
    if (/Return step = /.test(prompt)) throw new Error('spike.js dispatches no step; the runner prompt carries no identity')
    const line = prompt.split('\n').pop()
    if (/^vsdd /.test(line) && / (survey|checkpoint) spike/.test(line)) return clerk(prompt)
    return runner(prompt, opts)
  }
}

// ---------------------------------------------------------------- the run

// Run the shipped spike.js once. The defaults give row Q whose finding is confirmed and whose
// close answers done. A scenario is never consumed by its run: sequences are copied.
export async function runSpikeWorkflow(scenario = {}) {
  const sc = { ...scenario, close: [...(scenario.close || [])] }
  const stub = defaultStubs(sc)
  const run = await runWorkflowFile(SPIKE_FILE, {
    args: scenario.args ?? { question: 'q' },
    agents: { '*': stub },
    maxAgents: scenario.maxAgents || 40,
  })
  run.problems = contract(run)
  return run
}

// ---------------------------------------------------------------- the scenarios

export const SCENARIOS = {
  // Row Q, everything answered: survey ok, the finding confirmed, the close done.
  quick: {},
  // The same finding cached in the ledger (D2: the status is the finding's).
  cached: { finding: { cached: true, ledger_id: 'SP-009' } },
  // The tool refused the opening: a refused finding, status blocked.
  refused: { finding: { ledger_id: '', verdict: 'refused', answer: 'no_asker: no asker establishable', cached: false } },
  // The runner returned nothing at all (DeadAgentError): row Q's dummy finding answers.
  dead: { deadRunner: true },
  // Rows O and C (3.1).
  open: { args: { open: 'bench', question: 'how fast is the bench' }, finding: { ledger_id: 'SP-002', answer: 'the ledger state', follow_up: 'measure the tail' } },
  close: { args: { close: 'bench' }, finding: { ledger_id: 'SP-002', verdict: 'answered', answer: 'the final finding' } },
  // Closing a name that was not open: the runner returns the refused finding whose answer is
  // the built message (prelude-run-spike.md; the plan's M6).
  closeUnopened: {
    args: { close: 'ghost' },
    finding: { ledger_id: 'SP-003', verdict: 'refused', answer: 'no named spike ghost was open; this call\'s empty one is closed', cached: false },
  },
  // Argument forms (R1): the messages and the rows beside them.
  usageNone: { args: {}, finding: () => { throw new Error('no agent may run on a usage refusal') } },
  usageOpenNoMission: { args: { open: 'bench' }, finding: () => { throw new Error('no agent may run on a usage refusal') } },
  usageOpenAndClose: { args: { open: 'bench', close: 'bench' }, finding: () => { throw new Error('no agent may run') } },
  usageBadName: { args: { open: '../x', question: 'm' }, finding: () => { throw new Error('no agent may run') } },
  usageBadKind: { args: { question: 'q', kind: 'poll' }, finding: () => { throw new Error('no agent may run') } },
  bareOpen: { args: { question: 'open bench' }, finding: () => { throw new Error('no agent may run') } },
  questionLooksLikeOpen: { args: { question: 'open telemetry overhead' } },
  // The survey refused and opened nothing (R2): one clerk call, its next passed on.
  surveyRefused: { survey: (s) => ({ ...s, ok: false, error: 'the question is over the cap', run_id: '' }), surveyNext: { kind: 'human', command: 'vsdd decide', args: {} } },
  // The survey opened a run and then refused: closed failed.
  surveyOpenedThenRefused: { survey: (s) => ({ ...s, ok: false, error: 'the checkout is dirty mid-run' }) },
  // Unmet preconditions with no run id (R2).
  surveyUnmet: { survey: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'initialised', met: false, detail: 'no .factory' }] }) },
  // Silent twice: no run, no close (5.1).
  surveySilent: { survey: (s) => ({ ...s, ok: false, error: 'the terminal printed nothing', run_id: '', workflow: '' }) },
  // The missing tool (E2RUN-3): the one answer a lost vsdd gets.
  surveyNotOnPath: { survey: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' }) },
  // A misshapen tier_override: blocked, closed (3.1).
  // A tier_override the harness's validator lets through but the guard refuses: the key
  // arrives undefined (the schema's oneOf admits null and the typed object, so the value the
  // guard can still catch is one the answer does not carry).
  badTierOverride: { config: { tier_override: undefined } },
  // An unknown limit key: failed, closed (the throw path).
  unknownLimit: { limits: { bogus_limit: 7 } },
  // A runner that throws: failed, closed, the error in the summary (5.1).
  throwingRunner: { finding: () => { throw new Error('exploded') } },
  // A throw inside the finding's close (the first clerk answer is one the schema refuses):
  // failed, closed failed with --outcome failed, the error in the summary
  // (wf-spike-discover-r3-C1-1).
  throwingClose: {
    close: [
      { ok: 'not a boolean' },
      { ok: true, error: '', status: 'failed', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  // The close silent twice: no ok, no status and no error either time. The status is
  // unchanged, the summary gains the sentence.
  closeSilentTwice: { close: [{}, {}] },
  // A clerk that answers nothing at all, twice: the relay's own lost answer comes back,
  // the close is asked once more, and the "did not answer" sentence is said.
  closeLostNull: { close: [null, null] },
  // The close answers vsdd_not_on_path: the remedy whole, never the bare word.
  closeNotOnPath: { close: [{ ok: false, error: 'vsdd_not_on_path', status: '' }] },
  // The measured pair of the review round (WR-wf-spike-discover-5): a refusal with a real
  // error and no status, then ok with a status. The refusal is an answer: asked once, its
  // reason kept, the second answer never consumed.
  closeRefused: { close: [
    { ok: false, error: 'the brief .factory/specs/product/brief.md is not readable: missing', status: '' },
    { ok: true, error: '', status: 'partial' },
  ] },
  // The same refusal twice: still one close, the reason said once, the status the finding's.
  closeRefusedTwice: { close: [
    { ok: false, error: 'no brief stands at docs/brief.md', status: '' },
  ] },
  // A close that answers with a status and a refusal: the status is taken, the reason rides.
  closeRefusedPartial: { close: [
    { ok: false, error: 'the close rule wants the ledger', status: 'partial', progress: false, decisions: [], next: { kind: '' } },
  ] },
  // An increment of a named spike: the answer-only shape the runner's task dictates, no ledger id.
  openIncrement: {
    args: { open: 'bench', question: 'how fast is the bench' },
    finding: () => ({ answer: 'the ledger state after one increment', follow_up: 'measure the tail' }),
  },
  // 5.1 and the review round: a non-string open, an unknown kind that is an inherited name,
  // the bare separator, a repo or ref the tool would not take.
  openNumeric: { args: { open: 'bench', question: 5 } },
  kindConstructor: { args: { question: 'q', kind: 'constructor' } },
  bareSeparator: { args: { question: 'open bench --' } },
  repoUnsafe: { args: { question: 'q', repo: '../other' } },
  repoDotDot: { args: { question: 'q', repo: 'x/..' } },
  refUnsafe: { args: { question: 'q', ref: 'HEAD~1' } },
  // The typed grammar's case 1 (WR-wf-spike-discover-8): a non-string open or close.
  openNumber: { args: { open: 5, question: 'q' } },
  closeNumber: { args: { close: 5, question: 'q' } },
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the forms

// The vsdd commands a prompt carries, in order: the part of a line from its first `vsdd ` on
// (the First run line of the runner's prompt is not the line's start).
const commandsOf = (prompt) => (prompt || '').split('\n').flatMap((line) => {
  const at = line.indexOf('vsdd ')
  return at >= 0 ? [line.slice(at).trim()] : []
})

// dump <name>: run one scenario and print the result and every call with the vsdd commands of
// its prompt in order (plan 3.4). A pytest consumer feeds the commands to the real tool.
const dump = async (name) => {
  const run = await runSpikeWorkflow(SCENARIOS[name] || {})
  const calls = (run.calls || []).map((c) => ({
    agent_type: c.agentType,
    label: c.label,
    result: c.result,
    commands: commandsOf(c.prompt),
  }))
  process.stdout.write(`${JSON.stringify({
    args: SCENARIOS[name] && SCENARIOS[name].args ? SCENARIOS[name].args : { question: 'q' },
    result: run.result,
    calls,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

// replay <file>: run once with the relay and runner answers read from the JSON file, in order.
// The file holds {"answers": [{"command": "survey spike", "result": {...}}, ...], "args": {...}};
// an answer whose command is a substring of the call's last line is consumed for that call.
const replay = async (file) => {
  const parsed = JSON.parse(fs.readFileSync(file, 'utf8'))
  const savedAnswers = [...(parsed.answers || [])]
  const stub = (prompt) => {
    const line = prompt.split('\n').pop()
    const answer = savedAnswers.find((a) => !a.used && a.command && line.includes(a.command))
    if (answer) {
      answer.used = true
      return answer.result
    }
    return { ok: false, error: 'the replay answers ran out', status: '', progress: false, decisions: [], next: { kind: '' } }
  }
  const run = await runWorkflowFile(SPIKE_FILE, {
    args: parsed.args || { question: 'q' },
    agents: { '*': stub },
    maxAgents: 40,
  })
  const calls = (run.calls || []).map((c) => ({
    agent_type: c.agentType,
    label: c.label,
    result: c.result,
    commands: commandsOf(c.prompt),
  }))
  process.stdout.write(`${JSON.stringify({
    result: run.result,
    calls,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const form = process.argv[2]
  if (form === 'dump') await dump(process.argv[3])
  else if (form === 'replay') await replay(process.argv[3])
  else {
    process.stderr.write('usage: node spike_scenario.mjs dump <scenario> | replay <file>\n')
    process.exit(2)
  }
}
