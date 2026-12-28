"""Control day-cell churn with real month shapes. Every day and heading stays in reading order."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
path=Path(__file__).resolve().with_name('index.html')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    t=b.new_page(viewport={'width':393,'height':700},offline=True,timezone_id='Asia/Baghdad')
    errors=[]
    t.on('pageerror',lambda e:errors.append(type(e).__name__))
    t.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
    t.goto(path.as_uri())
    stats=t.evaluate("""()=>{
      const out={months:0,labels:0,retired:0,wrong:0,changed:0};
      $('example').click();
      for(const key of Object.keys(catalog)){
        $('language').value=key;refreshLanguage();
        const grid=$('monthGrid'),getDays=()=>Array.from(grid.children).slice(7).filter(e=>e.textContent);
        const labels=Array.from(grid.children).slice(0,7),initial=getDays().slice(0,28);
        const fixed=initial.map(el=>el.firstChild);
        for(let index=0;index<144;index++){
          const year=1996+Math.floor(index/12),month=index%12,last=new Date(year,month+1,0,12);
          monthView(last);out.months++;
          const current=getDays();
          if(current.length!==last.getDate()||grid.querySelectorAll('.chosen').length!==1||
             !current.at(-1).classList.contains('chosen')||current.some((node,i)=>node.textContent!==String(i+1))||
             $('monthTitle').textContent!==fmt(last)||grid.childElementCount>44)out.wrong++;
          if(labels.some((e,i)=>e!==grid.children[i]||!e.title))out.labels++;
          if(initial.some((e,i)=>e!==current[i]))out.retired++;
          if(fixed.some((e,i)=>e!==current[i].firstChild))out.changed++
        }
      }
      $('reset').click();
      if($('monthGrid').dataset.date.includes('2007-12-31')||$('otherDates').children.length)out.wrong++;
      return out
    }""")
    b.close()
print('Calendar identity',stats,'runtime',errors)
assert stats==dict(months=2448,labels=0,retired=0,wrong=0,changed=0) and not errors
