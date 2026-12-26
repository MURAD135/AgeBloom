"""Exercise the age result while the Android renderer has not yet acknowledged the visible page.
A focus on the activated button must not overtake the answer. Late replies cannot reclaim focus.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

DOC = Path(__file__).with_name('index.html')
URL = 'https://appassets.androidplatform.net/'
actions = ('confirm', 'repeat', 'next', 'leave', 'type', 'pointer', 'key', 'move', 'hide',
           'select', 'screen', 'reset', 'modal', 'back', 'silent')
errors = []
completed = 0
with sync_playwright() as engine:
    browser = engine.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    for width, height in [(392, 760), (1280, 800)]:
        p = browser.new_page(offline=True, viewport=dict(width=width, height=height), reduced_motion='reduce')
        p.set_default_timeout(5000)
        p.on('pageerror', lambda e: errors.append(('runtime', type(e).__name__)))

        def local(route):
            if route.request.url != URL:
                errors.append(('network', route.request.resource_type))
                route.abort()
            else:
                route.fulfill(path=DOC,content_type='text/html; charset=utf-8')

        p.route('**/*', local)
        p.goto(URL)
        p.evaluate("""() => new Promise(resolve=>{
            const ch=new MessageChannel();
            const send=(type,payload)=>ch.port1.postMessage(JSON.stringify({type,payload}));
            const sent=[];
            window.testHost={send,sent};
            ch.port1.onmessage=e=>{
                const packet=JSON.parse(e.data);
                if(packet.type==='status')resolve();
                if(packet.type==='answerFrame')sent.push(packet);
            };
            window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[ch.port2]}));
            send('book',{book:{version:1,rev:'',people:[]},options:{}});
        })""")
        for lang in ['ar', 'en']:
            p.select_option('#language', lang)
            for pair in (False, True):
                for step in actions:
                    if step == 'back' and (width > 400 or pair):
                        continue
                    result = p.evaluate("""async ([pair,step])=>{
                        const frame=()=>new Promise(r=>requestAnimationFrame(r));
                        const wait=async(n=4)=>{while(n-->0)await frame()};
                        const {send,sent}=window.testHost;
                        const reply=id=>send('answerFrame',id);
                        document.querySelector('dialog[open]')?.close();
                        $('single').click();$('reset').click();
                        if(pair)$('pair').click();
                        const h=pair?$('gapAge'):$('age');
                        await wait(2);
                        const moves=[];
                        const note=()=>moves.push({visible:visible(),y:scrollY,when:performance.now()});
                        const visible=()=>{
                            const b=h.getBoundingClientRect();
                            return b.top>=-1 && b.bottom<=innerHeight+1 && b.height>0 && h.textContent.length>0;
                        };
                        sent.length=0;
                        h.addEventListener('focus',note);
                        try{
                            const go=$('example');
                            go.focus();go.click();
                            const immediate=visible();
                            const y=scrollY;
                            await wait();
                            if(!immediate||!visible())return 'not visible';
                            if(moves.length)return 'focus before native draw';
                            if(sent.length!==1)return 'missing frame request';
                            const token=sent[0].payload;
                            if(!Number.isSafeInteger(token)||token<=0||Object.keys(sent[0]).sort().join()!=='payload,type')
                                return 'unexpected request data';
                            if(step==='silent'){
                                await new Promise(r=>setTimeout(r,1250));await wait();
                                if(moves.length!==1||!moves[0].visible)return 'missing local fallback';
                            }
                            if(step==='next')go.click();
                            if(step==='modal')$('aboutOpen').click();
                            if(step==='next'||step==='modal')await wait(2);
                            if(step==='leave')$('birth').focus({preventScroll:true});
                            if(step==='type')$('birth').dispatchEvent(new Event('input',{bubbles:true}));
                            if(step==='select')$('birth').dispatchEvent(new Event('change',{bubbles:true}));
                            if(step==='pointer')document.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
                            if(step==='key')document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));
                            if(step==='screen')window.dispatchEvent(new Event('pagehide'));
                            if(step==='hide')document.dispatchEvent(new Event('visibilitychange'));
                            if(step==='move'){if(pair)document.dispatchEvent(new WheelEvent('wheel',{deltaY:90,bubbles:true}));
                              else{scrollTo(0,document.body.scrollHeight);await wait(2);scrollTo(0,y);await wait(2)}}
                            if(step==='reset')$('reset').click();
                            if(step==='back'&&!bloomBack())return 'not back';
                            reply(String(token));reply(token+10000);reply(null);reply({token});
                            await wait();
                            if(moves.length&&step!=='silent')return 'malformed receipt';
                            reply(token);reply(token);
                            await wait(6);
                            if(step==='next'){
                                if(moves.length||sent.length!==2||sent[1].payload===token)return 'overtaken';
                                reply(sent[1].payload);await wait(6);
                            }
                            if(['confirm','repeat','next','silent'].includes(step)){
                                if(moves.length!==1||!moves[0].visible||Math.abs(y-moves[0].y)>1||document.activeElement!==h)
                                    return 'not one visible answer';
                                if(step==='repeat'){
                                    go.click();await wait();
                                    if(moves.length!==1||sent.length!==2)return 'early repeated';
                                    reply(sent[1].payload);await wait(6);
                                    if(moves.length!==2||!moves[1].visible)return 'repeated';
                                }
                                return 'ok';
                            }
                            if(step==='modal'&&!$('about').open)return 'dialog did not open';
                            if(step==='leave'&&document.activeElement!==$('birth'))return 'field lost focus';
                            return moves.length===0&&document.activeElement!==h?'ok':'late focus';
                        }finally{
                            h.removeEventListener('focus',note);
                            document.querySelector('dialog[open]')?.close();
                            $('reset').click()
                        }
                    }""", [pair,step])
                    if result != 'ok':
                        errors.append((width,lang,pair,step,result))
                    completed += 1
        p.close()
    browser.close()
print('Host frame controls', completed, 'failures', len(errors), errors[:4])
assert completed == 114 and not errors
