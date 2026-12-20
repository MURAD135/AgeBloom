// Authenticated v1 file. No passphrase or decrypted preview goes into storage.
const encode=new TextEncoder(),decode=new TextDecoder('utf-8',{fatal:true});
const header=encode.encode('AgeBloom/1\n');
const maxFile=1024*1024;
async function derive(password,salt){
 if(password.length<12||password.length>256)throw Error('password');
 const key=await crypto.subtle.importKey('raw',encode.encode(password),'PBKDF2',false,['deriveKey']);
 return crypto.subtle.deriveKey({name:'PBKDF2',salt,hash:'SHA-256',iterations:600000},key,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function pack(book,password){
 const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));
 const key=await derive(password,salt);
 const payload=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:header},key,encode.encode(JSON.stringify(validateBook(book,true))));
 return new Uint8Array(await new Blob([header,salt,iv,payload]).arrayBuffer());
}
async function unpack(data,password){
 if(data.length>maxFile||data.length<header.length+44||!header.every((b,i)=>b===data[i]))throw Error('file');
 const bytes=data.subarray(header.length),key=await derive(password,bytes.slice(0,16));
 const plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(16,28),additionalData:header},key,bytes.slice(28));
 const book=validateBook(JSON.parse(decode.decode(plain)),true);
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
let reviewData=null,generation=0,pendingRestore=null;
function clearReview(){
 invalidateDocument('vault');
 generation++;reviewData=null;pendingRestore=null;
 $('conflictList').replaceChildren();$('conflicts').hidden=true;
 $('names').replaceChildren();set('counts','');set('checkText','');
 $('review').hidden=$('restoreCheck').hidden=true;
 $('pick').value='';$('pass').removeAttribute('aria-invalid');set('vaultStatus','')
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
 if(!bookReady||!snapshot){message(copy.failed);return}
 clearReview();$('pass').value='';$('vault').showModal()
};
afterClose('vault',()=>{clearReview();$('pass').value=''});
$('pass').oninput=clearReview;
$('pick').oncancel=()=>{clearReview();$('pass').value=''};
window.addEventListener('pagehide',()=>{clearReview();$('pass').value=''});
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
  const bytes=await pack({...snapshot,people:snapshot.people.map(({id,name,date})=>({id,name,date}))},$('pass').value);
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
};
function to64(bytes){let s='';for(let i=0;i<bytes.length;i+=16384)s+=String.fromCharCode(...bytes.subarray(i,i+16384));return btoa(s)}
$('importBook').onclick=()=>{
 clearReview();if(!readyForTransfer())return;
 if(nativePort)requestDocument('open',null,snapshot.rev);else $('pick').click()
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
async function previewBook(bytes){
 if(!$('vault').open)return;
 clearReview();const run=generation,rev=snapshot.rev;
 try{
  const password=$('pass').value;$('pass').value='';
  const records=await unpack(bytes,password);
  if(run!==generation||!$('vault').open)return;
  if(!bookReady||!snapshot||rev!==snapshot.rev)throw Error('changed');
  reviewData={records,rev};$('pass').value='';
  const current=new Map(snapshot.people.map(p=>[p.id,p]));
  const conflicts=records.filter(p=>{
   const prior=current.get(p.id);
   return prior&&(prior.name!==p.name||prior.date!==p.date);
  });
  $('conflicts').hidden=!conflicts.length;
  $('conflictList').replaceChildren(...conflicts.map(p=>{
   const prior=current.get(p.id),li=node('li');
   li.append(node('bdi',prior.name+' · '+prior.date),node('div',copy.importBtn),node('bdi',p.name+' · '+p.date));
   return li;
  }));
  $('names').replaceChildren(...records.map(p=>node('li',p.name+' · '+p.date)));
  const count=merged(snapshot.people,records).length;
  $('merge').disabled=count>1000;
  set('counts',copy.people+' '+snapshot.people.length+' → '+copy.merge+' '+count+(count>1000?' (⚠ 1000)':'')+' / '+copy.replace+' '+records.length);
  $('review').hidden=false
 }catch(e){if(run===generation)set('vaultStatus',e.message==='clock'?copy.clockIssue:copy.failed)}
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
