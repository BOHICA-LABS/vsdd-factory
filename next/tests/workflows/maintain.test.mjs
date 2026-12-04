// The maintain workflow's own tests, over the shipped script by way of its
// scenario module (plan widen/wave-4/wf-maintain.md 7). Run:
//   node --test tests/workflows/maintain.test.mjs
// A refusal test first shows the input accepted.

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

// The results are built in the harness's vm realm: their arrays carry that
// realm's Array prototype, so array equality goes by JSON text.
const same = (a, b, why) => assert.equal(JSON.stringify(a), JSON.stringify(b), why)

import {
  BOOM_CHILD, NEEDS_HUMAN_CHILD, SCENARIOS, WALLED_MARKER, contract, finding, frame, newfix, refusedOf, runMaintain, sweep, survey, unit, RELAY_LOST, REFUSED_REASON,
} from './maintain_scenario.mjs'

// The done path's refusal word (the script's own sentence): the composer
// keeps it whole and cuts the reason around it.
const REFUSED_WORD = 'The sweeps ran, but the checkpoint refused the close: the run is not closed.'
import { HOLDERS, validateValue } from './harness.mjs'

const RESULT_SCHEMA = JSON.parse(
  fs.readFileSync(new URL('../../plugins/vsdd-factory/schemas/workflow-result.schema.json', import.meta.url), 'utf8'))

const KEYS = ['workflow', 'subject', 'status', 'summary', 'progress', 'decisions', 'next', 'counts',
  'agents', 'spent', 'report_only', 'sweeps', 'findings', 'stories']

test('result::paths: the keys and types of 3.2 on every path, against workflow-result', async () => {
  for (const name of ['clean', 'unknownSweep', 'refusedSurvey', 'gateOkFalse', 'blockedSweep',
    'reportOnly', 'closeSilentAlways', 'newfixRefused']) {
    const run = await runMaintain({ ...SCENARIOS[name] })
    assert.equal(run.error, null, `${name}: ${run.error}`)
    assert.deepEqual(run.problems, [], `${name}: ${JSON.stringify(run.problems)}`)
    const r = run.result
    assert.ok(r, `${name}: no result`)
    for (const key of KEYS) assert.ok(key in r, `${name}: the result carries no ${key}`)
    validateValue(RESULT_SCHEMA, r, name)
    assert.equal(r.workflow, 'maintain')
    assert.equal(r.subject, '')
    assert.equal(typeof r.report_only, 'boolean')
    assert.equal(typeof r.agents, 'number')
    assert.equal(typeof r.spent, 'number')
    assert.equal(typeof r.counts.agents, 'number')
    assert.equal(typeof r.counts.spikes, 'number')
    assert.equal(typeof r.sweeps.ran.length, 'number')
    assert.equal(typeof r.sweeps.skipped, 'object')
    assert.equal(typeof r.sweeps.unfinished, 'object')
    assert.equal(typeof r.findings.total, 'number')
    assert.equal(typeof r.findings.fixable, 'number')
    assert.equal(typeof r.findings.scenarios, 'number')
    assert.equal(typeof r.stories.started, 'number')
    assert.equal(typeof r.stories.delivered, 'number')
    assert.equal(typeof r.stories.waiting, 'number')
    assert.equal(typeof r.stories.stopped, 'number')
    assert.equal(typeof r.stories.skipped, 'number')
    assert.ok(r.summary.length <= 600, `${name}: the summary is over the cap`)
  }
  // A refusal that names its workflow is asked once more, and one call is
  // enough on the second (P4's "does not ask again").
  const run = await runMaintain({
    ...SCENARIOS.silentSurvey,
    survey: (s) => ({ ...s, ok: false, workflow: 'maintain', error: 'the frame refuses', run_id: '' }),
  })
  const surveys = run.calls.filter((c) => (c.prompt || '').includes('vsdd survey maintain'))
  assert.ok(surveys.length <= 2, `the survey was asked ${surveys.length} times`)
})

test('result::paths: ten stories and the result is still under 2,000 bytes', async () => {
  const run = await runMaintain({ ...SCENARIOS.tenStories })
  assert.equal(run.error, null, String(run.error))
  const size = JSON.stringify(run.result).length
  assert.ok(size < 2000, `the result is ${size} bytes with ten stories`)
  assert.equal(run.result.stories.started, 10)
  assert.equal(run.result.stories.delivered, 10)
})

test('open::usage: the names of the table, report_only a word, the remedy shown', async () => {
  // The accepted form first: one sweep name runs that sweep alone.
  const ok = await runMaintain({ ...SCENARIOS.words })
  assert.equal(ok.error, null, String(ok.error))
  assert.deepEqual(ok.problems, [], JSON.stringify(ok.problems))
  same(ok.result.sweeps.ran, ['measured-sweeps', 'docs-drift', 'accessibility'])
  // R1: a name of no row, a bad spelling, a report_only that is neither word.
  for (const [scenario, word] of [['unknownSweep', 'nosuch'], ['badSweepChar', '../x'], ['badReportOnly', 'yes']]) {
    const run = await runMaintain({ ...SCENARIOS[scenario] })
    assert.equal(run.error, null, String(run.error))
    assert.equal(run.result.status, 'failed', scenario)
    assert.ok(run.result.summary.length > 0, scenario)
    assert.equal(run.calls.length, 0, `${scenario}: the refusal ran a call`)
    void word
  }
  // The remedy is accepted.
  const remedy = await runMaintain({ ...SCENARIOS.words })
  assert.equal(remedy.result.status, 'done')
  // A foreign key=value word reads as a sweep name and is refused.
  const foreign = await runMaintain({ ...SCENARIOS.foreignWord })
  assert.equal(foreign.result.status, 'failed', foreign.result.summary)
  const refused = await runMaintain({ args: 'docs-drift intent=bug-fix extra=1' })
  assert.equal(refused.result.status, 'failed')
  assert.ok(refused.result.summary.includes('intent=bug-fix'), refused.result.summary)
  // repo is passed to the survey as --repo (P8).
  const repo = await runMaintain({ args: { repo: 'api' } })
  const surveyLine = repo.calls.find((c) => (c.prompt || '').includes('vsdd survey maintain'))
  assert.ok(/vsdd survey maintain --repo api --wait 540 --json/.test(surveyLine.prompt.split('\n').pop()))
  // An unsafe repo word is an early block, before any call (5.4 (1)): no
  // bare '--repo' reaches the survey's command line.
  const unsafe = await runMaintain({ args: { repo: 'two words' } })
  assert.equal(unsafe.result.status, 'failed', unsafe.result.summary)
  assert.equal(unsafe.calls.length, 0, 'the unsafe repo was refused after a call')
  assert.ok(unsafe.result.summary.includes('repo'), unsafe.result.summary)
  const repoRemedy = await runMaintain({ args: { repo: 'two-words' } })
  assert.equal(repoRemedy.result.status, 'done', repoRemedy.result.summary)
  // report_only=true rides too.
  const ro = await runMaintain({ args: { report_only: 'true', repo: 'api' } })
  const roLine = ro.calls.find((c) => (c.prompt || '').includes('vsdd survey maintain'))
  assert.ok(/vsdd survey maintain --report-only --repo api --wait 540 --json/.test(roLine.prompt.split('\n').pop()))
})

