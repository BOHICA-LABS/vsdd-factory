// The maintain scenario harness: runs the shipped
// plugins/vsdd-factory/workflows/maintain.js with stubs, one scenario at a
// time, and holds every call to the step table of plan
// widen/wave-4/wf-maintain.md 3.3. Node built-ins only; see maintain.test.mjs
// for the tests and the `dump`, `replay` and `batch` forms' consumers.
//
//   import { MAINTAIN_FILE, frame, sweep, newfix, survey, SCENARIOS, runMaintain } from './maintain_scenario.mjs'
//   const run = await runMaintain({ ...SCENARIOS.fixes })
//
// The clerk answers by the command in its prompt: the survey, the measured
// relay, new-fix and the close. A step answers from its identity line, by
// default done with sweep data whose shape the method's own Result names.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, stampedTempWorkflow, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const MAINTAIN_FILE = path.join(PLUGIN, 'workflows', 'maintain.js')
const ROSTER_FILE = path.join(ROOT, 'tests', 'lint', 'roster.toml')

// --------------------------------------------------------------- the shapes

// The frame row's answer (3.5): the tree, the nine sweeps each with its
// inputs, the skips. `extra` is merged shallowly over it.
export const frame = (extra = {}) => ({
  report_only: false,
  tree: '/proj/.worktrees/_integration',
  sweeps: [
    { name: 'measured-sweeps', inputs: {} },
    { name: 'dependency-triage', inputs: {} },
    { name: 'docs-drift', inputs: { docs: ['/proj/docs'], source: ['/proj/src'] } },
    { name: 'pattern-consistency', inputs: { conventions: ['/proj/.factory/specs/architecture/conventions.md'] } },
    {
      name: 'scenario-freshness',
      inputs: {
        batches: [['HS-001']],
        scenario_dir: ['/proj/.factory/holdout'],
        scenarios: ['/proj/.factory/holdout/HS-001.md'],
        contracts: ['/proj/.factory/specs/product/contracts/1.01/BC-1.01.001.md'],
      },
    },
    { name: 'accessibility', inputs: { ux: ['/proj/.factory/specs/ux/overview.md'], design_system: ['/proj/.factory/specs/ux/design-system/tokens.css'] } },
    { name: 'design-drift', inputs: { ux: ['/proj/.factory/specs/ux/overview.md'], design_system: ['/proj/.factory/specs/ux/design-system/tokens.css'] } },
    { name: 'risks-and-assumptions', inputs: { domain: ['/proj/.factory/specs/product/domain/assumptions.md'] } },
    { name: 'post-release-signals', inputs: { brief: ['/proj/.factory/specs/product/brief.md'] } },
  ],
  skipped: {},
  ...extra,
})

// The canned config of a maintain survey: the three required members and
// the frame beside them.
export const config = (extra = {}) => surveyConfig({
  frame: frame(),
  revise: {},
  notes: [],
  ...extra,
})

// A survey answer valid against schemas/survey.schema.json, maintain frame.
export const survey = (extra = {}) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'maintain', subject: '', cycle: 'C-1', scope: 'full',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b0', preconditions: [], done: [], units: [],
  config: config(), limits: {}, leftovers: [], spikes_used: 0, rounds_used: 0, decisions: [], waived: [],
  next: { kind: 'workflow', command: 'vsdd-factory:story', args: {} },
  ...extra,
})

// A gate result as `vsdd gate sweep` prints it: the checks' records and the
// two aggregate keys the script reads (N2).
export const sweep = (n, extra = {}) => ({
  ok: true, gate: 'sweep', subject: 'sweep', passed: true, sha: `g${n}`, evidence: `ev-sweep${n}`,
  failures: [], error: '', findings: [],
  metrics: {
    checks: {
      audit: { passed: false, output: '3 vulnerable dependencies' },
      collect: { passed: true, files: ['.factory/research/inputs/support/2026-12-01.txt'] },
    },
    skipped: {},
    fixable: ['dep:left-pad:1'],
    findings_total: 0,
    seconds: 1.2,
    run: 'r1',
    only: '',
  },
  ...extra,
})

