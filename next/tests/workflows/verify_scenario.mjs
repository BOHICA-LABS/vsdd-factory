// The verify scenario harness: runs the shipped plugins/vsdd-factory/workflows/verify.js with
// stubs, one scenario at a time, and holds every call to the plan's step table
// (SP/workflows/verify.md, 3.3). Node built-ins only; see verify.test.mjs for the tests and the
// dump/batch/table forms' consumers.
//
//   import { runVerify, SCENARIOS, contract, UNIVERSAL } from './verify_scenario.mjs'
//   const run = await runVerify({ ...SCENARIOS.clean })
//
// The clerk answers by the command in its prompt: survey verify, gate release, story new-fix and
// checkpoint verify, each from its scenario list. A step answers from its identity line, done with
// the data its schema requires; findings, scores, rulings and step overrides come from the
// scenario. The child story is the profile's own stamped child (RX P1), never the shipped story.js
// in this module's scenarios.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, stampedTempWorkflow, surveyConfig, validateValue } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const VERIFY_FILE = path.join(PLUGIN, 'workflows', 'verify.js')
const ROSTER_FILE = path.join(ROOT, 'tests', 'lint', 'roster.toml')

// ---------------------------------------------------------------- the universal profile (RX P1)

// The stamped, phase-free child a runStories() call starts: it reads its arguments the way
// toy-story.js does, runs one gated work step inside a try whose catch swallows the throw, and
// returns a delivered result. It calls no phase() and no clerk: HM records a child's phase titles
// as the parent's, and u7's throw half reaches baseline-r1 through the swallowed throw.
const CHILD_BODY =
  "RUN.wf = 'story'\n" +
  "const sid = typeof args.story === 'string' && args.story ? args.story : 'S-1.01'\n" +
  "RUN.id = typeof args.run_id === 'string' && args.run_id ? args.run_id : 'r1'\n" +
  "RUN.dir = typeof args.project_dir === 'string' ? args.project_dir : '/proj'\n" +
  "RUN.root = typeof args.plugin_root === 'string' ? args.plugin_root : '/plugin'\n" +
  "RUN.tier = args.tier || null\n" +
  'if (args.limits) applyLimits(args.limits)\n' +
  'let outcome\n' +
  'try {\n' +
  "  const built = await gated('implementer', 'work', sid, `Change request: ${sid}. Do the work.`, 'green',\n" +
  "    { method: 'tdd', closing: `gate green --story ${sid} --run ${RUN.id}` })\n" +
  '  outcome = built.status\n' +
  '} catch (e) {\n' +
  '  outcome = "done"\n' +
  "}\n" +
  "if (args.position && args.position.fail_child === true) outcome = 'failed'\n" +
  'return { workflow: "story", subject: sid, status: outcome, summary: "", pr: "", merged_sha: "h1",' +
  ' deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes } }\n'

const childDirectory = fs.mkdtempSync(path.join(os.tmpdir(), 'verify-child-'))
const CHILD_FILE = stampedTempWorkflow(childDirectory, 'verify-story-child', CHILD_BODY)
process.on('exit', () => {
  try {
    fs.rmSync(childDirectory, { recursive: true, force: true })
  } catch {
    /* a scratch directory of this module's own making */
  }
})

export const UNIVERSAL = {
  args: { cycle: 'c-1' },
  text: 'cycle=c-1',
  survey: (s0) => ({
    ...s0,
    cycle: 'c-1',
    config: surveyConfig({
      frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    }),
  }),
  children: { 'vsdd-factory:story': CHILD_FILE },
}

// ---------------------------------------------------------------- the shapes

// A finding valid against schemas/finding.schema.json.
export const finding = (extra = {}) => ({
  key: 'code:verify:x', title: 'A defect', severity: 'high', category: 'code', scope: 'system',
  owner: 'implementer', location: { path: 'src/core/stats.py', line_start: 1, line_end: 2 },
  spec_ref: '', repro: 'read it', observed: 'wrong', expected: 'right',
  ...extra,
})

// One hidden-scenario score record, valid against the holdout-data schema.
export const score = (extra = {}) => ({ scenario: 'login', ran: true, satisfaction: 0.9, must_pass: true, ...extra })

