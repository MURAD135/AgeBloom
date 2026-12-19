"""A retained panel stays fully inert, has zero layout height, and cannot steal keyboard focus."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 failures=[];cases=0
 for supports in (True,False):
  t=b.new_page(reduced_motion='reduce',timezone_id='Asia/Baghdad')
  t.on('pageerror',lambda e:failures.append(type(e).__name__))
  if not supports:t.add_init_script("delete HTMLElement.prototype.inert")
  t.goto(url)
  assert t.evaluate("""async()=>{return await writeBook([{name:'Demo',date:'2000-02-29',id:uid()}],snapshot.rev)}""")
  for w,h in [(320,580),(680,330),(820,1110),(1130,760),(1366,850)]:
   t.set_viewport_size({'width':w,'height':h})
   for lang in ('ar','ckb','en','fr'):
    t.select_option('#language',lang)
    r=t.evaluate("""supports=>{
      const issues=[];
      panel('calculator');$('example').click();const before=$('age').textContent;
      for(let i=0;i<3;i++){
       for(const id of ['people','duration','calculator']){
        panel(id);
        for(const other of ['people','calculator']){
         const el=$(other),style=getComputedStyle(el);
         if(id===other){
          if(el.hidden||el.inert||el.offsetHeight<1||style.visibility!=='visible')issues.push('hidden active');
          continue
         }
         const input=el.querySelector('input');
         input.focus({preventScroll:true});
         if(document.activeElement===input||el.offsetHeight||!el.hidden)issues.push('exposed');
         if(supports&&(!el.inert||style.contentVisibility!=='hidden'||style.display==='none'||style.visibility!=='hidden'))issues.push('lost containment');
         if(!supports&&style.display!=='none')issues.push('unsafe fallback')
        }
       }
      }
      if(!before||$('age').textContent!==before||$('birth').value!=='2000-02-29'||!snapshot.people.length)issues.push('reset');
      return [...new Set(issues)]
    }""",supports)
    cases+=1
    if r:failures.append([w,lang,supports,r])
  t.close()
 print('Panel transitions',cases*9,'issues',len(failures),failures[:3])
 b.close()
 assert cases==40 and not failures
