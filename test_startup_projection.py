"""Observe the packaged page before the private port binds and after the authoritative settings arrive."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
url='https://appassets.androidplatform.net/'
checks=[];errors=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for code,theme,tone in [('ar','light','leaf'),('en','dark','iris'),('ckb','dark','sea'),('fr','light','iris')]:
        t=b.new_page(offline=True,viewport={'width':360,'height':680},color_scheme='light')
        t.on('pageerror',lambda e:errors.append(type(e).__name__))
        t.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
        t.add_init_script("""{
          window.calls={language:0,theme:0,tone:0,people:0,attrs:0};
          const read=Storage.prototype.getItem;
          Storage.prototype.getItem=function(k){
           for(const p of ['language','theme','tone','people'])if(k==='agebloom.'+p||p==='people'&&k==='agebloom.people.v1')calls[p]++;
           return read.call(this,k)
          };
          localStorage.setItem('agebloom.people.v1',JSON.stringify({version:1,rev:'',people:[]}));
          const change=Element.prototype.setAttribute;
          Element.prototype.setAttribute=function(k,v){
            if(this.matches('[data-palette]')&&(k==='aria-label'||k==='aria-pressed'))calls.attrs++;
            return change.call(this,k,v)
          }
        }""")
        t.goto(url)
        result=t.evaluate("""async([language,theme,tone])=>{
         const warmed={...calls};
         const before=!bookReady&&$('theme').disabled&&$('language').disabled&&$('peopleTab').disabled;
         const port=new MessageChannel();
         const signal=new Promise(resolve=>{
          port.port1.onmessage=e=>{
           const m=JSON.parse(e.data);
           if(m.type==='readBook')port.port1.postMessage(JSON.stringify({type:'book',payload:{book:{version:1,rev:'',people:[]},options:{language,theme,tone}}}));
           if(m.type==='status')resolve(m.payload)
          }
         });
         dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[port.port2]}));
         const response=await signal;
         const after=bookReady&&!compatibilityWarning&&lang===language&&$('language').value===language&&
            $('scheme').value===theme&&document.documentElement.dataset.tone===tone&&document.documentElement.classList.contains('dark')===(theme==='dark')&&
            document.querySelector('[data-palette][aria-pressed=true]').dataset.palette===tone&&
            [...document.querySelectorAll('[data-palette]')].every(e=>e.getAttribute('aria-label')===copy.color+' '+e.textContent)&&
            !$('theme').disabled&&!$('language').disabled&&!$('peopleTab').disabled&&response.language===language&&response.theme===theme;
         const complete={...calls};
         $('theme').click();
         const switched=document.documentElement.classList.contains('dark')===(theme==='light')&&$('scheme').value!==theme;
         return {before,after,switched,warmed,complete}
        }""",[code,theme,tone])
        checks.append(result)
        print(code,result)
        t.close()
    b.close()
assert len(checks)==4 and all(row['before'] and row['after'] and row['switched'] for row in checks) and not errors
assert all(row['warmed']==dict(language=1,theme=1,tone=1,people=0,attrs=6) for row in checks)
assert all(row['complete']['people']==1 and row['complete']['attrs']<=12 for row in checks)
assert checks[0]['complete']['attrs']==6
