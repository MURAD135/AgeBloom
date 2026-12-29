"""Exercise the civil boundary independently from WebView's lunar formatter.
September 2057 follows the announced Hong Kong calendar convention, not an observation.
See https://www.hko.gov.hk/en/gts/time/conversion.htm and its uncertainty notice.
"""
from datetime import date,timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

# Construct the changed interval using civil-day addition, not any app conversion.
first=date(2057,9,28)
sample=[[(first+timedelta(days=k)).isoformat(),2057,9,False,k+1] for k in range(30)]
sample.insert(0,[(first-timedelta(days=1)).isoformat(),2057,8,False,29])
sample.append([(first+timedelta(days=30)).isoformat(),2057,10,False,1])
totals=[];errors=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for zone in ('Asia/Baghdad','Asia/Hong_Kong','Pacific/Kiritimati','America/Los_Angeles'):
        page=b.new_page(timezone_id=zone,offline=True,viewport={'width':360,'height':640},reduced_motion='reduce')
        page.clock.set_fixed_time('2026-12-29T09:30:00Z')
        page.on('pageerror',lambda e:errors.append(type(e).__name__))
        page.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
        page.goto(Path(__file__).resolve().with_name('index.html').as_uri())
        r=page.evaluate("""sample=>{
         const df=dateFormatter('chinese','en-US',true), summary={mismatch:0,labels:0,bounds:0,stored:0,visits:0};
         for(const [isoDay,...parts] of sample){
          const d=new Date(isoDay+'T12:00');
          if(iso(d)!==isoDay||JSON.stringify(chineseParts(d,df))!==JSON.stringify(parts))summary.mismatch++
         }
         const marker=()=>typeof copy.estimate==='string'&&copy.estimate.length>0;
         for(const key of Object.keys(catalog)){
          $('language').value=key;refreshLanguage();summary.visits++;
          for(const [day,expected] of [['2057-09-27',false],['2057-09-28',true],['2057-10-27',true],['2057-10-28',false],['2089-09-04',true],['2097-08-07',true],['2000-02-29',false]]){
           const d=new Date(day+'T12:00'),val=translated(d,'chinese');
           if(!marker()||val.startsWith(copy.estimate+' · ')!==expected||val===copy.unavailable)summary.labels++;
           if(translated(d,'gregory').startsWith(copy.estimate+' · '))summary.labels++
          }
          const historical=fromLunar(1360,9,1);
          for(const [y,m,t] of [[1356,1,true],[1360,9,true],[1411,12,true],[1412,1,false],[1446,9,false]]){
           const d=fromLunar(y,m,1),v=translated(d,'islamic-umalqura');
           if(!marker()||v.startsWith(copy.estimate+' · ')!==t||lunarParts(serial(d)).join('/')!==[y,m,1].join('/'))summary.bounds++
          }
          $('birth').value=iso(historical);calculate(true);
          if(!marker()||!$('lunarAge').textContent.startsWith(copy.estimate+' · ')||
             !$('dates').children[1].lastElementChild.textContent.startsWith(copy.estimate+' · '))summary.labels++;
          $('hYear').value='1360';$('hMonth').value='9';$('hDay').value='1';
          if(previewLunar()!==iso(historical)||!$('converted').textContent.includes(copy.estimate+' · ')||
             $('birth').value!==iso(historical)||$('age').textContent!==phrase(calendar(historical,new Date())))summary.stored++;
          $('example').click();
          if($('lunarAge').textContent.includes(copy.estimate+' · '))summary.labels++;
          $('reset').click()
         }
         if(localStorage.getItem(storeKey)!==null)summary.stored++;
         return summary
        }""",sample)
        print('Civil boundary and attributed estimates',zone,r)
        totals.append(r)
        page.close()
    b.close()
assert len(totals)==4 and all(v==dict(mismatch=0,labels=0,bounds=0,stored=0,visits=17) for v in totals) and not errors
