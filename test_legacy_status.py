"""Cold restart may return different bytes than the immediately successful
WebView write. The status must distinguish the SQLite commit from that copy.
This test simulates the port and creates a fresh page for every observed restart."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json
url='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 p=b.new_page(offline=True,viewport={'width':320,'height':650})
 errors=[]
 p.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
 p.on('pageerror',lambda e:errors.append(type(e).__name__))
 def reload_page(mode):
  p.goto(url)
  return p.evaluate("""async mode=>{
   const base={id:'a'.repeat(32),name:'Demo',date:'2000-02-29'},
    previous=JSON.stringify({version:1,rev:'b'.repeat(32),people:[base]}),
    current={version:1,rev:'c'.repeat(32),people:[{...base,name:'New'}]};
   const settled=JSON.stringify(current),status=document.getElementById('legacyStatus');
   if(!status)return {missing:true};
   const proof=current.rev+'/'+Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(previous))),x=>x.toString(16).padStart(2,'0')).join('');
   const wait=async test=>{for(let i=0;i<80;i++){if(test())return true;await new Promise(r=>setTimeout(r,20))}return false};
   const read=()=>localStorage.getItem(storeKey);
   if(mode==='empty')localStorage.removeItem(storeKey);
   else localStorage.setItem(storeKey,mode==='stable'||mode==='normal'?settled:previous);
   const prior=read();
   const log=[],write=Storage.prototype.setItem;
   Storage.prototype.setItem=function(k,v){
    if(this===localStorage&&k===storeKey){
     log.push('attempt');if(mode==='quota')throw new DOMException('Test','QuotaExceededError')
    }
    return write.call(this,k,v)
   };
   const q=new MessageChannel();
   let commits=0,confirm=0;
   const send=(type,payload)=>q.port1.postMessage(JSON.stringify({type,payload}));
   q.port1.onmessage=e=>{
    const m=JSON.parse(e.data);
    if(m.type==='readBook')send('book',{book:current,options:{language:'ar'},legacyRepair:proof});
    if(m.type==='verifyLegacy'){confirm++;send('legacyVerified',m.payload)}
    if(m.type==='writeBook'){commits++;send('committed',m.payload.next.rev)}
   };
   dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
   if(!await wait(()=>bookReady&&snapshot?.rev===current.rev))return {boot:false};
   const off=()=>!status.textContent&&!status.getBoundingClientRect().height;
   const unaltered=read()===prior&&!log.length&&off()&&status.getAttribute('role')==='status'&&status.getAttribute('aria-atomic')==='true';
   if(mode==='stable'||mode==='empty')return {unaltered,quiet:!compatibilityWarning&&$('applyLegacy').hidden&&!confirm&&off()};
   if(mode==='normal'){
    const ok=await writeBook([],current.rev);
    return {unaltered,committed:ok&&commits===1&&log.length===1&&JSON.parse(read()).people.length===0,pending:!!status.innerText.trim()&&status.innerText.trim()===copy.legacyPending}
   }
   const offered=await wait(()=>!$('applyLegacy').hidden)&&compatibilityWarning&&read()===previous&&log.length===0;
   if(mode==='reappeared')return {unaltered,offered,accurate:off()&&!!$('notice').innerText&&!commits&&!confirm};
   $('applyLegacy').click();
   const retired=await wait(()=>!repairState&&$('applyLegacy').hidden);
   const kept=JSON.stringify(snapshot)===settled&&confirm===1&&commits===0&&log.length===1;
   if(mode==='quota')return {unaltered,offered,retired,kept,noComfort:compatibilityWarning&&off()&&read()===previous};
   const pending=read()===settled&&!compatibilityWarning&&status.innerText.trim().length>0&&status.innerText.trim()===copy.legacyPending;
   let count=0,labels=true;
   for(const lang of Object.keys(catalog)){
     $('language').value=lang;refreshLanguage();
     const r=status.getBoundingClientRect();
     if(!catalog[lang].legacyPending||status.innerText.trim()!==catalog[lang].legacyPending||r.height<12||
       r.left< -1||r.right>innerWidth+1||status.scrollWidth>status.clientWidth+1||status.innerText.includes('Demo'))labels=false;
     count++;
   }
   readyBook({book:current,options:{language:'ar'},legacyRepair:proof});
   const retained=!!status.innerText.trim()&&status.innerText.trim()===copy.legacyPending;
   failedRead();
   return {unaltered,offered,retired,kept,pending,allLang:labels&&count===17,retained,quietFailure:off()&&!bookReady}
  }""",mode)
 results={key:reload_page(key) for key in ('tapped','reappeared','quota','stable','empty','normal')}
 b.close()
bad=[(k,key)for k,z in results.items()for key,v in z.items()if key=='missing' or v is not True]
print('Cold copy state',len(results),sum(len(q)for q in results.values()),'failed',bad,'errors',errors)
assert not bad and not errors and sum(len(z)for z in results.values())==23
