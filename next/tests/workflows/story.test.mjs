// The story workflow's scenario tests: the shipped plugins/vsdd-factory/workflows/story.js runs
// on every path of story-workflow.md 3.5, with the contract of section 7 held against every call.
// Run: node --test tests/workflows/story.test.mjs

import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { validateValue } from './harness.mjs'
import {
  unit, finding, contract, gateEntry, SCENARIOS, runStory, STORY_FILE, BACKGROUND_SENTENCES, ROOT,
} from './story_scenario.mjs'

const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
const schema = (name) => JSON.parse(fs.readFileSync(path.join(PLUGIN, 'schemas', name), 'utf8'))

// Every scenario runs through here, so the contract of plan 7 holds against every call of every
// run: agent and method rows, tier, the shipped files, the relay's background sentences.
const story = async (name, mods = {}) => {
  const run = await runStory({ ...SCENARIOS[name], ...mods })
  assert.equal(run.error, null, `${name}: ${run.error && run.error.message}`)
  assert.deepEqual(run.problems, [], `${name}: the contract failed:\n${run.problems.join('\n')}`)
  return run
}

const named = (run, name) => run.calls.filter((c) => (c.label || '').includes(` · ${name} `) || (c.label || '').endsWith(` · ${name}`))
const first = (run, name) => named(run, name)[0]
const resultOf = (run, name) => named(run, name)[0]?.result
const names = (run) => run.calls.map((c) => /· ([a-z0-9-]+)/.exec(c.label)?.[1])

test('a fresh feature story runs six steps in order', async () => {
  const run = await story('clean')
  assert.deepEqual(names(run), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  const r = run.result
  assert.equal(r.status, 'done')
  assert.equal(r.workflow, 'story')
  assert.equal(r.subject, 'S-1.01')
  assert.equal(r.merged_sha, 'm1')
  assert.equal(r.counts.agents, r.agents)
  assert.equal(r.counts.spikes, r.spikes)
  assert.equal(r.verdicts.length, 1)
  assert.equal(r.verdicts[0].outcome, 'converged')
  assert.equal(r.verdicts[0].reason, 'clean')
  assert.equal(r.verdicts[0].loop, 1)
  assert.ok(Number.isInteger(r.verdicts[0].rounds_used))
  // Standalone, the checkpoint's own fields ride on the result (D1).
  assert.equal(r.progress, true)
  assert.equal(r.next.kind, 'done')
  assert.ok(Array.isArray(r.decisions))
})

test('each position starts at its stage', async () => {
  const red = await story('startRed')
  assert.deepEqual(names(red), ['survey', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'close'])

  const green = await story('startGreen')
  assert.deepEqual(names(green), ['survey', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  // The unit's own patch and test output are the loop's inputs (path 2).
  assert.ok(first(green, 'review-adversary-l1-p1').prompt.includes('patch-full-h0'))
  assert.equal(green.result.verdicts[0].rounds_used, 2, 'the unit rounds ride into the verdict')

  const reviewed = await story('startReviewed')
  assert.deepEqual(names(reviewed), ['survey', 'deliver-1', 'close'])

  const evidenced = await story('startEvidenced')
  assert.deepEqual(names(evidenced), ['survey', 'deliver-1', 'close'])
})

test('a delivered story only closes', async () => {
  const run = await story('deliveredStart')
  // The read-back beside the survey and the close: the result names the merge the closure holds
  // (ORCH-61), read back through the delivery command's re-attach.
  assert.deepEqual(names(run), ['survey', 'deliver-1', 'close'])
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, 'm1')
})

test('dirty work is announced', async () => {
  const run = await story('dirty')
  assert.ok(first(run, 'tests').prompt.includes('uncommitted'), 'the first builder step was not told')
  assert.ok(!first(run, 'implement').prompt.includes('uncommitted'), 'a later step was told')
  // A kind with no tests stage announces it at the implement step.
  const docs = await story('kindDocs', { unit: { ...SCENARIOS.kindDocs.unit, dirty: true } })
  assert.ok(first(docs, 'implement').prompt.includes('uncommitted'))
  // A run that starts at red announces it at the implement step: the tests stage never ran.
  const red = await runStory({ unit: unit({ position: 'red', head: 'rh1', dirty: true }) })
  assert.equal(red.error, null, String(red.error && red.error.message))
  assert.ok(first(red, 'implement').prompt.includes('uncommitted'), 'the red-start implement was not told')
})

test('a dirty start at green or later reaches the first fix, evidence or repair', async () => {
  // The first builder step of the run hears it, whatever its stage (S6R-story-workflow-9).
  const base = { position: 'green', head: 'gh1', diff_patch: 'patch-full-h0', test_output: 'log-h0', rounds_used: 1 }

  const withFinding = await story('startGreen', {
    unit: unit({ ...base, dirty: true }),
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:d1', owner: 'implementer' })] },
  })
  const fix = first(withFinding, 'fix-implementer-l1-p1')
  assert.ok(fix, 'no fix step in the dirty green start')
  assert.ok(fix.prompt.includes('uncommitted'), 'the first fix step was not told')
  assert.ok(!first(withFinding, 'review-adversary-l1-p1').prompt.includes('uncommitted'), 'a reviewer was told')

  const withDemo = await runStory({ unit: unit({ ...base, dirty: true, demo_required: true }) })
  assert.equal(withDemo.error, null, String(withDemo.error && withDemo.error.message))
  assert.deepEqual(withDemo.problems, [], withDemo.problems.join('\n'))
  assert.ok(first(withDemo, 'evidence').prompt.includes('uncommitted'), 'the evidence step was not told')

  const repaired = await story('conflictRepaired', { unit: unit({ ...base, dirty: true }) })
  assert.ok(first(repaired, 'repair-1').prompt.includes('uncommitted'), 'the repair step was not told')
})

test('the tests task carries the criteria ids', async () => {
  const run = await story('clean')
  assert.ok(first(run, 'tests').prompt.includes('Acceptance criteria: AC-1, AC-2.'), 'the criteria ids are missing')
})

test('a failing red gate is retried with its failures', async () => {
  const run = await story('redFailsOnce')
  const retry = first(run, 'tests-retry1')
  assert.ok(retry, 'no retry after the failed red gate')
  assert.ok(retry.prompt.includes('expected: 2, got 3'), 'the retry does not carry the gate failure')
  assert.equal(run.result.status, 'done')
})

test('two failing red gates end the run', async () => {
  const run = await story('redFailsTwice')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /red gate still fails/)
  assert.equal(named(run, 'tests-retry1').length, 1, 'the retry ran once')
  assert.equal(named(run, 'implement').length, 0, 'no implement step after the red gate stuck')
})

test('a failing green gate is retried', async () => {
  const run = await story('greenFailsOnce')
  assert.ok(first(run, 'implement-retry1'), 'no retry after the failed green gate')
  assert.equal(run.result.status, 'done')
})

test('the implement answer at the step head decides, not the first gate answer (ORCH-708)', async () => {
  // The measured leg: a builder ran its green gate twice inside the one implement step, failed at
  // an older sha then passed at the head, and returned both answers, the failed one first. The
  // step is taken: no retry is spent on the older failure, and the story goes on.
  const bothReturned = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [
        gateEntry('green', `${r.head}-older`, { passed: false, failures: ['commands.format_check failed (exit 1)'] }),
        gateEntry('green', r.head, {}),
      ] }),
    },
  })
  assert.deepEqual(names(bothReturned), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  assert.equal(named(bothReturned, 'implement').length, 1, 'the step whose head answer passed ran once')
  // The mirror: the entry at the head itself failed (an older sha holds the passed answer), so the
  // step is retried, and the retry's note is built from the failed entry at the head.
  const headFailed = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [
        gateEntry('green', `${r.head}-older`, {}),
        gateEntry('green', r.head, { passed: false, failures: ['commands.format_check failed (exit 1)'] }),
      ] }),
      'implement-retry1': (r) => r,
    },
  })
  const retry = first(headFailed, 'implement-retry1')
  assert.ok(retry, 'the step whose head answer failed was not retried')
  assert.ok(
    retry.prompt.includes('The green gate did not pass last time: commands.format_check failed (exit 1)'),
    'the retry note is not built from the failed answer at the head',
  )
  assert.equal(headFailed.result.status, 'done')
  // One entry behaves as today: a failed entry at an older sha is judged by its own answer, and
  // the step is retried (p4 of prelude.test.mjs holds the same row at the prelude level).
  const oneStale = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [gateEntry('green', `${r.head}-older`, { passed: false, failures: ['lint'] })] }),
      'implement-retry1': (r) => r,
    },
  })
  assert.ok(first(oneStale, 'implement-retry1'), 'one failed entry at an older sha is retried, as today')
  assert.ok(
    first(oneStale, 'implement-retry1').prompt.includes('The green gate did not pass last time: lint.'),
    'the one stale entry is the fallback, so the retry note is built from it',
  )
  assert.equal(oneStale.result.status, 'done')
  // The head preference: a newest-first list whose older entry failed is still taken on its passed
  // answer at the head (breaking the preference retries it with the note 'old-fail').
  const headPassedOlderFailed = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [
        gateEntry('green', r.head, {}),
        gateEntry('green', `${r.head}-older`, { passed: false, failures: ['old-fail'] }),
      ] }),
    },
  })
  assert.deepEqual(names(headPassedOlderFailed), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  assert.equal(named(headPassedOlderFailed, 'implement').length, 1, 'the answer at the head decides over an older failed one')
  // No answer at the head at all: the last entry counts and the note is built from it, not from
  // the first (breaking the fallback answers 'no gate result was returned' or 'alpha').
  const twoStale = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [
        gateEntry('green', `${r.head}-older`, { passed: false, failures: ['alpha'] }),
        gateEntry('green', `${r.head}-older2`, { passed: false, failures: ['beta'] }),
      ] }),
      'implement-retry1': (r) => r,
    },
  })
  const lastStale = first(twoStale, 'implement-retry1')
  assert.ok(lastStale, 'two stale answers are retried')
  assert.ok(lastStale.prompt.includes('did not pass last time: beta.'), 'the fallback counts the last entry')
  assert.ok(!lastStale.prompt.includes('alpha'), 'the first entry is not the fallback answer')
  assert.equal(twoStale.result.status, 'done')
  // Two answers at the head itself: the last of them decides (taking the first would pass a step
  // whose head answer failed, and retry a step whose head answer passed).
  const flakeThenPass = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [
        gateEntry('green', r.head, { passed: false, failures: ['flake'] }),
        gateEntry('green', r.head, {}),
      ] }),
    },
  })
  assert.deepEqual(names(flakeThenPass), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  assert.equal(named(flakeThenPass, 'implement').length, 1, 'the last answer at the head passes the step')
  const passThenLateFail = await story('clean', {
    steps: {
      implement: (r) => ({ ...r, gates: [
        gateEntry('green', r.head, {}),
        gateEntry('green', r.head, { passed: false, failures: ['late-fail'] }),
      ] }),
      'implement-retry1': (r) => r,
    },
  })
  const lateRetry = first(passThenLateFail, 'implement-retry1')
  assert.ok(lateRetry, 'the last answer at the head failed, so the step is retried')
  assert.ok(lateRetry.prompt.includes('did not pass last time: late-fail.'), 'the retry note is built from the last answer at the head')
  assert.equal(passThenLateFail.result.status, 'done')
})

