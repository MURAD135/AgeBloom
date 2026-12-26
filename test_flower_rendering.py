"""Keep the original twelve-petal ornament in the input card without rotating twelve CSS borders."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

source=Path(__file__).with_name('index.html')
study="""() => {
 const root=document.querySelector('.flower'),sel=getComputedStyle(root);
 const size=root.getBoundingClientRect(),bounds=root.parentElement.getBoundingClientRect();
 const left=document.documentElement.dir==='rtl';
 const placement=left?size.left<bounds.left&&size.right>bounds.left:size.right>bounds.right&&size.left<bounds.right;
 const petals=[...root.querySelectorAll('ellipse')];
 const angles=petals.map(e=>e.getAttribute('transform'));
 const geometry=petals.every(e=>+e.getAttribute('cx')===100&&+e.getAttribute('cy')===51
    &&Math.abs(+e.getAttribute('rx')-26.2)<.1&&Math.abs(+e.getAttribute('ry')-48.2)<.1);
 const same=petals.every(e=>getComputedStyle(e).fill==='none'&&getComputedStyle(e).stroke==='rgb(200, 245, 180)'
    &&getComputedStyle(e).vectorEffect==='non-scaling-stroke'&&parseFloat(getComputedStyle(e).strokeWidth)>=1);
 return {vector:root instanceof SVGSVGElement,petals:petals.length,angles,geometry,same,
     visible:sel.visibility==='visible'&&+sel.opacity>=.15&&size.width>0&&size.height>0&&placement,
     inert:root.getAttribute('aria-hidden')==='true'&&sel.pointerEvents==='none'&&root.tabIndex<0&&!root.querySelector('[tabindex]'),
     noScroll:document.documentElement.scrollWidth<=innerWidth,
     noExternal:!root.querySelector('image,script,use,foreignObject'),
     old:root.querySelectorAll('i').length};
}"""
def main():
 issues=[];events=[];runs=0
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  for w,h in [(320,480),(393,627),(1180,820)]:
   tab=browser.new_page(offline=True,viewport={'width':w,'height':h},timezone_id='Asia/Baghdad')
   tab.on('request',lambda r:events.append('network') if r.url.startswith(('http:','https:')) else None)
   tab.on('pageerror',lambda e:events.append(type(e).__name__))
   tab.goto(source.as_uri())
   for lang in ('ar','en'):
    tab.select_option('#language',lang)
    for appearance in ('light','dark'):
     tab.evaluate("dark=>{if(document.documentElement.classList.contains('dark')!==dark)document.getElementById('theme').click()}",appearance=='dark')
     tab.evaluate('scrollTo(0,0)')
     proof=tab.evaluate(study)
     runs+=1
     if not all(proof[k] for k in ('vector','geometry','same','visible','inert','noScroll','noExternal')) or proof['old'] or proof['angles']!=[f'rotate({j} 100 100)' for j in range(0,360,30)]:
      issues.append([w,lang,appearance,proof])
     tab.locator('#example').click()
     assert tab.locator('#age').inner_text().strip() and tab.evaluate("document.activeElement.id==='age'")
     tab.locator('#reset').click()
   tab.close()
  browser.close()
 print('Static flower',runs,'views',len(issues),'issues',issues[:1],events[:2])
 assert runs==12 and not issues and not events
if __name__=='__main__':main()