test('args::forms: the words, the object and the array give one sweep list', async () => {
  const words = await runMaintain({ ...SCENARIOS.words })
  const object = await runMaintain({ ...SCENARIOS.objectArgs })
  const single = await runMaintain({ ...SCENARIOS.arrayOne })
  assert.equal(words.error, null, String(words.error))
  assert.equal(object.error, null, String(object.error))
  assert.equal(single.error, null, String(single.error))
  same(words.result.sweeps.ran, object.result.sweeps.ran)
  same(single.result.sweeps.ran, ['docs-drift'])
  // The comma form (1.4 row 3's first form), as text and in an object.
  const comma = await runMaintain({ args: 'docs-drift,accessibility' })
  assert.equal(comma.error, null, String(comma.error))
  same(comma.result.sweeps.ran, words.result.sweeps.ran, 'the comma text form ran another list')
  const commaObject = await runMaintain({ args: { sweeps: 'docs-drift,accessibility' } })
  assert.equal(commaObject.error, null, String(commaObject.error))
  same(commaObject.result.sweeps.ran, words.result.sweeps.ran, 'the comma object form ran another list')
  // The asked names narrow the due list: the frame's nine run otherwise.
  const all = await runMaintain({ ...SCENARIOS.clean })
  for (const name of frame().sweeps.map((e) => e.name)) {
    assert.ok(all.result.sweeps.ran.includes(name), `${name} did not run`)
  }
  assert.ok(all.result.sweeps.ran.includes('scenario-freshness-b1'), 'no evaluator step for the batch')
})

test('open::survey: asked once more when silent, the remedy of a refusal with no run', async () => {
  // Silent: the answer that printed nothing is asked once more.
  const silent = await runMaintain({ ...SCENARIOS.silentSurvey })
  assert.equal(silent.error, null, String(silent.error))
  assert.equal(silent.result.status, 'blocked')
  const surveys = silent.calls.filter((c) => (c.prompt || '').includes('vsdd survey maintain'))
  assert.equal(surveys.length, 2, 'the silent survey was not asked once more')
  // A refusal with no run_id: blocked, the first 600 characters of error.
  const refused = await runMaintain({ ...SCENARIOS.refusedSurvey })
  assert.equal(refused.result.status, 'blocked')
  assert.ok(refused.result.summary.startsWith('the frame refuses'), refused.result.summary)
  assert.equal(refused.calls.filter((c) => (c.prompt || '').includes('checkpoint')).length, 0)
  // An unmet precondition with no run: the same path.
  const unmet = await runMaintain({ ...SCENARIOS.unmetNoRun })
  assert.equal(unmet.result.status, 'blocked')
  assert.ok(unmet.result.summary.includes('project_ready'), unmet.result.summary)
  // The missing tool: the one sentence, blocked.
  const notOnPath = await runMaintain({ ...SCENARIOS.surveyNotOnPath })
  assert.equal(notOnPath.result.status, 'blocked')
  assert.ok(notOnPath.result.summary.startsWith('vsdd_not_on_path:'), notOnPath.summary)
  // An opened run that fails: the checkpoint carries --outcome failed.
  const opened = await runMaintain({ ...SCENARIOS.openedRunFailure })
  assert.equal(opened.result.status, 'failed')
  const failedClose = opened.calls.find((c) => (c.prompt || '').includes('--outcome failed'))
  assert.ok(failedClose, 'the failed run closed without --outcome failed')
})

test('open::frame: every key of config.frame is typed, one refusal a key', async () => {
  // frameAbsent passes the schema (the key present and empty) and reaches the
  // relay's lostKey ('The clerk's relay lost config.frame.'); the five frames
  // that are objects reach the script's own sentence, one refusal a key.
  for (const name of ['frameAbsent', 'frameNoBoolean', 'frameNoSweeps',
    'frameEntryNoInputs', 'frameForeignName', 'frameNoSkipped']) {
    const run = await runMaintain({ ...SCENARIOS[name] })
    assert.equal(run.error, null, `${name}: ${run.error}`)
    assert.equal(run.result.status, 'blocked', name)
    assert.ok(run.result.summary.includes('config.frame.'), `${name}: ${run.result.summary}`)
    // No sweep ran, no story started.
    same(run.result.sweeps.ran, [], name)
    assert.equal(run.result.stories.started, 0, name)
  }
  // A frame that is no object at all is refused before the script hears of
  // it: the survey's schema types config.frame as an object (ORCH-205), so
  // the harness's own validation of the canned answer refuses, named.
  // Guards this row no longer reaches, and why: maintain.js's frame guard
  // `!frame || typeof frame !== 'object' || Array.isArray(frame)`
  // ('The survey answered no usable config.frame.report_only, ...') heard a
  // relayed survey whose config.frame was 'yes' or null; no relayed survey
  // carries one now, so the guard's no-object arm stands as defence. Its
  // typing arms are still reached by frameNoBoolean, frameNoSweeps,
  // frameEntryNoInputs and frameNoSkipped above.
  for (const name of ['frameNoObject', 'frameNull']) {
    const run = await runMaintain({ ...SCENARIOS[name] })
    assert.ok(run.error, `${name}: no refusal`)
    assert.match(String(run.error), /survey\.config\.frame: expected an object$/, name)
    assert.equal(run.result, null, name)
  }
})

