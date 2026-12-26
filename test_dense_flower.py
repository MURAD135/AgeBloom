"""Guard the ornament's visible stroke, hit testing and layout across Android display densities."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

# A 200-unit viewBox fits the exact side lengths defined in adaptive.css.
# Keep fractional stroke rounding out of the measurements. Test the composed transform.
INSPECT="""() => {
 const svg = document.querySelector('.hero .flower');
 const axes = [...svg.querySelectorAll('ellipse')].map(p => {
   const s = getComputedStyle(p), m = p.getScreenCTM();
   const scaleX = Math.hypot(m.a,m.b), scaleY = Math.hypot(m.c,m.d);
   const ink = parseFloat(s.strokeWidth);
   return {oval: s.vectorEffect==='none', width: ink*(s.vectorEffect==='none'?scaleX:1),
     circleScale: Math.abs(scaleX-scaleY)<0.001,
     ink: s.stroke==='rgb(200, 245, 180)' && s.fill==='none' && s.visibility==='visible' &&
          s.pointerEvents==='none' && s.display!=='none'};
 });
 const r = svg.getBoundingClientRect(), hero = svg.closest('.hero').getBoundingClientRect();
 const left = document.documentElement.dir === 'rtl';
 const expected = innerWidth<=414 ? 142 : 177;
 const hit = document.elementFromPoint(Math.max(0,Math.min(innerWidth-1,left?hero.left+12:hero.right-12)),hero.top+12);
 return {dpr:devicePixelRatio, dense:matchMedia('(min-resolution:1.5dppx)').matches, axes,
   box:svg.viewBox.baseVal.width===200 && svg.clientWidth===expected && svg.clientHeight===expected &&
       (left?r.left<hero.left&&r.right>hero.left:r.right>hero.right&&r.left<hero.right),
   visible:getComputedStyle(svg).opacity>=.15 && document.documentElement.scrollWidth<=innerWidth,
   passthrough:!!hit && !svg.contains(hit) && svg.getAttribute('aria-hidden')==='true'};
}"""

def main():
 errors=[]
 cases=0
 page=Path(__file__).with_name('index.html').as_uri()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  for dpr in (1.25,1.5,2,2.625,3):
   tab=browser.new_page(offline=True,device_scale_factor=dpr,viewport={'width':393,'height':802},
                        has_touch=True,timezone_id='Asia/Baghdad')
   tab.on('request',lambda r:errors.append('network') if r.url.startswith(('http:','https:')) else None)
   tab.on('pageerror',lambda e:errors.append(type(e).__name__))
   tab.goto(page)
   for w,h in [(320,480),(393,802),(414,896),(415,896),(1180,820)]:
    tab.set_viewport_size(dict(width=w,height=h))
    for lang in ('ar','en'):
     tab.select_option('#language',lang)
     for dark in (False,True):
      tab.evaluate("""dark=>{
       if(document.documentElement.classList.contains('dark')!==dark)document.getElementById('theme').click();
       scrollTo(0,0)
      }""",dark)
      obs=tab.evaluate(INSPECT)
      dense=dpr>=1.5
      ink=1.25 if dense else 1.0
      if not (abs(obs['dpr']-dpr)<.001 and obs['dense']==dense and obs['box'] and obs['visible']
              and obs['passthrough'] and len(obs['axes'])==12 and all(
               a['ink'] and a['circleScale'] and a['oval']==dense and abs(a['width']-ink)<.001
               for a in obs['axes'])):
       errors.append([dpr,w,lang,dark,obs['box'],obs['visible'],obs['passthrough'],obs['axes'][:1]])
      cases+=1
   tab.close()
  browser.close()
 print('Dense flower',cases,'cases',len(errors),'issues',errors[:1])
 assert cases==100 and not errors
if __name__=='__main__':main()
