---
kind: topic
id: prelude-steps
package: B4a
sources: [pipeline.md#2.11.1]
---

# Prelude steps

The prelude functions that run a step: `brief()`, `step()`, `gated()` and `relay()`. The constants,
parser and schemas around them are [[topic:prelude]]; the spike wrapper is
[[topic:prelude-run-spike]]. A result is usable when it comes back at all and its `step` echoes the
identity's `name`, `subject` and `method` and, where the step was given a `pass`, the identity's
`loop` and `pass` besides (ORCH-33); an unusable result is retried within `RUN.limits.attempts`, and
the step ends `failed` with 'The step returned no usable result.' when they are spent. A step whose
agent ended without a recorded result is never passed over in silence (ORCH-1552): the next attempt's
task carries a sentence the script can know of why the last attempt was lost, its full stop repaired;
a usable result clears it; and the loss record carries the attempt and that sentence, so the story's
end names the step and the cause. It is not the store's own refusal sentence: a store refusal is a
hook block the agent itself reads, and an agent the platform ended arrives as `null`, so the script
says that the agent ended without a recorded result (or that the result it returned does not name
this step), in the task and on the record. A result that carries an `error` key is a form the
platform does not send; where one arrives, the step is started again and that text is the sentence.

```js
// What every step is told. o.closing is a vsdd command without "vsdd"; with o.each the command
// holds <id> and is run once per item, and gated() requires every entry to pass.
function brief(id, n, task, spikes, o) {
  return [
    `Method: ${o.method}. Read ${RUN.root}/methods/${o.method}.md first.`,
    task,
    `Project directory: ${RUN.dir}.`,
    'You are running as a workflow step. If you cannot finish without an experiment, stop, return status "needs_spike" and fill spike_request with one question. A spike will be run for you in isolation and this step will be started again with the finding.',
    spikes.length ? `Spike findings already obtained for this step: ${JSON.stringify(spikes)}` : '',
    n > 1 || o.dirty ? 'Earlier work on this step may be on disk, some of it uncommitted. Check before redoing it.' : '',
    `Return step = ${JSON.stringify({ ...id, attempt: n })} unchanged. The store holds the result to these limits: the summary is at most ${S_STEP_RESULT.properties.summary.maxLength} characters, data is present (an empty object where the method names none), and every gate entry is the gate's output whole.`,
    o.closing
      ? `Finish by running${o.each ? `, once for each ${o.each}` : ''}: vsdd -C ${shellWord(RUN.dir)} ${o.closing} --wait 540 --json  with a Bash timeout of 600000. If it prints state "pending", run the same command again. Put its final output in gates.`
      : '',
  ].filter(Boolean).join('\n')
}

// Run one step. o.method is required; retries an unusable result; serves spike requests within the limits.
// The identity carries the method and, on review, fix and arbitrate steps, the loop and pass
// (topics/verdicts.md), so a re-run of one pass writes new records instead of overwriting old ones.
async function step(type, name, subject, task, o = {}) {
  if (!o.method) throw new Error(`Step ${name} names no method.`)
  const tier = RUN.tier || TIER[OVERRIDE[`${RUN.wf}/${o.stage || name}`] || ROLE[type]]
  if (!tier) throw new Error(`Agent "${type}" is not in the roster, and no tier override covers ${RUN.wf}/${o.stage || name}.`)
  const id = { run: RUN.id, workflow: RUN.wf, name, subject, method: o.method, ...(o.pass ? { loop: o.loop || 1, pass: o.pass } : {}) }
  const spikes = o.spikes || []
  let bad = 0, refused = ''
  for (let n = 1; ; n++) {
    if (RUN.agents >= RUN.limits.agents)
      return made(id, 'blocked', 'agent_budget', 'The agent budget for this run is spent.')
    if (typeof budget !== 'undefined' && budget.total && budget.remaining() < TOKEN_FLOOR)
      return made(id, 'blocked', 'agent_budget', 'The token budget for this run is nearly spent.')
    RUN.agents++
    // ORCH-1552: the step's next attempt starts with the last refusal's sentence in its task, its full stop repaired.
    // The identity's attempt is brief's own stamp (the base's Return-step line carried it first).
    const said = refused && !refused.endsWith('.') ? `${refused}.` : refused
    const retryTask = said ? `${task}\nThe step's last attempt was refused: ${said} Start the step again; the store holds every result to its limits.` : task
    const r = await agent(brief(id, n, retryTask, spikes, o), {
      agentType: 'vsdd-factory:' + type, model: tier.model, effort: tier.effort, schema: stepSchema(o.data),
      phase: o.phase, label: `${subject} · ${name} #${n}`,
    })
    if (!r || !r.step || r.step.name !== name || r.step.subject !== subject || r.step.method !== o.method || (o.pass && (r.step.loop !== (o.loop || 1) || r.step.pass !== o.pass))) { // ORCH-33: a review, fix or arbitrate result names the loop and pass its brief gave it
      // The platform never sends a result carrying an error key: the store's refusal is a hook block
      // the agent itself reads, and an agent the platform ended arrives as null (workflow-shape.md). The
      // error-key arm is the seam where a store-recorded sentence could ride when one is built.
      refused = !r ? 'the agent ended without a recorded result'
        : typeof r.error === 'string' && r.error.trim() ? r.error.trim()
          : 'the result the agent returned does not name this step'
      if (++bad >= RUN.limits.attempts)
        return { ...made(id, 'failed', 'other', 'The step returned no usable result.'), step: { ...id, attempt: n }, refused }
      continue
    }
    refused = '' // a usable result answers the refusal: the attempt after a spike is not told of it again
    if (r.status !== 'needs_spike') return r
    const q = r.spike_request
    if (!q || !q.question) return made(id, 'failed', 'other', 'The step asked for a spike without a question.')
    const over = spikes.length >= RUN.limits.spikes_per_step || RUN.spikes >= RUN.limits.spikes_per_run
    if (over) return { ...r, status: 'blocked', blocked: { kind: 'spike_limit', reason: 'The spike limit for this step or run is reached.', question: q.question } }
    // The tool also counts per run id: parent and children share the limit.
    const f = await runSpike({ ...q, ref: q.ref || r.head || '' }, `${RUN.wf}/${subject}/${name}.${n}`, o.phase)
    if (f.verdict === 'refused') return { ...r, status: 'blocked', blocked: { kind: 'spike_limit', reason: f.answer, question: q.question } }
    spikes.push(f)
  }
}