test('a wrong frozen test goes to the test-writer and back', async () => {
  const run = await story('frozenTestWrong')
  assert.deepEqual(names(run), ['survey', 'tests', 'implement', 'test-defects', 'implement-2', 'review-adversary-l1-p1', 'deliver-1', 'close'])
  const tw = first(run, 'test-defects')
  assert.ok(tw.prompt.includes('test_median'), 'the defects did not reach the test-writer')
  assert.match(tw.prompt, /gate red --story S-1\.01 --run r1 --refreeze/, 'the re-freeze command is missing')
  assert.ok(first(run, 'implement-2').prompt.includes('The test-writer answered your report of wrong tests'))
  assert.equal(run.result.status, 'done')
})

test('a second wrong frozen test ends the run', async () => {
  const run = await story('frozenTestWrongTwice')
  assert.equal(run.result.status, 'blocked')
  assert.equal(named(run, 'test-defects').length, 1, 'the test-writer ran twice')
  assert.equal(named(run, 'review-adversary-l1-p1').length, 0, 'no review after the second wrong test')
})

test('a finding is fixed and the next pass converges', async () => {
  const run = await story('codeThenClean')
  assert.deepEqual(names(run), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'fix-implementer-l1-p1', 'review-adversary-l1-p2', 'deliver-1', 'close'])
  assert.equal(run.result.verdicts.length, 1)
  assert.equal(run.result.verdicts[0].passes, 2)
  const fix = first(run, 'fix-implementer-l1-p1')
  assert.ok(fix.prompt.includes('code:f1'), 'the finding did not reach the fixer')
  assert.match(fix.prompt, /gate green --story S-1\.01 --run r1(?! --since)/, 'a loop-1 fix closes without --since')
})

test('the second pass reads the new log', async () => {
  const run = await story('codeThenClean')
  const fixHead = resultOf(run, 'fix-implementer-l1-p1').head
  const secondPass = first(run, 'review-adversary-l1-p2').prompt
  assert.ok(secondPass.includes(`patch-full-${fixHead}`), 'the second pass missed the fix patch')
  assert.ok(secondPass.includes(`log-${fixHead}`), 'the second pass missed the fix test output')
  assert.ok(secondPass.includes(`b000...${fixHead}`), 'the second pass review range is wrong')
})

test('a test finding goes to the test-writer first, then the builder', async () => {
  const run = await story('testFindingFirst')
  const order = names(run)
  assert.ok(order.indexOf('fix-test-writer-l1-p1') < order.indexOf('fix-implementer-l1-p1'), 'the test-writer must fix first')
  const tw = first(run, 'fix-test-writer-l1-p1')
  assert.match(tw.prompt, /gate red --story S-1\.01 --run r1 --refreeze/, 'the re-freeze is missing')
  assert.ok(tw.prompt.includes('also run'), 'the green command after the re-freeze is missing')
  assert.ok(!tw.prompt.includes('--since'), 'a loop-1 green command carries no --since')
})

