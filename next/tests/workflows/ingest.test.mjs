// The ingest workflow's node tests (plan widen/wave-3/wf-ingest.md 7). Run:
//   node --test tests/workflows/ingest.test.mjs
// Every stub answer is shaped by tests/workflows/ingest_scenario.mjs; the tie, build and refs
// checks that need pytest or the tool run there (tests/lint/test_ingest_workflow.py, tests/unit/test_wf_ingest_seam.py).
//
// A stop test reads the script's own word, never the stubbed checkpoint's: the scenario's close
// answers by the --outcome the script sent (failed, or the open decision), so every stop here is
// asserted on the summary the script wrote and on the close line's --outcome flag.

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { runIngest, SCENARIOS, modRow, finding, BACKGROUND_SENTENCES, INGEST_FILE } from './ingest_scenario.mjs'
import { validateValue } from './harness.mjs'
import { designPath } from '../design/design_path.mjs'

// The result schema, read from the shipped prelude the script was stamped from: the result of
// every path is judged against the very workflow-result schema the plugin ships.
const PRELUDE = fs.readFileSync(new URL('../../workflow-lib/prelude.js', import.meta.url), 'utf8')
const resultSchemaLiteral = /const S_WORKFLOW_RESULT = (\{[\s\S]*?\n\});/.exec(PRELUDE)
assert.ok(resultSchemaLiteral, 'the prelude carries no S_WORKFLOW_RESULT to judge results by')
const WORKFLOW_RESULT = new Function(`return ${resultSchemaLiteral[1]}`)()

// The one cause table of a stop, read out of the shipped script (WR-wf-ingest-12: the words of
// a stop have one home). A row carries the word the run stops with and the sentence it is worded
// by; the stop tests build their pairs and their expectations from it (WR-wf-ingest-C2-1).
const STOP_TABLE = (() => {
  const literal = /const (detailOf[\s\S]*?const stopWords = \{[\s\S]*?\n  \})/.exec(fs.readFileSync(INGEST_FILE, 'utf8'))
  assert.ok(literal, 'the script carries no stopWords table to build the stop test from')
  return new Function(`const ${literal[1]}; return stopWords`)()
})()

const NAMES = (run) => (run.calls || []).map((c) => /^([^·]*) · ([a-z0-9-]+)/.exec(c.label || '')?.[2])
const CALLS = (run, prefix) => NAMES(run).filter((n) => n && n.startsWith(prefix))
const PROMPT_OF = (run, name) => (run.calls || []).find((c) => (c.label || '').includes(` · ${name} `))?.prompt || ''
const CLERK_LINES = (run) => (run.calls || [])
  .filter((c) => c.agentType === 'vsdd-factory:clerk')
  .map((c) => c.prompt.split('\n').pop())
const clerkCallCount = (run) => (run.calls || []).filter((c) => c.agentType === 'vsdd-factory:clerk').length
const CLOSE_LINE = (run) => CLERK_LINES(run).find((l) => l.includes('checkpoint ingest')) || ''

const RESULT_KEYS = ['workflow', 'subject', 'status', 'summary', 'progress', 'decisions', 'next', 'counts', 'mode', 'modules', 'coverage', 'review']

const assertResultShape = (t, path) => {
  for (const key of RESULT_KEYS) assert.ok(key in path, `the result carries ${key}`)
  assert.doesNotThrow(() => validateValue(WORKFLOW_RESULT, path, `result of path ${t}`),
    `path ${t}: the result is not valid against the shipped workflow-result schema`)
  assert.equal(path.workflow, 'ingest')
  assert.equal(typeof path.summary, 'string')
  assert.ok(path.summary.length <= 600, 'the summary is at most 600')
  assert.equal(typeof path.progress, 'boolean')
  assert.ok(Array.isArray(path.decisions), 'decisions is an array')
  assert.ok(path.next && typeof path.next === 'object' && 'kind' in path.next, 'next carries kind')
  assert.ok(path.counts && Number.isInteger(path.counts.agents) && Number.isInteger(path.counts.spikes), 'counts')
  assert.ok(path.coverage && 'share' in path.coverage && 'threshold' in path.coverage && 'rounds' in path.coverage, 'coverage')
  assert.ok(path.review && 'outcome' in path.review && 'reason' in path.review && 'passes' in path.review, 'review')
}

// ---------------------------------------------------------------- 3.2: the result paths

test('result::paths: keys, types and status on A to H, against the shipped result schema', async () => {
  // A: the usage refusals.
  for (const args of ['as=nope', 'source=libfoo', 'as=reference', 'as=reference source=../x']) {
    const run = await runIngest({ args })
    assert.equal(run.error, null, String(run.error))
    assert.equal(run.result.status, 'failed', `${args}: ${run.result.summary}`)
    assertResultShape('A', run.result)
    assert.equal(clerkCallCount(run), 0, `${args}: no clerk call on a usage refusal`)
  }
  // B: the survey printed nothing, twice: blocked, its error, two calls.
  const b = await runIngest(SCENARIOS.surveySilent)
  assertResultShape('B', b.result)
  assert.equal(b.result.status, 'blocked')
  assert.match(b.result.summary, /the terminal printed nothing/)
  // C: ok false with no run id: blocked, the survey's next.
  const c = await runIngest(SCENARIOS.surveyRefused)
  assert.equal(c.result.status, 'blocked')
  assert.equal(c.result.summary, 'unmet: reference_present')
  assertResultShape('C', c.result)
  // C, part two: a precondition unmet with no run id is the survey's detail, one call.
  const unmet = await runIngest(SCENARIOS.surveyUnmet)
  assert.equal(unmet.result.status, 'blocked')
  assert.match(unmet.result.summary, /\.reference\/libfoo is not there/)
  assertResultShape('C', unmet.result)
  assert.equal(clerkCallCount(unmet), 1)
  // D: the missing tool, one survey call, the two sentences of D10.
  const d = await runIngest(SCENARIOS.surveyNotOnPath)
  assert.equal(d.result.status, 'blocked')
  assert.match(d.result.summary, /vsdd_not_on_path/)
  assert.match(d.result.summary, /Start a new session/)
  assertResultShape('D', d.result)
  // E: a refusal that holds a run id closes as failed, with --outcome failed.
  const e = await runIngest(SCENARIOS.surveyOpenedRun)
  assert.equal(e.result.status, 'failed')
  assertResultShape('E', e.result)
  assert.match(CLOSE_LINE(e), /--outcome failed/)
  // F: a stage stops: the shape holds on a stopped run too, and the script's word is the
  // summary; the close carries no failed outcome for a blocked stop.
  const f = await runIngest(SCENARIOS.mapEmpty)
  assertResultShape('F', f.result)
  assert.match(f.result.summary, /The map of the codebase still fails the gate/)
  assert.ok(!CLOSE_LINE(f).includes('--outcome failed'))
  // G: every stage ran: the checkpoint's word, progress, decisions and next.
  const g = await runIngest(SCENARIOS.clean)
  assert.equal(g.result.status, 'needs_human')
  assertResultShape('G', g.result)
  assert.equal(g.result.progress, true)
  assert.equal(g.result.next.kind, 'human')
  assert.equal(g.result.review.outcome, 'converged')
  // H: the checkpoint silent twice: failed, the lock sentence.
  const h = await runIngest({ close: SCENARIOS.closeSilentTwice.close.map((row, n) => ({ ...row, error: n ? 'The clerk step returned nothing, twice.' : '' })) })
  assert.equal(h.result.status, 'failed')
  assertResultShape('H', h.result)
  assert.match(h.result.summary, /The checkpoint did not answer for run r1/)
})

