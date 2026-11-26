export const meta = {
  name: 'inner',
  description: 'Round-6 leg C child: one typed step, one Bash command',
  phases: [{ title: 'IN' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('IN')
const a = await agent(
  'Run exactly one Bash command: echo inner-child-$((5+5)). Return exactly its stdout as out.',
  { agentType: 'p6:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'CHILD', phase: 'IN' },
)
return { child: a }
