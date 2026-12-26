"""The age must already be in view when focus moves. Later layout alone cannot prove this."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
 source=Path(__file__).with_name('index.html').as_uri()
 errors=[]
 count=0
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  for width,height in [(320,480),(411,866),(760,335),(1280,800)]:
   t=browser.new_page(viewport=dict(width=width,height=height),offline=True,reduced_motion='reduce')
   t.on('pageerror',lambda e:errors.append(type(e).__name__))
   t.on('request',lambda r:errors.append('network') if r.url.startswith(('http:','https:')) else None)
   t.goto(source)
   langs=t.evaluate('Object.keys(catalog)')
   assert len(langs)==17
   for lang in langs:
    t.select_option('#language',lang)
    for pair in (False,True):
     result=t.evaluate("""async pair=>{
      $('single').click(); $('reset').click();
      if(pair)$('pair').click();
      const el=$(pair?'gapAge':'age'),events=[];
      const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
      function pos(){
       const r=el.getBoundingClientRect();
       return {top:r.top,bottom:r.bottom,width:r.width,on:r.top>=-1&&r.bottom<=innerHeight+1,
        text:!!el.textContent.trim(),focused:document.activeElement===el};
      }
      const record=()=>events.push(pos());
      el.addEventListener('focus',record);
      try {
       scrollTo({top:0,behavior:'instant'});
       $('example').click();
       await frame();await frame();await frame();
       const end=pos(),first=events[0];
       return [events.length,!!first?.on,!!first?.text,!!first?.focused,first?.width>0,
         end.on,end.focused,Math.abs(first?.top-end.top)<1.1,first?.top,end.top];
      }finally{el.removeEventListener('focus',record)}
     }""",pair)
     if result[0]!=1 or not all(result[1:8]):errors.append([width,lang,pair,result])
     count+=1
   t.close()
  browser.close()
 print('Answer in view at focus',count,'cases',len(errors),'issues',errors[:3])
 assert count==136 and not errors
if __name__=='__main__':main()