test('path::fixes: row 1 in order, the contract of 3.3 held', async () => {
  const run = await runMaintain({ ...SCENARIOS.clean })
  assert.equal(run.error, null, String(run.error))
  assert.deepEqual(run.problems, [], JSON.stringify(run.problems))
  assert.equal(run.result.status, 'done')
  // 3.4's order: the relay and the need-nothing steps first, the followers
  // second, the fix stories after them.
  const indexOf = (frag) => run.calls.findIndex((c) => (c.prompt || '').includes(frag))
  const gate = indexOf('gate sweep')
  const docs = indexOf('Method: docs-drift.')
  const triage = indexOf('Method: security-review.')
  const fresh = indexOf('Method: holdout-eval.')
  const newFix = indexOf('story new-fix')
  assert.ok(gate >= 0 && docs >= 0 && triage >= 0 && fresh >= 0 && newFix >= 0, 'a stage is missing')
  assert.ok(gate < triage, 'the triage ran before the relay returned')
  assert.ok(docs < triage, 'docs-drift is not in the first batch beside the relay')
  assert.ok(fresh < newFix, 'the tree sweep ran after new-fix')
  assert.ok(triage < newFix, 'the follower ran after new-fix')
  // The followers ran in one second batch: the auditor output rode in the
  // triage prompt, the collected file in the signals prompt.
  const triagePrompt = run.calls[triage].prompt
  assert.ok(triagePrompt.includes('3 vulnerable dependencies'), 'the audit output did not ride')
  assert.ok(triagePrompt.includes('Review rules: none.'), 'the review rules line is missing')
})

test('sweeps::worked: the worked examples, cell by cell', async () => {
  // sweeps=docs-drift: that step alone, no relay.
  const docs = await runMaintain({ args: 'docs-drift' })
  same(docs.result.sweeps.ran, ['docs-drift'])
  assert.equal(docs.calls.some((c) => (c.prompt || '').includes('vsdd gate sweep')), false, 'the relay ran beside docs-drift')
  // sweeps=dependency-triage: the relay, then triage only when audit failed.
  const triage = await runMaintain({ args: 'dependency-triage' })
  same(triage.result.sweeps.ran, ['measured-sweeps', 'dependency-triage'])
  // audit in metrics.skipped: skipped, with its reason.
  const skipped = await runMaintain({ args: 'dependency-triage', sweeps: [sweep(1, { metrics: { checks: { collect: { passed: true, files: [] } }, skipped: { audit: 'not built yet' }, fixable: [] } })] })
  assert.equal(skipped.result.sweeps.skipped['dependency-triage'], 'not built yet')
  same(skipped.result.sweeps.ran, ['measured-sweeps'])
  // audit passed true: in neither list; collect passed with no files: no
  // signals step. Each not-due follower is named in skipped, with the why.
  const passed = await runMaintain({ args: 'dependency-triage post-release-signals', sweeps: [sweep(1, { metrics: { checks: { audit: { passed: true, output: '' }, collect: { passed: true, files: [] } }, skipped: {}, fixable: [] } })] })
  same(passed.result.sweeps.ran, ['measured-sweeps'])
  assert.ok(!('dependency-triage' in passed.result.sweeps.unfinished))
  assert.ok(!('post-release-signals' in passed.result.sweeps.unfinished))
  assert.equal(passed.result.sweeps.skipped['dependency-triage'], 'the audit reported nothing')
  assert.equal(passed.result.sweeps.skipped['post-release-signals'], 'the collect check passed with no files')
  // collect with one file: one signals step.
  const signals = await runMaintain({ args: 'post-release-signals' })
  same(signals.result.sweeps.ran, ['measured-sweeps', 'post-release-signals'])
  const brief = signals.calls.find((c) => (c.prompt || '').includes('Method: discovery.'))
  assert.ok(brief.prompt.includes('.factory/research/inputs/support/2026-12-01.txt'), 'the collected files did not ride')
  // The brief rides as JSON, named once (WR-wf-maintain-11).
  assert.equal((brief.prompt.match(/[Bb]rief:/g) || []).length, 1, brief.prompt)
  assert.ok(brief.prompt.includes(`Brief: ${JSON.stringify('/proj/.factory/specs/product/brief.md')}.`),
    brief.prompt)
  // An empty brief list reads none (WR-wf-maintain-11).
  const bareFrame = frame()
  bareFrame.sweeps.find((e) => e.name === 'post-release-signals').inputs.brief = []
  const bare = await runMaintain({
    args: 'post-release-signals',
    survey: (s) => ({ ...s, config: { ...s.config, frame: bareFrame } }),
  })
  const bareCall = bare.calls.find((c) => (c.prompt || '').includes('Method: discovery.'))
  assert.ok(bareCall, 'no signals step for an empty brief')
  assert.ok(bareCall.prompt.includes('Brief: "none".'), bareCall.prompt)
  assert.equal((bareCall.prompt.match(/[Bb]rief:/g) || []).length, 1, bareCall.prompt)
  // sweeps=accessibility: the relay, then that step; the relay not ok:
  // unfinished, unmeasured.
  const acc = await runMaintain({ args: 'accessibility' })
  same(acc.result.sweeps.ran, ['measured-sweeps', 'accessibility'])
  const blocked = await runMaintain({ args: 'accessibility', sweeps: [sweep(1, { ok: false, error: 'the sweep refused' })] })
  assert.equal(blocked.result.sweeps.unfinished['accessibility'], 'unmeasured')
  assert.equal(blocked.result.sweeps.unfinished['measured-sweeps'], 'blocked')
  // sweeps=risks-and-assumptions: the relay beside that step.
  const risks = await runMaintain({ args: 'risks-and-assumptions' })
  same(risks.result.sweeps.ran, ['measured-sweeps', 'risks-and-assumptions'])
  // The risks task judges the inputs it is given (WR-wf-maintain-11).
  const risksCall = risks.calls.find((c) => (c.prompt || '').includes('Method: risk-sweep.'))
  assert.ok(risksCall, 'the risks step never ran')
  assert.ok(risksCall.prompt.includes('Judge every risk and assumption in them.'), risksCall.prompt)
  // The evaluator's batches: one step a batch, and the reviewer beside them.
  const fresh = await runMaintain({ args: 'scenario-freshness' })
  assert.ok(fresh.result.sweeps.ran.includes('scenario-freshness-b1'))
  assert.ok(fresh.result.sweeps.ran.includes('scenario-freshness'))
  const evaluator = fresh.calls.find((c) => (c.label || '').includes('scenario-freshness-b1'))
  assert.ok(evaluator.prompt.includes('Scenario ids: ["HS-001"]'), evaluator.prompt)
  assert.ok(evaluator.prompt.includes('Subject: maintain.'), 'the subject line is missing')
  assert.ok(evaluator.prompt.includes('env start --subject maintain --head g1'), 'the product start line is missing')
  // One reason a measured state (WR-wf-maintain-C1-2): over gateAuditPassed
  // the collect check failed; over checks {} neither was measured.
  const auditPass = await runMaintain({ ...SCENARIOS.gateAuditPassed, args: 'dependency-triage post-release-signals' })
  assert.equal(auditPass.result.sweeps.skipped['dependency-triage'], 'the audit reported nothing')
  assert.equal(auditPass.result.sweeps.skipped['post-release-signals'], 'the collect check failed')
  const none = await runMaintain({
    args: 'dependency-triage post-release-signals',
    sweeps: [sweep(1, { metrics: { checks: {}, skipped: {}, fixable: [] } })],
  })
  assert.equal(none.result.sweeps.skipped['dependency-triage'], 'no audit was measured')
  assert.equal(none.result.sweeps.skipped['post-release-signals'], 'no collect check was measured')
  // The close counts the due sweeps, not the ran entries: the evaluator
  // batches' step names are no rows of the frame (WR-wf-maintain-11).
  const whole = await runMaintain({ ...SCENARIOS.clean })
  assert.match(whole.result.summary, /Maintenance: 9 of 9 sweeps ran/, whole.result.summary)
  const twinFrame = frame()
  twinFrame.sweeps.find((e) => e.name === 'scenario-freshness').inputs.batches = [['HS-001'], ['HS-002']]
  const twin = await runMaintain({ survey: (s) => ({ ...s, config: { ...s.config, frame: twinFrame } }) })
  assert.ok(twin.result.sweeps.ran.includes('scenario-freshness-b2'), 'no second batch ran')
  assert.match(twin.result.summary, /Maintenance: 9 of 9 sweeps ran/, twin.result.summary)
})

