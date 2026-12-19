"""A deliberate confirmation should reveal and focus the result, including a date gap."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,os
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("index.html")).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 errs=[];count=0
 def focus(id):
  return t.evaluate("""async id=>{
   for(let n=0;n<4;n++)await new Promise(requestAnimationFrame);
   const el=document.getElementById(id),rect=el.getBoundingClientRect();
   const hit=document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2);
   return document.activeElement===el&&rect.width>0&&rect.height>0&&rect.top>=0&&rect.bottom<=innerHeight&&!!hit&&el.contains(hit)
  }""",id)
 for width,height in [(320,540),(760,335),(840,1100),(1280,800)]:
  t=b.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
  t.set_default_timeout(3500)
  t.on('pageerror',lambda e:errs.append(['runtime',type(e).__name__]))
  t.goto(url)
  for lang in ('ar','en','ckb','de'):
   t.select_option('#language',lang)
   for pair in [False,True]:
    for lunar in [False,True]:
     t.click('#single');t.click('#reset')
     if pair:t.click('#pair');t.fill('#birth','1996-03-01')
     t.click('#hijriOpen' if lunar else '#typeDate')
     for sel,value in ([('hDay','1'),('hMonth','9'),('hYear','1446')] if lunar else [('dd','29'),('mm','02'),('yyyy','2000')]):t.fill('#'+sel,value)
     t.focus('#useHijri' if lunar else '#useDate')
     t.keyboard.press('Enter')
     count+=1
     if not focus('gapAge' if pair else 'age'):errs.append([width,lang,pair,lunar,t.evaluate('document.activeElement.id')])
   t.click('#single');t.click('#reset');t.click('#typeDate');t.keyboard.press('Escape')
   if not focus('typeDate'):errs.append([width,lang,'cancel'])
   t.click('#pair');t.click('#typeDate')
   for sel,value in [('dd','10'),('mm','12'),('yyyy','2003')]:t.fill('#'+sel,value)
   t.click('#useDate')
   if not focus('other') or t.inner_text('#msg'):errs.append([width,lang,'next empty field'])
  t.close()
 print('Intentional confirmations',count,'issues',len(errs),errs[:8])
 b.close()
 assert count==64 and not errs
