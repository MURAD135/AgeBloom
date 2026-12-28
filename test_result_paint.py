"""The leading birthday accent must keep its direction, rounded corners and exact content box."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

document=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
issues=[]
checks=0
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for width,height in [(320,610),(393,680),(800,1000),(1280,800)]:
        page=browser.new_page(viewport={'width':width,'height':height},offline=True,reduced_motion='reduce',timezone_id='Asia/Baghdad')
        page.on('pageerror',lambda e:issues.append(('runtime',type(e).__name__)))
        page.on('request',lambda r:issues.append(('request',r.resource_type)) if r.url.startswith('http') else None)
        page.clock.set_fixed_time('2026-12-28T12:00:00Z')
        page.goto(document)
        langs=page.evaluate('Object.keys(catalog)')
        assert len(langs)==17
        for lang in langs:
            states=page.evaluate("""lang=>{
              $('language').value=lang;
              refreshLanguage();
              $('example').click();
              const failures=[];
              const r=$('birthdayStrip');
              const control=document.createElement('style');
              control.textContent='#birthdayStrip{margin-inline-start:0!important;border-inline-start:5px solid var(--active)!important;box-shadow:none!important}';
              const dims=el=>{const b=el.getBoundingClientRect();return [b.left,b.top,b.width,b.height]};
              const elements=['age','birthday','celebrate','turns','count','daysLeft','totals','calendars','history','math'];
              const measure=()=>elements.flatMap(id=>dims($(id))).concat(document.documentElement.scrollHeight);
              const rtl=['ar','ckb'].includes(lang);
              for(const palette of ['leaf','iris','sea'])for(const night of [false,true]){
                document.documentElement.dataset.tone=palette;dark(night);
                const before=measure(),b=dims(r),css=getComputedStyle(r);
                const colour=getComputedStyle($('makeCard')).backgroundColor;
                const problems=[];
                if(css.direction!==(rtl?'rtl':'ltr'))problems.push('direction');
                if(css.borderRadius!=='19px'||css.borderInlineStartWidth!=='1px'||css.marginInlineStart!=='4px')problems.push('outline');
                if(!css.boxShadow.includes(colour)||!css.boxShadow.endsWith((rtl?' ':' -')+'4px 0px 0px 0px'))problems.push('accent');
                if(!getComputedStyle($('summary')).backgroundImage.includes('linear-gradient'))problems.push('gradient');
                if(!r.offsetHeight||!$('birthday').textContent||!$('count').textContent||!$('age').textContent)problems.push('content');
                document.head.appendChild(control);
                const original=measure(),box=dims(r);
                control.remove();
                if(original.some((v,i)=>Math.abs(v-before[i])>.01))problems.push('content geometry');
                if(Math.abs(b[0]-(rtl?0:4)-box[0])>.01||b[1]!==box[1]||b[2]+4!==box[2]||b[3]!==box[3])problems.push('outer bounds');
                if(r.scrollWidth>r.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)problems.push('overflow');
                if(problems.length)failures.push([lang,palette,night,problems]);
              }
              return failures;
            }""",lang)
            issues.extend((width,v) for v in states)
            checks+=6
        page.emulate_media(forced_colors='active')
        for lang in ('ar','en'):
            contrast=page.evaluate("""lang=>{
              $('language').value=lang;refreshLanguage();
              const css=getComputedStyle($('birthdayStrip'));
              return [matchMedia('(forced-colors:active)').matches,css.marginInlineStart,css.borderInlineStartWidth,
                      css.boxShadow,css.direction,document.documentElement.scrollWidth<=innerWidth+1]
            }""",lang)
            if contrast!=[True,'0px','5px','none','rtl' if lang=='ar' else 'ltr',True]:
                issues.append((width,'high contrast',lang,contrast))
        page.close()
    browser.close()
print('Birthday paint',checks,'cases',len(issues),'failures',issues[:3])
assert checks==408 and not issues