// One unit row valid against schemas/story-unit.schema.json: every required key of the survey
// answer's units, empty by type, as the universal tests build theirs.
export const unit = (id, extra = {}) => ({
  id, position: 'ready', worktree: '/p/.wt/' + id, tree: '/p/.wt/' + id, branch: 'feature/' + id,
  base: 'b', head: '', story_path: 'stories/' + id + '.md', bcs: [], bc_paths: [], acs: [],
  conventions: '', demo_dir: '', criticality: 'high',
  kind: 'feature', tests_agent: 'test-writer', tests_method: 'failing-tests', impl_agent: 'implementer',
  impl_method: 'tdd', red_gate: true, repo: '', security: false, ui: false,
  demo_required: false, waived: [], guidance: '', deferred: [], diff_patch: '', test_output: '',
  review_rules: '', dirty: false, open_pr: '', rounds_used: 0, blocked: {}, fixes: [],
  review_items: [], descope_notes: [], ...extra,
})

// ---------------------------------------------------------------- the step table (the plan's 3.3)

// One row per step the script may dispatch. Relays answer from their command; review rows carry
// loop 1 and the pass.
const stepRows = () => [
  { key: 'survey', re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { key: 'baseline', re: /^baseline-r\d+(-lost)?$/, agent: 'clerk', relay: true, gate: true },
  { key: 'measured', re: /^measured-r\d+(-lost)?$/, agent: 'clerk', relay: true, gate: true },
  { key: 'only', re: /^only-[a-z]+$/, agent: 'clerk', relay: true, gate: true },
  { key: 'new-fix', re: /^new-fix-r\d+$/, agent: 'clerk', relay: true, newfix: true },
  { key: 'close', re: /^close(-2)?$/, agent: 'clerk', relay: true },
  { key: 'review-adversary', re: /^review-adversary-l1-p\d+$/, agent: 'adversary', method: 'review-system', reviewData: true, loop: 1 },
  { key: 'review-security', re: /^review-security-reviewer-l1-p\d+$/, agent: 'security-reviewer', method: 'security-review', reviewData: true, loop: 1 },
  { key: 'review-ui', re: /^review-ui-reviewer-l1-p\d+$/, agent: 'ui-reviewer', method: 'ui-review', reviewData: true, loop: 1 },
  { key: 'holdout', re: /^review-holdout-b\d+-l1-p\d+$/, agent: 'holdout-evaluator', method: 'holdout-eval', holdoutData: true, loop: 1 },
  { key: 'arbitrate', re: /^arbitrate-l1$/, agent: 'architect', method: 'arbitrate', rulingData: true, loop: 1 },
]

const rowFor = (name) => {
  for (const row of stepRows()) {
    if (row.re.test(name)) return { ...row, name }
  }
  return null
}

// contract(run): every call the run made must match its row of the step table — agent, method,
// tier, data keys — and a clerk's prompt must carry the relay text. A review row's identity
// carries loop 1 and the pass; an arbitrate row's carries the loop.
export function contract(run) {
  const { tiers, agents } = tierTable()
  const problems = []
  for (const call of run.calls || []) {
    if ((call.label || '').startsWith('spike ')) continue // the spike runner's own label
    const childIdentity = /Return step = ({.*?}) unchanged\./.exec(call.prompt || '')?.[1]
    if (childIdentity && JSON.parse(childIdentity).workflow === 'story') continue // the child's own steps
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    const row = rowFor(name)
    if (!row) {
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    if (row.relay) continue
    const method = /^Method: (\S+)\./m.exec(call.prompt || '')?.[1]
    const identity = /Return step = ({.*?}) unchanged\./.exec(call.prompt || '')?.[1]
    const id = identity ? JSON.parse(identity) : null
    if (!method) problems.push(`${at}: the prompt names no method`)
    else if (row.method && method !== row.method) {
      problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
    }
    const want = tiers[agents[agent]]
    if (want && (call.model !== want.model || call.effort !== want.effort)) {
      problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
    }
    if (id && row.loop && (id.loop !== 1 || id.pass === undefined)) {
      problems.push(`${at}: the review row's identity carries no loop 1 and pass`)
    }
    if (fs.existsSync(agentFile) && method) {
      const text = fs.readFileSync(agentFile, 'utf8')
      const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
      if (!section.includes(`\`${method}\``)) {
        problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
      }
    }
    if (method) {
      const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
      else if (call.schema?.properties?.data?.required) {
        const resultSection = fs.readFileSync(methodFile, 'utf8').split('## Result', 2)[1] || ''
        for (const field of call.schema.properties.data.required) {
          if (!resultSection.includes(`\`${field}\``)) {
            problems.push(`${at}: methods/${method}.md does not name \`data.${field}\` in its Result`)
          }
        }
      }
    }
  }
  return problems
}

// ---------------------------------------------------------------- the roster, from tests/lint/roster.toml

const tierTable = () => {
  const text = fs.readFileSync(ROSTER_FILE, 'utf8')
  const section = (name) => {
    const match = new RegExp(`^\\\\[${name}\\\\]([^[]*)`, 'm').exec(text)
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
  ok: true, error: '', run_id: sc.runId || 'r1', workflow: 'verify',
  subject: '', cycle: sc.cycle ?? 'c-1', scope: sc.scope ?? 'delta',
  project_dir: '/proj', plugin_root: '/plugin', head: sc.head ?? 'h1',
  preconditions: [], done: [], units: sc.units || [],
  config: surveyConfig({
    ...(sc.config || {}),
    // A scenario's `frame: undefined` means no frame values stood: the schema
    // requires the member, so the survey prints the empty object (ORCH-205).
    frame: ('frame' in sc ? sc.frame : { route: 'standard', first_release: false, required: ['baseline'] }) ?? {},
  }),
  limits: sc.limits || {}, leftovers: [], spikes_used: 0, rounds_used: sc.rounds_used ?? 0,
  decisions: [], waived: sc.waived || [], next: { kind: 'workflow', command: 'vsdd-factory:verify', args: {} },
  elsewhere: [], hand_commits: [],
})

// A release-gate answer shaped to the gate-result schema. The first call of a round is the
// baseline; a measured answer follows it when the scenario lists a second gate.
//
// A gate entry may carry `lost`: the keys (dotted at depth, 'metrics.required') the clerk's first
// answer of that call left out (ORCH-552). The relay hands the clerk S_GATE, and the script holds
// the reader's conditions on a yes answer only (r2-C1-1): a yes answer that lost a key is asked
// for once more -- the call's label ends '-lost' -- and the clerk then answers whole. The first
// answer that the clerk's own schema check refuses is kept, with the key it names, in
// `sc.reasked` (the run's `reasked`); S_GATE leaves no answer of the gate's own shapes refused,
// so the ask-again is the script's and `reasked` stays empty.
const gateOf = (sc) => {
  const list = sc.gates && sc.gates.length ? [...sc.gates] : [{
    passed: true, sha: 'h1',
    metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } },
  }]
  return (schema) => {
    const g = list.length > 1 ? list.shift() : list[0]
    const { lost, ...printed } = structuredClone(g)
    const whole = {
      ok: true, error: '', gate: 'release', subject: 'c-1', sha: '', evidence: '', test_output: '',
      findings: [], failures: [], passed: false, diff_patch: '', metrics: {},
      ...printed,
    }
    if (!Array.isArray(lost) || !lost.length) return whole
    const lossy = structuredClone(whole)
    for (const key of lost) {
      const parts = String(key).split('.')
      let at = lossy
      for (const part of parts.slice(0, -1)) at = at && typeof at === 'object' ? at[part] : undefined
      if (at && typeof at === 'object') delete at[parts[parts.length - 1]]
    }
    try {
      validateValue(schema, lossy, "the clerk's first answer")
    } catch (e) {
      sc.reasked.push(String((e && e.message) || e))
      return whole
    }
    return lossy
  }
}

