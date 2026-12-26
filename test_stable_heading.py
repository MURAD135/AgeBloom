"""Reader focus must stay in one place through the age reveal, with motion preferences respected."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

def main():
    source = Path(__file__).with_name('index.html').read_bytes()
    origin = 'https://appassets.androidplatform.net/'
    errors = []
    checked = interrupted = 0

    def serve(route):
        if route.request.url != origin:
            errors.append('network request')
            route.abort()
        else:
            route.fulfill(status=200, content_type='text/html; charset=utf-8', body=source)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
        for width, height in ((360,640), (1280,800)):
            for motion in ('no-preference','reduce'):
                view = browser.new_page(viewport=dict(width=width,height=height), offline=True, reduced_motion=motion)
                view.on('pageerror', lambda e: errors.append(type(e).__name__))
                view.route('**/*', serve)
                view.goto(origin)
                languages = view.evaluate('()=>androidBook&&Object.keys(catalog)')
                assert len(languages)==17
                for lang in languages:
                    for night in (False,True):
                        found = view.evaluate("""async ([lang,night,reduce])=>{
                          languageSelect.value=lang;refreshLanguage();dark(night);
                          $('reset').click();scrollTo(0,0);
                          const target=$('age'), button=$('example'), values=[];
                          button.focus();
                          const next=()=>new Promise(r=>requestAnimationFrame(r));
                          function sample(){
                            const box=target.getBoundingClientRect();
                            values.push([box.x,box.y,box.width,box.height,Number(getComputedStyle(target).opacity)])
                          }
                          let animation=null;
                          function pause(){
                            animation=target.getAnimations().find(a=>a.animationName==='reveal');
                            if(animation)animation.pause()
                          }
                          target.addEventListener('focus',pause,{once:true});
                          try{
                            button.click();
                            for(let n=0;n<5;n++)await next();
                            if(document.activeElement!==target||!target.innerText.trim()||!!animation===reduce)
                              return {focus:false,reveal:!!animation};
                            if(animation){
                              const d=animation.effect.getComputedTiming().duration;
                              for(const f of [0,.25,.5,.75,1]){animation.currentTime=d*f;sample()}
                              animation.finish();
                            }
                            sample();
                            const last=values.at(-1),drift=Math.max(...values.map(v=>Math.abs(v[1]-last[1])));
                            return {shown:last[1]>=-1&&last[1]+last[3]<=innerHeight+1&&last[2]>0,
                              stable:values.every(v=>v.slice(0,4).every((n,i)=>Math.abs(n-last[i])<.1)),
                              complete:last[4]===1&&(!animation||values[0][4]<values[3][4]),
                              drift};
                          }finally{
                            target.removeEventListener('focus',pause);
                            if(animation)animation.cancel();
                            $('reset').click();
                          }
                        }""", [lang,night,motion=='reduce'])
                        checked+=1
                        if not all(found.get(k) for k in ('shown','stable','complete')):
                            errors.append([width,lang,night,motion,found])
                if width == 360:
                    for case in ('scroll','choose','leave','edit'):
                        result=view.evaluate("""async action=>{
                          const frame=()=>new Promise(r=>requestAnimationFrame(r));
                          const trigger=$('example'),age=$('age'),hits=[];
                          function record(){hits.push(document.activeElement.id)}
                          $('reset').click();scrollTo(0,0);trigger.focus();
                          age.addEventListener('focus',record);
                          try{
                            trigger.click();
                            const initial=age.getBoundingClientRect(),y=scrollY;
                            await frame();await frame();
                            if(action==='scroll')scrollBy(0,24);
                            if(action==='choose')$('editDate').focus({preventScroll:true});
                            if(action==='leave')bloomBack();
                            if(action==='edit')$('editDate').click();
                            const focus=document.activeElement;
                            await frame();await frame();await frame();
                            return {visible:initial.height>0&&initial.top>=0&&initial.bottom<=innerHeight,
                              cancelled:hits.length===0,
                              selection:focus===document.activeElement&&focus!==age,
                              scroll:action!=='scroll'||Math.abs(scrollY-y-24)<1,
                              back:action!=='leave'||focus===$('form').querySelector('button'),
                              edit:action!=='edit'||focus===$('birth')};
                          }finally{age.removeEventListener('focus',record);$('reset').click()}
                        }""",case)
                        interrupted+=1
                        if not all(result.values()):
                            errors.append([case,motion,result])
                view.close()
        browser.close()
    print('Stationary age during reveal',checked,'states',interrupted,'late interruptions',len(errors),'issues',errors[:3])
    assert checked==136 and interrupted==8 and not errors

if __name__=='__main__':
    main()
