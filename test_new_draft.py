"""Distinguish a correction during creation from a separate draft or a stale re-open."""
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
 const begin=(name,date)=>{field(name);$('personDate').value=date;$('personDate').dispatchEvent(new Event('change',{bubbles:true}))};
 begin('New','2000-02-29');
 const pending=save(),incoming=sent.at(-1).next.people.at(-1).id;
 begin('Corrected','2000-03-01');await pending;
 r.inFlightDraft=$('alias').value==='Corrected'&&$('personDate').value==='2000-03-01';
 r.activeId=editing===incoming&&editingRevision===snapshot.rev;
 await save();
 r.singleEntry=snapshot.people.length===3&&snapshot.people.at(-1).name==='Corrected'&&snapshot.people.at(-1).id===incoming;
 const before=snapshot.people.length;
 $('cancelEdit').click();begin('First','1990-03-01');const adding=save();
 $('cancelEdit').click();begin('Second','1990-03-01');await adding;
 r.separateDraft=!editing&&$('alias').value==='Second'&&$('personDate').value==='1990-03-01';
 await save();
 r.separateRecord=snapshot.people.length===before+2&&snapshot.people.at(-2).name==='First'&&snapshot.people.at(-1).name==='Second';
 $('cancelEdit').click();click(one.id,2);field('Updated');
 const earlier=save();click(two.id,2);click(one.id,2);await earlier;
 r.noSilentRebase=editing===one.id&&editingRevision!==snapshot.rev&&snapshot.people[0].name==='Updated';
 await save();r.noStaleOverwrite=snapshot.people[0].name==='Updated';
 return r
 }""")
 print(result,errors)
 b.close()
 assert all(result.values()) and not errors
