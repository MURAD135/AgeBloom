"""Account for calendar DOM churn, cache scope, discarded dates and hot navigation."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

url=Path(__file__).resolve().with_name('index.html').as_uri()
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    page=browser.new_page(offline=True,viewport={'width':360,'height':700},timezone_id='Asia/Baghdad')
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    page.on('request',lambda r:errors.append('external') if r.url.startswith('http') else None)
    page.clock.set_fixed_time('2026-12-28T08:22:13Z')
    page.goto(url)
    page.evaluate("$('example').click()")
    outcomes=[]
    for code in page.evaluate('Object.keys(catalog)'):
        page.select_option('#language',code)
        outcome=page.evaluate("""()=>{
          const targets={today:new Date(),birth:new Date(2000,1,29,8,30),next:new Date(2027,1,28)};
          const selectors=['today','next','birth'],click=k=>document.querySelector('[data-which='+k+']').click();
          const read=n=>Array.from(n.children,row=>row.lastElementChild.textContent);
          const expected=Object.fromEntries(selectors.map(k=>[k,systems.map(([sys])=>translated(targets[k],sys))]));
          const same=(n,k)=>JSON.stringify(read(n))===JSON.stringify(expected[k]);
          for(const k of selectors)click(k);
          let created=0,formatters=0,checks=0;
          const make=document.createElement,formatter=Intl.DateTimeFormat;
          document.createElement=function(...args){created++;return make.apply(this,args)};
          Intl.DateTimeFormat=new Proxy(formatter,{construct(t,a){formatters++;return Reflect.construct(t,a)}});
          try{
            for(let n=0;n<10;n++)for(const k of selectors){
              click(k);
              const others=Array.from($('otherDates').children);
              const match=others.every(e=>e.dataset.also!==k&&same(e.lastElementChild,e.dataset.also));
              if(!same($('dates'),k)||!match||others.length!==2||new Set(others.map(e=>e.dataset.also)).size!==2||
                 $('monthTitle').textContent!==fmt(targets[k])||$('monthGrid').querySelector('.chosen').textContent!==String(targets[k].getDate())||
                 document.querySelectorAll('[data-which][aria-pressed=true]').length!==1)throw Error('stale calendar');
              checks++
            }
          }finally{document.createElement=make;Intl.DateTimeFormat=formatter}
          const controls=document.querySelectorAll('#timeline button').length;
          return {checks,created,formatters,controls,dates:dayFormats.size,units:unitFormats.size,numbers:numberFormats.size}
        }""")
        outcomes.append(outcome)
    cleared=page.evaluate("""()=>{
      const ok={};
      $('birth').value='';$('birth').dispatchEvent(new Event('input',{bubbles:true}));
      ok.age=!birth&&$('results').hidden&&!$('age').textContent&&!$('born').textContent&&!$('timeline').children.length&&
       !$('upcoming').children.length&&!$('otherDates').children.length&&!$('lunarAge').textContent&&
       !document.querySelector('#results time[datetime]')&&!$('bar').hasAttribute('aria-valuetext')&&!Array.from(cells).some(e=>e.textContent);
      $('example').click();$('pair').click();$('other').value='2002-04-08';calculate(true);
      $('other').value='';calculate(false);
      ok.comparison=$('gap').hidden&&!$('older').textContent&&!$('gapAge').textContent&&!$('gapDays').textContent;
      $('durationTab').click();$('fromDay').value='2000-02-29';$('toDay').value='2026-12-23';durationResult();
      const present=!$('period').hidden&&!!$('spanAge').textContent;
      $('clearRange').click();
      ok.span=present&&$('period').hidden&&!$('spanAge').textContent&&!$('spanDays').textContent&&!$('spanWeeks').textContent;
      $('single').click();$('example').click();$('reset').click();
      ok.reset=!birth&&!clockBasis&&!monthStarts.size;
      return ok
    }""")
    browser.close()
print('Calendar retention',len(outcomes),sum(m['checks'] for m in outcomes),'maxima',
      {k:max(m[k] for m in outcomes) for k in outcomes[0]},cleared,errors)
assert not errors and len(outcomes)==17 and all(cleared.values())
assert all(m['checks']==30 and m['created']<=240 and m['formatters']==0 and m['controls']>=9
           and m['dates']<=10 and m['units']<=4 and m['numbers']<=1 for m in outcomes)
