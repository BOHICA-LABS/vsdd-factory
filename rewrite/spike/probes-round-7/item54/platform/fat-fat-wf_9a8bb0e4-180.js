export const meta = {
  name: 'fat',
  description: 'Round-7 item 54: one expensive step, to measure the budget-cap overshoot',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { calls: { type: 'string' }, last: { type: 'string' } },
  required: ['calls', 'last'],
}

phase('P')
const result = await agent(
  'Make 26 separate Bash calls, one after another, each waiting for the previous one. Call number k (k = 1 to 26) runs exactly: echo FAT-k\n' +
    'substituting the number for k, so the first runs `echo FAT-1` and the last runs `echo FAT-26`. Do not batch them into one command; do not use a loop.\n' +
    'Return exactly: calls = how many Bash calls you made; last = the stdout of your final Bash call.',
  { agentType: 'p7:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'FAT', phase: 'P' },
)
return result
