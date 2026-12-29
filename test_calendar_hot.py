"""Keep the calendar's reading order, controls and text identities stable on hot switches."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    p=b.new_page(offline=True,timezone_id='Asia/Baghdad',viewport=dict(width=393,height=790))
    errors=[]
    p.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
    p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.clock.set_fixed_time('2026-12-29T12:30:00+03:00')
    p.goto(Path(__file__).resolve().with_name('index.html').as_uri())
    summary=p.evaluate("""()=>{
      const modes=['today','next','birth'],click=k=>document.querySelector('[data-which='+k+']').click();
      $('example').click();
      const record={visits:0,wrong:0,textChurn:0,attributes:0,reformat:0,period:0};
      for(const language of Object.keys(catalog)){
       $('language').value=language;refreshLanguage();
       const expected={};
       for(const k of modes){
        click(k);
        expected[k]=[$('monthTitle').textContent,...Array.from($('dates').children,e=>e.lastElementChild.textContent)]
       }
       const el=Array.from(document.querySelectorAll('#monthTitle,#dates span,#otherDates span,#otherDates h3'));
       const text=el.map(e=>e.firstChild),watch=new MutationObserver(()=>{});
       for(const button of document.querySelectorAll('[data-which]'))watch.observe(button,{attributes:true,attributeOldValue:true});
       const format=fmt,cal=calendar;
       fmt=d=>{record.reformat++;return format(d)};
       calendar=(a,z)=>{record.period++;return cal(a,z)};
       try{
        for(let i=0;i<10;i++)for(const k of modes){
         click(k);record.visits++;
         const v=[$('monthTitle').textContent,...Array.from($('dates').children,e=>e.lastElementChild.textContent)];
         if(expected[k].join('|')!==v.join('|')||$('dates').getAttribute('aria-live')!=='polite'||
            !document.querySelector('[data-which='+k+']').matches('[aria-pressed=true]')||
            document.querySelectorAll('[data-which][aria-pressed=true]').length!==1)record.wrong++;
         if(el.length!==15||el.some((e,i)=>!e.isConnected||!text[i]||text[i]!==e.firstChild))record.textChurn++;
         for(const a of watch.takeRecords())if(a.oldValue===a.target.getAttribute(a.attributeName))record.attributes++
        }
       }finally{fmt=format;calendar=cal;watch.disconnect()}
      }
      $('reset').click();
      record.clear=!!(!birth&&which==='today'&&!$('otherDates').children.length&&!$('age').textContent&&!JSON.stringify(displayedDates).includes('2000-02-29'));
      return record
    }""")
    b.close()
print('Calendar hot path',summary,'runtime',errors)
assert not errors and summary==dict(visits=510,wrong=0,textChurn=0,attributes=0,reformat=0,period=0,clear=True)
