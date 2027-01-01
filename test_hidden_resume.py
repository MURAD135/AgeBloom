"""Avoid updating an inert result on same-day resumes, recalculate synchronously when visible.
These are DOM mutations under a controlled clock, not CPU, power or PSS estimates."""
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys

url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
issues=[]
cycles=0
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for zone,offset,language in [('Asia/Baghdad','+03:00','ar'),('America/New_York','-05:00','en')]:
        for section in ['people','duration']:
            t=b.new_page(reduced_motion='reduce',offline=True)
            clock_zone=t.context.new_cdp_session(t)
            clock_zone.send('Emulation.setTimezoneOverride',{'timezoneId':zone})
            t.on('pageerror',lambda e:issues.append(type(e).__name__))
            t.clock.install(time=datetime.fromisoformat('2027-01-01T23:52:49'+offset))
            t.clock.pause_at(datetime.fromisoformat('2027-01-01T23:52:50'+offset))
            t.goto(url)
            t.evaluate("""([code,section])=>{
              $('language').value=code;refreshLanguage();
              $('example').click();
              window.measure=new MutationObserver(rows=>window.changes+=rows.length);
              window.changes=0;
              for(const n of [...cells,$('count'),$('percent')])measure.observe(n,{subtree:true,childList:true,characterData:true});
              window.hide=()=>{
                Object.defineProperty(document,'hidden',{value:true,configurable:true});
                document.dispatchEvent(new Event('visibilitychange'));
                if(clockId!==null)throw Error('clock active while hidden')
              };
              window.resume=()=>{
                delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));
                if(clockId===null)throw Error('lost the civil timer')
              };
              window.accurate=()=>{
                const t=Date.now(),secs=Math.floor((t-birth)/1000),dif=Math.ceil((clockBasis.next-t)/1000);
                const hms=[Math.floor(dif/3600)%24,Math.floor(dif/60)%60,dif%60].map(n=>String(n).padStart(2,'0')).join(':');
                return !$('calculator').hidden&&clockFast&&clockId!==null&&
                  Number(cells[5].textContent.replace(/[^0-9]/g,''))===secs&&
                  Number(cells[4].textContent.replace(/[^0-9]/g,''))===Math.floor(secs/60)&&
                  $('count').textContent.endsWith(hms)&&shownDate===iso(new Date())&&$('birth').max===shownDate
              };
              if(!accurate())throw Error('first view');
              panel(section)
            }""",[language,section])
            assert t.evaluate("$('calculator').hidden&&!clockFast")
            for _ in range(24):
                t.evaluate("hide()")
                t.clock.run_for(11700)
                t.evaluate("resume()")
                assert t.evaluate("$('calculator').hidden&&!clockFast&&clockId!==null")
                cycles+=1
            changes=t.evaluate("changes")
            if changes:issues.append([zone,section,'invisible updates',changes])
            assert t.evaluate("()=>{$('single').click();return accurate()}")
            t.clock.run_for(1200)
            if not t.evaluate("accurate()"):
                issues.append([zone,section,'second boundary'])
            t.evaluate("s=>{panel(s);hide()}",section)
            t.clock.run_for(170000)
            t.evaluate("resume()")
            assert t.evaluate("shownDate==='2027-01-02'&&$('birth').max===shownDate")
            assert t.evaluate("()=>{mode(false);return accurate()}")
            # Same offset, different historical zone. A hidden result must still refresh its basis.
            t.evaluate("s=>{panel(s);hide()}",section)
            other='Asia/Riyadh' if language=='ar' else 'America/Lima'
            clock_zone.send('Emulation.setTimezoneOverride',{'timezoneId':other})
            t.evaluate("resume()")
            assert t.evaluate("z=>activeZone===z&&$('assumption').textContent.includes(z)",other)
            assert t.evaluate("()=>{mode(false);return accurate()}")
            t.evaluate("$('reset').click()")
            assert t.evaluate("!birth&&$('results').hidden&&cells.every(n=>!n.textContent)")
            t.close()
    b.close()
print('Hidden resumes',cycles,'issues',issues)
assert cycles==96 and not issues