// A story unit (schemas/story-unit.schema.json), the shape new-fix answers.
export const unit = (id, extra = {}) => ({
  id, position: 'ready', worktree: '/p/.wt/' + id, tree: '/p/.wt/' + id, branch: 'feature/' + id,
  base: 'b', head: '', story_path: 'stories/' + id + '.md', bcs: [], bc_paths: [], acs: [],
  conventions: '', demo_dir: '', criticality: 'high', kind: 'fix', tests_agent: 'test-writer',
  tests_method: 'regression-test', impl_agent: 'implementer', impl_method: 'fix-findings',
  red_gate: true, repo: '', security: false, ui: false, demo_required: false, waived: [],
  guidance: '', deferred: [], diff_patch: '', test_output: '', review_rules: '', dirty: false,
  open_pr: '', rounds_used: 0, blocked: {}, fixes: [], review_items: [], descope_notes: [],
  ...extra,
})

// A new-fix answer: the fix stories the sweep's fixable findings draft.
export const newfix = (extra = {}) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'story', subject: 'S-9.01', cycle: 'C-1', scope: 'full',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b0', preconditions: [], done: [],
  units: [unit('S-9.01')], config: config(), limits: {}, leftovers: [], spikes_used: 0, rounds_used: 0,
  decisions: [], waived: [], next: { kind: 'workflow', command: 'vsdd-factory:story', args: {} },
  ...extra,
})

// A finding valid against schemas/finding.schema.json.
export const finding = (extra = {}) => ({
  key: 'dep:left-pad:1', title: 'A defect', severity: 'high', category: 'code', scope: 'unit',
  owner: 'implementer', location: { path: 'src/index.ts', line_start: 1, line_end: 2 },
  spec_ref: '', repro: 'r', observed: 'o', expected: 'e',
  ...extra,
})

// The wall test's marker: alphanumeric and hyphens only, so it survives a
// JSON round-trip and an includes() never misses a leak.
export const WALLED_MARKER = 'hs-maintain-wall-9'

// ---------------------------------------------------- the step table of 3.3

