"""Never strand an interrupted migration after another confirmed edit. No real records."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
url='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    p=browser.new_page(offline=True,viewport={'width':375,'height':720})
    errors=[]
    p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
    p.goto(url)
    tests=p.evaluate("""async()=>{
      const result={},key=storeKey,first={id:uid(),name:'Test',date:'2000-02-29',alert:{ahead:1,time:'08:30'}},
       other={id:uid(),name:'Test two',date:'1999-05-01'},
       original={version:1,rev:uid(),people:[first,other]},
       firstEdit={version:1,rev:uid(),people:[{...first,name:'Demo'},other]},
       second={version:1,rev:uid(),people:[{...first,name:'Demo'},{...other,name:'Again'}]},
       raw=JSON.stringify(original),a=JSON.stringify(firstEdit);
      const read=()=>localStorage.getItem(key);
      const put=x=>localStorage.setItem(key,x);
      const hash=async v=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(v))),d=>d.toString(16).padStart(2,'0')).join('');
      const h1=await hash(raw),h2=await hash(a),ticket=(book,h)=>book.rev+'/'+h;
      const button=$('applyLegacy'), shown=()=>!button.hidden;
      const pause=()=>new Promise(r=>setTimeout(r,20));
      const wait=async condition=>{for(let i=0;i<65;i++){if(condition())return true;await pause()}return false};
      const q=new MessageChannel(),writes=[],actions=[];
      let reject=false;
      const emit=obj=>q.port1.postMessage(JSON.stringify(obj));
      q.port1.onmessage=e=>{
        const m=JSON.parse(e.data),d=m.payload;
        if(m.type==='readBook')emit({type:'book',payload:{book:firstEdit,options:{},legacyRepair:ticket(firstEdit,h1)}});
        if(m.type==='writeBook'){
         writes.push(d);
         const valid=d.legacyUnresolved===raw&&!d.replace&&!d.legacyPrevious&&!d.legacyBasis;
         emit({type:'committed',payload:d.next.rev,legacyRepair:valid?ticket(d.next,h1):null})
        }
        if(m.type==='verifyLegacy'){
         actions.push(d);
         emit({type:'legacyVerified',payload:reject?'':d})
        }
      };
      put(raw);dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
      result.initial=await wait(shown)&&bookReady&&read()===raw&&compatibilityWarning;
      const ok=await writeBook(second.people,firstEdit.rev);
      result.saved=ok&&writes.length===1&&snapshot.people[1].name==='Again'&&read()===raw;
      result.proposed=writes[0]?.legacyUnresolved===raw&&!writes[0].legacyPrevious&&!writes[0].legacyBasis;
      result.continued=await wait(shown)&&compatibilityWarning&&read()===raw&&!actions.length;
      if(shown())button.click();
      result.exact=await wait(()=>read()!==raw)&&read()===JSON.stringify(snapshot)&&actions.length===1&&
          actions[0].startsWith(ticket(snapshot,h1)+'/')&&!compatibilityWarning&&!!$('legacyStatus').innerText;
      const reset=(v,x,y)=>{put(v);readyBook({book:second,options:{},legacyRepair:x,legacyFallback:y})};
      const primary=ticket(second,h2),older=ticket(second,h1);
      reset(raw,primary,older);
      result.older=await wait(shown)&&compatibilityWarning&&read()===raw;
      const n=actions.length;reject=true;button.click();await wait(()=>!repairState);
      result.denied=actions.length===n+1&&read()===raw&&compatibilityWarning&&!shown();
      reject=false;reset(a,primary,older);result.recent=await wait(shown)&&read()===a;
      button.click();result.newest=await wait(()=>read()!==a)&&read()===JSON.stringify(second)&&!compatibilityWarning;
      for(const [label,v,x,y] of [
       ['stale',raw,primary,ticket(firstEdit,h1)],['wrongDigest',a+' ',primary,older],
       ['changed',raw.replace('08:30','08:31'),primary,older],['notString',raw,primary,[older]],
       ['orphan',raw,null,older],['odd',raw,primary,older+'/'],['missingPrimary',raw,[],older]]){
       reset(v,x,y);await pause();await pause();
       result[label]=compatibilityWarning&&!shown()&&read()===v
      }
      reset(raw,primary,older);await wait(shown);
      const before=writes.length;
      const replaced=await writeBook([{...first,id:uid()}],snapshot.rev,true);await pause();
      result.distinct=replaced&&writes.length===before+1&&writes.at(-1).replace===true&&!writes.at(-1).legacyUnresolved&&
         !shown()&&compatibilityWarning&&read()===raw;
      return result
    }""")
    browser.close()
print('Follow-up writes',len(tests),'failures',[k for k,v in tests.items() if v is not True],errors)
assert len(tests)==17 and all(v is True for v in tests.values()) and not errors
