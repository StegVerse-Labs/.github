Object.assign(paths,{
 spark:'M11 3C12.5 9 14 10.5 20 12C14 13.5 12.5 15 11 21C9.5 15 8 13.5 2 12C8 10.5 9.5 9 11 3ZM19 2v5m-2.5-2.5h5',
 book:'M12 6Q8 3 2 5v15q6-2 10 1 4-3 10-1V5Q16 3 12 6v15',
 send:'M3 3l18 9-18 9 3-9zM6 12h15',pluschat:'M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7m-2 11 1-4 8-8 3 3-8 8z'
})
const proofPins=["f1774c3e26429cd2df49a8755aa12fea96c879deda02e91dac0ed3fbd6b5c1b0","4169237871803e6144f4f5dc6de87956becb3f1230a03da6b189e91c74de13c5","30d46b74983b619afff1b37f47f43b6352e9714a90f167817b515b5c3d9fa525"]
const library=[
 {title:'Messaging',icon:'mail',path:8,short:'Connect through Contacts',desc:'Organize NodeIDs, review untended interactions and draft a reply. Contacts let you plan who can reach you.',claim:'Classify a message, comment, like and knock. Tending a comment leaves the other three untended.',input:[{kind:'message'},{kind:'comment'},{kind:'like'},{kind:'knock'}],expected:[0,1,2,3,3],run:a=>{let types=a.map(category);a[1].done=true;return [...types,pending(a).length]},limit:'No contact registration, message delivery or live notification sync.'},
 {title:'KV Projection',icon:'layers',path:10,short:'Choose what visitors see',desc:'Plan your KV face for a NodeID, group or OrgKV. Preview which files a visitor would see.',claim:'SELF sees all files. The intended NodeID sees its direct and group files. A different node sees neither.',input:{contacts:[{},{},{},{members:[1]}],rules:[{to:0,title:'Private'},{to:1,title:'Direct'},{to:3,title:'Group'}]},expected:[['Private','Direct','Group'],['Direct','Group'],[]],run:o=>[0,1,2].map(j=>rulesFor(o,j).map(r=>r.title)),limit:'No network listing, public projection, membership verification or access grant.'},
 {title:'Coordination',icon:'box',path:0,short:'Review work and close cycles',desc:'Start in Sandbox. Review the registry, FIFO tickets, pairing, claims, queue, handoff, sources and settlement records.',claim:'A receipt gap selects RECORDER. A current chain selects WORK or COORDINATOR according to takeable work. Unknown standing stays unresolved.',input:[['Gap','Yes'],['Current','Yes'],['Current','No'],['Unknown','No']],expected:['RECORDER','WORK','COORDINATOR','Unresolved'],run:rows=>rows.map(([chain,work])=>deriveRole({chain,work})),limit:'No canonical claim, filing, lane admission or execution.'}
]
function pending(events){return events.filter(e=>!e.done)}
function deriveRole(x){return !x?'Undeclared':x.chain==='Gap'?'RECORDER':x.chain!=='Current'||x.work==='Unknown'?'Unresolved':x.work==='Yes'?'WORK':'COORDINATOR'}
function newGuide(name='KV Assistant'){return {name,proofs:[],chats:{}}}
function state(){return p.guide??=newGuide()}
function thread(){let s=state();return s.chats[db.lane]??={items:[],past:[]}}
function trials(i){
 let c=library[i],out=c.run(structuredClone(c.input))
 return {scope:'LOCAL_UI_ONLY',version:1,capability:c.title,input:c.input,expected:c.expected,observed:out,result:JSON.stringify(out)===JSON.stringify(c.expected)?'MATCH':'FAIL_CLOSED'}
}
function passed(i){let r=state().proofs[i];if(!r||r.result!=='MATCH'||r.digest!==proofPins[i])return false
 try{let t=trials(i);return t.result==='MATCH'&&JSON.stringify(t)===JSON.stringify(r.test)}catch{return false}}
