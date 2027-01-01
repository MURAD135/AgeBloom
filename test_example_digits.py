"""Example digits must be legible and distinguishable from entered values in every palette."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys

src=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as w:
    b=w.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    t=b.new_page(offline=True,service_workers='block',reduced_motion='reduce')
    events=[]
    t.on('pageerror',lambda e:events.append(type(e).__name__))
    t.goto(src.as_uri())
    checked=0
    issues=[]
    low={'light':22,'dark':22}
    for width in (320,1280):
        t.set_viewport_size({'width':width,'height':710})
        data=t.evaluate(r"""()=>{
          const fields=[...document.querySelectorAll('input[placeholder]')];
          if(fields.map(e=>e.id).sort().join(',')!=='dd,goal,hDay,hMonth,hYear,mm,yyyy')
            throw Error('verify placeholder inventory');
          const result=[];
          function rgb(c){
            const v=c.match(/[0-9.]+/g).map(Number);
            if(!c.startsWith('rgb(')||v.length!==3)throw Error('unexpected transparency or color space');
            return v
          }
          function y(c){
            return c.reduce((sum,v,i)=>{
              const n=v/255;
              return sum+[.2126,.7152,.0722][i]*(n<=.04045?n/12.92:((n+.055)/1.055)**2.4)
            },0)
          }
          function ratio(c,b){
            const x=y(c),z=y(b);
            return (Math.max(x,z)+.05)/(Math.min(x,z)+.05)
          }
          for(const code of Object.keys(catalog)){
            $('language').value=code;refreshLanguage();
            for(const tone of ['leaf','iris','sea'])for(const night of [false,true]){
              document.documentElement.dataset.tone=tone;dark(night);
              for(const el of fields){
                const a=getComputedStyle(el),ph=getComputedStyle(el,'::placeholder');
                const bg=rgb(a.backgroundColor),ink=rgb(a.color);
                const hint=rgb(ph.color).map((v,i)=>v*Number(ph.opacity)+bg[i]*(1-Number(ph.opacity)));
                const contrast=ratio(hint,bg);
                const distinct=ph.color!==a.color&&Number(ph.fontWeight)<Number(a.fontWeight);
                result.push([code,tone,night?'dark':'light',el.id,contrast,ratio(ink,bg),distinct])
              }
            }
          }
          return result
        }""")
        for code,tone,theme,field,contrast,ink,distinct in data:
            checked+=1
            low[theme]=min(low[theme],contrast)
            if contrast<4.5 or ink<4.5 or not distinct:
                issues.append([width,code,tone,theme,field,round(contrast,3),round(ink,3),distinct])
    b.close()
    print('Placeholder checks',checked,'minimum ratios',low,'issues',len(issues),issues[:3])
    assert checked==1428 and not issues and not events
