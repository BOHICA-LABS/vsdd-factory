export const meta = {
  name: 'inner',
  description: 'The facts: the child of outer, one Bash step',
  phases: [{ title: 'IN' }],
}

phase('IN')
const a = await agent('Run exactly one Bash command: echo inner-child. Return its stdout.', {
  agentType: 'ofacts:worker', model: 'sonnet', effort: 'low', label: 'C1', phase: 'IN',
})
return { child: a }
