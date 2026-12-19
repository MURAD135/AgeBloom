"""Keep offscreen controls reachable without exposing the inactive panel."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,sys
page=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
errors=[]
def visible(t,selector):
 t.wait_for_function("""sel=>{
  const el=document.querySelector(sel);if(!el||document.activeElement!==el)return false;
  const b=el.getBoundingClientRect();
  const hit=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);
  return b.width>0&&b.height>0&&el.contains(hit)
 }""",arg=selector)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 t=b.new_page(reduced_motion='reduce',timezone_id='Asia/Baghdad')
 t.set_default_timeout(4000)
 t.on('pageerror',lambda e:errors.append(type(e).__name__))
 t.goto(page)
 t.evaluate("""async()=>{
   const people=Array.from({length:60},(_,i)=>({name:'Fixture '+(100+i),id:uid(),date:'1999-12-31'}));
   if(!await writeBook(people,''))throw Error('fixture');
 }""")
 c=t.context.new_cdp_session(t)
 c.send('Accessibility.enable')
 def ax():
  return [n['name']['value'] for n in c.send('Accessibility.getFullAXTree')['nodes'] if not n['ignored'] and n.get('role',{}).get('value')=='button' and n.get('name')]
 def exposed(selector):
  doc=c.send('DOM.getDocument')['root']['nodeId']
  nodes=c.send('DOM.querySelectorAll',{'nodeId':doc,'selector':selector})['nodeIds']
  expected={c.send('DOM.describeNode',{'nodeId':n})['node']['backendNodeId'] for n in nodes}
  present={n['backendDOMNodeId'] for n in c.send('Accessibility.getFullAXTree')['nodes']
    if 'backendDOMNodeId' in n and not n['ignored'] and n.get('role',{}).get('value')=='button' and n.get('name')}
  return bool(expected) and expected.issubset(present)
 for w,h in [(320,620),(720,360),(820,1180),(1280,800)]:
  for lang in ['ar','en','ckb','de']:
   t.set_viewport_size({'width':w,'height':h})
   t.select_option('#language',lang)
   t.click('#peopleTab')
   t.wait_for_function("()=>document.querySelectorAll('#list .person').length===25")
   assert len([v for v in ax() if 'Fixture' in v])==75,(lang,w,'hidden person controls')
   t.locator('#list .person').last.locator('button').last.focus()
   visible(t,'#list .person:last-child button:last-child')
   t.keyboard.press('Shift+Tab')
   visible(t,'#list .person:last-child button:nth-child(2)')
   t.keyboard.press('Enter')
   assert t.input_value('#alias')=='Fixture 124'
   t.click('#cancelEdit');t.click('#pageNext')
   visible(t,'#list .person:first-child button:first-child')
   assert 'Fixture 125' in t.locator('#list .person').first.inner_text()
   t.click('#pagePrev');t.click('#single')
   assert not any('Fixture' in v for v in ax()),(lang,w,'inactive list')
   t.click('#example')
   visible(t,'#age')
   accessible=ax()
   assert all(x in accessible for x in ['18','21','30','40','50','60']),(lang,w,'offscreen goal shortcuts')
   expected=t.locator('#timeline button').count()
   assert len(accessible)>=expected+6,(lang,w,'offscreen timeline')
   assert exposed('#timeline button, #milestones button'),(lang,w,'inaccessible timeline control')
   t.click('#goTimeline')
   visible(t,'#storyTitle')
   last=t.locator('#timeline button').last
   last.focus();visible(t,'#timeline li:last-child button')
   t.keyboard.press('Enter');visible(t,'#target')
   assert t.input_value('#target')
   t.click('#durationTab')
   assert t.locator('#summary').is_hidden() and t.locator('#list').is_hidden()
   t.click('#single');t.click('#reset')
   assert not t.locator('#more').is_visible()
 t.close();b.close()
 assert not errors,errors
 print('16 list and timeline paths with keyboard, focus, edit, pager and accessibility checks passed')