test('a strengthened test that fails puts the builder on the fixer that follows', async () => {
  // The test-writer's green entry is there but did not pass: a real re-frozen test fails.
  const run = await story('strengthenedTest')
  const impl = first(run, 'fix-implementer-l1-p1')
  assert.ok(impl, 'the builder must follow a re-freeze whose green run failed')
  assert.ok(impl.prompt.includes('re-froze now fail'))
  // The next pass reads the builder's own patch and log (P3BLD-16).
  const secondPass = first(run, 'review-adversary-l1-p2').prompt
  assert.ok(secondPass.includes(`patch-full-${impl.result.head}`), 'the second pass missed the builder patch')
  assert.ok(secondPass.includes(`log-${impl.result.head}`), 'the second pass missed the builder log')
})

test('a green entry at another sha is not the test-writer evidence', async () => {
  // A passing green at a commit that is not the step's own head is ignored: the builder follows.
  const run = await story('strengthenedOtherSha')
  const impl = first(run, 'fix-implementer-l1-p1')
  assert.ok(impl, 'the builder must follow a re-freeze green measured at another sha')
  assert.ok(impl.prompt.includes('re-froze now fail'))
  const secondPass = first(run, 'review-adversary-l1-p2').prompt
  assert.ok(secondPass.includes(`patch-full-${impl.result.head}`), 'the second pass missed the builder patch')
})

test('a review at the cap ends blocked', async () => {
  const run = await story('atTheCap')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /cap/)
  assert.equal(run.result.verdicts.length, 1)
  assert.equal(run.result.verdicts[0].outcome, 'blocked')
  assert.equal(run.result.verdicts[0].reason, 'cap')
  assert.equal(run.result.verdicts[0].passes, 0, 'a full review at the cap ran a pass')
})

test('a disputed finding is arbitrated and dismissed', async () => {
  const run = await story('disputed')
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].outcome, 'converged')
  assert.equal(first(run, 'arbitrate-l1').result.data.rulings[0].ruling, 'not_defect')
})

test('no reviewer reads a fixer note', async () => {
  const run = await story('disputed')
  const note = 'the history says otherwise'
  assert.ok(first(run, 'arbitrate-l1').prompt.includes(note), 'the arbiter missed the dispute note')
  for (const call of run.calls) {
    if (/review-/.test(call.label)) {
      assert.ok(!call.prompt.includes(note), `${call.label}: a reviewer read a fixer's note`)
    }
  }
})

test('a security check does not cover an adversary skip', async () => {
  const run = await story('securitySkips')
  assert.ok(first(run, 'review-security-reviewer-l1-p1'), 'no security review for a high story')
  assert.ok(first(run, 'fix-test-writer-l1-p1').prompt.includes('coverage:S-1.01:AC-2'),
    'the skipped item did not become the test-writer finding')
  assert.deepEqual(run.result.verdicts[0].coverage_missing, [], 'the gap was not closed')
})

test('a blocked reviewer ends blocked', async () => {
  const run = await story('blockedReviewer')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.verdicts[0].reason, 'reviewer_blocked')
  const close = first(run, 'close')
  assert.ok(!close.prompt.includes('--outcome failed'), 'a blocked run closed as failed')
})

test('a reviewer on another commit ends failed', async () => {
  const run = await story('foreignSha')
  assert.equal(run.result.status, 'failed')
  assert.equal(run.result.verdicts[0].reason, 'no_result')
  assert.match(first(run, 'close').prompt, /--outcome failed/)
})

test('a blocked fixer ends blocked, not failed', async () => {
  const run = await story('blockedFixer')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /no compiler/)
  assert.ok(!first(run, 'close').prompt.includes('--outcome failed'), 'a blocked fixer closed as failed')
})

test('guidance reaches every step', async () => {
  const run = await story('guidance')
  const word = 'Keep the public API stable.'
  const clerks = ['survey', 'deliver-1', 'close']
  for (const call of run.calls) {
    if (clerks.some((n) => call.label.includes(` · ${n}`))) continue
    assert.ok(call.prompt.includes(word), `${call.label}: the guidance did not reach it`)
  }
})

test('the where text reaches every non-clerk step', async () => {
  // S5P-N1: worktree, story file, contracts with their paths and conventions ride in where.
  const u = unit({ conventions: 'Tabs only, no fences.' })
  const run = await runStory({ unit: u })
  assert.equal(run.error, null, String(run.error && run.error.message))
  const bits = [
    `Work only in the worktree ${u.worktree}.`,
    `Story file: ${u.story_path}.`,
    `BC-1.01.001 at ${u.bc_paths[0]}`,
    `Conventions: Tabs only, no fences.`,
  ]
  for (const call of run.calls) {
    if (call.agentType === 'vsdd-factory:clerk') continue
    for (const bit of bits) {
      assert.ok(call.prompt.includes(bit), `${call.label}: the where text lost "${bit}"`)
    }
  }
})

test('the descope line reaches every non-clerk step', async () => {
  // co-final-product-290-C1-6: the unit's lines for dependencies the person descoped ride in
  // where, behind the conventions and before the person's direction.
  const line = "admitted over a descoped dependency: S-9.01 was descoped by the person's " +
    'settled decision, and this story stands by its own gates.'
  const run = await runStory({ unit: unit({ descope_notes: [line], guidance: 'Mind the edges.' }) })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.ok(run.calls.length > 0, 'the run made no calls')
  for (const call of run.calls) {
    if (call.agentType === 'vsdd-factory:clerk') continue
    const prompt = String(call.prompt)
    assert.ok(prompt.includes(line), `${call.label}: the descope line lost`)
    const atConventions = prompt.indexOf('Conventions:')
    const atLine = prompt.indexOf('admitted over a descoped dependency')
    const atDirection = prompt.indexOf('Direction from the person:')
    assert.ok(atLine > atConventions, `${call.label}: the descope line stood before the conventions`)
    assert.ok(atDirection < 0 || atLine < atDirection, `${call.label}: the descope line stood after the person's direction`)
  }
})

test('a unit without the descope line adds nothing to the tasks', async () => {
  const run = await runStory({ unit: unit() })
  assert.equal(run.error, null, String(run.error && run.error.message))
  for (const call of run.calls) {
    assert.ok(!String(call.prompt).includes('admitted over a descoped dependency'),
      `${call.label}: the task carries a descope line the unit does not hold`)
  }
})

test('paths reach the steps', async () => {
  // The loop-1 identity carries loop and pass; the repair loop's own names carry l2.
  const run = await story('conflictRepaired')
  const review = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(first(run, 'review-adversary-l2-p1').prompt)[1])
  assert.equal(review.loop, 2)
  assert.equal(review.pass, 1)
  assert.equal(names(run).filter((n) => n === 'deliver-1').length, 1)
  assert.ok(names(run).includes('repair-1'))
  assert.ok(names(run).includes('deliver-2'))
})

test('a repair that touches a frozen test ends the run', async () => {
  const run = await story('frozenTestBlocksRepair')
  assert.equal(run.result.status, 'blocked')
  assert.deepEqual(names(run), ['survey', 'tests', 'implement', 'review-adversary-l1-p1', 'deliver-1', 'repair-1', 'repair-1-retry1', 'close'])
  assert.equal(names(run).filter((n) => n.startsWith('review-adversary-l2')).length, 0, 'a review ran after the blocked repair')
  assert.equal(names(run).filter((n) => n === 'deliver-2').length, 0, 'a second delivery ran after the blocked repair')
})

test('a conflict is repaired, reviewed and delivered', async () => {
  const run = await story('conflictRepaired')
  const repair = first(run, 'repair-1')
  assert.match(repair.prompt, /Delivery failed \(conflict\): behind/)
  assert.match(repair.prompt, /gate green --story S-1\.01 --run r1 --since h2/)
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.merged_sha, 'm1')
})

