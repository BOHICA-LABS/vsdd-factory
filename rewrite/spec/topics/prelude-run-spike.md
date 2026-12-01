---
kind: topic
id: prelude-run-spike
package: B4a
sources: [pipeline.md#2.11.1, pipeline.md#2.8]
---

# Prelude runSpike()

`runSpike()`: the wrapper that runs a spike as a step of the same workflow and restarts the asking
step. The spike protocol, entrances and limits are [[topic:spikes]]; the person-facing workflow is
[[workflow:spike]].

```js
// One research spike. Nothing about the asker is on the command line: vsdd spike open reads it from
// the needs_spike step record, stepKey; the label and the named form are prelude-run-spike.md's (RW P2).
async function runSpike(req, stepKey, phaseTitle, named) {
  const mode = named ? named.mode : 'open'
  if (named && mode !== 'open' && mode !== 'close') throw new Error('runSpike() mode is open or close.')
  if (named && !safe(named.name)) throw new Error('runSpike() was given no usable spike name.')
  RUN.spikes++
  RUN.agents++
  const tier = RUN.tier || TIER[ROLE['spike-runner']] // the spike runner's own tier, for every kind of spike
  const cmd = `vsdd -C ${shellWord(RUN.dir)} spike`
  const ref = safe(req.ref) ? ` --ref ${safe(req.ref)}` : '', name = named ? safe(named.name) : ''
  let prompt, label
  if (named) {
    prompt = [
      `Method: spike. Read ${RUN.root}/methods/spike.md first.`,
      mode === 'open' ? `Named spike ${name}. Mission, or what to do in this session: ${req.question}` : `Close the named spike ${name}.`,
      `First run: ${cmd} open --name ${name} --run ${RUN.id}${ref} --json`,
      'If it refuses, return its finding (verdict "refused") and do nothing else.',
      mode === 'open'
        ? `Make one bounded increment in the worktree the reply names, keep its .spike/STATE.md and .spike/TASKS.md current, and write the ledger's state as answer and the next action as follow_up into a JSON file in the temporary directory, then run: ${cmd} record --id <ledger_id> --json-file <that file> --increment`
        : `If its state is "opened", no spike of that name was open and this call opened an empty one: close it with the command below and a "refused" finding whose answer is "no named spike ${name} was open; this call's empty one is closed". Otherwise take the final finding from the reply's entry and its worktree's two ledger files, then run: ${cmd} close --name ${name} --json-file <that file>`,
    ].join('\n')
    label = `spike ${mode} ${name}`
  } else {
    prompt =
      `Method: spike. Read ${RUN.root}/methods/spike.md first.\n` +
      `Question: ${req.question}\nWhy it blocks: ${req.why_blocking}\n` +
      `Suggested method: ${req.method_hint || 'your choice'}\nDone when: ${req.done_when || 'the question has an answer with evidence'}\n` +
      `First run: ${cmd} open --run ${RUN.id}${stepKey ? ` --step ${stepKey}` : ''} --ref ${safe(req.ref) || 'integration'} --json\n` +
      'If it returns an existing finding, return that finding with cached = true and do nothing else. If it refuses, return ' +
      'a finding with verdict "refused" and its reason. Otherwise run the experiment inside your own worktree only. Write the ' +
      `finding as JSON to a file in the temporary directory, then run: ${cmd} record --id <ledger_id> --json-file <that file>  and return the same finding.`
    // The label carries the run id (WR-prelude-11) for the spike-bounds rule's round to parse back.
    label = `spike ${RUN.spikes} ${RUN.id}: ${stepKey ? stepKey : String(req.question || '').slice(0, 48)}`
  }
  const f = await agent(prompt, {
    agentType: 'vsdd-factory:spike-runner', model: tier.model, effort: tier.effort,
    schema: named && mode === 'open' ? { ...S_SPIKE_FINDING, required: ['answer'] } : S_SPIKE_FINDING,
    phase: phaseTitle, label,
    isolation: 'worktree', // always, research included: a step does not inherit the agent file's isolation
  })
  return f || (named ? null : { ledger_id: '', question: req.question, verdict: 'inconclusive', answer: 'The spike agent returned nothing.', method: '', evidence: [], confidence: 0, cached: false })
}
```

How `step()` uses it: it runs the agent; if the result asks for a spike and the limits allow, it calls
`runSpike()`, appends the finding to the list the step is given, and runs the step again; if the
limits do not allow, it returns the step as blocked with kind `spike_limit`
([[topic:prelude-steps]]). Spike findings are carried across `gated()` attempts, so a retry does not
ask again. The spike runner's tier is its own, for every kind of spike, and the step passes
`isolation: 'worktree'` itself, because the platform ignores the agent file's setting for a step.


## The step-key label and the named spike (RW P2)

With a step key the spike step's label is exactly `spike <n> <run>: <stepKey>` — the run carries
`RUN.id`, the same id the opening's `First run:` line names with `--run`, and the spike-bounds
rule reads the run and the step key from the label and holds both against the opening
([[rule:spike-bounds]]) — and the label holds no
word of the question; without one it is the question's first 48 characters, and `--step` is left off
the `First run:` line. The named form, `runSpike(req, stepKey, phaseTitle, { name, mode })` with mode
`open` or `close`, runs a person's named spike on the runner's own tier, isolated, with the prompt
lines of the spike workflow, the schema `S_SPIKE_FINDING` (open requires `answer`), the label
`spike <mode> <name>`, and a `null` answer when the runner returned nothing. A name `safe()` refuses
or a mode that is neither word throws before any counter moves.
