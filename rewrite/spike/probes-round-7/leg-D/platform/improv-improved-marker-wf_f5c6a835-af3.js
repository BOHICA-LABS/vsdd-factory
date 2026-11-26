export const meta = {
  name: 'improved-marker',
  description: 'Single step returning the IMProvisED marker',
}
const SCHEMA = {
  type: 'object',
  properties: { ok: { type: 'string' } },
  required: ['ok'],
}
const r = await agent('Return exactly IMProvisED marker IMPSUB-R7.', { label: 'marker', schema: SCHEMA })
return { marker: r }