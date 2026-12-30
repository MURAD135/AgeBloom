"""Check the two published Fridays and the boundary inferred from them.
Keep the engine's conversion, require explicit consent and never infer a birth date.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    page = browser.new_page(offline=True, timezone_id='Asia/Baghdad', reduced_motion='reduce',
                            viewport={'width': 360, 'height': 770})
    page.on('pageerror', lambda e: errors.append(type(e).__name__))
    page.on('request', lambda r: errors.append('network') if r.url.startswith('http') else None)
    page.goto(Path(__file__).with_name('index.html').resolve().as_uri())
    summary = page.evaluate(r"""()=>{
      const out={languages:0, dates:0, previews:0, short:0, protected:0, fallback:0, used:0, failures:[]};
      const expect=(v,key)=>{if(v)out[key]++;else out.failures.push(lang+' '+key)};
      const saved=localStorage.getItem(storeKey), engine=lunarParts;
      const use=$('useHijri'), status=$('converted'), dialog=$('lunarDialog');
      const system='islamic-umalqura';
      const at=s=>new Date(s+'T12:00');
      for(const code of Object.keys(catalog)){
        $('language').value=code;refreshLanguage();
        const mark=copy.estimate+' · ';
        // Original mastheads give 23 and 30. Chromium's table gives 22 and 29.
        // Both printed dates imply March 18 as the first day.
        for(const [isoDay,approx,expected] of [
          ['1999-03-17',false],['1999-03-18',true],['1999-03-19',true],
          ['1999-04-09',true,22],['1999-04-16',true,29],['1999-04-17',false]
        ]){
          const civilDate=at(isoDay), parts=lunarParts(serial(civilDate));
          $('birth').value=isoDay;calculate(true);
          expect(iso(fromLunar(...parts))===isoDay&&(!expected||parts.join('/')==='1419/12/'+expected)&&
            translated(civilDate,system).startsWith(mark)===approx&&
            $('dates').children[1].lastElementChild.textContent.startsWith(mark)===approx&&
            $('lunarAge').textContent.startsWith(mark)===approx&&
            $('age').textContent===phrase(calendar(civilDate,new Date()))&&
            (isoDay!=='1999-04-16'||calendar(civilDate,at('2026-12-30')).join('/')==='27/8/14'),'dates');
        }
        for(const alphabet of ['0123456789','٠١٢٣٤٥٦٧٨٩','۰۱۲۳۴۵۶۷۸۹']){
          const digits=n=>String(n).replace(/\d/g,c=>alphabet[+c]);
          function enter(d){
            for(const [id,v]of [['hDay',d],['hMonth',12],['hYear',1419]]){
              $(id).value=digits(v);
              $(id).dispatchEvent(new Event('input',{bubbles:true}));
            }
          }
          $('birth').value='1999-01-31';calculate(false);
          const age=$('age').textContent;
          const untouched=()=>$('birth').value==='1999-01-31'&&$('age').textContent===age&&localStorage.getItem(storeKey)===saved;
          $('hijriOpen').click();
          for(const [d,isoDay]of [[23,'1999-04-10'],[29,'1999-04-16']]){
            enter(d);
            const civilDate=at(isoDay);
            expect(dialog.open&&!use.disabled&&status.textContent===fmt(civilDate)+' · '+translated(civilDate,system)&&
              status.textContent.includes(mark)&&previewLunar()===isoDay&&untouched(),'previews');
          }
          enter(30);use.click();
          expect(use.disabled&&dialog.open&&status.textContent===copy.shortLunarMonth&&
            status.getAttribute('role')==='status'&&use.getAttribute('aria-describedby').includes('converted')&&
            ['hDay','hMonth','hYear'].every((id,i)=>$(id).value===digits([30,12,1419][i]))&&untouched(),'short');
          // Even with cached month boundaries, an inconsistent engine is no authority.
          for(const alternative of [()=>{throw Error('missing')},()=>[1419,12,1]]){
            try{
              lunarParts=alternative;
              enter(30);
              expect(use.disabled&&status.textContent===copy.lunarInvalid&&untouched(),'fallback');
            }finally{lunarParts=engine}
          }
          enter(30);dialog.querySelector('[data-close]').click();
          expect(!dialog.open&&untouched(),'protected');
          $('hijriOpen').click();
          const clear=use.disabled&&!status.textContent&&['hDay','hMonth','hYear'].every(id=>!$(id).value);
          enter(29);use.click();
          expect(clear&&!dialog.open&&$('birth').value==='1999-04-16'&&localStorage.getItem(storeKey)===saved&&
            $('age').textContent===phrase(calendar(at('1999-04-16'),new Date())),'used');
        }
        out.languages++;
      }
      return out;
    }""")
    browser.close()
failures = summary.pop('failures')
print('Published month', summary, 'failed', len(failures), failures[:3], 'runtime', errors[:1])
assert not failures and not errors
assert summary == dict(languages=17, dates=102, previews=102, short=51, protected=51, fallback=102, used=51)
