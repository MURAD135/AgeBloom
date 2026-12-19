"""Offline, synthetic-only functional and layout tests for the delivered file."""
import os,sys,math
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(os.getenv('BLOOM_SHOTS','screenshots'))
out.mkdir(exist_ok=True,parents=True)
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'])
 ctx=browser.new_context(timezone_id='Europe/Berlin',locale='ja-JP',reduced_motion='reduce')
 t=ctx.new_page()
 errors=[]
 ctx.on("request",lambda r:errors.append('network') if r.url.startswith('http') else None)
 t.on("pageerror",lambda e:errors.append(str(e)))
 t.set_default_timeout(3000)
 t.goto(url)
 ev=t.evaluate
 assert ev("chooseLanguage('system')")== 'ar'
 t.click('#durationTab')
 for a,b,days in [('2026-03-28','2026-03-30',2),('2026-10-24','2026-10-26',2),('2050-01-01','2050-01-01',0),('2024-01-31','2024-03-01',30),('2041-01-01','2040-01-01',366)]:
  t.fill('#fromDay',a);t.fill('#toDay',b)
  for inc in [False,True,False]:
   t.set_checked('#inclusive',inc)
   assert t.inner_text('#spanDays').endswith(str(days+int(inc)))
  t.click('#swap')
  assert t.input_value('#fromDay')==b and t.inner_text('#spanDays').endswith(str(days))
 assert ev('localStorage.getItem(storeKey)===null')
 t.click('#peopleTab')
 t.fill('#alias','Example');t.fill('#personDate','2000-02-29');t.click('#savePerson')
 t.wait_for_selector('.person')
 t.reload();t.click('#peopleTab');assert t.inner_text('.person b')=='Example'
 t.click('.person button:nth-child(3)');t.click('#keep')
 assert t.inner_text('.person b')=='Example'
 t.click('.person button:nth-child(2)');t.fill('#alias','Beta')
 other=ctx.new_page();other.goto(url)
 assert other.evaluate("writeBook([...snapshot.people,{id:uid(),date:'1999-04-10',name:'Alpha'}],snapshot.rev)")
 t.click('#savePerson');t.wait_for_function("()=>!!$('notice').textContent")
 assert ev('JSON.parse(localStorage.getItem(storeKey)).people.length')==2
 other.close();t.reload();t.click('#peopleTab')
 t.fill('#searchPeople','exam');t.click('.person button:nth-child(2)');t.fill('#alias','Gamma');t.click('#savePerson')
 t.wait_for_function("()=>snapshot.people.some(p=>p.name==='Gamma')")
 t.fill('#searchPeople','Gamma');t.click('.person button:nth-child(3)');t.click('#erase')
 t.wait_for_function('()=>snapshot.people.length===1')
 t.click('#single');t.click('#example');t.click('#reset')
 assert ev('snapshot.people.length')==1
 ev("localStorage.setItem(storeKey,'bad')")
 t.reload();t.click('#peopleTab');assert t.is_disabled('#savePerson') and ev('localStorage.getItem(storeKey)')=='bad'
 ev('localStorage.removeItem(storeKey)');t.reload()
 t.select_option('#language','pl');t.reload();assert ev("lang==='pl'")
 langs=ev('Object.keys(catalog)')
 assert len(langs) in [11,17]
 assert ev("Object.values(catalog).every(c=>Object.keys(catalog.ar).every(k=>c[k]?.trim()))")
 issues=[];timings=[]
 for w in [320,360,390,415,620,820]:
  t.set_viewport_size({'width':w,'height':840})
  for lang in langs:
   for dark in [False,True]:
    result=ev("""([code,night])=>{
     const errors=[],start=performance.now();dark(night);
     $('language').value=code;refreshLanguage();
     const test=state=>{
       for(const el of document.querySelectorAll('html,button,input,select,.tile b,section,header,dialog,.brand span')){
         if(el.clientWidth>0 && el.scrollWidth>el.clientWidth+2)errors.push([state,el.id||el.tagName,el.scrollWidth,el.clientWidth]);
       }
       if(document.body.innerText.includes('undefined')||document.body.innerText.includes('NaN'))errors.push('text');
     };
     mode(false);$('birth').value='2000-02-29';calculate(false);test('age');
     if($('dates').children.length!==4||$('dates').innerText.includes(' BC'))errors.push('calendar');
     $('aboutOpen').click();test('about');$('about').close();
     mode(true);$('other').value='2004-03-01';calculate(false);test('compare');
     panel('people');test('people');panel('duration');test('duration');
     mode(false);return [errors,performance.now()-start];
    }""",[lang,dark])
    if result[0]:issues.append((w,lang,dark,result[0][:3]))
    timings.append(result[1])
    if w==360 and not dark:
     t.screenshot(path=out/(lang+'-home.png'))
 print('Cases',len(timings),'p95 ms',sorted(timings)[math.ceil(.95*len(timings))-1],'layout',len(issues),issues[:12], 'errors',errors[:4])
 assert not issues and not errors and sorted(timings)[math.ceil(.95*len(timings))-1]<200
 print('PASS storage, conflict, deletion, corruption, DST, durations, languages, layout')
 browser.close()

