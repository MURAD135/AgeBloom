let nativePort=null;
// Scroll and show the result immediately. Let the WebView confirm its own
// drawing state before the document hands off focus. Only an opaque sequence
// number crosses the existing private port. At most one request can win.
let frameSequence=0,answerFrame=null;
function whenAnswerDrawable(signal,action){
 if(!nativePort||!bookReady){action();return}
 const id=++frameSequence;
 function clear(){
  clearTimeout(watchdog);
  if(answerFrame?.id===id)answerFrame=null
 }
 function advance(){
  if(signal.aborted||answerFrame?.id!==id)return;
  clear();action()
 }
 // A lost response must never leave keyboard navigation waiting indefinitely.
 const watchdog=setTimeout(advance,800);
 answerFrame={id,advance};
 signal.addEventListener('abort',clear,{once:true});
 try{postNative('answerFrame',id)}catch{advance()}
}
let widgetSlots=null,choiceVersion='',editorVersion='';
let pendingCommit=null;
let legacyCache=false;
let legacyAnchor='';
let lastPosition='',lastPresentation='';
let currentDocument=null;
function invalidateDocument(dialog){
 const request=currentDocument;
 if(!request||request.dialog!==dialog)return;
 currentDocument=null;
 nativePort?.postMessage(JSON.stringify({type:'cancelDocument',request:request.id}))
}
function requestDocument(kind,payload,rev,unlock){
 const dialog=kind==='image'?'cardBox':'vault';
 const status=dialog==='cardBox'?'cardStatus':'vaultStatus';
 if(!nativePort||!bookReady||!$(dialog).open){set(status,copy.failed);return}
 invalidateDocument(dialog);
 const request={id:uid(),kind,dialog,status,rev,unlock};
 currentDocument=request;
 set(status,'');
 try{nativePort.postMessage(JSON.stringify({type:kind,request:request.id,payload,rev}))}
 catch{documentResult({type:'error',kind,request:request.id})}
}
function documentResult(msg){
 const current=currentDocument;
 if(!current||msg.request!==current.id||msg.kind!==current.kind)return;
 const {kind,dialog,status,rev}=current;
 if(msg.type==='data'&&kind!=='open'||msg.type==='saved'&&kind==='open')return;
 if(msg.type==='data'&&document.hidden&&$(dialog).open&&bookReady&&snapshot?.rev===rev&&
   current.unlock&&typeof msg.payload==='string'&&msg.payload.length<=4*Math.ceil(maxFile/3)){
  current.deferred??=msg;return
 }
 currentDocument=null;
 if(!$(dialog).open)return;
 if(msg.type==='error'||rev!==undefined&&(!bookReady||snapshot?.rev!==rev)){
  if(dialog==='vault')$('pass').value='';
  set(status,copy.failed)
 }else if(msg.type==='cancelled'){
  if(dialog==='vault')$('pass').value='';
  set(status,'')
 }else if(msg.type==='saved'&&msg.payload===true)set(status,'✓ '+copy.export);
 else if(msg.type==='data'){
  try{
   if(!current.unlock||typeof msg.payload!=='string'||msg.payload.length>4*Math.ceil(maxFile/3))throw Error('invalid document');
   const raw=atob(msg.payload);
   if(raw.length>maxFile)throw Error('size');
   const bytes=new Uint8Array(raw.length);
   for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
   previewBook(bytes,current.unlock)
  }
  catch{$('pass').value='';set(status,copy.failed)}
 }
}
// SQLite commits first. An interruption can leave the older revision in
// WebView storage. Prove row identity including optional reminders before
// treating the discrepancy as metadata only. Never write during startup.
function legacyShape(book){
 return Object.keys(book).length===3&&/^([a-f0-9]{32})?$/.test(book.rev)&&
  book.people.every(p=>Object.keys(p).length===(p.alert?4:3)&&
   (!p.alert||Object.keys(p.alert).length===2))
}
function verifyLegacy(raw,legacy,reference){
 const sameRev=legacy.rev===reference.rev;
 if(!legacyShape(legacy)||!legacyShape(reference)||JSON.stringify(legacy)!==raw)return false;
 if(!sameRev&&(legacy.people.length!==reference.people.length||reference.rev.length!==32))return false;
 // Match SQLite's ordered subsequence check. A shared revision permits
 // omitted rows, never a change to the order of the remaining rows.
 let pos=0;
 return legacy.people.every(old=>{
  if(sameRev)while(pos<reference.people.length&&reference.people[pos].id!==old.id)pos++;
  const p=reference.people[pos++];
  return p?.id===old.id&&p.name===old.name&&p.date===old.date&&
   p.alert?.time===old.alert?.time&&p.alert?.ahead===old.alert?.ahead
 })
}
// A migrated WebView cache is not a second address book. If an append
// preserves its exact ordered rows, SQLite can certify that boundary
// without an asynchronous localStorage rewrite. The anchor carries only
// two generations and a count. It never replaces the per-field checks.
function legacyBoundary(book,legacy){
 return book.rev+'/'+legacy.rev+'/'+legacy.people.length
}
function samePrefix(legacy,book){
 return legacy.people.length<=book.people.length&&legacy.people.every((p,i)=>{
  const current=book.people[i];
  return p.id===current.id&&p.date===current.date&&p.name===current.name&&
   p.alert?.time===current.alert?.time&&p.alert?.ahead===current.alert?.ahead
 })
}
function anchored(raw,legacy,book,anchor){
 return typeof anchor==='string'&&book.rev.length===32&&anchor===legacyBoundary(book,legacy)&&
  legacyShape(legacy)&&legacyShape(book)&&JSON.stringify(legacy)===raw&&samePrefix(legacy,book)
}
// Snapshot the bytes the user actually reviewed. A same-revision subset
// arriving while SQLite commits is still a different compatibility copy.
function planLegacy(before,next,replace){
 if(!legacyCache)return null;
 try{
  const raw=localStorage.getItem(storeKey);
  if(raw===null||!legacyShape(before)||!legacyShape(next))return null;
  const old=validateBook(JSON.parse(raw),true);
  const certified=anchored(raw,old,before,legacyAnchor);
  if(!certified&&!verifyLegacy(raw,old,before)){
   // Keep this input separate from a normal update. Only SQLite may
   // recognise it as the exact source of a previously interrupted edit.
   // Never allow this path to write to the cache after the commit.
   if(!replace&&compatibilityWarning&&raw.length<=500000&&legacyShape(old)&&
      old.people.length&&JSON.stringify(old)===raw)return {unresolved:raw};
   return null
  }
  const exact=certified||old.people.length===before.people.length&&samePrefix(old,before);
  const basis=!replace&&exact&&samePrefix(old,next)?legacyBoundary(before,old):'';
  // A verified empty subset after a deletion still proves which
  // revision the renderer saw. Missing or unreadable storage never does.
  return {raw,basis,previous:!replace&&!basis?raw:undefined}
 }catch{return null}
}
function writeLegacySubset(raw,legacy,book,replace){
 // Only revise entries that were already here. Newly imported people
 // never become part of the WebView compatibility copy.
 const oldIds=new Set(legacy.people.map(p=>p.id));
 const people=replace?[]:book.people.filter(p=>oldIds.has(p.id));
 const encoded=JSON.stringify({version:1,rev:book.rev,people});
 if(localStorage.getItem(storeKey)!==raw)throw Error('changed');
 localStorage.setItem(storeKey,encoded);
 if(localStorage.getItem(storeKey)!==encoded)throw Error('legacy verification');
 // SQLite is already committed. WebView may return an older generation
 // after restart even when an immediate read and a later read both match.
 // No storage writes on open and no timer that assumes a durable write.
 legacyNeedsConfirmation=true
}
// Recovery is offered only for an observed interruption of a verified
// edit or removal. Never write on startup or on a timeout.
let repairState=null;
function retireRepair(){
 if(repairState)clearTimeout(repairState.timer);
 repairState=null;
 $('applyLegacy').hidden=true;
 $('applyLegacy').disabled=false
}
async function provenCopy(state){
 if(state!==repairState||!bookReady||pendingCommit||!compatibilityWarning||state.book!==snapshot)return;
 const raw=localStorage.getItem(storeKey);
 if(!raw||raw.length>500000)return;
 const legacy=validateBook(JSON.parse(raw),true);
 if(!legacyShape(legacy)||!legacyShape(snapshot)||JSON.stringify(legacy)!==raw)return;
 const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw));
 const hash=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
 if(state!==repairState||state.book!==snapshot||!bookReady||!compatibilityWarning||
    pendingCommit||localStorage.getItem(storeKey)!==raw)return;
 const candidate=snapshot.rev+'/'+hash;
 if(candidate!==state.proof){
  if(state.ticket||candidate!==state.fallback)return;
  state.proof=candidate
 }
 // Once offered, confirmation binds this one copy. Even another known
 // generation arriving while the button is visible must be refused.
 state.fallback=null;
 return {raw,legacy}
}
async function offerRepair(proof,fallback){
 const valid=t=>typeof t==='string'&&/^[a-f0-9]{32}\/[a-f0-9]{64}$/.test(t)&&t.slice(0,32)===snapshot.rev;
 if(!androidBook||!nativePort||!bookReady||!compatibilityWarning||!valid(proof))return;
 const state=repairState={book:snapshot,proof,fallback:valid(fallback)?fallback:null};
 try{if(await provenCopy(state)&&repairState===state){$('applyLegacy').hidden=false;return}}catch{}
 if(repairState===state)retireRepair()
}
$('applyLegacy').onclick=()=>{
 const state=repairState;
 if(!state||state.ticket||$('applyLegacy').hidden||document.hidden||!bookReady||pendingCommit)return;
 try{
  state.ticket=uid();
  $('applyLegacy').disabled=true;
  state.timer=setTimeout(()=>{if(repairState===state)retireRepair()},6000);
  postNative('verifyLegacy',state.proof+'/'+state.ticket,state.book.rev)
 }catch{retireRepair()}
};
async function finishRepair(ticket){
 const state=repairState;
 if(!state?.ticket)return;
 try{
  if(ticket!==state.proof+'/'+state.ticket||document.hidden)return;
  const previous=await provenCopy(state);
  if(!previous||state!==repairState||document.hidden)return;
  writeLegacySubset(previous.raw,previous.legacy,state.book,false);
  compatibilityWarning=false;
  renderNotice()
 }catch{compatibilityWarning=true;renderNotice()}
 finally{if(state===repairState)retireRepair()}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&repairState?.ticket)retireRepair()});