test('sweeps::gate: a gate result the script cannot read, and its followers', async () => {
  // ok false: the relay unfinished as blocked, the followers unmeasured.
  const refused = await runMaintain({ ...SCENARIOS.gateOkFalse })
  assert.equal(refused.result.sweeps.unfinished['measured-sweeps'], 'blocked')
  assert.equal(refused.result.sweeps.unfinished['dependency-triage'], 'unmeasured')
  assert.equal(refused.result.sweeps.unfinished['accessibility'], 'unmeasured')
  // metrics not an object: unreadable; the followers not started.
  const noObject = await runMaintain({ ...SCENARIOS.gateMetricsNoObject })
  assert.equal(noObject.result.sweeps.unfinished['measured-sweeps'], 'unreadable')
  assert.equal(noObject.result.sweeps.unfinished['dependency-triage'], 'unmeasured')
  // audit.output no string, collect.files not strings: the same row.
  const badOutput = await runMaintain({ ...SCENARIOS.gateAuditOutputNoString })
  assert.equal(badOutput.result.sweeps.unfinished['measured-sweeps'], 'unreadable')
  const badFiles = await runMaintain({ ...SCENARIOS.gateCollectFilesNoStrings })
  assert.equal(badFiles.result.sweeps.unfinished['measured-sweeps'], 'unreadable')
  // A bad sha leaves the three tree sweeps unmeasured (ORDER.md 9.5's ruling).
  const badSha = await runMaintain({ sweeps: [sweep(1, { sha: 'has spaces' })] })
  for (const name of ['scenario-freshness', 'accessibility', 'design-drift']) {
    assert.equal(badSha.result.sweeps.unfinished[name], 'unmeasured', name)
  }
  assert.equal(badSha.result.sweeps.unfinished['measured-sweeps'], undefined)
})

