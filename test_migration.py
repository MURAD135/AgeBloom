"""A legacy cache cannot silently become a second copy of a new Android book."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
doc=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as p:
 b=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 tab=b.new_page()
 origin='https://appassets.androidplatform.net/'
 tab.route('**/*',lambda route:route.fulfill(path=doc,content_type='text/html; charset=utf-8') if route.request.url==origin else route.abort())
 errors=[]
 tab.on('pageerror',lambda e:errors.append(type(e).__name__))
 tab.goto(origin)
 result=tab.evaluate("""async()=>{
  const r={},first={id:uid(),name:'OldExample',date:'1992-01-04'},added={id:uid(),name:'NewExample',date:'2012-01-04'};
  const initial={version:1,rev:uid(),people:[first]};
  const raw=()=>localStorage.getItem(storeKey);
  const brief=()=>JSON.parse(raw()).people;
  localStorage.setItem(storeKey,JSON.stringify(initial));
  const ch=new MessageChannel(),received=[];
  const answer=(type,payload)=>ch.port1.postMessage(JSON.stringify({type,payload}));
  ch.port1.onmessage=e=>{
   const m=JSON.parse(e.data);received.push(m);
   if(m.type==='writeBook')answer('committed',m.payload.next.rev);
   if(m.type==='readBook'&&!m.payload.legacy)answer('legacyNeeded',true)
  };
  window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[ch.port2]}));
  const wait=async predicate=>{for(let i=0;i<100;i++){if(predicate())return;await new Promise(r=>setTimeout(r,15))}throw Error('reply absent')};
  await wait(()=>received.some(m=>m.payload?.legacy));
  r.notVisibleBeforeCommit=!bookReady&&!snapshot&&!$('list').textContent;
  r.migrationOffered=received.find(m=>m.payload?.legacy).payload.legacy.people[0].id===first.id;
  answer('book',{book:initial,options:{}});
  await wait(()=>bookReady);
  r.noNewCopies=await writeBook([first,added],snapshot.rev)&&raw().includes('OldExample')&&!raw().includes('NewExample');
  r.freshBook=snapshot.people.length===2;
  r.deletion=await writeBook([added],snapshot.rev)&&brief().length===0&&!raw().includes('OldExample');
  const corrupt='[incomplete';localStorage.setItem(storeKey,corrupt);
  readyBook({book:snapshot,options:{}});
  r.keepInvalid=raw()===corrupt&&compatibilityWarning&&bookReady;
  const foreign=JSON.stringify({...initial,rev:uid()});localStorage.setItem(storeKey,foreign);
  readyBook({book:snapshot,options:{}});
  r.keepUnrelated=raw()===foreign&&compatibilityWarning&&snapshot.people.length===1&&snapshot.people[0].id===added.id;
  localStorage.setItem(storeKey,JSON.stringify(snapshot));readyBook({book:snapshot,options:{}});
  const replacement={...added,name:'ReplacedSameId',date:'1993-02-02'};
  r.noInheritedMirror=await writeBook([replacement],snapshot.rev,true)&&brief().length===0&&
                     snapshot.people[0].name==='ReplacedSameId';
  localStorage.removeItem(storeKey);readyBook({book:snapshot,options:{}});
  r.noCache=await writeBook([first,added],snapshot.rev)&&raw()===null&&!compatibilityWarning;
  return r
 }""")
 print(result,errors)
 b.close()
 assert all(result.values()) and not errors
