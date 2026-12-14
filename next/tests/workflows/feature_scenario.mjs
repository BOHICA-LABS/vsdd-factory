// The feature scenario harness: runs the shipped plugins/vsdd-factory/workflows/feature.js with
// stubs, one scenario at a time, and holds every call to the plan's step table (wf-feature.md
// 3.3). Node built-ins only; see feature.test.mjs for the tests and the `dump` and `batch`
// forms' consumers (wf-feature.md 7; RX P1, P7).
//
//   import { contract, SCENARIOS, runFeature, tables } from './feature_scenario.mjs'
//   const run = await runFeature({ ...SCENARIOS.fastBugfix })
//
// The clerk answers by the command in its prompt: the survey's answer is scenario.survey over
// the canned one; `vsdd feature route` answers scenario.routes (a sequence, the last repeating),
// the route answer the plan's R6 reads; `vsdd gate spec` answers scenario.checks (a sequence,
// the last repeating); the checkpoint answers scenario.close. steps[<name>] overrides one step.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig, stampedTempWorkflow } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')

// The universal profile (RX P1): the free text rides `request`, and the canned survey answers
// the frame of a run whose request opened the cycle. The child is the profile's own stamped,
// phase-free story: one gated step inside a try whose catch swallows the throw, no clerk call.
export const UNIVERSAL = {
  args: { request: 'r' }, text: 'r', free: 'request',
  survey: (s) => ({ ...s, config: surveyConfig({ ...(s.config || {}), frame: { request: 'CR-1', amendment: false, baseline: '', brief: BRIEF_PATH } }) }),
  children: { 'vsdd-factory:story': UNIVERSAL_CHILD_FILE() },
}

function UNIVERSAL_CHILD_FILE() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-feature-child-'))
  const body =
    "RUN.wf = 'feature-child'\n" +
    'const a = parseArgs(args, \'story\', [])\n' +
    'const sid = safe(a.story)\n' +
    'if (a.run_id) RUN.id = a.run_id\n' +
    'if (a.project_dir) RUN.dir = a.project_dir\n' +
    'if (a.plugin_root) RUN.root = a.plugin_root\n' +
    'RUN.tier = a.tier || null\n' +
    'if (a.limits) applyLimits(a.limits)\n' +
    'try {\n' +
    "  await gated('implementer', 'work', sid, `Story ${sid}: do the work.`, 'green',\n" +
    "    { method: 'tdd', closing: `gate green --story ${sid}` })\n" +
    '} catch (e) {\n' +
    '  // the child swallows its own throw: the parent charged the agent, the child answers\n' +
    '}\n' +
    'return { workflow: \'story\', subject: sid, status: \'done\', summary: \'\', pr: \'\', merged_sha: \'h1\', deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes } }\n'
  const file = stampedTempWorkflow(dir, 'feature-child', body)
  process.on('exit', () => {
    try { fs.rmSync(dir, { recursive: true, force: true }) } catch { /* a scratch of our own making */ }
  })
  return file
}

const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const FEATURE_FILE = path.join(PLUGIN, 'workflows', 'feature.js')

// ---------------------------------------------------------------- the tables, read from the script

// The routing tables of the standard route's check and review, and the readiness rows, have
// one home: the tables:feature block of the shipped script. This module evaluates that block
// from the script's own text, so a table retyped here is no table at all (WF wf-spec-8).
const SCRIPT_SOURCE = fs.readFileSync(FEATURE_FILE, 'utf8')
const TABLES = (() => {
  const open = '// ' + '>>> tables:feature'
  const close = '// ' + '<<< tables:feature'
  const at = SCRIPT_SOURCE.indexOf(open)
  const to = SCRIPT_SOURCE.indexOf(close)
  if (at < 0 || to < 0 || to < at) throw new Error('feature.js lost its tables:feature markers')
  const block = SCRIPT_SOURCE.slice(at, to)
  // The block's ROUTE spreads S_GATE, the stamped literal of gate-result.schema.json: the
  // build strips the file's $schema/$id, nothing the view reads.
  const S_GATE = JSON.parse(fs.readFileSync(path.join(PLUGIN, 'schemas', 'gate-result.schema.json'), 'utf8'))
  return new Function('S_GATE', `${block}; return { PARTS, FIXES, PART_OWNERS, partDirs, partOfPrefix, placeOf, shown, rowOf, groupsOf, itemsOf, normItems, READY, FAST_ROUTES, ROUTE }`)(S_GATE)
})()

export const PARTS = TABLES.PARTS
export const FIXES = TABLES.FIXES
export const READY = TABLES.READY

// The tables, for `node feature_scenario.mjs tables` (plan 7).
export const tables = () => ({ PARTS, FIXES, READY, FAST_ROUTES: TABLES.FAST_ROUTES, ROUTE: TABLES.ROUTE })

// The opening lines, spelled as the script's W spells them, from the script's own table.
// The brief stands when the frame carries the key (ORCH-236): with it the opener names the
// brief at the frame's path; without it the opener says there is none, in the script's own
// ruled sentence.
export const BRIEF_PATH = '.factory/specs/product/brief.md'
export const NO_BRIEF_SENTENCE = 'This project has no brief: its specification was recovered from the code. The change request and the change analysis are what the specification is judged against.'
const dirsLine = (parts, brief = BRIEF_PATH) => {
  const dirs = `Specification directories: ${parts.map((p) => `${p} .factory/${TABLES.partDirs[p]}`).join(', ')}`
  return brief ? `${dirs}; the brief at ${brief}.` : `${dirs}. ${NO_BRIEF_SENTENCE}`
}
export const OPENER = dirsLine(['product', 'architecture', 'ux'])
export const OPENER_PRODUCT = dirsLine(['product'])
export const OPENER_NO_BRIEF = dirsLine(['product', 'architecture', 'ux'], '')

// ---------------------------------------------------------------- the shapes

// A finding valid against schemas/finding.schema.json; places under .factory by default.
export const finding = (extra = {}) => ({
  key: 'code:specs:y', title: 'A defect', severity: 'high', category: 'code', scope: 'spec',
  owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md', line_start: 1, line_end: 2 },
  spec_ref: 'BC-1', repro: 'read it', observed: 'wrong', expected: 'right',
  ...extra,
})

// A gate result shaped as vsdd gate spec prints it, every part's items filled.
export const checkResult = (extra = {}) => ({
  ok: true, error: '', gate: 'spec', subject: 'feature', passed: true, sha: 'cs1', evidence: 'ev-cs1',
  failures: [], findings: [],
  metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0, items: {
    product: ['.factory/specs/product/BC-1.md'],
    architecture: ['.factory/specs/architecture/A-1.md'],
    ux: [],
    scenarios: ['.factory/holdout/HS-001.md'],
  } },
  ...extra,
})

export const gateEntry = (extra = {}) => ({
  ok: true, gate: 'spec', subject: 'feature', passed: true, sha: 'h1', evidence: 'e', failures: [],
  ...extra,
})