test('a repair loop with no result ends failed', async () => {
  // Path 6 after a repair, mapped as loop 1 maps it: a lens on another commit, or a fixer that
  // returned failed, closes the run with --outcome failed (S6R-story-workflow-1).
  const foreign = await story('repairForeignSha')
  assert.equal(foreign.result.status, 'failed')
  assert.equal(foreign.result.verdicts.length, 2)
  assert.equal(foreign.result.verdicts[1].reason, 'no_result')
  assert.match(first(foreign, 'close').prompt, /--outcome failed/)

  const failedFixer = await story('repairFixerFailed')
  assert.equal(failedFixer.result.status, 'failed')
  assert.equal(failedFixer.result.verdicts[1].reason, 'no_result')
  assert.match(first(failedFixer, 'close').prompt, /--outcome failed/)
})

test('a repair of a non-implementer kind goes to the kind builder', async () => {
  // S5P-N10 holds for the delivery repair: technical-writer repairs a docs story, fix-findings.
  const run = await story('kindDocsRepaired')
  const repair = first(run, 'repair-1')
  assert.ok(repair, 'no repair step for the docs story')
  assert.equal(repair.agentType, 'vsdd-factory:technical-writer')
  assert.ok(repair.prompt.includes('Method: fix-findings.'), 'the repair method is wrong')
  assert.equal(run.result.status, 'done')
})

test('a repair loop with a finding held to the cap arbitrates after pass 2', async () => {
  // The later loop's cap is 2, loop 1's cap notwithstanding: pass 2's open finding goes to
  // arbitrate-l2, one more pass runs, and the loop ends blocked, cap.
  const run = await story('repairLoopAtCap')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.verdicts.length, 2)
  assert.equal(run.result.verdicts[1].outcome, 'blocked')
  assert.equal(run.result.verdicts[1].reason, 'cap')
  const order = names(run)
  const secondPass = order.indexOf('review-adversary-l2-p2')
  const arbitrate = order.indexOf('arbitrate-l2')
  const thirdPass = order.indexOf('review-adversary-l2-p3')
  assert.ok(secondPass >= 0 && thirdPass >= 0, 'the repair loop did not run two passes')
  assert.equal(arbitrate, secondPass + 1, 'the arbiter did not follow pass 2')
  assert.ok(thirdPass > arbitrate, 'the third pass ran before the arbitration')
  assert.equal(order.filter((n) => n === 'arbitrate-l2').length, 1, 'the arbiter ruled twice')
  assert.equal(order.includes('review-adversary-l2-p4'), false, 'a fourth pass ran past the cap')
})

test('a repair that adds a file scopes the next loop', async () => {
  const run = await story('conflictRepaired')
  assert.ok(first(run, 'review-adversary-l2-p1').prompt.includes('Account for each of: tally/merge.py'))
})

test('a later loop fixes close with --since', async () => {
  const run = await story('laterLoopSince')
  const tw = first(run, 'fix-test-writer-l2-p1')
  assert.ok(tw, 'the test-writer did not fix in the later loop')
  assert.ok(tw.prompt.includes('gate green --story S-1.01 --run r1 --since h2'), 'the green command lost --since')
  const fixer = first(run, 'fix-implementer-l2-p1')
  if (fixer) assert.match(fixer.prompt, /gate green[^]*?--since h2/)
})

test('a repair result without changed_files ends failed', async () => {
  const run = await story('repairWithoutFiles')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /changed_files/)
  assert.match(first(run, 'close').prompt, /--outcome failed/)
})

test('a stale review runs a scoped loop', async () => {
  const run = await story('staleReview')
  assert.equal(names(run).filter((n) => n === 'repair-1').length, 0, 'a stale review repaired first')
  const l2 = first(run, 'review-adversary-l2-p1')
  assert.ok(l2.prompt.includes('Account for each of: tally/other.py'), 'the delivery data items are missing')
  assert.ok(l2.prompt.includes('patch-stale'), 'the delivery data patch is missing')
  assert.equal(run.result.status, 'done')
})

test('a demo story records evidence, and again after a repair', async () => {
  const run = await story('demoStory')
  assert.ok(first(run, 'evidence'), 'no demo recording')
  assert.ok(first(run, 'evidence').prompt.includes('Evidence directory: /proj/.factory/demo/C-1/S-1.01'))
  assert.match(first(run, 'evidence').prompt, /gate demo --story S-1\.01 --run r1/)

  const again = await story('demoAfterRepair')
  assert.ok(first(again, 'evidence'), 'no first recording')
  assert.ok(first(again, 'evidence-2'), 'no recording after the repair')
  assert.equal(run.result.status, 'done')
})

test('a story without demo starts no recorder', async () => {
  const run = await story('clean')
  assert.equal(run.calls.filter((c) => c.agentType === 'vsdd-factory:demo-recorder').length, 0)
})

test('delivery refused ends the run', async () => {
  const run = await story('deliveryRefused')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'the checkout is dirty')
  assert.equal(names(run).filter((n) => n === 'repair-1').length, 0, 'a refusal was repaired')
})

test('delivery refused for a person names the kind', async () => {
  const run = await story('deliveryNeedsPerson')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /protected_path/)
})

test('delivery rounds are bounded', async () => {
  const run = await story('deliveryRoundsBound')
  assert.equal(run.result.status, 'blocked')
  assert.equal(named(run, 'deliver-1').length, 1)
  assert.equal(named(run, 'deliver-2').length, 1)
  assert.equal(named(run, 'deliver-3').length, 0, 'the third round ran past the cap')
})

test('awaiting merge ends needs_human', async () => {
  const run = await story('awaitingMerge')
  assert.equal(run.result.status, 'needs_human')
  assert.match(run.result.summary, /https:\/\/example\/pr\/9/)
})

test('a blocked step ends the run through the checkpoint', async () => {
  const run = await story('blockedStep')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /worktree is gone/)
  const close = first(run, 'close')
  assert.ok(close.prompt.includes('vsdd -C /proj checkpoint story --run r1 --json'), 'the checkpoint did not run')
  assert.ok(!close.prompt.includes('--outcome failed'), 'a blocked run closed as failed')
})

test('a blocked recorder ends the run through one close', async () => {
  // The caller ends the run itself (D5): no delivery may follow the stopped recorder, and the
  // close runs exactly once, carrying the recorder's summary.
  const run = await story('blockedRecorder')
  assert.equal(named(run, 'close').length, 1, 'the close ran more than once')
  assert.equal(named(run, 'deliver-1').length, 0, 'a delivery followed the blocked recorder')
  assert.match(run.result.summary, /cannot be written/, 'the recorder summary was replaced')
})

test('a blocked second recorder ends the run through one close', async () => {
  // S6R-story-workflow-8: the evidence site after a repair ends the run itself too (D5, D9). No
  // second delivery may follow the stopped recorder, and the close runs exactly once.
  const run = await story('blockedSecondRecorder')
  assert.ok(first(run, 'evidence-2'), 'no second recording ran')
  assert.equal(named(run, 'close').length, 1, 'the close ran more than once')
  assert.equal(named(run, 'deliver-2').length, 0, 'a second delivery followed the blocked recorder')
  assert.match(run.result.summary, /cannot be written/, 'the recorder summary was replaced')
})

