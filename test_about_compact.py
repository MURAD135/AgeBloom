"""Short phone. Check rendered hit targets as well as the scroll boundary."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright

url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
errors=[]
count=0
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for w,h in [(393,638),(360,590),(320,480),(760,335),(1280,800)]:
        page=browser.new_page(viewport={'width':w,'height':h},offline=True,has_touch=True,reduced_motion='reduce')
        page.on('pageerror',lambda e:errors.append(('runtime',type(e).__name__)))
        page.goto(url)
        langs=page.evaluate('Object.keys(catalog)')
        assert len(langs)==17
        for lang in langs:
            for scheme in ['light','dark']:
                state=page.evaluate("""async ([language,scheme])=>{
                  $('language').value=language;refreshLanguage();dark(scheme==='dark');
                  const dialog=$('about'),close=$('closeAbout'),policy=$('policy');
                  $('aboutOpen').click();
                  const shown=el=>{
                    const r=el.getBoundingClientRect(),x=r.left+r.width/2;
                    return [r.top+2,r.bottom-2].every(y=>el.contains(document.elementFromPoint(x,y)))
                  };
                  const issues=[];
                  if(!shown(close)||close.getBoundingClientRect().height<47)issues.push('initial close');
                  if(!shown($('aboutTitle')))issues.push('initial heading');
                  if(dialog.scrollWidth>dialog.clientWidth+1)issues.push('overflow');
                  policy.open=true;
                  const summary=policy.querySelector('summary');
                  summary.focus();summary.scrollIntoView({block:'center'});
                  if(!shown(summary))issues.push('disclosure');
                  dialog.scrollTop=dialog.scrollHeight;
                  const end=close.previousElementSibling;
                  if(!shown(end)||!shown(close))issues.push('last line');
                  const done=new Promise(resolve=>dialog.addEventListener('close',resolve,{once:true}));
                  close.click();await done;
                  if(document.activeElement!==$('aboutOpen')||dialog.open)issues.push('return');
                  return issues
                }""",[lang,scheme])
                count+=1
                if state:errors.append((w,h,lang,scheme,state))
        page.close()
    browser.close()
print('Compact About',count,'cases,',len(errors),'issues',errors[:4])
assert count==170 and not errors