const closeAnswerOf = (sc) => {
  const list = sc.close && sc.close.length ? [...sc.close] : []
  return (prompt) => {
    if (list.length) {
      const c = list.length > 1 ? list.shift() : list[0]
      return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [], ...c }
    }
    const failed = /--outcome failed/.test(prompt || '')
    return {
      ok: true, error: '', status: failed ? 'failed' : 'needs_human', progress: true, decisions: [],
      next: failed ? { kind: '' } : { kind: 'human', command: 'vsdd decide', args: {} },
      sync: null, not_pushed: [], uncommitted: [],
    }
  }
}

const defaultStep = (sc) => {
  let surveyUsed = 0
  const gateAnswer = gateOf(sc)
  const closeAnswer = closeAnswerOf(sc)
  const fixAnswers = sc.fixes && sc.fixes.length ? [...sc.fixes] : []
  const clerk = (prompt, opts = {}) => {
    const line = prompt.split('\n').pop()
    if (/survey verify/.test(line)) {
      surveyUsed++
      const base = surveyAnswer(sc)
      return sc.survey ? sc.survey(base, surveyUsed) : base
    }
    if (/gate release/.test(line)) return gateAnswer((opts || {}).schema)
    if (/story new-fix/.test(line)) {
      const next = fixAnswers.length > 1 ? fixAnswers.shift() : fixAnswers[0]
      const refused = !next || next.ok === false || next.error !== undefined
      return {
        ok: !refused, error: refused ? String((next && next.error) || 'no fix story was written') : '',
        run_id: 'r1', workflow: 'story', subject: '',
        cycle: 'c-1', scope: '', project_dir: '/proj', plugin_root: '/plugin', head: '',
        preconditions: [], done: [], units: (next && next.units) || [], config: surveyConfig({}),
        limits: {}, leftovers: [], spikes_used: 0, rounds_used: 0, decisions: [], waived: [], next: { kind: '' },
        elsewhere: [], hand_commits: [],
      }
    }
    if (/checkpoint verify/.test(line)) return closeAnswer(line)
    throw new Error(`the clerk was asked an unknown command: ${line}`)
  }
  const step = (prompt, opts = {}) => {
    const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    const over = (sc.steps || {})[identity.name]
    const base = {
      step: { ...identity }, status: 'done', summary: '', head: 'h1', gates: [], artifacts: [], data: {},
    }
    if (identity.workflow === 'story') {
      // The profile child's work step: its gated green gate passes at the head it leaves.
      base.gates = [{ ok: true, gate: 'green', subject: identity.subject, passed: true, sha: 'h1', evidence: 'e', failures: [] }]
      return base
    }
    const need = ((((opts || {}).schema || {}).properties || {}).data || {}).required || []
    const claimed = /Claims to verify from the last pass: (\[[\s\S]*?\])\./.exec(prompt)
    const headAsked = /Commit reviewed: (\S+)\./.exec(prompt)
    if (need.includes('reviewed_sha')) {
      base.data = {
        reviewed_sha: headAsked ? headAsked[1] : '',
        findings: (sc.findings && sc.findings[identity.name]) || [],
        claim_checks: (sc.claims && sc.claims[identity.name]) ||
          (claimed ? JSON.parse(claimed[1]).map((c) => ({ key: c.key, outcome: 'resolved' })) : []),
        coverage: [],
      }
    } else if (need.includes('scores')) {
      base.data = {
        scores: (sc.scores && sc.scores[identity.name]) ?? [score()],
        symptoms: (sc.symptoms && sc.symptoms[identity.name]) ?? [{ scenario: 'login', observed: 'the flow stalls', expected: 'the flow completes' }],
      }
      base.head = ''
    } else if (need.includes('rulings')) {
      base.data = { rulings: (sc.rulings && sc.rulings[identity.name]) || [] }
    }
    if (over === undefined) return base
    return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
  }
  return { clerk, step }
}