// The route answer shaped as vsdd feature route prints it (schemas/route-data.schema.json).
export const routeResult = (extra = {}) => ({
  ok: true, error: '', gate: 'route', subject: 'c-1', passed: true, sha: 'dh1', evidence: 'ev-r1',
  failures: [], findings: [], metrics: {},
  route: 'bugfix', amendment: false, stories: [], readiness: [], reasons: [],
  ...extra,
})

// The wall line a walled check prints to a clerk that may not see the findings.
export const WALL_LINE = (n) => `${n} findings are inside the holdout wall; the product-owner runs: vsdd gate spec --only scenarios`

// A story unit every required key of schemas/story-unit.schema.json carries, empty by type.
export const storyUnit = (id, extra = {}) => ({
  id, position: 'ready', worktree: '/p/.wt/' + id, tree: '/p/.wt/' + id, branch: 'feature/' + id,
  base: 'b', head: '', story_path: 'stories/' + id + '.md', bcs: [], bc_paths: [], acs: [],
  conventions: '', demo_dir: '', criticality: 'high',
  kind: 'feature', tests_agent: 'test-writer', tests_method: 'failing-tests', impl_agent: 'implementer',
  impl_method: 'tdd', red_gate: true, repo: '', security: false, ui: false,
  demo_required: false, waived: [], guidance: '', deferred: [], diff_patch: '', test_output: '',
  review_rules: '', dirty: false, open_pr: '', rounds_used: 0, blocked: {}, fixes: [],
  review_items: [], descope_notes: [], ...extra,
})

// The change analysis (schemas/delta-data.schema.json), as the delta step's data: one
// contract changed, so the standard route's evolve steps run unless the scenario idles them.
export const deltaData = (extra = {}) => ({
  intent: 'bug-fix', severity: '', contracts_changed: ['BC-1'], contracts_added: [], modules: ['app'],
  critical_modules: [], cross_repo: [], ui: false, files_estimate: 3, ...extra,
})

// ---------------------------------------------------------------- the step table of plan 3.3

// One row per step the script may dispatch: name pattern, agent, method, the closing gate,
// the subject of the step, and whether it is a loop step. A clerk relay is a row too, with
// the command form its prompt must carry.
const stepRows = (sc) => [
  { re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { re: /^delta(-retry\d+)?$/, agent: 'architect', method: 'delta-analysis', closing: /^feature route --run \S+$/, data: ['intent', 'contracts_changed', 'files_estimate'] },
  { re: /^route$/, agent: 'clerk', relay: true, routeRelay: true },
  // The readiness pass a (need, repo) item at a hub: readiness-<need>-<repo>,
  // readiness-<need> where the item names no member (widen-hub-gates-r2-C1-1).
  { re: /^readiness-([a-z]+)(?:-([a-z0-9][a-z0-9-]*?))?(?:-retry(\d+))?$/, agent: 'story-writer', method: 'story', closing: /^gate plan --story \S+ --run \S+$/, data: ['units'], gate: 'plan' },
  { re: /^story-draft(-retry\d+)?$/, agent: 'story-writer', method: 'story', closing: /^gate plan --story \S+ --run \S+$/, data: ['units'], gate: 'plan', each: true },
  { re: /^evolve$/, agent: 'product-owner', method: 'spec-delta' },
  { re: /^evolve-architecture(-retry\d+)?$/, agent: 'architect', method: 'architecture' },
  { re: /^evolve-properties(-retry\d+)?$/, agent: 'architect', method: 'verification-properties' },
  { re: /^evolve-clones(-retry\d+)?$/, agent: 'architect', method: 'clone-assessment' },
  { re: /^evolve-port(-retry\d+)?$/, agent: 'architect', method: 'port-assessment' },
  { re: /^evolve-scenarios$/, agent: 'product-owner', method: 'holdout-scenarios' },
  { re: /^evolve-ux$/, agent: 'ux-designer', method: 'ux-spec' },
  { re: /^checks(-\d+)?$/, agent: 'clerk', relay: true, gateRelay: true },
  { re: /^checks-fix-([a-z-]+)-r\d+$/, agent: null, fixRow: true, gatePart: true, loopStep: false },
  { re: /^review-ui-l\d+-p\d+$/, agent: 'ui-reviewer', method: 'ui-review', loopStep: true },
  { re: /^review-scenarios-l\d+-p\d+$/, agent: 'scenario-reviewer', method: 'review-scenarios', subject: 'scenarios', loopStep: true, opener: OPENER_PRODUCT },
  { re: /^review-([a-z]+)-l\d+-p\d+$/, agent: 'adversary', method: 'review-specs', loopStep: true },
  { re: /^scenarios-check$/, agent: 'product-owner', method: 'holdout-scenarios', gatePart: 'scenarios', subject: 'scenarios', opener: OPENER_PRODUCT },
  { re: /^fix-scenarios-l\d+-p\d+$/, agent: 'product-owner', method: 'holdout-scenarios', gatePart: 'scenarios', subject: 'scenarios', loopStep: true, opener: OPENER_PRODUCT },
  { re: /^fix-([a-z-]+)-l\d+-p\d+$/, agent: null, fixRow: true, gatePart: true, loopStep: true },
  { re: /^checks-l\d+-p\d+$/, agent: 'clerk', relay: true, gateRelay: true },
  { re: /^close(-2)?$/, agent: 'clerk', relay: true, close: true },
]

const rowFor = (sc, name) => {
  for (const row of stepRows(sc)) {
    const m = row.re.exec(name)
    if (!m) continue
    if (row.fixRow) {
      const method = m[1]
      const fix = FIXES.find(([, meth]) => meth === method)
      const partOwns = fix ? PARTS.find(([p]) => p === TABLES.partOfPrefix(fix[0])) : null
      return {
        ...row, name, method,
        agent: partOwns ? partOwns[2] : '',
        part: fix ? TABLES.partOfPrefix(fix[0]) : '',
        opener: OPENER,
      }
    }
    if (row.re.source.startsWith('^review-([a-z]+)')) return { ...row, name, part: m[1] }
    return { ...row, name }
  }
  return null
}

// The relay's two background sentences, word for word; the clerk file carries them too.
export const BACKGROUND_SENTENCES =
  'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. ' +
  'Otherwise wait for it, as the notice says.'

// The tiers and the agents' roles, read from tests/lint/roster.toml itself — the file the
// lint holds every shipped agent to.
const ROSTER = (() => {
  const text = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
  const tiers = {}, roleOf = {}
  let at = ''
  for (const raw of text.split('\n')) {
    const line = raw.replace(/#.*$/, '').trim()
    if (!line) continue
    const head = /^\[(\w+)\]$/.exec(line)
    if (head) { at = head[1]; continue }
    const row = /^([\w-]+)\s*=\s*(.+)$/.exec(line)
    if (!row || (at !== 'tiers' && at !== 'agents' && at !== 'workflows')) continue
    if (at === 'tiers') {
      const model = /model\s*=\s*"([^"]+)"/.exec(row[2])
      const effort = /effort\s*=\s*"([^"]+)"/.exec(row[2])
      if (!model || !effort) throw new Error(`roster.toml: tier ${row[1]} lacks model or effort`)
      tiers[row[1]] = { model: model[1], effort: effort[1] }
    } else {
      const tier = /^"([\w-]+)"$/.exec(row[2])
      if (!tier) continue
      roleOf[row[1]] = tier[1]
    }
  }
  if (!Object.keys(tiers).length || !Object.keys(roleOf).length) throw new Error('roster.toml lost its tiers or its agents')
  return { tiers, roleOf }
})()
const tierOf = (run, agent, row = null) => {
  const sc = run._scenario || {}
  let ov = null
  if (typeof sc.config === 'function') {
    const cfg = sc.config(surveyConfig({ frame: { request: 'CR-1', amendment: false, baseline: '' } }))
    ov = cfg && typeof cfg === 'object' ? cfg.tier_override : null
  }
  // The survey's relay runs before the run adopts the override, on the clerk's own tier.
  if (ov && typeof ov === 'object' && !(row && row.survey)) return ov
  return ROSTER.tiers[ROSTER.roleOf[agent]] || null
}

