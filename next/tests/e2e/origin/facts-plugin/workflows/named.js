export const meta = {
  name: 'named',
  description: 'The facts: a named workflow with one Bash step, holding non-ASCII (item 94)',
  phases: [{ title: 'P' }],
}

phase('P')
// clear-driver: the step's echo holds U+00B7 and U+2014, which UTF-8 keeps.
const a = await agent('Run exactly one Bash command: echo "one · two —". Return its stdout.', {
  agentType: 'ofacts:worker', model: 'sonnet', effort: 'low', label: 'N1', phase: 'P',
})
return { one: a }