function updateLegacy(book,prior=null,replace=false,basis='',accepted='',plan=undefined,initial=undefined){
 const previous=legacyAnchor;
 if(prior)legacyAnchor='';
 if(!legacyCache)return;
 try{
  // Reuse only the synchronous, read-only startup observation. Always
  // read again after a commit and immediately before changing anything.
  const raw=!prior&&initial!==undefined?initial:localStorage.getItem(storeKey);
  if(raw===null){legacyCache=compatibilityWarning=false;return}
  const legacy=validateBook(JSON.parse(raw),true);
  const reference=prior||book;
  if(!(verifyLegacy(raw,legacy,reference)||anchored(raw,legacy,reference,previous))||
     prior&&!legacyShape(book))throw Error('unverified legacy records');
  if(prior){
   if(plan!==undefined&&plan?.raw!==raw)throw Error('unreviewed copy');
   if(basis&&basis!==legacyBoundary(prior,legacy))throw Error('changed');
   if(!replace&&basis&&anchored(raw,legacy,book,accepted)){
    legacyAnchor=accepted;
    compatibilityWarning=false;
    return
   }
   writeLegacySubset(raw,legacy,book,replace);
  }
  compatibilityWarning=false
 }catch{compatibilityWarning=true}
}
function confirmBook(expected,next,replace=false,basis='',legacyPrevious=undefined,legacyUnresolved=undefined){
 if(!nativePort||pendingCommit)return Promise.reject(Error('not ready'));
 retireRepair();
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{pendingCommit=null;failedRead();reject(Error('no confirmation'))},15000);
  pendingCommit=(rev,anchor,primary,fallback)=>{
   clearTimeout(timer);pendingCommit=null;
   if(rev===next.rev)resolve({anchor,primary,fallback});else reject(Error('commit failed'));
  };
  pendingCommit.request=next.rev;
  try{postNative('writeBook',{expected,next,replace,legacyBasis:basis||undefined,legacyPrevious,legacyUnresolved})}catch{pendingCommit(null)}
 })
}
function failedRead(){
 retireRepair();
 bookReady=false;
 legacyAnchor='';
 lastPosition=lastPresentation='';
 snapshot=sortedBook=lastList=removing=widgetSlots=null;
 retireBookViews(true);
 cancelPosition();
 nativePort?.postMessage(JSON.stringify({type:'forgetPosition'}));
 for(const dialog of ['vault','widgetBox','confirmDelete'])if($(dialog).open)$(dialog).close();
 clearReview();$('pass').value='';set('deleting','');
 $('personChoice').replaceChildren();$('searchPeople').value='';pageIndex=0;
 resetEditor();renderPeople();
 if(!$('people').hidden)mode(false);
 message('failed');$('readAgain').hidden=false;
 $('peopleTab').disabled=$('backupOpen').disabled=$('savePerson').disabled=true;
 $('readAgain').scrollIntoView({block:'nearest'})
}
$('readAgain').onclick=()=>{
 if(!androidBook||bookReady||!nativePort)return;
 $('readAgain').hidden=true;message();postNative('readBook',{})
};
function readyBook(payload){
 retireRepair();
 try{
  const restored=validateBook(payload.book,true);
  legacyAnchor=typeof payload.legacyAnchor==='string'?payload.legacyAnchor:'';
  let initial;
  try{initial=localStorage.getItem(storeKey);legacyCache=initial!==null;compatibilityWarning=false}
  catch{legacyCache=false;compatibilityWarning=true}
  const changed=snapshot?.rev!==restored.rev;
  snapshot=restored;
  // A reload can bring a new object even when the People panel is hidden.
  // Its old row callbacks and sort index must not retain a superseded book.
  if($('people').hidden&&lastList&&lastList.book!==snapshot){
   lastList=sortedBook=null;$('list').replaceChildren();set('range','')
  }
  if(changed)retireBookViews();
  if(editing&&(changed||editingRevision!==restored.rev))resetEditor();
  if(!$('people').hidden)renderPeople();
  for(const [k,v] of Object.entries(payload.options))durableSettings.set(k,v);
  // Only existing installations have a legacy cache. It is never authoritative after migration.
  updateLegacy(snapshot,null,false,'','',undefined,initial);noticeKey='';
  bookReady=true;$('readAgain').hidden=true;$('backupOpen').disabled=false;
  if(compatibilityWarning)offerRepair(payload.legacyRepair,payload.legacyFallback);
  for(const id of ['peopleTab','theme','language','paletteOpen'])$(id).disabled=false;
  $('language').value=prefs('language','ar');if(!$('language').value)$('language').value='ar';
  if(chooseLanguage($('language').value)!==lang)refreshLanguage();else renderNotice();
  const theme=applyTheme();
  postNative('status',{language:$('language').value,theme},restored.rev);
 }catch{failedRead()}
}
function visibleData(person,age,showName){
 return person?{id:person.id,date:person.date,name:showName?person.name:'',age:!!age,showName:!!showName}:null
}
function postNative(type,payload=null,rev){
 if(!bookReady&&type!=='readBook')return;
 nativePort?.postMessage(JSON.stringify({type,payload,rev}))
}
function retainPosition(){
 if(!nativePort||!bookReady)return;
 const section=!$('people').hidden?'people':!$('duration').hidden?'duration':comparing?'pair':'single';
 const stale=editing&&editingRevision!==snapshot?.rev;
 const payload={section,page:pageIndex,editing:stale?null:editing,query:$('searchPeople').value,alias:stale?'':$('alias').value,rev:snapshot?.rev,y:Math.round(scrollY)};
 const signature=JSON.stringify(payload);
 if(lastPosition!==signature){postNative('position',payload);lastPosition=signature}
}
function restorePosition(p){
 if(snapshot&&p.rev===snapshot.rev){
  $('searchPeople').value=p.query;pageIndex=p.page;
  const person=snapshot.people.find(item=>item.id===p.editing);
  if(person){
   editingRevision=snapshot.rev;editing=person.id;$('personDate').value=person.date;
   document.dispatchEvent(new CustomEvent('editorchange',{detail:person}))
  }
  $('alias').value=p.editing&&!person?'':p.alias;
 }
 if(['duration','people'].includes(p.section))panel(p.section);else mode(p.section==='pair');
 if(p.section==='people')requestAnimationFrame(()=>scrollTo(0,p.y))
}
for(const event of ['panelchange','editorchange','bookchange'])document.addEventListener(event,retainPosition);
for(const id of ['alias','searchPeople'])$(id).addEventListener('input',retainPosition);
for(const id of ['pageNext','pagePrev'])$(id).addEventListener('click',retainPosition);
let positionTimer=null;
function cancelPosition(){
 if(positionTimer!==null)clearTimeout(positionTimer);
 positionTimer=null
}
function flushPosition(){
 if(positionTimer===null)return;
 cancelPosition();
 retainPosition()
}
// Only Android restores scroll position across configuration changes.
// Finish a pending update before freezing, and ignore late scroll events.
if(androidBook){
 window.addEventListener('scroll',()=>{
  if(!nativePort||!bookReady||document.hidden||away)return;
  cancelPosition();
  positionTimer=setTimeout(flushPosition,120)
 },{passive:true});
 // Activity recreation may close the channel before the debounce fires.
 // Send only a completed People scroll early. Keep the trailing check for
 // WebViews without scrollend and for any further movement in this burst.
 // retainPosition skips an unchanged payload.
 document.addEventListener('scrollend',()=>{
  if(positionTimer!==null&&!document.hidden&&!away&&!$('people').hidden)retainPosition()
 },{passive:true});
 document.addEventListener('visibilitychange',()=>{if(document.hidden)flushPosition()});
 window.addEventListener('pagehide',flushPosition);
}
function syncNative(change=null){
 if(!nativePort||!snapshot||!bookReady)return;
 const widgetId=prefs('widget',''),selected=snapshot.people.find(p=>p.id===widgetId);
 if(widgetId&&!selected){remember('widget','');remember('publicName','0')}
 if(!widgetSlots)return;
 // Android reconstructs notifications from SQLite. No reminder list crosses this channel.
 const alerts=[];
 const widgets={};
 for(const [id,slot] of Object.entries(widgetSlots)){
  const legacy=slot===null;
  const person=legacy?selected:snapshot.people.find(p=>p.id===slot.id);
  widgets[id]=visibleData(person,legacy?prefs('widgetType','count')==='age':slot.age,legacy?prefs('publicName','0')==='1':slot.showName)||{};
 }
 widgetSlots=widgets;
 const labels={reminder:copy.reminder,next:copy.next,age:copy.mine,days:copy.units,people:copy.people};
 const payload={choiceVersion:editorVersion,change:typeof change==='string'?change:null,rev:snapshot.rev,alerts,widgets,labels,dark:document.documentElement.classList.contains('dark'),lang:locale};
 const signature=JSON.stringify(payload);
 if(payload.change===null&&signature===lastPresentation)return;
 postNative('sync',payload);
 lastPresentation=payload.change===null?signature:'';
}
window.addEventListener('message',event=>{
 if(window.top!==window||location.origin!=='https://appassets.androidplatform.net'||event.data!=='AgeBloom/1'||event.ports.length!==1||nativePort)return;
 nativePort=event.ports[0];
 nativePort.onmessage=({data})=>{
  const msg=JSON.parse(data);
  if(msg.type==='answerFrame'){
   if(answerFrame&&answerFrame.id===msg.payload)answerFrame.advance();
   return
  }
  if(['data','saved','cancelled','error'].includes(msg.type)&&msg.request){
   documentResult(msg);return
  }
  if(msg.type==='legacyNeeded'&&!bookReady){
   try{
    const raw=localStorage.getItem(storeKey);
    const legacy=raw===null?{version:1,rev:'',people:[]}:validateBook(JSON.parse(raw),true);
    postNative('readBook',{legacy})
   }catch{failedRead()}
  }
  if(msg.type==='book')readyBook(msg.payload);
  if(msg.type==='legacyVerified'){finishRepair(msg.payload);return}
  if(msg.type==='bookChanged'&&bookReady&&msg.payload!==snapshot?.rev){
   failedRead();$('readAgain').click();return
  }
  if(msg.type==='committed'&&pendingCommit?.request===msg.payload)
   pendingCommit?.(msg.payload,msg.legacyAnchor,msg.legacyRepair,msg.legacyFallback);
  if(msg.type==='storageFailure'){
   if(msg.payload==='readBook'){failedRead();return}
   if(msg.payload==='writeBook'){
    if(!pendingCommit||pendingCommit.request!==msg.request)return;
    pendingCommit(null);failedRead();return
   }
   message('failed')
  }
  if(msg.type==='restorePosition')restorePosition(msg.payload);
  if(msg.type==='error'||msg.type==='backgroundStatus'&&!msg.payload)lastPresentation='';
  if(msg.type==='backgroundStatus'&&backgroundWarning!==!msg.payload){
   backgroundWarning=!msg.payload;message()
  }
  if(msg.type==='choiceVersion')choiceVersion=msg.payload;
  if(msg.type==='slots'){widgetSlots=msg.payload;syncNative();if($('widgetBox').open)refreshSlots()}
  if(msg.type==='permissionPending'||msg.type==='permission'){
   alertPermission=msg.type==='permission'&&typeof msg.payload==='boolean'?msg.payload:null;
   const hideRequest=alertPermission!==false;
   if($('allowAlerts').hidden!==hideRequest)$('allowAlerts').hidden=hideRequest;
   updateClock()
  }
  if(msg.type==='error'||msg.type==='interrupted')message('failed');
  if(msg.type==='shareError'&&$('cardBox').open)set('cardStatus',copy.failed)
 };
 $('options').hidden=$('widgetOpen').hidden=$('share').hidden=false;
 postNative('readBook',{});
});
$('allowAlerts').onclick=()=>{if(alertPermission===false)postNative('request')};
// Native select buttons have only one line. Let the shared lead-time
// context wrap in the field label and keep it on the native option group.
function leadHint(){
 set('leadHint',Number($('alertAhead').value)>0?' · '+copy.ahead:'')
}
function alertLabels(){
 const group=$('leadOptions');
 group.label=copy.ahead;
 for(const o of group.children){
  // Keep the self-contained text for readers and clients that use it.
  // The native picker can show the shorter label below the shared heading.
  const days=quantity(Number(o.value),'day');
  o.textContent=copy.ahead+' · '+days;
  o.label=days
 }
 leadHint()
}
document.addEventListener('translated',()=>{alertLabels();syncNative()});
for(const e of ['bookchange','appearance'])document.addEventListener(e,syncNative);
// Native onResume is the authority for notification permission and widget changes.
// Android refreshes consent and slots on resume. Repeating this on every
// focused element needlessly re-posts the complete reminder set.

