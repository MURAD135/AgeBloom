"""Extra privacy, storage and adaptive UI checks. Scratch profile only."""
import os,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(os.getenv('BLOOM_SHOTS','screenshots'))
out.mkdir(parents=True,exist_ok=True)
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'])
 t=b.new_page(viewport={'width':800,'height':1200},timezone_id='Asia/Baghdad',reduced_motion='reduce')
 t.set_default_timeout(5000);errors=[]
 t.on("pageerror",lambda e:errors.append(str(e)))
 t.on("request",lambda r:errors.append('network') if r.url.startswith('http') else None)
 t.goto(url);ev=t.evaluate
 assert ev('iso(fromLunar(1446,9,1))')=='2025-03-01'
 assert ev('iso(fromLunar(1445,9,1))')=='2024-03-11'
 assert ev('iso(fromLunar(1446,10,1))')=='2025-03-30'
 assert ev('iso(fromLunar(1447,1,1))')=='2025-06-26'
 assert ev('lunarPeriod(fromLunar(1445,9,30),fromLunar(1446,9,29))')==[1,0,0]
 assert ev('lunarPeriod(fromLunar(1446,9,1),fromLunar(1446,10,1))')==[0,1,0]
 for y,m,d in [(1349,1,1),(1501,1,1),(1446,9,30),(1446,13,1),(1446,0,12)]:
  assert ev("v=>{try{fromLunar(...v);return false}catch{return true}}",[y,m,d])
 assert ev("""()=>{for(let k=1356*12;k<1501*12;k++){
  const n=lunarStart(k+1)-lunarStart(k);
  if(n!==29&&n!==30)return false;
  for(const d of [1,n])if(serial(fromLunar(Math.floor(k/12),k%12+1,d))!==lunarStart(k)+d-1)return false;
 }return true}""")
 t.click('#hijriOpen')
 for field,v in [('hDay','٣٠'),('hMonth','٩'),('hYear','١٤٤٦')]:t.fill('#'+field,v)
 assert t.is_disabled('#useHijri')
 t.fill('#hDay','١');assert '2025' in t.inner_text('#converted')
 t.click('#useHijri');assert t.input_value('#birth')=='2025-03-01'
 assert t.inner_text('#lunarAge') and 'غير متاح' not in t.inner_text('#lunarAge')
 t.click('#example');t.click('[data-years="40"]')
 t.click('#goTimeline');t.locator('#timeline button').filter(has_text='★').click()
 assert t.input_value('#target')=='2040-02-29'
 t.click('#makeCard');assert not t.is_checked('#withDate') and not t.is_checked('#withName')
 first=ev("canvas.toDataURL().length");assert first>30000
 t.check('#withName');t.fill('#cardName','Demo');t.check('#withDate')
 assert first!=ev("canvas.toDataURL().length")
 t.keyboard.press('Escape');t.wait_for_function("()=>$('cardName').value===''")
 t.click('#makeCard')
 with t.expect_download() as dl:t.click('#download')
 assert dl.value.path().read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
 t.keyboard.press('Escape')
 t.click('#paletteOpen');t.click('[data-palette="sea"]');t.select_option('#scheme','dark')
 t.keyboard.press('Escape');t.reload()
 assert ev("document.documentElement.dataset.tone==='sea'&&document.documentElement.classList.contains('dark')")
 t.click('#peopleTab')
 t.fill('#alias','Sample');t.fill('#personDate','1996-02-29');t.click('#savePerson')
 t.wait_for_selector('.person')
 t.click('#backupOpen')
 password='fictional synthetic phrase'
 t.fill('#pass',password)
 with t.expect_download() as dl:t.click('#exportBook')
 buf=dl.value.path().read_bytes();assert b'Sample' not in buf and b'1996' not in buf
 t.keyboard.press('Escape');t.click('.person button:nth-child(3)');t.click('#erase')
 t.wait_for_function('()=>snapshot.people.length===0')
 t.click('#backupOpen')
 def attempt(data,pw,valid):
  t.fill('#pass',pw)
  t.set_input_files('#pick',{'name':'data.abloom','mimeType':'application/octet-stream','buffer':data})
  if valid:t.wait_for_selector('#review')
  else:
   t.wait_for_function("()=>$('vaultStatus').textContent.length>0")
   assert not t.is_visible('#review') and ev('snapshot.people.length')==0
 attempt(buf,password+'!',False)
 attempt(buf[:-2],password,False)
 attempt(buf.replace(b'/1',b'/2',1),password,False)
 attempt(buf,password,True);t.click('#replace');t.keyboard.press('Escape')
 assert ev('snapshot.people.length')==0
 t.click('#backupOpen');attempt(buf,password,True);t.click('#replace');t.click('#commitRestore')
 t.wait_for_selector('.person');assert t.inner_text('.person b')=='Sample'
 t.click('#backupOpen');attempt(buf,password,True);t.click('#merge');t.click('#commitRestore')
 t.wait_for_selector('#vault',state='hidden');assert ev('snapshot.people.length')==1
 assert ev("""async ()=>{
  const prior=localStorage.getItem(storeKey),original=Storage.prototype.setItem;
  try{
   Storage.prototype.setItem=()=>{throw new Error('blocked')};
   return !await writeBook([],snapshot.rev)&&localStorage.getItem(storeKey)===prior;
  }finally{Storage.prototype.setItem=original}
 }""")
 t.reload();t.click('#peopleTab');assert t.inner_text('.person b')=='Sample'
 t.click('#single');t.click('#example')
 issues=[]
 for lang in ev('Object.keys(catalog)'):
  t.select_option('#language',lang)
  for width,height in [(800,1200),(1280,800),(600,820),(1024,768),(320,720)]:
   t.set_viewport_size({'width':width,'height':height})
   r=ev("""()=>{
    const overflow=()=>Array.from(document.querySelectorAll('html,button,input,select,dialog,section,.tile b')).filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+2).map(el=>el.id||el.tagName);
    const issues=[];mode(false);window.scrollTo(0,0);
    if(($('readingPane').offsetLeft!==$('inputPane').offsetLeft)!==(innerWidth>=760))issues.push('pane');
    if($('birth').value!=='2000-02-29')issues.push('value');
    for(const id of ['lunarDialog','cardBox','palette','vault']){
      $(id).showModal();issues.push(...overflow());$(id).close();
    }
    panel('people');issues.push(...overflow());mode(false);
    return issues;
   }""")
   if r:issues.append([width,lang,r[:5]])
   if lang in ('ar','en','de') and width in (800,1280):t.screenshot(path=out/f'tablet-{width}-{lang}.png')
 print('85 viewport transitions',issues[:12],errors[:3])
 assert not issues and not errors
 print('PASS 3480 month edges, lunar input & age, goal, card, encrypted export/restore, cancellation, corruption, future version, storage failure, resizing')
 b.close()