test('sweeps::paths_are_data: a path with a quote, a dollar, a newline and an accent', async () => {
  const tricky = frame({
    tree: "/proj/wéird tree'dir$(whoami)\nsecond line",
  })
  const run = await runMaintain({
    survey: (s) => ({ ...s, config: { ...s.config, frame: tricky } }),
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'done', run.result.summary)
  const docs = run.calls.find((c) => (c.label || '').includes('· docs-drift'))
  assert.ok(docs.prompt.includes('/proj/wéird'), 'the tree did not ride in the task')
  // The clerk's commands stay the four plain commands: the awkward path
  // rides in no command line (5.1, paths are data).
  for (const call of run.calls.filter((c) => c.agentType === 'vsdd-factory:clerk')) {
    const line = (call.prompt || '').split('\n').pop()
    assert.match(line, /^vsdd (-C [^ ]+ )?(survey maintain|gate sweep|story new-fix|checkpoint maintain) /,
      `the clerk was given a command that is none of the table's: ${line}`)
    assert.ok(!line.includes('wéird') && !line.includes("'"), `the command carries task text: ${line}`)
  }
})

test('path::report_only: the sweeps alone, whatever the survey lists', async () => {
  for (const name of ['reportOnly', 'reportOnlyImplied']) {
    const run = await runMaintain({ ...SCENARIOS[name] })
    assert.equal(run.error, null, String(run.error))
    assert.equal(run.result.report_only, true, name)
    assert.equal(run.result.stories.started, 0, `${name}: report-only started units`)
    assert.equal(run.calls.some((c) => (c.prompt || '').includes('vsdd story new-fix')), false, `${name}: new-fix ran`)
    assert.ok(run.result.sweeps.ran.includes('measured-sweeps'), name)
    assert.equal(run.result.status, 'done', name)
  }
})

test('stories::calls: two runStories calls, no unit started twice, the charge kept', async () => {
  // The survey lists S-9.01 and new-fix drafts it again: started once.
  const run = await runMaintain({
    survey: (s) => ({ ...s, units: [unit('S-9.01')] }),
    fixes: [newfix({ units: [unit('S-9.01'), unit('S-9.02')] })],
  })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.stories.started, 2, JSON.stringify(run.result.stories))
  // agents is the script's own calls; spent counts the children (RX P2).
  assert.ok(run.result.spent > run.result.agents, 'the children were not charged')
  // A child that throws is charged its budget: spent - agents >= 40, and
  // the child is stopped, never delivered.
  const charged = await runMaintain({
    survey: (s) => ({ ...s, limits: { agents: 900, story_agents: 40, stories_per_run: 4, spikes_per_run: 6 } }),
    fixes: [newfix({ units: [unit('S-9.01')] })],
    workflows: { 'vsdd-factory:story': BOOM_CHILD },
  })
  assert.equal(charged.error, null, String(charged.error))
  assert.equal(charged.result.stories.stopped, 1, JSON.stringify(charged.result.stories))
  assert.ok(charged.result.spent - charged.result.agents >= 40,
    `the thrown child was not charged: spent ${charged.result.spent}, agents ${charged.result.agents}`)
  // The budget spent before the batch: the units that do not fit are
  // skipped, loudly, none started.
  const tight = await runMaintain({
    survey: (s) => ({
      ...s,
      units: [unit('S-9.01'), unit('S-9.02')],
      limits: { agents: 3, story_agents: 40, stories_per_run: 4, spikes_per_run: 6 },
    }),
  })
  assert.equal(tight.error, null, String(tight.error))
  assert.equal(tight.result.stories.started, 2, JSON.stringify(tight.result.stories))
  assert.equal(tight.result.stories.skipped, 2, JSON.stringify(tight.result.stories))
  assert.equal(tight.result.stories.delivered, 0)
})

test('path::waiting: the counts by child status', async () => {
  const run = await runMaintain({ ...SCENARIOS.storiesWaiting })
  assert.equal(run.result.stories.started, 1, 'a delivered unit started again')
  assert.equal(run.result.stories.delivered, 1)
  assert.equal(run.result.stories.waiting, 0)
  // The evaluator's three scores, 0.4 must-pass and 0.9 twice at the
  // default thresholds: the tool's rule counts the must-pass floor, the
  // mean and the spread: three (the plan's worked two missed the spread).
  const scored = await runMaintain({ ...SCENARIOS.scoresLow })
  assert.equal(scored.result.findings.scenarios, 3, JSON.stringify(scored.result.findings))
  // A child that fails is stopped, never delivered: the counts follow the
  // child statuses.
  const failedChild = await runMaintain({
    survey: (s) => ({ ...s, units: [unit('S-9.01')] }),
    workflows: { 'vsdd-factory:story': BOOM_CHILD },
  })
  assert.equal(failedChild.error, null, String(failedChild.error))
  assert.equal(failedChild.result.stories.delivered, 0)
  assert.equal(failedChild.result.stories.stopped, 1)
  // A child that answers needs_human is counted waiting.
  const waitingChild = await runMaintain({
    survey: (s) => ({ ...s, units: [unit('S-9.05')] }),
    fixes: [newfix({ units: [] })],
    workflows: { 'vsdd-factory:story': NEEDS_HUMAN_CHILD },
  })
  assert.equal(waitingChild.error, null, String(waitingChild.error))
  assert.equal(waitingChild.result.stories.waiting, 1, JSON.stringify(waitingChild.result.stories))
  assert.equal(waitingChild.result.stories.delivered, 0)
  assert.equal(waitingChild.result.stories.stopped, 0)
})

test('path::unfinished: a sweep that stops names itself, the others finish', async () => {
  const run = await runMaintain({ ...SCENARIOS.blockedSweep })
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.sweeps.unfinished['docs-drift'], 'blocked')
  assert.ok(run.result.sweeps.ran.includes('measured-sweeps'))
  assert.ok(run.result.sweeps.ran.includes('pattern-consistency'))
  // A lost step: the run failed once the siblings are in (5.1).
  const dead = await runMaintain({ ...SCENARIOS.gateDead })
  assert.equal(dead.result.status, 'failed')
  assert.equal(dead.result.sweeps.unfinished['docs-drift'], 'unreadable')
  assert.ok(dead.calls.some((c) => (c.prompt || '').includes('--outcome failed')))
})

test('fixes::answers: the new-fix rows of 5.1', async () => {
  const refused = await runMaintain({ ...SCENARIOS.newfixRefused })
  assert.equal(refused.result.status, 'blocked')
  assert.ok(refused.result.summary.includes('not on disk'), refused.result.summary)
  // A unit with no id: unfinished, loudly, and no child for it.
  const noId = await runMaintain({ ...SCENARIOS.newfixNoId, fixes: [newfix({ units: [unit('')] })] })
  assert.equal(noId.result.status, 'blocked')
  assert.equal(noId.result.stories.started, 0)
})

test('close::word: the checkpoint word is the run word, failed alone carries --outcome failed', async () => {
  // Blocked: no --outcome failed (3.2 E, the last rows without).
  const blocked = await runMaintain({ ...SCENARIOS.closeBlocked })
  assert.equal(blocked.result.status, 'blocked')
  for (const call of blocked.calls.filter((c) => (c.prompt || '').includes('checkpoint maintain'))) {
    assert.ok(!(call.prompt || '').includes('--outcome failed'), 'the blocked close carried --outcome failed')
  }
  // The checkpoint silent twice: failed, the one sentence.
  const silent = await runMaintain({ ...SCENARIOS.closeSilentAlways })
  assert.equal(silent.result.status, 'failed')
  assert.ok(silent.result.summary.startsWith('The checkpoint did not answer for run r1'), silent.result.summary)
  // The missing tool on the close: the prelude's sentence.
  const notOnPath = await runMaintain({ ...SCENARIOS.closeNotOnPath })
  assert.equal(notOnPath.result.status, 'failed')
  assert.ok(notOnPath.result.summary.startsWith('vsdd_not_on_path:'), notOnPath.result.summary)
  // Silent once, answered by close-2.
  const once = await runMaintain({ ...SCENARIOS.closeSilentOnce })
  assert.equal(once.result.status, 'done')
  const closes = once.calls.filter((c) => (c.label || '').includes('· close'))
  assert.equal(closes.length, 2, 'the close was not asked once more')
  // A throw after the run id is known is the close's too: --outcome
  // failed, the run never left open (3.2 E, as story.js).
  const thrown = await runMaintain({ ...SCENARIOS.unknownLimit })
  assert.equal(thrown.error, null, String(thrown.error))
  assert.equal(thrown.result.status, 'failed', thrown.result.summary)
  assert.ok(thrown.result.summary.includes('bogus_limit'), thrown.result.summary)
  assert.ok(thrown.calls.some((c) => (c.prompt || '').includes('--outcome failed')),
    'the thrown run closed without --outcome failed')
})