test('survey prints nothing', async () => {
  const run = await story('surveySilent')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /printed nothing/)
  assert.equal(named(run, 'survey').length, 2, 'the silent survey was not asked once more')
  assert.equal(named(run, 'close').length, 0, 'a run with no id must not close')
})

test('a refused survey starts nothing', async () => {
  const run = await story('surveyRefused')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'the specification is not approved')
  assert.equal(run.calls.length, 1, 'a refusal that names its workflow needs no second ask, and nothing else may start')
})

test('a missing tool ends the run at the survey', async () => {
  // E2RUN-3: the first run met exit 127 at every step and failed at its last in words that did
  // not name the cause. The survey's vsdd_not_on_path answer ends the run at once, with the
  // cause and the remedy in the summary, one clerk call, and no builder dispatched.
  const run = await story('surveyNotOnPath')
  assert.equal(run.result.status, 'blocked')
  assert.ok(run.result.summary.includes('vsdd_not_on_path'), `the summary does not name the cause: ${run.result.summary}`)
  assert.ok(run.result.summary.includes('Start a new session'), `the summary does not name the remedy: ${run.result.summary}`)
  // E2RUN-10: the cause is the failed shell snapshot and its fallback (platform item 99), not the
  // outer session's variables; a person in a plain terminal can meet the same failure.
  assert.ok(run.result.summary.includes('shell snapshot'), `the summary does not name the mechanism: ${run.result.summary}`)
  assert.ok(!run.result.summary.includes('plain terminal'), `the summary names the disproved remedy: ${run.result.summary}`)
  assert.equal(run.calls.length, 1, 'the survey was asked more than once, or something beyond it ran')
  assert.equal(run.calls.filter((c) => c.agentType !== 'vsdd-factory:clerk').length, 0, 'a builder was dispatched')
  assert.equal(named(run, 'close').length, 0, 'a run that never opened must not close')
})

test('a failed survey that opened a run closes it', async () => {
  const run = await story('surveyOpenedRun')
  assert.equal(run.result.status, 'failed')
  const close = first(run, 'close')
  assert.match(close.prompt, /checkpoint story --run r1 --json --outcome failed|--outcome failed/)
  assert.equal(run.calls.filter((c) => c.agentType !== 'vsdd-factory:clerk').length, 0, 'a refused survey ran steps')
})

test('an unmet precondition with no run ends blocked without a close', async () => {
  // S6R-story-workflow-10: table 3.3 row 2 also takes an ok answer whose precondition is unmet and
  // that opened no run - blocked on the unmet rows, one clerk call, and no close (there is no
  // lock; a close here would carry an empty --run).
  const run = await story('surveyUnmetNoRun')
  assert.equal(run.result.status, 'blocked')
  assert.equal(run.result.summary, 'spec: not approved')
  assert.equal(run.calls.length, 1, 'something beyond the survey ran')
  assert.equal(named(run, 'close').length, 0, 'a run that was never opened must not close')
})

test('deliver prints nothing', async () => {
  const run = await story('deliverSilent')
  assert.equal(run.result.status, 'blocked')
  assert.match(run.result.summary, /no JSON came out/)
  assert.equal(names(run).filter((n) => n === 'repair-1').length, 0)
})

test('close prints nothing once', async () => {
  const run = await story('closeSilentOnce')
  assert.equal(run.result.status, 'done')
  assert.equal(named(run, 'close-2').length, 1, 'the close was not asked once more')
  assert.equal(named(run, 'close').length, 1)
})

test('close never answers', async () => {
  const run = await story('closeSilentAlways')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /lock may still be held/)
  assert.equal(named(run, 'close-2').length, 1)
})

test('a missing tool at the close is named with its remedy', async () => {
  // E2RUN-3's other edge: the survey succeeded, the story delivered, and then both closes answered
  // the dictated vsdd_not_on_path. The summary is the cause-and-remedy one, not the lost-checkpoint
  // one a person cannot act on - the words the first real run failed in.
  const run = await story('closeNotOnPath')
  assert.equal(run.result.status, 'failed')
  assert.equal(named(run, 'close').length, 1, 'the close did not run once')
  assert.equal(named(run, 'close-2').length, 1, 'the close was not asked once more')
  assert.ok(run.result.summary.includes('vsdd_not_on_path'), `the summary does not name the cause: ${run.result.summary}`)
  assert.ok(run.result.summary.includes('Start a new session'), `the summary does not name the remedy: ${run.result.summary}`)
  assert.ok(!run.result.summary.includes('did not answer'), `the summary blames the checkpoint: ${run.result.summary}`)
})

test('a close error that carries the dictated name still gets the remedy', async () => {
  // The clerk dictates the bare name; one that appends what the shell printed after it has still
  // named the cause, so the word matched anywhere in the error keeps the remedy summary (E2RUN-3).
  const run = await story('closeNotOnPathPrinted')
  assert.equal(run.result.status, 'failed')
  assert.ok(run.result.summary.includes('vsdd_not_on_path'), `the summary does not name the cause: ${run.result.summary}`)
  assert.ok(run.result.summary.includes('Start a new session'), `the summary does not name the remedy: ${run.result.summary}`)
  assert.ok(!run.result.summary.includes('did not answer'), `the summary blames the checkpoint: ${run.result.summary}`)
})

test('every clerk prompt carries the relay text', async () => {
  const run = await story('clean')
  for (const call of run.calls) {
    if (call.agentType !== 'vsdd-factory:clerk') continue
    assert.ok(call.prompt.includes(BACKGROUND_SENTENCES), `${call.label}: the background sentences are missing`)
    assert.ok(call.prompt.includes('If a call that finished printed no JSON'), `${call.label}: the no-JSON rule is missing`)
    // E2RUN-3: the relay text carries the bare-name rule and the dictated error a missing tool gets.
    assert.ok(call.prompt.includes('Call `vsdd` by its bare name'), `${call.label}: the bare-name rule is missing`)
    assert.ok(call.prompt.includes('vsdd_not_on_path'), `${call.label}: the missing-tool error is missing`)
  }
})

test('an ungrounded finding does not block', async () => {
  const run = await story('ungroundedFinding')
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.verdicts[0].outcome, 'converged')
})

test('a dead step ends failed', async () => {
  const run = await story('deadStep')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /no usable result|died/)
  assert.match(first(run, 'close').prompt, /--outcome failed/)
})

// (S3; co-final-product-336): a step whose agent ended without a recorded result is named at the
// story's end at every stage the story starts one: the builder, the test-writer's answer, the
// evidence recording, the delivery repair and its own test-writer answer, and the evidence after
// the repair. Each world kills one step's agent, twice, and the end names step, attempt and cause.
test('a dead step at any later stage ends failed with the step, the attempt and the cause named', async () => {
  const worlds = {
    deadImplement: 'implement',
    deadTestDefects: 'test-defects',
    deadEvidence: 'evidence',
    deadRepair: 'repair-1',
    deadRepairTestDefects: 'test-defects-r1',
    deadSecondEvidence: 'evidence-2',
  }
  for (const [name, stepName] of Object.entries(worlds)) {
    const run = await story(name)
    assert.equal(run.error, null, String(run.error))
    assert.equal(run.result.status, 'failed', `${name}: ${run.result.summary}`)
    const named = new RegExp(`\\(step ${stepName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}, attempt 2: the agent ended without a recorded result\\)`)
    assert.match(run.result.summary, named, `${name}: ${run.result.summary}`)
    assert.match(first(run, 'close').prompt, /--outcome failed/, name)
  }
})

