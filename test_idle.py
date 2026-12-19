"""Account for scheduled callbacks with a controlled clock. No energy estimates."""
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 issues=[]
 for zone,time in [('Asia/Baghdad','2026-12-15T23:59:58+03:00'),('America/New_York','2026-12-15T23:59:58-05:00')]:
  t=b.new_page(timezone_id=zone,reduced_motion='reduce')
  t.on('pageerror',lambda e:issues.append(type(e).__name__))
  t.clock.install(time=datetime.fromisoformat(time))
  t.clock.pause_at(datetime.fromisoformat(time.replace('23:59:58','23:59:59')))
  t.add_init_script("""()=>{
   window.fires=0;
   for(const api of ['setTimeout','setInterval']){
    const schedule=window[api].bind(window);
    window[api]=(f,ms,...args)=>schedule(typeof f==='function'?function(...params){fires++;return f(...params)}:f,ms,...args)
   }
  }""".replace('()=>{','{',1))
  t.goto(url)
  def drive(n):
   t.evaluate('window.fires=0')
   t.clock.run_for(n)
   return t.evaluate('window.fires')
  assert t.evaluate("shownDate==='2026-12-15'")
  drive(1400)
  assert t.evaluate("shownDate==='2026-12-16'&&$('birth').max===shownDate")
  idle=drive(60000)
  t.evaluate("$('example').click()")
  seconds=t.evaluate("() => cells[5].textContent")
  live=drive(5000)
  assert seconds!=t.evaluate("() => cells[5].textContent")
  t.evaluate("panel('people')")
  drive(500)
  people=drive(60000)
  t.evaluate("mode(false)")
  drive(500)
  t.evaluate("""()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}""")
  hidden=drive(90000)
  t.evaluate("""()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))}""")
  assert t.evaluate("()=>+cells[5].textContent.replace(/[^0-9]/g,'')===Math.floor((Date.now()-birth)/1000)")
  t.evaluate("""()=>{for(let i=0;i<50;i++)document.dispatchEvent(new Event('visibilitychange'))}""")
  resumed=drive(5000)
  t.evaluate("$('reset').click()")
  drive(500)
  reset=drive(60000)
  print(zone,dict(idle=idle,people=people,hidden=hidden,activePer5s=live,resumePer5s=resumed,reset=reset))
  if not (idle<=2 and people<=2 and hidden==0 and 5<=live<=7 and 5<=resumed<=6 and reset<=2):
   issues.append(zone)
  t.close()
 b.close()
 print('issues',issues)
 assert not issues
