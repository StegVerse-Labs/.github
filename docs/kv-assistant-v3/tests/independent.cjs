;(async()=>{
 const ids=[8,10,0]
 assert.equal(page,9)
 for(const target of ids)assert.equal(canVisit(target),false)
 for(const i of [1,2,0]){
  db.ix=db.projects.push(project('Test '+i))-1
  go(9)
  await replay(i)
  assert.deepEqual(ids.map(canVisit),ids.map((_,n)=>i===n))
  assert.equal(state().proofs[i].result,'MATCH')
  console.log('PASS independent',library[i].title)
 }
 let before=library[0].run
 library[0].run=()=>['deliberately wrong']
 await replay(0)
 assert.equal(state().proofs[0].result,'FAIL_CLOSED')
 library[0].run=before
 assert.equal(canVisit(8),false)
 console.log('PASS reject and retain failure')
 db.ix=1;go(9);assert.deepEqual(ids.map(canVisit),[false,true,false])
 assert(thread().items.some(m=>m.text.includes('KV Projection')))
 db.ix=0;go(9);assert.equal(thread().items.length,0)
 assert.deepEqual(ids.map(canVisit),[false,false,false])
 console.log('PASS project isolation and return')
})().catch(e=>{console.error(e);process.exitCode=1})