// Run a step until its gate passes on the commit it left behind; spike findings carry across
// attempts. With o.each (CL-R3; E1 to E4 in topics/prelude-steps.md): the last entry of a
// subject counts, its sha is not held to head, subjects already answered are answered again, needs are empty.
async function gated(type, name, subject, task, gate, o = {}) {
  let note = '', seen = new Set()
  const spikes = []
  for (let i = 1; i <= RUN.limits.attempts; i++) {
    // Keep o.stage for every attempt, so the OVERRIDE lookup resolves the retry's tier.
    const r = await step(type, i === 1 ? name : `${name}-retry${i - 1}`, subject, task + note, { ...o, stage: o.stage || name, spikes })
    if (r.status !== 'done') return r
    const all = (r.gates || []).filter((x) => x.gate === gate)
    const units = (r.data && r.data.units) || []
    let gs = [all.filter((g) => g.sha === r.head).pop() || all[all.length - 1]].filter(Boolean), ok = (g) => g.passed && g.sha === r.head, bad = gs.filter((g) => !ok(g)), why = [] // ORCH-708: without o.each the answer at the step's own head counts (the last entry whose sha is r.head, else the last), not the first
    if (o.each) { // E1 the last entry of a subject; E2 a story's sha is gate plan's, not this step's head
      const last = new Map(); for (const g of all) last.set(g.subject, g)
      gs = [...last.values()]; ok = (g) => g.passed && units.some((u) => u.id === g.subject)
      for (const s of seen) if (!last.has(s)) why.push(`${s}: no gate result this time`) // E3
      for (const g of gs) seen.add(g.subject)
      for (const g of (bad = gs.filter((g) => !ok(g)))) why.push(`${g.subject}: ` + (g.passed ? 'passed, but its unit is not in data.units' : (g.failures || []).join('; ')))
      const keyOf = (n) => (typeof n === 'string' ? n : JSON.stringify(n))
      // E4 over every entry of this attempt (prelude-steps.md), not the last entry of each subject
      const lists = all.filter((g) => Array.isArray(g.metrics && g.metrics.missing)).map((g) => g.metrics.missing.map(keyOf))
      const needs = lists.length ? lists.reduce((a, s) => a.filter((n) => s.includes(n))) : null // E4
      if (gs.length && (needs === null || needs.length)) why.push(`the route still needs: ${needs === null ? 'unknown (no result listed metrics.missing)' : needs.join(', ')}`)
    }
    if (gs.length && !bad.length && !why.length) return r
    const failures = o.each ? why : bad.map((g) => (g.failures || []).join('; '))
    note = `\nThe ${gate} gate did not pass last time: ${gs.length || failures.length ? failures.join(' | ').slice(0, 1500) : 'no gate result was returned'}. Deal with that first.` +
      (o.each ? ` Then run the closing command again for every ${o.each}, and return every unit.` : '')
  }
  return made({ run: RUN.id, workflow: RUN.wf, name, subject, method: o.method }, 'blocked', 'gate', `The ${gate} gate still fails after ${RUN.limits.attempts} attempts.`)
}

// The vsdd commands whose call survives being moved to the background (topics/long-commands.md);
// the relay names a job to the clerk by its own list, so no script can forget (D4).
const JOB_COMMANDS = ['gate red', 'gate green', 'gate wave', 'gate release', 'gate ingest', 'gate contracts', 'gate integration', 'gate sweep', 'story deliver', 'release', 'plan schedule', 'sync']

