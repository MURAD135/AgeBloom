"""An interrupted edit must not update any unverified legacy record.
The simulated native port can only confirm the reviewed revision. Android also exercises real SQLite."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
url='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 p=b.new_page(offline=True,viewport={'width':360,'height':720})
 errors=[]
 p.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
 p.on('pageerror',lambda e:errors.append(type(e).__name__))
 p.goto(url)
 result=p.evaluate("""async()=>{
  const result={},a={name:'A',date:'2000-02-29',id:uid(),alert:{ahead:1,time:'07:03'}},
   b={name:'B',date:'1999-01-02',id:uid()},extra={...b,id:uid(),name:'New'},
   old={version:1,rev:uid(),people:[a,b]},raw=JSON.stringify(old),edited={version:1,rev:uid(),people:[{...a,name:'Updated'},b,extra]},
   removed={...edited,rev:uid(),people:[b,extra]};
  const read=()=>localStorage.getItem(storeKey);
  const put=s=>localStorage.setItem(storeKey,s);
  const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
  const receipt=async obj=>obj.rev+'/'+await hash(raw);
  const delay=()=>new Promise(r=>setTimeout(r,25));
  const wait=async pred=>{for(let i=0;i<120;i++){if(pred())return true;await delay()}return false};
  const control=()=>document.getElementById('applyLegacy');
  const offered=()=>!!control()&&!control().hidden;
  let writes=0,verify=0,valid=true,flip='',seen;
  const q=new MessageChannel();
  q.port1.onmessage=e=>{
   const m=JSON.parse(e.data);
   const send=(type,payload)=>q.port1.postMessage(JSON.stringify({type,payload}));
   if(m.type==='readBook')send('book',{book:old,options:{}});
   if(m.type==='writeBook'){
    seen=m.payload;writes++;
    if(flip)put(flip);
    send('committed',m.payload.next.rev)
   }
   if(m.type==='verifyLegacy'){
    verify++;
    if(flip)put(flip);
    send('legacyVerified',valid?m.payload:'')
   }
  };
  put(raw);
  dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
  if(!await wait(()=>bookReady&&snapshot?.rev===old.rev))return {boot:false};
  // Same revision, valid subset. It did not exist when the user confirmed the change.
  const swapped=JSON.stringify({...old,people:[b]});
  flip=swapped;
  result.concurrent=await writeBook(removed.people,old.rev)&&read()===swapped&&compatibilityWarning;
  result.paperTrail=seen.legacyPrevious===raw&&!seen.legacyBasis;
  flip='';
  const load=(book,proof,data=raw)=>{put(data);readyBook({book,options:{language:'ar'},legacyRepair:proof})};
  load(edited,await receipt(edited));
  result.offered=!!control()&&await wait(offered)&&compatibilityWarning&&read()===raw;
  if(!control())return result;
  result.guidance=control().type==='button'&&control().getAttribute('aria-describedby')==='notice';
  for(const lang of Object.keys(catalog)){
   $('language').value=lang;refreshLanguage();
   if(!control().textContent.trim()||control().textContent!==catalog[lang].repairLegacy)result.guidance=false
  }
  control().click();
  result.fixEdit=await wait(()=>!offered()&&!compatibilityWarning)&&verify===1&&writes===1&&
   read()===JSON.stringify({...edited,people:edited.people.slice(0,2)});
  const proof=await receipt(removed);
  load(removed,proof);await wait(offered);
  control().click();
  result.fixDelete=await wait(()=>!offered()&&!compatibilityWarning)&&verify===2&&writes===1&&
   read()===JSON.stringify({...removed,people:[b]});
  load(removed,proof);await wait(offered);flip=swapped;
  control().click();await wait(()=>verify===3);await delay();
  result.staleSource=read()===swapped&&compatibilityWarning&&!offered();
  flip='';valid=false;load(removed,proof);await wait(offered);control().click();await wait(()=>verify===4);await delay();
  result.denied=verify===4&&read()===raw&&compatibilityWarning&&!offered();
  valid=true;
  for(const [label,token,d] of [['noProof',undefined,raw],['otherRev',await receipt(edited),raw],['typo',proof+'0',raw],
    ['wrongFields',proof,raw.replace('07:03','07:04')],['truncated',proof,raw.slice(0,-1)],['nonCanonical',proof,raw+' '],
    ['wrongOrder',proof,JSON.stringify({...old,people:[b,a]})],['proofType',[proof],raw]]){
   load(removed,token,d);await delay();
   result[label]=!offered()&&compatibilityWarning&&read()===d
  }
  load(removed,proof);load(old,'');await delay();
  result.stalePage=!offered()&&read()===raw&&!compatibilityWarning;
  load(removed,proof);await wait(offered);failedRead();
  result.failedRead=!offered()&&read()===raw&&!bookReady;
  return result
 }""")
 b.close()
print('Legacy recheck',len(result),'failed',[k for k,v in result.items() if not v],errors)
assert len(result)==18 and all(result.values()) and not errors
