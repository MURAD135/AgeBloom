"""The selected reminder must fit without shrinking enlarged text. Keep the native picker and its context."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright

page=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
origin='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
    t=browser.new_page(service_workers='block',reduced_motion='reduce',timezone_id='Asia/Baghdad')
    issues=[]
    t.on('pageerror',lambda e:issues.append(type(e).__name__))
    def load(request):
        if request.request.url==origin and request.request.resource_type=='document':
            request.fulfill(path=page,content_type='text/html; charset=utf-8')
        else:
            issues.append('external request');request.abort()
    t.route('**/*',load)
    t.goto(origin)
    t.evaluate("""()=>{
      const q=new MessageChannel(),rows=[];
      q.port1.onmessage=e=>rows.push(JSON.parse(e.data).type);
      window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
      for(const [type,payload] of [['book',{book:{version:1,rev:uid(),people:[]},options:{}}],['permission',true],['choiceVersion','width']])
       q.port1.postMessage(JSON.stringify({type,payload}));
      window.recorded=rows
    }""")
    t.wait_for_function("()=>bookReady&&choiceVersion==='width'&&!$('alertAhead').disabled")
    t.click('#peopleTab')
    checked=0
    for w,h in [(320,575),(393,818),(690,330),(821,1160),(1280,800)]:
        t.set_viewport_size({'width':w,'height':h})
        result=t.evaluate("""()=>{
          const fs=$('personForm'),menu=$('alertAhead'),names=Object.keys(catalog);
          const errors=[],ctx=document.createElement('canvas').getContext('2d');
          let count=0;
          for(const key of names){
            $('language').value=key;refreshLanguage();
            for(const scale of [1,2]){
              const tags=Array.from(fs.querySelectorAll('label,span,button,input,select'));
              tags.forEach(n=>n.style.removeProperty('font-size'));
              const bases=tags.map(n=>parseFloat(getComputedStyle(n).fontSize));
              if(scale>1) tags.forEach((n,i)=>n.style.fontSize=bases[i]*scale+'px');
              for(const o of menu.options){
                count++;menu.value=o.value;
                menu.dispatchEvent(new Event('change',{bubbles:true}));
                const a=getComputedStyle(menu),ahead=Number(o.value)>0;
                if(parseFloat(a.fontSize)+.01<bases[tags.indexOf(menu)]*scale)errors.push([key,'shrank']);
                ctx.font=a.font;
                // Reserve 20 CSS pixels for the native indicator, in addition to padding.
                const free=menu.clientWidth-parseFloat(a.paddingLeft)-parseFloat(a.paddingRight)-20;
                const measured=ctx.measureText(o.label).width;
                if(!measured||measured>free)errors.push([key,innerWidth,scale,o.value,'width',Math.ceil(measured-free)]);
                if(!(menu instanceof HTMLSelectElement)||menu.disabled||menu.value!==o.value||menu.clientHeight<44||
                   !menu.labels[0].textContent.includes(copy.reminder)||fs.scrollWidth>fs.clientWidth+1||
                   document.documentElement.scrollWidth>innerWidth+1)errors.push([key,'layout']);
                if(ahead){
                  const contextual=o.label.includes(copy.ahead)||
                   (o.closest('optgroup')?.label===copy.ahead&&menu.labels[0].innerText.includes(copy.ahead));
                  if(o.text!==copy.ahead+' · '+quantity(Number(o.value),'day'))errors.push([key,'full option text']);
                  if(!contextual||!o.label.includes(quantity(Number(o.value),'day')))errors.push([key,'lead context']);
                }else if(o.label!==(o.value==='0'?copy.birthdayEvent:copy.off))errors.push([key,'choice']);
                if($('alertTime').disabled!==(o.value==='-1'))errors.push([key,'state']);
              }
            }
          }
          return {errors,count}
        }""")
        issues.extend(result['errors'])
        checked+=result['count']
    assert t.evaluate("recorded.every(x=>!['request','writeBook'].includes(x))")
    browser.close()
    print('Native reminder labels',checked,'failures',len(issues),'examples',issues[:4])
    assert checked==680 and not issues