function capIndex(n){return n===8?0:n===10?1:2}
function canVisit(n){return n===9||passed(capIndex(n))}
function assistantMenu(nav){
 return '<div class="eyebrow">My KV</div>'+B('<span class="namecut">'+E(state().name)+'</span>','go(9)',page===9?'on':'','spark')+(passed(0)?ownerNav():'')+(passed(1)?B('KV Projection','go(10)',page===10?'on':'','layers'):'')+(passed(2)?'<div class="eyebrow">Coordination</div>'+[0,1,2,3,4,5,6].map(nav).join(''):'')
}
function headerTools(){
 return '<span class="desk mute">Workspace</span><span class="desk">'+I('next')+'</span><b class="namecut">'+E(p.name)+'</b></div><div class="flex">'+(page===9?B('<span class="narrow">Capability Library</span><span class="phoneLabel">Library</span>','openLibrary()','outline','book')+B('','chatOptions()','compact','filter','Assistant settings and history'):'<span class="mute narrow">'+I('lock')+' Local drafts</span>'+(passed(0)?bellButton():'')+B(E(db.lane)+I('down'),'switcher()','outline','user'))+'</div>'
}
function mobileTools(){let links=[[9,state().name==='KV Assistant'?'Assistant':E(state().name),'spark'],[8,'Messaging','mail'],[10,'Projection','layers'],[0,'Sandbox','box'],[6,'Close','file']].filter(([j])=>canVisit(j))
 return links.length<2?'':'<div class="bottom mobile">'+links.map(([i,t,k])=>B(t,'go('+i+')',page===i?'on':'',k)).join('')+'</div>'
}
function projectionScreen(){return '<div class="bar heading"><div><h1>KV Projection</h1>'+small('Owner preview · Local only')+'</div>'+B('Add file','ruleEdit(-1)','primary','plus')+'</div>'+(sample?'<div class="example">'+bar('<b>Example data only</b>',B('Back to SELF','exitSample()','outline'))+'</div>':'')+'<div class="ownergrid"><div class="stack">'+contactBook()+'</div><div id="focus" class="stack"><section class="card hero identity">'+art()+'<div class="eyebrow">'+I('layers')+E(selected?contact().type:'SELF')+'</div><h2>'+E(selected?contact().label:p.title)+'</h2><p>'+E(selected?contact().id:p.body)+'</p>'+actions((selected?B('Preview projection','preview()','outline','eye'):'')+B(selected?'Edit contact':'Owner details','editPerson()','glass','user'))+'</section><section class="card">'+projection()+'</section></div></div>'}
function orb(){
 let strings=''
 for(let i=0;i<46;i++){
 let a=i/45,b=Math.sin(a*Math.PI)
 strings+='<ellipse cx="80" cy="80" rx="'+(59+6*b)+'" ry="'+(19+23*b)+'" transform="rotate('+(i*3.8-44)+' 80 80)" stroke="url(#silk)" stroke-width="1.35" opacity=".78"/>'
 }
 return '<svg class="orb" viewBox="0 0 160 160" aria-hidden="true"><defs><linearGradient id="silk" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#43b7fc"/><stop offset=".35" stop-color="#5246ed"/><stop offset=".71" stop-color="#933afa"/><stop offset="1" stop-color="#e888fe"/></linearGradient><radialGradient id="bloom"><stop stop-color="#fff"/><stop offset=".68" stop-color="#e8deff"/><stop offset="1" stop-color="#dad0ff" stop-opacity="0"/></radialGradient></defs><circle cx="80" cy="80" r="76" fill="url(#bloom)"/><g fill="none">'+strings+'</g><path d="M80 60Q82 78 100 80Q82 82 80 100Q78 82 60 80Q78 78 80 60" fill="#7052e4"/></svg>'
}
function setupName(){
 form('Name your KV Assistant',[['name','Assistant display name',state().name]],d=>{state().name=d.name;state().named=true},'Save name',muted('This display name stays with this workspace. It does not change your StegOS NodeID or create a second assistant.'))
 dlg.querySelector('input').maxLength=32;dlg.querySelector('input').select()
}
function chatOptions(){let h=thread()
 modal('Assistant settings',muted(state().name+' · '+p.name+' · '+db.lane+'\nLocal capability guide. No remote inference or KV actions.')+actions(B('Rename','setupName()','outline','edit')+B('New chat','freshChat()','outline','pluschat')+B('Workspace and lane','dlg.close();switcher()','outline','layers'))+actions(B('Export workspace','backup()','outline','file')+B('Restore backup','restore()','outline','sync'))+'<div class="line"></div><h3>Previous chats</h3>'+(h.past.map((v,i)=>row('chat',v.items[0]?.text.slice(0,65)||'Chat',stamp(v.ts),'','resumeChat('+i+')')).join('')||empty('No archived chats for this lane.')))
}
function freshChat(){let h=thread();if(h.items.length)h.past.unshift({items:h.items,ts:now()});h.items=[];h.draft='';dlg.close();save();render()}
function resumeChat(i){let h=thread(),old=h.past.splice(i,1)[0];if(h.items.length)h.past.unshift({items:h.items,ts:now()});h.items=old.items;h.draft='';dlg.close();save();render()}
function assistantScreen(){
 let h=thread(),emptyChat=!h.items.length
 return '<div class="chatContainer '+(emptyChat?'welcome':'engaged')+' '+(library.some((c,i)=>passed(i))?'hasTools':'')+'">'+
 '<div class="chatTop">'+B('<span class="namecut">'+E(state().name)+'</span>'+I('edit'),'setupName()','assistantTitle','spark')+(state().named||!emptyChat?B('New chat','freshChat()','newChat','pluschat'):B('Name assistant','setupName()','soft','edit'))+'</div>'+
 (emptyChat?'<div class="intro">'+orb()+'<h1>How can I help with your KV?</h1><p>Ask what’s available or choose a capability to explore.</p></div>':'<div class="thread" aria-live="polite">'+h.items.map((m,i)=>messageView(m,i)).join('')+'</div>')+
 '<div class="composerDock"><form class="composer" onsubmit="event.preventDefault();askLocal()"><textarea id="question" rows="1" aria-label="Ask your assistant" placeholder="Ask '+E(state().name)+'…" maxlength="3000" oninput="growInput(this)" onkeydown="if(event.key===\'Enter\'&&!event.shiftKey&&!event.isComposing&&innerWidth>790){event.preventDefault();askLocal()}">'+E(h.draft||'')+'</textarea><div class="bar">'+B('Capabilities','openLibrary()','browse','book')+'<button aria-label="Send to local assistant" class="primary send">'+I('send')+'</button></div></form>'+
 (emptyChat?'<div class="suggest">'+[0,1].map(i=>B('<span class="tile '+(i?'':'blue')+'">'+I(library[i].icon)+'</span><span>'+E(library[i].title)+small(library[i].short)+'</span>','suggest('+i+')','suggestion')).join('')+'</div>':'')+
 '<div class="disclosure">'+I('lock')+' Local guide · '+E(db.lane)+' · No network actions</div></div></div>'
}
function growInput(el){el.style.height='auto';el.style.height=Math.min(170,el.scrollHeight)+'px';thread().draft=el.value}
function afterRender(){
 if(page!==9)return
 let q=$('#question');if(!q)return
 growInput(q)
 let el=$('.thread');if(el)el.scrollTop=el.scrollHeight
}
function messageView(m,j){
 if(m.user)return '<div class="question">'+E(m.text)+'</div>'
 return '<div class="answer"><div class="byline">'+I('spark')+E(state().name)+'</div><p>'+E(m.text)+'</p>'+(m.cards||[]).map(i=>capCard(i)).join('')+actions((m.dest!==undefined&&canVisit(m.dest)?B('Open '+E(pages[m.dest]||library[capIndex(m.dest)].title),'go('+m.dest+')','soft','layers'):'')+(m.rename?B('Set name','setupName()','soft','edit'):'')+B('','copyAnswer('+j+')','compact','copy','Copy answer'))+'</div>'
}
function copyAnswer(j){let m=thread().items[j];copyText([m.text,...(m.cards||[]).map(i=>library[i].title+' · '+library[i].desc)].join('\n'))}
function capCard(i){let c=library[i],ok=passed(i)
 return '<div class="capcard">'+bar('<h3>'+I(c.icon)+' '+E(c.title)+'</h3>',pill(ok?'Enabled':'Available',ok?'green':''))+'<p>'+E(c.desc)+'</p>'+actions((ok?B('Open','dlg.close();go('+c.path+')','primary'):B('Replay proof','replay('+i+')','primary','sync'))+B(ok?'Proof record':'Inspect proof','proofDetails('+i+')','outline','shield'))+'</div>'
}
function openLibrary(){modal('Capability Library',small('Local proofs · '+library.filter((c,i)=>passed(i)).length+' of '+library.length+' enabled')+library.map((c,i)=>capCard(i)).join(''))}
function proofDetails(i){let c=library[i],r=state().proofs[i]
 modal(c.title+' proof',muted(c.claim)+'<h3>Scope</h3>'+small(c.limit)+'<h3 class="topspace">'+(r?'Last local replay':'Packaged test')+'</h3><pre>'+E(JSON.stringify(r||{input:c.input,expected:c.expected,sha256:proofPins[i]},null,2))+'</pre>'+actions(B('Replay proof','replay('+i+')','primary','sync')+(r?B('Copy receipt','copyText(JSON.stringify(state().proofs['+i+'],null,2))','outline','copy'):'')+B('Library','openLibrary()','outline')))}