const stepRows = [
  { re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { re: /^measured-sweeps$/, agent: 'clerk', relay: true, gate: true },
  { re: /^new-fix$/, agent: 'clerk', relay: true },
  { re: /^close(-2)?$/, agent: 'clerk', relay: true },
  { re: /^dependency-triage(-retry\d+)?$/, agent: 'security-reviewer', method: 'security-review', data: 'sweep' },
  { re: /^docs-drift(-retry\d+)?$/, agent: 'technical-writer', method: 'docs-drift', data: 'sweep' },
  { re: /^pattern-consistency(-retry\d+)?$/, agent: 'code-reviewer', method: 'pattern-sweep', data: 'sweep' },
  { re: /^scenario-freshness-b(\d+)(-retry\d+)?$/, agent: 'holdout-evaluator', method: 'holdout-eval', data: 'holdout' },
  { re: /^scenario-freshness(-retry\d+)?$/, agent: 'scenario-reviewer', method: 'review-scenarios', data: 'sweep' },
  { re: /^accessibility(-retry\d+)?$/, agent: 'ui-reviewer', method: 'ui-review', data: 'sweep' },
  { re: /^design-drift(-retry\d+)?$/, agent: 'ui-reviewer', method: 'ui-review', data: 'sweep' },
  { re: /^risks-and-assumptions(-retry\d+)?$/, agent: 'researcher', method: 'risk-sweep' },
  { re: /^post-release-signals(-retry\d+)?$/, agent: 'researcher', method: 'discovery' },
]

const rowFor = (name) => {
  for (const row of stepRows) {
    const m = row.re.exec(name)
    if (m) return { ...row, name }
  }
  return null
}

// The relay's two background sentences, word for word.
export const BACKGROUND_SENTENCES =
  'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. ' +
  'Otherwise wait for it, as the notice says.'

const tierTable = () => {
  const text = fs.readFileSync(ROSTER_FILE, 'utf8')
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

// contract(run, override): every call against 3.3 - the agent, the method,
// the roster tier, the data schema, an identity with no loop and no pass,
// and the opener of a sweep's task.
export function contract(run, override = null) {
  const { tiers, agents } = tierTable()
  const problems = []
  for (const call of run.calls || []) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    if (/^spike /.test(call.label || '')) {
      if (call.agentType !== 'vsdd-factory:spike-runner') {
        problems.push(`${at}: the spike runner is not the spike-runner agent`)
      }
      continue
    }
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    if (/^S-\d+\.\d+ ·/.test(call.label || '')) continue // a child story's steps are no rows of 3.3
    const row = rowFor(name)
    if (!row) {
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const want = row.survey ? tiers[agents[agent]] || tiers.clerk : override || tiers[agents[agent]]
    if (want && (call.model !== want.model || call.effort !== want.effort)) {
      problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
    }
    if (row.relay) {
      if (!`${call.prompt}`.includes(BACKGROUND_SENTENCES)) {
        problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
      }
      continue
    }
    const prompt = call.prompt || ''
    const method = /^Method: (\S+)\./m.exec(prompt)?.[1]
    if (!method) problems.push(`${at}: the prompt names no method`)
    else if (method !== row.method) problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
    // 3.3's opener, and an identity with no loop and no pass (P10's reads).
    if (!prompt.includes(`Maintenance sweep ${row.name.replace(/-retry\d+$/, '')}. Sweep name: ${row.name.replace(/-retry\d+$/, '')}.`)) {
      problems.push(`${at}: the task does not open with the sweep's own words`)
    }
    const echo = /Return step = ({.*?}) unchanged\./.exec(prompt)
    const identity = echo ? JSON.parse(echo[1]) : null
    if (!identity) problems.push(`${at}: the prompt carries no identity to return`)
    else if ('loop' in identity || 'pass' in identity) {
      problems.push(`${at}: the identity carries a loop or a pass; a sweep's carries neither`)
    }
    // The data schema: sweep data for the sweeps, holdout data for the
    // evaluator, none for the researcher.
    const wantData = row.data === 'holdout'
      ? ['scores', 'symptoms']
      : row.data === 'sweep' ? ['sweep', 'findings', 'fixable'] : []
    if (wantData.length) {
      const got = call.schema?.properties?.data?.required || []
      for (const key of wantData) {
        if (!got.includes(key)) problems.push(`${at}: the schema's data names no ${key}`)
      }
    } else if ((call.schema?.properties?.data?.required || []).length) {
      problems.push(`${at}: the researcher's step takes no data schema`)
    }
    // The method exists and the agent file lists it.
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
    if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
    if (fs.existsSync(agentFile)) {
      const text = fs.readFileSync(agentFile, 'utf8')
      const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
      if (!section.includes(`\`${method}\``)) {
        problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
      }
    }
  }
  return problems
}

// ---------------------------------------------------------------- the stubs

// The default step answer: the identity echoed, done, and the data shape
// the method's Result names. An evaluator returns the scenario's scores.
const defaultStep = (sc) => async (prompt) => {
  const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
  const method = /^Method: (\S+)\./m.exec(prompt)?.[1] || ''
  const over = (sc.steps || {})[identity.name]
  const scores = sc.scores || [
    { scenario: 'HS-001', satisfaction: 0.9, must_pass: false, ran: true },
    { scenario: 'HS-002', satisfaction: 0.9, must_pass: false, ran: true },
    { scenario: 'HS-003', satisfaction: 0.9, must_pass: false, ran: true },
  ]
  const base = {
    step: { ...identity, attempt: Number(identity.attempt) || 1 }, status: 'done', summary: '',
    head: 'h1', gates: [], data: {},
  }
  if (method === 'holdout-eval') base.data = { scores, symptoms: [] }
  else base.data = {
    sweep: identity.name.replace(/-retry\d+$/, ''),
    findings: (sc.sweepFindings && sc.sweepFindings[identity.name]) || [],
    fixable: (sc.sweepFixable && sc.sweepFixable[identity.name]) || [],
  }
  if (over === undefined) return base
  return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
}

const clerkAnswer = (sc) => (prompt) => {
  const tail = prompt.split('\n').pop()
  if (/ survey maintain/.test(tail)) {
    const base = survey()
    return sc.survey ? sc.survey(base) : base
  }
  if (/ gate sweep/.test(tail)) {
    const list = sc.sweeps && sc.sweeps.length ? sc.sweeps : [sweep(1)]
    const g = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', gate: 'sweep', subject: 'sweep', passed: false, sha: '', evidence: '', failures: [], metrics: {}, ...g }
  }
 if (/ story new-fix/.test(tail)) {
    const list = sc.fixes && sc.fixes.length ? sc.fixes : [newfix()]
    const f = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', ...f }
  }
  if (/ checkpoint maintain/.test(tail)) {
    const list = sc.close && sc.close.length ? sc.close : [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }]
    const c = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, ...c }
  }
  return { ok: false, error: 'the clerk was asked for an unknown command', status: '', progress: false, decisions: [], next: { kind: '' } }
}

