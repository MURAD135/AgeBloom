"""Late scroll events must not wake a hidden page or lose the final pending Android position."""
from datetime import datetime
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

web = Path(__file__).with_name("index.html").resolve()
origin = "https://appassets.androidplatform.net/"
errors, results = [], []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    for zone in ("Asia/Baghdad", "America/New_York"):
        for native in (False, True):
            page = browser.new_page(timezone_id=zone, reduced_motion="reduce")
            page.set_default_timeout(4000)
            page.on("pageerror",lambda e: errors.append(type(e).__name__))
            page.clock.install(time=datetime.fromisoformat("2026-12-15T12:05:09+00:00"))
            page.clock.pause_at(datetime.fromisoformat("2026-12-15T12:05:10+00:00"))
            page.add_init_script("""{
                window.fired=[];window.saved=[];
                for(const api of ['setTimeout','setInterval']){
                  const schedule=window[api].bind(window);
                  window[api]=(f,ms,...args)=>schedule(typeof f==='function'?function(...params){
                    fired.push([f.name,ms]);return f(...params)
                  }:f,ms,...args)
                }
                window.moveToForTest=y=>{
                  Object.defineProperty(window,'scrollY',{configurable:true,value:y});
                  window.dispatchEvent(new Event('scroll'))
                };
                window.becameHidden=hide=>{
                  if(hide)Object.defineProperty(document,'hidden',{configurable:true,value:true});
                  else delete document.hidden;
                  document.dispatchEvent(new Event('visibilitychange'))
                };
            }""")
            if native:
                page.route("**/*",lambda r:r.fulfill(path=web,content_type="text/html; charset=utf-8")
                           if r.request.url==origin else r.abort())
            else:
                page.context.set_offline(True)
                page.on("request",lambda r: errors.append("external") if r.url.startswith("http") else None)
            page.goto(origin if native else web.as_uri())
            if native:
                page.evaluate("""()=>new Promise(resolve=>{
                  const channel=new MessageChannel();
                  channel.port1.onmessage=e=>{
                    const m=JSON.parse(e.data);
                    if(m.type==='position')saved.push(m.payload.y);
                    if(m.type==='status')resolve();
                    if(m.type==='barrier')window.finishBarrier()
                  };
                  window.barrier=()=>new Promise(done=>{
                    window.finishBarrier=done;
                    channel.port2.postMessage(JSON.stringify({type:'barrier'}))
                  });
                  window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[channel.port2]}));
                  channel.port1.postMessage(JSON.stringify({type:'book',
                    payload:{book:{version:1,rev:'',people:[]},options:{}}}))
                })""")
            else:
                page.evaluate("window.barrier=()=>Promise.resolve()")

            def begin(script):
                page.evaluate("()=>barrier()")
                page.evaluate("()=>{fired.length=saved.length=0;"+script+"}")

            def expect(stage, ms, calls, offsets):
                page.clock.run_for(ms)
                page.evaluate("()=>barrier()")
                fired, saved = page.evaluate("()=>[fired,saved]")
                results.append((zone,native,stage))
                if len(fired)!=calls or saved!=offsets:
                    errors.append((zone,native,stage,fired[:3],saved[:4]))

            begin("for(let y=1;y<=20;y++)moveToForTest(y)")
            expect("coalesce", 170, int(native), [20] if native else [])
            for kind in ("hide","back"):
                hide="becameHidden(true)" if kind=="hide" else "dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))"
                show="becameHidden(false)" if kind=="hide" else "dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))"
                begin("moveToForTest(44);moveToForTest(45);"+hide)
                expect(kind+"-pending", 90000, 0, [45] if native else [])
                begin("for(let n=0;n<30;n++)moveToForTest(n+50)")
                expect(kind+"-late", 90000, 0, [])
                begin(show+";moveToForTest(88)")
                expect(kind+"-return", 170, int(native), [88] if native else [])
            if native:
                begin("moveToForTest(101);failedRead();moveToForTest(102)")
                expect("unavailable book", 170, 0, [])
            page.close()
    browser.close()
print("Position lifecycle",len(results),"checks",len(errors),"failures",errors[:5])
assert len(results)==30 and not errors