// contract(run): every call the run made must match its row of 3.3 - agent type, method,
// files, data keys, gate, identity (subject, loop, pass) and roster tier - and a clerk's
// prompt must carry the relay text and the command form. The opener is per row.
export function contract(run) {
  const problems = []
  const calls = run.calls || []
  for (const call of calls) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const name = /^([^·]*) · ([a-z0-9<]-*[a-z0-9>]*?)(?: #\d+)?(?: \(retry\))?$/.exec(call.label || '')?.[2]
      || /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2]
      || ''
    const sc = run._scenario || {}
    const row = rowFor(sc, name)
    // A child's own calls ride the same shared list: its step carries another workflow's
    // name, its relays another command. They are the child's affair, not the table's.
    const childStep = call.result && call.result.step && call.result.step.workflow && call.result.step.workflow !== 'feature'
    const command = (call.prompt || '').split('\n').pop() || ''
    const parentRelay = /vsdd (survey feature|feature route|gate spec|checkpoint feature)\b/.test(command)
    if (!row) {
      const st = call.result && call.result.step
      if (st && childStep) continue
      if (!st && call.agentType === 'vsdd-factory:clerk' && !parentRelay) continue
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (row.agent && agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    const prompt = call.prompt || ''
    if (row.relay) {
      if (!prompt.includes(BACKGROUND_SENTENCES)) problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
      const line = prompt.split('\n').pop()
      if (row.survey && !/^vsdd (-C \S+ )?survey feature( --request-uri \S+)?( --guidance-uri \S+)?( --amend)?( --intent [^\s]+)?( --severity [^\s]+)?( --cycle [^\s]+)?( --repo [^\s]+)? --wait 540 --json$/.test(line)) {
        problems.push(`${at}: the survey command is not the plan's form: ${line}`)
      }
      if (row.routeRelay && !/^vsdd (-C \S+ )?feature route --run \S+ --wait 540 --json$/.test(line)) {
        problems.push(`${at}: the route command is not the plan's form: ${line}`)
      }
      if (row.gateRelay && !/^vsdd (-C \S+ )?gate spec( --cycle \S+)? --wait 540 --json$/.test(line)) {
        problems.push(`${at}: the check command is not the plan's form: ${line}`)
      }
      if (row.close && !/^vsdd (-C \S+ )?checkpoint feature --run \S+( --outcome failed)? --json$/.test(line)) {
        problems.push(`${at}: the close command is not the plan's form: ${line}`)
      }
    } else {
      const method = /^Method: (\S+)\./m.exec(prompt)?.[1]
      const closing = /Finish by running(, once for each [a-z]+)?: vsdd -C \S+ ([^]*?) --wait 540 --json/.exec(prompt)?.[2] || ''
      if (!method) problems.push(`${at}: the prompt names no method`)
      else if (row.method && method !== row.method) problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
      if (row.closing) {
        if (!row.closing.test(closing.trim())) problems.push(`${at}: step "${name}" closes with ${closing.trim()}, not the row's form`)
      }
      if (row.gatePart) {
        const part = /--only ([a-z]+)/.exec(closing)?.[1]
        const want = row.part || row.gatePart
        if (!part) problems.push(`${at}: step "${name}" closes without --only`)
        else if (part !== want) problems.push(`${at}: step "${name}" closes with --only ${part}, not the row's ${want}`)
      }
      const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
      if (fs.existsSync(agentFile)) {
        const text = fs.readFileSync(agentFile, 'utf8')
        const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
        if (!section.includes(`\`${method}\``)) problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
      }
      if (fs.existsSync(methodFile) && method) {
        const text = fs.readFileSync(methodFile, 'utf8')
        const wanted = (call.schema?.properties?.data?.required) || []
        const resultSection = text.split('## Result', 2)[1] || ''
        for (const field of wanted) {
          if (!resultSection.includes(`\`${field}\``)) {
            problems.push(`${at}: methods/${method}.md does not name \`data.${field}\` in its Result`)
          }
        }
        const gateName = /\bgate ([a-z]+)/.exec(closing)?.[1]
        if (gateName) {
          const finishSection = text.split('## Finish', 2)[1]?.split(/\n## /, 1)[0] || ''
          if (!finishSection.includes(`gate ${gateName}`)) {
            problems.push(`${at}: methods/${method}.md does not name gate ${gateName} in its Finish`)
          }
        }
      }
      // W: the opener is the row's, word for word.
      if (row.opener || OPENER) {
        const want = row.opener || OPENER
        if (!prompt.includes(want)) problems.push(`${at}: the prompt lacks the row's opening (${want.slice(0, 60)}...)`)
      }
      // The identity the result declares: subject, loop and pass against the row.
      const ident = (call.result && call.result.step) || null
      if (!ident && call.result !== null) problems.push(`${at}: the result carries no step identity`)
      else if (ident) {
        const wantSubject = row.subject || ''
        if (ident.subject !== wantSubject) problems.push(`${at}: the step's subject is ${JSON.stringify(ident.subject)}, not the row's ${JSON.stringify(wantSubject)}`)
        if (row.loopStep) {
          if (ident.loop !== 1 || !Number.isInteger(ident.pass)) problems.push(`${at}: the loop step carries loop ${JSON.stringify(ident.loop)}, pass ${JSON.stringify(ident.pass)}`)
          const named = /-p(\d+)$/.exec(name)
          if (named && Number(named[1]) !== ident.pass) problems.push(`${at}: the name's pass ${named[1]} is not the result's pass ${ident.pass}`)
        } else if ('loop' in ident || 'pass' in ident) {
          problems.push(`${at}: a non-loop step carries loop/pass`)
        }
      }
    }
    // The roster tier, or the run's adopted override, on every call.
    const tier = tierOf(run, row.agent || agent, row)
    if (tier && (call.model !== tier.model || call.effort !== tier.effort)) {
      problems.push(`${at}: ${row.agent} ran ${call.model}/${call.effort}, not the tier's ${tier.model}/${tier.effort}`)
    }
  }
  return problems
}

// ---------------------------------------------------------------- the stubs

let counter = 0
const nextHead = () => `h${++counter}`
const nextSha = () => `cs${++counter}`

const surveyResult = ({ sc, config }) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'feature', subject: '', cycle: 'c-1', scope: 'delta',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b000', preconditions: [],
  done: sc.done || [], units: sc.units === undefined ? [storyUnit('S-1.01')] : sc.units,
  elsewhere: sc.elsewhere || [],
  config: config || surveyConfig({ frame: { request: 'CR-1', amendment: false, baseline: 'v1.2.0', brief: BRIEF_PATH } }),
  limits: sc.limits || {}, leftovers: [], spikes_used: 0, rounds_used: sc.rounds_used || 0,
  decisions: [], waived: [], next: { kind: 'workflow', command: 'vsdd-factory:feature', args: {} },
})