// ---------------------------------------------------------------- the run

// Run the shipped maintain.js once. The defaults give a clean run: nine
// sweeps due, the relay measured with the audit failed and the collection
// filed, one fix story, the close answering done.
export async function runMaintain(scenario = {}) {
  const sc = { ...scenario, sweeps: [...(scenario.sweeps || [])], close: [...(scenario.close || [])], fixes: [...(scenario.fixes || [])] }
  const stepStub = defaultStep(sc)
  const clerk = sc.clerk || clerkAnswer(sc)
  const agents = {
    '*': async (prompt, opts) => {
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (identity) return stepStub(prompt, opts)
      if (/^Method: spike\./.test(prompt)) {
        return { ledger_id: 'L1', question: 'which layering?', verdict: 'answered', answer: 'answered', method: '', evidence: [], confidence: 1, cached: false }
      }
      return clerk(prompt)
    },
  }
  const run = await runWorkflowFile(MAINTAIN_FILE, {
    args: sc.args === undefined ? '' : sc.args,
    agents,
    maxAgents: sc.maxAgents || 200,
    // The scenarios run the child stub this module names: a delivered fix
    // story, one agent call wide (RX P1's child shape, the batch form's).
    workflows: { 'vsdd-factory:story': BATCH_CHILD_FILE, ...(sc.workflows || {}) },
  })
  run.problems = contract(run, sc.override)
  return run
}

