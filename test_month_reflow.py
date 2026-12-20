"""Month digits stay together, align with their weekday and remain inside the card.
Text scaling on the page complements Android font-scale and screen reader trials.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SCALE = """factor=>{
 const nodes=[document.body,...document.querySelectorAll('main *')];
 const sizes=nodes.map(e=>parseFloat(getComputedStyle(e).fontSize));
 nodes.forEach((e,i)=>e.style.fontSize=(factor*sizes[i])+'px');
}"""
CHECK = """date=>{
 const grid=$('monthGrid'), card=$('calendars'), panel=$('monthView');
 const problems=new Set(), box=e=>e.getBoundingClientRect();
 const check=(condition,label)=>{if(!condition)problems.add(label)};
 const [year,m,chosen]=date, current=new Date(year,m-1,chosen,12);
 const firstUTC=new Date(Date.UTC(year,m-1,1));
 const length=new Date(Date.UTC(year,m,0)).getUTCDate();
 let first=lang==='en'?0:['ar','ckb'].includes(lang)?6:1;
 const loc=new Intl.Locale(locale),week=loc.getWeekInfo?.()||loc.weekInfo;
 if(week)first=week.firstDay%7;
 const nodes=Array.from(grid.children);
 const labels=nodes.slice(0,7),days=nodes.slice(7).filter(x=>x.textContent);
 const around=box(card);
 // 20 December 2026 was a Sunday, regardless of which day starts the displayed week.
 const sunday={ar:'ح',ckb:'ی',en:'Su',pt:'D',pl:'ni',tr:'Pz'};
 if(year===2026 && m===12 && chosen===20 && sunday[lang])
  check(labels[(7-first)%7].innerText.trim()===sunday[lang],'Sunday label');
 check(labels.every(e=>e.title.trim()),'unabridged weekday labels');
 check(panel.open && grid.getAttribute('aria-hidden')==='true','presentation grid');
 check($('monthTitle').innerText===fmt(current),'full selected date');
 check(labels.every(e=>e.classList.contains('weekday')),'weekday headings');
 check(new Set(labels.map(e=>e.innerText.trim())).size===7,'ambiguous headings');
 if(lang==='ckb')check(labels.every(e=>/[\u0600-\u06ff]/.test(e.innerText)),'Sorani fallback');
 check(nodes.length===7+(firstUTC.getUTCDay()-first+7)%7+length,'weekday offset');
 check(days.length===length,'days');
 check(grid.querySelectorAll('.chosen').length===1&&days[chosen-1]?.classList.contains('chosen'),'chosen day');
 check(document.documentElement.scrollWidth<=innerWidth+1,'page overflow');
 for(const e of [grid,panel,card]){
  check(e.scrollWidth<=e.clientWidth+1,e.id+' overflow');
  check(box(e).left>=-1&&box(e).right<=innerWidth+1,e.id+' viewport');
 }
 for(const e of [...labels,...days]){
  const r=document.createRange();
  const rect=box(e);
  const text=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
  const visible=[];
  let part;
  while((part=text.nextNode())){
   r.selectNodeContents(part);
   visible.push(...[...r.getClientRects()].filter(v=>v.height&&v.width));
  }
  const lines=new Set(visible.map(v=>Math.round(v.top)));
  const role=e.classList.contains('weekday')?'label':e.classList.contains('chosen')?'selected':'number';
  check(!!e.innerText.trim() && lines.size===1,role+' split');
  check(visible.every(x=>x.left>=rect.left-1&&x.right<=rect.right+1),role+' outside cell');
  check(rect.left>=around.left&&rect.right<=around.right,role+' outside card');
 }
 for(let j=1;j<labels.length;j++){
  const a=box(labels[j-1]),b=box(labels[j]);
  check(document.documentElement.dir==='rtl'?b.right<a.left:b.left>a.right,'reading direction');
 }
 for(let i=0;i<days.length;i++){
  const cell=days[i], weekday=new Date(Date.UTC(year,m-1,i+1)).getUTCDay();
  const header=box(labels[(weekday-first+7)%7]);
  check(cell.innerText===String(i+1),'day sequence');
  check(Math.abs(box(cell).x-header.x)<1,'wrong weekday column');
 }
 return [...problems];
}"""
def run():
    issues,errors=[],[]
    count=0
    numbers=0
    with sync_playwright() as driver:
        b=driver.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),chromium_sandbox=True)
        for width,height in [(320,700),(393,800),(800,1280),(1140,720),(1280,800)]:
            t=b.new_page(timezone_id='Asia/Baghdad',locale='en-US',viewport=dict(width=width,height=height),
                         reduced_motion='reduce',color_scheme='dark' if width in (320,1280) else 'light')
            t.on('pageerror',lambda e:errors.append(type(e).__name__))
            t.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
            t.set_default_timeout(5000)
            for lang in ['ar','ckb','en','pt','pl','tr']:
                for factor in (1,2):
                    for y,m,d in [(2026,12,20),(2000,2,29),(2023,1,31)]:
                        t.goto((ROOT/'index.html').as_uri())
                        t.select_option('#language',lang)
                        t.evaluate("""([y,m,d])=>{
                         monthView(new Date(y,m-1,d,12));
                         $('monthView').open=true;
                        }""",[y,m,d])
                        if factor==2:t.evaluate(SCALE,2)
                        result=t.evaluate(CHECK,[y,m,d])
                        if result:issues.append([width,lang,factor,d,result])
                        count+=1
            for lang in ['ar','en','pl']:
                for oldest in (False,True):
                    t.goto((ROOT/'index.html').as_uri())
                    t.select_option('#language',lang)
                    if oldest:
                        t.fill('#birth','1800-01-01')
                        t.locator('#form button').click()
                    else:
                        t.click('#example')
                    t.wait_for_selector('#grid .tile b')
                    t.evaluate(SCALE,2)
                    result=t.evaluate("""()=>{
                     const tiles=[...document.querySelectorAll('#grid .tile b')];
                     return tiles.length===6 && tiles.every(e=>{
                      const r=document.createRange();
                      r.selectNodeContents(e);
                      const pieces=[...r.getClientRects()].filter(x=>x.width&&x.height);
                      const box=e.getBoundingClientRect();
                      return e.textContent && new Set(pieces.map(p=>Math.round(p.y))).size===1 &&
                       pieces.every(p=>p.left>=box.left-1&&p.right<=box.right+1) && box.right<=innerWidth+1 && box.left>=-1;
                     });
                    }""")
                    if not result:issues.append([width,lang,oldest,'split quantity'])
                    numbers+=1
            t.close()
        b.close()
    print('Month layout',count,'cases',numbers,'number panels',len(issues),'failures',issues[:6],errors[:3])
    assert count==180 and numbers==30 and not issues and not errors

if __name__=='__main__':
    run()
