"""Focus on repeated activations and Android back. DOM checks complement real reader tests."""
import os, sys
from pathlib import Path
from collections import Counter
from playwright.sync_api import sync_playwright

doc = (Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
failures = []
rows = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    for width,height in [(412,855),(760,335),(1280,800)]:
        page=browser.new_page(viewport=dict(width=width,height=height),reduced_motion="reduce",offline=True)
        page.on("pageerror",lambda e:failures.append(('page',type(e).__name__)))
        page.on("request",lambda r:failures.append(('external',r.resource_type)) if r.url.startswith("http") else None)
        page.set_default_timeout(5000)
        page.goto(doc)
        languages=page.evaluate('Object.keys(catalog)')
        assert len(languages)==17
        for code in languages:
            page.select_option('#language',code)
            for pair in (False,True):
                result=page.evaluate("""async pair=>{
                  const errors=[],checks=[];
                  const check=(key,ok)=>{checks.push(key);if(!ok)errors.push(key)};
                  const frame=async()=>{for(let j=0;j<3;j++)await new Promise(requestAnimationFrame)};
                  const button=$('form').querySelector('button');
                  const target=pair?$('gapAge'):$('age');
                  const onScreen=el=>{
                    const r=el.getBoundingClientRect(),node=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
                    return r.width>0&&r.height>0&&r.top>=-1&&r.bottom<=innerHeight+1&&node&&el.contains(node);
                  };
                  const announced=el=>el.getAttribute('aria-live')!=='off'&&(
                    ['status','alert'].includes(el.getAttribute('role'))||el.tagName==='OUTPUT'||
                    ['polite','assertive'].includes(el.getAttribute('aria-live')));
                  $('single').click();$('reset').click();
                  if(pair)$('pair').click();
                  let hits=0;
                  const mark=()=>hits++;
                  target.addEventListener('focus',mark);
                  try{
                    $('example').click();
                    await frame();
                    const wording=target.textContent;
                    check('initial',wording && hits===1 && document.activeElement===target && onScreen(target));
                    check('no competing ISO output',!announced($('dateHint')) && $('dateHint').textContent.includes('2000-02-29') && $('birth').getAttribute('aria-describedby')==='dateHint');
                    check('no competing calendar',!announced($('dates')));
                    // An accessibility action may activate a visible button without giving
                    // it DOM focus. Do not replace requestSubmit with a pointer click.
                    button.scrollIntoView({block:'center',behavior:'instant'});
                    await frame();
                    $('form').requestSubmit(button);
                    await frame();
                    check('repeat action',hits===2 && document.activeElement===target && onScreen(target) && target.textContent===wording);
                    const scrolled=scrollY>20;
                    if(scrolled){
                      check('back was handled',bloomBack());
                      await frame();
                      check('back to control',document.activeElement===button && onScreen(button));
                    }
                    const before=hits;
                    $('form').requestSubmit(button);
                    await frame();
                    check('submit after back',hits===before+1 && document.activeElement===target && onScreen(target));
                    if(!pair){
                      const today=document.querySelector('[data-which="today"]');
                      today.focus();
                      today.click();
                      check('calendar feedback',announced($('dates')) && today.getAttribute('aria-pressed')==='true' && $('dates').children.length===4);
                      today.scrollIntoView({block:'center',behavior:'instant'});
                      await frame();
                      if(scrollY>20){
                        check('back from calendar',bloomBack());
                        await frame();
                        check('control after calendar',document.activeElement===button && onScreen(button));
                      }
                      $('target').value='2030-02-28';
                      $('target').dispatchEvent(new Event('input',{bubbles:true}));
                      document.querySelector('[data-years="30"]').click();
                      check('direct projections',announced($('future')) && announced($('reach')) && $('future').textContent && $('reach').textContent);
                      $('form').requestSubmit(button);
                      await frame();
                      check('primary result only',['dateHint','dates','future','reach'].every(k=>!announced($(k))) && onScreen(target));
                    }
                    // Closing a modal must come before following a page return.
                    for(const [trigger,dialog] of [['typeDate','entry'],['hijriOpen','lunarDialog']]){
                      const opener=$(trigger);
                      opener.click();
                      check('back closes '+dialog,$(dialog).open && bloomBack() && !$(dialog).open);
                      await frame();
                      check(dialog+' returns to opener',document.activeElement===opener && onScreen(opener));
                    }
                    $('birth').focus();
                    $('birth').value='2001-01-30';
                    $('birth').dispatchEvent(new Event('input',{bubbles:true}));
                    await frame();
                    check('editing keeps focus',document.activeElement===$('birth') && announced($('dateHint')) && $('dateHint').textContent.includes('2001-01-30'));
                    $('birth').value='';
                    $('form').requestSubmit(button);
                    check('validation retained',$('msg').getAttribute('role')==='alert' && $('msg').textContent && $('birth').required);
                    return {errors,checks:checks.length,back:scrolled};
                  }finally{target.removeEventListener('focus',mark)}
                }""",pair)
                failures.extend((code,width,pair,item) for item in result['errors'])
                rows.append((code,width,pair,result['back'],result['checks']))
        page.close()
    browser.close()
print("Repeat result",len(rows),"scenarios",sum(x[3] for x in rows),"back paths",
      sum(x[4] for x in rows),"checks",len(failures),"issues",dict(Counter(x[-1] for x in failures)),failures[:4])
assert len(rows)==102 and not failures
assert all(any(lang==c and was_back and pair==p for lang,_,pair,was_back,_ in rows)
           for c in languages for p in (True,False))