// The default step answer: the identity echoed, a head, and a passing entry of the closing
// gate. The delta answers the nine-key analysis; a story-writing step answers the admitted
// units its prompt asked for; a review-shaped step answers review-shaped data.
const defaultStep = (sc) => {
  return (prompt, opts = {}) => {
    const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    const method = /^Method: (\S+)\./m.exec(prompt)?.[1] || ''
    const closing = /Finish by running(, once for each [a-z]+)?: vsdd -C \S+ ([^]*?) --wait 540 --json/.exec(prompt)?.[2] || ''
    const underReview = /The commit under review: (\S+)\./.exec(prompt)?.[1] || ''
    const head = nextHead()
    const need = { data: ((((opts || {}).schema || {}).properties || {}).data || {}).required?.[0] }

    const out = {
      step: { ...identity, attempt: Number(identity.attempt) || 1 }, status: 'done', summary: '',
      head, gates: [], data: {},
    }
    // The architecture step's data schema requires the two lists, always
    // (ORCH-204); the canned profile's change brings none.
    if (((((opts || {}).schema || {}).properties || {}).data || {}).required?.includes('clones_required')) {
      out.data = { clones_required: [], port_candidates: [] }
    }
    if (identity.name === 'delta') out.data = deltaData(sc.deltaExtra || {})
    const readiness = /Write the one readiness chore story for ([a-z]+): kind chore, impl_method ([a-z-]+)(?:, repo: ([a-z0-9-]+))?/.exec(prompt)
    if (readiness) {
      const id = `S-8.${1 + (sc._chore = (sc._chore || 0) + 1)}`
      // The third group is the member the task names (the widening's
      // widen-hub-gates-r2-C1-1): the chore carries it in repo:, as the
      // story-writer writes it, so the plan gate's repo: rule is met.
      const extra = readiness[3] ? { repo: readiness[3] } : {}
      out.data = { units: sc.readinessUnits ? sc.readinessUnits(readiness, id) : [storyUnit(id, { kind: 'chore', impl_method: readiness[2], ...extra })] }
    }
    if (need.data === 'units' && !out.data.units) {
      const kind = /Write the change's own stories, kind ([a-z]+)/.exec(prompt)?.[1] || 'feature'
      out.data = { units: [(sc.unitsForKind ? storyUnit(sc.unitsForKind, { kind }) : storyUnit('S-1.01', { kind }))] }
    }
    if (need.data === 'resolutions') out.data = { resolutions: (sc.resolutions && sc.resolutions[identity.name]) || [] }
    if (method === 'review-specs' || method === 'ui-review' || method === 'review-scenarios') {
      // Every item the prompt names is answered checked, unless the scenario names the rows.
      const itemsLine = /Review items: (.*?)\. The commit under review/.exec(prompt)?.[1] || ''
      const items = itemsLine === 'nothing' ? [] : itemsLine.split(', ')
      out.data = {
        reviewed_sha: underReview || head,
        findings: (sc.findings && sc.findings[identity.name]) || [],
        claim_checks: (sc.claims && sc.claims[identity.name]) || [],
        coverage: (sc.coverage && sc.coverage[identity.name]) ||
          items.map((item) => ({ item, state: 'checked', note: 'shown' })),
      }
    }
    if (closing) {
      const entry = gateEntry({ sha: identity.name === 'delta' ? `dh-${head}` : (underReview || head) })
      entry.gate = identity.name === 'delta' ? 'route' : /\bgate ([a-z]+)/.exec(closing)?.[1] || entry.gate
      if (identity.name === 'delta') {
        entry.subject = 'c-1'
        // The method's rule: the result's head is the closing command's sha.
        out.head = entry.sha
        entry.route = sc.routeAnswer || 'bugfix'
        entry.readiness = sc.readinessAnswer === undefined ? [] : sc.readinessAnswer
        entry.amendment = false
        entry.reasons = []
        entry.stories = []
      }
      if (Array.isArray(out.data.units) && out.data.units.length && entry.gate === 'plan') {
        entry.subject = out.data.units[0].id // E2: the plan entry's subject is the story
      }
      if (entry.gate === 'plan') entry.metrics = { missing: [], ...(sc.planMetrics || {}) } // E4: the route's needs, none left; sc.planMetrics: what else the gate said (ORCH-763)
      if (identity.name === 'scenarios-check') {
        // D6's first reading: a passing spec entry at the step's head, its items printed.
        entry.metrics = sc.scenariosCheckMetrics
          ? sc.scenariosCheckMetrics
          : { files: 1, items: { scenarios: ['.factory/holdout/HS-001.md'] } }
        entry.sha = head
        entry.passed = entry.metrics.files !== 0 && !(sc.scenariosCheckFails)
      }
      if (sc.gateEntries && sc.gateEntries[identity.name]) Object.assign(entry, sc.gateEntries[identity.name])
      out.gates.push(entry)
    }
    return out
  }
}

