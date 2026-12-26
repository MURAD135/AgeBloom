"""The *whole* answer, including its focus ring, matters after rotation.
The real Android font-scale matrix is separate. This is a text-only layout stress test.
"""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright

doc=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')
scale="""()=>{
 const n=[document.body,...document.querySelectorAll('main *,dialog *')];
 for(const e of n)e.style.removeProperty('font-size');
 const sizes=n.map(e=>parseFloat(getComputedStyle(e).fontSize));
 n.forEach((e,i)=>e.style.fontSize=2*sizes[i]+'px')
}"""
observe="""async()=>{
 for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
 const h=document.getElementById('age'),r=h.getBoundingClientRect();
 const lines=document.createRange();lines.selectNodeContents(h);
 const text=Array.from(lines.getClientRects());
 const room=r.height+12<=innerHeight;
 const fit=room?r.top>=5&&r.bottom<=innerHeight-5&&text.every(x=>x.top>=0&&x.bottom<=innerHeight):r.top>=5&&r.top<=24;
 return {top:r.top,bottom:r.bottom,height:r.height,room,fit,heading:document.activeElement===h,
  noSide:document.documentElement.scrollWidth<=innerWidth,hasAll:!!h.innerText&&document.querySelectorAll('[data-also] .dayList span').length===8}
}"""
back="""async()=>{
 const ok=bloomBack();
 for(let i=0;i<3;i++)await new Promise(requestAnimationFrame);
 const action=document.querySelector('#form button'),r=action.getBoundingClientRect(),b=document.querySelector('.brand').getBoundingClientRect();
 const y=scrollY;
 return {ok,title:b.top>=-1&&b.bottom<=innerHeight,action:document.activeElement===action&&r.top>=0&&r.bottom<=innerHeight+1,top:y,btn:r.bottom};
}"""
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 errors=[];signals=[];count=0;fits=0
 t=browser.new_page(viewport={'width':412,'height':866},locale='en-US',offline=True,reduced_motion='reduce')
 t.on('pageerror',lambda e:signals.append(('runtime',type(e).__name__)))
 t.on('request',lambda r:signals.append(('network',r.resource_type)) if r.url.startswith(('http:','https:')) else None)
 t.goto(doc.resolve().as_uri())
 languages=t.evaluate('Object.keys(catalog)')
 assert len(languages)==17
 for lang in languages:
  t.select_option('#language',lang)
  t.evaluate("()=>{$('reset').click();scrollTo(0,0)}")
  t.evaluate(scale)
  geometry="()=>{const b=document.querySelector('#form button').getBoundingClientRect();return b.top+scrollY}"
  before=t.evaluate(geometry)
  t.evaluate("()=>document.getElementById('example').click()")
  if abs(t.evaluate(geometry)-before)>1:errors.append([lang,'primary action shifted when date was filled'])
  for w,h,phase in [(412,866,'initial'),(914,364,'landscape'),(800,308,'short'),(1180,820,'wide'),(412,866,'return')]:
   t.set_viewport_size({'width':w,'height':h})
   t.evaluate(scale)
   x=t.evaluate(observe)
   count+=1
   fits+=int(x['room'])
   if not all(x[k] for k in ('fit','heading','noSide','hasAll')):errors.append([lang,phase,x])
  a=t.evaluate(back)
  if not a['ok'] or not a['action'] or (lang=='en' and not a['title']):errors.append([lang,'back',a])
  t.evaluate("()=>document.getElementById('form').requestSubmit()")
  x=t.evaluate(observe)
  count+=1
  if not all(x[k] for k in ('fit','heading','noSide','hasAll')):errors.append([lang,'again',x])
  t.evaluate("()=>{$('plan').scrollIntoView({block:'start'});window.__oldY=scrollY}")
  t.set_viewport_size({'width':418,'height':866})
  t.wait_for_timeout(110)
  if not t.evaluate("()=>window.__oldY>100&&scrollY>100&&$('age').getBoundingClientRect().bottom<0"):errors.append([lang,'moved while reading'])
  t.set_viewport_size({'width':412,'height':866})
  t.evaluate("()=>{delete window.__oldY;for(const n of document.querySelectorAll('[style]'))n.style.removeProperty('font-size')}")
 browser.close()
 print('200% layout answers',count,'fits in height across orientations',fits,'return and continued reading',len(languages),'errors',len(errors),'signals',signals,flush=True)
 for row in errors:print(*row,flush=True)
 assert count==102 and not errors and not signals
