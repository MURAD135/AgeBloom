"""Backup actions remain reachable in the review and at normal landscape size."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path(__file__).resolve().parent
problems=[];events=[];cases=0
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    t=b.new_page(offline=True,viewport={'width':650,'height':191},reduced_motion='reduce')
    t.on('pageerror',lambda e:events.append(type(e).__name__))
    t.on('request',lambda r:events.append('network') if r.url.startswith('http') else None)
    t.goto((root/'index.html').as_uri())
    t.evaluate("""async()=>{
      const people=Array.from({length:51},(_,i)=>({id:uid(),date:'2004-02-29',name:'Example '+i}));
      if(!await writeBook(people,snapshot.rev))throw Error('sample');
      window.testPhrase=uid();
      window.fileBytes=await pack({...snapshot,people:people.map((p,i)=>({...p,name:'Sample '+i}))},testPhrase);
      $('peopleTab').click()
    }""")
    languages=t.evaluate('Object.keys(catalog)')
    for w,h in [(650,191),(914,107),(393,382),(320,560),(800,1100)]:
        t.set_viewport_size({'width':w,'height':h})
        for lang in languages:
            for dim in [False,True]:
                problems_here=t.evaluate("""async ([code,dim])=>{
                  $('language').value=code;refreshLanguage();dark(dim);
                  const errors=[],d=$('vault'),before=snapshot.rev;
                  const wait=()=>new Promise(end=>requestAnimationFrame(end));
                  const cancel=d.querySelector('[data-close]');
                  function check(e,title,scroll=true){
                    if(scroll)e.scrollIntoView({block:'center',behavior:'instant'});
                    const a=e.getBoundingClientRect(),b=d.getBoundingClientRect();
                    const visible=e.contains(document.elementFromPoint(a.left+a.width/2,a.top+a.height/2));
                    if(!visible||a.width<48||a.height<48||a.top<b.top-1||a.bottom>b.bottom+1||
                       a.left<0||a.right>innerWidth+1||e.scrollWidth>e.clientWidth+1)errors.push(title);
                  }
                  $('backupOpen').click();await wait();
                  if(innerWidth===650&&innerHeight===191&&['ar','en'].includes(code)){
                    for(const id of ['pass','exportBook','importBook'])check($(id),id,false);
                    check(cancel,'first cancel',false)
                  }
                  $('pass').value=testPhrase;await previewBook(fileBytes);await wait();
                  if(!reviewData||reviewData.records.length!==51||$('review').hidden||$('conflicts').hidden)errors.push('preview');
                  for(const key of ['names','conflictList']){
                    check($(key+'Next'),key+' forward');
                    $(key+'Next').click();
                    if(document.activeElement!==$(key)||$(key).firstElementChild.getAttribute('aria-posinset')!=='26')errors.push('focus');
                    check($(key+'Prev'),key+' previous');
                    $(key+'Prev').click()
                  }
                  check($('merge'),'merge');check($('replace'),'replace');check(cancel,'review cancel');
                  $('replace').click();await wait();
                  check($('commitRestore'),'commit');check(cancel,'confirmation cancel');
                  if(d.scrollWidth>d.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)errors.push('overflow');
                  await new Promise(done=>{d.addEventListener('close',done,{once:true});cancel.click()});
                  if(reviewData||pendingRestore||pendingCommit||snapshot.rev!==before||$('names').childElementCount)errors.push('dismissal');
                  return errors
                }""",[lang,dim])
                cases+=1
                if problems_here:problems.append([w,h,lang,dim,problems_here])
    b.close()
print('Backup review targets',cases,'cases',len(problems),'failures',problems[:4],events[:2],flush=True)
assert cases==170 and not problems and not events