test('a throwing step ends failed with --outcome failed', async () => {
  const run = await story('throwingStep')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /exploded/)
  assert.match(first(run, 'close').prompt, /--outcome failed/)
})

test('each kind dispatches its row', async () => {
  for (const name of ['clean', 'fixKind', 'kindPort', 'kindFacade', 'kindDocs', 'kindChore', 'kindHarness']) {
    const run = await story(name)
    const u = SCENARIOS[name].unit || unit()
    const implement = first(run, 'implement')
    const expectedAgent = u.impl_agent
    assert.equal(implement.agentType, `vsdd-factory:${expectedAgent}`, `${name}: the wrong implement agent`)
    assert.ok(implement.prompt.includes(`Method: ${u.impl_method}.`), `${name}: the wrong implement method`)
    if (!u.tests_agent) assert.equal(names(run).includes('tests'), false, `${name}: a kind with no tests stage ran one`)
  }
})

test('each kind is fixed by its own builder', async () => {
  const kinds = [
    ['clean', 'implementer'],
    ['fixKind', 'implementer'],
    ['kindPort', 'implementer'],
    ['kindFacade', 'implementer'],
    ['kindDocs', 'technical-writer'],
    ['kindChore', 'devops'],
    ['kindHarness', 'verifier'],
  ]
  for (const [name, agent] of kinds) {
    const u = SCENARIOS[name].unit || unit()
    const run = await runStory({
      ...SCENARIOS[name],
      findings: { 'review-adversary-l1-p1': [finding({ key: `code:${name}`, owner: agent })] },
    })
    assert.equal(run.error, null, `${name}: ${run.error && run.error.message}`)
    assert.deepEqual(run.problems, [], `${name}: ${run.problems.join('\n')}`)
    const fix = first(run, `fix-${agent}-l1-p1`)
    assert.ok(fix, `${name}: no fix step for its own builder`)
    assert.ok(fix.prompt.includes(`Method: fix-findings.`), `${name}: the fix method is wrong`)
    if (!u.red_gate) {
      assert.ok(
        first(run, 'review-adversary-l1-p1').prompt.includes(`: ${agent}; for a finding whose fix is a file that agent may not write (`),
        `${name}: the review task does not name the owner`,
      )
    }
  }
})

test('every method is dispatched by some scenario', async () => {
  // D9 (rewrite/plans/widen/wave-3/story-rest.md): wave 2's agent units add methods no story
  // dispatches, so the expected set is not every file of P/methods/. It is the methods of the
  // [[story-kind]] rows of py/vsdd/policy/artifacts.toml (the stages a story of any kind runs,
  // empty cells left out), read here the way story_scenario.mjs reads roster.toml, plus the steps
  // every story shares: the test-writer's test-fixes, the loop's fix-findings, the review lenses
  // review-story-diff and security-review, arbitrate, the demo recorder and the spike runner's
  // spike, which story-rest's spike scenarios dispatch (fix-story-methods-C1-1: the set is
  // checked against the kind enum of schemas/story-unit.schema.json below).
  const kindText = fs.readFileSync(path.join(PLUGIN, 'py', 'vsdd', 'policy', 'artifacts.toml'), 'utf8')
  const expected = new Set(['test-fixes', 'fix-findings', 'review-story-diff', 'security-review', 'arbitrate', 'demo', 'spike'])
  // The reader is deliberately strict, so the set cannot lose a member in silence: every row must
  // give one readable implement_method, and every tests_method or implement_method line of a row
  // is matched by the key pattern. A bare or double-quoted key is read by the cell pattern; a
  // single-quoted (TOML literal) key matches the key pattern but not the cell pattern, so it fails
  // the test naming the row (WR-story-rest-6: it is not left out with the method unmeasured). Any
  // table header ends the row. A cell tomllib reads and this reader does not - a literal string
  // value, say - fails the test naming the row too.
  const keyOf = (line) => /^\s*(["']?)(tests_method|implement_method)\1\s*=/.exec(line)
  const quotedCell = /^\s*"?(tests_method|implement_method)"?\s*=\s*"([^"]*)"\s*(?:#.*)?$/
  const rowId = /^\s*id\s*=\s*"([^"]*)"/
  let inKind = false
  let kindId = ''
  let implCells = 0
  let kinds = 0
  const ids = []
  const endRow = () => {
    if (!inKind) return
    assert.equal(implCells, 1,
      `artifacts.toml: the [[story-kind]] row ${kindId || '(id not read)'} gave ${implCells} readable implement_method cells, not one`)
    inKind = false
  }
  for (const line of kindText.split('\n')) {
    if (line.startsWith('[')) { // any header, [table] or [[table]], ends the row being read
      endRow()
      inKind = line.startsWith('[[story-kind]]')
      if (inKind) { kinds += 1; kindId = ''; implCells = 0 }
      continue
    }
    if (!inKind) continue
    const id = rowId.exec(line)
    if (id) { kindId = id[1]; ids.push(id[1]) }
    const key = keyOf(line)
    if (!key) continue
    const cell = quotedCell.exec(line)
    assert.ok(cell, `artifacts.toml: the [[story-kind]] row ${kindId || '(id not read)'} has a ${key[2]} cell this test cannot read: ${line.trim()}`)
    if (!cell[2]) continue
    expected.add(cell[2])
    if (key[2] === 'implement_method') implCells += 1
  }
  endRow()
  assert.ok(kinds > 0, 'artifacts.toml holds no readable [[story-kind]] row: the set would hold the shared steps only')
  // fix-story-methods-C1-1(a): the rows this reader read are exactly the rows the schema's kind
  // enum names, so a row the line reader loses fails here naming it, with its methods.
  const kindEnum = schema('story-unit.schema.json').properties.kind.enum
  assert.deepEqual([...ids].sort(), [...kindEnum].sort(),
    'artifacts.toml: the [[story-kind]] rows read differ from the schema story-unit kind enum')
  const dispatched = new Set()
  for (const name of scenarioNamesSafe()) {
    const run = await runStory(SCENARIOS[name])
    for (const call of run.calls) {
      const m = /^Method: (\S+)\./m.exec(call.prompt || '')
      if (m) dispatched.add(m[1])
    }
  }
  for (const method of expected) {
    assert.ok(dispatched.has(method), `no scenario dispatches the method ${method}`)
  }
  // The converse holds too: a method the corpus dispatches is one P/methods/ ships, so no
  // scenario names a method nobody ships.
  const shipped = new Set(fs.readdirSync(path.join(PLUGIN, 'methods')).filter((f) => f.endsWith('.md')).map((f) => f.replace('.md', '')))
  for (const method of dispatched) {
    assert.ok(shipped.has(method), `the scenario corpus dispatches ${method}, which P/methods/ does not ship`)
  }
})

// Every scenario name but the child's, whose run carries no method at all.
const scenarioNamesSafe = () => Object.keys(SCENARIOS).filter((n) => n !== 'childForm' && n !== 'badId')

test('a tier override reaches every step after the survey', async () => {
  const run = await runStory(SCENARIOS.tierOverride)
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  const survey = first(run, 'survey')
  assert.equal(survey.model, 'sonnet', 'the survey must run at the clerk tier under any override')
  assert.equal(survey.effort, 'low')
  const implement = first(run, 'implement')
  assert.equal(implement.model, 'opus')
  assert.equal(implement.effort, 'low')
  assert.equal(first(run, 'deliver-1').model, 'opus', 'the delivery clerk missed the override')
})

