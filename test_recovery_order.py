"""Focus on migration order, exactly scoped confirmation and contradictory calendar boundaries."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

url='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    p=browser.new_page(offline=True,viewport={'width':375,'height':700})
    errors=[]
    p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
    p.goto(url)
    outcomes=p.evaluate("""async()=>{
     const tests={},a={id:uid(),name:'A',date:'2000-02-29'},
       b={id:uid(),name:'B',date:'2001-03-01',alert:{ahead:7,time:'12:35'}},
       c={id:uid(),name:'C',date:'2002-01-01'},book={version:1,rev:uid(),people:[a,b,c]},
       newer={...book,rev:uid(),people:[{...a,name:'Changed'},b,c]},
       read=()=>localStorage.getItem(storeKey),put=raw=>localStorage.setItem(storeKey,raw);
     const write=Storage.prototype.setItem;
     let count=0;
     Storage.prototype.setItem=function(k,v){if(k===storeKey)count++;return write.call(this,k,v)};
     const cases=[['reversed',[c,b,a],false],['inversion',[b,a,c],false],['reversedSubset',[c,a],false],
       ['one',[b],true],['skip',[a,c],true],['prefix',[a,b],true],['empty',[],true],['exact',[a,b,c],true]];
     try{
      for(const [key,people,valid]of cases){
       const part={...book,people},raw=JSON.stringify(part);put(raw);
       legacyCache=true;legacyAnchor='';compatibilityWarning=false;count=0;
       updateLegacy(book);
       const plan=planLegacy(book,newer,false);
       tests[key+'Read']=count===0&&read()===raw&&compatibilityWarning===!valid&&verifyLegacy(raw,part,book)===valid;
       updateLegacy(newer,book,false,plan?.basis||'','',plan);
       const filtered=newer.people.filter(p=>people.some(x=>x.id===p.id));
       tests[key+'Write']=valid?!compatibilityWarning&&count===1&&read()===JSON.stringify({...newer,people:filtered}):
          compatibilityWarning&&count===0&&read()===raw&&plan?.unresolved===raw&&!plan?.previous;
      }
      const hash=async raw=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw))),d=>d.toString(16).padStart(2,'0')).join('');
      const previous=JSON.stringify({...book,people:[a]}),other=JSON.stringify({...book,rev:uid(),people:[{...a,name:'Earlier'}]});
      const primary=newer.rev+'/'+await hash(previous),fallback=newer.rev+'/'+await hash(other);
      const q=new MessageChannel();
      let actions=0;
      const show=()=>$('applyLegacy').hidden===false;
      async function until(fn){
       const end=performance.now()+3000;
       while(!fn()){if(performance.now()>end)throw Error('confirmation timeout');await new Promise(r=>setTimeout(r,12))}
      }
      const load=()=>readyBook({book:newer,options:{},legacyRepair:primary,legacyFallback:fallback});
      q.port1.onmessage=e=>{
       const m=JSON.parse(e.data);
       if(m.type==='readBook')load();
       if(m.type==='verifyLegacy'){
        actions++;
        q.port1.postMessage(JSON.stringify({type:'legacyVerified',payload:m.payload}))
       }
      };
      put(previous);count=0;dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
      await until(show);
      tests.noAutomaticWrite=count===0&&compatibilityWarning&&actions===0;
      for(const [key,from,to]of [['switchToFallback',previous,other],['switchToPrimary',other,previous]]){
       put(from);load();await until(show);put(to);count=0;
       const n=actions;$('applyLegacy').click();await until(()=>!repairState);
       tests[key]=count===0&&actions===n+1&&read()===to&&compatibilityWarning&&!show();
      }
      put(previous);count=0;load();await until(show);$('applyLegacy').click();await until(()=>!repairState);
      tests.onlyOldIds=actions===3&&count===1&&!compatibilityWarning&&read()===JSON.stringify({...newer,people:[newer.people[0]]});
      tests.notYetDurable=!!$('legacyStatus').textContent&&snapshot.people.length===3
     }finally{Storage.prototype.setItem=write}
     const part=lunarParts,key=1360*12+6;
     monthStarts.clear();
     const first=lunarStart(key),next=lunarStart(key+1);
     $('hijriOpen').click();
     for(const [id,v]of [['hDay',30],['hMonth',7],['hYear',1360]])$(id).value=v;
     const rejected=msg=>!previewLunar()&&$('useHijri').disabled&&$('converted').textContent===msg&&!$('birth').value;
     try{
      tests.reference=next-first===29&&rejected(copy.shortLunarMonth);
      for(const [id,n]of [['first',first],['last',next-1],['next',next]]){
       lunarParts=t=>{const row=part(t);return t===n?[row[0],row[1],row[2]+1]:row};
       tests['conflict-'+id]=rejected(copy.lunarInvalid)
      }
     }finally{lunarParts=part}
     tests.restored=rejected(copy.shortLunarMonth);
     return tests
    }""")
    browser.close()
failed=[k for k,v in outcomes.items() if v is not True]
print('Migration and calendar boundaries',len(outcomes),'failed',failed,errors)
assert len(outcomes)==26 and not failed and not errors
