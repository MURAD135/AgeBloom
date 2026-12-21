"""Closing About must not undo the user's next focus move or activate the wrong button."""
from collections import Counter
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

doc = (Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
issues = []
scenarios = 0
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    for width,height in [(320,720),(1280,800)]:
        page=browser.new_page(viewport=dict(width=width,height=height),offline=True,reduced_motion='reduce')
        page.set_default_timeout(5000)
        page.on('pageerror',lambda e: issues.append(('page',type(e).__name__)))
        page.on('request',lambda r: issues.append(('external',r.resource_type)) if r.url.startswith(('http:','https:')) else None)
        page.goto(doc)
        langs=page.evaluate('Object.keys(catalog)')
        assert len(langs)==17
        for lang in langs:
            page.select_option('#language',lang)
            for opener in ('aboutOpen','aboutLink'):
                # A reader may activate a button without moving DOM focus first.
                # Schedule a new choice before the queued close event.
                for command in ('button','back'):
                    bad=page.evaluate("""async ([opener,command])=>{
                      const modal=$('about'), trigger=$(opener), errors=[];
                      const done=()=>new Promise(resolve=>modal.addEventListener('close',resolve,{once:true}));
                      function dismiss(){
                        if(command==='button')$('closeAbout').click();
                        else if(!bloomBack())errors.push('back');
                        if(modal.open)errors.push('still open');
                      }
                      $('birth').focus();
                      trigger.click();
                      if(!modal.open)errors.push('open');
                      $('policy').open=true;
                      const first=done();
                      dismiss();
                      if(document.activeElement!==trigger)errors.push('immediate return');
                      await first;
                      if(document.activeElement!==trigger||$('policy').open)errors.push('ordinary return');

                      trigger.focus();
                      trigger.click();
                      const second=done();
                      dismiss();
                      $('example').focus();
                      if(document.activeElement!==$('example'))errors.push('next not active');
                      await second;
                      if(document.activeElement!==$('example'))errors.push('lost next control');

                      trigger.click();
                      const third=done();
                      dismiss();
                      $('example').click();
                      await third;
                      if(document.activeElement!==$('age')||!$('age').textContent||modal.open)errors.push('lost result');
                      $('reset').click();
                      return errors
                    }""",[opener,command])
                    issues.extend((lang,width,opener,command,value) for value in bad)
                    scenarios+=3
        page.close()
    browser.close()
print('About return',scenarios,'scenarios',len(issues),'issues',dict(Counter(i[-1] for i in issues)),issues[:3])
assert scenarios==408 and not issues
