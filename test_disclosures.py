"""Privacy information must be reachable offline and localized on both platforms."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,sys
page=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as p:
 b=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 failures=[]
 for native in [False,True]:
  t=b.new_page(viewport={'width':360,'height':720},reduced_motion='reduce')
  t.set_default_timeout(4000)
  t.on('pageerror',lambda e:failures.append(type(e).__name__))
  if native:
   origin='https://appassets.androidplatform.net/'
   t.route('**/*',lambda route:route.fulfill(path=page,content_type='text/html; charset=utf-8') if route.request.url==origin else route.abort())
   t.goto(origin)
   t.evaluate("""async()=>{
    const ch=new MessageChannel();
    window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[ch.port2]}));
    ch.port1.postMessage(JSON.stringify({type:'book',payload:{book:{version:1,rev:'',people:[]},options:{}}}));
   }""")
   t.wait_for_function("()=>bookReady")
  else:t.goto(page.as_uri())
  t.on('request',lambda r:failures.append('external request'))
  for lang in t.evaluate('Object.keys(catalog)'):
   t.select_option('#language',lang)
   t.click('#aboutOpen')
   if t.locator('#about summary').count()!=1:
    failures.append(['missing policy',native,lang])
    t.keyboard.press('Escape')
    continue
   t.locator('#about summary').focus()
   t.keyboard.press('Enter')
   content=t.inner_text('#about details')
   if 'murad.support@gmail.com' not in content or 'AgeBloom' not in content or (('SQLite' in content)!=native):
    failures.append(['wrong platform',native,lang])
   if lang=='ar' and 'الدعم' not in content:failures.append('Arabic support')
   if lang=='en' and 'support' not in content.lower():failures.append('English support')
   for width,height in [(320,640),(740,320),(1280,800)]:
    t.set_viewport_size({'width':width,'height':height})
    if not t.evaluate("""()=>{
     const box=$('about'),s=box.querySelector('summary');
     return box.open && s.parentNode.open && s.innerText.trim().length>=4 &&
            s.offsetHeight>=48 && box.scrollWidth<=box.clientWidth+2
    }"""):failures.append(['disclosure',native,lang,width])
   t.keyboard.press('Escape')
   t.wait_for_function("()=>document.activeElement.id==='aboutOpen'")
   t.click('#hijriOpen')
   if not t.evaluate("""()=>{const info=$('lunarDialog').innerText;return info.includes('1356')&&info.includes('1500')&&info.includes('1–2')}"""):
    failures.append(['missing calendar qualification',native,lang])
   t.keyboard.press('Escape')
  t.close()
 b.close()
 print('Issues',len(failures),failures[:6])
 assert not failures
