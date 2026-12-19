"""Synthetic-only tests for privacy, protected recovery and focused result editing."""
import os,sys,zipfile,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
src=Path(__file__).resolve().parent
page=(Path(sys.argv[1]) if len(sys.argv)>1 else src/'index.html').resolve()
manifest=(src/'android/src/main/AndroidManifest.xml').read_text()
assert 'INTERNET' not in manifest and 'android:allowBackup="false"' in manifest and 'android:usesCleartextTraffic="false"' in manifest
with sync_playwright() as p:
 b=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 t=b.new_page(viewport={'width':360,'height':780})
 t.set_default_timeout(4500)
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.on('request',lambda r:errors.append('external') if r.url.startswith('http') else None)
 t.goto(page.as_uri())
 ev=t.evaluate
 assert ev("document.querySelectorAll('.person').length===0")
 for lang in ev('Object.keys(catalog)'):
  t.select_option('#language',lang);t.click('#example')
  t.wait_for_function("()=>document.activeElement.id==='age'&&$('age').getBoundingClientRect().top>=0")
  assert ev("()=>{const r=$('editDate').getBoundingClientRect();return r.width>=48&&r.height>=48&&r.right<=innerWidth+1&&r.left>=0}")
  t.click('#editDate')
  assert ev("document.activeElement.id==='birth'&&$('birth').value==='2000-02-29'")
  t.click('#reset')
 t.click('#peopleTab')
 assert ev("""async()=>{
 const demo={name:'Case 14',date:'2000-02-29',id:uid(),alert:{time:'09:30',ahead:0}};
 if(!await writeBook([demo],snapshot.rev))return false;
 const first=sortedPeople(new Date());
 if(first!==sortedPeople(new Date())||!await writeBook([{...demo,name:'Other'}],snapshot.rev))return false;
 if(sortedPeople(new Date())===first||!$('list').textContent.includes('Other')||$('list').textContent.includes('Case 14'))return false;
 const value='synthetic fixture only';
 $('backupOpen').click();
 const bytes=await pack(snapshot,value),again=await pack(snapshot,value);
 if(bytes.every((v,i)=>v===again[i]))return false;
 const init=snapshot.rev;
 for(const offset of [0,12,29,bytes.length-1]){
  const data=bytes.slice();data[offset]^=4;
  $('pass').value=value;
  await previewBook(data);
  if($('pass').value||reviewData||snapshot.rev!==init)return false
 }
 $('pass').value=value;
 await previewBook(bytes);
 if(!reviewData||reviewData.records[0].alert||$('pass').value)return false;
 $('vault').close();await new Promise(r=>setTimeout(r,40));
 if(reviewData||pendingRestore||$('names').childElementCount||JSON.stringify(localStorage).includes(value))return false;
 const sent=[];
 nativePort={postMessage:s=>sent.push(JSON.parse(s))};
 const proposed={...snapshot,rev:uid()};
 const ack=confirmBook(snapshot.rev,proposed,true);
 pendingCommit(proposed.rev);await ack;
 if(!sent[0].payload.replace||sent[0].payload.expected!==init)return false;
 widgetSlots={1:{id:demo.id,age:true,showName:false}};syncNative();
 const data=sent.at(-1).payload;
 return data.rev===init&&!data.widgets[1].name&&!JSON.stringify(data.alerts).includes('Other')
}""")
 assert not errors,errors
 print('PASS no external requests, 17 focused returns, cache invalidation, nonce diversity, four tamper cases, clearing, no inherited alerts, replacement and widget protocol')
 b.close()
