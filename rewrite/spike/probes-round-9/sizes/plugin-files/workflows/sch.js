export const meta = {
  name: 'sch',
  description: 'Round-9 P9-13: nested oneOf(null, object) in a step result schema',
  phases: [{ title: 'P' }],
}

const INNER = {
  type: 'object',
  properties: { model: { type: 'string' }, effort: { type: 'string' } },
  required: ['model', 'effort'],
}
const CFG = {
  type: 'object',
  properties: {
    config: {
      type: 'object',
      properties: {
        tier_override: { oneOf: [{ type: 'null' }, INNER] },
      },
      required: ['tier_override'],
    },
  },
  required: ['config'],
}

phase('P')
const nullValue = await agent(
  'Platform probe step. Do not use any tool. Immediately call StructuredOutput with exactly this value: {"config": {"tier_override": null}}',
  { agentType: 'p9s:worker', model: 'sonnet', effort: 'low', schema: CFG, label: 'NULL-V', phase: 'P' },
)
const objectValue = await agent(
  'Platform probe step. Do not use any tool. Immediately call StructuredOutput with exactly this value: {"config": {"tier_override": {"model": "m", "effort": "e"}}}',
  { agentType: 'p9s:worker', model: 'sonnet', effort: 'low', schema: CFG, label: 'OBJ-V', phase: 'P' },
)
const stringValue = await agent(
  'Platform probe step. Do not use any tool. Immediately call StructuredOutput with exactly this value: {"config": {"tier_override": "none"}}',
  { agentType: 'p9s:worker', model: 'sonnet', effort: 'low', schema: CFG, label: 'STRING-CONTROL', phase: 'P' },
)
return { null_value: nullValue, object_value: objectValue, string_control: stringValue }
