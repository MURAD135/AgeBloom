"""Unrelated edits remain usable across a delayed save or deletion."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
source=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 t=b.new_page()
 origin='https://appassets.androidplatform.net/'
 t.route('**/*',lambda r:r.fulfill(path=source,content_type='text/html; charset=utf-8') if r.request.url==origin else r.abort())
 errors=[]
 t.on('pageerror',lambda e:errors.append(type(e).__name__))
 t.goto(origin)
 result=t.evaluate("""async()=>{
 const one={id:uid(),date:'2001-03-15',name:'Alpha'},two={...one,id:uid(),name:'Bravo'};
 const book={version:1,rev:uid(),people:[one,two]};
 let sent=[],r={};
 nativePort={postMessage:x=>{
  const m=JSON.parse(x);
  if(m.type==='writeBook'){
   sent.push(m.payload);
   const answer=m.payload.next.rev;
   setTimeout(()=>pendingCommit?.(answer),90)
  }
 }};
 readyBook({book,options:{}});
 $('peopleTab').click();
 const click=(id,i)=>document.querySelector('.person[data-key="'+id+'"] button:nth-child('+i+')').click();
 const field=v=>{$('alias').value=v;$('alias').dispatchEvent(new Event('input',{bubbles:true}))};
 const save=()=>$('personForm').onsubmit({preventDefault(){}});
 click(one.id,2);field('Alpha1');
 const first=save();click(two.id,2);field('Bravo2');await first;
 r.preserved=$('alias').value==='Bravo2'&&editing===two.id;
 await save();
 r.otherEdit=sent.length===2&&snapshot.people[0].name==='Alpha1'&&snapshot.people[1].name==='Bravo2';
 $('cancelEdit').click();click(one.id,2);field('Alpha3');click(two.id,3);
 await $('erase').onclick();
 r.unrelatedDelete=$('alias').value==='Alpha3'&&editing===one.id;
 await save();r.resave=snapshot.people.length===1&&snapshot.people[0].name==='Alpha3';
 $('cancelEdit').click();$('backupOpen').click();
 const pass='sample only passphrase';
 $('pass').value=pass;
 await previewBook(await pack({version:1,rev:uid(),people:[two]},pass));
 $('merge').click();
 const loading=$('commitRestore').onclick();
 $('vault').close();await new Promise(r=>setTimeout(r,20));
 $('backupOpen').click();$('pass').value=pass;
 await loading;
 r.newDialog=$('vault').open&&$('pass').value===pass&&!$('vaultStatus').textContent;
 r.restoreApplied=snapshot.people.some(p=>p.id===two.id);
 return r
 }""")
 print(result,errors)
 b.close()
 assert all(result.values()) and not errors
