export const meta = {
  name: 'schem',
  description: 'Round-10 P10-6: does a step whose data is an open object return the fields its prompt names?',
  phases: [{ title: 'P' }],
}

// The schema leaves `data` an open object: no properties, no required inner keys.
const S = {
  type: 'object',
  properties: {
    data: { type: 'object' },
  },
  required: ['data'],
}

const PROMPT = `Call StructuredOutput exactly once, then end your turn. Do not run any command. Do not write or read any file.

Give the field data exactly this JSON object, verbatim, with exactly these two field names and no others:

{"key_alpha": "ALPHA-MARKER-310", "key_bravo": "BRAVO-MARKER-310"}

The result schema of this step constrains data only to be an object; the two field names above come from this prompt, not from the schema. They are what this step is supposed to return.`

phase('P')
const r = await agent(PROMPT, {
  agentType: 'p10s:w',
  model: 'sonnet',
  effort: 'low',
  schema: S,
  label: 'open schema step',
  phase: 'P',
})
return r
