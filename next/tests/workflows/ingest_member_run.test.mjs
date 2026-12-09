// The member's own ingest run's prompts (the round co-final-product-298's
// (N3), ORCH-1474): the script's opening names the member of the run — the
// codebase is that member's folder, the prompts' scope stands as a single
// project's does, the modules are its files alone and the run's analysis
// files are named apart from the hub-level map's by the script's own hand
// (inventory-<member>.md, module-<member>.<slug>.md, synthesis-<member>.md,
// security-<member>.md), so no file of another member's analysis and none
// of the hub's first map is rewritten. A hub-level run's prompts are byte
// for byte the base's; a single project's stand untouched. And the heal's
// answer (ORCH-1600): the survey's healed answer ends the script before any
// agent starts, on the survey's next and with the sentence. Run:
//   node --test tests/workflows/ingest_member_run.test.mjs
// The stand-in harness is tests/workflows/ingest_scenario.mjs (round 270's,
// imported, never edited).

import test from 'node:test'
import assert from 'node:assert/strict'
import { runIngest, SCENARIOS } from './ingest_scenario.mjs'

const PROMPT_OF = (run, name) => (run.calls || [])
  .find((c) => (c.label || '').includes(` · ${name} `))?.prompt || ''

const MEMBERS = [{ name: 'api', path: 'repos/api' }, { name: 'web', path: 'repos/web' }]
const DIRPATH = '/proj/.factory/analysis/codebase'

// The base's opening of the map prompt, byte for byte, as the base's script
// built it for these two members — the Scope line reads `codebase` in every
// run (C1-1: the member's folder is given by `Codebase root:` and the
// member sentence, never by the Scope line).
const HUB_OPEN = 'Codebase root: /proj. Scope: codebase. Analysis directory: /proj/.factory/analysis/codebase. '
const MEMBER_OPEN = 'Codebase root: /proj/repos/api. Scope: codebase. Analysis directory: /proj/.factory/analysis/codebase. '
const HUB_SENTENCE = 'The project is a hub of 2 members (repos/api (api), repos/web (web)): every source file you cite is cited as <member path>/<file> - the member\'s directory under the project root, then the file\'s path inside it. '

// The real healed answer, captured from `vsdd survey ingest` in the death
// world (the round's test_the_survey_heals_the_half_closed_hub builds it):
// the heal ran, no run was opened, the sentence names the members, and the
// hub's route stands at multi's synthesize stage.
const HEALED_ANSWER = {
  ok: false,
  error: 'the members api, web are baselined by the records this run took',
  run_id: '',
  next: { kind: 'workflow', command: 'multi', args: { stage: 'synthesize' } },
}

const analysisPathsOf = (run) => {
  const found = new Set()
  for (const call of (run.calls || [])) {
    for (const m of (call.prompt || '').matchAll(/\/proj\/\.factory\/analysis\/codebase\/[A-Za-z0-9.-]+\.md/g)) {
      found.add(m[0])
    }
  }
  return found
}

// (K3): every `*.md` name a prompt gives, bare or absolute — the bare
// names the analysis paths' own matcher lets past it. A token holding the
// prose wildcard `<slug>` is the script's sentence about its own mark, not
// a file it names; a path with an inner slash (`methods/architecture.md`)
// names a page of the design, no file of the run's analysis.
const MD_TOKEN = /[A-Za-z0-9][A-Za-z0-9_.<>-]*(?:\/[A-Za-z0-9_.<>-]+)*\.md/g
const analysisNamesOf = (run) => {
  const found = new Set()
  for (const call of (run.calls || [])) {
    const prompt = call.prompt || ''
    for (const m of prompt.matchAll(MD_TOKEN)) {
      let token = m[0]
      const at = m.index || 0
      if (at > 0 && prompt[at - 1] === '/') token = `/${token}`
      if (token.includes('<')) continue
      if (token.includes('/') && !token.startsWith(`${DIRPATH}/`)) continue
      found.add(token)
    }
  }
  return found
}

