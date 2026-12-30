"""A short historical month must not silently change an input or blame a well-formed year.
Use the device's table, not an exception list, and keep an ordinary invalid-date message otherwise.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

url = Path(__file__).with_name('index.html').resolve().as_uri()
errors=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    p=b.new_page(offline=True,timezone_id="Asia/Baghdad",viewport={'width':360,'height':770},reduced_motion='reduce')
    p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
    p.goto(url)
    summary=p.evaluate(r"""()=>{
      const out={languages:0,short:0,standard:0,accepted:0,safety:0,authority:0,fail:[]};
      const expect=(v,k)=>{if(v)out[k]++;else out.fail.push(lang+':'+k)};
      const prev=localStorage.getItem(storeKey), original=lunarParts;
      const status=$('converted'), use=$('useHijri');
      function check(y,m,d,script=0){
        const alphabet=['0123456789','٠١٢٣٤٥٦٧٨٩','۰۱۲۳۴۵۶۷۸۹'][script];
        for(const [id,v] of [['hDay',d],['hMonth',m],['hYear',y]]){
          $(id).value=String(v).replace(/\d/g,c=>alphabet[Number(c)]);
          $(id).dispatchEvent(new Event('input',{bubbles:true}));
        }
      }
      for(const code of Object.keys(catalog)){
        $('language').value=code;refreshLanguage();
        $('birth').value='1999-01-31';calculate(false);
        const baseline=$('age').textContent;
        const untouched=()=>$('birth').value==='1999-01-31'&&$('age').textContent===baseline&&localStorage.getItem(storeKey)===prev;
        $('hijriOpen').click();
        const msg=copy.shortLunarMonth||'';
        expect($('lunarDialog').open && use.disabled && !status.textContent && untouched(),'safety');
        for(const [y,m]of [[1356,1],[1360,7],[1411,12]]){
          for(const script of [0,1,2]){
            check(y,m,30,script);
            expect(msg.length>32&&msg.includes('29')&&msg.includes('30')&&msg.includes(copy.type)&&use.disabled&&status.textContent===msg&&
              status.getAttribute('role')==='status'&&use.getAttribute('aria-describedby').includes('converted')&&
              $('lunarCheck').textContent===copy.lunarCheck&&untouched(),'short');
            use.click();
            expect($('lunarDialog').open&&untouched(),'safety');
            check(y,m,29,script);
            const civilDay={1356:'1937-04-11',1360:'1941-08-23',1411:'1991-07-12'}[y];
            expect(!use.disabled&&status.textContent===fmt(new Date(civilDay+'T12:00'))+' · '+translated(new Date(civilDay+'T12:00'),'islamic-umalqura')&&
              status.textContent.includes(copy.estimate)&&status.textContent!==msg&&untouched(),'accepted');
          }
        }
        for(const [y,m,d]of [[1355,12,30],[1360,0,30],[1360,13,30],[1360,7,31],[1360,7,0],[1412,2,30],[1444,1,30],[1501,1,30],['13A0',7,30]]){
          check(y,m,d);expect(use.disabled&&status.textContent===copy.lunarInvalid&&untouched(),'standard')
        }
        check(1360,8,30);
        expect(!use.disabled&&status.textContent.includes(copy.estimate)&&untouched(),'accepted');
        check(1360,7,30);
        $('hYear').value='136';$('hYear').dispatchEvent(new Event('input',{bubbles:true}));
        expect(use.disabled&&!status.textContent&&untouched(),'safety');
        // A renderer lacking calendar support or returning inconsistent parts
        // must not show an invented month length, even if a start was cached.
        try{
          lunarParts=()=>{throw Error('unavailable')};
          check(1360,7,30);
          expect(use.disabled&&status.textContent===copy.lunarInvalid&&untouched(),'authority');
        }finally{lunarParts=original}
        check(1360,7,30);$('lunarDialog').querySelector('[data-close]').click();
        expect(!$('lunarDialog').open&&untouched(),'safety');
        out.languages++;
      }
      return out
    }""")
    b.close()
failures=summary.pop('fail')
print('Historical day 30',summary,'failed',len(failures),failures[:3],'runtime',errors[:1])
assert not failures and not errors
assert summary==dict(languages=17,short=153,standard=153,accepted=170,safety=204,authority=17)
