"""An explicitly verified empty legacy copy is distinct from a failed or absent read."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
url='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    p=browser.new_page(offline=True,viewport={'width':375,'height':720})
    errors=[]
    p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
    p.goto(url)
    result=p.evaluate("""()=>{
     const p={id:uid(),name:'Test',date:'2000-02-29'},q={...p,name:'Updated'},
        book={version:1,rev:uid(),people:[p]},next={...book,rev:uid(),people:[q]},
        empty={version:1,rev:book.rev,people:[]},raw=JSON.stringify(empty),
        expect={},save=Storage.prototype.setItem,read=Storage.prototype.getItem;
     legacyCache=true;compatibilityWarning=true;legacyAnchor='';
     let writes=0;
     Storage.prototype.setItem=function(k,v){if(k===storeKey)writes++;return save.call(this,k,v)};
     const eligible=()=>planLegacy(book,next,false)?.previous;
     try{
       save.call(localStorage,storeKey,raw);
       const check=planLegacy(book,next,false);
       expect.empty=check?.previous===raw&&!check.basis&&!check.unresolved;
       expect.readOnly=localStorage.getItem(storeKey)===raw&&writes===0;
       expect.replace=!planLegacy(book,next,true)?.previous;
       for(const [k,v]of [['truncated',raw.slice(0,-1)],['other',JSON.stringify({...empty,rev:uid()})],
           ['field',JSON.stringify({...empty,added:1})],['shape',JSON.stringify({...empty,people:null})],
           ['extraBytes',raw+' '],['null','null'],['missingRev',JSON.stringify({version:1,people:[]})]]){
        save.call(localStorage,storeKey,v);
        const plan=planLegacy(book,next,false);
        expect[k]=!plan?.previous&&!plan?.basis&&!plan?.unresolved&&read.call(localStorage,storeKey)===v
       }
       localStorage.removeItem(storeKey);
       expect.absent=planLegacy(book,next,false)===null;
       Storage.prototype.getItem=function(){throw new DOMException('test','SecurityError')};
       expect.unavailable=planLegacy(book,next,false)===null&&writes===0;
       legacyCache=false;expect.noLegacy=eligible()===undefined
     }finally{Storage.prototype.setItem=save;Storage.prototype.getItem=read}
     return expect
    }""")
    browser.close()
failed=[k for k,v in result.items() if v is not True]
print('Empty, missing and unreadable legacy states',len(result),'failed',failed,errors)
assert len(result)==13 and not failed and not errors
