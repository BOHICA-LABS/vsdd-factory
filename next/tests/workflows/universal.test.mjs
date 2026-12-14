// Universal tests: every workflow file must pass them, with no per-workflow authoring
// (packaging.md 2.6, layer 2). Run: node --test tests/workflows/universal.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  runWorkflow, runWorkflowFile, readMeta, stripStamped, minimal, alternate,
  PLATFORM_AGENT_CAP, DeadAgentError, universalProfile, surveyConfig, shippedWorkflows,
  stampedTempWorkflow, HOLDERS, validateValue,
} from './harness.mjs'
import { designPath } from '../design/design_path.mjs'
import { runIngest } from './ingest_scenario.mjs'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
const TOYS = path.join(ROOT, 'tests', 'workflows', 'toys')

const workflowFiles = () => {
  const files = fs.readdirSync(TOYS).filter((f) => f.endsWith('.js')).map((f) => path.join(TOYS, f))
  const pluginDir = path.join(PLUGIN, 'workflows')
  if (fs.existsSync(pluginDir)) {
    files.push(...fs.readdirSync(pluginDir).filter((f) => f.endsWith('.js')).map((f) => path.join(pluginDir, f)))
  }
  return files.sort()
}

// Any agent, answered by the smallest object its schema allows.
const smallest = (prompt, opts) => (opts.schema ? minimal(opts.schema) : '')

// How the universal tests steer a file: the UNIVERSAL export of its scenario module for a shipped
// script (RW P1), the toys' story steering for everything else. u12 reads `text` and `args`:
// the documented argument text and the documented argument object.
const isShipped = (file) => file.startsWith(path.join(PLUGIN, 'workflows') + path.sep)
const profileOf = async (file) =>
  isShipped(file)
    ? await universalProfile(file)
    : { args: { story: 'S-1.01', request: 'r' }, text: 'S-1.01', survey: (s) => s, children: {} }

// A shipped workflow's survey stub: the common answer (u1 to u13 by profile), passed through the
// profile's survey so its additions reach the run (RW P1). Toys answer through identityStub alone.
const commonAnswer = () => ({
  ok: true, run_id: 'r1', project_dir: '/proj', plugin_root: '/plugin', preconditions: [], done: [],
  units: [storyUnit('S-1.01')], config: surveyConfig(), limits: {},
})
// The two ways a profile reaches a run, as functions of the profile and its file, so a test can
// exercise them on a temporary profile: seedFor lets the profile's survey add to the common
// answer, argsFor rides the run's free text on the profile's `free` argument. u0 breaks each
// (ignore the survey, ignore the free argument) and must fail then (WR-prelude-1).
const seedFor = (file, profile = {}) => (profile.survey || ((s) => s))(commonAnswer())
const argsFor = (file, profile = {}, text) =>
  profile.free ? { ...(profile.args || {}), [profile.free]: text } : profile.args

// The loud path of 3.2: a shipped run that stops at its survey fails test 6 naming the export it
// lacks. u0 calls and asserts on the same message.
const noExportMessage = (file) =>
  `${file}: export UNIVERSAL from tests/workflows/${path.basename(file, '.js')}_scenario.mjs`

// The restoration condition of plan 7.4 and PL5-18: once agents/ holds a file for
// every name the generated ROLE table lists, the checks test 3 and test 6 narrow
// while the roster is partly filled widen to every workflow file again.
const fullRoster = (() => {
  const prelude = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  const match = /const ROLE = (\{[\s\S]*?\n\});/.exec(prelude)
  assert.ok(match, 'the generated ROLE table was not found in the prelude')
  const names = Object.keys(JSON.parse(match[1]))
  const agentsDir = path.join(PLUGIN, 'agents')
  const files = fs.existsSync(agentsDir) ? fs.readdirSync(agentsDir).filter((f) => f.endsWith('.md')) : []
  return names.every((n) => files.includes(`${n}.md`))
})()

const DONE_GATE = (subject) => ({ ok: true, gate: 'green', subject, passed: true, sha: 'h1', evidence: 'e', failures: [] })

// The method the prompt's first line carries; the step identity repeats it.
const promptMethod = (prompt) => /^Method: (\S+)\./m.exec(prompt)?.[1] ?? 'm'

// A step stub: a done step result whose step echoes the identity its prompt gave it
// (the 'Return step = {...} unchanged.' line, CATCHUP-R21), falling back to the label
// "subject · name #n" when the prompt carries none.
const doneResult = (prompt, opts) => {
  const base = typeof smallest(prompt, opts) === 'object' && smallest(prompt, opts) ? smallest(prompt, opts) : {}
  if (base.step) {
    const echoed = /Return step = ({.*?}) unchanged\./.exec(prompt)
    if (echoed) {
      base.step = JSON.parse(echoed[1])
    } else {
      const label = opts.label || ''
      const m = /^(.*) · ([a-z0-9-]+(?:-retry\d+)?) #\d+/.exec(label)
      const method = /^Method: (\S+)\./m.exec(prompt)?.[1] ?? 'm'
      base.step = { run: 'r1', workflow: 'toy', name: m ? m[2] : 'x', subject: m ? m[1] : 'S-1.01', attempt: 1, method }
    }
    if (base.status === 'done' && (!base.gates || base.gates.length === 0)) {
      base.gates = [DONE_GATE(base.step.subject)]
    }
    base.head = 'h1'
    if (base.data && 'reviewed_sha' in base.data) base.data.reviewed_sha = 'h1'
  }
  return base
}

const THE_AGENT = (prompt, opts) => doneResult(prompt, opts)

// A story unit every required key of schemas/story-unit.schema.json carries, empty by type:
// a survey's units array is typed by [[schema:story-unit]], so a test unit is a full unit.
const storyUnit = (id, extra = {}) => ({
  id, position: 'ready', worktree: '/p/.wt/' + id, tree: '/p/.wt/' + id, branch: 'feature/' + id,
  base: 'b', head: '', story_path: 'stories/' + id + '.md', bcs: [], bc_paths: [], acs: [],
  conventions: '', demo_dir: '', criticality: 'high',
  kind: 'feature', tests_agent: 'test-writer', tests_method: 'failing-tests', impl_agent: 'implementer',
  impl_method: 'tdd', red_gate: true, repo: '', security: false, ui: false,
  demo_required: false, waived: [], guidance: '', deferred: [], diff_patch: '', test_output: '',
  review_rules: '', dirty: false, open_pr: '', rounds_used: 0, blocked: {}, fixes: [],
  review_items: [], descope_notes: [], ...extra,
})

// An agent stub that answers every step from the prompt's own identity line
// ("Return step = {...} unchanged."), so no toy label is hard-coded and
// convergence loops actually progress (U3-R13). Non-step schemas (survey,
// relayed tool output) fall back to the smallest object, with ok flipped.
const identityStub = (prompt, opts) => {
  const base = smallest(prompt, opts)
  if (base && typeof base === 'object') {
    if ('ok' in base) base.ok = true
    if ('run_id' in base) {
      base.run_id = base.run_id || 'r1'
      base.project_dir = base.project_dir || '/proj'
      base.plugin_root = base.plugin_root || '/plugin'
      base.preconditions = []
      base.done = []
      base.units = surveyState.units
      base.config = surveyState.config
      base.limits = surveyState.limits || {}
    }
    if (base.step !== undefined || /Return step = /.test(prompt)) {
      const m = /Return step = ({.*?}) unchanged\./.exec(prompt)
      const identity = m ? JSON.parse(m[1]) : { run: 'r1', workflow: 'toy', name: 'x', subject: 'x', attempt: 1 }
      base.step = identity
      base.status = base.status && base.status !== 'done' ? base.status : 'done'
      base.summary = ''
      base.head = base.head || 'h1'
      if (base.status === 'done' && 'gates' in base && (!base.gates || base.gates.length === 0)) {
        base.gates = [DONE_GATE(identity.subject)]
      }
      if ('data' in base) {
        base.data = base.data || {}
        if ('reviewed_sha' in base.data) base.data.reviewed_sha = base.head
      }
    }
    if (Array.isArray(base.units)) base.units = surveyState.units
    if (base.config) base.config = surveyState.config
  }
  return base
}

// ----------------------------------------------------------------- 1. it loads

