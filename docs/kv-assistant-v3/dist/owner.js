Object.assign(paths,{
 bell:'M5 10a7 7 0 1 1 14 0c0 6 3 6 3 8H2c0-2 3-2 3-8M10 21q2 2 4 0M12 2v1',
 mail:'M2 5h20v14H2zM2 6l10 8 10-8',group:'M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 21a8 7 0 0 1 16 0M17 5q6 3 0 7M19 15q3 2 3 5',
 org:'M4 21V3h12v18M16 10h5v11M2 21h21M8 7h4M8 11h4M8 15h4',
 paper:'M21 11l-9 9a6 6 0 0 1-9-9l9-9a4 4 0 0 1 6 6L9 17a2 2 0 0 1-3-3l9-9',
 eye:'M1 12Q12 -4 23 12Q12 28 1 12M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0'
})
let bookOpen=false,owner,ownerProject,sample=null,selected=0,panel=0,expanded=-1,tended=false,search='',contactSearch=''
const cats=[['Messages','mail','blue'],['Comments','chat',''],['Likes','heart','rose'],['Access requests','shield','orange'],['Other interactions','layers','green']]
function freshOwner(){return {contacts:[{label:'SELF',type:'Owner',id:''}],events:[],drafts:[],rules:[],kv:''}}
function resetSelection(){bookOpen=false;selected=0;panel=0;expanded=-1;tended=false;search='';contactSearch=''}
function bindOwner(){
 if(ownerProject!==p){ownerProject=p;sample=null;resetSelection()}
 owner=sample||(p.owner??=freshOwner())
}
function leaveSample(n){if(n!==10&&n!==8&&sample){sample=null;resetSelection()}}
function exitSample(){sample=null;resetSelection();go(canVisit(8)?8:9)}
function example(){
 sample=freshOwner();sample.contacts.push({label:'River',id:'EXAMPLE-A',type:'NodeID'},{label:'Jules',id:'EXAMPLE-B',type:'NodeID'},{label:'Review team',type:'Group',id:'EXAMPLE-G',members:[1,2]})
 sample.rules.push({to:3,title:'Review packet',ref:'sample-01',body:'Example group projection',allow:'View and comment'})
 ;[['Message',1,'Review packet','Which sections still need a second reader?'],['Comment',2,'Review packet','I checked the first three sections. The evidence link in section four still needs a date.'],['Like',1,'Review packet',''],['Like',2,'Review packet',''],['Knock',1,'Draft report','May I review this file?']].forEach(([kind,who,title,note],i)=>sample.events.push({kind,who,title,note,act_id:'sample-'+i,ts:new Date(Date.now()-(i+1)*420000).toISOString(),post_act_id:i===4?'sample-02':'sample-01'}))
 resetSelection();render()
}
const contact=()=>owner.contacts[selected],cardTitle=t=>'<h2>'+E(t)+'</h2>',small=t=>'<small>'+E(t)+'</small>',muted=t=>'<p class="note">'+E(t)+'</p>',stamp=t=>t&&!Number.isNaN(Date.parse(t))?new Date(t).toLocaleString(undefined,{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}):'Date unknown'
function category(e){let k=e.kind.toLowerCase();return /message|^dm$/.test(k)?0:/comment|reply/.test(k)?1:/like|reaction/.test(k)?2:/knock|request/.test(k)?3:4}
function includesMember(contacts,i,j){return i===j||!!contacts[i]?.members?.includes(j)}
function audience(i,j){return includesMember(owner.contacts,i,j)}
function who(e){return e.who>0?e.who:owner.contacts.findIndex((c,i)=>i>0&&c.type==='NodeID'&&(e.node_id?c.id===e.node_id&&(!c.actor||!e.actor_kv||c.actor===e.actor_kv):e.actor_kv&&c.actor===e.actor_kv))}
function actor(e){return owner.contacts[who(e)]?.label||e.node_id||e.actor_kv||'Unknown contact'}
function scoped(e,i=selected){return !i||audience(i,who(e))}
const count=(i=0)=>pending(owner.events).filter(e=>scoped(e,i)).length
function ownerNav(){return B('Messaging'+(count()?'<span class="count">'+count()+'</span>':''),'inbox()',page===8?'on':'','mail')}
function bellButton(){return B(count()?'<b>'+count()+'</b>':'','inbox()','bell','bell','Notifications · '+count()+' untended')}
function inbox(){resetSelection();go(8)}
function focusContact(i){dlg.close();bookOpen=false;selected=i;expanded=-1;tended=false;search='';panel=page===10?2:i?1:0;render();if(innerWidth<790)$('#focus').scrollIntoView({block:'start'})}
function changePanel(i){if(i===2)return go(10);panel=i;expanded=-1;search='';render()}
function contactsList(){return owner.contacts.map((c,i)=>{if(i&&!(c.label+' '+c.id+' '+(c.actor||'')).toLowerCase().includes(contactSearch.toLowerCase()))return ''
return B('<span class="avatar '+['','blue','orange','green'][i%4]+'">'+(i?c.members?I(c.type==='Group'?'group':'org'):E(c.label.slice(0,2).toUpperCase()):I('layers'))+'</span><span class="grow">'+E(c.label)+small(!i?'My projection':c.members?c.type+' · '+c.members.length+' members':c.id.length>16?c.id.slice(0,9)+'…'+c.id.slice(-5):c.id)+'</span>'+(count(i)?pill(count(i)):'') ,'focusContact('+i+')','person '+(i===selected?'chosen':''))}).join('')}
function contactBook(){return '<div class="phonebook">'+B('<span class="grow">Contacts · '+E(contact().label)+'</span>'+I(bookOpen?'down':'next'),'bookOpen=!bookOpen;render()','outline','group')+B('','newContact()','primary','plus','Add contact')+'</div><section class="card book '+(bookOpen?'bookopen':'')+'">'+bar(cardTitle('Contacts'),B('','newContact()','soft compact','plus','Add contact'))+'<div class="searchbox">'+I('search')+'<input aria-label="Search contacts" placeholder="Alias or NodeID" value="'+E(contactSearch)+'" oninput="contactSearch=this.value;document.getElementById(\'people\').innerHTML=contactsList()"></div><div id="people">'+contactsList()+'</div>'+(owner.contacts.length===1?'<div class="emptybook">'+I('group')+'<h3>Add a NodeID</h3>'+small('Keep aliases and projection audiences here.')+actions(B('Add contact','newContact()','outline','plus'))+'</div>':'')+'<div class="line"></div>'+B('Group or OrgKV','groupEdit(-1)','full soft','group')+(page===10?'':B('Import activity','importBox()','full','file'))+'</section>'}
function messaging(){
 let c=contact(),head=selected?c.label:p.title
 return '<div class="bar heading"><div><h1>Messaging</h1>'+small(sample?'Example workspace · Temporary data':'Owner workspace · Local only')+'</div>'+B('Compose','compose()','primary','edit')+'</div>'+
 (sample?'<div class="example">'+bar('<b>Example data only</b>',B('Back to SELF','exitSample()','outline'))+'</div>':'')+
 '<div class="ownergrid"><div class="stack">'+contactBook()+(sample||page===10?'':card('<h3>Activity preview</h3>'+small('Explore a sample inbox without changing your records.')+actions(B('Try example','example()','outline','eye'))))+'</div><div class="stack" id="focus"><section class="card hero identity">'+art()+'<div class="eyebrow">'+I('layers')+E(selected?c.type:'SELF')+' · KV Projection</div><h2>'+E(head)+'</h2><p>'+E(selected?c.id:sample?'Explore a sample projection.':p.body)+'</p>'+actions((selected?B('Preview projection','requestPreview()','outline','eye'):sample?'':B('Open Sandbox','go(0)','outline','box'))+B(selected?'Edit contact':'Owner details','editPerson()','glass','user'))+'</section><section class="card center"><div class="tabs">'+['Notifications','Messages','Projection'].map((s,i)=>B(s+(i===0&&count(selected)?' ('+count(selected)+')':''),'changePanel('+i+')',panel===i?'on':'')).join('')+'</div>' +[notifications,conversations,projection][panel]()+'</section></div></div>'
}
function editPerson(){contact().members?groupEdit(selected):newContact(selected)}
function newContact(i=-1,suggested={}){let c=owner.contacts[i]||suggested
form(i===0?'SELF · Owner':i<0?'Add contact':'Edit contact',[...(i===0?[]:[['label','Alias',c.label]]),['id','StegOS NodeID',c.id,'',i!==0],['actor','KV ID for matching activity (optional)',c.actor,'',false]],d=>{
 if(d.id&&!/^SV-NODE-[a-f0-9]{24}$/.test(d.id)&&!sample)return alert('Expected SV-NODE- followed by 24 lowercase hexadecimal characters.')
 if(i===0&&c.actor&&d.actor!==c.actor&&owner.events.length)return alert('Create a separate project for a different owner KV.');if(owner.contacts.some((x,j)=>i!==j&&((d.id&&d.id===x.id)||(d.actor&&x.actor===d.actor))))return alert('NodeID or KV already in Contacts.')
 if(i>=0&&c.id&&c.id!==d.id)return alert('NodeID is fixed. Add a separate contact for a different node.')
 let j=i<0?owner.contacts.length:i;owner.contacts[j]={...c,...d,type:i===0?'Owner':'NodeID'};if(!i)owner.kv=d.actor;focusContact(j)
},'Save locally',muted('A local label does not establish a healthy node or grant access. Only map a KV ID to a NodeID you have independently verified.'))
}
function members(name,chosen,groups=false){return '<fieldset><legend>'+name+'</legend>'+owner.contacts.map((c,i)=>i&&(groups||!c.members)?'<label class="choice"><input type="checkbox" value="'+i+'" '+(chosen.includes(i)?'checked':'')+'>'+E(c.label)+' '+small(c.id)+'</label>':'').join('')+'</fieldset>'}
function checked(){return [...dlg.querySelectorAll('input[type=checkbox]:checked')].map(el=>+el.value)}
function appendMembers(s){dlg.querySelector('form').insertAdjacentHTML('afterbegin',s)}
function groupEdit(i){let c=owner.contacts[i]||{};if(owner.contacts.length<2)return modal('Create an audience',muted('Add a NodeID before choosing members.')+B('Add contact','newContact()','primary','plus'));form('Projection audience',[['label','Name',c.label],['type','Audience',c.type,['Group','OrgKV']],['id','Group or OrgKV ID',c.id]],d=>{let list=checked();if(!list.length||owner.contacts.some((x,j)=>j!==i&&x.id===d.id))return alert('Choose at least one member and a unique ID.');if(i>=0&&d.id!==c.id)return alert('Add a new audience for a different ID.');let j=i<0?owner.contacts.length:i;owner.contacts[j]={...d,members:list};focusContact(j)},'Save audience',muted('Membership is a local planning list. Changes affect previews only.'));appendMembers(members('Member NodeIDs',c.members||[]))}
function notifications(){
 let list=owner.events.filter(e=>scoped(e)&&!!e.done===tended)
 return '<div class="inhead">'+bar('<div><h2>'+ (tended?'Tended':'Untended')+' '+pill(list.length)+'</h2></div>',B(tended?'Show untended':'View tended','tended=!tended;expanded=-1;render()','soft','clock'))+small('Expand a category to review activity. Only you mark it tended.')+'</div>'+cats.map(([name,icon,color],i)=>{
 let a=list.filter(e=>category(e)===i),v=a[0],open=expanded===i
 return '<div class="category"><button class="row" aria-expanded="'+open+'" onclick="expanded='+(open?-1:i)+';render()"><span class="tile '+color+'">'+I(icon)+'</span><span class="grow">'+name+small(v?actor(v)+' · '+subject(v):['Direct and group conversations','Replies on projected files','Reactions to your projection','Knocks and admission requests','Other recorded acts'][i])+'</span>'+pill(a.length,a.length?'':'gray')+I(open?'down':'next')+'</button>'+(open?'<div class="activity">'+(a.map(eventRow).join('')||empty('No '+(tended?'tended':'untended')+' activity in this category.'))+'</div>':'')+'</div>'}).join('')+'<div class="bar pad">'+B('Record activity','recordAct()','outline','plus')+(sample?'':B('Try example','example()','soft','eye'))+'</div>'
}
const subject=e=>e.title||e.subject||e.summary||e.post_act_id||e.file_act_id||'KV projection'
function eventRow(e){let j=owner.events.indexOf(e);return '<article>'+bar('<strong>'+E(actor(e))+'</strong>',small(stamp(e.ts)))+'<h3>'+E(subject(e))+'</h3><p>'+E((e.note||e.body||e.kind).slice(0,180))+'</p>'+actions(B('Details','eventDetail('+j+')','outline')+B(e.done?'Reopen':'Mark tended','tend('+j+')','soft',e.done?'clock':'check'))+'</article>'}
function tend(j){let e=owner.events[j];e.done=e.done?null:now();dlg.close();save();render()}
function eventDetail(j){let e=owner.events[j],i=who(e),ref=e.file_act_id||e.post_act_id||'',m=p.matters.findIndex(x=>x.id===ref)
modal(e.kind,muted([actor(e),e.node_id||owner.contacts[i]?.id,e.actor_kv,stamp(e.ts),subject(e),e.note||e.body,e.attachment&&'Attachment · '+e.attachment,e.done&&'Tended · '+stamp(e.done)].filter(Boolean).join('\n'))+'<details><summary>Source record</summary><pre>'+E(JSON.stringify(e,null,2))+'</pre></details>'+actions(B('Open subject','openSubject('+j+')','outline','eye')+(i>0?B('Draft reply','compose(-1,'+j+')','primary','mail'):B('Map contact','mapContact('+j+')','soft','user'))+B(e.done?'Reopen':'Mark tended','tend('+j+')','soft','check')))}
function mapContact(j){let e=owner.events[j];newContact(-1,{actor:e.actor_kv,id:e.node_id})}
function openSubject(j){let e=owner.events[j],refs=[e.file_act_id,e.post_act_id].filter(Boolean),i=p.matters.findIndex(x=>refs.includes(x.id)),r=owner.rules.findIndex(x=>refs.includes(x.ref))
if(!sample&&i>=0)return canVisit(0)?matter(i):offerPage(0)
if(r>=0)return canVisit(10)?ruleView(r):offerPage(10)
let siblings=owner.events.filter(x=>x===e||refs.some(k=>[x.post_act_id,x.file_act_id].includes(k)))
modal(subject(e),muted('Local activity on this subject. The original file is not attached to this workspace.')+siblings.map(eventRow).join(''))}
function recordAct(){let names=owner.contacts.map(x=>x.label+' · '+(x.id||'SELF'));if(names.length<2)return newContact()
form('Record observed activity',[['from','Contact',names[selected||1],names.slice(1)],['kind','Kind','Message',['Message','Comment','Like','Knock','Other']],['title','Subject'],['post_act_id','Subject ID (optional)','','',false],['note','Details','','area',false],['act_id','Source act ID']],d=>{if(owner.events.some(e=>e.act_id===d.act_id))return toast('Already recorded');let who=names.indexOf(d.from);owner.events.unshift({...d,who,node_id:owner.contacts[who].id,ts:now(),source:'Owner observation'});selected=0;panel=0;expanded=category(d);tended=false},'Record locally')}
function importBox(){
 form('Import interactions',[['file','StegWS JSON file','','file',false],['raw','Or paste JSON','','area',false]],async d=>{
 let target=owner,project=p
 try{
 let raw=d.file.size?await d.file.text():d.raw,obj=JSON.parse(raw),items=Array.isArray(obj)?obj:[...(obj.notifications||[]),...(obj.messages||[]).map(x=>({...x,kind:'Message'})),...(obj.knocks||[]).map(x=>({...x,kind:'Knock'}))]
 if(!items.length||items.length>1000)throw Error('Use 1–1,000 records per import.')
 if(obj.kv_id&&obj.kv_id!==target.kv)throw Error('Set the matching owner KV ID in Owner details first.')
 let ids=new Set(target.events.map(e=>e.act_id)),added=[]
 for(let item of items){
 let e={};for(let k of ['actor_kv','node_id','act_id','kind','post_act_id','file_act_id','projection_rule_hash','ts','note','summary','subject','title','body','attempted_kind'])if(typeof item[k]==='string')e[k]=item[k].trim()
 if(!e.act_id||!e.kind||!(e.actor_kv||e.node_id))throw Error('Each act needs act_id, kind and actor_kv or node_id.')
 if(e.node_id&&!/^SV-NODE-[a-f0-9]{24}$/.test(e.node_id))throw Error('Invalid node_id.')
 if(ids.has(e.act_id))continue
 ids.add(e.act_id);added.push({...e,source:'Imported observation'})
 }
 if(target!==owner||p!==project)return
 form('Review activity import',[],()=>{owner.events.push(...added);owner.events.sort((a,b)=>(Date.parse(b.ts)||0)-(Date.parse(a.ts)||0));resetSelection();toast('Imported '+added.length)} ,'Import locally',muted(project.name+' · '+(obj.kv_id||'No owner KV specified')+'\n'+added.length+' new · '+(items.length-added.length)+' duplicates\nNo contact or permission is created by imported data.'))
 }catch(e){alert(e instanceof SyntaxError?'Choose a JSON export or paste valid JSON.':e.message)}
 },'Review import',muted('Accepts StegWS notifications, knocks, or message records. Imported activity is unverified. Duplicate act IDs keep their review state.')+'<details><summary>Example format</summary><pre>'+E(JSON.stringify({notifications:[{act_id:'example-act',actor_kv:'example-kv',kind:'comment',note:'Example comment',post_act_id:'example-post'}]},null,2))+'</pre></details>')
}
function conversations(){return '<div class="pad">'+bar(cardTitle('Conversations'),B('Compose','compose()','soft','edit'))+'<div class="searchbox">'+I('search')+'<input type=search aria-label="Search communications" placeholder="Search subject or body" value="'+E(search)+'" oninput="search=this.value;document.getElementById(\'threads\').innerHTML=threads()"></div><div id="threads">'+threads()+'</div></div>'}
function threads(){let items=[...owner.drafts.filter(x=>!selected||x.to.some(j=>audience(j,selected)||audience(selected,j))),...owner.events.filter(x=>category(x)===0&&scoped(x))].filter(x=>JSON.stringify(x).toLowerCase().includes(search.toLowerCase())).sort((a,b)=>Date.parse(b.ts)-Date.parse(a.ts))
return items.map(x=>x.to?row('edit',x.subject,x.to.map(i=>owner.contacts[i].label).join(', ')+' · '+stamp(x.ts),pill('Draft'),'draftView('+owner.drafts.indexOf(x)+')'):eventRow(x)).join('')||empty(search?'No matching communications.':'No conversations here yet. Create a draft or import activity.')}
function compose(i=-1,reply=-1){
 if(owner.contacts.length<2)return modal('Compose message',muted('Add a recipient to Contacts before drafting a message.')+B('Add contact','newContact()','primary','plus'))
 let d=owner.drafts[i]||{},e=owner.events[reply],target=owner
 form(e?'Draft reply':'Compose message',[['subject','Subject',d.subject||(e?'Re: '+subject(e):'')],['body','Body',d.body,'area'],['file','Attachment · digest only','','file',false],['custody','Custody plan',d.custody,['Owner retains original','Recipient copy proposed','Shared reference']],['schedule','Planned time (device local, optional)',d.schedule,'datetime-local',false]],async v=>{
 let to=checked()
 if(!to.length)return alert('Choose at least one recipient.')
 let file=v.file;delete v.file
 try{
 let attachment=file.size?{name:file.name,size:file.size,sha256:await hash(await file.arrayBuffer())}:d.attachment
 if(target!==owner)return
 let r={...v,to,attachment,in_reply_to:e?.act_id||d.in_reply_to,ts:now(),recipients:to.map(j=>recipient(j)),sender:owner.contacts[0].id||'SELF · unbound'}
 let index=i<0?owner.drafts.length:i;owner.drafts[index]=r;panel=1;search='';if(!to.some(j=>audience(j,selected)))selected=0;save();render();draftView(index)
 }catch{alert('File could not be hashed. Try selecting it again.')}
 },'Save draft',small('Nothing will be sent or scheduled. Attachments stay on your device.')+(d.attachment?muted('Keeping attachment reference · '+d.attachment.name):''))
 appendMembers(members('To',d.to||(e?[who(e)]:selected?[selected]:[]),true))
 let check=()=>{dlg.querySelector('button.primary').disabled=!checked().length}
 dlg.querySelectorAll('input[type=checkbox]').forEach(el=>el.onchange=check);check()
}
function recipient(i){let c=owner.contacts[i];return {type:c.type,id:c.id,label:c.label,members:c.members?.map(j=>owner.contacts[j].id)}}
function draftView(i){let d=owner.drafts[i];modal('Message draft',muted('To · '+d.recipients.map(c=>c.label).join(', ')+'\n'+d.subject+'\n\n'+d.body+'\n\n'+d.custody+(d.schedule?' · '+d.schedule:'')+(d.attachment?'\n'+d.attachment.name+' · '+d.attachment.sha256:''))+actions(B('Edit','compose('+i+')','outline','edit')+B('Copy draft','copyDraft('+i+')','primary','copy')+B('Discard','discard('+i+')','outline')))}
function copyDraft(i){let {to,...d}=owner.drafts[i];copyText(JSON.stringify({status:'LOCAL_DRAFT',project:p.name,...d},null,2))}
function discard(i){form('Discard local draft?',[],()=>owner.drafts.splice(i,1),'Discard',muted(owner.drafts[i].subject))}
function rulesFor(o,j){return o.rules.filter(x=>!j||includesMember(o.contacts,x.to,j))}
function visibleRules(j){return rulesFor(owner,j)}
function projection(){return '<div class="pad">'+cardTitle(selected?'Audience preview':'Owner projection')+muted(selected?'Only items assigned to this audience, including group items. Preview only.':'SELF holds the private coordination workspace. Select contacts to plan what each visitor can see.')+(!selected&&!sample?actions(B('Edit projection','editProjection()','outline','edit')+B('Open Sandbox','go(0)','soft','box')):'')+(visibleRules(selected).map(r=>row('file',r.title,owner.contacts[r.to].label+' · '+r.allow,pill('Draft'),'ruleView('+owner.rules.indexOf(r)+')')).join('')||empty('No files assigned yet.'))+'</div>'}
function requestPreview(){if(canVisit(10))preview();else offerPage(10)}
function preview(){modal('Preview · '+contact().label,small('Owner simulation · No access granted')+(visibleRules(selected).map(r=>'<article><h3>'+E(r.title)+'</h3><p>'+E(r.body)+'</p>'+small(r.allow+' · '+r.ref)+'</article>').join('')||empty('No files assigned to this contact.')))}
function ruleEdit(i){let x=owner.rules[i]||{},labels=owner.contacts.map(c=>c.label+' · '+(c.id||'Private'))
 form('Plan projection',[['target','Visible to',labels[x.to??selected],labels],['title','File title',x.title],['ref','File or act ID',x.ref],['file','Optional file for SHA-256 reference','','file',false],['body','Projected content or description',x.body,'area'],['allow','Proposed interaction',x.allow,['View only','View and like','View and comment','Like and comment','Interactive form','Respond privately']]],async d=>{let target=owner,j=labels.indexOf(d.target),f=d.file;delete d.file;try{let attachment=f.size?{name:f.name,size:f.size,sha256:await hash(await f.arrayBuffer())}:x.attachment;if(target!==owner)return;owner.rules[i<0?owner.rules.length:i]={...d,to:j,attachment};selected=j;panel=2;save();render()}catch{alert('Could not hash the selected file.')}},'Save projection draft',muted('This plans an audience. It does not publish files, install a KV or change standing.'))}
function ruleView(i){let r=owner.rules[i];modal(r.title,muted(r.body+'\n\n'+r.ref+(r.attachment?'\n'+r.attachment.name+' · '+r.attachment.sha256:'')+'\n'+owner.contacts[r.to].label+' · '+r.allow)+actions(B('Edit','ruleEdit('+i+')','outline','edit')+B('Copy plan','copyRule('+i+')','soft','copy')+B('Remove','removeRule('+i+')','outline')))}
function copyRule(i){let {to,target,...r}=owner.rules[i];copyText(JSON.stringify({status:'LOCAL_DRAFT',project:p.name,audience:recipient(to),...r},null,2))}
function removeRule(i){form('Remove projection draft?',[],()=>owner.rules.splice(i,1),'Remove',muted(owner.rules[i].title))}
