export const meta = {
  name: 'wid',
  description: 'Round-10 P10-5: twenty writing steps in one parallel() call',
  phases: [{ title: 'P' }],
}

const S = {
  type: 'object',
  properties: {
    wrote: { type: 'string' },
  },
  required: ['wrote'],
}

const N = 20

phase('P')
const jobs = []
for (let i = 1; i <= N; i++) {
  const prompt = `Do these three things, each exactly once, in order.
1. Bash: echo WID-START-${i}-$(date +%s)
2. Write: create the file wid-${i}.txt (in your current working directory) containing exactly one line: WID-CONTENT-${i}
3. Bash: echo WID-END-${i}-$(date +%s)
Then call StructuredOutput once and return: wrote = WID-OK-${i}.
Then end your turn.`
  jobs.push(() => agent(prompt, {
    agentType: 'p10s:w',
    model: 'sonnet',
    effort: 'low',
    schema: S,
    label: 'wid step ' + i,
    phase: 'P',
  }))
}
const res = await parallel(jobs)
return { count: Array.isArray(res) ? res.length : String(res), results: res }