test('1. every workflow loads in the harness: syntax, no forbidden global, no clash with a prelude name', () => {
  const preludeSource = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  const decls = [...matchAll(stripGenerated(preludeSource), /^(?:const|(?:async )?function)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1])
  assert.ok(decls.includes('step') && decls.includes('RUN'), 'the prelude declarations were not parsed')

  for (const file of workflowFiles()) {
    const source = fs.readFileSync(file, 'utf8')
    const meta = readMeta(source) // parses the meta literal
    assert.equal(typeof meta.name, 'string', `${file}: meta.name`)
    const body = stripStamped(source)
    for (const name of decls) {
      const re = new RegExp(`^\\s*(?:const|let|function)\\s+${name}\\b`, 'm')
      assert.ok(!re.test(body), `${file}: redeclares the prelude name ${name}`)
    }
    const forbidden = /(^|\W)(require|process|fetch|module)\s*(\.|\()|\bimport\s*\(/m
    assert.ok(!forbidden.test(body), `${file}: uses a global the platform does not give a script`)
  }
})

function* matchAll(text, re) {
  let m
  while ((m = re.exec(text))) yield m
}

function stripGenerated(source) {
  const start = source.indexOf('// >>> generated:tables')
  const tablesEnd = source.indexOf('// <<< generated:tables')
  const schemasStart = source.indexOf('// >>> generated:schemas')
  const schemasEnd = source.indexOf('// <<< generated:schemas')
  if (start < 0 || schemasEnd < 0) return source
  return source.slice(0, start) + source.slice(tablesEnd, schemasStart) + source.slice(schemasEnd)
}

// ----------------------------------------------------------------- shared run helpers

const surveyOk = (units = []) => ({
  ok: true,
  run_id: 'r1',
  workflow: 'toy-build',
  subject: 'S-1.01',
  project_dir: '/proj',
  plugin_root: '/plugin',
  head: 'h0',
  preconditions: [],
  done: [],
  units,
  config: {},
  limits: {},
  spikes_used: 0,
})

const okStub = (prompt, opts) => {
  const v = minimal(opts.schema)
  if (v && typeof v === 'object') {
    if ('ok' in v) v.ok = true
    if (v.step) Object.assign(v, doneResult(prompt, opts))
    // survey: units live under units; give none unless the test set them via a closure
    if (Array.isArray(v.units)) v.units = surveyState.units
    if (v.config) v.config = surveyState.config
    // A real survey names the run and the directories, so relay() builds its closing
    // command with -C and the tests exercise that form (CATCHUP-R6).
    if ('run_id' in v) v.run_id = v.run_id || 'r1'
    if ('project_dir' in v) v.project_dir = v.project_dir || '/proj'
    if ('plugin_root' in v) v.plugin_root = v.plugin_root || '/plugin'
  }
  return v
}

let surveyState = { units: [], config: surveyConfig() }

// ----------------------------------------------------------------- 2 and 3

test('2 and 3. phase titles match meta, the name matches the file, and every agentType is a roster agent', async () => {
  for (const file of workflowFiles()) {
    const meta = readMeta(fs.readFileSync(file, 'utf8'))
    const titles = meta.phases.map((p) => p.title)
    assert.equal(meta.name, path.basename(file, '.js'), `${file}: meta.name must equal the file name`)
    const profile = await profileOf(file)
    surveyState = isShipped(file) ? seedFor(file, profile) : { units: [], config: surveyConfig(), limits: {} }
    const run = await runWorkflow(path.basename(file, '.js'), {
      directory: path.dirname(file),
      args: profile.args,
      agents: { '*': identityStub },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
    })
    assert.equal(run.error, null, `${file}: ${run.error}`)
    for (const phase of run.phases) {
      assert.ok(titles.includes(phase), `${file}: phase "${phase}" is not in meta.phases`)
    }
    // Once <plugin>/agents/ is populated (package A1), a roster name without an agent
    // file is a defect: the interim ROLE-table check must grow into the real one. The
    // file check holds for the plugin's own workflows and for the toys that declare
    // `steps: 'story-path'`, whose every call the shipped slice must serve (S5P-N6);
    // it widens to every toy once every ROLE name has an agent file (fullRoster).
    const agentsDir = path.join(PLUGIN, 'agents')
    const agentFiles = fs.existsSync(agentsDir) ? fs.readdirSync(agentsDir).filter((f) => f.endsWith('.md')) : []
    const needsAgentFiles = fullRoster || meta.steps === 'story-path' || file.startsWith(path.join(PLUGIN, 'workflows') + path.sep)
    for (const call of run.calls) {
      if (call.agentType.startsWith('vsdd-factory:')) {
        const name = call.agentType.slice('vsdd-factory:'.length)
        assert.ok(roleHas(name), `${file}: agentType ${name} is not in the roster`)
        if (agentFiles.length && needsAgentFiles) {
          assert.ok(
            agentFiles.includes(`${name}.md`),
            `${file}: agentType ${name} has no agents/${name}.md file`,
          )
        }
      }
    }
  }
})

function roleHas(name) {
  // Exact membership in the generated ROLE table, parsed from the stamped
  // prelude — a substring regex accepts `reviewer` inside `scenario-reviewer`
  // and would let a typo'd agentType pass.
  const prelude = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  const match = /const ROLE = (\{[\s\S]*?\n\});/.exec(prelude)
  assert.ok(match, 'the generated ROLE table was not found in the prelude')
  const roles = JSON.parse(match[1])
  return name in roles
}

// ----------------------------------------------------------------- 4 and 5

test('4. minimal answers: every workflow ends without an error, its loops ran, and under the agent cap', async () => {
  for (const file of workflowFiles()) {
    const profile = await profileOf(file)
    surveyState = isShipped(file) ? seedFor(file, profile) : { units: [], config: surveyConfig(), limits: {} }
    const run = await runWorkflow(path.basename(file, '.js'), {
      directory: path.dirname(file),
      args: profile.args,
      agents: { '*': identityStub },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
      maxAgents: 80,
    })
    assert.equal(run.error, null, `${file}: ${run.error}`)
    assert.ok(run.agentsUsed <= 80, `${file}: exceeded the agent cap`)
    assert.ok(run.agentsUsed >= 1, `${file}: the stubs drove no loop at all`)
  }
})

test('5. the other answers, and a spike asked for every time: still under the cap', async () => {
  for (const file of workflowFiles()) {
    const profile = await profileOf(file)
    surveyState = isShipped(file) ? seedFor(file, profile) : { units: [], config: surveyConfig(), limits: {} }
    const run = await runWorkflow(path.basename(file, '.js'), {
      directory: path.dirname(file),
      args: profile.args,
      // alternate() first, falling back to the identity answer, so a schema
      // whose alternate is unusable still converges (U3-R13).
      agents: { '*': (p, o) => alternate(o.schema) ?? identityStub(p, o) },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
      maxAgents: 80,
    })
    assert.equal(run.error, null, `${file}: ${run.error}`)
    assert.ok(run.agentsUsed <= 80, `${file}: exceeded the agent cap`)
    assert.ok(run.agentsUsed >= 1, `${file}: the stubs drove no loop at all`)
  }

  // Every build step asks for a spike: served twice (the per-step limit), then blocked, under the cap.
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  const needsSpike = (prompt, opts) => {
    const base = okStub(prompt, opts)
    if (base && base.step && (opts.label || '').includes('· build')) {
      Object.assign(base, {
        status: 'needs_spike',
        summary: 'spike limit test',
        spike_request: { question: 'why is the sky blue?', why_blocking: 'blocks the build', kind: 'experiment' },
      })
      base.gates = []
      base.head = ''
    }
    return base
  }
  const run = await runWorkflow('toy-build', {
    args: { request: 'r' },
    agents: { '*': needsSpike, 'vsdd-factory:spike-runner': (p, o) => alternate(o.schema) },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
    maxAgents: 80,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /build|spike/i)
  assert.ok(run.agentsUsed <= 80)
})

// ----------------------------------------------------------------- 6

test('6. every non-clerk step prompt begins with its method line', async () => {
  for (const file of workflowFiles()) {
    const source = fs.readFileSync(file, 'utf8')
    const meta = readMeta(source)
    // The story script reads its one unit from the survey (P3BLD-17: ok with no
    // unit ends the run at the close), so the deep assertions below would never
    // see a step of it: give its run the unit the assertions hold against.
    const profile = await profileOf(file)
    if (isShipped(file)) {
      surveyState = seedFor(file, profile)
    }
    // identityStub answers the survey with ok: true, so a workflow that stops at
    // its first relay (a survey failure) fails the non-clerk assertion below,
    // and every step's prompt really reaches the deep assertions.
    const run = await runWorkflow(path.basename(file, '.js'), {
      directory: path.dirname(file),
      args: profile.args,
      agents: { '*': identityStub },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
    })
    assert.equal(run.error, null, `${file}: ${run.error}`)
    // The deep assertions hold for the plugin's own workflows and for the toys
    // that declare `steps: 'story-path'`, whose calls the shipped slice must
    // serve whole (S5P-N6); they widen to every toy once every ROLE name has an
    // agent file (fullRoster).
    const deep = fullRoster || meta.steps === 'story-path' || file.startsWith(path.join(PLUGIN, 'workflows') + path.sep)
    if (deep) {
      assert.ok(
        run.calls.some((c) => c.agentType !== 'vsdd-factory:clerk'),
        isShipped(file)
          ? noExportMessage(file)
          : `${file}: every call was the clerk's; the run stopped at its survey relay, so the deep assertions can never fail`,
      )
    }
    const agentsDir = path.join(PLUGIN, 'agents')
    const methodsDir = path.join(PLUGIN, 'methods')
    for (const call of run.calls) {
      const isClerk = call.agentType === 'vsdd-factory:clerk'
      if (!isClerk) {
        assert.match(call.prompt, /^Method: /, `${call.label}: the prompt does not begin with the method`)
      }
      if (!deep) continue
      const name = call.agentType.slice('vsdd-factory:'.length)
      assert.ok(
        fs.existsSync(path.join(agentsDir, `${name}.md`)),
        `${call.label}: agents/${name}.md does not exist`,
      )
      const method = /^Method: (\S+)\./m.exec(call.prompt)?.[1]
      if (!isClerk) {
        const methodFile = path.join(methodsDir, `${method}.md`)
        assert.ok(fs.existsSync(methodFile), `${call.label}: methods/${method}.md does not exist`)
        const agentText = fs.readFileSync(path.join(agentsDir, `${name}.md`), 'utf8')
        const methodSection = agentText.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
        assert.ok(
          methodSection.includes(`\`${method}\``),
          `${call.label}: agents/${name}.md does not list the method \`${method}\``,
        )
        const wanted = (call.schema?.properties?.data?.required || [])
        if (wanted.length) {
          const resultSection =
            fs.readFileSync(methodFile, 'utf8').split('## Result', 2)[1] || ''
          for (const field of wanted) {
            assert.ok(
              resultSection.includes(`\`${field}\``),
              `${call.label}: methods/${method}.md does not name \`data.${field}\` in its Result`,
            )
          }
        }
        const gateName = /Finish by running[^]*?\bgate ([a-z]+)/.exec(call.prompt)?.[1]
        if (gateName) {
          const finishSection = fs.readFileSync(methodFile, 'utf8').split('## Finish', 2)[1]?.split(/\n## /, 1)[0] || ''
          assert.ok(
            finishSection.includes(`gate ${gateName}`),
            `${call.label}: methods/${method}.md does not name gate ${gateName} in its Finish`,
          )
        }
      }
    }
  }
})

// ----------------------------------------------------------------- 6b

test('6b. every method a toy names is a row of the method table, whatever the roster holds', () => {
  // TOY-1: test 6 deep-checks a step's method only once every agent file exists (fullRoster),
  // so a wrong name hides until the roster fills. This one holds now: every `method:` literal
  // in a toy's hand-written part names a row of rewrite/spec/tables/methods.toml. (Whether the
  // method file and the agent file exist is test 6's check, under the same fullRoster key.)
  const toml = fs.readFileSync(designPath('tables/methods.toml'), 'utf8')
  const table = new Set([...toml.matchAll(/^name = "([\w-]+)"/gm)].map((m) => m[1]))
  assert.ok(table.has('holdout-eval'), 'the method table was not read')
  for (const file of fs.readdirSync(TOYS).filter((f) => f.endsWith('.js'))) {
    const source = stripStamped(fs.readFileSync(path.join(TOYS, file), 'utf8'))
    for (const m of source.matchAll(/method:\s*(['"])([\w-]+)\1/g)) {
      assert.ok(table.has(m[2]), `${file}: the method "${m[2]}" is not a row of the method table`)
    }
  }
})

// ----------------------------------------------------------------- 7

test('7. the checkpoint command runs when every step is done, and when one agent throws', async () => {
  for (const file of workflowFiles()) {
    const name = path.basename(file, '.js')
    const profile = await profileOf(file)
    const seed = () => (isShipped(file) ? seedFor(file, profile) : { units: [], config: surveyConfig(), limits: {} })
    // The runner context rides the arguments: some scripts adopt it there, some from the survey.
    const args = { project_dir: '/proj', plugin_root: '/plugin', ...(profile.args || {}) }
    surveyState = seed()
    const run = await runWorkflow(name, {
      directory: path.dirname(file),
      args,
      agents: { '*': okStub, 'vsdd-factory:clerk': okStub },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
    })
    assert.equal(run.error, null, `${name}: ${run.error}`)
    // Match 'checkpoint', not 'vsdd checkpoint': relay() prefixes 'vsdd -C <dir>', so the
    // substring 'vsdd checkpoint' survives only when the survey left project_dir empty (CATCHUP-R6).
    const closes = run.calls.filter((c) => c.agentType === 'vsdd-factory:clerk' && / checkpoint /.test(c.prompt))
    assert.ok(closes.length >= 1, `${name}: no checkpoint call`)
    // A script that asks a survey adopts its project_dir: the close carries -C with it (CATCHUP-R6).
    if (run.calls.some((c) => c.agentType === 'vsdd-factory:clerk' && c.prompt.includes('vsdd survey'))) {
      assert.match(closes[0].prompt, /vsdd -C \/proj checkpoint/, `${name}: the closing command must carry -C with the survey project_dir`)
    }
    // relay() tells the clerk the schema's empty object, not a hand-shaped {"ok": false} (CATCHUP-R5):
    // the survey and the close prompts carry the full empty object of their schema. A script that
    // asks no survey of its own (toy-story: the work step and the close only) shows it on the close.
    const survey = run.calls.find((c) => c.agentType === 'vsdd-factory:clerk' && c.prompt.includes('vsdd survey'))
    if (survey) {
      assert.match(survey.prompt, /"ok":false/)
      assert.match(survey.prompt, /"run_id":""/)
      assert.match(survey.prompt, /"preconditions":\[\]/)
      assert.match(survey.prompt, /"units":\[\]/)
    }
    for (const fragment of ['"status":""', '"progress":false', '"decisions":[]', '"next":{"kind":""}']) {
      assert.ok(closes[0].prompt.includes(fragment), `${name}: the close clerk prompt lacks the empty object fragment ${fragment}`)
    }
  }

  // A thrown step agent fails the run; the close still runs, with --outcome failed (u7 by
  // profile), over the scripts that close in a finally: the two story toys and the shipped set.
  for (const name of ['toy-build', 'toy-story', ...shippedWorkflows()]) {
    const directory = name.startsWith('toy-') ? TOYS : path.join(PLUGIN, 'workflows')
    const profile = await universalProfile(path.join(directory, `${name}.js`))
    surveyState = name.startsWith('toy-') ? { units: [], config: surveyConfig(), limits: {} } : seedFor(path.join(directory, name + '.js'), profile)
    const args = { project_dir: '/proj', plugin_root: '/plugin', ...(profile.args || {}) }
    const boomed = await runWorkflow(name, {
      directory,
      args,
      agents: {
        '*': (prompt, opts) => {
          if (opts.agentType && opts.agentType !== 'vsdd-factory:clerk' && opts.agentType !== 'vsdd-factory:spike-runner') {
            throw new Error('exploded')
          }
          return okStub(prompt, opts)
        },
      },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
    })
    const boomClose = boomed.calls.filter((c) => c.agentType === 'vsdd-factory:clerk' && c.prompt.includes('checkpoint'))
    assert.ok(boomClose.length >= 1, `${name}: a thrown agent skipped the checkpoint`)
    assert.match(boomClose[0].prompt, /--outcome failed/, `${name}: a thrown run must close with --outcome failed`)
  }
})

test('7b. a story whose agent throws still closes with --outcome failed', async () => {
  // CATCHUP-R10: a throw leaves outcome unset when the finally block closes the run, and the
  // close must carry --outcome failed there as it does for a failed result (story-script.md
  // passes failed=true from its catch).
  surveyState = { units: [], config: surveyConfig() }
  const run = await runWorkflow('toy-story', {
    args: { story: 'S-1.01' },
    agents: { 'S-1.01 · work #1': () => { throw new Error('exploded'); }, '*': okStub },
  })
  assert.notEqual(run.error, null, 'the thrown agent should fail the run')
  const closes = run.calls.filter((c) => c.agentType === 'vsdd-factory:clerk' && c.prompt.includes('checkpoint'))
  assert.ok(closes.length >= 1, 'a thrown agent skipped the checkpoint')
  assert.match(closes[0].prompt, /vsdd checkpoint[^\n]*--outcome failed/, 'a thrown run must close with --outcome failed')
})

// ----------------------------------------------------------------- 8 (fixture-backed, below with 10)

// ----------------------------------------------------------------- 9

test('9. a survey limit key the prelude does not know fails the run', async () => {
  const run = await runWorkflow('toy-story', {
    args: { story: 'S-1.01', limits: { bogus_limit: 7 } },
    agents: { '*': okStub },
  })
  assert.notEqual(run.error, null)
  assert.match(String(run.error), /Unknown limit key "bogus_limit"/)
})

// ----------------------------------------------------------------- 10 and 8

// The walled-scenario machinery of test 10, hoisted so the measured exemption is provable in the
// tree (WB-wf-ingest-1): the test after test 10 runs it over workflows of its own, stamped into a
// temporary directory, against a temporary tests directory — no toy file and no roster row.
const MARKER = 'HS-007-walled-scenario-text-marker'
let asked = 0

const planted = (workflow) => [
  {
    key: 'holdout:S-1.01:clause', title: MARKER, severity: 'high', category: 'holdout', scope: 'unit',
    owner: 'product-owner', location: { path: '' },
    spec_ref: 'BC-9.02.001', repro: 'HS-007', observed: MARKER, expected: 'fine',
  },
  {
    key: 'code:S-1.01:walled-path', title: MARKER, severity: 'high', category: 'code', scope: 'unit',
    owner: 'implementer', location: { path: '.factory/specs/../holdout/HS-007.md' },
    spec_ref: 'BC-9.02.001', repro: 'HS-007', observed: MARKER, expected: 'fine',
  },
]

const runWalled = async (name, directory, profile, planterAgent) => {
  asked = 0
  const scenarioReviewer = (prompt, opts) => {
    // The first step of a type in HOLDERS asks one spike whose question holds the marker;
    // the scenario-reviewer is such a type, so its first call asks before it reviews.
    if (asked === 0) {
      asked++
      const v = minimal(opts.schema)
      v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
      v.status = 'needs_spike'
      v.spike_request = { question: `why does ${MARKER} hold?`, why_blocking: 'blocks the step', kind: 'experiment' }
      v.gates = []
      v.head = ''
      return v
    }
    const v = minimal(opts.schema)
    if (v && v.step) {
      // The identity as the brief gave it, loop and pass included (ORCH-33).
      v.step = { ...JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1]), attempt: 1 }
      v.status = 'done'
      v.summary = ''
      v.head = 'h1'
      v.data = {
        reviewed_sha: 'h1',
        findings: planted(name),
        claim_checks: [],
        coverage: [],
      }
    }
    return v
  }
  const spikeAsker = (prompt, opts) => {
    // The first step of a type in HOLDERS asks one spike whose question holds the marker.
    if (asked === 0 && opts.agentType && HOLDERS.includes(opts.agentType) && /Return step = /.test(prompt)) {
      asked++
      const v = minimal(opts.schema)
      v.step = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
      v.status = 'needs_spike'
      v.spike_request = { question: `why does ${MARKER} hold?`, why_blocking: 'blocks the step', kind: 'experiment' }
      v.gates = []
      v.head = ''
      return v
    }
    const v = identityStub(prompt, opts)
    // identityStub stamps a green entry; the step's closing command names the gate it must pass.
    if (v && Array.isArray(v.gates)) {
      for (const g of v.gates) {
        const closing = /Finish by running[^]*?--wait 540 --json/.exec(prompt)?.[0] || ''
        const gateName = /\bgate ([a-z]+)\b/.exec(closing)?.[1]
        if (gateName) g.gate = gateName
      }
    }
    return v
  }
  return runWorkflow(name, {
    directory,
    args: profile.args,
    agents: {
      'vsdd-factory:clerk': okStub,
      [planterAgent]: scenarioReviewer,
      '*': spikeAsker,
    },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
    maxAgents: 120,
  })
}

// One run's hold: test 10's per-script block, hoisted (WB-wf-ingest-1). The exemption is measured,
// never listed: the same reading that finds the review prompts finds whether a reviewer step ran
// at all. A script whose run under the universal stubs reaches a review holds the marker and claim
// assertions as today; one whose run reaches no review is exempt from those assertions and from no
// other, and is held by its unit's own wall test: tests/workflows/<name>.test.mjs must name a
// top-level test( call whose literal name begins "walls". Neither branch types a script's name.
// Returns the claim prompts it read, for the caller to accumulate across runs.
const holdWalls = (name, run, planterAgent, testsDir = path.join(ROOT, 'tests', 'workflows')) => {
  const scenarioPrompts = run.calls.filter((c) => c.agentType === planterAgent).map((c) => c.prompt)
  if (!scenarioPrompts.length) {
    const ownTest = path.join(testsDir, `${name}.test.mjs`)
    assert.ok(
      fs.existsSync(ownTest) && /(^|\n)\s*test\(\s*(['"`])walls/.test(fs.readFileSync(ownTest, 'utf8')),
      `${name}: no reviewer step ran under the universal stubs, so its run must reach a review, ` +
        `or its unit's own wall test tests/workflows/${name}.test.mjs must name a top-level test( call ` +
        `whose literal name begins "walls" (the name single-, double- or backtick-quoted)`,
    )
    return []
  }
  for (const call of run.calls) {
    if (HOLDERS.includes(call.agentType)) continue
    // The spike runner's own prompt carries the question that started it; its label does not.
    if (call.agentType === 'vsdd-factory:spike-runner') {
      assert.ok(call.prompt.includes(MARKER), `${name}: the spike runner lost the question`)
      assert.ok(!call.label.includes(MARKER), `${name}: the spike label carries the question`)
      continue
    }
    assert.ok(!call.prompt.includes(MARKER), `${name}: ${call.agentType} (${call.label}) received walled scenario text`)
    assert.ok(!call.label.includes(MARKER), `${name}: ${call.agentType} label ${call.label} carries walled text`)
  }
  // Claim shape: the next reviewer's prompt carries the key and resolution, never a title, note or quote.
  const withClaims = scenarioPrompts.filter((p) => p.includes('"resolution"'))
  assert.ok(withClaims.length >= 1, `${name}: no claim was ever passed`)
  for (const prompt of withClaims) {
    assert.ok(!prompt.includes('"title"') && !prompt.includes('"note"') && !prompt.includes('"observed"'), `${name}: the claim carries text`)
  }
  return withClaims
}

test('10 and 8. walled scenario text reaches no other agent, and claims carry no title or note', async () => {
  const claimPrompts = []
  const runs = [['toy-build', TOYS, { args: { request: 'r' } }, 'vsdd-factory:scenario-reviewer']]
  for (const shipped of shippedWorkflows()) {
    runs.push([shipped, path.join(PLUGIN, 'workflows'), await universalProfile(path.join(PLUGIN, 'workflows', `${shipped}.js`)), 'vsdd-factory:adversary'])
  }
  for (const [name, directory, profile, planterAgent] of runs) {
    surveyState = name === 'toy-build' ? { units: [], config: surveyConfig() } : seedFor(path.join(directory, name + '.js'), profile)
    const run = await runWalled(name, directory, profile, planterAgent)
    assert.equal(run.error, null, `${name}: ${run.error}`)
    const holderStepsRan = run.calls.some((c) => HOLDERS.includes(c.agentType))
    const spikeCalls = run.calls.filter((c) => c.agentType === 'vsdd-factory:spike-runner')
    if (holderStepsRan) assert.ok(spikeCalls.length >= 1, `${name}: the HOLDERS step's spike was not served`)
    assert.ok(run.calls.some((c) => c.agentType !== 'vsdd-factory:clerk'), `${name}: the run stopped at its survey`)
    claimPrompts.push(...holdWalls(name, run, planterAgent))
  }
  // Claim shape: the next reviewer's prompt carries the key and resolution, never a title, note or quote.
  assert.ok(claimPrompts.length >= 1, 'no claim was ever passed')
  for (const prompt of claimPrompts) {
    assert.ok(prompt.includes('holdout:S-1.01:clause'), 'the claim key is missing')
    for (const field of ['"title"', '"note"', '"quote"', '"observed"']) {
      assert.ok(!prompt.includes(field), `the claim carries ${field}`)
    }
  }
})

// WB-wf-ingest-1: the exemption holds in the tree, not only over the shipped set (whose every run
// happens to reach a review). The workflows here are stamped into a temporary directory — no toy
// file and no roster row — and the tests directory is temporary too, so the wall-test demand is
// exercised without touching the tree's own test files.
test('the measured exemption: a run that reaches no review is held by its own wall test', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-walls-'))
  const testsDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-walls-tests-'))
  const bareDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-walls-bare-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  t.after(() => fs.rmSync(testsDir, { recursive: true, force: true }))
  t.after(() => fs.rmSync(bareDir, { recursive: true, force: true }))

  // A body that surveys, runs one gated build step and closes: under runWalled's stubs its run
  // records no call of the planter agent, so the exemption branch is the one under test.
  const wallBody =
    "RUN.wf = 'wallprobe'\n" +
    "phase('Survey')\n" +
    "const survey = await relay('survey', 'S-1.01', 'vsdd survey wallprobe --json', S_SURVEY, 'Survey')\n" +
    "if (!survey.ok) return { status: 'blocked', summary: survey.error || 'stopped' }\n" +
    'RUN.id = survey.run_id\nRUN.dir = survey.project_dir\nRUN.root = survey.plugin_root\n' +
    'RUN.tier = survey.config.tier_override || null\napplyLimits(survey.limits)\n' +
    'let outcome\ntry {\n' +
    "  phase('Build')\n" +
    "  const build = await gated('implementer', 'build', 'S-1.01', 'Change request: probe. Do the work.', 'green',\n" +
    "    { phase: 'Build', method: 'tdd', closing: 'gate green --story S-1.01 --run ' + RUN.id })\n" +
    '  outcome = { status: build.status }\n' +
    '} finally {\n' +
    "  phase('Close')\n" +
    "  await relay('close', 'S-1.01', 'vsdd checkpoint wallprobe --run ' + RUN.id + ' --json', S_CLOSE, 'Close')\n" +
    '}\n' +
    'return outcome\n'
  stampedTempWorkflow(dir, 'wallprobe', wallBody)
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  const run = await runWalled('wallprobe', dir, { args: { request: 'r' } }, 'vsdd-factory:adversary')
  assert.equal(run.error, null, String(run.error))
  assert.ok(!run.calls.some((c) => c.agentType === 'vsdd-factory:adversary'), 'the probe reached a review; the exemption is not what it exercises')

  // (a) with a wall test of its own — backtick-named, the form the matcher must read — it holds.
  fs.writeFileSync(path.join(testsDir, 'wallprobe.test.mjs'), 'test(`walls::probe`, () => {})\n')
  assert.deepEqual(holdWalls('wallprobe', run, 'vsdd-factory:adversary', testsDir), [])

  // (b) without one, the AssertionError names the script and both remedies.
  assert.throws(
    () => holdWalls('wallprobe', run, 'vsdd-factory:adversary', bareDir),
    (e) =>
      e instanceof assert.AssertionError &&
      e.message.includes('wallprobe') &&
      e.message.includes('its run must reach a review') &&
      e.message.includes('tests/workflows/wallprobe.test.mjs') &&
      e.message.includes('begins "walls"'),
  )

  // (c) a body with one adversary step whose prompt carries no claim: the review branch holds, and
  // the missing claim is the failure — the walls file's presence cannot rescue it.
  stampedTempWorkflow(
    dir,
    'claimprobe',
    "RUN.wf = 'claimprobe'\n" +
      "phase('Review')\n" +
      "const r = await step('adversary', 'review', 'S-1.01', 'Review the build. No claims to verify from a last pass.',\n" +
      "  { phase: 'Review', method: 'review-scenarios', data: S_REVIEW_DATA })\n" +
      'return { status: r.status }\n',
  )
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  const claimRun = await runWalled('claimprobe', dir, { args: { request: 'r' } }, 'vsdd-factory:adversary')
  assert.equal(claimRun.error, null, String(claimRun.error))
  assert.ok(claimRun.calls.some((c) => c.agentType === 'vsdd-factory:adversary'), 'the adversary step never ran')
  fs.writeFileSync(path.join(testsDir, 'claimprobe.test.mjs'), "test('walls::claimprobe', () => {})\n")
  assert.throws(
    () => holdWalls('claimprobe', claimRun, 'vsdd-factory:adversary', testsDir),
    (e) => e instanceof assert.AssertionError && e.message.includes('claimprobe: no claim was ever passed'),
  )
})

// ----------------------------------------------------------------- 11

test('11. free text reaches the clerk percent-encoded, one segment, shell-safe for ordinary English', async () => {
  surveyState = { units: [], config: surveyConfig() }
  const TEXT = "fix (the) parser's *bug*! $ ` \\ & | <> \n; drop \"last\" row"
  const run = await runWorkflow('toy-build', {
    args: { request: TEXT },
    agents: { '*': okStub },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
  })
  assert.equal(run.error, null, String(run.error))
  const surveyCall = run.calls.find((c) => c.prompt.includes('vsdd survey'))
  assert.ok(surveyCall, 'no survey call')
  const m = /--request-uri (\S+)/.exec(surveyCall.prompt)
  assert.ok(m, 'the request is not one segment')
  const token = m[1]
  // Percent-encoded output is one shell word: alphanumerics and the safe
  // punctuations only, so an apostrophe can never open a quote or a star glob.
  assert.match(token, /^[A-Za-z0-9%._~-]+$/, `raw text reached the command line: ${token}`)
  assert.equal(decodeURIComponent(token), TEXT)

  // u11 by profile: where the profile names a free-text argument (RW P1), the special-character
  // text rides it; every clerk command is one shell-safe line either way. A raw pass with a
  // space, quote or semicolon would put one there.
  const charSet = /^[A-Za-z0-9%._~=/:,@+ -]+$/
  const encLikeScript = (s) => encodeURIComponent(s).replace(/[!'()*]/g, (c) => '%' + c.charCodeAt(0).toString(16).toUpperCase())
  for (const shipped of shippedWorkflows()) {
    const file = path.join(PLUGIN, 'workflows', `${shipped}.js`)
    const profile = await universalProfile(file)
    const freeArg = profile.free
    const args = argsFor(file, profile, TEXT)
    surveyState = seedFor(file, profile)
    const run = await runWorkflow(shipped, { directory: path.dirname(file), args, agents: { '*': identityStub } })
    assert.equal(run.error, null, `${shipped}: ${run.error}`)
    const surveyCalls = run.calls.filter((c) => c.agentType === 'vsdd-factory:clerk' && c.prompt.includes('vsdd survey'))
    assert.ok(surveyCalls.length >= 1, `${shipped}: no survey call`)
    for (const call of run.calls.filter((c) => c.agentType === 'vsdd-factory:clerk')) {
      const line = call.prompt.split('\n').pop()
      assert.match(line, charSet, `${shipped}: the clerk command is not one line of the safe characters: ${line}`)
      if (freeArg && call === surveyCalls[0]) {
        assert.ok(line.includes(encLikeScript(TEXT)), `${shipped}: the free text did not ride the ${freeArg} argument encoded: ${line}`)
        assert.equal(decodeURIComponent(encLikeScript(TEXT)), TEXT)
      }
    }
  }
})

// ----------------------------------------------------------------- 12

test('12. both argument forms; a key=value word the workflow does not own stays in the main argument', async () => {
  surveyState = { units: [], config: surveyConfig() }
  const run = await runWorkflow('toy-build', {
    args: 'CSV broke extra=1 intent=bug-fix',
    agents: { '*': okStub },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
  })
  assert.equal(run.error, null, String(run.error))
  const surveyCall = run.calls.find((c) => c.prompt.includes('vsdd survey'))
  // The exact token, and only the unparsed words fold into it.
  assert.match(surveyCall.prompt, /--request-uri CSV%20broke%20extra%3D1(?![\w%])/)
  assert.ok(!surveyCall.prompt.includes('CSV%20broke%20extra%3D1%20intent'), 'intent= was folded into the main argument')
  assert.doesNotMatch(surveyCall.prompt, /intent=/)

  surveyState = { units: [], config: surveyConfig() }
  const objectRun = await runWorkflow('toy-build', {
    args: { request: 'plain object', intent: 'bug-fix' },
    agents: { '*': okStub },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
  })
  const objectSurvey = objectRun.calls.find((c) => c.prompt.includes('vsdd survey'))
  assert.match(objectSurvey.prompt, /--request-uri plain%20object/)

  // u12 by profile: the documented argument text and the documented argument object give the same
  // survey command.
  for (const shipped of shippedWorkflows()) {
    const file = path.join(PLUGIN, 'workflows', `${shipped}.js`)
    const profile = await universalProfile(file)
    const commands = []
    for (const args of [profile.text, profile.args]) {
      surveyState = seedFor(file, profile)
      const run = await runWorkflow(shipped, { directory: path.dirname(file), args, agents: { '*': identityStub } })
      assert.equal(run.error, null, `${shipped}: ${run.error}`)
      const call = run.calls.find((c) => c.prompt.includes('vsdd survey'))
      assert.ok(call, `${shipped}: no survey call`)
      commands.push(call.prompt.split('\n').pop())
    }
    assert.equal(commands[0], commands[1], `${shipped}: the text and object forms give different survey commands`)
  }
})

// ----------------------------------------------------------------- 13

test('13. a child receives agents = story_agents, and a child that throws is charged that amount', async (t) => {
  // The child obeys a tightened budget: toy-story with limits.agents = 3 finishes inside 3 agents.
  const childRun = await runWorkflow('toy-story', {
    args: { story: 'S-1.01', run_id: 'r1', limits: { agents: 3 } },
    agents: { '*': okStub },
    maxAgents: 3,
  })
  assert.equal(childRun.error, null, String(childRun.error))
  assert.ok(childRun.agentsUsed <= 3)

  // A child that throws is charged its full budget by the parent's runStories().
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-child-'))
  const child = path.join(dir, 'boom.js')
  fs.writeFileSync(child, "export const meta = {\n  name: 'boom',\n  phases: [],\n}\nthrow new Error('child boom')\n")
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))

  const unit = storyUnit('S-1.02')
  surveyState = { units: [unit], config: surveyConfig() }
  const parent = await runWorkflow('toy-build', {
    args: { request: 'r' },
    agents: { '*': okStub },
    workflows: { 'vsdd-factory:story': child },
    maxAgents: 500,
  })
  assert.equal(parent.error, null, String(parent.error))
  assert.equal(parent.result.stories.attempted, 1)
  assert.equal(parent.result.stories.delivered, 0)
  assert.ok(
    parent.result.spent - parent.result.agents >= 40,
    `the thrown child was not charged its budget (charge was ${parent.result.spent - parent.result.agents})`,
  )

  // The shipped workflows whose roster row calls story (D7): each is charged the same way.
  // None ships yet, so the loop is exercised when the first parent lands.
  const roster = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
  const callsOf = new Map(
    [...roster.matchAll(/^(\w+)\s*=\s*\{\s*calls\s*=\s*\[([^\]]*)\]/gm)].map((m) => [
      m[1],
      [...m[2].matchAll(/"([^"]+)"/g)].map((w) => w[1]),
    ]),
  )
  const parents = shippedWorkflows().filter((name) => (callsOf.get(name) || []).includes('story'))
  for (const name of parents) {
    const file = path.join(PLUGIN, 'workflows', `${name}.js`)
    const profile = await universalProfile(file)
    surveyState = seedFor(file, profile)
    const shippedParent = await runWorkflow(name, {
      directory: path.dirname(file),
      args: profile.args,
      agents: { '*': okStub },
      workflows: { 'vsdd-factory:story': child },
      maxAgents: 500,
    })
    assert.equal(shippedParent.error, null, `${name}: ${shippedParent.error}`)
    assert.ok(
      shippedParent.result.spent - shippedParent.result.agents >= 40,
      `${name}: the thrown child was not charged its budget`,
    )
  }
})

// ----------------------------------------------------------------- 14

test('14. the amended step identity and verdicts: method, loop and pass ride in the identity; grounded false is never hard; a dead clerk returns the schema\'s empty object', async () => {
  surveyState = { units: [], config: surveyConfig() }
  const run = await runWorkflow('toy-verdict', {
    args: { run_id: 'r1' },
    agents: {
      'vsdd-factory:clerk': () => {
        throw new DeadAgentError()
      },
      '*': identityStub,
    },
  })
  assert.equal(run.error, null, String(run.error))
  const r = run.result
  // judge(): grounded === false demotes even a critical finding to advisory (topics/verdicts.md).
  assert.deepEqual(
    { grounded: r.groundedBlocking, ungrounded: r.ungroundedBlocking, advisory: r.ungroundedAdvisory },
    { grounded: 1, ungrounded: 0, advisory: 1 },
  )
  // A holdout finding with empty spec_ref and repro still blocks: category holdout is exempt
  // from the grounding condition (blueprint 4.10, CATCHUP-R13).
  assert.equal(r.holdoutBareBlocking, 1)
  // The identity the step echoed is the identity its prompt gave it, method, loop and pass included.
  assert.equal(r.step.method, 'tdd')
  assert.equal(r.step.loop, 1)
  assert.equal(r.step.pass, 2)
  // relay(): the empty object of checkpoint-result, ok false and the error said.
  assert.equal(r.closed.ok, false)
  assert.match(r.closed.error, /clerk/)
  assert.equal(r.closed.status, '')
  assert.equal(r.closed.progress, false)
  // vm realms clone results, so compare by JSON text, not by prototype.
  assert.equal(JSON.stringify(r.closed.decisions), '[]')
  assert.equal(JSON.stringify(r.closed.next), '{"kind":""}')
})

// ----------------------------------------------------------------- prelude behaviour the platform table fixes

// The identity contract (CATCHUP-R4): a result whose step does not echo the given identity
// exactly is unusable and is retried, then fails; and converge()'s arbitrate receives the
// pass it arbitrates at and the disputed builder's notes.
test('the amended identity and arbitration: a foreign method is retried then fails; pass alone carries loop 1; arbitrate sees the pass and the dispute notes', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-identity-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  // A tmp workflow carries the stamped prelude itself, as a stamped toy would on disk.
  const write = (name, body) => stampedTempWorkflow(dir, name, body)

  // A stub that echoes a different method: never usable, retried to the attempt limit, then failed.
  write(
    'foreign',
    `RUN.wf = 'foreign'\n` +
    `const r = await step('implementer', 'work', 'S-1.01', 'Do it.', { method: 'tdd' })\n` +
    `return { status: r.status, summary: r.summary }\n`,
  )
  const foreignRun = await runWorkflowFile(path.join(dir, 'foreign.js'), {
    agents: {
      '*': (prompt, opts) => {
        const v = identityStub(prompt, opts)
        if (v && v.step) v.step.method = 'some-other-method'
        return v
      },
    },
  })
  assert.equal(foreignRun.error, null, String(foreignRun.error))
  assert.equal(foreignRun.result.status, 'failed')
  assert.match(foreignRun.result.summary, /no usable result/)
  assert.equal(foreignRun.calls.length, 2, 'the unusable result was not retried to the attempt limit')

  // A step given pass alone carries loop 1 (prelude-steps.md: loop is o.loop || 1 when pass is given).
  write(
    'passalone',
    `RUN.wf = 'passalone'\n` +
    `const r = await step('implementer', 'work', 'S-1.01', 'Do it.', { method: 'tdd', pass: 3 })\n` +
    `return { loop: r.step.loop, pass: r.step.pass }\n`,
  )
  const passAlone = await runWorkflowFile(path.join(dir, 'passalone.js'), { agents: { '*': identityStub } })
  assert.equal(passAlone.error, null, String(passAlone.error))
  assert.equal(passAlone.result.loop, 1)
  assert.equal(passAlone.result.pass, 3)

  // converge(): the arbiter is called with the pass it arbitrates at and the disputing builder's
  // notes; a disputed, non-critical finding it rules not_defect is dismissed and the run converges.
  write(
    'arb',
    `RUN.wf = 'arb'\n` +
    `const finding = { key: 'code:k1', title: 't', severity: 'high', category: 'code', scope: 'unit',\n` +
    `  owner: 'implementer', location: { path: 'x.py' }, spec_ref: 'BC-1', repro: 'r', observed: 'o', expected: 'e' }\n` +
    `const seen = []\n` +
    `const v = await converge({\n` +
    `  perimeter: 'story', subject: 'S-1.01', cap: 2, used: 0, waived: [],\n` +
    `  review: async () => ({ ok: true, head: 'h1', findings: [{ ...finding }], claim_checks: [], coverage_missing: [] }),\n` +
    `  fix: async (open, advisory, pass) => ({ ok: true, resolutions: [{ key: open[0].key, resolution: 'disputed', commit: 'c1', note: 'checked the history; not a defect' }] }),\n` +
    `  arbitrate: async (open, pass, notes) => {\n` +
    `    seen.push({ pass, notes: [...notes.entries()], keys: open.map((f) => f.key) })\n` +
    `    return { rulings: [{ key: open[0].key, ruling: 'not_defect', reason: 'the dispute stands' }] }\n` +
    `  },\n` +
    `})\n` +
    `return { outcome: v.outcome, dismissed: v.dismissed, seen }\n`,
  )
  const arbRun = await runWorkflowFile(path.join(dir, 'arb.js'), { agents: { '*': identityStub } })
  assert.equal(arbRun.error, null, String(arbRun.error))
  assert.equal(arbRun.result.outcome, 'converged')
  assert.equal(arbRun.result.seen.length, 1, 'the arbiter was called once, at the cap')
  assert.equal(arbRun.result.seen[0].pass, 2, 'the arbiter must receive the pass it arbitrates at')
  // vm realms clone results: compare by JSON text, not by prototype (as test 14 does).
  assert.equal(JSON.stringify(arbRun.result.seen[0].keys), JSON.stringify(['code:k1']))
  assert.equal(
    JSON.stringify(arbRun.result.seen[0].notes),
    JSON.stringify([['code:k1', 'checked the history; not a defect']]),
    'the arbiter must receive the disputing builder’s note',
  )
  assert.equal(arbRun.result.dismissed.length, 1)
})

test('safe() admits a typed identifier and never an option, and the survey limit keys carry gate and ci minutes', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-safe-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  const file = stampedTempWorkflow(
    dir,
    'safeprobe',
    `return { option: safe('-C/x'), identifier: safe('S-1.01'), dot: safe('a.b-c_d/e') }\n`,
  )
  const run = await runWorkflowFile(file, { agents: { '*': (p, o) => minimal(o.schema) } })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.option, '', 'a value beginning with a dash would become a vsdd option; safe() must refuse it')
  assert.equal(run.result.identifier, 'S-1.01')
  assert.equal(run.result.dot, 'a.b-c_d/e')

  // The minutes keys are real limit keys: a survey carrying them runs clean
  // (the unknown-key counterpart is test 9).
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  const limited = await runWorkflow('toy-story', {
    args: { story: 'S-1.01', limits: { gate_minutes: 60, ci_minutes: 30 } },
    agents: { '*': okStub },
  })
  assert.equal(limited.error, null, String(limited.error))
})

test('the spike wrapper: one spike in an isolated worktree, restarted with the finding', async () => {
  surveyState = { units: [], config: surveyConfig() }
  let spikeCount = 0
  const buildAttempt = (prompt, opts) => {
    const v = minimal(opts.schema)
    Object.assign(v, {
      step: { run: 'r1', workflow: 'toy-build', name: opts.label.includes('#1') ? 'build' : 'build-retry1', subject: 'S-1.01', attempt: 1, method: promptMethod(prompt) },
      status: 'done',
      head: 'h1',
      gates: [DONE_GATE('S-1.01')],
      data: {},
    })
    return v
  }
  const buildFirst = (prompt, opts) => {
    if (opts.label.includes('· build #')) {
      const v = buildAttempt(prompt, opts)
      v.status = 'needs_spike'
      v.spike_request = { question: 'which serializer?', why_blocking: 'undocumented format', kind: 'experiment' }
      v.gates = []
      return v
    }
    return buildAttempt(prompt, opts)
  }
  const run = await runWorkflow('toy-build', {
    args: { request: 'r' },
    agents: {
      'S-1.01 · build #1': buildFirst,
      'S-1.01 · build-retry1 #1': buildAttempt,
      'vsdd-factory:spike-runner': (prompt, opts) => {
        spikeCount++
        return { ledger_id: 'SP-001', question: 'which serializer?', verdict: 'confirmed', answer: 'csv', method: 'probe', evidence: ['e'], confidence: 0.9, cached: false }
      },
      'vsdd-factory:clerk': okStub,
      '*': THE_AGENT,
    },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(spikeCount, 1)
  const spikeCall = run.calls.find((c) => c.agentType === 'vsdd-factory:spike-runner')
  assert.equal(spikeCall.isolation, 'worktree', 'the spike runner must run in its own worktree')
  assert.match(spikeCall.label, /^spike 1 r1:/)
  assert.match(run.result.summary, /converged/)
})

test('the tier tables: the build-generated override sends ingest stages to the builder tier', () => {
  const prelude = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  assert.match(prelude, /"ingest\/map": "builder"/)
  assert.match(prelude, /"ingest\/analyze": "builder"/)
  assert.match(prelude, /"clerk": \{\s*"model": "sonnet",\s*"effort": "low"/m)
})

test(`the platform agent cap is ${PLATFORM_AGENT_CAP}`, () => {
  assert.equal(PLATFORM_AGENT_CAP, 1000)
})

// ----------------------------------------------------------------- behaviours pipeline.md 2.11 assigns to B5

test('the close relay runs with the agent limit spent by steps (the reserve is the close)', async () => {
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  // A tight but not exhausted cap: the steps spend the budget, the close
  // relay must still run on top of them (relay() has no limit check).
  const run = await runWorkflow('toy-build', {
    args: { request: 'r' },
    agents: { '*': identityStub },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
    maxAgents: 500,
  })
  assert.equal(run.error, null, String(run.error))
  const close = run.calls.find((c) => c.prompt.includes('checkpoint'))
  assert.ok(close, 'the checkpoint relay was skipped')
  // The checkpoint relay is the last agent call of the run: step() refuses
  // before it, never instead of it (relay() has no limit check).
  const last = run.calls[run.calls.length - 1]
  assert.ok(last.prompt.includes('checkpoint'), 'the run ended on a non-clerk call')
})

test('the close relay carries --outcome failed when the run throws', async () => {
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  const run = await runWorkflow('toy-build', {
    args: { request: 'r' },
    agents: { 'S-1.01 · build #1': () => { throw new Error('exploded'); }, '*': okStub },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
  })
  const close = run.calls.find((c) => c.prompt.includes('--outcome failed'))
  assert.ok(close, 'a thrown agent never reached the checkpoint as failed')
})

test('a spike ask restarts the step with the findings header and the finding text', async () => {
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  let asked = 0
  let spikeCalls = 0
  const star = (prompt, opts) => {
    const v = identityStub(prompt, opts)
    if (v && v.step && asked === 0 && !String(opts.label || '').includes('-retry')) {
      asked++
      Object.assign(v, {
        status: 'needs_spike',
        spike_request: { question: 'probe the holdout ledger', why_blocking: 'blocks the review', kind: 'experiment' },
      })
      v.gates = []
      v.head = ''
    }
    return v
  }
  const run = await runWorkflow('toy-build', {
    args: { request: 'r' },
    agents: {
      'vsdd-factory:spike-runner': (prompt, opts) => {
        spikeCalls++
        const v = identityStub(prompt, opts)
        return { ...v, ledger_id: 'SP-009', question: 'probe the holdout ledger', verdict: 'confirmed', answer: 'found it', cached: true }
      },
      '*': star,
    },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(spikeCalls, 1, 'the spike did not run exactly once')
  // The step retries under its own name (gated() renames only on a failed
  // gate): the attempt after the spike carries the findings header and text.
  const restarted = run.calls.filter((c) => c.prompt.includes('Spike findings already obtained'))
  assert.ok(restarted.length >= 1, 'no attempt was restarted with the finding')
  assert.match(restarted[restarted.length - 1].prompt, /probe the holdout ledger/)
})


test('ingest/map runs on the builder tier from the roster override', async () => {
  const prelude = fs.readFileSync(path.join(ROOT, 'workflow-lib', 'prelude.js'), 'utf8')
  const tierMatch = /const TIER = (\{[\s\S]*?\n\});/.exec(prelude)
  assert.ok(tierMatch, 'the generated TIER table was not found')
  const tiers = JSON.parse(tierMatch[1])
  assert.equal(tiers.builder.model, 'sonnet')
  // A second-stage override keeps its tier on retry: gated() passes stage names through.
  const overrideMatch = /const OVERRIDE = (\{[\s\S]*?\n\});/.exec(prelude)
  const overrides = JSON.parse(overrideMatch[1])
  assert.equal(overrides['ingest/map'], 'builder')
  assert.equal(overrides['ingest/analyze'], 'builder')
})

// CATCHUP-R5: the answer relay() dictates for a clerk whose command printed no JSON — the
// schema's empty object with error set — must itself validate against the schema the clerk is
// bound to, for every schema a script relays. The harness validates each clerk answer through
// its validateValue, so an invalid dictation throws inside the run and this test fails.
test('the dictated no-JSON answer is a valid result of every relayed schema', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-relay-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  const file = stampedTempWorkflow(
    dir,
    'relayprobe',
    `const out = {}\n` +
      `out.survey = await relay('survey', 'S-1.01', 'vsdd survey relayprobe --json', S_SURVEY, 'P')\n` +
      `out.close = await relay('close', 'S-1.01', 'vsdd checkpoint relayprobe --run r1 --json', S_CLOSE, 'P')\n` +
      `out.delivery = await relay('deliver', 'S-1.01', 'vsdd story deliver --json', S_DELIVERY, 'P')\n` +
      `out.waveGate = await relay('gate wave', 'W-1', 'vsdd gate wave --json', S_WAVE_GATE, 'P')\n` +
      `return out\n`,
  )
  const run = await runWorkflowFile(file, {
    agents: {
      // The clerk does exactly what the prompt says: it returns the object the prompt embeds.
      'vsdd-factory:clerk': (prompt) => {
        const m = /return (\{.*\}) with "error" set/.exec(prompt)
        assert.ok(m, 'the prompt does not dictate the schema’s empty object')
        return { ...JSON.parse(m[1]), error: 'it printed no JSON' }
      },
    },
  })
  assert.equal(run.error, null, String(run.error))
  for (const name of ['survey', 'close', 'delivery', 'waveGate']) {
    assert.equal(run.result[name].error, 'it printed no JSON', `${name}: the dictated answer was not returned`)
  }
})

// SL1-51: gated() passes o.stage into step() on every attempt, so a retried gated step whose
// "<workflow>/<stage>" the roster's OVERRIDE table lists keeps its override tier. If the stage
// passthrough is dropped, the retry resolves 'ingest/map-retry1' and falls back to the agent's
// own tier, which this test catches through the model the harness recorded.
test('a retried gated step keeps its stage and its override tier', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-gated-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  const file = stampedTempWorkflow(
    dir,
    'gatedprobe',
    `RUN.wf = 'ingest'\n` +
      `const r = await gated('product-owner', 'map', 'S-1.01', 'Map it.', 'green', { method: 'tdd' })\n` +
      `return { status: r.status, head: r.head }\n`,
  )
  let attempt = 0
  const run = await runWorkflowFile(file, {
    agents: {
      '*': (prompt, opts) => {
        attempt++
        const v = identityStub(prompt, opts)
        if (attempt === 1) v.gates = [] // the first attempt returns no gate result, forcing the retry
        return v
      },
    },
  })
  assert.equal(run.error, null, String(run.error))
  const stepCalls = run.calls.filter((c) => /· map(-retry1)? #/.test(c.label))
  assert.equal(stepCalls.length, 2, `the gated step did not retry: ${run.calls.map((c) => c.label)}`)
  assert.match(stepCalls[1].label, /map-retry1/, 'the second attempt is not a retry')
  assert.equal(stepCalls[0].model, 'sonnet', 'the first attempt missed the override tier')
  assert.equal(stepCalls[1].model, 'sonnet', 'the retry lost the override tier: gated() did not pass the stage through')
})

test('harness realm: log() records, budget() charges agent() and throws past the total, pipeline drops a throwing stage to null, workflow() rethrows a child error and nests once', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-realm-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))

  const write = (name, body) => {
    const file = path.join(dir, `${name}.js`)
    fs.writeFileSync(file, `export const meta = {\n  name: '${name}',\n  phases: [],\n}\n${body}`)
    return file
  }

  // log() lands in run.logs (packaging.md 2.6: run carries logs).
  fs.writeFileSync(path.join(dir, 'logger.js'), `export const meta = {\n  name: 'logger',\n  phases: [],\n}\nlog('hello')\nlog('again')\nreturn 'logged'\n`)
  const loggerRun = await runWorkflowFile(path.join(dir, 'logger.js'))
  assert.deepEqual(loggerRun.logs, ['hello', 'again'])

  // budget: agent() throws once spent passes total; remaining() falls with spending.
  fs.writeFileSync(
    path.join(dir, 'spender.js'),
    `export const meta = {\n  name: 'spender',\n  phases: [],\n}\n` +
    `const out = { remaining: budget.remaining(), err: null }\n` +
    `try {\n  await agent('one', { agentType: 'vsdd-factory:implementer' })\n  await agent('two', { agentType: 'vsdd-factory:implementer' })\n} catch (e) { out.err = String(e.message) }\n` +
    `out.final = budget.remaining()\nout.spent = budget.spent()\nreturn out\n`,
  )
  const spenderRun = await runWorkflowFile(path.join(dir, 'spender.js'), {
    budget: { total: 1 },
    agents: { 'vsdd-factory:implementer': 'did it' },
  })
  assert.equal(spenderRun.error, null)
  assert.equal(spenderRun.result.remaining, 1) // Infinity is not expected: a total is set
  assert.match(spenderRun.result.err, /token budget/)
  assert.equal(spenderRun.result.final, 0)

  // budget.remaining() without a total is Infinity.
  fs.writeFileSync(path.join(dir, 'noop.js'), `export const meta = {\n  name: 'noop',\n  phases: [],\n}\nreturn budget.remaining()\n`)
  const noopRun = await runWorkflowFile(path.join(dir, 'noop.js'))
  assert.equal(noopRun.result, Infinity)

  // pipeline: a thrown stage drops that item to null and skips the rest.
  fs.writeFileSync(
    path.join(dir, 'piper.js'),
    `export const meta = {\n  name: 'piper',\n  phases: [],\n}\n` +
    `return pipeline([1, 2, 3], (x) => x + 1, (x, item) => { if (item === 2) throw new Error('boom'); return x * 10 })\n`,
  )
  const piperRun = await runWorkflowFile(path.join(dir, 'piper.js'))
  assert.equal(piperRun.error, null)
  assert.deepEqual(piperRun.result, [20, null, 40]) // item 2 threw; 1->2->20, 3->4->40

  // parallel: a synchronously throwing thunk becomes null and never rejects.
  fs.writeFileSync(
    path.join(dir, 'par.js'),
    `export const meta = {\n  name: 'par',\n  phases: [],\n}\n` +
    `return parallel([() => 1, () => { throw new Error('sync boom'); }, 7])\n`,
  )
  const parRun = await runWorkflowFile(path.join(dir, 'par.js'))
  assert.equal(parRun.error, null)
  assert.deepEqual(parRun.result, [1, null, 7])

  // workflow(): the child's return value reaches the parent unchanged; a child
  // that throws rejects the parent; a grandchild is refused.
  fs.writeFileSync(path.join(dir, 'child.js'), `export const meta = {\n  name: 'child',\n  phases: [],\n}\nreturn { paid: 'yes', agents: 0 }\n`)
  const childOk = await runWorkflowFile(path.join(dir, 'child.js'))
  assert.deepEqual({ ...childOk.result }, { paid: 'yes', agents: 0 }) // spread: a vm-realm object has another prototype

  fs.writeFileSync(path.join(dir, 'caller-ok.js'), `export const meta = {\n  name: 'caller-ok',\n  phases: [],\n}\nreturn workflow('child', {})\n`)
  const parentOfChild = await runWorkflowFile(path.join(dir, 'caller-ok.js'), {
    workflows: { child: path.join(dir, 'child.js') },
  })
  assert.equal(parentOfChild.error, null)
  assert.deepEqual({ ...parentOfChild.result }, { paid: 'yes', agents: 0 })

  fs.writeFileSync(path.join(dir, 'boomer.js'), `export const meta = {\n  name: 'boomer',\n  phases: [],\n}\nthrow new Error('child boom')\n`)
  fs.writeFileSync(path.join(dir, 'caller-boom.js'), `export const meta = {\n  name: 'caller-boom',\n  phases: [],\n}\ntry {\n  await workflow('boomer', {})\n  return 'did not throw'\n} catch (e) {\n  return 'caught: ' + e.message\n}\n`)
  const parentOfBoom = await runWorkflowFile(path.join(dir, 'caller-boom.js'), {
    workflows: { boomer: path.join(dir, 'boomer.js') },
  })
  assert.equal(parentOfBoom.error, null)
  assert.equal(parentOfBoom.result, 'caught: child boom')

  fs.writeFileSync(
    path.join(dir, 'grandcaller.js'),
    `export const meta = {\n  name: 'grandcaller',\n  phases: [],\n}\n` +
    `try {\n  await workflow('child', {})\n  return 'no nesting error'\n} catch (e) {\n  return 'nesting refused: ' + e.message\n}\n`,
  )
  const grand = await runWorkflowFile(path.join(dir, 'grandcaller.js'), {
    depth: 1,
    workflows: { child: path.join(dir, 'child.js') },
  })
  assert.match(grand.result, /nesting refused/)

  // a workflow() call is not an agent: the child's calls spend the shared counter.
  fs.writeFileSync(path.join(dir, 'counter.js'), `export const meta = {\n  name: 'counter',\n  phases: [],\n}\nawait agent('a', { agentType: 'vsdd-factory:implementer' })\nreturn 'done'\n`)
  fs.writeFileSync(path.join(dir, 'parent-counter.js'), `export const meta = {\n  name: 'parent-counter',\n  phases: [],\n}\nawait workflow('counter', {})\nreturn 'done'\n`)
  const counted = await runWorkflowFile(path.join(dir, 'parent-counter.js'), {
    workflows: { counter: path.join(dir, 'counter.js') },
    agents: { 'vsdd-factory:implementer': 'hi' },
  })
  assert.equal(counted.agentsUsed, 1) // the child's one agent; the workflow() call itself is free
})

test('validateValue checks enum for every type, and checkSchemaShape refuses a required ghost', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-valid-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  fs.writeFileSync(
    path.join(dir, 'enumcheck.js'),
    `export const meta = {\n  name: 'enumcheck',\n  phases: [],\n}\n` +
    `const problems = []\n` +
    `const schema = { type: 'object', properties: { status: { type: 'string', enum: ['done', 'failed'] } }, required: ['status'] }\n` +
    `try { await agent('x', { agentType: 'vsdd-factory:implementer', schema }) } catch (e) { problems.push(String(e.message)) }\n` +
    `return problems\n`,
  )
  const run = await runWorkflowFile(path.join(dir, 'enumcheck.js'), {
    agents: { 'vsdd-factory:implementer': { status: 'bogus' } },
  })
  assert.equal(run.error, null)
  assert.equal(run.result.length, 1, 'an enum-violating result was accepted')
  assert.match(run.result[0], /not one of/)
})

test('every workflow() target a toy names exists on disk and in the roster', () => {
  const roster = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
  const workflowsSection = /\[workflows\][\s\S]*?(?=\n\[)/.exec(roster)
  assert.ok(workflowsSection, 'the roster has no [workflows] table')
  const named = [...workflowsSection[0].matchAll(/^(\S+)\s*=/gm)].map((m) => m[1])
  assert.ok(named.length > 0)
  for (const file of workflowFiles()) {
    const meta = readMeta(fs.readFileSync(file, 'utf8'))
    assert.ok(
      named.includes(meta.name) || meta.name.startsWith('toy-'),
      `${file}: workflow ${meta.name} is not in the roster's [workflows]`,
    )
  }
})

// ----------------------------------------------------------------- u0: the profile

test('u0. the universal profile: an export steers its run; a run that stops at its survey names the export it lacks', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-profile-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))

  // A temporary scenario module and its stamped workflow: the export's args reach the run.
  fs.writeFileSync(
    path.join(dir, 'prof-run_scenario.mjs'),
    `export const UNIVERSAL = { args: { request: 'steered' }, text: 'steered' }\n`,
  )
  const file = stampedTempWorkflow(
    dir,
    'prof-run',
    `const a = parseArgs(args, 'request')\nreturn { requested: a.request || '(none)', story: a.story || '' }\n`,
  )
  assert.equal(await universalProfile(file).then((p) => p.args.request), 'steered')
  const run = await runWorkflowFile(file, { args: (await universalProfile(file)).args })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.requested, 'steered')

  // No scenario module: the story default. A module with no export either: still the default (5.1).
  const plain = stampedTempWorkflow(dir, 'prof-plain', `return { requested: a.request || '(none)' }\n`)
  assert.equal(await universalProfile(plain).then((p) => p.args.story), 'S-1.01')
  fs.writeFileSync(path.join(dir, 'prof-plain_scenario.mjs'), `export const somethingElse = 1\n`)
  assert.equal(
    await universalProfile(plain).then((p) => p.args.story),
    'S-1.01',
    'a scenario module with no UNIVERSAL export takes the default',
  )

  // A scenario module that throws on import: the profile throws, naming the module (5.1).
  fs.writeFileSync(path.join(dir, 'prof-boom_scenario.mjs'), `throw new Error('the scenario module exploded')\n`)
  const boom = stampedTempWorkflow(dir, 'prof-boom', `return 1\n`)
  await assert.rejects(() => universalProfile(boom), /prof-boom_scenario\.mjs: the scenario module could not be imported/)

  // A declared free-text argument is surfaced for u11's by-profile check (RW P1).
  fs.writeFileSync(path.join(dir, 'prof-free_scenario.mjs'), `export const UNIVERSAL = { args: {}, text: '', free: 'question' }\n`)
  const freeProfile = await universalProfile(stampedTempWorkflow(dir, 'prof-free', `return 1\n`))
  assert.equal(freeProfile.free, 'question', 'the profile lost the declared free-text argument')

  // The profile's survey and free are consumed through seedFor and argsFor (WR-prelude-1): a
  // temporary profile whose survey adds a unit to the common answer and whose free argument
  // carries the run's free text. A break of either helper — the seed ignoring the profile's
  // survey, the argument builder ignoring the profile's free — must fail here.
  fs.writeFileSync(
    path.join(dir, 'prof-steer_scenario.mjs'),
    `export const UNIVERSAL = { args: {}, free: 'request', survey: (s) => ({ ...s, units: s.units.concat(${JSON.stringify(storyUnit('S-STEERED'))}) }) }\n`,
  )
  const steerFile = stampedTempWorkflow(
    dir,
    'prof-steer',
    `const s = await relay('survey', 'S-1.01', 'vsdd survey story --subject S-1.01 --request-uri ' + enc(args.request || '') + ' --json', S_SURVEY, 'P')\n` +
      `return { units: (s.units || []).map((u) => u.id) }\n`,
  )
  const steerProfile = await universalProfile(steerFile)
  assert.equal(steerProfile.free, 'request', 'the steering profile lost its free argument')
  surveyState = seedFor(steerFile, steerProfile)
  const steerText = "fix (the) parser's *bug*! $ ` \\ & | <> ; drop \"last\" row"
  const steerRun = await runWorkflowFile(steerFile, {
    args: argsFor(steerFile, steerProfile, steerText),
    agents: { '*': identityStub },
  })
  assert.equal(steerRun.error, null, String(steerRun.error))
  assert.ok(
    steerRun.result.units.includes('S-STEERED'),
    `the profile's survey addition did not reach the run: ${JSON.stringify(steerRun.result.units)}`,
  )
  const steerCall = steerRun.calls.find((c) => c.agentType === 'vsdd-factory:clerk' && c.prompt.includes('vsdd survey'))
  assert.ok(steerCall, 'no survey call in the steering run')
  const steerToken = /--request-uri (\S+)/.exec(steerCall.prompt.split('\n').pop())
  assert.ok(steerToken, `the free text did not ride the request argument: ${steerCall.prompt.split('\n').pop()}`)
  assert.equal(
    decodeURIComponent(steerToken[1]),
    steerText,
    `the free text did not ride it percent-encoded: ${steerToken[1]}`,
  )
  surveyState = { units: [], config: surveyConfig() }

  // A run that stops at its survey fails test 6 with the message that names the file and the export.
  stampedTempWorkflow(
    dir,
    'prof-survey',
    `const s = await relay('survey', 'S-1.01', 'vsdd survey story --subject S-1.01 --json', S_SURVEY, 'P')\nreturn { ok: s.ok }\n`,
  )
  const surveyed = await runWorkflowFile(path.join(dir, 'prof-survey.js'), { agents: { '*': identityStub } })
  assert.equal(surveyed.error, null, String(surveyed.error))
  const onlyClerk = surveyed.calls.every((c) => c.agentType === 'vsdd-factory:clerk')
  assert.ok(onlyClerk, 'the survey-and-stop run dispatched a step')
  // Test 6's loud path for such a run names the file and the export it lacks.
  const message = noExportMessage(path.join(dir, 'prof-survey.js'))
  assert.match(message, /export UNIVERSAL from tests\/workflows\/prof-survey_scenario\.mjs$/)

  // The harness's own helpers: the wall rows are the tie (b3).
  assert.ok(HOLDERS.includes('vsdd-factory:product-owner'), 'the product-owner may read holdout')
  assert.ok(!HOLDERS.includes('vsdd-factory:implementer'), 'the implementer is denied holdout')
  // stampedTempWorkflow refuses a name outside [a-z][a-z0-9-]* (5.3).
  assert.throws(() => stampedTempWorkflow(dir, '../x', ''), /refuses the name/)
})

// ----------------------------------------------------------------- the dictated vsdd lines

// WR-story-rest-F1-1: a project directory that holds a space, a single quote and an accented letter
// reaches every dictated command as ONE POSIX shell word. The splitter below is the POSIX word
// reader the assertion leans on; it is held against three hand rows before it sees a recorded call.
const AWKWARD_DIR = "/prôjéct's filé sét"

const tokenisePosixWords = (line) => {
  const words = []
  let word = ''
  let quote = null
  let started = false
  for (let i = 0; i < line.length; i++) {
    const c = line[i]
    if (quote === "'") {
      if (c === "'") quote = null
      else word += c
    } else if (quote === '"') {
      if (c === '"') quote = null
      else if (c === '\\' && '"\\$`'.includes(line[i + 1])) word += line[++i]
      else word += c
    } else if (c === "'" || c === '"') {
      quote = c
      started = true
    } else if (c === '\\') {
      word += line[i + 1] ?? ''
      i++
      started = true
    } else if (/[ \t]/.test(c)) {
      if (started) {
        words.push(word)
        word = ''
        started = false
      }
    } else {
      word += c
      started = true
    }
  }
  if (quote !== null) throw new Error(`unbalanced quote in ${JSON.stringify(line)}`)
  if (started) words.push(word)
  return words
}

test('the dictated vsdd lines: a project directory with a space, a single quote and an accented letter survives every command as one word', async () => {
  // Hand rows first: a bare path, a quoted path with a space and an accent, and the close,
  // escape, reopen form shellWord produces for a path that itself holds a single quote.
  assert.deepEqual(
    tokenisePosixWords('vsdd -C /plain/dir status --json'),
    ['vsdd', '-C', '/plain/dir', 'status', '--json'],
  )
  assert.deepEqual(
    tokenisePosixWords("vsdd -C '/a b/caféproj' story deliver --wait 540 --json"),
    ['vsdd', '-C', '/a b/caféproj', 'story', 'deliver', '--wait', '540', '--json'],
  )
  assert.deepEqual(tokenisePosixWords("vsdd -C '/it'\\''s here' x --json"), ['vsdd', '-C', "/it's here", 'x', '--json'])

  // Every line of every recorded prompt that holds `vsdd -C ` is held to the same assertion,
  // whatever its kind: the second word is -C and the third is the run's own directory, whole. The
  // kind stays only as the counter's key: a clerk's relayed command (relay), the spike runner's
  // line (spike), a brief's closing line (closing), or a script's own task text (task — story.js's
  // fix task dictates the green run there). No script is exempt: a task-text line that cannot take
  // the quoted form must not be dictated at all.
  const dictatedForms = (call) => {
    const out = []
    String(call.prompt).split('\n').forEach((line, i) => {
      const at = line.indexOf('vsdd -C ')
      if (at < 0) return
      const kind = call.agentType === 'vsdd-factory:clerk'
        ? 'relay'
        : call.agentType === 'vsdd-factory:spike-runner'
          ? 'spike'
          : line.includes('Finish by running') ? 'closing' : 'task'
      out.push({ line: line.slice(at), row: i + 1, kind })
    })
    return out
  }
  const seen = { closing: 0, relay: 0, spike: 0, task: 0 }
  let storyTasks = 0
  let awkwardRuns = 0
  const check = (file, run) => {
    // The expectation is the run's own directory: the prelude announces it to every step
    // ("Project directory: X."), so the assertion holds each dictated line to what the run had.
    const announced = run.calls.map((c) => /^Project directory: (.*)\.$/m.exec(String(c.prompt))).find(Boolean)
    assert.ok(announced, `${file}: no step prompt names the project directory`)
    const dir = announced[1]
    // An empty directory is degenerate (POSIX has no empty word; the prelude dictates the same
    // bytes it always did): there is nothing for the word test to hold, so the run is skipped.
    if (dir === '') return dir
    for (const call of run.calls) {
      for (const { line, row, kind } of dictatedForms(call)) {
        const where = `${file} · ${call.label} · line ${row}`
        const words = tokenisePosixWords(line)
        assert.equal(words[1], '-C', `${where}: the second word is not -C`)
        assert.equal(
          words[2],
          dir,
          `${where}: the directory did not survive the shell as one word in ${JSON.stringify(line)}`,
        )
        seen[kind]++
        if (kind === 'task' && path.basename(file) === 'story.js') storyTasks++
      }
    }
    return dir
  }
  // The survey answer's directory is the only one a run gets: an answer that carries the key is a
  // survey (no relayed schema has one), so every run here is seeded with the awkward directory.
  const awkward = (stub) => async (prompt, opts) => {
    const answer = await stub(prompt, opts)
    if (answer && typeof answer === 'object' && 'project_dir' in answer) answer.project_dir = AWKWARD_DIR
    return answer
  }
  for (const file of workflowFiles()) {
    const profile = await profileOf(file)
    if (path.basename(file) === 'story.js') {
      // The story run must reach its fix task: a script's own task text dictates a `vsdd -C ` line
      // only there (the green run the fix task commands), and the storyTask assertion below holds
      // it. One acceptance criterion and no tests step walk the identity stub's green answers down
      // survey → implement → review → the uncovered criterion's finding (owner test-writer) → the
      // test-writer's fix task; the stub's green gate answers every step but that fix's own red
      // one, whose recorded line the assertions then hold whatever the step's outcome.
      surveyState = { ...commonAnswer(), units: [storyUnit('S-1.01', { tests_agent: '', acs: ['AC-1'] })] }
    } else surveyState = isShipped(file) ? seedFor(file, profile) : { units: [], config: surveyConfig(), limits: {} }
    const run = await runWorkflow(path.basename(file, '.js'), {
      directory: path.dirname(file),
      args: { ...profile.args, project_dir: AWKWARD_DIR },
      agents: { '*': awkward(identityStub) },
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
      maxAgents: 80,
    })
    assert.equal(run.error, null, `${file}: ${run.error}`)
    if (check(file, run) === AWKWARD_DIR) awkwardRuns++
  }
  // The spike lines, driven the way test 5 drives them: toy-build's build step asks for a spike.
  surveyState = { units: [], config: surveyConfig(), limits: {} }
  const spiked = await runWorkflow('toy-build', {
    args: { request: 'r', project_dir: AWKWARD_DIR },
    agents: {
      '*': awkward((prompt, opts) => {
        const base = identityStub(prompt, opts)
        if (base && base.step && (opts.label || '').includes('· build')) {
          Object.assign(base, {
            status: 'needs_spike',
            summary: 'spike line test',
            spike_request: { question: 'why is the sky blue?', why_blocking: 'blocks the build', kind: 'experiment' },
          })
          base.gates = []
          base.head = ''
        }
        return base
      }),
      'vsdd-factory:spike-runner': (p, o) => alternate(o.schema),
    },
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
    maxAgents: 80,
  })
  assert.equal(spiked.error, null, String(spiked.error))
  if (check('toy-build (spiked)', spiked) === AWKWARD_DIR) awkwardRuns++
  // The awkward directory really reached at least one run, and every dictated form was
  // exercised, so a dropped helper cannot pass unseen. The story script's own task text must
  // have dictated the fix task's green run: the form cannot fall silent again.
  assert.ok(awkwardRuns >= 1, `the awkward directory reached no run (saw ${JSON.stringify(seen)})`)
  assert.ok(seen.relay >= 1, `no relayed command was dictated (saw ${JSON.stringify(seen)})`)
  assert.ok(seen.closing >= 1, `no brief closing line was dictated (saw ${JSON.stringify(seen)})`)
  assert.ok(seen.spike >= 1, `no spike line was dictated (saw ${JSON.stringify(seen)})`)
  assert.ok(storyTasks >= 1, `the story script's runs dictated no fix-task green run (saw ${JSON.stringify(seen)})`)
  surveyState = { units: [], config: surveyConfig() }
})

// --- the origin universal tests (O-SCRIPT; plan widen/wave-4/origin-report.md 3.5) ---
// u14: the first argument of a workflow() call is a quoted literal naming a
// roster workflow of this plugin, and the name `workflow` stands nowhere else
// in code but as a property or an object key. u15: at a refused survey the
// run ends blocked, with the error's head and the survey's next.
import { PREFIX, rosterWorkflows, workflowCalls, refusedRun } from './origin_report_checks.mjs'

test('u14. workflow() names a roster workflow by a string literal (O-SCRIPT)', () => {
  const roster = rosterWorkflows()
  const shipped = workflowFiles().filter(isShipped)
  assert.ok(shipped.length >= 1, 'the tree ships no workflow script')
  for (const file of shipped) {
    const found = workflowCalls(fs.readFileSync(file, 'utf8'), roster, PREFIX)
    assert.deepEqual(found.problems, [], `${file}: ${JSON.stringify(found.problems)}`)
    assert.ok(found.calls.length >= 1, `${file}: no workflow() call by a string literal`)
  }
})

test('u15. a refused survey ends the run blocked (O-SCRIPT)', async () => {
  const shipped = workflowFiles().filter(isShipped)
  assert.ok(shipped.length >= 1, 'the tree ships no workflow script')
  for (const file of shipped) {
    const profile = await profileOf(file)
    const problems = await refusedRun(file, profile.args)
    assert.deepEqual(problems, [], `${file}: ${JSON.stringify(problems)}`)
  }
})


// u16 (ORCH-765): a run that ends partial or blocked ends its summary with one sentence
// that names the next step the result's `next` already holds and says to read no record
// of the run; a done end carries no sentence. One case a script, over the shipped set:
// the same minimal run twice, once closed by a checkpoint that answers partial with the
// script's own command as the next, once closed done. multi keeps its own word for the
// close (D10): its partial case is driven by a story child that ends needs_human, so the
// script's own word is partial and the close names the command.
const CLOSE_SENTENCE = (name) => `The run stopped before its end: run /vsdd-factory:${name} again; read no record of the run.`
const U16_CHILD_BODY =
  "RUN.wf = 'u16-child'\n" +
  "const a = parseArgs(args, 'story', [])\n" +
  "const sid = safe(a.story)\n" +
  "return { workflow: 'story', subject: sid, status: 'needs_human', summary: 'a decision opens', pr: '', merged_sha: '', deferred: [], agents: 1, spikes: 0, counts: { agents: 1, spikes: 0 } }\n"
test('u16. a partial or blocked end names its next step and says to read no record of the run; a done end does not', async (t) => {
  const shipped = workflowFiles().filter(isShipped)
  assert.ok(shipped.length >= 1, 'the tree ships no workflow script')
  const childDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-u16-'))
  t.after(() => fs.rmSync(childDir, { recursive: true, force: true }))
  const needsHumanChild = stampedTempWorkflow(childDir, 'u16-child', U16_CHILD_BODY)
  for (const file of shipped) {
    const name = path.basename(file, '.js')
    const profile = await profileOf(file)
    const seed = () => (isShipped(file) ? seedFor(file, profile) : { units: [], config: surveyConfig(), limits: {} })
    const args = { project_dir: '/proj', plugin_root: '/plugin', ...(profile.args || {}) }
    // The clerk answers every relay as okStub does, but the checkpoint is told `status`
    // and `next`: the word and the next step the run's result carries.
    const agents = (status, next) => ({
      '*': okStub,
      // The spike runner answers a refused finding, so spike's own word is blocked
      // (its close does not move the finding's status, D2); the other scripts have
      // no spike runner and take the stub's schema answer alone.
      'vsdd-factory:spike-runner': (prompt, opts) => {
        const v = okStub(prompt, opts)
        if (v && typeof v === 'object' && 'verdict' in v) {
          return status === 'done'
            ? { ...v, verdict: 'confirmed', answer: 'it holds', cached: true, ledger_id: 'SP-009' }
            : { ...v, verdict: 'refused', answer: 'no_asker: nobody', cached: false }
        }
        return v
      },
      'vsdd-factory:clerk': (prompt, opts) => {
        const v = okStub(prompt, opts)
        if (/ checkpoint /.test(prompt)) return { ...v, ok: true, error: '', status, progress: true, decisions: [], next }
        return v
      },
    })
    const partialChildren = name === 'multi' ? { 'vsdd-factory:story': needsHumanChild } : {}
    const shared = {
      directory: path.dirname(file),
      args,
      workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js'), ...(profile.children || {}) },
    }
    surveyState = seed()
    const partial = await runWorkflow(name, {
      ...shared, workflows: { ...shared.workflows, ...partialChildren },
      agents: agents('partial', { kind: 'workflow', command: name }),
    })
    assert.equal(partial.error, null, `${name}: ${String(partial.error)}`)
    assert.ok(partial.result.status === 'partial' || partial.result.status === 'blocked', `${name}: ${partial.result.summary}`)
    // co-final-product-270-r3-C1-2: where the script's own summary already ends with its
    // run-again sentence for the same command (multi's partial end), that sentence stays
    // word for word and the remark that no record is read joins it; otherwise the sentence
    // is appended whole. Old assertion: CLOSE_SENTENCE alone.
    assert.ok(
      partial.result.summary.endsWith(CLOSE_SENTENCE(name)) ||
      partial.result.summary.endsWith(`Run /vsdd-factory:${name} again. Read no record of the run.`),
      `${name}: the partial end's summary does not end with the next-step sentence: ${JSON.stringify(partial.result.summary)}`,
    )
    assert.ok(partial.result.summary.length <= 600, `${name}: the summary grew past the result's cap`)
    surveyState = seed()
    const done = await runWorkflow(name, { ...shared, agents: agents('done', { kind: '' }) })
    assert.equal(done.error, null, `${name}: ${String(done.error)}`)
    assert.equal(done.result.status, 'done', `${name}: ${done.result.summary}`)
    assert.ok(
      !done.result.summary.includes('read no record of the run'),
      `${name}: the done end carries the stopped sentence: ${JSON.stringify(done.result.summary)}`,
    )
  }
})

// u17 (ORCH-765, the close's other return): a close that refuses twice with an error
// blocks the run through end's early return, and that return stood before the one
// withStoppedWords call the first round built — so a blocked end whose next names a
// workflow carried no sentence. Driven here on multi, whose close-refused branch the
// finding was played on.
test('u17. the close-refused blocked end names its next step too (ORCH-765)', async () => {
  surveyState = { units: [], config: surveyConfig() }
  const agents = {
    '*': okStub,
    'vsdd-factory:clerk': (prompt, opts) => {
      const v = okStub(prompt, opts)
      if (/ survey multi /.test(prompt)) {
        return { ...v, ok: true, error: '', run_id: 'r1', workflow: 'multi', next: { kind: 'workflow', command: 'multi', args: {} } }
      }
      if (/ checkpoint /.test(prompt)) {
        // The refusal the finding was played with: the run lock holds a write of
        // another run, answered twice with no status, so end returns blocked early.
        return { ...v, ok: false, error: 'the run lock holds a write of another run', status: '', progress: false, decisions: [], next: { kind: '' } }
      }
      return v
    },
  }
  const run = await runWorkflow('multi', {
    directory: path.join(PLUGIN, 'workflows'),
    args: { project_dir: '/proj', plugin_root: '/plugin' },
    agents,
    workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
    maxAgents: 80,
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'blocked', run.result.summary)
  assert.ok(
    run.result.summary.includes('the run lock holds a write of another run'),
    `the refusal's own line is lost: ${JSON.stringify(run.result.summary)}`,
  )
  assert.ok(
    run.result.summary.endsWith(CLOSE_SENTENCE('multi')),
    `the close-refused blocked end carries no next-step sentence: ${JSON.stringify(run.result.summary)}`,
  )
})

// u18 (ORCH-685, the ingest sighting): the coverage relay's reader reads
// metrics.uncited, share and threshold, which the generated S_GATE does not require,
// so a clerk that drops metrics ended a real ingest with 'gate ingest answered no
// usable metrics.uncited' and no second ask. A coverage answer that carries no
// uncited list is asked once more under the same step name with a schema that
// requires metrics.uncited — the relay's own retry making three asks in all — and
// the gap round works from the second answer's list.
const GATE_INGEST_CALLS = (run) => (run.calls || [])
  .filter((c) => c.agentType === 'vsdd-factory:clerk' && (c.prompt || '').split('\n').pop().includes('gate ingest'))

test('u18. the ingest coverage relay asks once more for a lost metrics.uncited (ORCH-685)', async () => {
  // Lost once: the second answer's uncited list is what the round works from, and
  // the run goes on to the review and its close.
  const lostOnce = await runIngest({
    gates: [
      { passed: false, metrics: {} },
      { passed: true, sha: 'h0', evidence: 'e', failures: [], metrics: { share: 1.0, threshold: 0.8, uncited: [], uncited_total: 0, baseline: { parts: {} } } },
    ],
  })
  assert.equal(lostOnce.error, null, String(lostOnce.error))
  assert.deepEqual(lostOnce.problems, [], `${lostOnce.problems.join('; ')}`)
  assert.equal(GATE_INGEST_CALLS(lostOnce).length, 2, 'the coverage gate was asked once and then once more')
  assert.equal(lostOnce.result.coverage.share, 1.0, 'the round did not work from the second answer')
  assert.equal(lostOnce.result.status, 'needs_human', lostOnce.result.summary)

  // Lost for ever: three asks in all (the gate's schema, the uncited schema, the
  // relay's own retry), and the run ends on the relay's own lost-key error. The
  // close echoes the blocked word, so the end keeps it (the checkpoint's word is
  // the run's) and names the next step in its last sentence.
  const lostForever = await runIngest({
    gates: [{ passed: false, metrics: {} }],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: 'workflow', command: 'ingest', args: {} } }],
  })
  assert.equal(lostForever.error, null, String(lostForever.error))
  assert.equal(GATE_INGEST_CALLS(lostForever).length, 3, 'three asks in all')
  assert.equal(lostForever.result.status, 'blocked', lostForever.result.summary)
  assert.match(lostForever.result.summary, /The clerk's relay lost metrics\.uncited\./)
})
