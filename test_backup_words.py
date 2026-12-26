"""Keep individual backup button words readable at double text size and a narrow keyboard."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent

def main():
    problems, events = [], []
    locales = sorted(p.stem for p in (ROOT/'web').glob('*.json'))
    assert len(locales)==17
    total = 0
    sizes = [(320,350),(360,350),(393,382),(411,520),(651,191)]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
        for w,h in sizes:
            page = browser.new_page(viewport={'width':w,'height':h}, offline=True, reduced_motion='reduce')
            page.on('request',lambda r: events.append('network') if r.url.startswith(('http:','https:')) else None)
            page.on('pageerror',lambda e: events.append('runtime'))
            page.on('download',lambda e: events.append('download'))
            page.on('filechooser',lambda e: events.append('chooser'))
            page.goto((ROOT/'index.html').as_uri())
            page.evaluate("""()=>{
                const nodes=[document.body,...document.querySelectorAll('main *,dialog *')];
                const sizes=nodes.map(el=>parseFloat(getComputedStyle(el).fontSize));
                nodes.forEach((el,i)=>el.style.fontSize=(sizes[i]*2)+'px');
            }""")
            for locale in locales:
                for dark in (False,True):
                    failed = page.evaluate(r"""async ([language,dim])=>{
                        $('language').value=language;$('language').onchange();
                        if(document.documentElement.classList.contains('dark')!==dim)$('theme').click();
                        const d=$('vault'),field=$('pass'),ops=[$('exportBook'),$('importBook'),d.querySelector('[data-close]')];
                        const book=JSON.stringify(snapshot);
                        const pause=()=>new Promise(end=>requestAnimationFrame(()=>requestAnimationFrame(end)));
                        $('peopleTab').click();$('backupOpen').click();await pause();
                        field.focus();ops[dim?1:0].click();await pause();
                        const bad=[];
                        if(!d.open||document.activeElement!==field||field.value||$('vaultStatus').textContent!==copy.passLength)bad.push('error state');
                        if(d.scrollWidth>d.clientWidth+1)bad.push('width');
                        for(const el of ops){
                            const key=el.id||'cancel';
                            if(el.clientWidth+1<el.scrollWidth||el.offsetWidth<47||el.offsetHeight<47||parseFloat(getComputedStyle(el).fontSize)<28)bad.push('size '+key);
                            const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
                            let node;
                            while((node=walker.nextNode())){
                                for(const match of node.data.matchAll(/\S+/gu)){
                                    const span=document.createRange();
                                    span.setStart(node,match.index);span.setEnd(node,match.index+match[0].length);
                                    const lines=new Set([...span.getClientRects()].filter(r=>r.width>0).map(r=>Math.round(r.top)));
                                    if(lines.size!==1)bad.push('split '+key);
                                }
                            }
                            el.scrollIntoView({block:'center',behavior:'instant'});
                            const box=el.getBoundingClientRect(),x=box.left+box.width/2,y=box.top+box.height/2;
                            if(!el.contains(document.elementFromPoint(x,y))||el.disabled)bad.push('reach '+key);
                        }
                        ops[2].click();await pause();
                        if(d.open||JSON.stringify(snapshot)!==book||field.value||$('pick').files.length)bad.push('cancel');
                        return bad;
                    }""",[locale,dark])
                    total+=1
                    if failed:problems.append([w,h,locale,dark,failed])
            page.close()
        browser.close()
    print('Enlarged backup words',total,'cases',len(problems),'failures',len(events),'unexpected events',problems[:5],flush=True)
    assert total==170 and not problems and not events

if __name__=='__main__':
    main()