// The first required key the answer lost, dotted at every depth the schema names ('config.frame'); '' when none
// is. A required value of the wrong type is the key lost; a null branch keeps its null (ORCH-205).
function lostKey(schema, answer, prefix) {
  const s = (schema && schema.anyOf && schema.anyOf[0]) || schema || {}
  for (const key of s.required || []) {
    const node = (s.properties || {})[key] || {}, path = prefix ? `${prefix}.${key}` : key
    const have = answer ? answer[key] : undefined, kind = node.type
    const nullOk = Array.isArray(node.oneOf) && node.oneOf.some((b) => b && b.type === 'null'), shaped = kind === 'object' ? typeof have === 'object' && !Array.isArray(have) : kind === 'array' ? Array.isArray(have) : kind === 'string' ? typeof have === 'string' : kind === 'boolean' ? typeof have === 'boolean' : kind === 'integer' || kind === 'number' ? typeof have === 'number' : undefined
    if (have === undefined || (have === null && !nullOk) || shaped === false) return path
    if (kind === 'object') { const sub = lostKey(node, have, path); if (sub) return sub }
  }
  return ''
}
// Run one vsdd command through the clerk and return its JSON output. One retry on nothing or on a lost key.
async function relay(name, subject, command, schema, phaseTitle) {
  const full = RUN.dir ? command.replace(/^vsdd /, `vsdd -C ${shellWord(RUN.dir)} `) : command
  const rest = command.startsWith('vsdd ') ? command.slice(5) : null // the command without its "vsdd" head
  const job = rest && JOB_COMMANDS.some((j) => rest === j || rest.startsWith(j + ' ')) ? ' This command is a job.' : ''
  let lost = ''
  for (let n = 1; n <= 2; n++) {
    // No agent-limit check: the checkpoint releases the lock and must always
    // be attempted; runStories reserves the close (the child deliver relay too).
    RUN.agents++
    const r = await agent(
      'Run exactly this command, with a Bash timeout of 600000, and return the JSON it prints as your result, whole: every key of every object the schema names. ' +
        'If the JSON has state "pending", run the same command again, and repeat until it does not. Do not interpret, repair or summarise it. If a call that finished printed no JSON, return ' + JSON.stringify(emptyOf(schema)) + ' with "error" set to what it printed. ' +
        'Call `vsdd` by its bare name; when a call ends 127 (the program was not found), do not search for it and do not call it by another path: return the schema\'s empty object with "ok" false and "error" set to "vsdd_not_on_path". ' +
        'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. Otherwise wait for it, as the notice says.' + job + '\n' + full,
      {
        agentType: 'vsdd-factory:clerk', model: (RUN.tier || TIER.clerk).model, effort: (RUN.tier || TIER.clerk).effort,
        schema, phase: phaseTitle, label: `${subject} · ${name}${n > 1 ? ' (retry)' : ''}`,
      },
    )
    if (r && !(lost = lostKey(schema, r, ''))) return r
  }
  if (lost) return { ...emptyOf(schema), ok: false, error: `The clerk's relay lost ${lost}.` }
  return { ...emptyOf(schema), ok: false, error: 'The clerk step returned nothing, twice.' }
}

function emptyOf(schema) {
  const s = (schema && schema.anyOf && schema.anyOf[0]) || schema || {}, out = {}
  for (const key of s.required || []) {
    const p = (s.properties || {})[key] || {}
    const t = p.type
    out[key] = (Array.isArray(p.oneOf) && p.oneOf.some((b) => b && b.type === 'null')) ? null : t === 'integer' || t === 'number' ? 0 : t === 'boolean' ? false : t === 'array' ? [] : t === 'object' ? emptyOf(p) : ''
  }
  return out
}
```

Without `o.each`, the answer that counts is the one of the step's own head, not the first: the last
entry of the gate whose `sha` is the result's `head`, else the last entry, and a retry's note is
built from the entry that counted — a builder that answered twice in one step, a failed run and
then a green one at the head it left, is not sent round for the older failure (ORCH-708). A step
is taken only when the answer that counts passed at its head: a step whose last answer at its head
failed is retried, and so is a step with no answer at its head, whose last answer gives the retry's
note and nothing else.


## The gated step with `each`

With `o.each`, `gated()` judges every entry of the step's gate result by four rules (CL-R3): E1, the
last entry of a subject counts; E2, an entry passes when it passed and a unit whose `id` is the
subject is in `data.units` — the entry's `sha` is the digest `gate plan` read, and is not held to the
step's `head` (D2); E3, every subject any attempt returned an entry for has one in this attempt; E4,
no need is missing, where a need is missing when every entry of this attempt with an array
`metrics.missing` lists it, a string by its text and anything else by its JSON — two entries of one
subject both count, the attempt's entries, not the last entry of each subject — and where no such
array cannot measure and does not pass. The retry note joins with `|`: the failures of a subject, a
subject whose unit is not in `data.units`, a subject with no gate result this time, and the route's
needs, named or `unknown (no result listed metrics.missing)`.

## The token floor

The token floor reads the platform's `budget` object where a script has one; the survey returns no
token key ([[packaging:tests-workflows]]). On the platform of [[topic:platform-proven-8]] the floor
never fires: on 2.1.332 `budget.total` is null whatever the session's caps or a `+500k` directive,
because `spent()` counts output tokens.