test('the test unit has the schema keys', () => {
  validateValue(schema('story-unit.schema.json'), unit(), 'the scenario unit')
})

test('the result fits the shipped schema', async () => {
  for (const name of ['clean', 'atTheCap', 'awaitingMerge']) {
    const run = await runStory(SCENARIOS[name])
    assert.equal(run.error, null, String(run.error && run.error.message))
    validateValue(schema('workflow-result.schema.json'), run.result, `${name}: the result`)
  }
})

test('the status is the checkpoint', async () => {
  const run = await runStory({
    ...SCENARIOS.clean,
    close: [{ ok: true, error: '', status: 'blocked', progress: false, decisions: [], next: { kind: 'human' }, sync: null, not_pushed: [], uncommitted: [] }],
  })
  assert.equal(run.result.status, 'blocked', 'the script must return the checkpoint status')
  assert.equal(run.result.next.kind, 'human')
  assert.ok(run.result.summary.includes('merged'), 'the script word shapes the summary')
})

test('a child runs no survey and no checkpoint', async () => {
  const u = unit()
  const run = await runStory({
    unit: u,
    args: {
      story: u.id, position: u, run_id: 'r1', project_dir: '/proj', plugin_root: '/plugin',
      tier: null, limits: { agents: 40, passes: 3, delivery_rounds: 3, attempts: 2, spikes_per_step: 2, spikes_per_run: 6 },
    },
  })
  assert.equal(run.error, null, String(run.error && run.error.message))
  assert.deepEqual(run.problems, [], run.problems.join('\n'))
  // The child skips its survey and its checkpoint; the delivery relay is a stage of its own.
  const clerks = run.calls.filter((c) => c.agentType === 'vsdd-factory:clerk')
  assert.equal(clerks.length, 1, 'a child ran a clerk beyond the delivery relay')
  assert.match(clerks[0].prompt, /\nvsdd -C \S+ story deliver /)
  assert.equal(run.calls.some((c) => c.prompt.includes('vsdd survey story')), false, 'a child ran a survey')
  assert.equal(run.calls.some((c) => c.prompt.includes('checkpoint')), false, 'a child ran a checkpoint')
  assert.equal(run.result.status, 'done')
  assert.equal(run.result.progress, undefined, 'a child must not carry the checkpoint fields')
  assert.equal(run.result.next, undefined)
})

test('typed text and an object start the same run', async () => {
  const texted = await runStory({ ...SCENARIOS.clean, args: 'S-1.01' })
  const object = await runStory({ ...SCENARIOS.clean, args: { story: 'S-1.01' } })
  const command = (run) => first(run, 'survey').prompt.split('\n').pop()
  assert.equal(command(texted), command(object))
  assert.match(command(texted), /vsdd survey story --subject S-1\.01 --wait 540 --json$/)
})

test('a bad story id starts no agent', async () => {
  const run = await runStory(SCENARIOS.badId)
  assert.equal(run.error, null)
  assert.equal(run.calls.length, 0, 'a bad id must reach no agent')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /No valid story id was given\./)
})

test('a spike request ends blocked at the survey limit of 0', async () => {
  const run = await story('spikeLimit')
  assert.equal(run.result.status, 'blocked')
  assert.equal(named(run, 'tests').length, 1, 'a spike-limit stop must not retry the step')
  assert.equal(run.calls.filter((c) => c.agentType === 'vsdd-factory:spike-runner').length, 0, 'a spike runner started')
  // The body sets neither spike limit: the survey's word is the run's.
  const body = fs.readFileSync(STORY_FILE, 'utf8')
  const prelude = '<<< stamped:prelude'
  const hand = body.split(prelude)[1] || body
  assert.ok(!/\bspikes_per_(step|run)\s*=/.test(hand), 'the story body assigns a spike limit')
})

test('a survey with no unit closes the run', async () => {
  const run = await story('noUnit')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /no unit for story S-1\.01/)
  assert.match(first(run, 'close').prompt, /--outcome failed/)
})

test('the story budget binds a standalone run', async () => {
  const run = await story('smallBudget')
  assert.equal(run.result.status, 'blocked')
  assert.equal(names(run).includes('review-adversary-l1-p1'), false, 'the cap did not bind before the review')
  assert.ok(run.agentsUsed <= 5, 'the story_agents cap did not bind: ' + run.agentsUsed)
})

test('a survey with no usable tier_override ends blocked', async () => {
  // L2-catchup-fix-1's promise: the override is never defaulted silently. A config that lacks
  // the key, or holds a value of another shape, ends the run blocked at the close.
  for (const config of [{}, { tier_override: 'sonnet' }, { tier_override: { model: 7, effort: true } }]) {
    const run = await runStory({ ...SCENARIOS.clean, survey: (svy) => ({ ...svy, config }) })
    assert.notEqual(run.error, null, `config ${JSON.stringify(config)} did not fail the survey schema`)
    assert.match(String(run.error && run.error.message), /config/, `config ${JSON.stringify(config)}: the error names no config`)
  }
  // A null override is the survey's own "none", and the run proceeds on the roster tiers.
  const run = await story('clean')
  assert.equal(run.result.status, 'done')
})

test('the where text skips an empty contract path', async () => {
  const u = unit({
    bcs: ['BC-1.01.001', 'BC-1.01.002'],
    bc_paths: ['', '/proj/.factory/specs/product/contracts/1.01/BC-1.01.002.md'],
  })
  const run = await runStory({ unit: u })
  assert.equal(run.error, null, String(run.error && run.error.message))
  const tests = first(run, 'tests').prompt
  assert.ok(tests.includes('BC-1.01.002 at /proj/.factory/specs/product/contracts/1.01/BC-1.01.002.md'),
    'the resolvable contract lost its path')
  assert.ok(!tests.includes('BC-1.01.001'), 'the empty member was not skipped')
})

test('an unknown limit key ends the run failed, names the key and still closes', async () => {
  const run = await story('unknownLimit')
  assert.equal(run.result.status, 'failed')
  assert.match(run.result.summary, /bogus_limit/)
  assert.match(first(run, 'close').prompt, /--outcome failed/)
  assert.equal(run.calls.filter((c) => c.agentType !== 'vsdd-factory:clerk').length, 0, 'a run with an unknown limit ran steps')
})

test('the close command, exactly', async () => {
  const run = await story('clean')
  const close = first(run, 'close')
  assert.match(close.prompt, /vsdd -C \/proj checkpoint story --run r1 --json/)
  assert.ok(!close.prompt.includes('--subject'), 'the close carries no --subject (P3BLD-18)')
  // The survey command carries the wait, and no -C (RUN.dir is empty when it is asked).
  const survey = first(run, 'survey')
  assert.match(survey.prompt, /vsdd survey story --subject S-1\.01 --wait 540 --json$/)
  const deliver = first(run, 'deliver-1')
  assert.match(deliver.prompt, /vsdd -C \/proj story deliver --story S-1\.01 --run r1 --wait 540 --json/)
})

