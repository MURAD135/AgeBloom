"""Re-check the actual civil day, the selected zone and accessible interactions after a return."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
page=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 failures=[]
 for path in ['native','legacy','throws']:
  t=b.new_page(viewport={'width':360,'height':720},reduced_motion='reduce')
  t.on('pageerror',lambda e:failures.append(['runtime',type(e).__name__]))
  t.set_default_timeout(4000)
  if path=='legacy':t.add_init_script('window.Temporal=undefined')
  if path=='throws':t.add_init_script("window.Temporal={Now:{timeZoneId(){throw Error('unsupported')}}}")
  c=t.context.new_cdp_session(t)
  def zone(name):c.send('Emulation.setTimezoneOverride',{'timezoneId':name})
  zone('Asia/Baghdad')
  t.clock.set_fixed_time('2025-03-01T00:30:00Z')
  t.goto(page)
  t.click('#example')
  state=t.evaluate("""()=>{
   const f=Intl.DateTimeFormat;
   let made=0;
   Intl.DateTimeFormat=new Proxy(f,{construct(t,a){made++;return Reflect.construct(t,a)},apply(t,o,a){made++;return Reflect.apply(t,o,a)}});
   window.refreshTest=()=>document.dispatchEvent(new Event('visibilitychange'));
   for(let i=0;i<100;i++)refreshTest();
   return [!!globalThis.Temporal?.Now?.timeZoneId,made,activeZone,shownDate,$('age').textContent]
  }""")
  if path=='native' and state[0] and state[1]>1:failures.append([path,'repeat Intl',state[1]])
  if state[2:4]!=['Asia/Baghdad','2025-03-01'] or not state[4]:failures.append([path,'initial date'])
  for z,date in [('Asia/Riyadh','2025-03-01'),('America/Los_Angeles','2025-02-28'),('Asia/Baghdad','2025-03-01')]:
   zone(z)
   fresh=t.evaluate("""()=>{refreshTest();return [activeZone,shownDate,$('birth').max,$('assumption').textContent,$('age').textContent,iso(birth)]}""")
   if fresh[:3]!=[z,date,date] or z not in fresh[3] or not fresh[4] or fresh[5]!='2000-02-29':
    failures.append([path,'zone',z])
   if (date=='2025-03-01')!=(fresh[4]==state[4]):failures.append([path,'wrong age',z])
  t.evaluate("""()=>{$('birth').value='2025-03-01';$('time').value='00:15';calculate(true);$('makeCard').click()}""")
  if not t.locator('#cardBox').is_visible():failures.append([path,'first card'])
  zone('America/Los_Angeles')
  if not t.evaluate("""()=>{refreshTest();return !$('cardBox').open && !birth && $('results').hidden}"""):
   failures.append([path,'future card remained available'])
  t.close()
 t=b.new_page(viewport={'width':340,'height':570})
 t.goto(page)
 sent=t.evaluate("""async()=>{
   const captured=[],pending=[];
   saveBlob=()=>captured.push('download');
   Object.defineProperty(navigator,'share',{value:async()=>captured.push('share')});
   canvas.toBlob=done=>pending.push(()=>done(new Blob(['sample'],{type:'image/png'})));
   $('example').click();$('makeCard').click();
   $('download').click();$('share').click();$('withDate').click();
   for(const f of pending.splice(0))await f();
   $('download').click();$('share').click();$('cardBox').close();
   await new Promise(resolve=>setTimeout(resolve,50));$('makeCard').click();
   for(const f of pending.splice(0))await f();
   const stale=captured.splice(0).length;
   $('download').click();$('share').click();
   for(const f of pending.splice(0))await f();
   $('cardBox').close();
   return [stale,...captured]
 }""")
 if sent!=[0,'download','share']:failures.append(['stale card',sent])
 for code in ['ar','ckb']:
  t.select_option('#language',code);t.click('#hijriOpen')
  ordered=t.evaluate("""()=>{
   const p=document.querySelector('#lunarDialog [data-t="lunarRule"]').firstChild;
   function x(i){
    const r=new Range();r.setStart(p,i);r.setEnd(p,i+1);return r.getBoundingClientRect().x;
   }
   return ['1–2','1356–1500'].every(s=>{const i=p.nodeValue.indexOf(s);return i<0||x(i)<x(i+s.length-1)})
  }""")
  if not ordered:failures.append([code,'range direction'])
  t.keyboard.press('Escape');t.click('#aboutOpen')
  t.locator('#policy summary').focus();t.keyboard.press('Enter')
  if not t.evaluate("""()=>{const p=$('policy'),d=$('about');p.scrollIntoView({block:'start'});
    const r=p.querySelector('summary').getBoundingClientRect();return r.top-d.getBoundingClientRect().top>=6}"""):
   failures.append([code,'clipped focus'])
  t.keyboard.press('Escape')
 t.close()
 print('Time zone and disclosure issues',failures)
 b.close()
 assert not failures