// Permission controls scheduling. Clearing a previously saved reminder
// is a local edit, and only the user's Off choice can request it.
let alertPermission=null,clearReminder=false;
function savedReminder(id){
 return id&&snapshot?.people.find(p=>p.id===id)?.alert
}
document.addEventListener('editorchange',e=>{
 clearReminder=false;
 $('alertAhead').value=String(e.detail?.alert?.ahead??-1);$('alertTime').value=e.detail?.alert?.time||'09:00';
 updateClock()
});
document.addEventListener('bookchange',updateClock);
function updateClock(){
 const menu=$('alertAhead'),blocked=alertPermission===false;
 const original=blocked&&bookReady&&savedReminder(editing);
 const disabled=alertPermission!==true&&!original;
 if(menu.disabled!==disabled)menu.disabled=disabled;
 for(const option of menu.options){
  const locked=!!original&&option.value!=='-1'&&option.value!==String(original.ahead);
  if(option.disabled!==locked)option.disabled=locked
 }
 if(blocked){
  // A grant may have been revoked while an unsaved time was on screen.
  // The two remaining choices represent the stored value and Off.
  const value=original&&!clearReminder?String(original.ahead):'-1';
  if(menu.value!==value)menu.value=value;
  const time=original?original.time:'09:00';
  if($('alertTime').value!==time)$('alertTime').value=time
 }
 const active=alertPermission===true&&menu.value!=='-1';
 if($('alertTime').disabled!==!active)$('alertTime').disabled=!active;
 if($('alertTime').required!==active)$('alertTime').required=active;
 leadHint()
}
$('alertAhead').onchange=()=>{
 if(!$('alertAhead').disabled)clearReminder=$('alertAhead').value==='-1';
 updateClock()
};
document.addEventListener('editorread',e=>{
 if(!nativePort||alertPermission!==true||$('alertAhead').disabled){
  const original=savedReminder(e.detail.id);
  const remove=nativePort&&bookReady&&clearReminder&&editing===e.detail.id&&
   editingRevision===snapshot?.rev&&$('alertAhead').value==='-1';
  if(original&&!remove)e.detail.alert={...original};
  return;
 }
 const ahead=Number($('alertAhead').value),time=$('alertTime').value;
 if(ahead>=0&&time&&!$('alertAhead').disabled)e.detail.alert={ahead,time}
});
function refreshSlots(){
 const selected=$('widgetSlot').value;
 $('widgetSlot').replaceChildren(new Option('+ '+copy.newWidget,''),...Object.keys(widgetSlots).map(id=>new Option(copy.widget+' #'+id,id)));
 if(Object.hasOwn(widgetSlots,selected))$('widgetSlot').value=selected;
 else if(selected)$('widgetSlot').onchange();
}
$('widgetOpen').onclick=()=>{
 if(!snapshot||!widgetSlots){message('failed');return}
 editorVersion=choiceVersion;postNative('status');$('widgetSlot').value='';refreshSlots();
 $('personChoice').replaceChildren(new Option(copy.off,''),...snapshot.people.map(p=>new Option(p.name+' · '+p.date+' #'+p.id.slice(-6),p.id)));
 $('widgetSlot').onchange();$('widgetBox').showModal()
};
$('widgetSlot').onchange=()=>{
 const slot=widgetSlots[$('widgetSlot').value];
 $('personChoice').value=slot?.id||'';$('widgetType').value=slot?.age?'age':'count';
 $('publicName').checked=!!slot?.showName;
};
$('personChoice').onchange=()=>{$('publicName').checked=false};
afterClose('widgetBox',()=>{
 $('personChoice').replaceChildren();
 $('publicName').checked=false
});
$('pin').onclick=()=>{
 const id=$('widgetSlot').value;
 const data=visibleData(snapshot.people.find(p=>p.id===$('personChoice').value),$('widgetType').value==='age',$('publicName').checked);
 if(id&&Object.hasOwn(widgetSlots,id)){widgetSlots[id]=data||{};syncNative(id)}
 else if(!id&&data)postNative('pin',{...data,rev:snapshot.rev});
 $('widgetBox').close()
};
