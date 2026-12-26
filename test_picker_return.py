"""A visible part of an entry button can be tapped. Keep the whole button and focus ring on return."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 t=browser.new_page(viewport={'width':320,'height':346},reduced_motion='reduce',offline=True)
 t.set_default_timeout(4200)
 errors=[];checks=0
 t.on('pageerror',lambda e:errors.append(('runtime',type(e).__name__)))
 t.goto(url)
 for lang in t.evaluate('Object.keys(catalog)'):
  t.select_option('#language',lang)
  for opener,dialog in [('typeDate','entry'),('hijriOpen','lunarDialog')]:
   for top in (False,True):
    x,y=t.evaluate("""([id,top])=>{
     const b=document.getElementById(id),r=b.getBoundingClientRect();
     window.scrollBy(0,top?r.top+11:r.bottom-innerHeight-11);
     const a=b.getBoundingClientRect(),x=a.left+a.width/2,y=a.top+a.height/2;
     if(!(top?a.top<0:a.bottom>innerHeight)||document.elementFromPoint(x,y)!==b)throw Error('not a clipped target');
     return [x,y]
    }""",[opener,top])
    t.mouse.click(x,y)
    t.locator('#'+dialog).wait_for(state='visible')
    t.keyboard.press('Escape')
    t.locator('#'+dialog).wait_for(state='hidden')
    row=t.evaluate("""async id=>{
     await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
     const b=document.getElementById(id),r=b.getBoundingClientRect();
     return [r.top,innerHeight-r.bottom,document.activeElement===b,
       document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)===b]
    }""",opener)
    checks+=1
    if min(row[:2])<5 or not all(row[2:]):errors.append((lang,opener,top,row))
 browser.close()
 print('Picker return including focus outline',checks,'issues',len(errors),errors[:3])
 assert checks==68 and not errors
