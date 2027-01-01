const storeKey='agebloom.people.v1';
const uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('');
let snapshot=null,editing=null,editingRevision=null,removing=null;
const androidBook=location.origin==='https://appassets.androidplatform.net';
let bookReady=!androidBook;
const durableSettings=new Map();
let compatibilityWarning=false,backgroundWarning=false;
// A read in the writing WebView is not a persistence acknowledgement.
// Keep the provisional message on a native rebind in this document.
let legacyNeedsConfirmation=false;
// Retain the reason so a restored language can supply the visible text.
let noticeKey='';
function renderNotice(){
 set('notice',[noticeKey?copy[noticeKey]:'',compatibilityWarning?copy.legacyIssue:'',backgroundWarning?copy.syncIssue:''].filter(Boolean).join(' · '));
 set('legacyStatus',legacyNeedsConfirmation&&bookReady&&!compatibilityWarning&&legacyCache?copy.legacyPending:'')
}
function message(key=''){
 noticeKey=key;renderNotice()
}
document.addEventListener('translated',renderNotice);
function prefs(name,def){if(durableSettings.has(name))return durableSettings.get(name);try{return localStorage.getItem('agebloom.'+name)||def}catch{return def}}
function remember(name,v){
 if(androidBook&&bookReady&&['language','theme','tone'].includes(name)){
  durableSettings.set(name,v);postNative('preference',{key:name,value:v})
 }
 try{localStorage.setItem('agebloom.'+name,v)}catch{message('failed')}
}
const unitFormats=new Map();
function quantity(n,unit){
 if(lang==='ckb')return n+' '+({year:copy.year,month:copy.month,day:copy.day,week:'هەفتە'})[unit];
 const key=locale+'|'+unit;
 try{
  if(!unitFormats.has(key))unitFormats.set(key,new Intl.NumberFormat(locale,{style:'unit',unit,unitDisplay:'long',numberingSystem:'latn'}));
  return unitFormats.get(key).format(n)}
 catch{return n+' '+(copy[unit]||copy.weeks)}
}
const retainLayout='inert' in HTMLElement.prototype&&CSS.supports('content-visibility','hidden')&&CSS.supports('overflow','clip');
function panel(id){
 if(id==='people'&&androidBook&&!bookReady)return;
 for(const p of ['duration','people','calculator']){
  const section=$(p),inactive=p!==id;
  if(section.hidden===inactive)continue;
  // Only retain a previously opened panel. Older engines keep display:none.
  if(retainLayout&&p!=='duration')section.inert=inactive;
  section.hidden=inactive
 }
 for(const b of document.querySelectorAll('nav button')){
  const selected=String(id==='calculator'?b.id===(comparing?'pair':'single'):b.id===id+'Tab');
  if(b.getAttribute('aria-pressed')!==selected)b.setAttribute('aria-pressed',selected)
 }
 if(id==='people'){if(!editing)loadPeople();renderPeople()}
 if(id==='duration')durationResult();
 document.dispatchEvent(new Event('panelchange'));
}
function durationResult(){
 const a=$('fromDay'),b=$('toDay'),inc=$('inclusive').checked;
 set('endRule',inc?'✓ '+copy.inclusive:copy.inclusive+' · '+copy.exclusive);
 $('period').hidden=true;
 if(!a.value||!b.value||!a.validity.valid||!b.validity.valid){
  for(const id of ['spanAge','spanDays','spanWeeks'])set(id,'');
  return
 }
 const [start,end]=[a.value,b.value].sort().map(v=>new Date(v+'T00:00Z'));
 const total=(end-start)/day+Number(inc);
 if(inc)end.setUTCDate(end.getUTCDate()+1);
 set('spanAge',total?phrase(civilPeriod(start,end)):quantity(0,'day'));
 set('spanDays',copy.elapsed+' · '+num(total));
 set('spanWeeks',quantity(Math.floor(total/7),'week')+' + '+quantity(total%7,'day'));
 $('period').hidden=false;
}
$('durationTab').onclick=()=>panel('duration');
$('peopleTab').onclick=()=>panel('people');
$('duration').oninput=durationResult;
$('swap').onclick=()=>{const a=$('fromDay'),b=$('toDay');[a.value,b.value]=[b.value,a.value];durationResult()};
$('clearRange').onclick=()=>{$('fromDay').value=$('toDay').value='';$('inclusive').checked=false;durationResult()};
function storedDate(value,existing=false){
 // A real Gregorian day may be absent in the device's current time zone.
 if(!/^\d{4}-\d{2}-\d{2}$/.test(value)||value<'1800-01-01'||!existing&&value>new Date(Date.now()+14*3600000).toISOString().slice(0,10))return false;
 const utc=new Date(value+'T00:00Z');
 return Number.isFinite(+utc)&&utc.toISOString().slice(0,10)===value;
}
function validateBook(book,existing=false){
 if(book?.version!==1||typeof book.rev!=='string'||!Array.isArray(book.people)||book.people.length>1000)throw Error('schema');
 const ids=new Set();
 for(const p of book.people){
  if(!p||typeof p.id!=='string'||!/^[a-f0-9]{32}$/.test(p.id)||ids.has(p.id)||typeof p.name!=='string'||!p.name.trim()||p.name.length>48||/[\x00-\x1f\u202a-\u202e]/.test(p.name)||typeof p.date!=='string'||!storedDate(p.date,existing))throw Error('entry');
  if(p.alert!==undefined&&(![0,1,7].includes(p.alert?.ahead)||typeof p.alert.time!=='string'||!/^([01]\d|2[0-3]):[0-5]\d$/.test(p.alert.time)))throw Error('alert');
  ids.add(p.id);
 }
 return book;
}
let webBook,webBytes;
let linkedBirth=null;
function retireBookViews(replace=false,externalPrior=null){
 function retired(id){
  if(replace)return true;
  const current=snapshot?.people.find(p=>p.id===id);
  if(!current)return true;
  if(!externalPrior)return false;
  const old=externalPrior.people.find(p=>p.id===id);
  return !old||current.name!==old.name||current.date!==old.date
 }
 if(replace){
  $('searchPeople').value='';pageIndex=0;
  if($('widgetBox').open)$('widgetBox').close();
  $('personChoice').replaceChildren()
 }
 if(editing&&retired(editing))resetEditor();
 if(removing&&(replace||removing.rev!==snapshot?.rev)){
  removing=null;set('deleting','');
  if($('confirmDelete').open)$('confirmDelete').close()
 }
 if(linkedBirth&&(retired(linkedBirth.id)||!snapshot.people.some(p=>p.id===linkedBirth.id&&p.date===linkedBirth.date))){
  const old=linkedBirth;linkedBirth=null;
  if($('entry').open&&$('who').value==='birth'){
   $('digits').reset();set('entryError','');$('entry').close()
  }
  if($('birth').value===old.date){
   if($('cardBox').open)$('cardBox').close();
   $('birth').value='';startDateEntry($('birth'));clearResult()
  }
 }
}
function loadPeople(){
 // A compatibility record is only input to the first SQLite migration.
 if(androidBook)return;
 const prior=snapshot;
 try{
  const data=localStorage.getItem(storeKey);
  if(!androidBook&&snapshot&&webBook===snapshot&&webBytes===data)return;
  sortedBook=null;
  snapshot=data===null?{version:1,rev:'',people:[]}:validateBook(JSON.parse(data),true);
  if(!androidBook){webBook=snapshot;webBytes=data}
 }catch{webBook=sortedBook=snapshot=null;webBytes=undefined;message('failed')}
 if(prior&&prior!==snapshot){
  const interrupted=editing||removing||$('vault').open;
  retireBookViews(false,prior);
  if($('vault').open){
   clearReview();$('pass').value='';set('vaultStatus',copy.failed);
   if(!snapshot)$('vault').close()
  }
  if(interrupted)message('failed')
 }
}
async function writeBook(records,expected,replace=false){
 // Only replace the exact generation the user reviewed.
 const run=async()=>{
  if(!bookReady||!snapshot||snapshot.rev!==expected)throw Error('conflict');
  const before=snapshot;
  const known=new Map(snapshot.people.map(p=>[p.id,p.date]));
  for(const p of records)if(!storedDate(p.date)&&(replace||known.get(p.id)!==p.date))throw Error('future');
  const next=validateBook({version:1,rev:uid(),people:records},true);
  const bytes=androidBook?null:JSON.stringify(next);
  let accepted;
  if(androidBook){
   const plan=planLegacy(before,next,replace),basis=plan?.basis||'';
   accepted=await confirmBook(expected,next,replace,basis,plan?.previous,plan?.unresolved);
   if(!bookReady||snapshot!==before)throw Error('changed');
   updateLegacy(next,before,replace,basis,accepted.anchor,plan);
  }else{
   const prior=localStorage.getItem(storeKey);
   if((prior===null?'':validateBook(JSON.parse(prior),true).rev)!==expected)throw Error('conflict');
   localStorage.setItem(storeKey,bytes);
   if(localStorage.getItem(storeKey)!==bytes)throw Error('changed');
  }
  if(editing&&editingRevision===before.rev&&!replace){
   const original=before.people.find(p=>p.id===editing);
   // Advance a different editor only when this exact record survived our
   // own local commit untouched. Never rebase across an external revision.
   if(original&&next.people.includes(original))editingRevision=next.rev;
  }
  snapshot=next;sortedBook=null;
  if(accepted&&!replace&&compatibilityWarning)offerRepair(accepted.primary,accepted.fallback);
  if(!androidBook){webBook=next;webBytes=bytes}
  // Retire an outgoing editor before the new revision can be retained.
  // A different backup dialog may now be active and must not be closed.
  retireBookViews(replace);
  if(replace){
   remember('widget','');remember('publicName','0');
   if(widgetSlots)for(const id of Object.keys(widgetSlots))widgetSlots[id]={};
  }
 };
 try{
  if(androidBook)await run();
  else{
   if(!navigator.locks)throw Error('storage locking unavailable');
   await navigator.locks.request(storeKey,run);
  }
  message();renderPeople();document.dispatchEvent(new Event('bookchange'));return true;
 }catch{message('failed');return false}
}
function upcoming(p,now=new Date()){
 const d=civil(p.date);
 if(!d)return null;
 let n=now.getFullYear()-d.getFullYear(),date=shift(d,n*12);
 if(serial(date)<serial(now))date=shift(d,++n*12);
 return date;
}
function node(type,value,css){
 const el=document.createElement(type);if(value!=null)el.textContent=value;if(css)el.className=css;return el;
}
function button(text,action){const el=node('button',text);el.type='button';el.onclick=action;return el}
let editorChange=0,editorSession=0;
$('personForm').addEventListener('input',()=>editorChange++,true);
$('personForm').addEventListener('change',()=>editorChange++,true);
document.addEventListener('editorchange',()=>{editorChange++;editorSession++});
function resetEditor(){
 editing=editingRevision=null;$('personForm').reset();set('savePerson',copy.save);document.dispatchEvent(new Event('editorchange'));
}
$('jumpAdd').onclick=()=>{$('alias').focus();$('bookSide').scrollIntoView({block:'start'})};
$('jumpBackup').onclick=()=>$('backupOpen').click();
function editorTitle(){
 const current=snapshot?.people.find(p=>p.id===editing);
 set('editorTitle',current?copy.edit+' · '+current.name:copy.addPerson);
 set('jumpAdd',current?copy.edit:copy.addPerson);
 for(const row of document.querySelectorAll('.person'))row.classList.toggle('current',row.dataset.key===editing);
}
document.addEventListener('editorchange',editorTitle);
document.addEventListener('translated',editorTitle);
let pageIndex=0;
const pageSize=25;
function pageStep(delta){
 pageIndex+=delta;renderPeople();
 const first=$('list').querySelector('button');
 first?.focus({preventScroll:true});
 $('peopleList').scrollIntoView({block:'start'});
}
$('pagePrev').onclick=()=>pageStep(-1);
$('pageNext').onclick=()=>pageStep(1);
let sortedBook=null;
function sortedPeople(now){
 const key=locale+'|'+iso(now)+'|'+activeZone+'|'+now.getTimezoneOffset();
 if(sortedBook?.book===snapshot&&sortedBook.key===key)return sortedBook.rows;
 const names=new Intl.Collator(locale);
 const rows=snapshot.people.map(p=>[p,upcoming(p,now),p.name.toLocaleLowerCase(locale)])
  .sort((a,b)=>(a[1]??Infinity)-(b[1]??Infinity)||names.compare(a[0].name,b[0].name));
 sortedBook={book:snapshot,key,rows};
 return rows;
}
let lastList=null;
function renderPeople(){
 const list=$('list'),now=new Date();
 const signature=JSON.stringify([lang,activeZone,iso(now),now.getTimezoneOffset(),$('searchPeople').value,pageIndex,editing]);
 if(snapshot&&lastList?.book===snapshot&&lastList.key===signature&&list.firstChild)return;
 lastList=null;list.replaceChildren();
 $('people').classList.toggle('populated',!!snapshot?.people.length);
 $('pager').hidden=true;set('range','');
 $('personDate').max=iso(new Date());$('savePerson').disabled=!snapshot||!bookReady;
 if(!snapshot)return;
 const query=$('searchPeople').value.trim().toLocaleLowerCase(locale);
 const rows=sortedPeople(now);
 const sorted=query?rows.filter(row=>row[2].includes(query)):rows;
 pageIndex=Math.max(0,Math.min(pageIndex,Math.ceil(sorted.length/pageSize)-1));
 const start=pageIndex*pageSize,end=Math.min(start+pageSize,sorted.length);
 const visible=sorted.slice(start,end);
 const labelKey=p=>p.date+'|'+p.name.trim().normalize();
 const buckets=new Map(visible.map(([p])=>[labelKey(p),[]]));
 for(const [p] of sorted)buckets.get(labelKey(p))?.push(p.id);
 $('pager').hidden=sorted.length<=pageSize;
 $('pagePrev').disabled=start===0;$('pageNext').disabled=end>=sorted.length;
 set('range',sorted.length?num(start+1)+'–'+num(end)+' / '+num(sorted.length):'0');
 if(!sorted.length)list.append(node('p',copy.empty));
 for(const [p,date] of visible){
  const row=node('div',null,'person'),actions=node('div',null,'actions'),name=node('b',p.name);
  row.dataset.key=p.id;row.classList.toggle('current',editing===p.id);
  const group=buckets.get(labelKey(p));
  const suffix=group.length>1?' · #'+(group.indexOf(p.id)+1)+' · '+p.id.slice(-6):'';
  name.dir='auto';
  const view=button(copy.mine,()=>{
   linkedBirth={id:p.id,date:p.date};
   $('birth').value=p.date;$('time').value='';mode(false);calculate(true)
  });
  const edit=button(copy.edit,()=>{
   editingRevision=snapshot.rev;editing=p.id;$('alias').value=p.name;$('personDate').value=p.date;
   document.dispatchEvent(new CustomEvent('editorchange',{detail:p}));$('alias').focus()
  });
  const del=button(copy.remove,()=>{
   removing={id:p.id,rev:snapshot.rev};set('deleting',p.name+' · '+p.date+suffix);$('confirmDelete').showModal()
  });
  actions.append(view,edit,del);
  const title=node('div',null,'personHead'),identity=node('div');
  const badge=node('span',String.fromCodePoint(p.name.trim().codePointAt(0)),'avatar');
  view.disabled=!date;
  badge.setAttribute('aria-hidden','true');identity.append(name,node('small',(date?fmt(civil(p.date)):p.date)+suffix));
  title.append(badge,identity);
  const remaining=date?serial(date)-serial(now):null;
  const countdown=node('div',null,'countdown');
  countdown.append(node('small',copy.next),node('span',!date?copy.unavailable:remaining?quantity(remaining,'day'):copy.today));
  row.append(title,countdown,node('p',date?fmt(date):''));
  for(const b of [view,edit,del])b.setAttribute('aria-label',b.textContent+' · '+p.name+suffix);
  if(p.alert)row.append(node('small',copy.reminder+' · '+(p.alert.ahead===0?copy.birthdayEvent:copy.ahead+' '+quantity(p.alert.ahead,'day'))+' · '+p.alert.time));
  row.append(actions);
  list.append(row);
 }
 lastList={book:snapshot,key:signature};
}
$('keep').onclick=()=>$('confirmDelete').close();
afterClose('confirmDelete',()=>{removing=null;set('deleting','')});
$('erase').onclick=async()=>{
 const request=removing;$('confirmDelete').close();
 if(request&&snapshot&&await writeBook(snapshot.people.filter(p=>p.id!==request.id),request.rev)){
  if(editing===request.id)resetEditor()
 }
};
$('cancelEdit').onclick=()=>{resetEditor();loadPeople();renderPeople()};
$('searchPeople').oninput=()=>{pageIndex=0;renderPeople()};
$('personForm').onsubmit=async e=>{
 e.preventDefault();
 const name=$('alias').value.trim(),date=$('personDate').value;
 if(!snapshot||!name||!civil(date)){message('invalid');return}
 if(editing&&editingRevision!==snapshot.rev){message('failed');return}
 const p={name,date,id:editing||uid()};
 document.dispatchEvent(new CustomEvent('editorread',{detail:p}));
 const next=editing?snapshot.people.map(old=>old.id===editing?p:old):[...snapshot.people,p];
 const draft=editorChange,session=editorSession,query=$('searchPeople').value;
 if(await writeBook(next,snapshot.rev)){
  if(draft===editorChange){resetEditor();if(query===$('searchPeople').value)$('searchPeople').value=''}
  else if(session===editorSession){
   // Corrections during the first write belong to the newly created ID.
   // An explicitly re-opened editor is a separate session, even on this ID.
   editing=p.id;editingRevision=snapshot.rev;editorTitle();
   // Permission may have changed before we received the first saved ID.
   // Refresh the choices without resetting this user's later corrections.
   updateClock();retainPosition()
  }
  renderPeople()
 }
};
window.addEventListener('storage',e=>{
 if(androidBook)return;
 if(e.key!==storeKey&&e.key!==null)return;
 loadPeople();renderPeople()
});
window.addEventListener('pageshow',e=>{
 if(!androidBook&&e.persisted){loadPeople();renderPeople()}
});