// The child of the universal profile (RX P1): each module makes its own
// file, removed at process exit; no file is shared. It reads the arguments
// as toys/toy-story.js does, runs one gated work step inside a try whose
// catch swallows the throw, calls no phase() and no clerk, and returns a
// delivered result.
const CHILD_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-maintain-child-'))
const childBody = (sink) => {
  if (!sink) {
    return "RUN.wf = 'story'\n" +
      "const sid = args.story\n" +
      "let outcome\ntry {\n" +
      "  const work = await gated('implementer', 'work', sid, `Change request: deliver the fix. Story: ${sid}. Do the work.`, 'green',\n" +
      "    { method: 'fix-findings', closing: 'gate green --story ' + sid + ' --run ' + RUN.id })\n" +
      "  outcome = { status: work.status }\n" +
      "} catch (e) {\n" +
      "  outcome = { status: 'failed' }\n" +
      "}\n" +
      "return { workflow: 'story', subject: sid, status: 'done', summary: `Fix story ${sid} delivered.`, pr: '', merged_sha: 'h1', deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes } }\n"
  }
  // The batch form's child: it records the id it started, where the form
  // reads it back.
  return "RUN.wf = 'story'\n" +
    "const sid = args.story\n" +
    "let outcome\ntry {\n" +
    "  await step('implementer', 'work', sid, 'Started fix story ' + sid + ' for the maintenance run.', { method: 'fix-findings' })\n" +
    "} catch (e) { /* the run answers regardless */ }\n" +
    "return { workflow: 'story', subject: sid, status: 'done', summary: `Fix story ${sid} delivered.`, pr: '', merged_sha: 'h1', deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes } }\n"
}
const CHILD_FILE = stampedTempWorkflow(CHILD_DIR, 'maintain-child', childBody(false), { name: 'story' })
const BATCH_CHILD_FILE = stampedTempWorkflow(CHILD_DIR, 'maintain-batch-child', childBody(true), { name: 'story' })
const BOOM_CHILD_FILE = path.join(CHILD_DIR, 'maintain-boom.js')
fs.writeFileSync(BOOM_CHILD_FILE, "throw new Error('the fix story run failed')\n")
// The waiting child: the story run answers needs_human, so the run's
// waiting count is taken from a child's status (path::waiting).
const NH_CHILD_FILE = stampedTempWorkflow(
  CHILD_DIR, 'maintain-nh-child',
  "RUN.wf = 'story'\n" +
  "return { workflow: 'story', subject: args.story, status: 'needs_human', summary: 'Fix story ' + args.story + ' waits for a person.', pr: '', merged_sha: '', deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes } }\n",
  { name: 'story' })
process.on('exit', () => {
  try { fs.rmSync(CHILD_DIR, { recursive: true, force: true }) } catch { /* gone */ }
})

export const BOOM_CHILD = BOOM_CHILD_FILE
export const NEEDS_HUMAN_CHILD = NH_CHILD_FILE

export const scenarioNames = () => Object.keys(SCENARIOS)

// -------------------------------------------------------------- the scenarios

const CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'done' } }]
const FAILED_CLOSE = [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }]
const BLOCKED_CLOSE = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }]

// The stamped relay's own lost-answer word: a close whose error is exactly
// this printed nothing (the relay invented nothing twice), so it is silence.
export const RELAY_LOST = 'The clerk step returned nothing, twice.'

// The two shapes of a close that answers no word (ORCH-118): silence is an
// empty error, or the stamped relay's own lost-answer sentence; a REFUSAL is
// any other error, which is an answer the script keeps.
const silentClose = (error) => ({ ok: false, error, status: '', progress: false, decisions: [], next: { kind: '' } })
const refusalClose = (error, extra = {}) =>
  ({ ok: false, error, status: '', progress: false, decisions: [], next: { kind: '' }, ...extra })

// A refusal's reason, the shape state/surveys's fault path prints.
export const REFUSED_REASON = 'the maintain checkpoint could not finish: maintain.json is 8088 bytes; the cap is 4000'
export const refusedOf = (length, extra = {}) =>
  refusalClose(REFUSED_REASON.slice(0, length) + (length > REFUSED_REASON.length
    ? 'r'.repeat(length - REFUSED_REASON.length) : ''), extra)

