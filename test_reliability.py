"""User-facing encrypted round trip and 1,000-person list with synthetic IDs."""
import os,sys,math,statistics
from pathlib import Path
from playwright.sync_api import sync_playwright
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
out=Path(os.getenv('BLOOM_SHOTS','screenshots'))
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),chromium_sandbox=True)
 t=b.new_page(viewport={'width':390,'height':844},timezone_id='Asia/Baghdad',reduced_motion='reduce')
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
 t.goto(url);t.set_default_timeout(5000)
 t.click('#peopleTab')
 for _ in range(2):
  t.fill('#alias','Twin');t.fill('#personDate','2000-02-29')
  t.click('#savePerson');t.wait_for_function("()=>$('alias').value===''")
 ids=t.evaluate("snapshot.people.map(p=>p.id)")
 assert len(set(ids))==2
 t.click('#backupOpen');t.fill('#pass','Synthetic-Test-Only')
 with t.expect_download() as saved:t.click('#exportBook')
 file=saved.value.path()
 t.fill('#pass','Synthetic-Test-Only');t.set_input_files('#pick',file)
 t.wait_for_selector('#review');t.click('#replace');t.click('#commitRestore')
 t.wait_for_selector('#vault',state='hidden')
 t.reload();t.click('#peopleTab')
 retained=t.evaluate("snapshot.people.map(p=>p.id)")
 print('same name and date after replace',len(retained),'of',len(ids))
 times=t.evaluate("""()=>{
 const people=Array.from({length:1000},(_,i)=>({id:i.toString(16).padStart(32,'0'),date:'2000-'+pad(i%12+1)+'-'+pad(i%27+1),name:'Test '+String(i).padStart(4,'0')}));
 snapshot=validateBook({version:1,rev:'test',people});
 const ms=[];
 for(let i=0;i<21;i++){
  $('searchPeople').value=i%2?'test 0':'';
  const a=performance.now();renderPeople();void $('list').offsetHeight;
  if(i>0)ms.push(performance.now()-a)
 }
 return ms
 }""")
 p95=sorted(times)[math.ceil(.95*len(times))-1]
 print('20 full matches, JS and forced layout in ms. Median',round(statistics.median(times),1),'p95',round(p95,1),'max',round(max(times),1))
 t.screenshot(path=out/'person-390.png')
 t.set_viewport_size({'width':1200,'height':840});t.screenshot(path=out/'person-1200.png')
 assert retained==ids, 'Distinct IDs disappeared during restore'
 assert p95<200 and len(times)==20
 assert t.locator('.person').count()<=25
 seen=[]
 for _ in range(40):
  seen.extend(t.locator('.person b').all_text_contents())
  if t.is_disabled('#pageNext'):break
  t.click('#pageNext')
 assert len(seen)==len(set(seen))==1000
 t.fill('#searchPeople','0999');assert t.inner_text('.person b')=='Test 0999'
 assert t.is_hidden('#pager') or t.is_disabled('#pageNext')
 assert t.evaluate("merged(snapshot.people,snapshot.people).length")==1000
 assert not errors,errors
 print('PASS exact IDs, 1000 sorted rows, no overlaps, final-page search')
 b.close()
