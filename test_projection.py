"""Exercise the web side of the native bridge with the packaged HTTPS origin, offline."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

path=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as p:
    browser=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
    tab=browser.new_page()
    issues=[]
    tab.on('pageerror',lambda e:issues.append(type(e).__name__))
    origin='https://appassets.androidplatform.net/'
    tab.route('**/*',lambda r:r.fulfill(path=path,content_type='text/html; charset=utf-8') if r.request.url==origin else r.abort())
    tab.goto(origin)
    flags=tab.evaluate("""async()=>{
      const q=new MessageChannel(),rows=[],ok={},pause=()=>new Promise(r=>setTimeout(r,50));
      const sample={name:'Synthetic',date:'2000-02-29',alert:{time:'09:01',ahead:1},id:uid()};
      const book={version:1,rev:uid(),people:Array.from({length:1000},(_,i)=>({...sample,name:sample.name+i,id:uid()}))};
      q.port1.onmessage=e=>rows.push(JSON.parse(e.data));
      window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
      const signal=(type,payload)=>q.port1.postMessage(JSON.stringify({type,payload}));
      signal('book',{book,options:{}});
      await pause();
      ok.waitPermission=$('alertAhead').disabled&&$('alertTime').disabled;
      signal('permission',true);signal('choiceVersion','');signal('slots',{});
      await pause();
      ok.clockOff=$('alertTime').disabled&&!$('alertAhead').disabled;
      const syncs=()=>rows.filter(d=>d.type==='sync');
      ok.minimized=!!syncs().length&&syncs().every(x=>JSON.stringify(x).length<1800&&!JSON.stringify(x).includes('09:01'));
      const n=syncs().length;
      for(let i=0;i<20;i++){signal('permission',true);signal('choiceVersion','');signal('slots',{})}
      await pause();ok.noEcho=syncs().length===n;
      $('peopleTab').click();await pause();
      const pos=()=>rows.filter(x=>x.type==='position');
      const initial=pos().length;
      for(let i=0;i<15;i++)retainPosition();
      await pause();ok.noPositionEcho=pos().length===initial;
      $('searchPeople').value='Synthetic99';$('searchPeople').dispatchEvent(new Event('input'));
      await pause();ok.search=pos().at(-1)?.payload.query==='Synthetic99';
      signal('permission',false);await pause();ok.blocked=$('alertAhead').disabled;
      signal('permission',true);await pause();ok.granted=!$('alertAhead').disabled;
      const count=syncs().length;
      $('theme').click();await pause();ok.restyle=syncs().length===count+1;
      signal('backgroundStatus',false);await pause();
      const rejected=syncs().length;
      signal('slots',{});await pause();ok.canRetry=syncs().length===rejected+1;
      signal('slots',{'11':{id:book.people[0].id,showName:false,age:true}});
      await pause();
      $('widgetOpen').click();$('widgetSlot').value='11';$('widgetSlot').onchange();
      $('publicName').checked=true;$('pin').click();
      await pause();
      ok.explicitChoice=syncs().at(-1)?.payload.change==='11'&&syncs().at(-1)?.payload.widgets['11'].showName===true;
      $('searchPeople').value='';$('searchPeople').oninput();
      document.querySelector('.person button:nth-child(2)').click();
      $('alias').value='First draft';
      const save=$('personForm').onsubmit({preventDefault(){}});
      await pause();
      const update=rows.find(x=>x.type==='writeBook');
      if(!update)throw Error('save did not start');
      $('alias').value='Later draft';$('alias').dispatchEvent(new Event('input'));
      signal('committed',update.payload.next.rev);
      await save;
      ok.keepLaterDraft=$('alias').value==='Later draft'&&editing===update.payload.next.people[0].id;
      const reads=()=>rows.filter(x=>x.type==='readBook').length,old=reads();
      signal('bookChanged',uid());await pause();
      ok.externalChange=reads()>old&&!$('list').textContent&&!$('alias').value&&$('peopleTab').disabled;
      signal('book',{book:{version:1,rev:uid(),people:[]},options:{}});signal('slots',{});
      await pause();$('peopleTab').click();
      ok.reloaded=bookReady&&!$('people').hidden&&!document.querySelector('.person');
      return ok
    }""")
    browser.close()
    print(flags,issues)
    assert all(flags.values()) and not issues