test('open::member: the member run is told its member', async () => {
  const run = await runIngest({
    ...SCENARIOS.clean,
    frame: { mode: 'project', source: '', inventory: [], repo: 'api', members: MEMBERS },
  })
  const map = PROMPT_OF(run, 'map')
  assert.ok(map, 'the map step ran')
  assert.ok(map.includes(MEMBER_OPEN), map.slice(0, 240))
  assert.ok(map.includes(`The map's inventory is written to ${DIRPATH}/inventory-api.md.`),
    map.slice(0, 600))
  assert.ok(map.includes('This run\'s member is api (repos/api under the project root): '
    + 'the codebase is that member\'s folder alone'), map.slice(0, 400))
  assert.ok(map.includes(`module-api.<slug>.md`), map.slice(0, 700))
  assert.ok(!map.includes(HUB_SENTENCE), 'the hub-level sentence is not the member run\'s')
  // every prompt of the run is the member's: the root is named throughout
  const synthesis = PROMPT_OF(run, 'synthesis')
  if (synthesis) assert.ok(synthesis.includes('Codebase root: /proj/repos/api. '))
})

test('open::member: the member files are named apart, by the script', async () => {
  const run = await runIngest({
    ...SCENARIOS.clean,
    frame: { mode: 'project', source: '', inventory: [], repo: 'api', members: MEMBERS },
  })
  // The map's inventory and the contracts row's inventory read the member's
  // file; synthesis and security name the member's files; the chain's
  // analysis file is the script's own mark over the module's slug.
  const contracts = PROMPT_OF(run, 'contracts')
  assert.ok(contracts.includes(`Inventory: ${DIRPATH}/inventory-api.md. `), contracts.slice(0, 300))
  const synthesis = PROMPT_OF(run, 'synthesis')
  assert.ok(synthesis.includes(`File: ${DIRPATH}/synthesis-api.md.`), synthesis.slice(0, 300))
  const security = PROMPT_OF(run, 'security')
  assert.ok(security.includes(`Write the audit at ${DIRPATH}/security-api.md. `),
    security.slice(0, 300))
  const analyze = PROMPT_OF(run, 'analyze-m-core')
  assert.ok(analyze.includes(`Analysis file: ${DIRPATH}/module-api.core.md.`),
    analyze.slice(0, 300))
})

test('open::member: no analysis file of the member run is one the hub-level run names', async () => {
  const member = await runIngest({
    ...SCENARIOS.clean,
    frame: { mode: 'project', source: '', inventory: [], repo: 'api', members: MEMBERS },
  })
  const hubLevel = await runIngest({
    ...SCENARIOS.clean,
    frame: { mode: 'project', source: '', inventory: [], repo: '', members: MEMBERS },
  })
  const memberPaths = analysisPathsOf(member)
  const hubPaths = analysisPathsOf(hubLevel)
  assert.ok(memberPaths.size > 0, 'the member run names analysis files')
  assert.ok(hubPaths.size > 0, 'the hub-level run names analysis files')
  for (const p of memberPaths) {
    assert.ok(!hubPaths.has(p), `the hub-level run names the member run's file ${p} too`)
  }
  // the shared folder is read whole by the gate's *.md walk: the hub-level
  // run's own named files stand unchanged
  assert.ok(hubPaths.has(`${DIRPATH}/inventory.md`), [...hubPaths].join(' '))
  assert.ok(hubPaths.has(`${DIRPATH}/synthesis.md`), [...hubPaths].join(' '))
  assert.ok(hubPaths.has(`${DIRPATH}/security.md`), [...hubPaths].join(' '))
})

test('open::member: a resumed member run is told its own files, bare names too', async () => {
  // (K3, the class closed): every `*.md` name — bare or absolute — every
  // prompt of a member run gives, fresh and resumed, is the member's own;
  // none is a name the hub-level run's prompts use, and the hub-level and
  // single project's resumed prompts read byte for byte the base's.
  const frameMember = { mode: 'project', source: '', inventory: [], repo: 'api', members: MEMBERS }
  const frameHub = { mode: 'project', source: '', inventory: [], repo: '', members: MEMBERS }
  const memberFresh = await runIngest({ ...SCENARIOS.clean, frame: frameMember })
  const memberResumed = await runIngest({ ...SCENARIOS.clean, frame: frameMember, done: ['analyze-m-core'] })
  const hubFresh = await runIngest({ ...SCENARIOS.clean, frame: frameHub })
  const hubResumed = await runIngest({ ...SCENARIOS.clean, frame: frameHub, done: ['analyze-m-core'] })
  const hubNames = new Set([...analysisNamesOf(hubFresh), ...analysisNamesOf(hubResumed)])
  const memberNames = new Set([...analysisNamesOf(memberFresh), ...analysisNamesOf(memberResumed)])
  assert.ok(hubNames.size > 0, 'the hub-level run names analysis files')
  assert.ok(memberNames.size > 0, 'the member run names analysis files')
  for (const name of memberNames) {
    assert.ok(!hubNames.has(name), `the hub-level run names the member run's file ${name} too`)
  }
  // the resumed member run's map prompt names the member's own bare
  // inventory, never the hub-level map's bare name
  const map = PROMPT_OF(memberResumed, 'map')
  assert.ok(map, 'the resumed member run re-asks for the map')
  assert.ok(map.includes(' inventory-api.md is in the analysis directory: '),
    map.slice(0, 800))
  assert.ok(!map.includes(' inventory.md is in the analysis directory: '),
    map.slice(0, 800))
  // the resumed hub-level and single project's map prompts stay the base's
  const hubMap = PROMPT_OF(hubResumed, 'map')
  assert.ok(hubMap.includes(' inventory.md is in the analysis directory: '),
    hubMap.slice(0, 800))
  assert.ok(!hubMap.includes(' inventory-api.md is in the analysis directory: '),
    hubMap.slice(0, 800))
})

