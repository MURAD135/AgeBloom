"""Removing a saved reminder must not require granting notification permission.
Exercise real editor/commit events against a synthetic offline Android port."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

page=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
origin='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
    t=browser.new_page(viewport={'width':360,'height':720},service_workers='block')
    errors=[]
    t.on('pageerror',lambda e:errors.append(type(e).__name__))
    def load(route):
        if route.request.url==origin and route.request.resource_type=='document':
            route.fulfill(path=page,content_type='text/html; charset=utf-8')
        else:
            errors.append('unexpected request');route.abort()
    t.route('**/*',load)
    t.goto(origin)
    t.evaluate("""()=>{
      const q=new MessageChannel(),book={version:1,rev:uid(),people:[
       {id:uid(),name:'Amber',date:'2000-02-29',alert:{ahead:7,time:'10:45'}},
       {id:uid(),name:'Azure',date:'2000-02-29',alert:{ahead:0,time:'07:50'}},
       {id:uid(),name:'Rose',date:'2000-02-29'}]};
      const rows=[];
      const signal=(type,payload,extra={})=>q.port1.postMessage(JSON.stringify({type,payload,...extra}));
      q.port1.onmessage=e=>rows.push(JSON.parse(e.data));
      const writes=()=>rows.filter(x=>x.type==='writeBook').map(x=>x.payload);
      window.qa={rows,book,writes,signal,person:i=>snapshot.people.find(p=>p.id===book.people[i].id),
        edit:i=>document.querySelector('.person[data-key="'+book.people[i].id+'"] button:nth-child(2)').click(),
        choices:()=>Array.from($('alertAhead').options).filter(o=>!o.disabled&&!o.hidden).map(o=>o.value).join(','),
        confirm:()=>signal('committed',writes().at(-1).next.rev)};
      window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
      signal('book',{book,options:{}});
    }""")
    t.wait_for_function("()=>bookReady&&snapshot.people.length===3")
    t.click('#peopleTab')
    t.evaluate('qa.edit(0)')
    assert t.is_disabled('#alertAhead') and t.is_disabled('#alertTime')
    assert t.is_hidden('#allowAlerts')
    t.evaluate("""()=>{$('allowAlerts').click();qa.signal('permission',false);qa.signal('choiceVersion','checked-in-order')}""")
    t.wait_for_function("()=>choiceVersion==='checked-in-order'")
    assert t.is_visible('#allowAlerts') and t.evaluate("qa.rows.every(r=>r.type!=='request')")
    assert t.is_enabled('#alertAhead') and t.is_disabled('#alertTime')
    assert t.evaluate("qa.choices()==='-1,7'&&$('alertTime').value==='10:45'")
    # The original control and translations work in both directions of every language.
    count=t.evaluate("""()=>{
      let n=0;
      for(const key of Object.keys(catalog)){
       $('language').value=key;$('language').onchange();
       const menu=$('alertAhead');
       if(menu.disabled||menu.value!=='7'||qa.choices()!=='-1,7'||!$('alertTime').disabled||
          $('alertTime').required||!menu.labels.length||menu.options[0].textContent!==catalog[key].off||
          !menu.labels[0].textContent.includes(catalog[key].reminder))throw Error('blocked editor');
       n++;
      }
      $('language').value='ar';$('language').onchange();return n
    }""")
    assert count==17
    t.select_option('#alertAhead','-1')
    t.click('#cancelEdit')
    assert t.evaluate("qa.person(0).alert.ahead===7&&!qa.writes().length&&$('alertAhead').disabled")
    t.evaluate("qa.edit(0)")
    t.select_option('#alertAhead','-1')
    t.evaluate("qa.edit(1)")
    assert t.evaluate("qa.choices()==='-1,0'&&$('alertAhead').value==='0'&&$('alertTime').value==='07:50'")
    t.evaluate("qa.edit(2)")
    assert t.is_disabled('#alertAhead') and t.is_disabled('#alertTime')
    t.evaluate("qa.edit(0)")
    t.select_option('#alertAhead','-1')
    t.select_option('#alertAhead','7')
    t.fill('#alias','Amber2')
    t.click('#savePerson')
    t.wait_for_function("()=>qa.writes().length===1")
    assert t.evaluate("""()=>{const r=qa.writes()[0],p=r.next.people[0];return !r.replace&&r.expected===qa.book.rev&&
      p.alert.time==='10:45'&&p.alert.ahead===7&&p.name==='Amber2'&&qa.person(0).name==='Amber'}""")
    t.evaluate("qa.confirm()")
    t.wait_for_function("()=>!editing&&qa.person(0).name==='Amber2'")
    t.evaluate("qa.edit(0);qa.signal('permission',true)")
    t.wait_for_function("()=>!$('alertTime').disabled")
    assert t.evaluate("qa.choices()==='-1,0,1,7'&&$('alertTime').required")
    t.select_option('#alertAhead','1')
    t.fill('#alertTime','16:41')
    t.evaluate("qa.signal('permissionPending',true);qa.signal('permission',false)")
    t.wait_for_function("()=>!$('allowAlerts').hidden")
    assert t.evaluate("qa.choices()==='-1,7'&&$('alertTime').value==='10:45'&&$('alertAhead').value==='7'")
    t.select_option('#alertAhead','-1')
    t.evaluate("qa.signal('permissionPending',true)")
    t.wait_for_function("()=>$('alertAhead').disabled")
    t.evaluate("qa.signal('permission',false)")
    t.wait_for_function("()=>!$('alertAhead').disabled")
    assert t.input_value('#alertAhead')=='-1' and not t.is_enabled('#alertTime')
    t.click('#savePerson')
    t.wait_for_function("()=>qa.writes().length===2")
    assert t.evaluate("""()=>{const [a,b]=qa.writes();return !b.replace&&a.next.rev===b.expected&&
      !('alert'in b.next.people[0])&&b.next.people[0].id===qa.person(0).id&&qa.person(0).alert.ahead===7&&
      JSON.stringify(b.next.people.slice(1))===JSON.stringify(qa.book.people.slice(1))}""")
    # A name correction while the cancellation is being committed must stay on this ID.
    t.fill('#alias','Amber3')
    t.evaluate('qa.confirm()')
    t.wait_for_function("()=>editingRevision===snapshot.rev&&!qa.person(0).alert")
    assert t.is_disabled('#alertAhead') and t.input_value('#alias')=='Amber3'
    t.click('#savePerson')
    t.wait_for_function("()=>qa.writes().length===3")
    assert t.evaluate("qa.writes()[2].next.people[0].name==='Amber3'&&!qa.writes()[2].next.people[0].alert")
    t.evaluate('qa.confirm()')
    t.wait_for_function("()=>!editing&&qa.person(0).name==='Amber3'")
    t.evaluate("qa.edit(1)")
    t.select_option('#alertAhead','-1')
    t.click('#savePerson')
    t.wait_for_function("()=>qa.writes().length===4")
    t.evaluate("""()=>qa.signal('storageFailure','writeBook',{request:qa.writes()[3].next.rev})""")
    t.wait_for_function("()=>!bookReady&&!editing&&snapshot===null")
    t.evaluate("""()=>{qa.signal('book',{book:qa.writes()[2].next,options:{}});qa.signal('permission',false)}""")
    t.wait_for_function("()=>bookReady&&!$('peopleTab').disabled")
    t.click('#peopleTab')
    t.evaluate('qa.edit(1)')
    assert t.evaluate("""qa.choices()==='-1,0'&&$('alertAhead').value==='0'&&qa.person(1).alert.time==='07:50'&&
      !qa.person(0).alert&&qa.rows.every(r=>r.type!=='request')&&qa.writes().length===4""")
    # The new ID is bound after the book-change event. If permission changes
    # during the first save, refresh controls for that ID and retain any new edit.
    for index,off in enumerate((False,True)):
        t.click('#cancelEdit')
        t.evaluate("qa.signal('permission',true)")
        t.wait_for_function("()=>!$('alertAhead').disabled")
        t.fill('#alias','Draft')
        t.fill('#personDate','2000-02-29')
        t.select_option('#alertAhead','1')
        t.fill('#alertTime','05:20')
        t.click('#savePerson')
        t.wait_for_function("n=>qa.writes().length===n",arg=index+5)
        t.fill('#alias','Corrected')
        if off:
            t.select_option('#alertAhead','-1')
        t.evaluate("qa.signal('permission',false)")
        t.wait_for_function("()=>!$('allowAlerts').hidden&&$('alertAhead').disabled")
        t.evaluate("qa.confirm()")
        t.wait_for_function("()=>editing===snapshot.people.at(-1).id&&editingRevision===snapshot.rev")
        assert t.is_enabled('#alertAhead') and t.is_disabled('#alertTime')
        assert t.input_value('#alertAhead')==('-1' if off else '1')
        assert t.input_value('#alias')=='Corrected' and t.input_value('#alertTime')=='05:20'
        assert t.evaluate("""off=>{
          const saved=snapshot.people.at(-1),draft={id:editing};
          document.dispatchEvent(new CustomEvent('editorread',{detail:draft}));
          return saved.alert.time==='05:20'&&saved.alert.ahead===1&&qa.choices()==='-1,1'&&
            (off?!draft.alert:draft.alert.ahead===1&&draft.alert.time==='05:20')&&
            qa.rows.every(r=>r.type!=='request')
        }""",off)
    assert not errors
    browser.close()
    print('PASS blocked notifications, 17 locales, unchanged edit, explicit removal, pending save and rejected save')