test('close::silence: an empty error and the relay\'s lost-answer word are the silences', async () => {
  // Silence twice, spelled as an empty error: failed, the one sentence.
  for (const name of ['closeSilentAlways', 'closeSilentRelay']) {
    const run = await runMaintain({ ...SCENARIOS[name] })
    assert.equal(run.error, null, String(run.error))
    assert.equal(run.result.status, 'failed', `${name}: ${run.result.summary}`)
    assert.equal(run.result.summary,
      'The checkpoint did not answer for run r1; the run lock may still be held.',
      `${name}: ${run.result.summary}`)
    assert.equal(run.result.progress, false, name)
    same(run.result.decisions, [], name)
    const closes = run.calls.filter((c) => (c.label || '').includes('· close'))
    assert.equal(closes.length, 2, `${name}: the close was not asked twice`)
  }
  // Silent once, the relay's word beside it: still silence, asked again.
  const relay = await runMaintain({
    close: [
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'The clerk step returned nothing, twice.', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  })
  assert.equal(relay.result.status, 'failed')
  assert.ok(relay.result.summary.startsWith('The checkpoint did not answer for run r1'),
    relay.result.summary)
})

test('close::refusal: a close that refuses with a reason of its own is an answer', async () => {
  // The measured defect (ORCH-118): the checkpoint refuses with the fault
  // path's error; the run is failed and the reason is kept, asked once.
  const run = await runMaintain({ ...SCENARIOS.closeRefused })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.status, 'failed', run.result.summary)
  assert.ok(run.result.summary.endsWith(REFUSED_REASON),
    `the reason is not the summary's end: ${run.result.summary}`)
  assert.ok(run.result.summary.length <= 600, 'the summary is over the cap')
  assert.equal(run.result.progress, false, 'the refused run claims progress')
  same(run.result.decisions, [])
  same(run.result.next, { kind: '' })
  const closes = run.calls.filter((c) => (c.label || '').includes('· close'))
  assert.equal(closes.length, 1, 'a refusal was asked once more')
  // A refusal after one silence is a refusal: kept, two calls in all.
  const late = await runMaintain({ ...SCENARIOS.closeSilentThenRefused })
  assert.equal(late.result.status, 'failed', late.result.summary)
  assert.ok(late.result.summary.endsWith(REFUSED_REASON), late.result.summary)
  assert.ok(late.result.summary.length <= 600, 'the summary is over the cap')
  const lateCloses = late.calls.filter((c) => (c.label || '').includes('· close'))
  assert.equal(lateCloses.length, 2, 'the silent close was not asked once more')
  // A refusal carries the checkpoint's own empty next: the close's next
  // stands, not the survey's. Guard this row no longer reaches, and why: the
  // refused branch's fallback `c.next || surveyNext` (maintain.js) heard a
  // relayed refusal without a next; the close's schema requires next now, so
  // a dropped next is the relay's lost key, asked twice and named
  // (close::classes's last block holds it), and the `|| surveyNext` half
  // never hears an answer without one; it stands as defence.
  const nextless = await runMaintain({ ...SCENARIOS.closeRefusedNoNext })
  assert.equal(nextless.result.status, 'failed')
  same(nextless.result.next, { kind: '' }, JSON.stringify(nextless.result.next))
  // A long path summary is what the composer cuts to make room: the word
  // rides whole at its end, everything under the cap.
  const longWhy = await runMaintain({
    survey: (s) => ({
      ...s,
      ok: false,
      error: 'the checkpoint refused mid-run: ' + 'e'.repeat(520),
    }),
    close: [{ ok: false, error: REFUSED_REASON, status: '', progress: false, decisions: [], next: { kind: '' } }],
  })
  assert.equal(longWhy.error, null, String(longWhy.error))
  assert.equal(longWhy.result.status, 'failed', longWhy.result.summary)
  assert.ok(longWhy.result.summary.length <= 600, 'the summary is over the cap')
  assert.ok(longWhy.result.summary.endsWith(REFUSED_REASON), longWhy.result.summary)
  assert.ok(longWhy.result.summary.includes('the checkpoint refused mid-run'),
    longWhy.result.summary)
  // A long reason is cut at its end only, never begun mid-word elsewhere.
  const long = await runMaintain({ ...SCENARIOS.closeRefusedLong })
  assert.equal(long.result.status, 'failed')
  assert.ok(long.result.summary.length <= 600, 'the summary is over the cap')
})

const CLOSE_CLASSES = [
  { name: 'answered', close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }], status: 'done', calls: 1, kind: 'answered' },
  { name: 'refused20', close: [refusedOf(20)], status: 'failed', calls: 1, kind: 'refused' },
  { name: 'refused200', close: [refusedOf(200)], status: 'failed', calls: 1, kind: 'refused' },
  { name: 'refused599', close: [refusedOf(599)], status: 'failed', calls: 1, kind: 'refused' },
  { name: 'refused700', close: [refusedOf(700)], status: 'failed', calls: 1, kind: 'refused' },
  { name: 'tool', close: [{ ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } }], status: 'failed', calls: 1, kind: 'tool' },
  { name: 'silentTwiceEmpty', close: [{ ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } }, { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } }], status: 'failed', calls: 2, kind: 'silent' },
  { name: 'silentTwiceRelay', close: [{ ok: false, error: RELAY_LOST, status: '', progress: false, decisions: [], next: { kind: '' } }, { ok: false, error: RELAY_LOST, status: '', progress: false, decisions: [], next: { kind: '' } }], status: 'failed', calls: 2, kind: 'silent' },
  { name: 'silentThenRefused', close: [{ ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } }, refusedOf(200)], status: 'failed', calls: 2, kind: 'refused' },
  { name: 'silentThenOk', close: [{ ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } }, { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }], status: 'done', calls: 2, kind: 'answered' },
]