test('open::member: a map module without the prefix still writes the member\'s file', async () => {
  // the harness's map answers one module named 'Core' — no member in its
  // name — and the script marks the slug itself
  const run = await runIngest({
    ...SCENARIOS.clean,
    frame: { mode: 'project', source: '', inventory: [], repo: 'api', members: MEMBERS },
    mapModules: [{ name: 'render', language: 'js', paths: ['assets/**'], files: 2 }],
  })
  const analyze = PROMPT_OF(run, 'analyze-m-render')
  assert.ok(analyze, 'the render module ran')
  assert.ok(analyze.includes(`Analysis file: ${DIRPATH}/module-api.render.md.`),
    analyze.slice(0, 300))
})

test('open::hub: a hub-level run\'s prompts are byte for byte the base\'s', async () => {
  const run = await runIngest({
    ...SCENARIOS.clean,
    frame: { mode: 'project', source: '', inventory: [], repo: '', members: MEMBERS },
  })
  const map = PROMPT_OF(run, 'map')
  assert.ok(map, 'the map step ran')
  assert.ok(map.includes(HUB_OPEN), map.slice(0, 400))
  assert.ok(map.includes(HUB_SENTENCE), map.slice(0, 600))
  assert.ok(!map.includes('This run\'s member is'), 'no member sentence at the hub level')
  const synthesis = PROMPT_OF(run, 'synthesis')
  assert.ok(synthesis.includes(`File: ${DIRPATH}/synthesis.md.`), synthesis.slice(0, 300))
  const security = PROMPT_OF(run, 'security')
  assert.ok(security.includes(`Write the audit at ${DIRPATH}/security.md. `),
    security.slice(0, 300))
  const contracts = PROMPT_OF(run, 'contracts')
  assert.ok(contracts.includes(`Inventory: ${DIRPATH}/inventory.md. `), contracts.slice(0, 300))
})

test('open::single: a single project\'s prompts stand untouched', async () => {
  const run = await runIngest(SCENARIOS.clean)
  const map = PROMPT_OF(run, 'map')
  assert.ok(map, 'the map step ran')
  assert.ok(map.includes(HUB_OPEN), map.slice(0, 240))
  assert.ok(!map.includes(HUB_SENTENCE), 'no hub sentence in a single project')
  assert.ok(!map.includes('This run\'s member is'), 'no member sentence in a single project')
})

test('survey::healed: the healed answer ends the run before any agent', async () => {
  // ORCH-1600 (1): the survey's healed answer — ok false, the sentence as
  // its error, no run id, the route's next — is one the script's survey
  // branch ends on with nothing opened: no agent runs, and the run ends
  // with the survey's next and the sentence.
  const run = await runIngest({
    ...SCENARIOS.clean,
    survey: (s) => ({ ...s, ...HEALED_ANSWER }),
  })
  const calls = run.calls || []
  assert.equal(calls.length, 1, `only the survey relay ran: ${(calls || []).map((c) => c.label).join(', ')}`)
  assert.match(calls[0].label, / · survey/)
  assert.equal(run.result.status, 'blocked', run.result.summary)
  assert.deepEqual(run.result.next, { kind: 'workflow', command: 'multi', args: { stage: 'synthesize' } })
  assert.ok(run.result.summary
    .includes('the members api, web are baselined by the records this run took'),
  run.result.summary)
})
