"""Simulate the area above the phone keyboard. Keep export, import and cancel reachable at once."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
 errors=[]
 count=0
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  for w,h in [(393,382),(411,520)]:
   t=b.new_page(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce')
   t.on('pageerror',lambda e:errors.append(type(e).__name__))
   t.on('request',lambda r:errors.append('network') if r.url.startswith(('http:','https:')) else None)
   t.goto(Path(__file__).with_name('index.html').as_uri())
   for lang in ['ar','en']:
    t.select_option('#language',lang)
    for dark in [False,True]:
     t.evaluate("""dark=>{
      if(document.documentElement.classList.contains('dark')!==dark)$('theme').click();
      $('peopleTab').click(); $('backupOpen').click();
     }""",dark)
     t.locator('#pass').wait_for(state='visible')
     t.locator('#pass').focus()
     t.wait_for_timeout(100)
     info=t.evaluate("""()=>{
      const d=$('vault'),box=d.getBoundingClientRect(),top=Math.max(0,box.top+d.clientTop),bottom=Math.min(innerHeight,top+d.clientHeight);
      const issues=[];
      for(const e of [$('pass'),$('exportBook'),$('importBook'),d.querySelector('[data-close]')]){
       const r=e.getBoundingClientRect(),node=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
       if(!node||!e.contains(node)||r.top<top-1||r.bottom>bottom+1||r.height<47||r.left<0||r.right>innerWidth)
        issues.push([e.id||'cancel',r.top,r.bottom,r.height,top,bottom]);
      }
      if(d.scrollWidth>d.clientWidth||!d.open||$('pass').value||document.activeElement!==$('pass'))issues.push('state');
      return issues
     }""")
     if info:errors.append([w,lang,dark,info])
     t.locator('#vault [data-close]').click()
     assert not t.locator('#vault').is_visible()
     t.evaluate("$('single').click()")
     count+=1
   t.close()
  b.close()
 print('Keyboard space',count,'cases',len(errors),'issues',errors[:2])
 assert count==8 and not errors
if __name__=='__main__':main()
