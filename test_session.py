"""Regression checks for isolated document results, read failures and stale sessions."""
from pathlib import Path
import sys, os
from playwright.sync_api import sync_playwright

page=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
origin='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
    tab=browser.new_page(timezone_id='Asia/Baghdad')
    tab.set_default_timeout(5000)
    problems=[]
    tab.on('pageerror',lambda e:problems.append(type(e).__name__))
    def offline(route):
        if route.request.url==origin:
            route.fulfill(path=page,content_type='text/html; charset=utf-8')
        else:
            problems.append('unexpected request')
            route.abort()
    tab.route('**/*',offline)
    tab.goto(origin)
    answers=tab.evaluate("""async()=>{
      const ok={},pause=()=>new Promise(r=>setTimeout(r,35)),close=async id=>{
        $(id).close();await pause()
      };
      const fake='unit-test-only synthetic',alice={id:uid(),name:'FakeTest',date:'2000-02-29'};
      const book={version:1,rev:uid(),people:[alice]};
      const pair=new MessageChannel(),sent=[];
      pair.port1.onmessage=e=>sent.push(JSON.parse(e.data));
      const response=async (type,payload,other={})=>{
        pair.port1.postMessage(JSON.stringify({type,payload,...other}));await pause()
      };
      window.dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[pair.port2]}));
      await pause();
      await response('book',{book,options:{}});
      await response('slots',{});
      ok.bridge=bookReady&&snapshot.people.length===1;
      $('example').click();$('makeCard').click();$('download').click();await pause();
      const image=sent.filter(x=>x.type==='image').at(-1);
      if(!image)throw Error('image request absent');
      await response('saved',true,{request:image.request,kind:'image'});
      ok.pictureAccepted=$('cardStatus').textContent.includes('✓');
      await close('cardBox');
      $('peopleTab').click();$('backupOpen').click();
      ok.noFalseBackup=!$('vaultStatus').textContent;
      $('pass').value=fake;await $('exportBook').onclick();await pause();
      const file=sent.filter(x=>x.type==='file').at(-1);
      if(!file)throw Error('backup request absent');
      await response('saved',true,{request:file.request,kind:'image'});
      ok.typeBound=!$('vaultStatus').textContent;
      await response('saved',true,{request:file.request,kind:'file'});
      ok.realBackup=$('vaultStatus').textContent.includes('✓');
      await close('vault');$('backupOpen').click();$('pass').value=fake;
      $('importBook').click();await pause();
      const req=sent.filter(x=>x.type==='open').at(-1);
      if(!req)throw Error('import request absent');
      ok.unique=!!req.request&&new Set([image.request,file.request,req.request]).size===3;
      await close('vault');$('backupOpen').click();$('pass').value=fake;
      await response('cancelled',true,{request:req.request,kind:'open'});
      ok.staleCancel=$('pass').value===fake;
      $('pass').value=fake;
      await response('error',true);
      ok.unrelatedFailure=$('pass').value===fake&&!$('vaultStatus').textContent;
      $('pass').value=fake;
      await response('data','AA==',{request:req.request,kind:'open'});
      ok.staleImport=$('pass').value===fake&&!$('vaultStatus').textContent&&!reviewData;
      await close('vault');
      $('backupOpen').click();$('pass').value=fake;
      $('importBook').click();await pause();
      const active=sent.filter(x=>x.type==='open').at(-1);
      await response('cancelled',true,{request:active.request,kind:'open'});
      ok.cancelActive=!$('pass').value;
      await close('vault');
      $('searchPeople').value='Fake';$('searchPeople').oninput();
      document.querySelector('.person button:nth-child(2)').click();
      const stale={...book,rev:uid(),people:[{...alice,name:'RemovedEarlier'}]};
      localStorage.setItem(storeKey,JSON.stringify(stale));
      failedRead();await pause();
      ok.failedHidden=$('people').hidden&&!$('alias').value&&!$('searchPeople').value&&
                        !$('list').textContent&&!$('readAgain').hidden&&!snapshot;
      $('cancelEdit').click();window.dispatchEvent(new StorageEvent('storage',{key:storeKey}));
      $('readAgain').click();await pause();
      ok.noResurrection=!snapshot&&!$('list').textContent&&$('savePerson').disabled&&
                         $('peopleTab').disabled&&!$('alias').value;
      ok.noLegacyOnRetry=!sent.filter(x=>x.type==='readBook').at(-1)?.payload?.legacy;
      ok.onlyCopyIntact=JSON.parse(localStorage.getItem(storeKey)).people[0].name==='RemovedEarlier';
      await response('book',{book:{...book,rev:uid(),people:[]},options:{}});
      $('peopleTab').click();
      ok.recovery=bookReady&&!$('peopleTab').disabled&&!$('people').hidden&&
                  snapshot.people.length===0&&!$('list').textContent.includes('RemovedEarlier');
      return ok
    }""")
    tab.close()
    web=browser.new_page()
    web.on('pageerror',lambda e:problems.append(type(e).__name__))
    web.goto(page.as_uri())
    answers.update(web.evaluate("""async()=>{
      const result={},pause=()=>new Promise(r=>setTimeout(r,50)),input=$('pick');
      $('peopleTab').click();$('backupOpen').click();
      const synthetic='synthetic trial phrase',dt=new DataTransfer();
      dt.items.add(new File(['invalid'],'sample.abloom'));input.files=dt.files;
      const file=input.files[0];
      let done;
      file.arrayBuffer=()=>new Promise(resolve=>{done=resolve});
      $('pass').value=synthetic;
      const read=input.onchange();
      $('vault').close();await pause();$('backupOpen').click();$('pass').value=synthetic;
      done(new Uint8Array([0,1,2]).buffer);await read;
      result.lateBrowserRead=$('pass').value===synthetic&&!$('vaultStatus').textContent;
      const retry=new DataTransfer();retry.items.add(new File(['invalid'],'retry.abloom'));
      $('pass').value=synthetic;input.files=retry.files;
      input.files[0].arrayBuffer=async()=>{throw Error('bad fixture')};
      await input.onchange();
      result.browserReadFailure=!$('pass').value&&!!$('vaultStatus').textContent&&input.files.length===0;
      return result
    }"""))
    browser.close()
    print(answers,problems)
    assert all(answers.values()) and not problems
