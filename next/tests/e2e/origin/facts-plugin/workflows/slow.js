export const meta = {
  name: 'slow',
  description: 'The facts: a workflow whose one step sleeps, for the killed fact (F11)',
  phases: [{ title: 'S' }],
}

phase('S')
const a = await agent('Run exactly one Bash command: sleep 30 and echo done. Return its stdout.', {
  agentType: 'ofacts:worker', model: 'sonnet', effort: 'low', label: 'SLOW', phase: 'S',
})
return { slow: a }
