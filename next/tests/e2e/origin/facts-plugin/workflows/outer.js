export const meta = {
  name: 'outer',
  description: 'The facts: a parent workflow that starts a child with workflow()',
  phases: [{ title: 'OUT' }],
}

phase('OUT')
const child = await workflow('inner', {})
return { child }