// ---------------------------------------------------------------- the run

// Run the shipped verify.js once. The defaults give a delta run with no open story, one baseline
// that passes with nothing else required, a converged round and a close that answers by the
// --outcome the script sent. A scenario is never consumed by its run.
export async function runVerify(scenario = {}) {
  const sc = {
    ...scenario,
    gates: [...(scenario.gates || [])],
    close: [...(scenario.close || [])],
    fixes: [...(scenario.fixes || [])],
    reasked: [],
  }
  const { clerk, step } = defaultStep(sc)
  const relayOf = sc.replay
    ? (prompt) => {
        const line = prompt.split('\n').pop()
        const answer = (sc.replay.answers || []).find((a) => !a.used && a.command && line.includes(a.command))
        if (answer) {
          answer.used = true
          return answer.result
        }
        const next = (sc.replay.answers || []).find((a) => !a.used)
        if (next) {
          next.used = true
          return next.result
        }
        return { ok: false, error: 'the replay answers ran out', status: '', progress: false, decisions: [], next: { kind: '' } }
      }
    : null
  const agents = {
    '*': async (prompt, opts) => {
      if (((opts || {}).agentType || '') === 'vsdd-factory:spike-runner') {
        return { ledger_id: 'L1', question: 'q', verdict: 'answered', answer: 'the finding', method: 'probe', evidence: [], confidence: 0.9, cached: false }
      }
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (!identity) return relayOf ? relayOf(prompt) : clerk(prompt, opts)
      return step(prompt, opts)
    },
  }
  const run = await runWorkflowFile(VERIFY_FILE, {
    args: scenario.args ?? { cycle: 'c-1' },
    agents,
    maxAgents: scenario.maxAgents || 600,
    workflows: UNIVERSAL.children,
  })
  run.problems = contract(run)
  run.reasked = sc.reasked
  return run
}

