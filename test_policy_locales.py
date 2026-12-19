"""All policy details follow the interface language and match the active platform."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
src=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 failures=[];checks=0
 for platform in ['browser','android']:
  t=b.new_page(viewport={'width':320,'height':630},reduced_motion='reduce')
  t.set_default_timeout(4000)
  t.on('pageerror',lambda e:failures.append(type(e).__name__))
  if platform=='android':
   origin='https://appassets.androidplatform.net/'
   t.route('**/*',lambda r:r.fulfill(path=src,content_type='text/html; charset=utf-8') if r.request.url==origin else r.abort())
   t.goto(origin)
   t.evaluate("""()=>{
    const ch=new MessageChannel();
    window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[ch.port2]}));
    ch.port1.postMessage(JSON.stringify({type:'book',payload:{book:{version:1,rev:'',people:[]},options:{}}}));
   }""")
   t.wait_for_function("()=>bookReady")
  else:t.goto(src.as_uri())
  locale=t.evaluate('Object.keys(catalog)')
  assert len(locale)==17
  unique=set()
  for k in locale:
   t.select_option('#language',k)
   t.click('#aboutOpen');t.locator('#policy summary').focus();t.keyboard.press('Enter')
   text=t.locator('#policy').inner_text()
   status=t.evaluate("""()=>{
    const visible=[...$('policy').querySelectorAll('p')].filter(p=>p.offsetHeight);
    const scope=androidBook?copy.privacyDevice:copy.privacyHost;
    return [visible.every(n=>n.closest('[lang]').lang===lang),
      visible.some(n=>n.textContent===copy.privacyUse),visible.some(n=>n.textContent===scope),
      $('about').clientWidth+1>=$('about').scrollWidth,
      lang!=='ar'||$('privacy').textContent.includes('«'+copy.people+'»'),
      String(copy.privacyUse)+'|'+String(scope)]
   }""")
   unique.add(status[-1]);checks+=1
   if not all(status[:-1]):failures.append([platform,k,status[:-1]])
   if platform=='android' and ('WebView' not in text or '5' not in text or 'GitHub Pages' in text):failures.append(['platform',k])
   if platform=='browser' and ('GitHub Pages' not in text or 'IP' not in text or 'WebView' in text):failures.append(['host',k])
   if 'murad.support@gmail.com' not in text:failures.append(['support',k])
   t.locator('#closeAbout').focus()
   t.wait_for_function("""()=>{const a=$('closeAbout').getBoundingClientRect();return a.bottom<=innerHeight&&a.top>=0}""")
   t.keyboard.press('Enter')
   t.wait_for_function("()=>!$('about').open && document.activeElement===$('aboutOpen')")
  if len(unique)!=17:failures.append([platform,'duplicated language detail',len(unique)])
  t.close()
 b.close()
 print('Policy language paths',checks,'issues',len(failures),failures[:4])
 assert not failures