test('the shipped story.js carries the meta the plan pins', () => {
  const source = fs.readFileSync(STORY_FILE, 'utf8')
  assert.equal(source.split('\n')[0], 'export const meta = {')
  assert.match(source, /name: 'story'/)
  for (const phase of ['Survey', 'Tests', 'Implement', 'Review', 'Evidence', 'Deliver']) {
    assert.match(source, new RegExp(`\\{ title: '${phase}' \\}`))
  }
})

test('the contract refuses a wrong tier and a foreign agent', () => {
  const fake = {
    calls: [
      { label: 'S-1.01 · survey', agentType: 'vsdd-factory:clerk', model: 'opus', effort: 'xhigh', prompt: BACKGROUND_SENTENCES },
      { label: 'S-1.01 · implement', agentType: 'vsdd-factory:nobody', model: 'sonnet', effort: 'xhigh', prompt: 'Method: tdd. x' },
    ],
  }
  const problems = contract(fake, unit())
  assert.ok(problems.some((p) => p.includes('opus/xhigh is not the tier sonnet/low')), 'the survey tier is not checked')
  assert.ok(problems.some((p) => p.includes('nobody')), 'a foreign agent is not refused')
})

test('the contract refuses a wrong method and a wrong gate', () => {
  // S6R-story-workflow-2: a call must match its row by method, closing gate and flags, not only
  // by agent and tier.
  const fake = {
    calls: [
      { label: 'S-1.01 · implement', agentType: 'vsdd-factory:implementer', model: 'sonnet', effort: 'xhigh',
        prompt: 'Method: docs. x\nFinish by running: vsdd -C /proj gate red --story S-1.01 --run r1 --wait 540 --json. x' },
      { label: 'S-1.01 · repair-1', agentType: 'vsdd-factory:implementer', model: 'sonnet', effort: 'xhigh',
        prompt: 'Method: fix-findings. x\nFinish by running: vsdd -C /proj gate green --story S-1.01 --run r1 --wait 540 --json. x' },
      { label: 'S-1.01 · test-defects', agentType: 'vsdd-factory:test-writer', model: 'sonnet', effort: 'xhigh',
        prompt: 'Method: test-fixes. x\nFinish by running: vsdd -C /proj gate red --story S-1.01 --run r1 --wait 540 --json. x' },
    ],
  }
  const problems = contract(fake, unit())
  assert.ok(problems.some((p) => p.includes('runs method docs, not the row\'s tdd')), 'a wrong method is not refused')
  assert.ok(problems.some((p) => p.includes('closes with gate red, not the row\'s green')), 'a wrong gate is not refused')
  assert.ok(problems.some((p) => p.includes('closes without --since')), 'the repair row does not demand --since')
  assert.ok(problems.some((p) => p.includes('closes without --refreeze')), 'the re-freeze row does not demand --refreeze')
})

// ORCH-2298: the merged close says what was advisory — the review loop's advisory findings as a
// count and a highest severity and nothing of any finding, the verdict still converged and no
// decision opened that did not before.
test('the merged close says the advisory findings\' count and highest severity', async () => {
  const inject = (base) => ({ ...base, data: { ...(base.data || {}), findings: [
    finding({ key: 'code:adv-1', spec_ref: '', repro: '' }),
    finding({ key: 'code:adv-2', spec_ref: '', repro: '' }),
  ] } })
  const run = await story('clean', { steps: { 'review-adversary-l1-p1': inject } })
  const r = run.result
  assert.equal(r.status, 'done')
  assert.equal(r.verdicts[0].outcome, 'converged')
  assert.equal(r.summary,
    'Story S-1.01 is merged at m1: nothing blocking; 2 advisory, the highest high.')
  assert.ok(!r.summary.includes('code:adv-1'), 'the finding\'s own key stands in the summary')
  assert.ok(!r.summary.includes('code:adv-2'), 'the finding\'s own key stands in the summary')
})

// A step answer whose review found these findings and nothing else.
const orcFindings = (found) => (base) => ({ ...base, data: { ...(base.data || {}), findings: found } })

// Every converged loop of the run leaves its advisory findings in one list: the first review's two
// high findings stand in the close's count although the repair loop converged clean. A delivery by
// pull request reads the remote's branch, so the pull request's sentence rides behind the clause.
test('the advisory findings of every converged loop of the run stand in the close\'s count', async () => {
  const adv = (key) => finding({ key, spec_ref: '', repro: '' })
  const run = await story('ciFailed', { steps: { 'review-adversary-l1-p1': orcFindings([adv('code:adv-1'), adv('code:adv-2')]) } })
  const r = run.result
  assert.equal(r.status, 'done')
  assert.equal(r.verdicts[0].outcome, 'converged')
  assert.equal(r.summary,
    'Story S-1.01 is merged at m1: nothing blocking; 2 advisory, the highest high. ' +
    'Pull request https://example/pr/7. The merge is on the remote\'s branch: a delivery by pull request does not move the local branch of that name, and the factory reads the remote\'s. Nothing is left to run.')
})

// The repair loop's findings join the first review's in the count, each key once, and no loop's
// wording overwrites an earlier loop's.
test('the repair loop\'s advisory findings join the first review\'s in the close\'s count', async () => {
  const adv = (key) => finding({ key, spec_ref: '', repro: '' })
  const run = await story('ciFailed', { steps: {
    'review-adversary-l1-p1': orcFindings([adv('code:adv-1'), adv('code:adv-2')]),
    'review-adversary-l2-p1': orcFindings([adv('code:adv-1'), adv('code:adv-3')]),
  } })
  const r = run.result
  assert.equal(r.status, 'done')
  assert.equal(r.summary.startsWith(
    'Story S-1.01 is merged at m1: nothing blocking; 3 advisory, the highest high. '), true,
  )
  assert.equal(r.advisory, 4, 'the result\'s own count is the base\'s: the sum of the loops\' list lengths')
  assert.ok(!r.summary.includes('code:adv-1') && !r.summary.includes('code:adv-2') && !r.summary.includes('code:adv-3'),
    'a finding\'s own key stands in the summary')
})

// A finding the unit waived is neither counted nor named in the merged close.
test('the merged close neither counts nor names a finding the unit waived', async () => {
  const run = await story('clean', {
    unit: unit({ waived: ['code:w1'] }),
    steps: { 'review-adversary-l1-p1': orcFindings([finding({ key: 'code:w1' })]) },
  })
  const r = run.result
  assert.equal(r.status, 'done')
  assert.equal(r.summary, 'Story S-1.01 is merged at m1.')
})

// The delivery round's site hands the unit's waivers too (co-final-product-460-C1-1, levelled behind
// the second pass): a finding the unit waived, returned by the first review, is neither counted nor
// named behind a repair loop that converged clean; the close is the base's sentence byte for byte.
test('the merged close behind a repair loop neither counts nor names a finding the unit waived', async () => {
  const run = await story('ciFailed', {
    unit: unit({ waived: ['code:w1'] }),
    steps: { 'review-adversary-l1-p1': orcFindings([finding({ key: 'code:w1' })]) },
  })
  const r = run.result
  assert.equal(r.status, 'done')
  assert.equal(r.verdicts.map((v) => `${v.loop} ${v.outcome}`).join('; '), '1 converged; 2 converged')
  assert.equal(r.summary,
    'Story S-1.01 is merged at m1. ' +
    'Pull request https://example/pr/7. The merge is on the remote\'s branch: a delivery by pull request does not move the local branch of that name, and the factory reads the remote\'s. Nothing is left to run.')
})