// The relays' answers, one queue per command; sc.byCommand ([regex, answer] pairs) comes first.
const clerkAnswer = (sc) => (prompt) => {
  const line = prompt.split('\n').pop()
  if (sc.byCommand) {
    for (const [pattern, answer] of sc.byCommand) {
      if (new RegExp(pattern).test(line)) return answer
    }
  }
  if (/vsdd survey feature/.test(line)) {
    if (sc.surveySilent) return null // the clerk invents nothing: relay's fallback answers
    if (sc.surveyAnswers && sc.surveyAnswers.length) return sc.surveyAnswers.length > 1 ? sc.surveyAnswers.shift() : sc.surveyAnswers[0]
    const config = sc.config ? sc.config(surveyConfig({ frame: { request: 'CR-1', amendment: false, baseline: 'v1.2.0', brief: BRIEF_PATH } })) : undefined
    const base = surveyResult({ sc, config })
    return sc.surveyShape ? sc.surveyShape(base) : base
  }
  if (/feature route/.test(line)) {
    if (!sc._routes) {
      const list = sc.routes && sc.routes.length ? sc.routes : [routeResult()]
      sc._routes = list.map((one) => routeResult(one))
    }
    return sc._routes.length > 1 ? sc._routes.shift() : sc._routes[0]
  }
  if (/\bgate spec\b/.test(line)) {
    if (!sc._queue) {
      const list = sc.checks && sc.checks.length ? sc.checks : [checkResult()]
      sc._queue = list.map((one) => checkResult(one))
    }
    const one = sc._queue.length > 1 ? sc._queue.shift() : sc._queue[0]
    const only = /--only ([a-z]+)/.exec(line)?.[1] || ''
    const answer = checkResult({ ...one })
    if (only) {
      answer.metrics = { ...answer.metrics, part: only, items: only === 'scenarios'
        ? { scenarios: ['.factory/holdout/HS-001.md'] }
        : { [only]: (answer.metrics.items || {})[only] || [] } }
    }
    answer.subject = 'feature'
    return answer
  }
  // The checkpoint feature.
  const list = sc.close && sc.close.length ? sc.close : [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'workflow', command: 'vsdd-factory:verify', args: {} } }]
  const answer = list.length > 1 ? list.shift() : list[0]
  return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, ...answer }
}

// ---------------------------------------------------------------- the run

// Run the shipped feature.js once. The defaults give a fast bug-fix run: the survey lists
// one live story, the route answers bugfix, the chore and the story are written and
// delivered, and the checkpoint closes. A scenario is copied before the run.
export async function runFeature(scenario = {}) {
  const sc = {
    ...scenario,
    checks: [...(scenario.checks || [])],
    routes: [...(scenario.routes || [])],
    close: [...(scenario.close || [])],
  }
  counter = 0
  const stepStub = defaultStep(sc)
  const clerk = clerkAnswer(sc)
  const agents = {
    '*': (prompt, opts) => {
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (identity) {
        const name = JSON.parse(identity[1]).name
        const over = (sc.steps || {})[name]
        const base = stepStub(prompt, opts)
        if (over === undefined) return base
        return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
      }
      return clerk(prompt)
    },
  }
  // The child a scenario runs unless it names one: a delivered result per story, logged.
  const children = { 'vsdd-factory:story': CHILD_STUB_FILE, ...(scenario.children || {}) }
  const run = await runWorkflowFile(FEATURE_FILE, {
    args: sc.args || { request: sc.requestText || 'CSV export drops the last row', intent: 'bug-fix' },
    agents,
    maxAgents: sc.maxAgents || 300,
    workflows: children,
  })
  run._scenario = sc
  run.problems = contract(run)
  return run
}

// The child a scenario runs unless it names one: a delivered result per story, recorded.
const CHILD_BODY =
  "RUN.wf = 'feature-child'\n" +
  'const a = parseArgs(args, \'story\', [])\n' +
  'const sid = safe(a.story)\n' +
  'if (a.run_id) RUN.id = a.run_id\n' +
  'if (a.project_dir) RUN.dir = a.project_dir\n' +
  'if (a.plugin_root) RUN.root = a.plugin_root\n' +
  'RUN.tier = a.tier || null\n' +
  'if (a.limits) applyLimits(a.limits)\n' +
  "log('child-started ' + sid)\n" +
  'try {\n' +
  "  await gated('implementer', 'work', sid, `Story ${sid}: do the work.`, 'green', { method: 'tdd', closing: `gate green --story ${sid}` })\n" +
  '} catch (e) {\n' +
  '  // a step of the child ends the child, never the parent\n' +
  '}\n' +
  'return { workflow: \'story\', subject: sid, status: a.boom ? \'failed\' : \'done\', summary: a.boom ? \'the story failed\' : \'\', pr: \'\', merged_sha: a.boom ? \'\' : \'m1\', deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes } }\n'
const CHILD_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-feature-stub-'))
const CHILD_STUB_FILE = (() => {
  const file = stampedTempWorkflow(CHILD_DIR, 'feature-stub-story', CHILD_BODY)
  process.on('exit', () => {
    try { fs.rmSync(CHILD_DIR, { recursive: true, force: true }) } catch { /* a scratch of our own making */ }
  })
  return file
})()

// The ids the run's children started, in order, read from the harness log — the default
// child stub logs one line per start; a scenario's own child file is its own affair.
export function startedIds(run) {
  return (run.logs || []).filter((one) => /^child-started /.test(one)).map((one) => one.slice('child-started '.length))
}

// ---------------------------------------------------------------- the scenarios

// A child stub that answers one status for every story it is started with.
const childOfStatus = (status, summary = '') => {
  const body =
    "RUN.wf = 'feature-child-status'\n" +
    'const a = parseArgs(args, \'story\', [])\n' +
    'const sid = safe(a.story)\n' +
    "log('child-started ' + sid)\n" +
    `return { workflow: 'story', subject: sid, status: '${status}', summary: '${summary}', pr: '', merged_sha: '', deferred: [], agents: 1, spikes: 0, counts: { agents: 1, spikes: 0 } }\n`
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-feature-child-'))
  const file = stampedTempWorkflow(dir, 'feature-child-status', body)
  process.on('exit', () => {
    try { fs.rmSync(dir, { recursive: true, force: true }) } catch { /* a scratch of our own making */ }
  })
  return file
}

const BLOCK_STOP = [{ ok: false, error: 'the scenario stops the run here', passed: false, readiness: [] }]
const manyUnits = (n) => Array.from({ length: n }, (_, i) => storyUnit(`S-1.${i + 1}`))

// Close answers by their class (ORCH-119): a refusal is ok false with no status and a
// real error; a held close is an answer with a status that carries ok false and an
// error; true silence is ok false with no status and an empty error.
export const refusalClose = (message) => ({ ok: false, error: message, status: '', progress: false, decisions: [], next: { kind: '' } })
export const heldClose = (status, message) => ({ ok: false, error: message, status, progress: true, decisions: [], next: { kind: '' } })
export const silentClose = () => ({ ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } })
export const RELAY_LOST_SENTENCE = 'The clerk step returned nothing, twice.'
export const ERR_20 = 'spec.json is 8088 bytes'
export const ERR_200 = 'the feature checkpoint could not finish: spec.json is 8088 bytes; the cap is 4000, and the run holds one story unmerged, so the cycle stays open until the cap is raised or the specification loses weight'
export const ERR_700 = 'the feature checkpoint could not finish: the specification store refused the close because the cycle record names a wave whose plan entry carries a sha the run never measured, and the walker that would reconcile the two heads is the one step the checkpoint may not take on its own, so the close asks for a person to run vsdd flush, then the checkpoint again, and to settle the wave decision the packet at cycles/c-1/decisions/wave.c-1.md names before the run can be closed as done or as partial'
export const DONE_REFUSED_PREFIX = 'The run finished, but the checkpoint refused the close'

