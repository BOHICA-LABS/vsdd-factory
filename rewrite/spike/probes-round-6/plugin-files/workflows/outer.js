export const meta = {
  name: 'outer',
  description: 'Round-6 leg C: calls the plugin workflow p6:inner through workflow()',
  phases: [{ title: 'OUT' }],
}

phase('OUT')
log('outer: calling p6:inner')
let inner = null
let err = ''
try {
  inner = await workflow('p6:inner', 'legC')
} catch (e) {
  err = String(e)
}
return { inner, err }