export const SCENARIOS = {
  // Row 1: no cycle open, the sweeps and the fix stories delivered.
  clean: {},
  // Row 3: the words and the object forms.
  words: { args: 'docs-drift accessibility' },
  objectArgs: { args: { sweeps: ['docs-drift', 'accessibility'] } },
  arrayOne: { args: { sweeps: 'docs-drift' } },
  foreignWord: { args: 'docs-drift intent=bug-fix' },
  // R1: the refusals.
  unknownSweep: { args: 'docs-drift nosuch', close: BLOCKED_CLOSE },
  badSweepChar: { args: 'docs-drift ../x', close: BLOCKED_CLOSE },
  badReportOnly: { args: 'docs-drift report_only=yes', close: BLOCKED_CLOSE },
  // R2: the survey's refusals.
  silentSurvey: { survey: (s) => ({ ...s, ok: false, workflow: '', error: 'the terminal printed nothing', run_id: '' }) },
  refusedSurvey: { survey: (s) => ({ ...s, ok: false, error: 'the frame refuses: another cycle holds the lock', run_id: '' }) },
  unmetNoRun: { survey: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'project_ready', met: false, detail: 'no project' }] }) },
  surveyNotOnPath: { survey: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' }) },
  openedRunFailure: { close: FAILED_CLOSE, survey: (s) => ({ ...s, ok: false, error: 'the checkout is dirty mid-run' }) },
  unknownLimit: { close: FAILED_CLOSE, survey: (s) => ({ ...s, limits: { bogus_limit: 7 } }) },
  badTier: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ tier_override: { model: 'fable' } }) }) },
  // R3 and 5.1: the frame's types.
  frameNoObject: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: 'yes' }) }) },
  frameNull: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: null }) }) },
  frameAbsent: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: undefined }) }) },
  frameNoBoolean: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: { ...frame(), report_only: 'yes' } }) }) },
  frameNoSweeps: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: { ...frame(), sweeps: {} } }) }) },
  frameEntryNoInputs: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: { ...frame(), sweeps: [{ name: 'docs-drift' }] } }) }) },
  frameForeignName: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: { ...frame(), sweeps: [{ name: 'measured-sweeps', inputs: {} }, { name: 'nosuch', inputs: {} }] } }) }) },
  frameNoSkipped: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: { ...frame(), skipped: [] } }) }) },
  // Row 2: report-only, though the survey returns units.
  reportOnly: { args: { report_only: 'true' }, survey: (s) => ({ ...s, config: config({ frame: frame({ report_only: true }) }), units: [unit('S-9.99')] }) },
  reportOnlyImplied: { survey: (s) => ({ ...s, config: config({ frame: frame({ report_only: true }) }), units: [unit('S-9.99')] }) },
  // 5.1's gate rows.
  gateOkFalse: { sweeps: [sweep(1, { ok: false, error: 'the sweep refused' })], close: BLOCKED_CLOSE },
  gateMetricsNoObject: { sweeps: [sweep(1, { metrics: 'no' })], close: BLOCKED_CLOSE },
  gateAuditOutputNoString: { sweeps: [sweep(1, { metrics: { checks: { audit: { passed: false, output: 7 } } } })], close: BLOCKED_CLOSE },
  gateCollectFilesNoStrings: { sweeps: [sweep(1, { metrics: { checks: { audit: { passed: true }, collect: { passed: true, files: [7] } } } })], close: BLOCKED_CLOSE },
  gateAuditPassed: { sweeps: [sweep(1, { metrics: { checks: { audit: { passed: true, output: '' }, collect: { passed: false, files: [] } }, skipped: {}, fixable: [] } })] },
  gateAuditSkipped: { sweeps: [sweep(1, { metrics: { checks: { collect: { passed: true, files: [] } }, skipped: { audit: 'not built yet' }, fixable: [] } })] },
  gateDead: { close: FAILED_CLOSE, steps: { 'docs-drift': () => { throw new Error('the step exploded') } } },
  // The gate cut the findings array: the total is metrics.findings_total.
  sweepTotals: {
    sweeps: [sweep(1, {
      findings: [finding(), finding(), finding()],
      metrics: {
        checks: {
          audit: { passed: false, output: '3 vulnerable dependencies' },
          collect: { passed: true, files: ['.factory/research/inputs/support/2026-12-01.txt'] },
        },
        skipped: {}, fixable: ['dep:left-pad:1'], findings_total: 120,
      },
    })],
  },
  // A path with a quote, a dollar, a newline and an accent rides in the JSON.
  awkwardPaths: { survey: (s) => ({ ...s, config: config({ frame: frame({ tree: "/proiécts/mon'al'" }) }) }) },
  // Row 6: a sweep that stops; the others finish, the result names it.
  blockedSweep: { close: BLOCKED_CLOSE, steps: { 'docs-drift': (r) => ({ ...r, status: 'blocked', summary: 'the docs directory is gone', head: '', gates: [] }) } },
  // Row 4: stories wait.
  storiesWaiting: { close: BLOCKED_CLOSE, fixes: [newfix({ units: [unit('S-9.01'), unit('S-9.02', { position: 'delivered' }), unit('S-9.03', { blocked: { open: true, decision: 'merge.S-9.03' } })] })] },
  // The evaluator's three scores: 0.4 must-pass, 0.9, 0.9 give two findings.
  scoresLow: { scores: [{ scenario: 'HS-001', satisfaction: 0.4, must_pass: true, ran: true }, { scenario: 'HS-002', satisfaction: 0.9, must_pass: false, ran: true }, { scenario: 'HS-003', satisfaction: 0.9, must_pass: false, ran: true }] },
  // 5.2: a resumed run skips the names in done.
  resume: { survey: (s) => ({ ...s, done: ['measured-sweeps', 'docs-drift', 'scenario-freshness-b1'] }), sweeps: [sweep(1, { sha: 'g1' })] },
  // The close's rows. Silence is an empty error, or the relay's own
  // lost-answer sentence; both are asked once more. A refusal is an answer:
  // it is kept, and the close is not asked again.
  closeSilentOnce: {
    close: [
      silentClose(''),
      { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } },
    ],
  },
  closeSilentAlways: {
    close: [silentClose(''), silentClose('')],
  },
  closeSilentRelay: {
    close: [silentClose(RELAY_LOST), silentClose(RELAY_LOST)],
  },
  closeRefused: {
    close: [refusalClose(REFUSED_REASON)],
  },
  closeRefusedLong: {
    close: [refusedOf(700)],
  },
  closeSilentThenRefused: {
    close: [silentClose(''), refusalClose(REFUSED_REASON)],
  },
  closeRefusedNoNext: {
    // The refusal's next is the checkpoint's own empty one: every field of
    // the answer prints now (ORCH-205). A next dropped outright is the
    // relay's lost key, held by close::classes's last block.
    close: [refusalClose(REFUSED_REASON)],
  },
  closeNotOnPath: {
    close: [
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  closeBlocked: { close: BLOCKED_CLOSE },
  // The budget spent before the fix stories: a child that cannot start.
  smallBudget: { close: BLOCKED_CLOSE, survey: (s) => ({ ...s, limits: { agents: 3, stories_per_run: 4, story_agents: 40 } }) },
  newfixRefused: { fixes: [newfix({ ok: false, error: 'the sweep data is not on disk', units: [] })], close: BLOCKED_CLOSE },
  newfixNoId: { close: BLOCKED_CLOSE, fixes: [newfix({ units: [{ broken: true }] })] },
  // Ten stories and the result still under 2,000 bytes (3.2).
  tenStories: { maxAgents: 900, fixes: [newfix({ units: Array.from({ length: 10 }, (_x, i) => unit(`S-9.${String(i + 1).padStart(2, '0')}`)) })] },
}

// The common run of the universal tests (RX P1): no argument words, the
// frame of the nine sweeps over the common answer, the stamped child.
export const UNIVERSAL = {
  args: {},
  text: '',
  survey: (s) => ({ ...s, config: { ...s.config, frame: frame() } }),
  children: { 'vsdd-factory:story': CHILD_FILE },
}

// ------------------------------------------------------------ the CLI forms

const printStep = (run) => ({
  result: run.result,
  error: run.error ? String(run.error.message || run.error) : null,
  problems: run.problems,
  agents: run.agentsUsed,
})

// dump <name>: one scenario, whole: the result and every prompt.
const dump = async (name) => {
  const run = await runMaintain({ ...(SCENARIOS[name] || {}), ...(name === 'batch-case' ? {} : {}) })
  process.stdout.write(`${JSON.stringify({
    ...printStep(run),
    prompts: (run.calls || []).map((c) => c.prompt || ''),
    labels: (run.calls || []).map((c) => c.label || ''),
  })}\n`)
}

// replay <name> <file>: the survey answers with the file's object alone -
// the form that lays a refused answer over a scenario (ORDER.md 9.7). One
// clerk call is expected: the survey's, asked once more when the refusal
// names no workflow.
const replay = async (name, file) => {
  const answer = JSON.parse(fs.readFileSync(file, 'utf8'))
  const scenario = { ...(SCENARIOS[name] || {}), survey: () => answer }
  const run = await runMaintain(scenario)
  const clerks = (run.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk')
  process.stdout.write(`${JSON.stringify({
    ...printStep(run),
    status: run.result ? run.result.status : '',
    summary: run.result ? run.result.summary : '',
    next: run.result ? run.result.next : null,
    clerkCalls: clerks.length,
    clerkCommands: clerks.map((c) => (c.prompt || '').split('\n').pop()),
    steps: (run.calls || []).filter((c) => c.agentType !== 'vsdd-factory:clerk').length,
  })}\n`)
}

// batch <file>: the cases of the team-claims fixture (RX P7), each run in
// the harness with a survey that answers its units and limits, a new-fix
// that answers no units (the started list is the first runStories call's),
// and a child that returns a delivered result; one JSON array, an entry a
// case, {started: [<the ids in the order the first call started them>]}.
const batch = async (file) => {
  const cases = JSON.parse(fs.readFileSync(file, 'utf8'))
  const out = []
  for (const one of cases.unit_cases || []) {
    const scenario = {
      survey: (s) => ({
        ...s,
        units: (one.units || []).map((u) => unit(u.id, u)),
        limits: one.limits || {},
      }),
      fixes: [newfix({ units: [] })],
      workflows: { 'vsdd-factory:story': BATCH_CHILD_FILE },
    }
    const run = await runMaintain(scenario)
    const started = []
    for (const call of run.calls || []) {
      const m = /Started fix story (\S+) for the maintenance run\./.exec(call.prompt || '')
      if (m && !started.includes(m[1])) started.push(m[1])
    }
    out.push({ name: one.name, started, error: run.error ? String(run.error.message || run.error) : null })
  }
  process.stdout.write(`${JSON.stringify(out)}\n`)
}

// seam <file>: the frame the real survey answered, laid over the common
// answer; the run's step results printed, for the tool's store.
const seam = async (file) => {
  const laid = JSON.parse(fs.readFileSync(file, 'utf8'))
  const scenario = {
    survey: (s) => ({
      ...s,
      run_id: laid.run || s.run_id,
      config: { ...s.config, frame: laid.frame },
    }),
    sweepFindings: laid.sweepFindings || {},
    sweepFixable: laid.sweepFixable || {},
  }
  const run = await runMaintain(scenario)
  const results = (run.calls || [])
    .filter((c) => c.result && c.result.step)
    .map((c) => ({ label: c.label, result: c.result }))
  process.stdout.write(`${JSON.stringify({
    error: run.error ? String(run.error.message || run.error) : null,
    result: run.result,
    results,
  })}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const [form, name, file] = process.argv.slice(2)
  if (form === 'dump' && name) await dump(name)
  else if (form === 'replay' && name && file) await replay(name, file)
  else if (form === 'seam' && name) await seam(name)
  else if (form === 'batch' && name) await batch(name)
  else {
    process.stderr.write('usage: node maintain_scenario.mjs dump <name> | replay <name> <file> | seam <file> | batch <file>\n')
    process.exit(2)
  }
}
