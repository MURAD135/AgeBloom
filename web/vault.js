// Authenticated v1 file. No passphrase or decrypted preview goes into storage.
const encode=new TextEncoder(),decode=new TextDecoder('utf-8',{fatal:true});
const header=encode.encode('AgeBloom/1\n');
const maxFile=1024*1024;
async function passwordKey(password){
 if(password.length<12||password.length>256)throw Error('password');
 const raw=encode.encode(password);
 try{return await crypto.subtle.importKey('raw',raw,'PBKDF2',false,['deriveKey'])}
 finally{raw.fill(0)}
}
async function derive(password,salt){
 const key=typeof password==='string'?await passwordKey(password):password;
 return crypto.subtle.deriveKey({name:'PBKDF2',salt,hash:'SHA-256',iterations:600000},key,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function pack(book,password){
 const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));
 const key=await derive(password,salt);
 const plain=encode.encode(JSON.stringify(validateBook(book,true)));
 try{
  const payload=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:header},key,plain);
  return new Uint8Array(await new Blob([header,salt,iv,payload]).arrayBuffer())
 }finally{plain.fill(0)}
}
async function unpack(data,password){
 if(data.length>maxFile||data.length<header.length+44||!header.every((b,i)=>b===data[i]))throw Error('file');
 const bytes=data.subarray(header.length),key=await derive(password,bytes.slice(0,16));
 const plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(16,28),additionalData:header},key,bytes.slice(28));
 let book;
 try{book=validateBook(JSON.parse(decode.decode(plain)),true)}
 finally{new Uint8Array(plain).fill(0)}
 if(book.people.some(p=>!storedDate(p.date)))throw Error('clock');
 // Reminders are not reactivated by an import without consent.
 return book.people.map(({id,name,date})=>({id,name,date}));
}
function merged(existing,restored){
 // Identical display names and dates can belong to distinct people.
 const ids=new Set(existing.map(p=>p.id)),out=[...existing];
 for(const p of restored){
  if(!ids.has(p.id)){ids.add(p.id);out.push(p)}
 }
 return out;
}
let reviewData=null,generation=0,pendingRestore=null,vaultWork=null;
const reviewLists=['names','conflictList'];
function clearReview(){
 invalidateDocument('vault');
 generation++;reviewData=null;pendingRestore=null;vaultWork=null;
 for(const id of reviewLists){
  const list=$(id);
  if(list.firstChild)list.replaceChildren();
  $(id+'Pager').hidden=true;set(id+'Range','')
 }
 $('conflicts').hidden=true;set('counts','');set('checkText','');
 $('review').hidden=$('restoreCheck').hidden=true;
 $('pick').value='';$('pass').removeAttribute('aria-invalid');set('vaultStatus','')
}
// The complete validated data stays available for review and the explicit
// merge/replace decision. Mount at most one page per independently scrollable list.
function reviewPage(id,step=0){
 if(!reviewData)return;
 const list=$(id),conflict=id==='conflictList';
 const rows=conflict?reviewData.conflicts:reviewData.records;
 const start=Math.max(0,Math.min(Math.floor(Math.max(0,rows.length-1)/pageSize)*pageSize,
  reviewData.pages[id]+step*pageSize)),end=Math.min(rows.length,start+pageSize);
 reviewData.pages[id]=start;
 if(conflict)list.start=start+1;
 const label=p=>p.name+' · '+p.date;
 list.replaceChildren(...rows.slice(start,end).map((item,i)=>{
  const li=node('li');
  li.setAttribute('aria-setsize',String(rows.length));
  li.setAttribute('aria-posinset',String(start+i+1));
  if(conflict)li.append(node('bdi',label(item.prior)),node('div',copy.importBtn),node('bdi',label(item.next)));
  else li.textContent=label(item);
  return li
 }));
 list.scrollTop=0;
 $(id+'Pager').hidden=rows.length<=pageSize;
 $(id+'Prev').disabled=start===0;$(id+'Next').disabled=end===rows.length;
 set(id+'Range',rows.length?num(start+1)+'–'+num(end)+' / '+num(rows.length):'');
 if(step){list.focus({preventScroll:true});list.scrollIntoView({block:'nearest'})}
}
for(const id of reviewLists){
 $(id+'Prev').onclick=()=>reviewPage(id,-1);
 $(id+'Next').onclick=()=>reviewPage(id,1)
}
// Validate the complete input before starting a transfer. A native maxlength
// could turn a pasted phrase into a different, shorter one without warning.
function readyForTransfer(){
 const field=$('pass');
 if(field.value.length>=12&&field.value.length<=256)return true;
 field.setAttribute('aria-invalid','true');
 set('vaultStatus',copy.passLength);field.focus();
 return false
}
$('backupOpen').onclick=()=>{
 if(!bookReady||!snapshot){message('failed');return}
 clearReview();$('pass').value='';$('vault').showModal()
};
afterClose('vault',()=>{clearReview();$('pass').value=''});
$('pass').oninput=clearReview;
$('pick').oncancel=()=>{clearReview();$('pass').value=''};
window.addEventListener('pagehide',()=>{clearReview();$('pass').value=''});
document.addEventListener('visibilitychange',()=>{
 if(!androidBook)return;
 if(!document.hidden){
  // Android can finish the file picker before the WebView is visible.
  if(currentDocument?.deferred)documentResult(currentDocument.deferred);
  return
 }
 if(!$('vault').open||currentDocument?.dialog==='vault')return;
 if($('pass').value||reviewData||pendingRestore||vaultWork!==null){
  $('pass').value='';clearReview();set('vaultStatus',copy.vaultCleared)
 }
});
$('exportBook').onclick=async()=>{
 clearReview();if(!readyForTransfer())return;
 const run=generation,book=snapshot;
 function requireCurrent(){
  if(!bookReady||pendingCommit||!book||book!==snapshot)throw Error('changed');
  if(!androidBook){
   const raw=localStorage.getItem(storeKey);
   if((raw===null?'':validateBook(JSON.parse(raw),true).rev)!==book.rev)throw Error('changed')
  }
 }
 try{
  requireCurrent();
  vaultWork=run;
  const encrypted=pack({...snapshot,people:snapshot.people.map(({id,name,date})=>({id,name,date}))},$('pass').value);
  $('pass').value='';
  const bytes=await encrypted;
  if(run!==generation||!$('vault').open)return;
  const deliver=()=>{
   if(run!==generation||!$('vault').open)return;
   requireCurrent();
   if(nativePort)requestDocument('file',to64(bytes),book.rev);
   else saveBlob(new Blob([bytes],{type:'application/octet-stream'}),'AgeBloom.abloom')
  };
  if(androidBook)deliver();else await navigator.locks.request(storeKey,deliver);
  if(run===generation)$('pass').value=''
 }catch{if(run===generation){$('pass').value='';set('vaultStatus',copy.failed)}}
 finally{if(vaultWork===run)vaultWork=null}
};
function to64(bytes){let s='';for(let i=0;i<bytes.length;i+=16384)s+=String.fromCharCode(...bytes.subarray(i,i+16384));return btoa(s)}
$('importBook').onclick=async()=>{
 clearReview();if(!readyForTransfer())return;
 if(!nativePort){$('pick').click();return}
 // The picker gets no passphrase. Bind a non-extractable key to this
 // request alone, never to application storage or the native message.
 const run=generation,book=snapshot;
 vaultWork=run;
 try{
  const importing=passwordKey($('pass').value);
  $('pass').value='';
  const key=await importing;
  if(run!==generation||!$('vault').open)return;
  if(!bookReady||!book||book!==snapshot||document.hidden||pendingCommit)throw Error('changed');
  requestDocument('open',null,book.rev,key)
 }catch{if(run===generation)set('vaultStatus',copy.failed)}
 finally{if(vaultWork===run)vaultWork=null}
};
$('pick').onchange=async()=>{
 const file=$('pick').files[0];if(!file)return;
 clearReview();
 const run=generation,book=snapshot;
 try{
  if(file.size>maxFile)throw Error('size');
  const bytes=new Uint8Array(await file.arrayBuffer());
  if(run!==generation||!$('vault').open)return;
  if(!bookReady||!book||book!==snapshot)throw Error('changed');
  await previewBook(bytes)
 }catch{
  if(run===generation&&$('vault').open){$('pass').value='';set('vaultStatus',copy.failed)}
 }
};
async function previewBook(bytes,key){
 if(!$('vault').open)return;
 clearReview();const run=generation,rev=snapshot.rev;
 vaultWork=run;
 try{
  const reading=unpack(bytes,key??$('pass').value);$('pass').value='';
  const records=await reading;
  if(run!==generation||!$('vault').open)return;
  if(!bookReady||!snapshot||rev!==snapshot.rev||androidBook&&document.hidden)throw Error('changed');
  const current=new Map(snapshot.people.map(p=>[p.id,p]));
  const conflicts=[];
  for(const p of records){
   const prior=current.get(p.id);
   if(prior&&(prior.name!==p.name||prior.date!==p.date))conflicts.push({prior,next:p})
  }
  reviewData={records,rev,conflicts,pages:{names:0,conflictList:0}};
  $('conflicts').hidden=!conflicts.length;
  for(const id of reviewLists)reviewPage(id);
  const count=merged(snapshot.people,records).length;
  $('merge').disabled=count>1000;
  set('counts',copy.people+' '+snapshot.people.length+' → '+copy.merge+' '+count+(count>1000?' (⚠ 1000)':'')+' / '+copy.replace+' '+records.length);
  $('review').hidden=false
  if(key){$('reviewTitle').focus({preventScroll:true});$('reviewTitle').scrollIntoView({block:'start'})}
 }catch(e){if(run===generation)set('vaultStatus',e.message==='clock'?copy.clockIssue:copy.failed)}
 finally{if(vaultWork===run)vaultWork=null}
}
for(const id of ['merge','replace'])$(id).onclick=()=>{
 if(!reviewData)return;
 const next=id==='merge'?merged(snapshot.people,reviewData.records):reviewData.records.slice();
 pendingRestore={next,rev:reviewData.rev,replace:id==='replace'};set('checkText',copy[id]+' · '+snapshot.people.length+' → '+next.length+(id==='replace'&&nativePort?' · '+copy.widget+' '+copy.off:'')+' ?');
 $('restoreCheck').hidden=false;$('commitRestore').focus()
};
$('commitRestore').onclick=async()=>{
 if(!pendingRestore)return;
 const p=pendingRestore,run=generation,draft=editorChange;pendingRestore=null;
 const saved=await writeBook(p.next,p.rev,p.replace);
 if(run!==generation||!$('vault').open)return;
 if(saved){
  if(draft===editorChange)resetEditor();
  $('searchPeople').value='';renderPeople();$('vault').close()
 }else set('vaultStatus',copy.failed)
};
