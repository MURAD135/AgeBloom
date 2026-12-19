"""Date confirmation must lead to the control the user actually needs to correct."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as p:
 b=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 failures=[];n=0
 def confirm(t):
  t.click('#typeDate')
  if t.is_visible('#who'):t.select_option('#who','birth')
  for k,v in [('dd','29'),('mm','02'),('yyyy','2000')]:t.fill('#'+k,v)
  t.click('#useDate')
  return t.evaluate("""async()=>{
    for(let i=0;i<3;i++)await new Promise(requestAnimationFrame);
    const el=document.activeElement,r=el.getBoundingClientRect();
    return [el.id,!!$('msg').innerText,r.top>=0&&r.bottom<=innerHeight]
  }""")
 for lang in ['ar','en']:
  t=b.new_page(timezone_id='Asia/Baghdad',viewport={'width':360,'height':620},locale='en-US',reduced_motion='reduce')
  t.goto(url);t.select_option('#language',lang)
  t.click('#pair');t.fill('#birth','1997-10-11');t.fill('#other','2200-01-01')
  actual=confirm(t)
  if actual!=['other',True,True]:failures.append([lang,'other',actual])
  n+=1
  t.click('#single');t.click('#reset');t.focus('#time');t.keyboard.press('ArrowUp')
  state=t.evaluate("()=>[$('time').value,$('time').validity.badInput]")
  if state!=['',True]:failures.append([lang,'fixture',state])
  actual=confirm(t)
  if actual!=['time',True,True]:failures.append([lang,'time',actual])
  n+=1
  t.close()
 b.close()
 print('Invalid field focus',n,failures)
 assert n==4 and not failures
