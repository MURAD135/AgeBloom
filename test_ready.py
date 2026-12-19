"""Only a functional calculator can accept input, with a usable no-script fallback."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
source=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 failures=[]
 for size in [(320,620),(1280,800)]:
  for theme in ['dark','light']:
   opts={'viewport':{'width':size[0],'height':size[1]},'color_scheme':theme}
   p=b.new_page(java_script_enabled=False,**opts)
   p.goto(source.as_uri())
   message=p.inner_text('body')
   if not p.is_visible('#warning') or 'JavaScript' not in message or 'AgeBloom' not in message or 'خيون' not in message:
    failures.append('offline guidance')
   if p.is_visible('#form') or p.is_visible('nav') or p.is_visible('#example') or p.is_visible('#peopleTab'):
    failures.append('disabled fields still visible')
   if p.evaluate('document.documentElement.scrollWidth>innerWidth'):failures.append('overflow')
   p.close()
   p=b.new_page(**opts)
   p.on('pageerror',lambda e:failures.append(type(e).__name__))
   p.goto(source.as_uri())
   if p.is_visible('#warning') or not p.is_visible('#form') or not p.inner_text('#byline'):
    failures.append('normal startup')
   p.click('#example')
   if not p.evaluate("""()=>{const a=$('age'),r=a.getBoundingClientRect();
     return !!a.innerText&&r.top>=0&&r.bottom<=innerHeight&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===a;
   }"""):failures.append('first result')
   p.close()
 b.close()
 print('Startup checks',failures)
 assert not failures
