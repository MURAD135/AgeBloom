"""A completed scroll must reach a ready Android address book before the 120 ms fallback."""
from datetime import datetime
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

origin = "https://appassets.androidplatform.net/"
web = Path(__file__).with_name("index.html")
failures = []
checks = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    for zone in ("Asia/Baghdad", "America/New_York"):
        page = browser.new_page(timezone_id=zone, reduced_motion="reduce")
        page.set_default_timeout(4500)
        page.on("pageerror", lambda e: failures.append(type(e).__name__))
        page.clock.install(time=datetime.fromisoformat("2026-12-20T10:10:01+00:00"))
        page.clock.pause_at(datetime.fromisoformat("2026-12-20T10:10:02+00:00"))
        page.route("**/*", lambda r: r.fulfill(path=web, content_type="text/html; charset=utf-8")
                   if r.request.url == origin else r.abort())
        page.goto(origin)
        page.evaluate("""() => new Promise(resolve => {
          const channel = new MessageChannel();
          window.offsets = [];
          channel.port1.onmessage = event => {
            const msg = JSON.parse(event.data);
            if (msg.type === 'position') offsets.push([msg.payload.section, msg.payload.y]);
            if (msg.type === 'status') resolve();
            if (msg.type === 'ack') window.done();
          };
          window.sync = () => new Promise(done => {
            window.done = done;
            channel.port2.postMessage(JSON.stringify({type:'ack'}));
          });
          window.moveToY = y => {
            Object.defineProperty(window, 'scrollY', {configurable:true, value:y});
            window.dispatchEvent(new Event('scroll'));
          };
          window.endScroll = () => document.dispatchEvent(new Event('scrollend', {bubbles:true}));
          window.dispatchEvent(new MessageEvent('message', {data:'AgeBloom/1', ports:[channel.port2]}));
          channel.port1.postMessage(JSON.stringify({type:'book', payload:{book:{version:1,rev:'',people:[]},options:{}}}));
        })""")

        def act(script):
            page.evaluate("async () => {await sync(); offsets.length=0; " + script + "}")

        def verify(label, expected, ms=0):
            if ms:
                page.clock.run_for(ms)
            got = page.evaluate("async () => {await sync(); return offsets.slice()}")
            checks.append((zone, label))
            if got != expected:
                failures.append((zone, label, got[:3]))

        act("moveToY(40);endScroll()")
        verify("calculator does not need immediate delivery", [])
        verify("calculator fallback", [["single", 40]], 150)
        act("panel('people')")
        act("for(let y=1;y<=413;y++)moveToY(y)")
        verify("coalesce motion", [])
        page.evaluate("endScroll()")
        verify("before any timer", [["people", 413]])
        page.evaluate("endScroll()")
        verify("no repeat", [["people", 413]], 150)
        act("moveToY(207);endScroll()")
        verify("return upward before recreation", [["people", 207]])
        page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
        verify("hide after completion", [["people", 207]], 1800)
        act("moveToY(27);endScroll()")
        verify("late event", [], 1800)
        act("dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));moveToY(87)")
        verify("engine without scrollend", [["people", 87]], 150)
        act("moveToY(100);failedRead();endScroll()")
        verify("stale position discarded", [], 150)
        page.close()
    browser.close()
print("Completed scroll", len(checks), "checks", len(failures), "failures", failures[:6])
assert len(checks) == 20 and not failures