// The met-request stop of the delta step (ORCH-678): the method's ruled
// sentence, the stop's reason and the summary's first line alike, and the
// labelled way-out line it writes after it, word for word as the method
// names them.
export const MET_REQUEST_SENTENCE = 'nothing to change: the request is met at 3b49a2c: pyproject.toml, line 12'
export const MET_REQUEST_WAY_OUT = 'the way out: vsdd decide blocked.feature descope, then vsdd cycle close'

export const SCENARIOS = {
  // The fast routes (row 1). One live story, the route's own need, no readiness lacks.
  fastBugfix: {},
  fastTrivial: { routes: [routeResult({ route: 'trivial', readiness: [need('story', 'feature')] })] },
  fastHotfix: { routes: [routeResult({ route: 'hotfix' })] },
  // Row 2: the readiness passes, by hand.
  passesNone: { routes: [routeResult({ readiness: [need('story', 'fix')] })] },
  passesScaffold: { routes: [routeResult({ readiness: [need('scaffold'), need('story', 'fix')] })] },
  passesCi: { routes: [routeResult({ readiness: [need('ci'), need('story', 'fix')] })] },
  passesHarnessCi: { routes: [routeResult({ readiness: [need('harness'), need('ci'), need('story', 'fix')] })] },
  passesAll: { routes: [routeResult({ readiness: [need('scaffold'), need('harness'), need('ci'), need('story', 'fix')] })] },
  // A hub: two members lack the same need (widen-hub-gates-r2-C1-1). Each member's
  // item is its own pass, keyed readiness-<need>-<repo>, the member named to the
  // story-writer; the change's own story follows.
  passesHubTwins: {
    routes: [routeResult({
      route: 'trivial',
      readiness: [
        { need: 'scaffold', kind: 'chore', method: 'repo-setup', repo: 'twin', depends_on: [] },
        { need: 'scaffold', kind: 'chore', method: 'repo-setup', repo: 'api', depends_on: [] },
        need('story', 'feature'),
      ],
    })],
  },
  // Row 8: a child not done; a batch over the budget; a story held; R7's units.
  childFails: { children: { 'vsdd-factory:story': childOfStatus('failed', 'the story failed') }, close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] },
  childNeedsHuman: { children: { 'vsdd-factory:story': childOfStatus('needs_human', 'a decision opens') } },
  batchSkipped: { units: manyUnits(3), limits: { agents: 45, story_agents: 40, stories_per_run: 24 }, close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], next: { kind: '' } }] },
  held: { elsewhere: [{ story: 'S-2.01', holder: 'elsewhere-host', at: '2026-12-01T10:00:00Z' }], close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], next: { kind: '' } }] },
  blockedUnit: { units: [storyUnit('S-1.02', { position: 'ready', blocked: { open: true, kind: 'decision', reason: 'a merge holds it' } }), storyUnit('S-1.01')], close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], next: { kind: '' } }] },
  noAdmittedChore: { routes: [routeResult({ readiness: [need('scaffold'), need('story', 'fix')] })], readinessUnits: () => [], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }] },
  // Row 3: resume after a kill.
  resumeUnits: { units: [storyUnit('S-1.01', { position: 'evidenced' }), storyUnit('S-1.02', { kind: 'chore', impl_method: 'toolchain' })], routes: BLOCK_STOP },
  resumeDelivered: { units: [storyUnit('S-1.01', { position: 'delivered' })], routes: BLOCK_STOP },
  resumeNoneLive: { units: [], done: ['delta', 'readiness-scaffold', 'readiness-harness', 'readiness-ci', 'story-draft'] },
  resumeDraftLive: { units: [storyUnit('S-1.01', { position: 'evidenced' })], done: ['readiness-scaffold', 'readiness-harness', 'readiness-ci'], unitsForKind: 'S-1.01' },
  // Row 4: the standard route.
  stdFresh: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    // The change brings one service to clone and one reference to port from,
    // so all four of the architect's steps run (ORCH-204).
    steps: { 'evolve-architecture': (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'] } }) },
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the delta packet' }], next: { kind: 'human' } }],
  },
  stdEvolveIdle: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    deltaExtra: { contracts_changed: [], contracts_added: [], ui: false },
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  stdUxTrue: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    deltaExtra: { ui: true },
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  stdDataAbsent: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    done: ['delta'],
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  // The architect's own assessment steps hang on the architect's thunk alone: the
  // change analysis idles the other thunks, and the assessments are still todo
  // (WR-wf-feature-13).
  archAssessTodo: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    done: ['evolve', 'evolve-architecture', 'evolve-properties', 'evolve-scenarios', 'evolve-ux'],
    deltaExtra: { contracts_changed: [], contracts_added: [], ui: false },
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  // Row 5: the amendment.
  amendRun: {
    config: (c) => ({ ...c, frame: { amendment: true, baseline: 'v1.2.0', brief: BRIEF_PATH } }),
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the amended set' }], next: { kind: 'human' } }],
  },
  amendArg: {
    args: { request: 'r', amend: true },
    config: (c) => ({ ...c, frame: { request: 'CR-1', amendment: true, baseline: 'v1.2.0', brief: BRIEF_PATH } }),
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  // Row 6: resume on the standard route; a person's revise.
  resumeStd: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    done: ['delta', 'evolve', 'evolve-architecture', 'evolve-properties', 'evolve-clones', 'evolve-port', 'evolve-scenarios', 'evolve-ux'],
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  reviseEvolve: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    config: (c) => ({ ...c, revise: { stage: 'evolve', note: 'tighten the latency contracts' } }),
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  // Row 7: the check and the loops.
  checksFixOnce: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding({ key: 'code:specs:p1', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['BC-1 names no invariant'] }),
      checkResult(),
    ],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: 'human' } }],
  },
  loopAtCap: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    limits: { passes: 2 },
    findings: {
      'review-product-l1-p1': [finding()],
      'review-product-l1-p2': [finding()],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:y', outcome: 'not_resolved' }] },
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'open issues' }], next: { kind: 'done' } }],
  },
  loopUsed2: { routes: [routeResult({ route: 'standard', readiness: [] })], rounds_used: 2, limits: { passes: 3 } },
  loopRegate: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding({ key: 'code:specs:r1', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['f1'] }),
      checkResult({ sha: 'cs2' }),
      checkResult({ sha: 'cs3' }),
    ],
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:r2', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:adv', severity: 'medium', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } }),
      ],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:r2', outcome: 'resolved' }] },
  },
  loopCheckFails: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f1'] }),
      checkResult({ sha: 'cs2' }),
      checkResult({ passed: false, sha: 'cs-late', findings: [finding({ key: 'code:specs:later', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['loop-f1'] }),
    ],
    findings: { 'review-product-l1-p1': [finding({ key: 'code:specs:r9', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })] },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  blockedReviewer: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    findings: { 'review-product-l1-p1': [finding()] },
    steps: { 'review-product-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot read the tree', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  failedFixer: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    findings: { 'review-product-l1-p1': [finding()] },
    steps: { 'fix-requirements-l1-p1': (r) => ({ ...r, status: 'failed', summary: 'the step exploded', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }],
  },
  // The walled marker, held findings and the prompts they reach (walls::prompts).
  walled: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [
      checkResult({
        passed: false, sha: '', findings: [], failures: [WALL_LINE(1)],
        metrics: { scope: 'full', part: '', files: 5, warnings: 0, walled: 1, items: {
          product: ['.factory/specs/product/BC-1.md'],
          architecture: ['.factory/specs/architecture/A-1.md'],
          ux: [], scenarios: ['.factory/holdout/HS-001.md'],
        } },
      }),
      checkResult(),
    ],
    findings: { 'review-product-l1-p1': [finding({ key: 'code:specs:m1', title: 'HS-007-marker', observed: 'HS-007-marker', location: { path: '.factory/specs/../holdout/HS-007.md' }, owner: 'architect' })] },
    coverage: { 'review-product-l1-p1': [{ item: '.factory/specs/product/BC-1.md', state: 'checked', note: 'ok' }] },
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], next: { kind: '' } }],
  },
  // D6's readings of the scenarios-check entry, by hand.
  scenPassed: { routes: [routeResult({ route: 'standard', readiness: [] })], checks: [checkResult()] },
  scenNoFiles: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    scenariosCheckMetrics: { files: 0, items: { scenarios: [] } },
  },
  scenFailing: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    scenariosCheckMetrics: { files: 2, items: { scenarios: ['.factory/holdout/HS-001.md'] } },
    scenariosCheckFails: true,
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  scenNoEntry: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    steps: { 'scenarios-check': (r) => ({ ...r, gates: [] }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  scenForeignHead: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    scenariosCheckMetrics: { files: 2, items: { scenarios: [] } },
    gateEntries: { 'scenarios-check': { sha: 'elsewhere' } },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  scenItemsNotArray: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    scenariosCheckMetrics: { files: 2, items: { scenarios: 'not an array' } },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  // The argument forms (3.1).
  typedForms: { args: 'CSV export drops the last row intent=bug-fix severity=critical' },
  objectForms: { args: { request: 'CSV export drops the last row', intent: 'bug-fix', severity: 'critical' } },
  exoticRequest: { args: { request: 'fix (the) parser\'s *bug*; drop "last" row\né timeout=30' } },
  withRepo: { args: { request: 'r', repo: 'api' } },
  badAmend: { args: { request: 'r', amend: 'sometimes' } },
  amendWord: { args: { request: 'r', amend: 'true' } },
  amendFalse: { args: { request: 'r', amend: 'false' } },
  // Ends (R2 to R5, R11).
  unmetPrecondition: {
    surveyShape: (s) => ({ ...s, run_id: '', preconditions: [{ name: 'baseline_exists', met: false, detail: 'no baseline' }] }),
  },
  surveyQueued: {
    surveyShape: (s) => ({ ...s, ok: false, workflow: '', error: 'queued: CR-3 starts when cycle c-1 closes: /vsdd-factory:feature CR-3', run_id: '', preconditions: [], done: [], units: [] }),
  },
  crossRepoRefused: {
    surveyShape: (s) => ({ ...s, ok: false, workflow: '', error: 'hub layout is not built yet', run_id: '', preconditions: [], done: [], units: [] }),
  },
  surveySilent: { surveySilent: true },
  surveyNotOnPath: {
    surveyShape: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '', preconditions: [], done: [], units: [] }),
  },
  noFrameRequest: {
    config: (c) => ({ ...c, frame: { amendment: false, baseline: 'v1.2.0' } }),
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  frameAbsent: {
    config: (c) => ({ ...c, frame: {} }),
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  unknownLimit: { limits: { bogus_limit: 7 }, close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }] },
  // True silence, re-spelled (ORCH-119): an empty error on the first ask, and the stamped
  // relay's own lost-answer sentence on the second — refusals by shape no longer.
  closeSilent: {
    close: [
      silentClose(),
      { ...silentClose(), error: RELAY_LOST_SENTENCE },
    ],
  },
  // The overlays of ORCH-119, measured at the report (WR-wf-feature-C1-2's proofs):
  // a refusing close and a held close, on the fast route's done path.
  closeRefused: {
    close: [refusalClose(ERR_200)],
  },
  closeHeld: {
    close: [heldClose('partial', 'the review verdict is failed (no_result)')],
  },
  // A path whose end() summary is long: a step throws with a long message and the run
  // closes failed — the composer's discriminating base.
  throwLong: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    steps: {
      evolve: () => { throw new Error('the step exploded while reconciling the assessment data the architect wrote in the pass before the check that failed the loop, which left the clone record pointing at a head the tree no longer holds, so the run cannot name the stage that stands (somewhere near the ninth fold of the message, say)') },
    },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }],
  },
  throwingStep: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    steps: { evolve: () => { throw new Error('the step exploded') } },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }],
  },
  deltaNotDone: {
    steps: { delta: (r) => ({ ...r, status: 'blocked', summary: 'the analysis cannot be written', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  // The delta step read the base and found the request met (ORCH-678): it
  // writes no delta and ends blocked with the ruled sentence, the way out
  // named after it. The step's record models the method's stop as the Result
  // section names it: kind `environment`, the ruled sentence its reason,
  // beside the summary that carries the sentence to the run's answer. No
  // live story rides the survey: nothing is delivered while the frame
  // answers the sentence.
  deltaMetRequest: {
    units: [],
    steps: { delta: (r) => ({ ...r, status: 'blocked', blocked: { kind: 'environment', reason: MET_REQUEST_SENTENCE }, summary: `${MET_REQUEST_SENTENCE}\n${MET_REQUEST_WAY_OUT}`, gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  partialNoDecision: {
    close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], next: { kind: '' } }],
  },
  // M4 on the route it belongs to: a standard run's loops spoke, so the checkpoint's
  // partial is read against their verdict (WR-wf-feature-12).
  stdPartialNoDecision: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult()],
    close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], next: { kind: '' } }],
  },
  // R3: a refusal that still holds a run id closes the run failed (end::r3).
  refusedWithRun: {
    surveyShape: (s) => ({ ...s, ok: false, workflow: 'feature', error: 'the survey refused the request', run_id: 'r1', preconditions: [], done: [], units: [] }),
    close: [{ ok: true, error: '', status: 'failed', progress: false, decisions: [], next: { kind: '' } }],
  },
  // R5: of two stopped thunks the run reports the first in the table's order (WR-wf-feature-5).
  parallelOrder: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    steps: {
      'evolve-architecture': (r) => ({ ...r, status: 'blocked', summary: 'architecture needs a decision', gates: [], head: '' }),
      'evolve-scenarios': (r) => ({ ...r, status: 'blocked', summary: 'scenarios blocked', gates: [], head: '' }),
    },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  // The check fails and routes nothing: no fix round, the run ends with its failures.
  checksNoRoute: {
    routes: [routeResult({ route: 'standard', readiness: [] })],
    checks: [checkResult({ passed: false, sha: '', findings: [], failures: ['the delta names no file'] })],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }],
  },
  // The dump form's refusal case (9.7): the survey answer comes from the file alone.
  refused: {},
  // R1 for the four word arguments (WR-wf-feature-3), one case per key.
  badIntent: { args: { request: 'r', intent: 'bug fix' } },
  badSeverity: { args: { request: 'r', severity: 'crit;ical' } },
  badCycle: { args: { request: 'r', cycle: '../x' } },
  badRepo: { args: { request: 'r', repo: '-C/etc' } },
}

