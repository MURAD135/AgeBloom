"""The ordinary result is a readable vertical document, including at large text sizes."""
from pathlib import Path
import json,os,sys
from playwright.sync_api import sync_playwright
page=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
measure="""()=>{const box=id=>document.getElementById(id).getBoundingClientRect();
 const names=['age','lunarAge','birthdayStrip','grid','milestone','calendars','target','goal','history','plan','math'];
 const shown=names.filter(n=>box(n).height>0);
 const order=names.every((k,i)=>!i||box(k).top>box(names[i-1]).top);
 const vertical=document.documentElement.scrollWidth<=innerWidth;
 const clips=[...document.querySelectorAll('#readingPane [data-also],#readingPane button,#readingPane summary,#readingPane .tile,#readingPane .tile b,#count,#birthday,#daysLeft,#readingPane h2,#readingPane .dayList,.modes button,.entryModes button')]
   .filter(n=>n.getClientRects().length&&(n.getBoundingClientRect().left< -1||n.getBoundingClientRect().right>innerWidth+1||n.scrollWidth>n.clientWidth+2)).map(e=>e.id||e.className);
 const absent=[...document.querySelectorAll('button,input:not([type=checkbox]),select')]
   .filter(n=>n.clientWidth&&!n.closest('dialog')&&(n.offsetHeight<48||n.offsetWidth<48)).map(e=>e.id);
 const fields=['birth','time','other'].filter(id=>box(id).height).every(id=>parseFloat(getComputedStyle(document.getElementById(id)).fontSize)>=16);
 return {order:order&&shown.length===names.length,vertical,clips,absent,fields,readable:document.querySelectorAll('[data-also] .dayList>div').length===8,
   details:document.getElementById('monthView').open&&document.getElementById('math').open,
   inputFirst:box('birth').top<box('typeDate').top&&box('birth').top<box('gregOpen').top,
   focused:document.activeElement.id==='age'&&box('age').top>=0&&box('age').bottom<=innerHeight,
   summary:box('summary').top,birth:box('birth').top+scrollY,form:box('form').bottom+scrollY,
   distance:box('birthdayStrip').top-box('age').top,flow:box('plan').bottom-box('age').top}
}"""
def main():
 errors=[];rows=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  t=b.new_page(viewport={'width':390,'height':844},timezone_id='Asia/Baghdad',offline=True,reduced_motion='reduce')
  t.on('pageerror',lambda e:errors.append(('script',str(e)[:80])))
  t.on('request',lambda r:errors.append(('external',r.resource_type)) if r.url.startswith(('https:','http:')) else None)
  t.set_default_timeout(5000)
  t.goto(page.as_uri())
  assert t.evaluate('()=>Object.keys(catalog).length')==17
  for lang in t.evaluate('Object.keys(catalog)'):
   t.select_option('#language',lang)
   for w,h in [(390,844),(320,680),(820,1180),(1180,820)]:
    t.set_viewport_size({'width':w,'height':h})
    t.evaluate("()=>{scrollTo(0,0);document.querySelector('#reset').click();scrollTo(0,0)}")
    t.fill('#birth','2000-02-29')
    assert t.is_visible('#age') and t.evaluate('document.activeElement.id')=='birth'
    t.click('#form button')
    x=t.evaluate(measure)
    rows.append([lang,w,x])
    if not (all(x[k] for k in ('order','vertical','fields','readable','details','inputFirst','focused')) and not x['clips'] and not x['absent'] and abs(x['summary']-18)<2):
     errors.append((lang,w,x))
    if len(rows)==1:print('First layout',x,flush=True)
    if not x['readable']:break
    assert t.evaluate("""()=>{const all=[...document.querySelectorAll('[data-also]')];
     return all.length===2&&all[0].dataset.also==='today'&&all[1].dataset.also==='next'&&
            all.every(v=>v.querySelector('h3').innerText&&[...v.querySelectorAll('.dayList span')].every(s=>s.innerText.trim()))}""")
   if errors and not x['readable']:break
   # These quick actions should still work without being required for access.
   for which in ['today','next','birth']:
    prior=t.evaluate("""()=>Object.fromEntries([...document.querySelectorAll('[data-also]')].map(e=>[e.dataset.also,[...e.querySelectorAll('.dayList span')].map(s=>s.innerText)]))""")
    t.click('[data-which="'+which+'"]')
    assert t.eval_on_selector_all('#dates span','a=>a.map(x=>x.innerText)')==prior[which]
    assert t.locator('[data-also="'+which+'"]').count()==0
   assert t.evaluate("""()=>{
    const today=new Date(),age=calendar(birth,today)[0]+1;
    const next=shift(birth,age*12);
    return $('turns')?.textContent===quantity(age,'year')&&$('daysLeft').closest('#plan')&&
      $('daysLeft').textContent===copy.calendarDays+' · '+num(serial(next)-serial(today))&&
      $('count').textContent.includes(copy.left)&&$('birthday').textContent===fmt(next)
   }"""),'Separate calendar days from the live countdown'
   t.click('#reset')
   assert t.is_hidden('#age') and t.locator('[data-also]').count()==0
   assert not t.inner_text('#daysLeft') and not t.text_content('#count') and not t.text_content('#turns')
  if not errors:
   t.select_option('#language','ar')
   t.set_viewport_size({'width':390,'height':844})
   t.fill('#birth','2000-02-29');t.click('#form button')
   t.evaluate("document.getElementById('milestone').scrollIntoView()")
   pos=t.evaluate('scrollY')
   t.wait_for_timeout(1600)
   assert abs(t.evaluate('scrollY')-pos)<=1
   t.click('#monthTitle');assert not t.evaluate("document.getElementById('monthView').open")
   t.click('[data-which=today]');assert not t.evaluate("document.getElementById('monthView').open")
   t.click('#goTimeline');assert t.evaluate('document.activeElement.id')=='storyTitle'
   t.click('#reset');t.fill('#birth','2099-01-01');t.click('#form button')
   assert t.inner_text('#msg') and t.is_hidden('#results') and t.locator('[data-also]').count()==0
   t.fill('#birth','2001-01-31');t.click('#form button')
   t.click('#pair');assert t.locator('[data-also]').count()==0 and t.is_hidden('#grid')
   t.fill('#other','2002-02-01');t.click('#form button')
   assert t.is_visible('#gap') and t.is_hidden('#birthdayStrip')
  b.close()
 print('Scroll report',len(rows),'layouts',len(errors),'issues',errors[:2])
 assert not errors and len(rows)==68
if __name__=='__main__':main()