test('open::usage: the refusals, their remedies, and the subject on the survey command', async () => {
  const run = await runIngest({ args: 'as=reference source=../x' })
  assert.match(run.result.summary, /as=reference needs source=<name>/)
  assert.equal(clerkCallCount(run), 0)
  // The remedy: a safe name proceeds and rides --subject.
  const ok = await runIngest(SCENARIOS.reference)
  assert.ok(CLERK_LINES(ok).some((l) => /vsdd survey ingest --subject libfoo.*--wait 540 --json/.test(l)))
  const project = await runIngest({ args: {} })
  assert.ok(CLERK_LINES(project).some((l) => /vsdd survey ingest --wait 540 --json/.test(l)))
  // The other two refusals.
  const asRef = await runIngest({ args: 'source=libfoo' })
  assert.match(asRef.result.summary, /'source' names a reference: add as=reference\./)
  const asBad = await runIngest({ args: 'as=hub' })
  assert.match(asBad.result.summary, /'as' is 'project' or 'reference'\./)
  // A name the rule of D1 refuses (a slash climbs nothing but is no segment).
  const slashed = await runIngest({ args: 'as=reference source=a/b' })
  assert.match(slashed.result.summary, /as=reference needs source=<name>/)
  assert.equal(clerkCallCount(slashed), 0)
  // An unsafe repo is refused at the door: climbing or empty-safe values never reach a command.
  for (const repo of ['../x', 'a/../../x', 'x y', '*']) {
    const bad = await runIngest({ args: { guidance: 'w', repo } })
    assert.equal(clerkCallCount(bad), 0, `repo ${repo}: the run opened anyway`)
    assert.match(bad.result.summary, /'repo' is a repository name/)
    assert.ok(!CLERK_LINES(bad).some((l) => /--repo/.test(l)), `repo ${repo}: reached a command line`)
  }
  // The door's grammar takes the underscore and its refusal names it, in the words of the spec
  // sentence (WR-wf-ingest-C1-4): a name with an underscore reaches the survey's command line.
  const underscored = await runIngest({ args: { guidance: 'w', repo: 'my_repo' } })
  assert.ok(CLERK_LINES(underscored).some((l) => /--repo my_repo/.test(l)))
  const refused = await runIngest({ args: { guidance: 'w', repo: '../x' } })
  assert.match(refused.result.summary, /letters, digits, dot, underscore, hyphen and slash, a letter or digit first/)
  // The message states the whole grammar the door applies (WR-wf-ingest-C1-4): a name of
  // doubled dots is refused, the refusal names the '..' rule, and the message's grammar clause
  // is the spec sentence's, in the same words.
  const dotted = await runIngest({ args: { guidance: 'w', repo: 'a..b' } })
  assert.equal(clerkCallCount(dotted), 0, 'repo a..b: the run opened anyway')
  assert.match(dotted.result.summary, /no '\.\.'/)
  const spec = fs.readFileSync(designPath('workflows/ingest.md'), 'utf8')
  const messageClause = /repository name: (.+)\.$/.exec(dotted.result.summary.trim())[1]
  const specClause = /repository name — ([\s\S]+?) — is refused/.exec(spec)[1]
  const words = (s) => s.replace(/[`']/g, '').replace(/\s+/g, ' ').trim()
  assert.equal(words(messageClause), words(specClause), 'the message and the spec sentence state the grammar in different words')
})

test('open::survey: the re-ask, the repo pass-through, and the guidance segment', async () => {
  // B asked twice: the silent survey is asked once more, and the blocked answer is its error.
  const b = await runIngest(SCENARIOS.surveySilent)
  const surveys = CLERK_LINES(b).filter((l) => l.includes('vsdd survey ingest'))
  assert.equal(surveys.length, 2)
  assert.match(b.result.summary, /the terminal printed nothing/)
  // D took one call: a missing tool is not asked again.
  const d = await runIngest(SCENARIOS.surveyNotOnPath)
  assert.equal(CLERK_LINES(d).filter((l) => l.includes('vsdd survey ingest')).length, 1)
  // The repo is passed through safe().
  const withRepo = await runIngest({ args: { guidance: 'w', repo: 'origin' } })
  assert.ok(CLERK_LINES(withRepo).some((l) => /--repo origin/.test(l)))
})

test('open::survey at a hub: the frame\'s members name every member\'s path in the prompts', async () => {
  // The survey's frame gives members [{name, path}] (the widening's
  // WR-hub-gates-9); the open sentence names each member's path, and the
  // toolchain ask names the members.
  const hubRun = await runIngest({
    frame: {
      mode: 'project', source: '/proj', inventory: [],
      members: [{ name: 'api', path: 'repos/api' }, { name: 'web', path: 'repos/web é' }],
    },
  })
  const architecture = PROMPT_OF(hubRun, 'architecture')
  assert.match(architecture, /The project is a hub of 2 members/)
  assert.match(architecture, /repos\/api \(api\)/)
  assert.match(architecture, /repos\/web é \(web\)/)
  assert.match(architecture, /<member path>\/<file>/)
  assert.match(architecture, /ask one \[\[repo\]\] table a member/)
  // no frame members: no hub sentence, the single-project prompt stands
  const single = await runIngest({})
  assert.doesNotMatch(PROMPT_OF(single, 'architecture'), /The project is a hub of/)
})

test('args::forms: text and object agree; a foreign word is guidance; no doubled stop', async () => {
  const text = await runIngest({ args: 'keep the names' })
  const object = await runIngest({ args: { guidance: 'keep the names' } })
  const t = CLERK_LINES(text).find((l) => l.includes('vsdd survey ingest'))
  const o = CLERK_LINES(object).find((l) => l.includes('vsdd survey ingest'))
  assert.equal(t, o)
  assert.match(t, /--guidance-uri keep%20the%20names/)
  // A key the script does not own stays in the main argument.
  const foreign = await runIngest({ args: 'tighten lib=foo' })
  const line = CLERK_LINES(foreign).find((l) => l.includes('vsdd survey ingest'))
  assert.match(line, /--guidance-uri tighten%20lib%3Dfoo/)
  assert.ok(!line.includes('--lib'))
  // A direction that already ends in a full stop is not given two.
  const dotted = await runIngest({ args: 'Ends with a dot.' })
  const mapPrompt = PROMPT_OF(dotted, 'map')
  assert.match(mapPrompt, /Direction from the person: Ends with a dot\./)
  assert.ok(!mapPrompt.includes('dot..'), 'the direction carries a doubled full stop')
})

// ---------------------------------------------------------------- the fresh path and the map gate

test('path::fresh: the stages in order, the contract clean, the phases of the meta', async () => {
  const run = await runIngest(SCENARIOS.clean)
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(run.problems, [], `contract problems: ${run.problems}`)
  assert.deepEqual(NAMES(run), [
    'survey', 'map', 'analyze-m-core', 'review-m-core-l1-p1', 'coverage',
    'synthesis', 'architecture', 'verification', 'contracts', 'security', 'synthesize',
    'review-adversary-l1-p1', 'close',
  ])
  assert.deepEqual(run.phases, ['Survey', 'Map', 'Analyze', 'Coverage', 'Synthesize', 'Review', 'Close'])
  assert.ok(run.calls.some((c) => c.agentType === 'vsdd-factory:codebase-analyzer' && c.model === 'sonnet'), 'the map runs on the builder tier')
  assert.ok(run.calls.some((c) => c.agentType === 'vsdd-factory:adversary' && c.model === 'opus'), 'the reviewer runs on the reviewer tier')
  // Every agent task opens with the codebase root, the scope, the directory and the direction.
  const analyze = PROMPT_OF(run, 'analyze-m-core')
  assert.match(analyze, /Codebase root: \/proj\./)
  assert.match(analyze, /Scope: codebase\./)
  assert.match(analyze, /Analysis directory: \/proj\/\.factory\/analysis\/codebase\./)
  assert.match(analyze, /Direction from the person: Bring the codebase in\./)
  // A survey whose frame is silent: the project directory is the codebase root (D2).
  const frameless = await runIngest({ frame: undefined })
  assert.match(PROMPT_OF(frameless, 'map'), /Codebase root: \/proj\./)
})

test('map::gate: 0, 1, 30, 31, a shared slug, an unusable name, the retry and its reason', async () => {
  // Zero: one retry with the reason, then the stop; the script's word is the summary, the close
  // carries no failed outcome.
  const zero = await runIngest(SCENARIOS.mapEmpty)
  assert.match(zero.result.summary, /The map of the codebase still fails the gate: the map holds 0 modules/)
  assert.match(PROMPT_OF(zero, 'map-retry1'), /failed the gate last time: the map holds 0 modules/)
  assert.ok(!CLOSE_LINE(zero).includes('--outcome failed'))
  assert.equal(CALLS(zero, 'analyze-').length, 0, 'the stopped map ran no chain')
  // One and thirty pass.
  const one = await runIngest(SCENARIOS.clean)
  assert.ok(NAMES(one).includes('analyze-m-core'))
  const thirty = await runIngest({
    steps: { map: (r) => ({ ...r, data: { modules: Array.from({ length: 30 }, (_, i) => modRow({ name: `M${i}`, paths: [`p${i}/**`] })) } }) },
  })
  assert.equal(CALLS(thirty, 'analyze-').length, 30)
  assert.equal(thirty.result.status, 'needs_human')
  // Thirty-one fails.
  const thirtyOne = await runIngest(SCENARIOS.mapThirtyOne)
  assert.match(thirtyOne.result.summary, /it holds from 1 to 30/)
  // Two names mapping to one slug are refused.
  const dup = await runIngest(SCENARIOS.mapDuplicateSlug)
  assert.match(dup.result.summary, /the name of two modules maps to one slug: foo-bar/)
  // A name whose slug is empty is refused; the retry's reason is in its task.
  const noName = await runIngest(SCENARIOS.mapNoName)
  assert.match(noName.result.summary, /no usable name/)
  // The slugs of the plan's section 4, read from the chain steps they become.
  const slugged = await runIngest({
    steps: { map: (r) => ({ ...r, data: { modules: [modRow({ name: 'Core Çalc', paths: ['a/**'] }), modRow({ name: 'API/v2', paths: ['b/**'] })] } }) },
  })
  assert.ok(NAMES(slugged).includes('analyze-m-core-alc'))
  assert.ok(NAMES(slugged).includes('analyze-m-api-v2'))
})

// ---------------------------------------------------------------- the chain loop (D5)

test('val::loop: clean at pass 2, open after 3; a reviewer blocked; a foreign reviewed_sha', async () => {
  // Clean at pass 2: a finding on pass 1, fixed, clean on pass 2.
  const fixed = await runIngest(SCENARIOS.reviewFixThenClean)
  assert.equal(fixed.result.status, 'needs_human')
  assert.equal(fixed.result.review.outcome, 'converged')
  assert.equal(fixed.result.review.passes, 2)
  // Open after three passes: the chain stops the run, naming the module, and the third pass ran
  // (the chain's cap is 3: a cap of 2 would end the loop at p2 and this test would fail).
  const open = await runIngest(SCENARIOS.chainContradicted)
  assert.ok(NAMES(open).includes('review-m-core-l1-p3'), 'the chain never ran its third pass')
  assert.match(open.result.summary, /The extraction review of m-core stopped: still contradicted at the cap of three passes\./)
  assert.match(PROMPT_OF(open, 'review-m-core-l1-p3'), /Claims to verify/)
  assert.ok(!CLOSE_LINE(open).includes('--outcome failed'))
  // No gate call follows a stopped chain.
  assert.equal(CALLS(open, 'coverage').length, 0)
  // A chain reviewer that refuses stops the run blocked, worded by the step that stopped it.
  const chainBlocked = await runIngest(SCENARIOS.chainReviewerBlocked)
  assert.match(chainBlocked.result.summary, /The extraction review of m-core stopped: cannot read the tree\./)
  assert.ok(!CLOSE_LINE(chainBlocked).includes('--outcome failed'))
  // A chain's foreign reviewed_sha fails the run. The stop names the foreign commit against the
  // head (WR-wf-ingest-12), never the reviewer's own summary, though the step gave one.
  const chainSha = await runIngest(SCENARIOS.chainForeignSha)
  assert.equal(chainSha.result.status, 'failed')
  assert.match(chainSha.result.summary, /The extraction review of m-core accounts to a foreign commit: elsewhere against the head h0\./)
  assert.ok(!chainSha.result.summary.includes('Reviewed the analysis; two claims hold.'),
    'the stop spoke the reviewer summary instead of the cause')
  assert.match(CLOSE_LINE(chainSha), /--outcome failed/)
  // A chain analysis that fails stops the run failed, worded by the cause (not done) with the
  // step's summary as its detail.
  const analyzeFailed = await runIngest(SCENARIOS.chainAnalyzeFailed)
  assert.equal(analyzeFailed.result.status, 'failed')
  assert.match(analyzeFailed.result.summary, /The analysis of m-core did not run to done: the analyzer fell over\./)
  assert.match(CLOSE_LINE(analyzeFailed), /--outcome failed/)
  // A reviewer that refuses in the review stage: blocked, worded from the cause with its summary.
  const blocked = await runIngest(SCENARIOS.reviewBlockedReviewer)
  assert.match(blocked.result.summary, /The spec review of the recovered specifications stopped: cannot read the tree\./)
  assert.ok(!CLOSE_LINE(blocked).includes('--outcome failed'))
  // A reviewer step that fails outright is a stop not done: the run is failed.
  const failed = await runIngest(SCENARIOS.reviewFailedReviewer)
  assert.equal(failed.result.status, 'failed')
  assert.match(failed.result.summary, /The spec review of the recovered specifications did not run to done: the reviewer fell over\./)
  // A foreign reviewed_sha in the review stage is failed, and the stop names the commit against
  // the head, not the reviewer's summary (WR-wf-ingest-12).
  const foreign = await runIngest(SCENARIOS.reviewForeignSha)
  assert.equal(foreign.result.status, 'failed')
  assert.match(foreign.result.summary, /The spec review of the recovered specifications accounts to a foreign commit: elsewhere against the head h0\./)
  assert.ok(!foreign.result.summary.includes('Reviewed the recovered specs'),
    'the stop spoke the reviewer summary instead of the cause')
})

// ---------------------------------------------------------------- a chain that throws (C1-2)

test('chain::throws: a throwing chain fails the run and the siblings still run', async () => {
  // One module whose analyze step throws: the run stops failed at the close, worded by the
  // chain's cause, not by the script's outer error handler.
  const thrown = await runIngest(SCENARIOS.chainThrowing)
  assert.equal(thrown.error, null, String(thrown.error))
  assert.equal(thrown.result.status, 'failed')
  assert.match(thrown.result.summary, /The chain of m-core stopped on an error: exploded\./)
  assert.ok(!thrown.result.summary.includes('The script stopped on an error'))
  assert.match(CLOSE_LINE(thrown), /--outcome failed/)
  // Eight of nine chains throw, the eight first: the ninth sits at index 8, outside the first
  // WIDTH = 8 slots, so a worker that stopped after its first throw would leave it undispatched
  // and its slot unfilled (WR-wf-ingest-C1-2, both breaks).
  const steps = {}
  for (let i = 0; i < 8; i++) {
    steps[`analyze-m-m${i}`] = () => { throw new Error(`boom ${i}`) }
  }
  const nine = await runIngest({
    steps,
    mapModules: Array.from({ length: 9 }, (_, i) => modRow({ name: `M${i}`, paths: [`p${i}/**`] })),
  })
  assert.equal(nine.error, null, String(nine.error))
  assert.equal(nine.result.status, 'failed')
  assert.ok(NAMES(nine).includes('analyze-m-m8'), 'the one sound chain never ran')
  assert.ok(NAMES(nine).includes('review-m-m8-l1-p1'), 'the sound chain did not reach its review')
  assert.match(nine.result.summary, /The chain of m-m0 stopped on an error: boom 0\./)
})

// ---------------------------------------------------------------- the one stop table (3.4, WR-wf-ingest-C2-1)

test('stop::table: every row of the cause table at every place that can stop for it', async () => {
  const DETAIL = 'the step gave out'
  const THROW = 'exploded'
  const FOREIGN = 'elsewhere against the head h0'
  const USABLE = 'The step returned no usable result.'
  // One row per place the script can stop at. Each answer the place can be brought to maps to
  // the cell it gives: the row of the cause table the stop is worded AND typed by — the run's
  // status is the row's own word — or the reason the pair cannot occur. The pairs are built from
  // the table and these places, not typed case by case (WR-wf-ingest-C2-1). 'no usable result'
  // is a step that answers null twice, whose detail ends in a full stop; 'silent' is a stop
  // whose detail is empty: between them the single full stop of every stop is held
  // (WR-wf-ingest-r3-C1-1).
  const PLACES = [
    {
      name: "a chain's analysis", by: 'analysis', id: 'm-core', step: 'analyze-m-core',
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { row: 'threw', by: 'chain' },
        'foreign commit': { none: 'only a review accounts to a commit' },
        cap: { none: 'the analysis has no passes to exhaust' },
      },
    },
    {
      name: "a chain's review", by: 'extraction review', id: 'm-core', step: 'review-m-core-l1-p1',
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { row: 'threw', by: 'chain' },
        'foreign commit': { row: 'foreign commit' },
        cap: { row: 'cap', scenario: SCENARIOS.chainContradicted },
      },
    },
    {
      name: "a chain's fixer", by: 'correction', id: 'm-core', step: 'fix-m-core-l1-p1',
      seed: { findings: { 'review-m-core-l1-p1': [finding()] } },
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { row: 'threw', by: 'chain' },
        'foreign commit': { none: 'a correction accounts to no commit' },
        cap: { none: 'the cap belongs to the review pass and is worded at the review' },
      },
    },
    {
      name: 'the synthesis', by: 'synthesis', id: 'the codebase', step: 'synthesis',
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { none: "outside the chains a throw is the script's error handler (close::word)" },
        'foreign commit': { none: 'no synthesis step accounts to a commit' },
        cap: { none: 'the synthesis has no passes' },
      },
    },
    {
      name: 'the review at the spec perimeter', by: 'spec review', id: 'the recovered specifications', step: 'review-adversary-l1-p1',
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { none: "outside the chains a throw is the script's error handler (close::word)" },
        'foreign commit': { row: 'foreign commit' },
        cap: { none: 'at the spec perimeter the cap goes on to the close (rev::loop)' },
      },
    },
    {
      name: 'the spec review fixer', by: 'review correction', id: 'the recovered specifications', step: 'fix-codebase-analyzer-l1-p1',
      seed: { findings: { 'review-adversary-l1-p1': [finding()] } },
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { none: "outside the chains a throw is the script's error handler (close::word)" },
        'foreign commit': { none: 'the fixer accounts to no commit' },
        cap: { none: 'the cap belongs to the review pass' },
      },
    },
    {
      name: 'port analysis', by: 'port analysis', id: 'libfoo', step: 'port-analysis', reference: true,
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { none: "outside the chains a throw is the script's error handler (close::word)" },
        'foreign commit': { none: 'no port step accounts to a commit' },
        cap: { none: 'the port analysis has no passes' },
      },
    },
    {
      name: 'disposition', by: 'disposition', id: 'libfoo', step: 'disposition', reference: true,
      cells: {
        blocked: { row: 'blocked' },
        failed: { row: 'not done' },
        'no usable result': { row: 'not done' },
        silent: { row: 'blocked' },
        threw: { none: "outside the chains a throw is the script's error handler (close::word)" },
        'foreign commit': { none: 'no disposition step accounts to a commit' },
        cap: { none: 'the disposition has no passes' },
      },
    },
    {
      name: 'the coverage relay', step: 'coverage',
      cells: {
        blocked: { none: 'the relay stops on the gate answer, worded at cov::rounds; no step status reaches the table' },
        failed: { none: 'the relay stops on the gate answer, worded at cov::rounds; no step status reaches the table' },
        'no usable result': { none: 'the relay stops on the gate answer, worded at cov::rounds; no step status reaches the table' },
        silent: { none: 'the relay stops on the gate answer, worded at cov::rounds; no step status reaches the table' },
        threw: { none: 'the relay stops on the gate answer, worded at cov::rounds; no step status reaches the table' },
        'foreign commit': { none: 'the relay accounts to no commit' },
        cap: { none: 'the relay has no passes' },
      },
    },
  ]
  const KINDS = ['blocked', 'failed', 'no usable result', 'silent', 'threw', 'foreign commit', 'cap']
  const scenarioOf = (place, kind) => {
    if (place.cells[kind].scenario) return place.cells[kind].scenario
    const override = kind === 'threw'
      ? () => { throw new Error(THROW) }
      : kind === 'foreign commit'
        ? (r) => ({ ...r, summary: DETAIL, data: { ...r.data, reviewed_sha: 'elsewhere' } })
        : kind === 'no usable result'
          // A step that answers null twice: the prelude's step wrapper fails it with its own
          // sentence, whose detail ends in a full stop.
          ? () => null
          : kind === 'silent'
            ? (r) => ({ ...r, status: 'blocked', summary: '' })
            : (r) => ({ ...r, status: kind, summary: DETAIL })
    const base = place.reference ? { ref: 'libfoo' } : {}
    return { ...base, ...(place.seed || {}), steps: { [place.step]: override } }
  }
  const covered = new Set()
  for (const place of PLACES) {
    for (const kind of KINDS) {
      const cell = place.cells[kind]
      const at = `${place.name} × ${kind}`
      if (cell.none) {
        assert.ok(cell.none.length > 10, `${at}: a pair that cannot occur names its reason`)
        continue
      }
      covered.add(cell.row)
      const run = await runIngest(scenarioOf(place, kind))
      assert.equal(run.error, null, `${at}: ${String(run.error)}`)
      const detail = kind === 'threw' ? THROW
        : kind === 'foreign commit' ? FOREIGN
        : kind === 'no usable result' ? USABLE
        : kind === 'silent' ? ''
        : DETAIL
      const why = STOP_TABLE[cell.row].say({ by: cell.by ?? place.by, id: place.id ?? '', detail })
      assert.equal(run.result.summary, why, `${at}: the summary is not the table's wording`)
      if (detail === USABLE || detail === '') {
        assert.ok(!run.result.summary.includes('..'), `${at}: the stop carries a doubled full stop`)
      }
      if (STOP_TABLE[cell.row].word === 'failed') {
        assert.equal(run.result.status, 'failed', `${at}: ${run.result.summary}`)
        assert.match(CLOSE_LINE(run), /--outcome failed/, `${at}: the close line`)
      } else {
        assert.equal(run.result.status, 'needs_human', `${at}: ${run.result.summary}`)
        assert.ok(!CLOSE_LINE(run).includes('--outcome failed'), `${at}: the close line`)
      }
    }
  }
  // Every row of the table is held somewhere; 'absent' by the chainStop cell that follows.
  covered.add('absent')
  assert.deepEqual([...covered].sort(), Object.keys(STOP_TABLE).sort())
})

test('stop::table: a chain that left no result is the table\'s absent row, named by its chain', () => {
  // chainStop, read from the script as the table is: a hole of the sparse result array — a
  // chain that never reported — is an absent result (WR-wf-ingest-C1-2). Were chainStop to
  // filter the sparse array again, the hole would be skipped and this cell red. The job ids
  // ride beside the results, so the hole names its chain (WR-wf-ingest-r3-C1-1).
  const fn = /const chainStop = \(results, ids\) => \{[\s\S]*?\n  \}/.exec(fs.readFileSync(INGEST_FILE, 'utf8'))
  assert.ok(fn, 'the script carries no chainStop to hold')
  const chainStop = new Function('stopWords', `${fn[0]}; return chainStop`)(STOP_TABLE)
  const sparse = []
  sparse[0] = { id: 'm-a', outcome: 'converged' }
  sparse[2] = { id: 'm-c', outcome: 'converged' }
  const hole = chainStop(sparse, ['m-a', 'm-b', 'm-c'])
  assert.equal(hole.word, 'failed')
  assert.equal(hole.why, STOP_TABLE.absent.say({ id: 'm-b' }))
  assert.ok(hole.why.includes('m-b'), 'the absent result does not name its chain')
  assert.ok(!hole.why.includes('(unnamed)'), 'an absent result of a named chain stays unnamed')
  const clean = chainStop([{ id: 'm-a', outcome: 'converged' }, { id: 'm-b', outcome: 'converged' }], ['m-a', 'm-b'])
  assert.equal(clean, null)
  // A result with a cause is worded by its own row; a result of no cause at all by the blocked row.
  const caused = chainStop([
    { id: 'm-a', outcome: 'failed', by: 'correction', cause: 'not done', detail: 'gone.' },
  ], ['m-a'])
  assert.equal(caused.why, STOP_TABLE['not done'].say({ by: 'correction', id: 'm-a', detail: 'gone.' }))
  const causeless = chainStop([{ id: 'm-a', outcome: 'blocked', by: 'extraction review', cause: '', detail: '' }], ['m-a'])
  assert.equal(causeless.word, 'blocked')
  assert.equal(causeless.why, STOP_TABLE.blocked.say({ by: 'extraction review', id: 'm-a', detail: '' }))
})

test('val::claims: the pass-2 prompt holds key, path and resolution, the head, and no note or summary', async () => {
  const run = await runIngest(SCENARIOS.reviewFixThenClean)
  const prompt = PROMPT_OF(run, 'review-adversary-l1-p2')
  assert.match(prompt, /"resolution":"fixed"/)
  assert.match(prompt, /"key":"code:m-core:x"/)
  assert.match(prompt, /"path":"src\/core\/stats\.py"/)
  // The commit the review accounts to is named in the task itself (WR-wf-ingest-2), and the stub
  // copies it: the reviewed_sha the script checks is the one its own task named. The chain's
  // extraction review carries the same line — its break leaves the stub no head to answer with,
  // so the script's own check fails the chain.
  assert.match(prompt, /Copy into reviewed_sha: h0\./)
  const chainRun = await runIngest(SCENARIOS.chainContradicted)
  assert.match(PROMPT_OF(chainRun, 'review-m-core-l1-p1'), /Copy into reviewed_sha: h0\./)
  for (const fragment of ['"note"', '"title"', '"observed"', '"quote"']) {
    assert.ok(!prompt.includes(fragment), `the claim carries ${fragment}`)
  }
  // A validate identity of a chain carries no loop and no pass.
  const validateCall = (chainRun.calls || []).find((c) => (c.label || '').includes('review-m-core-l1-p1'))
  const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(validateCall.prompt)[1])
  assert.equal(identity.loop, undefined)
  assert.equal(identity.pass, undefined)
  // The review's own identity carries loop 1 and the pass.
  const reviewCall = (run.calls || []).find((c) => (c.label || '').includes('review-adversary-l1-p2'))
  const rid = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(reviewCall.prompt)[1])
  assert.equal(rid.loop, 1)
  assert.equal(rid.pass, 2)
})

// ---------------------------------------------------------------- coverage (D6)

test('cov::rounds: passed at call 1, 2, 3; spent at 3; the chunks of the gap rounds', async () => {
  const clean = await runIngest(SCENARIOS.clean)
  assert.equal(CALLS(clean, 'coverage').length, 1)
  const twoRounds = await runIngest(SCENARIOS.coverageTwoRounds)
  assert.equal(CALLS(twoRounds, 'coverage').length, 3)
  assert.equal(CALLS(twoRounds, 'coverage-2').length, 1)
  // Round 1 held 41 uncited: two chains; round 2 held 1: one chain.
  assert.equal(CALLS(twoRounds, 'analyze-g-r1-').length, 2)
  assert.equal(CALLS(twoRounds, 'analyze-g-r2-').length, 1)
  assert.equal(twoRounds.result.coverage.rounds, 2)
  assert.equal(twoRounds.result.coverage.share, 1.0)
  assert.equal(twoRounds.result.coverage.threshold, 0.8)
  // Not passed at the third call: the stop carries the share.
  const spent = await runIngest(SCENARIOS.coverageSpent)
  assert.match(spent.result.summary, /The cited share is 0\.5, under 0\.8, and the gap rounds are spent\./)
  assert.equal(spent.result.coverage.rounds, 2)
  assert.ok(!CLOSE_LINE(spent).includes('--outcome failed'))
  // 200 uncited in round 1: five chunks of 40.
  assert.equal(CALLS(spent, 'analyze-g-r1-').length, 5)
  assert.equal(CALLS(spent, 'analyze-g-r2-').length, 1)
  // Not passed with nothing uncited, and a gate that answers no usable metrics.
  const nothing = await runIngest(SCENARIOS.coverageNothingUncited)
  assert.match(nothing.result.summary, /the cited share is 0\.4/)
  const unusable = await runIngest(SCENARIOS.gateNotUsable)
  // ORCH-685: the answer that lost metrics is asked once more under a schema that
  // requires metrics.uncited, and a second loss ends on the relay's own lost-key
  // error (universal.test.mjs u18 plays the lost-once and lost-for-ever shapes).
  assert.match(unusable.result.summary, /The clerk's relay lost metrics\.uncited\./)
  const dead = await runIngest(SCENARIOS.gateNotOk)
  assert.match(dead.result.summary, /the baseline job died/)
})

test('cov::rounds: a failed or contradicted gap chain stops the run', async () => {
  // A gap analysis that failed: the run stops failed, no second measure.
  const failed = await runIngest(SCENARIOS.gapChainFailed)
  assert.equal(failed.result.status, 'failed')
  assert.match(failed.result.summary, /The analysis of g-r1-c1 did not run to done: the analyzer fell over\./)
  assert.equal(CALLS(failed, 'coverage').length, 1)
  assert.match(CLOSE_LINE(failed), /--outcome failed/)
  // A gap chunk still contradicted at the cap: the run stops blocked, no second measure.
  const capped = await runIngest(SCENARIOS.gapChainContradicted)
  assert.match(capped.result.summary, /The extraction review of g-r1-c1 stopped: still contradicted at the cap of three passes\./)
  assert.equal(CALLS(capped, 'coverage').length, 1)
  assert.ok(!CLOSE_LINE(capped).includes('--outcome failed'))
})

test('cov::rounds: the gap review accounts for the artifacts the analyze step wrote', async () => {
  const run = await runIngest(SCENARIOS.gapArtifacts)
  assert.equal(run.error, null, String(run.error))
  const review = PROMPT_OF(run, 'review-g-r1-c1-l1-p1')
  assert.match(review, /module-core\.md/, 'the review was not given the analysis file the chain wrote')
  assert.match(review, /module-edge\.md/)
  assert.ok(!review.includes('src/file0.py'), 'the review was given the raw uncited source path')
})

test('cov::paths_are_data: a hostile path rides a prompt as JSON, never a command line', async () => {
  const HOSTILE = 'src/we "ird$(rm -rf x)\nname é *.py'
  const run = await runIngest({
    gates: [{
      passed: false,
      metrics: { share: 0.4, threshold: 0.8, uncited: [HOSTILE], uncited_total: 1, baseline: { parts: {} } },
      failures: ['the cited share is 0.4'],
    }],
  })
  const analyze = (run.calls || []).find((c) => (c.label || '').includes('analyze-g-r1-c1'))
  assert.ok(analyze, 'the gap chain ran')
  assert.ok(analyze.prompt.includes('we \\"ird$(rm -rf x)'), 'the path reached the prompt as JSON')
  const lines = CLERK_LINES(run).join('\n')
  assert.ok(!lines.includes('rm -rf'), 'a path reached a clerk command line')
  assert.ok(lines.includes('gate ingest --run r1 --wait 540 --json'))
})

// ---------------------------------------------------------------- the synthesis batch

test('syn::steps: synthesis, the architect alone, then the three together, synthesize last, and a stop stops the rest', async () => {
  const run = await runIngest(SCENARIOS.clean)
  const names = NAMES(run)
  assert.ok(names.indexOf('synthesis') < names.indexOf('architecture'))
  assert.ok(names.indexOf('synthesize') > names.indexOf('security'))
  // The architect's row runs alone between the synthesis and the three, which run as one batch
  // before the synthesize step: the contracts row reads the module map the architect writes.
  const at = names.indexOf('synthesis')
  assert.deepEqual(names.slice(at + 1, at + 5), ['architecture', 'verification', 'contracts', 'security'])
  // The measured baseline reaches the verification step alone.
  const twoRounds = await runIngest(SCENARIOS.coverageTwoRounds)
  const verification = PROMPT_OF(twoRounds, 'verification')
  assert.match(verification, /"parts"/)
  for (const other of ['architecture', 'contracts', 'security', 'synthesize']) {
    assert.ok(!PROMPT_OF(twoRounds, other).includes('"parts"'), `${other} sees no baseline`)
  }
  // The verification task names the architecture directory in the words the architecture task
  // names them (ORCH-111), before the baseline, so the JSON stays the tail of its line and
  // lifts out whole.
  const archDirWords = (/Architecture directory: \S+\./.exec(PROMPT_OF(twoRounds, 'architecture')) || [''])[0]
  assert.ok(archDirWords, 'the architecture task names the architecture directory')
  assert.ok(verification.includes(archDirWords), 'the verification task names the directory too')
  assert.match(verification, /Architecture directory: (?:\/proj)?\.factory\/specs\/architecture\./)
  const baselineLine = (verification.match(/The measured baseline: (.*)/) || ['', ''])[1].trim()
  assert.equal(typeof JSON.parse(baselineLine).parts, 'object', 'the baseline JSON stays whole')
  // The security task names the commit it reviews (WR-wf-ingest-2).
  assert.match(PROMPT_OF(run, 'security'), /The commit reviewed: h0\./)
  // A step that is not done stops the batch, failed for failed and blocked otherwise.
  const blocked = await runIngest({
    steps: { contracts: (r) => ({ ...r, status: 'blocked', summary: 'the contracts cannot be recovered', data: {} }) },
  })
  assert.match(blocked.result.summary, /The contracts step of the codebase stopped: the contracts cannot be recovered\./)
  assert.ok(!CLOSE_LINE(blocked).includes('--outcome failed'))
  assert.equal(NAMES(blocked).includes('synthesize'), false)
  // A failed synthesis step fails the run.
  const failed = await runIngest({
    steps: { synthesis: (r) => ({ ...r, status: 'failed', summary: 'no synthesis came' }) },
  })
  assert.equal(failed.result.status, 'failed')
  assert.match(failed.result.summary, /The synthesis of the codebase did not run to done/)
  assert.match(CLOSE_LINE(failed), /--outcome failed/)
})

// Where the synthesis steps find their inputs: the product spec directory, the module map and
// the recovered contracts named by the two tasks that write or read them (ORCH-129), the
// architect's row ahead of the rows that read its outputs (ORCH-135), and the review's task
// naming all three directories (ORCH-136).
test('syn::product_dirs: the contracts, domain and review tasks name where their inputs are', async () => {
  const run = await runIngest(SCENARIOS.clean)
  // The contracts task keeps its inventory sentence and gains the product spec directory and
  // the module map with the subsystem rule.
  const contracts = PROMPT_OF(run, 'contracts')
  assert.match(contracts, /Product spec directory: (?:\/proj\/)?\.factory\/specs\/product\./)
  assert.match(contracts, /Module map: (?:\/proj\/)?\.factory\/specs\/architecture\/modules\.toml; a contract's subsystem is the one it gives the contract's module in the map\./)
  assert.match(contracts, /Inventory: \/proj\/\.factory\/analysis\/codebase\/inventory\.md\./)
  // The domain task names the product spec directory and the recovered contracts under it.
  const domain = PROMPT_OF(run, 'synthesize')
  assert.match(domain, /Product spec directory: (?:\/proj\/)?\.factory\/specs\/product\./)
  assert.match(domain, /Recovered contracts: (?:\/proj\/)?\.factory\/specs\/product\/contracts\./)
  assert.match(domain, /Write the product domain specification of the codebase, after an ingest\./)
  // No other step's task names the product spec directory: the sentence is the two rows', not
  // the shared head's.
  for (const other of ['map', 'analyze-m-core', 'architecture', 'verification', 'security']) {
    assert.ok(!PROMPT_OF(run, other).includes('Product spec directory'), `${other} is named no product directory`)
  }
  // The review's task names the analysis directory first and the product spec directory last,
  // and keeps its items sentence when the frame gives no items (ORCH-136).
  const review = PROMPT_OF(run, 'review-adversary-l1-p1')
  assert.match(review, /Directories: \/proj\/\.factory\/analysis\/codebase, (?:\/proj\/)?\.factory\/specs\/architecture and (?:\/proj\/)?\.factory\/specs\/product\./)
  assert.match(review, /Account for each of: nothing\./)
  // A blocked architecture step dispatches none of the three rows that read its outputs: the
  // architect's row runs first and alone, and its stop stops the rest.
  const blocked = await runIngest({
    steps: { architecture: (r) => ({ ...r, status: 'blocked', summary: 'no architecture', data: {} }) },
  })
  assert.match(blocked.result.summary, /The architecture step of the codebase stopped: no architecture\./)
  const stopped = NAMES(blocked)
  for (const late of ['verification', 'contracts', 'security', 'synthesize']) {
    assert.equal(stopped.includes(late), false, `${late} is not dispatched when the architect stops`)
  }
  // A resume whose architecture is already done dispatches no architecture step and still the
  // rows it owes.
  const resumed = await runIngest(SCENARIOS.resumedMidSynthesize)
  assert.equal(NAMES(resumed).includes('architecture'), false)
  for (const owed of ['verification', 'contracts', 'security']) {
    assert.ok(NAMES(resumed).includes(owed), `${owed} still runs on the resume`)
  }
})

// ORCH-300: the tasks of the steps `contracts` and `synthesize` name no closing command and say
// so: each task line carries the script's one sentence and ends with it, so the methods' rule
// (`gate spec --only <part>` runs only when the task ends with that command) sends no agent to
// the gate unasked.
test('syn::no_closing_command: the contracts and domain tasks end with the no-closing-command sentence', async () => {
  const run = await runIngest(SCENARIOS.clean)
  const sentence = 'This task has no closing command: run no gate; `gates` is [].'
  const taskLine = (prompt, words) => prompt.split('\n').find((l) => l.includes(words)) || ''
  const contracts = taskLine(PROMPT_OF(run, 'contracts'), 'Recover the contracts the code implements')
  assert.ok(contracts, 'the contracts prompt carries no task line')
  assert.ok(contracts.endsWith(sentence), `the contracts task line ends: ${contracts.slice(-80)}`)
  const domain = taskLine(PROMPT_OF(run, 'synthesize'), 'Write the product domain specification')
  assert.ok(domain, 'the domain prompt carries no task line')
  assert.ok(domain.endsWith(sentence), `the domain task line ends: ${domain.slice(-80)}`)
})

// ---------------------------------------------------------------- the review loop (D8)

test('rev::loop: the used rounds bound the passes; the cap goes on to the close', async () => {
  // used 0: at most 2 passes. The cap is reached with the finding held: the run goes on to the
  // close, without --outcome failed.
  const atCap = await runIngest(SCENARIOS.reviewAtCap)
  assert.equal(CALLS(atCap, 'review-adversary-l1-p').length, 2)
  assert.equal(atCap.result.status, 'needs_human')
  assert.equal(atCap.result.review.outcome, 'blocked')
  assert.equal(atCap.result.review.reason, 'cap')
  assert.ok(!CLOSE_LINE(atCap).includes('--outcome failed'))
  // used 1: exactly one pass runs.
  const once = await runIngest({ rounds_used: 1, findings: { 'review-adversary-l1-p1': [finding({ key: 'code:k2' })] } })
  assert.equal(CALLS(once, 'review-adversary-l1-p').length, 1)
  assert.equal(once.result.review.reason, 'cap')
  // used 2: no pass at all, straight to the close.
  const none = await runIngest({ rounds_used: 2 })
  assert.equal(CALLS(none, 'review-adversary').length, 0)
  assert.equal(none.result.status, 'needs_human')
  // A fixer that stops is blocked with its summary.
  const fixer = await runIngest(SCENARIOS.reviewBlockedFixer)
  assert.match(fixer.result.summary, /no compiler/)
  assert.ok(!CLOSE_LINE(fixer).includes('--outcome failed'))
  // A fixer that fails outright fails the run (WR-wf-ingest-C2-1): the cause is the table's
  // 'not done', the close carries --outcome failed, and the wording is the table's.
  const failedFixer = await runIngest(SCENARIOS.reviewFailedFixer)
  assert.equal(failedFixer.result.status, 'failed')
  assert.match(failedFixer.result.summary, /The review correction of the recovered specifications did not run to done: the fixer fell over\./)
  assert.match(CLOSE_LINE(failedFixer), /--outcome failed/)
})

test('rev::routing: the fixers, their order, the coverage items, and the foreign owner', async () => {
  // One pass leaving three items unchecked routes the coverage findings by their item (RW P10).
  const ITEMS = ['.factory/analysis/codebase/module-core.md', '.factory/specs/architecture/overview.md', '.factory/specs/product/BC-1.md']
  const run = await runIngest({
    frame: { mode: 'project', source: '/proj', inventory: [], items: ITEMS },
    coverage: { 'review-adversary-l1-p1': ITEMS.map((item) => ({ item, state: 'skipped', note: 'not mine' })) },
    findings: { 'review-adversary-l1-p1': [finding({ owner: 'implementer' })] },
  })
  assert.ok(PROMPT_OF(run, 'fix-codebase-analyzer-l1-p1').includes('module-core.md'))
  assert.ok(PROMPT_OF(run, 'fix-architect-l1-p1').includes('overview.md'))
  assert.ok(PROMPT_OF(run, 'fix-product-owner-l1-p1').includes('BC-1.md'))
  assert.ok(NAMES(run).indexOf('fix-codebase-analyzer-l1-p1') < NAMES(run).indexOf('fix-product-owner-l1-p1'))
  // An item outside the two known roots goes to the product-owner; one that climbs goes there too.
  const mixed = await runIngest({
    frame: { mode: 'project', source: '/proj', inventory: [], items: ['../x'] },
    coverage: { 'review-adversary-l1-p1': [{ item: '../x', state: 'skipped', note: 'not mine' }] },
  })
  assert.ok(PROMPT_OF(mixed, 'fix-product-owner-l1-p1').includes('../x'))
  // A foreign owner alone: no fix step of any kind; the script disputes it and the run converges.
  const run2 = await runIngest({
    findings: { 'review-adversary-l1-p1': [finding({ owner: 'implementer', key: 'code:i1' })] },
  })
  assert.equal(CALLS(run2, 'fix-').length, 0)
  assert.equal(run2.result.review.outcome, 'converged')
  const reviewPrompt = PROMPT_OF(run2, 'review-adversary-l1-p2')
  assert.match(reviewPrompt, /"resolution":"disputed"/)
})

// ---------------------------------------------------------------- resume (5.2) and the reference path

test('resume::table: the rows of 5.2, the resumed map told to read its own file', async () => {
  // Killed in the map or a chain: the map is asked again, dirty, told of its inventory file.
  const resumed = await runIngest({ done: ['map', 'analyze-m-core'] })
  const mapPrompt = PROMPT_OF(resumed, 'map')
  assert.match(mapPrompt, /inventory\.md is in the analysis directory: return its table of modules\./)
  assert.match(mapPrompt, /Earlier work on this step may be on disk/)
  // The analysis already recorded is skipped; the review runs from pass 1.
  assert.equal(CALLS(resumed, 'analyze-m-core').length, 0)
  assert.ok(NAMES(resumed).includes('review-m-core-l1-p1'))
  // Killed in the synthesis batch: the pipeline and the gap rounds are skipped, the gate measured,
  // and the batch resumes from the steps that are not done.
  const midSynth = await runIngest(SCENARIOS.resumedMidSynthesize)
  assert.equal(CALLS(midSynth, 'coverage').length, 1)
  assert.equal(CALLS(midSynth, 'analyze-').length, 0)
  assert.equal(NAMES(midSynth).includes('synthesis'), false)
  assert.equal(NAMES(midSynth).includes('architecture'), false)
  assert.ok(NAMES(midSynth).includes('verification'))
  assert.ok(NAMES(midSynth).includes('synthesize'))
  // Killed between coverage and the chains: the pipeline runs its chains again.
  const afterCoverage = await runIngest({ done: ['map', 'coverage'] })
  assert.ok(CALLS(afterCoverage, 'analyze-m-core').length >= 1, 'the chains ran on the resume')
  assert.equal(CALLS(afterCoverage, 'coverage').length, 1)
  // Killed after the synthesize step, at the review with the rounds spent: no pass, then the close.
  const afterSynth = await runIngest({ done: ['synthesis', 'synthesize'], rounds_used: 2 })
  assert.equal(CALLS(afterSynth, 'analyze-').length, 0)
  assert.equal(CALLS(afterSynth, 'review-adversary').length, 0)
  assert.equal(afterSynth.result.review.reason, 'cap')
  assert.equal(afterSynth.result.status, 'needs_human')
  // Killed in the reference stages: disposition runs after port-analysis.
  const ref = await runIngest({ ref: 'libfoo', done: ['port-analysis'] })
  assert.equal(CALLS(ref, 'port-analysis').length, 0)
  assert.ok(NAMES(ref).includes('disposition'))
  // The pipeline row stays shut on the resume between the two reference stages: no map, no
  // chain step runs again (WR-wf-ingest-C1-3; the row's open keys on port-analysis).
  assert.equal(CALLS(ref, 'map').length, 0, 'the map ran again on the resume between the reference stages')
  assert.equal(CALLS(ref, 'analyze-').length, 0, 'a chain ran again on the resume between the reference stages')
  assert.equal(CALLS(ref, 'review-').length, 0, 'a chain review ran again on the resume between the reference stages')
})

test('resume::table: a resume past the gap rounds whose gate fails stops with the share and the remedy', async () => {
  const run = await runIngest(SCENARIOS.resumedPastGapRounds)
  // One measure, no gap chains (synthesis is done), and the stop names the share, the count and
  // the first uncited files, the directory to cite them in, and the command to run after
  // (WR-wf-ingest-9: the remedy is worded, not implied).
  assert.equal(CALLS(run, 'coverage').length, 1)
  assert.equal(CALLS(run, 'analyze-g-').length, 0)
  assert.match(run.result.summary, /The cited share is 0\.4, under 0\.8, with 41 files uncited/)
  assert.match(run.result.summary, /the first: src\/file0\.py, src\/file1\.py, src\/file2\.py\./)
  assert.match(run.result.summary, /Cite them in the analyses under \/proj\/\.factory\/analysis\/codebase,/)
  assert.match(run.result.summary, /then run \/vsdd-factory:ingest again; it measures the gate and closes the run\./)
  assert.ok(run.result.summary.length <= 600, 'the summary is at most 600')
  assert.ok(!CLOSE_LINE(run).includes('--outcome failed'))
})

test('path::reference: the reference row set, the root under .reference, a foreign frame, no frame', async () => {
  const ref = await runIngest(SCENARIOS.reference)
  assert.deepEqual(NAMES(ref), [
    'survey', 'map', 'analyze-m-core', 'review-m-core-l1-p1', 'port-analysis', 'disposition', 'close',
  ])
  assert.deepEqual(ref.phases, ['Survey', 'Map', 'Analyze', 'Reference', 'Close'])
  assert.equal(ref.result.subject, 'libfoo')
  assert.equal(ref.result.mode, 'reference')
  assert.equal(ref.result.status, 'done')
  assert.match(ref.result.summary, /recorded under/)
  // The reference tasks open with the reference's own scope and the clone under .reference/
  // (WR-wf-ingest-1: the survey's frame names the reference by its bare name).
  assert.match(PROMPT_OF(ref, 'analyze-m-core'), /Scope: libfoo\./)
  assert.match(PROMPT_OF(ref, 'analyze-m-core'), /Codebase root: \/proj\/\.reference\/libfoo\./)
  assert.ok(NAMES(ref).indexOf('port-analysis') < NAMES(ref).indexOf('disposition'), 'the disposition read a port analysis that did not exist yet')
  // A frame of another mode is a foreign frame: stopped, no step.
  const foreign = await runIngest(SCENARIOS.surveyForeignFrame)
  assert.match(foreign.result.summary, /framed a reference ingest; this run is a project ingest/)
  assert.equal(CALLS(foreign, 'map').length, 0)
  // A reference run whose frame names no source: the clone under .reference/ is the codebase
  // root, derived from the subject the run opened with.
  const absent = await runIngest({ ref: 'libfoo', frame: undefined })
  assert.match(PROMPT_OF(absent, 'map'), /Codebase root: \/proj\/\.reference\/libfoo\./)
  // An inventory that is not an array travels to the map as "none".
  const shaped = await runIngest(SCENARIOS.inventoryShaped)
  assert.match(PROMPT_OF(shaped, 'map'), /The file inventory by directory and language: "none"\./)
  // A project survey that names no project directory, its frame silent: no codebase root, the
  // run stops blocked before any step (WR-wf-ingest-C1-4; the guard is the project run's alone,
  // since a reference run derives its root from the subject it opened with).
  const rooted = await runIngest(SCENARIOS.projectDirEmpty)
  assert.match(rooted.result.summary, /a project ingest has no codebase root/)
  assert.equal(CALLS(rooted, 'map').length, 0)
})

// ---------------------------------------------------------------- close, budget, width, walls

test('close::word: the checkpoint word is the run word; --outcome failed only for failed', async () => {
  const done = await runIngest(SCENARIOS.reference)
  const okLine = CLERK_LINES(done).find((l) => l.includes('checkpoint ingest'))
  assert.ok(okLine && !okLine.includes('--outcome failed'))
  assert.equal(done.result.status, 'done')
  const failed = await runIngest(SCENARIOS.surveyOpenedRun)
  const failedLine = CLERK_LINES(failed).find((l) => l.includes('checkpoint ingest'))
  assert.match(failedLine, /--outcome failed/)
  // The silent close is asked once more; the second answer is the word.
  const once = await runIngest(SCENARIOS.closeSilent)
  assert.equal(once.result.status, 'done')
  assert.equal(NAMES(once).filter((n) => n === 'close').length, 1)
  assert.equal(NAMES(once).filter((n) => n === 'close-2').length, 1)
  // A thrown step fails the run and still closes, as failed.
  const thrown = await runIngest(SCENARIOS.throwingStep)
  assert.equal(thrown.result.status, 'failed')
  assert.match(thrown.result.summary, /The script stopped on an error: exploded/)
  assert.ok(CLERK_LINES(thrown).some((l) => l.includes('checkpoint ingest --run r1 --outcome failed --json')))
  // A missing tool at the close is named with its remedy.
  const lost = await runIngest(SCENARIOS.closeNotOnPath)
  assert.equal(lost.result.status, 'failed')
  assert.match(lost.result.summary, /vsdd_not_on_path: the session's shell snapshot failed/)
})

test('close::word: the tier_override guard and the unknown limit key stop the run', async () => {
  // A tier_override that is neither an object nor null stops before any step (WR-wf-ingest-6,
  // the guard; the scenario is no longer unused).
  // The dropped member is lost twice at the relay and named (ORCH-205); the
  // run is blocked at the survey, before any step.
  // Guard this row no longer reaches, and why: the script's own tier guard
  // (ingest.js, 'The survey answered no usable tier_override; ...', the very guard this
  // test's title names) heard the absent key before the relay demanded the member; every
  // value that would trip it now is one the schema's oneOf (typed object or null) refuses
  // at the clerk's own call, so no relayed survey carries one, and the guard stands as
  // defence. The scenario comment in ingest_scenario.mjs says the same of its shape.
  const bad = await runIngest(SCENARIOS.badTierOverride)
  assert.match(bad.result.summary, /The clerk's relay lost config\.tier_override\./)
  assert.equal(CALLS(bad, 'map').length, 0)
  assert.ok(!CLOSE_LINE(bad).includes('--outcome failed'))
  // An unknown limit key fails the run through the close, loudly.
  const limits = await runIngest(SCENARIOS.unknownLimit)
  assert.equal(limits.result.status, 'failed')
  assert.match(limits.result.summary, /Unknown limit key "bogus_limit" from the survey\./)
  assert.match(CLOSE_LINE(limits), /--outcome failed/)
})

test('limits::budget: the spent budget blocks, eight chains run at once, a slow chain holds nothing back', async () => {
  const budget = await runIngest(SCENARIOS.agentBudget)
  assert.match(budget.result.summary, /budget for this run is spent/)
  assert.ok(!CLOSE_LINE(budget).includes('--outcome failed'))
  // The budget refusing at a correction is a blocked run, not a failed one (WR-wf-ingest-C2-1):
  // with four agents the charge is spent at the chain's fixer, whose made(blocked, agent_budget)
  // is the cause table's blocked row.
  const atCorrection = await runIngest({
    limits: { agents: 4 },
    findings: { 'review-m-core-l1-p1': [finding()] },
  })
  assert.equal(atCorrection.error, null, String(atCorrection.error))
  assert.equal(atCorrection.result.status, 'needs_human', atCorrection.result.summary)
  assert.match(atCorrection.result.summary, /^The correction of m-core stopped: The agent budget for this run is spent\.$/,
    'the budget refusal at the correction is not the table\'s blocked row')
  assert.ok(!CLOSE_LINE(atCorrection).includes('--outcome failed'))
  // The refusal is the fixer's own: the review of the chain ran, the refused fixer made no call.
  assert.ok(NAMES(atCorrection).includes('review-m-core-l1-p1'))
  assert.equal(CALLS(atCorrection, 'fix-').length, 0)
  // Thirty chains: the workers of WIDTH = 8 hold the step calls in flight at eight.
  const tracked = await runIngest({
    trackWidth: true,
    steps: { map: (r) => ({ ...r, data: { modules: Array.from({ length: 30 }, (_, i) => modRow({ name: `M${i}`, paths: [`p${i}/**`] })) } }) },
  })
  assert.equal(tracked.error, null, String(tracked.error))
  assert.ok(tracked.widthMax <= 8, `more than eight step calls were in flight: ${tracked.widthMax}`)
  assert.ok(tracked.widthMax > 1, `the chains never overlapped: ${tracked.widthMax}`)
  // Nine chains, the first slow: the ninth starts before the first ends (probe P10-5: no
  // batches, one shared queue — a batch of eight would wait for the slow chain).
  const events = []
  const steps = {}
  for (let i = 0; i < 9; i++) {
    steps[`analyze-m-m${i}`] = async (r) => {
      events.push(`start ${i}`)
      if (i === 0) await new Promise((resolve) => setTimeout(resolve, 60))
      events.push(`end ${i}`)
      return r
    }
  }
  const nine = await runIngest({
    steps,
    mapModules: Array.from({ length: 9 }, (_, i) => modRow({ name: `M${i}`, paths: [`p${i}/**`] })),
  })
  assert.equal(nine.error, null, String(nine.error))
  assert.equal(events.filter((e) => e === 'start 0').length, 1)
  assert.ok(events.indexOf('start 8') < events.indexOf('end 0'),
    `the slow first chain held back the ninth: ${events.join(', ')}`)
})

test('walls::summaries: a walled plant reaches no fixer, clerk or label, in a chain and in the review', async () => {
  const MARK = 'HS-007-walled-scenario-text-marker'
  const NOTE = 'the fixer note marker HS-007-note-marker'
  const run = await runIngest(SCENARIOS.walled)
  assert.equal(run.error, null, String(run.error))
  // The plants rode the two reviewers' answers (the marker is legitimately in these results).
  const planted = (run.calls || []).filter((c) => /review-m-core-l1-p1|review-adversary-l1-p1/.test(c.label || ''))
  assert.equal(planted.length, 2, 'both reviewers ran')
  for (const call of planted) {
    assert.ok(JSON.stringify(call.result.data.findings).includes(MARK), 'the plant is missing')
  }
  // The walled findings' text reaches no other prompt and no label: the chain's fixer saw the
  // plain finding only, the review's fixer was not asked at all, and no clerk or label carries
  // it — neither from a finding, nor from a fixer's or the audit's own summary, which the
  // scenario poisoned with the marker.
  const chainFixer = PROMPT_OF(run, 'fix-m-core-l1-p1')
  assert.ok(chainFixer, 'the chain fixer ran')
  assert.ok(!chainFixer.includes(MARK), 'the fixer prompt carries the walled marker')
  assert.ok(chainFixer.includes('code:m-core:plain'), 'the plain finding reached its fixer')
  assert.equal(CALLS(run, 'fix-').length, 1, 'the chain fixer ran once, the review loop none')
  for (const call of run.calls || []) {
    const label = call.label || ''
    if (/review-m-core-l1-p1|review-adversary-l1-p1/.test(label)) continue
    assert.ok(!call.prompt.includes(MARK), `a prompt carries the marker: ${label}`)
    assert.ok(!label.includes(MARK), `the label ${label} carries the marker`)
  }
  // The claims the next reviewer sees carry the key and resolution, never a note, title or summary;
  // the fixer's disputed note stays in the step record.
  const nextChain = PROMPT_OF(run, 'review-m-core-l1-p2')
  assert.match(nextChain, /"resolution":"held"/)
  assert.match(nextChain, /"resolution":"disputed"/)
  for (const fragment of ['"note"', '"title"', '"observed"', NOTE]) {
    assert.ok(!nextChain.includes(fragment), `the claim carries ${fragment}`)
  }
})

test('scenario::background_sentences: the tie to the shipped clerk file', async () => {
  // The scenario's relay check is only as alive as the sentence is: it is read from the shipped
  // clerk file, and the contract would fail did the file lose it.
  assert.match(BACKGROUND_SENTENCES, /moved to the background/)
  assert.match(BACKGROUND_SENTENCES, /it re-attaches\. Otherwise wait for it, as the notice says\.$/)
})

test('cov::joined: the hub’s joined metrics drive the coverage step (the widening’s WR-hub-gates-4)', async () => {
  // The joined answer rides the relay like one member's: its coverage keys
  // are read, a pass closes the run, and a failed join opens the gap chain
  // on the member-path prefixed names.
  const joinedPass = {
    ok: true, error: '', gate: 'ingest', subject: 'ingest', passed: true,
    state: 'joined', sha: 'h0', evidence: 'e', failures: [],
    metrics: {
      repos: [
        { repo: 'api', passed: true, sha: 'a', failures: 0 },
        { repo: 'web', passed: true, sha: 'b', failures: 0 },
      ],
      share: 1, threshold: 0.8, uncited: [], uncited_total: 0,
    },
  }
  const pass = await runIngest({ ...SCENARIOS.clean, gates: [joinedPass] })
  assert.equal(pass.error, null, String(pass.error))
  assert.deepEqual(pass.problems, [])
  assert.equal(pass.result.coverage.threshold, 0.8)
  const joinedFail = {
    ...joinedPass,
    passed: false,
    sha: 'h1',
    failures: ['api: the cited share is 0.5 (1 of 2)'],
    metrics: {
      ...joinedPass.metrics,
      repos: [{ repo: 'api', passed: false, sha: 'a', failures: 1 }],
      share: 0.5,
      uncited: ['repos/api/app.py', 'repos/web é/lib.py'],
      uncited_total: 2,
    },
  }
  const run = await runIngest({ ...SCENARIOS.clean, gates: [joinedFail, joinedPass] })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(run.problems, [])
  assert.equal(run.result.coverage.rounds, 1, run.result.summary)
  assert.match(PROMPT_OF(run, 'analyze-g-r1-c1'), /repos\/api\/app\.py/)
})