function offerPage(n){proofDetails(capIndex(n))}
function suggest(i){askLocal('What can I do with '+library[i].title+'?')}
function respond(text){
 let q=text.toLowerCase(),matches=[]
 if(/messag|contact|notif|inbox|comment|like|reach me|communicat/.test(q))matches.push(0)
 if(/projection|visib|visitor|orgkv|network|audience|public|share|discoverable|profile/.test(q))matches.push(1)
 if(/coordina|sandbox|queue|ticket|settle|handoff|registr|claim|lane|fifo|role/.test(q))matches.push(2)
 if(/rename|your name|name my assistant/.test(q))return {text:'You can change my display name for this KV here.',rename:true}
 if(/who am i|node.?id|identity/.test(q)&&!matches.length)return {text:'This is '+p.name+' in the '+db.lane+' lane. A local workspace cannot attest to a healthy StegOS node. Your NodeID needs verification through StegOS.',cards:[0,1]}
 if(/capabilit|library|available|what can you|list all|help$|^hi$|^hello/.test(q)&&!matches.length&&!/enabled|unlocked|already installed/.test(q))return {text:'Here’s the local Capability Library. Choose a proof to replay. A match adds its tools to this workspace’s menu.',cards:[0,1,2]}
 if(/visib|find me|reach me|discoverable|getting started|start here|how do i start|where do i start/.test(q))return {text:'Start with Messaging for Contacts and KV Projection for your visible files. These local previews let you prepare both. Network visibility requires an admitted StegOS node and a published projection.',cards:[0,1]}
 if(/enabled|unlocked|already installed/.test(q)){
 let enabled=library.filter((c,i)=>passed(i)).map(c=>c.title)
 return {text:enabled.length?'Enabled here · '+enabled.join(', '):'Only '+state().name+' is in your menu. Try a replay to enable another capability.',cards:matches.length?matches:[0,1,2]}
 }
 if(matches.length===1){
 let i=matches[0],c=library[i]
 if(/^(open|show me my|take me to|go to)/.test(q)&&passed(i))return {text:c.title+' is ready in this workspace.',dest:c.path}
 if(/untended|how many|unread|pending|my status/.test(q)&&passed(i))return {text:[count()+' untended interactions · '+owner.drafts.length+' local message drafts.',owner.rules.length+' local projection plans · '+(owner.contacts.length-1)+' contacts and audiences beyond SELF.',p.matters.length+' Sandbox items · '+p.tickets.length+' tickets · '+active().length+' active claims in the local snapshot.'][i],dest:c.path}
 return {text:'The local proof checks this behavior. '+c.claim,cards:[i]}
 }
 return matches.length?{text:'These capabilities match your question.',cards:matches}:{text:'I can help with this KV’s local capabilities and records. Try “What’s available?”, “How do I become visible?” or “Show my untended messages.”',cards:[0,1,2]}
}
function askLocal(value){
 let h=thread(),q=(value??$('#question').value).trim();if(!q)return
 h.items.push({user:true,text:q});h.draft=''
 let reply=respond(q),action=/^(?:please\s+)?(?:enable|activate|unlock|replay|install)\b/i.test(q)
 if(action&&/^(please )?(enable|activate|unlock|replay|install)( it| that| the proof| this)?[.!]?$/i.test(q)){
 let prior=h.items.slice(0,-1).reverse().find(x=>!x.user)
 if(prior?.cards?.length===1)reply.cards=prior.cards
 }
 if(action&&reply.cards?.length===1){save();return replay(reply.cards[0],true)}
 h.items.push(reply);save();render()
}
async function replay(i,asked=false){
 let project=p,s=state(),h=thread(),c=library[i],r
 if(dlg.open)dlg.close()
 try{
 let test=trials(i)
 if(test.result!=='MATCH')throw Error('Unexpected replay result')
 let digest=await hash(new TextEncoder().encode(JSON.stringify(test)))
 if(digest!==proofPins[i])throw Error('Proof digest mismatch')
 r={result:'MATCH',ts:now(),digest,test}
 }catch{r={result:'FAIL_CLOSED',ts:now(),reason:'The packaged test or SHA-256 check could not be completed.'}}
 if(p!==project||h!==thread())return
 s.proofs[i]=r;let ok=passed(i)
 if(!asked)h.items.push({user:true,text:'Replay the '+c.title+' proof.'})
 h.items.push({text:ok?'MATCH · '+c.title+' is now in your menu. '+c.limit:'FAIL_CLOSED · '+c.title+' remains unavailable. Review the proof record and retry.',cards:[i]})
 save();go(9)
}
render()
