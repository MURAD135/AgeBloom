"""Android host should not steal the initial focus from a screen reader.
Use real keyboard events and an offline local channel for the first action.
The separate Android TalkBack gesture check is still required."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,re
root=Path(__file__).resolve().parent
native=(root/'android/src/main/java/io/github/murad135/agebloom/BloomActivity.java').read_text(encoding='utf-8')
area=native.split('protected void onCreate(Bundle state)',1)[1].split('private void navigateBack()',1)[0]
eager=bool(re.search(r'\b(?:view|page|root)\.requestFocus(?:FromTouch)?\(',area))
assert all(s in area for s in ['page.setFilterTouchesWhenObscured(true)','IMPORTANT_FOR_CONTENT_CAPTURE_NO_EXCLUDE_DESCENDANTS',
    'page.setImportantForAutofill','IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS','page.loadUrl(ORIGIN)'])
url='https://appassets.androidplatform.net/'
errors=[];paths=0
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for lang in ['ar','en']:
        for w,h in [(320,400),(393,626),(411,850),(1060,760),(650,191)]:
            p=browser.new_page(offline=True,viewport=dict(width=w,height=h),reduced_motion='reduce')
            p.set_default_timeout(4800)
            p.on('pageerror',lambda e:errors.append(type(e).__name__))
            def local(r):
                if r.request.url==url and r.request.resource_type=='document':
                    r.fulfill(path=root/'index.html',content_type='text/html; charset=utf-8')
                else:
                    errors.append('external');r.abort()
            p.route('**/*',local);p.goto(url)
            p.evaluate("""lang=>new Promise(resolve=>{
              const ch=new MessageChannel();
              ch.port1.onmessage=e=>{
                const {type,payload}=JSON.parse(e.data);
                if(type==='status')resolve();
                if(type==='answerFrame')ch.port1.postMessage(JSON.stringify({type,payload}))
              };
              dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[ch.port2]}));
              ch.port1.postMessage(JSON.stringify({type:'book',payload:{book:{version:1,rev:'',people:[]},options:{language:lang}}}))
            })""",lang)
            assert p.evaluate("document.activeElement===document.body&&bookReady&&!birth&&document.documentElement.lang===lang")
            p.keyboard.press('Tab')
            assert p.evaluate("document.activeElement===$('aboutOpen')")
            p.keyboard.press('Enter');p.wait_for_selector('#about')
            p.keyboard.press('Escape');p.wait_for_function("() => !$('about').open && document.activeElement===$('aboutOpen')")
            p.locator('#peopleTab').focus();p.keyboard.press('Enter')
            p.locator('#backupOpen').focus();p.keyboard.press('Enter')
            assert p.evaluate("$('vault').open&&document.activeElement===$('pass')&&!$('pass').value")
            p.keyboard.press('Escape');p.wait_for_function("() => !$('vault').open&&document.activeElement===$('backupOpen')")
            p.locator('#single').focus();p.keyboard.press('Enter')
            p.locator('#example').focus();p.keyboard.press('Enter')
            p.wait_for_function("()=>document.activeElement===$('age')&&$('age').textContent&&$('age').getBoundingClientRect().top>=0")
            assert p.evaluate("!pendingAnswer&&!answerFrame&&!currentDocument&&!pendingCommit&&$('birth').value==='2000-02-29'")
            p.evaluate("""async()=>{
              $('peopleTab').click();$('backupOpen').click();
              const key=uid();
              const bytes=await pack({...snapshot,people:Array.from({length:42},(_,i)=>({id:uid(),name:'Sample '+i,date:'2000-02-29'}))},key);
              $('pass').value=key;$('importBook').click();
              for(let j=0;j<90&&!currentDocument;j++)await new Promise(requestAnimationFrame);
              documentResult({type:'data',kind:'open',request:currentDocument.id,payload:to64(bytes)})
            }""")
            p.wait_for_function("()=>!!reviewData&&document.activeElement===$('reviewTitle')")
            if not p.evaluate("""()=>{
              const a=$('reviewTitle').getBoundingClientRect(),d=$('vault').getBoundingClientRect();
              return a.top>=d.top+6&&a.bottom+6<=d.bottom
            }"""):errors.append([lang,w,'preview focus ring'])
            p.close();paths+=1
    browser.close()
print('Android entry and first keyboard task',paths,'eager native focus',eager,'errors',errors)
assert not eager and paths==10 and not errors