// ---------------------------------------------------------------- the scenarios

export const SCENARIOS = {
  // The clean delta run: no open story, baseline passed with nothing else required, the round
  // converged on the first pass, the close answers by the --outcome the script sent.
  clean: {},
  // A reviewer's finding open after round 1, delivered by a fix story, gone in round 2. The
  // measured answer of round 1 is the second gate call, at the baseline's own commit.
  reviewFixed: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })] },
    fixes: [{ units: [unit('S-9.99', { fixes: ['code:r1'] })] }],
  },
  // A scenario under its floor in round 1, over it in round 2 (resolved); the run converged.
  // The reviewer's claims are empty: only the measurement can resolve the holdout claim (D9).
  holdoutFixed: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    scores: { 'review-holdout-b1-l1-p1': [score({ satisfaction: 0.3 })], 'review-holdout-b1-l1-p2': [score({ satisfaction: 0.9 })] },
    claims: { 'review-adversary-l1-p2': [] },
    fixes: [{ units: [unit('S-9.98', { fixes: ['holdout:login'] })] }],
  },
  // The scenario under its floor again: the claim is not resolved and the run ends at the cap.
  holdoutAgain: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h3', diff_patch: '/p/d3.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h2', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h4', diff_patch: '/p/d4.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [{}], base: 'h3', holdout: { seed: '', contracts: {} } } },
    ],
    scores: {
      'review-holdout-b1-l1-p1': [score({ satisfaction: 0.3 })],
      'review-holdout-b1-l1-p2': [score({ satisfaction: 0.3 })],
      'review-holdout-b1-l1-p3': [score({ satisfaction: 0.2 })],
      'review-holdout-b1-l1-p4': [score({ satisfaction: 0.2 })],
    },
    fixes: [
      { units: [unit('S-9.97', { fixes: ['holdout:login'] })] },
      { units: [unit('S-9.96', { fixes: ['holdout:login'] })] },
      { units: [unit('S-9.96', { fixes: ['holdout:login'] })] },
    ],
  },
  // A reviewer's finding the reviewers never check again: no claim_checks on it anywhere, so it
  // stays open to the cap (the s3 rebuild's stuck shape; WR-wf-verify-6).
  reviewerStuck: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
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
  },
  // ORCH-552: the measured relay's first answer lost `metrics` (the long answer of the leg); the
  // script holds the reader's conditions on a yes answer only and asks once more (r2-C1-1), and
  // the clerk then answers whole: the run goes on. The third entry is that whole answer.
  measuredLostMetrics: {
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // The same, the key lost inside `metrics`: the reader's own condition, `metrics.required`.
  measuredLostRequired: {
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.required'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-552, the second sighting: the FAILED baseline's own relay lost `metrics` (a long
  // answer: failures and findings). The script asks once more (r2-C1-1), the clerk answers
  // whole, and the run goes on -- the failed round names its finding, the fix story is
  // written, and round 2 measures. The second entry is the ask-again's whole answer; the
  // last two are round 2's baseline and measured answer.
  baselineFailedLostMetrics: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['metrics'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    claims: { 'review-adversary-l1-p2': [] },
    fixes: [{ units: [unit('S-9.96', { fixes: ['mut:core'] })] }],
  },
  // The same FAILED baseline, the key lost twice: the ask-again is answered metric-less too,
  // the relay refuses with the key named, and the reader reads that refusal as any refusal.
  baselineFailedLostTwice: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['metrics'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['metrics'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-552, the reader's other keys. The FAILED baseline's relay lost `findings` (the tool
  // prints findings on every ok answer, so a lost one is a relay loss): asked once more,
  // answered whole, and the run goes on -- the failed round names its finding, the fix story
  // is written, and round 2 measures.
  baselineFailedLostFindings: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['findings'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    claims: { 'review-adversary-l1-p2': [] },
    fixes: [{ units: [unit('S-9.97', { fixes: ['mut:core'] })] }],
  },
  // The FAILED measured round's relay lost `findings`: the round's baseline relay was whole,
  // so the round's review runs; asked once more and answered whole, the failed measured round
  // names its finding, the fix story is written, and round 2 measures and converges.
  measuredFailedLostFindings: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['findings'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    claims: { 'review-adversary-l1-p2': [] },
    fixes: [{ units: [unit('S-9.98', { fixes: ['mut:core'] })] }],
  },
  // The measured relay lost `metrics.needs` while the baseline asked for the security review:
  // without the ask-again the run would read needs as {} and skip the review the tool asked
  // for, with no word. Asked once more, answered whole, the security review runs and the round
  // converges.
  measuredLostNeeds: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.needs'], metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // The measured relay lost `metrics.holdout_batches` and the ask-again is answered without it
  // too: the relay refuses with the key named, and the reader reads that refusal as any
  // refusal -- the run stops before any round with the relay's sentence.
  measuredLostBatchesTwice: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.holdout_batches'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.holdout_batches'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-1146 (r2-C1-1): the tool's own not-attempted refusal -- ok false, gate 'release', a
  // commit, the gate job's own error, empty metrics -- names the gate and the commit and is a
  // no answer, never a loss: the relay keeps it as it stands and asks no -lost call, and the
  // reader ends the run with the tool's own sentence.
  baselineNotAttempted: {
    frame: { route: 'standard', first_release: false, required: ['baseline'] },
    gates: [{ ok: false, error: 'the gate job failed', gate: 'release', sha: 'h1', metrics: {} }],
  },
  // The same not-attempted refusal at the measured relay, behind a whole passing baseline.
  measuredNotAttempted: {
    frame: { route: 'standard', first_release: false, required: ['baseline'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { ok: false, error: 'the gate job failed', gate: 'release', sha: 'h1', metrics: {} },
    ],
  },
  // ORCH-1147 (E4): a passed baseline that carries no findings key at all is read as it stands
  // -- the ask-again's findings branch holds on a failed answer only -- so no -lost call is
  // made and the round converges.
  passedBaselineNoFindings: {
    frame: { route: 'standard', first_release: false, required: ['baseline'] },
    gates: [
      { passed: true, sha: 'h1', lost: ['findings'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-1147 (E7): the measured answer's metrics.needs present but null is a loss the reader
  // refuses for -- presence alone is not the object the predicate asks: asked once more,
  // answered whole, the security review the baseline asked for runs and the round converges.
  measuredLostNeedsNull: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: null, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-1147 (E6): the measured answer's metrics.needs present as a string is a loss too --
  // the predicate asks an object, not any truthy value: asked once more, answered whole, the
  // round goes on.
  measuredLostNeedsString: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: 'security', holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-1147 (E8): the measured answer's metrics.holdout_batches present but null, and present
  // as a string, are each a loss the predicate asks once more for: answered whole, the round
  // converges.
  measuredLostBatchesNull: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: null, base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  measuredLostBatchesString: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: 'b1', base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-1147 (E13): two keys lost together, and the twice-lost sentence names the predicate's
  // first -- metrics.needs is read before metrics.holdout_batches.
  measuredLostNeedsAndBatchesTwice: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.needs', 'metrics.holdout_batches'], metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h1', diff_patch: '/p/d1.patch', lost: ['metrics.needs', 'metrics.holdout_batches'], metrics: { required: ['baseline', 'mutation'], needs: { security: true }, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // ORCH-1147 (E14): a failed answer that lost findings and metrics.required together names
  // metrics.required in its twice-lost sentence -- the reader's metrics.required is read
  // before the findings branch.
  baselineLostFindingsAndRequiredTwice: {
    frame: { route: 'standard', first_release: false, required: ['baseline'] },
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['findings', 'metrics.required'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], lost: ['findings', 'metrics.required'], metrics: { required: ['baseline'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
    ],
  },
  // A failed baseline round whose finding is gone in the passed round: the measured claim
  // resolves. The round's review runs (the frame asks adversarial; the passed baseline carries
  // the delta's patch) and its claims are empty: only the measurement can resolve the measured
  // claim of round 1 (D9; WR-wf-verify-6).
  measuredFixed: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [
      { passed: false, sha: 'h1', findings: [finding({ key: 'mut:core', category: 'test', owner: 'implementer', scope: 'integration' })], failures: ['the mutation score is under the bar'], metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h0', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
      { passed: true, sha: 'h2', diff_patch: '/p/d2.patch', metrics: { required: ['baseline', 'mutation'], needs: {}, holdout_batches: [], base: 'h1', holdout: { seed: '', contracts: {} } } },
    ],
    claims: { 'review-adversary-l1-p2': [] },
    fixes: [{ units: [unit('S-9.95', { fixes: ['mut:core'] })] }],
  },
  // Every review method one round dispatches: the adversary and the security reviewer beside
  // the measured check, then the UI review and an evaluator (the p1 tie dump; WR-wf-verify-11).
  allReviewed: {
    frame: { route: 'standard', first_release: false, required: ['baseline', 'adversarial'] },
    gates: [{
      passed: true, sha: 'h1', diff_patch: '/p/d1.patch', test_output: 'junit', evidence: 'ev',
      metrics: { required: ['baseline', 'perf'], needs: { security: true, ui: true }, holdout_batches: [{}], base: 'h0', holdout: { seed: '', contracts: {} } },
    }],
  },
  // The close's own word, silence and a lost tool. Silence is spelled as an empty error
  // (ORCH-117): a close whose error carries a reason of its own is a refusal, not silence.
  closeSilent: {
    close: [
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } },
    ],
  },
  closeSilentTwice: {
    close: [
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  closeLostRelay: {
    // The stamped relay's own lost-answer sentence -- 'The clerk step returned nothing,
    // twice.' -- is silence too (ORCH-117): asked once more, and twice silent is the
    // checkpoint not answering, never a refusal.
    close: [
      { ok: false, error: 'The clerk step returned nothing, twice.', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'The clerk step returned nothing, twice.', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  closeRefused: {
    // A refusal is an answer (ORCH-117): the checkpoint could not finish, and says why.
    close: [
      { ok: false, error: 'the verify checkpoint could not finish: verify.json is 8088 bytes; the cap is 4000', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  closeSilentThenRefused: {
    // A silent first answer followed by a refusal: the refusal is what is kept (ORCH-117).
    close: [
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'the verify checkpoint could not finish: verify.json is 8088 bytes; the cap is 4000', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  closeNotOnPath: {
    close: [
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  surveySilent: {
    survey: (s0) => ({ ...s0, ok: false, workflow: '', error: 'the terminal printed nothing', run_id: '' }),
  },
  surveyRefused: { survey: (s0) => ({ ...s0, ok: false, error: 'unmet: cycle_open', run_id: '' }) },
  surveyHubRefusal: {
    survey: (s0) => ({ ...s0, ok: false, run_id: '', error: 'survey verify runs once at the hub: run it without --repo' }),
  },
  surveyOpenedRun: { survey: (s0) => ({ ...s0, ok: false, error: 'the checkout is dirty mid-run' }) },
  surveyNotOnPath: {
    survey: (s0, n) => (n === 1 ? { ...s0, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' } : s0),
  },
  badTierOverride: { config: { tier_override: undefined } },
  noFrame: { frame: undefined },
  frameNoRequired: { frame: { route: 'standard', first_release: false, required: 'baseline' } },
  frameFirstReleaseNoBoolean: { frame: { route: 'standard', first_release: 'yes', required: ['baseline'] } },
  unknownLimit: { limits: { bogus_limit: 7 } },
  openStoriesLeft: {
    // A batch that does not fit: one story delivered, one skipped (M8).
    units: [unit('S-1.01'), unit('S-1.02')],
    limits: { agents: 75, stories_per_run: 24 },
  },
  storyUndelivered: {
    // A child that is not delivered stops the run before any gate call (M8).
    units: [unit('S-1.01', { blocked: { open: true, reason: 'the merge conflicts' } })],
  },
  childThrows: { units: [unit('S-1.01')] },
  agentBudget: { limits: { agents: 3 }, units: [unit('S-1.01')] },
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the forms

const calls = (run) => (run.calls || [])
  .filter((c) => c.result && c.result.step)
  .map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result }))

// The relay answers in run order: the gate results a pytest consumer reads the round entries from.
const relayCalls = (run) => (run.calls || [])
  .filter((c) => c.result && !c.result.step)
  .map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result }))

const emit = (run, file) => {
  const payload = JSON.stringify({
    subject: run.result ? run.result.subject : '',
    calls: calls(run),
    relays: relayCalls(run),
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })
  if (file) fs.writeFileSync(file, `${payload}\n`)
  else process.stdout.write(`${payload}\n`)
}

// dump <name> [<file>]: run one scenario and print what a pytest consumer feeds to the tool's
// stores. A <name> that is no scenario of this module is a path to a file of answers
// ({"answers": [...], "args": {...}}), laid over the clean scenario — the form that gives the
// script the real answers a vsdd call printed (ORDER.md 9.7).
const dump = async (name, file) => {
  if (SCENARIOS[name]) {
    emit(await runVerify(SCENARIOS[name] || {}), file)
    return
  }
  const parsed = JSON.parse(fs.readFileSync(name, 'utf8'))
  const seeded = { replay: { answers: parsed.answers || [] } }
  if (parsed.args) seeded.args = parsed.args
  emit(await runVerify(seeded), file)
}

// batch <file>: the team-claims cross test's form (RX P7). For each case of the fixture, as the
// file names its units and limits, the script runs in the harness with a survey that answers them
// and the profile's child, which returns a delivered result; the form prints one JSON array, an
// entry a case: {"started": [<ids in the order the first runStories() call started them>]}, read
// from the child steps the run actually started.
const batch = async (file) => {
  const parsed = JSON.parse(fs.readFileSync(file, 'utf8'))
  const cases = parsed.unit_cases || []
  const out = []
  for (const one of cases) {
    const run = await runVerify({
      units: (one.units || []).map((u) => unit(u.id, u)),
      limits: one.limits || {},
      args: { cycle: one.cycle || 'c-1' },
    })
    const started = []
    for (const call of run.calls || []) {
      if (call.agentType !== 'vsdd-factory:implementer') continue
      const identity = /Return step = ({.*?}) unchanged\./.exec(call.prompt || '')
      const id = identity ? JSON.parse(identity[1]) : null
      if (id && id.workflow === 'story' && id.name === 'work' && !started.includes(id.subject)) {
        started.push(id.subject)
      }
    }
    out.push({ started })
  }
  process.stdout.write(`${JSON.stringify(out)}\n`)
}

// table: print the step table as JSON, one row per step: {key, step, agent, method, data}.
const table = async () => {
  const rows = stepRows().map((row) => ({
    key: row.key,
    step: row.re.source,
    agent: row.agent,
    method: row.method || '',
    data: row.reviewData ? 'review' : row.holdoutData ? 'holdout' : row.rulingData ? 'ruling' : '',
  }))
  process.stdout.write(`${JSON.stringify(rows)}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const form = process.argv[2]
  if (form === 'dump') await dump(process.argv[3], process.argv[4])
  else if (form === 'batch') await batch(process.argv[3])
  else if (form === 'table') await table()
  else {
    process.stderr.write('usage: node verify_scenario.mjs dump <name|file> [<out>] | batch <file> | table\n')
    process.exit(2)
  }
}
