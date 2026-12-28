"""Synthetic Android channel, real Web Crypto. No files, contents, or keys in the output."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

url='https://appassets.androidplatform.net/'
page_path=Path(__file__).resolve().with_name('index.html')
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    page=browser.new_page(offline=True,timezone_id='Asia/Baghdad',viewport={'width':360,'height':740})
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    def serve(r):
        if r.request.url==url and r.request.resource_type=='document':
            r.fulfill(path=page_path,content_type='text/html; charset=utf-8')
        else:
            errors.append('unexpected request')
            r.abort()
    page.route('**/*',serve)
    page.goto(url)
    result=page.evaluate("""async()=>{
        const ok={},pause=()=>new Promise(r=>setTimeout(r,35)),testKey=uid(),events=[];
        const hide=value=>{
          if(value)Object.defineProperty(document,'hidden',{configurable:true,value:true});
          else delete document.hidden;
          document.dispatchEvent(new Event('visibilitychange'))
        };
        const book={version:1,rev:uid(),people:Array.from({length:1000},(_,i)=>({
          name:'Local '+i,date:'2004-02-29',id:i.toString(16).padStart(32,'0')
        }))};
        const before=JSON.stringify(book);
        nativePort={postMessage:s=>events.push(JSON.parse(s))};
        readyBook({book,options:{}});$('peopleTab').click();
        $('alias').value='Unrelated edit';
        const open=()=>{if(!$('vault').open)$('backupOpen').click();$('pass').value=testKey};
        const close=async()=>{$('vault').close();await pause()};
        open();hide(true);
        ok.noDraft=!$('pass').value&&!currentDocument&&!reviewData&&!pendingRestore;
        hide(false);await close();
        const incoming={...book,rev:uid(),people:book.people.map((p,i)=>({...p,name:'Remote '+i}))};
        const original=crypto.subtle.importKey,encrypt=crypto.subtle.encrypt,decrypt=crypto.subtle.decrypt;
        const secrets=[],plain=[];
        crypto.subtle.importKey=function(...args){if(args[0]==='raw')secrets.push(args[1]);return original.apply(this,args)};
        crypto.subtle.encrypt=function(...args){plain.push(args[2]);return encrypt.apply(this,args)};
        crypto.subtle.decrypt=async function(...args){const v=await decrypt.apply(this,args);plain.push(new Uint8Array(v));return v};
        const bytes=await pack(incoming,testKey);
        open();$('importBook').click();await pause();
        const ask=events.filter(x=>x.type==='open').at(-1);
        ok.picker=!!ask&&!!currentDocument&&!$('pass').value&&!JSON.stringify(events).includes(testKey);
        hide(true);hide(false);
        documentResult({type:'data',request:ask.request,kind:'open',payload:to64(bytes)});
        for(let i=0;i<160&&!reviewData&&!$('vaultStatus').textContent;i++)await pause();
        ok.preview=!!reviewData&&reviewData.records.length===1000&&!currentDocument&&!$('pass').value;
        ok.erasure=secrets.length>=2&&plain.length>=2&&[...secrets,...plain].every(v=>v.byteLength>0&&v.every(n=>n===0));
        crypto.subtle.importKey=original;crypto.subtle.encrypt=encrypt;crypto.subtle.decrypt=decrypt;
        const paged=!!$('namesNext')&&!!$('conflictListNext');
        for(const key of ['names','conflictList']){
          const list=$(key),seen=new Set();
          let fit=paged&&list.children.length===25,focus=fit;
          if(fit){
            for(let i=0;i<40;i++){
              if(i){$(key+'Next').click();focus=focus&&document.activeElement===list}
              if(list.children.length!==25||list.scrollWidth>list.clientWidth+1)fit=false;
              for(const row of list.children)seen.add(row.textContent);
            }
            fit=fit&&seen.size===1000&&$(key+'Next').disabled&&list.lastElementChild.textContent.includes('Remote 999');
            $(key+'Prev').click();
            fit=fit&&list.firstElementChild.textContent.includes('Remote 950');
          }
          ok[key]=fit&&focus
        }
        $('replace').click();
        ok.beforeHide=!!pendingRestore&&!$('restoreCheck').hidden;
        hide(true);hide(false);
        ok.retired=!reviewData&&!pendingRestore&&!$('names').childElementCount&&!$('conflictList').childElementCount&&
                   !$('checkText').textContent&&!$('counts').textContent&&$('restoreCheck').hidden&&$('review').hidden;
        await close();
        open();const wait=previewBook(bytes);hide(true);hide(false);await wait;
        ok.late=!reviewData&&!pendingRestore&&!$('pass').value&&!$('names').childElementCount;
        await close();
        open();$('importBook').click();await pause();const stale=currentDocument?.id;
        await close();open();
        documentResult({type:'data',kind:'open',request:stale,payload:to64(bytes)});
        ok.cancel=!!stale&&!currentDocument&&!reviewData&&$('pass').value===testKey;
        await close();open();$('importBook').click();await pause();
        const id=currentDocument?.id;hide(true);
        documentResult({type:'data',kind:'open',request:id,payload:to64(bytes)});
        await new Promise(r=>setTimeout(r,450));
        ok.notWhileHidden=!!id&&!reviewData&&!$('names').childElementCount&&!$('pass').value;
        hide(false);
        for(let i=0;i<160&&!reviewData&&!$('vaultStatus').textContent;i++)await pause();
        ok.foreground=!!reviewData&&reviewData.records.length===1000;
        await close();
        ok.unchanged=JSON.stringify(snapshot)===before&&$('alias').value==='Unrelated edit'&&
          !JSON.stringify(events).includes(testKey)&&!JSON.stringify(localStorage).includes(testKey)&&
          !events.some(x=>x.type==='writeBook'||x.type==='file');
        return ok
    }""")
    browser.close()
print('Transient backup data and 1000-record previews',result,errors,flush=True)
assert not errors and all(result.values())
