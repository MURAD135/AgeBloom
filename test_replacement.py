"""An old editor cannot cross a whole-book replacement or recreation."""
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
 let sent=[],r={},positions=[];
 nativePort={postMessage:x=>{
  const m=JSON.parse(x);
  if(m.type==='position')positions.push(m.payload);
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
 for(const same of [false,true]){
  const label=same?'reused':'absent',entry=snapshot.people[0];
  click(entry.id,2);field('PrivateBefore');$('backupOpen').click();
  const code=uid();$('pass').value=code;
  const file={version:1,rev:uid(),people:[{...one,id:same?entry.id:uid(),name:'Imported'}]};
  await previewBook(await pack(file,code));
  $('replace').click();const pending=$('commitRestore').onclick();
  $('vault').close();await new Promise(r=>setTimeout(r,15));
  $('backupOpen').click();$('pass').value=code;
  await pending;
  r['commit'+label]=snapshot.people[0].name==='Imported';
  r['dialog'+label]=$('vault').open&&$('pass').value===code;
  r['reset'+label]=!editing&&!$('alias').value&&!$('personDate').value;
  r['position'+label]=!positions.some(p=>p.rev===snapshot.rev&&(p.editing||p.alias==='PrivateBefore'));
  $('vault').close();await new Promise(r=>setTimeout(r,15));
  resetEditor();
 }
 restorePosition({section:'people',page:0,y:0,editing:uid(),alias:'Orphan',rev:snapshot.rev,query:''});
 r.noOrphan=!$('alias').value&&!editing;
 return r
 }""")
 print(result,errors)
 b.close()
 assert all(result.values()) and not errors
