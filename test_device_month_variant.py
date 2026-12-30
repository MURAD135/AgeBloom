"""Exercise the device side of the 1419/12 disclosure separately from actual device data.
This synthetic 30-day month ends one day beyond both mastheads. Never ship the fixture.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

issues = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    page = browser.new_page(offline=True, reduced_motion='reduce', timezone_id='Asia/Baghdad')
    page.on('pageerror', lambda e: issues.append(type(e).__name__))
    page.on('request', lambda r: issues.append('network') if r.url.startswith('http') else None)
    page.goto(Path(__file__).with_name('index.html').resolve().as_uri())
    result = page.evaluate(r"""()=>{
      const fail=[];
      let count=0;
      const engine=lunarParts, original=new Map(monthStarts), saved=localStorage.getItem(storeKey);
      const target=new Date(1999,3,17,12), n=serial(target);
      // Extend the final month to day 30 and borrow one day from the next
      // full month. Adjacent months remain contiguous with 29 or 30 days.
      if(engine(n).join('/')!=='1420/1/1'||engine(n-1).join('/')!=='1419/12/29')throw Error('baseline');
      let back=n+29;
      while(back<n+180&&!(engine(back)[2]===1&&engine(back-1)[2]===30))back++;
      if(back>=n+180)throw Error('adjacent month');
      try{
        monthStarts.clear();
        lunarParts=i=>i===n?[1419,12,30]:i>n&&i<back?engine(i-1):engine(i);
        const key=1419*12+11;
        if(lunarStart(key+1)-lunarStart(key)!==30||iso(fromLunar(1419,12,30))!=='1999-04-17'||
           iso(fromLunar(1420,1,1))!=='1999-04-18'||lunarParts(back-1)[2]!==29)throw Error('fixture');
        for(const code of Object.keys(catalog)){
          $('language').value=code;refreshLanguage();
          $('birth').value='1999-01-31';calculate(false);
          const age=$('age').textContent, mark=copy.estimate+' · ';
          $('hijriOpen').click();
          for(const [id,value]of [['hDay',30],['hMonth',12],['hYear',1419]]){
            $(id).value=value;$(id).dispatchEvent(new Event('input',{bubbles:true}));
          }
          const displayed=translated(target,'islamic-umalqura');
          if(!displayed.startsWith(mark)||!$('lunarDialog').open||$('useHijri').disabled||
             $('converted').textContent!==fmt(target)+' · '+displayed||$('converted').textContent===copy.shortLunarMonth||
             $('birth').value!=='1999-01-31'||$('age').textContent!==age||localStorage.getItem(storeKey)!==saved)fail.push([code,'preview']);
          $('useHijri').click();
          if($('birth').value!=='1999-04-17'||$('lunarDialog').open||
             !$('lunarAge').textContent.startsWith(mark)||$('age').textContent!==phrase(calendar(target,new Date()))||
             translated(localDay(n+1),'islamic-umalqura').startsWith(mark)||localStorage.getItem(storeKey)!==saved)fail.push([code,'apply']);
          count++;
        }
      } finally {
        lunarParts=engine;monthStarts.clear();
        for(const [id,v]of original)monthStarts.set(id,v);
      }
      return {count,fail,restored:engine(n).join('/')==='1420/1/1'&&lunarParts===engine&&
        monthStarts.size===original.size&&Array.from(original).every(([k,v])=>monthStarts.get(k)===v)};
    }""")
    browser.close()
print('Synthetic 30-day month', result['count'], 'languages, issues', len(result['fail']), issues[:1])
assert result == {'count':17, 'fail':[], 'restored':True} and not issues