function need(name, kind = 'chore', method = 'repo-setup') {
  return { need: name, kind, method, repo: '', depends_on: [] }
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the dump form

// dump <name> [<answers.json>]: one run; the file's answers (survey, routes, checks, close,
// units, elsewhere) laid over the scenario. Prints every call's agent_type, prompt and
// result, the run's result, and the loops with the items each worked from — what the lint's
// seam::rebuild feeds to vsdd.state.verdicts.rebuild, and what the fixture's test reads the
// prompted commands from.
const dump = async (name, answersFile) => {
  const sc = { ...(SCENARIOS[name] || {}) }
  if (answersFile) {
    const given = JSON.parse(fs.readFileSync(answersFile, 'utf8'))
    // The file's survey answer is laid whole (WR-wf-feature-1): the clerk returns
    // exactly it, and the unit and held lists ride on it; only routes, checks and
    // close are sequences answered in order.
    if (given.survey !== undefined) sc.surveyAnswers = [given.survey]
    if (given.units !== undefined) sc.units = given.units
    if (given.elsewhere !== undefined) sc.elsewhere = given.elsewhere
    for (const key of ['routes', 'checks', 'close']) {
      if (given[key] !== undefined) sc[key] = given[key]
    }
    if (given.config !== undefined) {
      const base = sc.config ? sc.config(surveyConfig({})) : undefined
      sc.config = () => surveyConfig({ ...(base || {}), frame: given.config })
    }
  }
  const run = await runFeature(sc)
  const shape = (call) => ({ agent_type: call.agentType, prompt: call.prompt, result: call.result })
  const calls = (run.calls || []).map(shape)
  const stepCalls = (run.calls || []).filter((c) => c.result && c.result.step).map(shape)
  const specItems = lastItems(run, 'full')
  const scenItems = lastItems(run, 'scenarios')
  const loops = (run.result ? run.result.verdicts : []).map((v) => {
    const subject = v.loop === 'scenarios' ? 'scenarios' : ''
    return {
      subject,
      cap: (sc.limits || {}).passes || 3,
      items: v.loop === 'scenarios' ? [...scenItems] : [...specItems],
      calls: stepCalls.filter((c) => (c.result.step ? c.result.step.subject : '') === subject),
      verdict: v,
    }
  })
  process.stdout.write(`${JSON.stringify({
    workflow: 'feature',
    waived: [],
    loops,
    calls,
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

const lastItems = (run, which) => {
  let items = []
  for (const c of run.calls || []) {
    const res = c.result
    if (!res || typeof res !== 'object' || Array.isArray(res)) continue
    if (res.step) {
      for (const g of res.gates || []) {
        const xs = ((g.metrics || {}).items || {}).scenarios
        if (g.gate === 'spec' && g.passed && which === 'scenarios' && Array.isArray(xs)) items = xs
      }
      continue
    }
    if (g_gates_of_clerk(c) && which === 'full') {
      const its = res.metrics && res.metrics.items
      if (its && typeof its === 'object' && !Array.isArray(its)) {
        items = ['product', 'architecture', 'ux'].flatMap((p) => (Array.isArray(its[p]) ? its[p] : []))
      }
    }
  }
  return items
}
const g_gates_of_clerk = (c) => c.result && c.result.gate === 'spec' && c.result.passed

// ---------------------------------------------------------------- the batch form (RX P7)

// batch <fixture.json>: one entry a case of the fixture, {started: [<ids>]} — the ids the
// run's FIRST runStories() call started, in the survey's order. The fixture names the case's
// units and limits; the child answers a delivered result for each. The route relay answers
// nothing usable, so the run stops at R6 right after that first call: every child the log
// holds is a child of the first call, and no later pass could add one.
const BATCH_CHILD = (() => {
  const body =
    "RUN.wf = 'feature-batch-story'\n" +
    'const a = parseArgs(args, \'story\', [])\n' +
    'const sid = safe(a.story)\n' +
    "log('child-started ' + sid)\n" +
    "return { workflow: 'story', subject: sid, status: 'done', summary: '', pr: '', merged_sha: 'm1', deferred: [], agents: 1, spikes: 0, counts: { agents: 1, spikes: 0 } }\n"
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-feature-batch-'))
  const file = stampedTempWorkflow(dir, 'feature-batch-story', body)
  process.on('exit', () => {
    try { fs.rmSync(dir, { recursive: true, force: true }) } catch { /* a scratch of our own making */ }
  })
  return file
})()

const batch = async (file) => {
  const cases = JSON.parse(fs.readFileSync(file, 'utf8')).unit_cases || []
  const out = []
  for (const one of cases) {
    const run = await runFeature({
      units: (one.units || []).map((u) => storyUnit(u.id, u)),
      elsewhere: one.elsewhere,
      limits: one.limits || {},
      done: one.done || [],
      routes: [{ ok: false, error: 'the batch form stops the run after the first call', passed: false, readiness: [] }],
      children: { 'vsdd-factory:story': BATCH_CHILD },
    })
    out.push({ started: startedIds(run) })
  }
  process.stdout.write(`${JSON.stringify(out)}\n`)
}

// wall <path>...: the script's own shown() over each path — the lint's wall::differential
// runs the grammar itself, not a transcription of it (WF wf-spec-8).
const wall = (paths) => {
  const rows = paths.map((one) => ({ path: one, shown: TABLES.shown({ location: { path: one } }) }))
  process.stdout.write(`${JSON.stringify(rows)}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const mode = process.argv[2]
  if (mode === 'dump' && (SCENARIOS[process.argv[3]] || process.argv[3] === 'imported' || process.argv[3] === 'refused')) await dump(process.argv[3], process.argv[4])
  else if (mode === 'batch' && process.argv[3]) await batch(process.argv[3])
  else if (mode === 'tables') process.stdout.write(`${JSON.stringify(tables())}\n`)
  else if (mode === 'wall' && process.argv.length > 3) wall(process.argv.slice(3))
  else {
    process.stderr.write('usage: node feature_scenario.mjs dump <scenario name> [<answers.json>] | batch <fixture.json> | tables | wall <path>...\n')
    process.exit(2)
  }
}
