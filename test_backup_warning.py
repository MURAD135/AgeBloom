"""A blank passphrase must not leave the cancel action behind the on-screen keyboard."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    root = Path(__file__).resolve().parent
    locales = sorted(p.stem for p in (root/'web').glob('*.json'))
    assert len(locales) == 17
    problems, faults = [], []
    total = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
        for w,h in [(393,382), (411,520), (360,350), (651,191), (914,107)]:
            page = browser.new_page(viewport={'width':w,'height':h}, offline=True, reduced_motion='reduce')
            page.on('request',lambda r:faults.append('network') if r.url.startswith(('http:','https:')) else None)
            page.on('pageerror',lambda e:faults.append('runtime'))
            page.on('download',lambda _:faults.append('download'))
            page.on('filechooser',lambda _:faults.append('chooser'))
            page.goto((root/'index.html').as_uri())
            for lang in locales:
                for dark in [False, True]:
                    page.evaluate("""([lang,dim])=>{
                        $('language').value=lang;$('language').onchange();
                        if(document.documentElement.classList.contains('dark')!==dim)$('theme').click();
                        $('peopleTab').click();
                    }""",[lang,dark])
                    for action in ('exportBook','importBook'):
                        failures = page.evaluate("""async action=>{
                            const d=$('vault'), e=$('pass'), error=$('vaultStatus'), cancel=d.querySelector('[data-close]');
                            const ops=[$('exportBook'),$('importBook'),cancel];
                            const pause=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                            const same=JSON.stringify(snapshot);
                            $('backupOpen').click();await pause();
                            e.focus();$(action).click();await pause();
                            const issues=[];
                            function bounds(){
                                const box=d.getBoundingClientRect(), top=Math.max(0,box.top+d.clientTop);
                                return [top,Math.min(innerHeight,box.top+d.clientTop+d.clientHeight)];
                            }
                            function inView(x){
                                const b=x.getBoundingClientRect(),[top,bot]=bounds();
                                const at=document.elementFromPoint((b.left+b.right)/2,(b.top+b.bottom)/2);
                                return b.top>=top-1 && b.bottom<=bot+1 && b.left>=0 && b.right<=innerWidth+1 &&
                                  b.width>=47 && b.height>=47 && at && x.contains(at) && !x.disabled;
                            }
                            if(!d.open || document.activeElement!==e || e.value || e.getAttribute('aria-invalid')!=='true' ||
                               !error.textContent.trim() || error.textContent!==copy.passLength ||
                               e.getAttribute('aria-describedby')!==error.id || error.getAttribute('role')!=='status')
                               issues.push('feedback');
                            if(!inView(e))issues.push('input');
                            if(d.scrollWidth>d.clientWidth || ops.some(b=>b.scrollWidth>b.clientWidth+1))issues.push('overflow');
                            if(innerHeight>=382) {
                                const [top,bot]=bounds(), s=error.getBoundingClientRect();
                                if(s.top<top-1 || s.bottom>bot+1)issues.push('message');
                                for(const b of ops)if(!inView(b))issues.push(b.id||'cancel');
                            }
                            for(const b of ops) {
                                b.scrollIntoView({block:'center',behavior:'instant'});
                                if(!inView(b))issues.push('cannot reach '+(b.id||'cancel'));
                            }
                            if(JSON.stringify(snapshot)!==same || !$('review').hidden ||
                               !$('restoreCheck').hidden || $('pick').files.length)issues.push('unexpected change');
                            e.value='x';e.dispatchEvent(new InputEvent('input',{bubbles:true}));
                            if(e.hasAttribute('aria-invalid') || error.textContent.trim())issues.push('stale feedback');
                            cancel.click();await pause();
                            if(d.open || e.value || JSON.stringify(snapshot)!==same)issues.push('dismiss');
                            return issues;
                        }""", action)
                        total += 1
                        if failures:
                            problems.append((w,h,lang,dark,action,failures))
                    page.evaluate("$('single').click()")
            page.close()
        browser.close()
    print('Backup validation',total,'cases',len(problems),'failures',len(faults),'unexpected events',problems[:5],flush=True)
    assert total==340 and not faults and not problems

if __name__=='__main__':
    main()
