"""Exercise the embedded Android page at its private origin, including cancelled focus handoffs.
This simulates document timing only. The reader and its gesture order must also be tested on Android.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

ORIGIN = 'https://appassets.androidplatform.net/'
SOURCE = Path(__file__).with_name('index.html').read_bytes()

def main():
    errors = []
    normal = interrupted = 0
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
        for w, h in [(360, 640), (1280, 800)]:
            page = browser.new_page(viewport=dict(width=w, height=h), offline=True, reduced_motion='reduce')
            page.on('pageerror', lambda e: errors.append(type(e).__name__))
            def route(request):
                if request.request.url != ORIGIN:
                    errors.append('unexpected request')
                    request.abort()
                else:
                    request.fulfill(status=200, content_type='text/html; charset=utf-8', body=SOURCE)
            page.route('**/*', route)
            page.goto(ORIGIN)
            langs = page.evaluate("()=>androidBook&&Object.keys(catalog)")
            assert len(langs) == 17
            for lang in langs:
                page.evaluate("lang=>{languageSelect.value=lang;refreshLanguage()}", lang)
                for pair in (False, True):
                    trials = ['plain', 'submit', 'repeat']
                    if lang in ('ar','ckb','en','de'):
                        trials += ['change', 'pagehide', 'visibility', 'reset', 'focus', 'open', 'tab', 'reselect', 'input', 'pointer', 'key', 'scroll']
                        if w == 360:
                            trials.append('return')
                    for trial in trials:
                        checks = page.evaluate("""async ([pair,trial])=>{
                          const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
                          document.querySelector('dialog[open]')?.close();
                          $('single').click();$('reset').click();
                          if(pair)$('pair').click();
                          await frame();
                          const el=$(pair?'gapAge':'age'),moves=[];
                          const seen=()=>{const b=el.getBoundingClientRect();
                            return b.width>0&&b.height>0&&b.top>=-1&&b.bottom<=innerHeight+1
                              &&!!el.textContent.trim()};
                          const pressed=trial==='submit'?$('form').querySelector('button'):$('example');
                          if(trial==='repeat'){
                            pressed.click();
                            await frame();await frame();await frame();await frame();
                            if(document.activeElement!==el)return {first:false};
                          }else pressed.focus();
                          if(trial==='submit'){
                            $('birth').value='2000-02-29';
                            if(pair)$('other').value='2003-05-01'
                          }
                          let sameTurn=true;
                          const note=()=>moves.push({sameTurn,visible:seen(),current:document.activeElement===el});
                          el.addEventListener('focus',note);
                          try {
                            pressed.click();
                            const shown=seen(),y=scrollY;
                            sameTurn=false;
                            if(trial==='plain'||trial==='submit'||trial==='repeat'){
                              await frame();await frame();await frame();await frame();
                              return {shown,afterActivation:moves.length===1&&!moves[0].sameTurn,
                                focused:moves[0]?.current&&document.activeElement===el,
                                visible:moves[0]?.visible&&seen(),stationary:Math.abs(y-scrollY)<2}
                            }
                            if(trial==='change'){
                              $('birth').value='2000-03-01';
                              $('birth').dispatchEvent(new Event('change',{bubbles:true}));
                            }
                            if(trial==='pagehide')window.dispatchEvent(new Event('pagehide'));
                            if(trial==='visibility')document.dispatchEvent(new Event('visibilitychange'));
                            if(trial==='return'){
                              if(y<=20||!bloomBack())return {back:false,y};
                              await frame();await frame();await frame();await frame();
                              return {shown,back:moves.length===0&&document.activeElement===pressed.closest('.hero').querySelector('form button')}
                            }
                            if(trial==='reset')$('reset').click();
                            if(trial==='focus')$('birth').focus({preventScroll:true});
                            if(trial==='open')$('aboutOpen').click();
                            if(trial==='tab')$(pair?'single':'pair').click();
                            if(trial==='input'){
                              $('birth').value='2000-03-01';
                              $('birth').dispatchEvent(new Event('input',{bubbles:true}));
                            }
                            if(trial==='pointer')document.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
                            if(trial==='key')document.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',bubbles:true}));
                            if(trial==='scroll'){
                              if(!pair)scrollTo(0,document.body.scrollHeight);
                              else document.dispatchEvent(new WheelEvent('wheel',{deltaY:123,bubbles:true}));
                            }
                            if(trial==='reselect')$('example').click();
                            await frame();await frame();await frame();await frame();
                            if(trial==='reselect')return {shown,latest:moves.length===1&&seen()&&document.activeElement===el};
                            return {shown,cancelled:moves.length===0&&document.activeElement!==el,
                              dialog:trial!=='open'||$('about').open,
                              focus:trial!=='focus'||document.activeElement===$('birth')};
                          }finally{
                            el.removeEventListener('focus',note);
                            document.querySelector('dialog[open]')?.close();
                            $('reset').click();
                          }
                        }""",[pair,trial])
                        if trial in ('plain','submit','repeat'):
                            normal += 1
                        else:
                            interrupted += 1
                        if not all(checks.values()):
                            errors.append([w,lang,pair,trial,checks])
            page.close()
        browser.close()
    print('Android focus delivery',normal,'requested',interrupted,'interruptions',len(errors),'issues',errors[:4])
    assert normal == 204 and interrupted == 200 and not errors

if __name__ == '__main__':
    main()
