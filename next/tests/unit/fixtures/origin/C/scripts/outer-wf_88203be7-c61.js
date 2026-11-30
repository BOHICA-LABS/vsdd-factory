export const meta = {
  name: 'outer',
  description: 'Round-6 leg C: calls the plugin workflow vsdd-factory:inner through workflow()',
  phases: [{ title: 'OUT' }],
}

phase('OUT')
log('outer: calling vsdd-factory:inner')
let inner = null
let err = ''
try {
  inner = await workflow('vsdd-factory:inner', 'legC')
} catch (e) {
  err = String(e)
}
return { inner, err }