const CLOSE_PATHS = [
  { name: 'done', scenario: () => ({}) },
  {
    name: 'failed',
    scenario: () => ({ steps: { 'docs-drift': () => { throw new Error('the step exploded') } } }),
  },
  {
    name: 'blocked',
    scenario: () => ({ fixes: [newfix({ ok: false, error: 'the sweep data is not on disk', units: [] })] }),
  },
]

test('close::classes: every class of the close on every path, through the script', async () => {
  for (const path of CLOSE_PATHS) {
    for (const cls of CLOSE_CLASSES) {
      const run = await runMaintain({ ...path.scenario(), close: cls.close.map((one) => ({ ...one })) })
      const at = `${path.name} × ${cls.name}`
      assert.equal(run.error, null, String(at))
      assert.deepEqual(run.problems, [], at)
      const r = run.result
      const closes = run.calls.filter((c) => (c.label || '').includes('· close'))
      assert.equal(closes.length, cls.calls, `${at}: ${closes.length} close calls`)
      assert.equal(r.status, cls.status, `${at}: ${r.summary}`)
      for (const call of closes) {
        const line = (call.prompt || '').split('\n').pop()
        assert.equal(line.includes('--outcome failed'), path.name === 'failed', `${at}: ${line}`)
      }
      assert.ok(r.summary.length <= 600, `${at}: the summary is over the cap`)
      assert.equal(r.summary.startsWith(' '), false, `${at}: the summary begins with a space`)
      if (cls.kind === 'refused') {
        const error = cls.close[cls.close.length - 1].error
        assert.equal(r.progress, false, at)
        same(r.decisions, [], at)
        if (path.name === 'done') {
          assert.ok(r.summary.includes(REFUSED_WORD),
            `${at}: the done path's sentence is missing: ${r.summary}`)
        }
        if (error.length + (path.name === 'done' ? REFUSED_WORD.length + 1 : 0) <= 600) {
          assert.ok(r.summary.endsWith(error), `${at}: the reason is not the summary's end: ${r.summary}`)
        } else {
          assert.equal(r.summary.length, 600, `${at}: the cut word is short: ${r.summary.length}`)
          if (path.name === 'done') {
            assert.ok(r.summary.includes(REFUSED_WORD),
              `${at}: the sentence did not stand whole under the cut: ${r.summary}`)
          }
        }
        if (cls.name === 'refused20' && path.name === 'done') {
          same(r.next, { kind: '' }, `${at}: the next is not the close answer's own`)
        }
      } else if (cls.kind === 'silent') {
        assert.equal(r.summary,
          'The checkpoint did not answer for run r1; the run lock may still be held.',
          `${at}: ${r.summary}`)
        assert.equal(r.progress, false, at)
        same(r.decisions, [], at)
        same(r.next, { kind: '' }, at)
      } else if (cls.kind === 'tool') {
        assert.ok(r.summary.startsWith('vsdd_not_on_path:'), `${at}: ${r.summary}`)
      } else { // answered: the checkpoint's word is the run's
        assert.equal(r.progress, true, at)
        same(r.next, { kind: 'done' }, at)
      }
    }
  }
  // One answered close whose next is dropped outright: the relay's lost key,
  // asked twice and named (ORCH-205), as release.test.mjs's r10 holds for
  // release. The lost answer is a refusal to the script: failed, and the
  // done word rides beside the loss on this path. Guard this row no longer
  // reaches, and why: the answered branch's fallback `c.next || surveyNext`
  // (maintain.js) heard an answered close without a next and stood on the
  // survey's next; the close's schema requires next, so the fallback always
  // hears one, and it stands as defence.
  const noNext = await runMaintain({
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: undefined }],
  })
  assert.equal(noNext.result.status, 'failed', noNext.result.summary)
  assert.ok(noNext.result.summary.endsWith(`${REFUSED_WORD} The clerk's relay lost next.`),
    noNext.result.summary)
  const noNextCloses = noNext.calls.filter((c) => (c.label || '').includes('· close'))
  assert.equal(noNextCloses.length, 2, 'the dropped next was not asked twice')
  same(noNext.result.next, { kind: '' }, JSON.stringify(noNext.result.next))
})

test('resume::table: a resumed run skips the names in done', async () => {
  const done = ['measured-sweeps', 'docs-drift', 'scenario-freshness-b1']
  const run = await runMaintain({
    ...SCENARIOS.resume,
    survey: (s) => ({ ...s, done: [...done] }),
  })
  assert.equal(run.error, null, String(run.error))
  for (const name of done) {
    assert.ok(run.result.sweeps.ran.includes(name), `${name} is not in ran`)
    if (name === 'measured-sweeps') continue // the relay measures again always
    const again = new RegExp(`· ${name}(?![-a-z0-9])`)
    assert.equal(run.calls.some((c) => again.test(c.label || '')), false, `${name} ran again`)
  }
  // A done name left no step lost: nothing unfinished, the close carried
  // no --outcome failed, and the fix stories still ran.
  same(Object.keys(run.result.sweeps.unfinished), [])
  assert.equal(run.calls.some((c) => (c.prompt || '').includes('--outcome failed')), false)
  assert.ok(run.calls.some((c) => (c.prompt || '').includes('story new-fix')), 'new-fix did not run')
  // The others ran.
  assert.ok(run.result.sweeps.ran.includes('pattern-consistency'))
  assert.ok(run.result.sweeps.ran.includes('accessibility'))

  // A done follower: its record stands, no step ran for it.
  const signals = await runMaintain({
    survey: (s) => ({ ...s, done: ['post-release-signals'] }),
  })
  assert.equal(signals.error, null, String(signals.error))
  assert.equal(signals.result.status, 'done', signals.result.summary)
  assert.ok(signals.result.sweeps.ran.includes('post-release-signals'))
  const ranSignals = new RegExp('· post-release-signals(?![-a-z0-9])')
  assert.equal(signals.calls.some((c) => ranSignals.test(c.label || '')), false)
  same(Object.keys(signals.result.sweeps.unfinished), [])
  assert.equal(signals.result.sweeps.skipped['post-release-signals'], undefined,
    'a done follower is no skipped follower')
})

