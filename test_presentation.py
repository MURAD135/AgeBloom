"""Small-screen identity, accessible progress bounds, reachable statistics and reversible reset."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,os
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("index.html")).resolve().as_uri()
issues=[];count=0
with sync_playwright() as pw:
 b=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 t=b.new_page(locale='en-US',timezone_id='Asia/Baghdad',reduced_motion='reduce')
 t.clock.set_fixed_time('2026-12-17T10:00:00Z')
 t.set_default_timeout(4000)
 t.on('pageerror',lambda e:issues.append(['runtime',type(e).__name__]))
 t.goto(url)
 for w,h in [(320,600),(393,630),(540,300),(800,1200),(1280,736),(1600,900)]:
  t.set_viewport_size({'width':w,'height':h})
  for lang in t.evaluate('Object.keys(catalog)'):
   t.select_option('#language',lang)
   for theme in ('light','dark'):
    t.evaluate("""theme=>{dark(theme==='dark');window.scrollTo(0,0)}""",theme)
    status=t.evaluate("""()=>{
      const b=$('aboutOpen'),s=$('byline').getBoundingClientRect();
      return b.innerText.includes('AgeBloom')&&!!$('byline').innerText.trim()&&s.top>=0&&s.bottom<=innerHeight
        &&s.height>0&&b.scrollWidth<=b.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth+1
    }""")
    if not status:issues.append([w,lang,theme,'brand'])
    data=t.evaluate("""()=>{
      $('example').click();
      const p=$('bar'),dates=[...$('summary').querySelectorAll('time')],a=$('age').getBoundingClientRect();
      const goal=['2026-02-28','2027-02-28'];
      const text=p.getAttribute('aria-valuetext')||'';
      return [
       dates.length===2&&dates.every((x,i)=>x.dateTime===goal[i]&&x.offsetHeight>0&&x.scrollWidth<=x.clientWidth+2),
       p.value===.801&&p.max===1&&text.includes('80.1%')&&goal.every(k=>text.includes(k.slice(0,4))),
       document.activeElement===$('age')&&a.top>=0&&a.bottom<=innerHeight&&document.elementFromPoint(a.x+a.width/2,a.y+a.height/2)===$('age'),
       document.documentElement.scrollWidth<=innerWidth+1&&cells.every(c=>c.clientWidth&&c.scrollWidth<=c.clientWidth+1)
      ]
    }""")
    if not all(data):issues.append([w,lang,theme,'result',data])
    if not t.evaluate("""()=>{$('reset').click();return !$('bar').getAttribute('aria-valuetext')&&
      !Array.from($('summary').querySelectorAll('time')).some(t=>t.textContent||t.hasAttribute('datetime'))}"""):
       issues.append([w,lang,theme,'privacy'])
    count+=1
 print('Layout and year bounds',count,'issues',len(issues),issues[:6])
 print('Brand, privacy or positioning issues',[x for x in issues if len(x)<5 or not all(x[4][2:])][:12])
 b.close()
 assert count==204 and not issues
