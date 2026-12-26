"""A short phone must keep the calculator accessible when returning from a long result."""
from pathlib import Path
import os, sys
from playwright.sync_api import sync_playwright

page = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("index.html"))
# Stress the type rather than shrinking the viewport. Real Android textZoom is checked separately.
scale = """factor => {
 const nodes=[document.body,...document.querySelectorAll('main *,dialog *')];
 nodes.forEach(node=>node.style.removeProperty('font-size'));
 if(factor===1)return;
 const sizes=nodes.map(node=>parseFloat(getComputedStyle(node).fontSize));
 nodes.forEach((node,i)=>node.style.fontSize=sizes[i]*factor+'px');
}"""
measure = """async () => {
 for(let i=0;i<3;i++)await new Promise(requestAnimationFrame);
 const action=document.querySelector('#form button'), button=action.getBoundingClientRect();
 const top=e=>e.getBoundingClientRect();
 const within=e=>top(e).top>=-1 && top(e).bottom<=innerHeight+1 && top(e).height>0;
 const controls=[...document.querySelectorAll('header button,header select,.modes button,#form input,#form button,.entryModes button')]
    .filter(n=>n.getClientRects().length);
 const issues=controls.filter(n=>n.offsetWidth<48||n.offsetHeight<48||top(n).left< -1||
   top(n).right>innerWidth+1||n.scrollWidth>n.clientWidth+2).map(n=>n.id||n.tagName);
 const brand=document.getElementById('aboutOpen'),name=document.getElementById('byline');
 return {ok:document.documentElement.scrollWidth<=innerWidth,issues,count:controls.length,
   byline:within(name)&&name.innerText.trim()===copy.byline,brand:within(brand),
   focused:document.activeElement===action,action:within(action),y:button.top+scrollY,scroll:scrollY,
   modes:document.querySelectorAll('.modes button').length,entry:document.querySelectorAll('.entryModes button').length};
}"""
def main():
 errors=[];signals=[];count=0;fixed=0
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  t=browser.new_page(offline=True,locale='en-US',reduced_motion='reduce',timezone_id='Asia/Baghdad')
  t.on('pageerror',lambda e:signals.append(('runtime',type(e).__name__)))
  t.on('request',lambda r:signals.append(('network',r.resource_type)) if r.url.startswith(('http:','https:')) else None)
  t.goto(page.resolve().as_uri())
  langs=t.evaluate('Object.keys(catalog)')
  assert len(langs)==17
  for w,h in [(393,627),(360,640),(320,600),(480,700)]:
   t.set_viewport_size({'width':w,'height':h})
   for code in langs:
    t.select_option('#language',code)
    for factor in (1,2):
     count+=1
     t.evaluate("()=>{$('reset').click();scrollTo(0,0)}")
     t.evaluate(scale,factor)
     before=t.evaluate(measure)
     t.evaluate("document.getElementById('example').click()")
     view=t.evaluate(measure)
     if not t.evaluate("()=>document.activeElement.id==='age'&&bloomBack()"):
      errors.append([code,w,factor,'age focus and Back'])
     post=t.evaluate(measure)
     if not before['brand'] or not before['byline'] or not post['focused'] or not post['action']:
      errors.append([code,w,factor,'start and return',before['brand'],before['byline'],post['focused'],post['action']])
     for step in (before,view,post):
      if not step['ok'] or step['issues'] or step['count']<13 or step['modes']!=4 or step['entry']!=3:
       errors.append([code,w,factor,'controls',step['count'],step['issues']])
     if w==393 and factor==2 and code in ('ar','en'):
      fixed+=1
      if not post['byline'] or not post['brand'] or abs(post['y']-before['y'])>1:
       errors.append([code,w,factor,'compact header and stable action',post['scroll'],round(post['y']-before['y'],1)])
  browser.close()
 print('Compact phone',count,'cases,',fixed,'short returns,',len(errors),'issues',errors[:12],signals[:2])
 assert count==136 and fixed==2 and not errors and not signals
if __name__=='__main__':main()