test('walls: no sweep text reaches another step, the commands or the result', async () => {
  // The marker rides where a holder reads it - the scenario paths the two
  // scenario steps take in - and in the sweeps' output texts, which no
  // other prompt reads (D5). A holder's spike question carries it.
  const markedFrame = frame()
  const fresh = markedFrame.sweeps.find((e) => e.name === 'scenario-freshness')
  fresh.inputs.scenarios = [`/proj/.factory/holdout/${WALLED_MARKER}.md`]
  fresh.inputs.contracts = [`/proj/.factory/holdout/${WALLED_MARKER}-contract.md`]
  fresh.inputs.batches = [[WALLED_MARKER]]
  const marked = finding({ key: 'holdout:hs9', title: WALLED_MARKER, observed: WALLED_MARKER, severity: 'low' })
  const run = await runMaintain({
    survey: (s) => ({ ...s, config: { ...s.config, frame: markedFrame } }),
    sweepFindings: {
      'docs-drift': [marked],
      'design-drift': [marked],
      'scenario-freshness': [marked],
      'dependency-triage': [marked],
    },
    steps: {
      'scenario-freshness-b1': (r) => ({
        ...r,
        status: 'needs_spike',
        summary: `saw ${WALLED_MARKER} in the run`,
        spike_request: { question: `why does ${WALLED_MARKER} hold?`, why_blocking: 'blocks the step', kind: 'experiment' },
        gates: [],
        head: '',
      }),
    },
  })
  assert.equal(run.error, null, String(run.error))
  // A holder's prompt carries the marker: the two scenario steps took the
  // paths in.
  const holderMarks = run.calls.filter(
    (c) => HOLDERS.includes(c.agentType) && (c.prompt || '').includes(WALLED_MARKER))
  assert.ok(holderMarks.length >= 2, 'no holder prompt carried the marker')
  // The spike runner answers a holder's question: its prompt carries it.
  const spike = run.calls.find((c) => c.agentType === 'vsdd-factory:spike-runner')
  assert.ok(spike, 'no spike was served')
  assert.ok(spike.prompt.includes(WALLED_MARKER), 'the spike runner lost the question')
  assert.ok(!(spike.label || '').includes(WALLED_MARKER), 'the spike label carries the question')
  // No other prompt, no label, no command, no result.
  for (const call of run.calls) {
    if (HOLDERS.includes(call.agentType)) continue
    if (call.agentType === 'vsdd-factory:spike-runner') continue
    assert.ok(!(call.prompt || '').includes(WALLED_MARKER),
      `${call.agentType} (${call.label}) received walled sweep text`)
    assert.ok(!(call.label || '').includes(WALLED_MARKER),
      `the label ${call.label} carries walled text`)
  }
  assert.ok(!JSON.stringify(run.result).includes(WALLED_MARKER), 'the result carries the marker')
})

test('start line: the product-running steps dictate it, the reviewer does not', async () => {
  // Two evaluator batches: four prompts carry the line, each in backticks
  // (note [2]): the two -b<i> steps, accessibility, design-drift.
  const marked = frame()
  marked.sweeps.find((e) => e.name === 'scenario-freshness').inputs.batches = [['HS-001'], ['HS-002']]
  const run = await runMaintain({
    survey: (s) => ({ ...s, config: { ...s.config, frame: marked } }),
  })
  assert.equal(run.error, null, String(run.error))
  const callsOf = (name) => run.calls.filter((c) => new RegExp(`· ${name}(?![-a-z0-9])`).test(c.label || ''))
  const line = /Start the product with: `vsdd -C \/proj env start --subject maintain --head g1 --json`/
  for (const name of ['scenario-freshness-b1', 'scenario-freshness-b2', 'accessibility', 'design-drift']) {
    const [call] = callsOf(name)
    assert.ok(call, `${name} never ran`)
    assert.match(call.prompt, line, `${name}: the product start line is missing or lacks its backticks`)
  }
  // The scenario reviewer runs no product: it dictates no start line.
  const reviewer = callsOf('scenario-freshness').find((c) => (c.prompt || '').includes('Method: review-scenarios.'))
  assert.ok(reviewer, 'the scenario reviewer never ran')
  assert.doesNotMatch(reviewer.prompt, /Start the product with:/)
})

test('findings: the total is the gate result\'s findings_total, not the cut array', async () => {
  const run = await runMaintain({ ...SCENARIOS.sweepTotals })
  assert.equal(run.error, null, String(run.error))
  assert.equal(run.result.findings.total, 120, JSON.stringify(run.result.findings))
  assert.equal(run.result.findings.fixable, 1)
  // The array the gate sent is cut: three findings ride, never 120.
  assert.equal(run.result.findings.total !== 3, true, 'the cut array was taken for the total')
})

test('batch::form: the team-claims fixture through the CLI form', async () => {
  const os = await import('node:os')
  const { execFileSync } = await import('node:child_process')
  const scenario = new URL('./maintain_scenario.mjs', import.meta.url)
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'maintain-batch-'))
  try {
    const file = path.join(dir, 'cases.json')
    fs.writeFileSync(file, JSON.stringify({
      unit_cases: [{ name: 'one', units: [unit('S-1.01')], limits: {} }],
    }), 'utf8')
    const out = execFileSync(process.execPath, [scenario.pathname, 'batch', file],
      { encoding: 'utf8', timeout: 120000 })
    const rows = JSON.parse(out)
    assert.equal(rows.length, 1)
    assert.equal(rows[0].error, null, String(rows[0].error))
    // The started list is the first runStories call's alone: new-fix
    // answers no units, so no S-9.01 rides beside the fixture's story.
    same(rows[0].started, ['S-1.01'])
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
})
