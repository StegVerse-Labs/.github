;(async()=>{
assert.equal(page,9);assert(!canVisit(0));assert(!canVisit(8));assert(!canVisit(10));assert.equal(respond('What can I do with messaging?').cards[0],0)
for(let i=0;i<3;i++){assert.equal(trials(i).result,'MATCH');await replay(i);assert(passed(i));go(library[i].path);assert.equal(page,library[i].path);go(9)}
for(let i=0;i<11;i++)go(i)
let original=state().proofs[0].digest;state().proofs[0].digest="altered";assert(!passed(0));state().proofs[0].digest=original;assert(passed(0))
let old=library[1].run;library[1].run=()=>[];assert(!passed(1));await replay(1);assert.equal(state().proofs[1].result,'FAIL_CLOSED');library[1].run=old;assert(!passed(1));assert(passed(0))
db.ix=db.projects.push(project('Second'))-1;go(9);assert(!passed(0));assert(!thread().items.length);db.ix=0;go(9);assert(passed(0));console.log('PASS')
})().catch(e=>{console.error(e);process.exitCode=1})
