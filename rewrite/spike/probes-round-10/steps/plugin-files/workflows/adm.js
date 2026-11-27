export const meta = {
  name: 'adm',
  description: 'Round-10 P10-13: two labelled steps, one Bash call each, then a control label',
  phases: [{ title: 'P' }],
}

const S = {
  type: 'object',
  properties: {
    marker: { type: 'string' },
  },
  required: ['marker'],
}

const A = `Run exactly one Bash command: echo ADM-STEP-ONE-OK
Then call StructuredOutput once and return: marker = the exact stdout of that command.
Then end your turn.`

const B = `Run exactly one Bash command: echo ADM-STEP-TWO-OK
Then call StructuredOutput once and return: marker = the exact stdout of that command.
Then end your turn.`

phase('P')
const one = await agent(A, {
  agentType: 'p10s:w',
  model: 'sonnet',
  effort: 'low',
  schema: S,
  label: 'spike 7: probeKey',
  phase: 'P',
})
const two = await agent(B, {
  agentType: 'p10s:w',
  model: 'sonnet',
  effort: 'low',
  schema: S,
  label: 'controlLabel two',
  phase: 'P',
})
return { one, two }
