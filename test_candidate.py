"""Synthetic offline checks for restoration, widgets, reminders and adaptive layout."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
out=Path(os.environ.get('BLOOM_SHOTS','screenshots'))
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),chromium_sandbox=True)
 t=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce',timezone_id='Asia/Baghdad')
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.on('request',lambda r:errors.append('external') if r.url.startswith('http') else None)
 t.goto((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri())
 t.set_default_timeout(5000)
 ev=t.evaluate
 assert ev("[[1356,1,1],[1446,9,1],[1500,12,30]].map(a=>iso(fromLunar(...a)))")==['1937-03-14','2025-03-01','2077-11-16']
 t.click('#peopleTab')
 ev("""()=>{window.makeRecords=n=>Array.from({length:n},(_,i)=>({id:i.toString(16).padStart(32,'0'),name:i?'Demo '+i:'نور ١٢ 🌼 '+'a'.repeat(36),date:'2000-02-29'}))}""")
 for n in (0,1,24,25,26,999,1000):
  assert ev("n=>writeBook(makeRecords(n),snapshot.rev)",n)
  assert t.locator('.person').count()==min(n,25)
  assert t.is_visible('#pager')==(n>25)
 assert ev("""async()=>{let before=localStorage.getItem(storeKey);
 return !await writeBook(makeRecords(1001),snapshot.rev)&&localStorage.getItem(storeKey)===before}""")
 t.click('#jumpBackup')
 assert ev("""async()=>{const password='not-a-real-secret';
 const records=[{...snapshot.people[0],name:'Updated',date:'1990-04-11'},makeRecords(1001).at(-1)];
 $('pass').value=password;
 await previewBook(await pack({version:1,rev:'synthetic',people:records},password));
 return $('merge').disabled&&$('conflictList').children.length===1&&$('conflictList').textContent.includes('Updated')&&$('conflictList').textContent.includes('نور')&&snapshot.people.length===1000}""")
 t.screenshot(path=out/'Conflict.png')
 t.keyboard.press('Escape');t.wait_for_selector('#vault',state='hidden')
 assert ev("""async()=>{const a=makeRecords(26);a[0].alert={time:'09:00',ahead:7};
 await writeBook(a,snapshot.rev);
 window.sent=[];nativePort={postMessage:s=>sent.push(JSON.parse(s))};
 widgetSlots={12:{id:a[0].id,age:true,showName:false},34:{id:a[1].id,age:false,showName:true}};
 syncNative();
 const w=sent.at(-1).payload.widgets;
 return w[12].name===''&&w[34].name==='Demo 1'&&w[12].id!==w[34].id}""")
 ev("""()=>{$('options').hidden=false;$('alertAhead').disabled=true;$('searchPeople').value='نور';$('searchPeople').oninput()}""")
 t.click('.person button:nth-child(2)');t.fill('#alias','Renamed');t.click('#savePerson')
 t.wait_for_function("()=>snapshot.people[0].name==='Renamed'")
 assert ev("snapshot.people[0].alert.time==='09:00' && snapshot.people[0].alert.ahead===7")
 assert ev("""async()=>{await writeBook(snapshot.people.slice(1),snapshot.rev);let w=sent.at(-1).payload.widgets;
 if(w[12].id||w[34].name!=='Demo 1')return false;
 await writeBook(makeRecords(26),snapshot.rev,true);w=sent.at(-1).payload.widgets;return !w[12].id&&!w[34].id}""")
 ev("()=>{nativePort=null;$('options').hidden=true}")
 t.click('#pageNext');t.click('.person button:nth-child(2)');t.fill('#alias','Draft')
 for lang in ['ar','en','de','ckb']:
  t.select_option('#language',lang)
  for w in [759,760,761,1139,1140,1141]:
   t.set_viewport_size({'width':w,'height':800})
   assert ev("""()=>{const list=$('list'),wide=innerWidth>=760;
    return !$('people').hidden&&pageIndex===1&&editing&&$('alias').value==='Draft'&&
    ($('bookSide').offsetLeft!==$('peopleList').offsetLeft)===wide&&
    (!wide||($('bookSide').offsetLeft>$('peopleList').offsetLeft)===(document.dir==='rtl'))&&
    (getComputedStyle(list).display==='grid')===(innerWidth>=1140)&&document.documentElement.scrollWidth<=innerWidth}"""),(lang,w)
 t.click('#cancelEdit');t.click('#single');t.click('#example')
 for lang in ev('Object.keys(catalog)'):
  t.select_option('#language',lang)
  assert ev("['year','month','day','week'].every(k=>[0,1,2,3,11,100].every(n=>!quantity(n,k).includes('undefined')))")
  for tone in ['leaf','iris','sea']:
   for scheme in ['system','light','dark']:
    assert ev("""([tone,scheme])=>{remember('tone',tone);remember('theme',scheme);applyTheme();
      return $('birth').value==='2000-02-29'&&$('dateHint').textContent==='2000-02-29'&&
       document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('button,input:not([type=checkbox]),select')].filter(e=>e.clientWidth&&!e.closest('dialog')).every(e=>e.offsetHeight>=48&&e.offsetWidth>=48)}""",[tone,scheme]),(lang,tone,scheme)
 for lang in ['ar','en','de','ckb']:
  t.select_option('#language',lang)
  for width in [390,760,1200]:
   t.set_viewport_size({'width':width,'height':860})
   assert ev("""()=>{const items=[...document.querySelectorAll('#grid b,#grid span')];
   const sizes=items.map(e=>parseFloat(getComputedStyle(e).fontSize));
   items.forEach((e,i)=>e.style.fontSize=sizes[i]*2+'px');
   const ok=[...document.querySelectorAll('#grid,.tile,.tile b')].every(e=>e.clientWidth&&e.scrollWidth<=e.clientWidth+2);
   items.forEach(e=>e.style.removeProperty('font-size'));return ok}"""),(lang,width)
 t.click('#typeDate');t.keyboard.press('Escape');t.wait_for_function("()=>document.activeElement.id==='typeDate'")
 assert not errors,errors
 print('PASS 3 calendar anchors, record boundaries, conflict, alarm retention, widget privacy and removal, draft across breakpoints, 17 languages x 3 palettes x 3 themes')
 b.close()
